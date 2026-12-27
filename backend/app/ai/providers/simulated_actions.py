"""Symulacja operacji AI na projekcie (ADR-33) — deterministyczna heurystyka zamiast modelu (demo, CI).

- `step_suggest`: krok z największą liczbą wspólnych słów (nazwa kroku i storki kroku); bez dopasowania — `null`.
- `library_draft`: tytuł i treść z najdłuższego fragmentu, parametry z liczb, różne wartości jako konflikt.
- `coach_summary`: podsumowanie z tytułów porad skryptu, kroki z porad „do poprawy” (najwyżej 3).
Wynik ma schemat odpowiedzi modelu i przechodzi przez tę samą walidację skryptem.
"""

import re

_WORD = re.compile(r"[A-Za-zĄĆĘŁŃÓŚŹŻąćęłńóśźż]{4,}")
_NUM = re.compile(r"\d+(?:[  ]\d{3})*(?:[,.]\d+)?\s*(?:%|zł|lat|lata|miesięcy|miesiące|dni)?")
_STOP = {"przed", "przez", "oraz", "który", "która", "które", "jako", "wniosek", "wniosku", "system", "tylko"}


def _stems(text: str) -> set[str]:
    return {w.lower()[:4] for w in _WORD.findall(text or "") if w.lower() not in _STOP}


def simulate(meta: dict) -> dict:
    if meta.get("mode") == "step_suggest":
        return _steps(meta)
    if meta.get("mode") == "coach_summary":
        return _coach(meta)
    return _library(meta)


def _steps(meta: dict) -> dict:
    out = []
    for item in meta.get("items", []):
        words = _stems(f"{item['title']} {item.get('body', '')}")
        best, best_score = None, 0
        for s in meta.get("steps", []):
            score = 2 * len(words & _stems(s["name"])) + len(words & _stems(" ".join(s["stories"])))
            if score > best_score:
                best, best_score = s, score
        if best is None:
            out.append(
                {
                    "ref": item["ref"],
                    "step": None,
                    "confidence": 0.0,
                    "rationale": "Tryb symulacji: brak wspólnych słów z krokami procesu.",
                }
            )
        else:
            out.append(
                {
                    "ref": item["ref"],
                    "step": best["code"],
                    "confidence": min(0.8, 0.3 + 0.1 * best_score),
                    "rationale": f"Tryb symulacji: najbliżej nazwy kroku {best['code']} {best['name']}.",
                }
            )
    return {"assignments": out}


def _library(meta: dict) -> dict:
    fragments = meta.get("fragments", [])
    longest = max((f["text"] for f in fragments), key=len, default="Warunek z kryteriów")
    sentence = longest.strip().rstrip(".")
    values = list(dict.fromkeys(n.strip() for f in fragments for n in _NUM.findall(f["text"]) if n.strip()))
    keys = ", ".join(dict.fromkeys(f["key"] for f in fragments))
    if meta.get("artifact_type") == "term":
        name = " ".join(sentence.split()[:3]).rstrip(",;:")
        return {
            "title": name[:1].upper() + name[1:],
            "body": f"{sentence}.",
            "parameters": [],
            "conflicts": [],
            "rationale": f"Tryb symulacji: pojęcie z fragmentów storek {keys}.",
        }
    conflicts = (
        [f"Różne wartości we fragmentach: {', '.join(meta['value_conflict'])}"] if meta.get("value_conflict") else []
    )
    body = f"{sentence}. Dotyczy storek: {keys}."
    if conflicts:
        body += " [DO USTALENIA: która wartość obowiązuje]"
    return {
        "title": sentence[:1].upper() + sentence[1:120],
        "body": body,
        "parameters": [{"name": "wartość", "value": v} for v in values[:3]],
        "conflicts": conflicts,
        "rationale": f"Tryb symulacji: warunek powtarza się w storkach {keys}.",
    }


def _coach(meta: dict) -> dict:
    tips = meta.get("tips", [])
    warn = [t for t in tips if t["severity"] == "warn"]
    good = [t for t in tips if t["severity"] == "ok"]
    n = meta.get("numbers", {}).get("operations", 0)
    parts = [f"Tryb symulacji: podsumowanie {n} operacji AI z porad skryptu."]
    parts.append(f"Najważniejsze do poprawy: {warn[0]['title'].lower()}." if warn else "Nie ma porad do poprawy.")
    if good:
        parts.append(f"Dobrze działa: {good[0]['title'].lower()}.")
    actions = [
        {"text": f"Zajmij się poradą {t['code']}: {t['title'][0].lower()}{t['title'][1:]}.", "based_on": t["code"]}
        for t in (warn or tips)[:3]
    ]
    return {"summary": " ".join(parts), "actions": actions}
