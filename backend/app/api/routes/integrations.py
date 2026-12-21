"""Integracje (ADR-21): Jira, Confluence i Teams — podgląd, import, przekazywanie, synchronizacja, symulacja."""

import uuid

from fastapi import APIRouter, HTTPException, Response, status
from sqlalchemy import select

from app.api.deps import (
    SessionDep,
    UserDep,
    is_project_team_lead,
    load_artifact,
    load_process,
    load_project,
    require_project_team_lead,
    require_role,
)
from app.integrations.base import ExternalItem
from app.integrations.registry import get_adapter, get_simulator, mode
from app.models import Artifact, ExternalLink, IntegrationOutbox, IntegrationSystem, Process, Project, Role, User
from app.schemas import (
    ArtifactSummary,
    ChangesCheckOut,
    ConfluencePageOut,
    ConfluenceSpaceOut,
    ExternalItemOut,
    ExternalLinkOut,
    ExternalLinkRef,
    IntegrationImport,
    IntegrationLinkCreate,
    IntegrationPublish,
    IntegrationSettingsIn,
    IntegrationSettingsOut,
    IntegrationsOverview,
    IntegrationSync,
    IntegrationSystemOut,
    JiraFetchIn,
    JiraFetchOut,
    OutboxJobOut,
    PublicationIn,
    SimulationOutage,
    SimulationRemoteChange,
    SyncEventOut,
)
from app.services import audit, outbox
from app.services import integration_proposals as inbox
from app.services import integrations as svc
from app.services.content import sanitize_html

router = APIRouter(tags=["Integracje"])


def _subject_label(session, link: ExternalLink) -> str:
    if link.artifact_id:
        a = session.get(Artifact, link.artifact_id)
        return f"{a.key} {a.title}"
    if link.subject_type == svc.SUBJECT_QUESTIONS:
        return "Rejestr pytań do biznesu"
    if link.subject_type == svc.SUBJECT_COLLECTION:
        meta = link.subject_meta or {}
        title = meta.get("title") or svc.collection_title(session.get(Project, link.project_id), meta.get("kind"))
        return f"{title} ({len(meta.get('artifact_ids') or [])})"
    return f"Specyfikacja procesu „{session.get(Process, link.process_id).name}”"


def job_out(session, job: IntegrationOutbox) -> OutboxJobOut:
    requester = session.get(User, job.requested_by) if job.requested_by else None
    payload = job.payload or {}
    return OutboxJobOut(
        id=job.id,
        project_id=job.project_id,
        system=job.system,
        action=job.action,
        subject_label=job.subject_label,
        artifact_id=job.artifact_id,
        link_id=job.link_id,
        status=job.status,
        attempts=job.attempts,
        max_attempts=outbox.MAX_ATTEMPTS,
        force=bool(payload.get("force")),
        next_attempt_at=job.next_attempt_at if job.status.value in ("queued", "retrying") else None,
        last_attempt_at=job.last_attempt_at,
        last_error=job.last_error,
        sent_at=job.sent_at,
        result_external_id=job.result_external_id,
        requested_by_name=requester.display_name if requester else None,
        space=payload.get("space"),
        parent_title=payload.get("parent_title"),
        created_at=job.created_at,
        updated_at=job.updated_at,
    )


