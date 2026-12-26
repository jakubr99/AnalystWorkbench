"""Integracje przez skrzynkę propozycji (iteracja 14, ADR-30).

Nic z systemu zewnętrznego nie zmienia modelu wymagań bez decyzji analityka (ADR-02) — tak samo jak wynik AI:

- „Pobierz z Jiry” → propozycje „nowy element” (storki) z odnośnikiem do zgłoszenia zamiast cytatu; krok procesu
  dobiera skrypt ze słownika etykieta/komponent → krok (ustawienia integracji projektu, ADR-15),
- „Sprawdź zmiany” → propozycje „aktualizacja” dla powiązań ze zmianami w systemie; zmiany po obu stronach to
  konflikt — propozycja z wyborem: wersja z systemu, wersja AWB (wysyłka przez outbox) albo ręczne scalenie.

Propozycje z integracji mają `origin = integration` i nie mają operacji AI — nie liczą się do „Zużycia AI”.
Przyjęcie tworzy wersję z pochodzeniem „import” (`artifact_versions.proposal_id` wskazuje propozycję).
"""

import uuid
from typing import Any

from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.db import utcnow
from app.integrations.atlassian.jira import PROJECT_KEY
from app.integrations.base import ExternalItem, IntegrationError
from app.integrations.registry import PROJECT_MODES, PROJECT_SIMULATION, get_adapter, is_simulated, mode
from app.models import (
    Artifact,
    ArtifactStatus,
    ArtifactType,
    ExternalLink,
    IntegrationOutbox,
    IntegrationSystem,
    LinkDirection,
    Origin,
    Process,
    ProcessStep,
    Project,
    Proposal,
    ProposalKind,
    ProposalOrigin,
    ProposalStatus,
    SyncStatus,
    User,
)
from app.models.enums import PROPOSALS_ACC, PROPOSALS_NOM, STATUS_LABEL_PL, count_pl
from app.services import artifacts as artifacts_svc
from app.services import audit, outbox
from app.services import integrations as integ
from app.services.graph import _analyze, _similar

DEFAULT_ISSUE_TYPES = ["Story"]
# Typy zgłoszeń z Jiry, które można pobrać jako propozycje storek (Z14-3: Story domyślnie, reszta filtrem).
ISSUE_TYPES = ["Story", "Epic", "Zadanie techniczne", "Błąd"]


# ---------------------------------------------------------------- ustawienia integracji projektu


def settings_of(session: Session, project: Project) -> dict[str, Any]:
    """Ustawienia z wartościami domyślnymi; słownik kroków tylko z istniejącymi krokami projektu."""
    raw = project.integration_settings or {}
    steps = _project_steps(session, project)
    mapping = [
        {"match": m["match"], "step_id": m["step_id"]}
        for m in raw.get("step_mapping") or []
        if m.get("match") and m.get("step_id") in steps
    ]
    return {
        "mode": raw.get("mode") if raw.get("mode") in PROJECT_MODES else PROJECT_SIMULATION,
        "jira_project_key": integ.jira_key(project),
        "jira_issue_types": list(raw.get("jira_issue_types") or DEFAULT_ISSUE_TYPES),
        "step_mapping": mapping,
        "confluence_space": raw.get("confluence_space") or project.key,
        "confluence_parent_id": raw.get("confluence_parent_id"),
        "confluence_parent_title": raw.get("confluence_parent_title"),
    }


def _project_steps(session: Session, project: Project) -> dict[str, ProcessStep]:
    rows = session.scalars(
        select(ProcessStep).join(Process, Process.id == ProcessStep.process_id).where(Process.project_id == project.id)
    )
    return {str(s.id): s for s in rows}


