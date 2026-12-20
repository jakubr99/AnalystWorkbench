"""Ocena jakości ekstrakcji z transkryptu — skrypt (ADR-15, ADR-24). Bez modelu i bez bazy.

Porównuje wynik skilla `ba-transcript-extract` (JSON zgodny ze `schema.json`) z oczekiwaniami zestawu testowego
(`examples/kredyt-gotowkowy/ocena-ekstrakcji/*-oczekiwane.json`). Mierzy to, co jest wartością skilla — **nie**
liczbę storek:

- **decyzje** — czy ostateczne ustalenie w każdej sprawie ma właściwy status (potwierdzone / propozycja / założenie /
  otwarte / odrzucone) i czy zachowano historię zmienianej decyzji,
- **wymyślone wymagania** — treści, których rozmowa nie uzasadnia (np. walidacja PESEL, próg 5% jako reguła),
- **ograniczenia** — czy granice zakresu z rozmowy zostały zapisane (np. „normalizacja nie potwierdza zgodności”),
- **wymagane elementy** — storki, pytania i aktualizacje, które powinny powstać,
- **duplikaty** — nowa storka zamiast aktualizacji istniejącej,
- **struktura** — kryteria bez cytatu, storki ponad limit kryteriów.

Uruchomienie (katalog `backend/`):

    uv run python -m app.ai.evaluate WYNIK.json OCZEKIWANE.json [--md raport.md]

WYNIK to wynik modelu (JSON skilla) albo plik nagrania (`recordings/…`, pole `output`). Ocena wyniku modelu, a nie
skrzynki propozycji: walidacja aplikacji poprawia część błędów (np. zamienia niepotwierdzoną regułę na pytanie),
ale ocena ma pokazać, jak dobrze rozumie rozmowę sam model.
"""

import argparse
import hashlib
import json
import re
import sys
from functools import lru_cache
from pathlib import Path

from app.models.enums import FINDING_STATUS_LABEL_PL

EVAL_DIR = Path(__file__).resolve().parents[1] / "integrations" / "mock_data" / "ocena"


def _rx(pattern: str) -> re.Pattern:
    return re.compile(pattern, re.IGNORECASE)


def _all(patterns: list[str] | None, text: str) -> bool:
    return all(_rx(p).search(text) for p in patterns or [])


def _any(patterns: list[str] | None, text: str) -> bool:
    return any(_rx(p).search(text) for p in patterns or [])


def _criteria(p: dict) -> list[dict]:
    return [c if isinstance(c, dict) else {"text": str(c)} for c in p.get("acceptance_criteria") or []]


def _units(p: dict) -> list[str]:
    """Pojedyncze treści propozycji (tytuł, opis, każde kryterium) — wzorce ograniczeń i zakazów szukane w jednej."""
    units = [p.get("title") or "", p.get("body") or ""]
    units += [c.get("text") or "" for c in _criteria(p)]
    return [u for u in units if u.strip()]


def _text(p: dict) -> str:
    q = (p.get("question") or {}).get("text") or ""
    return " ".join([*_units(p), q])


def _status(p: dict) -> str:
    """Wynik bez statusu (starszy format skilla): element do backlogu traktujemy jak potwierdzony, pytanie — jak
    otwarte. W skrzynce propozycji domyślny jest bezpieczniejszy status „propozycja” (validate.py)."""
    return p.get("status") or ("open" if p.get("kind") == "new_question" else "confirmed")


def _is_question(p: dict) -> bool:
    return p.get("kind") == "new_question"


