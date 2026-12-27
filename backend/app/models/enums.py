"""Słowniki wartości używane w modelu domeny."""

from enum import StrEnum


class Role(StrEnum):
    """Rola użytkownika w przestrzeni roboczej. Kolejność = rosnące uprawnienia."""

    viewer = "viewer"  # czytelnik
    contributor = "contributor"  # kontrybutor: PO, architekt, developer — czyta i komentuje
    analyst = "analyst"  # analityk: zmienia model wymagań
    owner = "owner"  # właściciel: zarządza członkami i konfiguracją

    @property
    def level(self) -> int:
        return list(Role).index(self)


class ArtifactType(StrEnum):
    story = "story"
    rule = "rule"
    term = "term"
    data_object = "data_object"
    component = "component"
    nfr = "nfr"
    question = "question"
    decision = "decision"


class ArtifactStatus(StrEnum):
    """Statusy artefaktów. Storki mają przepływ pracy analitycznej (ADR-13), elementy biblioteki — prosty cykl."""

    draft = "draft"  # szkic (storka i biblioteka)
    # przepływ storki
    in_analysis = "in_analysis"
    in_review = "in_review"
    changes_requested = "changes_requested"
    approved = "approved"
    handed_over = "handed_over"  # przekazana do realizacji (Jira)
    on_hold = "on_hold"
    cancelled = "cancelled"
    # cykl elementu biblioteki
    active = "active"  # obowiązuje
    archived = "archived"  # wycofany


STORY_STATUSES = (
    ArtifactStatus.draft,
    ArtifactStatus.in_analysis,
    ArtifactStatus.in_review,
    ArtifactStatus.changes_requested,
    ArtifactStatus.approved,
    ArtifactStatus.handed_over,
    ArtifactStatus.on_hold,
    ArtifactStatus.cancelled,
)
LIBRARY_STATUSES = (ArtifactStatus.draft, ArtifactStatus.active, ArtifactStatus.archived)
CLOSED_STATUSES = frozenset({ArtifactStatus.cancelled, ArtifactStatus.archived})


class QuestionStatus(StrEnum):
    open = "open"  # otwarte
    asked = "asked"  # zadane biznesowi
    answered = "answered"  # odpowiedziane — analityk musi uwzględnić i zamknąć
    closed = "closed"  # zamknięte
    obsolete = "obsolete"  # nieaktualne


OPEN_QUESTION_STATUSES = frozenset({QuestionStatus.open, QuestionStatus.asked, QuestionStatus.answered})


class QuestionEntryKind(StrEnum):
    answer = "answer"  # odpowiedź biznesu
    clarification = "clarification"  # doprecyzowanie
    note = "note"  # notatka


class RelationType(StrEnum):
    """Relacje są skierowane: źródło → cel. Źródło zależy od celu (zmiana celu dotyczy źródła)."""

    realizes = "realizes"  # storka realizuje (krok procesu reprezentowany artefaktem / inną storkę)
    depends_on = "depends_on"
    applies = "applies"  # stosuje regułę
    uses_term = "uses_term"
    touches = "touches"  # dotyka komponentu
    consumes = "consumes"  # konsumuje obiekt danych
    produces = "produces"  # produkuje obiekt danych (nie przenosi zależności)
    blocks = "blocks"  # pytanie blokuje storkę
    constrained_by = "constrained_by"  # ograniczona przez NFR
    derived_from = "derived_from"


# Relacje, przy których zmiana celu oznacza konieczność przeglądu źródła.
DEPENDENCY_RELATIONS = frozenset(
    {
        RelationType.realizes,
        RelationType.depends_on,
        RelationType.applies,
        RelationType.uses_term,
        RelationType.touches,
        RelationType.consumes,
        RelationType.constrained_by,
        RelationType.derived_from,
    }
)


# Etykiety relacji do komunikatów dla użytkownika (np. w historii zmian).
RELATION_LABEL_PL = {
    RelationType.realizes: "realizuje",
    RelationType.depends_on: "zależy od",
    RelationType.applies: "stosuje regułę",
    RelationType.uses_term: "używa pojęcia",
    RelationType.touches: "dotyka komponentu",
    RelationType.consumes: "konsumuje",
    RelationType.produces: "produkuje",
    RelationType.blocks: "blokuje",
    RelationType.constrained_by: "jest ograniczony przez",
    RelationType.derived_from: "wywodzi się z",
}


