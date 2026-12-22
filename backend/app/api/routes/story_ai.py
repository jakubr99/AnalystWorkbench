"""Asystent AI w edytorze storki (iteracja 10, ADR-25): akcje, „jak widzi model”, decyzje i dzienny licznik."""

import uuid

from fastapi import APIRouter, HTTPException, Response, status
from sqlalchemy import select

from app.api.deps import SessionDep, UserDep, load_artifact, load_project, require_role
from app.api.routes.proposals import load_proposal, proposals_out
from app.api.routes.sources import operation_out
from app.models import AiOperation, ArtifactType, Process, ProcessStep, Project, Proposal, Role, StoryTemplate
from app.schemas import (
    AiUsageTodayOut,
    DraftDecisionIn,
    ProposalOut,
    StoryAiAction,
    StoryAssistIn,
    StoryAssistOut,
    StoryAssistPreviewOut,
)
from app.services import story_ai

router = APIRouter(tags=["Asystent AI storki"])


def _draft(session, project: Project, body: StoryAssistIn, action: str) -> story_ai.Draft:
    template = None
    if body.template_id:
        template = session.get(StoryTemplate, body.template_id)
        if template is None or template.workspace_id != project.workspace_id:
            raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "Szablon nie należy do tej przestrzeni.")
    if body.step_id:
        step = session.get(ProcessStep, body.step_id)
        process = session.get(Process, step.process_id) if step else None
        if process is None or process.project_id != project.id:
            raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "Krok procesu nie należy do tego projektu.")
    return story_ai.Draft(
        title=body.title,
        body=body.body,
        criteria=[c for c in body.acceptance_criteria if c.strip()],
        template=template,
        step_id=body.step_id,
        sketch=body.sketch,
        extra_people=[p.strip() for p in body.extra_people if p.strip()],
        mode=story_ai.QUESTION_MODE_OF_ACTION.get(action),
    )


def _load(session, user, project_id: uuid.UUID, body: StoryAssistIn):
    # Akcje AI ma ta sama rola, która edytuje storkę w kreatorze (analityk).
    project = load_project(session, user, project_id, Role.analyst)
    artifact = None
    if body.artifact_id:
        artifact = load_artifact(session, user, body.artifact_id, Role.analyst)
        if artifact.project_id != project.id or artifact.type != ArtifactType.story:
            raise HTTPException(
                status.HTTP_422_UNPROCESSABLE_CONTENT, "Asystent działa tylko na storkach tego projektu."
            )
    return project, artifact


def assist_out(session, op: AiOperation, cached: bool) -> StoryAssistOut:
    action = story_ai.action_of(op)
    proposals = list(session.scalars(select(Proposal).where(Proposal.operation_id == op.id).order_by(Proposal.ref)))
    return StoryAssistOut(
        operation=operation_out(session, op), action=action, cached=cached, proposals=proposals_out(session, proposals)
    )


@router.post(
    "/projects/{project_id}/story-assist/{action}",
    response_model=StoryAssistOut,
    summary="Akcja asystenta AI na storce: oceń, uzupełnij kryteria, zredaguj ze szkicu, dostosuj do zmiany, "
    "pytania (luki, Compliance), scenariusze testowe",
)
def run_action(
    project_id: uuid.UUID,
    action: StoryAiAction,
    body: StoryAssistIn,
    session: SessionDep,
    user: UserDep,
    response: Response,
):
    project, artifact = _load(session, user, project_id, body)
    op, cached = story_ai.request_action(
        session,
        project=project,
        artifact=artifact,
        kind=story_ai.ACTIONS[action],
        draft=_draft(session, project, body, action),
        actor=user,
        force=body.force,
        provider_slot=body.provider_slot.value,
    )
    if op.status in story_ai.ACTIVE:
        response.status_code = status.HTTP_202_ACCEPTED
    return assist_out(session, op, cached)


@router.post(
    "/projects/{project_id}/story-assist/{action}/preview",
    response_model=StoryAssistPreviewOut,
    summary="Jak widzi model: zamaskowane wejście akcji, bez zapytania",
)
def preview_action(
    project_id: uuid.UUID, action: StoryAiAction, body: StoryAssistIn, session: SessionDep, user: UserDep
):
    project, artifact = _load(session, user, project_id, body)
    try:
        data = story_ai.preview(
            session, project, artifact, story_ai.ACTIONS[action], _draft(session, project, body, action)
        )
    except story_ai.AiError as exc:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, str(exc)) from exc
    return StoryAssistPreviewOut(**data)


@router.get("/story-assist/{operation_id}", response_model=StoryAssistOut, summary="Wynik akcji asystenta AI")
def get_result(operation_id: uuid.UUID, session: SessionDep, user: UserDep):
    op = session.get(AiOperation, operation_id)
    if op is None or not story_ai.is_story_kind(op.kind):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Nie znaleziono zasobu.")
    require_role(session, user, op.workspace_id, Role.analyst, op.project_id)
    return assist_out(session, op, False)


@router.post(
    "/proposals/{proposal_id}/draft-decision",
    response_model=ProposalOut,
    summary="Decyzja o propozycji asystenta w edytorze (zmienia szkic, nie bazę)",
)
def draft_decision(proposal_id: uuid.UUID, body: DraftDecisionIn, session: SessionDep, user: UserDep):
    proposal = load_proposal(session, user, proposal_id, Role.analyst)
    story_ai.decide(session, proposal, actor=user, decision=body.decision, text=body.text, reason=body.reason)
    return proposals_out(session, [proposal])[0]


@router.get("/ai/usage/today", response_model=AiUsageTodayOut, summary="Zapytania do AI dziś i dzienny limit")
def usage_today(session: SessionDep, user: UserDep, project_id: uuid.UUID | None = None):
    """Z `project_id` — trasy według trybu projektu (ADR-34): projekt w symulacji ma AI w symulacji, bez limitów."""
    project = load_project(session, user, project_id, Role.viewer) if project_id else None
    return AiUsageTodayOut(**story_ai.usage_today(session, project))
