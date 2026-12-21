"""Outbox wysyłki do systemów zewnętrznych (ADR-30, wcześniej zapowiedziany w ADR-04 i ADR-21).

Przycisk „Wyślij do Jiry” / „Opublikuj w Confluence” i decyzje o konflikcie zapisują zadanie w tabeli
`integration_outbox` w transakcji żądania. Wysyła je wątek roboczy z ADR-20 (`app/ai/worker.py`) we własnej
transakcji, blokując wiersz `FOR UPDATE SKIP LOCKED`. Treść powstaje w chwili wysyłki — zawsze aktualna wersja z AWB.

Ponawianie: system niedostępny (503) → kolejna próba po 1, 5, 15 i 60 minutach; po 5 nieudanych próbach stan
„błąd — ponów ręcznie”. Odrzucenie przez system (walidacja, brak elementu, zmiany po stronie systemu) nie jest
ponawiane — od razu „błąd” z komunikatem po polsku. Na jeden przedmiot (storka, rejestr pytań…) jest najwyżej jedno
otwarte zadanie: kolejne zlecenie aktualizuje istniejące zamiast dokładać duplikat.
"""

import hashlib
import json
import logging
import uuid
from datetime import timedelta
from typing import Any

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import utcnow
from app.integrations.registry import is_simulated
from app.models import (
    Artifact,
    ArtifactType,
    ExternalLink,
    IntegrationOutbox,
    IntegrationSystem,
    OutboxStatus,
    Process,
    Project,
    User,
)
from app.models.enums import STATUS_LABEL_PL
from app.services import audit
from app.services import integrations as integ
from app.services.access import Access, project_role

log = logging.getLogger(__name__)

# Odstępy kolejnych prób (minuty): po 1. nieudanej 1 min, po 2. — 5, po 3. — 15, po 4. — 60; 5. kończy ponawianie.
RETRY_MINUTES = [1, 5, 15, 60]
MAX_ATTEMPTS = len(RETRY_MINUTES) + 1
OPEN_STATUSES = (OutboxStatus.queued, OutboxStatus.retrying, OutboxStatus.failed)
ACTION_PUSH_STORY = "push_story"
ACTION_PUSH_LINK = "push_link"
ACTION_PUBLISH = "publish"


def _hash(value: Any) -> str:
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True, default=str).encode()).hexdigest()


def _record(session: Session, job: IntegrationOutbox, actor: User | None, action: str, summary: str, **data) -> None:
    entity_type, entity_id = ("artifact", job.artifact_id) if job.artifact_id else ("project", job.project_id)
    audit.record(
        session,
        workspace_id=job.workspace_id,
        actor=actor,
        action=action,
        entity_type=entity_type,
        entity_id=entity_id,
        summary=summary + (" (symulacja)" if is_simulated(session.get(Project, job.project_id), job.system) else ""),
        data={"system": job.system.value, "outbox_id": str(job.id), "subject": job.subject_key, **data},
    )


def _enqueue(
    session: Session,
    project: Project,
    *,
    actor: User,
    system: IntegrationSystem,
    action: str,
    subject_key: str,
    subject_label: str,
    payload: dict[str, Any],
    content_hash: str | None,
    artifact_id: uuid.UUID | None = None,
    link_id: uuid.UUID | None = None,
    reason: str | None = None,
) -> IntegrationOutbox:
    job = session.scalar(
        select(IntegrationOutbox)
        .where(
            IntegrationOutbox.project_id == project.id,
            IntegrationOutbox.subject_key == subject_key,
            IntegrationOutbox.status.in_(OPEN_STATUSES),
        )
        .with_for_update()
    )
    now = utcnow()
    if job is None:
        job = IntegrationOutbox(
            workspace_id=project.workspace_id,
            project_id=project.id,
            system=system,
            subject_key=subject_key,
            created_at=now,
        )
        session.add(job)
    else:
        # Nadpisanie wygrywa: raz zlecone „wyślij z nadpisaniem” nie znika przy zwykłym ponownym zleceniu.
        payload = {**payload, "force": bool(payload.get("force") or (job.payload or {}).get("force"))}
    job.action = action
    job.subject_label = subject_label[:300]
    job.payload = payload
    job.content_hash = content_hash
    job.artifact_id = artifact_id
    job.link_id = link_id
    job.status = OutboxStatus.queued
    job.attempts = 0
    job.next_attempt_at = now
    job.last_error = None
    job.requested_by = actor.id
    job.updated_at = now
    session.flush()
    _record(
        session, job, actor, "integration.queued",
        f"Zlecono wysyłkę: {job.subject_label} → {integ.label(system)}"
        + (f" ({reason})" if reason else "")
        + (" z nadpisaniem zmian po stronie systemu" if payload.get("force") else ""),
        force=bool(payload.get("force")),
    )  # fmt: skip
    return job


