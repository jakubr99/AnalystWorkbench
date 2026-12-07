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
    draft = "draft"
    active = "active"
    archived = "archived"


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


STATUS_LABEL_PL = {"draft": "szkic", "active": "aktywny", "archived": "zarchiwizowany"}


class RelationStatus(StrEnum):
    ok = "ok"
    suspect = "suspect"  # cel zmienił się od chwili powiązania


class Origin(StrEnum):
    human = "human"
    ai = "ai"
    import_ = "import"
    system = "system"
