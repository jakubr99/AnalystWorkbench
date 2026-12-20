import { useState } from "react";
import { useParams } from "react-router-dom";
import { useAudit, useMembers } from "../api/hooks";
import { HistoryList } from "../components/HistoryList";
import type { Schemas } from "../api/client";
import { HISTORY_FILTERS, PAGE } from "../lib/history";
import { ORIGIN_LABEL } from "../lib/labels";

/** Historia zmian przestrzeni roboczej — dziennik tylko do dopisywania, zwarty i stronicowany. */
export function History() {
  const { workspaceId } = useParams();
  const [filter, setFilter] = useState("all");
  const [limit, setLimit] = useState(PAGE * 2);
  const [person, setPerson] = useState("");
  const [origin, setOrigin] = useState<Schemas["Origin"] | "">("");
  const [query, setQuery] = useState("");
  const [from, setFrom] = useState("");
  const [to, setTo] = useState("");
  const actions = HISTORY_FILTERS.find(([k]) => k === filter)![2];
  const audit = useAudit(workspaceId, actions, limit, origin || undefined);
  const members = useMembers(workspaceId);

  // Filtry osoby, klucza i daty działają na wczytanych wpisach; „Pokaż starsze” wczytuje kolejne.
  const people = [...new Map((audit.data ?? []).filter((e) => e.actor_id).map((e) => [e.actor_id, e.actor_name ?? "—"])).entries()];
  const q = query.trim().toLowerCase();
  const day = (e: { occurred_at: string }) => {
    const d = new Date(e.occurred_at);
    return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
  };
  const events = audit.data?.filter(
    (e) => (!person || e.actor_id === person) && (!q || e.summary.toLowerCase().includes(q)) && (!from || day(e) >= from) && (!to || day(e) <= to),
  );
  const narrowed = !!(person || origin || q || from || to);

  return (
    <>
      <h1>Historia</h1>
      <p className="lead">
        Każda zmiana w przestrzeni: kto, co i kiedy. Wpisów nie da się edytować ani usunąć. Serie wielu takich samych wpisów
        (np. powiązania) są zwinięte — kliknij „pokaż serię”. Kliknij „rozwiń”, aby zobaczyć wartości przed i po zmianie.
      </p>
      <div className="filters">
        <label className="field">
          Osoba
          <select value={person} onChange={(e) => setPerson(e.target.value)}>
            <option value="">Wszyscy</option>
            {people.map(([id, name]) => (
              <option key={id} value={id!}>
                {name}
              </option>
            ))}
          </select>
        </label>
        <label className="field">
          Kto zmienił
          <select value={origin} onChange={(e) => { setOrigin(e.target.value as Schemas["Origin"] | ""); setLimit(PAGE * 2); }}>
            <option value="">Człowiek i AI</option>
            {(Object.keys(ORIGIN_LABEL) as Schemas["Origin"][]).map((o) => (
              <option key={o} value={o}>
                {o === "ai" ? "tylko AI" : o === "human" ? "tylko człowiek" : `tylko: ${ORIGIN_LABEL[o]}`}
              </option>
            ))}
          </select>
        </label>
        <label className="field" style={{ flex: "1 1 200px" }}>
          Klucz lub tekst
          <input type="search" value={query} onChange={(e) => setQuery(e.target.value)} placeholder="np. A-01 albo R-01" />
        </label>
        <label className="field">
          Od dnia
          <input type="date" value={from} onChange={(e) => setFrom(e.target.value)} />
        </label>
        <label className="field">
          Do dnia
          <input type="date" value={to} onChange={(e) => setTo(e.target.value)} />
        </label>
        {narrowed && (
          <button
            className="btn link small"
            onClick={() => {
              setPerson("");
              setOrigin("");
              setQuery("");
              setFrom("");
              setTo("");
            }}
          >
            wyczyść filtry
          </button>
        )}
      </div>
      <HistoryList
        events={events}
        loading={audit.isFetching}
        error={audit.error?.message}
        members={members.data}
        filter={filter}
        collapseRuns
        onFilter={(k) => {
          setFilter(k);
          setLimit(PAGE * 2);
        }}
        hasMore={(audit.data?.length ?? 0) >= limit}
        onMore={() => setLimit(limit + PAGE * 2)}
      />
    </>
  );
}
