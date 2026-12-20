"""Synchronizacja AWB ↔ systemy zewnętrzne (ADR-21): przekazanie storek do Jiry, publikacja stron w Confluence,
import i przyjmowanie zmian — przez adaptery z `app/integrations/` (symulacja albo prawdziwe API).

Stan synchronizacji liczymy przy odczycie, porównując odciski wspólnej treści (tytuł, opis, kryteria akceptacji
albo treść strony) w AWB i w systemie z odciskiem z chwili ostatniej synchronizacji (`ExternalLink.synced_hash`).
Status realizacji w Jirze (status, sprint) jest tylko do podglądu (ADR-13) i nie wpływa na stan synchronizacji.

Nic z zewnątrz nie zmienia modelu bez decyzji analityka: import i przyjęcie zmian to zawsze jego akcja.
"""

import hashlib
import html
import json
import re
import uuid
from dataclasses import dataclass, field
from typing import Any

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import utcnow
from app.integrations.base import ExternalItem, IntegrationError, OutboundItem
from app.integrations.registry import get_adapter, mode
from app.models import (
    Artifact,
    ArtifactStatus,
    ArtifactType,
    AuditEvent,
    ExternalLink,
    IntegrationSystem,
    LinkDirection,
    Membership,
    Origin,
    Process,
    Project,
    Relation,
    RelationType,
    StoryQuestion,
    SyncStatus,
    User,
)
from app.models.enums import INTEGRATION_SYSTEM_LABEL_PL, QUESTION_STATUS_LABEL_PL, STATUS_LABEL_PL
from app.services import artifacts as svc
from app.services import audit, workflow
from app.services.content import sanitize_html

SUBJECT_ARTIFACT = "artifact"
SUBJECT_QUESTIONS = "question_register"
SUBJECT_SPEC = "process_spec"
# Do Jiry przekazujemy storki zatwierdzone (ADR-13); przekazana może wysyłać kolejne zmiany.
PUSHABLE_STATUSES = {ArtifactStatus.approved, ArtifactStatus.handed_over}
LIBRARY_IMPORT_TYPES = {
    ArtifactType.rule,
    ArtifactType.term,
    ArtifactType.nfr,
    ArtifactType.decision,
    ArtifactType.component,
    ArtifactType.data_object,
}
PRIORITY_LABEL = {"krytyczny": "krytyczny", "wysoki": "wysoki", "sredni": "średni", "niski": "niski"}


def label(system: IntegrationSystem) -> str:
    return INTEGRATION_SYSTEM_LABEL_PL[system.value]


# Odmiana nazw systemów w komunikatach: „z Jiry”, „do Jiry”, „w Jirze”.
_GENITIVE = {"jira": "Jiry", "confluence": "Confluence", "teams": "Teams"}
_LOCATIVE = {"jira": "Jirze", "confluence": "Confluence", "teams": "Teams"}


def gen(system: IntegrationSystem) -> str:
    return _GENITIVE[system.value]


def loc(system: IntegrationSystem) -> str:
    return _LOCATIVE[system.value]


def remote(fn, *args, **kwargs):
    """Wywołanie adaptera z zamianą błędu systemu zewnętrznego na odpowiedź API z komunikatem po polsku."""
    try:
        return fn(*args, **kwargs)
    except IntegrationError as e:
        raise HTTPException(e.http_status, e.message) from e


# ---------------------------------------------------------------- tekst i odciski

_BLOCK_END = re.compile(r"</(p|div|h[1-6]|li|tr|blockquote)>|<br\s*/?>", re.IGNORECASE)
_TAG = re.compile(r"<[^>]+>")


def html_to_text(value: str | None) -> str:
    if not value:
        return ""
    text_ = _BLOCK_END.sub("\n", value)
    text_ = re.sub(r"</t[dh]>", " ", text_, flags=re.IGNORECASE)
    text_ = html.unescape(_TAG.sub("", text_))
    lines = [re.sub(r"[ \t ]+", " ", line).strip() for line in text_.splitlines()]
    return "\n".join(line for line in lines if line)


