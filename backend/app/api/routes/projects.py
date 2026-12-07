"""Projekty, procesy i kroki procesów."""

import uuid

from fastapi import APIRouter, HTTPException, status
from sqlalchemy import func, select

from app.api.deps import SessionDep, UserDep, load_process, load_project, load_step, require_role
from app.models import Process, ProcessStep, Project, Role
from app.schemas import (
    ProcessCreate,
    ProcessOut,
    ProjectCreate,
    ProjectOut,
    ProjectUpdate,
    StepCreate,
    StepOut,
    StepUpdate,
)
from app.services import audit

router = APIRouter(tags=["Projekty i procesy"])


@router.get("/workspaces/{workspace_id}/projects", response_model=list[ProjectOut])
def list_projects(workspace_id: uuid.UUID, session: SessionDep, user: UserDep, include_archived: bool = False):
    require_role(session, user, workspace_id, Role.viewer)
    q = select(Project).where(Project.workspace_id == workspace_id)
    if not include_archived:
        q = q.where(Project.archived.is_(False))
    return session.scalars(q.order_by(Project.name)).all()


@router.post("/workspaces/{workspace_id}/projects", response_model=ProjectOut, status_code=status.HTTP_201_CREATED)
def create_project(workspace_id: uuid.UUID, body: ProjectCreate, session: SessionDep, user: UserDep):
    require_role(session, user, workspace_id, Role.analyst)
    if session.scalar(select(Project.id).where(Project.workspace_id == workspace_id, Project.key == body.key)):
        raise HTTPException(status.HTTP_409_CONFLICT, f"Projekt o kluczu „{body.key}” już istnieje.")
    project = Project(workspace_id=workspace_id, **body.model_dump())
    session.add(project)
    session.flush()
    audit.record(
        session,
        workspace_id=workspace_id,
        actor=user,
        action="project.created",
        entity_type="project",
        entity_id=project.id,
        summary=f"Utworzono projekt {project.key} „{project.name}”",
    )
    return project


@router.get("/projects/{project_id}", response_model=ProjectOut)
def get_project(project_id: uuid.UUID, session: SessionDep, user: UserDep):
    return load_project(session, user, project_id, Role.viewer)


@router.patch("/projects/{project_id}", response_model=ProjectOut)
def update_project(project_id: uuid.UUID, body: ProjectUpdate, session: SessionDep, user: UserDep):
    project = load_project(session, user, project_id, Role.analyst)
    changes = body.model_dump(exclude_unset=True)
    for k, v in changes.items():
        setattr(project, k, v)
    if changes:
        audit.record(
            session,
            workspace_id=project.workspace_id,
            actor=user,
            action="project.updated",
            entity_type="project",
            entity_id=project.id,
            summary=f"Zmieniono projekt {project.key}: {', '.join(sorted(changes))}",
        )
    return project


@router.get("/projects/{project_id}/processes", response_model=list[ProcessOut])
def list_processes(project_id: uuid.UUID, session: SessionDep, user: UserDep):
    load_project(session, user, project_id, Role.viewer)
    return session.scalars(select(Process).where(Process.project_id == project_id).order_by(Process.name)).all()


@router.post("/projects/{project_id}/processes", response_model=ProcessOut, status_code=status.HTTP_201_CREATED)
def create_process(project_id: uuid.UUID, body: ProcessCreate, session: SessionDep, user: UserDep):
    project = load_project(session, user, project_id, Role.analyst)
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


@router.post("/processes/{process_id}/steps", response_model=StepOut, status_code=status.HTTP_201_CREATED)
def add_step(process_id: uuid.UUID, body: StepCreate, session: SessionDep, user: UserDep):
    process, project = load_process(session, user, process_id, Role.analyst)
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
    step, project = load_step(session, user, step_id, Role.analyst)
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