def update_settings(session: Session, project: Project, data: dict[str, Any], *, actor: User) -> dict[str, Any]:
    steps = _project_steps(session, project)
    mapping, seen = [], set()
    for m in data.get("step_mapping") or []:
        match = str(m.get("match") or "").strip().lower()
        step_id = str(m.get("step_id") or "")
        if not match:
            continue
        if step_id not in steps:
            raise HTTPException(
                status.HTTP_422_UNPROCESSABLE_CONTENT, f"Etykieta „{match}”: wybierz krok procesu z tego projektu."
            )
        if match in seen:
            raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, f"Etykieta „{match}” występuje dwa razy.")
        seen.add(match)
        mapping.append({"match": match, "step_id": step_id})
    types = [t for t in data.get("jira_issue_types") or DEFAULT_ISSUE_TYPES if t in ISSUE_TYPES]
    if not types:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "Wybierz co najmniej jeden typ zgłoszeń z Jiry.")
    jira_project_key = str(data.get("jira_project_key") or "").strip().upper() or None
    if jira_project_key and not PROJECT_KEY.match(jira_project_key):
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT,
            "Klucz projektu w Jirze to wielkie litery i cyfry, zaczyna się od litery (np. KRED).",
        )
    if (jira_project_key or project.key) != integ.jira_key(project) and session.scalar(
        select(ExternalLink.id)
        .where(ExternalLink.project_id == project.id, ExternalLink.system == IntegrationSystem.jira)
        .limit(1)
    ):
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            "Nie można zmienić projektu w Jirze, dopóki storki są powiązane ze zgłoszeniami obecnego projektu — "
            "odłącz je w zakładce Integracje.",
        )
    raw = project.integration_settings or {}
    new = {
        # Tryb integracji zmienia tylko administrator (`set_mode`) — tutaj go zachowujemy.
        **({"mode": raw["mode"]} if raw.get("mode") else {}),
        "jira_project_key": jira_project_key,
        "jira_issue_types": types,
        "step_mapping": mapping,
        "confluence_space": (data.get("confluence_space") or "").strip() or None,
        "confluence_parent_id": (data.get("confluence_parent_id") or "").strip() or None,
        "confluence_parent_title": (data.get("confluence_parent_title") or "").strip() or None,
    }
    project.integration_settings = new
    session.flush()
    place = new["confluence_space"] or project.key
    if new["confluence_parent_title"]:
        place += f" / {new['confluence_parent_title']}"
    audit.record(
        session,
        workspace_id=project.workspace_id,
        actor=actor,
        action="integration.settings_changed",
        entity_type="project",
        entity_id=project.id,
        summary=f"Zmieniono ustawienia integracji projektu {project.key}: projekt w Jirze "
        f"{jira_project_key or project.key}, typy zgłoszeń {', '.join(types)}, "
        f"słownik kroków ({len(mapping)}), miejsce publikacji w Confluence: {place}",
        data=new,
    )
    return settings_of(session, project)


def mode_blockers(session: Session, project: Project) -> list[str]:
    """Co blokuje zmianę trybu integracji projektu (A-4): powiązania wskazywałyby na elementy innego systemu."""
    links = session.scalar(select(func.count()).select_from(ExternalLink).where(ExternalLink.project_id == project.id))
    jobs = session.scalar(
        select(func.count())
        .select_from(IntegrationOutbox)
        .where(IntegrationOutbox.project_id == project.id, IntegrationOutbox.status.in_(outbox.OPEN_STATUSES))
    )
    proposals = session.scalar(
        select(func.count())
        .select_from(Proposal)
        .where(
            Proposal.project_id == project.id,
            Proposal.origin == ProposalOrigin.integration,
            Proposal.status == ProposalStatus.pending,
        )
    )
    blockers = []
    if links:
        blockers.append(f"powiązania z Jirą lub Confluence ({links}) — odłącz je w zakładce Integracje")
    if jobs:
        blockers.append(f"otwarte zadania w kolejce wysyłki ({jobs})")
    if proposals:
        blockers.append(f"propozycje z integracji czekające na decyzję ({proposals}) — przyjmij albo odrzuć je")
    return blockers


def set_mode(session: Session, project: Project, new_mode: str, *, actor: User) -> dict[str, Any]:
    """Przełącz projekt między symulacją a Atlassian Cloud (A-4, Z15-1) — administrator systemu."""
    from app.integrations.atlassian.http import configured, site_url

    if new_mode not in PROJECT_MODES:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "Nieznany tryb integracji.")
    current = settings_of(session, project)["mode"]
    if new_mode == current:
        return settings_of(session, project)
    if new_mode != PROJECT_SIMULATION:
        if mode() != "live":
            raise HTTPException(
                status.HTTP_409_CONFLICT,
                "Serwer działa w trybie symulacji — przełączenie projektu na Atlassian Cloud wymaga "
                "AWB_INTEGRATIONS_MODE=live w ustawieniach serwera.",
            )
        if not configured(get_settings()):
            raise HTTPException(
                status.HTTP_409_CONFLICT,
                "Serwer nie ma danych połączenia z Atlassian Cloud (AWB_ATLASSIAN_BASE_URL, AWB_ATLASSIAN_EMAIL, "
                "AWB_ATLASSIAN_API_TOKEN) — ustawia je administrator serwera.",
            )
    blockers = mode_blockers(session, project)
    if blockers:
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            "Nie można zmienić trybu integracji projektu, dopóki są: " + "; ".join(blockers) + ".",
        )
    project.integration_settings = {**(project.integration_settings or {}), "mode": new_mode}
    session.flush()
    where_ = (
        f"Atlassian Cloud ({site_url(get_settings()).removeprefix('https://')})"
        if new_mode != PROJECT_SIMULATION
        else "symulację"
    )
    audit.record(
        session,
        workspace_id=project.workspace_id,
        actor=actor,
        action="integration.mode_changed",
        entity_type="project",
        entity_id=project.id,
        summary=f"Projekt {project.key} przełączono na {where_}",
        data={"from": current, "to": new_mode},
    )
    return settings_of(session, project)