def html_to_structured_text(value: str | None) -> str:
    """Tekst do pokazania w porównaniu: zachowuje akapity, nagłówki („## ”) i listy („• ”)."""
    if not value:
        return ""
    v = re.sub(r"<h[1-6][^>]*>", "\n## ", value, flags=re.IGNORECASE)
    v = re.sub(r"<li[^>]*>", "\n• ", v, flags=re.IGNORECASE)
    return html_to_text(v)


def text_to_html(value: str | None) -> str | None:
    if not value:
        return None
    paragraphs = [p.strip() for p in re.split(r"\n\s*\n", value) if p.strip()]
    return "".join("<p>" + html.escape(p).replace("\n", "<br>") + "</p>" for p in paragraphs)


def _norm(value: str | None) -> str:
    return re.sub(r"\s+", " ", value or "").strip()


def _hash(parts: Any) -> str:
    return hashlib.sha256(json.dumps(parts, ensure_ascii=False).encode()).hexdigest()


def _comparable(kind: str, title: str, description: str | None, criteria: list[str], body_html: str | None):
    """Wspólna treść porównywana po obu stronach: dla zgłoszeń tytuł, opis, kryteria; dla stron tytuł i treść."""
    if kind == "issue":
        return {
            "title": _norm(title),
            "description": _norm(description),
            "acceptance_criteria": [_norm(c) for c in criteria if _norm(c)],
        }
    return {"title": _norm(title), "body": _norm(html_to_text(body_html))}


def outbound_hash(item: OutboundItem) -> str:
    return _hash(_comparable(item.kind, item.title, item.description, item.acceptance_criteria, item.body_html))


def remote_hash(item: ExternalItem) -> str:
    return _hash(_comparable(item.kind, item.title, item.description, item.acceptance_criteria, item.body_html))


# ---------------------------------------------------------------- treść wysyłana z AWB


def _criteria(attributes: dict[str, Any] | None) -> list[str]:
    return [str(c) for c in (attributes or {}).get("acceptance_criteria") or []]


def artifact_outbound(session: Session, artifact: Artifact, kind: str, author: str | None = None) -> OutboundItem:
    cur = svc.current_version(session, artifact)
    if kind == "issue":
        return OutboundItem(
            kind="issue",
            title=cur.title,
            description=html_to_text(cur.body) or None,
            acceptance_criteria=_criteria(cur.attributes),
            labels=["awb", f"awb-{artifact.key}"],
            author=author,
        )
    return OutboundItem(kind="page", title=cur.title, body_html=cur.body or "", author=author)


def _e(value: Any) -> str:
    return html.escape(str(value)) if value is not None else ""


def questions_page(session: Session, project: Project, author: str | None = None) -> OutboundItem:
    """Rejestr pytań do biznesu projektu — strona generowana z AWB (bez daty, żeby odcisk był stały)."""
    rows = session.execute(
        select(StoryQuestion, Artifact.key, Artifact.title)
        .join(Artifact, Artifact.id == StoryQuestion.artifact_id)
        .where(Artifact.project_id == project.id)
        .order_by(Artifact.key, StoryQuestion.number)
    ).all()
    body = [
        f"<p>Rejestr pytań do biznesu projektu {_e(project.name)} ({_e(project.key)}). Strona generowana "
        "z Analyst Workbench — pytania i odpowiedzi prowadzimy w AWB, zmiany wprowadzone tutaj zostaną "
        "nadpisane przy kolejnej publikacji.</p>",
        "<table><tbody><tr><th>Storka</th><th>Nr</th><th>Pytanie</th><th>Adresaci</th><th>Priorytet</th>"
        "<th>Status</th><th>Ostatni wpis</th></tr>",
    ]
    for q, key, title in rows:
        last = q.entries[-1].text if q.entries else ""
        body.append(
            f"<tr><td>{_e(key)} {_e(title)}</td><td>#{q.number}</td><td>{_e(q.text)}</td>"
            f"<td>{_e(', '.join(q.addressees))}</td><td>{_e(PRIORITY_LABEL.get(q.priority, q.priority))}</td>"
            f"<td>{_e(QUESTION_STATUS_LABEL_PL[q.status.value])}</td><td>{_e(last)}</td></tr>"
        )
    body.append("</tbody></table>")
    return OutboundItem(
        kind="page", title=f"Pytania do biznesu — {project.name}", body_html="".join(body), author=author
    )


