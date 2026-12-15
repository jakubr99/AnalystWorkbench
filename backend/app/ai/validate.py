"""Walidacja wyniku modelu — skrypt (ADR-15). Model proponuje, kod sprawdza.

1. Zgodność ze schematem skilla (Pydantic) — przy błędzie jedno ponowienie z opisem błędów.
2. Każdy cytat musi istnieć w fragmencie o podanym identyfikatorze (po normalizacji białych znaków, wielkości liter
   i cudzysłowów). Zmyślony cytat jest usuwany; propozycja bez żadnego poprawnego cytatu jest odrzucana (`dropped`).
3. Kod kroku musi istnieć w procesie — inaczej krok pusty („do przypisania”).
4. Aktualizacja wskazuje istniejący artefakt; pytanie — storkę z kontekstu albo propozycję storki z tego wyniku.
"""

import re
import unicodedata
from dataclasses import dataclass, field
from typing import Literal

from pydantic import BaseModel, Field, ValidationError

from app.ai.context import ExtractionContext
from app.models import ArtifactType
from app.models.enums import QUESTION_ADDRESSEES


class Citation(BaseModel):
    fragment: str
    quote: str


class Question(BaseModel):
    text: str = Field(min_length=3)
    addressees: list[str] = []
    priority: Literal["krytyczny", "wysoki", "sredni", "niski"] = "sredni"


class ProposalIn(BaseModel):
    ref: str = Field(min_length=1, max_length=20)
    kind: Literal["new_artifact", "update_artifact", "new_question"]
    artifact_type: Literal["story", "rule", "term", "nfr", "decision"] | None = None
    target_key: str | None = None
    story_ref: str | None = None
    step: str | None = None
    title: str = Field(min_length=1, max_length=500)
    body: str | None = None
    acceptance_criteria: list[str] = []
    question: Question | None = None
    rationale: str = ""
    citations: list[Citation] = []
    confidence: float = 0.5


class ExtractionOut(BaseModel):
    proposals: list[ProposalIn]
    not_extracted: list[str] = []
    assumptions: list[str] = []


@dataclass
class Checked:
    proposal: ProposalIn
    citations: list[tuple[int, str]]  # (seq fragmentu, cytat)
    step_code: str | None


@dataclass
class ValidationResult:
    accepted: list[Checked] = field(default_factory=list)
    dropped: list[dict] = field(default_factory=list)  # {ref, title, reason}
    not_extracted: list[str] = field(default_factory=list)
    assumptions: list[str] = field(default_factory=list)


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


def check(out: ExtractionOut, masked: dict[int, str], ctx: ExtractionContext) -> ValidationResult:
    result = ValidationResult(not_extracted=out.not_extracted, assumptions=out.assumptions)
    normalized = {seq: normalize(t) for seq, t in masked.items()}
    seen_refs: set[str] = set()
    story_refs = {p.ref for p in out.proposals if p.kind == "new_artifact" and p.artifact_type == "story"}

    def drop(p: ProposalIn, reason: str) -> None:
        result.dropped.append({"ref": p.ref, "title": p.title[:200], "reason": reason})

    for p in out.proposals:
        if p.ref in seen_refs:
            drop(p, "powtórzony identyfikator propozycji")
            continue
        seen_refs.add(p.ref)
        good: list[tuple[int, str]] = []
        for c in p.citations:
            seq = _fragment_seq(c.fragment)
            quote = normalize(c.quote)
            if seq in normalized and len(quote) >= 8 and quote in normalized[seq]:
                good.append((seq, c.quote.strip()))
        if not good:
            drop(p, "brak cytatu, który występuje w źródle")
            continue
        if p.kind in ("new_artifact", "update_artifact") and p.artifact_type is None:
            drop(p, "nie wskazano typu elementu")
            continue
        if p.kind == "update_artifact":
            target = ctx.artifacts.get((p.target_key or "").strip())
            if target is None:
                drop(p, f"aktualizacja nieistniejącego artefaktu {p.target_key or '—'}")
                continue
            if target.type != ArtifactType(p.artifact_type):
                p.artifact_type = target.type.value  # typ celu ma pierwszeństwo
        if p.kind == "new_question":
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
        p.confidence = min(1.0, max(0.0, p.confidence))
        result.accepted.append(Checked(p, good, step if step in ctx.steps else None))
    return result