def enqueue_story(
    session: Session, artifact: Artifact, *, actor: User, force: bool = False, reason: str | None = None
) -> IntegrationOutbox:
    """„Wyślij do Jiry”: nowa storka → zgłoszenie (po wysłaniu status „przekazana do realizacji”) albo zmiany."""
    if artifact.type != ArtifactType.story or artifact.project_id is None:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "Do Jiry przekazujemy storki (user story).")
    link = integ.artifact_link(session, artifact, IntegrationSystem.jira)
    if link is None and artifact.status not in integ.PUSHABLE_STATUSES:
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            "Do Jiry przekazujemy tylko zatwierdzone storki (ADR-13) — status "
            f"„{STATUS_LABEL_PL[artifact.status.value]}”.",
        )
    project = session.get(Project, artifact.project_id)
    outbound = integ.artifact_outbound(session, artifact, "issue")
    return _enqueue(
        session, project, actor=actor, system=IntegrationSystem.jira,
        action=ACTION_PUSH_LINK if link else ACTION_PUSH_STORY,
        subject_key=f"artifact:{artifact.id}:jira",
        subject_label=f"{artifact.key} {artifact.title}" + (f" ({link.external_id})" if link else ""),
        payload={"force": force}, content_hash=integ.outbound_hash(outbound),
        artifact_id=artifact.id, link_id=link.id if link else None, reason=reason,
    )  # fmt: skip


def enqueue_link(
    session: Session, link: ExternalLink, *, actor: User, force: bool = False, reason: str | None = None
) -> IntegrationOutbox:
    """„Wyślij zmiany” istniejącego powiązania (storka w Jirze, strona w Confluence)."""
    if link.system == IntegrationSystem.teams:
        raise HTTPException(status.HTTP_409_CONFLICT, "Do Teams nic nie wysyłamy — to źródło transkryptów.")
    project = session.get(Project, link.project_id)
    if link.subject_type == integ.SUBJECT_ARTIFACT:
        artifact = session.get(Artifact, link.artifact_id)
        key = f"artifact:{artifact.id}:{link.system.value}"
        label_ = f"{artifact.key} {artifact.title} ({link.external_id})"
    else:
        key, label_ = f"link:{link.id}", f"{integ._subject(link, session).capitalize()} ({link.external_id})"
    return _enqueue(
        session, project, actor=actor, system=link.system, action=ACTION_PUSH_LINK, subject_key=key,
        subject_label=label_, payload={"force": force},
        content_hash=integ.outbound_hash(integ.local_outbound(session, link)),
        artifact_id=link.artifact_id, link_id=link.id, reason=reason,
    )  # fmt: skip


