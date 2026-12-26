"""Logika modelu wymagań: artefakty, wersje, relacje, aktualność (podejrzane powiązania) i analiza wpływu."""

import re
import uuid
from dataclasses import dataclass
from enum import Enum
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
    ProcessStep,
    Project,
    Relation,
    RelationStatus,
    RelationType,
    User,
)
from app.models.enums import RELATION_LABEL_PL, STATUS_LABEL_PL, TYPE_ACCUSATIVE_PL
from app.services import audit, workflow
from app.services.content import sanitize_html

CONTENT_FIELDS = ("title", "body", "attributes")
META_FIELDS = ("status", "step_id", "owner_id", "category")
FIELD_LABELS = {
    "title": "tytuł",
    "body": "treść",
    "status": "status",
    "step_id": "krok procesu",
    "owner_id": "właściciel",
    "category": "kategoria",
}
ATTRIBUTE_LABELS = {"acceptance_criteria": "kryteria akceptacji", "sprint": "sprint"}
_MAX_VALUE = 2000


# Prefiks klucza nowego artefaktu (interfejs pobiera gotową podpowiedź z `next_key`).
KEY_PREFIX = {
    ArtifactType.story: "S-",
    ArtifactType.rule: "R-",
    ArtifactType.term: "T-",
    ArtifactType.question: "Q-",
    ArtifactType.nfr: "NFR-",
    ArtifactType.component: "C-",
    ArtifactType.decision: "D-",
    ArtifactType.data_object: "DO-",
}


def _owner_letter(user: User | None) -> str | None:
    """Inicjał do klucza storki — jak w interfejsie (frontend/src/lib/context.ts, person)."""
    if user is None:
        return None
    m = re.search(r"Analityk ([A-Z])\b", user.display_name)
    first = user.display_name.strip()[:1].upper()
    return m.group(1) if m else (first or None)


def next_key(
    session: Session,
    workspace_id: uuid.UUID,
    type_: ArtifactType,
    owner: User | None = None,
    project_id: uuid.UUID | None = None,
) -> str:
    """Następny wolny klucz, np. R-03 → R-04 (numeracja co najmniej dwucyfrowa, unikalna w przestrzeni).

    Storka projektu dostaje przedrostek storek tego projektu (HIPO: H-…) — zob. `story_prefix`. Ta sama funkcja
    podpowiada klucz w interfejsie (`GET /projects/{id}/artifacts/next-key`) i nadaje go przy przyjęciu propozycji.
    """
    keys = session.scalars(select(Artifact.key).where(Artifact.workspace_id == workspace_id)).all()
    letter = _owner_letter(owner) if type_ == ArtifactType.story else None
    prefix = f"{letter}-" if letter and any(k.startswith(f"{letter}-") for k in keys) else KEY_PREFIX[type_]
    if type_ == ArtifactType.story and project_id is not None:
        rows = session.execute(
            select(Artifact.key, Artifact.external_id).where(
                Artifact.project_id == project_id, Artifact.type == ArtifactType.story
            )
        ).all()
        # Klucz zgłoszenia przejęty z Jiry (HIPO-12) należy do numeracji Jiry, nie do numeracji storek projektu.
        native = [key for key, external_id in rows if key != external_id]
        project_key = re.sub(r"[^A-Za-z0-9._-]", "", session.get(Project, project_id).key).strip("._-")
        prefix = story_prefix(native, letter, project_key or None) or prefix
    nums = [int(k[len(prefix) :]) for k in keys if k.startswith(prefix) and k[len(prefix) :].isdigit()]
    return f"{prefix}{(max(nums) if nums else 0) + 1:02d}"


