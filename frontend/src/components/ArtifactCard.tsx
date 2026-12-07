import { useSearchParams } from "react-router-dom";
import type { Artifact, Member } from "../api/client";
import { ownerInitial } from "../lib/context";
import { acceptanceCriteria, TYPE_LABEL } from "../lib/labels";

/** Karta artefaktu — kliknięcie otwiera panel szczegółów (parametr ?a=). */
export function ArtifactCard({ a, members, showType = false }: { a: Artifact; members?: Member[]; showType?: boolean }) {
  const [params, setParams] = useSearchParams();
  const owner = ownerInitial(members, a.owner_id);
  const sprint = (a.attributes as Record<string, unknown>).sprint;
  const ac = acceptanceCriteria(a.attributes as Record<string, unknown>).length;
  return (
    <button
      className={`card${a.review_required ? " review" : ""}`}
      data-key={a.key}
      onClick={() => {
        const next = new URLSearchParams(params);
        next.set("a", a.id);
        setParams(next);
      }}
    >
      <span className="key">{a.key}</span>
      {showType && <span className="muted small"> · {TYPE_LABEL[a.type]}</span>}
      <span className="t">{a.title}</span>
      <span className="meta">
        {owner && (
          <span className="owner" title={owner.name}>
            {owner.letter}
          </span>
        )}
        {typeof sprint === "number" && <span>sprint {sprint}</span>}
        {ac > 0 && <span>{ac} AC</span>}
        <span>v{a.current_version}</span>
        {a.status === "draft" && <span className="chip">szkic</span>}
        {a.review_required && <span className="chip a">do przeglądu</span>}
      </span>
    </button>
  );
}
