"""Zależności API: sesja, bieżący użytkownik, kontrola uprawnień, ładowanie encji."""

import uuid
from typing import Annotated

from fastapi import Depends, Header, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.db import get_session
from app.models import (
    Artifact,
    Membership,
    Process,
    ProcessStep,
    Project,
    Role,
    StoryTemplate,
    Team,
    TeamMember,
    User,
)
from app.models.enums import ROLE_LABEL_PL
from app.services.access import Access, accessible_project_ids, project_role  # noqa: F401 — używane też w trasach

# scope="function": commit sesji wykonuje się przed wysłaniem odpowiedzi. Domyślnie (scope="request")
# FastAPI zamyka zależności z yield dopiero po wysłaniu odpowiedzi — przeglądarka mogła wtedy pobrać
# dane ponownie, zanim zmiana trafiła do bazy, i pokazać stan sprzed zapisu (losowy błąd e2e w CI).
SessionDep = Annotated[Session, Depends(get_session, scope="function")]


def get_current_user(
    session: SessionDep,
    x_user_email: Annotated[str | None, Header()] = None,
    x_user_name: Annotated[str | None, Header()] = None,
) -> User:
    settings = get_settings()
    if settings.auth_mode != "dev":
        # Docelowo: weryfikacja tokenu Bearer (OIDC) i odczyt adresu e-mail z oświadczeń tokenu.
        raise HTTPException(status.HTTP_501_NOT_IMPLEMENTED, "Tryb uwierzytelniania OIDC nie jest jeszcze wdrożony.")
    email = (x_user_email or settings.dev_user_email).strip().lower()
    admins = {e.strip().lower() for e in settings.admin_emails}
    user = session.scalar(select(User).where(User.email == email))
    if user is None:
        # Konta zakłada administrator (ADR-32, Z16-4). Wyjątek: użytkownik domyślny trybu dev i adresy
        # z AWB_ADMIN_EMAILS — inaczej pustej instalacji nie dałoby się uruchomić.
        if email != settings.dev_user_email.strip().lower() and email not in admins:
            raise HTTPException(
                status.HTTP_403_FORBIDDEN,
                f"Nie ma konta dla adresu {email}. Poproś administratora o dodanie w Ustawieniach → Użytkownicy.",
            )
        user = User(email=email, display_name=x_user_name or settings.dev_user_name)
        session.add(user)
        session.flush()
    if not user.is_active:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Konto jest nieaktywne.")
    if not user.is_admin and email in admins:
        user.is_admin = True
    return user


UserDep = Annotated[User, Depends(get_current_user)]


class Page:
    def __init__(
        self,
        limit: Annotated[int, Query(ge=1)] = 50,
        offset: Annotated[int, Query(ge=0)] = 0,
    ):
        self.limit = min(limit, get_settings().api_page_size_max)
        self.offset = offset


PageDep = Annotated[Page, Depends()]


def require_role(
    session: Session, user: User, workspace_id: uuid.UUID, minimum: Role, project_id: uuid.UUID | None = None
) -> Access:
    """Brak członkostwa → 404 (nie ujawniamy istnienia zasobu); za niska rola → 403.

    Z `project_id` liczy się rola w zespole tego projektu (ADR-32): osoba spoza zespołu projektu dostaje 404, nawet
    jeśli ma dostęp do przestrzeni przez inny projekt. Bez `project_id` — rola w przestrzeni (elementy wspólne)."""
    membership = session.get(Membership, (workspace_id, user.id))
    if membership is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Nie znaleziono zasobu.")
    role = membership.role
    if project_id is not None:
        role = project_role(session, user, session.get(Project, project_id))
        if role is None:
            raise HTTPException(status.HTTP_404_NOT_FOUND, "Nie znaleziono zasobu.")
    if role.level < minimum.level:
        needed, has = ROLE_LABEL_PL[minimum.value], ROLE_LABEL_PL[role.value]
        raise HTTPException(status.HTTP_403_FORBIDDEN, f"Wymagana rola co najmniej „{needed}”, masz „{has}”.")
    return Access(workspace_id, user.id, role, project_id)


def require_artifact_role(session: Session, user: User, artifact: Artifact, minimum: Role) -> Access:
    """Rola wobec artefaktu: w jego projekcie, a dla elementu wspólnego przestrzeni — w przestrzeni (ADR-32)."""
    return require_role(session, user, artifact.workspace_id, minimum, artifact.project_id)


def require_admin(user: User) -> None:
    if not user.is_admin:
        raise HTTPException(
            status.HTTP_403_FORBIDDEN, "Przestrzenie, projekty i procesy tworzy i zmienia administrator systemu."
        )


def require_structure_admin(session: Session, user: User, workspace_id: uuid.UUID) -> None:
    """Zmiany struktury (projekty, procesy, kroki): tylko administrator; członkowi bez tej roli — 403, obcemu — 404."""
    if user.is_admin:
        return
    require_role(session, user, workspace_id, Role.viewer)
    require_admin(user)


def require_process_editor(session: Session, user: User, process: Process, workspace_id: uuid.UUID) -> None:
    """Kroki procesu zmienia administrator albo lider tego procesu (ADR-17), o ile należy do zespołu przestrzeni."""
    if user.is_admin:
        return
    require_role(session, user, workspace_id, Role.viewer, process.project_id)
    if process.lead_id != user.id:
        raise HTTPException(
            status.HTTP_403_FORBIDDEN, "Kroki procesu zmienia administrator systemu albo lider tego procesu."
        )


