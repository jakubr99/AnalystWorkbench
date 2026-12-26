"""Artefakty (storki, reguły, pojęcia…), ich wersje, relacje, aktualność i analiza wpływu."""

import uuid
from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, status
from sqlalchemy import func, or_, select

from app.api.deps import (
    PageDep,
    SessionDep,
    UserDep,
    accessible_project_ids,
    is_project_team_lead,
    load_artifact,
    load_project,
    require_artifact_role,
    require_role,
)
from app.config import get_settings
from app.integrations.registry import is_simulated
from app.models import (
    DEPENDENCY_RELATIONS,
    OPEN_QUESTION_STATUSES,
    Artifact,
    ArtifactNote,
    ArtifactStatus,
    ArtifactType,
    ArtifactVersion,
    AuditEvent,
    ExternalLink,
    IntegrationSystem,
    Project,
    Relation,
    Role,
    StoryQuestion,
    User,
)
from app.models.enums import RELATION_LABEL_PL
from app.schemas import (
    ArtifactCreate,
    ArtifactOut,
    ArtifactSummary,
    ArtifactUpdate,
    AuditOut,
    ChangeNoticeOut,
    DueState,
    ExtractRuleIn,
    ImpactItem,
    ImpactOut,
    JiraRef,
    NextKeyOut,
    NoteCreate,
    NoteOut,
    RelationCreate,
    RelationDetailOut,
    RelationOut,
    ReviewIn,
    ReviewReasonOut,
    ScopeChange,
    ScopeOption,
    SprintRef,
    VersionOut,
)
from app.services import artifacts as svc
from app.services import audit, change_notice, planning, review_reasons, story_ai
from app.services.access import Visibility, audit_visible_clause, mask_flagged
from app.services.integrations import SUBJECT_ARTIFACT

router = APIRouter(tags=["Artefakty i relacje"])


def _used_by(session, ids: list[uuid.UUID]) -> dict[uuid.UUID, int]:
    if not ids:
        return {}
    rows = session.execute(
        select(Relation.target_id, func.count())
        .where(Relation.target_id.in_(ids), Relation.type.in_(DEPENDENCY_RELATIONS))
        .group_by(Relation.target_id)
    ).all()
    return dict(rows)


def _open_questions(session, ids: list[uuid.UUID]) -> dict[uuid.UUID, int]:
    if not ids:
        return {}
    rows = session.execute(
        select(StoryQuestion.artifact_id, func.count())
        .where(StoryQuestion.artifact_id.in_(ids), StoryQuestion.status.in_(OPEN_QUESTION_STATUSES))
        .group_by(StoryQuestion.artifact_id)
    ).all()
    return dict(rows)


def _jira_refs(session, ids: list[uuid.UUID]) -> dict[uuid.UUID, JiraRef]:
    """Zgłoszenia Jiry przy storkach (ADR-39). Pomija te, których klucz już jest kluczem z Jiry (HIPO-12)."""
    if not ids:
        return {}
    rows = session.execute(
        select(ExternalLink, Artifact.key)
        .join(Artifact, Artifact.id == ExternalLink.artifact_id)
        .where(
            ExternalLink.artifact_id.in_(ids),
            ExternalLink.system == IntegrationSystem.jira,
            ExternalLink.subject_type == SUBJECT_ARTIFACT,
        )
    ).all()
    return {
        link.artifact_id: JiraRef(
            key=link.external_id,
            url=link.external_url,
            simulated=is_simulated(session.get(Project, link.project_id), link.system),
        )
        for link, key in rows
        if link.external_id.casefold() != key.casefold()
    }


def _planning_fields(p: planning.Planning | None) -> dict:
    if p is None:
        return {}
    sprint = (
        SprintRef(
            id=p.sprint.id,
            number=p.sprint.number,
            name=p.sprint.name,
            starts_on=p.sprint.starts_on,
            ends_on=p.sprint.ends_on,
            state=p.sprint_state,
        )
        if p.sprint
        else None
    )
    return {"sprint": sprint, "due": p.due, "due_source": p.due_source, "due_state": p.due_state, "due_days": p.days}