def enqueue_publication(
    session: Session,
    project: Project,
    subject: str,
    *,
    actor: User,
    process: Process | None = None,
    artifact_ids: list[uuid.UUID] | None = None,
    kind: str | None = None,
    title: str | None = None,
    space: str | None = None,
    parent_id: str | None = None,
    parent_title: str | None = None,
    force: bool = False,
) -> IntegrationOutbox:
    """„Opublikuj w Confluence”: co (rejestr pytań, specyfikacja procesu, zestawienie) i gdzie (uwaga 122)."""
    settings = project.integration_settings or {}
    space = space or settings.get("confluence_space") or project.key
    if parent_id is None and space == (settings.get("confluence_space") or project.key):
        parent_id, parent_title = settings.get("confluence_parent_id"), settings.get("confluence_parent_title")
    payload: dict[str, Any] = {
        "subject": subject, "force": force, "space": space, "parent_id": parent_id, "parent_title": parent_title,
    }  # fmt: skip
    if subject == integ.SUBJECT_SPEC:
        if process is None:
            raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "Wskaż proces do opublikowania.")
        payload["process_id"] = str(process.id)
        key, label_ = f"process_spec:{process.id}", f"Specyfikacja procesu „{process.name}”"
        content = integ.spec_page(session, process)
    elif subject == integ.SUBJECT_COLLECTION:
        kind = kind or "stories"
        if kind not in integ.COLLECTION_KINDS:
            raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "Nieznany rodzaj zestawienia.")
        ids = list(dict.fromkeys(artifact_ids or []))
        if not ids:
            raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "Wybierz co najmniej jeden element zestawienia.")
        chosen = list(session.scalars(select(Artifact).where(Artifact.id.in_(ids))))
        stories = kind == "stories"
        if len(chosen) != len(ids) or any(
            a.workspace_id != project.workspace_id
            or (stories and (a.type != ArtifactType.story or a.project_id != project.id))
            or (not stories and a.type == ArtifactType.story)
            for a in chosen
        ):
            raise HTTPException(
                status.HTTP_422_UNPROCESSABLE_CONTENT,
                "Do zestawienia storek wybierz storki tego projektu"
                if stories
                else "Do zestawienia biblioteki wybierz elementy biblioteki tej przestrzeni.",
            )
        collection = {"kind": kind, "artifact_ids": sorted(str(i) for i in ids), "title": (title or "").strip()}
        payload["collection"] = collection
        key = f"collection:{kind}:{_hash(collection['artifact_ids'])[:16]}"
        label_ = collection["title"] or integ.collection_title(project, kind)
        label_ += f" ({len(ids)})"
        content = integ.collection_page(session, project, collection)
    else:
        key, label_ = f"question_register:{project.id}", "Rejestr pytań do biznesu"
        content = integ.questions_page(session, project)
    if parent_title:
        label_ += f" → {space} / {parent_title}"
    return _enqueue(
        session, project, actor=actor, system=IntegrationSystem.confluence, action=ACTION_PUBLISH,
        subject_key=key, subject_label=label_, payload=payload, content_hash=integ.outbound_hash(content),
    )  # fmt: skip


def retry(session: Session, job: IntegrationOutbox, *, actor: User) -> IntegrationOutbox:
    """„Ponów teraz” — także przed terminem kolejnej próby; liczba prób od nowa."""
    if job.status == OutboxStatus.sent:
        raise HTTPException(status.HTTP_409_CONFLICT, "To zadanie zostało już wysłane.")
    job.status = OutboxStatus.queued
    job.attempts = 0
    job.next_attempt_at = utcnow()
    job.requested_by = actor.id
    job.updated_at = utcnow()
    session.flush()
    _record(session, job, actor, "integration.queued", f"Ponowiono wysyłkę: {job.subject_label}", retry=True)
    return job


def project_jobs(session: Session, project: Project, limit: int = 30) -> list[IntegrationOutbox]:
    """Otwarte zadania i ostatnie wysłane (najnowsze najpierw)."""
    open_jobs = list(
        session.scalars(
            select(IntegrationOutbox)
            .where(IntegrationOutbox.project_id == project.id, IntegrationOutbox.status != OutboxStatus.sent)
            .order_by(IntegrationOutbox.updated_at.desc())
        )
    )
    sent = list(
        session.scalars(
            select(IntegrationOutbox)
            .where(IntegrationOutbox.project_id == project.id, IntegrationOutbox.status == OutboxStatus.sent)
            .order_by(IntegrationOutbox.sent_at.desc())
            .limit(max(limit - len(open_jobs), 5))
        )
    )
    return open_jobs + sent


def pending_for_link(session: Session, link_ids: list[uuid.UUID]) -> dict[uuid.UUID, IntegrationOutbox]:
    if not link_ids:
        return {}
    rows = session.scalars(
        select(IntegrationOutbox).where(
            IntegrationOutbox.link_id.in_(link_ids), IntegrationOutbox.status.in_(OPEN_STATUSES)
        )
    )
    return {j.link_id: j for j in rows}


# ---------------------------------------------------------------- wysyłka (wątek roboczy)


def claim_next(session: Session) -> IntegrationOutbox | None:
    return session.scalar(
        select(IntegrationOutbox)
        .where(
            IntegrationOutbox.status.in_((OutboxStatus.queued, OutboxStatus.retrying)),
            IntegrationOutbox.next_attempt_at <= utcnow(),
        )
        .order_by(IntegrationOutbox.next_attempt_at, IntegrationOutbox.created_at)
        .limit(1)
        .with_for_update(skip_locked=True)
    )


