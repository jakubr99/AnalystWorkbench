import { useEffect, useState } from "react";
import { useParams } from "react-router-dom";
import { useAudit, useMembers } from "../api/hooks";
import { HistoryList } from "../components/HistoryList";
import type { Schemas } from "../api/client";
import { HISTORY_FILTERS, PAGE } from "../lib/history";
import { ORIGIN_LABEL } from "../lib/labels";

/** Historia zmian przestrzeni roboczej — dziennik tylko do dopisywania, zwarty i stronicowany. */
export function History() {
  const { workspaceId, projectId } = useParams();
  const [onlyProject, setOnlyProject] = useState(true);
  const [filter, setFilter] = useState("all");
  const [limit, setLimit] = useState(PAGE * 2);
  const [person, setPerson] = useState("");
  const [origin, setOrigin] = useState<Schemas["Origin"] | "">("");
  const [query, setQuery] = useState("");
  const [from, setFrom] = useState("");
  const [to, setTo] = useState("");
  const actions = HISTORY_FILTERS.find(([k]) => k === filter)![2];
  const members = useMembers(workspaceId, projectId);
  // Tekst wysyłamy z opóźnieniem, a wszystkie filtry liczy serwer — w całym dzienniku, nie we wczytanej stronie.
  const [q, setQ] = useState("");
  useEffect(() => {
    const t = setTimeout(() => setQ(query.trim()), 300);
    return () => clearTimeout(t);
  }, [query]);
  useEffect(() => setLimit(PAGE * 2), [person, origin, q, from, to, onlyProject]);
  const startOf = (d: string) => new Date(`${d}T00:00:00`).toISOString();
  const nextDay = (d: string) => {
    const x = new Date(`${d}T00:00:00`);
    x.setDate(x.getDate() + 1);
    return x.toISOString();
  };
  const audit = useAudit(workspaceId, actions, limit, {
    origin: origin || undefined,
    actorId: person || undefined,
    q: q || undefined,
    since: from ? startOf(from) : undefined,
    until: to ? nextDay(to) : undefined,
    projectId: projectId && onlyProject ? projectId : undefined,
  });
  const people = (members.data ?? []).map((m) => [m.user.id, m.user.display_name] as const);
  const events = audit.data;
  const narrowed = !!(person || origin || query.trim() || from || to);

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
        {projectId && (
          <label className="field" style={{ flexDirection: "row", alignItems: "center", gap: 6, alignSelf: "flex-end" }}>
            <input type="checkbox" checked={onlyProject} onChange={(e) => setOnlyProject(e.target.checked)} /> Tylko ten projekt
          </label>
        )}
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