def _out(
    session,
    artifact: Artifact,
    used_by: dict[uuid.UUID, int] | None = None,
    questions: dict[uuid.UUID, int] | None = None,
    plan: dict[uuid.UUID, planning.Planning] | None = None,
    jira: dict[uuid.UUID, JiraRef] | None = None,
) -> ArtifactOut:
    v = svc.current_version(session, artifact)
    if used_by is None:
        used_by = _used_by(session, [artifact.id])
    if questions is None:
        questions = _open_questions(session, [artifact.id])
    if plan is None:
        plan = planning.planning_for(session, [artifact])
    if jira is None:
        jira = _jira_refs(session, [artifact.id])
    return ArtifactOut.model_validate(artifact).model_copy(
        update={
            "body": v.body,
            "attributes": v.attributes,
            "used_by_count": used_by.get(artifact.id, 0),
            "open_questions": questions.get(artifact.id, 0),
            "jira": jira.get(artifact.id),
            **_planning_fields(plan.get(artifact.id)),
        }
    )


def _create(session, user, workspace_id: uuid.UUID, project_id: uuid.UUID | None, body: ArtifactCreate):
    data = body.model_dump()
    link_story_ids = data.pop("link_story_ids")
    plan_changes = {k: data.pop(k) for k in ("sprint_id", "due_date") if data.get(k) is not None}
    data.pop("sprint_id", None)
    data.pop("due_date", None)
    ai_ids = data.pop("ai_proposal_ids") or []
    operation_id = None
    if ai_ids:
        note, operation_id = story_ai.assisted_note(session, project_id, ai_ids)
        data["change_note"] = f"{data['change_note']} — {note}" if data.get("change_note") else note
    artifact = svc.create_artifact(
        session,
        actor=user,
        workspace_id=workspace_id,
        project_id=project_id,
        status_=data.pop("status"),
        **data,
    )
    # Sprint i termin nowej storki — osobny wpis `artifact.planning_changed` w historii (niezmiennik 3).
    planning.set_planning(session, artifact, plan_changes, actor=user)
    # Powiązanie należy do storki (źródła) — wiązać można tylko storki projektów, w których osoba jest analitykiem.
    for story_id in set(link_story_ids or []):
        story = session.get(Artifact, story_id)
        if story is not None and story.workspace_id == workspace_id:
            require_artifact_role(session, user, story, Role.analyst)
    svc.link_stories(session, artifact, link_story_ids, actor=user)
    if operation_id:
        story_ai.mark_saved(session, artifact, operation_id, ai_ids)
    return _out(session, artifact)


@router.post("/projects/{project_id}/artifacts", response_model=ArtifactOut, status_code=status.HTTP_201_CREATED)
def create_project_artifact(project_id: uuid.UUID, body: ArtifactCreate, session: SessionDep, user: UserDep):
    project = load_project(session, user, project_id, Role.analyst)
    return _create(session, user, project.workspace_id, project.id, body)


@router.get(
    "/projects/{project_id}/artifacts/next-key",
    response_model=NextKeyOut,
    summary="Podpowiedź klucza nowego artefaktu (przedrostek projektu i najbliższy wolny numer)",
)
def next_artifact_key(
    project_id: uuid.UUID,
    session: SessionDep,
    user: UserDep,
    type: ArtifactType = ArtifactType.story,
    owner_id: uuid.UUID | None = None,
):
    project = load_project(session, user, project_id, Role.viewer)
    owner = session.get(User, owner_id) if owner_id else user
    return {"key": svc.next_key(session, project.workspace_id, type, owner=owner, project_id=project.id)}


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


