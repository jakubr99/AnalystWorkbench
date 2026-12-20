"""Stan warstwy AI i operacje AI (ADR-19, ADR-20)."""

import uuid

from fastapi import APIRouter, HTTPException, Query, status
from sqlalchemy import select

from app.ai import routing
from app.ai.provider import tier_model
from app.api.deps import PageDep, SessionDep, UserDep, load_project, require_project_team_lead, require_role
from app.api.routes.sources import operation_out
from app.config import get_settings
from app.models import AiOperation, AiOperationKind, Membership, Project, Role
from app.schemas import AiOperationOut, AiStatusOut, ProjectAiUsageOut
from app.services import ai_usage

router = APIRouter(tags=["AI"])


@router.get("/ai/status", response_model=AiStatusOut, summary="Tryb AI: symulacja albo dostawca i modele")
def ai_status(user: UserDep):
    s = get_settings()
    models = {tier: tier_model(s, tier) for tier in ("small", "medium", "large")}
    if s.ai_provider == "simulated":
        label = "AI: tryb symulacji"
    else:
        vendor = "Anthropic" if s.ai_provider == "anthropic" else "API zgodne z OpenAI"
        label = f"AI: {vendor} · {models['large']}" + (" (darmowy plan)" if s.ai_free_plan else "")
    return AiStatusOut(
        provider=s.ai_provider,
        mode_label=label,
        models=models,
        worker=s.ai_worker,
        demo_materials=s.demo_materials,
        tier_of={k.value: routing.tier_for(k, s) for k in AiOperationKind},
        secondary_label=routing.secondary_label(s),
    )


@router.get("/ai-operations/{operation_id}", response_model=AiOperationOut, summary="Stan operacji AI")
def get_operation(operation_id: uuid.UUID, session: SessionDep, user: UserDep):
    op = session.get(AiOperation, operation_id)
    if op is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Nie znaleziono zasobu.")
    require_role(session, user, op.workspace_id, Role.viewer)
    return operation_out(session, op)


@router.get("/projects/{project_id}/ai-operations", response_model=list[AiOperationOut], summary="Operacje AI")
def list_operations(project_id: uuid.UUID, session: SessionDep, user: UserDep, page: PageDep):
    project = load_project(session, user, project_id, Role.viewer)
    ops = session.scalars(
        select(AiOperation)
        .where(AiOperation.project_id == project.id)
        .order_by(AiOperation.created_at.desc())
        .limit(page.limit)
        .offset(page.offset)
    ).all()
    return [operation_out(session, op) for op in ops]


@router.get(
    "/projects/{project_id}/ai-usage",
    response_model=ProjectAiUsageOut,
    summary="Panel „Zużycie AI”: zapytania per model, koszt, akceptacja propozycji (lider zespołu, administrator)",
)
def project_ai_usage(
    project_id: uuid.UUID,
    session: SessionDep,
    user: UserDep,
    days: int = Query(default=30, ge=1, le=365, description="Okres w dniach"),
):
    project = session.get(Project, project_id)
    if project is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Nie znaleziono zasobu.")
    require_project_team_lead(session, user, project, "Zużycie AI widzi lider zespołu projektu albo administrator.")
    # Administrator spoza przestrzeni widzi liczby, ale nie tytuły źródeł i klucze storek (ADR-16: bez treści).
    member = session.get(Membership, (project.workspace_id, user.id)) is not None
    return ProjectAiUsageOut(**ai_usage.project_usage(session, project, days, show_subjects=member))
