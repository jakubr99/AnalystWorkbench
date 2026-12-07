import type { Artifact, Member } from "../api/client";
import { acceptanceCriteria, TYPE_LABEL } from "../lib/labels";
import { useOpenArtifact } from "../lib/navigation";
import { Avatar, TypePill } from "./Avatar";
import { StatusChip } from "./Status";

/** Wiersz listy artefaktów (tablica procesu, sprinty, „Do aktualizacji”). */
export function ItemRow({ a, members, extra, showType = false }: { a: Artifact; members?: Member[]; extra?: React.ReactNode; showType?: boolean }) {
  const open = useOpenArtifact();
  const attrs = a.attributes as Record<string, unknown>;
  const sprint = attrs.sprint;
  const ac = acceptanceCriteria(attrs).length;
  return (
    <button
      className={`item t-${a.type}${a.review_required ? " review" : ""}${a.status === "cancelled" ? " draft" : ""}`}
      data-key={a.key}
      onClick={() => open(a.id)}
    >
      <span className="key">{a.key}</span>
      <span className="title">{a.title}</span>
      <span className="meta">
        {extra}
        {showType && <TypePill type={a.type} label={TYPE_LABEL[a.type]} />}
        {a.review_required && <span className="chip warn">do aktualizacji</span>}
        {a.open_questions > 0 && (
          <span className="chip warn" title="Niezamknięte pytania do biznesu">
            {a.open_questions} {a.open_questions === 1 ? "pytanie" : a.open_questions < 5 ? "pytania" : "pytań"}
          </span>
        )}
        {typeof sprint === "number" && <span className="chip">sprint {sprint}</span>}
        {a.type === "story" ? <StatusChip status={a.status} /> : a.status !== "active" && <StatusChip status={a.status} />}
        {ac > 0 && <span>{ac} AC</span>}
        <span>v{a.current_version}</span>
        <Avatar members={members} userId={a.owner_id} />
      </span>
    </button>
  );
}

/** Karta artefaktu (widok „Linia procesu”). */
export function ArtifactCard({ a, members }: { a: Artifact; members?: Member[] }) {
  const open = useOpenArtifact();
  const sprint = (a.attributes as Record<string, unknown>).sprint;
  return (
    <button className={`card t-${a.type}${a.review_required ? " review" : ""}`} data-key={a.key} onClick={() => open(a.id)}>
      <span className="key">{a.key}</span>
      <span className="t">{a.title}</span>
      <span className="meta">
        <Avatar members={members} userId={a.owner_id} />
        {typeof sprint === "number" && <span>sprint {sprint}</span>}
        {a.type === "story" && <StatusChip status={a.status} />}
        {a.review_required && <span className="chip warn">do aktualizacji</span>}
      </span>
    </button>
  );
}
