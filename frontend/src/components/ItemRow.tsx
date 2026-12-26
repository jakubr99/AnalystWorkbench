import type { Artifact, Member } from "../api/client";
import { acceptanceCriteria, dueBadge, TYPE_LABEL } from "../lib/labels";
import { useOpenArtifact } from "../lib/navigation";
import { Avatar, TypePill } from "./Avatar";
import { StatusChip } from "./Status";

/** Klucz zgłoszenia w Jirze obok klucza storki (ADR-39); w symulacji bez odnośnika, bo adres się nie otwiera. */
function JiraKey({ a }: { a: Artifact }) {
  if (!a.jira) return null;
  const { key, url, simulated } = a.jira;
  if (!url || simulated)
    return (
      <span className="jira-key" title={simulated ? "Zgłoszenie w Jirze (symulacja)" : "Zgłoszenie w Jirze"}>
        {key}
      </span>
    );
  return (
    <a
      className="jira-key"
      href={url}
      target="_blank"
      rel="noopener noreferrer"
      title="Otwórz zgłoszenie w Jirze (nowa karta)"
      onClick={(e) => e.stopPropagation()}
    >
      {key} ↗
    </a>
  );
}

/**
 * Klucz storki i zgłoszenia. Cały wiersz otwiera panel kliknięciem, a z klawiatury robi to przycisk z kluczem —
 * odnośnik do Jiry nie może leżeć wewnątrz przycisku.
 */
function Keys({ a }: { a: Artifact }) {
  return (
    <span className="keys">
      <button type="button" className="key item-open" aria-label={`${a.key} ${a.title}`}>
        {a.key}
      </button>
      <JiraKey a={a} />
    </span>
  );
}

/** Wiersz listy artefaktów (tablica procesu, sprinty, „Do aktualizacji”). */
export function ItemRow({ a, members, extra, showType = false }: { a: Artifact; members?: Member[]; extra?: React.ReactNode; showType?: boolean }) {
  const open = useOpenArtifact();
  const attrs = a.attributes as Record<string, unknown>;
  const due = dueBadge(a);
  const ac = acceptanceCriteria(attrs).length;
  return (
    <div
      className={`item t-${a.type}${a.review_required ? " review" : ""}${a.status === "cancelled" ? " draft" : ""}`}
      data-key={a.key}
      onClick={() => open(a.id)}
    >
      <Keys a={a} />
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
        {a.sprint && <span className="chip">{a.sprint.name}</span>}
        {due && (
          <span className={`chip due ${due.tone}`} title={due.title} data-due={a.due_state}>
            {due.text}
          </span>
        )}
        {a.type === "story" ? <StatusChip status={a.status} /> : a.status !== "active" && <StatusChip status={a.status} />}
        {ac > 0 && <span>{ac} AC</span>}
        <span>v{a.current_version}</span>
        <Avatar members={members} userId={a.owner_id} />
      </span>
    </div>
  );
}

/** Karta artefaktu (widok „Linia procesu”). */
export function ArtifactCard({ a, members }: { a: Artifact; members?: Member[] }) {
  const open = useOpenArtifact();
  return (
    <div className={`card t-${a.type}${a.review_required ? " review" : ""}`} data-key={a.key} onClick={() => open(a.id)}>
      <Keys a={a} />
      <span className="t">{a.title}</span>
      <span className="meta">
        <Avatar members={members} userId={a.owner_id} />
        {a.sprint && <span>{a.sprint.name}</span>}
        {a.type === "story" && <StatusChip status={a.status} />}
        {a.review_required && <span className="chip warn">do aktualizacji</span>}
      </span>
    </div>
  );
}
