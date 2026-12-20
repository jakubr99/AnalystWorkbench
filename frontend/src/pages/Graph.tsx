import { LibraryViews } from "./Library";
import { useState } from "react";
import { useOutletContext, useParams } from "react-router-dom";
import type { Schemas } from "../api/client";
import { useProcesses, useProjectGraph } from "../api/hooks";
import { ChipSelect } from "../components/ChipSelect";
import { LazyGraph } from "../components/LazyGraph";
import { TYPE_LABEL_PLURAL } from "../lib/labels";
import { useOpenArtifact } from "../lib/navigation";

const ORDER: Schemas["ArtifactType"][] = ["story", "rule", "term", "nfr", "component", "data_object", "decision"];

/** Mapa powiązań projektu: storki i elementy biblioteki jako graf — kto od czego zależy. */
export function Graph() {
  const { projectId } = useParams();
  const graph = useProjectGraph(projectId);
  const processes = useProcesses(projectId);
  const [processId, setProcessId] = useState("");
  const { currentProcess } = useOutletContext<{ currentProcess?: string }>();
  const currentName = processes.data?.find((p) => p.id === currentProcess)?.name;
  const [query, setQuery] = useState("");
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
    // „Tylko ten proces”: storki z kroków procesu oraz elementy biblioteki, z którymi są powiązane.
    // Szukanie: węzły pasujące do klucza lub tytułu oraz ich sąsiedzi.
    const around = (seed: Set<string>) => {
      const keep = new Set(seed);
      for (const e of data.edges) {
        if (seed.has(e.source_id)) keep.add(e.target_id);
        if (seed.has(e.target_id)) keep.add(e.source_id);
      }
      nodes = nodes.filter((n) => keep.has(n.id));
    };
    const process = processes.data?.find((p) => p.id === processId);
    if (process) {
      const stepIds = new Set(process.steps.map((s) => s.id));
      around(new Set(nodes.filter((n) => n.step_id && stepIds.has(n.step_id)).map((n) => n.id)));
    }
    const q = query.trim().toLowerCase();
    if (q) around(new Set(nodes.filter((n) => n.key.toLowerCase().includes(q) || n.title.toLowerCase().includes(q)).map((n) => n.id)));
    const ids = new Set(nodes.map((n) => n.id));
    view = { ...data, nodes, edges: data.edges.filter((e) => ids.has(e.source_id) && ids.has(e.target_id)) };
  }

  return (
    <>
      <LibraryViews current="mapa" />
      <h1>Mapa powiązań</h1>
      <p className="lead">
        Storki i elementy biblioteki projektu jako graf. Strzałka prowadzi od elementu zależnego do tego, od czego zależy —
        zmiana elementu na końcu strzałki oznacza do aktualizacji elementy na jej początku.
      </p>
      <div className="graph-filters panel" role="group" aria-label="Filtry mapy">
        <div className="gf-group">
          <span className="gf-title">Co pokazać</span>
          <div className="row">
            <ChipSelect label="Typy na mapie" options={labels} value={types} onChange={setTypes} />
          </div>
        </div>
        <div className="gf-group">
          <span className="gf-title">Zawęź</span>
          <div className="gf-checks">
            {currentName && (
              <label className="row small">
                <input type="checkbox" checked={processId !== ""} onChange={(e) => setProcessId(e.target.checked ? currentProcess! : "")} /> tylko
                proces „{currentName}”
              </label>
            )}
            <label className="row small">
              <input type="checkbox" checked={onlyFlagged} onChange={(e) => setOnlyFlagged(e.target.checked)} /> tylko „do aktualizacji” i ich
              powiązania
            </label>
          </div>
        </div>
        <div className="gf-group">
          <span className="gf-title">Znajdź</span>
          <label className="field gf-search">
            <span className="sr-only">Szukaj węzła</span>
            <input type="search" aria-label="Szukaj węzła" value={query} onChange={(e) => setQuery(e.target.value)} placeholder="Szukaj: klucz lub tytuł" />
          </label>
        </div>
      </div>
      {graph.isPending && <p className="muted">Ładowanie…</p>}
      {graph.isError && <p className="error">{graph.error.message}</p>}
      {view && view.nodes.length === 0 && <div className="empty">Brak elementów spełniających filtry.</div>}
      {view && view.nodes.length > 0 && <LazyGraph graph={view} onOpen={open} height={560} label="Mapa powiązań projektu" />}
      <section className="graph-explain" aria-label="Legenda mapy">
        <h2>Jak czytać mapę</h2>
        <dl>
          <dt>Węzeł (kółko)</dt>
          <dd>jeden element modelu: storka, reguła, pojęcie, wymaganie niefunkcjonalne lub komponent. Kolor oznacza typ elementu.</dd>
          <dt>Strzałka</dt>
          <dd>prowadzi od elementu zależnego do tego, od czego zależy. Zmiana elementu na końcu strzałki oznacza do aktualizacji elementy na jej początku.</dd>
          <dt>Czerwona obwódka węzła</dt>
          <dd>element „do aktualizacji” — coś, od czego zależy, zmieniło się i trzeba to sprawdzić.</dd>
          <dt>Czerwona linia przerywana</dt>
          <dd>podejrzane powiązanie — jego cel zmienił się, a powiązania jeszcze nikt nie potwierdził.</dd>
          <dt>Gruby, ciemny obrys</dt>
          <dd>element wyjściowy widoku (w widoku wokół jednego elementu).</dd>
          <dt>Najechanie myszą</dt>
          <dd>wyróżnia element i jego bezpośrednie powiązania; kliknięcie otwiera element.</dd>
        </dl>
      </section>
    </>
  );
}
