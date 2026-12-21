"""Przestrzenie robocze, członkowie i użytkownik bieżący."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select

from app.api.deps import SessionDep, UserDep, _get_or_404, admin_only, load_project, require_admin, require_role
from app.models import Membership, Process, Project, Role, TeamMember, User, Workspace
from app.schemas import (
    AdminProjectOut,
    AdminWorkspaceOut,
    MemberOut,
    MeOut,
    ProcessOut,
    ProjectOut,
    UserOut,
    WorkspaceCreate,
    WorkspaceOut,
    WorkspaceUpdate,
)
from app.services import audit

router = APIRouter(tags=["Przestrzenie robocze"])


@router.get("/me", response_model=MeOut, summary="Bieżący użytkownik i jego przestrzenie")
def me(session: SessionDep, user: UserDep):
    rows = session.execute(
        select(Workspace, Membership.role)
        .join(Membership, Membership.workspace_id == Workspace.id)
        .where(Membership.user_id == user.id, Workspace.archived.is_(False))
        .order_by(Workspace.name)
    ).all()
    workspaces = [WorkspaceOut.model_validate(w).model_copy(update={"role": r}) for w, r in rows]
    return MeOut(user=UserOut.model_validate(user), workspaces=workspaces)


@router.post(
    "/workspaces",
    response_model=WorkspaceOut,
    status_code=status.HTTP_201_CREATED,
    summary="Utwórz przestrzeń (administrator)",
    dependencies=[Depends(admin_only)],
)
def create_workspace(body: WorkspaceCreate, session: SessionDep, user: UserDep):
    require_admin(user)
    if session.scalar(select(Workspace.id).where(Workspace.slug == body.slug)):
        raise HTTPException(status.HTTP_409_CONFLICT, f"Przestrzeń o identyfikatorze „{body.slug}” już istnieje.")
    ws = Workspace(name=body.name, slug=body.slug)
    session.add(ws)
    session.flush()
    # Przestrzeń zakłada się bez zespołu: dostęp dają zespoły jej projektów (ADR-18).
    audit.record(
        session,
        workspace_id=ws.id,
        actor=user,
        action="workspace.created",
        entity_type="workspace",
        entity_id=ws.id,
        summary=f"Utworzono przestrzeń „{ws.name}”",
    )
    return ws


@router.patch(
    "/workspaces/{workspace_id}",
    response_model=WorkspaceOut,
    tags=["Administracja"],
    summary="Zmień nazwę przestrzeni albo ją wycofaj (administrator)",
    dependencies=[Depends(admin_only)],
)
def update_workspace(workspace_id: uuid.UUID, body: WorkspaceUpdate, session: SessionDep, user: UserDep):
    require_admin(user)
    ws = _get_or_404(session, Workspace, workspace_id)
    changes = {k: v for k, v in body.model_dump(exclude_unset=True).items() if v is not None}
    if changes.get("archived"):
        active = session.scalar(
            select(func.count()).select_from(Project).where(Project.workspace_id == ws.id, Project.archived.is_(False))
        )
        if active:
            raise HTTPException(status.HTTP_409_CONFLICT, "Wycofać można tylko przestrzeń bez aktywnych projektów.")
    old_name, was_archived = ws.name, ws.archived
    for k, v in changes.items():
        setattr(ws, k, v)
    parts = []
    if "name" in changes and changes["name"] != old_name:
        parts.append(f"nazwa „{old_name}” → „{ws.name}”")
    if "archived" in changes:
        parts.append("wycofana" if ws.archived else "przywrócona")
    if parts:
        audit.record(
            session,
            workspace_id=ws.id,
            actor=user,
            action="workspace.updated",
            entity_type="workspace",
            entity_id=ws.id,
            summary=f"Przestrzeń „{ws.name}”: {', '.join(parts)}",
            data={"name": [old_name, ws.name], "archived": [was_archived, ws.archived]},
        )
    m = session.get(Membership, (ws.id, user.id))
    return WorkspaceOut.model_validate(ws).model_copy(update={"role": m.role if m else None})


@router.get(
    "/admin/workspaces",
    response_model=list[AdminWorkspaceOut],
    tags=["Administracja"],
    summary="Struktura wszystkich przestrzeni (administrator)",
)
def admin_workspaces(session: SessionDep, user: UserDep, include_archived: bool = False):
    require_admin(user)
    out = []
    q = select(Workspace).order_by(Workspace.name)
    if not include_archived:
        q = q.where(Workspace.archived.is_(False))
    for ws in session.scalars(q):
        owners = session.scalars(
            select(User)
            .join(Membership, Membership.user_id == User.id)
            .where(Membership.workspace_id == ws.id, Membership.role == Role.owner)
            .order_by(User.display_name)
        ).all()
        count = session.scalar(select(func.count()).select_from(Membership).where(Membership.workspace_id == ws.id))
        projects = []
        # Wycofane projekty i procesy tylko z „pokaż wycofane” (uwaga 138) — tak jak przestrzenie.
        pq = select(Project).where(Project.workspace_id == ws.id).order_by(Project.name)
        if not include_archived:
            pq = pq.where(Project.archived.is_(False))
        for p in session.scalars(pq):
            prq = select(Process).where(Process.project_id == p.id).order_by(Process.name)
            if not include_archived:
                prq = prq.where(Process.archived.is_(False))
            processes = session.scalars(prq)
            projects.append(
                AdminProjectOut.model_validate(ProjectOut.model_validate(p).model_dump()).model_copy(
                    update={"processes": [ProcessOut.model_validate(x) for x in processes]}
                )
            )
        out.append(
            AdminWorkspaceOut(
                id=ws.id,
                name=ws.name,
                slug=ws.slug,
                archived=ws.archived,
                owners=[UserOut.model_validate(o) for o in owners],
                member_count=count or 0,
                projects=projects,
            )
        )
    return out


@router.get("/workspaces/{workspace_id}", response_model=WorkspaceOut)
def get_workspace(workspace_id: uuid.UUID, session: SessionDep, user: UserDep):
    m = require_role(session, user, workspace_id, Role.viewer)
    return WorkspaceOut.model_validate(session.get(Workspace, workspace_id)).model_copy(update={"role": m.role})


@router.get(
    "/workspaces/{workspace_id}/members",
    response_model=list[MemberOut],
    summary="Osoby z dostępem do przestrzeni (wynika z zespołów jej projektów)",
)
def list_members(
    workspace_id: uuid.UUID,
    session: SessionDep,
    user: UserDep,
    project_id: Annotated[
        uuid.UUID | None, Query(description="Tylko zespół tego projektu, z rolami w projekcie (ADR-32)")
    ] = None,
):
    if project_id is not None:
        project = load_project(session, user, project_id, Role.viewer)
        if project.workspace_id != workspace_id or project.team_id is None:
            return []
        return session.scalars(select(TeamMember).where(TeamMember.team_id == project.team_id)).all()
    if not user.is_admin:
        require_role(session, user, workspace_id, Role.viewer)
    return session.scalars(select(Membership).where(Membership.workspace_id == workspace_id)).all()
