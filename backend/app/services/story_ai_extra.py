"""Operacje AI na jednej storce z iteracji 17 (ADR-33) — w potoku asystenta z `story_ai.py` (ADR-25).

- **Dostosuj do zmiany** (`story_rule_update`, uwaga 88): storka „Do aktualizacji” + treść zmienionego elementu
  przed i po zmianie → werdykt „bez wpływu” albo propozycje zmian kryteriów do szkicu (jak w ADR-25).
- **Zaproponuj pytania** (`story_questions`, tryby `gaps` i `compliance`): pytania do biznesu dla storki jako
  propozycje `new_question` w skrzynce (Z17-5). Skrypt odrzuca duplikaty i pytania, które przesądzają przepisy.
- **Scenariusze testowe** (`story_test_scenarios`): raport z kryteriów; nie zmienia storki (bez nowej wersji).

Ten moduł buduje wejście i sprawdza wynik; kolejka, limit, pamięć wyników i zapis są wspólne w `story_ai.py`.
"""

import re
from typing import TYPE_CHECKING, Literal

from fastapi import HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Artifact, ArtifactVersion, Relation, RelationStatus, StoryQuestion
from app.models.enums import QUESTION_ADDRESSEES
from app.services.graph import _analyze
from app.services.story_assist import to_text

if TYPE_CHECKING:
    from app.services.story_ai import Draft, Outcome, Prepared

MAX_FIXES = 6
MAX_UPDATE_CRITERIA = 3
MAX_QUESTIONS = 5
MAX_SCENARIOS = 12
QUESTION_MODES = ("gaps", "compliance")
COMPLIANCE_ADDRESSEES = ("Compliance", "Prawny", "Bezpieczeństwo", "Ryzyko")
PRIORITIES = ("krytyczny", "wysoki", "sredni", "niski")
# Pytanie nie może przesądzać treści przepisu (zasada projektu): artykuł, paragraf, dziennik ustaw, rekomendacja X.
_LEGAL_CLAIM = re.compile(
    r"(?i:(?<!\w)art\.\s*\d|§\s*\d|dz\.\s*u\.|(?<!\w)ustaw\w*\s+z\s+dnia)|(?<!\w)[Rr]ekomendacj\w*\s+[A-Z](?!\w)"
)
_BODY_LIMIT = 700

# ---------------------------------------------------------------- wejście


def changes_for(session: Session, artifact: Artifact) -> list[dict]:
    """Zmienione elementy, od których storka zależy: treść z chwili powiązania i bieżąca (do porównania)."""
    rows = session.execute(
        select(Relation, Artifact)
        .join(Artifact, Artifact.id == Relation.target_id)
        .where(Relation.source_id == artifact.id, Relation.status == RelationStatus.suspect)
        .order_by(Artifact.key)
    ).all()
    out = []
    for rel, target in rows:
        versions = {
            v.version: v
            for v in session.scalars(
                select(ArtifactVersion).where(
                    ArtifactVersion.artifact_id == target.id,
                    ArtifactVersion.version.in_([rel.target_version_at_link, target.current_version]),
                )
            )
        }
        before, after = versions.get(rel.target_version_at_link), versions.get(target.current_version)
        out.append(
            {
                "key": target.key,
                "type": target.type.value,
                "relation": rel.type.value,
                "from_version": rel.target_version_at_link,
                "to_version": target.current_version,
                "title_before": before.title if before else None,
                "title_after": after.title if after else target.title,
                "body_before": _clip(to_text(before.body) if before else ""),
                "body_after": _clip(to_text(after.body) if after else ""),
            }
        )
    return out


def _clip(text: str) -> str:
    return text if len(text) <= _BODY_LIMIT else text[: _BODY_LIMIT - 1].rstrip() + "…"


def story_questions(session: Session, artifact: Artifact | None) -> list[str]:
    if artifact is None:
        return []
    return list(
        session.scalars(
            select(StoryQuestion.text).where(StoryQuestion.artifact_id == artifact.id).order_by(StoryQuestion.number)
        )
    )


