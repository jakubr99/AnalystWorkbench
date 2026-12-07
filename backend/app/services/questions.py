"""Pytania do biznesu przypięte do storek: tworzenie, statusy, wątek wpisów."""

from typing import Any

from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Artifact, ArtifactType, QuestionEntry, QuestionEntryKind, QuestionStatus, StoryQuestion, User
from app.models.enums import QUESTION_ENTRY_LABEL_PL, QUESTION_STATUS_LABEL_PL
from app.services import audit

PRIORITY_LABEL = {"krytyczny": "krytyczny", "wysoki": "wysoki", "sredni": "średni", "niski": "niski"}


def _preview(text: str, n: int = 80) -> str:
    return text if len(text) <= n else text[:n] + "…"


def create_question(
    session: Session, story: Artifact, *, actor: User, text: str, addressee: str | None, priority: str
) -> StoryQuestion:
    if story.type != ArtifactType.story:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "Pytania do biznesu dodaje się do storek.")
    number = (
        session.scalar(select(func.max(StoryQuestion.number)).where(StoryQuestion.artifact_id == story.id)) or 0
    ) + 1
    q = StoryQuestion(
        artifact_id=story.id, number=number, text=text, addressee=addressee, priority=priority, created_by=actor.id
    )
    session.add(q)
    session.flush()
    audit.record(
        session,
        workspace_id=story.workspace_id,
        actor=actor,
        action="question.created",
        entity_type="artifact",
        entity_id=story.id,
        summary=f"Pytanie #{number} do {story.key}"
        + (f" (adresat: {addressee})" if addressee else "")
        + f": {_preview(text)}",
        data={"question_id": str(q.id)},
    )
    return q


def update_question(
    session: Session, story: Artifact, q: StoryQuestion, changes: dict[str, Any], *, actor: User
) -> StoryQuestion:
    diff = []
    labels = {"text": "treść", "addressee": "adresat", "priority": "priorytet", "status": "status"}
    for field, value in changes.items():
        before = getattr(q, field)
        if value == before:
            continue
        if field == "status":
            shown = (QUESTION_STATUS_LABEL_PL[before.value], QUESTION_STATUS_LABEL_PL[value.value])
        elif field == "priority":
            shown = (PRIORITY_LABEL.get(before, before), PRIORITY_LABEL.get(value, value))
        else:
            shown = (before, value)
        diff.append({"field": field, "label": labels[field], "before": shown[0], "after": shown[1]})
        setattr(q, field, value)
    if diff:
        desc = ", ".join(f"{c['label']}: {c['before'] or '—'} → {c['after'] or '—'}" if c["field"] != "text"
                         else c["label"] for c in diff)  # fmt: skip
        audit.record(
            session,
            workspace_id=story.workspace_id,
            actor=actor,
            action="question.updated",
            entity_type="artifact",
            entity_id=story.id,
            summary=f"Pytanie #{q.number} do {story.key}: {desc}",
            data={"question_id": str(q.id), "changes": diff},
        )
    return q


def add_entry(
    session: Session, story: Artifact, q: StoryQuestion, *, actor: User, kind: QuestionEntryKind, text: str
) -> QuestionEntry:
    entry = QuestionEntry(question_id=q.id, kind=kind, text=text, author_id=actor.id)
    session.add(entry)
    session.flush()
    audit.record(
        session,
        workspace_id=story.workspace_id,
        actor=actor,
        action="question.entry_added",
        entity_type="artifact",
        entity_id=story.id,
        summary=f"Pytanie #{q.number} do {story.key} — {QUESTION_ENTRY_LABEL_PL[kind.value]}: {_preview(text)}",
        data={"question_id": str(q.id)},
    )
    # Odpowiedź biznesu na otwarte/zadane pytanie → „odpowiedziane” (analityk zamyka, gdy uwzględni odpowiedź).
    if kind == QuestionEntryKind.answer and q.status in (QuestionStatus.open, QuestionStatus.asked):
        update_question(session, story, q, {"status": QuestionStatus.answered}, actor=actor)
    session.flush()
    session.refresh(q)
    return entry