@router.get(
    "/projects/{project_id}/review-reasons",
    response_model=list[ReviewReasonOut],
    summary="Powody „Do aktualizacji”: co zmieniło się w elementach, od których zależą storki",
)
def list_review_reasons(project_id: uuid.UUID, session: SessionDep, user: UserDep):
    project = load_project(session, user, project_id, Role.viewer)
    flagged = list(
        session.scalars(select(Artifact).where(Artifact.project_id == project.id, Artifact.review_required.is_(True)))
    )
    return review_reasons.reasons(session, user, flagged)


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
    category: Annotated[str | None, Query(max_length=80)] = None,
    status_: Annotated[list[ArtifactStatus] | None, Query(alias="status")] = None,
    include_workspace: bool = False,
    sprint_id: uuid.UUID | None = None,
    due_state: Annotated[list[DueState] | None, Query(description="Stan terminu gotowości storki")] = None,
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
    if category:
        stmt = stmt.where(Artifact.category == category)
    if status_:
        stmt = stmt.where(Artifact.status.in_(status_))
    if q:
        like = f"%{q}%"
        by_jira_key = select(ExternalLink.artifact_id).where(
            ExternalLink.system == IntegrationSystem.jira,
            ExternalLink.external_id.ilike(like),
            ExternalLink.artifact_id.is_not(None),
        )
        stmt = stmt.where(or_(Artifact.key.ilike(like), Artifact.title.ilike(like), Artifact.id.in_(by_jira_key)))
    if sprint_id:
        stmt = stmt.where(Artifact.sprint_id == sprint_id)
    stmt = stmt.order_by(Artifact.key)
    if due_state:
        # Stan terminu liczy się przy odczycie (ADR-27), więc filtr działa po wyliczeniu, przed stronicowaniem;
        # termin mają tylko storki projektu — zawężamy zapytanie, zanim policzymy stany.
        stmt = stmt.where(Artifact.type == ArtifactType.story, Artifact.project_id == project.id)
        everything = session.scalars(stmt).all()
        plan = planning.planning_for(session, list(everything))
        rows = [a for a in everything if plan[a.id].due_state in due_state][page.offset : page.offset + page.limit]
    else:
        rows = session.scalars(stmt.limit(page.limit).offset(page.offset)).all()
        plan = planning.planning_for(session, list(rows))
    ids = [a.id for a in rows]
    used_by, questions, jira = _used_by(session, ids), _open_questions(session, ids), _jira_refs(session, ids)
    return [_out(session, a, used_by, questions, plan, jira) for a in rows]


@router.get("/projects/{project_id}/categories", response_model=list[str], summary="Kategorie w bibliotece projektu")
def list_categories(project_id: uuid.UUID, session: SessionDep, user: UserDep):
    project = load_project(session, user, project_id, Role.viewer)
    return session.scalars(
        select(Artifact.category)
        .where(
            Artifact.workspace_id == project.workspace_id,
            or_(Artifact.project_id == project.id, Artifact.project_id.is_(None)),
            Artifact.category.is_not(None),
        )
        .distinct()
        .order_by(Artifact.category)
    ).all()


@router.get("/artifacts/{artifact_id}", response_model=ArtifactOut)
def get_artifact(artifact_id: uuid.UUID, session: SessionDep, user: UserDep):
    return _out(session, load_artifact(session, user, artifact_id, Role.viewer))


@router.patch("/artifacts/{artifact_id}", response_model=ArtifactOut, summary="Zmień artefakt (treść → nowa wersja)")
def update_artifact_endpoint(artifact_id: uuid.UUID, body: ArtifactUpdate, session: SessionDep, user: UserDep):
    artifact = load_artifact(session, user, artifact_id, Role.analyst)
    changes = body.model_dump(exclude_unset=True)
    plan_changes = {k: changes.pop(k) for k in ("sprint_id", "due_date") if k in changes}
    ai_ids = changes.pop("ai_proposal_ids", None) or []
    base_version = changes.pop("base_version", None)
    operation_id = None
    if ai_ids:
        # Wersja z pomocą AI (ADR-25): opis zmiany z liczbą przyjętych propozycji i odnośnik do operacji.
        note, operation_id = story_ai.assisted_note(session, artifact.project_id, ai_ids, artifact.id)
        changes["change_note"] = f"{changes['change_note']} — {note}" if changes.get("change_note") else note
    result = svc.update_artifact(session, artifact, changes, actor=user, base_version=base_version)
    planning.set_planning(session, artifact, plan_changes, actor=user)
    if operation_id and result.new_version:
        story_ai.mark_saved(session, artifact, operation_id, ai_ids)
    seen = Visibility(session, user)
    flagged = [seen.summary(a) for a in result.flagged]
    return _out(session, artifact).model_copy(update={"flagged_for_review": flagged})


@router.get("/artifacts/{artifact_id}/versions", response_model=list[VersionOut])
def list_versions(artifact_id: uuid.UUID, session: SessionDep, user: UserDep):
    artifact = load_artifact(session, user, artifact_id, Role.viewer)
    return session.scalars(
        select(ArtifactVersion).where(ArtifactVersion.artifact_id == artifact.id).order_by(ArtifactVersion.version)
    ).all()


