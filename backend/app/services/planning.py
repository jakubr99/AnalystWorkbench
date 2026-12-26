"""Planowanie (iteracja 12, ADR-27): sprinty projektu, termin gotowości storki, przeniesienia i zamknięcie sprintu.

Termin gotowości nie jest zapisywany — liczy go ten moduł przy odczycie: termin ręczny (`artifacts.due_date`) ma
pierwszeństwo (Z12-8), inaczej start sprintu minus bufor gotowości w dniach roboczych: pon–pt bez świąt ustawowych
z kalendarza `AWB_WORKDAY_CALENDAR` (ADR-38; wcześniej Z12-4 pomijało święta).
Stany sprintu „planowany” / „trwa” / „do zamknięcia” / „przeterminowany” wynikają z dat i storek; zapisane jest tylko
zamknięcie zatwierdzone przez lidera (Z12-2).
"""

import uuid
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from functools import cache
from zoneinfo import ZoneInfo

from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.db import utcnow
from app.models import Artifact, ArtifactStatus, ArtifactType, AuditEvent, Project, Sprint, User
from app.services import audit

TIMEZONE = ZoneInfo("Europe/Warsaw")
S = ArtifactStatus
# Gotowa = zatwierdzona albo przekazana do realizacji; wstrzymana i anulowana nie mają terminu (sekcja 3 planu).
READY = frozenset({S.approved, S.handed_over})
NO_DUE = frozenset({S.on_hold, S.cancelled})
IN_PROGRESS = frozenset({S.draft, S.in_analysis, S.changes_requested})

MONTHS_GEN = (
    "stycznia", "lutego", "marca", "kwietnia", "maja", "czerwca",
    "lipca", "sierpnia", "września", "października", "listopada", "grudnia",
)  # fmt: skip


def today() -> date:
    """Dzisiejsza data w strefie banku (jak doba limitu AI)."""
    return datetime.now(TIMEZONE).date()


# ---------------------------------------------------------------- dni robocze


def _easter(year: int) -> date:
    """Wielkanoc (kalendarz gregoriański, algorytm Meeusa/Jonesa/Butchera)."""
    a, b, c = year % 19, year // 100, year % 100
    d, e = divmod(b, 4)
    g = (8 * b + 13) // 25
    h = (19 * a + b - d - g + 15) % 30
    i, k = divmod(c, 4)
    m = (32 + 2 * e + 2 * i - h - k) % 7
    n = (a + 11 * h + 22 * m) // 451
    month, day = divmod(h + m - 7 * n + 114, 31)
    return date(year, month, day + 1)


@cache
def holidays(year: int, calendar: str = "pl") -> frozenset[date]:
    """Dni wolne od pracy z kalendarza (ADR-38). `pl` — święta ustawowe w Polsce, `none` — tylko weekendy.

    Lista dni to dane kalendarza, nie interpretacja przepisów; zmiana ustawy = zmiana tej funkcji.
    """
    if calendar != "pl":
        return frozenset()
    fixed = [(1, 1), (1, 6), (5, 1), (5, 3), (8, 15), (11, 1), (11, 11), (12, 25), (12, 26)]
    if year >= 2025:
        fixed.append((12, 24))  # Wigilia — dzień wolny od 2025 r.
    easter = _easter(year)
    movable = [easter, easter + timedelta(days=1), easter + timedelta(days=49), easter + timedelta(days=60)]
    return frozenset([date(year, m, d) for m, d in fixed] + movable)


def is_workday(d: date) -> bool:
    return d.weekday() < 5 and d not in holidays(d.year, get_settings().workday_calendar)


def add_workdays(d: date, n: int) -> date:
    """Dzień roboczy o `n` dni roboczych później (n < 0 — wcześniej); n = 0 zwraca `d` bez zmian."""
    step = 1 if n >= 0 else -1
    left = abs(n)
    while left:
        d += timedelta(days=step)
        if is_workday(d):
            left -= 1
    return d


def workdays_between(start: date, end: date) -> int:
    """Liczba dni roboczych od `start` (bez) do `end` (z nim); ujemna, gdy `end` jest wcześniej."""
    if end == start:
        return 0
    sign = 1 if end > start else -1
    a, b = (start, end) if sign > 0 else (end, start)
    days = 0
    d = a
    while d < b:
        d += timedelta(days=1)
        if is_workday(d):
            days += 1
    return sign * days