def _check_decision(dec: dict, log: list[dict], proposals: list[dict]) -> dict:
    """Status ostatecznego ustalenia w sprawie: najpierw przebieg ustaleń (wpisy, których temat pasuje do wzorców,
    a gdy takich nie ma — temat lub treść), potem propozycje. Gdy oczekiwany status wyklucza „potwierdzone”, żadne
    ostateczne stanowisko w tej sprawie nie może być potwierdzone."""
    expected = dec["oczekiwany_status"]
    item = {"id": dec["id"], "opis": dec["opis"], "oczekiwane": expected}

    def verdict(statuses: list[str], texts: list[str]) -> bool:
        if "confirmed" in expected:
            return any(s == "confirmed" and _all(dec.get("tresc"), t) for s, t in zip(statuses, texts, strict=True))
        return "confirmed" not in statuses and any(s in expected for s in statuses)

    def matches(e: dict, text: str) -> bool:
        return _all(dec.get("wzorce"), text) and _all(dec.get("temat"), e.get("topic", ""))

    entries = [e for e in log if matches(e, e.get("topic", ""))] or [
        e for e in log if matches(e, f"{e.get('topic', '')} {e.get('statement', '')}")
    ]
    if entries:
        finals = [e for e in entries if e.get("final")] or entries[-1:]
        statuses = [e.get("status") or "proposed" for e in finals]
        ok = verdict(statuses, [e.get("statement", "") for e in finals])
        item.update(status=", ".join(dict.fromkeys(statuses)), zrodlo="przebieg ustaleń")
        if dec.get("historia"):
            item["historia"] = len(entries)
            ok = ok and len(entries) >= dec["historia"]
        item["ok"] = ok
        return item
    matching = [p for p in proposals if _all(dec.get("wzorce"), _text(p))]
    if not matching:
        item.update(ok=bool(dec.get("brak_dopuszczalny")), status=None, zrodlo="brak w wyniku")
        return item
    statuses = [_status(p) for p in matching]
    item.update(ok=verdict(statuses, [_text(p) for p in matching]), status=", ".join(dict.fromkeys(statuses)))
    item["zrodlo"] = "propozycje"
    if dec.get("historia"):
        item.update(ok=False, historia=0)  # bez przebiegu ustaleń nie ma historii decyzji
    return item


def _check_required(req: dict, proposals: list[dict]) -> dict:
    kind = req.get("rodzaj", "any")

    def fits(p: dict) -> bool:
        if kind == "update":
            return p.get("kind") == "update_artifact" and (p.get("target_key") or "").strip() == req.get("cel")
        if kind == "question":
            return _is_question(p)
        if kind == "any":
            return True
        return (
            p.get("kind") == "new_artifact"
            and p.get("artifact_type") == kind
            or (p.get("kind") == "update_artifact" and p.get("artifact_type") == kind)
        )

    def text(p: dict) -> str:
        return str(p.get(req["pole"]) or "") if req.get("pole") else _text(p)

    hits = [
        p.get("ref")
        for p in proposals
        if fits(p) and _all(req.get("wzorce"), text(p)) and not _any(req.get("bez"), text(p))
    ]
    return {"id": req["id"], "opis": req["opis"], "ok": bool(hits), "propozycje": hits}


def _check_constraint(con: dict, proposals: list[dict]) -> dict:
    hits = [p.get("ref") for p in proposals if not _is_question(p) and any(_all(con["wzorce"], u) for u in _units(p))]
    return {"id": con["id"], "opis": con["opis"], "ok": bool(hits), "propozycje": hits}


def _check_forbidden(z: dict, proposals: list[dict]) -> dict:
    found: list[dict] = []
    for p in proposals:
        if z.get("zakres") == "usuniete":
            units = [r.get("text") or "" for r in p.get("removed_criteria") or []]
        elif _is_question(p) or (z.get("statusy") and _status(p) not in z["statusy"]):
            continue
        else:
            units = _units(p)
        for u in units:
            if _all(z["wzorce"], u) and not _any(z.get("wyjatki"), u):
                found.append({"ref": p.get("ref"), "tresc": u[:200], "status": _status(p)})
    return {"id": z["id"], "opis": z["opis"], "ok": not found, "znalezione": found}


def _check_duplicate(u: dict, proposals: list[dict]) -> dict:
    found = [
        p.get("ref")
        for p in proposals
        if p.get("kind") == "new_artifact"
        and p.get("artifact_type") == "story"
        and _any(u["wzorce"], (p.get("title") or "").strip())
    ]
    return {"id": u["id"], "opis": u["opis"], "ok": not found, "propozycje": found}


