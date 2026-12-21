"""Graf powiązań i kandydaci do biblioteki (iteracja 4) — wyniki deterministyczne, bez AI."""

import uuid
from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, status
from sqlalchemy import select

from app.api.deps import SessionDep, UserDep, _get_or_404, load_artifact, load_project, require_role
from app.models import ReuseDismissal, Role, User
from app.schemas import (
    ArtifactSummary,
    GraphEdge,
    GraphNode,
    GraphOut,
    ReuseCandidateOut,
    ReuseDismiss,
    ReuseDismissalOut,
    ReuseOccurrence,
)
from app.services import audit
from app.services import graph as svc
from app.services import team as team_svc
from app.services.access import Visibility

KIND_LABEL = {
    "repeated": "ten sam warunek w kilku storkach",
    "library_match": "treść podobna do elementu biblioteki",
    "missing_link": "brakujące powiązanie z elementem biblioteki",
}


def _describe(c: svc.ReuseCandidate) -> str:
    stories = ", ".join(sorted({o.story.key for o in c.occurrences}))
    target = f" → {c.library.key}" if c.library else ""
    return f"{KIND_LABEL[c.kind]}: {stories}{target} — „{c.text[:120]}”"


router = APIRouter(tags=["Graf powiązań"])


def _graph(seen: Visibility, nodes, edges, root_id=None) -> GraphOut:
    return GraphOut(
        root_id=root_id,
        nodes=[seen.summary(a, GraphNode) for a in nodes],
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
    return _graph(Visibility(session, user), nodes, edges, root.id)


@router.get("/projects/{project_id}/graph", response_model=GraphOut, summary="Graf powiązań projektu")
def project_graph(project_id: uuid.UUID, session: SessionDep, user: UserDep):
    project = load_project(session, user, project_id, Role.viewer)
    nodes, edges = svc.project_graph(session, project.id)
    return _graph(Visibility(session, user), nodes, edges)


def _visible_candidates(session, project, user) -> list[svc.ReuseCandidate]:
    """Lider zespołu widzi wszystkie propozycje; lider procesu — także te ze storek swojego procesu (ADR-28);
    pozostali tylko te z własnych storek (owner_id). Odrzucenia są osobiste."""
    membership = require_role(session, user, project.workspace_id, Role.viewer, project.id)
    found = svc.reuse_candidates(session, project.id, project.workspace_id, user.id)
    if membership.role == Role.owner:
        return found
    led_steps = team_svc.led_step_ids(session, user.id, project.id)

    def visible(story) -> bool:
        return story.owner_id == user.id or (story.step_id is not None and story.step_id in led_steps)

    return [c for c in found if any(visible(o.story) for o in c.occurrences)]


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
            fingerprint=c.fingerprint,
            text=c.text,
            occurrences=[
                ReuseOccurrence(story=ArtifactSummary.model_validate(o.story), index=o.index, text=o.text)
                for o in c.occurrences
            ],
            library=ArtifactSummary.model_validate(c.library) if c.library else None,
            linked=c.linked,
            value_conflict=c.value_conflict,
            suggested_relation=c.suggested_relation,
        )
        for c in _visible_candidates(session, project, user)
    ]


@router.post(
    "/projects/{project_id}/reuse-candidates/dismiss",
    response_model=ReuseDismissalOut,
    status_code=status.HTTP_201_CREATED,
    summary="Odrzuć sugestię — nie pokazuj jej więcej (do istotnej zmiany treści)",
)
def dismiss_candidate(project_id: uuid.UUID, body: ReuseDismiss, session: SessionDep, user: UserDep):
    project = load_project(session, user, project_id, Role.analyst)
    candidate = next(
        (c for c in _visible_candidates(session, project, user) if c.fingerprint == body.fingerprint), None
    )
    if candidate is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Tej sugestii już nie ma — odśwież listę.")
    summary = _describe(candidate)
    d = ReuseDismissal(
        project_id=project.id,
        fingerprint=body.fingerprint,
        kind=candidate.kind,
        summary=summary,
        reason=(body.reason or "").strip() or None,
        dismissed_by=user.id,
    )
    session.add(d)
    session.flush()
    audit.record(
        session,
        workspace_id=project.workspace_id,
        actor=user,
        action="reuse.dismissed",
        entity_type="project",
        entity_id=project.id,
        summary=f"Odrzucono sugestię ({summary})" + (f" — powód: {d.reason}" if d.reason else ""),
        data={"dismissal_id": str(d.id), "note": d.reason} if d.reason else {"dismissal_id": str(d.id)},
    )
    return _dismissal_out(session, d)


def _dismissal_out(session, d: ReuseDismissal) -> ReuseDismissalOut:
    who = session.get(User, d.dismissed_by) if d.dismissed_by else None
    return ReuseDismissalOut.model_validate(d).model_copy(
        update={"dismissed_by_name": who.display_name if who else None}
    )


@router.get(
    "/projects/{project_id}/reuse-dismissals",
    response_model=list[ReuseDismissalOut],
    summary="Odrzucone sugestie kandydatów do biblioteki",
)
def list_dismissals(project_id: uuid.UUID, session: SessionDep, user: UserDep):
    project = load_project(session, user, project_id, Role.viewer)
    stmt = select(ReuseDismissal).where(ReuseDismissal.project_id == project.id)
    if require_role(session, user, project.workspace_id, Role.viewer, project.id).role != Role.owner:
        stmt = stmt.where(ReuseDismissal.dismissed_by == user.id)  # lider widzi wszystkie (z osobą i datą)
    rows = session.scalars(stmt.order_by(ReuseDismissal.created_at.desc()))
    return [_dismissal_out(session, d) for d in rows]


@router.delete(
    "/reuse-dismissals/{dismissal_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Przywróć odrzuconą sugestię",
)
def restore_dismissal(dismissal_id: uuid.UUID, session: SessionDep, user: UserDep):
    d = _get_or_404(session, ReuseDismissal, dismissal_id)
    project = load_project(session, user, d.project_id, Role.analyst)
    if (
        d.dismissed_by != user.id
        and require_role(session, user, project.workspace_id, Role.analyst, project.id).role != Role.owner
    ):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Nie znaleziono zasobu.")  # cudze odrzucenia przywraca lider
    audit.record(
        session,
        workspace_id=project.workspace_id,
        actor=user,
        action="reuse.restored",
        entity_type="project",
        entity_id=project.id,
        summary=f"Przywrócono sugestię ({d.summary})",
    )
    session.delete(d)
