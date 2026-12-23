"""Trwałe usuwanie przestrzeni, projektów i procesów przez administratora (ADR-35).

Usuwa baza (klucze obce `ON DELETE CASCADE`); tu jest to, czego kaskada nie zrobi: podgląd skutków, blokada w trakcie
operacji AI i wysyłki, storki usuwanego procesu, osierocone grafiki, pamięć przynależności usuniętych obiektów
(`deleted_objects`) i wpis w dzienniku. Zgłoszeń w Jirze i stron w Confluence nie dotykamy.
"""

import uuid
from dataclasses import dataclass, field
from typing import Any

from fastapi import HTTPException, status
from sqlalchemy import String, cast, delete, func, insert, literal, or_, select, text, union_all, update
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session

from app.models import (
    AiOperation,
    AiOperationStatus,
    Artifact,
    ArtifactType,
    AuditEvent,
    DeletedObject,
    ExternalLink,
    IntegrationOutbox,
    OutboxStatus,
    Process,
    ProcessStep,
    Project,
    Proposal,
    ProposalStatus,
    Relation,
    Source,
    Sprint,
    StoredFile,
    StoryQuestion,
    User,
    Workspace,
)
from app.schemas import DeletionCounts, DeletionEntry, DeletionPreview
from app.services import audit, team

ACTIONS = ("workspace.deleted", "project.deleted", "process.deleted")
LOCK_TIMEOUT = "5s"


@dataclass
class Scope:
    """Zakres usunięcia: co znika. `artifacts` to zapytanie o identyfikatory storek i elementów biblioteki."""

    kind: str
    id: uuid.UUID
    name: str
    workspace_id: uuid.UUID
    project_ids: list[uuid.UUID]
    artifacts: Any
    label: str
    data: dict[str, Any] = field(default_factory=dict)
    # Czekające publikacje zestawień, w których nie zostałaby żadna storka (proces).
    empty_publications: list[uuid.UUID] = field(default_factory=list)


def workspace_scope(session: Session, ws: Workspace) -> Scope:
    projects = list(session.scalars(select(Project.id).where(Project.workspace_id == ws.id)))
    artifacts = select(Artifact.id).where(Artifact.workspace_id == ws.id)
    return Scope(
        "workspace", ws.id, ws.name, ws.id, projects, artifacts, f"przestrzeń „{ws.name}”",
        {"name": ws.name, "slug": ws.slug},
    )  # fmt: skip


def project_scope(project: Project) -> Scope:
    # Elementy wspólne przestrzeni (`project_id` puste) zostają.
    artifacts = select(Artifact.id).where(Artifact.project_id == project.id)
    return Scope(
        "project", project.id, project.name, project.workspace_id, [project.id], artifacts,
        f"projekt {project.key} „{project.name}”",
        {"name": project.name, "key": project.key, "project_id": str(project.id)},
    )  # fmt: skip


def _empty_publications(session: Session, project_id: uuid.UUID, artifacts) -> list[uuid.UUID]:
    jobs = session.execute(
        select(IntegrationOutbox.id, IntegrationOutbox.payload).where(
            IntegrationOutbox.project_id == project_id,
            IntegrationOutbox.status != OutboxStatus.sent,
            IntegrationOutbox.payload["collection"].astext.is_not(None),
        )
    ).all()
    if not jobs:
        return []
    removed = {str(i) for i in session.scalars(artifacts)}
    return [job_id for job_id, payload in jobs if set(payload["collection"]["artifact_ids"]) <= removed]


def process_scope(session: Session, process: Process, project: Project) -> Scope:
    """Z procesem znikają jego storki; elementy biblioteki i źródła należą do projektu — tracą tylko przypięcie."""
    steps = select(ProcessStep.id).where(ProcessStep.process_id == process.id)
    artifacts = select(Artifact.id).where(Artifact.type == ArtifactType.story, Artifact.step_id.in_(steps))
    return Scope(
        "process", process.id, process.name, project.workspace_id, [project.id], artifacts,
        f"proces „{process.name}” (projekt {project.key})",
        {"name": process.name, "project_id": str(project.id)},
        _empty_publications(session, project.id, artifacts),
    )  # fmt: skip


