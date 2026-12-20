"""Planowanie (iteracja 12, ADR-27): sprinty projektu, ustawienia terminów i pulpit lidera."""

import uuid

from fastapi import APIRouter, HTTPException, status
from sqlalchemy import select

from app.api.deps import (
    SessionDep,
    UserDep,
    is_project_team_lead,
    load_project,
    load_project_for_lead,
    load_project_or_admin,
    require_role,
)
from app.models import Membership, Process, Project, Role, Sprint, User
from app.schemas import (
    ArtifactSummary,
    DashboardOut,
    PlanningOut,
    PlanningSettings,
    PlanningSettingsUpdate,
    SprintCloseIn,
    SprintCloseOut,
    SprintCreate,
    SprintGenerate,
    SprintOut,
    SprintUpdate,
)
from app.services import dashboard, planning

router = APIRouter(tags=["Planowanie i pulpit lidera"])

MANAGE = "Sprinty i ustawienia planowania zmienia lider zespołu projektu albo administrator systemu."


def _settings(project: Project) -> PlanningSettings:
    return PlanningSettings(
        sprint_length_days=project.sprint_length_days,
        ready_buffer_days=project.ready_buffer_days,
        due_soon_days=project.due_soon_days,
        wip_limit=project.wip_limit,
    )


def _sprints_out(session, project: Project, sprints: list[Sprint]) -> list[SprintOut]:
    ids = [s.id for s in sprints]
    not_ready = planning.not_ready_counts(session, ids)
    counts = planning.story_counts(session, ids)
    on = planning.today()
    out = []
    for s in sprints:
        total, ready = counts.get(s.id, (0, 0))
        out.append(
            SprintOut.model_validate(s).model_copy(
                update={
                    "state": planning.sprint_state(s, not_ready.get(s.id, 0), on),
                    "due": planning.sprint_due(s, project),
                    "story_count": total,
                    "ready_count": ready,
                    "not_ready_count": not_ready.get(s.id, 0),
                }
            )
        )
    return out


def _managed_project(session, user: User, project_id: uuid.UUID) -> Project:
    return load_project_for_lead(session, user, project_id, MANAGE)[0]


def _managed_sprint(session, user: User, sprint_id: uuid.UUID) -> tuple[Sprint, Project]:
    sprint = session.get(Sprint, sprint_id)
    if sprint is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Nie znaleziono zasobu.")
    return sprint, _managed_project(session, user, sprint.project_id)


@router.get("/projects/{project_id}/sprints", response_model=PlanningOut, summary="Sprinty projektu i ustawienia")
def list_sprints(project_id: uuid.UUID, session: SessionDep, user: UserDep):
    # Sprinty to plan zespołu, nie treść — widzi je też administrator, który nimi zarządza (Z12-1).
    project, _ = load_project_or_admin(session, user, project_id, Role.viewer)
    return PlanningOut(
        settings=_settings(project),
        sprints=_sprints_out(session, project, planning.project_sprints(session, project.id)),
        can_manage=user.is_admin or is_project_team_lead(session, user, project),
        today=planning.today(),
    )


@router.post(
    "/projects/{project_id}/sprints",
    response_model=SprintOut,
    status_code=status.HTTP_201_CREATED,
    summary="Dodaj sprint (lider zespołu projektu, administrator)",
)
def create_sprint(project_id: uuid.UUID, body: SprintCreate, session: SessionDep, user: UserDep):
    project = _managed_project(session, user, project_id)
    sprint = planning.create_sprint(session, project, actor=user, **body.model_dump())
    return _sprints_out(session, project, [sprint])[0]


@router.post(
    "/projects/{project_id}/sprints/generate",
    response_model=list[SprintOut],
    status_code=status.HTTP_201_CREATED,
    summary="Dodaj kolejne sprinty bez przerw (lider zespołu projektu, administrator)",
)
def generate_sprints(project_id: uuid.UUID, body: SprintGenerate, session: SessionDep, user: UserDep):
    project = _managed_project(session, user, project_id)
    created = planning.generate_sprints(
        session, project, actor=user, count=body.count, starts_on=body.starts_on, length_days=body.length_days
    )
    return _sprints_out(session, project, created)


@router.patch("/sprints/{sprint_id}", response_model=SprintOut, summary="Zmień sprint (daty, nazwa, cel)")
def update_sprint(sprint_id: uuid.UUID, body: SprintUpdate, session: SessionDep, user: UserDep):
    sprint, project = _managed_sprint(session, user, sprint_id)
    planning.update_sprint(session, sprint, project, body.model_dump(exclude_unset=True), actor=user)
    return _sprints_out(session, project, [sprint])[0]