def check_connection(session: Session, project: Project, *, actor: User) -> dict[str, Any]:
    """„Sprawdź połączenie” (A-6): lista kontrolna po polsku. Gdy serwer ma tryb `live`, sprawdzamy Atlassian Cloud
    także dla projektu jeszcze na symulacji — żeby upewnić się przed przełączeniem."""
    from app.integrations.atlassian.http import AtlassianNotConfigured
    from app.integrations.base import ConnectionCheck, IntegrationError

    settings = settings_of(session, project)
    space = settings["confluence_space"]
    if mode() == "off":
        raise HTTPException(status.HTTP_409_CONFLICT, "Integracje są wyłączone w konfiguracji.")
    target = "atlassian" if mode() == "live" else "simulation"
    checks: list[ConnectionCheck] = []
    if target == "atlassian":
        from app.integrations.atlassian.confluence import ConfluenceCloudAdapter
        from app.integrations.atlassian.jira import JiraCloudAdapter

        try:
            jira, confluence = JiraCloudAdapter(get_settings()), ConfluenceCloudAdapter(get_settings())
        except AtlassianNotConfigured as e:
            checks = [ConnectionCheck("Dane połączenia z Atlassian Cloud", False, e.message)]
        else:
            checks = jira.check_connection(settings["jira_project_key"])
            if checks and checks[0].ok is not False:
                checks += confluence.check_connection(space)
    else:
        for system, key in (
            (IntegrationSystem.jira, settings["jira_project_key"]),
            (IntegrationSystem.confluence, space),
        ):
            try:
                checks += get_adapter(session, system, project).check_connection(key)
            except IntegrationError as e:
                checks.append(ConnectionCheck(integ.label(system), False, e.message))
    ok = all(c.ok is not False for c in checks)
    if not ok:
        failed = [c for c in checks if c.ok is False]
        audit.record(
            session,
            workspace_id=project.workspace_id,
            actor=actor,
            action="integration.connection_checked",
            entity_type="project",
            entity_id=project.id,
            summary=f"Sprawdzenie połączenia integracji projektu {project.key} nie powiodło się: "
            + "; ".join(f"{c.label} — {c.detail}" for c in failed)[:900],
            data={"target": target, "failed": [c.label for c in failed]},
        )
    return {"target": target, "ok": ok, "checks": [vars(c) for c in checks]}


def match_step(item: ExternalItem, mapping: list[dict[str, str]], steps: dict[str, ProcessStep]):
    """Krok ze słownika: pierwsza etykieta lub komponent zgłoszenia, który jest w słowniku (skrypt, bez AI)."""
    names = [str(x).lower() for x in [*(item.fields.get("labels") or []), *(item.fields.get("components") or [])]]
    for m in mapping:
        if m["match"] in names and m["step_id"] in steps:
            return steps[m["step_id"]], m["match"]
    return None, None


# ---------------------------------------------------------------- propozycje


def _ref(item: ExternalItem, **extra) -> dict[str, Any]:
    return {
        "system": item.system.value,
        "external_id": item.external_id,
        "url": item.url,
        "kind": item.kind,
        "revision": item.revision,
        "status": item.status,
        "issue_type": item.fields.get("issue_type"),
        "remote_hash": integ.remote_hash(item),
        **extra,
    }


def _record(session: Session, project: Project, actor: User, action: str, summary: str, simulated: bool, **data):
    audit.record(
        session,
        workspace_id=project.workspace_id,
        actor=actor,
        action=action,
        entity_type="project",
        entity_id=project.id,
        summary=summary + (" (symulacja)" if simulated else ""),
        data={"project_id": str(project.id), "simulated": simulated, **data},
    )


def _skip_revision(session: Session, project: Project, external_id: str, revision: int, link_id=None) -> str | None:
    """Czy propozycja dla tego elementu już jest: czeka na decyzję albo ta sama wersja została odrzucona."""
    q = select(Proposal).where(
        Proposal.project_id == project.id,
        Proposal.origin == ProposalOrigin.integration,
        Proposal.external_ref["external_id"].astext == external_id,
        Proposal.status.in_((ProposalStatus.pending, ProposalStatus.rejected)),
    )
    if link_id is not None:
        q = q.where(Proposal.external_link_id == link_id)
    for p in session.scalars(q):
        if p.status == ProposalStatus.pending:
            return "pending"
        if (p.external_ref or {}).get("revision") == revision:
            return "rejected"
    return None


def _withdraw_orphans(
    session: Session, project: Project, actor: User, existing: set[str], *, system: IntegrationSystem
) -> int:
    """Propozycje nowych storek z zgłoszeń, których już nie ma w systemie, są wycofywane (uwaga z testu HIPO)."""
    pending = list(
        session.scalars(
            select(Proposal).where(
                Proposal.project_id == project.id,
                Proposal.origin == ProposalOrigin.integration,
                Proposal.kind == ProposalKind.new_artifact,
                Proposal.external_link_id.is_(None),
                Proposal.status == ProposalStatus.pending,
                Proposal.external_ref["system"].astext == system.value,
            )
        )
    )
    gone = [p for p in pending if (p.external_ref or {}).get("external_id") not in existing]
    for p in gone:
        _supersede(
            session,
            p,
            actor,
            f"zgłoszenie {(p.external_ref or {}).get('external_id')} nie istnieje już w {integ.loc(system)}",
        )
    return len(gone)


