"""Model domeny: organizacja (użytkownicy, przestrzenie), model wymagań i dziennik audytu."""

import uuid
from datetime import date, datetime
from typing import Any

from sqlalchemy import (
    BigInteger,
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    Enum,
    Float,
    ForeignKey,
    Index,
    Integer,
    LargeBinary,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    text,
)
from sqlalchemy.dialects.postgresql import ARRAY, JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base, utcnow
from app.models.enums import (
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
)


def _enum(e: type, name: str) -> Enum:
    return Enum(e, name=name, values_callable=lambda x: [m.value for m in x])


def _pk() -> Mapped[uuid.UUID]:
    return mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)


def _created() -> Mapped[datetime]:
    return mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


# ---------------------------------------------------------------- organizacja


class User(Base):
    __tablename__ = "users"

    id: Mapped[uuid.UUID] = _pk()
    email: Mapped[str] = mapped_column(String(320), unique=True, nullable=False)
    display_name: Mapped[str] = mapped_column(String(200), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    # Administrator systemu: tworzy przestrzenie, projekty i procesy (ADR-16). Nie daje dostępu do treści przestrzeni.
    is_admin: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false", nullable=False)
    created_at: Mapped[datetime] = _created()


class Workspace(Base):
    __tablename__ = "workspaces"

    id: Mapped[uuid.UUID] = _pk()
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    slug: Mapped[str] = mapped_column(String(80), unique=True, nullable=False)
    # Przestrzeń wycofana przez administratora (ADR-17): znika z list, można ją przywrócić. Trwałe usunięcie: ADR-35.
    archived: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false", nullable=False)
    created_at: Mapped[datetime] = _created()


class Membership(Base):
    __tablename__ = "memberships"

    workspace_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("workspaces.id", ondelete="CASCADE"), primary_key=True)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    role: Mapped[Role] = mapped_column(_enum(Role, "role"), nullable=False)
    created_at: Mapped[datetime] = _created()

    user: Mapped[User] = relationship(lazy="joined")


class Team(Base):
    """Zespół (ADR-18): zakłada go administrator, skład ustala lider zespołu; projekt ma przypisany jeden zespół.

    Dostęp do przestrzeni (`memberships`) wynika z zespołów jej projektów — `services/team.sync_workspace_access`.
    """

    __tablename__ = "teams"

    id: Mapped[uuid.UUID] = _pk()
    name: Mapped[str] = mapped_column(String(200), unique=True, nullable=False)
    created_at: Mapped[datetime] = _created()

    members: Mapped[list["TeamMember"]] = relationship(
        cascade="all, delete-orphan", lazy="selectin", order_by="TeamMember.created_at"
    )


class TeamMember(Base):
    __tablename__ = "team_members"

    team_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("teams.id", ondelete="CASCADE"), primary_key=True)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    role: Mapped[Role] = mapped_column(_enum(Role, "role"), nullable=False)
    created_at: Mapped[datetime] = _created()

    user: Mapped[User] = relationship(lazy="joined")


# ---------------------------------------------------------------- model wymagań


class Project(Base):
    __tablename__ = "projects"
    __table_args__ = (UniqueConstraint("workspace_id", "key"),)

    id: Mapped[uuid.UUID] = _pk()
    workspace_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False, index=True
    )
    key: Mapped[str] = mapped_column(String(20), nullable=False)  # krótki kod, np. KRED
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    archived: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    # Zespół projektu (ADR-18): jego członkowie mają dostęp do przestrzeni.
    team_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("teams.id", ondelete="SET NULL"), index=True)
    # Ustawienia planowania (ADR-27): długość sprintu podpowiadana przy „Dodaj kolejne sprinty”, bufor gotowości
    # (dni robocze przed startem sprintu), próg „zbliża się termin” (dni robocze) i limit storek w toku na analityka.
    sprint_length_days: Mapped[int] = mapped_column(Integer, default=14, server_default="14", nullable=False)
    ready_buffer_days: Mapped[int] = mapped_column(Integer, default=2, server_default="2", nullable=False)
    due_soon_days: Mapped[int] = mapped_column(Integer, default=3, server_default="3", nullable=False)
    wip_limit: Mapped[int] = mapped_column(Integer, default=5, server_default="5", nullable=False)
    # Ustawienia integracji (ADR-30, ustawia lider zespołu): typy zgłoszeń pobieranych z Jiry, słownik
    # etykieta/komponent → krok procesu, domyślne miejsce publikacji w Confluence (przestrzeń i strona nadrzędna).
    integration_settings: Mapped[dict[str, Any]] = mapped_column(
        JSONB, default=dict, server_default="{}", nullable=False
    )
    created_at: Mapped[datetime] = _created()

    team: Mapped[Team | None] = relationship(lazy="joined")


