import type { Schemas } from "../api/client";

export const TYPE_LABEL: Record<Schemas["ArtifactType"], string> = {
  story: "User story",
  rule: "Reguła",
  term: "Pojęcie",
  data_object: "Obiekt danych",
  component: "Komponent",
  nfr: "Wymaganie niefunkcjonalne",
  question: "Pytanie",
  decision: "Decyzja",
};

export const STATUS_LABEL: Record<Schemas["ArtifactStatus"], string> = {
  draft: "szkic",
  in_analysis: "w analizie",
  in_review: "do weryfikacji",
  changes_requested: "do poprawy",
  approved: "zatwierdzona",
  handed_over: "przekazana do realizacji",
  on_hold: "wstrzymana",
  cancelled: "anulowana",
  active: "obowiązuje",
  archived: "wycofany",
};

/** Kolejność statusów storki w przepływie pracy analitycznej (ADR-13). */
/** Statusy storki, których zamknięcie sprintu nie przenosi — gotowe i bez terminu; zgodne z READY | NO_DUE w backend/app/services/planning.py. */
/** Storki, do których nie dodajemy nowych pytań do biznesu (zgodnie z backendem: services/questions.NO_NEW_QUESTIONS). */
export const NO_NEW_QUESTIONS_STATUSES: Schemas["ArtifactStatus"][] = ["cancelled", "handed_over", "on_hold"];
export const CLOSE_KEEPS_STATUSES: Schemas["ArtifactStatus"][] = ["approved", "handed_over", "on_hold", "cancelled"];

export const STORY_STATUSES: Schemas["ArtifactStatus"][] = [
  "draft",
  "in_analysis",
  "in_review",
  "changes_requested",
  "approved",
  "handed_over",
  "on_hold",
  "cancelled",
];

export const QUESTION_STATUS_LABEL: Record<Schemas["QuestionStatus"], string> = {
  open: "otwarte",
  asked: "zadane",
  answered: "odpowiedziane",
  closed: "zamknięte",
  obsolete: "nieaktualne",
};
export const QUESTION_STATUSES = Object.keys(QUESTION_STATUS_LABEL) as Schemas["QuestionStatus"][];
export const OPEN_QUESTION: Schemas["QuestionStatus"][] = ["open", "asked", "answered"];

export const ENTRY_KIND_LABEL: Record<Schemas["QuestionEntryKind"], string> = {
  answer: "odpowiedź biznesu",
  clarification: "doprecyzowanie",
  note: "notatka",
};

export const PRIORITY_LABEL: Record<string, string> = { krytyczny: "krytyczny", wysoki: "wysoki", sredni: "średni", niski: "niski" };

/** Relacja skierowana źródło → cel; etykieta z perspektywy źródła i celu. */
export const RELATION_LABEL: Record<Schemas["RelationType"], { out: string; in: string }> = {
  realizes: { out: "realizuje", in: "realizowany przez" },
  depends_on: { out: "zależy od", in: "jest wymagany przez" },
  applies: { out: "stosuje regułę", in: "stosowana przez" },
  uses_term: { out: "używa pojęcia", in: "używane przez" },
  touches: { out: "dotyka komponentu", in: "dotykany przez" },
  consumes: { out: "konsumuje", in: "konsumowany przez" },
  produces: { out: "produkuje", in: "produkowany przez" },
  blocks: { out: "blokuje", in: "zablokowany przez" },
  constrained_by: { out: "ograniczony przez", in: "ogranicza" },
  derived_from: { out: "wywodzi się z", in: "źródło dla" },
};

export const ROLE_LABEL: Record<Schemas["Role"], string> = {
  viewer: "czytelnik",
  contributor: "kontrybutor",
  analyst: "analityk",
  owner: "lider zespołu",
};

export const ORIGIN_LABEL: Record<Schemas["Origin"], string> = {
  human: "człowiek",
  ai: "AI",
  import: "import",
  system: "system",
};

const ROLE_ORDER: Schemas["Role"][] = ["viewer", "contributor", "analyst", "owner"];
export const canEdit = (role?: Schemas["Role"] | null) => !!role && ROLE_ORDER.indexOf(role) >= 2;