@router.get(
    "/artifacts/{artifact_id}/history",
    response_model=list[AuditOut],
    summary="Historia zmian artefaktu (automatyczna): treść, metadane, przeglądy, powiązania, notatki",
)
def artifact_history(
    artifact_id: uuid.UUID,
    session: SessionDep,
    user: UserDep,
    page: PageDep,
    action: Annotated[list[str] | None, Query(description="Prefiksy akcji, np. artifact.updated, relation.")] = None,
):
    artifact = load_artifact(session, user, artifact_id, Role.viewer)
    aid = str(artifact.id)
    stmt = select(AuditEvent)
    visible = audit_visible_clause(session, user, artifact.workspace_id)
    if visible is not None:
        stmt = stmt.where(visible)
    if action:
        stmt = stmt.where(or_(*[AuditEvent.action.startswith(a) for a in action]))
    events = session.scalars(
        stmt.where(
            AuditEvent.workspace_id == artifact.workspace_id,
            or_(
                AuditEvent.entity_id == aid,
                AuditEvent.data["source_id"].astext == aid,
                AuditEvent.data["target_id"].astext == aid,
                AuditEvent.data["flagged_ids"].contains([aid]),
            ),
        )
        .order_by(AuditEvent.id.desc())
        .limit(page.limit)
        .offset(page.offset)
    ).all()
    return mask_flagged(session, user, artifact.workspace_id, audit.to_out(session, list(events)))


@router.get("/artifacts/{artifact_id}/notes", response_model=list[NoteOut], summary="Notatki do artefaktu")
def list_notes(artifact_id: uuid.UUID, session: SessionDep, user: UserDep):
    artifact = load_artifact(session, user, artifact_id, Role.viewer)
    rows = session.execute(
        select(ArtifactNote, User.display_name)
        .outerjoin(User, User.id == ArtifactNote.author_id)
        .where(ArtifactNote.artifact_id == artifact.id)
        .order_by(ArtifactNote.created_at.desc())
    ).all()
    return [NoteOut.model_validate(n).model_copy(update={"author_name": name}) for n, name in rows]


@router.post(
    "/artifacts/{artifact_id}/notes",
    response_model=NoteOut,
    status_code=status.HTTP_201_CREATED,
    summary="Dodaj notatkę (kontrybutor i wyżej — także PO czy architekt)",
)
def add_note(artifact_id: uuid.UUID, body: NoteCreate, session: SessionDep, user: UserDep):
    artifact = load_artifact(session, user, artifact_id, Role.contributor)
    note = svc.add_note(session, artifact, actor=user, text_=body.text.strip())
    return NoteOut.model_validate(note).model_copy(update={"author_name": user.display_name})


@router.post(
    "/artifacts/{artifact_id}/extract-rule",
    response_model=ArtifactOut,
    status_code=status.HTTP_201_CREATED,
    summary="Wyodrębnij punkt kryteriów akceptacji jako regułę",
)
def extract_rule(artifact_id: uuid.UUID, body: ExtractRuleIn, session: SessionDep, user: UserDep):
    story = load_artifact(session, user, artifact_id, Role.analyst)
    rule = svc.extract_rule(
        session,
        story,
        actor=user,
        criterion_index=body.criterion_index,
        key=body.key.strip(),
        title=body.title,
        category=body.category,
        workspace_level=body.workspace_level,
    )
    return _out(session, rule)


@router.post("/artifacts/{artifact_id}/review", response_model=ArtifactOut, summary="Potwierdź aktualność artefaktu")
def review_artifact(artifact_id: uuid.UUID, session: SessionDep, user: UserDep, body: ReviewIn | None = None):
    artifact = load_artifact(session, user, artifact_id, Role.analyst)
    svc.mark_reviewed(session, artifact, actor=user, note=body.note if body else None)
    return _out(session, artifact)


@router.get(
    "/artifacts/{artifact_id}/scope-options",
    response_model=list[ScopeOption],
    summary="Możliwe zmiany zakresu elementu biblioteki dla bieżącej osoby (ADR-32)",
)
def scope_options(artifact_id: uuid.UUID, session: SessionDep, user: UserDep):
    artifact = load_artifact(session, user, artifact_id, Role.viewer)
    if artifact.type in (ArtifactType.story, ArtifactType.question):
        return []
    if artifact.project_id is not None:
        project = session.get(Project, artifact.project_id)
        lead = is_project_team_lead(session, user, project)
        return [
            ScopeOption(
                project_id=None,
                label="Udostępnij całej przestrzeni",
                allowed=lead,
                reason=None if lead else f"Udostępnia lider zespołu projektu {project.key}.",
            )
        ]
    out = []
    for project_id in sorted(accessible_project_ids(session, user, artifact.workspace_id), key=str):
        project = session.get(Project, project_id)
        if project.archived:
            continue
        blockers = svc.scope_blockers(session, artifact, project)
        lead = is_project_team_lead(session, user, project)
        reason = (
            f"Zawęża lider zespołu projektu {project.key}."
            if not lead
            else f"Korzystają z niego elementy projektów: {', '.join(blockers)}."
            if blockers
            else None
        )
        out.append(
            ScopeOption(
                project_id=project.id, label=f"Tylko projekt {project.key}", allowed=reason is None, reason=reason
            )
        )
    return sorted(out, key=lambda o: o.label)