def date_pl(d: date) -> str:
    return f"{d.day} {MONTHS_GEN[d.month - 1]} {d.year}"


def range_pl(a: date, b: date) -> str:
    """„5–9 stycznia” albo „28 grudnia – 3 stycznia”."""
    if a.month == b.month and a.year == b.year:
        return f"{a.day}–{b.day} {MONTHS_GEN[a.month - 1]}"
    return f"{a.day} {MONTHS_GEN[a.month - 1]} – {b.day} {MONTHS_GEN[b.month - 1]}"


# ---------------------------------------------------------------- terminy i stany


def sprint_due(sprint: Sprint | None, project: Project) -> date | None:
    """Termin gotowości storek sprintu: start minus bufor w dniach roboczych (np. pon 11 sty, bufor 2 → czw 7 sty)."""
    if sprint is None or sprint.starts_on is None:
        return None
    return add_workdays(sprint.starts_on, -project.ready_buffer_days)


def sprint_state(sprint: Sprint, not_ready: int, on: date) -> str:
    if sprint.closed_at is not None:
        return "closed"
    if sprint.starts_on is None or sprint.ends_on is None:
        return "undated"
    if on < sprint.starts_on:
        return "planned"
    if on <= sprint.ends_on:
        return "active"
    return "overdue" if not_ready else "to_close"


def not_ready_counts(session: Session, sprint_ids: list[uuid.UUID]) -> dict[uuid.UUID, int]:
    if not sprint_ids:
        return {}
    rows = session.execute(
        select(Artifact.sprint_id, func.count())
        .where(
            Artifact.sprint_id.in_(sprint_ids),
            Artifact.type == ArtifactType.story,
            Artifact.status.not_in(READY | NO_DUE),
        )
        .group_by(Artifact.sprint_id)
    ).all()
    return dict(rows)


def story_counts(session: Session, sprint_ids: list[uuid.UUID]) -> dict[uuid.UUID, tuple[int, int]]:
    """Sprint → (liczba storek z terminem, w tym gotowych)."""
    if not sprint_ids:
        return {}
    rows = session.execute(
        select(Artifact.sprint_id, Artifact.status, func.count())
        .where(Artifact.sprint_id.in_(sprint_ids), Artifact.type == ArtifactType.story, Artifact.status.not_in(NO_DUE))
        .group_by(Artifact.sprint_id, Artifact.status)
    ).all()
    out: dict[uuid.UUID, list[int]] = {}
    for sid, st, n in rows:
        c = out.setdefault(sid, [0, 0])
        c[0] += n
        if st in READY:
            c[1] += n
    return {k: (v[0], v[1]) for k, v in out.items()}


def ready_dates(session: Session, artifact_ids: list[uuid.UUID]) -> dict[uuid.UUID, date]:
    """Dzień ostatniego zatwierdzenia storki (z dziennika audytu) — do oceny „gotowa na czas / po terminie”."""
    if not artifact_ids:
        return {}
    rows = session.execute(
        select(AuditEvent.entity_id, func.max(AuditEvent.occurred_at))
        .where(
            AuditEvent.action == "artifact.status_changed",
            AuditEvent.entity_id.in_([str(i) for i in artifact_ids]),
            AuditEvent.data["to"].astext == S.approved.value,
        )
        .group_by(AuditEvent.entity_id)
    ).all()
    return {uuid.UUID(eid): ts.astimezone(TIMEZONE).date() for eid, ts in rows}


def due_state(artifact: Artifact, due: date | None, project: Project, on: date, ready_on: date | None) -> str:
    if artifact.type != ArtifactType.story or due is None or artifact.status in NO_DUE:
        return "none"
    if artifact.status in READY:
        return "done_late" if ready_on is not None and ready_on > due else "done_on_time"
    if on > due:
        return "overdue"
    if workdays_between(on, due) <= project.due_soon_days:
        return "due_soon"
    return "ok"


@dataclass
class Planning:
    sprint: Sprint | None
    sprint_state: str | None
    due: date | None
    due_source: str | None  # sprint / manual
    due_state: str
    days: int | None  # dni robocze do terminu (ujemne = po terminie)


