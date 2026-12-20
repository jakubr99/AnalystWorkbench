"""Pulpit lidera (iteracja 12, ADR-27): KPI terminów, obłożenia, przepływu i spójności liczone skryptem (ADR-15).

Wszystko z bazy i dziennika audytu — bez AI i bez migawek. Każdy kafelek niesie listę storek, które się na niego
składają (front rozwija ją po kliknięciu). Zakres zależy od roli (Z12-5, ADR-28): lider zespołu projektu — całość,
lider procesu — storki swojego procesu, analityk — tylko „Moje terminy”.
"""

import statistics
import uuid
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import (
    DEPENDENCY_RELATIONS,
    OPEN_QUESTION_STATUSES,
    Artifact,
    ArtifactType,
    AuditEvent,
    Process,
    ProcessStep,
    Project,
    QuestionStatus,
    Relation,
    Role,
    Sprint,
    StoryQuestion,
    TeamMember,
    User,
)
from app.services import planning as pl
from app.services.artifacts import current_version
from app.services.story_assist import content_problems

S = pl.S
STALE_REVIEW_WORKDAYS = 5
FLOW_WINDOW_DAYS = 30


@dataclass
class Scope:
    kind: str  # team / process / mine
    process_ids: list[uuid.UUID] | None = None  # None = wszystkie procesy projektu
    owner_id: uuid.UUID | None = None
    sprint_id: uuid.UUID | None = None
    processes: list[Process] = field(default_factory=list)  # procesy do filtra


def _local(ts: datetime) -> date:
    return ts.astimezone(pl.TIMEZONE).date()


def _stories(session: Session, project: Project, scope: Scope) -> list[Artifact]:
    stmt = select(Artifact).where(
        Artifact.project_id == project.id, Artifact.type == ArtifactType.story, Artifact.status != S.cancelled
    )
    if scope.process_ids is not None:
        steps = select(ProcessStep.id).where(ProcessStep.process_id.in_(scope.process_ids))
        stmt = stmt.where(Artifact.step_id.in_(steps))
    if scope.owner_id:
        stmt = stmt.where(Artifact.owner_id == scope.owner_id)
    if scope.sprint_id:
        stmt = stmt.where(Artifact.sprint_id == scope.sprint_id)
    return list(session.scalars(stmt.order_by(Artifact.key)))


def _last_event_dates(
    session: Session, workspace_id: uuid.UUID, ids: list[uuid.UUID], action: str, to: str | None = None
) -> dict[uuid.UUID, datetime]:
    if not ids:
        return {}
    stmt = select(AuditEvent.entity_id, AuditEvent.occurred_at).where(
        AuditEvent.workspace_id == workspace_id,
        AuditEvent.action == action,
        AuditEvent.entity_id.in_([str(i) for i in ids]),
    )
    if to:
        stmt = stmt.where(AuditEvent.data["to"].astext == to)
    out: dict[uuid.UUID, datetime] = {}
    for eid, ts in session.execute(stmt):
        key = uuid.UUID(eid)
        if key not in out or ts > out[key]:
            out[key] = ts
    return out


def _flagged_since(session: Session, workspace_id: uuid.UUID, ids: list[uuid.UUID]) -> dict[uuid.UUID, datetime]:
    """Od kiedy storka jest „Do aktualizacji” — ostatni wpis `freshness.flagged`, który ją oznaczył."""
    if not ids:
        return {}
    wanted = {str(i) for i in ids}
    out: dict[uuid.UUID, datetime] = {}
    rows = session.execute(
        select(AuditEvent.occurred_at, AuditEvent.data).where(
            AuditEvent.workspace_id == workspace_id, AuditEvent.action == "freshness.flagged"
        )
    )
    for ts, data in rows:
        for fid in set(data.get("flagged_ids") or []) & wanted:
            key = uuid.UUID(fid)
            if key not in out or ts > out[key]:
                out[key] = ts
    return out


