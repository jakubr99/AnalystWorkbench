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
  active: "aktywny",
  archived: "zarchiwizowany",
};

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
  owner: "właściciel",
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