# Typ w bierniku — do opisów w historii („Utworzono storkę A-07”), żeby nie mieszać języków („story”, „rule”).
TYPE_ACCUSATIVE_PL = {
    "story": "storkę",
    "rule": "regułę",
    "term": "pojęcie",
    "data_object": "obiekt danych",
    "component": "komponent",
    "nfr": "wymaganie niefunkcjonalne",
    "question": "pytanie",
    "decision": "decyzję",
}
STATUS_LABEL_PL = {
    "draft": "szkic",
    "in_analysis": "w analizie",
    "in_review": "do weryfikacji",
    "changes_requested": "do poprawy",
    "approved": "zatwierdzona",
    "handed_over": "przekazana do realizacji",
    "on_hold": "wstrzymana",
    "cancelled": "anulowana",
    "active": "obowiązuje",
    "archived": "wycofany",
}
ROLE_LABEL_PL = {"viewer": "czytelnik", "contributor": "kontrybutor", "analyst": "analityk", "owner": "lider zespołu"}
QUESTION_STATUS_LABEL_PL = {
    "open": "otwarte",
    "asked": "zadane",
    "answered": "odpowiedziane",
    "closed": "zamknięte",
    "obsolete": "nieaktualne",
}
# Słownik adresatów pytań do biznesu (wspólny dla projektów; później konfigurowalny per projekt).
QUESTION_ADDRESSEES = [
    "Biznes/Produkt",
    "Ryzyko",
    "Compliance",
    "Prawny",
    "IT/Architektura",
    "Bezpieczeństwo",
    "Operacje",
    "Dane/Raportowanie",
]
QUESTION_ENTRY_LABEL_PL = {"answer": "odpowiedź biznesu", "clarification": "doprecyzowanie", "note": "notatka"}


class RelationStatus(StrEnum):
    ok = "ok"
    suspect = "suspect"  # cel zmienił się od chwili powiązania


class Origin(StrEnum):
    human = "human"
    ai = "ai"
    import_ = "import"
    system = "system"


class IntegrationSystem(StrEnum):
    """Systemy zewnętrzne, z którymi AWB wymienia dane (ADR-21). Implementacja: symulacja albo prawdziwe API."""

    jira = "jira"
    confluence = "confluence"
    teams = "teams"


INTEGRATION_SYSTEM_LABEL_PL = {"jira": "Jira", "confluence": "Confluence", "teams": "Microsoft Teams"}


class LinkDirection(StrEnum):
    """Kierunek, w którym powstało powiązanie z systemem zewnętrznym."""

    outbound = "outbound"  # wysłane z AWB (storka przekazana do Jiry, strona opublikowana w Confluence)
    inbound = "inbound"  # pobrane do AWB (import zgłoszenia lub strony, powiązanie z istniejącym artefaktem)


LINK_DIRECTION_LABEL_PL = {"outbound": "wysłane z AWB", "inbound": "pobrane do AWB"}


class SyncStatus(StrEnum):
    """Stan synchronizacji powiązania — wyliczany przy odczycie (porównanie treści), nie zapisywany w bazie."""

    synced = "synced"  # treść w AWB i w systemie jest taka sama
    local_changes = "local_changes"  # zmieniono w AWB od ostatniej synchronizacji
    remote_changes = "remote_changes"  # zmieniono w systemie zewnętrznym
    conflict = "conflict"  # zmieniono po obu stronach
    unavailable = "unavailable"  # system nie odpowiada
    missing = "missing"  # element nie istnieje już w systemie


SYNC_STATUS_LABEL_PL = {
    "synced": "zsynchronizowane",
    "local_changes": "zmiany w AWB",
    "remote_changes": "zmiany w systemie",
    "conflict": "konflikt",
    "unavailable": "system niedostępny",
    "missing": "usunięte w systemie",
}


