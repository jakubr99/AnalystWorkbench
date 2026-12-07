import { useState } from "react";
import { useParams } from "react-router-dom";
import type { Schemas } from "../api/client";
import { useAudit } from "../api/hooks";
import { formatDate, ORIGIN_LABEL } from "../lib/labels";

const PAGE = 50;
const FILTERS: [Schemas["Origin"] | "all", string][] = [
  ["all", "Wszystko"],
  ["human", "Człowiek"],
  ["system", "System"],
  ["import", "Import"],
  ["ai", "AI"],
];

/** Historia zmian przestrzeni roboczej — dziennik tylko do dopisywania. */
export function History() {
  const { workspaceId } = useParams();
  const [filter, setFilter] = useState<Schemas["Origin"] | "all">("all");
  const [limit, setLimit] = useState(PAGE);
  const audit = useAudit(workspaceId, filter, limit);
  return (
    <>
      <h1>Historia</h1>
      <p className="lead">Każda zmiana w przestrzeni: kto, co i kiedy. Wpisów nie da się edytować ani usunąć.</p>
      <div className="filters">
        {FILTERS.map(([k, label]) => (
          <button
            key={k}
            className={`f${filter === k ? " on" : ""}`}
            onClick={() => {
              setFilter(k);
              setLimit(PAGE);
            }}
          >
            {label}
          </button>
        ))}
      </div>
      {audit.isPending && <p className="muted">Ładowanie…</p>}
      {audit.isError && <p className="error">{audit.error.message}</p>}
      {audit.data && audit.data.length === 0 && <div className="empty">Brak zdarzeń.</div>}
      {audit.data && audit.data.length > 0 && (
        <>
          <ul className="timeline">
            {audit.data.map((e) => (
              <li key={e.id} className={e.actor_type}>
                <time dateTime={e.occurred_at}>{formatDate(e.occurred_at)}</time> ·{" "}
                <b>{e.actor_name ?? ORIGIN_LABEL[e.actor_type]}</b>
                {e.actor_name && e.actor_type !== "human" && <span className="muted"> ({ORIGIN_LABEL[e.actor_type]})</span>}
                <p>{e.summary}</p>
              </li>
            ))}
          </ul>
          {audit.data.length >= limit && (
            <button className="btn" onClick={() => setLimit(limit + PAGE)}>
              Pokaż starsze
            </button>
          )}
        </>
      )}
    </>
  );
}
