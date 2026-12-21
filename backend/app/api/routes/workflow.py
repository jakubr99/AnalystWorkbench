"""Przepływ statusów, pytania do biznesu i pliki (grafiki w treści)."""

import uuid
from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, Response, UploadFile, status
from sqlalchemy import select

from app.api.deps import SessionDep, UserDep, load_artifact, load_project, require_artifact_role, require_role
from app.api.routes.artifacts import _out
from app.models import (
    OPEN_QUESTION_STATUSES,
    Artifact,
    QuestionStatus,
    Role,
    StoredFile,
    StoryQuestion,
    User,
)
from app.models.enums import QUESTION_ADDRESSEES
from app.schemas import (
    ArtifactOut,
    ArtifactSummary,
    FileOut,
    ProjectQuestionOut,
    QuestionCreate,
    QuestionEntryCreate,
    QuestionEntryOut,
    QuestionOut,
    QuestionUpdate,
    StatusChange,
    StatusOptionOut,
)
from app.services import questions as qsvc
from app.services import workflow

router = APIRouter(tags=["Przepływ, pytania, pliki"])

MAX_FILE_BYTES = 2 * 1024 * 1024
IMAGE_TYPES = {"image/png", "image/jpeg", "image/gif", "image/webp"}


# ---------------------------------------------------------------- statusy


@router.get("/artifacts/{artifact_id}/status-options", response_model=list[StatusOptionOut])
def status_options(artifact_id: uuid.UUID, session: SessionDep, user: UserDep):
    artifact = load_artifact(session, user, artifact_id, Role.viewer)
    membership = require_artifact_role(session, user, artifact, Role.viewer)
    return [StatusOptionOut(**o.__dict__) for o in workflow.options(session, artifact, membership)]


@router.post("/artifacts/{artifact_id}/status", response_model=ArtifactOut, summary="Zmień status (przepływ pracy)")
def change_status(artifact_id: uuid.UUID, body: StatusChange, session: SessionDep, user: UserDep):
    artifact = load_artifact(session, user, artifact_id, Role.contributor)
    membership = require_artifact_role(session, user, artifact, Role.contributor)
    workflow.change_status(session, artifact, membership, user, body.status, body.comment)
    return _out(session, artifact)


# ---------------------------------------------------------------- pytania do biznesu


def _names(session, ids) -> dict:
    ids = {i for i in ids if i}
    if not ids:
        return {}
    return dict(session.execute(select(User.id, User.display_name).where(User.id.in_(ids))).all())


def _question_out(session, q: StoryQuestion, cls=QuestionOut, **extra):
    names = _names(session, [e.author_id for e in q.entries])
    entries = [
        QuestionEntryOut.model_validate(e).model_copy(update={"author_name": names.get(e.author_id)}) for e in q.entries
    ]
    data = QuestionOut.model_validate(q).model_dump(exclude={"entries"})
    return cls(**data, entries=entries, **extra)


def _load_question(session, user, question_id: uuid.UUID, minimum: Role) -> tuple[StoryQuestion, Artifact]:
    q = session.get(StoryQuestion, question_id)
    if q is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Nie znaleziono zasobu.")
    return q, load_artifact(session, user, q.artifact_id, minimum)


@router.get("/artifacts/{artifact_id}/questions", response_model=list[QuestionOut])
def list_questions(artifact_id: uuid.UUID, session: SessionDep, user: UserDep):
    story = load_artifact(session, user, artifact_id, Role.viewer)
    rows = session.scalars(
        select(StoryQuestion).where(StoryQuestion.artifact_id == story.id).order_by(StoryQuestion.number)
    )
    return [_question_out(session, q) for q in rows]


@router.post("/artifacts/{artifact_id}/questions", response_model=QuestionOut, status_code=status.HTTP_201_CREATED)
def create_question(artifact_id: uuid.UUID, body: QuestionCreate, session: SessionDep, user: UserDep):
    story = load_artifact(session, user, artifact_id, Role.analyst)
    q = qsvc.create_question(
        session, story, actor=user, text=body.text.strip(), addressees=body.addressees, priority=body.priority
    )
    return _question_out(session, q)


