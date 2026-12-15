"""Schematy wejścia/wyjścia API (Pydantic)."""

import uuid
from datetime import datetime
from typing import Annotated, Any, Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field, StringConstraints

from app.models import (
    ArtifactStatus,
    ArtifactType,
    IntegrationSystem,
    LinkDirection,
    Origin,
    QuestionEntryKind,
    QuestionStatus,
    RelationStatus,
    RelationType,
    Role,
    SyncStatus,
)


class ORM(BaseModel):
    model_config = ConfigDict(from_attributes=True)


# ---------------------------------------------------------------- organizacja


class UserOut(ORM):
    id: uuid.UUID
    email: str
    display_name: str
    is_admin: bool = False


class DevUserOut(UserOut):
    """Użytkownik w przełączniku trybu dev; `has_access` = należy do zespołu z aktywną przestrzenią lub jest adminem."""

    has_access: bool = True


class WorkspaceCreate(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    slug: str = Field(min_length=2, max_length=80, pattern=r"^[a-z0-9][a-z0-9-]*$")


class WorkspaceUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=200)
    archived: bool | None = Field(default=None, description="Wycofanie przestrzeni — tylko bez aktywnych projektów")


class WorkspaceOut(ORM):
    id: uuid.UUID
    name: str
    slug: str
    created_at: datetime
    role: Role | None = None


class MeOut(BaseModel):
    user: UserOut
    workspaces: list[WorkspaceOut]


class PersonRef(BaseModel):
    """Osoba z katalogu (`user_id`) albo spoza niego (`email`, opcjonalnie imię i nazwisko)."""

    user_id: uuid.UUID | None = None
    email: EmailStr | None = None
    display_name: str | None = Field(default=None, max_length=200)


class MemberAdd(PersonRef):
    role: Role


class MemberOut(ORM):
    user: UserOut
    role: Role


# ---------------------------------------------------------------- zespoły (ADR-18)


class TeamCreate(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    leader: PersonRef = Field(description="Lider zespołu — ustala jego skład")


class TeamUpdate(BaseModel):
    name: str = Field(min_length=1, max_length=200)


class TeamRef(ORM):
    id: uuid.UUID
    name: str


class TeamProjectOut(BaseModel):
    id: uuid.UUID
    key: str
    name: str
    archived: bool
    workspace_id: uuid.UUID
    workspace_name: str


class TeamOut(BaseModel):
    id: uuid.UUID
    name: str
    created_at: datetime
    members: list[MemberOut]
    projects: list[TeamProjectOut]
    role: Role | None = Field(default=None, description="Rola bieżącego użytkownika w zespole")


# ---------------------------------------------------------------- projekty i procesy


class ProjectCreate(BaseModel):
    key: str = Field(min_length=2, max_length=20, pattern=r"^[A-Z][A-Z0-9_]*$")
    name: str = Field(min_length=1, max_length=200)
    description: str | None = None
    team_id: uuid.UUID | None = None


class ProjectUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=200)
    description: str | None = None
    archived: bool | None = Field(default=None, description="Wycofanie projektu — tylko bez aktywnych procesów")
    team_id: uuid.UUID | None = Field(default=None, description="Zespół projektu; null = bez zespołu")


class ProjectOut(ORM):
    id: uuid.UUID
    workspace_id: uuid.UUID
    key: str
    name: str
    description: str | None
    archived: bool
    team: TeamRef | None = None
    created_at: datetime


class StepIn(BaseModel):
    code: str = Field(min_length=1, max_length=20)
    name: str = Field(min_length=1, max_length=200)


class StepCreate(StepIn):
    position: int | None = Field(default=None, ge=0)


class StepUpdate(BaseModel):
    code: str | None = Field(default=None, min_length=1, max_length=20)
    name: str | None = Field(default=None, min_length=1, max_length=200)
    position: int | None = Field(default=None, ge=0)


class StepOut(ORM):
    id: uuid.UUID
    code: str
    name: str
    position: int


