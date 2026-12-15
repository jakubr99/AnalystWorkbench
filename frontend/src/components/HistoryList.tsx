import { useLayoutEffect, useRef, useState } from "react";
import type { AuditEvent, Member } from "../api/client";
import { HISTORY_FILTERS } from "../lib/history";
import { ORIGIN_LABEL } from "../lib/labels";
import { Avatar } from "./Avatar";
import { plainText } from "../lib/text";

type Change = { field: string; label: string; before: unknown; after: unknown };

function ChangeDetail({ c }: { c: Change }) {
  if (Array.isArray(c.before) || Array.isArray(c.after)) {
    const before = (Array.isArray(c.before) ? c.before : []).map(String);
    const after = (Array.isArray(c.after) ? c.after : []).map(String);
    const removed = before.filter((x) => !after.includes(x));
    const added = after.filter((x) => !before.includes(x));
    return (
      <div>
        <span className="lbl">{c.label}:</span>
        <ul>
          {removed.map((x, i) => (
            <li key={`r${i}`}>
              <del>{x}</del>
            </li>
          ))}
          {added.map((x, i) => (
            <li key={`a${i}`}>
              <ins>{x}</ins>
            </li>
          ))}
          {removed.length === 0 && added.length === 0 && <li className="muted">zmieniona kolejność</li>}
        </ul>
      </div>
    );
  }
  const show = (v: unknown) => {
    const t = typeof v === "object" && v !== null ? JSON.stringify(v) : plainText(v);
    return t === "" ? "—" : t;
  };
  return (
    <div>
      <span className="lbl">{c.label}:</span> <del>{show(c.before)}</del> → <ins>{show(c.after)}</ins>
    </div>
  );
}

const dayFmt = new Intl.DateTimeFormat("pl-PL", { weekday: "long", day: "numeric", month: "long", year: "numeric" });
const timeFmt = new Intl.DateTimeFormat("pl-PL", { hour: "2-digit", minute: "2-digit" });

/** Wartość krótka trafia w całości do opisu wpisu (por. backend: _is_short) — nie ma sensu pokazywać jej drugi raz. */
const isShort = (v: unknown) => v == null || typeof v === "number" || (typeof v === "string" && v.length <= 40);

function Row({ e, members }: { e: AuditEvent; members?: Member[] }) {
  const [open, setOpen] = useState(false);
  const [truncated, setTruncated] = useState(false);
  const sumRef = useRef<HTMLSpanElement>(null);
  const data = e.data as { changes?: Change[]; note?: string; full_text?: string };
  // Szczegóły tylko, gdy wnoszą coś ponad opis: długie treści („było → jest”), notatka spoza opisu.
  const detailChanges = (data.changes ?? []).filter((c) => !(isShort(c.before) && isShort(c.after)));
  const note = data.note && !e.summary.includes(data.note) ? data.note : null;
  // Opis wpisu bywa skrócony już na serwerze („…”) — pełna treść pytania, odpowiedzi lub notatki jest w danych zdarzenia.
  const full = data.full_text && e.summary.endsWith("…") ? data.full_text : null;
  const hasDetail = detailChanges.length > 0 || !!note || !!full;

  useLayoutEffect(() => {
    const el = sumRef.current;
    if (!el || open) return;
    const check = () => setTruncated(el.scrollWidth > el.clientWidth + 1);
    check();
    const ro = new ResizeObserver(check);
    ro.observe(el);
    return () => ro.disconnect();
  }, [open, e.summary]);

  const expandable = hasDetail || truncated;
  return (
    <div className={`h-row${open ? " open" : ""}`}>
      <time dateTime={e.occurred_at}>{timeFmt.format(new Date(e.occurred_at))}</time>
      <span className="who" title={ORIGIN_LABEL[e.actor_type]}>
        {e.actor_id ? <Avatar members={members} userId={e.actor_id} /> : <span className={`h-kind ${e.actor_type}`} />}
        {e.actor_name ?? ORIGIN_LABEL[e.actor_type]}
        {e.actor_type === "ai" && e.actor_id && (
          <span className="chip ai" title="Zmiana z propozycji AI zaakceptowanej przez tę osobę">
            AI
          </span>
        )}
      </span>
      <span className="sum" ref={sumRef}>
        {open && full ? full : e.summary}
      </span>
      {expandable || open ? (
        <button className="btn link small" aria-expanded={open} onClick={() => setOpen(!open)}>
          {open ? "zwiń" : "rozwiń"}
        </button>
      ) : (
        <span />
      )}
      {open && (detailChanges.length > 0 || note) && (
        <div className="h-detail diff">
          {detailChanges.map((c) => (
            <ChangeDetail key={c.field} c={c} />
          ))}
          {note && <div className="muted">„{note}”</div>}
        </div>
      )}
    </div>
  );
}

