"""Szablony storek przestrzeni i asystent storki bez AI (iteracja 9): sprawdzenie szkicu na żywo."""

import uuid
from collections import Counter

from fastapi import APIRouter, HTTPException, status
from sqlalchemy import select

from app.api.deps import SessionDep, UserDep, load_artifact, load_project, load_story_template, require_role
from app.models import Artifact, ArtifactType, ArtifactVersion, Role, StoryTemplate
from app.schemas import (
    ArtifactSummary,
    CheckItemOut,
    HintOut,
    LinkSuggestionOut,
    SimilarStoryOut,
    StepQuestionOut,
    StoryCheckIn,
    StoryCheckOut,
    StoryTemplateCreate,
    StoryTemplateOut,
    StoryTemplateUpdate,
)
from app.services import story_assist
from app.services import story_templates as svc

router = APIRouter(tags=["Szablony i asystent storki"])


def _usage(session, workspace_id: uuid.UUID) -> dict[str, int]:
    ids = session.scalars(
        select(ArtifactVersion.attributes["template_id"].astext)
        .join(
            Artifact,
            (Artifact.id == ArtifactVersion.artifact_id) & (Artifact.current_version == ArtifactVersion.version),
        )
        .where(Artifact.workspace_id == workspace_id, Artifact.type == ArtifactType.story)
    )
    return dict(Counter(i for i in ids if i))


def _out(template: StoryTemplate, usage: dict[str, int]) -> StoryTemplateOut:
    return StoryTemplateOut.model_validate(template).model_copy(update={"used_by": usage.get(str(template.id), 0)})


@router.get("/workspaces/{workspace_id}/story-templates", response_model=list[StoryTemplateOut])
def list_templates(workspace_id: uuid.UUID, session: SessionDep, user: UserDep, include_archived: bool = False):
    require_role(session, user, workspace_id, Role.viewer)
    stmt = select(StoryTemplate).where(StoryTemplate.workspace_id == workspace_id).order_by(StoryTemplate.name)
    if not include_archived:
        stmt = stmt.where(StoryTemplate.archived.is_(False))
    usage = _usage(session, workspace_id)
    return [_out(t, usage) for t in session.scalars(stmt)]


@router.post(
    "/workspaces/{workspace_id}/story-templates",
    response_model=StoryTemplateOut,
    status_code=status.HTTP_201_CREATED,
    summary="Nowy szablon storki (lider zespołu)",
)
def create_template(workspace_id: uuid.UUID, body: StoryTemplateCreate, session: SessionDep, user: UserDep):
    require_role(session, user, workspace_id, Role.owner)
    template = svc.create_template(session, workspace_id=workspace_id, actor=user, **body.model_dump())
    return _out(template, {})


@router.get("/story-templates/{template_id}", response_model=StoryTemplateOut)
def get_template(template_id: uuid.UUID, session: SessionDep, user: UserDep):
    template = load_story_template(session, user, template_id, Role.viewer)
    return _out(template, _usage(session, template.workspace_id))


@router.patch(
    "/story-templates/{template_id}",
    response_model=StoryTemplateOut,
    summary="Zmiana lub wycofanie szablonu storki (lider zespołu)",
)
def update_template(template_id: uuid.UUID, body: StoryTemplateUpdate, session: SessionDep, user: UserDep):
    template = load_story_template(session, user, template_id, Role.owner)
    svc.update_template(session, template, actor=user, changes=body.model_dump(exclude_unset=True))
    return _out(template, _usage(session, template.workspace_id))


@router.post(
    "/projects/{project_id}/story-check",
    response_model=StoryCheckOut,
    summary="Sprawdzenie szkicu storki na żywo: szablon, jakość, podpowiedzi z biblioteki (bez zapisu)",
)
def check_story(project_id: uuid.UUID, body: StoryCheckIn, session: SessionDep, user: UserDep):
    project = load_project(session, user, project_id, Role.viewer)
    artifact = None
    if body.artifact_id:
        artifact = load_artifact(session, user, body.artifact_id, Role.viewer)
        if artifact.project_id != project.id or artifact.type != ArtifactType.story:
            raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "Sprawdzać można tylko storki tego projektu.")
    template = None
    if body.template_id:
        template = session.get(StoryTemplate, body.template_id)
        if template is None or template.workspace_id != project.workspace_id:
            raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "Szablon nie należy do tej przestrzeni.")
    result = story_assist.assess(
        session,
        workspace_id=project.workspace_id,
        project_id=project.id,
        title=body.title,
        body=body.body,
        criteria=body.acceptance_criteria,
        template=template,
        artifact=artifact,
        step_id=body.step_id,
    )
    return StoryCheckOut(
        template_id=template.id if template else None,
        template_name=template.name if template else None,
        ready_for_review=all(i.ok for i in result.checklist if i.gate == "review"),
        checklist=[CheckItemOut(**vars(i)) for i in result.checklist],
        hints=[HintOut(**vars(h)) for h in result.hints],
        links=[
            LinkSuggestionOut(
                artifact=ArtifactSummary.model_validate(s.artifact),
                relation_type=s.relation_type,
                kind=s.kind,
                reason=s.reason,
                quote=s.quote,
                value_conflict=s.value_conflict,
            )
            for s in result.links
        ],
        similar=[SimilarStoryOut(artifact=ArtifactSummary.model_validate(a), score=sc) for a, sc in result.similar],
        questions=[
            StepQuestionOut(
                id=q.id, number=q.number, text=q.text, status=q.status, story=ArtifactSummary.model_validate(a)
            )
            for q, a in result.questions
        ],
    )