def spec_page(session: Session, process: Process, author: str | None = None) -> OutboundItem:
    """Specyfikacja procesu: kroki, storki z kryteriami akceptacji i stosowanymi regułami (ADR-13)."""
    stories = list(
        session.scalars(
            select(Artifact)
            .where(
                Artifact.project_id == process.project_id,
                Artifact.type == ArtifactType.story,
                Artifact.status != ArtifactStatus.cancelled,
                Artifact.step_id.in_([s.id for s in process.steps]),
            )
            .order_by(Artifact.key)
        )
    )
    rules: dict[uuid.UUID, list[str]] = {}
    if stories:
        for source_id, key, title in session.execute(
            select(Relation.source_id, Artifact.key, Artifact.title)
            .join(Artifact, Artifact.id == Relation.target_id)
            .where(Relation.source_id.in_([s.id for s in stories]), Relation.type == RelationType.applies)
            .order_by(Artifact.key)
        ):
            rules.setdefault(source_id, []).append(f"{key} {title}")
    body = [
        f"<p>Specyfikacja procesu „{_e(process.name)}”. Strona generowana z Analyst Workbench — źródłem prawdy "
        "dla treści wymagań jest AWB (ADR-13).</p>"
    ]
    for step in process.steps:
        body.append(f"<h2>{_e(step.code)} {_e(step.name)}</h2>")
        here = [s for s in stories if s.step_id == step.id]
        if not here:
            body.append("<p><em>Brak storek w tym kroku.</em></p>")
        for story in here:
            cur = svc.current_version(session, story)
            body.append(f"<h3>{_e(story.key)} {_e(cur.title)}</h3>")
            body.append(f"<p><strong>Status w AWB:</strong> {_e(STATUS_LABEL_PL[story.status.value])}</p>")
            if cur.body:
                body.append(sanitize_html(cur.body) if "<" in cur.body else f"<p>{_e(cur.body)}</p>")
            criteria = _criteria(cur.attributes)
            if criteria:
                body.append("<p><strong>Kryteria akceptacji</strong></p><ol>")
                body.extend(f"<li>{_e(c)}</li>" for c in criteria)
                body.append("</ol>")
            if rules.get(story.id):
                body.append("<p><strong>Reguły:</strong> " + "; ".join(_e(r) for r in rules[story.id]) + "</p>")
    return OutboundItem(
        kind="page", title=f"Specyfikacja procesu — {process.name}", body_html="".join(body), author=author
    )


def local_outbound(session: Session, link: ExternalLink, author: str | None = None) -> OutboundItem:
    if link.subject_type == SUBJECT_ARTIFACT:
        return artifact_outbound(session, session.get(Artifact, link.artifact_id), link.external_kind, author)
    if link.subject_type == SUBJECT_QUESTIONS:
        return questions_page(session, session.get(Project, link.project_id), author)
    return spec_page(session, session.get(Process, link.process_id), author)


# ---------------------------------------------------------------- stan synchronizacji


@dataclass
class LinkState:
    link: ExternalLink
    status: SyncStatus
    message: str | None = None
    item: ExternalItem | None = None
    diff: list[dict[str, Any]] = field(default_factory=list)
    local_hash: str | None = None
    remote_hash: str | None = None


DIFF_LABELS = {"title": "tytuł", "description": "opis", "acceptance_criteria": "kryteria akceptacji", "body": "treść"}


def _display(kind: str, title: str, description: str | None, criteria: list[str], body_html: str | None):
    """Treść do pokazania użytkownikowi (z podziałem na linie), w tych samych polach co _comparable."""
    if kind == "issue":
        return {
            "title": title.strip(),
            "description": html_to_text(description) if description and "<" in description else (description or ""),
            "acceptance_criteria": [c.strip() for c in criteria if c.strip()],
        }
    return {"title": title.strip(), "body": html_to_structured_text(body_html)}


