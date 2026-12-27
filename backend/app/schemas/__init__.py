"""Schematy wejścia/wyjścia API (Pydantic)."""

import uuid
from datetime import date, datetime
from typing import Annotated, Any, Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field, StringConstraints

from app.models import (
    AiOperationKind,
    AiOperationStatus,
    AiProviderSlot,
    AiTier,
    ArtifactStatus,
    ArtifactType,
    IntegrationSystem,
    LinkDirection,
    Origin,
    OutboxStatus,
    ProposalKind,
    ProposalOrigin,
    ProposalStatus,
    QuestionEntryKind,
    QuestionStatus,
    RelationStatus,
    RelationType,
    Role,
    SourceKind,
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


class ProcessLeadOut(UserOut):
    """Lider procesu; `is_active` = False oznacza dezaktywowane konto (liderem mógł zostać przed dezaktywacją)."""

    is_active: bool = True


class DevUserOut(UserOut):
    """Użytkownik w przełączniku trybu dev; `has_access` = należy do zespołu z aktywną przestrzenią lub jest adminem."""

    has_access: bool = True


class UserTeamOut(BaseModel):
    id: uuid.UUID
    name: str
    role: Role


class AdminUserOut(UserOut):
    """Użytkownik w panelu administratora (ADR-32): zespoły, stan konta, czy można go usunąć."""

    is_active: bool
    created_at: datetime
    teams: list[UserTeamOut] = []
    can_delete: bool = Field(default=False, description="Konto bez śladów pracy — można je usunąć zamiast dezaktywować")


class AdminUserCreate(BaseModel):
    email: EmailStr
    display_name: str = Field(min_length=1, max_length=200)
    is_admin: bool = False


class AdminUserUpdate(BaseModel):
    email: EmailStr | None = None
    display_name: str | None = Field(default=None, min_length=1, max_length=200)
    is_admin: bool | None = None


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
    my_role: Role | None = Field(
        default=None, description="Rola bieżącej osoby w projekcie = rola w jego zespole (ADR-32); null — spoza zespołu"
    )
    simulation: bool = Field(
        default=False,
        description="Projekt w trybie symulacji (ADR-34): Jira, Confluence, Teams i AI nie łączą się z prawdziwymi "
        "systemami",
    )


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
    lead: ProcessLeadOut | None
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


class DeletionCounts(BaseModel):
    """Co zniknie przy trwałym usunięciu (ADR-35) — same liczby, administrator nie widzi treści."""

    projects: int = 0
    processes: int = 0
    stories: int = 0
    library: int = Field(default=0, description="Elementy biblioteki, które znikną")
    questions: int = 0
    sources: int = 0
    sprints: int = 0
    pending_proposals: int = 0
    external_links: int = Field(default=0, description="Powiązania z Jirą i Confluence (elementy w systemach zostają)")
    unsent_jobs: int = Field(default=0, description="Zlecone, niewysłane zadania do Jiry i Confluence")
    outside_relations: int = Field(default=0, description="Elementy poza zakresem, które stracą powiązanie")


class DeletionPreview(BaseModel):
    kind: Literal["workspace", "project", "process"]
    id: uuid.UUID
    name: str = Field(description="Nazwa do przepisania w potwierdzeniu")
    counts: DeletionCounts
    blocked: str | None = Field(default=None, description="Powód, dla którego teraz nie można usunąć")


class DeletionEntry(BaseModel):
    """Ślad trwałego usunięcia z dziennika audytu — dla administratora."""

    id: int
    occurred_at: datetime
    actor_name: str | None
    summary: str


# ---------------------------------------------------------------- artefakty


# Klucz trafia do adresów, historii i tekstów powiązań: litery, cyfry, „-”, „_”, „.”; spacje na brzegach są obcinane.
ArtifactKey = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=40, pattern=r"^[A-Za-z0-9][A-Za-z0-9._-]*$")
]


class NextKeyOut(ORM):
    key: str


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
    ai_proposal_ids: list[uuid.UUID] | None = Field(
        default=None, max_length=100, description="Przyjęte w edytorze propozycje asystenta AI (pochodzenie, ADR-25)"
    )
    link_story_ids: list[uuid.UUID] = Field(
        default=[], max_length=50, description="Storki, które mają od razu korzystać z nowego elementu biblioteki"
    )
    sprint_id: uuid.UUID | None = Field(default=None, description="Sprint storki (pole planowania, ADR-27)")
    due_date: date | None = Field(default=None, description="Ręczny termin gotowości (ma pierwszeństwo przed sprintem)")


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
    base_version: int | None = Field(
        default=None,
        ge=1,
        description="Wersja, od której zaczęto edycję (ADR-37). Gdy ktoś zapisał nowszą, zmiana treści → 409.",
    )
    ai_proposal_ids: list[uuid.UUID] | None = Field(
        default=None, max_length=100, description="Przyjęte w edytorze propozycje asystenta AI (pochodzenie, ADR-25)"
    )
    # Pola planowania (ADR-27) — bez nowej wersji; null usuwa sprint / termin ręczny.
    sprint_id: uuid.UUID | None = None
    due_date: date | None = None


SprintState = Literal["undated", "planned", "active", "to_close", "overdue", "closed"]
DueState = Literal["ok", "due_soon", "overdue", "done_on_time", "done_late", "none"]


class SprintRef(BaseModel):
    """Sprint w skrócie — przy storce i w kafelkach pulpitu."""

    id: uuid.UUID
    number: int
    name: str
    starts_on: date | None
    ends_on: date | None
    state: SprintState