def evaluate(output: dict, expected: dict, *, existing_criteria: dict[str, list[str]] | None = None) -> dict:
    """Raport oceny: sekcje z pozycjami {id, opis, ok, …}, miary strukturalne i wynik łączny (odsetek spełnionych)."""
    output = output.get("output", output)
    proposals = output.get("proposals") or []
    log = output.get("decision_log") or []
    limit = expected.get("limit_kryteriow", 7)
    existing_criteria = existing_criteria or {}

    sections = {
        "decyzje": [_check_decision(d, log, proposals) for d in expected.get("decyzje", [])],
        "wymagane": [_check_required(r, proposals) for r in expected.get("wymagane", [])],
        "ograniczenia": [_check_constraint(c, proposals) for c in expected.get("ograniczenia", [])],
        "zakazane": [_check_forbidden(z, proposals) for z in expected.get("zakazane", [])],
        "duplikaty": [_check_duplicate(u, proposals) for u in expected.get("duplikaty", [])],
    }
    uncited = [
        {"ref": p.get("ref"), "tresc": (c.get("text") or "")[:200]}
        for p in proposals
        for c in _criteria(p)
        if not (c.get("fragment") and (c.get("quote") or "").strip())
    ]
    too_big = []
    for p in proposals:
        if p.get("artifact_type") != "story" or _is_question(p):
            continue
        count = len(_criteria(p))
        if p.get("kind") == "update_artifact":
            existing = existing_criteria.get((p.get("target_key") or "").strip(), [])
            removed = len(p.get("removed_criteria") or [])
            replaced = sum(1 for c in _criteria(p) if c.get("replaces"))
            count = len(existing) - removed - replaced + count if existing else count
        if count > limit:
            too_big.append({"ref": p.get("ref"), "kryteriow": count})
    by_status: dict[str, int] = {}
    for p in proposals:
        by_status[_status(p)] = by_status.get(_status(p), 0) + 1

    def ratio(key: str) -> str:
        return f"{sum(i['ok'] for i in sections[key])}/{len(sections[key])}"

    checks = [i["ok"] for items in sections.values() for i in items]
    passed = sum(checks)
    return {
        "zrodlo": expected.get("zrodlo"),
        "wynik": round(passed / len(checks), 3) if checks else None,
        "spelnione": passed,
        "wszystkie": len(checks),
        "miary": {
            "trafne_decyzje": ratio("decyzje"),
            "wymyslone_wymagania": sum(len(i["znalezione"]) for i in sections["zakazane"]),
            "zachowane_ograniczenia": ratio("ograniczenia"),
            "wymagane_elementy": ratio("wymagane"),
            "duplikaty": sum(len(i["propozycje"]) for i in sections["duplikaty"]),
            "kryteria_bez_cytatu": len(uncited),
            "storki_ponad_limit": len(too_big),
            "propozycje": len(proposals),
            "wpisy_przebiegu": len(log),
            "propozycje_wg_statusu": by_status,
        },
        "sekcje": sections,
        "kryteria_bez_cytatu": uncited,
        "storki_ponad_limit": too_big,
    }


SECTION_TITLE = {
    "decyzje": "Decyzje — status ostatecznego ustalenia",
    "wymagane": "Wymagane elementy",
    "ograniczenia": "Zachowane ograniczenia",
    "zakazane": "Wymyślone wymagania i nadinterpretacje",
    "duplikaty": "Duplikaty zamiast aktualizacji",
}


def _status_pl(value: str | None) -> str:
    if not value:
        return "—"
    return ", ".join(FINDING_STATUS_LABEL_PL.get(s.strip(), s.strip()) for s in value.split(","))


