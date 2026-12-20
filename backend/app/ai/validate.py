"""Walidacja wyniku modelu — skrypt (ADR-15). Model proponuje, kod sprawdza.

1. Zgodność ze schematem skilla (Pydantic) — przy błędzie jedno ponowienie z opisem błędów.
2. Każdy cytat musi istnieć w fragmencie o podanym identyfikatorze (po normalizacji białych znaków, wielkości liter
   i cudzysłowów). Zmyślony cytat jest usuwany; propozycja bez żadnego poprawnego cytatu jest odrzucana (`dropped`).
3. Kod kroku musi istnieć w procesie — inaczej krok pusty („do przypisania”).
4. Aktualizacja wskazuje istniejący artefakt; pytanie — storkę z kontekstu albo propozycję storki z tego wyniku.
5. Status ustalenia (ADR-24): pomysł odrzucony w rozmowie nie staje się propozycją; reguła lub decyzja, która nie jest
   potwierdzona (propozycja, założenie, sprawa otwarta), zamienia się w pytanie do biznesu.
6. Każde kryterium akceptacji ma własny cytat — kryterium bez cytatu w źródle jest usuwane (i pokazane analitykowi).
7. Aktualizacja to zmiany, nie pełna treść: dodane i zastąpione kryteria + usunięte wprost (z cytatem); kryteria,
   o których nie rozmawiano, zostają. Storka powyżej progu kryteriów dostaje ostrzeżenie „sprawdź, czy ma jeden cel”
   (liczba to sygnał, nie reguła podziału).
8. Nowy element, przy którym model wskazał istniejące wymaganie spoza kontekstu (`existing_hint`), dostaje ostrzeżenie.
9. Sprawy otwarte bez pytania: fragmenty ze znacznikiem sprawy otwartej („zapisuję jako otwarte”, „do ustalenia”,
   „wymaga analizy”…), których nie cytuje żadna propozycja ani przebieg ustaleń (także fragment sąsiedni) i nie
   wymienia `not_extracted`,
   trafiają do listy „możliwe pominięte sprawy otwarte” — do przejrzenia przez analityka.
"""

import re
import unicodedata
from dataclasses import dataclass, field
from typing import Any, Literal

from pydantic import BaseModel, Field, ValidationError, field_validator

from app.ai.context import ExtractionContext
from app.models import ArtifactType
from app.models.enums import FINDING_STATUS_LABEL_PL, QUESTION_ADDRESSEES

FindingStatus = Literal["confirmed", "proposed", "assumption", "open", "rejected"]
UNCONFIRMED = ("proposed", "assumption", "open")
# Typy, które z definicji są ustaleniem — niepotwierdzone stają się pytaniem do biznesu.
CONFIRMED_ONLY_TYPES = ("rule", "decision")


class Citation(BaseModel):
    fragment: str
    quote: str


class Question(BaseModel):
    text: str = Field(min_length=3)
    addressees: list[str] = []
    priority: Literal["krytyczny", "wysoki", "sredni", "niski"] = "sredni"


class Criterion(BaseModel):
    text: str = Field(min_length=1)
    fragment: str | None = None
    quote: str | None = None
    replaces: str | None = None  # aktualizacja: dosłowna treść zastępowanego kryterium


class RemovedCriterion(BaseModel):
    text: str = Field(min_length=1)
    fragment: str | None = None
    quote: str | None = None


def _criteria(value: Any) -> Any:
    """Starszy format (lista tekstów) → kryteria bez cytatu; walidacja i tak je usunie, ale wynik się wczyta."""
    if isinstance(value, list):
        return [{"text": v} if isinstance(v, str) else v for v in value]
    return value


class ProposalIn(BaseModel):
    ref: str = Field(min_length=1, max_length=20)
    kind: Literal["new_artifact", "update_artifact", "new_question"]
    artifact_type: Literal["story", "rule", "term", "nfr", "decision"] | None = None
    target_key: str | None = None
    story_ref: str | None = None
    existing_hint: str | None = None
    step: str | None = None
    status: FindingStatus = "proposed"
    title: str = Field(min_length=1, max_length=500)
    body: str | None = None
    acceptance_criteria: list[Criterion] = []
    removed_criteria: list[RemovedCriterion] = []
    question: Question | None = None
    rationale: str = ""
    citations: list[Citation] = []
    confidence: float = 0.5

    _criteria_in = field_validator("acceptance_criteria", mode="before")(_criteria)