def _link_out(
    session,
    st: svc.LinkState,
    history: list[svc.SyncEvent] | None = None,
    jobs: dict[uuid.UUID, IntegrationOutbox] | None = None,
) -> ExternalLinkOut:
    link, item = st.link, st.item
    if history is None:
        history = svc.sync_history(session, [link])[link.id]
    if jobs is None:
        jobs = outbox.pending_for_link(session, [link.id])
    job = jobs.get(link.id)
    artifact = session.get(Artifact, link.artifact_id) if link.artifact_id else None
    return ExternalLinkOut(
        id=link.id,
        project_id=link.project_id,
        system=link.system,
        external_id=link.external_id,
        external_url=link.external_url,
        external_kind=link.external_kind,
        subject_type=link.subject_type,
        subject_label=_subject_label(session, link),
        subject_meta=link.subject_meta,
        container=link.container,
        pending_job=job_out(session, job) if job else None,
        artifact=ArtifactSummary.model_validate(artifact) if artifact else None,
        process_id=link.process_id,
        direction=link.direction,
        simulated=mode() == "mock",
        sync_status=st.status,
        message=st.message,
        remote_title=item.title if item else None,
        remote_status=item.status if item else None,
        remote_fields=item.fields if item else {},
        diff=st.diff,
        last_synced_at=link.last_synced_at,
        history=[SyncEventOut(**vars(e)) for e in history],
    )


def _item_out(session, item: ExternalItem, links: dict[str, ExternalLink]) -> ExternalItemOut:
    out = ExternalItemOut(**item.__dict__)
    if item.body_html:
        out.body_html = sanitize_html(item.body_html)
    link = links.get(item.external_id)
    if link:
        artifact = session.get(Artifact, link.artifact_id) if link.artifact_id else None
        out.linked = ExternalLinkRef(
            link_id=link.id,
            subject_label=_subject_label(session, link),
            artifact=ArtifactSummary.model_validate(artifact) if artifact else None,
        )
    return out


def _links_by_external(session, project: Project, system: IntegrationSystem) -> dict[str, ExternalLink]:
    rows = session.scalars(
        select(ExternalLink).where(ExternalLink.workspace_id == project.workspace_id, ExternalLink.system == system)
    )
    return {link.external_id: link for link in rows}


def _load_link(session, user, link_id: uuid.UUID, minimum: Role) -> ExternalLink:
    link = session.get(ExternalLink, link_id)
    if link is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Nie znaleziono zasobu.")
    load_project(session, user, link.project_id, minimum)
    return link


# ---------------------------------------------------------------- przegląd i podgląd


@router.get(
    "/projects/{project_id}/integrations",
    response_model=IntegrationsOverview,
    summary="Systemy zewnętrzne i ich dostępność (tryb: symulacja / wyłączone)",
)
def overview(project_id: uuid.UUID, session: SessionDep, user: UserDep):
    project = load_project(session, user, project_id, Role.viewer)
    if mode() == "off":
        return IntegrationsOverview(mode="off", systems=[])
    systems = [svc.remote(get_adapter, session, s, project.workspace_id).info() for s in IntegrationSystem]
    return IntegrationsOverview(mode=mode(), systems=[IntegrationSystemOut(**i.__dict__) for i in systems])


@router.get(
    "/projects/{project_id}/integrations/{system}/items",
    response_model=list[ExternalItemOut],
    summary="Elementy projektu w systemie zewnętrznym (zgłoszenia, strony, nagrania)",
)
def list_items(project_id: uuid.UUID, system: IntegrationSystem, session: SessionDep, user: UserDep):
    project = load_project(session, user, project_id, Role.viewer)
    adapter = svc.remote(get_adapter, session, system, project.workspace_id)
    items = svc.remote(adapter.list_items, project.key)
    links = _links_by_external(session, project, system)
    return [_item_out(session, i, links) for i in items]


@router.get(
    "/projects/{project_id}/integrations/{system}/items/{external_id}",
    response_model=ExternalItemOut,
    summary="Podgląd elementu systemu zewnętrznego",
)
def get_item(project_id: uuid.UUID, system: IntegrationSystem, external_id: str, session: SessionDep, user: UserDep):
    project = load_project(session, user, project_id, Role.viewer)
    adapter = svc.remote(get_adapter, session, system, project.workspace_id)
    item = svc.remote(adapter.get_item, project.key, external_id)
    return _item_out(session, item, _links_by_external(session, project, system))