class Sprint(Base):
    """Sprint projektu (ADR-27): okres pracy zespołu z datami i celem. Storka ma być gotowa przed jego startem.

    Stany „planowany” / „trwa” / „do zamknięcia” / „przeterminowany” wynikają z dat i storek (`services/planning`);
    zapisane jest tylko zamknięcie, które zatwierdza lider zespołu projektu (Z12-2).
    """

    __tablename__ = "sprints"
    __table_args__ = (
        UniqueConstraint("project_id", "number"),
        CheckConstraint("ends_on IS NULL OR starts_on IS NULL OR ends_on > starts_on", name="dates"),
    )

    id: Mapped[uuid.UUID] = _pk()
    project_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True
    )
    number: Mapped[int] = mapped_column(Integer, nullable=False)
    name: Mapped[str] = mapped_column(String(80), nullable=False)
    # Puste tylko w sprintach utworzonych przez migrację z liczb w treści storek (Z12-3) — lider uzupełnia daty.
    starts_on: Mapped[date | None] = mapped_column(Date)
    ends_on: Mapped[date | None] = mapped_column(Date)
    goal: Mapped[str | None] = mapped_column(Text)
    # Identyfikator sprintu w Jirze — przygotowanie pod iterację integracji (Z12-10), na razie nieużywany.
    external_id: Mapped[str | None] = mapped_column(String(200))
    closed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    closed_by: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    created_at: Mapped[datetime] = _created()
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False
    )


class Process(Base):
    __tablename__ = "processes"

    id: Mapped[uuid.UUID] = _pk()
    project_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True
    )
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    # Lider procesu (ADR-17, ADR-28): w zespole projektu ma co najmniej rolę analityka (nie lidera zespołu); zmienia
    # kroki swojego procesu i widzi propozycje do biblioteki ze storek swojego procesu.
    lead_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), index=True)
    # Proces wycofany przez administratora: znika z list i tablicy, treść zostaje w historii (ADR-18).
    archived: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false", nullable=False)
    created_at: Mapped[datetime] = _created()

    lead: Mapped[User | None] = relationship(lazy="joined")
    steps: Mapped[list["ProcessStep"]] = relationship(
        order_by="ProcessStep.position", cascade="all, delete-orphan", lazy="selectin"
    )


class ProcessStep(Base):
    __tablename__ = "process_steps"
    __table_args__ = (UniqueConstraint("process_id", "code"),)

    id: Mapped[uuid.UUID] = _pk()
    process_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("processes.id", ondelete="CASCADE"), nullable=False, index=True
    )
    code: Mapped[str] = mapped_column(String(20), nullable=False)  # np. S1
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    position: Mapped[int] = mapped_column(Integer, nullable=False)


class Artifact(Base):
    """Węzeł grafu wymagań. Treść żyje w wersjach (ArtifactVersion); tu jest stan bieżący."""

    __tablename__ = "artifacts"
    __table_args__ = (
        # Klucz czytelny dla ludzi (A-01, R-01) unikalny w przestrzeni.
        UniqueConstraint("workspace_id", "key"),
        # Idempotentny import: ten sam rekord z tego samego systemu źródłowego = ten sam artefakt.
        Index(
            "uq_artifacts_external_ref",
            "workspace_id",
            "source_system",
            "external_id",
            unique=True,
            postgresql_where=text("external_id IS NOT NULL"),
        ),
        Index("ix_artifacts_workspace_category", "workspace_id", "category"),
    )

    id: Mapped[uuid.UUID] = _pk()
    workspace_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False, index=True
    )
    # NULL = artefakt przestrzeni (np. pojęcie słownika wspólne dla wielu projektów).
    project_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("projects.id", ondelete="CASCADE"), index=True)
    type: Mapped[ArtifactType] = mapped_column(_enum(ArtifactType, "artifact_type"), nullable=False)
    key: Mapped[str] = mapped_column(String(40), nullable=False)
    title: Mapped[str] = mapped_column(String(500), nullable=False)
    status: Mapped[ArtifactStatus] = mapped_column(
        _enum(ArtifactStatus, "artifact_status"), default=ArtifactStatus.active, nullable=False
    )
    owner_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    step_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("process_steps.id", ondelete="SET NULL"), index=True)
    # Kategoria w bibliotece projektu (np. „Limity i progi”) — swobodny tekst, podpowiadany z istniejących.
    category: Mapped[str | None] = mapped_column(String(80))
    # Pola planowania (ADR-27) — bez nowej wersji, jak krok i właściciel: sprint i ręczny termin gotowości.
    sprint_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("sprints.id", ondelete="SET NULL"), index=True)
    due_date: Mapped[date | None] = mapped_column(Date)
    current_version: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    review_required: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    source_system: Mapped[str | None] = mapped_column(String(40))
    external_id: Mapped[str | None] = mapped_column(String(200))
    created_at: Mapped[datetime] = _created()
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False
    )

    versions: Mapped[list["ArtifactVersion"]] = relationship(
        order_by="ArtifactVersion.version", cascade="all, delete-orphan", lazy="select"
    )