const dateFmt = new Intl.DateTimeFormat("pl-PL", { dateStyle: "medium", timeStyle: "short" });
export const formatDate = (iso: string) => dateFmt.format(new Date(iso));

/** Kryteria akceptacji są przechowywane w atrybutach artefaktu jako lista tekstów. */
export function acceptanceCriteria(attributes: Record<string, unknown> | undefined): string[] {
  const ac = attributes?.acceptance_criteria;
  return Array.isArray(ac) ? ac.filter((x): x is string => typeof x === "string") : [];
}

export const pluralPl = (n: number, one: string, few: string, many: string) =>
  n === 1 ? one : n % 10 >= 2 && n % 10 <= 4 && (n % 100 < 10 || n % 100 >= 20) ? few : many;

export const TYPE_LABEL_PLURAL: Record<Schemas["ArtifactType"], string> = {
  story: "Storki",
  rule: "Reguły",
  term: "Pojęcia",
  question: "Pytania",
  nfr: "Wymagania niefunkcjonalne",
  component: "Komponenty",
  decision: "Decyzje",
  data_object: "Obiekty danych",
};

/** Kolejność typów w bibliotece projektu (storki są na tablicy procesu). */
/** Pytania do biznesu nie należą do biblioteki — są przypięte do storek (iteracja 3). */
export const LIBRARY_TYPES: Schemas["ArtifactType"][] = ["rule", "term", "nfr", "component", "decision", "data_object"];

/** Podpowiedź prefiksu klucza dla nowego artefaktu. */
export const KEY_PREFIX: Record<Schemas["ArtifactType"], string> = {
  story: "S-",
  rule: "R-",
  term: "T-",
  question: "Q-",
  nfr: "NFR-",
  component: "C-",
  decision: "D-",
  data_object: "DO-",
};

/** Następny wolny klucz z danym prefiksem, np. R-03 → R-04 (numeracja dwucyfrowa). */
/** Przedrostek storek projektu (iteracja 18): inicjał właściciela, jeśli projekt go używa, inaczej jedyny wspólny
 *  przedrostek storek projektu (HIPO: „H-”); null — zasada przestrzeni (inicjał używany w przestrzeni albo „S-”). */
export function storyPrefix(projectStoryKeys: string[], letter?: string | null): string | null {
  const prefixes = new Set(projectStoryKeys.filter((k) => k.includes("-")).map((k) => `${k.split("-")[0]}-`));
  if (letter && prefixes.has(`${letter}-`)) return `${letter}-`;
  return prefixes.size === 1 ? [...prefixes][0] : null;
}

export function nextKey(existingKeys: string[], prefix: string): string {
  const nums = existingKeys
    .filter((k) => k.startsWith(prefix))
    .map((k) => Number(/^\d+$/.exec(k.slice(prefix.length))?.[0] ?? NaN))
    .filter((n) => !Number.isNaN(n));
  const n = (nums.length ? Math.max(...nums) : 0) + 1;
  return `${prefix}${String(n).padStart(2, "0")}`;
}

/** Opcje „Dodaj powiązanie” — z perspektywy otwartego artefaktu, w ludzkim języku. */
export type RelationOption = {
  id: string;
  label: string;
  type: Schemas["RelationType"];
  /** true: otwarty artefakt jest źródłem (zależy od wybranego); false: jest celem */
  outgoing: boolean;
  targetTypes?: Schemas["ArtifactType"][];
  help: string;
};

