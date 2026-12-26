"""Skrzynka propozycji AI i pochodzenie artefaktów (ADR-19). Nic nie trafia do modelu bez decyzji analityka."""

import uuid

from fastapi import APIRouter, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.deps import SessionDep, UserDep, load_artifact, load_project, require_role
from app.api.routes.sources import operation_out
from app.models import (
    AiOperation,
    Artifact,
    ArtifactType,
    ArtifactVersion,
    Proposal,
    ProposalKind,
    ProposalOrigin,
    ProposalStatus,
    Role,
    Source,
    SourceFragment,
    User,
)
from app.schemas import (
    CitationOut,
    MissingDecisionIn,
    ProposalAcceptIn,
    ProposalDecisionFailure,
    ProposalDecisionsIn,
    ProposalDecisionsOut,
    ProposalOut,
    ProposalRejectIn,
    ProposalTarget,
    ProposalTwin,
    ProvenanceVersionOut,
)
from app.services import proposals as svc
from app.services.graph import _analyze, _similar
from app.services.integration_proposals import keep_awb, resolve_missing, source_label

router = APIRouter(tags=["Propozycje"])


def _citations(session: Session, proposals: list[Proposal]) -> dict[uuid.UUID, list[CitationOut]]:
    ids = {
        uuid.UUID(c["fragment_id"])
        for p in proposals
        for c in p.citations
        if c.get("fragment_id") not in (None, "None")
    }
    frags = {f.id: f for f in session.scalars(select(SourceFragment).where(SourceFragment.id.in_(ids)))} if ids else {}
    out: dict[uuid.UUID, list[CitationOut]] = {}
    for p in proposals:
        items = []
        for c in p.citations:
            fid = uuid.UUID(c["fragment_id"]) if c.get("fragment_id") not in (None, "None") else None
            f = frags.get(fid)
            items.append(
                CitationOut(
                    fragment_id=fid,
                    seq=c["seq"],
                    quote=c["quote"],
                    speaker=f.speaker if f else None,
                    start_ms=f.start_ms if f else None,
                )
            )
        out[p.id] = items
    return out


def proposals_out(session: Session, proposals: list[Proposal]) -> list[ProposalOut]:
    citations = _citations(session, proposals)
    titles = dict(
        session.execute(select(Source.id, Source.title).where(Source.id.in_({p.source_id for p in proposals}))).all()
    )
    names = dict(
        session.execute(
            select(User.id, User.display_name).where(User.id.in_({p.decided_by for p in proposals if p.decided_by}))
        ).all()
    )
    keys = dict(
        session.execute(
            select(Artifact.id, Artifact.key).where(
                Artifact.id.in_({p.result_artifact_id for p in proposals if p.result_artifact_id})
            )
        ).all()
    )
    twins = _twins(session, proposals, titles)
    result = []
    for p in proposals:
        target = svc.target_snapshot(session, p)
        result.append(
            ProposalOut.model_validate(p).model_copy(
                update={
                    "citations": citations[p.id],
                    "source_title": (titles.get(p.source_id) or p.payload.get("origin_label"))
                    if p.origin == ProposalOrigin.ai
                    else source_label(p),
                    "decided_by_name": names.get(p.decided_by),
                    "result_artifact_key": keys.get(p.result_artifact_id),
                    "target": ProposalTarget(**target) if target else None,
                    "twins": twins.get(p.id, []),
                }
            )
        )
    return result