class DecisionEntry(BaseModel):
    topic: str = Field(min_length=1)
    statement: str = Field(min_length=1)
    status: FindingStatus = "proposed"
    final: bool = True
    fragment: str | None = None
    quote: str | None = None


class ExtractionOut(BaseModel):
    decision_log: list[DecisionEntry] = []
    proposals: list[ProposalIn]
    not_extracted: list[str] = []
    assumptions: list[str] = []


@dataclass
class CheckedCriterion:
    text: str
    seq: int
    quote: str
    replaces: str | None = None  # treść zastąpionego kryterium celu (dokładnie jak w celu)


@dataclass
class Checked:
    proposal: ProposalIn
    citations: list[tuple[int, str]]  # (seq fragmentu, cytat)
    step_code: str | None
    criteria: list[CheckedCriterion] = field(default_factory=list)  # z cytatem; przy aktualizacji — tylko zmiany
    removed: list[CheckedCriterion] = field(default_factory=list)  # aktualizacja: usuwane kryteria celu
    merged: list[str] | None = None  # aktualizacja storki: pełna lista kryteriów po zmianie (None = bez zmian)
    criteria_dropped: list[dict] = field(default_factory=list)  # {text, reason}
    warnings: list[str] = field(default_factory=list)
    converted_from: dict | None = None  # reguła/decyzja zamieniona na pytanie


@dataclass
class ValidationResult:
    accepted: list[Checked] = field(default_factory=list)
    dropped: list[dict] = field(default_factory=list)  # {ref, title, reason}
    not_extracted: list[str] = field(default_factory=list)
    assumptions: list[str] = field(default_factory=list)
    decision_log: list[dict] = field(default_factory=list)  # {topic, statement, status, final, seq, quote}
    decision_log_dropped: int = 0
    open_uncovered: list[dict] = field(default_factory=list)  # {seq, text} — możliwe pominięte sprawy otwarte


def parse_output(content: dict | None) -> tuple[ExtractionOut | None, str | None]:
    """Wynik zgodny ze schematem albo opis błędów (do ponowienia zapytania)."""
    if content is None:
        return None, "Odpowiedź nie jest poprawnym JSON."
    try:
        return ExtractionOut.model_validate(content), None
    except ValidationError as exc:
        errors = "; ".join(f"{'.'.join(str(p) for p in e['loc'])}: {e['msg']}" for e in exc.errors()[:10])
        return None, f"Wynik niezgodny ze schematem: {errors}"


_QUOTES = str.maketrans(
    {"„": '"', "”": '"', "“": '"', "«": '"', "»": '"', "’": "'", "‘": "'", "…": "...", "–": "-", "—": "-"}
)


def normalize(text: str) -> str:
    text = unicodedata.normalize("NFC", text).translate(_QUOTES).lower()
    text = re.sub(r"\s+", " ", text)
    return text.strip(" .,;:!?\"'")


def _fragment_seq(ref: str) -> int | None:
    m = re.fullmatch(r"\s*F-?0*(\d+)\s*", ref, re.IGNORECASE)
    return int(m.group(1)) if m else None


def _cited(fragment: str | None, quote: str | None, normalized: dict[int, str]) -> int | None:
    """Numer fragmentu, jeśli cytat dosłownie w nim występuje (po normalizacji)."""
    seq = _fragment_seq(fragment or "")
    q = normalize(quote or "")
    if seq in normalized and len(q) >= 8 and q in normalized[seq]:
        return seq
    return None


def _to_question(p: ProposalIn, checked_warnings: list[str]) -> dict:
    """Niepotwierdzona reguła lub decyzja → pytanie do biznesu (treść zostaje w uzasadnieniu)."""
    converted = {"kind": p.kind, "artifact_type": p.artifact_type, "target_key": p.target_key, "status": p.status}
    label = FINDING_STATUS_LABEL_PL[p.status]
    text = p.question.text if p.question else f"Czy potwierdzić: {p.title.rstrip('.')}?"
    p.question = Question(text=text, addressees=p.question.addressees if p.question else [], priority="wysoki")
    if p.body:
        p.rationale = f"{p.rationale} Proponowana treść: {p.body}".strip()
    p.kind, p.artifact_type, p.target_key, p.body = "new_question", None, None, None
    p.acceptance_criteria, p.removed_criteria = [], []
    checked_warnings.append(
        f"Zamieniono na pytanie do biznesu: ustalenie ma status „{label}”, więc nie może jeszcze być "
        f"{'regułą' if converted['artifact_type'] == 'rule' else 'decyzją'}."
    )
    return converted


