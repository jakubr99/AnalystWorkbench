import { useState } from "react";
import { useVersions } from "../api/hooks";
import { acceptanceCriteria } from "../lib/labels";
import { plainText } from "../lib/text";

type Part = { kind: "same" | "del" | "ins"; text: string };

/** Różnica słów między dwoma tekstami (najdłuższy wspólny podciąg); przy bardzo długich tekstach — całość przed/po. */
function wordDiff(before: string, after: string): Part[] {
  const a = before.split(/\s+/).filter(Boolean);
  const b = after.split(/\s+/).filter(Boolean);
  if (a.length * b.length > 400_000) {
    return [
      { kind: "del", text: before },
      { kind: "ins", text: after },
    ];
  }
  const lcs: number[][] = Array.from({ length: a.length + 1 }, () => new Array<number>(b.length + 1).fill(0));
  for (let i = a.length - 1; i >= 0; i--)
    for (let j = b.length - 1; j >= 0; j--)
      lcs[i][j] = a[i] === b[j] ? lcs[i + 1][j + 1] + 1 : Math.max(lcs[i + 1][j], lcs[i][j + 1]);
  const parts: Part[] = [];
  const push = (kind: Part["kind"], text: string) => {
    const last = parts[parts.length - 1];
    if (last?.kind === kind) last.text += ` ${text}`;
    else parts.push({ kind, text });
  };
  let i = 0;
  let j = 0;
  while (i < a.length || j < b.length) {
    if (i < a.length && j < b.length && a[i] === b[j]) {
      push("same", a[i]);
      i++;
      j++;
    } else if (j < b.length && (i === a.length || lcs[i][j + 1] >= lcs[i + 1][j])) {
      push("ins", b[j++]);
    } else {
      push("del", a[i++]);
    }
  }
  return parts;
}

const textOf = (v: { title: string; body?: string | null; attributes: unknown }) =>
  [v.title, plainText(v.body), ...acceptanceCriteria(v.attributes as Record<string, unknown>)].filter(Boolean).join("\n");

/** „Co się zmieniło” w elemencie, od którego zależy storka: różnica między wersją z chwili powiązania a bieżącą. */
export function ChangePreview({ targetId, from, to }: { targetId: string; from: number; to: number }) {
  const [open, setOpen] = useState(false);
  const versions = useVersions(open ? targetId : undefined);
  const before = versions.data?.find((v) => v.version === from);
  const after = versions.data?.find((v) => v.version === to);
  return (
    <div className="change-preview">
      <button className="btn link small" aria-expanded={open} onClick={() => setOpen(!open)}>
        {open ? "ukryj zmianę" : "pokaż zmianę"}
      </button>
      {open && versions.isPending && <span className="muted small"> Ładowanie…</span>}
      {open && versions.isError && <span className="error small"> {versions.error.message}</span>}
      {open && before && after && (
        <p className="diff-text" aria-label={`Zmiana między wersją ${from} a ${to}`}>
          {wordDiff(textOf(before), textOf(after)).map((p, i) =>
            p.kind === "same" ? (
              <span key={i}>{p.text} </span>
            ) : p.kind === "del" ? (
              <del key={i}>{p.text} </del>
            ) : (
              <ins key={i}>{p.text} </ins>
            ),
          )}
        </p>
      )}
      {open && versions.data && (!before || !after) && <span className="muted small"> Brak zapisanej wersji do porównania.</span>}
    </div>
  );
}
