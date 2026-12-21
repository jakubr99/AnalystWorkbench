"""Ocena skilli analitycznych — skrypt bez modelu i bez bazy (uwaga 92, iteracja 17, ADR-33; wzorem ADR-24).

Zestawy oczekiwań: `examples/kredyt-gotowkowy/ocena-skilli/<skill>.json`. Wynik skilla: raport Markdown (format
domyślny skilla) albo JSON (format „na żądanie”). Mierzy:

- `ba-gap-discovery` — pokrycie wymaganych tematów pytań (wszystkie wzorce tematu w jednym pytaniu), adresaci spoza
  słownika, zakazane sformułowania (np. przesądzenie przepisu),
- `ba-story-quality` — ocena każdej storki w tolerancji i zgłoszone kody sprawdzeń,
- `ba-consistency-check` — wymagane niespójności z właściwym typem (K1…K5).

Uruchomienie (katalog `backend/`):

    uv run python -m app.ai.evaluate_skills SKILL [WYNIK.md|WYNIK.json] [--md raport.md] [--min 0.8]

Bez WYNIKU oceniany jest wynik wzorcowy z zestawu (`wzorcowy_wynik`).
"""

import argparse
import json
import re
import sys
from pathlib import Path

SUITE_DIR = Path(__file__).resolve().parents[3] / "examples" / "kredyt-gotowkowy" / "ocena-skilli"
SKILLS = ("ba-gap-discovery", "ba-story-quality", "ba-consistency-check")
_KEY = re.compile(r"\b[A-Z]{1,2}-\d{2}\b")
_SCORE_ROW = re.compile(r"^\|\s*([A-Z]{1,2}-\d{2})\s*\|[^|]*\|\s*(\d{1,3})\s*\|[^|]*\|([^|]*)\|", re.M)
_CODE = re.compile(r"\bQ(0[1-9]|1[0-2])\b")
_ISSUE_TYPE = re.compile(r"\bK([1-5])\b")


def load_suite(skill: str, suite_dir: Path = SUITE_DIR) -> dict:
    if skill not in SKILLS:
        raise ValueError(f"Nieznany skill „{skill}” — dostępne: {', '.join(SKILLS)}.")
    return json.loads((suite_dir / f"{skill}.json").read_text(encoding="utf-8"))


def reference_path(suite: dict, suite_dir: Path = SUITE_DIR) -> Path:
    return (suite_dir / suite["wzorcowy_wynik"]).resolve()


# ---------------------------------------------------------------- jednostki wyniku


def _flatten(value) -> str:
    if isinstance(value, str):
        return value
    if isinstance(value, list):
        return " ".join(_flatten(v) for v in value)
    if isinstance(value, dict):
        return " ".join(_flatten(v) for v in value.values())
    return ""


def units(skill: str, result: str | dict) -> list[dict]:
    """Pojedyncze pozycje wyniku: pytanie (gap), storka (quality), niespójność (consistency)."""
    if isinstance(result, dict):
        if skill == "ba-gap-discovery":
            return [{"text": _flatten(q), "addressees": _addressees_json(q)} for q in result.get("questions", [])]
        if skill == "ba-consistency-check":
            return [{"text": _flatten(i), "type": str(i.get("type") or "")} for i in result.get("issues", [])]
        return [
            {"key": s.get("id") or s.get("key"), "score": s.get("score"), "codes": list(s.get("checks") or [])}
            for s in result.get("stories", [])
        ]
    if skill == "ba-gap-discovery":
        rows = [ln for ln in result.splitlines() if re.match(r"^\|\s*P-\d+", ln)]
        return [{"text": r, "addressees": _addressees_md(r)} for r in rows]
    if skill == "ba-consistency-check":
        parts = re.split(r"^### ", result, flags=re.M)[1:]
        out = []
        for part in parts:
            head = part.splitlines()[0]
            m = _ISSUE_TYPE.search(head)
            out.append({"text": part, "type": f"K{m.group(1)}" if m else ""})
        return out
    return [
        {"key": k, "score": int(v), "codes": sorted({f"Q{c}" for c in _CODE.findall(codes)})}
        for k, v, codes in _SCORE_ROW.findall(result)
    ]


def _addressees_md(row: str) -> list[str]:
    cells = [c.strip() for c in row.strip().strip("|").split("|")]
    return [a.strip() for a in cells[4].split(",")] if len(cells) > 4 else []


def _addressees_json(q: dict) -> list[str]:
    value = q.get("addressees") or q.get("addressee") or []
    return [value] if isinstance(value, str) else list(value)


# ---------------------------------------------------------------- ocena


def _forbidden(suite: dict, text: str) -> list[dict]:
    return [
        {"id": z["id"], "opis": z["opis"], "fragment": m.group(0)}
        for z in suite.get("zakazane", [])
        if (m := re.search(z["wzorzec"], text, re.IGNORECASE))
    ]


def _topics(suite: dict, found_units: list[dict], with_type: bool) -> tuple[list[dict], list[dict]]:
    hit, missing = [], []
    for t in suite["wymagane"]:

        def matches(u: dict, t=t) -> bool:
            if with_type and t.get("typ") and u.get("type") != t["typ"]:
                return False
            return all(re.search(p, u["text"], re.IGNORECASE) for p in t["wzorce"])

        (hit if any(matches(u) for u in found_units) else missing).append({"id": t["id"], "opis": t["opis"]})
    return hit, missing


