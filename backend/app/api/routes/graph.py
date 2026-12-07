"""Graf powiązań i kandydaci do biblioteki (iteracja 4) — wyniki deterministyczne, bez AI."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Query

from app.api.deps import SessionDep, UserDep, load_artifact, load_project
from app.models import Role
from app.schemas import (
    ArtifactSummary,
    GraphEdge,
    GraphNode,
    GraphOut,
    ReuseCandidateOut,
    ReuseOccurrence,
)
from app.services import graph as svc

router = APIRouter(tags=["Graf powiązań"])


def _graph(nodes, edges, root_id=None) -> GraphOut:
    return GraphOut(
        root_id=root_id,
        nodes=[GraphNode.model_validate(a) for a in nodes],
        edges=[GraphEdge.model_validate(r) for r in edges],
    )


@router.get("/artifacts/{artifact_id}/graph", response_model=GraphOut, summary="Otoczenie artefaktu w grafie")
def artifact_graph(
    artifact_id: uuid.UUID,
    session: SessionDep,
    user: UserDep,
    depth: Annotated[int, Query(ge=1, le=3)] = 2,
):
    root = load_artifact(session, user, artifact_id, Role.viewer)
    nodes, edges = svc.neighborhood(session, root, depth=depth)
    return _graph(nodes, edges, root.id)


@router.get("/projects/{project_id}/graph", response_model=GraphOut, summary="Graf powiązań projektu")
def project_graph(project_id: uuid.UUID, session: SessionDep, user: UserDep):
    project = load_project(session, user, project_id, Role.viewer)
    nodes, edges = svc.project_graph(session, project.id)
    return _graph(nodes, edges)


@router.get(
    "/projects/{project_id}/reuse-candidates",
    response_model=list[ReuseCandidateOut],
    summary="Kandydaci do biblioteki: powtarzające się kryteria akceptacji",
)
def reuse_candidates(project_id: uuid.UUID, session: SessionDep, user: UserDep):
    project = load_project(session, user, project_id, Role.viewer)
    return [
        ReuseCandidateOut(
            kind=c.kind,
            text=c.text,
            occurrences=[
                ReuseOccurrence(story=ArtifactSummary.model_validate(o.story), index=o.index, text=o.text)
                for o in c.occurrences
            ],
            library=ArtifactSummary.model_validate(c.library) if c.library else None,
            linked=c.linked,
            value_conflict=c.value_conflict,
        )
        for c in svc.reuse_candidates(session, project.id, project.workspace_id)
    ]
