import type { Schemas } from "../api/client";
import { useReuseCandidates } from "../api/hooks";
import { pluralPl } from "../lib/labels";

type Candidate = Schemas["ReuseCandidateOut"];
const num = new Intl.NumberFormat("pl-PL");
const showNumber = (n: string) => (/^\d+$/.test(n) ? num.format(Number(n)) : n);

/**
 * Kandydaci do biblioteki — wykrywani skryptem (bez AI, ADR-15): ten sam warunek w kryteriach akceptacji kilku storek
 * albo treść podobna do istniejącej reguły, zwłaszcza z inną wartością.
 */
export function ReuseCandidates({
  projectId,
  canCreate,
  onOpen,
  onCreateRule,
}: {
  projectId?: string;
  canCreate: boolean;
  onOpen: (id: string) => void;
  onCreateRule: (title: string, storyIds: string[]) => void;
}) {
  const candidates = useReuseCandidates(projectId);
  const items = candidates.data ?? [];
  if (!items.length) return null;
  return (
    <details className="reuse" open>
      <summary>
        Kandydaci do biblioteki <span className="chip warn">{items.length}</span>
        <span className="muted small"> — wykryte automatycznie w kryteriach akceptacji storek (bez AI)</span>
      </summary>
      {items.map((c, i) => (
        <CandidateCard key={i} c={c} canCreate={canCreate} onOpen={onOpen} onCreateRule={onCreateRule} />
      ))}
    </details>
  );
}

function CandidateCard({
  c,
  canCreate,
  onOpen,
  onCreateRule,
}: {
  c: Candidate;
  canCreate: boolean;
  onOpen: (id: string) => void;
  onCreateRule: (title: string, storyIds: string[]) => void;
}) {
  const stories = [...new Map(c.occurrences.map((o) => [o.story.id, o.story])).values()];
  return (
    <article className="reuse-card" aria-label={c.kind === "repeated" ? "Powtarzający się warunek" : `Podobne do ${c.library?.key}`}>
      <p className="reuse-head">
        {c.kind === "repeated" ? (
          <>
            <b>Ten sam warunek w {stories.length} {pluralPl(stories.length, "storce", "storkach", "storkach")}</b> — rozważ
            jedną regułę zamiast powtarzania treści.
          </>
        ) : (
          <>
            <b>
              Treść podobna do{" "}
              <button className="btn link" onClick={() => onOpen(c.library!.id)}>
                {c.library!.key}
              </button>
            </b>{" "}
            <span className="muted">„{c.library!.title}”</span>
            {c.linked ? " — storka korzysta z tej reguły, ale powtarza ją własnymi słowami." : " — storka nie jest z nią powiązana."}
          </>
        )}
      </p>
      {c.value_conflict.length > 0 && (
        <p className="reuse-conflict">
          Różne wartości: {c.value_conflict.map(showNumber).join(" / ")} — sprawdź, która jest właściwa.
        </p>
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
      {c.kind === "repeated" && canCreate && (
        <button className="btn sm" onClick={() => onCreateRule(c.text, stories.map((s) => s.id))}>
          Utwórz regułę i powiąż ze storkami
        </button>
      )}
    </article>
  );
}
