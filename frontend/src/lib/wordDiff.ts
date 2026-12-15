/** Różnice słowo po słowie między dwiema wersjami tekstu — do podświetlenia zmian w porównaniu AWB ↔ system. */
export type Piece = { text: string; changed: boolean };

const MAX_CELLS = 4_000_000;

/** Dzieli tekst na linie, a każdą na słowa; `changed` oznacza słowo, którego nie ma w drugiej wersji. */
export function diffMarks(wa: string[], wb: string[]): { markA: boolean[]; markB: boolean[] } {
  const n = wa.length;
  const m = wb.length;
  const markA = new Array<boolean>(n).fill(false);
  const markB = new Array<boolean>(m).fill(false);
  if (n * m > MAX_CELLS) {
    // zbyt długie teksty: bez podświetlenia, ale z zachowaniem układu
  } else {
    const w = m + 1;
    const t = new Uint32Array((n + 1) * w);
    for (let i = n - 1; i >= 0; i--)
      for (let j = m - 1; j >= 0; j--)
        t[i * w + j] = wa[i] === wb[j] ? t[(i + 1) * w + j + 1] + 1 : Math.max(t[(i + 1) * w + j], t[i * w + j + 1]);
    let i = 0;
    let j = 0;
    while (i < n && j < m) {
      if (wa[i] === wb[j]) {
        i++;
        j++;
      } else if (t[(i + 1) * w + j] >= t[i * w + j + 1]) markA[i++] = true;
      else markB[j++] = true;
    }
    while (i < n) markA[i++] = true;
    while (j < m) markB[j++] = true;
  }
  return { markA, markB };
}

export function wordDiff(a: string, b: string): { left: Piece[][]; right: Piece[][] } {
  const split = (t: string) => t.split("\n").map((l) => l.split(/\s+/).filter(Boolean));
  const la = split(a);
  const lb = split(b);
  const { markA, markB } = diffMarks(la.flat(), lb.flat());
  const build = (lines: string[][], marks: boolean[]) => {
    let k = 0;
    return lines.map((words) => words.map((text) => ({ text, changed: marks[k++] })));
  };
  return { left: build(la, markA), right: build(lb, markB) };
}

/** Słowa dokumentu HTML w kolejności czytania (węzły tekstowe). */
function textNodes(root: Node): Text[] {
  const walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
  const nodes: Text[] = [];
  for (let n = walker.nextNode(); n; n = walker.nextNode()) nodes.push(n as Text);
  return nodes;
}

/**
 * Różnice między dwoma fragmentami HTML (oczyszczonymi po stronie serwera): zachowuje strukturę — tabele, nagłówki,
 * listy, pogrubienia, linki — a zmienione słowa owija w <mark class="diff-del|diff-add">.
 */
export function htmlDiff(a: string, b: string): { left: string; right: string } {
  const parse = (h: string) => new DOMParser().parseFromString(`<body>${h}</body>`, "text/html").body;
  const da = parse(a);
  const db = parse(b);
  const words = (nodes: Text[]) => nodes.flatMap((n) => (n.data.match(/\S+/g) ?? []) as string[]);
  const na = textNodes(da);
  const nb = textNodes(db);
  const { markA, markB } = diffMarks(words(na), words(nb));
  const apply = (nodes: Text[], marks: boolean[], cls: string) => {
    let k = 0;
    for (const node of nodes) {
      const parts = node.data.split(/(\s+)/);
      if (!parts.some((p) => p && !/^\s+$/.test(p))) continue;
      const frag = document.createDocumentFragment();
      for (const part of parts) {
        if (!part) continue;
        if (/^\s+$/.test(part)) frag.append(part);
        else if (marks[k++]) {
          const m = document.createElement("mark");
          m.className = cls;
          m.textContent = part;
          frag.append(m);
        } else frag.append(part);
      }
      node.replaceWith(frag);
    }
  };
  apply(na, markA, "diff-del");
  apply(nb, markB, "diff-add");
  return { left: da.innerHTML, right: db.innerHTML };
}