def check(
    out: ExtractionOut,
    masked: dict[int, str],
    ctx: ExtractionContext,
    *,
    max_criteria: int = 7,
) -> ValidationResult:
    result = ValidationResult(not_extracted=out.not_extracted, assumptions=out.assumptions)
    normalized = {seq: normalize(t) for seq, t in masked.items()}
    seen_refs: set[str] = set()
    story_refs = {p.ref for p in out.proposals if p.kind == "new_artifact" and p.artifact_type == "story"}

    for entry in out.decision_log:
        seq = _cited(entry.fragment, entry.quote, normalized)
        if seq is None:
            result.decision_log_dropped += 1
            continue
        result.decision_log.append(
            {
                "topic": entry.topic.strip(),
                "statement": entry.statement.strip(),
                "status": entry.status,
                "final": entry.final,
                "seq": seq,
                "quote": (entry.quote or "").strip(),
            }
        )

    def drop(p: ProposalIn, reason: str) -> None:
        result.dropped.append({"ref": p.ref, "title": p.title[:200], "reason": reason})

    for p in out.proposals:
        if p.ref in seen_refs:
            drop(p, "powtórzony identyfikator propozycji")
            continue
        seen_refs.add(p.ref)
        if p.status == "rejected":
            drop(p, "pomysł odrzucony w rozmowie — zostaje tylko w przebiegu ustaleń")
            continue
        good: list[tuple[int, str]] = []
        for c in p.citations:
            seq = _cited(c.fragment, c.quote, normalized)
            if seq is not None:
                good.append((seq, c.quote.strip()))
        if not good:
            drop(p, "brak cytatu, który występuje w źródle")
            continue
        if p.kind in ("new_artifact", "update_artifact") and p.artifact_type is None:
            drop(p, "nie wskazano typu elementu")
            continue
        target = None
        if p.kind == "update_artifact":
            target = ctx.artifacts.get((p.target_key or "").strip())
            if target is None:
                drop(p, f"aktualizacja nieistniejącego artefaktu {p.target_key or '—'}")
                continue
            if target.type != ArtifactType(p.artifact_type):
                p.artifact_type = target.type.value  # typ celu ma pierwszeństwo
        checked = Checked(p, good, None)

        if p.kind != "new_question" and p.artifact_type in CONFIRMED_ONLY_TYPES and p.status in UNCONFIRMED:
            checked.converted_from = _to_question(p, checked.warnings)
            target = None

        if p.kind != "new_question":
            _check_criteria(checked, normalized, ctx, target)
            if (
                target is not None
                and checked.merged is None
                and not (p.body or "").strip()
                and normalize(p.title) == normalize(target.title)
            ):
                drop(p, "aktualizacja bez zmian — treść i kryteria jak w obecnej wersji")
                continue
            count = len(checked.merged) if checked.merged is not None else len(checked.criteria)
            if p.artifact_type == "story" and count > max_criteria:
                checked.warnings.append(
                    f"Storka ma {count} kryteriów (sygnał od {max_criteria + 1}) — sprawdź, czy ma jeden cel. Dziel "
                    "według celu i możliwości osobnego dostarczenia, nie według liczby kryteriów."
                )
            if p.status in UNCONFIRMED:
                checked.warnings.append(
                    f"Ustalenie ma status „{FINDING_STATUS_LABEL_PL[p.status]}” — przed akceptacją potwierdź je z "
                    "biznesem albo dodaj pytanie o brakujące parametry."
                )

        hint = (p.existing_hint or "").strip()
        p.existing_hint = hint[:300] if hint and p.kind == "new_artifact" else None
        if p.existing_hint:
            checked.warnings.append(
                f"Rozmowa wskazuje istniejący element („{p.existing_hint}”), którego nie było w kontekście — sprawdź, "
                "czy zamiast nowego elementu nie zaktualizować istniejącego."
            )

        if p.kind == "new_question":
            if p.status == "confirmed":
                p.status = "open"  # pytanie z definicji dotyczy sprawy nierozstrzygniętej
            if p.question is None:
                p.question = Question(text=p.title)
            ref = (p.story_ref or "").strip()
            if (
                ref
                and ref not in story_refs
                and (ref not in ctx.artifacts or ctx.artifacts[ref].type != ArtifactType.story)
            ):
                p.story_ref = None  # storka do wskazania przy akceptacji
            p.question.addressees = [a for a in p.question.addressees if a in QUESTION_ADDRESSEES]
        step = (p.step or "").strip().upper() or None
        checked.step_code = step if step in ctx.steps else None
        p.confidence = min(1.0, max(0.0, p.confidence))
        result.accepted.append(checked)
    result.open_uncovered = open_uncovered(masked, result)
    return result