class ArtifactVersion(Base):
    __tablename__ = "artifact_versions"
    __table_args__ = (UniqueConstraint("artifact_id", "version"),)

    id: Mapped[uuid.UUID] = _pk()
    artifact_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("artifacts.id", ondelete="CASCADE"), nullable=False, index=True
    )
    version: Mapped[int] = mapped_column(Integer, nullable=False)
    title: Mapped[str] = mapped_column(String(500), nullable=False)
    body: Mapped[str | None] = mapped_column(Text)
    # Pola zależne od typu: kryteria akceptacji, szablon, wartość reguły itd. Starsze wersje mają też liczbę
    # `sprint` — od ADR-27 sprint jest polem planowania `artifacts.sprint_id`, nie treścią.
    attributes: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict, nullable=False)
    origin: Mapped[Origin] = mapped_column(_enum(Origin, "origin"), default=Origin.human, nullable=False)
    change_note: Mapped[str | None] = mapped_column(String(500))
    created_by: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    created_at: Mapped[datetime] = _created()
    # Pochodzenie wersji utworzonej z propozycji AI (źródło, cytat, operacja) — ADR-19.
    proposal_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("proposals.id", ondelete="SET NULL", use_alter=True), index=True
    )
    # Wersja zapisana w edytorze z przyjętymi propozycjami asystenta AI (ADR-25) — ostatnia użyta operacja.
    ai_operation_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("ai_operations.id", ondelete="SET NULL", use_alter=True), index=True
    )


class ArtifactNote(Base):
    """Ręczna notatka analityka do artefaktu (komentarz) — niezależna od wersji treści."""

    __tablename__ = "artifact_notes"

    id: Mapped[uuid.UUID] = _pk()
    artifact_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("artifacts.id", ondelete="CASCADE"), nullable=False, index=True
    )
    author_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    text: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = _created()


class StoryQuestion(Base):
    """Pytanie do biznesu przypięte do storki, ze statusem i wątkiem wpisów."""

    __tablename__ = "story_questions"

    id: Mapped[uuid.UUID] = _pk()
    artifact_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("artifacts.id", ondelete="CASCADE"), nullable=False, index=True
    )
    number: Mapped[int] = mapped_column(Integer, nullable=False)  # kolejny numer w storce (#1, #2…)
    text: Mapped[str] = mapped_column(Text, nullable=False)
    addressees: Mapped[list[str]] = mapped_column(ARRAY(String(60)), default=list, nullable=False)
    priority: Mapped[str] = mapped_column(String(20), default="sredni", nullable=False)
    status: Mapped[QuestionStatus] = mapped_column(
        _enum(QuestionStatus, "question_status"), default=QuestionStatus.open, nullable=False
    )
    created_by: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    created_at: Mapped[datetime] = _created()
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False
    )

    entries: Mapped[list["QuestionEntry"]] = relationship(
        order_by="QuestionEntry.created_at", cascade="all, delete-orphan", lazy="selectin"
    )


