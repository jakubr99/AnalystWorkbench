import { useState } from "react";
import { useParams } from "react-router-dom";
import type { Schemas } from "../api/client";
import { useProjectGraph } from "../api/hooks";
import { ChipSelect } from "../components/ChipSelect";
import { LazyGraph } from "../components/LazyGraph";
import { TYPE_LABEL_PLURAL } from "../lib/labels";
import { useOpenArtifact } from "../lib/navigation";

const ORDER: Schemas["ArtifactType"][] = ["story", "rule", "term", "nfr", "component", "data_object", "decision"];

/** Mapa powiązań projektu: storki i elementy biblioteki jako graf — kto od czego zależy. */
export function Graph() {
  const { projectId } = useParams();
  const graph = useProjectGraph(projectId);
  const open = useOpenArtifact();
  const [types, setTypes] = useState<string[]>([]);
  const [onlyFlagged, setOnlyFlagged] = useState(false);

  const data = graph.data;
  const present = ORDER.filter((t) => data?.nodes.some((n) => n.type === t));
  const labels = present.map((t) => TYPE_LABEL_PLURAL[t]);
  const chosen = present.filter((t) => types.includes(TYPE_LABEL_PLURAL[t]));

  let view = data;
  if (data) {
    let nodes = data.nodes.filter((n) => chosen.length === 0 || chosen.includes(n.type));
    if (onlyFlagged) {
      // artefakty do aktualizacji oraz to, od czego zależą (przyczyna) i co zależy od nich
      const flagged = new Set(nodes.filter((n) => n.review_required).map((n) => n.id));
      const keep = new Set(flagged);
      for (const e of data.edges) {
        if (flagged.has(e.source_id)) keep.add(e.target_id);
        if (flagged.has(e.target_id)) keep.add(e.source_id);
      }
      nodes = nodes.filter((n) => keep.has(n.id));
    }
    const ids = new Set(nodes.map((n) => n.id));
    view = { ...data, nodes, edges: data.edges.filter((e) => ids.has(e.source_id) && ids.has(e.target_id)) };
  }

  return (
    <>
      <h1>Mapa powiązań</h1>
      <p className="lead">
        Storki i elementy biblioteki projektu jako graf. Strzałka prowadzi od elementu zależnego do tego, od czego zależy —
        zmiana elementu na końcu strzałki oznacza do aktualizacji elementy na jej początku.
      </p>
      <div className="filters">
        <span className="small muted">Pokaż:</span>
        <ChipSelect label="Typy na mapie" options={labels} value={types} onChange={setTypes} />
        <label className="row small">
          <input type="checkbox" checked={onlyFlagged} onChange={(e) => setOnlyFlagged(e.target.checked)} /> tylko „do aktualizacji” i ich
          powiązania
        </label>
      </div>
      {graph.isPending && <p className="muted">Ładowanie…</p>}
      {graph.isError && <p className="error">{graph.error.message}</p>}
      {view && view.nodes.length === 0 && <div className="empty">Brak elementów spełniających filtry.</div>}
      {view && view.nodes.length > 0 && <LazyGraph graph={view} onOpen={open} height={560} label="Mapa powiązań projektu" />}
    </>
  );
}
