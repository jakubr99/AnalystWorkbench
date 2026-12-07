"""Historia zmian (dziennik audytu) przestrzeni roboczej."""

import uuid
from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Query
from sqlalchemy import or_, select

from app.api.deps import PageDep, SessionDep, UserDep, require_role
from app.models import AuditEvent, Origin, Role, User
from app.schemas import AuditOut

router = APIRouter(tags=["Historia"])


@router.get("/workspaces/{workspace_id}/audit", response_model=list[AuditOut], summary="Historia zmian")
def list_audit(
    workspace_id: uuid.UUID,
    session: SessionDep,
    user: UserDep,
    page: PageDep,
    actor_type: Annotated[list[Origin] | None, Query()] = None,
    entity_id: str | None = None,
    action: Annotated[list[str] | None, Query(description="Prefiksy akcji, np. artifact.updated, relation.")] = None,
    since: datetime | None = None,
):
    require_role(session, user, workspace_id, Role.viewer)
    stmt = select(AuditEvent).where(AuditEvent.workspace_id == workspace_id)
    if actor_type:
        stmt = stmt.where(AuditEvent.actor_type.in_(actor_type))
    if entity_id:
        stmt = stmt.where(AuditEvent.entity_id == entity_id)
    if action:
        stmt = stmt.where(or_(*[AuditEvent.action.startswith(a) for a in action]))
    if since:
        stmt = stmt.where(AuditEvent.occurred_at >= since)
    stmt = stmt.order_by(AuditEvent.id.desc()).limit(page.limit).offset(page.offset)
    events = session.scalars(stmt).all()
    actor_ids = {e.actor_id for e in events if e.actor_id}
    names = dict(session.execute(select(User.id, User.display_name).where(User.id.in_(actor_ids))).all())
    return [AuditOut.model_validate(e).model_copy(update={"actor_name": names.get(e.actor_id)}) for e in events]
