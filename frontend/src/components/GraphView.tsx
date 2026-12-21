import cytoscape, { type Core, type ElementDefinition } from "cytoscape";
import { useEffect, useRef, useState } from "react";
import type { Schemas } from "../api/client";
import { RELATION_LABEL, STATUS_LABEL, TYPE_LABEL } from "../lib/labels";

type Graph = Schemas["GraphOut"];
type NodeT = Schemas["GraphNode"];

const TYPES: Schemas["ArtifactType"][] = ["story", "rule", "term", "nfr", "component", "data_object", "decision"];

/** Kolory z motywu (zmienne CSS z light-dark()) — odczytane przez element próbny, bo canvas nie zna CSS. */
function readColors() {
  const probe = document.createElement("span");
  probe.style.display = "none";
  document.body.appendChild(probe);
  const get = (v: string) => {
    probe.style.color = `var(${v})`;
    return getComputedStyle(probe).color;
  };
  const colors = {
    ink: get("--ink"),
    mut: get("--mut"),
    surface: get("--surface"),
    rule: get("--rule-strong"),
    danger: get("--danger"),
    brand: get("--brand"),
    type: Object.fromEntries(TYPES.map((t) => [t, get(`--t-${t}`)])) as Record<string, string>,
  };
  probe.remove();
  return colors;
}

/** Przelicza kolory przy zmianie motywu (przełącznik w menu albo ustawienie systemu). */
function useThemeColors() {
  const [colors, setColors] = useState(readColors);
  useEffect(() => {
    const update = () => setColors(readColors());
    const mo = new MutationObserver(update);
    mo.observe(document.documentElement, { attributes: true, attributeFilter: ["data-theme"] });
    const mq = window.matchMedia("(prefers-color-scheme: dark)");
    mq.addEventListener("change", update);
    return () => {
      mo.disconnect();
      mq.removeEventListener("change", update);
    };
  }, []);
  return colors;
}

/**
 * Graf powiązań: węzły = artefakty, krzywe = relacje (strzałka od zależnego do tego, od czego zależy).
 * Czerwona obwódka — artefakt do aktualizacji; przerywana czerwona linia — podejrzane powiązanie.
 */
