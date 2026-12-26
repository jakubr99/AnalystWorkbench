import { useState } from "react";
import { useVersions } from "../api/hooks";
import { acceptanceCriteria } from "../lib/labels";
import { wordDiff } from "../lib/diff";
import { plainText } from "../lib/text";

export const textOf = (v: { title: string; body?: string | null; attributes: unknown }) =>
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
      {open && before && after && <DiffText before={before} after={after} label={`Zmiana między wersją ${from} a ${to}`} />}
      {open && versions.data && (!before || !after) && <span className="muted small"> Brak zapisanej wersji do porównania.</span>}
    </div>
  );
}

type VersionText = { title: string; body?: string | null; attributes: unknown };

/** Różnica słów dwóch wersji: usunięte przekreślone, dodane podkreślone. */
export function DiffText({ before, after, label }: { before: VersionText; after: VersionText; label: string }) {
  return (
    <p className="diff-text" aria-label={label}>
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
  );
}