def _execute(session: Session, job: IntegrationOutbox, actor: User) -> ExternalLink:
    project = session.get(Project, job.project_id)
    payload = job.payload or {}
    force = bool(payload.get("force"))
    if job.action == ACTION_PUBLISH:
        subject = payload.get("subject")
        process = session.get(Process, uuid.UUID(payload["process_id"])) if payload.get("process_id") else None
        if subject == integ.SUBJECT_SPEC and process is None:
            raise HTTPException(status.HTTP_409_CONFLICT, "Proces do opublikowania nie istnieje.")
        return integ.publish_page(
            session, project, subject, actor=actor, process=process, force=force,
            collection=payload.get("collection"), space=payload.get("space"), parent_id=payload.get("parent_id"),
        )  # fmt: skip
    link = session.get(ExternalLink, job.link_id) if job.link_id else None
    if job.action == ACTION_PUSH_LINK and link is not None:
        return integ.push_link(session, link, actor=actor, force=force)
    artifact = session.get(Artifact, job.artifact_id) if job.artifact_id else None
    if artifact is None:
        raise HTTPException(status.HTTP_409_CONFLICT, "Element AWB do wysłania już nie istnieje.")
    role = project_role(session, actor, session.get(Project, artifact.project_id))
    membership = Access(artifact.workspace_id, actor.id, role, artifact.project_id) if role else None
    if membership is None:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Osoba, która zleciła wysyłkę, nie ma już dostępu.")
    return integ.push_story_to_jira(session, artifact, actor=actor, membership=membership, force=force)


def _retry_after(e: HTTPException) -> int | None:
    value = (e.headers or {}).get("Retry-After")
    return int(value) if value and str(value).isdigit() else None


def run_job(session: Session, job: IntegrationOutbox) -> IntegrationOutbox:
    """Jedna próba wysyłki. Błąd systemu → ponowienie wg `RETRY_MINUTES`; odrzucenie → od razu „błąd”."""
    actor = session.get(User, job.requested_by) if job.requested_by else None
    now = utcnow()
    job.attempts += 1
    job.last_attempt_at = now
    job.updated_at = now
    retriable, message, retry_after = False, None, None
    try:
        if actor is None:
            raise HTTPException(status.HTTP_409_CONFLICT, "Osoba, która zleciła wysyłkę, nie istnieje.")
        with session.begin_nested():
            link = _execute(session, job, actor)
    except HTTPException as e:
        retriable, message = e.status_code == status.HTTP_503_SERVICE_UNAVAILABLE, str(e.detail)
        retry_after = _retry_after(e)
    except Exception:  # noqa: BLE001 — błąd jednego zadania nie zatrzymuje kolejki
        log.exception("Błąd wysyłki %s", job.id)
        retriable, message = True, "Nieoczekiwany błąd podczas wysyłki — spróbujemy ponownie."
    if message is None:
        job.status = OutboxStatus.sent
        job.sent_at = now
        job.last_error = None
        job.link_id = link.id
        job.result_external_id = link.external_id
        session.flush()
        return job
    job.last_error = message
    if retriable and job.attempts < MAX_ATTEMPTS:
        job.status = OutboxStatus.retrying
        wait = timedelta(minutes=RETRY_MINUTES[job.attempts - 1])
        # System podał, kiedy wolno ponowić (`Retry-After` przy 429/503) — nie próbujemy wcześniej.
        if retry_after and timedelta(seconds=retry_after) > wait:
            wait = timedelta(seconds=retry_after)
        job.next_attempt_at = now + wait
        minutes = max(1, round(wait.total_seconds() / 60))
        when = f"kolejna za {minutes} min"
    else:
        job.status = OutboxStatus.failed
        when = "ponów ręcznie" if retriable else "nie ponawiamy — popraw przyczynę i ponów ręcznie"
    session.flush()
    # Próbę wykonuje system (wątek roboczy), nie osoba — wpis bez autora.
    _record(
        session, job, None, "integration.failed",
        f"Nie wysłano: {job.subject_label} — próba {job.attempts} z {MAX_ATTEMPTS}, {when}. {message}",
        attempts=job.attempts, retriable=retriable, error=message,
    )  # fmt: skip
    return job


def run_next(session: Session) -> IntegrationOutbox | None:
    """Pobierz i wyślij jedno zadanie (testy i wątek roboczy)."""
    job = claim_next(session)
    if job is None:
        return None
    return run_job(session, job)


def run_due(session: Session, limit: int = 50) -> int:
    """Wszystkie zadania, których termin minął (testy)."""
    done = 0
    while done < limit and run_next(session) is not None:
        done += 1
    return done