# Znaczniki sprawy, którą uczestnicy wprost zostawili otwartą (ADR-24, pakiet A). Celowo wąskie — lepiej przeoczyć
# niż zasypać analityka podpowiedziami.
_OPEN = re.compile(
    r"(pozostaj\w* otwart|jako otwart|pytanie otwarte|wymaga\w* analizy|do ustalenia|do doprecyzowania|"
    r"do uzgodnienia|do zatwierdzenia|do zaprojektowania|nie wiem, czy technicz)",
    re.IGNORECASE,
)
_FRAGMENT_IN_TEXT = re.compile(r"\bF-?0*(\d+)\b", re.IGNORECASE)


def open_uncovered(masked: dict[int, str], result: ValidationResult, *, window: int = 1) -> list[dict]:
    """Fragmenty ze znacznikiem sprawy otwartej, do których nie odwołuje się żadna przyjęta propozycja (cytat lub
    kryterium), wpis przebiegu ustaleń (także we fragmencie sąsiednim) ani wpis `not_extracted`. To podpowiedź,
    nie błąd: skrypt nie rozumie rozmowy, wskazuje tylko miejsca do przejrzenia."""
    covered: set[int] = {e["seq"] for e in result.decision_log}
    for c in result.accepted:
        covered.update(seq for seq, _ in c.citations)
        covered.update(cr.seq for cr in c.criteria)
    for note in result.not_extracted:
        covered.update(int(m) for m in _FRAGMENT_IN_TEXT.findall(note))
    out = []
    for seq in sorted(masked):
        text = masked[seq]
        if not _OPEN.search(text):
            continue
        if any(seq + d in covered for d in range(-window, window + 1)):
            continue
        out.append({"seq": seq, "text": text.strip()[:300]})
    return out


def _check_criteria(checked: Checked, normalized: dict[int, str], ctx: ExtractionContext, target) -> None:
    """Kryteria z cytatem; przy aktualizacji storki — scalenie z obecnymi kryteriami celu."""
    p = checked.proposal
    existing = ctx.criteria.get(target.key, []) if target is not None else []
    by_norm = {normalize(c): c for c in existing}
    for c in p.acceptance_criteria:
        seq = _cited(c.fragment, c.quote, normalized)
        if seq is None:
            checked.criteria_dropped.append({"text": c.text.strip(), "reason": "brak cytatu, który występuje w źródle"})
            continue
        replaces = None
        if target is not None and c.replaces:
            replaces = by_norm.get(normalize(c.replaces))
            if replaces is None:
                checked.warnings.append(
                    f"Nie znaleziono kryterium do zastąpienia („{c.replaces.strip()[:80]}”) — nowe kryterium dodano."
                )
        checked.criteria.append(CheckedCriterion(c.text.strip(), seq, (c.quote or "").strip(), replaces))
    for r in p.removed_criteria if target is not None else []:
        original = by_norm.get(normalize(r.text))
        seq = _cited(r.fragment, r.quote, normalized)
        if original is None:
            checked.criteria_dropped.append({"text": r.text.strip(), "reason": "usunięcie kryterium, którego nie ma"})
        elif seq is None:
            checked.criteria_dropped.append(
                {"text": r.text.strip(), "reason": "usunięcie bez cytatu w źródle — kryterium zostaje"}
            )
        else:
            checked.removed.append(CheckedCriterion(original, seq, (r.quote or "").strip()))
    if p.acceptance_criteria and not checked.criteria and target is None:
        checked.warnings.append("Żadne kryterium nie miało cytatu w źródle — uzupełnij kryteria przed akceptacją.")
    if target is None or p.artifact_type != "story":
        return
    if not checked.criteria and not checked.removed:
        return
    replaced = {c.replaces: c.text for c in checked.criteria if c.replaces}
    removed = {c.text for c in checked.removed}
    merged = [replaced.get(c, c) for c in existing if c not in removed]
    merged += [c.text for c in checked.criteria if not c.replaces]
    checked.merged = merged
