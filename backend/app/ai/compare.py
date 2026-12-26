"""Porównanie modeli na zestawie referencyjnym (iteracja 11, ADR-26, Z11-5). Bez bazy; uruchamiane ręcznie.

Ten sam zestaw dla każdego modelu z listy:

1. **Ekstrakcja z transkryptu** — transkrypty zestawu oceny (ADR-24, `integrations/mock_data/ocena/`) z kontekstem
   projektu demo zapisanym w `app/ai/zestaw/kontekst-projektu.txt`; wynik ocenia skrypt `app.ai.evaluate`
   (trafne decyzje, wymyślone wymagania, ograniczenia, wymagane elementy).
2. **Ocena storek** A-01…C-02 z `examples/kredyt-gotowkowy/wejscie/proces-i-storki.md` — kody Q od modelu i ze skryptu
   porównane z oceną ekspercką `wyniki/02-jakosc-ba-story-quality.md` (trafność kodów, różnica wyniku 0–100).

Każde uruchomienie zjada dzienny limit darmowego planu (ok. 2 + 9 zapytań na model), dlatego nigdy w CI.
Uruchomienie (katalog `backend/`, dostawca i klucz z `.env` albo zmiennych `AWB_AI_*`):

    uv run python -m app.ai.compare gemini-2.5-flash gemini-2.5-flash-lite --md ../docs/pomiary/porownanie-modeli.md

Nazwa `symulacja` (albo `AWB_AI_PROVIDER=simulated`) uruchamia zestaw na symulacji — bez sieci, do sprawdzenia skryptu.
"""

import argparse
import hashlib
import json
import re
import sys
import time
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from types import SimpleNamespace

from app.ai.context import ExtractionContext, fragments_block, user_message
from app.ai.evaluate import EVAL_DIR, evaluate
from app.ai.provider import AiError, AiRequest, get_provider
from app.ai.skills import load_skill
from app.config import Settings, get_settings
from app.models import AiOperationKind
from app.services.masking import Masker
from app.services.parsing import parse
from app.services.sources import people_to_mask
from app.services.story_ai import MODEL_CHECKS, SEVERITY, Draft, _parse, score, script_findings

ROOT = Path(__file__).resolve().parents[3]
STORIES_FILE = ROOT / "examples" / "kredyt-gotowkowy" / "wejscie" / "proces-i-storki.md"
QUALITY_FILE = ROOT / "examples" / "kredyt-gotowkowy" / "wyniki" / "02-jakosc-ba-story-quality.md"
# Kontekst projektu demo (storki z kryteriami, biblioteka) zapisany z danych przykładowych — skrypt działa bez bazy.
CONTEXT_FILE = Path(__file__).resolve().parent / "zestaw" / "kontekst-projektu.txt"
SIMULATION = "symulacja"

_STORY = re.compile(r"^### ([A-Z]-\d{2}) (.+)$")
_ROW = re.compile(r"^\| ([A-Z]-\d{2}) \| [^|]+ \| (\d+) \| [^|]+ \| ([^|]*) \|$")


# ---------------------------------------------------------------- dane wejściowe


def parse_stories(path: Path = STORIES_FILE) -> list[dict]:
    """Storki z pliku wejściowego: klucz, tytuł, treść i kryteria akceptacji."""
    stories: list[dict] = []
    current: dict | None = None
    in_ac = False
    for line in path.read_text(encoding="utf-8").splitlines():
        if m := _STORY.match(line):
            current = {"key": m.group(1), "title": m.group(2).strip(), "body": "", "criteria": []}
            stories.append(current)
            in_ac = False
        elif current is None:
            continue
        elif line.startswith("## "):
            current = None
        elif "**Treść:**" in line:
            current["body"] = line.split("**Treść:**", 1)[1].strip()
        elif "**AC:**" in line:
            in_ac = True
        elif in_ac and (m := re.match(r"^\s+\d+\.\s+(.+)$", line)):
            current["criteria"].append(m.group(1).strip())
        elif in_ac and line.startswith("- "):
            in_ac = False
    return stories