class OutboxStatus(StrEnum):
    """Stan zadania wysyłki do systemu zewnętrznego (outbox, ADR-30)."""

    queued = "queued"  # czeka na wątek roboczy
    retrying = "retrying"  # nieudana próba — kolejna o `next_attempt_at`
    sent = "sent"
    failed = "failed"  # po wyczerpaniu prób albo odrzucone przez system — ponowienie ręczne


OUTBOX_STATUS_LABEL_PL = {
    "queued": "w kolejce",
    "retrying": "ponawianie",
    "sent": "wysłane",
    "failed": "błąd — ponów ręcznie",
}


# ---------------------------------------------------------------- źródła, operacje AI, propozycje (ADR-19, ADR-20)


class SourceKind(StrEnum):
    """Rodzaj źródła wiedzy, z którego AI wyciąga propozycje."""

    transcript = "transcript"  # transkrypt spotkania (VTT, SRT, eksport TXT z Teams)
    document = "document"  # dokument tekstowy (TXT, Markdown)
    note = "note"  # wklejony tekst, np. notatka ze spotkania


SOURCE_KIND_LABEL_PL = {"transcript": "transkrypt", "document": "dokument", "note": "notatka"}


class AiOperationKind(StrEnum):
    extract_from_source = "extract_from_source"  # ekstrakcja propozycji ze źródła (skill ba-transcript-extract)
    # Asystent AI w edytorze storki (iteracja 10, ADR-25): propozycje zmian do szkicu, nie do bazy.
    story_quality = "story_quality"  # oceń storkę (ba-story-quality, jedna storka)
    story_criteria = "story_criteria"  # uzupełnij kryteria akceptacji (ba-story-assist, tryb criteria)
    story_draft = "story_draft"  # zredaguj storkę ze szkicu (ba-story-assist, tryb draft)
    # Operacje AI w pracy analityka (iteracja 17, ADR-33): wynik zawsze do istniejącego miejsca decyzji.
    story_rule_update = "story_rule_update"  # dostosuj storkę do zmiany reguły / pojęcia (ba-story-update)
    story_questions = "story_questions"  # pytania do biznesu dla storki: luki albo Compliance (ba-gap-discovery)
    story_test_scenarios = "story_test_scenarios"  # scenariusze testowe z kryteriów (ba-test-scenarios)
    step_suggest = "step_suggest"  # krok procesu dla propozycji z integracji bez kroku (ba-step-suggest)
    library_draft = "library_draft"  # treść elementu biblioteki z kandydata (ba-library-draft)
    # AI Coach (ADR-40): podsumowanie porad liczonych skryptem z panelu „Zużycie AI” (ba-ai-coach), na żądanie.
    coach_summary = "coach_summary"


AI_OPERATION_KIND_LABEL_PL = {
    "extract_from_source": "ekstrakcja ze źródła",
    "story_quality": "ocena storki",
    "story_criteria": "uzupełnienie kryteriów akceptacji",
    "story_draft": "storka ze szkicu",
    "story_rule_update": "dostosowanie storki do zmiany",
    "story_questions": "pytania do biznesu dla storki",
    "story_test_scenarios": "scenariusze testowe",
    "step_suggest": "podpowiedź kroku procesu",
    "library_draft": "treść elementu biblioteki",
    "coach_summary": "podsumowanie AI Coacha",
}
# Operacje na jednej storce — potok asystenta (services/story_ai.py, ADR-25 i ADR-33).
STORY_AI_KINDS = (
    AiOperationKind.story_quality,
    AiOperationKind.story_criteria,
    AiOperationKind.story_draft,
    AiOperationKind.story_rule_update,
    AiOperationKind.story_questions,
    AiOperationKind.story_test_scenarios,
)
# Operacje na projekcie bez storki (services/ai_actions.py, ADR-33).
PROJECT_AI_KINDS = (AiOperationKind.step_suggest, AiOperationKind.library_draft, AiOperationKind.coach_summary)


class AiOperationStatus(StrEnum):
    queued = "queued"
    running = "running"
    succeeded = "succeeded"
    failed = "failed"


AI_OPERATION_STATUS_LABEL_PL = {"queued": "w kolejce", "running": "w toku", "succeeded": "zakończona", "failed": "błąd"}


class AiTier(StrEnum):
    """Poziom modelu (ADR-26): rodzaj operacji → poziom → model z konfiguracji."""

    small = "small"
    medium = "medium"
    large = "large"