def planning_for(session: Session, artifacts: list[Artifact], on: date | None = None) -> dict[uuid.UUID, Planning]:
    """Sprint, termin efektywny i stan terminu dla listy artefaktów (kilka zapytań na całą listę)."""
    on = on or today()
    stories = [a for a in artifacts if a.type == ArtifactType.story]
    sprint_ids = list({a.sprint_id for a in stories if a.sprint_id})
    sprints = {s.id: s for s in session.scalars(select(Sprint).where(Sprint.id.in_(sprint_ids)))} if sprint_ids else {}
    not_ready = not_ready_counts(session, sprint_ids)
    project_ids = {a.project_id for a in stories if a.project_id}
    projects = {p.id: p for p in session.scalars(select(Project).where(Project.id.in_(project_ids)))}
    ready_on = ready_dates(session, [a.id for a in stories if a.status in READY])
    out: dict[uuid.UUID, Planning] = {}
    for a in artifacts:
        project = projects.get(a.project_id) if a.project_id else None
        if a.type != ArtifactType.story or project is None:
            out[a.id] = Planning(None, None, None, None, "none", None)
            continue
        sprint = sprints.get(a.sprint_id) if a.sprint_id else None
        if a.due_date is not None:
            due, source = a.due_date, "manual"
        else:
            due = sprint_due(sprint, project)
            source = "sprint" if due else None
        state = due_state(a, due, project, on, ready_on.get(a.id))
        out[a.id] = Planning(
            sprint=sprint,
            sprint_state=sprint_state(sprint, not_ready.get(sprint.id, 0), on) if sprint else None,
            due=due,
            due_source=source,
            due_state=state,
            days=workdays_between(on, due) if due and state in ("ok", "due_soon", "overdue") else None,
        )
    return out


# ---------------------------------------------------------------- sprinty


def _gen(sprint: Sprint) -> str:
    """Dopełniacz nazwy sprintu: „Sprintu 7” albo „sprintu „Wydanie marcowe””."""
    return f"Sprintu {sprint.number}" if sprint.name == f"Sprint {sprint.number}" else f"sprintu „{sprint.name}”"


def project_sprints(session: Session, project_id: uuid.UUID) -> list[Sprint]:
    return list(session.scalars(select(Sprint).where(Sprint.project_id == project_id).order_by(Sprint.number)))


def _check_dates(session: Session, sprint: Sprint) -> None:
    if (sprint.starts_on is None) != (sprint.ends_on is None):
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "Podaj obie daty sprintu: początek i koniec.")
    if sprint.starts_on is None:
        return
    if sprint.ends_on <= sprint.starts_on:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT, "Data końca sprintu musi być późniejsza niż data początku."
        )
    for other in project_sprints(session, sprint.project_id):
        if other.id == sprint.id or other.starts_on is None or other.ends_on is None:
            continue
        if sprint.starts_on <= other.ends_on and other.starts_on <= sprint.ends_on:
            raise HTTPException(
                status.HTTP_409_CONFLICT,
                f"{sprint.name} nakłada się na {other.name} ({range_pl(other.starts_on, other.ends_on)}). "
                "Sprinty jednego projektu nie mogą na siebie zachodzić.",
            )


def _check_number(session: Session, sprint: Sprint) -> None:
    taken = session.scalar(
        select(Sprint.id).where(
            Sprint.project_id == sprint.project_id, Sprint.number == sprint.number, Sprint.id != sprint.id
        )
    )
    if taken:
        raise HTTPException(status.HTTP_409_CONFLICT, f"Sprint o numerze {sprint.number} już istnieje w projekcie.")


def _next_number(session: Session, project_id: uuid.UUID) -> int:
    return (session.scalar(select(func.max(Sprint.number)).where(Sprint.project_id == project_id)) or 0) + 1


def _sprint_data(s: Sprint) -> dict:
    return {
        "sprint_id": str(s.id),
        "number": s.number,
        "name": s.name,
        "starts_on": s.starts_on.isoformat() if s.starts_on else None,
        "ends_on": s.ends_on.isoformat() if s.ends_on else None,
        "goal": s.goal,
    }