class QuestionEntry(Base):
    """Wpis w wątku pytania: odpowiedź biznesu, doprecyzowanie, notatka — dodawany wielokrotnie."""

    __tablename__ = "question_entries"

    id: Mapped[uuid.UUID] = _pk()
    question_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("story_questions.id", ondelete="CASCADE"), nullable=False, index=True
    )
    kind: Mapped[QuestionEntryKind] = mapped_column(_enum(QuestionEntryKind, "question_entry_kind"), nullable=False)
    text: Mapped[str] = mapped_column(Text, nullable=False)
    author_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    created_at: Mapped[datetime] = _created()


class StoryTemplate(Base):
    """Szablon storki przestrzeni (iteracja 9): szkielet treści i wymagania, które storka musi spełnić,
    zanim trafi do weryfikacji i zostanie zatwierdzona. Zarządza nim lider zespołu."""

    __tablename__ = "story_templates"
    __table_args__ = (UniqueConstraint("workspace_id", "name"),)

    id: Mapped[uuid.UUID] = _pk()
    workspace_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False, index=True
    )
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    # Kiedy używać szablonu — podpowiedź przy wyborze.
    description: Mapped[str | None] = mapped_column(Text)
    # Szkielet treści (HTML) z polami do uzupełnienia w nawiasach klamrowych, np. „Jako {rola} chcę {cel}…”.
    body: Mapped[str | None] = mapped_column(Text)
    # Nagłówki sekcji, które muszą wystąpić w treści i mieć treść.
    required_sections: Mapped[list[str]] = mapped_column(JSONB, default=list, nullable=False)
    # Domyślne punkty kryteriów akceptacji (szkielet, także z polami do uzupełnienia).
    criteria: Mapped[list[str]] = mapped_column(JSONB, default=list, nullable=False)
    min_criteria: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    require_negative: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    require_story_form: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    min_body_words: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    # Klucze elementów biblioteki, z którymi storka z tego szablonu zwykle się wiąże (np. T-WNIOSKODAWCA).
    suggested_links: Mapped[list[str]] = mapped_column(JSONB, default=list, nullable=False)
    archived: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_by: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    created_at: Mapped[datetime] = _created()
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False
    )


class StoredFile(Base):
    """Plik (np. grafika wklejona w treść storki) przechowywany w bazie — trwały także na hostingu bez dysku."""

    __tablename__ = "files"

    id: Mapped[uuid.UUID] = _pk()
    workspace_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False, index=True
    )
    filename: Mapped[str] = mapped_column(String(255), nullable=False)
    content_type: Mapped[str] = mapped_column(String(100), nullable=False)
    size: Mapped[int] = mapped_column(Integer, nullable=False)
    data: Mapped[bytes] = mapped_column(LargeBinary, nullable=False)
    created_by: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    created_at: Mapped[datetime] = _created()


class Relation(Base):
    """Skierowana krawędź grafu: źródło zależy od celu (np. storka → stosuje → reguła)."""

    __tablename__ = "relations"
    __table_args__ = (UniqueConstraint("source_id", "target_id", "type"),)

    id: Mapped[uuid.UUID] = _pk()
    workspace_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False, index=True
    )
    type: Mapped[RelationType] = mapped_column(_enum(RelationType, "relation_type"), nullable=False)
    source_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("artifacts.id", ondelete="CASCADE"), nullable=False, index=True
    )
    target_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("artifacts.id", ondelete="CASCADE"), nullable=False, index=True
    )
    # Wersja celu w chwili powiązania lub ostatniego przeglądu — podstawa „podejrzanych powiązań”.
    target_version_at_link: Mapped[int] = mapped_column(Integer, nullable=False)
    status: Mapped[RelationStatus] = mapped_column(
        _enum(RelationStatus, "relation_status"), default=RelationStatus.ok, nullable=False
    )
    origin: Mapped[Origin] = mapped_column(_enum(Origin, "origin"), default=Origin.human, nullable=False)
    created_by: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    created_at: Mapped[datetime] = _created()


# ---------------------------------------------------------------- audyt


class AuditEvent(Base):
    """Dziennik zdarzeń — tylko dopisywanie (UPDATE/DELETE blokuje wyzwalacz w bazie)."""

    __tablename__ = "audit_events"
    __table_args__ = (Index("ix_audit_events_workspace_time", "workspace_id", "occurred_at"),)

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    # Bez klucza obcego (ADR-35): po usunięciu przestrzeni wpis zostaje bez zmian, razem z jej identyfikatorem.
    workspace_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True))
    occurred_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    actor_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    actor_type: Mapped[Origin] = mapped_column(_enum(Origin, "origin"), nullable=False)
    action: Mapped[str] = mapped_column(String(80), nullable=False)  # np. artifact.updated
    entity_type: Mapped[str] = mapped_column(String(40), nullable=False)
    entity_id: Mapped[str | None] = mapped_column(String(80))
    summary: Mapped[str] = mapped_column(String(1000), nullable=False)
    data: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict, nullable=False)