def _withdraw_deleted_issues(session: Session, project: Project, actor: User, unavailable: list[str]) -> int:
    """„Sprawdź zmiany”: czekające propozycje ze zgłoszeń usuniętych w Jirze znikają ze skrzynki."""
    ids = [
        (p.external_ref or {}).get("external_id")
        for p in session.scalars(
            select(Proposal).where(
                Proposal.project_id == project.id,
                Proposal.origin == ProposalOrigin.integration,
                Proposal.kind == ProposalKind.new_artifact,
                Proposal.external_link_id.is_(None),
                Proposal.status == ProposalStatus.pending,
                Proposal.external_ref["system"].astext == IntegrationSystem.jira.value,
            )
        )
    ]
    ids = [i for i in ids if i]
    if not ids:
        return 0
    try:
        found = get_adapter(session, IntegrationSystem.jira, project).get_items(integ.jira_key(project), ids)
    except IntegrationError as e:
        if e.message not in unavailable:
            unavailable.append(e.message)
        return 0
    return _withdraw_orphans(session, project, actor, set(found), system=IntegrationSystem.jira)


def fetch_jira(
    session: Session, project: Project, *, actor: User, issue_types: list[str] | None = None
) -> dict[str, Any]:
    """„Pobierz z Jiry”: zgłoszenia projektu → propozycje storek (I-1, I-2). Powiązane i czekające pomijamy."""
    adapter = integ.remote(get_adapter, session, IntegrationSystem.jira, project)
    settings = settings_of(session, project)
    types = [t for t in (issue_types or settings["jira_issue_types"]) if t in ISSUE_TYPES] or DEFAULT_ISSUE_TYPES
    items = integ.remote(adapter.list_items, integ.jira_key(project))
    truncated = bool(getattr(adapter, "truncated", False))
    linked = set(
        session.scalars(
            select(ExternalLink.external_id).where(
                ExternalLink.workspace_id == project.workspace_id, ExternalLink.system == IntegrationSystem.jira
            )
        )
    )
    withdrawn = (
        0
        if truncated
        else _withdraw_orphans(session, project, actor, {i.external_id for i in items}, system=IntegrationSystem.jira)
    )
    steps = _project_steps(session, project)
    stories = list(
        session.scalars(select(Artifact).where(Artifact.project_id == project.id, Artifact.type == ArtifactType.story))
    )
    words = {a.id: _analyze(a.title)[0] for a in stories}
    counts = {"created": 0, "linked": 0, "pending": 0, "rejected": 0, "other_type": 0, "without_step": 0}
    counts["withdrawn"] = withdrawn
    created: list[Proposal] = []
    for item in items:
        if item.fields.get("issue_type") not in types:
            counts["other_type"] += 1
            continue
        if item.external_id in linked:
            counts["linked"] += 1
            continue
        skip = _skip_revision(session, project, item.external_id, item.revision)
        if skip:
            counts[skip] += 1
            continue
        step, matched = match_step(item, settings["step_mapping"], steps)
        if step is None:
            counts["without_step"] += 1
        payload: dict[str, Any] = {
            "title": item.title,
            "body": item.description or "",
            "acceptance_criteria": list(item.acceptance_criteria),
            "rationale": f"Zgłoszenie typu {item.fields.get('issue_type')} w Jirze (status: {item.status}). "
            "Przyjęcie utworzy storkę powiązaną ze zgłoszeniem.",
            "labels": list(item.fields.get("labels") or []),
            "step_match": {"match": matched, "step": f"{step.code} {step.name}"} if step else None,
        }
        title_words = _analyze(item.title)[0]
        for a in stories:
            if title_words and _similar(title_words, words[a.id]):
                payload["similar_to"] = {"id": str(a.id), "key": a.key, "title": a.title}
                break
        proposal = Proposal(
            origin=ProposalOrigin.integration,
            workspace_id=project.workspace_id,
            project_id=project.id,
            ref=item.external_id[:20],
            kind=ProposalKind.new_artifact,
            artifact_type=ArtifactType.story,
            step_id=step.id if step else None,
            payload=payload,
            citations=[],
            external_ref=_ref(item, sprint=item.fields.get("sprint"), assignee=item.fields.get("assignee")),
        )
        session.add(proposal)
        created.append(proposal)
        counts["created"] += 1
    session.flush()
    skipped = counts["linked"] + counts["pending"] + counts["rejected"]
    _record(
        session, project, actor, "integration.proposals_created",
        f"Pobrano z Jiry {count_pl(counts['created'], *PROPOSALS_ACC)} storek"
        + (f" ({counts['without_step']} bez dopasowanego kroku)" if counts["without_step"] else "")
        + (f"; pominięto {skipped} (powiązane z AWB albo już w skrzynce)" if skipped else "")
        + (f"; wycofano {count_pl(withdrawn, *PROPOSALS_ACC)} usuniętych w Jirze" if withdrawn else "")
        + (" — w Jirze jest więcej zgłoszeń, pobrano najnowsze" if truncated else ""),
        adapter.simulated, system="jira", issue_types=types, counts=counts, truncated=truncated,
        external_ids=[p.ref for p in created],
    )  # fmt: skip
    return {**counts, "issue_types": types, "truncated": truncated}


