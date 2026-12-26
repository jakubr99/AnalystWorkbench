"""Projekty, procesy i kroki procesów."""

import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.ai.routing import project_in_simulation
from app.api.deps import (
    SessionDep,
    UserDep,
    _get_or_404,
    accessible_project_ids,
    load_process,
    load_project,
    load_project_or_admin,
    project_role,
    require_process_editor,
    require_project_team_lead,
    require_role,
    require_structure_admin,
    structure_admin_in_project,
    structure_admin_in_workspace,
)
from app.models import Artifact, Process, ProcessStep, Project, Role, Team, TeamMember, User, Workspace
from app.models.enums import ROLE_LABEL_PL
from app.schemas import (
    ProcessCreate,
    ProcessLeadSet,
    ProcessOut,
    ProcessUpdate,
    ProjectCreate,
    ProjectOut,
    ProjectUpdate,
    StepCreate,
    StepOut,
    StepUpdate,
)
from app.services import audit, team

router = APIRouter(tags=["Projekty i procesy"])


@router.get("/workspaces/{workspace_id}/projects", response_model=list[ProjectOut])
def list_projects(workspace_id: uuid.UUID, session: SessionDep, user: UserDep, include_archived: bool = False):
    require_role(session, user, workspace_id, Role.viewer)
    # Projekty, do których osoba należy przez zespół (ADR-32) — dostęp do przestrzeni nie odsłania innych projektów.
    q = select(Project).where(
        Project.workspace_id == workspace_id, Project.id.in_(accessible_project_ids(session, user, workspace_id))
    )
    if not include_archived:
        q = q.where(Project.archived.is_(False))
    return [_with_role(session, user, p) for p in session.scalars(q.order_by(Project.name))]


def _with_role(session, user: User, project: Project) -> ProjectOut:
    return ProjectOut.model_validate(project).model_copy(
        update={"my_role": project_role(session, user, project), "simulation": project_in_simulation(project)}
    )


@router.post(
    "/workspaces/{workspace_id}/projects",
    response_model=ProjectOut,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(structure_admin_in_workspace)],
)
def create_project(workspace_id: uuid.UUID, body: ProjectCreate, session: SessionDep, user: UserDep):
    ws = _get_or_404(session, Workspace, workspace_id)
    require_structure_admin(session, user, workspace_id)
    if ws.archived:
        raise HTTPException(status.HTTP_409_CONFLICT, "Przestrzeń jest wycofana — najpierw ją przywróć.")
    if session.scalar(select(Project.id).where(Project.workspace_id == workspace_id, Project.key == body.key)):
        raise HTTPException(status.HTTP_409_CONFLICT, f"Projekt o kluczu „{body.key}” już istnieje.")
    team_obj = _team_or_404(session, body.team_id)
    project = Project(workspace_id=workspace_id, **body.model_dump())
    session.add(project)
    team.sync_workspace_access(session, workspace_id)
    session.refresh(project)
    audit.record(
        session,
        workspace_id=workspace_id,
        actor=user,
        action="project.created",
        entity_type="project",
        entity_id=project.id,
        summary=f"Utworzono projekt {project.key} „{project.name}”"
        + (f"; zespół: „{team_obj.name}”" if team_obj else ""),
    )
    return project


def _team_or_404(session, team_id: uuid.UUID | None) -> Team | None:
    if team_id is None:
        return None
    found = session.get(Team, team_id)
    if found is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Nie znaleziono zespołu.")
    return found


@router.get("/projects/{project_id}", response_model=ProjectOut)
def get_project(project_id: uuid.UUID, session: SessionDep, user: UserDep):
    return _with_role(session, user, load_project(session, user, project_id, Role.viewer))