class ProcessCreate(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    description: str | None = None
    steps: list[StepIn] = []


class ProcessOut(ORM):
    id: uuid.UUID
    project_id: uuid.UUID
    name: str
    description: str | None
    lead: UserOut | None
    archived: bool = False
    created_at: datetime
    steps: list[StepOut]


class ProcessLeadSet(BaseModel):
    """Lider procesu — członek zespołu projektu; `user_id` puste = proces bez lidera."""

    user_id: uuid.UUID | None = None


class ProcessUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=200)
    description: str | None = None
    archived: bool | None = Field(default=None, description="Wycofanie procesu (administrator); treść zostaje")


class AdminProjectOut(ProjectOut):
    processes: list[ProcessOut] = []


class AdminWorkspaceOut(BaseModel):
    """Widok administratora: struktura przestrzeni bez treści (storek, biblioteki)."""

    id: uuid.UUID
    name: str
    slug: str
    archived: bool
    owners: list[UserOut]
    member_count: int
    projects: list[AdminProjectOut]


# ---------------------------------------------------------------- artefakty


# Klucz trafia do adresów, historii i tekstów powiązań: litery, cyfry, „-”, „_”, „.”; spacje na brzegach są obcinane.
ArtifactKey = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=40, pattern=r"^[A-Za-z0-9][A-Za-z0-9._-]*$")
]


class ArtifactCreate(BaseModel):
    type: ArtifactType
    key: ArtifactKey
    title: str = Field(min_length=1, max_length=500)
    body: str | None = None
    attributes: dict[str, Any] = {}
    status: ArtifactStatus | None = None  # domyślnie: storka — szkic, element biblioteki — obowiązuje
    step_id: uuid.UUID | None = None
    owner_id: uuid.UUID | None = None
    source_system: str | None = Field(default=None, max_length=40)
    external_id: str | None = Field(default=None, max_length=200)
    change_note: str | None = Field(default=None, max_length=500)
    category: str | None = Field(default=None, max_length=80)
    link_story_ids: list[uuid.UUID] = Field(
        default=[], max_length=50, description="Storki, które mają od razu korzystać z nowego elementu biblioteki"
    )


class ArtifactUpdate(BaseModel):
    """Zmiana treści (title, body, attributes) tworzy nową wersję; metadane nie tworzą wersji.

    Status zmienia się wyłącznie przez przepływ pracy: POST /artifacts/{id}/status.
    """

    model_config = ConfigDict(extra="forbid")

    title: str | None = Field(default=None, min_length=1, max_length=500)
    body: str | None = None
    attributes: dict[str, Any] | None = None
    step_id: uuid.UUID | None = None
    owner_id: uuid.UUID | None = None
    category: str | None = Field(default=None, max_length=80)
    change_note: str | None = Field(default=None, max_length=500)


class ArtifactSummary(ORM):
    id: uuid.UUID
    type: ArtifactType
    key: str
    title: str
    status: ArtifactStatus
    current_version: int
    review_required: bool


class ArtifactOut(ArtifactSummary):
    workspace_id: uuid.UUID
    project_id: uuid.UUID | None
    owner_id: uuid.UUID | None
    step_id: uuid.UUID | None
    source_system: str | None
    external_id: str | None
    category: str | None
    created_at: datetime
    updated_at: datetime
    # Ile artefaktów zależy od tego (np. ile storek stosuje regułę) — pokazywane w bibliotece projektu.
    used_by_count: int = 0
    # Niezamknięte pytania do biznesu (otwarte, zadane, odpowiedziane) — tylko storki.
    open_questions: int = 0
    body: str | None = None
    attributes: dict[str, Any] = {}
    # Wypełniane tylko w odpowiedzi na zmianę: artefakty, które ta zmiana oznaczyła „do przeglądu”.
    flagged_for_review: list[ArtifactSummary] = []


class VersionOut(ORM):
    version: int
    title: str
    body: str | None
    attributes: dict[str, Any]
    origin: Origin
    change_note: str | None
    created_by: uuid.UUID | None
    created_at: datetime


class NoteCreate(BaseModel):
    text: str = Field(min_length=1, max_length=5000)


