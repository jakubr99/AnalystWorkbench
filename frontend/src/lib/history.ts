export const PAGE = 20;

/** Kategorie filtrów historii → prefiksy akcji w dzienniku. */
export const HISTORY_FILTERS: [string, string, string[]][] = [
  ["all", "Wszystko", []],
  ["content", "Treść", ["artifact.updated", "artifact.created"]],
  ["status", "Status i metadane", ["artifact.status_changed", "artifact.metadata_changed"]],
  ["planning", "Sprint i termin", ["artifact.planning_changed"]],
  ["relations", "Powiązania", ["relation."]],
  ["questions", "Pytania", ["question."]],
  ["notes", "Notatki", ["note."]],
  ["freshness", "Aktualizacja", ["freshness.", "artifact.reviewed"]],
  ["integrations", "Integracje", ["integration."]],
];