class DeletedObject(Base):
    """Obiekt usunięty razem z procesem albo projektem (ADR-35): do którego projektu należał.

    Dziennik audytu nie ma kolumny projektu, a po usunięciu nie da się go ustalić z encji. Dzięki tej tabeli historia
    dalej ukrywa wpisy o usuniętej treści przed osobami spoza projektu (ADR-32). Bez kluczy obcych — celowo."""

    __tablename__ = "deleted_objects"

    object_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True)
    workspace_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False, index=True)
    project_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)


class ReuseDismissal(Base):
    """Odrzucona sugestia „kandydat do biblioteki” — zapamiętana po odcisku, żeby nie wracała (ADR-15)."""

    __tablename__ = "reuse_dismissals"
    __table_args__ = (UniqueConstraint("project_id", "fingerprint", "dismissed_by"),)

    id: Mapped[uuid.UUID] = _pk()
    project_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("projects.id", ondelete="CASCADE"), nullable=False)
    # Odcisk: rodzaj sugestii + element biblioteki + storki i słowa kluczowe zdań; istotna zmiana treści → nowy odcisk.
    fingerprint: Mapped[str] = mapped_column(String(64), nullable=False)
    kind: Mapped[str] = mapped_column(String(20), nullable=False)
    summary: Mapped[str] = mapped_column(Text, nullable=False)
    reason: Mapped[str | None] = mapped_column(Text)
    dismissed_by: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    created_at: Mapped[datetime] = _created()


# ---------------------------------------------------------------- integracje (ADR-21)


class ExternalLink(Base):
    """Powiązanie elementu AWB z elementem systemu zewnętrznego (zgłoszenie w Jirze, strona w Confluence).

    Przedmiot powiązania: artefakt (`artifact_id`) albo dokument generowany z projektu — rejestr pytań
    (`subject_type = question_register`) lub specyfikacja procesu (`process_spec`, `process_id`).
    Stan synchronizacji liczony jest przy odczycie: odcisk treści w AWB i w systemie porównany z `synced_hash`.
    """

    __tablename__ = "external_links"
    __table_args__ = (
        UniqueConstraint("workspace_id", "system", "external_id"),
        Index(
            "uq_external_links_artifact_system",
            "artifact_id",
            "system",
            unique=True,
            postgresql_where=text("artifact_id IS NOT NULL"),
        ),
        CheckConstraint(
            "(subject_type = 'artifact' AND artifact_id IS NOT NULL)"
            " OR (subject_type = 'question_register' AND artifact_id IS NULL)"
            " OR (subject_type = 'process_spec' AND process_id IS NOT NULL)"
            " OR (subject_type = 'collection' AND artifact_id IS NULL AND subject_meta IS NOT NULL)",
            name="subject",
        ),
    )

    id: Mapped[uuid.UUID] = _pk()
    workspace_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False, index=True
    )
    project_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True
    )
    system: Mapped[IntegrationSystem] = mapped_column(_enum(IntegrationSystem, "integration_system"), nullable=False)
    external_id: Mapped[str] = mapped_column(String(200), nullable=False)
    external_url: Mapped[str | None] = mapped_column(String(500))
    # Rodzaj elementu w systemie: issue, page.
    external_kind: Mapped[str] = mapped_column(String(40), nullable=False)
    # artifact | question_register | process_spec | collection (zestawienie wybranych storek / elementów biblioteki)
    subject_type: Mapped[str] = mapped_column(String(30), nullable=False)
    # Zestawienie (ADR-30): {"kind": "stories" | "library", "artifact_ids": [...], "title": "..."}.
    subject_meta: Mapped[dict[str, Any] | None] = mapped_column(JSONB)
    # Kontener w systemie (przestrzeń Confluence), gdy inny niż klucz projektu — tam szukamy elementu przy odczycie.
    container: Mapped[str | None] = mapped_column(String(200))
    artifact_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("artifacts.id", ondelete="CASCADE"), index=True)
    process_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("processes.id", ondelete="CASCADE"))
    direction: Mapped[LinkDirection] = mapped_column(_enum(LinkDirection, "link_direction"), nullable=False)
    # Odcisk wspólnej treści z chwili ostatniej synchronizacji (sha256 znormalizowanych pól).
    synced_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    synced_remote_revision: Mapped[int | None] = mapped_column(Integer)
    last_synced_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    created_by: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    created_at: Mapped[datetime] = _created()