class NoteOut(ORM):
    id: uuid.UUID
    text: str
    author_id: uuid.UUID | None
    author_name: str | None = None
    created_at: datetime


class ExtractRuleIn(BaseModel):
    """Wyodrębnienie punktu kryteriów akceptacji jako osobnej, współdzielonej reguły."""

    criterion_index: int = Field(ge=0)
    key: ArtifactKey
    title: str | None = Field(default=None, max_length=500)
    category: str | None = Field(default=None, max_length=80)
    workspace_level: bool = False


class StatusChange(BaseModel):
    status: ArtifactStatus
    comment: str | None = Field(default=None, max_length=500)


class StatusOptionOut(BaseModel):
    status: ArtifactStatus
    label: str
    allowed: bool
    reason: str | None = None


class QuestionCreate(BaseModel):
    text: str = Field(min_length=1, max_length=5000)
    addressees: list[str] = Field(default=[], max_length=10)
    priority: Literal["krytyczny", "wysoki", "sredni", "niski"] = "sredni"


class QuestionUpdate(BaseModel):
    text: str | None = Field(default=None, min_length=1, max_length=5000)
    addressees: list[str] | None = Field(default=None, max_length=10)
    priority: Literal["krytyczny", "wysoki", "sredni", "niski"] | None = None
    status: QuestionStatus | None = None


class QuestionEntryCreate(BaseModel):
    kind: QuestionEntryKind
    text: str = Field(min_length=1, max_length=5000)


class QuestionEntryOut(ORM):
    id: uuid.UUID
    kind: QuestionEntryKind
    text: str
    author_id: uuid.UUID | None
    author_name: str | None = None
    created_at: datetime


class QuestionOut(ORM):
    id: uuid.UUID
    artifact_id: uuid.UUID
    number: int
    text: str
    addressees: list[str]
    priority: str
    status: QuestionStatus
    created_by: uuid.UUID | None
    created_at: datetime
    updated_at: datetime
    entries: list[QuestionEntryOut] = []


class ProjectQuestionOut(QuestionOut):
    """Pytanie w widoku zbiorczym projektu — z informacją, której storki dotyczy."""

    story: ArtifactSummary


class FileOut(BaseModel):
    id: uuid.UUID
    url: str
    filename: str
    content_type: str
    size: int


class ReviewIn(BaseModel):
    note: str | None = Field(default=None, max_length=500)


# ---------------------------------------------------------------- relacje i wpływ


class RelationCreate(BaseModel):
    type: RelationType
    source_id: uuid.UUID
    target_id: uuid.UUID


class RelationOut(ORM):
    id: uuid.UUID
    type: RelationType
    source_id: uuid.UUID
    target_id: uuid.UUID
    target_version_at_link: int
    status: RelationStatus
    origin: Origin
    created_at: datetime


class RelationDetailOut(RelationOut):
    """Relacja z podsumowaniem obu końców — do wyświetlania bez dodatkowych zapytań."""

    source: ArtifactSummary
    target: ArtifactSummary


class ImpactItem(BaseModel):
    artifact: ArtifactSummary
    depth: int


class ImpactOut(BaseModel):
    root: ArtifactSummary
    max_depth: int
    impacted: list[ImpactItem]


# ---------------------------------------------------------------- audyt


class AuditOut(ORM):
    id: int
    occurred_at: datetime
    actor_id: uuid.UUID | None
    actor_type: Origin
    action: str
    entity_type: str
    entity_id: str | None
    summary: str
    data: dict[str, Any]
    actor_name: str | None = None


class SystemInfo(BaseModel):
    name: str
    version: str
    environment: str
    commit: str | None
    started_at: datetime


class AuthInfo(BaseModel):
    mode: str
    dev_user_email: str | None = None


# ---------------------------------------------------------------- graf i powtórzenia (iteracja 4)


class GraphNode(ArtifactSummary):
    project_id: uuid.UUID | None
    step_id: uuid.UUID | None


class GraphEdge(ORM):
    id: uuid.UUID
    type: RelationType
    source_id: uuid.UUID
    target_id: uuid.UUID
    status: RelationStatus