@router.get(
    "/projects/{project_id}/integrations/{system}/items/{external_id}/file",
    summary="Pobranie pliku elementu (np. transkryptu nagrania)",
)
def get_item_file(
    project_id: uuid.UUID, system: IntegrationSystem, external_id: str, session: SessionDep, user: UserDep
):
    project = load_project(session, user, project_id, Role.viewer)
    adapter = svc.remote(get_adapter, session, system, project.workspace_id)
    filename, media_type, data = svc.remote(adapter.file, project.key, external_id)
    return Response(data, media_type=media_type, headers={"Content-Disposition": f'attachment; filename="{filename}"'})


@router.get(
    "/projects/{project_id}/integrations/links",
    response_model=list[ExternalLinkOut],
    summary="Powiązania projektu z systemami zewnętrznymi i stan synchronizacji",
)
def list_links(project_id: uuid.UUID, session: SessionDep, user: UserDep):
    project = load_project(session, user, project_id, Role.viewer)
    links = list(
        session.scalars(
            select(ExternalLink)
            .where(ExternalLink.project_id == project.id)
            .order_by(ExternalLink.system, ExternalLink.created_at)
        )
    )
    if mode() == "off":
        return []
    history = svc.sync_history(session, links)
    jobs = outbox.pending_for_link(session, [link.id for link in links])
    return [_link_out(session, st, history[st.link.id], jobs) for st in svc.states(session, links)]


@router.get(
    "/artifacts/{artifact_id}/integrations",
    response_model=list[ExternalLinkOut],
    summary="Powiązania artefaktu z systemami zewnętrznymi",
)
def artifact_links(artifact_id: uuid.UUID, session: SessionDep, user: UserDep):
    artifact = load_artifact(session, user, artifact_id, Role.viewer)
    links = list(session.scalars(select(ExternalLink).where(ExternalLink.artifact_id == artifact.id)))
    if mode() == "off":
        return []
    history = svc.sync_history(session, links)
    jobs = outbox.pending_for_link(session, [link.id for link in links])
    return [_link_out(session, st, history[st.link.id], jobs) for st in svc.states(session, links)]


# ---------------------------------------------------------------- zapis: AWB → system


@router.post(
    "/artifacts/{artifact_id}/integrations/jira/push",
    deprecated=True,
    response_model=ExternalLinkOut,
    summary="Przekaż storkę do Jiry (nowe zgłoszenie) albo wyślij jej zmiany",
)
def push_to_jira(artifact_id: uuid.UUID, body: IntegrationSync, session: SessionDep, user: UserDep):
    artifact = load_artifact(session, user, artifact_id, Role.analyst)
    membership = require_role(session, user, artifact.workspace_id, Role.analyst)
    link = svc.push_story_to_jira(session, artifact, actor=user, membership=membership, force=body.force)
    return _link_out(session, svc.state_of(session, link))


@router.post(
    "/projects/{project_id}/integrations/confluence/publish",
    deprecated=True,
    response_model=ExternalLinkOut,
    summary="Opublikuj w Confluence rejestr pytań do biznesu albo specyfikację procesu",
)
def publish(project_id: uuid.UUID, body: IntegrationPublish, session: SessionDep, user: UserDep):
    project = load_project(session, user, project_id, Role.analyst)
    process = None
    if body.subject == svc.SUBJECT_SPEC:
        if body.process_id is None:
            raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "Wskaż proces do opublikowania.")
        process, process_project = load_process(session, user, body.process_id, Role.analyst)
        if process_project.id != project.id:
            raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "Proces nie należy do tego projektu.")
    link = svc.publish_page(session, project, body.subject, actor=user, process=process, force=body.force)
    return _link_out(session, svc.state_of(session, link))


@router.post(
    "/integrations/links/{link_id}/push",
    deprecated=True,
    response_model=ExternalLinkOut,
    summary="Wyślij zmiany z AWB do systemu zewnętrznego",
)
def push_link(link_id: uuid.UUID, body: IntegrationSync, session: SessionDep, user: UserDep):
    link = _load_link(session, user, link_id, Role.analyst)
    svc.push_link(session, link, actor=user, force=body.force)
    return _link_out(session, svc.state_of(session, link))