def story_prefix(project_story_keys: list[str], letter: str | None, project_key: str | None = None) -> str | None:
    """Przedrostek storek projektu: inicjał właściciela, jeśli projekt go używa; inaczej jedyny przedrostek projektu
    (domyślne „S-” nie liczy się, gdy jest też inny); projekt bez storek — jego klucz. None — kilka przedrostków."""
    prefixes = {k.rsplit("-", 1)[0] + "-" for k in project_story_keys if "-" in k}
    if letter and f"{letter}-" in prefixes:
        return f"{letter}-"
    if len(prefixes) > 1:
        prefixes.discard(KEY_PREFIX[ArtifactType.story])
    if not prefixes:
        return f"{project_key}-" if project_key else None
    return prefixes.pop() if len(prefixes) == 1 else None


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
    status_: ArtifactStatus | None = None,
    step_id: uuid.UUID | None = None,
    owner_id: uuid.UUID | None = None,
    source_system: str | None = None,
    external_id: str | None = None,
    origin: Origin = Origin.human,
    change_note: str | None = None,
    category: str | None = None,
    proposal_id: uuid.UUID | None = None,
) -> Artifact:
    if session.scalar(select(Artifact.id).where(Artifact.workspace_id == workspace_id, Artifact.key == key)):
        raise HTTPException(status.HTTP_409_CONFLICT, f"Artefakt o kluczu „{key}” już istnieje w tej przestrzeni.")
    _check_step(session, project_id, step_id)
    status_ = status_ or workflow.default_status(type)
    if status_ not in workflow.allowed_statuses(type):
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT, "Ten status nie jest dostępny dla tego typu artefaktu."
        )
    body = sanitize_html(body)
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
        category=category,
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
            proposal_id=proposal_id,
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
        summary=f"Utworzono {TYPE_ACCUSATIVE_PL.get(type.value, type.value)} {key}: {title}",
        data={"key": key, "type": type.value},
    )
    return artifact


@dataclass
class UpdateResult:
    artifact: Artifact
    new_version: bool
    flagged: list[Artifact]


def _display(session: Session, field: str, value: Any) -> Any:
    """Wartość czytelna dla człowieka (nazwa kroku/osoby zamiast identyfikatora, polski status)."""
    if value is None:
        return None
    if field == "step_id":
        step = session.get(ProcessStep, value)
        return f"{step.code} {step.name}" if step else str(value)
    if field == "owner_id":
        user = session.get(User, value)
        return user.display_name if user else str(value)
    if field == "status":
        return STATUS_LABEL_PL.get(str(value.value if isinstance(value, Enum) else value), str(value))
    if isinstance(value, str) and len(value) > _MAX_VALUE:
        return value[:_MAX_VALUE] + "…"
    return value


def _is_short(value: Any) -> bool:
    return value is None or isinstance(value, int | float) or (isinstance(value, str) and len(value) <= 40)


def _describe(changes: list[dict[str, Any]]) -> str:
    """Krótki opis zmian do historii, np. „sprint: 7 → 8, kryteria akceptacji”."""
    parts = []
    for c in changes:
        if _is_short(c["before"]) and _is_short(c["after"]):
            parts.append(
                f"{c['label']}: {c['before'] if c['before'] is not None else '—'} → "
                f"{c['after'] if c['after'] is not None else '—'}"
            )
        else:
            parts.append(c["label"])
    return ", ".join(parts)