def parse_expected_quality(path: Path = QUALITY_FILE) -> dict[str, dict]:
    """Ocena ekspercka z tabeli podsumowania: klucz → wynik 0–100 i kody Q."""
    found = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        if m := _ROW.match(line.strip()):
            codes = {c.strip() for c in m.group(3).split(",") if c.strip()}
            found[m.group(1)] = {"score": int(m.group(2)), "codes": codes}
    return found


def _glossary(path: Path = STORIES_FILE) -> str:
    """Słownik i reguły z pliku wejściowego — kontekst dla oceny storki (Q07: zgodność ze słownikiem)."""
    text = path.read_text(encoding="utf-8")
    parts = re.split(r"^## ", text, flags=re.MULTILINE)
    keep = [p for p in parts if p.startswith(("Słownik", "Reguły"))]
    return "\n".join("## " + p.strip() for p in keep)


# ---------------------------------------------------------------- uruchomienie na jednym modelu


@dataclass
class Meter:
    requests: int = 0
    input_tokens: int = 0
    output_tokens: int = 0
    seconds: float = 0.0
    errors: int = 0


def _settings_for(model: str, base: Settings) -> Settings:
    if model == SIMULATION:
        return base.model_copy(update={"ai_provider": "simulated", "ai_model": None})
    return base.model_copy(
        update={"ai_model": model, "ai_model_small": None, "ai_model_medium": None, "ai_model_large": None}
    )


def _call(provider, request: AiRequest, meter: Meter) -> dict | None:
    started = time.monotonic()
    try:
        response = provider.complete(request)
    except AiError as exc:
        meter.errors += 1
        sys.stderr.write(f"  błąd: {exc}\n")
        return None
    finally:
        meter.seconds += time.monotonic() - started
        meter.requests = getattr(provider, "requests_made", meter.requests + 1)
    meter.input_tokens += response.usage.input_tokens + response.usage.cache_read_tokens
    meter.output_tokens += response.usage.output_tokens
    return response.content


def _extraction(provider, meter: Meter) -> list[dict]:
    skill = load_skill("ba-transcript-extract")
    ctx = ExtractionContext(project=None, process=None, text=CONTEXT_FILE.read_text(encoding="utf-8").strip())
    key = None
    for line in ctx.text.splitlines():  # obecne kryteria storek — do oceny aktualizacji (ADR-24)
        if m := re.match(r"^- ([A-Z]-\d{2}) · ", line):
            key = m.group(1)
            ctx.criteria[key] = []
        elif key and line.startswith("    • "):
            ctx.criteria[key].append(line.removeprefix("    • "))
    results = []
    for path in sorted(EVAL_DIR.glob("*-oczekiwane.json")):
        expected = json.loads(path.read_text(encoding="utf-8"))
        transcript = EVAL_DIR / expected["zrodlo"]
        raw = transcript.read_bytes()
        parsed = parse(transcript.name, raw.decode("utf-8"))
        masker = Masker(people=people_to_mask(parsed.meta))
        rows = [(f.seq, masker.mask_speaker(f.speaker), f.start_ms, masker.mask(f.text)) for f in parsed.fragments]
        source = SimpleNamespace(kind=SimpleNamespace(value="transcript"), title=transcript.stem)
        request = AiRequest(
            skill=skill.name,
            skill_version=skill.version,
            tier="large",
            system=skill.system_prompt(),
            user=user_message(ctx, fragments_block(source, rows, masker)),
            output_schema=skill.schema,
            max_tokens=get_settings().ai_max_output_tokens,
            meta={"content_sha256": hashlib.sha256(raw).hexdigest(), "fragments": {r[0]: r[3] for r in rows}},
        )
        content = _call(provider, request, meter)
        if content is None:
            results.append({"zrodlo": expected["zrodlo"], "wynik": None, "miary": {}, "blad": True})
            continue
        report = evaluate(content, expected, existing_criteria=ctx.criteria)
        results.append({"zrodlo": report["zrodlo"], "wynik": report["wynik"], "miary": report["miary"]})
    return results