class MockExternalRecord(Base):
    """Symulacja: element „systemu zewnętrznego” (zgłoszenie, strona, nagranie) przechowywany lokalnie.

    Używane tylko przez adaptery w trybie `AWB_INTEGRATIONS_MODE=mock`. Dane w kształcie odpowiedzi REST API
    danego systemu (`data`). Przechowywane w bazie, bo hosting demo nie ma trwałego dysku.
    """

    __tablename__ = "mock_external_records"
    __table_args__ = (UniqueConstraint("workspace_id", "system", "external_id"),)

    id: Mapped[uuid.UUID] = _pk()
    # Każda przestrzeń ma własną kopię symulowanych systemów — treść nie przecieka między przestrzeniami.
    workspace_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False, index=True
    )
    system: Mapped[IntegrationSystem] = mapped_column(_enum(IntegrationSystem, "integration_system"), nullable=False)
    external_id: Mapped[str] = mapped_column(String(200), nullable=False)
    project_key: Mapped[str] = mapped_column(String(20), nullable=False, index=True)
    kind: Mapped[str] = mapped_column(String(40), nullable=False)
    revision: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    data: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict, nullable=False)
    created_at: Mapped[datetime] = _created()
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False
    )


class MockSystemState(Base):
    """Symulacja: stan „systemu zewnętrznego” w przestrzeni — awaria na żądanie i licznik numerów nowych elementów."""

    __tablename__ = "mock_system_state"

    workspace_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("workspaces.id", ondelete="CASCADE"), primary_key=True)
    system: Mapped[IntegrationSystem] = mapped_column(_enum(IntegrationSystem, "integration_system"), primary_key=True)
    outage: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    next_number: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    loaded_at: Mapped[datetime] = _created()


# ---------------------------------------------------------------- źródła, operacje AI, propozycje (ADR-19, ADR-20)


class Source(Base):
    """Źródło wiedzy (transkrypt, dokument, notatka) podzielone na fragmenty. Oryginalny plik nie jest
    przechowywany (Z8-2) — treść składa się z fragmentów, co wystarcza do cytatów."""

    __tablename__ = "sources"
    __table_args__ = (UniqueConstraint("project_id", "content_sha256"),)

    id: Mapped[uuid.UUID] = _pk()
    workspace_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False, index=True
    )
    project_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True
    )
    # NULL = źródło całego projektu (bez wskazanego procesu).
    process_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("processes.id", ondelete="SET NULL"))
    kind: Mapped[SourceKind] = mapped_column(_enum(SourceKind, "source_kind"), nullable=False)
    title: Mapped[str] = mapped_column(String(300), nullable=False)
    filename: Mapped[str | None] = mapped_column(String(255))
    media_type: Mapped[str] = mapped_column(String(100), nullable=False)
    content_sha256: Mapped[str] = mapped_column(String(64), nullable=False)
    # Data spotkania, uczestnicy, origin_ref (np. plik z bazy transkryptów).
    meta: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict, nullable=False)
    fragment_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    created_by: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    created_at: Mapped[datetime] = _created()
    archived: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false", nullable=False)

    fragments: Mapped[list["SourceFragment"]] = relationship(
        order_by="SourceFragment.seq", cascade="all, delete-orphan", lazy="select"
    )


class SourceFragment(Base):
    """Fragment źródła: wypowiedź (mówca, czas) albo akapit. Cytaty propozycji wskazują fragmenty."""

    __tablename__ = "source_fragments"
    __table_args__ = (UniqueConstraint("source_id", "seq"),)

    id: Mapped[uuid.UUID] = _pk()
    source_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("sources.id", ondelete="CASCADE"), nullable=False, index=True
    )
    seq: Mapped[int] = mapped_column(Integer, nullable=False)
    speaker: Mapped[str | None] = mapped_column(String(200))
    start_ms: Mapped[int | None] = mapped_column(Integer)
    end_ms: Mapped[int | None] = mapped_column(Integer)
    text: Mapped[str] = mapped_column(Text, nullable=False)


