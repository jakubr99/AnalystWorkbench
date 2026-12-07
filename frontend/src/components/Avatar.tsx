import type { Member } from "../api/client";
import { person } from "../lib/context";

/** Znaczek osoby: litera w stałym kolorze, pełna nazwa w podpowiedzi. */
export function Avatar({ members, userId, large = false }: { members?: Member[]; userId?: string | null; large?: boolean }) {
  const p = person(members, userId);
  if (!p) return null;
  return (
    <span className={`avatar${large ? " lg" : ""}`} style={{ "--pc": p.color } as React.CSSProperties} title={p.name} aria-label={p.name}>
      {p.letter}
    </span>
  );
}

export function TypePill({ type, label }: { type: string; label: string }) {
  return <span className={`type-pill t-${type}`}>{label}</span>;
}