class ArtifactSummary(ORM):
    id: uuid.UUID
    type: ArtifactType
    key: str
    title: str
    status: ArtifactStatus
    current_version: int
    review_required: bool
    restricted: bool = Field(
        default=False,
        description="Element projektu, do którego osoba nie ma dostępu (ADR-32): klucz i tytuł są puste, "
        "widać tylko typ i projekt",
    )
    project_key: str | None = Field(default=None, description="Klucz projektu elementu niedostępnego (`restricted`)")


class JiraRef(BaseModel):
    """Zgłoszenie w Jirze powiązane ze storką, która ma własny klucz (ADR-39)."""

    key: str
    url: str | None
    simulated: bool = Field(description="Powiązanie z symulacji — adresu nie da się otworzyć")


class ArtifactOut(ArtifactSummary):
    workspace_id: uuid.UUID
    project_id: uuid.UUID | None
    owner_id: uuid.UUID | None
    step_id: uuid.UUID | None
    source_system: str | None
    external_id: str | None
    jira: JiraRef | None = None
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
    # Planowanie storki (ADR-27): sprint, termin ręczny i termin efektywny liczony przy odczycie (nie w bazie).
    sprint_id: uuid.UUID | None = None
    sprint: SprintRef | None = None
    due_date: date | None = None
    due: date | None = None
    due_source: Literal["sprint", "manual"] | None = None
    due_state: DueState = "none"
    due_days: int | None = Field(default=None, description="Dni robocze do terminu (ujemne — po terminie)")


class VersionOut(ORM):
    version: int
    title: str
    body: str | None
    attributes: dict[str, Any]
    origin: Origin
    change_note: str | None
    created_by: uuid.UUID | None
    created_at: datetime
    ai_operation_id: uuid.UUID | None = None  # wersja zapisana z pomocą asystenta AI (ADR-25)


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


class ScopeChange(BaseModel):
    project_id: uuid.UUID | None = Field(description="Projekt albo null — element wspólny dla całej przestrzeni")


class ScopeOption(BaseModel):
    """Możliwa zmiana zakresu elementu biblioteki (ADR-32) — z powodem, gdy niedostępna."""

    project_id: uuid.UUID | None
    label: str
    allowed: bool
    reason: str | None = None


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


class ChangeNoticeOut(BaseModel):
    """Komunikat o zmianie (iteracja 18) — tekst do skopiowania, liczony skryptem."""

    artifact_id: uuid.UUID
    subject: str
    text: str
    recipients: list[str]  # właściciele storek do przejrzenia
    stories: list[str]  # klucze storek i elementów do przejrzenia (tylko z dostępnych projektów)
    hidden_projects: dict[str, int]  # klucz projektu bez dostępu → liczba elementów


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
    """`mode` projektu: mock (symulacja), live (Atlassian Cloud, ADR-31), off (wyłączone)."""

    mode: Literal["mock", "off", "live"]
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


class SyncEventOut(BaseModel):
    """Synchronizacja z historii powiązania: kiedy, kto, w którą stronę i jaki zakres różnic przeniesiono."""

    occurred_at: datetime
    action: str
    label: str
    actor: str | None
    summary: str
    diff: list[SyncDiffOut] = []


class OutboxJobOut(BaseModel):
    """Zadanie wysyłki do systemu zewnętrznego (outbox, ADR-30)."""

    id: uuid.UUID
    project_id: uuid.UUID
    system: IntegrationSystem
    action: str
    subject_label: str
    artifact_id: uuid.UUID | None = None
    link_id: uuid.UUID | None = None
    status: OutboxStatus
    attempts: int
    max_attempts: int
    force: bool = False
    next_attempt_at: datetime | None = None
    last_attempt_at: datetime | None = None
    last_error: str | None = None
    sent_at: datetime | None = None
    result_external_id: str | None = None
    requested_by_name: str | None = None
    space: str | None = None
    parent_title: str | None = None
    created_at: datetime
    updated_at: datetime


class ExternalLinkOut(BaseModel):
    id: uuid.UUID
    project_id: uuid.UUID
    system: IntegrationSystem
    external_id: str
    external_url: str | None
    external_kind: str
    subject_type: Literal["artifact", "question_register", "process_spec", "collection"]
    subject_label: str
    # Zestawienie (ADR-30): rodzaj i artefakty; przestrzeń Confluence, gdy inna niż klucz projektu.
    subject_meta: dict[str, Any] | None = None
    container: str | None = None
    # Otwarte zadanie wysyłki tego powiązania (w kolejce, ponawianie, błąd).
    pending_job: OutboxJobOut | None = None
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
    # Historia synchronizacji (najnowsze najpierw) — zakres różnic zostaje dostępny także po synchronizacji.
    history: list[SyncEventOut] = []


class IntegrationLinkCreate(BaseModel):
    artifact_id: uuid.UUID


class IntegrationSync(BaseModel):
    """`force` — nadpisz zmiany po drugiej stronie (po świadomej decyzji analityka)."""

    force: bool = False


class PublicationIn(BaseModel):
    """Publikacja w Confluence przez kolejkę wysyłki (uwaga 122): co i gdzie. Puste miejsce = domyślne z ustawień."""

    subject: Literal["question_register", "process_spec", "collection"]
    process_id: uuid.UUID | None = None
    kind: Literal["stories", "library"] | None = None
    artifact_ids: list[uuid.UUID] = Field(default_factory=list, max_length=200)
    title: str | None = Field(default=None, max_length=255)
    space: str | None = Field(default=None, max_length=200)
    parent_id: str | None = Field(default=None, max_length=200)
    parent_title: str | None = Field(default=None, max_length=300)
    force: bool = False


