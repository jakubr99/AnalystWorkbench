import { useState } from "react";
import type { Schemas } from "../api/client";
import { useCreateRelation, useDismissals, useDismissCandidate, useRestoreDismissal, useReuseCandidates } from "../api/hooks";
import { formatDate, pluralPl, RELATION_LABEL } from "../lib/labels";

type Candidate = Schemas["ReuseCandidateOut"];
const num = new Intl.NumberFormat("pl-PL");
const showNumber = (n: string) => (/^\d+$/.test(n) ? num.format(Number(n)) : n);

const ARIA: Record<Candidate["kind"], (c: Candidate) => string> = {
  repeated: () => "Powtarzający się warunek",
  library_match: (c) => `Podobne do ${c.library?.key}`,
  missing_link: (c) => `Brakujące powiązanie z ${c.library?.key}`,
};

/**
 * Kandydaci do biblioteki — wykrywani skryptem (bez AI, ADR-15): ten sam warunek w kilku storkach, treść podobna
 * do reguły (zwłaszcza z inną wartością) i storki, które wymieniają element biblioteki, ale nie są z nim powiązane.
 * Sugestię można odrzucić — aplikacja zapamiętuje jej odcisk i nie pokazuje jej ponownie.
 */
export function ReuseCandidates({
  projectId,
  canCreate,
  onOpen,
  onCreateRule,
}: {
  projectId?: string;
  canCreate: boolean;
  onOpen: (id: string, ac?: number) => void;
  onCreateRule: (title: string, storyIds: string[]) => void;
}) {
  const candidates = useReuseCandidates(projectId);
  const dismissed = useDismissals(projectId);
  const [showDismissed, setShowDismissed] = useState(false);
  // odcisk jest kluczem karty — zdublowany klucz mieszał stan sąsiednich kart (uwaga 47)
  const items = [...new Map((candidates.data ?? []).map((c) => [c.fingerprint, c])).values()];
  const nDismissed = dismissed.data?.length ?? 0;
  if (!items.length && !nDismissed) return null;
  return (
    <details className="reuse">
      <summary>
        Kandydaci do biblioteki <span className={`chip ${items.length ? "warn" : ""}`}>{items.length}</span>
        <span className="muted small"> — wykryte automatycznie w kryteriach akceptacji storek (bez AI) · kliknij, aby rozwinąć</span>
      </summary>
      {items.length === 0 && <p className="muted small">Brak nowych sugestii.</p>}
      {items.map((c) => (
        <CandidateCard key={c.fingerprint} c={c} projectId={projectId!} canCreate={canCreate} onOpen={onOpen} onCreateRule={onCreateRule} />
      ))}
      {nDismissed > 0 && (
        <div className="reuse-dismissed">
          <button className="btn link small" aria-expanded={showDismissed} onClick={() => setShowDismissed(!showDismissed)}>
            {showDismissed ? "Ukryj odrzucone" : `Pokaż odrzucone (${nDismissed})`}
          </button>
          {showDismissed && <DismissedList projectId={projectId} items={dismissed.data ?? []} canRestore={canCreate} />}
        </div>
      )}
    </details>
  );
}