def _update_payload(st: integ.LinkState, session: Session) -> dict[str, Any]:
    item = st.item
    conflict = st.status == SyncStatus.conflict
    sys_gen = integ.gen(item.system)
    payload: dict[str, Any] = {
        "title": item.title,
        "conflict": conflict,
        "diff": st.diff,
        "rationale": (
            f"Zmiany po obu stronach — w AWB i w {integ.loc(item.system)} ({item.external_id}, wersja "
            f"{item.revision}). Wybierz wersję albo scal ręcznie."
            if conflict
            else f"Zmiany w {integ.loc(item.system)} ({item.external_id}, wersja {item.revision}) od ostatniej "
            f"synchronizacji. Przyjęcie utworzy nową wersję w AWB z treścią z {sys_gen}."
        ),
    }
    if item.kind == "issue":
        payload["body"] = item.description or ""
        payload["acceptance_criteria"] = list(item.acceptance_criteria)
    else:
        payload["body"] = integ.html_to_structured_text(item.body_html)
        payload["body_html"] = item.body_html or ""
        payload["acceptance_criteria"] = []
    return payload


def check_changes(session: Session, project: Project, *, actor: User) -> dict[str, Any]:
    """„Sprawdź zmiany w Jirze / Confluence” (I-3, I-4): jedna propozycja na powiązanie i wersję w systemie."""
    links = list(
        session.scalars(
            select(ExternalLink)
            .where(ExternalLink.project_id == project.id, ExternalLink.subject_type == integ.SUBJECT_ARTIFACT)
            .order_by(ExternalLink.system, ExternalLink.created_at)
        )
    )
    counts = {
        "created": 0, "conflicts": 0, "missing": 0, "pending": 0, "rejected": 0, "synced": 0, "local_changes": 0,
        "withdrawn": 0,
    }  # fmt: skip
    unavailable: list[str] = []
    counts["withdrawn"] = _withdraw_deleted_issues(session, project, actor, unavailable)
    created: list[str] = []
    simulated = is_simulated(project)
    for st in integ.states(session, links):
        link = st.link
        if st.status == SyncStatus.unavailable:
            if st.message not in unavailable:
                unavailable.append(st.message)
            continue
        open_ = list(
            session.scalars(
                select(Proposal).where(Proposal.external_link_id == link.id, Proposal.status == ProposalStatus.pending)
            )
        )
        if st.status == SyncStatus.missing:
            # Element usunięty w systemie: propozycja z decyzją analityka, bez cichego kasowania (uwaga 140).
            outcome = _missing_proposal(session, project, link, open_)
            counts[outcome] = counts.get(outcome, 0) + 1
            if outcome == "created":
                created.append(f"{session.get(Artifact, link.artifact_id).key} ✕ {link.external_id} (usunięte)")
                counts["missing"] = counts.get("missing", 0) + 1
            continue
        open_ = [p for p in open_ if not p.payload.get("missing")]
        if st.status not in (SyncStatus.remote_changes, SyncStatus.conflict):
            # Zmiany już uwzględnione inną drogą (wysłane, nadpisane) — propozycja straciła sens.
            for p in open_:
                _supersede(session, p, actor, "w systemie i w AWB jest już ta sama treść")
            key = "synced" if st.status == SyncStatus.synced else "local_changes"
            counts[key] = counts.get(key, 0) + 1
            continue
        item = st.item
        conflict = st.status == SyncStatus.conflict
        same = [
            p
            for p in open_
            if (p.external_ref or {}).get("revision") == item.revision and bool(p.payload.get("conflict")) == conflict
        ]
        if same:
            counts["pending"] += 1
            continue
        for p in open_:
            _supersede(session, p, actor, f"w systemie jest nowsza wersja ({item.revision})")
        if _skip_revision(session, project, item.external_id, item.revision, link.id) == "rejected":
            counts["rejected"] += 1
            continue
        artifact = session.get(Artifact, link.artifact_id)
        session.add(
            Proposal(
                origin=ProposalOrigin.integration,
                workspace_id=project.workspace_id,
                project_id=project.id,
                ref=item.external_id[:20],
                kind=ProposalKind.update_artifact,
                artifact_type=artifact.type,
                target_artifact_id=artifact.id,
                target_version=artifact.current_version,
                step_id=artifact.step_id,
                payload=_update_payload(st, session),
                citations=[],
                external_link_id=link.id,
                external_ref=_ref(item, conflict=conflict),
            )
        )
        created.append(f"{artifact.key} ← {item.external_id}" + (" (konflikt)" if conflict else ""))
        counts["created"] += 1
        counts["conflicts"] += int(conflict)
    session.flush()
    if counts["withdrawn"] and not counts["created"]:
        _record(
            session, project, actor, "integration.proposals_created",
            f"Wycofano {count_pl(counts['withdrawn'], *PROPOSALS_ACC)} ze zgłoszeń usuniętych w Jirze",
            simulated, counts=counts,
        )  # fmt: skip
    if links and (counts["created"] or not unavailable):
        _record(
            session, project, actor, "integration.proposals_created",
            f"Sprawdzono zmiany w systemach: {count_pl(counts['created'], *PROPOSALS_NOM)} aktualizacji"
            + (f", wycofano {counts['withdrawn']} usuniętych w Jirze" if counts["withdrawn"] else "")
            + (f", w tym {counts['conflicts']} konfliktów" if counts["conflicts"] else "")
            + (f", {counts['missing']} usuniętych w systemie" if counts["missing"] else "")
            + (f" ({', '.join(created)})" if created else ""),
            simulated, counts=counts,
        )  # fmt: skip
    return {**counts, "checked": len(links), "unavailable": unavailable}


