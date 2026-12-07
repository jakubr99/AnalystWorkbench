"""Logika modelu wymagań: artefakty, wersje, relacje, aktualność (podejrzane powiązania) i analiza wpływu."""

import uuid
from dataclasses import dataclass
from typing import Any

from fastapi import HTTPException, status
from sqlalchemy import select, text, update
from sqlalchemy.orm import Session

from app.config import get_settings
from app.models import (
    DEPENDENCY_RELATIONS,
    Artifact,
    ArtifactStatus,
    ArtifactType,
    ArtifactVersion,
    Origin,
    Relation,
    RelationStatus,
    RelationType,
    User,
)
from app.models.enums import RELATION_LABEL_PL
from app.services import audit

CONTENT_FIELDS = ("title", "body", "attributes")


def current_version(session: Session, artifact: Artifact) -> ArtifactVersion:
    return session.scalars(
        select(ArtifactVersion).where(
            ArtifactVersion.artifact_id == artifact.id, ArtifactVersion.version == artifact.current_version
        )
    ).one()


def _check_step(session: Session, artifact_project_id: uuid.UUID | None, step_id: uuid.UUID | None) -> None:
    if step_id is None:
        return
    row = session.execute(
        text("SELECT p.project_id FROM process_steps s JOIN processes p ON p.id = s.process_id WHERE s.id = :id"),
        {"id": step_id},
    ).first()
    if row is None or row.project_id != artifact_project_id:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "Krok procesu nie należy do projektu artefaktu.")


def create_artifact(
    session: Session,
    *,
    actor: User | None,
    workspace_id: uuid.UUID,
    project_id: uuid.UUID | None,
    type: ArtifactType,
    key: str,
    title: str,
    body: str | None = None,
    attributes: dict[str, Any] | None = None,
    status_: ArtifactStatus = ArtifactStatus.active,
    step_id: uuid.UUID | None = None,
    owner_id: uuid.UUID | None = None,
    source_system: str | None = None,
    external_id: str | None = None,
    origin: Origin = Origin.human,
    change_note: str | None = None,
) -> Artifact:
    if session.scalar(select(Artifact.id).where(Artifact.workspace_id == workspace_id, Artifact.key == key)):
        raise HTTPException(status.HTTP_409_CONFLICT, f"Artefakt o kluczu „{key}” już istnieje w tej przestrzeni.")
    _check_step(session, project_id, step_id)
    artifact = Artifact(
        workspace_id=workspace_id,
        project_id=project_id,
        type=type,
        key=key,
        title=title,
        status=status_,
        step_id=step_id,
        owner_id=owner_id,
        source_system=source_system,
        external_id=external_id,
        current_version=1,
    )
    session.add(artifact)
    session.flush()
    session.add(
        ArtifactVersion(
            artifact_id=artifact.id,
            version=1,
            title=title,
            body=body,
            attributes=attributes or {},
            origin=origin,
            change_note=change_note,
            created_by=actor.id if actor else None,
        )
    )
    session.flush()
    audit.record(
        session,
        workspace_id=workspace_id,
        actor=actor,
        actor_type=origin,
        action="artifact.created",
        entity_type="artifact",
        entity_id=artifact.id,
        summary=f"Utworzono {type.value} {key}: {title}",
        data={"key": key, "type": type.value},
    )
    return artifact


@dataclass
class UpdateResult:
    artifact: Artifact
    new_version: bool
    flagged: list[Artifact]


def update_artifact(
    session: Session,
    artifact: Artifact,
    changes: dict[str, Any],
    *,
    actor: User | None,
    origin: Origin = Origin.human,
) -> UpdateResult:
    """Zmiana treści → nowa wersja + oznaczenie zależnych artefaktów do przeglądu. Metadane → bez wersji."""
    note = changes.pop("change_note", None)
    cur = current_version(session, artifact)
    content = {f: changes[f] for f in CONTENT_FIELDS if f in changes and changes[f] != getattr(cur, f)}

    meta_changed: dict[str, Any] = {}
    for field in ("status", "step_id", "owner_id"):
        if field in changes and changes[field] != getattr(artifact, field):
            if field == "step_id":
                _check_step(session, artifact.project_id, changes[field])
            meta_changed[field] = changes[field]
            setattr(artifact, field, changes[field])

    flagged: list[Artifact] = []
    if content:
        artifact.current_version += 1
        new = ArtifactVersion(
            artifact_id=artifact.id,
            version=artifact.current_version,
            title=content.get("title", cur.title),
            body=content.get("body", cur.body),
            attributes=content.get("attributes", cur.attributes),
            origin=origin,
            change_note=note,
            created_by=actor.id if actor else None,
        )
        artifact.title = new.title
        session.add(new)
        session.flush()
        audit.record(
            session,
            workspace_id=artifact.workspace_id,
            actor=actor,
            actor_type=origin,
            action="artifact.updated",
            entity_type="artifact",
            entity_id=artifact.id,
            summary=f"Zmieniono {artifact.key} (wersja {artifact.current_version})" + (f": {note}" if note else ""),
            data={"version": artifact.current_version, "fields": sorted(content)},
        )
        flagged = propagate_change(session, artifact, actor=actor)
    if meta_changed:
        audit.record(
            session,
            workspace_id=artifact.workspace_id,
            actor=actor,
            actor_type=origin,
            action="artifact.metadata_changed",
            entity_type="artifact",
            entity_id=artifact.id,
            summary=f"Zmieniono metadane {artifact.key}: {', '.join(sorted(meta_changed))}",
            data={k: str(v) if v is not None else None for k, v in meta_changed.items()},
        )
    return UpdateResult(artifact=artifact, new_version=bool(content), flagged=flagged)