export const RELATION_OPTIONS: RelationOption[] = [
  { id: "depends", label: "zależy od…", type: "depends_on", outgoing: true, help: "Nie da się go zrealizować bez wybranego artefaktu (np. oferta zależy od decyzji kredytowej)." },
  { id: "required", label: "jest wymagany przez…", type: "depends_on", outgoing: false, help: "Wybrany artefakt zależy od tego (odwrotność „zależy od”)." },
  { id: "applies", label: "stosuje regułę…", type: "applies", outgoing: true, targetTypes: ["rule"], help: "Korzysta ze wspólnej reguły — zmiana reguły oznaczy go do aktualizacji." },
  { id: "term", label: "używa pojęcia…", type: "uses_term", outgoing: true, targetTypes: ["term"], help: "Posługuje się pojęciem ze słownika." },
  { id: "nfr", label: "jest ograniczony przez wymaganie…", type: "constrained_by", outgoing: true, targetTypes: ["nfr"], help: "Musi spełnić wymaganie niefunkcjonalne (wydajność, bezpieczeństwo, audyt)." },
  { id: "component", label: "dotyka komponentu…", type: "touches", outgoing: true, targetTypes: ["component"], help: "Wymaga zmian lub integracji z systemem/komponentem." },
  { id: "consumes", label: "konsumuje dane…", type: "consumes", outgoing: true, targetTypes: ["data_object"], help: "Korzysta z obiektu danych wytworzonego gdzie indziej." },
  { id: "produces", label: "produkuje dane…", type: "produces", outgoing: true, targetTypes: ["data_object"], help: "Wytwarza obiekt danych dla kolejnych kroków." },
];

/** Podpowiedzi adresatów pytań do biznesu. */

/** Integracje (ADR-21) — zsynchronizowane z backend/app/models/enums.py. */
export const SYSTEM_LABEL: Record<Schemas["IntegrationSystem"], string> = {
  jira: "Jira",
  confluence: "Confluence",
  teams: "Microsoft Teams",
};

/** Stan synchronizacji; „{system}” zastępujemy nazwą systemu (np. „zmiany w Jirze”). */
export const SYNC_STATUS_LABEL: Record<Schemas["SyncStatus"], string> = {
  synced: "zsynchronizowane",
  local_changes: "zmiany w AWB",
  remote_changes: "zmiany w systemie",
  conflict: "konflikt",
  unavailable: "system niedostępny",
  missing: "usunięte w systemie",
};

/** Odmiana w komunikatach: „do Jiry”, „z Jiry”, „w Jirze”. */
export const SYSTEM_GENITIVE: Record<Schemas["IntegrationSystem"], string> = { jira: "Jiry", confluence: "Confluence", teams: "Teams" };
export const SYSTEM_LOCATIVE: Record<Schemas["IntegrationSystem"], string> = { jira: "Jirze", confluence: "Confluence", teams: "Teams" };

export function syncLabel(status: Schemas["SyncStatus"], system: Schemas["IntegrationSystem"]): string {
  return status === "remote_changes" ? `zmiany w ${SYSTEM_LOCATIVE[system]}` : SYNC_STATUS_LABEL[status];
}

export const DIRECTION_LABEL: Record<Schemas["LinkDirection"], string> = { outbound: "wysłane z AWB", inbound: "pobrane do AWB" };

export const SYNC_TONE: Record<Schemas["SyncStatus"], string> = {
  synced: "ok",
  local_changes: "brand",
  remote_changes: "warn",
  conflict: "danger",
  unavailable: "danger",
  missing: "danger",
};

/* ------------------------------------------------ źródła, operacje AI i propozycje (iteracja 8, ADR-19) */

export const SOURCE_KIND_LABEL: Record<Schemas["SourceKind"], string> = {
  transcript: "transkrypt",
  document: "dokument",
  note: "notatka",
};

export const AI_OPERATION_KIND_LABEL: Record<Schemas["AiOperationKind"], string> = {
  extract_from_source: "ekstrakcja ze źródła",
  story_quality: "ocena storki",
  story_criteria: "uzupełnienie kryteriów akceptacji",
  story_draft: "storka ze szkicu",
  story_rule_update: "dostosowanie storki do zmiany",
  story_questions: "pytania do biznesu dla storki",
  story_test_scenarios: "scenariusze testowe",
  step_suggest: "podpowiedź kroku procesu",
  library_draft: "treść elementu biblioteki",
};

/** Poziom modelu (ADR-26): rodzaj operacji → poziom → model z konfiguracji. */
export const AI_TIER_LABEL: Record<Schemas["AiTier"], string> = { small: "mały", medium: "średni", large: "duży" };