def _in_scope(scope: Scope, model) -> Any:
    """Warunek dla obiektów projektu: przy procesie tylko te, które dotyczą usuwanych storek."""
    if scope.kind != "process":
        return model.project_id.in_(scope.project_ids)
    if model is Proposal:
        return Proposal.target_artifact_id.in_(scope.artifacts)
    if model is ExternalLink:
        return or_(ExternalLink.artifact_id.in_(scope.artifacts), ExternalLink.process_id == scope.id)
    if model is IntegrationOutbox:
        # Także „Wyślij zmiany” strony procesu (zadanie zna tylko powiązanie).
        links = select(ExternalLink.id).where(_in_scope(scope, ExternalLink))
        return or_(
            IntegrationOutbox.artifact_id.in_(scope.artifacts),
            IntegrationOutbox.link_id.in_(links),
            IntegrationOutbox.payload["process_id"].astext == str(scope.id),
            IntegrationOutbox.id.in_(scope.empty_publications),
        )
    raise ValueError(model)


def _count(session: Session, model, *where) -> int:
    return session.scalar(select(func.count()).select_from(model).where(*where)) or 0


def counts(session: Session, scope: Scope) -> DeletionCounts:
    whole = scope.kind != "process"
    projects = scope.project_ids
    return DeletionCounts(
        projects=len(projects) if scope.kind == "workspace" else 0,
        processes=_count(session, Process, Process.project_id.in_(projects)) if whole else 0,
        stories=_count(session, Artifact, Artifact.id.in_(scope.artifacts), Artifact.type == ArtifactType.story),
        library=_count(session, Artifact, Artifact.id.in_(scope.artifacts), Artifact.type != ArtifactType.story),
        questions=_count(session, StoryQuestion, StoryQuestion.artifact_id.in_(scope.artifacts)),
        sources=_count(session, Source, Source.project_id.in_(projects)) if whole else 0,
        sprints=_count(session, Sprint, Sprint.project_id.in_(projects)) if whole else 0,
        pending_proposals=_count(
            session, Proposal, _in_scope(scope, Proposal), Proposal.status == ProposalStatus.pending
        ),
        external_links=_count(session, ExternalLink, _in_scope(scope, ExternalLink)),
        unsent_jobs=_count(
            session, IntegrationOutbox, _in_scope(scope, IntegrationOutbox),
            IntegrationOutbox.status != OutboxStatus.sent,
        ),
        outside_relations=session.scalar(
            select(func.count(func.distinct(Relation.source_id))).where(
                Relation.target_id.in_(scope.artifacts), Relation.source_id.not_in(scope.artifacts)
            )
        )
        or 0,
    )  # fmt: skip


def blocked_reason(session: Session, scope: Scope) -> str | None:
    """Trwająca operacja AI albo wysyłka w projekcie. Oczekujące w kolejce nie blokują — znikają razem z zakresem.

    Wątek roboczy przez cały czas pracy trzyma blokadę wiersza zadania, więc wiersz pominięty przez `SKIP LOCKED` to
    zadanie w toku. Wiersze zablokowane tutaj wątek z kolei pominie do końca naszej transakcji."""
    active = (AiOperationStatus.queued, AiOperationStatus.running)
    ops = (AiOperation.project_id.in_(scope.project_ids), AiOperation.status.in_(active))
    free = session.scalars(select(AiOperation.id).where(*ops).with_for_update(skip_locked=True)).all()
    running = _count(
        session, AiOperation, AiOperation.project_id.in_(scope.project_ids),
        AiOperation.status == AiOperationStatus.running,
    )  # fmt: skip
    if running or _count(session, AiOperation, *ops) > len(free):
        return "Trwa operacja AI w tym projekcie. Poczekaj, aż się skończy, i spróbuj ponownie."
    waiting = (
        IntegrationOutbox.project_id.in_(scope.project_ids),
        IntegrationOutbox.status.in_((OutboxStatus.queued, OutboxStatus.retrying)),
    )
    free = session.scalars(select(IntegrationOutbox.id).where(*waiting).with_for_update(skip_locked=True)).all()
    if _count(session, IntegrationOutbox, *waiting) > len(free):
        return "Trwa wysyłka do Jiry lub Confluence z tego projektu. Poczekaj chwilę i spróbuj ponownie."
    return None