class GraphOut(BaseModel):
    root_id: uuid.UUID | None = None
    nodes: list[GraphNode]
    edges: list[GraphEdge]


class ReuseOccurrence(BaseModel):
    story: ArtifactSummary
    index: int = Field(description="Numer punktu kryteriów akceptacji (od 0)")
    text: str


class ReuseCandidateOut(BaseModel):
    kind: Literal["repeated", "library_match", "missing_link"]
    fingerprint: str = Field(description="Odcisk sugestii — do odrzucenia („nie sugeruj więcej”)")
    text: str
    occurrences: list[ReuseOccurrence]
    library: ArtifactSummary | None = None
    linked: bool = False
    value_conflict: list[str] = []
    suggested_relation: RelationType | None = None


class ReuseDismiss(BaseModel):
    fingerprint: str = Field(min_length=64, max_length=64)
    reason: str | None = Field(default=None, max_length=1000)


class ReuseDismissalOut(ORM):
    id: uuid.UUID
    kind: str
    summary: str
    reason: str | None
    dismissed_by: uuid.UUID | None
    dismissed_by_name: str | None = None
    created_at: datetime


# ---------------------------------------------------------------- integracje (ADR-21)


class IntegrationSystemOut(BaseModel):
    system: IntegrationSystem
    label: str
    simulated: bool
    available: bool
    can_write: bool
    base_url: str | None = None
    latency_ms: int | None = None


class IntegrationsOverview(BaseModel):
    mode: Literal["mock", "off"]
    systems: list[IntegrationSystemOut]


class ExternalLinkRef(BaseModel):
    """Element AWB powiązany z elementem systemu — pokazywany na liście zgłoszeń/stron."""

    link_id: uuid.UUID
    subject_label: str
    artifact: ArtifactSummary | None = None


class ExternalItemOut(BaseModel):
    system: IntegrationSystem
    external_id: str
    kind: str
    title: str
    url: str | None
    revision: int
    updated_at: str | None = None
    status: str | None = None
    fields: dict[str, Any] = {}
    description: str | None = None
    acceptance_criteria: list[str] = []
    body_html: str | None = None
    detail: dict[str, Any] = {}
    linked: ExternalLinkRef | None = None


class SyncDiffOut(BaseModel):
    field: str
    label: str
    awb: Any
    remote: Any
    # Dla stron (treść HTML): oczyszczony HTML po obu stronach, żeby tabele, nagłówki i listy dało się pokazać.
    awb_html: str | None = None
    remote_html: str | None = None


class ExternalLinkOut(BaseModel):
    id: uuid.UUID
    project_id: uuid.UUID
    system: IntegrationSystem
    external_id: str
    external_url: str | None
    external_kind: str
    subject_type: Literal["artifact", "question_register", "process_spec"]
    subject_label: str
    artifact: ArtifactSummary | None = None
    process_id: uuid.UUID | None = None
    direction: LinkDirection
    simulated: bool
    sync_status: SyncStatus
    message: str | None = None
    remote_title: str | None = None
    # Stan realizacji po stronie systemu (status, sprint, osoba) — tylko do podglądu (ADR-13).
    remote_status: str | None = None
    remote_fields: dict[str, Any] = {}
    diff: list[SyncDiffOut] = []
    last_synced_at: datetime


class IntegrationImport(BaseModel):
    """Import elementu: zgłoszenie z Jiry → storka (krok procesu), strona z Confluence → element biblioteki (typ)."""

    type: ArtifactType | None = None
    step_id: uuid.UUID | None = None


class IntegrationLinkCreate(BaseModel):
    artifact_id: uuid.UUID


class IntegrationSync(BaseModel):
    """`force` — nadpisz zmiany po drugiej stronie (po świadomej decyzji analityka)."""

    force: bool = False


class IntegrationPublish(BaseModel):
    subject: Literal["question_register", "process_spec"]
    process_id: uuid.UUID | None = None
    force: bool = False


class SimulationOutage(BaseModel):
    enabled: bool


class SimulationRemoteChange(BaseModel):
    external_id: str = Field(min_length=1, max_length=200)
