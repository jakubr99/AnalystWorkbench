"""Szablony storek przestrzeni (iteracja 9): tworzenie, zmiana i wycofanie; każda zmiana trafia do dziennika."""

import uuid
from typing import Any

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import StoryTemplate, User
from app.services import audit
from app.services.content import sanitize_html

FIELDS = (
    "name",
    "description",
    "body",
    "required_sections",
    "criteria",
    "min_criteria",
    "require_negative",
    "require_story_form",
    "min_body_words",
    "suggested_links",
    "archived",
)
LABELS = {
    "name": "nazwa",
    "description": "kiedy używać",
    "body": "szkielet treści",
    "required_sections": "wymagane sekcje",
    "criteria": "kryteria akceptacji",
    "min_criteria": "minimalna liczba kryteriów",
    "require_negative": "scenariusz negatywny",
    "require_story_form": "forma „Jako… chcę… aby…”",
    "min_body_words": "minimalna długość treści",
    "suggested_links": "sugerowane powiązania",
    "archived": "wycofany",
}


def _clean_list(values: list[str] | None) -> list[str]:
    return [v.strip() for v in (values or []) if v and v.strip()]


def _check_name(session: Session, workspace_id: uuid.UUID, name: str, exclude: uuid.UUID | None = None) -> None:
    stmt = select(StoryTemplate.id).where(StoryTemplate.workspace_id == workspace_id, StoryTemplate.name == name)
    if exclude:
        stmt = stmt.where(StoryTemplate.id != exclude)
    if session.scalar(stmt):
        raise HTTPException(status.HTTP_409_CONFLICT, f"Szablon „{name}” już istnieje w tej przestrzeni.")


def create_template(session: Session, *, workspace_id: uuid.UUID, actor: User | None, **data: Any) -> StoryTemplate:
    name = data["name"].strip()
    _check_name(session, workspace_id, name)
    template = StoryTemplate(
        workspace_id=workspace_id,
        name=name,
        description=(data.get("description") or "").strip() or None,
        body=sanitize_html(data.get("body")),
        required_sections=_clean_list(data.get("required_sections")),
        criteria=_clean_list(data.get("criteria")),
        min_criteria=data.get("min_criteria", 1),
        require_negative=data.get("require_negative", True),
        require_story_form=data.get("require_story_form", True),
        min_body_words=data.get("min_body_words", 0),
        suggested_links=_clean_list(data.get("suggested_links")),
        created_by=actor.id if actor else None,
    )
    session.add(template)
    session.flush()
    audit.record(
        session,
        workspace_id=workspace_id,
        actor=actor,
        action="story_template.created",
        entity_type="story_template",
        entity_id=template.id,
        summary=f"Dodano szablon storki „{name}”",
        data={"name": name},
    )
    return template


def update_template(
    session: Session, template: StoryTemplate, *, actor: User, changes: dict[str, Any]
) -> StoryTemplate:
    diff = []
    for field, value in changes.items():
        if field not in FIELDS:
            continue
        if field == "name":
            value = value.strip()
            _check_name(session, template.workspace_id, value, exclude=template.id)
        elif field == "body":
            value = sanitize_html(value)
        elif field in ("required_sections", "criteria", "suggested_links"):
            value = _clean_list(value)
        elif field == "description":
            value = (value or "").strip() or None
        before = getattr(template, field)
        if before == value:
            continue
        setattr(template, field, value)
        diff.append({"field": field, "label": LABELS[field], "before": before, "after": value})
    if not diff:
        return template
    session.flush()
    archived = next((d for d in diff if d["field"] == "archived"), None)
    if archived and len(diff) == 1:
        action = "story_template.archived" if template.archived else "story_template.restored"
        summary = ("Wycofano" if template.archived else "Przywrócono") + f" szablon storki „{template.name}”"
    else:
        action = "story_template.updated"
        summary = f"Zmieniono szablon storki „{template.name}”: " + ", ".join(d["label"] for d in diff)
    audit.record(
        session,
        workspace_id=template.workspace_id,
        actor=actor,
        action=action,
        entity_type="story_template",
        entity_id=template.id,
        summary=summary,
        data={"changes": diff},
    )
    return template