function CandidateCard({
  c,
  projectId,
  canCreate,
  onOpen,
  onCreateRule,
}: {
  c: Candidate;
  projectId: string;
  canCreate: boolean;
  onOpen: (id: string, ac?: number) => void;
  onCreateRule: (title: string, storyIds: string[]) => void;
}) {
  const link = useCreateRelation();
  const dismiss = useDismissCandidate(projectId);
  const [dismissing, setDismissing] = useState(false);
  const [reason, setReason] = useState("");
  const stories = [...new Map(c.occurrences.map((o) => [o.story.id, o.story])).values()];
  const lib = c.library;
  const libLink = lib && (
    <button className="btn link" onClick={() => onOpen(lib.id)}>
      {lib.key}
    </button>
  );
  return (
    <article className="reuse-card" aria-label={ARIA[c.kind](c)}>
      <p className="reuse-head">
        {c.kind === "repeated" && (
          <>
            <b>Ten sam warunek w {stories.length} {pluralPl(stories.length, "storce", "storkach", "storkach")}</b> — rozważ
            jedną regułę zamiast powtarzania treści.
          </>
        )}
        {c.kind === "library_match" && (
          <>
            <b>Treść podobna do {libLink}</b> <span className="muted">„{lib!.title}”</span>
            {c.linked ? " — storka korzysta z tej reguły, ale powtarza ją własnymi słowami." : " — storka nie jest z nią powiązana."}
          </>
        )}
        {c.kind === "missing_link" && (
          <>
            <b>
              {stories[0].key} wymienia {libLink}
            </b>{" "}
            <span className="muted">„{lib!.title}”</span> — ale nie jest z nim powiązana. Powiązanie sprawi, że zmiana{" "}
            {lib!.key} oznaczy storkę do aktualizacji.
          </>
        )}
      </p>
      {c.value_conflict.length > 0 && (
        <p className="reuse-conflict">Różne wartości: {c.value_conflict.map(showNumber).join(" / ")} — sprawdź, która jest właściwa.</p>
      )}
      <ul>
        {c.occurrences.map((o) => (
          <li key={`${o.story.id}-${o.index}`}>
            <button className="btn link" onClick={() => onOpen(o.story.id)}>
              {o.story.key}
            </button>{" "}
            <span className="muted small">AC {o.index + 1}:</span> {o.text}
          </li>
        ))}
      </ul>
      {canCreate && !dismissing && (
        <div className="row">
          {c.kind === "repeated" && (
            <button className="btn sm" onClick={() => onCreateRule(c.text, stories.map((s) => s.id))}>
              Utwórz regułę i powiąż ze storkami
            </button>
          )}
          {lib && c.suggested_relation && (
            <button
              className="btn sm pri"
              disabled={link.isPending}
              onClick={() =>
                Promise.all(
                  stories.map((s) => link.mutateAsync({ type: c.suggested_relation!, source_id: s.id, target_id: lib.id })),
                ).catch(() => undefined)
              }
            >
              Powiąż: {stories.map((s) => s.key).join(", ")} {RELATION_LABEL[c.suggested_relation].out} {lib.key}
            </button>
          )}
          <button className="btn sm" onClick={() => setDismissing(true)}>
            Odrzuć
          </button>
        </div>
      )}
      {canCreate && !dismissing && c.kind === "library_match" && c.linked && (
        <>
          <p className="muted small">
            Powiązanie z {lib!.key} już istnieje — popraw wartość w storce lub w {lib!.key}, a jeśli różnica jest celowa,
            odrzuć sugestię.
          </p>
          {c.value_conflict.length > 0 && (
            <div className="row">
              {c.occurrences.map((o) => (
                <button key={`${o.story.id}-${o.index}`} className="btn sm" onClick={() => onOpen(o.story.id, o.index + 1)}>
                  Popraw wartość w storce {o.story.key}
                  {c.occurrences.filter((x) => x.story.id === o.story.id).length > 1 ? `, kryterium ${o.index + 1}` : ""}
                </button>
              ))}
            </div>
          )}
        </>
      )}
      {dismissing && (
        <form
          className="row reuse-dismiss"
          aria-label="Odrzucenie sugestii"
          onSubmit={(e) => {
            e.preventDefault();
            if (!dismiss.isPending) dismiss.mutate({ fingerprint: c.fingerprint, reason: reason.trim() || null });
          }}
        >
          <input
            type="text"
            aria-label="Powód odrzucenia"
            placeholder="Powód (opcjonalnie), np. celowo inna wartość w kanale online"
            value={reason}
            onChange={(e) => setReason(e.target.value)}
            autoFocus
            style={{ flex: "1 1 260px" }}
          />
          <button className="btn sm pri" disabled={dismiss.isPending}>
            Odrzuć — nie sugeruj więcej
          </button>
          <button type="button" className="btn sm" onClick={() => setDismissing(false)}>
            Anuluj
          </button>
        </form>
      )}
      {(link.isError || dismiss.isError) && <p className="error">{(link.error ?? dismiss.error)?.message}</p>}
    </article>
  );
}

function DismissedList({
  projectId,
  items,
  canRestore,
}: {
  projectId?: string;
  items: Schemas["ReuseDismissalOut"][];
  canRestore: boolean;
}) {
  const restore = useRestoreDismissal(projectId);
  return (
    <ul className="dismissed-list" aria-label="Odrzucone sugestie">
      {items.map((d) => (
        <li key={d.id}>
          <span>{d.summary}</span>
          <span className="muted small">
            {" "}
            · {d.dismissed_by_name ?? "—"}, {formatDate(d.created_at)}
            {d.reason && <> · powód: „{d.reason}”</>}
          </span>
          {canRestore && (
            <button className="btn link small" disabled={restore.isPending} onClick={() => restore.mutate(d.id)}>
              przywróć
            </button>
          )}
        </li>
      ))}
    </ul>
  );
}
