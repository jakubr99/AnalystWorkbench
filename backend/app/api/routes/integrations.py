"""Integracje (ADR-21): Jira, Confluence i Teams — podgląd, import, przekazywanie, synchronizacja, symulacja."""

import uuid

from fastapi import APIRouter, HTTPException, Response, status
from sqlalchemy import select

from app.api.deps import SessionDep, UserDep, load_artifact, load_process, load_project, require_role
from app.integrations.base import ExternalItem
from app.integrations.registry import get_adapter, get_simulator, mode
from app.models import Artifact, ExternalLink, IntegrationSystem, Process, Project, Role
from app.schemas import (
    ArtifactSummary,
    ExternalItemOut,
    ExternalLinkOut,
    ExternalLinkRef,
    IntegrationImport,
    IntegrationLinkCreate,
    IntegrationPublish,
    IntegrationsOverview,
    IntegrationSync,
    IntegrationSystemOut,
    SimulationOutage,
    SimulationRemoteChange,
    SyncEventOut,
)
from app.services import audit
from app.services import integrations as svc
from app.services.content import sanitize_html

router = APIRouter(tags=["Integracje"])


def _subject_label(session, link: ExternalLink) -> str:
    if link.artifact_id:
        a = session.get(Artifact, link.artifact_id)
        return f"{a.key} {a.title}"
    if link.subject_type == svc.SUBJECT_QUESTIONS:
        return "Rejestr pytań do biznesu"
    return f"Specyfikacja procesu „{session.get(Process, link.process_id).name}”"


def _link_out(session, st: svc.LinkState, history: list[svc.SyncEvent] | None = None) -> ExternalLinkOut:
    link, item = st.link, st.item
    if history is None:
        history = svc.sync_history(session, [link])[link.id]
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
    return [_link_out(session, st, history[st.link.id]) for st in svc.states(session, links)]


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
    return [_link_out(session, st, history[st.link.id]) for st in svc.states(session, links)]


# ---------------------------------------------------------------- zapis: AWB → system


@router.post(
    "/artifacts/{artifact_id}/integrations/jira/push",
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
    response_model=ExternalLinkOut,
    summary="Przyjmij zmiany z systemu zewnętrznego (nowa wersja artefaktu)",
)
def pull_link(link_id: uuid.UUID, body: IntegrationSync, session: SessionDep, user: UserDep):
    link = _load_link(session, user, link_id, Role.analyst)
    svc.pull_link(session, link, actor=user, force=body.force)
    return _link_out(session, svc.state_of(session, link))


@router.post(
    "/projects/{project_id}/integrations/{system}/items/{external_id}/import",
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