def preview(session: Session, scope: Scope) -> DeletionPreview:
    return DeletionPreview(
        kind=scope.kind, id=scope.id, name=scope.name, counts=counts(session, scope),
        blocked=blocked_reason(session, scope),
    )  # fmt: skip


def _orphan_files(session: Session, scope: Scope) -> list[uuid.UUID]:
    """Grafiki wklejone w usuwane storki, do których nie odwołuje się żadna inna treść przestrzeni."""
    ids = list(session.scalars(scope.artifacts))
    if not ids:
        return []
    return list(
        session.scalars(
            text("""
            SELECT f.id FROM files f WHERE f.workspace_id = :ws
              AND EXISTS (SELECT 1 FROM artifact_versions v WHERE v.artifact_id = ANY(:ids)
                          AND strpos(coalesce(v.body, '') || v.attributes::text, f.id::text) > 0)
              AND NOT EXISTS (SELECT 1 FROM artifact_versions v JOIN artifacts a ON a.id = v.artifact_id
                              WHERE a.workspace_id = :ws AND a.id <> ALL(:ids)
                              AND strpos(coalesce(v.body, '') || v.attributes::text, f.id::text) > 0)
              AND NOT EXISTS (SELECT 1 FROM story_templates t WHERE t.workspace_id = :ws
                              AND strpos(coalesce(t.body, ''), f.id::text) > 0)
            """),
            {"ws": scope.workspace_id, "ids": ids},
        )
    )


def _remember(session: Session, scope: Scope) -> None:
    """Zapisuje przynależność usuwanych obiektów do projektu, zanim znikną (widoczność historii, ADR-32)."""
    if scope.kind == "workspace":
        return  # historii usuniętej przestrzeni nie da się już otworzyć
    project_id = scope.project_ids[0]
    ops = [
        select(Artifact.id).where(Artifact.id.in_(scope.artifacts)),
        select(Relation.id).where(Relation.source_id.in_(scope.artifacts)),
    ]
    if scope.kind == "process":
        ops += [
            select(Process.id).where(Process.id == scope.id),
            select(ProcessStep.id).where(ProcessStep.process_id == scope.id),
            select(Proposal.id).where(_in_scope(scope, Proposal), Proposal.status == ProposalStatus.pending),
        ]
    else:
        processes = select(Process.id).where(Process.project_id == project_id)
        ops += [
            select(Project.id).where(Project.id == project_id),
            processes,
            select(ProcessStep.id).where(ProcessStep.process_id.in_(processes)),
            *[select(m.id).where(m.project_id == project_id) for m in (Source, Proposal, Sprint, AiOperation)],
        ]
    rows = union_all(*ops).subquery()
    session.execute(
        insert(DeletedObject).from_select(
            ["object_id", "workspace_id", "project_id"],
            select(rows.c[0], literal(scope.workspace_id), literal(project_id)),
        )
    )