def _diff(local: OutboundItem, item: ExternalItem) -> list[dict[str, Any]]:
    a = _comparable(local.kind, local.title, local.description, local.acceptance_criteria, local.body_html)
    b = _comparable(item.kind, item.title, item.description, item.acceptance_criteria, item.body_html)
    da = _display(local.kind, local.title, local.description, local.acceptance_criteria, local.body_html)
    db = _display(item.kind, item.title, item.description, item.acceptance_criteria, item.body_html)
    result = []
    for key in a:
        if a[key] != b[key]:
            show = (
                (lambda v: "\n".join(f"{n}. {c}" for n, c in enumerate(v, 1)))
                if isinstance(da[key], list)
                else (lambda v: v)
            )
            entry = {"field": key, "label": DIFF_LABELS[key], "awb": show(da[key]), "remote": show(db[key])}
            if key == "body":
                entry["awb_html"] = sanitize_html(local.body_html or "")
                entry["remote_html"] = sanitize_html(item.body_html or "")
            result.append(entry)
    return result


def compute_state(session: Session, link: ExternalLink, item: ExternalItem | None, error: str | None) -> LinkState:
    if error:
        return LinkState(link, SyncStatus.unavailable, error)
    if item is None:
        return LinkState(
            link, SyncStatus.missing, f"Element {link.external_id} nie istnieje już w systemie {label(link.system)}."
        )
    local = local_outbound(session, link)
    lh, rh = outbound_hash(local), remote_hash(item)
    if lh == rh:
        st = SyncStatus.synced
    elif lh != link.synced_hash and rh != link.synced_hash:
        st = SyncStatus.conflict
    elif rh != link.synced_hash:
        st = SyncStatus.remote_changes
    else:
        st = SyncStatus.local_changes
    return LinkState(link, st, None, item, [] if st == SyncStatus.synced else _diff(local, item), lh, rh)


def states(session: Session, links: list[ExternalLink]) -> list[LinkState]:
    """Stan wielu powiązań — jedno wywołanie systemu na system i projekt (jak zapytanie JQL `key in (…)`)."""
    groups: dict[tuple[IntegrationSystem, uuid.UUID], list[ExternalLink]] = {}
    for link in links:
        groups.setdefault((link.system, link.project_id), []).append(link)
    result: dict[uuid.UUID, LinkState] = {}
    for (system, project_id), group in groups.items():
        project = session.get(Project, project_id)
        try:
            items = get_adapter(session, system, project.workspace_id).get_items(
                project.key, [g.external_id for g in group]
            )
            error = None
        except IntegrationError as e:
            items, error = {}, e.message
        for link in group:
            result[link.id] = compute_state(session, link, items.get(link.external_id), error)
    return [result[link.id] for link in links]


def state_of(session: Session, link: ExternalLink) -> LinkState:
    return states(session, [link])[0]


# ---------------------------------------------------------------- operacje


def _require_reachable(st: LinkState) -> None:
    if st.status == SyncStatus.unavailable:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, st.message)
    if st.status == SyncStatus.missing:
        raise HTTPException(status.HTTP_409_CONFLICT, st.message)


def _record(session, link: ExternalLink, actor: User, action: str, summary: str, simulated: bool, **data) -> None:
    entity_type, entity_id = ("artifact", link.artifact_id) if link.artifact_id else ("project", link.project_id)
    audit.record(
        session,
        workspace_id=link.workspace_id,
        actor=actor,
        action=action,
        entity_type=entity_type,
        entity_id=entity_id,
        summary=summary + (" (symulacja)" if simulated else ""),
        data={"system": link.system.value, "external_id": link.external_id, "simulated": simulated, **data},
    )


def _subject(link: ExternalLink, session: Session) -> str:
    if link.artifact_id:
        return session.get(Artifact, link.artifact_id).key
    return "rejestr pytań" if link.subject_type == SUBJECT_QUESTIONS else "specyfikację procesu"