def update_artifact(
    session: Session,
    artifact: Artifact,
    changes: dict[str, Any],
    *,
    actor: User | None,
    origin: Origin = Origin.human,
    propagate: bool = True,
    proposal_id: uuid.UUID | None = None,
    base_version: int | None = None,
) -> UpdateResult:
    """Zmiana treści → nowa wersja + oznaczenie zależnych artefaktów do przeglądu. Metadane → bez wersji.

    Każda zmiana trafia do historii z wartościami „było → jest”. `base_version` to wersja, od której zaczęto
    edycję (ADR-37): gdy ktoś w międzyczasie zapisał nowszą, zmiana treści jest odrzucana (409), zamiast po cichu
    cofać cudze poprawki. Zmiana treści zatwierdzonej storki cofa ją do weryfikacji (ADR-36).
    """
    note = changes.pop("change_note", None)
    if "body" in changes:
        changes["body"] = sanitize_html(changes["body"])
    if base_version is not None and any(f in changes for f in CONTENT_FIELDS):
        # Blokada wiersza: dwa równoczesne zapisy tej samej storki nie przejdą obok siebie.
        latest = session.scalar(select(Artifact.current_version).where(Artifact.id == artifact.id).with_for_update())
        if latest is not None and latest != base_version:
            raise HTTPException(
                status.HTTP_409_CONFLICT,
                f"Ktoś zapisał w międzyczasie nowszą wersję {artifact.key} (wersja {latest}, edycję zaczęto od "
                f"wersji {base_version}). Twoje zmiany nie zostały zapisane — porównaj je z nowszą wersją "
                "albo świadomie ją nadpisz.",
            )
    cur = current_version(session, artifact)
    content = {f: changes[f] for f in CONTENT_FIELDS if f in changes and changes[f] != getattr(cur, f)}

    diff: list[dict[str, Any]] = []
    for field in ("title", "body"):
        if field in content:
            diff.append(
                {
                    "field": field,
                    "label": FIELD_LABELS[field],
                    "before": _display(session, field, getattr(cur, field)),
                    "after": _display(session, field, content[field]),
                }
            )
    if "attributes" in content:
        old, new = cur.attributes or {}, content["attributes"] or {}
        for key in sorted(set(old) | set(new)):
            if old.get(key) != new.get(key):
                diff.append(
                    {
                        "field": f"attributes.{key}",
                        "label": ATTRIBUTE_LABELS.get(key, key),
                        "before": old.get(key),
                        "after": new.get(key),
                    }
                )

    meta_diff: list[dict[str, Any]] = []
    for field in META_FIELDS:
        if field in changes and changes[field] != getattr(artifact, field):
            if field == "step_id":
                _check_step(session, artifact.project_id, changes[field])
            meta_diff.append(
                {
                    "field": field,
                    "label": FIELD_LABELS[field],
                    "before": _display(session, field, getattr(artifact, field)),
                    "after": _display(session, field, changes[field]),
                }
            )
            setattr(artifact, field, changes[field])

    flagged: list[Artifact] = []
    if content:
        artifact.current_version += 1
        new_version = ArtifactVersion(
            artifact_id=artifact.id,
            version=artifact.current_version,
            title=content.get("title", cur.title),
            body=content.get("body", cur.body),
            attributes=content.get("attributes", cur.attributes),
            origin=origin,
            change_note=note,
            created_by=actor.id if actor else None,
            proposal_id=proposal_id,
        )
        artifact.title = new_version.title
        session.add(new_version)
        session.flush()
        audit.record(
            session,
            workspace_id=artifact.workspace_id,
            actor=actor,
            actor_type=origin,
            action="artifact.updated",
            entity_type="artifact",
            entity_id=artifact.id,
            summary=f"Zmieniono {artifact.key} (wersja {artifact.current_version}): {_describe(diff)}"
            + (f" — „{note}”" if note else ""),
            data={"version": artifact.current_version, "changes": diff, "note": note},
        )
        if propagate:
            flagged = propagate_change(session, artifact, actor=actor)
        if artifact.type == ArtifactType.story and artifact.status == ArtifactStatus.approved:
            _return_to_review(session, artifact, actor=actor, origin=origin)
    if meta_diff:
        audit.record(
            session,
            workspace_id=artifact.workspace_id,
            actor=actor,
            actor_type=origin,
            action="artifact.metadata_changed",
            entity_type="artifact",
            entity_id=artifact.id,
            summary=f"Zmieniono {artifact.key}: {_describe(meta_diff)}",
            data={"changes": meta_diff},
        )
    return UpdateResult(artifact=artifact, new_version=bool(content), flagged=flagged)


