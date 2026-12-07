"""Przestrzenie robocze, członkowie i użytkownik bieżący."""

import uuid

from fastapi import APIRouter, HTTPException, status
from sqlalchemy import select

from app.api.deps import SessionDep, UserDep, require_role
from app.models import Membership, Role, User, Workspace
from app.schemas import MemberAdd, MemberOut, MeOut, UserOut, WorkspaceCreate, WorkspaceOut
from app.services import audit

router = APIRouter(tags=["Przestrzenie robocze"])


@router.get("/me", response_model=MeOut, summary="Bieżący użytkownik i jego przestrzenie")
def me(session: SessionDep, user: UserDep):
    rows = session.execute(
        select(Workspace, Membership.role)
        .join(Membership, Membership.workspace_id == Workspace.id)
        .where(Membership.user_id == user.id)
        .order_by(Workspace.name)
    ).all()
    workspaces = [WorkspaceOut.model_validate(w).model_copy(update={"role": r}) for w, r in rows]
    return MeOut(user=UserOut.model_validate(user), workspaces=workspaces)


@router.post("/workspaces", response_model=WorkspaceOut, status_code=status.HTTP_201_CREATED)
def create_workspace(body: WorkspaceCreate, session: SessionDep, user: UserDep):
    if session.scalar(select(Workspace.id).where(Workspace.slug == body.slug)):
        raise HTTPException(status.HTTP_409_CONFLICT, f"Przestrzeń o identyfikatorze „{body.slug}” już istnieje.")
    ws = Workspace(name=body.name, slug=body.slug)
    session.add(ws)
    session.flush()
    session.add(Membership(workspace_id=ws.id, user_id=user.id, role=Role.owner))
    audit.record(
        session,
        workspace_id=ws.id,
        actor=user,
        action="workspace.created",
        entity_type="workspace",
        entity_id=ws.id,
        summary=f"Utworzono przestrzeń „{ws.name}”",
    )
    return WorkspaceOut.model_validate(ws).model_copy(update={"role": Role.owner})


@router.get("/workspaces/{workspace_id}", response_model=WorkspaceOut)
def get_workspace(workspace_id: uuid.UUID, session: SessionDep, user: UserDep):
    m = require_role(session, user, workspace_id, Role.viewer)
    return WorkspaceOut.model_validate(session.get(Workspace, workspace_id)).model_copy(update={"role": m.role})


@router.get("/workspaces/{workspace_id}/members", response_model=list[MemberOut])
def list_members(workspace_id: uuid.UUID, session: SessionDep, user: UserDep):
    require_role(session, user, workspace_id, Role.viewer)
    return session.scalars(select(Membership).where(Membership.workspace_id == workspace_id)).all()


@router.put("/workspaces/{workspace_id}/members", response_model=MemberOut, summary="Dodaj członka lub zmień rolę")
def upsert_member(workspace_id: uuid.UUID, body: MemberAdd, session: SessionDep, user: UserDep):
    require_role(session, user, workspace_id, Role.owner)
    email = body.email.lower()
    member = session.scalar(select(User).where(User.email == email))
    if member is None:
        member = User(email=email, display_name=body.display_name or email.split("@")[0])
        session.add(member)
        session.flush()
    m = session.get(Membership, (workspace_id, member.id))
    if m is None:
        m = Membership(workspace_id=workspace_id, user_id=member.id, role=body.role)
        session.add(m)
    else:
        if m.role == Role.owner and body.role != Role.owner:
            owners = session.scalars(
                select(Membership).where(Membership.workspace_id == workspace_id, Membership.role == Role.owner)
            ).all()
            if len(owners) == 1:
                raise HTTPException(status.HTTP_409_CONFLICT, "Przestrzeń musi mieć co najmniej jednego właściciela.")
        m.role = body.role
    session.flush()
    session.refresh(m)
    audit.record(
        session,
        workspace_id=workspace_id,
        actor=user,
        action="membership.set",
        entity_type="user",
        entity_id=member.id,
        summary=f"{member.email}: rola „{body.role.value}”",
    )
    return m