def require_input(kind_value: str, draft: "Draft", artifact: Artifact | None) -> None:
    """Bramka skryptowa (O-2) dla operacji iteracji 17 — komunikat po polsku zamiast zapytania do modelu."""
    if kind_value in ("story_rule_update", "story_questions") and artifact is None:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT, "Najpierw zapisz storkę — ta akcja działa na zapisanej storce."
        )
    if kind_value == "story_rule_update" and not draft.changes:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT,
            "Storka nie czeka na aktualizację — nic się nie zmieniło w elementach, od których zależy.",
        )
    if kind_value == "story_questions" and draft.mode not in QUESTION_MODES:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "Nieznany tryb pytań (luki albo Compliance).")
    if kind_value == "story_test_scenarios" and not draft.criteria:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT,
            "Storka nie ma kryteriów akceptacji — scenariusze testowe powstają z kryteriów. "
            "Dodaj je albo użyj „Uzupełnij kryteria”.",
        )


def changes_block(changes: list[dict]) -> str:
    lines = []
    for c in changes:
        lines.append(f"Element {c['key']} ({c['type']}, powiązanie {c['relation']}), wersja {c['from_version']} → "
                     f"{c['to_version']}")  # fmt: skip
        lines.append(f"Tytuł przed: {c['title_before'] or '—'}")
        lines.append(f"Tytuł po: {c['title_after'] or '—'}")
        lines.append(f"Treść przed: {c['body_before'] or '—'}")
        lines.append(f"Treść po: {c['body_after'] or '—'}")
        lines.append("")
    return "\n".join(lines).strip()


def instruction(kind_value: str, draft: "Draft", existing: list[str]) -> list[str]:
    """Polecenie dla modelu (po kontekście i storce) — część zależna od rodzaju operacji."""
    if kind_value == "story_rule_update":
        return [
            "Elementy, od których storka zależy, zmieniły się. Oceń, czy storkę trzeba dostosować: werdykt "
            "impact / no_impact, najmniejsze zmiany kryteriów (fixes z numerem kryterium) i ewentualnie nowe kryteria."
        ]
    if kind_value == "story_questions":
        mode_line = f"Tryb: {draft.mode}"
        names = ", ".join(COMPLIANCE_ADDRESSEES if draft.mode == "compliance" else QUESTION_ADDRESSEES)
        asked = "\n".join(f"- {q}" for q in existing) or "- brak"
        what = (
            "obszary tej storki do potwierdzenia z Compliance / Prawnym (bez podawania treści przepisów)"
            if draft.mode == "compliance"
            else "luki w wymaganiach tej storki według checklist dla jej kroku"
        )
        return [
            mode_line,
            f"Pytania już zadane w tej storce (nie powtarzaj):\n{asked}",
            f"Adresaci do wyboru: {names}.",
            f"Zaproponuj najwyżej {MAX_QUESTIONS} pytań do biznesu: {what}.",
        ]
    return [f"Przygotuj scenariusze testowe dla kryteriów akceptacji tej storki (najwyżej {MAX_SCENARIOS})."]


# ---------------------------------------------------------------- wynik modelu


class UpdateFixIn(BaseModel):
    index: int
    before: str = ""
    after: str = Field(min_length=1)
    rationale: str = ""


class UpdateOut(BaseModel):
    verdict: Literal["impact", "no_impact"]
    rationale: str = ""
    fixes: list[UpdateFixIn] = []
    criteria: list[dict] = []


class QuestionIn(BaseModel):
    text: str = Field(min_length=8)
    addressees: list[str] = []
    priority: str = "sredni"
    criterion: int | None = None
    rationale: str = ""
    checklist_area: str = ""


class QuestionsOut(BaseModel):
    questions: list[QuestionIn] = []
    assumptions: list[str] = []


class ScenarioIn(BaseModel):
    title: str = Field(min_length=3)
    kind: Literal["pozytywny", "negatywny", "brzegowy"] = "pozytywny"
    criteria_refs: list[int] = []
    given: str = ""
    when: str = ""
    then: str = ""