def _dates_text(s: Sprint) -> str:
    return range_pl(s.starts_on, s.ends_on) if s.starts_on and s.ends_on else "bez dat"


def create_sprint(
    session: Session,
    project: Project,
    *,
    actor: User,
    number: int | None = None,
    name: str | None = None,
    starts_on: date | None = None,
    ends_on: date | None = None,
    goal: str | None = None,
    record: bool = True,
) -> Sprint:
    number = number or _next_number(session, project.id)
    sprint = Sprint(
        project_id=project.id,
        number=number,
        name=(name or "").strip() or f"Sprint {number}",
        starts_on=starts_on,
        ends_on=ends_on,
        goal=(goal or "").strip() or None,
    )
    _check_number(session, sprint)
    _check_dates(session, sprint)
    session.add(sprint)
    session.flush()
    if record:
        audit.record(
            session,
            workspace_id=project.workspace_id,
            actor=actor,
            action="sprint.created",
            entity_type="sprint",
            entity_id=sprint.id,
            summary=f"Dodano {sprint.name} w projekcie {project.key} ({_dates_text(sprint)})",
            data=_sprint_data(sprint),
        )
    return sprint


def generate_sprints(
    session: Session, project: Project, *, actor: User, count: int, starts_on: date | None, length_days: int | None
) -> list[Sprint]:
    """Kolejne sprinty bez przerw: od podanej daty albo od dnia po końcu ostatniego sprintu z datami."""
    length = length_days or project.sprint_length_days
    if starts_on is None:
        last_end = session.scalar(select(func.max(Sprint.ends_on)).where(Sprint.project_id == project.id))
        starts_on = last_end + timedelta(days=1) if last_end else today()
    created = []
    for i in range(count):
        start = starts_on + timedelta(days=i * length)
        created.append(
            create_sprint(
                session, project, actor=actor, starts_on=start, ends_on=start + timedelta(days=length - 1), record=False
            )
        )
    audit.record(
        session,
        workspace_id=project.workspace_id,
        actor=actor,
        action="sprint.created",
        entity_type="project",
        entity_id=project.id,
        summary=f"Dodano {count} kolejne sprinty w projekcie {project.key}: "
        + ", ".join(f"{s.name} ({_dates_text(s)})" for s in created),
        data={"sprints": [_sprint_data(s) for s in created]},
    )
    return created


def update_sprint(session: Session, sprint: Sprint, project: Project, changes: dict, *, actor: User) -> Sprint:
    before = _sprint_data(sprint)
    for field in ("number", "name", "starts_on", "ends_on", "goal"):
        if field in changes:
            value = changes[field]
            if field in ("name", "goal") and isinstance(value, str):
                value = value.strip() or None
            if field == "name" and value is None:
                value = f"Sprint {changes.get('number', sprint.number)}"
            if field == "number" and value is None:
                continue
            setattr(sprint, field, value)
    _check_number(session, sprint)
    _check_dates(session, sprint)
    session.flush()
    after = _sprint_data(sprint)
    labels = {"number": "numer", "name": "nazwa", "starts_on": "początek", "ends_on": "koniec", "goal": "cel"}
    diff = [
        {"field": k, "label": labels[k], "before": before[k], "after": after[k]}
        for k in labels
        if before[k] != after[k]
    ]
    if diff:
        audit.record(
            session,
            workspace_id=project.workspace_id,
            actor=actor,
            action="sprint.updated",
            entity_type="sprint",
            entity_id=sprint.id,
            summary=f"Zmieniono {sprint.name}: " + ", ".join(d["label"] for d in diff) + f" ({_dates_text(sprint)})",
            data={**after, "changes": diff},
        )
    return sprint


def delete_sprint(session: Session, sprint: Sprint, project: Project, *, actor: User) -> None:
    n = session.scalar(select(func.count()).select_from(Artifact).where(Artifact.sprint_id == sprint.id))
    if n:
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            f"{sprint.name} ma przypisane storki ({n}). Przenieś je do innego sprintu albo zostaw bez sprintu, "
            "a potem usuń sprint.",
        )
    audit.record(
        session,
        workspace_id=project.workspace_id,
        actor=actor,
        action="sprint.deleted",
        entity_type="sprint",
        entity_id=sprint.id,
        summary=f"Usunięto {sprint.name} z projektu {project.key}",
        data=_sprint_data(sprint),
    )
    session.delete(sprint)
    session.flush()


