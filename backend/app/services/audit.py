"""Zapis zdarzeń do dziennika audytu."""

import uuid
from typing import Any

from sqlalchemy.orm import Session

from app.models import AuditEvent, Origin, User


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