AI_TIER_LABEL_PL = {"small": "mały", "medium": "średni", "large": "duży"}


class AiProviderSlot(StrEnum):
    """Dostawca operacji (ADR-26): główny albo zapasowy — zapasowy tylko po zgodzie analityka."""

    primary = "primary"
    secondary = "secondary"


AI_PROVIDER_SLOT_LABEL_PL = {"primary": "główny", "secondary": "zapasowy"}


class ProposalKind(StrEnum):
    new_artifact = "new_artifact"  # nowa storka, reguła, pojęcie…
    update_artifact = "update_artifact"  # nowa wersja istniejącego artefaktu
    new_question = "new_question"  # pytanie do biznesu w storce
    draft_change = "draft_change"  # zmiana w szkicu storki z edytora (ADR-25) — nie trafia do skrzynki


# Status ustalenia w rozmowie (ADR-24) — osobno od pewności odczytu modelu. Nie jest kolumną w bazie:
# zapisywany w treści propozycji (`payload.finding_status`) i w przebiegu ustaleń operacji.
FINDING_STATUSES = ("confirmed", "proposed", "assumption", "open", "rejected")
FINDING_STATUS_LABEL_PL = {
    "confirmed": "potwierdzone",
    "proposed": "propozycja",
    "assumption": "założenie",
    "open": "otwarte",
    "rejected": "odrzucone",
}


PROPOSAL_KIND_LABEL_PL = {
    "new_artifact": "nowy element",
    "update_artifact": "możliwa aktualizacja",
    "new_question": "pytanie do biznesu",
    "draft_change": "zmiana w szkicu storki",
}


class ProposalOrigin(StrEnum):
    """Skąd przyszła propozycja (ADR-30): wynik operacji AI albo integracji (zgłoszenie z Jiry, zmiana w systemie)."""

    ai = "ai"
    integration = "integration"


PROPOSAL_ORIGIN_LABEL_PL = {"ai": "AI", "integration": "integracja"}


class ProposalStatus(StrEnum):
    pending = "pending"  # czeka na decyzję analityka
    accepted = "accepted"
    edited = "edited"  # zaakceptowana z poprawką
    rejected = "rejected"
    superseded = "superseded"  # cel aktualizacji zmienił się po powstaniu propozycji


PROPOSAL_STATUS_LABEL_PL = {
    "pending": "do decyzji",
    "accepted": "zaakceptowana",
    "edited": "zaakceptowana z poprawką",
    "rejected": "odrzucona",
    "superseded": "nieaktualna",
}
# Powody odrzucenia podpowiadane w interfejsie (analityk może wpisać własny).
PROPOSAL_REJECT_REASONS = ["poza zakresem", "duplikat", "błędna interpretacja", "już zadane"]


# Planowanie (ADR-27) — stany liczone przy odczycie (nie w bazie): stan sprintu i stan terminu gotowości storki.
SPRINT_STATE_LABEL_PL = {
    "undated": "bez dat",
    "planned": "planowany",
    "active": "trwa",
    "to_close": "do zamknięcia",
    "overdue": "przeterminowany",
    "closed": "zamknięty",
}
DUE_STATE_LABEL_PL = {
    "ok": "w terminie",
    "due_soon": "zbliża się termin",
    "overdue": "po terminie",
    "done_on_time": "gotowa na czas",
    "done_late": "gotowa po terminie",
    "none": "bez terminu",
}


def plural_pl(n: int, one: str, few: str, many: str) -> str:
    """Polska odmiana po liczbie: 1 propozycja, 2–4 propozycje, 5 propozycji (12–14 → „many”)."""
    if n == 1:
        return one
    return few if 2 <= n % 10 <= 4 and not 12 <= n % 100 <= 14 else many


def count_pl(n: int, one: str, few: str, many: str) -> str:
    """Liczba z odmienionym słowem: „1 propozycja”, „3 propozycje”, „5 propozycji”."""
    return f"{n} {plural_pl(n, one, few, many)}"


PROPOSALS_NOM = ("propozycja", "propozycje", "propozycji")
PROPOSALS_ACC = ("propozycję", "propozycje", "propozycji")