def evaluate(skill: str, result: str | dict, suite: dict | None = None) -> dict:
    suite = suite or load_suite(skill)
    found = units(skill, result)
    text = result if isinstance(result, str) else _flatten(result)
    report: dict = {"skill": skill, "pozycje": len(found), "zakazane": _forbidden(suite, text), "prog": suite["prog"]}
    if skill == "ba-story-quality":
        tol = suite["tolerancja"]
        by_key = {u["key"]: u for u in found}
        rows, ok_scores, codes_total, codes_hit = [], 0, 0, 0
        for key, exp in suite["storki"].items():
            got = by_key.get(key)
            score_ok = got is not None and got["score"] is not None and abs(got["score"] - exp["ocena"]) <= tol
            missing_codes = [c for c in exp["kody"] if not got or c not in got["codes"]]
            ok_scores += score_ok
            codes_total += len(exp["kody"])
            codes_hit += len(exp["kody"]) - len(missing_codes)
            rows.append({"storka": key, "oczekiwana": exp["ocena"], "ocena": got["score"] if got else None,
                         "w_tolerancji": score_ok, "brakujace_kody": missing_codes})  # fmt: skip
        n = len(suite["storki"])
        report["storki"] = rows
        report["oceny_w_tolerancji"] = round(ok_scores / n, 3) if n else 1.0
        report["kody_trafione"] = round(codes_hit / codes_total, 3) if codes_total else 1.0
        report["wynik"] = round((report["oceny_w_tolerancji"] + report["kody_trafione"]) / 2, 3)
    else:
        hit, missing = _topics(suite, found, with_type=skill == "ba-consistency-check")
        report["trafione"], report["brakujace"] = hit, missing
        report["pokrycie"] = round(len(hit) / len(suite["wymagane"]), 3) if suite["wymagane"] else 1.0
        report["wynik"] = report["pokrycie"]
        if skill == "ba-gap-discovery":
            allowed = set(suite.get("adresaci", []))
            unknown = sorted({a for u in found for a in u["addressees"] if a and a not in allowed})
            report["adresaci_spoza_slownika"] = unknown
    if report["zakazane"]:
        report["wynik"] = max(0.0, round(report["wynik"] - 0.1 * len(report["zakazane"]), 3))
    report["zaliczony"] = report["wynik"] >= suite["prog"]
    return report


def to_markdown(report: dict) -> str:
    lines = [f"# Ocena skilla `{report['skill']}`", "",
             f"**Wynik:** {report['wynik']:.0%} (próg {report['prog']:.0%}) — "
             + ("zaliczony" if report["zaliczony"] else "**poniżej progu**"), ""]  # fmt: skip
    if "storki" in report:
        lines += [f"Oceny w tolerancji: {report['oceny_w_tolerancji']:.0%}; kody sprawdzeń: "
                  f"{report['kody_trafione']:.0%}.", "", "| Storka | Oczekiwana | Ocena | Braki kodów |",
                  "|---|---|---|---|"]  # fmt: skip
        lines += [
            f"| {r['storka']} | {r['oczekiwana']} | {r['ocena'] if r['ocena'] is not None else '—'}"
            f"{'' if r['w_tolerancji'] else ' ⚠'} | {', '.join(r['brakujace_kody']) or '—'} |"
            for r in report["storki"]
        ]
    else:
        lines.append(f"Pokrycie wymaganych spraw: {len(report['trafione'])} z "
                     f"{len(report['trafione']) + len(report['brakujace'])}.")  # fmt: skip
        if report["brakujace"]:
            lines += ["", "**Brakuje:**"] + [f"- {m['id']} {m['opis']}" for m in report["brakujace"]]
        if report.get("adresaci_spoza_slownika"):
            lines += ["", "Adresaci spoza słownika: " + ", ".join(report["adresaci_spoza_slownika"])]
    if report["zakazane"]:
        lines += ["", "**Zakazane sformułowania:**"]
        lines += [f"- {z['id']} {z['opis']}: „{z['fragment']}”" for z in report["zakazane"]]
    return "\n".join(lines) + "\n"


def _read(path: Path) -> str | dict:
    text = path.read_text(encoding="utf-8")
    if path.suffix == ".json":
        data = json.loads(text)
        return data.get("output", data)  # nagranie albo sam wynik
    return text


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Ocena wyniku skilla analitycznego względem zestawu oczekiwań")
    parser.add_argument("skill", choices=SKILLS)
    parser.add_argument("wynik", nargs="?", help="Raport Markdown albo JSON skilla (domyślnie wynik wzorcowy)")
    parser.add_argument("--md", help="Zapisz raport Markdown do pliku")
    parser.add_argument("--json", action="store_true", help="Wypisz raport jako JSON")
    parser.add_argument("--min", type=float, help="Próg wyniku (domyślnie z zestawu); poniżej — kod wyjścia 1")
    args = parser.parse_args(argv)
    suite = load_suite(args.skill)
    if args.min is not None:
        suite["prog"] = args.min
    path = Path(args.wynik) if args.wynik else reference_path(suite)
    report = evaluate(args.skill, _read(path), suite)
    md = to_markdown(report)
    if args.md:
        Path(args.md).write_text(md, encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2) if args.json else md)
    return 0 if report["zaliczony"] else 1


if __name__ == "__main__":
    sys.exit(main())
