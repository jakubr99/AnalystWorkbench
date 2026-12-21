"""Katalog użytkowników (ADR-32, Z16-1…Z16-4): konta zakłada i zmienia tylko administrator systemu.

Użytkownika nie usuwamy, gdy zostawił ślady pracy (dziennik audytu jest tylko do dopisywania, a storki, wersje i
decyzje wskazują autora) — wtedy dezaktywacja: znika z list wyboru i zespołów, nie może się zalogować.
"""

import uuid

from fastapi import HTTPException, status
from sqlalchemy import exists, func, select
from sqlalchemy.orm import Session

from app.db import Base
from app.models import Process, Project, Role, Team, TeamMember, User
from app.services import audit
from app.services import team as team_svc

# Tabele pochodne od zespołów — nie są „śladem pracy”: dezaktywacja i usunięcie i tak je czyszczą.
_NOT_TRACES = {"memberships", "team_members"}


def normalize_email(email: str) -> str:
    return email.strip().lower()


def _check_unique(session: Session, email: str, except_id: uuid.UUID | None = None) -> None:
    stmt = select(User.id).where(User.email == email)
    if except_id is not None:
        stmt = stmt.where(User.id != except_id)
    if session.scalar(stmt):
        raise HTTPException(status.HTTP_409_CONFLICT, f"Użytkownik z adresem {email} już istnieje.")


def has_traces(session: Session, user_id: uuid.UUID) -> bool:
    """Czy osoba coś zrobiła albo coś jej przypisano (autor, właściciel, decyzja, wpis w historii…)."""
    for table in Base.metadata.sorted_tables:
        if table.name in _NOT_TRACES:
            continue
        for fk in table.foreign_keys:
            if fk.column.table.name == "users" and session.scalar(select(exists().where(fk.parent == user_id))):
                return True
    return False


def teams_of(session: Session, user_id: uuid.UUID) -> list[tuple[Team, Role]]:
    return list(
        session.execute(
            select(Team, TeamMember.role)
            .join(TeamMember, TeamMember.team_id == Team.id)
            .where(TeamMember.user_id == user_id)
            .order_by(Team.name)
        ).tuples()
    )


def create_user(session: Session, *, actor: User, email: str, display_name: str, is_admin: bool) -> User:
    email = normalize_email(email)
    _check_unique(session, email)
    user = User(email=email, display_name=display_name.strip(), is_admin=is_admin)
    session.add(user)
    session.flush()
    _record(session, actor, user, "user.created", f"Dodano użytkownika {user.display_name} ({user.email})")
    return user


def update_user(
    session: Session,
    user: User,
    *,
    actor: User,
    email: str | None,
    display_name: str | None,
    is_admin: bool | None,
) -> User:
    changes: list[str] = []
    if email is not None and normalize_email(email) != user.email:
        email = normalize_email(email)
        _check_unique(session, email, user.id)
        changes.append(f"e-mail {user.email} → {email}")
        user.email = email
    if display_name is not None and display_name.strip() != user.display_name:
        changes.append(f"nazwa „{user.display_name}” → „{display_name.strip()}”")
        user.display_name = display_name.strip()
    if is_admin is not None and is_admin != user.is_admin:
        if not is_admin:
            _keep_an_admin(session, user)
        changes.append("nadano rolę administratora" if is_admin else "odebrano rolę administratora")
        user.is_admin = is_admin
    if changes:
        session.flush()
        _record(session, actor, user, "user.updated", f"Użytkownik {user.display_name}: " + ", ".join(changes))
    return user


def _keep_an_admin(session: Session, user: User) -> None:
    others = session.scalar(
        select(func.count()).select_from(User).where(User.is_admin, User.is_active, User.id != user.id)
    )
    if not others:
        raise HTTPException(status.HTTP_409_CONFLICT, "W systemie musi zostać co najmniej jeden aktywny administrator.")


def _leave_teams(session: Session, user: User) -> list[str]:
    """Usuwa osobę ze wszystkich zespołów; blokuje, gdy prowadzi proces albo jest jedynym liderem zespołu."""
    led = list(
        session.scalars(
            select(Process.name)
            .join(Project, Project.id == Process.project_id)
            .where(Process.lead_id == user.id, Process.archived.is_(False), Project.archived.is_(False))
            .order_by(Process.name)
        )
    )
    if led:
        listed = ", ".join(f"„{n}”" for n in led)
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            f"{user.display_name} prowadzi proces {listed}. Najpierw wskaż temu procesowi innego lidera.",
        )
    left: list[str] = []
    for team, role in teams_of(session, user.id):
        if role == Role.owner:
            try:
                team_svc.keep_an_owner(session, team.id)
            except HTTPException:
                raise HTTPException(
                    status.HTTP_409_CONFLICT,
                    f"{user.display_name} jest jedynym liderem zespołu „{team.name}”. "
                    "Najpierw wskaż w tym zespole innego lidera.",
                ) from None
        team.members.remove(session.get(TeamMember, (team.id, user.id)))
        left.append(team.name)
        team_svc.sync_team_access(session, team.id)
    return left


def deactivate_user(session: Session, user: User, *, actor: User) -> User:
    if user.id == actor.id:
        raise HTTPException(status.HTTP_409_CONFLICT, "Nie możesz dezaktywować własnego konta.")
    if not user.is_active:
        return user
    if user.is_admin:
        _keep_an_admin(session, user)
    left = _leave_teams(session, user)
    user.is_active = False
    session.flush()
    teams = f"; usunięto z zespołów: {', '.join(left)}" if left else ""
    _record(session, actor, user, "user.deactivated", f"Dezaktywowano użytkownika {user.display_name}{teams}")
    return user


def activate_user(session: Session, user: User, *, actor: User) -> User:
    if not user.is_active:
        user.is_active = True
        session.flush()
        _record(session, actor, user, "user.activated", f"Aktywowano użytkownika {user.display_name} (bez zespołów)")
    return user


def delete_user(session: Session, user: User, *, actor: User) -> None:
    if user.id == actor.id:
        raise HTTPException(status.HTTP_409_CONFLICT, "Nie możesz usunąć własnego konta.")
    if has_traces(session, user.id):
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            f"{user.display_name} ma już ślady pracy w systemie (historia, storki, decyzje) — "
            "zamiast usuwać, dezaktywuj konto.",
        )
    if user.is_admin:
        _keep_an_admin(session, user)
    _leave_teams(session, user)
    _record(session, actor, user, "user.deleted", f"Usunięto użytkownika {user.display_name} ({user.email})")
    session.delete(user)
    session.flush()


def _record(session: Session, actor: User, user: User, action: str, summary: str) -> None:
    audit.record(
        session,
        workspace_id=None,
        actor=actor,
        action=action,
        entity_type="user",
        entity_id=user.id,
        summary=summary,
        data={"email": user.email},
    )
