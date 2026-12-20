"""Zespoły, dostęp do przestrzeni i liderzy procesów (ADR-17, ADR-18, ADR-28).

Zespół zakłada administrator; skład ustala lider zespołu. Projekt ma przypisany jeden zespół, a dostęp do przestrzeni
(`memberships`) wynika z zespołów jej projektów — najwyższa rola, jaką osoba ma w którymś z nich. Tabela `memberships`
jest więc pochodna: zmienia ją tylko `sync_workspace_access`, a kontrola uprawnień (`api/deps.py`) zostaje bez zmian.
"""

import uuid

from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Membership, Process, ProcessStep, Project, Role, Team, TeamMember, User


def user_by_email(session: Session, email: str, display_name: str | None) -> User:
    """Użytkownik o danym adresie; nowy, jeśli jeszcze go nie ma (tryb dev — docelowo z katalogu OIDC)."""
    email = email.lower()
    found = session.scalar(select(User).where(User.email == email))
    if found is None:
        found = User(email=email, display_name=display_name or email.split("@")[0])
        session.add(found)
        session.flush()
    return found


def person(session: Session, user_id: uuid.UUID | None, email: str | None, display_name: str | None) -> User:
    """Osoba wskazana z katalogu (`user_id`) albo spoza niego (`email`)."""
    if user_id is not None:
        found = session.get(User, user_id)
        if found is None or not found.is_active:
            raise HTTPException(status.HTTP_404_NOT_FOUND, "Nie znaleziono takiej osoby.")
        return found
    if email:
        return user_by_email(session, email, display_name)
    raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "Wskaż osobę z listy albo podaj jej adres e-mail.")


def workspaces_of(session: Session, team_id: uuid.UUID) -> list[uuid.UUID]:
    """Przestrzenie, do których zespół daje dostęp (przez przypisane projekty)."""
    return list(session.scalars(select(Project.workspace_id).where(Project.team_id == team_id).distinct()))


def sync_workspace_access(session: Session, workspace_id: uuid.UUID) -> None:
    """Uzgadnia członkostwo w przestrzeni z zespołami jej projektów (najwyższa rola wygrywa)."""
    session.flush()
    rows = session.execute(
        select(TeamMember.user_id, TeamMember.role)
        .join(Project, Project.team_id == TeamMember.team_id)
        .where(Project.workspace_id == workspace_id)
    ).all()
    wanted: dict[uuid.UUID, Role] = {}
    for user_id, role in rows:
        if user_id not in wanted or role.level > wanted[user_id].level:
            wanted[user_id] = role
    current = {m.user_id: m for m in session.scalars(select(Membership).where(Membership.workspace_id == workspace_id))}
    for user_id, m in current.items():
        if user_id not in wanted:
            session.delete(m)
        elif m.role != wanted[user_id]:
            m.role = wanted[user_id]
    for user_id, role in wanted.items():
        if user_id not in current:
            session.add(Membership(workspace_id=workspace_id, user_id=user_id, role=role))
    session.flush()


def sync_team_access(session: Session, team_id: uuid.UUID) -> None:
    session.flush()
    for ws_id in workspaces_of(session, team_id):
        sync_workspace_access(session, ws_id)


def team_role(session: Session, team_id: uuid.UUID, user_id: uuid.UUID) -> Role | None:
    m = session.get(TeamMember, (team_id, user_id))
    return m.role if m else None


# Najniższa rola w zespole projektu, z którą można prowadzić proces (ADR-28): lider procesu pisze storki.
PROCESS_LEAD_MIN_ROLE = Role.analyst


def ensure_leader(session: Session, team: Team, user: User) -> Role | None | bool:
    """Lider procesu ma w zespole projektu co najmniej rolę analityka (ADR-28, zmienia ADR-17/18).

    Wskazanie lidera procesu NIE nadaje roli lidera zespołu — ta obejmuje wszystkie procesy przestrzeni, a lider
    procesu ma dodatkowe uprawnienia tylko w swoim procesie. Zwraca False, gdy nic się nie zmieniło; poprzednią rolę,
    gdy ją podniesiono (kontrybutor lub czytelnik → analityk).
    """
    m = session.get(TeamMember, (team.id, user.id))
    if m is None:
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            f"{user.display_name} nie należy do zespołu „{team.name}” — najpierw dodaj tę osobę.",
        )
    if m.role.level < PROCESS_LEAD_MIN_ROLE.level:
        previous, m.role = m.role, PROCESS_LEAD_MIN_ROLE
        return previous
    return False


def led_processes(session: Session, team_id: uuid.UUID, user_id: uuid.UUID) -> list[str]:
    """Nazwy procesów w projektach zespołu, którym przewodzi dana osoba."""
    return list(
        session.scalars(
            select(Process.name)
            .join(Project, Project.id == Process.project_id)
            .where(Project.team_id == team_id, Process.lead_id == user_id, Process.archived.is_(False))
            .order_by(Process.name)
        )
    )


def keep_process_leads(session: Session, team_id: uuid.UUID, user_id: uuid.UUID) -> None:
    """Lidera procesu nie można usunąć z zespołu ani obniżyć mu roli poniżej analityka — najpierw zmień lidera
    procesu (ADR-28)."""
    names = led_processes(session, team_id, user_id)
    if names:
        listed = ", ".join(f"„{n}”" for n in names)
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            f"Ta osoba jest liderem procesu {listed}. Najpierw wskaż temu procesowi innego lidera.",
        )


def keep_an_owner(session: Session, team_id: uuid.UUID) -> None:
    owners = session.scalar(
        select(func.count()).select_from(TeamMember).where(TeamMember.team_id == team_id, TeamMember.role == Role.owner)
    )
    if owners <= 1:
        raise HTTPException(status.HTTP_409_CONFLICT, "Zespół musi mieć co najmniej jednego lidera.")


def leads_outside(session: Session, project_id: uuid.UUID, team_id: uuid.UUID | None) -> list[str]:
    """Procesy projektu, których lider nie należy do wskazanego zespołu (blokuje zmianę zespołu projektu)."""
    procs = session.scalars(select(Process).where(Process.project_id == project_id, Process.lead_id.is_not(None)))
    return [
        f"„{p.name}” ({p.lead.display_name})"
        for p in procs
        if team_id is None or session.get(TeamMember, (team_id, p.lead_id)) is None
    ]


def led_step_ids(session: Session, user_id: uuid.UUID, project_id: uuid.UUID) -> set[uuid.UUID]:
    """Kroki procesów projektu, które prowadzi dana osoba (ADR-28)."""
    led = led_process_ids(session, user_id, project_id)
    if not led:
        return set()
    return set(session.scalars(select(ProcessStep.id).where(ProcessStep.process_id.in_(led))))


def led_process_ids(session: Session, user_id: uuid.UUID, project_id: uuid.UUID) -> set[uuid.UUID]:
    """Procesy projektu, które prowadzi dana osoba (ADR-28: uprawnienia lidera procesu dotyczą tylko ich)."""
    return set(
        session.scalars(
            select(Process.id).where(
                Process.project_id == project_id, Process.lead_id == user_id, Process.archived.is_(False)
            )
        )
    )
