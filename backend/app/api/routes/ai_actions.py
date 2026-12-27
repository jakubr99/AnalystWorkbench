"""Operacje AI na projekcie (iteracja 17, ADR-33): podpowiedź kroku dla propozycji z integracji, treść elementu
biblioteki z kandydata. Wynik trafia do istniejących miejsc decyzji — skrzynki propozycji i formularza.
AI Coach (ADR-40): porady skryptu w panelu „Zużycie AI” i podsumowanie z AI na żądanie (lider, administrator)."""

import uuid

from fastapi import APIRouter, HTTPException, Query, Response, status

from app.ai.provider import AiError
from app.api.deps import SessionDep, UserDep, load_project, load_project_for_lead, require_role
from app.api.routes.graph import _visible_candidates
from app.api.routes.proposals import proposals_out
from app.api.routes.sources import operation_out
from app.models import AiOperation, Role
from app.models.enums import PROJECT_AI_KINDS
from app.schemas import AiActionOut, AiCoachOut, AiCoachSummaryIn, LibraryDraftIn, StepSuggestIn, StepSuggestOut
from app.services import ai_actions, ai_coach

router = APIRouter(tags=["Operacje AI na projekcie"])


def action_out(session, op: AiOperation, cached: bool) -> AiActionOut:
    return AiActionOut(operation=operation_out(session, op), action=ai_actions.ACTION_OF[op.kind], cached=cached)


@router.post(
    "/projects/{project_id}/proposals/suggest-steps",
    response_model=StepSuggestOut,
    summary="Zaproponuj kroki dla propozycji z integracji bez kroku: najpierw skrypt, potem AI dla reszty",
)
def suggest_steps(project_id: uuid.UUID, body: StepSuggestIn, session: SessionDep, user: UserDep, response: Response):
    # Ta sama rola, która przyjmuje propozycje z integracji (analityk).
    project = load_project(session, user, project_id, Role.analyst)
    result = ai_actions.suggest_steps(
        session, project, actor=user, use_ai=body.use_ai, force=body.force, provider_slot=body.provider_slot.value
    )
    op = result["operation"]
    if op is not None and op.status in ai_actions.ACTIVE:
        response.status_code = status.HTTP_202_ACCEPTED
    waiting = ai_actions.pending_without_step(session, project, include_suggested=True)
    return StepSuggestOut(
        by_script=result["by_script"],
        for_ai=result["for_ai"],
        cached=result["cached"],
        operation=operation_out(session, op) if op is not None else None,
        proposals=proposals_out(session, waiting),
    )


@router.post(
    "/projects/{project_id}/library-draft",
    response_model=AiActionOut,
    summary="Zaproponuj treść reguły albo pojęcia z kandydata do biblioteki (AI) — wynik wypełnia formularz",
)
def library_draft(project_id: uuid.UUID, body: LibraryDraftIn, session: SessionDep, user: UserDep, response: Response):
    project = load_project(session, user, project_id, Role.analyst)
    candidate = next(
        (c for c in _visible_candidates(session, project, user) if c.fingerprint == body.fingerprint), None
    )
    if candidate is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Tej sugestii już nie ma — odśwież listę.")
    op, cached = ai_actions.request_library_draft(
        session,
        project,
        candidate,
        body.artifact_type,
        actor=user,
        force=body.force,
        provider_slot=body.provider_slot.value,
    )
    if op.status in ai_actions.ACTIVE:
        response.status_code = status.HTTP_202_ACCEPTED
    return action_out(session, op, cached)


COACH_FORBIDDEN = "AI Coacha widzi lider zespołu projektu albo administrator."


@router.get(
    "/projects/{project_id}/ai-coach",
    response_model=AiCoachOut,
    summary="AI Coach: porady liczone skryptem z operacji AI projektu i ostatnie podsumowanie z AI",
)
def coach(
    project_id: uuid.UUID,
    session: SessionDep,
    user: UserDep,
    days: int = Query(default=30, ge=0, le=3650, description="Okres w dniach; 0 — od początku projektu"),
):
    project, member = load_project_for_lead(session, user, project_id, COACH_FORBIDDEN)
    data = ai_coach.tips(session, project, days, show_subjects=member)
    op = ai_coach.latest_summary(session, project)
    current = False
    if op is not None and data["numbers"]["operations"]:
        try:
            current = ai_actions.prepare_coach(project, ai_coach.summary_input(data, days)).input_hash == op.input_hash
        except AiError:
            current = False
    return AiCoachOut(
        project_id=project.id,
        days=days,
        since=data["since"],
        tips=data["tips"],
        summary_operation=operation_out(session, op) if op is not None else None,
        summary_current=current,
    )


@router.post(
    "/projects/{project_id}/ai-coach/summary",
    response_model=AiActionOut,
    summary="Podsumuj porady AI Coacha z AI — jedno zapytanie do mniejszego modelu, wynik tylko do odczytu",
)
def coach_summary(
    project_id: uuid.UUID, body: AiCoachSummaryIn, session: SessionDep, user: UserDep, response: Response
):
    project, member = load_project_for_lead(session, user, project_id, COACH_FORBIDDEN)
    op, cached = ai_coach.request_summary(
        session,
        project,
        body.days,
        actor=user,
        show_subjects=member,
        force=body.force,
        provider_slot=body.provider_slot.value,
    )
    if op.status in ai_actions.ACTIVE:
        response.status_code = status.HTTP_202_ACCEPTED
    return action_out(session, op, cached)


@router.get("/ai-actions/{operation_id}", response_model=AiActionOut, summary="Wynik operacji AI na projekcie")
def get_result(operation_id: uuid.UUID, session: SessionDep, user: UserDep):
    op = session.get(AiOperation, operation_id)
    if op is None or op.kind not in PROJECT_AI_KINDS:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Nie znaleziono zasobu.")
    require_role(session, user, op.workspace_id, Role.analyst, op.project_id)
    return action_out(session, op, False)