export function GraphView({
  graph,
  onOpen,
  layout = "cose",
  height = 420,
  label,
}: {
  graph: Graph;
  onOpen: (id: string) => void;
  layout?: "cose" | "concentric";
  height?: number;
  label: string;
}) {
  const box = useRef<HTMLDivElement>(null);
  const cy = useRef<Core | null>(null);
  const colors = useThemeColors();
  const openRef = useRef(onOpen);
  openRef.current = onOpen;

  const signature = `${graph.root_id}|${graph.nodes.map((n) => n.id + n.review_required).join(",")}|${graph.edges
    .map((e) => e.id + e.status)
    .join(",")}`;

  useEffect(() => {
    if (!box.current) return;
    const distance = new Map<string, number>();
    if (graph.root_id) {
      // odległość od artefaktu głównego — do układu koncentrycznego
      distance.set(graph.root_id, 0);
      let frontier = [graph.root_id];
      for (let d = 1; frontier.length; d++) {
        const next: string[] = [];
        for (const e of graph.edges) {
          for (const [a, b] of [[e.source_id, e.target_id], [e.target_id, e.source_id]]) {
            if (frontier.includes(a) && !distance.has(b)) {
              distance.set(b, d);
              next.push(b);
            }
          }
        }
        frontier = next;
      }
    }
    const elements: ElementDefinition[] = [
      ...graph.nodes.map((n) => ({
        // Element projektu bez dostępu (ADR-32): szary węzeł z kluczem projektu, bez otwierania.
        data: { id: n.id, label: n.restricted ? `${n.project_key} 🔒` : n.key, type: n.restricted ? "restricted" : n.type, d: distance.get(n.id) ?? 9 },
        classes: [n.id === graph.root_id ? "root" : "", n.review_required ? "flag" : "", n.restricted ? "restricted" : ""].join(" "),
      })),
      ...graph.edges.map((e) => ({
        data: { id: e.id, source: e.source_id, target: e.target_id, label: RELATION_LABEL[e.type].out },
        classes: e.status === "suspect" ? "suspect" : "",
      })),
    ];
    const instance = cytoscape({
      container: box.current,
      elements,
      minZoom: 0.3,
      maxZoom: 2.5,
      style: [
        {
          selector: "node",
          style: {
            "background-color": (n) => colors.type[n.data("type")] ?? colors.mut,
            label: "data(label)",
            color: colors.ink,
            "font-size": 11,
            "font-weight": 600,
            "text-valign": "bottom",
            "text-margin-y": 4,
            width: 22,
            height: 22,
            "border-width": 2,
            "border-color": colors.surface,
          },
        },
        { selector: "node[type = 'story']", style: { shape: "round-rectangle", width: 28, height: 20 } },
        { selector: "node.restricted", style: { "background-color": colors.mut, opacity: 0.55, color: colors.mut } },
        { selector: "node.root", style: { width: 34, height: 26, "border-width": 3, "border-color": colors.ink, "font-size": 13 } },
        { selector: "node.flag", style: { "border-width": 3, "border-color": colors.danger } },
        {
          selector: "edge",
          style: {
            width: 1.5,
            "line-color": colors.rule,
            "target-arrow-color": colors.rule,
            "target-arrow-shape": "triangle",
            "arrow-scale": 0.8,
            "curve-style": "bezier",
            label: "",
            "font-size": 9,
            color: colors.mut,
            "text-rotation": "autorotate",
            "text-background-color": colors.surface,
            "text-background-opacity": 1,
          },
        },
        { selector: "edge.suspect", style: { "line-color": colors.danger, "target-arrow-color": colors.danger, "line-style": "dashed" } },
        { selector: "edge.hover, node.hover", style: { label: "data(label)" } },
        { selector: "node.dim, edge.dim", style: { opacity: 0.2 } },
      ],
      layout:
        layout === "concentric"
          ? { name: "concentric", concentric: (n) => 10 - n.data("d"), levelWidth: () => 1, minNodeSpacing: 36, animate: false }
          : { name: "cose", animate: false, nodeRepulsion: () => 9000, idealEdgeLength: () => 70, randomize: false },
    });
    instance.on("tap", "node", (ev) => {
      if (!ev.target.hasClass("restricted")) openRef.current(ev.target.id());
    });
    instance.on("mouseover", "node", (ev) => {
      const n = ev.target;
      const near = n.closedNeighborhood();
      instance.elements().not(near).addClass("dim");
      near.edges().addClass("hover");
      box.current?.style.setProperty("cursor", "pointer");
    });
    instance.on("mouseout", "node", () => {
      instance.elements().removeClass("dim hover");
      box.current?.style.removeProperty("cursor");
    });
    instance.on("mouseover", "edge", (ev) => ev.target.addClass("hover"));
    instance.on("mouseout", "edge", (ev) => ev.target.removeClass("hover"));
    cy.current = instance;
    return () => instance.destroy();
    // eslint-disable-next-line react-hooks/exhaustive-deps -- przebudowa tylko przy zmianie danych, układu lub motywu
  }, [signature, layout, colors]);

  const present = TYPES.filter((t) => graph.nodes.some((n) => n.type === t));
  return (
    <figure className="graph" aria-label={label}>
      <div className="graph-tools">
        <button type="button" className="btn sm" onClick={() => cy.current?.fit(undefined, 20)}>
          Dopasuj widok
        </button>
        <span className="muted small">Kliknij węzeł, aby otworzyć artefakt. Najedź, aby wyróżnić jego powiązania.</span>
      </div>
      <div ref={box} className="graph-canvas" style={{ height }} data-nodes={graph.nodes.length} data-edges={graph.edges.length} />
      <figcaption className="graph-legend">
        {present.map((t) => (
          <span key={t} className={`lg t-${t}`}>
            <i />
            {TYPE_LABEL[t]}
          </span>
        ))}
        <span className="lg flag">
          <i />
          do aktualizacji
        </span>
        <span className="lg suspect">
          <i />
          podejrzane powiązanie
        </span>
      </figcaption>
      <NodeList nodes={graph.nodes} onOpen={onOpen} />
    </figure>
  );
}

/** Ta sama zawartość jako lista — dla czytników ekranu i klawiatury (canvas jest niedostępny). */
function NodeList({ nodes, onOpen }: { nodes: NodeT[]; onOpen: (id: string) => void }) {
  return (
    <ul className="sr-only" aria-label="Elementy na mapie">
      {nodes.map((n) => (
        <li key={n.id}>
          {n.restricted ? (
            <span>
              {TYPE_LABEL[n.type]} projektu {n.project_key} — brak dostępu do projektu
            </span>
          ) : (
            <button type="button" onClick={() => onOpen(n.id)}>
              {n.key} {n.title} ({TYPE_LABEL[n.type]}, {STATUS_LABEL[n.status]}
              {n.review_required ? ", do aktualizacji" : ""})
            </button>
          )}
        </li>
      ))}
    </ul>
  );
}