# ---------------------------------------------------------------- odczyt: system → AWB


@router.post(
    "/integrations/links/{link_id}/pull",
    deprecated=True,
    response_model=ExternalLinkOut,
    summary="Przyjmij zmiany z systemu zewnętrznego (nowa wersja artefaktu)",
)
def pull_link(link_id: uuid.UUID, body: IntegrationSync, session: SessionDep, user: UserDep):
    link = _load_link(session, user, link_id, Role.analyst)
    svc.pull_link(session, link, actor=user, force=body.force)
    return _link_out(session, svc.state_of(session, link))


@router.post(
    "/projects/{project_id}/integrations/{system}/items/{external_id}/import",
    deprecated=True,
    response_model=ExternalLinkOut,
    status_code=status.HTTP_201_CREATED,
    summary="Importuj element systemu do AWB (zgłoszenie → storka, strona → element biblioteki)",
)
def import_item(
    project_id: uuid.UUID,
    system: IntegrationSystem,
    external_id: str,
    body: IntegrationImport,
    session: SessionDep,
    user: UserDep,
):
    project = load_project(session, user, project_id, Role.analyst)
    link = svc.import_item(session, project, system, external_id, actor=user, type_=body.type, step_id=body.step_id)
    return _link_out(session, svc.state_of(session, link))


@router.post(
    "/projects/{project_id}/integrations/{system}/items/{external_id}/link",
    response_model=ExternalLinkOut,
    status_code=status.HTTP_201_CREATED,
    summary="Powiąż element systemu z istniejącym artefaktem",
)
def link_item(
    project_id: uuid.UUID,
    system: IntegrationSystem,
    external_id: str,
    body: IntegrationLinkCreate,
    session: SessionDep,
    user: UserDep,
):
    project = load_project(session, user, project_id, Role.analyst)
    artifact = load_artifact(session, user, body.artifact_id, Role.analyst)
    link = svc.link_existing(session, project, system, external_id, artifact, actor=user)
    return _link_out(session, svc.state_of(session, link))


@router.delete(
    "/integrations/links/{link_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Odłącz element AWB od systemu (element w systemie zostaje)",
)
def unlink(link_id: uuid.UUID, session: SessionDep, user: UserDep):
    link = _load_link(session, user, link_id, Role.analyst)
    svc.unlink(session, link, actor=user)


# ---------------------------------------------------------------- kolejka wysyłki (outbox, ADR-30)


@router.post(
    "/artifacts/{artifact_id}/integrations/jira/send",
    response_model=OutboxJobOut,
    status_code=status.HTTP_202_ACCEPTED,
    summary="Wyślij storkę do Jiry przez kolejkę (nowe zgłoszenie albo zmiany)",
)
def send_story(artifact_id: uuid.UUID, body: IntegrationSync, session: SessionDep, user: UserDep):
    artifact = load_artifact(session, user, artifact_id, Role.analyst)
    return job_out(session, outbox.enqueue_story(session, artifact, actor=user, force=body.force))


@router.post(
    "/integrations/links/{link_id}/send",
    response_model=OutboxJobOut,
    status_code=status.HTTP_202_ACCEPTED,
    summary="Wyślij zmiany powiązania przez kolejkę",
)
def send_link(link_id: uuid.UUID, body: IntegrationSync, session: SessionDep, user: UserDep):
    link = _load_link(session, user, link_id, Role.analyst)
    return job_out(session, outbox.enqueue_link(session, link, actor=user, force=body.force))