const RUN_MIN = 4;

type Entry = { run: AuditEvent[] } | { single: AuditEvent };

/** Serie tej samej akcji tej samej osoby (np. 30 × „Powiązano”) zwijają się w jeden wiersz. */
function collapse(items: AuditEvent[]): Entry[] {
  const out: Entry[] = [];
  let i = 0;
  while (i < items.length) {
    let j = i + 1;
    while (j < items.length && items[j].action === items[i].action && items[j].actor_id === items[i].actor_id) j++;
    if (j - i >= RUN_MIN) out.push({ run: items.slice(i, j) });
    else for (let k = i; k < j; k++) out.push({ single: items[k] });
    i = j;
  }
  return out;
}

function RunRow({ run, members }: { run: AuditEvent[]; members?: Member[] }) {
  const [open, setOpen] = useState(false);
  const first = run[0];
  const label = first.summary.split(":")[0];
  return (
    <div className="h-run">
      <div className={`h-row${open ? " open" : ""}`}>
        <time dateTime={first.occurred_at}>{timeFmt.format(new Date(first.occurred_at))}</time>
        <span className="who">
          {first.actor_id ? <Avatar members={members} userId={first.actor_id} /> : <span className={`h-kind ${first.actor_type}`} />}
          {first.actor_name ?? ORIGIN_LABEL[first.actor_type]}
        </span>
        <span className="sum">
          <b>{run.length} wpisów:</b> {label}
        </span>
        <button className="btn link small" aria-expanded={open} onClick={() => setOpen(!open)}>
          {open ? "zwiń serię" : "pokaż serię"}
        </button>
      </div>
      {open && run.map((e) => <Row key={e.id} e={e} members={members} />)}
    </div>
  );
}

/** Zwarta historia: grupowanie po dniach, filtry kategorii, stronicowanie („Pokaż starsze”). */
export function HistoryList({
  events,
  loading,
  error,
  members,
  filter,
  onFilter,
  onMore,
  hasMore,
  collapseRuns = false,
}: {
  events?: AuditEvent[];
  loading: boolean;
  error?: string;
  members?: Member[];
  filter: string;
  onFilter: (key: string) => void;
  onMore: () => void;
  hasMore: boolean;
  /** Zwija serie ≥ 4 wpisów tej samej akcji tej samej osoby (strona Historia). */
  collapseRuns?: boolean;
}) {
  const groups: { day: string; items: AuditEvent[] }[] = [];
  for (const e of events ?? []) {
    const day = dayFmt.format(new Date(e.occurred_at));
    const last = groups[groups.length - 1];
    if (last?.day === day) last.items.push(e);
    else groups.push({ day, items: [e] });
  }
  return (
    <>
      <div className="filters" role="group" aria-label="Filtr historii">
        {HISTORY_FILTERS.map(([k, label]) => (
          <button key={k} className={`f${filter === k ? " on" : ""}`} onClick={() => onFilter(k)}>
            {label}
          </button>
        ))}
      </div>
      {error && <p className="error">{error}</p>}
      {loading && !events && <p className="muted">Ładowanie…</p>}
      {events && events.length === 0 && <div className="empty">Brak zdarzeń.</div>}
      <div className="history">
        {groups.map((g) => (
          <section key={g.day}>
            <h4 className="history-day">{g.day}</h4>
            {(collapseRuns ? collapse(g.items) : g.items.map((single) => ({ single }))).map((entry) =>
              "run" in entry ? (
                <RunRow key={entry.run[0].id} run={entry.run} members={members} />
              ) : (
                <Row key={entry.single.id} e={entry.single} members={members} />
              ),
            )}
          </section>
        ))}
      </div>
      {hasMore && (
        <button className="btn" style={{ marginTop: 12 }} onClick={onMore} disabled={loading}>
          {loading ? "Ładowanie…" : "Pokaż starsze"}
        </button>
      )}
    </>
  );
}