class ConfluenceSpaceOut(BaseModel):
    key: str
    name: str


class ConfluencePageOut(BaseModel):
    id: str
    title: str
    parent_title: str | None = None


class StepMappingItem(BaseModel):
    match: str = Field(min_length=1, max_length=100)
    step_id: uuid.UUID


class IntegrationSettingsIn(BaseModel):
    # Klucz projektu w Jirze (iteracja 15); puste = klucz projektu AWB.
    jira_project_key: str | None = Field(default=None, max_length=50)
    jira_issue_types: list[str] = Field(default_factory=lambda: ["Story"], max_length=10)
    step_mapping: list[StepMappingItem] = Field(default_factory=list, max_length=100)
    confluence_space: str | None = Field(default=None, max_length=200)
    confluence_parent_id: str | None = Field(default=None, max_length=200)
    confluence_parent_title: str | None = Field(default=None, max_length=300)


class IntegrationSettingsOut(IntegrationSettingsIn):
    issue_types_available: list[str]
    can_edit: bool = False
    # Tryb integracji projektu (ADR-31, Z15-1): zapisany wybór administratora i tryb faktycznie działający.
    mode: Literal["simulation", "atlassian"] = "simulation"
    server_mode: Literal["mock", "off", "live"] = "mock"
    effective_mode: Literal["mock", "off", "live"] = "mock"
    can_change_mode: bool = False
    atlassian_configured: bool = False
    atlassian_site: str | None = None
    # Co blokuje zmianę trybu (powiązania, kolejka, propozycje) — tylko dla administratora.
    mode_blockers: list[str] = []


class IntegrationModeIn(BaseModel):
    mode: Literal["simulation", "atlassian"]


class ConnectionCheckItem(BaseModel):
    label: str
    ok: bool | None = Field(description="True — spełnione, False — błąd, null — ostrzeżenie")
    detail: str | None = None


class ConnectionCheckOut(BaseModel):
    """„Sprawdź połączenie” (A-6): `target` — co sprawdzono (Atlassian Cloud albo symulację)."""

    target: Literal["atlassian", "simulation"]
    ok: bool
    checks: list[ConnectionCheckItem]


class JiraFetchIn(BaseModel):
    """Typy zgłoszeń do pobrania (Z14-3); puste = z ustawień integracji projektu (domyślnie Story)."""

    issue_types: list[str] | None = Field(default=None, max_length=10)


class JiraFetchOut(BaseModel):
    created: int
    linked: int
    pending: int
    rejected: int
    other_type: int
    without_step: int
    issue_types: list[str]
    # Pobrano najnowsze `AWB_JIRA_FETCH_LIMIT` zgłoszeń — w Jirze jest ich więcej (Z15-5).
    truncated: bool = False
    withdrawn: int = 0  # propozycje ze zgłoszeń usuniętych w Jirze wycofane ze skrzynki


class ChangesCheckOut(BaseModel):
    checked: int
    created: int
    conflicts: int
    missing: int = 0  # propozycje „usunięte w systemie” utworzone w tym sprawdzeniu
    pending: int
    rejected: int
    synced: int
    local_changes: int
    withdrawn: int = 0  # propozycje ze zgłoszeń usuniętych w Jirze wycofane ze skrzynki
    unavailable: list[str] = []


class ConfluenceSourceIn(BaseModel):
    page_id: str = Field(min_length=1, max_length=200)
    process_id: uuid.UUID | None = None


class SimulationOutage(BaseModel):
    enabled: bool


class SimulationRemoteChange(BaseModel):
    external_id: str = Field(min_length=1, max_length=200)


# ---------------------------------------------------------------- źródła, operacje AI, propozycje (ADR-19, ADR-20)


class SourceOut(ORM):
    id: uuid.UUID
    project_id: uuid.UUID
    process_id: uuid.UUID | None
    kind: SourceKind
    title: str
    filename: str | None
    meta: dict[str, Any]
    fragment_count: int
    created_by: uuid.UUID | None
    created_by_name: str | None = None
    created_at: datetime
    archived: bool
    # Propozycje z tego źródła czekające na decyzję.
    pending_proposals: int = 0
    # Ostatnia operacja AI na tym źródle (stan, do wskaźnika na liście).
    last_operation: "AiOperationOut | None" = None


class FragmentOut(ORM):
    id: uuid.UUID
    seq: int
    speaker: str | None
    start_ms: int | None
    end_ms: int | None
    text: str


class SourceDetailOut(SourceOut):
    fragments: list[FragmentOut] = []


class MaskedPreviewOut(BaseModel):
    """Fragmenty tak, jak zobaczy je model (po maskowaniu danych osobowych), i liczba zamian wg rodzaju."""

    fragments: list[FragmentOut]
    replacements: dict[str, int]
    # Osoby maskowane w tym źródle i podpowiedzi: pary słów z wielkiej litery w treści, których lista nie obejmuje.
    people: list[str] = []
    suggestions: list[str] = []
    terms: list[str] = []  # dowolne wartości dopisane ręcznie


class SourceSampleOut(BaseModel):
    seq: int
    speaker: str | None
    start_ms: int | None
    text: str


class SourceAnalysisOut(BaseModel):
    """Podgląd przed importem: co skrypt rozpoznał i co zamaskuje przed wysłaniem do modelu (ADR-22)."""

    format: str
    format_label: str
    is_transcript: bool
    fragment_count: int
    speakers: list[str]
    people_to_mask: list[str]
    replacements: dict[str, int]
    warnings: list[str]
    sample: list[SourceSampleOut]