def _return_to_review(session: Session, artifact: Artifact, *, actor: User | None, origin: Origin) -> None:
    """ADR-36: zatwierdzona storka ze zmienioną treścią wraca do weryfikacji — zatwierdzenie dotyczyło innej treści.

    Storka przekazana do realizacji zostaje w swoim statusie (zmiana idzie do Jiry przez kolejkę integracji).
    """
    before = STATUS_LABEL_PL[artifact.status.value]
    artifact.status = ArtifactStatus.in_review
    after = STATUS_LABEL_PL[artifact.status.value]
    audit.record(
        session,
        workspace_id=artifact.workspace_id,
        actor=actor,
        actor_type=origin,
        action="artifact.status_changed",
        entity_type="artifact",
        entity_id=artifact.id,
        summary=f"Zmieniono status {artifact.key}: {before} → {after} — zmieniono treść zatwierdzonej storki "
        f"(wersja {artifact.current_version}), zatwierdzenie trzeba powtórzyć",
        data={
            "changes": [{"field": "status", "label": "status", "before": before, "after": after}],
            "from": ArtifactStatus.approved.value,
            "to": ArtifactStatus.in_review.value,
            "reason": "content_changed",
        },
    )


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
            summary=f"Zmiana {changed.key}: do aktualizacji {', '.join(a.key for a in flagged)}",
            data={
                "trigger": changed.key,
                "trigger_version": changed.current_version,
                "flagged": [a.key for a in flagged],
                "flagged_ids": [str(a.id) for a in flagged],
                "by": str(actor.id) if actor else None,
            },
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
        data={"source_id": str(source.id), "target_id": str(target.id), "type": type.value},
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


# Jakim powiązaniem storka korzysta z elementu biblioteki danego typu.
LINK_FOR_TYPE = {
    ArtifactType.rule: RelationType.applies,
    ArtifactType.term: RelationType.uses_term,
    ArtifactType.component: RelationType.touches,
    ArtifactType.nfr: RelationType.constrained_by,
    ArtifactType.data_object: RelationType.consumes,
}


def link_stories(session: Session, element: Artifact, story_ids: list[uuid.UUID], *, actor: User) -> None:
    """Powiązuje wskazane storki z nowym elementem biblioteki (storka zależy od elementu)."""
    if not story_ids:
        return
    if element.type == ArtifactType.story:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "Storki wiąże się z elementami biblioteki.")
    stories = session.scalars(select(Artifact).where(Artifact.id.in_(set(story_ids)))).all()
    if len(stories) != len(set(story_ids)) or any(
        s.type != ArtifactType.story or s.workspace_id != element.workspace_id for s in stories
    ):
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "Wskazane storki nie istnieją w tej przestrzeni.")
    rel_type = LINK_FOR_TYPE.get(element.type, RelationType.depends_on)
    for story in sorted(stories, key=lambda s: s.key):
        create_relation(session, actor=actor, type=rel_type, source=story, target=element)


def extract_rule(
    session: Session,
    story: Artifact,
    *,
    actor: User,
    criterion_index: int,
    key: str,
    title: str | None,
    category: str | None,
    workspace_level: bool,
) -> Artifact:
    """Punkt kryteriów akceptacji → osobna reguła powiązana ze storką (jedno źródło prawdy dla wielu storek).

    Storka dostaje nową wersję z odnośnikiem do reguły; zależnych storek nie oznaczamy do przeglądu,
    bo sens wymagania się nie zmienia.
    """
    cur = current_version(session, story)
    criteria = list((cur.attributes or {}).get("acceptance_criteria") or [])
    if not 0 <= criterion_index < len(criteria):
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "Nie ma takiego punktu kryteriów akceptacji.")
    text_ = str(criteria[criterion_index])
    rule = create_artifact(
        session,
        actor=actor,
        workspace_id=story.workspace_id,
        project_id=None if workspace_level else story.project_id,
        type=ArtifactType.rule,
        key=key,
        title=title or text_,
        body=text_,
        category=category,
        owner_id=story.owner_id,
        change_note=f"Wyodrębniono z {story.key}",
    )
    criteria[criterion_index] = f"{text_} (reguła {key})"
    update_artifact(
        session,
        story,
        {
            "attributes": {**(cur.attributes or {}), "acceptance_criteria": criteria},
            "change_note": f"Wyodrębniono regułę {key}",
        },
        actor=actor,
        propagate=False,
    )
    create_relation(session, actor=actor, type=RelationType.applies, source=story, target=rule)
    return rule