@router.delete("/sprints/{sprint_id}", status_code=status.HTTP_204_NO_CONTENT, summary="Usuń sprint bez storek")
def delete_sprint(sprint_id: uuid.UUID, session: SessionDep, user: UserDep):
    sprint, project = _managed_sprint(session, user, sprint_id)
    planning.delete_sprint(session, sprint, project, actor=user)


@router.post(
    "/sprints/{sprint_id}/close",
    response_model=SprintCloseOut,
    summary="Zamknij sprint — decyzja o niegotowych storkach (lider zespołu projektu)",
)
def close_sprint(sprint_id: uuid.UUID, body: SprintCloseIn, session: SessionDep, user: UserDep):
    sprint, project = _managed_sprint(session, user, sprint_id)
    moved, unassigned = planning.close_sprint(
        session, sprint, project, actor=user, default_action=body.default_action, decisions=body.decisions
    )
    # Administrator spoza przestrzeni dostaje same liczby — bez kluczy i tytułów storek (ADR-16).
    member = session.get(Membership, (project.workspace_id, user.id)) is not None
    return SprintCloseOut(
        sprint=_sprints_out(session, project, [sprint])[0],
        moved_count=len(moved),
        unassigned_count=len(unassigned),
        moved=[ArtifactSummary.model_validate(a) for a in moved] if member else [],
        unassigned=[ArtifactSummary.model_validate(a) for a in unassigned] if member else [],
    )


@router.post("/sprints/{sprint_id}/reopen", response_model=SprintOut, summary="Otwórz ponownie zamknięty sprint")
def reopen_sprint(sprint_id: uuid.UUID, session: SessionDep, user: UserDep):
    sprint, project = _managed_sprint(session, user, sprint_id)
    planning.reopen_sprint(session, sprint, project, actor=user)
    return _sprints_out(session, project, [sprint])[0]


@router.patch(
    "/projects/{project_id}/planning-settings",
    response_model=PlanningSettings,
    summary="Ustawienia planowania: długość sprintu, bufor gotowości, próg terminu, limit w toku",
)
def update_settings(project_id: uuid.UUID, body: PlanningSettingsUpdate, session: SessionDep, user: UserDep):
    project = _managed_project(session, user, project_id)
    planning.update_settings(session, project, body.model_dump(exclude_unset=True), actor=user)
    return _settings(project)


@router.get(
    "/projects/{project_id}/dashboard",
    response_model=DashboardOut,
    summary="Pulpit lidera: terminy, obłożenie, przepływ, spójność (zakres zależy od roli)",
)
def get_dashboard(
    project_id: uuid.UUID,
    session: SessionDep,
    user: UserDep,
    process_id: uuid.UUID | None = None,
    owner_id: uuid.UUID | None = None,
    sprint_id: uuid.UUID | None = None,
):
    # Administrator bez członkostwa nie widzi treści (ADR-16) — 404 jak przy innych odczytach treści.
    project = load_project(session, user, project_id, Role.viewer)
    membership = require_role(session, user, project.workspace_id, Role.viewer)
    processes = list(
        session.scalars(
            select(Process)
            .where(Process.project_id == project.id, Process.archived.is_(False))
            .order_by(Process.created_at)
        )
    )
    if process_id and process_id not in {p.id for p in processes}:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Nie znaleziono zasobu.")
    if is_project_team_lead(session, user, project):
        scope = dashboard.Scope(
            "team", [process_id] if process_id else None, owner_id, sprint_id, processes=processes
        )  # fmt: skip
    elif led := [p for p in processes if p.lead_id == user.id]:
        # Lider procesu (ADR-28): tylko storki swojego procesu — filtr procesu ograniczony do prowadzonych.
        if process_id and process_id not in {p.id for p in led}:
            raise HTTPException(status.HTTP_403_FORBIDDEN, "Lider procesu widzi pulpit tylko dla swojego procesu.")
        scope = dashboard.Scope(
            "process", [process_id] if process_id else [p.id for p in led], owner_id, sprint_id, processes=led
        )  # fmt: skip
    elif membership.role.level >= Role.analyst.level:
        scope = dashboard.Scope("mine", None, user.id, sprint_id, processes=processes)
    else:
        raise HTTPException(
            status.HTTP_403_FORBIDDEN, "Pulpit widzi lider zespołu, lider procesu albo analityk (moje terminy)."
        )
    if (
        sprint_id
        and session.scalar(select(Sprint.id).where(Sprint.id == sprint_id, Sprint.project_id == project.id)) is None
    ):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Nie znaleziono zasobu.")
    return DashboardOut(**dashboard.build(session, project, scope))