class MaskPeopleIn(BaseModel):
    """Osoby dopisane ręcznie do maskowania (imię i nazwisko), gdy skrypt ich nie rozpoznał."""

    people: list[Annotated[str, Field(min_length=1, max_length=120)]] = Field(max_length=200)
    terms: list[Annotated[str, Field(min_length=1, max_length=120)]] | None = Field(
        default=None,
        max_length=200,
        description="Dowolne wartości do zamaskowania (nazwa firmy, numer itp.); pominięte — bez zmian",
    )


class ExampleSourceOut(BaseModel):
    name: str
    title: str
    description: str
    loaded_source_id: uuid.UUID | None = None


class ExampleLoadIn(BaseModel):
    process_id: uuid.UUID | None = None


class SourceTextIn(BaseModel):
    """Wklejony tekst (notatka, fragment maila) jako źródło."""

    text: str = Field(min_length=1, max_length=2_000_000)
    title: str | None = Field(default=None, max_length=300)
    process_id: uuid.UUID | None = None
    kind: SourceKind | None = None


class ExtractionEstimateOut(BaseModel):
    """Szacunek przed uruchomieniem: cały prompt (skill, schemat, kontekst, zamaskowany tekst), wyjście z rozumowaniem,
    zakresy skalibrowane na historii operacji tego modelu i liczba zapytań do dostawcy."""

    estimated_input_tokens: int
    input_tokens_range: tuple[int, int]
    estimated_output_tokens: int
    output_tokens_range: tuple[int, int]
    requests_range: tuple[int, int]
    calibrated_from: int
    estimated_cost: float | None
    provider: str
    model: str | None
    tier: AiTier | None = None
    provider_slot: AiProviderSlot = AiProviderSlot.primary
    too_long: bool
    needs_confirmation: bool
    max_input_tokens: int


class ExtractIn(BaseModel):
    confirm_estimate: bool = False
    provider_slot: AiProviderSlot = Field(
        default=AiProviderSlot.primary,
        description="secondary = zapasowy dostawca AI — tylko po świadomej zgodzie analityka (ADR-26)",
    )


class AiOperationOut(ORM):
    id: uuid.UUID
    project_id: uuid.UUID
    kind: AiOperationKind
    status: AiOperationStatus
    source_id: uuid.UUID | None
    artifact_id: uuid.UUID | None = None
    requests: int = 0
    skill: str
    skill_version: str | None
    provider: str | None
    model: str | None
    tier: AiTier | None = None
    provider_slot: AiProviderSlot = AiProviderSlot.primary
    input_tokens: int | None
    output_tokens: int | None
    cache_read_tokens: int | None
    cache_write_tokens: int | None
    estimated_input_tokens: int | None
    cost: float | None
    latency_ms: int | None
    error: str | None
    result_summary: dict[str, Any]
    requested_by: uuid.UUID | None
    created_at: datetime
    started_at: datetime | None
    finished_at: datetime | None
    # Wyliczane z propozycji (jedno źródło prawdy): ile zaakceptowano, poprawiono, odrzucono, czeka.
    decisions: dict[str, int] = {}


class CitationOut(BaseModel):
    fragment_id: uuid.UUID | None = None
    seq: int
    quote: str
    speaker: str | None = None
    start_ms: int | None = None


class ProposalTarget(BaseModel):
    """Bieżąca treść aktualizowanego artefaktu — do widoku różnic."""

    id: uuid.UUID
    key: str
    type: ArtifactType
    title: str
    body: str
    acceptance_criteria: list[str]
    version: int
    changed_since: bool


class ProposalTwin(BaseModel):
    """Podobna propozycja w skrzynce (przegląd 0.19.1, nr 16): ta sama storka z transkryptu i z Jiry."""

    id: uuid.UUID
    ref: str
    title: str
    origin_label: str  # np. „AI: Spotkanie 3” albo „Jira HIPO-12”
    status: ProposalStatus
    artifact_key: str | None = None  # już zaakceptowana — powstały element


class ProposalOut(ORM):
    id: uuid.UUID
    # Pochodzenie (ADR-30): propozycja AI (z operacją) albo z integracji (bez operacji, z elementem systemu).
    origin: ProposalOrigin = ProposalOrigin.ai
    operation_id: uuid.UUID | None
    external_link_id: uuid.UUID | None = None
    external_ref: dict[str, Any] | None = None
    project_id: uuid.UUID
    source_id: uuid.UUID | None
    source_title: str | None = None
    ref: str
    kind: ProposalKind
    artifact_type: ArtifactType | None
    target_artifact_id: uuid.UUID | None
    target_version: int | None
    target: ProposalTarget | None = None
    story_ref: str | None
    step_id: uuid.UUID | None
    payload: dict[str, Any]
    citations: list[CitationOut]
    confidence: float | None
    status: ProposalStatus
    decided_by: uuid.UUID | None
    decided_by_name: str | None = None
    decided_at: datetime | None
    decision_note: str | None
    result_artifact_id: uuid.UUID | None
    result_artifact_key: str | None = None
    twins: list[ProposalTwin] = Field(default_factory=list)
    created_at: datetime


class ProposalQuestionIn(BaseModel):
    text: str | None = Field(default=None, min_length=3, max_length=5000)
    addressees: list[str] | None = None
    priority: Literal["krytyczny", "wysoki", "sredni", "niski"] | None = None