def _mark_synced(link: ExternalLink, item: ExternalItem) -> None:
    link.synced_hash = remote_hash(item)
    link.synced_remote_revision = item.revision
    link.last_synced_at = utcnow()
    if item.url:
        link.external_url = item.url


def artifact_link(session: Session, artifact: Artifact, system: IntegrationSystem) -> ExternalLink | None:
    return session.scalar(
        select(ExternalLink).where(ExternalLink.artifact_id == artifact.id, ExternalLink.system == system)
    )


def push_story_to_jira(
    session: Session, artifact: Artifact, *, actor: User, membership: Membership, force: bool = False
) -> ExternalLink:
    """Przekaż storkę do Jiry: nowe zgłoszenie (storka zatwierdzona → „przekazana do realizacji”) albo zmiany."""
    existing = artifact_link(session, artifact, IntegrationSystem.jira)
    if existing:
        return push_link(session, existing, actor=actor, force=force)
    if artifact.type != ArtifactType.story or artifact.project_id is None:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "Do Jiry przekazujemy storki (user story).")
    if artifact.status not in PUSHABLE_STATUSES:
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            "Do Jiry przekazujemy tylko zatwierdzone storki (ADR-13) — status "
            f"„{STATUS_LABEL_PL[artifact.status.value]}”.",
        )
    project = session.get(Project, artifact.project_id)
    adapter = remote(get_adapter, session, IntegrationSystem.jira, artifact.workspace_id)
    outbound = artifact_outbound(session, artifact, "issue", actor.display_name)
    item = remote(adapter.create_item, project.key, outbound)
    link = ExternalLink(
        workspace_id=artifact.workspace_id,
        project_id=artifact.project_id,
        system=IntegrationSystem.jira,
        external_id=item.external_id,
        external_url=item.url,
        external_kind="issue",
        subject_type=SUBJECT_ARTIFACT,
        artifact_id=artifact.id,
        direction=LinkDirection.outbound,
        synced_hash=remote_hash(item),
        synced_remote_revision=item.revision,
        created_by=actor.id,
    )
    session.add(link)
    session.flush()
    _record(
        session, link, actor, "integration.pushed",
        f"Przekazano {artifact.key} do Jiry jako {item.external_id}", adapter.simulated,
        version=artifact.current_version,
    )  # fmt: skip
    if artifact.status == ArtifactStatus.approved:
        workflow.change_status(
            session, artifact, membership, actor, ArtifactStatus.handed_over, f"przekazano do Jiry: {item.external_id}"
        )
    return link


def push_link(session: Session, link: ExternalLink, *, actor: User, force: bool = False) -> ExternalLink:
    """Wyślij zmiany z AWB do systemu. Zmiany po stronie systemu nadpisujemy tylko na wyraźne żądanie (`force`)."""
    adapter = remote(get_adapter, session, link.system, link.workspace_id)
    st = state_of(session, link)
    _require_reachable(st)
    if st.status == SyncStatus.synced:
        return link
    if st.status in (SyncStatus.remote_changes, SyncStatus.conflict) and not force:
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            f"W {loc(link.system)} są zmiany, których nie ma w AWB. Przyjmij je albo wyślij wersję "
            "z AWB z nadpisaniem.",
        )
    project = session.get(Project, link.project_id)
    outbound = local_outbound(session, link, actor.display_name)
    version = session.get(Artifact, link.artifact_id).current_version if link.artifact_id else None
    outbound.comment = (
        f"Zaktualizowano z Analyst Workbench ({_subject(link, session)}"
        + (f", wersja {version}" if version else "")
        + f") przez {actor.display_name}."
    )
    item = remote(adapter.update_item, project.key, link.external_id, outbound)
    _mark_synced(link, item)
    _record(
        session, link, actor, "integration.updated",
        f"Wysłano zmiany {_subject(link, session)} do {gen(link.system)} ({link.external_id})"
        + (" z nadpisaniem zmian po stronie systemu" if st.status != SyncStatus.local_changes else ""),
        adapter.simulated, version=version, diff=st.diff,
    )  # fmt: skip
    return link


