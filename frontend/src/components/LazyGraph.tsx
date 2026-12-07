import { lazy, Suspense, type ComponentProps } from "react";

// Biblioteka grafu (Cytoscape) ładuje się dopiero przy pierwszym otwarciu mapy — reszta aplikacji startuje szybciej.
const GraphView = lazy(() => import("./GraphView").then((m) => ({ default: m.GraphView })));

export function LazyGraph(props: ComponentProps<typeof GraphView>) {
  return (
    <Suspense fallback={<p className="muted">Ładowanie mapy…</p>}>
      <GraphView {...props} />
    </Suspense>
  );
}