@router.patch(
    "/projects/{project_id}",
    response_model=ProjectOut,
    summary="Zmień projekt, jego zespół albo go wycofaj (administrator)",
    dependencies=[Depends(structure_admin_in_project)],
)
def update_project(project_id: uuid.UUID, body: ProjectUpdate, session: SessionDep, user: UserDep):
    project = _get_or_404(session, Project, project_id)
    require_structure_admin(session, user, project.workspace_id)
    changes = body.model_dump(exclude_unset=True)
    if changes.get("name") is None:
        changes.pop("name", None)
    if changes.get("archived") is None:
        changes.pop("archived", None)
    parts = []
    if "team_id" in changes:
        new_team = _team_or_404(session, changes["team_id"])
        if changes["team_id"] != project.team_id:
            outside = team.leads_outside(session, project.id, changes["team_id"])
            if outside:
                raise HTTPException(
                    status.HTTP_409_CONFLICT,
                    "Liderzy procesów nie należą do wybranego zespołu: "
                    + ", ".join(outside)
                    + ". Dodaj ich do zespołu albo najpierw zmień liderów procesów.",
                )
            old = project.team.name if project.team else "bez zespołu"
            parts.append(f"zespół „{old}” → „{new_team.name}”" if new_team else f"zespół „{old}” → bez zespołu")
            # Lider procesu ma w zespole projektu co najmniej rolę analityka (ADR-28) — podnosimy ją w nowym zespole.
            # Wycofane procesy nie blokują zmiany zespołu — lidera sprawdzamy przy ich przywracaniu.
            for proc in session.scalars(
                select(Process).where(
                    Process.project_id == project.id, Process.lead_id.is_not(None), Process.archived.is_(False)
                )
            ):
                previous = team.ensure_leader(session, new_team, proc.lead)
                if previous:
                    parts.append(f"{proc.lead.display_name}: {ROLE_LABEL_PL[previous.value]} → analityk")
        else:
            changes.pop("team_id")
    if changes.get("archived") and not project.archived:
        active = session.scalar(
            select(func.count())
            .select_from(Process)
            .where(Process.project_id == project.id, Process.archived.is_(False))
        )
        if active:
            raise HTTPException(status.HTTP_409_CONFLICT, "Wycofać można tylko projekt bez aktywnych procesów.")
    if "archived" in changes and changes["archived"] != project.archived:
        if not changes["archived"]:
            ws = session.get(Workspace, project.workspace_id)
            if ws.archived:
                raise HTTPException(status.HTTP_409_CONFLICT, "Przestrzeń jest wycofana — najpierw ją przywróć.")
        parts.append("wycofany" if changes["archived"] else "przywrócony")
    elif "archived" in changes:
        changes.pop("archived")
    for k in ("name", "description"):
        if k in changes and changes[k] != getattr(project, k):
            parts.append("nazwa" if k == "name" else "opis")
    for k, v in changes.items():
        setattr(project, k, v)
    if "team_id" in changes:
        team.sync_workspace_access(session, project.workspace_id)
        session.refresh(project)
    if parts:
        audit.record(
            session,
            workspace_id=project.workspace_id,
            actor=user,
            action="project.updated",
            entity_type="project",
            entity_id=project.id,
            summary=f"Projekt {project.key}: {'; '.join(parts)}",
            data={k: str(v) if isinstance(v, uuid.UUID) else v for k, v in changes.items()},
        )
    return project


@router.get("/projects/{project_id}/processes", response_model=list[ProcessOut])
def list_processes(project_id: uuid.UUID, session: SessionDep, user: UserDep, include_archived: bool = False):
    load_project_or_admin(session, user, project_id, Role.viewer)  # administrator widzi strukturę (ADR-16)
    q = select(Process).where(Process.project_id == project_id)
    if not include_archived:
        q = q.where(Process.archived.is_(False))
    return session.scalars(q.order_by(Process.name)).all()


@router.post(
    "/projects/{project_id}/processes",
    response_model=ProcessOut,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(structure_admin_in_project)],
)
def create_process(project_id: uuid.UUID, body: ProcessCreate, session: SessionDep, user: UserDep):
    project = _get_or_404(session, Project, project_id)
    require_structure_admin(session, user, project.workspace_id)
    codes = [s.code for s in body.steps]
    if len(codes) != len(set(codes)):
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "Kody kroków procesu muszą być unikalne.")
    process = Process(project_id=project.id, name=body.name, description=body.description)
    process.steps = [ProcessStep(code=s.code, name=s.name, position=i) for i, s in enumerate(body.steps)]
    session.add(process)
    session.flush()
    audit.record(
        session,
        workspace_id=project.workspace_id,
        actor=user,
        action="process.created",
        entity_type="process",
        entity_id=process.id,
        summary=f"Utworzono proces „{process.name}” ({len(process.steps)} kroków)",
    )
    return process


