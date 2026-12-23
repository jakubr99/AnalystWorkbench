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
    if mode == "story_rule_update":
        return _update(meta)
    if mode == "story_questions":
        return _questions(meta)
    if mode == "story_test_scenarios":
        return _scenarios(meta)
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


# ---------------------------------------------------------------- iteracja 17 (ADR-33)

_WORD = re.compile(r"[A-Za-zĄĆĘŁŃÓŚŹŻąćęłńóśźż]{3,}")
_STOP = {
    "jest",
    "przez",
    "oraz",
    "który",
    "która",
    "które",
    "jako",
    "chcę",
    "aby",
    "dla",
    "się",
    "lub",
    "albo",
    "przy",
    "jeśli",
    "jeżeli",
    "wnioskodawca",
    "system",
    "wniosku",
    "wniosek",
    "tylko",
    "może",
}
# Liczba z separatorem tysięcy i jednostką — „60 000 zł” to jedna wartość, a nie „60” i „000”.
_NUM = re.compile(r"\d{1,3}(?:[ \u00a0]\d{3})+(?:\s*zł)?|\d+(?:[,.]\d+)?\s*%?(?:\s*zł)?")
_NEGATIVE_CUE = re.compile(r"(?<!\w)(nie|bez|błęd\w*|odrzuc\w*|brak\w*)(?!\w)", re.IGNORECASE)
_LIMIT_CUE = re.compile(r"(?<!\w)(od|do|maks\w*|min\w*|limit\w*|próg\w*|tylko|co najmniej)(?!\w)|\d", re.IGNORECASE)


def _stems(text: str) -> set[str]:
    return {w.lower()[:5] for w in _WORD.findall(text or "") if w.lower() not in _STOP}


def _values(text: str) -> list[str]:
    return list(dict.fromkeys(n.strip() for n in _NUM.findall(text)))


def _update(meta: dict) -> dict:
    criteria = meta.get("criteria", [])
    fixes, new, touched = [], [], []
    for ch in meta.get("changes", []):
        before = f"{ch.get('title_before') or ''} {ch.get('body_before') or ''}"
        after = f"{ch.get('title_after') or ''} {ch.get('body_after') or ''}"
        old, new_values = _values(before), _values(after)
        # Nowa wartość z tytułu ma pierwszeństwo: w treści bywają daty i numery, które nie są wartością reguły.
        added = [n for n in _values(ch.get("title_after") or "") if n not in old] or [
            n for n in new_values if n not in old
        ]
        removed = [n for n in old if n not in new_values]
        # Kryterium ze starą wartością reguły (np. „do 50 000 zł”) — jednoznaczna zamiana na nową.
        swap = next(((i, r) for i, c in enumerate(criteria, 1) for r in removed if r in _values(c)), None)
        if swap and len(added) == 1:
            i, value = swap
            touched.append(ch["key"])
            fixes.append(
                {
                    "index": i,
                    "before": criteria[i - 1],
                    "after": criteria[i - 1].replace(value, added[0]),
                    "rationale": f"{ch['key']} podaje teraz wartość {added[0]} zamiast {value}.",
                }
            )
            continue
        stems = _stems(ch.get("title_after") or "")
        hit = next((i for i, c in enumerate(criteria, 1) if ch["key"] in c or len(stems & _stems(c)) >= 2), None)
        if hit is None:
            continue
        touched.append(ch["key"])
        crit = criteria[hit - 1].rstrip(".")
        if added:
            fixes.append(
                {
                    "index": hit,
                    "before": criteria[hit - 1],
                    "after": f"{crit} — zgodnie z {ch['key']} ({', '.join(dict.fromkeys(added))}).",
                    "rationale": f"{ch['key']} podaje teraz wartość: {', '.join(dict.fromkeys(added))}.",
                }
            )
        else:
            new.append(
                {
                    "text": f"[DO USTALENIA: jak nowa treść {ch['key']} zmienia kryterium „{crit[:80]}”]",
                    "kind": "z_reguly",
                    "status": "open",
                    "source_refs": [ch["key"]],
                    "confidence": 0.4,
                    "rationale": f"Treść {ch['key']} zmieniła się bez nowej wartości — do sprawdzenia.",
                }
            )
    if not touched:
        keys = ", ".join(c["key"] for c in meta.get("changes", [])) or "elementu"
        return {
            "verdict": "no_impact",
            "rationale": f"Kryteria storki nie korzystają ze zmienionej treści {keys}.",
            "fixes": [],
            "criteria": [],
        }
    return {
        "verdict": "impact",
        "rationale": f"Zmiana {', '.join(touched)} dotyczy kryteriów storki.",
        "fixes": fixes,
        "criteria": new,
    }