def add_note(session: Session, artifact: Artifact, *, actor: User, text_: str):
    from app.models import ArtifactNote

    note = ArtifactNote(artifact_id=artifact.id, author_id=actor.id, text=text_)
    session.add(note)
    session.flush()
    preview = text_ if len(text_) <= 80 else text_[:80] + "…"
    audit.record(
        session,
        workspace_id=artifact.workspace_id,
        actor=actor,
        action="note.added",
        entity_type="artifact",
        entity_id=artifact.id,
        summary=f"Notatka do {artifact.key}: {preview}",
        data={"full_text": text_},
    )
    return note


def set_scope(session: Session, artifact: Artifact, project: Project | None, *, actor: User) -> Artifact:
    """Zakres elementu biblioteki: projekt albo cała przestrzeń (ADR-32, Z16-8). Bez nowej wersji — jak status.

    Uprawnienia sprawdza trasa (lider zespołu projektu, do którego element należy albo do którego trafia); tu — reguły
    modelu: tylko elementy biblioteki, projekt z tej samej przestrzeni, zawężenie tylko bez powiązań z innymi
    projektami (inaczej element zniknąłby z ich storek)."""
    if artifact.type in (ArtifactType.story, ArtifactType.question):
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "Zakres zmienia się tylko elementom biblioteki.")
    target_id = project.id if project else None
    if artifact.project_id == target_id:
        return artifact
    if project is not None:
        if project.workspace_id != artifact.workspace_id:
            raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "Projekt należy do innej przestrzeni.")
        if artifact.project_id is not None:
            raise HTTPException(
                status.HTTP_409_CONFLICT,
                "Element należy do innego projektu — najpierw udostępnij go całej przestrzeni.",
            )
        other = [r for r in _relations_of(session, artifact) if r.project_id not in (None, project.id)]
        if other:
            keys = sorted(
                {k for k in session.scalars(select(Project.key).where(Project.id.in_({r.project_id for r in other})))}
            )
            raise HTTPException(
                status.HTTP_409_CONFLICT,
                f"Z elementu korzystają elementy innych projektów ({len(other)}: {', '.join(keys)}) — "
                "zawężenie zabrałoby je tamtym storkom. Najpierw usuń te powiązania.",
            )
    before = session.get(Project, artifact.project_id) if artifact.project_id else None
    # Element wspólny nie ma kroku procesu (krok należy do procesu jednego projektu).
    dropped_step = artifact.step_id if project is None else None
    if dropped_step:
        artifact.step_id = None
    artifact.project_id = target_id
    session.flush()
    audit.record(
        session,
        workspace_id=artifact.workspace_id,
        actor=actor,
        action="artifact.scope_changed",
        entity_type="artifact",
        entity_id=artifact.id,
        summary=f"{artifact.key}: zakres {_scope_label(before)} → {_scope_label(project)}"
        + (" (bez przypięcia do kroku procesu)" if dropped_step else ""),
        data={
            "from_project_id": str(before.id) if before else None,
            "project_id": str(target_id) if target_id else None,
        },
    )
    return artifact


def _relations_of(session: Session, artifact: Artifact) -> list[Artifact]:
    """Elementy powiązane z danym (w obie strony)."""
    ids = set(session.scalars(select(Relation.source_id).where(Relation.target_id == artifact.id))) | set(
        session.scalars(select(Relation.target_id).where(Relation.source_id == artifact.id))
    )
    return list(session.scalars(select(Artifact).where(Artifact.id.in_(ids)))) if ids else []


def _scope_label(project: Project | None) -> str:
    return f"projekt {project.key}" if project else "cała przestrzeń"


def scope_blockers(session: Session, artifact: Artifact, project: Project) -> list[str]:
    """Klucze projektów, których elementy korzystają z elementu — blokują zawężenie do `project`."""
    projects = {r.project_id for r in _relations_of(session, artifact) if r.project_id not in (None, project.id)}
    return sorted(session.scalars(select(Project.key).where(Project.id.in_(projects)))) if projects else []
