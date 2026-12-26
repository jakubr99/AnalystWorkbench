import { useState } from "react";
import { Link, useParams, useSearchParams } from "react-router-dom";
import type { Schemas } from "../api/client";
import { useSources } from "../api/hooks";
import { ProposalList } from "../components/Proposals";
import { canEdit, TYPE_LABEL } from "../lib/labels";
import { useMyRole } from "../lib/context";
import { AiViews } from "./Sources";

const TYPES: Schemas["ArtifactType"][] = [
  "story",
  "rule",
  "term",
  "nfr",
  "decision",
];

/** Filtr pochodzenia: AI albo konkretny system zewnętrzny (ADR-30). Wartość w adresie: `?pochodzenie=jira`. */
const ORIGINS = [
  { value: "", label: "wszystkie pochodzenia" },
  { value: "ai", label: "AI (ze źródeł)" },
  { value: "jira", label: "Jira" },
  { value: "confluence", label: "Confluence" },
] as const;

/** Skrzynka propozycji: wszystko, co zaproponował model albo system zewnętrzny, czeka tu na decyzję analityka (ADR-19, ADR-30). */
export function Proposals() {
  const { workspaceId, projectId } = useParams();
  const role = useMyRole(workspaceId);
  const editable = canEdit(role);
  const sources = useSources(projectId);
  const [status, setStatus] = useState<"pending" | "all">("pending");
  // „question” = pytania do biznesu (propozycje bez typu artefaktu; filtr po rodzaju propozycji).
  const [type, setType] = useState<Schemas["ArtifactType"] | "question" | "">("");
  const [sourceId, setSourceId] = useState("");
  const [params, setParams] = useSearchParams();
  const origin = ORIGINS.some((o) => o.value === params.get("pochodzenie")) ? (params.get("pochodzenie") ?? "") : "";
  const setOrigin = (v: string) => {
    const next = new URLSearchParams(params);
    if (v) next.set("pochodzenie", v);
    else next.delete("pochodzenie");
    setParams(next, { replace: true });
  };
  return (
    <>
      <AiViews current="propozycje" />
      <h1>Propozycje</h1>
      <p className="lead">
        Storki, reguły, pojęcia, decyzje i pytania zaproponowane przez AI na
        podstawie{" "}
        <Link to={`/w/${workspaceId}/p/${projectId}/zrodla`}>źródeł</Link> oraz
        zgłoszenia i zmiany pobrane z Jiry i Confluence (
        <Link to={`/w/${workspaceId}/p/${projectId}/integracje`}>Integracje</Link>
        ). Nic nie trafia do modelu wymagań bez Twojej decyzji: zaakceptuj,
        popraw albo odrzuć z powodem. Propozycja AI pokazuje cytaty, na których
        się opiera, a propozycja z integracji — zgłoszenie albo różnice wersji.
      </p>
      {role === "viewer" && (
        <div className="notice plain">
          Propozycje zawierają dosłowne cytaty ze spotkań, dlatego widzą je
          osoby od roli kontrybutora — tak samo jak treść źródeł.
        </div>
      )}
      {role !== "viewer" && !editable && (
        <div className="notice plain">
          Masz dostęp tylko do odczytu — decyzje podejmuje analityk albo lider
          zespołu.
        </div>
      )}
      <div className="filters" role="group" aria-label="Filtry propozycji">
        <div className="segmented" role="group" aria-label="Stan">
          <button
            type="button"
            aria-pressed={status === "pending"}
            onClick={() => setStatus("pending")}
          >
            Do decyzji
          </button>
          <button
            type="button"
            aria-pressed={status === "all"}
            onClick={() => setStatus("all")}
          >
            Wszystkie
          </button>
        </div>
        <select
          aria-label="Typ"
          value={type}
          onChange={(e) =>
            setType(e.target.value as Schemas["ArtifactType"] | "question" | "")
          }
        >
          <option value="">wszystkie typy</option>
          {TYPES.map((t) => (
            <option key={t} value={t}>
              {TYPE_LABEL[t]}
            </option>
          ))}
          <option value="question">Pytanie</option>
        </select>
        <select
          aria-label="Pochodzenie"
          value={origin}
          onChange={(e) => setOrigin(e.target.value)}
        >
          {ORIGINS.map((o) => (
            <option key={o.value} value={o.value}>
              {o.label}
            </option>
          ))}
        </select>
        <select
          aria-label="Źródło"
          value={sourceId}
          onChange={(e) => setSourceId(e.target.value)}
        >
          <option value="">wszystkie źródła</option>
          {(sources.data ?? []).map((s) => (
            <option key={s.id} value={s.id}>
              {s.title}
            </option>
          ))}
        </select>
      </div>
      {role && role !== "viewer" && (
        <ProposalList
          projectId={projectId!}
          editable={editable}
          query={{
            ...(status === "all"
              ? { all_statuses: true }
              : { status: "pending" }),
            ...(type === "question" ? { kind: "new_question" as const } : type ? { type } : {}),
            ...(sourceId ? { source_id: sourceId } : {}),
            ...(origin === "ai"
              ? { origin: "ai" as const }
              : origin
                ? { origin: "integration" as const, system: origin }
                : {}),
          }}
          empty={
            status === "pending"
              ? "Brak propozycji do decyzji. Dodaj źródło (np. transkrypt spotkania) i uruchom ekstrakcję."
              : "Brak propozycji spełniających filtr."
          }
        />
      )}
    </>
  );
}
