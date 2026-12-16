"""Symulacja asystenta w edytorze storki (ADR-25) — deterministyczna heurystyka zamiast modelu.

Pozwala pokazać i przetestować cały przebieg bez klucza API (demo, CI): ocena (Q04, Q09, Q11 z wzorców),
kryteria z reguł powiązanych ze storką (negatywne i brzegowe) oraz storka ze szkicu w punktach. Wynik ma ten
sam schemat co odpowiedź modelu, więc przechodzi przez tę samą walidację skryptem.
"""

import re

_PERF = re.compile(r"(?<!\w)(szybk\w*|wydajn\w*|czas\w* ładowania)", re.IGNORECASE)
_PERSONAL = re.compile(r"(?<!\w)(dane osobow\w*|PESEL|zgod\w*)", re.IGNORECASE)
_TAUTOLOGY = re.compile(r"(?<!\w)aby\s+(móc kontynuować|to działało|móc przejść dalej)", re.IGNORECASE)
_UNTESTABLE = re.compile(r"(muszą być zaznaczone|(?<!\w)wynik\w* (jest |zostaje )?zapisan\w*)", re.IGNORECASE)
_ADVERB = re.compile(r"\s+(szybko|łatwo|intuicyjnie|sprawnie|optymalnie)(?!\w)", re.IGNORECASE)
_ROLE = re.compile(r"(?<!\w)jako\s+([A-ZĄĆĘŁŃÓŚŹŻa-ząćęłńóśźż]+)", re.IGNORECASE)
_NUMBER = re.compile(r"(\d{1,3}(?:[  ]\d{3})+|\d+)\s*(zł|miesięcy|miesiące|dni|lat)?")
_SKETCH_ROLE = re.compile(r"(?<!\w)(klient\w*|wnioskodawc\w*|doradc\w*|operator\w*|analityk\w*|kierownik\w*)", re.I)
_SKETCH_CRITERION = re.compile(
    r"(?<!\w)(musi|muszą|powinien|powinna|gdy|jeśli|jeżeli|nie może|nie mogą|maks\w*|limit\w*|max)(?!\w)|\d",
    re.IGNORECASE,
)
_SKETCH_BENEFIT = re.compile(r"(?<!\w)(aby|żeby|bo|ponieważ|dzięki)(?!\w)", re.IGNORECASE)
_BULLET = re.compile(r"^\s*(?:[-*•–]|\d+[.)])\s*")


def simulate(meta: dict) -> dict:
    mode = meta.get("mode")
    if mode == "story_quality":
        return _quality(meta)
    if mode == "story_criteria":
        return {**_empty(), "criteria": _criteria(meta)}
    return _draft(meta)


def _empty() -> dict:
    return {"title": None, "role": None, "goal": None, "benefit": None, "sections": [], "criteria": [], "missing": []}


def _nfr(meta: dict, pattern: re.Pattern) -> str | None:
    return next(
        (x["key"] for x in meta.get("library", []) if x["type"] == "nfr" and pattern.search(x["title"] + x["body"])),
        None,
    )


def _quality(meta: dict) -> dict:
    title, text, criteria = meta.get("title", ""), meta.get("text", ""), meta.get("criteria", [])
    full = " ".join([title, text, *criteria])
    findings, fixes = [], []
    perf = _PERF.search(full)
    if perf:
        findings.append(
            {
                "check": "Q09",
                "quote": perf.group(0),
                "comment": "Wymaganie wydajnościowe powinno być osobnym NFR z wartością mierzalną (np. p95).",
            }
        )
    elif m := _PERSONAL.search(full):
        findings.append(
            {
                "check": "Q09",
                "quote": m.group(0),
                "comment": "Brak wymagania niefunkcjonalnego dotyczącego danych osobowych lub audytu.",
            }
        )
    for c in criteria:
        if m := _UNTESTABLE.search(c):
            findings.append(
                {
                    "check": "Q04",
                    "quote": c,
                    "comment": "Nie da się ustalić oczekiwanego wyniku — doprecyzuj, co i gdzie.",
                }
            )
            break
    if m := _TAUTOLOGY.search(text):
        findings.append({"check": "Q11", "quote": m.group(0), "comment": "Wartość tautologiczna — po co roli ten cel?"})
    nfr = _nfr(meta, re.compile(r"czas|wydajn|ładowan", re.IGNORECASE))
    for i, c in enumerate(criteria, 1):
        if m := _PERF.search(c):
            measure = (
                f"w czasie określonym w {nfr} ([DO USTALENIA: np. p95 ≤ X s])"
                if nfr
                else ("w czasie [DO USTALENIA: np. p95 ≤ X s]")
            )
            after = (c[: m.start()] + measure + c[m.end() :]).strip()
            fixes.append(
                {"target": "criterion", "index": i, "before": c, "after": after, "check": "Q02",
                 "rationale": "„Szybko” nie daje się sprawdzić — wartość mierzalna do ustalenia z biznesem."}
            )  # fmt: skip
            break
    body = meta.get("body", "")
    if (m := _ADVERB.search(body)) and "<" not in m.group(0):
        sentence_start = max(body.rfind(">", 0, m.start()), body.rfind(". ", 0, m.start())) + 1
        sentence_end = min([i for i in (body.find("<", m.end()), body.find(". ", m.end())) if i != -1] or [len(body)])
        before = body[sentence_start:sentence_end].strip()
        after = _ADVERB.sub("", before, count=1)
        if before and after != before:
            fixes.append(
                {"target": "body", "index": None, "before": before, "after": after, "check": "Q02",
                 "rationale": "Przysłówek bez miary w opisie wartości — usunięty; miarę opisuje kryterium."}
            )  # fmt: skip
    return {"findings": findings, "fixes": fixes, "open_points": []}


