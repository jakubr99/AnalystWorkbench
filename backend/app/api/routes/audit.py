"""Historia zmian (dziennik audytu) przestrzeni roboczej."""

import uuid
from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Query
from sqlalchemy import or_, select

from app.api.deps import PageDep, SessionDep, UserDep, require_role
from app.models import AuditEvent, Origin, Role
from app.schemas import AuditOut
from app.services import audit
from app.services.access import audit_project_clause, audit_visible_clause, mask_flagged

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
    until: datetime | None = None,
    actor_id: uuid.UUID | None = None,
    q: Annotated[str | None, Query(max_length=200, description="Tekst w opisie wpisu, np. klucz C-02")] = None,
    project_id: Annotated[uuid.UUID | None, Query(description="Tylko wpisy projektu i elementów wspólnych")] = None,
):
    require_role(session, user, workspace_id, Role.viewer)
    stmt = select(AuditEvent).where(AuditEvent.workspace_id == workspace_id)
    visible = audit_visible_clause(session, user, workspace_id)
    if visible is not None:
        stmt = stmt.where(visible)
    if actor_type:
        stmt = stmt.where(AuditEvent.actor_type.in_(actor_type))
    if entity_id:
        stmt = stmt.where(AuditEvent.entity_id == entity_id)
    if action:
        stmt = stmt.where(or_(*[AuditEvent.action.startswith(a) for a in action]))
    if since:
        stmt = stmt.where(AuditEvent.occurred_at >= since)
    if until:
        stmt = stmt.where(AuditEvent.occurred_at < until)
    if actor_id:
        stmt = stmt.where(AuditEvent.actor_id == actor_id)
    if q and q.strip():
        # Szukamy w całym dzienniku, nie tylko we wczytanej stronie (przegląd 0.19.1, nr 12).
        pattern = "%" + q.strip().replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%"
        stmt = stmt.where(AuditEvent.summary.ilike(pattern, escape="\\"))
    if project_id:
        stmt = stmt.where(audit_project_clause(session, workspace_id, project_id))
    stmt = stmt.order_by(AuditEvent.id.desc()).limit(page.limit).offset(page.offset)
    events = session.scalars(stmt).all()
    return mask_flagged(session, user, workspace_id, audit.to_out(session, list(events)))