class AiOperation(Base):
    """Operacja AI — jednocześnie zadanie w kolejce (ADR-20) i rejestr zużycia: tokeny, koszt, czas, wynik.

    Liczniki akceptacji i odrzuceń wylicza się z propozycji (jedno źródło prawdy)."""

    __tablename__ = "ai_operations"
    __table_args__ = (Index("ix_ai_operations_status_created", "status", "created_at"),)

    id: Mapped[uuid.UUID] = _pk()
    workspace_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False, index=True
    )
    project_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True
    )
    kind: Mapped[AiOperationKind] = mapped_column(_enum(AiOperationKind, "ai_operation_kind"), nullable=False)
    status: Mapped[AiOperationStatus] = mapped_column(
        _enum(AiOperationStatus, "ai_operation_status"), default=AiOperationStatus.queued, nullable=False
    )
    requested_by: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    source_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("sources.id", ondelete="SET NULL"), index=True)
    # Asystent w edytorze (ADR-25): storka (pusta przy nowej), wejście (szkic) i jego odcisk do pamięci wyników.
    artifact_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("artifacts.id", ondelete="SET NULL"), index=True)
    input: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict, server_default="{}", nullable=False)
    input_hash: Mapped[str | None] = mapped_column(String(64), index=True)
    # Zapytania do dostawcy razem z ponowieniami i modelem zapasowym — podstawa dziennego limitu (ADR-25).
    requests: Mapped[int] = mapped_column(Integer, default=0, server_default="0", nullable=False)
    # Te same próby w podziale na modele: {model, requests, unreported, unreported_input_tokens (szacunek)}.
    # Pusta w starszych operacjach — wtedy wszystkie zapytania liczą się na `model`.
    model_calls: Mapped[list[dict[str, Any]] | None] = mapped_column(JSONB)
    skill: Mapped[str] = mapped_column(String(80), nullable=False)
    skill_version: Mapped[str | None] = mapped_column(String(64))
    provider: Mapped[str | None] = mapped_column(String(40))
    model: Mapped[str | None] = mapped_column(String(80))
    # Routing (ADR-26): poziom modelu z rodzaju operacji i dostawca — główny albo zapasowy (za zgodą analityka).
    tier: Mapped[AiTier | None] = mapped_column(_enum(AiTier, "ai_tier"))
    provider_slot: Mapped[AiProviderSlot] = mapped_column(
        _enum(AiProviderSlot, "ai_provider_slot"),
        default=AiProviderSlot.primary,
        server_default=AiProviderSlot.primary.value,
        nullable=False,
    )
    input_tokens: Mapped[int | None] = mapped_column(Integer)
    output_tokens: Mapped[int | None] = mapped_column(Integer)
    cache_read_tokens: Mapped[int | None] = mapped_column(Integer)
    cache_write_tokens: Mapped[int | None] = mapped_column(Integer)
    estimated_input_tokens: Mapped[int | None] = mapped_column(Integer)
    cost: Mapped[float | None] = mapped_column(Numeric(12, 6, asdecimal=False))
    latency_ms: Mapped[int | None] = mapped_column(Integer)
    error: Mapped[str | None] = mapped_column(Text)
    # proposed, dropped (odrzucone przez walidację), retries, not_extracted, assumptions
    result_summary: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict, nullable=False)
    created_at: Mapped[datetime] = _created()
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class Proposal(Base):
    """Propozycja AI w skrzynce: nowy element, aktualizacja istniejącego albo pytanie do biznesu.

    Niezmienna poza decyzją analityka; „popraw i akceptuj” zapisuje poprawioną treść w wersji artefaktu."""

    __tablename__ = "proposals"
    __table_args__ = (
        Index("ix_proposals_project_status", "project_id", "status"),
        CheckConstraint("origin = 'integration' OR operation_id IS NOT NULL", name="operation"),
    )

    id: Mapped[uuid.UUID] = _pk()
    # Pochodzenie (ADR-30): AI (z operacją) albo integracja (bez operacji — nie liczy się do „Zużycia AI”).
    origin: Mapped[ProposalOrigin] = mapped_column(
        _enum(ProposalOrigin, "proposal_origin"),
        default=ProposalOrigin.ai,
        server_default=ProposalOrigin.ai.value,
        nullable=False,
    )
    operation_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("ai_operations.id", ondelete="CASCADE"), index=True
    )
    # Integracja: powiązanie, którego dotyczy aktualizacja albo konflikt, i element systemu
    # ({system, external_id, url, revision, remote_hash, …}).
    external_link_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("external_links.id", ondelete="SET NULL"), index=True
    )
    external_ref: Mapped[dict[str, Any] | None] = mapped_column(JSONB)
    workspace_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False, index=True
    )
    project_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("projects.id", ondelete="CASCADE"), nullable=False)
    source_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("sources.id", ondelete="SET NULL"), index=True)
    # Identyfikator nadany przez model w obrębie operacji (N-01), do odwołań między propozycjami.
    ref: Mapped[str] = mapped_column(String(20), nullable=False)
    kind: Mapped[ProposalKind] = mapped_column(_enum(ProposalKind, "proposal_kind"), nullable=False)
    artifact_type: Mapped[ArtifactType | None] = mapped_column(_enum(ArtifactType, "artifact_type"))
    target_artifact_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("artifacts.id", ondelete="SET NULL"))
    # Wersja celu w chwili propozycji — inna wersja przy decyzji = propozycja nieaktualna.
    target_version: Mapped[int | None] = mapped_column(Integer)
    # Pytanie: klucz istniejącej storki (A-01) albo ref propozycji storki z tej samej operacji (N-01).
    story_ref: Mapped[str | None] = mapped_column(String(40))
    step_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("process_steps.id", ondelete="SET NULL"))
    payload: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict, nullable=False)
    # [{fragment_id, seq, quote}]
    citations: Mapped[list[dict[str, Any]]] = mapped_column(JSONB, default=list, nullable=False)
    confidence: Mapped[float | None] = mapped_column(Float)
    status: Mapped[ProposalStatus] = mapped_column(
        _enum(ProposalStatus, "proposal_status"), default=ProposalStatus.pending, nullable=False
    )
    decided_by: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    decided_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    decision_note: Mapped[str | None] = mapped_column(String(500))
    result_artifact_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("artifacts.id", ondelete="SET NULL"))
    created_at: Mapped[datetime] = _created()