def load_team(session: Session, user: User, team_id: uuid.UUID) -> Team:
    """Zespół widzi administrator i jego członkowie; obcy — 404 (ADR-18)."""
    team = session.get(Team, team_id)
    if team is None or (not user.is_admin and session.get(TeamMember, (team_id, user.id)) is None):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Nie znaleziono zasobu.")
    return team


def require_team_manager(session: Session, user: User, team_id: uuid.UUID) -> Team:
    """Skład zespołu ustala jego lider albo administrator; pozostali członkowie — 403, obcy — 404."""
    team = load_team(session, user, team_id)
    if user.is_admin and session.get(TeamMember, (team_id, user.id)) is None:
        return team
    if session.get(TeamMember, (team_id, user.id)).role != Role.owner:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Skład zespołu zmienia jego lider albo administrator systemu.")
    return team


# Zależności „uprawnienia przed walidacją”: FastAPI wykonuje je przed sprawdzeniem treści żądania, więc osoba bez
# uprawnień dostaje 403/404 od razu, a nie 422 o brakujących polach. Same handlery nadal sprawdzają uprawnienia.
def admin_only(user: UserDep) -> None:
    require_admin(user)


def structure_admin_in_workspace(workspace_id: uuid.UUID, session: SessionDep, user: UserDep) -> None:
    require_structure_admin(session, user, workspace_id)


def structure_admin_in_project(project_id: uuid.UUID, session: SessionDep, user: UserDep) -> None:
    project = session.get(Project, project_id)
    if project is not None:
        require_structure_admin(session, user, project.workspace_id)


def _get_or_404[T](session: Session, model: type[T], obj_id: uuid.UUID) -> T:
    obj = session.get(model, obj_id)
    if obj is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Nie znaleziono zasobu.")
    return obj


def load_project(session: Session, user: User, project_id: uuid.UUID, minimum: Role) -> Project:
    project = _get_or_404(session, Project, project_id)
    require_role(session, user, project.workspace_id, minimum, project.id)
    return project


def load_process(session: Session, user: User, process_id: uuid.UUID, minimum: Role) -> tuple[Process, Project]:
    process = _get_or_404(session, Process, process_id)
    project = load_project(session, user, process.project_id, minimum)
    return process, project


def load_step(session: Session, user: User, step_id: uuid.UUID, minimum: Role) -> tuple[ProcessStep, Project]:
    step = _get_or_404(session, ProcessStep, step_id)
    _, project = load_process(session, user, step.process_id, minimum)
    return step, project


def load_artifact(session: Session, user: User, artifact_id: uuid.UUID, minimum: Role) -> Artifact:
    artifact = _get_or_404(session, Artifact, artifact_id)
    require_artifact_role(session, user, artifact, minimum)
    return artifact


def load_story_template(session: Session, user: User, template_id: uuid.UUID, minimum: Role) -> StoryTemplate:
    """Szablon storki przestrzeni; zmiany — lider zespołu (rola „owner” w przestrzeni)."""
    template = _get_or_404(session, StoryTemplate, template_id)
    require_role(session, user, template.workspace_id, minimum)
    return template


def is_project_team_lead(session: Session, user: User, project: Project) -> bool:
    """Czy użytkownik jest liderem zespołu projektu (rola „owner” w zespole przypisanym do projektu, ADR-18)."""
    if not project.team_id:
        return False
    m = session.get(TeamMember, (project.team_id, user.id))
    return m is not None and m.role == Role.owner


def require_project_team_lead(
    session: Session,
    user: User,
    project: Project,
    message: str = "Lidera procesu wskazuje administrator albo lider zespołu projektu.",
) -> None:
    """Administrator albo lider zespołu projektu (ADR-18): wskazanie lidera procesu, panel „Zużycie AI” (ADR-26).

    Obcy — 404, pozostali — 403 z komunikatem `message`."""
    if user.is_admin:
        return
    require_role(session, user, project.workspace_id, Role.viewer, project.id)
    if not is_project_team_lead(session, user, project):
        raise HTTPException(status.HTTP_403_FORBIDDEN, message)


def load_project_or_admin(session: Session, user: User, project_id: uuid.UUID, minimum: Role) -> tuple[Project, bool]:
    """Projekt dla członka przestrzeni z rolą `minimum` albo administratora (struktura, np. sprinty — ADR-27) i
    znacznik członkostwa — administrator spoza przestrzeni nie widzi treści (ADR-16)."""
    project = _get_or_404(session, Project, project_id)
    member = project_role(session, user, project) is not None
    if not (user.is_admin and not member):
        require_role(session, user, project.workspace_id, minimum, project.id)
    return project, member


def load_project_for_lead(session: Session, user: User, project_id: uuid.UUID, message: str) -> tuple[Project, bool]:
    """Projekt dla lidera zespołu projektu albo administratora (`require_project_team_lead`) i znacznik, czy użytkownik
    jest członkiem przestrzeni — administrator spoza niej nie widzi treści (ADR-16)."""
    project = _get_or_404(session, Project, project_id)
    require_project_team_lead(session, user, project, message)
    return project, project_role(session, user, project) is not None