@router.patch("/questions/{question_id}", response_model=QuestionOut)
def update_question(question_id: uuid.UUID, body: QuestionUpdate, session: SessionDep, user: UserDep):
    q, story = _load_question(session, user, question_id, Role.analyst)
    qsvc.update_question(session, story, q, body.model_dump(exclude_unset=True), actor=user)
    return _question_out(session, q)


@router.post(
    "/questions/{question_id}/entries",
    response_model=QuestionOut,
    status_code=status.HTTP_201_CREATED,
    summary="Dopisz wpis do wątku pytania (odpowiedź biznesu, doprecyzowanie, notatka)",
)
def add_question_entry(question_id: uuid.UUID, body: QuestionEntryCreate, session: SessionDep, user: UserDep):
    q, story = _load_question(session, user, question_id, Role.contributor)
    qsvc.add_entry(session, story, q, actor=user, kind=body.kind, text=body.text.strip())
    return _question_out(session, q)


@router.get("/dictionaries/question-addressees", response_model=list[str], summary="Słownik adresatów pytań")
def question_addressees(user: UserDep):
    return QUESTION_ADDRESSEES


@router.get(
    "/projects/{project_id}/questions",
    response_model=list[ProjectQuestionOut],
    summary="Pytania do biznesu w projekcie",
)
def project_questions(
    project_id: uuid.UUID,
    session: SessionDep,
    user: UserDep,
    status_: Annotated[list[QuestionStatus] | None, Query(alias="status")] = None,
    open_only: bool = False,
):
    project = load_project(session, user, project_id, Role.viewer)
    stmt = (
        select(StoryQuestion, Artifact)
        .join(Artifact, Artifact.id == StoryQuestion.artifact_id)
        .where(Artifact.project_id == project.id)
    )
    if status_:
        stmt = stmt.where(StoryQuestion.status.in_(status_))
    if open_only:
        stmt = stmt.where(StoryQuestion.status.in_(OPEN_QUESTION_STATUSES))
    rows = session.execute(stmt.order_by(Artifact.key, StoryQuestion.number)).all()
    return [_question_out(session, q, ProjectQuestionOut, story=ArtifactSummary.model_validate(a)) for q, a in rows]


# ---------------------------------------------------------------- pliki


@router.post("/workspaces/{workspace_id}/files", response_model=FileOut, status_code=status.HTTP_201_CREATED)
async def upload_file(workspace_id: uuid.UUID, file: UploadFile, session: SessionDep, user: UserDep):
    require_role(session, user, workspace_id, Role.analyst)
    if file.content_type not in IMAGE_TYPES:
        raise HTTPException(status.HTTP_415_UNSUPPORTED_MEDIA_TYPE, "Dozwolone są grafiki PNG, JPEG, GIF i WebP.")
    data = await file.read(MAX_FILE_BYTES + 1)
    if len(data) > MAX_FILE_BYTES:
        raise HTTPException(status.HTTP_413_CONTENT_TOO_LARGE, "Grafika może mieć najwyżej 2 MB.")
    stored = StoredFile(
        workspace_id=workspace_id,
        filename=(file.filename or "grafika")[:255],
        content_type=file.content_type,
        size=len(data),
        data=data,
        created_by=user.id,
    )
    session.add(stored)
    session.flush()
    return FileOut(
        id=stored.id, url=f"/api/v1/files/{stored.id}", filename=stored.filename,
        content_type=stored.content_type, size=stored.size,
    )  # fmt: skip


@router.get("/files/{file_id}", include_in_schema=False)
def get_file(file_id: uuid.UUID, session: SessionDep):
    """Adres pliku jest nieodgadywalny (UUID) — grafiki w treści ładują się bez nagłówków logowania.

    Wersja demo jest dodatkowo chroniona hasłem; przy logowaniu OIDC dostęp będzie sprawdzany sesją (ADR-14).
    """
    stored = session.get(StoredFile, file_id)
    if stored is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Nie znaleziono pliku.")
    return Response(
        content=stored.data,
        media_type=stored.content_type,
        headers={"Cache-Control": "private, max-age=31536000, immutable", "X-Content-Type-Options": "nosniff"},
    )