class IntegrationOutbox(Base):
    """Zadanie wysyłki z AWB do systemu zewnętrznego (outbox, ADR-30).

    Zapisywane w transakcji żądania; wysyła je wątek roboczy (ADR-20) z ponawianiem 1, 5, 15, 60 minut. Treść
    budowana jest w chwili wysyłki (zawsze aktualna); `content_hash` — odcisk treści z chwili zlecenia, do podglądu.
    """

    __tablename__ = "integration_outbox"
    __table_args__ = (Index("ix_integration_outbox_status_next", "status", "next_attempt_at"),)

    id: Mapped[uuid.UUID] = _pk()
    workspace_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False, index=True
    )
    project_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True
    )
    system: Mapped[IntegrationSystem] = mapped_column(_enum(IntegrationSystem, "integration_system"), nullable=False)
    # push_story (storka → nowe zgłoszenie albo zmiany) | push_link (zmiany powiązania) | publish (strona w Confluence)
    action: Mapped[str] = mapped_column(String(20), nullable=False)
    # Przedmiot wysyłki — jedno otwarte zadanie na przedmiot (kolejne zlecenie aktualizuje istniejące).
    subject_key: Mapped[str] = mapped_column(String(200), nullable=False)
    subject_label: Mapped[str] = mapped_column(String(300), nullable=False)
    artifact_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("artifacts.id", ondelete="CASCADE"))
    link_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("external_links.id", ondelete="SET NULL"))
    # force, subject, process_id, artifact_ids, kind, title, space, parent_id, parent_title
    payload: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict, nullable=False)
    content_hash: Mapped[str | None] = mapped_column(String(64))
    status: Mapped[OutboxStatus] = mapped_column(
        _enum(OutboxStatus, "outbox_status"), default=OutboxStatus.queued, nullable=False
    )
    attempts: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    next_attempt_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    last_attempt_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    last_error: Mapped[str | None] = mapped_column(Text)
    sent_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    result_external_id: Mapped[str | None] = mapped_column(String(200))
    requested_by: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    created_at: Mapped[datetime] = _created()
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