class ScenariosOut(BaseModel):
    scenarios: list[ScenarioIn] = []
    open_points: list[str] = []


OUTPUT_MODELS = {"story_rule_update": UpdateOut, "story_questions": QuestionsOut, "story_test_scenarios": ScenariosOut}


def _norm(s: str | None) -> str:
    return re.sub(r"\s+", " ", (s or "").strip().strip(".").lower())


def validate_update(res: UpdateOut, draft: "Draft", p: "Prepared") -> "Outcome":
    from app.services.story_ai import CriterionIn, Outcome, _add_criteria

    out = Outcome()
    changed = [c["key"] for c in p.request.meta.get("changes", [])]
    out.summary = {"verdict": res.verdict, "verdict_rationale": res.rationale.strip(), "changed_keys": changed}
    if res.verdict == "no_impact":
        for fx in res.fixes:
            out.dropped.append({"title": fx.after[:200], "reason": "werdykt „bez wpływu” — zmiana pominięta"})
        out.summary["notice"] = (
            "Model uznał, że zmiana nie dotyczy tej storki. Jeśli się zgadzasz, potwierdź aktualność "
            "z uzasadnieniem jako notatką."
        )
        return out
    masked_crit = p.request.meta["criteria"]
    for fx in res.fixes[:MAX_FIXES]:
        idx = fx.index - 1 if 0 < fx.index <= len(masked_crit) else None
        if idx is None or (fx.before and _norm(fx.before) != _norm(masked_crit[idx])):
            idx = next((i for i, c in enumerate(masked_crit) if fx.before and _norm(c) == _norm(fx.before)), idx)
        if idx is None:
            out.dropped.append({"title": fx.after[:200], "reason": "nie znaleziono poprawianego kryterium"})
            continue
        if _norm(masked_crit[idx]) == _norm(fx.after):
            continue
        out.changes.append(
            {"field": "criterion", "op": "replace", "index": idx, "before": masked_crit[idx],
             "after": fx.after.strip(), "title": f"Kryterium {idx + 1}: {fx.after.strip()[:120]}",
             "finding_status": "confirmed" if changed else None, "source_refs": changed, "kind_label": None,
             "check": None, "rationale": fx.rationale or res.rationale, "warnings": [], "confidence": 0.75}
        )  # fmt: skip
    items = []
    for c in res.criteria:
        try:
            items.append(CriterionIn.model_validate(c))
        except ValueError:
            out.dropped.append({"title": str(c)[:200], "reason": "kryterium niezgodne ze schematem"})
    _add_criteria(items, draft, p, out, MAX_UPDATE_CRITERIA)
    if not out.changes:
        out.summary["notice"] = (
            "Model uznał, że zmiana dotyczy storki, ale nie zaproponował poprawki, która przeszła walidację — "
            "porównaj zmianę z kryteriami ręcznie."
        )
    return out


def _near(a: frozenset[str], b: frozenset[str]) -> bool:
    """Pytania o tę samą kwestię: luźniej niż podobieństwo kryteriów (inne sformułowanie tego samego pytania)."""
    if not a or not b:
        return False
    shared = len(a & b)
    return shared >= 4 and shared / min(len(a), len(b)) >= 0.6


