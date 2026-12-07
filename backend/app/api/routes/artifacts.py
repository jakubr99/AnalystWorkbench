"""Artefakty (storki, reguły, pojęcia…), ich wersje, relacje, aktualność i analiza wpływu."""

import uuid
from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, status
from sqlalchemy import or_, select

from app.api.deps import PageDep, SessionDep, UserDep, load_artifact, load_project, require_role
from app.config import get_settings
from app.models import Artifact, ArtifactType, ArtifactVersion, Relation, Role
from app.models.enums import RELATION_LABEL_PL
from app.schemas import (
    ArtifactCreate,
    ArtifactOut,
    ArtifactSummary,
    ArtifactUpdate,
    ImpactItem,
    ImpactOut,
    RelationCreate,
    RelationDetailOut,
    RelationOut,
    ReviewIn,
    VersionOut,
)
from app.services import artifacts as svc
from app.services import audit

router = APIRouter(tags=["Artefakty i relacje"])


def _out(session, artifact: Artifact) -> ArtifactOut:
    v = svc.current_version(session, artifact)
    return ArtifactOut.model_validate(artifact).model_copy(update={"body": v.body, "attributes": v.attributes})


def _create(session, user, workspace_id: uuid.UUID, project_id: uuid.UUID | None, body: ArtifactCreate):
    data = body.model_dump()
    artifact = svc.create_artifact(
        session,
        actor=user,
        workspace_id=workspace_id,
        project_id=project_id,
        status_=data.pop("status"),
        **data,
    )
    return _out(session, artifact)


@router.post("/projects/{project_id}/artifacts", response_model=ArtifactOut, status_code=status.HTTP_201_CREATED)
def create_project_artifact(project_id: uuid.UUID, body: ArtifactCreate, session: SessionDep, user: UserDep):
    project = load_project(session, user, project_id, Role.analyst)
    return _create(session, user, project.workspace_id, project.id, body)


@router.post(
    "/workspaces/{workspace_id}/artifacts",
    response_model=ArtifactOut,
    status_code=status.HTTP_201_CREATED,
    summary="Artefakt przestrzeni (np. pojęcie słownika wspólne dla projektów)",
)
def create_workspace_artifact(workspace_id: uuid.UUID, body: ArtifactCreate, session: SessionDep, user: UserDep):
    require_role(session, user, workspace_id, Role.analyst)
    if body.step_id:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "Artefakt przestrzeni nie może mieć kroku procesu.")
    return _create(session, user, workspace_id, None, body)


@router.get("/projects/{project_id}/artifacts", response_model=list[ArtifactOut])
def list_project_artifacts(
    project_id: uuid.UUID,
    session: SessionDep,
    user: UserDep,
    page: PageDep,
    type: Annotated[list[ArtifactType] | None, Query()] = None,
    step_id: uuid.UUID | None = None,
    review_required: bool | None = None,
    q: Annotated[str | None, Query(max_length=200)] = None,
    include_workspace: bool = False,
):
    project = load_project(session, user, project_id, Role.viewer)
    stmt = select(Artifact).where(Artifact.workspace_id == project.workspace_id)
    stmt = stmt.where(
        or_(Artifact.project_id == project.id, Artifact.project_id.is_(None))
        if include_workspace
        else Artifact.project_id == project.id
    )
    if type:
        stmt = stmt.where(Artifact.type.in_(type))
    if step_id:
        stmt = stmt.where(Artifact.step_id == step_id)
    if review_required is not None:
        stmt = stmt.where(Artifact.review_required.is_(review_required))
    if q:
        like = f"%{q}%"
        stmt = stmt.where(or_(Artifact.key.ilike(like), Artifact.title.ilike(like)))
    rows = session.scalars(stmt.order_by(Artifact.key).limit(page.limit).offset(page.offset)).all()
    return [_out(session, a) for a in rows]


@router.get("/artifacts/{artifact_id}", response_model=ArtifactOut)
def get_artifact(artifact_id: uuid.UUID, session: SessionDep, user: UserDep):
    return _out(session, load_artifact(session, user, artifact_id, Role.viewer))