MISSING_DECISIONS = ("cancel", "unlink", "recreate")


def _missing_proposal(session: Session, project: Project, link: ExternalLink, open_: list[Proposal]) -> str:
    """Propozycja „usunięte w systemie”: jedna na powiązanie; po odrzuceniu nie wraca (analityk zdecydował)."""
    if any(p.payload.get("missing") for p in open_):
        return "pending"
    rejected = session.scalar(
        select(Proposal.id).where(
            Proposal.external_link_id == link.id,
            Proposal.status == ProposalStatus.rejected,
            Proposal.payload["missing"].as_boolean().is_(True),
        )
    )
    if rejected:
        return "rejected"
    artifact = session.get(Artifact, link.artifact_id)
    where = integ.loc(link.system)
    session.add(
        Proposal(
            origin=ProposalOrigin.integration,
            workspace_id=project.workspace_id,
            project_id=project.id,
            ref=link.external_id[:20],
            kind=ProposalKind.update_artifact,
            artifact_type=artifact.type,
            target_artifact_id=artifact.id,
            target_version=artifact.current_version,
            step_id=artifact.step_id,
            payload={
                "missing": True,
                "title": artifact.title,
                "conflict": False,
                "diff": [],
                "rationale": (
                    f"{link.external_id} nie istnieje już w {where} (usunięte albo przeniesione). Treść {artifact.key} "
                    "w AWB zostaje. Zdecyduj: anuluj storkę i odłącz, tylko odłącz albo utwórz zgłoszenie ponownie."
                ),
            },
            citations=[],
            external_link_id=link.id,
            external_ref={
                "system": link.system.value,
                "external_id": link.external_id,
                "url": link.external_url,
                "kind": link.external_kind,
                "missing": True,
            },  # fmt: skip
        )
    )
    return "created"


def resolve_missing(session: Session, proposal: Proposal, decision: str, *, actor: User, access) -> Proposal:
    """Decyzja dla elementu usuniętego w systemie: historia i treść w AWB zostają, nic nie jest kasowane."""
    from app.services import proposals as psvc
    from app.services import workflow

    psvc._require_pending(proposal)
    if not proposal.payload.get("missing"):
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT, "Ta decyzja dotyczy elementów usuniętych w systemie."
        )
    if decision not in MISSING_DECISIONS:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "Nieznana decyzja.")
    link = session.get(ExternalLink, proposal.external_link_id) if proposal.external_link_id else None
    artifact = session.get(Artifact, proposal.target_artifact_id) if proposal.target_artifact_id else None
    if link is None or artifact is None:
        raise HTTPException(status.HTTP_409_CONFLICT, "Powiązanie z systemem już nie istnieje — odrzuć propozycję.")
    st = integ.state_of(session, link)
    if st.status == SyncStatus.unavailable:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, st.message)
    if st.status != SyncStatus.missing:
        psvc._decided(proposal, actor, ProposalStatus.superseded, f"{link.external_id} znów jest w systemie")
        return proposal
    system, external_id = link.system, link.external_id
    if decision == "recreate" and (
        artifact.type != ArtifactType.story or artifact.status not in integ.PUSHABLE_STATUSES
    ):
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            f"Ponownie do {integ.gen(system)} wysyłamy tylko zatwierdzone storki (ADR-13) — {artifact.key} "
            f"ma status „{STATUS_LABEL_PL[artifact.status.value]}”. Wybierz „Tylko odłącz”.",
        )
    proposal.external_link_id = None
    integ.unlink(session, link, actor=actor)
    summary = {"unlink": "odłączono powiązanie", "cancel": "anulowano storkę i odłączono powiązanie",
               "recreate": f"odłączono i wysłano storkę ponownie do {integ.gen(system)}"}[decision]  # fmt: skip
    if decision == "cancel" and artifact.status != ArtifactStatus.cancelled:
        note = f"zgłoszenie {external_id} usunięte w {integ.loc(system)}"
        if ArtifactStatus.cancelled not in workflow._transitions(artifact):
            # „zatwierdzona” i „przekazana” nie przechodzą wprost do „anulowanej” — przez „w analizie”.
            workflow.change_status(session, artifact, access, actor, ArtifactStatus.in_analysis, note)
        workflow.change_status(session, artifact, access, actor, ArtifactStatus.cancelled, note)
    if decision == "recreate":
        session.flush()
        outbox.enqueue_story(session, artifact, actor=actor, reason=f"{external_id} usunięte w systemie")
    proposal.result_artifact_id = artifact.id
    psvc._decided(proposal, actor, ProposalStatus.accepted, summary)
    psvc._record(
        session, proposal, actor, "proposal.accepted",
        f"{artifact.key} ↔ {external_id} (usunięte w {integ.loc(system)}): {summary}",
        decision=decision, result_artifact_id=str(artifact.id),
    )  # fmt: skip
    return proposal