def _delete(session: Session, scope: Scope, actor: User) -> None:
    run = {"synchronize_session": False}
    # Blokada projektów (i przestrzeni) wstrzymuje równoległe zapisy; po usunięciu odrzuci je klucz obcy.
    if scope.kind == "workspace":
        session.execute(select(Workspace.id).where(Workspace.id == scope.id).with_for_update())
        scope.project_ids = list(session.scalars(select(Project.id).where(Project.workspace_id == scope.id)))
    session.execute(select(Project.id).where(Project.id.in_(scope.project_ids)).order_by(Project.id).with_for_update())
    if scope.kind == "process":  # nikt nie przypnie w tym czasie storki do kroku, który znika
        session.execute(select(Process.id).where(Process.id == scope.id).with_for_update())
        session.execute(select(ProcessStep.id).where(ProcessStep.process_id == scope.id).with_for_update())
    reason = blocked_reason(session, scope)
    if reason:
        raise HTTPException(status.HTTP_409_CONFLICT, reason)

    removed = counts(session, scope)
    keys = list(session.scalars(select(Artifact.key).where(Artifact.id.in_(scope.artifacts)).order_by(Artifact.key)))
    _remember(session, scope)
    if scope.kind == "workspace":
        session.execute(delete(Workspace).where(Workspace.id == scope.id), execution_options=run)
    else:
        files = _orphan_files(session, scope)
        if scope.kind == "project":
            session.execute(delete(Project).where(Project.id == scope.id), execution_options=run)
        else:
            # Zadania i propozycje dotyczące znikających storek; zakończone operacje AI zostają (zużycie).
            session.execute(
                delete(IntegrationOutbox).where(
                    _in_scope(scope, IntegrationOutbox), IntegrationOutbox.status != OutboxStatus.sent
                ),
                execution_options=run,
            )
            session.execute(
                delete(AiOperation).where(
                    AiOperation.artifact_id.in_(scope.artifacts), AiOperation.status == AiOperationStatus.queued
                ),
                execution_options=run,
            )
            session.execute(
                delete(Proposal).where(_in_scope(scope, Proposal), Proposal.status == ProposalStatus.pending),
                execution_options=run,
            )
            # Podpowiedzi kroku w propozycjach z integracji, które wskazują znikające kroki.
            steps = select(cast(ProcessStep.id, String)).where(ProcessStep.process_id == scope.id)
            session.execute(
                update(Proposal)
                .where(
                    Proposal.project_id == scope.project_ids[0],
                    Proposal.payload["step_suggestion"]["step_id"].astext.in_(steps),
                )
                .values(payload=Proposal.payload.op("-")("step_suggestion")),
                execution_options=run,
            )
            session.execute(delete(Artifact).where(Artifact.id.in_(scope.artifacts)), execution_options=run)
            session.execute(delete(Process).where(Process.id == scope.id), execution_options=run)
        if files:
            session.execute(delete(StoredFile).where(StoredFile.id.in_(files)), execution_options=run)
    session.expunge_all()
    if scope.kind == "project":
        team.sync_workspace_access(session, scope.workspace_id)
    audit.record(
        session,
        workspace_id=scope.workspace_id,
        actor=actor,
        action=f"{scope.kind}.deleted",
        entity_type=scope.kind,
        entity_id=scope.id,
        summary=f"Trwale usunięto {scope.label}: {_describe(removed)}",
        data={**scope.data, "counts": removed.model_dump(), "keys": keys},
    )
    session.flush()


def _describe(c: DeletionCounts) -> str:
    parts = [("projekty", c.projects), ("procesy", c.processes), ("storki", c.stories),
             ("elementy biblioteki", c.library), ("pytania", c.questions), ("źródła", c.sources),
             ("sprinty", c.sprints)]  # fmt: skip
    return ", ".join(f"{label}: {n}" for label, n in parts if n) or "bez zawartości"


def delete_scope(session: Session, scope: Scope, *, actor: User, confirm: str) -> None:
    if confirm.strip() != scope.name.strip():
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT, "Wpisana nazwa nie zgadza się z nazwą usuwanego elementu."
        )
    try:
        session.execute(text(f"SET LOCAL lock_timeout = '{LOCK_TIMEOUT}'"))
        _delete(session, scope, actor)
    except OperationalError as e:  # przekroczony czas oczekiwania na blokadę albo zakleszczenie
        session.rollback()
        raise HTTPException(
            status.HTTP_409_CONFLICT, "Ktoś właśnie zapisuje zmiany w tym miejscu. Spróbuj ponownie za chwilę."
        ) from e


def was_deleted(session: Session, action: str, *, workspace_id: uuid.UUID | None = None, **data: str) -> bool:
    """Czy dziennik ma wpis o trwałym usunięciu — dane startowe nie odtwarzają tego, co usunął administrator."""
    conditions = [AuditEvent.data[k].astext == v for k, v in data.items()]
    if workspace_id is not None:
        conditions.append(AuditEvent.workspace_id == workspace_id)
    return session.scalar(select(AuditEvent.id).where(AuditEvent.action == action, *conditions).limit(1)) is not None


def recent(session: Session, limit: int = 50) -> list[DeletionEntry]:
    rows = session.execute(
        select(AuditEvent, User.display_name)
        .outerjoin(User, User.id == AuditEvent.actor_id)
        .where(AuditEvent.action.in_(ACTIONS))
        .order_by(AuditEvent.id.desc())
        .limit(limit)
    ).all()
    return [DeletionEntry(id=e.id, occurred_at=e.occurred_at, actor_name=name, summary=e.summary) for e, name in rows]