class ProposalPayloadIn(BaseModel):
    """Poprawiona treść („popraw i akceptuj”); pola pominięte zostają z propozycji."""

    title: str | None = Field(default=None, min_length=1, max_length=500)
    body: str | None = Field(default=None, max_length=50_000)
    acceptance_criteria: list[str] | None = None
    question: ProposalQuestionIn | None = None


class ProposalAcceptIn(BaseModel):
    payload: ProposalPayloadIn | None = None
    step_id: uuid.UUID | None = None
    story_id: uuid.UUID | None = None
    key: str | None = Field(default=None, max_length=40, pattern=r"^[A-Za-z0-9][A-Za-z0-9._-]*$")


class MissingDecisionIn(BaseModel):
    """Element usunięty w systemie (uwaga 140): anuluj storkę i odłącz, tylko odłącz albo utwórz ponownie."""

    decision: Literal["cancel", "unlink", "recreate"]


class ProposalRejectIn(BaseModel):
    reason: str | None = Field(default=None, max_length=500)


class ProposalDecision(BaseModel):
    """Decyzja dla jednej karty — z wyborami z karty (krok, storka dla pytania), jak przy akceptacji pojedynczej."""

    id: uuid.UUID
    action: Literal["accept", "reject"]
    reason: str | None = Field(default=None, max_length=500)
    step_id: uuid.UUID | None = None
    story_id: uuid.UUID | None = None


class ProposalDecisionsIn(BaseModel):
    items: list[ProposalDecision] = Field(min_length=1, max_length=200)


class ProposalDecisionFailure(BaseModel):
    id: uuid.UUID
    message: str


class ProposalDecisionsOut(BaseModel):
    """Wynik decyzji zbiorczych: poprawne zapisane, a błędne opisane przy swojej karcie (przegląd 0.19.1, nr 4)."""

    done: list[ProposalOut]
    failed: list[ProposalDecisionFailure]


class ProvenanceVersionOut(BaseModel):
    """Pochodzenie wersji utworzonej z propozycji AI: źródło, cytaty, operacja (dostawca, model, tokeny, koszt)."""

    version: int
    proposal_id: uuid.UUID
    proposal_kind: ProposalKind
    proposal_status: ProposalStatus
    confidence: float | None
    rationale: str | None
    decided_by_name: str | None
    decided_at: datetime | None
    source_id: uuid.UUID | None
    source_title: str | None
    source_kind: SourceKind | None
    citations: list[CitationOut]
    # Propozycja z integracji (ADR-30) nie ma operacji AI — zamiast niej element systemu (`external_ref`).
    origin: ProposalOrigin = ProposalOrigin.ai
    operation: AiOperationOut | None = None
    external_ref: dict[str, Any] | None = None


class AiStatusOut(BaseModel):
    provider: str
    mode_label: str
    models: dict[str, str]
    tier_of: dict[str, AiTier] = {}  # rodzaj operacji → poziom modelu (ADR-26)
    secondary_label: str | None = None  # zapasowy dostawca, jeśli skonfigurowany
    worker: bool
    demo_materials: bool


# ---------------------------------------------------------------- szablony storek i asystent (iteracja 9)

SectionName = Annotated[str, StringConstraints(strip_whitespace=True, max_length=120)]


