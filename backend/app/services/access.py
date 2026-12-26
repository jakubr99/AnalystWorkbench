"""Dostęp per projekt (ADR-32): rola osoby w projekcie wynika z jej roli w zespole projektu.

Przestrzeń (`memberships`) daje dostęp tylko do elementów wspólnych; treść projektu widzą członkowie jego zespołu.
"""

import uuid
from dataclasses import dataclass

from sqlalchemy import String, cast, false, func, not_, or_, select
from sqlalchemy.orm import Session

from app.models import (
    AiOperation,
    Artifact,
    AuditEvent,
    DeletedObject,
    Process,
    ProcessStep,
    Project,
    Proposal,
    Relation,
    Role,
    Source,
    Sprint,
    TeamMember,
    User,
)
from app.schemas import ArtifactSummary


@dataclass(frozen=True)
class Access:
    """Skuteczna rola osoby: w projekcie (rola w zespole projektu) albo w przestrzeni (elementy wspólne) — ADR-32."""

    workspace_id: uuid.UUID
    user_id: uuid.UUID
    role: Role
    project_id: uuid.UUID | None = None


def project_role(session: Session, user: User, project: Project | None) -> Role | None:
    """Rola w projekcie = rola w zespole projektu (ADR-32); brak zespołu lub członkostwa → None."""
    if project is None or project.team_id is None:
        return None
    m = session.get(TeamMember, (project.team_id, user.id))
    return m.role if m is not None else None


def accessible_project_ids(session: Session, user: User, workspace_id: uuid.UUID) -> set[uuid.UUID]:
    """Projekty przestrzeni, do których osoba ma dostęp — należy do ich zespołu (ADR-32)."""
    return set(
        session.scalars(
            select(Project.id)
            .join(TeamMember, TeamMember.team_id == Project.team_id)
            .where(Project.workspace_id == workspace_id, TeamMember.user_id == user.id)
        )
    )


class Visibility:
    """Co osoba widzi z elementów spoza swoich projektów (ADR-32, Z16-6).

    Element projektu, do którego osoba nie należy, pokazujemy bez klucza i tytułu (tytuł storki to już treść), z typem
    i kluczem projektu — żeby było widać, że zmiana elementu wspólnego dotknie inne projekty."""

    def __init__(self, session: Session, user: User):
        self.session, self.user = session, user
        self._allowed: dict[uuid.UUID, set[uuid.UUID]] = {}
        self._keys: dict[uuid.UUID, str] = {}

    def can_see(self, artifact) -> bool:
        if artifact.project_id is None:
            return True
        allowed = self._allowed.get(artifact.workspace_id)
        if allowed is None:
            allowed = self._allowed[artifact.workspace_id] = accessible_project_ids(
                self.session, self.user, artifact.workspace_id
            )
        return artifact.project_id in allowed

    def summary(self, artifact, cls=None):
        cls = cls or ArtifactSummary
        out = cls.model_validate(artifact)
        if self.can_see(artifact):
            return out
        if artifact.project_id not in self._keys:
            self._keys[artifact.project_id] = self.session.scalar(
                select(Project.key).where(Project.id == artifact.project_id)
            )
        hidden = {"title": "", "restricted": True, "project_key": self._keys[artifact.project_id]}
        if "step_id" in type(out).model_fields:
            hidden["step_id"] = None
        return out.model_copy(update=hidden)


def hidden_project_ids(session: Session, user: User, workspace_id: uuid.UUID) -> set[uuid.UUID]:
    """Projekty przestrzeni, do których osoba nie należy (ADR-32)."""
    every = set(session.scalars(select(Project.id).where(Project.workspace_id == workspace_id)))
    return every - accessible_project_ids(session, user, workspace_id)


def _hidden_deleted(session: Session, user: User, workspace_id: uuid.UUID):
    """Identyfikatory usuniętych obiektów z projektów, do których osoba nie należy (ADR-35). Projektu usuniętego
    w całości nie widzi już nikt — ślad usunięcia ogląda administrator w panelu Struktura."""
    return select(cast(DeletedObject.object_id, String)).where(
        DeletedObject.workspace_id == workspace_id,
        DeletedObject.project_id.not_in(accessible_project_ids(session, user, workspace_id)),
    )


def audit_visible_clause(session: Session, user: User, workspace_id: uuid.UUID):
    """Warunek SQL ukrywający w historii wpisy o projektach, do których osoba nie należy (ADR-32); None — bez filtra.

    Dziennik audytu nie ma kolumny projektu, więc projekt wynika z encji wpisu (artefakt, proces, krok, źródło,
    propozycja, sprint, operacja AI, powiązanie — po elemencie, który zależy) albo z `data.project_id`; dla obiektów
    trwale usuniętych — z `deleted_objects` (ADR-35)."""
    hidden = hidden_project_ids(session, user, workspace_id)
    deleted = _hidden_deleted(session, user, workspace_id)
    if not hidden and session.scalar(deleted.limit(1)) is None:
        return None
    return not_(audit_of_projects(hidden, deleted))