def _questions(meta: dict) -> dict:
    criteria = meta.get("criteria", [])
    full = " ".join([meta.get("title", ""), meta.get("text", ""), *criteria])
    step = meta.get("step") or "tym kroku"
    role = _role(meta)
    out: list[dict] = []

    def ask(text: str, who: list[str], priority: str, area: str, why: str, criterion: int | None = None) -> None:
        out.append(
            {
                "text": text,
                "addressees": who,
                "priority": priority,
                "criterion": criterion,
                "rationale": why,
                "checklist_area": area,
            }
        )

    if meta.get("question_mode") == "compliance":
        if re.search(r"zgod|oświadcz", full, re.I):
            ask(
                "Które zgody i oświadczenia w tej storce wymagają potwierdzenia z Compliance i czy każdy "
                "wnioskodawca składa je osobno?",
                ["Compliance", "Prawny"],
                "krytyczny",
                "zgody",
                "Storka zbiera zgody — ich zakres wymaga potwierdzenia, aplikacja nie przesądza przepisów.",
            )
        if re.search(r"dane osobow|PESEL|dochod|kontakt|zobowiąz", full, re.I):
            ask(
                "Jakie dane osobowe zbiera ta storka i jaki okres ich przechowywania potwierdzi Prawny?",
                ["Prawny"],
                "wysoki",
                "dane osobowe",
                "Storka przetwarza dane osobowe wnioskodawców.",
            )
        if re.search(r"umow|RRSO|harmonogram|koszt|opłat", full, re.I):
            ask(
                "Jakie informacje muszą zobaczyć kredytobiorcy przed podpisaniem i czy ich zakres potwierdzi "
                "Compliance?",
                ["Compliance"],
                "wysoki",
                "obowiązki informacyjne",
                "Storka dotyczy umowy lub kosztów kredytu.",
            )
        if not out:
            ask(
                "Czy ta storka dotyka obszarów wymagających potwierdzenia z Compliance (np. obowiązki informacyjne, "
                "przechowywanie danych)?",
                ["Compliance"],
                "sredni",
                "przegląd ogólny",
                "Tryb symulacji: ogólne pytanie kontrolne, bez rozpoznanego obszaru.",
            )
        return {"questions": out[:3], "assumptions": ["Tryb symulacji: pytania z wzorców, bez modelu."]}
    if not any(_NEGATIVE_CUE.search(c) for c in criteria):
        ask(
            f"Co ma się stać, gdy {role} poda niepełne albo błędne dane w kroku {step}?",
            ["Biznes/Produkt"],
            "wysoki",
            "scenariusze negatywne",
            "Kryteria nie opisują ścieżki błędu.",
        )
    if hit := next((i for i, c in enumerate(criteria, 1) if _LIMIT_CUE.search(c)), None):
        ask(
            "Kto ustala wartości graniczne użyte w tej storce i jak często mogą się zmieniać?",
            ["Ryzyko", "Biznes/Produkt"],
            "sredni",
            "parametry",
            f"Kryterium {hit} zawiera limit lub zakres.",
            hit,
        )
    if re.search(r"szkic|wróci|zapis", full, re.I):
        ask(
            "Jak długo niedokończony wniosek ma być dostępny do powrotu i co dzieje się z nim potem?",
            ["Biznes/Produkt", "Operacje"],
            "sredni",
            "cykl życia danych",
            "Storka mówi o zapisie lub powrocie.",
        )
    if re.search(r"doradc|kolejk|potwierdz", full, re.I):
        ask(
            "Kto i w jakim czasie obsługuje wniosek po tym kroku?",
            ["Operacje"],
            "sredni",
            "obsługa i SLA",
            "Storka przekazuje wniosek dalej, ale nie mówi, w jakim czasie.",
        )
    if not out:
        ask(
            f"Czy w kroku {step} są wyjątki od standardowej ścieżki, które storka powinna obsłużyć?",
            ["Biznes/Produkt"],
            "niski",
            "wyjątki",
            "Tryb symulacji: pytanie kontrolne.",
        )
    return {"questions": out[:4], "assumptions": ["Tryb symulacji: pytania z wzorców, bez modelu."]}


def _scenarios(meta: dict) -> dict:
    criteria = meta.get("criteria", [])
    role = _role(meta)
    step = meta.get("step") or "storki"
    scenarios, open_points = [], []
    for i, c in enumerate(criteria, 1):
        crit = c.rstrip(".")
        scenarios.append(
            {
                "title": f"K{i}: {crit[:70]}",
                "kind": "pozytywny",
                "criteria_refs": [i],
                "given": f"{role} jest w kroku {step} i ma poprawne dane",
                "when": "wykonuje działanie opisane w kryterium",
                "then": crit,
            }
        )
        if _LIMIT_CUE.search(c) or _NEGATIVE_CUE.search(c):
            scenarios.append(
                {
                    "title": f"K{i}: poza warunkiem — {crit[:55]}",
                    "kind": "negatywny",
                    "criteria_refs": [i],
                    "given": f"{role} ma dane niespełniające warunku z K{i}",
                    "when": "próbuje przejść dalej",
                    "then": "nie przechodzi dalej i widzi komunikat [DO USTALENIA: treść komunikatu]",
                }
            )
            open_points.append(f"K{i}: treść komunikatu przy niespełnionym warunku.")
    return {"scenarios": scenarios[:12], "open_points": open_points}