def _quality(provider, meter: Meter, stories: list[dict], expected: dict[str, dict]) -> dict:
    skill = load_skill("ba-story-quality")
    context = _glossary()
    per_story = []
    for s in stories:
        draft = Draft(title=s["title"], body=f"<p>{s['body']}</p>", criteria=s["criteria"])
        script = script_findings(draft)
        checked = "; ".join(f"{f['check']} ({f['severity']}): {f['comment']}" for f in script) or "brak uwag"
        criteria = "\n".join(f"{i}. {c}" for i, c in enumerate(s["criteria"], 1)) or "— brak —"
        user = (
            f"<kontekst_projektu>\n{context}\n</kontekst_projektu>\n\n<storka>\nKlucz: {s['key']}\n"
            f"Tytuł: {s['title']}\nTreść:\n{s['body']}\nKryteria akceptacji:\n{criteria}\n</storka>\n\n"
            "Już sprawdzone przez skrypt (nie zgłaszaj tych kodów: Q01, Q02, Q03, Q05, Q06, Q10): " + checked + "\n"
            "Oceń storkę w trybie aplikacji (jedna storka) i zaproponuj poprawki jako zmiany „było → jest”."
        )
        meta = {"mode": "story_quality", "title": s["title"], "text": s["body"], "body": draft.body,
                "criteria": s["criteria"], "sketch": "", "library": [], "sections": [], "gherkin": False}  # fmt: skip
        request = AiRequest(skill.name, skill.version, "medium", skill.system_prompt(), user, skill.schema, 4000, meta)
        content = _call(provider, request, meter)
        res, _ = _parse(AiOperationKind.story_quality, content)
        model_findings = [
            {"check": f.check, "severity": SEVERITY[f.check], "quote": f.quote, "comment": f.comment}
            for f in (res.findings if res else [])
            if f.check in MODEL_CHECKS
        ]
        found = script + model_findings
        codes = {f["check"] for f in found}
        value = score(found)[0]
        exp = expected.get(s["key"])
        per_story.append(
            {"key": s["key"], "codes": sorted(codes), "score": value, "ok": res is not None,
             "expected_codes": sorted(exp["codes"]) if exp else [], "expected_score": exp["score"] if exp else None}
        )  # fmt: skip
    hits = sum(len(set(r["codes"]) & set(r["expected_codes"])) for r in per_story)
    predicted = sum(len(r["codes"]) for r in per_story)
    wanted = sum(len(r["expected_codes"]) for r in per_story)
    diffs = [abs(r["score"] - r["expected_score"]) for r in per_story if r["expected_score"] is not None]
    return {
        "stories": len(per_story),
        "precision": round(hits / predicted, 3) if predicted else None,
        "recall": round(hits / wanted, 3) if wanted else None,
        "score_diff_avg": round(sum(diffs) / len(diffs), 1) if diffs else None,
        "per_story": per_story,
    }


def compare(models: list[str], settings: Settings | None = None) -> dict:
    base = settings or get_settings()
    stories, expected = parse_stories(), parse_expected_quality()
    rows = []
    for model in models:
        sys.stderr.write(f"Model {model}…\n")
        provider = get_provider(_settings_for(model, base))
        meter = Meter()
        extraction = _extraction(provider, meter)
        quality = _quality(provider, meter, stories, expected)
        rows.append(
            {
                "model": model,
                "provider": provider.name,
                "extraction": extraction,
                "quality": quality,
                "requests": meter.requests,
                "input_tokens": meter.input_tokens,
                "output_tokens": meter.output_tokens,
                "seconds": round(meter.seconds, 1),
                "errors": meter.errors,
            }
        )
    return {"date": datetime.now(UTC).strftime("%Y-%m-%d %H:%M UTC"), "models": rows}