def _supersede(session: Session, proposal: Proposal, actor: User, why: str) -> None:
    from app.services.proposals import _decided

    _decided(proposal, actor, ProposalStatus.superseded, why)


# ---------------------------------------------------------------- decyzje


def source_label(proposal: Proposal) -> str:
    ref = proposal.external_ref or {}
    system = ref.get("system")
    name = {"jira": "Jira", "confluence": "Confluence"}.get(system, system or "system")
    return f"{name} {ref.get('external_id', '')}".strip()


def _gen(proposal: Proposal) -> str:
    return integ.gen(IntegrationSystem((proposal.external_ref or {}).get("system", "jira")))


def accept(
    session: Session,
    proposal: Proposal,
    *,
    actor: User,
    payload: dict[str, Any] | None = None,
    step_id: uuid.UUID | None = None,
    key: str | None = None,
) -> Proposal:
    from app.services import proposals as psvc

    psvc._require_pending(proposal)
    if proposal.payload.get("missing"):
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT,
            "Element usunięto w systemie — wybierz: anuluj storkę, tylko odłącz albo utwórz ponownie.",
        )
    edited = bool(payload)
    content = psvc._content(proposal.payload, payload)
    step_id = psvc._check_step(session, proposal, step_id)
    ref = proposal.external_ref or {}
    external_id = ref.get("external_id")
    system = IntegrationSystem(ref.get("system", "jira"))
    simulated = is_simulated(session.get(Project, proposal.project_id), system)
    criteria = [str(c) for c in content.get("acceptance_criteria") or [] if str(c).strip()]
    note = f"Z {integ.gen(system)} ({external_id}) — przyjęto ze skrzynki propozycji"

    if proposal.kind == ProposalKind.new_artifact:
        integ._ensure_not_linked(session, proposal.workspace_id, system, external_id)
        if step_id is None:
            raise HTTPException(
                status.HTTP_422_UNPROCESSABLE_CONTENT,
                "Wybierz krok procesu dla storki — etykiety zgłoszenia nie pasują do słownika kroków.",
            )
        wanted = (key or "").strip() or external_id
        if session.scalar(
            select(Artifact.id).where(Artifact.workspace_id == proposal.workspace_id, Artifact.key == wanted)
        ):
            wanted = artifacts_svc.next_key(
                session, proposal.workspace_id, ArtifactType.story, owner=actor, project_id=proposal.project_id
            )
        artifact = artifacts_svc.create_artifact(
            session, actor=actor, workspace_id=proposal.workspace_id, project_id=proposal.project_id,
            type=ArtifactType.story, key=wanted, title=str(content.get("title") or "").strip()[:500] or external_id,
            body=integ.text_to_html(content.get("body")),
            attributes={"acceptance_criteria": criteria} if criteria else {}, step_id=step_id, owner_id=actor.id,
            source_system=system.value, external_id=external_id, origin=Origin.import_, change_note=note,
            proposal_id=proposal.id,
        )  # fmt: skip
        link = ExternalLink(
            workspace_id=proposal.workspace_id,
            project_id=proposal.project_id,
            system=system,
            external_id=external_id,
            external_url=ref.get("url"),
            external_kind=ref.get("kind") or "issue",
            subject_type=integ.SUBJECT_ARTIFACT,
            artifact_id=artifact.id,
            direction=LinkDirection.inbound,
            # Bez poprawek AWB = system; po poprawce odcisk z systemu — powiązanie pokaże „zmiany w AWB”.
            synced_hash=ref.get("remote_hash")
            if edited
            else integ.outbound_hash(integ.artifact_outbound(session, artifact, "issue")),
            synced_remote_revision=ref.get("revision"),
            created_by=actor.id,
        )
        session.add(link)
        session.flush()
        proposal.result_artifact_id = artifact.id
        result_label = f"{artifact.key} {artifact.title}"
        integ._record(
            session, link, actor, "integration.imported",
            f"Zaimportowano {external_id} z {integ.gen(system)} jako {artifact.key} (skrzynka propozycji)", simulated,
            proposal_id=str(proposal.id),
        )  # fmt: skip
    else:
        link = session.get(ExternalLink, proposal.external_link_id) if proposal.external_link_id else None
        target = session.get(Artifact, proposal.target_artifact_id) if proposal.target_artifact_id else None
        if link is None or target is None:
            raise HTTPException(
                status.HTTP_409_CONFLICT,
                "Powiązanie z systemem albo artefakt już nie istnieje — odrzuć propozycję.",
            )
        if target.current_version != proposal.target_version:
            psvc._decided(proposal, actor, ProposalStatus.superseded, "cel zmienił się po powstaniu propozycji")
            psvc._record(
                session, proposal, actor, "proposal.superseded",
                f"Propozycja aktualizacji {target.key} z {_gen(proposal)} jest nieaktualna — {target.key} zmienił się "
                "po jej powstaniu. Sprawdź zmiany ponownie.",
            )  # fmt: skip
            return proposal
        cur = artifacts_svc.current_version(session, target)
        changes: dict[str, Any] = {"change_note": note[:500]}
        if content.get("title"):
            changes["title"] = str(content["title"]).strip()[:500]
        if link.external_kind == "issue":
            body = content.get("body") or ""
            if edited or integ._norm(integ.html_to_text(cur.body)) != integ._norm(body):
                changes["body"] = integ.text_to_html(body)
            changes["attributes"] = {**(cur.attributes or {}), "acceptance_criteria": criteria}
        elif payload and payload.get("body") is not None:
            changes["body"] = integ.text_to_html(payload["body"])
        else:
            changes["body"] = proposal.payload.get("body_html") or ""
        artifacts_svc.update_artifact(
            session, target, changes, actor=actor, origin=Origin.import_, proposal_id=proposal.id
        )
        link.synced_hash = ref.get("remote_hash") or link.synced_hash
        link.synced_remote_revision = ref.get("revision")
        link.last_synced_at = utcnow()
        proposal.result_artifact_id = target.id
        result_label = f"{target.key} (wersja {target.current_version})"
        integ._record(
            session, link, actor, "integration.pulled",
            f"Przyjęto zmiany z {integ.gen(system)} ({external_id}) do {target.key}"
            + (" z poprawką" if edited else ""),
            simulated, diff=proposal.payload.get("diff") or [], proposal_id=str(proposal.id),
        )  # fmt: skip
        if proposal.payload.get("conflict"):
            integ._record(
                session, link, actor, "integration.conflict_resolved",
                f"Rozstrzygnięto konflikt {target.key} ↔ {external_id}: "
                + ("scalono ręcznie — wynik w AWB i w kolejce wysyłki" if edited
                   else f"przyjęto wersję z {integ.gen(system)}"),
                simulated, decision="merged" if edited else "remote", proposal_id=str(proposal.id),
            )  # fmt: skip
        if edited:
            # Wynik ręcznego scalenia trafia także do systemu (I-4) — przez kolejkę wysyłki.
            session.flush()
            outbox.enqueue_link(session, link, actor=actor, reason="po przyjęciu zmian z poprawką")

    psvc._decided(proposal, actor, ProposalStatus.edited if edited else ProposalStatus.accepted)
    psvc._record(
        session, proposal, actor, "proposal.edited" if edited else "proposal.accepted",
        f"{'Zaakceptowano z poprawką' if edited else 'Zaakceptowano'} propozycję z {_gen(proposal)} "
        f"({'nowy element' if proposal.kind == ProposalKind.new_artifact else 'aktualizacja'}, {external_id}): "
        f"{result_label}",
        result_artifact_id=str(proposal.result_artifact_id),
    )  # fmt: skip
    return proposal