def audit_project_clause(session: Session, workspace_id: uuid.UUID, project_id: uuid.UUID):
    """Historia tylko z jednego projektu: bez wpisów o pozostałych projektach przestrzeni. Wpisy o elementach wspólnych
    przestrzeni (biblioteka bez projektu, zespoły, szablony) zostają — dotyczą też tego projektu."""
    others = set(session.scalars(select(Project.id).where(Project.workspace_id == workspace_id))) - {project_id}
    deleted = select(cast(DeletedObject.object_id, String)).where(
        DeletedObject.workspace_id == workspace_id, DeletedObject.project_id != project_id
    )
    return not_(audit_of_projects(others, deleted))


def audit_of_projects(projects: set[uuid.UUID], deleted):
    """Warunek SQL: wpis dotyczy któregoś z projektów `projects` (albo obiektu usuniętego z listy `deleted`)."""

    def by(entity_type: str, stmt):
        return (AuditEvent.entity_type == entity_type) & AuditEvent.entity_id.in_(
            select(cast(stmt.subquery().c[0], String))
        )

    hidden = projects
    hidden_artifacts = select(Artifact.id).where(Artifact.project_id.in_(hidden))
    conditions = [
        (AuditEvent.entity_type == "project") & AuditEvent.entity_id.in_([str(i) for i in hidden]),
        AuditEvent.data["project_id"].astext.in_([str(i) for i in hidden]),
        by("artifact", hidden_artifacts),
        by("relation", select(Relation.id).where(Relation.source_id.in_(hidden_artifacts))),
        # powiązanie mogło już zniknąć (relation.deleted) — końce są w `data`
        AuditEvent.data["source_id"].astext.in_(select(cast(hidden_artifacts.subquery().c[0], String))),
        AuditEvent.data["target_id"].astext.in_(select(cast(hidden_artifacts.subquery().c[0], String))),
        by("process", select(Process.id).where(Process.project_id.in_(hidden))),
        by(
            "step",
            select(ProcessStep.id)
            .join(Process, Process.id == ProcessStep.process_id)
            .where(Process.project_id.in_(hidden)),
        ),
        by("source", select(Source.id).where(Source.project_id.in_(hidden))),
        by("proposal", select(Proposal.id).where(Proposal.project_id.in_(hidden))),
        by("sprint", select(Sprint.id).where(Sprint.project_id.in_(hidden))),
        by("ai_operation", select(AiOperation.id).where(AiOperation.project_id.in_(hidden))),
        AuditEvent.entity_id.in_(deleted),
        *[AuditEvent.data[k].astext.in_(deleted) for k in ("project_id", "source_id", "target_id")],
    ]
    # coalesce: brak klucza `project_id` albo pusty `entity_id` daje w SQL NULL, a NOT NULL odrzuciłby wpis.
    return or_(*[func.coalesce(c, false()) for c in conditions])


def mask_flagged(session: Session, user: User, workspace_id: uuid.UUID, items: list) -> list:
    """Wpis „do aktualizacji” po zmianie elementu wspólnego wymienia storki wielu projektów — klucze z projektów bez
    dostępu zastępujemy ich liczbą (ADR-32). `items` — wpisy `AuditOut`."""
    hidden = hidden_project_ids(session, user, workspace_id)
    hidden_ids = set(session.scalars(_hidden_deleted(session, user, workspace_id)))
    if not hidden and not hidden_ids:
        return items
    hidden_ids |= {str(i) for i in session.scalars(select(Artifact.id).where(Artifact.project_id.in_(hidden)))}
    out = []
    for item in items:
        ids = item.data.get("flagged_ids") or [] if item.action == "freshness.flagged" else []
        if not any(i in hidden_ids for i in ids):
            out.append(item)
            continue
        keys = item.data.get("flagged") or []
        shown = [k for k, i in zip(keys, ids, strict=False) if i not in hidden_ids]
        others = len(ids) - len(shown)
        tail = f"{others} w projektach bez dostępu" if others else ""
        listed = ", ".join([*shown, tail] if tail else shown)
        data = {
            **item.data,
            "flagged": shown,
            "flagged_ids": [i for i in ids if i not in hidden_ids],
            "flagged_hidden": others,
        }
        data.pop("full_text", None)
        out.append(
            item.model_copy(
                update={"summary": f"Zmiana {item.data.get('trigger', '')}: do aktualizacji {listed}", "data": data}
            )
        )
    return out