# ---------------------------------------------------------------- raport


def _pct(v: float | None) -> str:
    return "—" if v is None else f"{round(v * 100)}%"


def to_markdown(report: dict) -> str:
    lines = [
        "# Porównanie modeli na zestawie referencyjnym",
        "",
        f"> Wygenerowano: {report['date']} skryptem `python -m app.ai.compare` (ADR-26). "
        "Wiersz „symulacja” (jeśli jest) pokazuje tylko, że skrypt działa — nie mówi nic o jakości modeli.",
        "",
        "## Podsumowanie",
        "",
        "| Model | Trafność ekstrakcji | Wymyślone wymagania | Ocena storek: trafne kody | Pełność kodów "
        "| Śr. różnica wyniku | Zapytania | Tokeny (wej./wyj.) | Czas | Błędy |",
        "|---|---|---|---|---|---|---|---|---|---|",
    ]
    for r in report["models"]:
        ext = [e for e in r["extraction"] if e["wynik"] is not None]
        accuracy = sum(e["wynik"] for e in ext) / len(ext) if ext else None
        invented = sum(e["miary"].get("wymyslone_wymagania", 0) for e in ext)
        q = r["quality"]
        diff = "—" if q["score_diff_avg"] is None else f"{q['score_diff_avg']} pkt"
        lines.append(
            f"| {r['model']} | {_pct(accuracy)} | {invented} | {_pct(q['precision'])} | {_pct(q['recall'])} | {diff} "
            f"| {r['requests']} | {r['input_tokens']:,} / {r['output_tokens']:,} | {r['seconds']} s | {r['errors']} |"
            .replace(",", " ")
        )  # fmt: skip
    lines += [
        "",
        "**Trafność ekstrakcji** — odsetek spełnionych sprawdzeń zestawu oceny (ADR-24). **Trafne kody** — jaka część "
        "kodów Q od modelu i skryptu zgadza się z oceną ekspercką; **pełność** — jaką część kodów eksperckich "
        "znaleziono. **Różnica wyniku** — średnia różnica oceny 0–100 względem `02-jakosc-ba-story-quality.md`.",
        "",
        "## Ekstrakcja — szczegóły",
        "",
        "| Model | Transkrypt | Wynik | Decyzje | Ograniczenia | Wymagane | Wymyślone |",
        "|---|---|---|---|---|---|---|",
    ]
    for r in report["models"]:
        for e in r["extraction"]:
            m = e["miary"]
            lines.append(
                f"| {r['model']} | {e['zrodlo']} | {_pct(e['wynik'])} | {m.get('trafne_decyzje', '—')} "
                f"| {m.get('zachowane_ograniczenia', '—')} | {m.get('wymagane_elementy', '—')} "
                f"| {m.get('wymyslone_wymagania', '—')} |"
            )
    lines += ["", "## Ocena storek — szczegóły", "", "| Model | Storka | Kody | Oczekiwane | Wynik | Oczekiwany |",
              "|---|---|---|---|---|---|"]  # fmt: skip
    for r in report["models"]:
        for s in r["quality"]["per_story"]:
            lines.append(
                f"| {r['model']} | {s['key']} | {', '.join(s['codes']) or '—'} | {', '.join(s['expected_codes'])} "
                f"| {s['score']} | {s['expected_score']} |"
            )
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Porównanie modeli na zestawie referencyjnym (ręcznie, nie w CI).")
    parser.add_argument("models", nargs="+", help="nazwy modeli u skonfigurowanego dostawcy albo „symulacja”")
    parser.add_argument("--md", help="zapisz raport Markdown do pliku (np. ../docs/pomiary/porownanie-modeli.md)")
    args = parser.parse_args(argv)
    report = compare(args.models)
    text = to_markdown(report)
    if args.md:
        Path(args.md).parent.mkdir(parents=True, exist_ok=True)
        Path(args.md).write_text(text, encoding="utf-8")
    sys.stdout.write(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