def keep_awb(session: Session, proposal: Proposal, *, actor: User) -> Proposal:
    """„Zostaw wersję AWB i wyślij” (I-4): zmiany z systemu odrzucone, wersja AWB w kolejce wysyłki z nadpisaniem."""
    from app.services import proposals as psvc

    psvc._require_pending(proposal)
    if (
        proposal.origin != ProposalOrigin.integration
        or proposal.kind != ProposalKind.update_artifact
        or proposal.payload.get("missing")
    ):
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT, "Tę decyzję podejmuje się dla zmian z systemu zewnętrznego."
        )
    link = session.get(ExternalLink, proposal.external_link_id) if proposal.external_link_id else None
    if link is None:
        raise HTTPException(status.HTTP_409_CONFLICT, "Powiązanie z systemem już nie istnieje — odrzuć propozycję.")
    ref = proposal.external_ref or {}
    system = IntegrationSystem(ref.get("system", "jira"))
    psvc._decided(proposal, actor, ProposalStatus.rejected, f"zostawiono wersję AWB i wysłano do {integ.gen(system)}")
    job = outbox.enqueue_link(session, link, actor=actor, force=True, reason="zostawiono wersję AWB")
    psvc._record(
        session, proposal, actor, "proposal.rejected",
        f"Odrzucono zmiany z {integ.gen(system)} ({ref.get('external_id')}) — zostawiono wersję AWB, "
        "wysyłka w kolejce", reason="keep_awb", outbox_id=str(job.id),
    )  # fmt: skip
    integ._record(
        session, link, actor, "integration.conflict_resolved",
        f"Rozstrzygnięto {'konflikt' if proposal.payload.get('conflict') else 'zmiany'} "
        f"{integ._subject(link, session)} ↔ {ref.get('external_id')}: zostawiono wersję AWB, wysyłka do "
        f"{integ.gen(system)} w kolejce",
        is_simulated(session.get(Project, link.project_id), system), decision="awb", proposal_id=str(proposal.id),
    )  # fmt: skip
    return proposal