def _twins(
    session: Session, proposals: list[Proposal], titles: dict[uuid.UUID, str]
) -> dict[uuid.UUID, list[ProposalTwin]]:
    """Podobne propozycje nowych elementów w tym samym projekcie: czekające albo już przyjęte z innego źródła.

    Ta sama storka przychodzi czasem z transkryptu i z Jiry — bez ostrzeżenia trafiała do projektu dwa razy."""
    pending = [p for p in proposals if p.status == ProposalStatus.pending and p.kind == ProposalKind.new_artifact]
    if not pending:
        return {}
    others = session.scalars(
        select(Proposal).where(
            Proposal.project_id.in_({p.project_id for p in pending}),
            Proposal.kind == ProposalKind.new_artifact,
            Proposal.status.in_([ProposalStatus.pending, ProposalStatus.accepted, ProposalStatus.edited]),
        )
    ).all()
    missing = {o.source_id for o in others if o.source_id and o.source_id not in titles}
    if missing:
        titles = titles | dict(session.execute(select(Source.id, Source.title).where(Source.id.in_(missing))).all())
    keys = dict(
        session.execute(
            select(Artifact.id, Artifact.key).where(
                Artifact.id.in_({o.result_artifact_id for o in others if o.result_artifact_id})
            )
        ).all()
    )
    words = {o.id: _analyze(str(o.payload.get("title") or ""))[0] for o in others}
    out: dict[uuid.UUID, list[ProposalTwin]] = {}
    for p in pending:
        mine = words.get(p.id) or _analyze(str(p.payload.get("title") or ""))[0]
        for o in others:
            if o.id == p.id or o.project_id != p.project_id or o.artifact_type != p.artifact_type:
                continue
            # z tej samej operacji AI duplikaty usuwa już walidacja — tu chodzi o różne źródła
            if o.operation_id is not None and o.operation_id == p.operation_id:
                continue
            if not mine or not words[o.id] or not _similar(mine, words[o.id]):
                continue
            label = f"AI: {titles.get(o.source_id, 'źródło')}" if o.origin == ProposalOrigin.ai else source_label(o)
            out.setdefault(p.id, []).append(
                ProposalTwin(
                    id=o.id,
                    ref=o.ref,
                    title=str(o.payload.get("title") or o.ref),
                    origin_label=label,
                    status=o.status,
                    artifact_key=keys.get(o.result_artifact_id),
                )
            )
    return out


def load_proposal(session: Session, user: User, proposal_id: uuid.UUID, minimum: Role) -> Proposal:
    proposal = session.get(Proposal, proposal_id)
    if proposal is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Nie znaleziono zasobu.")
    require_role(session, user, proposal.workspace_id, minimum, proposal.project_id)
    return proposal


@router.get("/projects/{project_id}/proposals", response_model=list[ProposalOut], summary="Skrzynka propozycji")
def list_proposals(
    project_id: uuid.UUID,
    session: SessionDep,
    user: UserDep,
    status_: ProposalStatus | None = Query(default=ProposalStatus.pending, alias="status"),
    all_statuses: bool = False,
    source_id: uuid.UUID | None = None,
    operation_id: uuid.UUID | None = None,
    type: ArtifactType | None = None,
    kind: ProposalKind | None = None,
    origin: ProposalOrigin | None = None,
    system: str | None = None,
):
    # Cytaty są dosłowne (po odmaskowaniu), więc propozycje widzi ta sama rola co treść źródła (Z8-6).
    project = load_project(session, user, project_id, Role.contributor)
    # Propozycje asystenta w edytorze (ADR-25) rozpatruje się w edytorze storki, nie w skrzynce.
    q = select(Proposal).where(Proposal.project_id == project.id, Proposal.kind != ProposalKind.draft_change)
    if status_ is not None and not all_statuses:
        q = q.where(Proposal.status == status_)
    if source_id:
        q = q.where(Proposal.source_id == source_id)
    if operation_id:
        q = q.where(Proposal.operation_id == operation_id)
    if type:
        q = q.where(Proposal.artifact_type == type)
    if kind:  # np. tylko pytania do biznesu (usprawnienie z przeklikania 0.19.1)
        q = q.where(Proposal.kind == kind)
    # Filtr „pochodzenie” (I-9): AI / Jira / Confluence.
    if origin:
        q = q.where(Proposal.origin == origin)
    if system:
        q = q.where(Proposal.external_ref["system"].astext == system)
    q = q.order_by(Proposal.created_at, Proposal.ref)
    return proposals_out(session, list(session.scalars(q)))


@router.get("/projects/{project_id}/proposals/count", response_model=int, summary="Liczba propozycji do decyzji")
def count_pending(project_id: uuid.UUID, session: SessionDep, user: UserDep):
    project = load_project(session, user, project_id, Role.viewer)
    return session.scalar(
        select(func.count())
        .select_from(Proposal)
        .where(
            Proposal.project_id == project.id,
            Proposal.status == ProposalStatus.pending,
            Proposal.kind != ProposalKind.draft_change,
        )
    )


@router.post("/proposals/{proposal_id}/accept", response_model=ProposalOut, summary="Akceptuj (lub popraw i akceptuj)")
def accept_proposal(proposal_id: uuid.UUID, session: SessionDep, user: UserDep, body: ProposalAcceptIn | None = None):
    proposal = load_proposal(session, user, proposal_id, Role.analyst)
    body = body or ProposalAcceptIn()
    payload = body.payload.model_dump(exclude_none=True) if body.payload else None
    svc.accept(
        session,
        proposal,
        actor=user,
        payload=payload or None,
        step_id=body.step_id,
        story_id=body.story_id,
        key=body.key,
    )
    return proposals_out(session, [proposal])[0]