def next_sprint(session: Session, sprint: Sprint) -> Sprint | None:
    """Następny niezamknięty sprint projektu (według numeru)."""
    return session.scalar(
        select(Sprint)
        .where(Sprint.project_id == sprint.project_id, Sprint.number > sprint.number, Sprint.closed_at.is_(None))
        .order_by(Sprint.number)
        .limit(1)
    )


def close_sprint(
    session: Session,
    sprint: Sprint,
    project: Project,
    *,
    actor: User,
    default_action: str,
    decisions: dict[uuid.UUID, str],
) -> tuple[list[Artifact], list[Artifact]]:
    """Zamknięcie zatwierdzone przez lidera (Z12-2): niegotowe storki → następny sprint albo bez sprintu.

    Wstrzymane i anulowane nie mają terminu (jak w `not_ready_counts`), więc zostają w zamykanym sprincie.

    Zwraca (przeniesione, zostawione bez sprintu)."""
    if sprint.closed_at is not None:
        raise HTTPException(status.HTTP_409_CONFLICT, f"{sprint.name} jest już zamknięty.")
    if sprint.starts_on is not None and today() < sprint.starts_on:
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            f"{sprint.name} jeszcze się nie zaczął (start {sprint.starts_on:%d.%m.%Y}) — zamyka się sprint trwający "
            "albo zakończony.",
        )
    open_stories = list(
        session.scalars(
            select(Artifact)
            .where(
                Artifact.sprint_id == sprint.id,
                Artifact.type == ArtifactType.story,
                Artifact.status.not_in(READY | NO_DUE),
            )
            .order_by(Artifact.key)
        )
    )
    unknown = set(decisions) - {a.id for a in open_stories}
    if unknown:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT, "Decyzja dotyczy storki, która nie jest niegotowa w tym sprincie."
        )
    target = next_sprint(session, sprint)
    moved, unassigned = [], []
    for a in open_stories:
        action = decisions.get(a.id, default_action)
        if action == "move":
            if target is None:
                raise HTTPException(
                    status.HTTP_409_CONFLICT,
                    f"Nie ma następnego sprintu po {sprint.name}. Dodaj sprint albo zostaw storki bez sprintu.",
                )
            set_planning(session, a, {"sprint_id": target.id}, actor=actor, reason="sprint_closed")
            moved.append(a)
        else:
            set_planning(session, a, {"sprint_id": None}, actor=actor, reason="sprint_closed")
            unassigned.append(a)
    early = sprint.ends_on is not None and today() <= sprint.ends_on
    sprint.closed_at, sprint.closed_by = utcnow(), actor.id
    parts = [f"Zamknięto {sprint.name}" + (" przed datą końca" if early else "")]
    if moved:
        parts.append(f"do {target.name} przeniesiono: {', '.join(a.key for a in moved)}")
    if unassigned:
        parts.append(f"bez sprintu: {', '.join(a.key for a in unassigned)}")
    audit.record(
        session,
        workspace_id=project.workspace_id,
        actor=actor,
        action="sprint.closed",
        entity_type="sprint",
        entity_id=sprint.id,
        summary="; ".join(parts),
        data={
            **_sprint_data(sprint),
            "early": early,
            "moved": [str(a.id) for a in moved],
            "unassigned": [str(a.id) for a in unassigned],
            "to_sprint_id": str(target.id) if target and moved else None,
        },
    )
    session.flush()
    return moved, unassigned


def reopen_sprint(session: Session, sprint: Sprint, project: Project, *, actor: User) -> Sprint:
    if sprint.closed_at is None:
        raise HTTPException(status.HTTP_409_CONFLICT, f"{sprint.name} nie jest zamknięty.")
    sprint.closed_at, sprint.closed_by = None, None
    audit.record(
        session,
        workspace_id=project.workspace_id,
        actor=actor,
        action="sprint.reopened",
        entity_type="sprint",
        entity_id=sprint.id,
        summary=f"Ponownie otwarto {sprint.name}",
        data=_sprint_data(sprint),
    )
    session.flush()
    return sprint