def _role(meta: dict) -> str:
    m = _ROLE.search(meta.get("text", ""))
    return m.group(1) if m and m.group(1).lower() != "system" else "Użytkownik"


def _criteria(meta: dict) -> list[dict]:
    role = _role(meta)
    gherkin = meta.get("gherkin")
    rules = [x for x in meta.get("library", []) if x["type"] == "rule"]
    existing = " ".join(meta.get("criteria", [])).lower()
    out: list[dict] = []

    def add(text: str, kind: str, status: str, refs: list[str], confidence: float, rationale: str) -> None:
        if gherkin and not text.lower().startswith("zakładając"):
            text = f"Zakładając, że {role} wypełnia wniosek, {text[0].lower()}{text[1:]}"
        out.append({"text": text, "kind": kind, "status": status, "source_refs": refs,
                    "confidence": confidence, "rationale": rationale})  # fmt: skip

    for rule in rules:
        numbers = _NUMBER.findall(rule["title"])
        if not numbers:
            continue
        value, unit = numbers[-1]
        what = "kwotę" if unit == "zł" else "okres" if unit.startswith("miesi") else "wartość"
        if not out:
            add(
                f"Gdy {role} poda {what} spoza zakresu z {rule['key']} („{rule['title'].rstrip('.')}”), wtedy zobaczy "
                "komunikat z dopuszczalnym zakresem i nie przejdzie dalej.",
                "negatywny",
                "confirmed",
                [rule["key"]],
                0.85,
                f"{rule['key']} ustala granicę; storka nie opisuje, co się dzieje po jej przekroczeniu.",
            )
            add(
                f"Gdy {role} poda {what} równą dokładnie {value} {unit or ''}".rstrip()
                + f" (granica z {rule['key']}), wtedy przejdzie do kolejnego kroku.",
                "brzegowy",
                "confirmed",
                [rule["key"]],
                0.8,
                f"Wartość graniczna z {rule['key']} musi być akceptowana.",
            )
    if "niedostęp" not in existing and "błąd" not in existing:
        add(
            f"Gdy zapisanie danych się nie powiedzie (błąd techniczny), wtedy {role} zobaczy komunikat o błędzie "
            "i może wrócić do wniosku później bez utraty wpisanych danych.",
            "negatywny",
            "assumption",
            [],
            0.55,
            "Typowa obsługa błędu — nikt jej nie potwierdził, do ustalenia z biznesem.",
        )
    return out[:5]


def _draft(meta: dict) -> dict:
    lines = [_BULLET.sub("", ln).strip() for ln in (meta.get("sketch") or "").splitlines()]
    lines = [ln for ln in lines if ln]
    if not lines:
        return _empty()
    title = lines[0].rstrip(".:")[:90]
    rest = lines[1:]
    role_match = next((m for ln in lines if (m := _SKETCH_ROLE.search(ln))), None)
    role = role_match.group(1).capitalize() if role_match else None
    goal = next((ln.rstrip(".") for ln in rest if re.search(r"(?<!\w)(chce|chcę|ma móc|może)(?!\w)", ln, re.I)), None)
    if goal:
        goal = re.sub(r"^.*?(?<!\w)(chce|chcę|ma móc|może)\s+", "", goal, flags=re.I)
    benefit = next((ln for ln in rest if _SKETCH_BENEFIT.search(ln)), None)
    if benefit:
        benefit = re.split(r"(?<!\w)(?:aby|żeby|bo|ponieważ|dzięki)\s+", benefit, maxsplit=1, flags=re.I)[-1].rstrip(
            "."
        )
    criteria_lines = [ln for ln in rest if _SKETCH_CRITERION.search(ln) and ln != benefit]
    context = [ln for ln in rest if ln not in criteria_lines and not _SKETCH_BENEFIT.search(ln)]
    keys = {x["key"] for x in meta.get("library", [])}
    criteria = []
    for ln in criteria_lines:
        refs = [k for k in keys if k in ln]
        criteria.append(
            {"text": ln.rstrip(".") + ".", "kind": "z_reguly" if refs else "pozytywny",
             "status": "confirmed" if refs else "assumption", "source_refs": refs, "confidence": 0.6,
             "rationale": "Wprost ze szkicu." if refs else "Ze szkicu, bez potwierdzenia w bibliotece."}
        )  # fmt: skip
    sections = []
    for name in meta.get("sections") or ["Kontekst"]:
        text = " ".join(context) if name.lower() in ("kontekst", "opis", "tło") and context else None
        sections.append({"name": name, "text": text})
    missing = [f"Szkic nie opisuje sekcji „{s['name']}”." for s in sections if not s["text"]]
    if not role:
        missing.append("Nie wiadomo, kto korzysta z funkcji (rola).")
    if not benefit:
        missing.append("Nie wiadomo, jaką wartość daje funkcja (korzyść).")
    return {"title": title, "role": role, "goal": goal, "benefit": benefit, "sections": sections,
            "criteria": criteria, "missing": missing}  # fmt: skip