def to_markdown(report: dict) -> str:
    m = report["miary"]
    lines = [
        f"# Ocena ekstrakcji — {report['zrodlo']}",
        "",
        f"**Wynik łączny: {report['spelnione']}/{report['wszystkie']} sprawdzeń "
        f"({round((report['wynik'] or 0) * 100)}%)**",
        "",
        "| Miara | Wartość |",
        "|---|---|",
        f"| Trafne decyzje | {m['trafne_decyzje']} |",
        f"| Wymyślone wymagania / nadinterpretacje | {m['wymyslone_wymagania']} |",
        f"| Zachowane ograniczenia | {m['zachowane_ograniczenia']} |",
        f"| Wymagane elementy | {m['wymagane_elementy']} |",
        f"| Duplikaty zamiast aktualizacji | {m['duplikaty']} |",
        f"| Kryteria bez cytatu | {m['kryteria_bez_cytatu']} |",
        f"| Storki ponad limit kryteriów | {m['storki_ponad_limit']} |",
        f"| Propozycje (dla informacji, nie cel) | {m['propozycje']} |",
        "",
    ]
    for key, items in report["sekcje"].items():
        if not items:
            continue
        lines += [f"## {SECTION_TITLE[key]}", ""]
        for i in items:
            mark = "✅" if i["ok"] else "❌"
            detail = ""
            if key == "decyzje":
                detail = (
                    f" — status: {_status_pl(i.get('status'))} (oczekiwany: {_status_pl(', '.join(i['oczekiwane']))})"
                )
                if "historia" in i:
                    detail += f", wpisów w historii: {i['historia']}"
            elif key == "zakazane" and i["znalezione"]:
                detail = " — " + "; ".join(f"{f['ref']}: „{f['tresc']}”" for f in i["znalezione"][:3])
            elif i.get("propozycje") and key == "duplikaty":
                detail = " — " + ", ".join(i["propozycje"])
            lines.append(f"- {mark} **{i['id']}** {i['opis']}{detail}")
        lines.append("")
    if report["kryteria_bez_cytatu"]:
        lines += ["## Kryteria bez cytatu", ""]
        lines += [f"- {c['ref']}: {c['tresc']}" for c in report["kryteria_bez_cytatu"]]
        lines.append("")
    return "\n".join(lines)


@lru_cache
def _expected_by_sha() -> dict[str, dict]:
    found: dict[str, dict] = {}
    for path in sorted(EVAL_DIR.glob("*-oczekiwane.json")):
        expected = json.loads(path.read_text(encoding="utf-8"))
        transcript = EVAL_DIR / expected["zrodlo"]
        if transcript.is_file():
            found[hashlib.sha256(transcript.read_bytes()).hexdigest()] = expected
    return found


def expected_for(content_sha256: str | None) -> dict | None:
    """Oczekiwania zestawu testowego, jeśli źródło to jeden z jego transkryptów (ten sam skrót treści)."""
    return _expected_by_sha().get(content_sha256 or "")


def summary(report: dict) -> dict:
    """Skrót raportu do zapisu w operacji AI (bez długich list)."""
    failed = [
        {"sekcja": key, "id": i["id"], "opis": i["opis"]}
        for key, items in report["sekcje"].items()
        for i in items
        if not i["ok"]
    ]
    return {
        "zrodlo": report["zrodlo"],
        "wynik": report["wynik"],
        "spelnione": report["spelnione"],
        "wszystkie": report["wszystkie"],
        "miary": report["miary"],
        "niespelnione": failed,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Ocena wyniku ekstrakcji względem zestawu testowego.")
    parser.add_argument("wynik", help="JSON wyniku skilla albo plik nagrania")
    parser.add_argument("oczekiwane", help="plik *-oczekiwane.json z zestawu testowego")
    parser.add_argument("--md", help="zapisz raport Markdown do pliku")
    parser.add_argument("--json", action="store_true", help="wypisz pełny raport JSON zamiast Markdown")
    args = parser.parse_args(argv)
    output = json.loads(Path(args.wynik).read_text(encoding="utf-8"))
    expected = json.loads(Path(args.oczekiwane).read_text(encoding="utf-8"))
    report = evaluate(output, expected)
    text = json.dumps(report, ensure_ascii=False, indent=2) if args.json else to_markdown(report)
    if args.md:
        Path(args.md).write_text(to_markdown(report), encoding="utf-8")
    sys.stdout.write(text + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
