"""Trwałe usuwanie struktury: przestrzeń, projekt, proces (tylko administrator, ADR-35)."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Query, status

from app.api.deps import SessionDep, UserDep, _get_or_404, require_admin, require_structure_admin
from app.models import Process, Project, User, Workspace
from app.schemas import DeletionEntry, DeletionPreview
from app.services import deletion as svc

router = APIRouter(tags=["Administracja"])

Confirm = Annotated[str, Query(description="Nazwa usuwanego elementu — potwierdzenie", max_length=200)]


def _workspace(session, user: User, workspace_id: uuid.UUID) -> svc.Scope:
    require_structure_admin(session, user, workspace_id)
    return svc.workspace_scope(session, _get_or_404(session, Workspace, workspace_id))


def _project(session, user: User, project_id: uuid.UUID) -> svc.Scope:
    project = _get_or_404(session, Project, project_id)
    require_structure_admin(session, user, project.workspace_id)
    return svc.project_scope(project)


def _process(session, user: User, process_id: uuid.UUID) -> svc.Scope:
    process = _get_or_404(session, Process, process_id)
    project = _get_or_404(session, Project, process.project_id)
    require_structure_admin(session, user, project.workspace_id)
    return svc.process_scope(session, process, project)


@router.get(
    "/admin/workspaces/{workspace_id}/deletion",
    response_model=DeletionPreview,
    summary="Co zniknie po usunięciu przestrzeni (administrator)",
)
def preview_workspace(workspace_id: uuid.UUID, session: SessionDep, user: UserDep):
    return svc.preview(session, _workspace(session, user, workspace_id))


@router.get(
    "/admin/projects/{project_id}/deletion",
    response_model=DeletionPreview,
    summary="Co zniknie po usunięciu projektu (administrator)",
)
def preview_project(project_id: uuid.UUID, session: SessionDep, user: UserDep):
    return svc.preview(session, _project(session, user, project_id))


@router.get(
    "/admin/processes/{process_id}/deletion",
    response_model=DeletionPreview,
    summary="Co zniknie po usunięciu procesu (administrator)",
)
def preview_process(process_id: uuid.UUID, session: SessionDep, user: UserDep):
    return svc.preview(session, _process(session, user, process_id))


@router.delete(
    "/workspaces/{workspace_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Trwale usuń przestrzeń z całą zawartością (administrator)",
)
def delete_workspace(workspace_id: uuid.UUID, confirm: Confirm, session: SessionDep, user: UserDep):
    svc.delete_scope(session, _workspace(session, user, workspace_id), actor=user, confirm=confirm)


@router.delete(
    "/projects/{project_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Trwale usuń projekt z całą zawartością (administrator); elementy wspólne przestrzeni zostają",
)
def delete_project(project_id: uuid.UUID, confirm: Confirm, session: SessionDep, user: UserDep):
    svc.delete_scope(session, _project(session, user, project_id), actor=user, confirm=confirm)


@router.delete(
    "/processes/{process_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Trwale usuń proces z krokami i storkami (administrator); biblioteka i źródła projektu zostają",
)
def delete_process(process_id: uuid.UUID, confirm: Confirm, session: SessionDep, user: UserDep):
    svc.delete_scope(session, _process(session, user, process_id), actor=user, confirm=confirm)


@router.get(
    "/admin/deletions",
    response_model=list[DeletionEntry],
    summary="Ostatnie trwałe usunięcia: kto, co i kiedy (administrator)",
)
def list_deletions(session: SessionDep, user: UserDep):
    require_admin(user)
    return svc.recent(session)