@router.post(
    "/projects/{project_id}/integrations/confluence/publications",
    response_model=OutboxJobOut,
    status_code=status.HTTP_202_ACCEPTED,
    summary="Opublikuj w Confluence przez kolejkę: co (rejestr, specyfikacja, zestawienie) i gdzie (uwaga 122)",
)
def publish_via_outbox(project_id: uuid.UUID, body: PublicationIn, session: SessionDep, user: UserDep):
    project = load_project(session, user, project_id, Role.analyst)
    process = None
    if body.subject == svc.SUBJECT_SPEC:
        if body.process_id is None:
            raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "Wskaż proces do opublikowania.")
        process, process_project = load_process(session, user, body.process_id, Role.analyst)
        if process_project.id != project.id:
            raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "Proces nie należy do tego projektu.")
    job = outbox.enqueue_publication(
        session, project, body.subject, actor=user, process=process, artifact_ids=body.artifact_ids,
        kind=body.kind, title=body.title, space=body.space, parent_id=body.parent_id,
        parent_title=body.parent_title, force=body.force,
    )  # fmt: skip
    return job_out(session, job)


@router.get(
    "/projects/{project_id}/integrations/outbox",
    response_model=list[OutboxJobOut],
    summary="Kolejka wysyłki: otwarte zadania i ostatnio wysłane",
)
def list_outbox(project_id: uuid.UUID, session: SessionDep, user: UserDep):
    project = load_project(session, user, project_id, Role.viewer)
    return [job_out(session, j) for j in outbox.project_jobs(session, project)]


@router.post(
    "/integrations/outbox/{job_id}/retry",
    response_model=OutboxJobOut,
    summary="Ponów wysyłkę teraz (także po wyczerpaniu prób)",
)
def retry_job(job_id: uuid.UUID, session: SessionDep, user: UserDep):
    job = session.get(IntegrationOutbox, job_id)
    if job is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Nie znaleziono zasobu.")
    load_project(session, user, job.project_id, Role.analyst)
    return job_out(session, outbox.retry(session, job, actor=user))


# ---------------------------------------------------------------- system → skrzynka propozycji (ADR-30)


@router.post(
    "/projects/{project_id}/integrations/jira/fetch",
    response_model=JiraFetchOut,
    summary="Pobierz zgłoszenia z Jiry jako propozycje storek",
)
def fetch_jira(project_id: uuid.UUID, body: JiraFetchIn, session: SessionDep, user: UserDep):
    project = load_project(session, user, project_id, Role.analyst)
    return JiraFetchOut(**inbox.fetch_jira(session, project, actor=user, issue_types=body.issue_types))


@router.post(
    "/projects/{project_id}/integrations/check",
    response_model=ChangesCheckOut,
    summary="Sprawdź zmiany w Jirze i Confluence — propozycje aktualizacji i konflikty",
)
def check_changes(project_id: uuid.UUID, session: SessionDep, user: UserDep):
    project = load_project(session, user, project_id, Role.analyst)
    if mode() == "off":
        raise HTTPException(status.HTTP_409_CONFLICT, "Integracje są wyłączone w konfiguracji.")
    return ChangesCheckOut(**inbox.check_changes(session, project, actor=user))


# ---------------------------------------------------------------- ustawienia i miejsce publikacji


def _settings_out(session, project: Project, user) -> IntegrationSettingsOut:
    return IntegrationSettingsOut(
        **inbox.settings_of(session, project),
        issue_types_available=inbox.ISSUE_TYPES,
        can_edit=user.is_admin or is_project_team_lead(session, user, project),
    )


@router.get(
    "/projects/{project_id}/integrations/settings",
    response_model=IntegrationSettingsOut,
    summary="Ustawienia integracji projektu",
)
def get_settings_(project_id: uuid.UUID, session: SessionDep, user: UserDep):
    project = load_project(session, user, project_id, Role.viewer)
    return _settings_out(session, project, user)


