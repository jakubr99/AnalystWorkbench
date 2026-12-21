"""Źródła wiedzy (transkrypty, dokumenty, notatki) i uruchamianie ekstrakcji AI (ADR-19, ADR-20)."""

import uuid
from typing import Annotated

from fastapi import APIRouter, File, Form, HTTPException, Query, UploadFile, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.ai.provider import AiError
from app.api.deps import SessionDep, UserDep, load_project, require_role
from app.config import get_settings
from app.models import (
    AiOperation,
    AiProviderSlot,
    Proposal,
    ProposalStatus,
    Role,
    Source,
    SourceKind,
    User,
)
from app.schemas import (
    AiOperationOut,
    ConfluenceSourceIn,
    ExampleLoadIn,
    ExampleSourceOut,
    ExtractIn,
    ExtractionEstimateOut,
    FragmentOut,
    MaskedPreviewOut,
    MaskPeopleIn,
    SourceAnalysisOut,
    SourceDetailOut,
    SourceOut,
    SourceTextIn,
)
from app.services import ai_operations
from app.services import sources as svc
from app.services.masking import name_suggestions
from app.services.sources import masked_fragments, masker_for

router = APIRouter(tags=["Źródła"])


def load_source(session: Session, user: User, source_id: uuid.UUID, minimum: Role) -> Source:
    source = session.get(Source, source_id)
    if source is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Nie znaleziono zasobu.")
    require_role(session, user, source.workspace_id, minimum, source.project_id)
    return source


def operation_out(session: Session, op: AiOperation) -> AiOperationOut:
    rows = session.execute(
        select(Proposal.status, func.count()).where(Proposal.operation_id == op.id).group_by(Proposal.status)
    ).all()
    return AiOperationOut.model_validate(op).model_copy(update={"decisions": {s.value: n for s, n in rows}})


def _out(session: Session, sources: list[Source], cls=SourceOut) -> list[SourceOut]:
    ids = [s.id for s in sources]
    pending = dict(
        session.execute(
            select(Proposal.source_id, func.count())
            .where(Proposal.source_id.in_(ids), Proposal.status == ProposalStatus.pending)
            .group_by(Proposal.source_id)
        ).all()
    )
    last: dict[uuid.UUID, AiOperation] = {}
    for op in session.scalars(
        select(AiOperation).where(AiOperation.source_id.in_(ids)).order_by(AiOperation.created_at)
    ):
        last[op.source_id] = op
    authors = dict(
        session.execute(select(User.id, User.display_name).where(User.id.in_({s.created_by for s in sources}))).all()
    )
    return [
        cls.model_validate(s).model_copy(
            update={
                "pending_proposals": pending.get(s.id, 0),
                "last_operation": operation_out(session, last[s.id]) if s.id in last else None,
                "created_by_name": authors.get(s.created_by),
            }
        )
        for s in sources
    ]


@router.get("/projects/{project_id}/sources", response_model=list[SourceOut], summary="Źródła projektu")
def list_sources(project_id: uuid.UUID, session: SessionDep, user: UserDep, archived: bool = False):
    project = load_project(session, user, project_id, Role.viewer)
    q = select(Source).where(Source.project_id == project.id).order_by(Source.created_at.desc())
    if not archived:
        q = q.where(Source.archived.is_(False))
    return _out(session, list(session.scalars(q)))


@router.post(
    "/projects/{project_id}/sources",
    response_model=SourceOut,
    status_code=status.HTTP_201_CREATED,
    summary="Wgraj plik źródła (VTT, SRT, TXT, MD)",
)
def upload_source(
    project_id: uuid.UUID,
    session: SessionDep,
    user: UserDep,
    file: Annotated[UploadFile, File()],
    title: Annotated[str | None, Form(max_length=300)] = None,
    process_id: Annotated[uuid.UUID | None, Form()] = None,
    kind: Annotated[SourceKind | None, Form()] = None,
):
    project = load_project(session, user, project_id, Role.analyst)
    data = file.file.read(svc.MAX_BYTES + 1)
    source = svc.create_source(
        session, project, actor=user, data=data, filename=file.filename, title=title, kind=kind, process_id=process_id
    )
    return _out(session, [source])[0]


@router.post(
    "/projects/{project_id}/sources/text",
    response_model=SourceOut,
    status_code=status.HTTP_201_CREATED,
    summary="Dodaj wklejony tekst jako źródło",
)
def add_text_source(project_id: uuid.UUID, body: SourceTextIn, session: SessionDep, user: UserDep):
    project = load_project(session, user, project_id, Role.analyst)
    source = svc.create_source(
        session,
        project,
        actor=user,
        data=body.text.encode("utf-8"),
        filename=None,
        title=body.title,
        kind=body.kind,
        process_id=body.process_id,
    )
    return _out(session, [source])[0]


@router.post(
    "/projects/{project_id}/sources/analyze",
    response_model=SourceAnalysisOut,
    summary="Podgląd pliku przed importem: format, fragmenty, mówcy, maskowanie (bez zapisu)",
)
def analyze_file(project_id: uuid.UUID, session: SessionDep, user: UserDep, file: Annotated[UploadFile, File()]):
    load_project(session, user, project_id, Role.analyst)
    return svc.analyze(file.file.read(svc.MAX_BYTES + 1), file.filename)


@router.post(
    "/projects/{project_id}/sources/analyze-text",
    response_model=SourceAnalysisOut,
    summary="Podgląd wklejonego tekstu przed importem (bez zapisu)",
)
def analyze_text(project_id: uuid.UUID, body: SourceTextIn, session: SessionDep, user: UserDep):
    load_project(session, user, project_id, Role.analyst)
    return svc.analyze(body.text.encode("utf-8"), None)


