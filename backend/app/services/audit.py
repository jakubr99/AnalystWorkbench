"""Zapis zdarzeń do dziennika audytu."""

import uuid
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import ArtifactNote, AuditEvent, Origin, QuestionEntry, StoryQuestion, User
from app.schemas import AuditOut


def record(
    session: Session,
    *,
    workspace_id: uuid.UUID | None,
    actor: User | None,
    action: str,
    entity_type: str,
    entity_id: uuid.UUID | str | None,
    summary: str,
    data: dict[str, Any] | None = None,
    actor_type: Origin = Origin.human,
) -> AuditEvent:
    event = AuditEvent(
        workspace_id=workspace_id,
        actor_id=actor.id if actor else None,
        actor_type=Origin.system if actor is None and actor_type == Origin.human else actor_type,
        action=action,
        entity_type=entity_type,
        entity_id=str(entity_id) if entity_id is not None else None,
        summary=summary[:1000],
        data=data or {},
    )
    session.add(event)
    return event


def _full_texts(session: Session, events: list[AuditEvent]) -> dict[int, str]:
    """Pełna treść dla starszych wpisów (sprzed zapisu `full_text`), których opis jest skrócony („…”).

    Dziennik jest tylko do dopisywania, więc treść odtwarzamy z pytań, wpisów wątku i notatek — przy odczycie
    (to treść bieżąca, nie z chwili zdarzenia; dotyczy tylko starych wpisów).
    """
    found: dict[int, str] = {}
    for e in events:
        if not e.summary.endswith("…") or "full_text" in e.data:
            continue
        if e.action == "question.created" and e.data.get("question_id"):
            text = session.scalar(
                select(StoryQuestion.text).where(StoryQuestion.id == uuid.UUID(e.data["question_id"]))
            )
            candidates = [text] if text else []
        elif e.action == "question.entry_added" and e.data.get("question_id"):
            candidates = list(
                session.scalars(
                    select(QuestionEntry.text).where(QuestionEntry.question_id == uuid.UUID(e.data["question_id"]))
                )
            )
        elif e.action == "note.added" and e.entity_id:
            candidates = list(
                session.scalars(select(ArtifactNote.text).where(ArtifactNote.artifact_id == uuid.UUID(e.entity_id)))
            )
        else:
            continue
        for text in candidates:
            if len(text) > 80 and e.summary.endswith(text[:80] + "…"):
                found[e.id] = text
                break
    return found


def to_out(session: Session, events: list[AuditEvent]) -> list[AuditOut]:
    """Zdarzenia → schemat odpowiedzi: nazwa autora i (dla starszych wpisów) pełna treść skróconego opisu."""
    actor_ids = {e.actor_id for e in events if e.actor_id}
    names = dict(session.execute(select(User.id, User.display_name).where(User.id.in_(actor_ids))).all())
    restored = _full_texts(session, events)
    out = []
    for e in events:
        item = AuditOut.model_validate(e).model_copy(update={"actor_name": names.get(e.actor_id)})
        if e.id in restored:
            item.data = {**item.data, "full_text": restored[e.id]}
        out.append(item)
    return out