def propagate_change(session: Session, changed: Artifact, *, actor: User | None) -> list[Artifact]:
    """Relacje wskazujące na zmieniony artefakt → „podejrzane”; artefakty zależne → „do przeglądu”."""
    depth = get_settings().freshness_propagation_depth
    session.execute(
        update(Relation)
        .where(
            Relation.target_id == changed.id,
            Relation.type.in_(DEPENDENCY_RELATIONS),
            Relation.target_version_at_link < changed.current_version,
        )
        .values(status=RelationStatus.suspect)
    )
    impacted = impact(session, changed, max_depth=depth)
    flagged = []
    for item, _ in impacted:
        if item.status == ArtifactStatus.archived:
            continue
        if not item.review_required:
            item.review_required = True
            flagged.append(item)
    if flagged:
        audit.record(
            session,
            workspace_id=changed.workspace_id,
            actor=None,
            actor_type=Origin.system,
            action="freshness.flagged",
            entity_type="artifact",
            entity_id=changed.id,
            summary=f"Zmiana {changed.key}: do przeglądu {', '.join(a.key for a in flagged)}",
            data={"trigger": changed.key, "flagged": [a.key for a in flagged], "by": str(actor.id) if actor else None},
        )
    return flagged


def mark_reviewed(session: Session, artifact: Artifact, *, actor: User, note: str | None) -> Artifact:
    """Analityk potwierdza, że artefakt jest aktualny wobec bieżących wersji wszystkich swoich celów."""
    suspect = session.scalars(
        select(Relation).where(Relation.source_id == artifact.id, Relation.status == RelationStatus.suspect)
    ).all()
    for rel in suspect:
        target = session.get(Artifact, rel.target_id)
        rel.target_version_at_link = target.current_version
        rel.status = RelationStatus.ok
    artifact.review_required = False
    audit.record(
        session,
        workspace_id=artifact.workspace_id,
        actor=actor,
        action="artifact.reviewed",
        entity_type="artifact",
        entity_id=artifact.id,
        summary=f"Przejrzano {artifact.key} — aktualny" + (f": {note}" if note else ""),
        data={"cleared_relations": len(suspect)},
    )
    return artifact


def create_relation(
    session: Session,
    *,
    actor: User | None,
    type: RelationType,
    source: Artifact,
    target: Artifact,
    origin: Origin = Origin.human,
) -> Relation:
    if source.id == target.id:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "Artefakt nie może być powiązany sam ze sobą.")
    if source.workspace_id != target.workspace_id:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "Artefakty należą do różnych przestrzeni.")
    exists = session.scalar(
        select(Relation.id).where(
            Relation.source_id == source.id, Relation.target_id == target.id, Relation.type == type
        )
    )
    if exists:
        raise HTTPException(status.HTTP_409_CONFLICT, "Takie powiązanie już istnieje.")
    rel = Relation(
        workspace_id=source.workspace_id,
        type=type,
        source_id=source.id,
        target_id=target.id,
        target_version_at_link=target.current_version,
        origin=origin,
        created_by=actor.id if actor else None,
    )
    session.add(rel)
    session.flush()
    audit.record(
        session,
        workspace_id=source.workspace_id,
        actor=actor,
        actor_type=origin,
        action="relation.created",
        entity_type="relation",
        entity_id=rel.id,
        summary=f"Powiązano: {source.key} {RELATION_LABEL_PL[type]} {target.key}",
    )
    return rel


_IMPACT_SQL = text(
    """
    WITH RECURSIVE impact(id, depth, path) AS (
        SELECT r.source_id, 1, ARRAY[r.target_id, r.source_id]
        FROM relations r
        WHERE r.target_id = :root AND r.type::text = ANY(:types)
      UNION ALL
        SELECT r.source_id, i.depth + 1, i.path || r.source_id
        FROM relations r JOIN impact i ON r.target_id = i.id
        WHERE i.depth < :max_depth AND r.type::text = ANY(:types) AND NOT r.source_id = ANY(i.path)
    )
    SELECT id, MIN(depth) AS depth FROM impact GROUP BY id
    """
)


def impact(session: Session, root: Artifact, *, max_depth: int) -> list[tuple[Artifact, int]]:
    """Analiza wpływu: artefakty, które (pośrednio) zależą od `root`, z odległością w grafie."""
    rows = session.execute(
        _IMPACT_SQL,
        {"root": root.id, "types": [t.value for t in DEPENDENCY_RELATIONS], "max_depth": max_depth},
    ).all()
    if not rows:
        return []
    by_id = {a.id: a for a in session.scalars(select(Artifact).where(Artifact.id.in_([r.id for r in rows])))}
    return sorted(((by_id[r.id], r.depth) for r in rows), key=lambda x: (x[1], x[0].key))