/** Dostawca operacji AI (ADR-26): zapasowy tylko po zgodzie analityka. */
export const AI_PROVIDER_SLOT_LABEL: Record<Schemas["AiProviderSlot"], string> = { primary: "główny", secondary: "zapasowy" };

export const AI_OPERATION_STATUS_LABEL: Record<Schemas["AiOperationStatus"], string> = {
  queued: "w kolejce",
  running: "w toku",
  succeeded: "zakończona",
  failed: "błąd",
};

export const PROPOSAL_KIND_LABEL: Record<Schemas["ProposalKind"], string> = {
  new_artifact: "nowy element",
  update_artifact: "możliwa aktualizacja",
  new_question: "pytanie do biznesu",
  draft_change: "zmiana w szkicu storki",
};

export const PROPOSAL_STATUS_LABEL: Record<Schemas["ProposalStatus"], string> = {
  pending: "do decyzji",
  accepted: "zaakceptowana",
  edited: "zaakceptowana z poprawką",
  rejected: "odrzucona",
  superseded: "nieaktualna",
};

/** Pochodzenie propozycji (ADR-30) — zsynchronizowane z `PROPOSAL_ORIGIN_LABEL_PL`. */
export const PROPOSAL_ORIGIN_LABEL: Record<Schemas["ProposalOrigin"], string> = {
  ai: "AI",
  integration: "integracja",
};

/** Stan zadania wysyłki (outbox, ADR-30) — zsynchronizowane z `OUTBOX_STATUS_LABEL_PL`. */
export const OUTBOX_STATUS_LABEL: Record<Schemas["OutboxStatus"], string> = {
  queued: "w kolejce",
  retrying: "ponawianie",
  sent: "wysłane",
  failed: "błąd — ponów ręcznie",
};

export const OUTBOX_STATUS_TONE: Record<Schemas["OutboxStatus"], string> = {
  queued: "brand",
  retrying: "warn",
  sent: "ok",
  failed: "danger",
};

export const PROPOSAL_STATUS_TONE: Record<Schemas["ProposalStatus"], string> = {
  pending: "brand",
  accepted: "ok",
  edited: "ok",
  rejected: "",
  superseded: "warn",
};

/** Status ustalenia w rozmowie (ADR-24) — osobno od pewności odczytu. Zgodne z FINDING_STATUS_LABEL_PL w backend/app/models/enums.py. */
export type FindingStatus = "confirmed" | "proposed" | "assumption" | "open" | "rejected";

export const FINDING_STATUS_LABEL: Record<FindingStatus, string> = {
  confirmed: "potwierdzone",
  proposed: "propozycja",
  assumption: "założenie",
  open: "otwarte",
  rejected: "odrzucone",
};

export const FINDING_STATUS_TONE: Record<FindingStatus, string> = {
  confirmed: "ok",
  proposed: "warn",
  assumption: "warn",
  open: "brand",
  rejected: "",
};

export const FINDING_STATUS_HINT: Record<FindingStatus, string> = {
  confirmed: "Ustalenie wypowiedziane wprost i potwierdzone w rozmowie",
  proposed: "Ktoś to zaproponował, ale nikt nie zatwierdził — potwierdź przed akceptacją",
  assumption: "Założenie przyjęte roboczo — wymaga formalnego potwierdzenia",
  open: "Sprawa zostawiona do ustalenia",
  rejected: "Pomysł odrzucony albo zastąpiony innym ustaleniem",
};

/** Powody odrzucenia podpowiadane w skrzynce (zgodne z PROPOSAL_REJECT_REASONS w backend/app/models/enums.py). */
export const REJECT_REASONS = ["poza zakresem", "duplikat", "błędna interpretacja", "już zadane"];

/** Czas fragmentu nagrania: 00:02:32. */
export function formatClock(ms?: number | null): string {
  if (ms == null) return "";
  const s = Math.floor(ms / 1000);
  const pad = (n: number) => String(n).padStart(2, "0");
  return `${pad(Math.floor(s / 3600))}:${pad(Math.floor((s % 3600) / 60))}:${pad(s % 60)}`;
}