@router.put(
    "/projects/{project_id}/integrations/settings",
    response_model=IntegrationSettingsOut,
    summary="Zmień ustawienia integracji projektu (lider zespołu)",
)
def put_settings(project_id: uuid.UUID, body: IntegrationSettingsIn, session: SessionDep, user: UserDep):
    project = load_project(session, user, project_id, Role.viewer)
    require_project_team_lead(session, user, project, "Ustawienia integracji projektu zmienia lider zespołu projektu.")
    inbox.update_settings(session, project, body.model_dump(mode="json"), actor=user)
    return _settings_out(session, project, user)


@router.get(
    "/projects/{project_id}/integrations/confluence/spaces",
    response_model=list[ConfluenceSpaceOut],
    summary="Przestrzenie Confluence (wybór miejsca publikacji)",
)
def list_spaces(project_id: uuid.UUID, session: SessionDep, user: UserDep):
    project = load_project(session, user, project_id, Role.viewer)
    adapter = svc.remote(get_adapter, session, IntegrationSystem.confluence, project.workspace_id)
    return [ConfluenceSpaceOut(**vars(c)) for c in svc.remote(adapter.list_containers)]


@router.get(
    "/projects/{project_id}/integrations/confluence/spaces/{space}/pages",
    response_model=list[ConfluencePageOut],
    summary="Strony przestrzeni Confluence (strona nadrzędna publikacji)",
)
def list_parent_pages(project_id: uuid.UUID, space: str, session: SessionDep, user: UserDep):
    project = load_project(session, user, project_id, Role.viewer)
    adapter = svc.remote(get_adapter, session, IntegrationSystem.confluence, project.workspace_id)
    return [ConfluencePageOut(**vars(p)) for p in svc.remote(adapter.list_parents, space)]


# ---------------------------------------------------------------- sterowanie symulacją


def _system_out(session, project: Project, system: IntegrationSystem) -> IntegrationSystemOut:
    return IntegrationSystemOut(**svc.remote(get_adapter, session, system, project.workspace_id).info().__dict__)


@router.put(
    "/projects/{project_id}/integrations/{system}/simulation/outage",
    response_model=IntegrationSystemOut,
    summary="Symulacja: włącz lub wyłącz awarię systemu",
)
def simulate_outage(
    project_id: uuid.UUID, system: IntegrationSystem, body: SimulationOutage, session: SessionDep, user: UserDep
):
    project = load_project(session, user, project_id, Role.analyst)
    svc.remote(get_simulator, session, system, project.workspace_id).set_outage(body.enabled)
    return _system_out(session, project, system)


@router.post(
    "/projects/{project_id}/integrations/{system}/simulation/reset",
    response_model=IntegrationSystemOut,
    summary="Symulacja: przywróć dane startowe systemu",
)
def simulate_reset(project_id: uuid.UUID, system: IntegrationSystem, session: SessionDep, user: UserDep):
    project = load_project(session, user, project_id, Role.analyst)
    svc.remote(get_simulator, session, system, project.workspace_id).reset()
    audit.record(
        session,
        workspace_id=project.workspace_id,
        actor=user,
        action="integration.simulation_reset",
        entity_type="project",
        entity_id=project.id,
        summary=f"Przywrócono dane startowe symulacji {svc.gen(system)} (symulacja)",
        data={"system": system.value, "simulated": True},
    )
    return _system_out(session, project, system)


@router.post(
    "/projects/{project_id}/integrations/{system}/simulation/remote-change",
    response_model=ExternalItemOut,
    summary="Symulacja: zmiana wprowadzona po stronie systemu (np. zespół w Jirze)",
)
def simulate_remote_change(
    project_id: uuid.UUID,
    system: IntegrationSystem,
    body: SimulationRemoteChange,
    session: SessionDep,
    user: UserDep,
):
    project = load_project(session, user, project_id, Role.analyst)
    simulator = svc.remote(get_simulator, session, system, project.workspace_id)
    item = svc.remote(simulator.simulate_remote_change, project.key, body.external_id)
    return _item_out(session, item, _links_by_external(session, project, system))