def pull_link(session: Session, link: ExternalLink, *, actor: User, force: bool = False) -> ExternalLink:
    """Przyjmij zmiany z systemu do AWB — nowa wersja artefaktu (pochodzenie: import), propagacja aktualności."""
    if link.subject_type != SUBJECT_ARTIFACT:
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            "Ta strona jest generowana z AWB — zmian z Confluence nie przyjmujemy. Opublikuj ją ponownie.",
        )
    adapter = remote(get_adapter, session, link.system, link.workspace_id)
    st = state_of(session, link)
    _require_reachable(st)
    if st.status == SyncStatus.synced:
        return link
    if st.status in (SyncStatus.local_changes, SyncStatus.conflict) and not force:
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            "W AWB są zmiany, których nie ma w systemie — przyjęcie zmian je nadpisze. Wyślij je albo potwierdź "
            "nadpisanie.",
        )
    artifact = session.get(Artifact, link.artifact_id)
    item = st.item
    cur = svc.current_version(session, artifact)
    changes: dict[str, Any] = {"title": item.title}
    if item.kind == "issue":
        if _norm(html_to_text(cur.body)) != _norm(item.description):
            changes["body"] = text_to_html(item.description)
        changes["attributes"] = {**(cur.attributes or {}), "acceptance_criteria": item.acceptance_criteria}
    else:
        changes["body"] = item.body_html
    changes["change_note"] = f"Przyjęto zmiany z {gen(link.system)} ({link.external_id}, wersja {item.revision})"
    svc.update_artifact(session, artifact, changes, actor=actor, origin=Origin.import_)
    _mark_synced(link, item)
    _record(
        session, link, actor, "integration.pulled",
        f"Przyjęto zmiany z {gen(link.system)} ({link.external_id}) do {artifact.key}", adapter.simulated,
        diff=st.diff,
    )  # fmt: skip
    return link


def _ensure_not_linked(session: Session, workspace_id: uuid.UUID, system: IntegrationSystem, external_id: str):
    existing = session.scalar(
        select(ExternalLink).where(
            ExternalLink.workspace_id == workspace_id,
            ExternalLink.system == system,
            ExternalLink.external_id == external_id,
        )
    )
    if existing:
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            f"{external_id} jest już powiązany z elementem AWB ({_subject(existing, session)}).",
        )


def import_item(
    session: Session,
    project: Project,
    system: IntegrationSystem,
    external_id: str,
    *,
    actor: User,
    type_: ArtifactType | None,
    step_id: uuid.UUID | None,
) -> ExternalLink:
    """Import na żądanie analityka: zgłoszenie z Jiry → storka, strona z Confluence → element biblioteki."""
    adapter = remote(get_adapter, session, system, project.workspace_id)
    if system == IntegrationSystem.teams:
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            "Transkryptów nie importujemy wprost — ekstrakcja storek i pytań z transkryptu to skill (iteracja 8).",
        )
    _ensure_not_linked(session, project.workspace_id, system, external_id)
    item = remote(adapter.get_item, project.key, external_id)
    note = f"Zaimportowano z {gen(system)} ({external_id})"
    if system == IntegrationSystem.jira:
        artifact = svc.create_artifact(
            session, actor=actor, workspace_id=project.workspace_id, project_id=project.id, type=ArtifactType.story,
            key=item.external_id, title=item.title, body=text_to_html(item.description),
            attributes={"acceptance_criteria": item.acceptance_criteria}, step_id=step_id, owner_id=actor.id,
            source_system=system.value, external_id=external_id, origin=Origin.import_, change_note=note,
        )  # fmt: skip
    else:
        type_ = type_ or ArtifactType.decision
        if type_ not in LIBRARY_IMPORT_TYPES:
            raise HTTPException(
                status.HTTP_422_UNPROCESSABLE_CONTENT, "Stronę z Confluence importujemy jako element biblioteki."
            )
        artifact = svc.create_artifact(
            session, actor=actor, workspace_id=project.workspace_id, project_id=project.id, type=type_,
            key=f"CONF-{external_id}", title=item.title, body=item.body_html, owner_id=actor.id,
            source_system=system.value, external_id=external_id, origin=Origin.import_, change_note=note,
            category="Z Confluence",
        )  # fmt: skip
    link = ExternalLink(
        workspace_id=project.workspace_id,
        project_id=project.id,
        system=system,
        external_id=external_id,
        external_url=item.url,
        external_kind=item.kind,
        subject_type=SUBJECT_ARTIFACT,
        artifact_id=artifact.id,
        direction=LinkDirection.inbound,
        synced_hash=outbound_hash(artifact_outbound(session, artifact, item.kind)),
        synced_remote_revision=item.revision,
        created_by=actor.id,
    )
    session.add(link)
    session.flush()
    _record(
        session, link, actor, "integration.imported",
        f"Zaimportowano {external_id} z {gen(system)} jako {artifact.key}", adapter.simulated,
    )  # fmt: skip
    return link