export const formatTokens = (n?: number | null) => (n == null ? "—" : new Intl.NumberFormat("pl-PL").format(n));

export function formatCost(cost?: number | null): string {
  if (cost == null) return "koszt nieznany";
  if (cost === 0) return "0 USD";
  return `${cost < 0.01 ? cost.toFixed(4) : cost.toFixed(2)} USD`;
}

// ---------------------------------------------------------------- planowanie (ADR-27; zgodne z models/enums.py)

export const SPRINT_STATE_LABEL: Record<Schemas["SprintRef"]["state"], string> = {
  undated: "bez dat",
  planned: "planowany",
  active: "trwa",
  to_close: "do zamknięcia",
  overdue: "przeterminowany",
  closed: "zamknięty",
};
export const SPRINT_STATE_TONE: Record<Schemas["SprintRef"]["state"], string> = {
  undated: "",
  planned: "",
  active: "brand",
  to_close: "warn",
  overdue: "danger",
  closed: "ok",
};

export const DUE_STATE_LABEL: Record<Schemas["ArtifactOut"]["due_state"], string> = {
  ok: "w terminie",
  due_soon: "zbliża się termin",
  overdue: "po terminie",
  done_on_time: "gotowa na czas",
  done_late: "gotowa po terminie",
  none: "bez terminu",
};

const MONTHS_SHORT = ["sty", "lut", "mar", "kwi", "maj", "cze", "lip", "sie", "wrz", "paź", "lis", "gru"];

/** „7 sty” z daty ISO (bez strefy — data kalendarzowa). */
export const shortDate = (iso?: string | null) => {
  if (!iso) return "";
  const [, m, d] = iso.split("-").map(Number);
  return `${d} ${MONTHS_SHORT[m - 1]}`;
};

/** „11–22 sty” albo „28 gru – 3 sty”. */
export const dateRange = (from?: string | null, to?: string | null) => {
  if (!from || !to) return "bez dat";
  const [, m1, d1] = from.split("-").map(Number);
  const [, m2, d2] = to.split("-").map(Number);
  return m1 === m2 ? `${d1}–${d2} ${MONTHS_SHORT[m1 - 1]}` : `${shortDate(from)} – ${shortDate(to)}`;
};

const dniRobocze = (n: number) => pluralPl(n, "dzień roboczy", "dni robocze", "dni roboczych");

/** Znaczek terminu storki: szary „do 7 sty”, pomarańczowy „za 2 dni”, czerwony „3 dni po terminie”. */
export function dueBadge(a: { due?: string | null; due_state: Schemas["ArtifactOut"]["due_state"]; due_days?: number | null }) {
  if (!a.due || a.due_state === "none") return null;
  if (a.due_state === "overdue") {
    const n = Math.abs(a.due_days ?? 0);
    return { tone: "danger", text: n ? `${n} ${dniRobocze(n)} po terminie` : "po terminie", title: `Termin gotowości: ${shortDate(a.due)}` };
  }
  if (a.due_state === "due_soon") {
    const n = a.due_days ?? 0;
    return { tone: "warn", text: n ? `za ${n} ${n === 1 ? "dzień" : "dni"}` : "termin dziś", title: `Termin gotowości: ${shortDate(a.due)}` };
  }
  if (a.due_state === "done_late") return { tone: "", text: "gotowa po terminie", title: `Termin gotowości: ${shortDate(a.due)}` };
  if (a.due_state === "done_on_time") return null;
  return { tone: "", text: `do ${shortDate(a.due)}`, title: "Termin gotowości (storka ma być zatwierdzona)" };
}

/** Klucze elementów „do aktualizacji”; elementy projektów bez dostępu (ADR-32) jako ich liczba. */
export function flaggedKeys(items: { key: string; restricted?: boolean }[]): string {
  const shown = items.filter((f) => !f.restricted).map((f) => f.key);
  const hidden = items.length - shown.length;
  return [...shown, ...(hidden ? [`${hidden} w projektach bez dostępu`] : [])].join(", ");
}