SETTINGS_LABELS = {
    "sprint_length_days": "długość sprintu (dni)",
    "ready_buffer_days": "bufor gotowości (dni robocze)",
    "due_soon_days": "„zbliża się termin” (dni robocze)",
    "wip_limit": "limit storek w toku na analityka",
}


def update_settings(session: Session, project: Project, changes: dict, *, actor: User) -> Project:
    diff = []
    for field, label in SETTINGS_LABELS.items():
        if field in changes and changes[field] is not None and changes[field] != getattr(project, field):
            diff.append({"field": field, "label": label, "before": getattr(project, field), "after": changes[field]})
            setattr(project, field, changes[field])
    if diff:
        audit.record(
            session,
            workspace_id=project.workspace_id,
            actor=actor,
            action="project.planning_settings_changed",
            entity_type="project",
            entity_id=project.id,
            summary=f"Zmieniono ustawienia planowania {project.key}: "
            + ", ".join(f"{d['label']} {d['before']} → {d['after']}" for d in diff),
            data={"changes": diff},
        )
    return project


# ---------------------------------------------------------------- planowanie storki


def set_planning(
    session: Session,
    artifact: Artifact,
    changes: dict,
    *,
    actor: User | None,
    reason: str | None = None,
    record: bool = True,
) -> bool:
    """Sprint i termin ręczny storki — pola planowania bez nowej wersji (ADR-27); wpis `artifact.planning_changed`."""
    if not {"sprint_id", "due_date"} & set(changes):
        return False
    if artifact.type != ArtifactType.story or artifact.project_id is None:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "Sprint i termin gotowości ma tylko storka.")
    diff: list[dict] = []
    data: dict = {"reason": reason}
    if "sprint_id" in changes and changes["sprint_id"] != artifact.sprint_id:
        before = session.get(Sprint, artifact.sprint_id) if artifact.sprint_id else None
        after = session.get(Sprint, changes["sprint_id"]) if changes["sprint_id"] else None
        if changes["sprint_id"] and (after is None or after.project_id != artifact.project_id):
            raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "Sprint nie należy do projektu storki.")
        if after is not None and after.closed_at is not None:
            raise HTTPException(
                status.HTTP_409_CONFLICT, f"{after.name} jest zamknięty — wybierz trwający albo planowany sprint."
            )
        artifact.sprint_id = after.id if after else None
        diff.append(
            {
                "field": "sprint_id",
                "label": "sprint",
                "before": before.name if before else None,
                "after": after.name if after else None,
            }
        )
        data |= {
            "from_sprint_id": str(before.id) if before else None,
            "to_sprint_id": str(after.id) if after else None,
            "from_number": before.number if before else None,
            "to_number": after.number if after else None,
        }
        if before and after:
            text = f"Przeniesiono {artifact.key} ze {_gen(before)} do {_gen(after)}"
        elif after:
            text = f"Dodano {artifact.key} do {_gen(after)}"
        else:
            text = f"Usunięto {artifact.key} ze {_gen(before)}"
        if reason == "sprint_closed":
            text += " (zamknięcie sprintu)"
        data["sprint_text"] = text
    if "due_date" in changes and changes["due_date"] != artifact.due_date:
        before_d, after_d = artifact.due_date, changes["due_date"]
        artifact.due_date = after_d
        diff.append(
            {
                "field": "due_date",
                "label": "termin gotowości",
                "before": date_pl(before_d) if before_d else None,
                "after": date_pl(after_d) if after_d else None,
            }
        )
    if not diff:
        return False
    if record:
        parts = []
        if "sprint_text" in data:
            parts.append(data.pop("sprint_text"))
        due = next((d for d in diff if d["field"] == "due_date"), None)
        if due:
            parts.append(
                f"termin gotowości {artifact.key}: {due['before'] or 'ze sprintu'} → {due['after'] or 'ze sprintu'}"
            )
        summary = "; ".join(parts)
        audit.record(
            session,
            workspace_id=artifact.workspace_id,
            actor=actor,
            action="artifact.planning_changed",
            entity_type="artifact",
            entity_id=artifact.id,
            summary=summary[:1].upper() + summary[1:],
            data={**data, "changes": diff},
        )
    session.flush()
    return True