def link_existing(
    session: Session, project: Project, system: IntegrationSystem, external_id: str, artifact: Artifact, *, actor: User
) -> ExternalLink:
    """Powiąż element systemu z istniejącym artefaktem (np. zgłoszenie założone w Jirze ręcznie).

    Odcisk synchronizacji = treść AWB, więc różnice po stronie systemu pokażą się jako „zmiany w systemie”
    do przejrzenia — analityk je przyjmuje albo nadpisuje wersją z AWB.
    """
    adapter = remote(get_adapter, session, system, project.workspace_id)
    if system == IntegrationSystem.teams:
        raise HTTPException(status.HTTP_409_CONFLICT, "Nagrań z Teams nie wiążemy z artefaktami.")
    if artifact.project_id != project.id:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "Artefakt nie należy do tego projektu.")
    if artifact_link(session, artifact, system):
        raise HTTPException(status.HTTP_409_CONFLICT, f"{artifact.key} jest już powiązany z elementem w {loc(system)}.")
    _ensure_not_linked(session, project.workspace_id, system, external_id)
    item = remote(adapter.get_item, project.key, external_id)
    if item.kind == "issue" and artifact.type != ArtifactType.story:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "Zgłoszenie z Jiry wiążemy ze storką.")
    link = ExternalLink(
        workspace_id=project.workspace_id,
        project_id=project.id,
        system=system,
        external_id=external_id,
        external_url=item.url,
        external_kind=item.kind,
        subject_type=SUBJECT_ARTIFACT,
        artifact_id=artifact.id,
        direction=LinkDirection.inbound,
        synced_hash=outbound_hash(artifact_outbound(session, artifact, item.kind)),
        synced_remote_revision=item.revision,
        created_by=actor.id,
    )
    session.add(link)
    session.flush()
    _record(
        session, link, actor, "integration.linked",
        f"Powiązano {artifact.key} z {external_id} w {loc(system)}", adapter.simulated,
    )  # fmt: skip
    return link