@router.patch("/artifacts/{artifact_id}", response_model=ArtifactOut, summary="Zmień artefakt (treść → nowa wersja)")
def update_artifact_endpoint(artifact_id: uuid.UUID, body: ArtifactUpdate, session: SessionDep, user: UserDep):
    artifact = load_artifact(session, user, artifact_id, Role.analyst)
    result = svc.update_artifact(session, artifact, body.model_dump(exclude_unset=True), actor=user)
    flagged = [ArtifactSummary.model_validate(a) for a in result.flagged]
    return _out(session, artifact).model_copy(update={"flagged_for_review": flagged})


@router.get("/artifacts/{artifact_id}/versions", response_model=list[VersionOut])
def list_versions(artifact_id: uuid.UUID, session: SessionDep, user: UserDep):
    artifact = load_artifact(session, user, artifact_id, Role.viewer)
    return session.scalars(
        select(ArtifactVersion).where(ArtifactVersion.artifact_id == artifact.id).order_by(ArtifactVersion.version)
    ).all()


@router.post("/artifacts/{artifact_id}/review", response_model=ArtifactOut, summary="Potwierdź aktualność artefaktu")
def review_artifact(artifact_id: uuid.UUID, session: SessionDep, user: UserDep, body: ReviewIn | None = None):
    artifact = load_artifact(session, user, artifact_id, Role.analyst)
    svc.mark_reviewed(session, artifact, actor=user, note=body.note if body else None)
    return _out(session, artifact)


@router.get("/artifacts/{artifact_id}/impact", response_model=ImpactOut, summary="Analiza wpływu zmiany")
def get_impact(
    artifact_id: uuid.UUID,
    session: SessionDep,
    user: UserDep,
    depth: Annotated[int, Query(ge=1)] = 3,
):
    artifact = load_artifact(session, user, artifact_id, Role.viewer)
    depth = min(depth, get_settings().impact_max_depth)
    items = svc.impact(session, artifact, max_depth=depth)
    return ImpactOut(
        root=ArtifactSummary.model_validate(artifact),
        max_depth=depth,
        impacted=[ImpactItem(artifact=ArtifactSummary.model_validate(a), depth=d) for a, d in items],
    )


@router.get("/artifacts/{artifact_id}/relations", response_model=list[RelationDetailOut])
def list_relations(artifact_id: uuid.UUID, session: SessionDep, user: UserDep):
    artifact = load_artifact(session, user, artifact_id, Role.viewer)
    rels = session.scalars(
        select(Relation)
        .where(or_(Relation.source_id == artifact.id, Relation.target_id == artifact.id))
        .order_by(Relation.created_at)
    ).all()
    ids = {r.source_id for r in rels} | {r.target_id for r in rels}
    ends = {
        a.id: ArtifactSummary.model_validate(a) for a in session.scalars(select(Artifact).where(Artifact.id.in_(ids)))
    }
    return [
        RelationDetailOut(
            **RelationOut.model_validate(r).model_dump(), source=ends[r.source_id], target=ends[r.target_id]
        )
        for r in rels
    ]


@router.post("/relations", response_model=RelationOut, status_code=status.HTTP_201_CREATED)
def create_relation(body: RelationCreate, session: SessionDep, user: UserDep):
    source = load_artifact(session, user, body.source_id, Role.analyst)
    target = load_artifact(session, user, body.target_id, Role.viewer)
    return svc.create_relation(session, actor=user, type=body.type, source=source, target=target)


@router.delete("/relations/{relation_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_relation(relation_id: uuid.UUID, session: SessionDep, user: UserDep):
    rel = session.get(Relation, relation_id)
    if rel is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Nie znaleziono zasobu.")
    require_role(session, user, rel.workspace_id, Role.analyst)
    source, target = session.get(Artifact, rel.source_id), session.get(Artifact, rel.target_id)
    audit.record(
        session,
        workspace_id=rel.workspace_id,
        actor=user,
        action="relation.deleted",
        entity_type="relation",
        entity_id=rel.id,
        summary=f"Usunięto powiązanie: {source.key} {RELATION_LABEL_PL[rel.type]} {target.key}",
    )
    session.delete(rel)
