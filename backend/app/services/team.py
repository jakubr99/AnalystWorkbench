"""Zespół przestrzeni i liderzy procesów (ADR-17)."""

import uuid

from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Membership, Process, Project, Role, User


def user_by_email(session: Session, email: str, display_name: str | None) -> User:
    """Użytkownik o danym adresie; nowy, jeśli jeszcze go nie ma (tryb dev — docelowo z katalogu OIDC)."""
    email = email.lower()
    found = session.scalar(select(User).where(User.email == email))
    if found is None:
        found = User(email=email, display_name=display_name or email.split("@")[0])
        session.add(found)
        session.flush()
    return found


def ensure_leader(session: Session, workspace_id: uuid.UUID, user: User) -> Role | None | bool:
    """Lider procesu ma w zespole przestrzeni rolę lidera.

    Zwraca False, gdy nic się nie zmieniło; None, gdy osoba dopiero dołączyła; poprzednią rolę, gdy ją podniesiono.
    """
    m = session.get(Membership, (workspace_id, user.id))
    if m is None:
        session.add(Membership(workspace_id=workspace_id, user_id=user.id, role=Role.owner))
        session.flush()
        return None
    if m.role != Role.owner:
        previous, m.role = m.role, Role.owner
        return previous
    return False


def led_processes(session: Session, workspace_id: uuid.UUID, user_id: uuid.UUID) -> list[str]:
    """Nazwy procesów w przestrzeni, którym przewodzi dana osoba."""
    return list(
        session.scalars(
            select(Process.name)
            .join(Project, Project.id == Process.project_id)
            .where(Project.workspace_id == workspace_id, Process.lead_id == user_id)
            .order_by(Process.name)
        )
    )


def keep_process_leads(session: Session, workspace_id: uuid.UUID, user_id: uuid.UUID) -> None:
    """Lidera procesu nie można usunąć z zespołu ani odebrać mu roli lidera — najpierw zmień lidera procesu."""
    names = led_processes(session, workspace_id, user_id)
    if names:
        listed = ", ".join(f"„{n}”" for n in names)
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            f"Ta osoba jest liderem procesu {listed}. Najpierw wskaż temu procesowi innego lidera.",
        )


def keep_an_owner(session: Session, workspace_id: uuid.UUID) -> None:
    owners = session.scalar(
        select(func.count())
        .select_from(Membership)
        .where(Membership.workspace_id == workspace_id, Membership.role == Role.owner)
    )
    if owners <= 1:
        raise HTTPException(status.HTTP_409_CONFLICT, "Przestrzeń musi mieć co najmniej jednego lidera (właściciela).")