def publish_page(
    session: Session,
    project: Project,
    subject_type: str,
    *,
    actor: User,
    process: Process | None = None,
    force: bool = False,
) -> ExternalLink:
    """Opublikuj w Confluence dokument generowany z AWB: rejestr pytań do biznesu albo specyfikację procesu."""
    adapter = remote(get_adapter, session, IntegrationSystem.confluence, project.workspace_id)
    query = select(ExternalLink).where(
        ExternalLink.project_id == project.id,
        ExternalLink.system == IntegrationSystem.confluence,
        ExternalLink.subject_type == subject_type,
    )
    if subject_type == SUBJECT_SPEC:
        query = query.where(ExternalLink.process_id == process.id)
    link = session.scalar(query)
    replaced = None
    if link:
        st = state_of(session, link)
        if st.status != SyncStatus.missing:
            return push_link(session, link, actor=actor, force=force)
        replaced = link.external_id  # strona usunięta w systemie — publikujemy od nowa (wpis niżej)
        session.delete(link)
        session.flush()
    outbound = (
        questions_page(session, project, actor.display_name)
        if subject_type == SUBJECT_QUESTIONS
        else spec_page(session, process, actor.display_name)
    )
    item = remote(adapter.create_item, project.key, outbound)
    link = ExternalLink(
        workspace_id=project.workspace_id,
        project_id=project.id,
        system=IntegrationSystem.confluence,
        external_id=item.external_id,
        external_url=item.url,
        external_kind="page",
        subject_type=subject_type,
        process_id=process.id if process else None,
        direction=LinkDirection.outbound,
        synced_hash=remote_hash(item),
        synced_remote_revision=item.revision,
        created_by=actor.id,
    )
    session.add(link)
    session.flush()
    _record(
        session, link, actor, "integration.published",
        f"Opublikowano {_subject(link, session)} w Confluence: „{item.title}”"
        + (f" (poprzednia strona {replaced} nie istnieje)" if replaced else ""), adapter.simulated,
        replaced_external_id=replaced,
    )  # fmt: skip
    return link


SYNC_ACTIONS = {
    "integration.pushed": "przekazano z AWB",
    "integration.published": "opublikowano z AWB",
    "integration.updated": "wysłano zmiany z AWB",
    "integration.pulled": "przyjęto zmiany do AWB",
    "integration.imported": "zaimportowano do AWB",
    "integration.linked": "powiązano",
}
HISTORY_LIMIT = 10


@dataclass
class SyncEvent:
    occurred_at: Any
    action: str
    label: str
    actor: str | None
    summary: str
    diff: list[dict[str, Any]]


def sync_history(session: Session, links: list[ExternalLink]) -> dict[uuid.UUID, list[SyncEvent]]:
    """Historia synchronizacji powiązań z dziennika audytu (uwaga 7 z przeglądu 0.12.0): kiedy, kto i jaki zakres
    różnic przeniesiono. Zakres różnic zapisujemy w dzienniku przy wysyłce i przyjęciu zmian, więc nie znika po
    synchronizacji. Najnowsze najpierw, najwyżej `HISTORY_LIMIT` na powiązanie."""
    if not links:
        return {}
    session.flush()  # wpis z tego samego żądania (np. właśnie przyjęte zmiany) też ma trafić do historii
    by_key = {(link.workspace_id, link.system.value, link.external_id): link for link in links}
    events = session.scalars(
        select(AuditEvent)
        .where(
            AuditEvent.workspace_id.in_({link.workspace_id for link in links}),
            AuditEvent.action.in_(SYNC_ACTIONS),
            AuditEvent.data["external_id"].astext.in_({link.external_id for link in links}),
        )
        .order_by(AuditEvent.occurred_at.desc(), AuditEvent.id.desc())
    )
    names = {}
    result: dict[uuid.UUID, list[SyncEvent]] = {link.id: [] for link in links}
    for ev in events:
        link = by_key.get((ev.workspace_id, ev.data.get("system"), ev.data.get("external_id")))
        # Ten sam identyfikator mógł być wcześniej powiązany z czymś innym — liczymy tylko od powstania powiązania.
        if link is None or ev.occurred_at < link.created_at or len(result[link.id]) >= HISTORY_LIMIT:
            continue
        if ev.actor_id and ev.actor_id not in names:
            user = session.get(User, ev.actor_id)
            names[ev.actor_id] = user.display_name if user else None
        result[link.id].append(
            SyncEvent(
                occurred_at=ev.occurred_at,
                action=ev.action,
                label=SYNC_ACTIONS[ev.action],
                actor=names.get(ev.actor_id),
                summary=ev.summary,
                diff=list(ev.data.get("diff") or []),
            )
        )
    return result


def unlink(session: Session, link: ExternalLink, *, actor: User) -> None:
    simulated = mode() == "mock"
    _record(
        session, link, actor, "integration.unlinked",
        f"Odłączono {_subject(link, session)} od {link.external_id} w {loc(link.system)}", simulated,
    )  # fmt: skip
    session.delete(link)
    session.flush()