def validate_questions(res: QuestionsOut, draft: "Draft", p: "Prepared", existing: list[str]) -> "Outcome":
    from app.services.story_ai import Outcome

    out = Outcome()
    allowed = COMPLIANCE_ADDRESSEES if draft.mode == "compliance" else tuple(QUESTION_ADDRESSEES)
    seen = [_analyze(q)[0] for q in existing]
    seen_norm = {_norm(q) for q in existing}
    n_crit = len(draft.criteria)
    for q in res.questions:
        text = q.text.strip()
        if not text.endswith("?"):
            text = text.rstrip(".") + "?"
        if _LEGAL_CLAIM.search(text):
            out.dropped.append({"title": text[:200], "reason": "pytanie przesądza treść przepisu (artykuł, "
                                "rekomendacja) — pytamy, czy i jaki wymóg dotyczy storki"})  # fmt: skip
            continue
        words = _analyze(text)[0]
        if _norm(text) in seen_norm or any(_near(words, w) for w in seen):
            out.dropped.append({"title": text[:200], "reason": "takie pytanie już jest w storce"})
            continue
        if len(out.changes) >= MAX_QUESTIONS:
            out.dropped.append({"title": text[:200], "reason": f"ponad limit {MAX_QUESTIONS} pytań"})
            continue
        addressees = [a for a in dict.fromkeys(q.addressees) if a in allowed]
        unknown = [a for a in q.addressees if a not in allowed]
        if not addressees:
            addressees = ["Compliance"] if draft.mode == "compliance" else ["Biznes/Produkt"]
        criterion = q.criterion if q.criterion and 0 < q.criterion <= n_crit else None
        seen.append(words)
        seen_norm.add(_norm(text))
        out.changes.append(
            {"title": text[:200], "question": {"text": text, "addressees": addressees,
             "priority": q.priority if q.priority in PRIORITIES else "sredni"}, "criterion": criterion,
             "rationale": q.rationale, "checklist_area": q.checklist_area, "mode": draft.mode,
             "finding_status": "open",
             "warnings": [f"Pominięto adresatów spoza słownika: {', '.join(unknown)}."] if unknown else [],
             "confidence": 0.6}
        )  # fmt: skip
    out.summary = {"mode": draft.mode, "assumptions": res.assumptions}
    return out


def scenarios_markdown(title: str, key: str | None, scenarios: list[dict], criteria: list[str]) -> str:
    lines = [f"# Scenariusze testowe — {key + ' ' if key else ''}{title}".strip(), ""]
    for i, s in enumerate(scenarios, 1):
        refs = ", ".join(f"K{r}" for r in s["criteria_refs"])
        lines += [
            f"## T-{i:02d} {s['title']} ({s['kind']}; {refs})",
            f"- **Zakładając, że** {s['given']}",
            f"- **Gdy** {s['when']}",
            f"- **Wtedy** {s['then']}",
            "",
        ]
    lines.append("## Kryteria akceptacji")
    lines += [f"- K{i}. {c}" for i, c in enumerate(criteria, 1)]
    return "\n".join(lines).strip() + "\n"


def validate_scenarios(res: ScenariosOut, draft: "Draft", p: "Prepared", key: str | None) -> "Outcome":
    from app.services.story_ai import Outcome

    out = Outcome()
    n_crit = len(draft.criteria)
    kept: list[dict] = []
    for s in res.scenarios:
        refs = sorted({r for r in s.criteria_refs if 0 < r <= n_crit})
        if not refs:
            out.dropped.append({"title": s.title[:200], "reason": "scenariusz nie odwołuje się do żadnego kryterium"})
            continue
        if not (s.given.strip() and s.when.strip() and s.then.strip()):
            out.dropped.append({"title": s.title[:200], "reason": "brakuje kroku Zakładając / Gdy / Wtedy"})
            continue
        if len(kept) >= MAX_SCENARIOS:
            out.dropped.append({"title": s.title[:200], "reason": f"ponad limit {MAX_SCENARIOS} scenariuszy"})
            continue
        kept.append({"title": s.title.strip()[:120], "kind": s.kind, "criteria_refs": refs,
                     "given": s.given.strip(), "when": s.when.strip(), "then": s.then.strip()})  # fmt: skip
    covered = {r for s in kept for r in s["criteria_refs"]}
    uncovered = [i for i in range(1, n_crit + 1) if i not in covered]
    if uncovered:
        out.warnings.append("Kryteria bez scenariusza: " + ", ".join(f"K{i}" for i in uncovered) + ".")
    out.summary = {
        "scenarios": kept,
        "scenario_count": len(kept),
        "uncovered_criteria": uncovered,
        "open_points": res.open_points,
        "markdown": scenarios_markdown(p.request.meta["title"], key, kept, p.request.meta["criteria"]),
    }
    return out


def question_payload(change: dict, story_key: str) -> dict:
    return {**change, "origin_label": f"Asystent AI — pytania do {story_key}"}