@router.get("/processes/{process_id}", response_model=ProcessOut)
def get_process(process_id: uuid.UUID, session: SessionDep, user: UserDep):
    process, _ = load_process(session, user, process_id, Role.viewer)
    return process


def _structure_process(session, user, process_id: uuid.UUID, *, lead_allowed: bool = False) -> tuple[Process, Project]:
    """Proces do zmiany struktury: administrator; kroki — także lider procesu (ADR-17)."""
    process = _get_or_404(session, Process, process_id)
    project = session.get(Project, process.project_id)
    if lead_allowed:
        require_process_editor(session, user, process, project.workspace_id)
    else:
        require_structure_admin(session, user, project.workspace_id)
    return process, project


def _restored_lead(session: Session, project: Project, process: Process):
    """Przywracany proces musi mieć lidera z aktualnego zespołu projektu; zwraca rolę sprzed podniesienia."""
    if project.team is None or session.get(TeamMember, (project.team_id, process.lead_id)) is None:
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            f"Lider procesu ({process.lead.display_name}) nie należy do zespołu projektu. "
            "Najpierw wskaż innego lidera (albo „bez lidera”), potem przywróć proces.",
        )
    return team.ensure_leader(session, project.team, process.lead)


@router.put(
    "/processes/{process_id}/lead",
    response_model=ProcessOut,
    summary="Wskaż lidera procesu spośród zespołu projektu (administrator lub lider zespołu)",
)
def set_process_lead(process_id: uuid.UUID, body: ProcessLeadSet, session: SessionDep, user: UserDep):
    process = _get_or_404(session, Process, process_id)
    project = session.get(Project, process.project_id)
    require_project_team_lead(session, user, project)
    if body.user_id == process.lead_id:
        return process
    lead = None
    change = False
    if body.user_id is not None:
        if project.team is None:
            raise HTTPException(
                status.HTTP_409_CONFLICT, "Projekt nie ma zespołu — najpierw przypisz mu zespół w administracji."
            )
        lead = team.person(session, body.user_id, None, None)
        change = team.ensure_leader(session, project.team, lead)
    previous_lead = process.lead_id
    process.lead_id = lead.id if lead else None
    if change:
        team.sync_team_access(session, project.team_id)
    session.flush()
    session.refresh(process)
    if lead is None:
        summary = f"Proces „{process.name}”: bez lidera"
    else:
        summary = f"Proces „{process.name}”: lider — {lead.display_name}"
        if change:
            summary += f" (rola w zespole: {ROLE_LABEL_PL[change.value]} → analityk)"
    audit.record(
        session,
        workspace_id=project.workspace_id,
        actor=user,
        action="process.lead_set",
        entity_type="process",
        entity_id=process.id,
        summary=summary,
        data={
            "lead_id": [
                str(previous_lead) if previous_lead else None,
                str(process.lead_id) if process.lead_id else None,
            ]
        },
    )
    return process