@router.post("/proposals/{proposal_id}/reject", response_model=ProposalOut, summary="Odrzuć propozycję z powodem")
def reject_proposal(proposal_id: uuid.UUID, session: SessionDep, user: UserDep, body: ProposalRejectIn | None = None):
    proposal = load_proposal(session, user, proposal_id, Role.analyst)
    svc.reject(session, proposal, actor=user, reason=body.reason if body else None)
    return proposals_out(session, [proposal])[0]


@router.post(
    "/proposals/{proposal_id}/keep-awb",
    response_model=ProposalOut,
    summary="Zmiany z systemu: zostaw wersję AWB i wyślij ją do systemu (konflikt, ADR-30)",
)
def keep_awb_version(proposal_id: uuid.UUID, session: SessionDep, user: UserDep):
    proposal = load_proposal(session, user, proposal_id, Role.analyst)
    keep_awb(session, proposal, actor=user)
    return proposals_out(session, [proposal])[0]


@router.post(
    "/proposals/{proposal_id}/missing-decision",
    response_model=ProposalOut,
    summary="Element usunięty w systemie: anuluj storkę i odłącz, tylko odłącz albo utwórz ponownie",
)
def missing_decision(proposal_id: uuid.UUID, body: MissingDecisionIn, session: SessionDep, user: UserDep):
    proposal = load_proposal(session, user, proposal_id, Role.analyst)
    access = require_role(session, user, proposal.workspace_id, Role.analyst, proposal.project_id)
    resolve_missing(session, proposal, body.decision, actor=user, access=access)
    return proposals_out(session, [proposal])[0]


@router.post(
    "/projects/{project_id}/proposals/decisions",
    response_model=ProposalDecisionsOut,
    summary="Decyzje zbiorcze: każda karta osobno, błędne nie blokują pozostałych",
)
def decide_many(project_id: uuid.UUID, body: ProposalDecisionsIn, session: SessionDep, user: UserDep):
    project = load_project(session, user, project_id, Role.analyst)
    done: list[Proposal] = []
    failed: list[ProposalDecisionFailure] = []
    for item in body.items:
        proposal = session.get(Proposal, item.id)
        if proposal is None or proposal.project_id != project.id:
            failed.append(ProposalDecisionFailure(id=item.id, message="Nie znaleziono propozycji w tym projekcie."))
            continue
        # Punkt zapisu na kartę: błąd jednej cofa tylko ją, reszta zapisuje się w tej samej transakcji.
        savepoint = session.begin_nested()
        try:
            if item.action == "accept":
                svc.accept(session, proposal, actor=user, step_id=item.step_id, story_id=item.story_id)
            else:
                svc.reject(session, proposal, actor=user, reason=item.reason)
            savepoint.commit()
            done.append(proposal)
        except HTTPException as exc:
            savepoint.rollback()
            failed.append(ProposalDecisionFailure(id=item.id, message=str(exc.detail)))
    return ProposalDecisionsOut(done=proposals_out(session, done), failed=failed)


@router.get(
    "/artifacts/{artifact_id}/provenance",
    response_model=list[ProvenanceVersionOut],
    summary="Pochodzenie wersji z propozycji AI i z integracji",
)
def provenance(artifact_id: uuid.UUID, session: SessionDep, user: UserDep):
    # Pochodzenie zawiera cytaty ze źródła — jak treść źródła, od kontrybutora (Z8-6).
    artifact = load_artifact(session, user, artifact_id, Role.contributor)
    rows = session.execute(
        select(ArtifactVersion.version, Proposal)
        .join(Proposal, Proposal.id == ArtifactVersion.proposal_id)
        .where(ArtifactVersion.artifact_id == artifact.id)
        .order_by(ArtifactVersion.version.desc())
    ).all()
    proposals = [p for _, p in rows]
    citations = _citations(session, proposals)
    out = []
    for version, p in rows:
        source = session.get(Source, p.source_id) if p.source_id else None
        decider = session.get(User, p.decided_by) if p.decided_by else None
        out.append(
            ProvenanceVersionOut(
                version=version,
                proposal_id=p.id,
                proposal_kind=p.kind,
                proposal_status=p.status,
                confidence=p.confidence,
                rationale=p.payload.get("rationale"),
                decided_by_name=decider.display_name if decider else None,
                decided_at=p.decided_at,
                source_id=source.id if source else None,
                source_title=source.title if source else None,
                source_kind=source.kind if source else None,
                citations=citations[p.id],
                origin=p.origin,
                operation=operation_out(session, session.get(AiOperation, p.operation_id)) if p.operation_id else None,
                external_ref=p.external_ref,
            )
        )
    return out
