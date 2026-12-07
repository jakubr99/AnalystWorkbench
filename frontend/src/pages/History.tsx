import { useState } from "react";
import { useParams } from "react-router-dom";
import { useAudit, useMembers } from "../api/hooks";
import { HistoryList } from "../components/HistoryList";
import { HISTORY_FILTERS, PAGE } from "../lib/history";

/** Historia zmian przestrzeni roboczej — dziennik tylko do dopisywania, zwarty i stronicowany. */
export function History() {
  const { workspaceId } = useParams();
  const [filter, setFilter] = useState("all");
  const [limit, setLimit] = useState(PAGE * 2);
  const actions = HISTORY_FILTERS.find(([k]) => k === filter)![2];
  const audit = useAudit(workspaceId, actions, limit);
  const members = useMembers(workspaceId);
  return (
    <>
      <h1>Historia</h1>
      <p className="lead">
        Każda zmiana w przestrzeni: kto, co i kiedy. Wpisów nie da się edytować ani usunąć. Kliknij „szczegóły”, aby zobaczyć
        wartości przed i po zmianie.
      </p>
      <HistoryList
        events={audit.data}
        loading={audit.isFetching}
        error={audit.error?.message}
        members={members.data}
        filter={filter}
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
