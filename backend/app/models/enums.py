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
