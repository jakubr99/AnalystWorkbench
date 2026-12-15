/** Różnice słowo po słowie między dwiema wersjami tekstu — do podświetlenia zmian w porównaniu AWB ↔ system. */
export type Piece = { text: string; changed: boolean };

const MAX_CELLS = 4_000_000;

/** Dzieli tekst na linie, a każdą na słowa; `changed` oznacza słowo, którego nie ma w drugiej wersji. */
export function wordDiff(a: string, b: string): { left: Piece[][]; right: Piece[][] } {
  const split = (t: string) => t.split("\n").map((l) => l.split(/\s+/).filter(Boolean));
  const la = split(a);
  const lb = split(b);
  const wa = la.flat();
  const wb = lb.flat();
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
  const build = (lines: string[][], marks: boolean[]) => {
    let k = 0;
    return lines.map((words) => words.map((text) => ({ text, changed: marks[k++] })));
  };
  return { left: build(la, markA), right: build(lb, markB) };
}