@router.put(
    "/sources/{source_id}/mask-people",
    response_model=SourceOut,
    summary="Osoby dopisane ręcznie do maskowania przed ekstrakcją",
)
def set_mask_people(source_id: uuid.UUID, body: MaskPeopleIn, session: SessionDep, user: UserDep):
    source = load_source(session, user, source_id, Role.analyst)
    if source.archived:
        raise HTTPException(status.HTTP_409_CONFLICT, "Źródło jest wycofane — nie można go zmieniać.")
    svc.set_extra_people(session, source, body.people, actor=user, terms=body.terms)
    return _out(session, [source])[0]


@router.post(
    "/projects/{project_id}/sources/confluence",
    response_model=SourceOut,
    status_code=status.HTTP_201_CREATED,
    summary="Dodaj stronę Confluence jako źródło (dokument)",
)
def add_confluence_source(project_id: uuid.UUID, body: ConfluenceSourceIn, session: SessionDep, user: UserDep):
    project = load_project(session, user, project_id, Role.analyst)
    source = svc.create_from_confluence(session, project, actor=user, page_id=body.page_id, process_id=body.process_id)
    return _out(session, [source])[0]


def _require_demo_materials() -> None:
    if not get_settings().demo_materials:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Baza przykładowych transkryptów jest wyłączona.")


@router.get(
    "/projects/{project_id}/sources/examples",
    response_model=list[ExampleSourceOut],
    summary="Przykładowe transkrypty (baza materiałów demo)",
)
def list_examples(project_id: uuid.UUID, session: SessionDep, user: UserDep):
    project = load_project(session, user, project_id, Role.viewer)
    _require_demo_materials()
    return [ExampleSourceOut(**vars(e)) for e in svc.list_examples(session, project)]


@router.post(
    "/projects/{project_id}/sources/examples/{name}",
    response_model=SourceOut,
    status_code=status.HTTP_201_CREATED,
    summary="Wczytaj przykładowy transkrypt jako źródło",
)
def load_example(
    project_id: uuid.UUID, name: str, session: SessionDep, user: UserDep, body: ExampleLoadIn | None = None
):
    project = load_project(session, user, project_id, Role.analyst)
    _require_demo_materials()
    source = svc.load_example(session, project, actor=user, name=name, process_id=body.process_id if body else None)
    return _out(session, [source])[0]


@router.get("/sources/{source_id}", response_model=SourceDetailOut, summary="Źródło z fragmentami")
def get_source(source_id: uuid.UUID, session: SessionDep, user: UserDep):
    # Treść źródła może zawierać dane osobowe (Z8-6) — od kontrybutora wzwyż.
    source = load_source(session, user, source_id, Role.contributor)
    out = _out(session, [source], SourceDetailOut)[0]
    return out.model_copy(update={"fragments": [FragmentOut.model_validate(f) for f in source.fragments]})


@router.get(
    "/sources/{source_id}/masked-preview",
    response_model=MaskedPreviewOut,
    summary="Fragmenty tak, jak zobaczy je model (po maskowaniu danych osobowych)",
)
def masked_preview(source_id: uuid.UUID, session: SessionDep, user: UserDep):
    source = load_source(session, user, source_id, Role.contributor)
    masker = masker_for(source)
    ids = {f.seq: f for f in source.fragments}
    rows = masked_fragments(source, masker)
    fragments = [
        FragmentOut(id=ids[seq].id, seq=seq, speaker=speaker, start_ms=start, end_ms=ids[seq].end_ms, text=text)
        for seq, speaker, start, text in rows
    ]
    people = [p for p in svc.people_to_mask(source.meta) if len(p.split()) >= 2]
    suggestions = name_suggestions([f.text for f in source.fragments], people)
    return MaskedPreviewOut(
        fragments=fragments,
        replacements=masker.replacements,
        people=people,
        suggestions=suggestions,
        terms=svc.terms_to_mask(source.meta),
    )


@router.post("/sources/{source_id}/archive", response_model=SourceOut, summary="Wycofaj źródło")
def archive_source(source_id: uuid.UUID, session: SessionDep, user: UserDep):
    source = load_source(session, user, source_id, Role.analyst)
    membership = require_role(session, user, source.workspace_id, Role.analyst, source.project_id)
    if source.created_by != user.id and membership.role != Role.owner:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Źródło wycofuje jego autor albo lider zespołu.")
    svc.archive_source(session, source, actor=user)
    return _out(session, [source])[0]


@router.get(
    "/sources/{source_id}/estimate",
    response_model=ExtractionEstimateOut,
    summary="Szacunek tokenów i kosztu ekstrakcji",
)
def estimate(
    source_id: uuid.UUID,
    session: SessionDep,
    user: UserDep,
    provider_slot: AiProviderSlot = Query(default=AiProviderSlot.primary, description="secondary = zapasowy dostawca"),
):
    source = load_source(session, user, source_id, Role.analyst)
    try:
        return ExtractionEstimateOut(**ai_operations.estimate(session, source, provider_slot.value))
    except AiError as exc:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, str(exc)) from exc


@router.post(
    "/sources/{source_id}/extract",
    response_model=AiOperationOut,
    status_code=status.HTTP_202_ACCEPTED,
    summary="Uruchom ekstrakcję propozycji (operacja w tle)",
)
def extract(source_id: uuid.UUID, session: SessionDep, user: UserDep, body: ExtractIn | None = None):
    source = load_source(session, user, source_id, Role.analyst)
    body = body or ExtractIn()
    op = ai_operations.enqueue_extraction(
        session, source, actor=user, confirm=body.confirm_estimate, provider_slot=body.provider_slot.value
    )
    return operation_out(session, op)