@router.post(
    "/artifacts/{artifact_id}/scope",
    response_model=ArtifactOut,
    summary="Zmień zakres elementu biblioteki: projekt ↔ cała przestrzeń (lider zespołu, bez nowej wersji)",
)
def change_scope(artifact_id: uuid.UUID, body: ScopeChange, session: SessionDep, user: UserDep):
    artifact = load_artifact(session, user, artifact_id, Role.viewer)
    # Udostępnia lider zespołu projektu, do którego element należy; zawęża — lider zespołu projektu docelowego.
    deciding = artifact.project_id or body.project_id
    project = session.get(Project, deciding) if deciding else None
    if project is None or project.workspace_id != artifact.workspace_id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Nie znaleziono projektu.")
    require_role(session, user, artifact.workspace_id, Role.viewer, project.id)
    if not is_project_team_lead(session, user, project):
        raise HTTPException(status.HTTP_403_FORBIDDEN, f"Zakres elementu zmienia lider zespołu projektu {project.key}.")
    target = session.get(Project, body.project_id) if body.project_id else None
    svc.set_scope(session, artifact, target, actor=user)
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
    seen = Visibility(session, user)
    return ImpactOut(
        root=ArtifactSummary.model_validate(artifact),
        max_depth=depth,
        impacted=[ImpactItem(artifact=seen.summary(a), depth=d) for a, d in items],
    )


@router.get(
    "/artifacts/{artifact_id}/change-notice",
    response_model=ChangeNoticeOut,
    summary="Komunikat o zmianie: tekst do skopiowania (skrypt, bez wysyłki)",
)
def get_change_notice(artifact_id: uuid.UUID, session: SessionDep, user: UserDep):
    artifact = load_artifact(session, user, artifact_id, Role.viewer)
    return ChangeNoticeOut(**change_notice.build(session, artifact, user))


@router.get("/artifacts/{artifact_id}/relations", response_model=list[RelationDetailOut])
def list_relations(artifact_id: uuid.UUID, session: SessionDep, user: UserDep):
    artifact = load_artifact(session, user, artifact_id, Role.viewer)
    rels = session.scalars(
        select(Relation)
        .where(or_(Relation.source_id == artifact.id, Relation.target_id == artifact.id))
        .order_by(Relation.created_at)
    ).all()
    ids = {r.source_id for r in rels} | {r.target_id for r in rels}
    seen = Visibility(session, user)
    ends = {a.id: seen.summary(a) for a in session.scalars(select(Artifact).where(Artifact.id.in_(ids)))}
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
    source, target = session.get(Artifact, rel.source_id), session.get(Artifact, rel.target_id)
    # Powiązanie należy do elementu, który zależy (źródła): usuwa je analityk jego projektu (ADR-32, Z16-7).
    # Osoba, która widzi powiązanie od strony celu, dostaje czytelne 403 zamiast 404.
    require_artifact_role(session, user, target if Visibility(session, user).can_see(target) else source, Role.viewer)
    if not Visibility(session, user).can_see(source):
        raise HTTPException(
            status.HTTP_403_FORBIDDEN,
            "To powiązanie należy do elementu innego projektu — usuwa je analityk tamtego projektu.",
        )
    require_artifact_role(session, user, source, Role.analyst)
    audit.record(
        session,
        workspace_id=rel.workspace_id,
        actor=user,
        action="relation.deleted",
        entity_type="relation",
        entity_id=rel.id,
        summary=f"Usunięto powiązanie: {source.key} {RELATION_LABEL_PL[rel.type]} {target.key}",
        data={"source_id": str(source.id), "target_id": str(target.id), "type": rel.type.value},
    )
    session.delete(rel)