class StoryTemplateCreate(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    description: str | None = Field(default=None, max_length=2000)
    body: str | None = Field(default=None, max_length=50000)
    required_sections: list[SectionName] = Field(default=[], max_length=20)
    criteria: list[Annotated[str, StringConstraints(max_length=1000)]] = Field(default=[], max_length=30)
    min_criteria: int = Field(default=1, ge=1, le=30)
    require_negative: bool = True
    require_story_form: bool = True
    min_body_words: int = Field(default=0, ge=0, le=2000)
    suggested_links: list[Annotated[str, StringConstraints(max_length=40)]] = Field(default=[], max_length=20)


class StoryTemplateUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str | None = Field(default=None, min_length=1, max_length=120)
    description: str | None = Field(default=None, max_length=2000)
    body: str | None = Field(default=None, max_length=50000)
    required_sections: list[SectionName] | None = Field(default=None, max_length=20)
    criteria: list[Annotated[str, StringConstraints(max_length=1000)]] | None = Field(default=None, max_length=30)
    min_criteria: int | None = Field(default=None, ge=1, le=30)
    require_negative: bool | None = None
    require_story_form: bool | None = None
    min_body_words: int | None = Field(default=None, ge=0, le=2000)
    suggested_links: list[Annotated[str, StringConstraints(max_length=40)]] | None = Field(default=None, max_length=20)
    archived: bool | None = None


class StoryTemplateOut(ORM):
    id: uuid.UUID
    workspace_id: uuid.UUID
    name: str
    description: str | None
    body: str | None
    required_sections: list[str]
    criteria: list[str]
    min_criteria: int
    require_negative: bool
    require_story_form: bool
    min_body_words: int
    suggested_links: list[str]
    archived: bool
    created_at: datetime
    updated_at: datetime
    # Ile storek (bieżące wersje) korzysta z szablonu.
    used_by: int = 0


class StoryCheckIn(BaseModel):
    """Szkic storki do sprawdzenia na żywo — nic nie jest zapisywane."""

    artifact_id: uuid.UUID | None = None
    template_id: uuid.UUID | None = None
    step_id: uuid.UUID | None = None
    title: str = Field(default="", max_length=500)
    body: str | None = Field(default=None, max_length=200000)
    acceptance_criteria: list[Annotated[str, StringConstraints(max_length=2000)]] = Field(default=[], max_length=100)


class CheckItemOut(BaseModel):
    code: str
    label: str
    ok: bool
    problem: str
    gate: Literal["review", "approval"]


class HintOut(BaseModel):
    code: str
    severity: str
    message: str
    quote: str | None = None


class LinkSuggestionOut(BaseModel):
    artifact: ArtifactSummary
    relation_type: RelationType | None
    kind: Literal["library_match", "mention", "reference", "template"]
    reason: str
    quote: str | None = None
    value_conflict: list[str] = []


class SimilarStoryOut(BaseModel):
    artifact: ArtifactSummary
    score: float


class StepQuestionOut(BaseModel):
    id: uuid.UUID
    number: int
    text: str
    status: QuestionStatus
    story: ArtifactSummary


class StoryCheckOut(BaseModel):
    template_id: uuid.UUID | None
    template_name: str | None
    ready_for_review: bool
    checklist: list[CheckItemOut]
    hints: list[HintOut]
    links: list[LinkSuggestionOut]
    similar: list[SimilarStoryOut]
    questions: list[StepQuestionOut]


SourceOut.model_rebuild()
SourceDetailOut.model_rebuild()


# ---------------------------------------------------------------- asystent AI w edytorze storki (iteracja 10, ADR-25)

# quality, criteria, draft — iteracja 10 (ADR-25); rule_update, questions, compliance, scenarios — iteracja 17 (ADR-33)
StoryAiAction = Literal["quality", "criteria", "draft", "rule_update", "questions", "compliance", "scenarios"]


class StoryAssistIn(StoryCheckIn):
    """Szkic z edytora (także niezapisany) i — dla „Zredaguj ze szkicu” — wklejona notatka."""

    sketch: str | None = Field(default=None, max_length=20000)
    extra_people: list[Annotated[str, StringConstraints(max_length=120)]] = Field(
        default=[], max_length=50, description="Osoby do maskowania dopisane przez analityka"
    )
    force: bool = Field(default=False, description="Uruchom ponownie mimo wyniku w pamięci (zużywa zapytanie)")
    provider_slot: AiProviderSlot = Field(
        default=AiProviderSlot.primary,
        description="secondary = zapasowy dostawca AI — tylko po świadomej zgodzie analityka (ADR-26)",
    )


class StoryAssistOut(BaseModel):
    operation: AiOperationOut
    action: StoryAiAction
    cached: bool = False  # wynik z pamięci — treść się nie zmieniła, bez zapytania do modelu
    proposals: list[ProposalOut] = []


class StoryAssistPreviewOut(BaseModel):
    skill: str
    user_message: str
    replacements: dict[str, int]
    estimated_input_tokens: int


class DraftDecisionIn(BaseModel):
    decision: Literal["accepted", "edited", "rejected"]
    text: str | None = Field(default=None, max_length=5000, description="Poprawiona treść przy „popraw”")
    reason: str | None = Field(default=None, max_length=500)


class AiModelUsageOut(BaseModel):
    """Zapytania do jednego modelu od początku doby limitu i jego własny limit (ADR-26)."""

    model: str
    provider_slot: AiProviderSlot
    used: int
    limit: int | None
    remaining: int | None
    blocked: bool


class AiRouteOut(BaseModel):
    """Trasa rodzaju operacji: poziom → model u głównego dostawcy i czy jego limit pozwala dziś na zapytanie."""

    kind: AiOperationKind
    kind_label: str
    tier: AiTier
    tier_label: str
    model: str | None
    kind_used: int = 0  # zapytania tego rodzaju operacji dziś
    used: int  # licznik modelu — wspólny dla rodzajów operacji na tym samym modelu
    limit: int | None
    blocked: bool


class AiSecondaryOut(BaseModel):
    """Zapasowy dostawca — do użycia tylko po zgodzie analityka (Z11-1)."""

    label: str | None
    provider: str
    model: str | None
    free_plan: bool
    used: int
    limit: int | None
    remaining: int | None
    blocked: bool


class AiUsageTodayOut(BaseModel):
    used: int
    limit: int | None
    remaining: int | None
    blocked: bool
    resets_at: datetime
    resets_at_label: str
    provider: str
    free_plan: bool
    by_model: list[AiModelUsageOut] = []
    routes: list[AiRouteOut] = []
    secondary: AiSecondaryOut | None = None


class AiUsageModelRowOut(BaseModel):
    model: str
    provider_slot: AiProviderSlot
    provider_slot_label: str
    tiers: list[str]
    operations: int
    requests: int
    input_tokens: int
    output_tokens: int
    unreported_requests: int  # próby, dla których dostawca nie odesłał zużycia (503, brak odpowiedzi)
    unreported_input_tokens: int  # szacunek tokenów wejścia tych prób
    cost: float | None
    list_cost: float | None
    list_cost_known: bool
    latency_ms_avg: int | None


class AiUsageKindRowOut(BaseModel):
    kind: AiOperationKind
    kind_label: str
    tier: AiTier
    operations: int
    succeeded: int
    failed: int
    script_only: int
    requests: int


class AiAcceptanceOut(BaseModel):
    """Decyzje o propozycjach AI: przyjęte (bez poprawki i z poprawką), odrzucone, czekające."""

    total: int
    accepted: int
    edited: int
    rejected: int
    pending: int
    superseded: int
    acceptance_rate: float | None  # (przyjęte + z poprawką) / rozstrzygnięte
    unchanged_rate: float | None  # przyjęte bez poprawki / rozstrzygnięte


class AiUsageTotalsOut(BaseModel):
    operations: int
    requests: int
    input_tokens: int
    output_tokens: int
    unreported_requests: int  # próby, dla których dostawca nie odesłał zużycia (503, brak odpowiedzi)
    unreported_input_tokens: int  # szacunek tokenów wejścia tych prób
    cost: float | None  # faktyczny koszt (0 na darmowym planie)
    list_cost: float | None  # szacunek „gdyby był płatny” z cen w konfiguracji
    list_cost_complete: bool
    unpriced_models: list[str]
    ai_artifacts: int  # artefakty powstałe lub zmienione z pomocą AI
    list_cost_per_artifact: float | None
    secondary_operations: int


class AiTopOperationOut(BaseModel):
    id: uuid.UUID
    kind: AiOperationKind
    kind_label: str
    status: AiOperationStatus
    model: str | None
    tier: AiTier | None
    provider_slot: AiProviderSlot
    subject: str | None
    requested_by: str | None
    requests: int
    tokens: int
    cost: float | None
    list_cost: float | None
    created_at: datetime


class ProjectAiUsageOut(BaseModel):
    """Panel „Zużycie AI” (lider zespołu i administrator, Z11-4)."""

    project_id: uuid.UUID
    days: int  # 0 — od początku projektu
    since: datetime
    free_plan: bool
    provider: str
    today: AiUsageTodayOut
    totals: AiUsageTotalsOut
    by_model: list[AiUsageModelRowOut]
    by_kind: list[AiUsageKindRowOut]
    acceptance_sources: AiAcceptanceOut
    acceptance_editor: AiAcceptanceOut
    top_operations: list[AiTopOperationOut]


# ---------------------------------------------------------------- planowanie i pulpit lidera (ADR-27)


SprintName = Annotated[str, StringConstraints(strip_whitespace=True, max_length=80)]


class SprintCreate(BaseModel):
    number: int | None = Field(default=None, ge=1, le=99999, description="Domyślnie kolejny numer w projekcie")
    name: SprintName | None = Field(default=None, description="Domyślnie „Sprint {numer}”")
    starts_on: date
    ends_on: date
    goal: str | None = Field(default=None, max_length=1000)


class SprintUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    number: int | None = Field(default=None, ge=1, le=99999)
    name: SprintName | None = None
    starts_on: date | None = None
    ends_on: date | None = None
    goal: str | None = Field(default=None, max_length=1000)


class SprintGenerate(BaseModel):
    count: int = Field(ge=1, le=12, description="Ile sprintów dodać")
    starts_on: date | None = Field(default=None, description="Domyślnie dzień po końcu ostatniego sprintu")
    length_days: int | None = Field(default=None, ge=1, le=60, description="Domyślnie z ustawień projektu")


class SprintCloseIn(BaseModel):
    """Decyzja o niegotowych storkach: `move` — do następnego sprintu, `unassign` — bez sprintu."""

    default_action: Literal["move", "unassign"] = "move"
    decisions: dict[uuid.UUID, Literal["move", "unassign"]] = Field(
        default={}, description="Wyjątki dla pojedynczych storek (id → decyzja)"
    )


class SprintOut(ORM):
    id: uuid.UUID
    project_id: uuid.UUID
    number: int
    name: str
    starts_on: date | None
    ends_on: date | None
    goal: str | None
    closed_at: datetime | None
    closed_by: uuid.UUID | None
    state: SprintState = "undated"
    due: date | None = Field(default=None, description="Termin gotowości storek sprintu")
    story_count: int = 0
    ready_count: int = 0
    not_ready_count: int = 0


class SprintCloseOut(BaseModel):
    sprint: SprintOut
    moved_count: int
    unassigned_count: int
    moved: list[ArtifactSummary]
    unassigned: list[ArtifactSummary]


class PlanningSettings(BaseModel):
    sprint_length_days: int = Field(ge=1, le=60)
    ready_buffer_days: int = Field(ge=0, le=20)
    due_soon_days: int = Field(ge=0, le=20)
    wip_limit: int = Field(ge=1, le=50)


class PlanningSettingsUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    sprint_length_days: int | None = Field(default=None, ge=1, le=60)
    ready_buffer_days: int | None = Field(default=None, ge=0, le=20)
    due_soon_days: int | None = Field(default=None, ge=0, le=20)
    wip_limit: int | None = Field(default=None, ge=1, le=50)


class PlanningOut(BaseModel):
    """Sprinty projektu z ustawieniami i informacją, czy użytkownik może nimi zarządzać."""

    settings: PlanningSettings
    sprints: list[SprintOut]
    can_manage: bool
    today: date


class DashboardStory(BaseModel):
    id: uuid.UUID
    key: str
    title: str
    status: ArtifactStatus
    owner_id: uuid.UUID | None
    owner_name: str | None
    step: str | None
    sprint_name: str | None
    due: date | None
    due_state: DueState
    days: int | None = Field(default=None, description="Dni robocze do terminu (ujemne — po terminie)")
    reasons: list[str] = []
    risk: bool = False
    waiting_days: int | None = None


class DashboardSprint(BaseModel):
    id: uuid.UUID
    number: int
    name: str
    starts_on: date | None
    ends_on: date | None
    goal: str | None
    state: SprintState
    due: date | None
    story_count: int
    ready_count: int
    not_ready_count: int


class DashboardNextSprint(BaseModel):
    sprint: DashboardSprint
    total: int
    ready: int
    percent: int | None
    by_status: dict[str, int]
    workdays_to_due: int | None
    items: list[DashboardStory]


class DashboardDeadlines(BaseModel):
    sprint: DashboardSprint
    total: int
    on_time: int
    items: list[DashboardStory]


class DashboardWorkload(BaseModel):
    user_id: uuid.UUID
    name: str
    in_progress: int
    in_review: int
    done_current: int
    limit: int
    over_limit: bool
    items: list[DashboardStory]


class DashboardLoadCell(BaseModel):
    count: int
    ids: list[uuid.UUID]


class DashboardLoadRow(BaseModel):
    user_id: uuid.UUID
    name: str
    cells: list[DashboardLoadCell]


class DashboardSprintLoad(BaseModel):
    sprints: list[DashboardSprint]
    rows: list[DashboardLoadRow]


class DashboardGaps(BaseModel):
    no_owner: list[DashboardStory]
    no_sprint: list[DashboardStory]
    no_step: list[DashboardStory]
    undated_sprints: list[DashboardSprint]


class DashboardWaiting(BaseModel):
    items: list[DashboardStory]
    median_days_30: float | None


class DashboardQuestion(BaseModel):
    question_id: uuid.UUID
    number: int
    text: str
    addressees: list[str]
    priority: str
    status: QuestionStatus
    age_days: int
    story: DashboardStory


class DashboardAddressee(BaseModel):
    name: str
    count: int


class DashboardQuestions(BaseModel):
    items: list[DashboardQuestion]
    by_addressee: list[DashboardAddressee]
    oldest_days: int | None


class DashboardMoved(BaseModel):
    sprint: DashboardSprint
    count: int
    items: list[DashboardStory]


class DashboardDependencyTarget(BaseModel):
    id: uuid.UUID
    key: str
    title: str
    status: ArtifactStatus
    sprint_name: str | None
    due: date | None


class DashboardWrongOrder(BaseModel):
    story: DashboardStory
    depends_on: DashboardDependencyTarget
    reason: str


class DashboardStale(BaseModel):
    items: list[DashboardStory]
    share: float
    total_review_required: int


class DashboardProcess(BaseModel):
    id: uuid.UUID
    name: str


class DashboardOut(BaseModel):
    """Pulpit lidera: `scope` = team (lider zespołu), process (lider procesu — jego storki), mine (moje terminy)."""

    scope: Literal["team", "process", "mine"]
    today: date
    settings: PlanningSettings
    processes: list[DashboardProcess]
    sprints_attention: list[DashboardSprint]
    overdue: list[DashboardStory]
    due_soon: list[DashboardStory]
    next_sprint: DashboardNextSprint | None
    deadlines_kept: list[DashboardDeadlines]
    workload: list[DashboardWorkload]
    sprint_load: DashboardSprintLoad
    gaps: DashboardGaps
    waiting_review: DashboardWaiting
    blocking_questions: DashboardQuestions
    moved_last_sprint: DashboardMoved | None
    wrong_order: list[DashboardWrongOrder]
    stale_review: DashboardStale


# ---------------------------------------------------------------- operacje AI na projekcie (iteracja 17, ADR-33)


class StepSuggestIn(BaseModel):
    use_ai: bool = Field(default=True, description="false = tylko skrypt, bez zapytania do modelu")
    force: bool = Field(default=False, description="Podpowiedz ponownie także propozycjom, które mają już podpowiedź")
    provider_slot: AiProviderSlot = AiProviderSlot.primary


class StepSuggestOut(BaseModel):
    by_script: int  # propozycje, którym krok podpowiedział skrypt (bez modelu)
    for_ai: int  # propozycje przekazane modelowi (jedno zapytanie dla całej paczki)
    cached: bool = False
    operation: AiOperationOut | None = None
    proposals: list[ProposalOut] = []  # propozycje z integracji nadal bez kroku, z podpowiedziami


class LibraryDraftIn(BaseModel):
    fingerprint: str = Field(min_length=8, max_length=128, description="Odcisk kandydata do biblioteki")
    artifact_type: Literal["rule", "term"] = "rule"
    force: bool = False
    provider_slot: AiProviderSlot = AiProviderSlot.primary


class AiActionOut(BaseModel):
    operation: AiOperationOut
    action: Literal["steps", "library", "coach"]
    cached: bool = False


class AiCoachTipOut(BaseModel):
    """Porada AI Coacha liczona skryptem (ADR-40)."""

    code: str  # C00…C09 — stały kod reguły
    severity: Literal["warn", "info", "ok"]  # do poprawy / warto wiedzieć / działa dobrze
    title: str
    detail: str
    kind: AiOperationKind | None = None


class AiCoachOut(BaseModel):
    """AI Coach w panelu „Zużycie AI”: porady skryptu i ostatnie podsumowanie z AI (jeśli było)."""

    project_id: uuid.UUID
    days: int
    since: datetime
    tips: list[AiCoachTipOut]
    summary_operation: AiOperationOut | None = None
    summary_current: bool = Field(description="Podsumowanie powstało z tych samych porad, które widać teraz")


class AiCoachSummaryIn(BaseModel):
    days: int = Field(default=30, ge=0, le=3650)
    force: bool = False
    provider_slot: AiProviderSlot = AiProviderSlot.primary


class ReviewReasonOut(BaseModel):
    """Powód „Do aktualizacji”: element, od którego zależy storka, i co w nim zmieniono (przeklikanie 0.19.1)."""

    artifact_id: uuid.UUID
    target_id: uuid.UUID | None = Field(description="Puste dla elementu projektu bez dostępu (ADR-32)")
    target_key: str | None
    target_type: ArtifactType
    target_project_key: str | None = Field(description="Klucz projektu, gdy element jest poza dostępem")
    from_version: int
    to_version: int
    change: str | None = Field(description="Pierwsza różnica „było → jest”, np. „60 → 72 miesiące”")