@router.patch(
    "/processes/{process_id}",
    response_model=ProcessOut,
    summary="Zmień nazwę, opis procesu albo go wycofaj (administrator)",
)
def update_process(process_id: uuid.UUID, body: ProcessUpdate, session: SessionDep, user: UserDep):
    process, project = _structure_process(session, user, process_id)
    changes = {k: v for k, v in body.model_dump(exclude_unset=True).items() if v is not None or k == "description"}
    parts = []
    if "archived" in changes:
        if changes["archived"] == process.archived:
            changes.pop("archived")
        else:
            if not changes["archived"] and project.archived:
                raise HTTPException(status.HTTP_409_CONFLICT, "Projekt jest wycofany — najpierw go przywróć.")
            parts.append("wycofany" if changes["archived"] else "przywrócony")
            if not changes["archived"] and process.lead_id is not None:
                previous = _restored_lead(session, project, process)
                if previous:
                    parts.append(f"{process.lead.display_name}: {ROLE_LABEL_PL[previous.value]} → analityk")
    if "name" in changes and changes["name"] != process.name:
        parts.append(f"nazwa „{process.name}” → „{changes['name']}”")
    if "description" in changes and changes["description"] != process.description:
        parts.append("opis")
    for k, v in changes.items():
        setattr(process, k, v)
    if parts:
        if project.team_id is not None and "archived" in changes:
            team.sync_team_access(session, project.team_id)
        audit.record(
            session,
            workspace_id=project.workspace_id,
            actor=user,
            action="process.updated",
            entity_type="process",
            entity_id=process.id,
            summary=f"Proces „{process.name}”: {'; '.join(parts)}",
            data={k: v for k, v in changes.items() if k != "description"},
        )
    return process


@router.post("/processes/{process_id}/steps", response_model=StepOut, status_code=status.HTTP_201_CREATED)
def add_step(process_id: uuid.UUID, body: StepCreate, session: SessionDep, user: UserDep):
    process, project = _structure_process(session, user, process_id, lead_allowed=True)
    if any(s.code == body.code for s in process.steps):
        raise HTTPException(status.HTTP_409_CONFLICT, f"Krok „{body.code}” już istnieje w procesie.")
    count = session.scalar(select(func.count()).select_from(ProcessStep).where(ProcessStep.process_id == process.id))
    position = count if body.position is None else min(body.position, count)
    for s in process.steps:
        if s.position >= position:
            s.position += 1
    step = ProcessStep(process_id=process.id, code=body.code, name=body.name, position=position)
    session.add(step)
    session.flush()
    audit.record(
        session,
        workspace_id=project.workspace_id,
        actor=user,
        action="process.step_added",
        entity_type="process",
        entity_id=process.id,
        summary=f"Dodano krok {step.code} „{step.name}” do procesu „{process.name}”",
    )
    return step


@router.patch("/steps/{step_id}", response_model=StepOut)
def update_step(step_id: uuid.UUID, body: StepUpdate, session: SessionDep, user: UserDep):
    step = _get_or_404(session, ProcessStep, step_id)
    _, project = _structure_process(session, user, step.process_id, lead_allowed=True)
    changes = body.model_dump(exclude_unset=True)
    if "position" in changes and changes["position"] != step.position:
        siblings = session.scalars(
            select(ProcessStep).where(ProcessStep.process_id == step.process_id).order_by(ProcessStep.position)
        ).all()
        ordered = [s for s in siblings if s.id != step.id]
        ordered.insert(min(changes.pop("position"), len(ordered)), step)
        for i, s in enumerate(ordered):
            s.position = i
    else:
        changes.pop("position", None)
    for k, v in changes.items():
        setattr(step, k, v)
    audit.record(
        session,
        workspace_id=project.workspace_id,
        actor=user,
        action="process.step_updated",
        entity_type="step",
        entity_id=step.id,
        summary=f"Zmieniono krok {step.code} „{step.name}”",
    )
    return step


@router.delete(
    "/steps/{step_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Usuń krok procesu (administrator lub lider procesu); tylko krok bez storek",
)
def delete_step(step_id: uuid.UUID, session: SessionDep, user: UserDep):
    step = _get_or_404(session, ProcessStep, step_id)
    process, project = _structure_process(session, user, step.process_id, lead_allowed=True)
    used = session.scalar(select(func.count()).select_from(Artifact).where(Artifact.step_id == step.id))
    if used:
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            f"Do kroku {step.code} są przypięte elementy ({used}). Najpierw przenieś je do innego kroku.",
        )
    code, name = step.code, step.name
    process.steps.remove(step)
    session.flush()
    for i, s in enumerate(process.steps):
        s.position = i
    audit.record(
        session,
        workspace_id=project.workspace_id,
        actor=user,
        action="process.step_removed",
        entity_type="process",
        entity_id=process.id,
        summary=f"Usunięto krok {code} „{name}” z procesu „{process.name}”",
    )
