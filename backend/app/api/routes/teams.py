"""Zespoły (ADR-18): zakłada administrator, skład ustala lider zespołu, projekt ma przypisany zespół."""

import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select

from app.api.deps import SessionDep, UserDep, admin_only, load_team, require_admin, require_team_manager
from app.models import Project, Role, Team, TeamMember, User, Workspace
from app.models.enums import ROLE_LABEL_PL
from app.schemas import MemberAdd, MemberOut, TeamCreate, TeamOut, TeamProjectOut, TeamUpdate, UserOut
from app.services import audit
from app.services import team as svc

router = APIRouter(tags=["Zespoły"])


def _out(session, team: Team, user: User) -> TeamOut:
    rows = session.execute(
        select(Project, Workspace.name)
        .join(Workspace, Workspace.id == Project.workspace_id)
        .where(Project.team_id == team.id)
        .order_by(Workspace.name, Project.name)
    ).all()
    members = sorted(team.members, key=lambda m: (-m.role.level, m.user.display_name.lower()))
    return TeamOut(
        id=team.id,
        name=team.name,
        created_at=team.created_at,
        members=[MemberOut.model_validate(m) for m in members],
        projects=[
            TeamProjectOut(
                id=p.id, key=p.key, name=p.name, archived=p.archived, workspace_id=p.workspace_id, workspace_name=w
            )
            for p, w in rows
        ],
        role=svc.team_role(session, team.id, user.id),
    )


def _record(session, user: User, team: Team, action: str, summary: str, entity_type="team", entity_id=None, data=None):
    """Wpis audytu w historii każdej przestrzeni, do której zespół daje dostęp (albo ogólny, gdy żadnej)."""
    for ws_id in svc.workspaces_of(session, team.id) or [None]:
        audit.record(
            session,
            workspace_id=ws_id,
            actor=user,
            action=action,
            entity_type=entity_type,
            entity_id=entity_id or team.id,
            summary=summary,
            data={"team_id": str(team.id), **(data or {})},
        )


@router.get(
    "/users",
    response_model=list[UserOut],
    summary="Katalog użytkowników do wyboru liderów i członków (administrator i liderzy zespołów)",
)
def list_users(session: SessionDep, user: UserDep):
    is_lead = session.scalar(
        select(TeamMember.team_id).where(TeamMember.user_id == user.id, TeamMember.role == Role.owner).limit(1)
    )
    if not user.is_admin and is_lead is None:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Katalog użytkowników widzą administrator i liderzy zespołów.")
    return session.scalars(select(User).where(User.is_active.is_(True)).order_by(User.display_name)).all()


@router.get("/teams", response_model=list[TeamOut], summary="Zespoły: administrator — wszystkie, pozostali — swoje")
def list_teams(session: SessionDep, user: UserDep):
    q = select(Team).order_by(Team.name)
    if not user.is_admin:
        q = q.join(TeamMember, TeamMember.team_id == Team.id).where(TeamMember.user_id == user.id)
    return [_out(session, t, user) for t in session.scalars(q).unique()]


@router.post(
    "/teams",
    response_model=TeamOut,
    status_code=status.HTTP_201_CREATED,
    summary="Załóż zespół (administrator)",
    dependencies=[Depends(admin_only)],
)
def create_team(body: TeamCreate, session: SessionDep, user: UserDep):
    require_admin(user)
    if session.scalar(select(Team.id).where(Team.name == body.name)):
        raise HTTPException(status.HTTP_409_CONFLICT, f"Zespół „{body.name}” już istnieje.")
    leader = svc.person(session, body.leader.user_id, body.leader.email, body.leader.display_name)
    team = Team(name=body.name)
    team.members = [TeamMember(user_id=leader.id, role=Role.owner)]
    session.add(team)
    session.flush()
    session.refresh(team)
    _record(session, user, team, "team.created", f"Utworzono zespół „{team.name}”; lider: {leader.display_name}")
    return _out(session, team, user)


@router.get("/teams/{team_id}", response_model=TeamOut)
def get_team(team_id: uuid.UUID, session: SessionDep, user: UserDep):
    return _out(session, load_team(session, user, team_id), user)


@router.patch(
    "/teams/{team_id}",
    response_model=TeamOut,
    summary="Zmień nazwę zespołu (administrator)",
    dependencies=[Depends(admin_only)],
)
def update_team(team_id: uuid.UUID, body: TeamUpdate, session: SessionDep, user: UserDep):
    require_admin(user)
    team = load_team(session, user, team_id)
    if body.name != team.name:
        if session.scalar(select(Team.id).where(Team.name == body.name, Team.id != team.id)):
            raise HTTPException(status.HTTP_409_CONFLICT, f"Zespół „{body.name}” już istnieje.")
        old, team.name = team.name, body.name
        _record(session, user, team, "team.updated", f"Zespół „{old}” → „{team.name}”", data={"name": [old, team.name]})
    return _out(session, team, user)


@router.delete(
    "/teams/{team_id}", status_code=status.HTTP_204_NO_CONTENT, summary="Usuń zespół bez projektów (administrator)"
)
def delete_team(team_id: uuid.UUID, session: SessionDep, user: UserDep):
    require_admin(user)
    team = load_team(session, user, team_id)
    if session.scalar(select(Project.id).where(Project.team_id == team.id).limit(1)):
        raise HTTPException(
            status.HTTP_409_CONFLICT, "Zespół pracuje przy projektach — najpierw przypisz im inny zespół."
        )
    _record(session, user, team, "team.deleted", f"Usunięto zespół „{team.name}”")
    session.delete(team)


@router.put("/teams/{team_id}/members", response_model=MemberOut, summary="Dodaj osobę do zespołu lub zmień jej rolę")
def upsert_member(team_id: uuid.UUID, body: MemberAdd, session: SessionDep, user: UserDep):
    team = require_team_manager(session, user, team_id)
    member = svc.person(session, body.user_id, body.email, body.display_name)
    m = session.get(TeamMember, (team.id, member.id))
    if m is None:
        m = TeamMember(user_id=member.id, role=body.role)
        team.members.append(m)
    else:
        if body.role.level < svc.PROCESS_LEAD_MIN_ROLE.level:
            svc.keep_process_leads(session, team.id, member.id)
        if m.role == Role.owner and body.role != Role.owner:
            svc.keep_an_owner(session, team.id)
        m.role = body.role
    svc.sync_team_access(session, team.id)
    session.refresh(m)
    _record(
        session,
        user,
        team,
        "membership.set",
        f"Zespół „{team.name}”: {member.display_name} — rola „{ROLE_LABEL_PL[body.role.value]}”",
        entity_type="user",
        entity_id=member.id,
    )
    return m


@router.delete(
    "/teams/{team_id}/members/{user_id}", status_code=status.HTTP_204_NO_CONTENT, summary="Usuń osobę z zespołu"
)
def remove_member(team_id: uuid.UUID, user_id: uuid.UUID, session: SessionDep, user: UserDep):
    team = require_team_manager(session, user, team_id)
    m = session.get(TeamMember, (team.id, user_id))
    if m is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Ta osoba nie należy do zespołu.")
    svc.keep_process_leads(session, team.id, user_id)
    if m.role == Role.owner:
        svc.keep_an_owner(session, team.id)
    name = m.user.display_name
    team.members.remove(m)
    svc.sync_team_access(session, team.id)
    _record(
        session,
        user,
        team,
        "membership.removed",
        f"Zespół „{team.name}”: usunięto {name}",
        entity_type="user",
        entity_id=user_id,
    )