def _review_waits(session: Session, workspace_id: uuid.UUID, ids: list[uuid.UUID], on: date) -> list[float]:
    """Czasy (dni) od przekazania do weryfikacji do decyzji — przejścia z „W weryfikacji” w ostatnich 30 dniach."""
    if not ids:
        return []
    rows = session.execute(
        select(AuditEvent.entity_id, AuditEvent.occurred_at, AuditEvent.data)
        .where(
            AuditEvent.workspace_id == workspace_id,
            AuditEvent.action == "artifact.status_changed",
            AuditEvent.entity_id.in_([str(i) for i in ids]),
        )
        .order_by(AuditEvent.occurred_at)
    )
    entered: dict[str, datetime] = {}
    waits = []
    since = on - timedelta(days=FLOW_WINDOW_DAYS)
    for eid, ts, data in rows:
        if data.get("to") == S.in_review.value:
            entered[eid] = ts
        elif data.get("from") == S.in_review.value and eid in entered:
            if _local(ts) >= since:
                waits.append((ts - entered.pop(eid)).total_seconds() / 86400)
            else:
                entered.pop(eid)
    return waits


def build(session: Session, project: Project, scope: Scope, on: date | None = None) -> dict:
    on = on or pl.today()
    stories = _stories(session, project, scope)
    ids = [a.id for a in stories]
    plan = pl.planning_for(session, stories, on)
    users = {u.id: u for u in session.scalars(select(User).where(User.id.in_({a.owner_id for a in stories} - {None})))}
    steps = {
        s.id: s for s in session.scalars(select(ProcessStep).where(ProcessStep.id.in_({a.step_id for a in stories})))
    }
    open_q: dict[uuid.UUID, list[StoryQuestion]] = {}
    if ids:
        for q in session.scalars(
            select(StoryQuestion)
            .where(StoryQuestion.artifact_id.in_(ids), StoryQuestion.status.in_(OPEN_QUESTION_STATUSES))
            .order_by(StoryQuestion.created_at)
        ):
            open_q.setdefault(q.artifact_id, []).append(q)

    def item(a: Artifact, **extra) -> dict:
        p = plan[a.id]
        step = steps.get(a.step_id)
        owner = users.get(a.owner_id)
        return {
            "id": a.id,
            "key": a.key,
            "title": a.title,
            "status": a.status,
            "owner_id": a.owner_id,
            "owner_name": owner.display_name if owner else None,
            "step": f"{step.code} {step.name}" if step else None,
            "sprint_name": p.sprint.name if p.sprint else None,
            "due": p.due,
            "due_state": p.due_state,
            "days": p.days,
            "reasons": [],
            "risk": False,
            **extra,
        }

    def blockers(a: Artifact) -> list[str]:
        reasons = []
        if open_q.get(a.id):
            n = len(open_q[a.id])
            reasons.append("otwarte pytanie do biznesu" if n == 1 else f"otwarte pytania do biznesu ({n})")
        if a.status == S.in_review:
            reasons.append("czeka na weryfikację")
        if a.status == S.changes_requested:
            reasons.append("odesłana do poprawy")
        if a.review_required:
            reasons.append("do aktualizacji po zmianie zależności")
        if a.status in (S.draft, S.in_analysis, S.changes_requested) and content_problems(
            session, a, current_version(session, a)
        ):
            reasons.append("braki względem szablonu")
        return reasons

    # --- A. Terminy
    overdue = sorted(
        (item(a, reasons=blockers(a)) for a in stories if plan[a.id].due_state == "overdue"),
        key=lambda i: i["days"] or 0,
    )
    due_soon = []
    for a in stories:
        if plan[a.id].due_state != "due_soon":
            continue
        reasons = blockers(a)
        early = a.status in (S.draft, S.in_analysis) and (plan[a.id].days or 0) <= 2
        if early:
            reasons.insert(0, "dopiero w analizie, a do terminu ≤ 2 dni robocze")
        risky = early or bool(open_q.get(a.id)) or "braki względem szablonu" in reasons
        due_soon.append(item(a, reasons=reasons, risk=risky))
    due_soon.sort(key=lambda i: (i["days"] if i["days"] is not None else 99, i["key"]))

    mine = scope.kind == "mine"
    all_sprints = pl.project_sprints(session, project.id)
    sprint_ids = [s.id for s in all_sprints]
    not_ready = pl.not_ready_counts(session, sprint_ids)
    counts = pl.story_counts(session, sprint_ids)
    states = {s.id: pl.sprint_state(s, not_ready.get(s.id, 0), on) for s in all_sprints}

    def sprint_ref(s: Sprint) -> dict:
        total, ready = counts.get(s.id, (0, 0))
        return {
            "id": s.id,
            "number": s.number,
            "name": s.name,
            "starts_on": s.starts_on,
            "ends_on": s.ends_on,
            "goal": s.goal,
            "state": states[s.id],
            "due": pl.sprint_due(s, project),
            "story_count": total,
            "ready_count": ready,
            "not_ready_count": not_ready.get(s.id, 0),
        }

    # Pytania blokujące terminy (KPI 9): storki z trwającego i następnego sprintu albo z terminem w ich horyzoncie.
    active = next((s for s in all_sprints if states[s.id] == "active"), None)
    upcoming = sorted((s for s in all_sprints if states[s.id] == "planned"), key=lambda s: s.starts_on)
    nxt = upcoming[0] if upcoming else None
    horizon_ids = {s.id for s in (active, nxt) if s}
    horizon_due = pl.sprint_due(nxt, project) if nxt else None
    blocking = []
    for a in stories:
        p = plan[a.id]
        if a.status in pl.READY or a.status in pl.NO_DUE:
            continue
        in_horizon = (a.sprint_id in horizon_ids) or (
            p.due is not None and (p.due_state == "overdue" or (horizon_due and p.due <= horizon_due))
        )
        if not in_horizon:
            continue
        for q in open_q.get(a.id, []):
            if q.status not in (QuestionStatus.open, QuestionStatus.asked):
                continue
            blocking.append(
                {
                    "question_id": q.id,
                    "number": q.number,
                    "text": q.text,
                    "addressees": list(q.addressees or []),
                    "priority": q.priority,
                    "status": q.status,
                    "age_days": (on - _local(q.created_at)).days,
                    "story": item(a),
                }
            )
    blocking.sort(key=lambda b: -b["age_days"])
    by_addressee: dict[str, int] = {}
    for b in blocking:
        for ad in b["addressees"] or ["(bez adresata)"]:
            by_addressee[ad] = by_addressee.get(ad, 0) + 1

    result: dict = {
        "scope": scope.kind,
        "today": on,
        "settings": {
            "sprint_length_days": project.sprint_length_days,
            "ready_buffer_days": project.ready_buffer_days,
            "due_soon_days": project.due_soon_days,
            "wip_limit": project.wip_limit,
        },
        "processes": [{"id": p.id, "name": p.name} for p in scope.processes],
        "overdue": overdue,
        "due_soon": due_soon,
        "blocking_questions": {
            "items": blocking,
            "by_addressee": [{"name": k, "count": v} for k, v in sorted(by_addressee.items(), key=lambda kv: -kv[1])],
            "oldest_days": blocking[0]["age_days"] if blocking else None,
        },
        "sprints_attention": [],
        "next_sprint": None,
        "deadlines_kept": [],
        "workload": [],
        "sprint_load": {"sprints": [], "rows": []},
        "gaps": {"no_owner": [], "no_sprint": [], "no_step": [], "undated_sprints": []},
        "waiting_review": {"items": [], "median_days_30": None},
        "moved_last_sprint": None,
        "wrong_order": [],
        "stale_review": {"items": [], "share": 0.0, "total_review_required": 0},
    }
    if mine:
        return result

    live = [a for a in stories if a.status not in pl.NO_DUE]

    # KPI 0: sprinty do zamknięcia i przeterminowane (sprinty projektu — wspólne dla procesów).
    # Zamyka lider zespołu, więc kafelek tylko w jego zakresie (lider procesu nie może zamknąć sprintu).
    if scope.kind == "team":
        result["sprints_attention"] = [sprint_ref(s) for s in all_sprints if states[s.id] in ("overdue", "to_close")]

    # KPI 3: gotowość następnego sprintu (w zakresie filtra).
    if nxt:
        in_next = [a for a in live if a.sprint_id == nxt.id]
        by_status: dict[str, int] = {}
        for a in in_next:
            by_status[a.status.value] = by_status.get(a.status.value, 0) + 1
        ready = [a for a in in_next if a.status in pl.READY]
        due = pl.sprint_due(nxt, project)
        result["next_sprint"] = {
            "sprint": sprint_ref(nxt),
            "total": len(in_next),
            "ready": len(ready),
            "percent": round(100 * len(ready) / len(in_next)) if in_next else None,
            "by_status": by_status,
            "workdays_to_due": pl.workdays_between(on, due) if due else None,
            "items": [item(a) for a in in_next],
        }

    # KPI 4: terminy dotrzymane w zakończonych sprintach (do 3 ostatnich).
    ended = [s for s in all_sprints if s.ends_on and s.ends_on < on][-3:]
    for s in ended:
        in_s = [a for a in live if a.sprint_id == s.id]
        on_time = [a for a in in_s if plan[a.id].due_state == "done_on_time"]
        result["deadlines_kept"].append(
            {"sprint": sprint_ref(s), "total": len(in_s), "on_time": len(on_time), "items": [item(a) for a in in_s]}
        )

    # KPI 5: obłożenie analityków (w toku / czeka na weryfikację / gotowe w trwającym sprincie) względem limitu.
    team_users: dict[uuid.UUID, User] = {}
    if project.team_id and scope.owner_id is None:
        for m in session.scalars(select(TeamMember).where(TeamMember.team_id == project.team_id)):
            if m.role.level >= Role.analyst.level:
                team_users[m.user_id] = m.user
    for a in live:
        if a.owner_id and a.owner_id in users:
            team_users.setdefault(a.owner_id, users[a.owner_id])
    for uid, u in sorted(team_users.items(), key=lambda kv: kv[1].display_name):
        own = [a for a in live if a.owner_id == uid]
        in_progress = [a for a in own if a.status in pl.IN_PROGRESS]
        in_review = [a for a in own if a.status == S.in_review]
        done = [a for a in own if a.status in pl.READY and active and a.sprint_id == active.id]
        result["workload"].append(
            {
                "user_id": uid,
                "name": u.display_name,
                "in_progress": len(in_progress),
                "in_review": len(in_review),
                "done_current": len(done),
                "limit": project.wip_limit,
                "over_limit": len(in_progress) > project.wip_limit,
                "items": [item(a) for a in in_progress + in_review + done],
            }
        )

    # KPI 6: obłożenie na najbliższe 3 sprinty (trwający i planowane).
    near = ([active] if active else []) + upcoming[: 3 - (1 if active else 0)]
    result["sprint_load"]["sprints"] = [sprint_ref(s) for s in near]
    for uid, u in sorted(team_users.items(), key=lambda kv: kv[1].display_name):
        cells = []
        for s in near:
            own = [a for a in live if a.owner_id == uid and a.sprint_id == s.id]
            cells.append({"count": len(own), "ids": [a.id for a in own]})
        result["sprint_load"]["rows"].append({"user_id": uid, "name": u.display_name, "cells": cells})

    # KPI 7: dziury w planie (aktywne, niegotowe storki).
    working = [a for a in live if a.status not in pl.READY]
    result["gaps"] = {
        "no_owner": [item(a) for a in working if a.owner_id is None],
        "no_sprint": [item(a) for a in working if a.sprint_id is None and a.due_date is None],
        "no_step": [item(a) for a in working if a.step_id is None],
        "undated_sprints": [sprint_ref(s) for s in all_sprints if states[s.id] == "undated"],
    }

    # KPI 8: czeka na weryfikację (dni od przekazania; mediana z 30 dni).
    reviewing = [a for a in live if a.status == S.in_review]
    since = _last_event_dates(
        session, project.workspace_id, [a.id for a in reviewing], "artifact.status_changed", S.in_review.value
    )
    waiting = []
    for a in reviewing:
        start = _local(since[a.id]) if a.id in since else _local(a.updated_at)
        waiting.append(item(a, waiting_days=(on - start).days))
    waiting.sort(key=lambda i: -i["waiting_days"])
    waits = _review_waits(session, project.workspace_id, ids, on)
    result["waiting_review"] = {
        "items": waiting,
        "median_days_30": round(statistics.median(waits), 1) if waits else None,
    }

    # KPI 10: przeniesienia przy zamknięciu ostatniego zamkniętego sprintu.
    closed = sorted((s for s in all_sprints if s.closed_at), key=lambda s: s.closed_at)
    if closed:
        last = closed[-1]
        moved_ids = {
            e.entity_id
            for e in session.scalars(
                select(AuditEvent).where(
                    AuditEvent.workspace_id == project.workspace_id,
                    AuditEvent.action == "artifact.planning_changed",
                    AuditEvent.data["from_sprint_id"].astext == str(last.id),
                    AuditEvent.data["to_sprint_id"].astext.is_not(None),
                    AuditEvent.data["reason"].astext == "sprint_closed",
                )
            )
        }
        moved = [a for a in stories if str(a.id) in moved_ids]
        result["moved_last_sprint"] = {
            "sprint": sprint_ref(last),
            "count": len(moved),
            "items": [item(a, reasons=blockers(a)) for a in moved],
        }

    # KPI 14: zależności w złej kolejności (storka zależy od storki z późniejszego sprintu, bez sprintu lub niegotowej).
    by_id = {a.id: a for a in stories}
    sprint_by_id = {s.id: s for s in all_sprints}
    rels = (
        session.execute(
            select(Relation.source_id, Relation.target_id, Relation.type).where(
                Relation.source_id.in_(ids), Relation.type.in_(DEPENDENCY_RELATIONS)
            )
        ).all()
        if ids
        else []
    )
    target_ids = {t for _, t, _ in rels}
    targets = {
        a.id: a
        for a in session.scalars(
            select(Artifact).where(Artifact.id.in_(target_ids), Artifact.type == ArtifactType.story)
        )
    }
    target_plan = pl.planning_for(session, list(targets.values()), on)
    for src_id, tgt_id, _ in rels:
        src, tgt = by_id.get(src_id), targets.get(tgt_id)
        if src is None or tgt is None or tgt.status == S.cancelled or src.status in pl.NO_DUE:
            continue
        s_sprint = sprint_by_id.get(src.sprint_id) if src.sprint_id else None
        if s_sprint is None or s_sprint.closed_at is not None:
            continue
        t_sprint = sprint_by_id.get(tgt.sprint_id) if tgt.sprint_id else None
        if t_sprint is None:
            reason = "zależy od storki bez sprintu"
        elif t_sprint.number > s_sprint.number:
            reason = f"zależy od storki z późniejszego sprintu ({t_sprint.name})"
        elif tgt.status not in pl.READY:
            reason = "zależy od niegotowej storki"
        else:
            continue
        tp = target_plan[tgt.id]
        result["wrong_order"].append(
            {
                "story": item(src),
                "depends_on": {
                    "id": tgt.id,
                    "key": tgt.key,
                    "title": tgt.title,
                    "status": tgt.status,
                    "sprint_name": t_sprint.name if t_sprint else None,
                    "due": tp.due,
                },
                "reason": reason,
            }
        )

    # KPI 15: „Do aktualizacji” dłużej niż 5 dni roboczych.
    flagged = [a for a in live if a.review_required]
    flagged_at = _flagged_since(session, project.workspace_id, [a.id for a in flagged])
    stale = []
    for a in flagged:
        start = _local(flagged_at[a.id]) if a.id in flagged_at else _local(a.updated_at)
        days = pl.workdays_between(start, on)
        if days > STALE_REVIEW_WORKDAYS:
            stale.append(item(a, waiting_days=days))
    stale.sort(key=lambda i: -i["waiting_days"])
    result["stale_review"] = {
        "items": stale,
        "share": round(100 * len(stale) / len(live), 1) if live else 0.0,
        "total_review_required": len(flagged),
    }
    return result
