import { Fragment, useState } from "react";
import { Link, useParams } from "react-router-dom";
import type { Dashboard as DashboardData, DashboardStory } from "../api/client";
import { useDashboard, useMembers, useSprints, type DashboardFilter } from "../api/hooks";
import { StatusChip } from "../components/Status";
import { ReadyBar } from "../components/SprintsManager";
import { dateRange, dueBadge, pluralPl, shortDate, SPRINT_STATE_LABEL, SPRINT_STATE_TONE, STATUS_LABEL, STORY_STATUSES } from "../lib/labels";
import { useOpenArtifact } from "../lib/navigation";

type Tile = { id: string; label: string; value: string | number; tone?: string; note?: string; empty?: boolean };

const SCOPE_TEXT: Record<DashboardData["scope"], string> = {
  team: "Widok lidera zespołu: wszystkie procesy projektu.",
  process: "Widok lidera procesu: tylko storki procesów, które prowadzisz (ADR-28).",
  mine: "Moje terminy: twoje storki po terminie, zbliżające się terminy i pytania, które je blokują.",
};

/**
 * Pulpit lidera (iteracja 12, ADR-27): terminy, obłożenie, przepływ i spójność. Liczby liczy skrypt z bazy i dziennika
 * audytu — bez AI. Każdy kafelek rozwija listę storek, które się na niego składają.
 */
export function Dashboard() {
  const { workspaceId, projectId } = useParams();
  const [filter, setFilter] = useState<DashboardFilter>({});
  const [open, setOpen] = useState<string | null>(null);
  const dash = useDashboard(projectId, filter);
  const members = useMembers(workspaceId);
  const sprints = useSprints(projectId);
  const d = dash.data;
  const base = `/w/${workspaceId}/p/${projectId}`;
  const toggle = (id: string) => setOpen(open === id ? null : id);

  const tiles = (list: Tile[]) => (
    <div className="kpis">
      {list.map((t) => (
        <button
          key={t.id}
          className={`kpi ${t.tone ?? ""}${open === t.id ? " on" : ""}`}
          data-kpi={t.id}
          aria-expanded={open === t.id}
          onClick={() => toggle(t.id)}
        >
          <span>{t.label}</span>
          <strong>{t.value}</strong>
          {t.note && <small>{t.note}</small>}
        </button>
      ))}
    </div>
  );

  return (
    <>
      <div className="page-head">
        <div>
          <h1>Pulpit</h1>
          <p className="lead wide">{d ? SCOPE_TEXT[d.scope] : "Terminy, obłożenie i wąskie gardła zespołu analityków."}</p>
        </div>
        {d?.scope === "team" && (
          <Link className="btn" to={`${base}/zespol?widok=sprinty`}>
            Sprinty projektu
          </Link>
        )}
      </div>
      {d && (
        <div className="dash-filters" role="group" aria-label="Filtry pulpitu">
          {d.scope !== "mine" && d.processes.length > 1 && (
            <label className="field">
              Proces
              <select value={filter.process_id ?? ""} onChange={(e) => setFilter({ ...filter, process_id: e.target.value || undefined })}>
                <option value="">{d.scope === "process" ? "— moje procesy —" : "— wszystkie —"}</option>
                {d.processes.map((p) => (
                  <option key={p.id} value={p.id}>
                    {p.name}
                  </option>
                ))}
              </select>
            </label>
          )}
          {d.scope !== "mine" && (
            <label className="field">
              Analityk
              <select value={filter.owner_id ?? ""} onChange={(e) => setFilter({ ...filter, owner_id: e.target.value || undefined })}>
                <option value="">— wszyscy —</option>
                {(members.data ?? [])
                  .filter((m) => m.role !== "viewer" && m.role !== "contributor")
                  .map((m) => (
                    <option key={m.user.id} value={m.user.id}>
                      {m.user.display_name}
                    </option>
                  ))}
              </select>
            </label>
          )}
          <label className="field">
            Sprint
            <select value={filter.sprint_id ?? ""} onChange={(e) => setFilter({ ...filter, sprint_id: e.target.value || undefined })}>
              <option value="">— wszystkie —</option>
              {(sprints.data?.sprints ?? []).map((s) => (
                <option key={s.id} value={s.id}>
                  {s.name} · {SPRINT_STATE_LABEL[s.state]}
                </option>
              ))}
            </select>
          </label>
          <span className="small muted">Stan na {shortDate(d.today)}. Dni robocze: pon–pt.</span>
        </div>
      )}
      {dash.isError && <p className="error">{dash.error.message}</p>}
      {dash.isPending && <p className="muted">Ładowanie…</p>}
      {d && (
        <>
          <h2 className="dash-section">Terminy — co trzeba oddać i co się spóźnia?</h2>
          {tiles([
            ...(d.scope === "team"
              ? [
                  {
                    id: "sprints",
                    label: "Sprinty do zamknięcia",
                    value: d.sprints_attention.length,
                    tone: d.sprints_attention.some((s) => s.state === "overdue") ? "danger" : d.sprints_attention.length ? "warn" : "",
                    note: d.sprints_attention.filter((s) => s.state === "overdue").length
                      ? `${d.sprints_attention.filter((s) => s.state === "overdue").length} przeterminowane`
                      : undefined,
                  },
                ]
              : []),
            { id: "overdue", label: "Po terminie", value: d.overdue.length, tone: d.overdue.length ? "danger" : "ok" },
            {
              id: "due_soon",
              label: "Zbliża się termin",
              value: d.due_soon.length,
              tone: d.due_soon.length ? "warn" : "",
              note: d.due_soon.some((i) => i.risk) ? `${d.due_soon.filter((i) => i.risk).length} z ryzykiem` : `w ciągu ${d.settings.due_soon_days} ${d.settings.due_soon_days === 1 ? "dnia rob." : "dni rob."}`,
            },
            ...(d.scope !== "mine"
              ? [
                  {
                    id: "next",
                    label: d.next_sprint ? `Gotowość: ${d.next_sprint.sprint.name}` : "Gotowość następnego sprintu",
                    value: d.next_sprint?.percent != null ? `${d.next_sprint.percent}%` : "—",
                    tone: d.next_sprint?.percent != null && d.next_sprint.percent < 50 ? "warn" : "brand",
                    note: d.next_sprint
                      ? `${d.next_sprint.ready} z ${d.next_sprint.total} gotowych` +
                        (d.next_sprint.workdays_to_due != null ? ` · termin za ${d.next_sprint.workdays_to_due} ${d.next_sprint.workdays_to_due === 1 ? "dzień rob." : "dni rob."}` : "")
                      : "brak planowanego sprintu",
                  },
                  {
                    id: "kept",
                    label: "Terminy dotrzymane",
                    value: d.deadlines_kept.length
                      ? `${d.deadlines_kept.reduce((n, x) => n + x.on_time, 0)} z ${d.deadlines_kept.reduce((n, x) => n + x.total, 0)}`
                      : "—",
                    note: d.deadlines_kept.length ? d.deadlines_kept.length === 1 ? "ostatni zakończony sprint" : `ostatnie ${d.deadlines_kept.length} ${pluralPl(d.deadlines_kept.length, "zakończony sprint", "zakończone sprinty", "zakończonych sprintów")}` : "brak zakończonych sprintów",
                  },
                ]
              : []),
            {
              id: "questions",
              label: "Pytania blokujące terminy",
              value: d.blocking_questions.items.length,
              tone: d.blocking_questions.items.length ? "warn" : "",
              note: d.blocking_questions.oldest_days != null ? `najstarsze: ${d.blocking_questions.oldest_days} ${d.blocking_questions.oldest_days === 1 ? "dzień" : "dni"}` : undefined,
            },
          ])}
          {open === "sprints" && (
            <div className="dash-list" data-list="sprints">
              <table>
                <tbody>
                  {d.sprints_attention.map((s) => (
                    <tr key={s.id}>
                      <td>
                        <b>{s.name}</b> <span className="muted small">{dateRange(s.starts_on, s.ends_on)}</span>
                      </td>
                      <td>
                        <span className={`chip ${SPRINT_STATE_TONE[s.state]}`}>{SPRINT_STATE_LABEL[s.state]}</span>
                      </td>
                      <td>
                        {s.not_ready_count
                          ? `${s.not_ready_count} ${pluralPl(s.not_ready_count, "niegotowa storka", "niegotowe storki", "niegotowych storek")}`
                          : "wszystko gotowe"}
                      </td>
                      <td>
                        <Link className="btn sm pri" to={`${base}/zespol?widok=sprinty`}>
                          Zamknij sprint
                        </Link>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
              {d.sprints_attention.length === 0 && <p className="muted small">Brak sprintów czekających na zamknięcie.</p>}
            </div>
          )}
          {open === "overdue" && <StoryList id="overdue" items={d.overdue} empty="Nic nie jest po terminie." />}
          {open === "due_soon" && <StoryList id="due_soon" items={d.due_soon} empty="Brak storek z bliskim terminem." />}
          {open === "next" && d.next_sprint && (
            <div className="dash-list" data-list="next">
              <StatusBar counts={d.next_sprint.by_status} />
              <StoryList id="next-items" items={d.next_sprint.items} empty="Sprint nie ma storek." bare />
            </div>
          )}
          {open === "kept" && (
            <div className="dash-list" data-list="kept">
              {d.deadlines_kept.map((k) => (
                <div key={k.sprint.id}>
                  <b>{k.sprint.name}</b> — gotowe na czas {k.on_time} z {k.total}
                  <ReadyBar ready={k.on_time} total={k.total} />
                </div>
              ))}
              {d.deadlines_kept.length === 0 && <p className="muted small">Brak zakończonych sprintów.</p>}
            </div>
          )}
          {open === "questions" && (
            <div className="dash-list" data-list="questions">
              {d.blocking_questions.by_addressee.length > 0 && (
                <p className="small">
                  Do kogo eskalować:{" "}
                  {d.blocking_questions.by_addressee.map((a) => (
                    <span key={a.name} className="chip">
                      {a.name}: {a.count}
                    </span>
                  ))}
                </p>
              )}
              <QuestionList d={d} />
            </div>
          )}

          {d.scope !== "mine" && (
            <>
              <h2 className="dash-section">Obłożenie — kto ma za dużo, kto ma miejsce?</h2>
              <Workload d={d} />
              <SprintLoad d={d} />
              {tiles([
                {
                  id: "gaps",
                  label: "Dziury w planie",
                  value: d.gaps.no_owner.length + d.gaps.no_sprint.length + d.gaps.no_step.length + d.gaps.undated_sprints.length,
                  tone: d.gaps.no_owner.length + d.gaps.no_sprint.length + d.gaps.no_step.length ? "warn" : "ok",
                  note: `bez analityka ${d.gaps.no_owner.length} · bez sprintu ${d.gaps.no_sprint.length} · bez kroku ${d.gaps.no_step.length}`,
                },
              ])}
              {open === "gaps" && (
                <div className="dash-list" data-list="gaps">
                  <h3 className="small">Bez analityka</h3>
                  <StoryList id="no_owner" items={d.gaps.no_owner} empty="—" bare />
                  <h3 className="small">Bez sprintu i terminu</h3>
                  <StoryList id="no_sprint" items={d.gaps.no_sprint} empty="—" bare />
                  <h3 className="small">Bez kroku procesu</h3>
                  <StoryList id="no_step" items={d.gaps.no_step} empty="—" bare />
                  {d.gaps.undated_sprints.length > 0 && (
                    <p className="small">Sprinty bez dat: {d.gaps.undated_sprints.map((s) => s.name).join(", ")} — uzupełnij je w „Sprintach projektu”.</p>
                  )}
                </div>
              )}

              <h2 className="dash-section">Przepływ — gdzie praca stoi?</h2>
              {tiles([
                {
                  id: "review",
                  label: "Czeka na weryfikację",
                  value: d.waiting_review.items.length,
                  tone: d.waiting_review.items.some((i) => (i.waiting_days ?? 0) > 5) ? "warn" : "",
                  note: d.waiting_review.median_days_30 != null ? `mediana z 30 dni: ${d.waiting_review.median_days_30} ${d.waiting_review.median_days_30 === 1 ? "dzień" : "dni"}` : "brak decyzji w 30 dniach",
                },
                {
                  id: "moved",
                  label: "Przeniesione przy zamknięciu",
                  value: d.moved_last_sprint?.count ?? "—",
                  note: d.moved_last_sprint ? `z ${d.moved_last_sprint.sprint.name}` : "żaden sprint nie jest zamknięty",
                },
              ])}
              {open === "review" && <StoryList id="review" items={d.waiting_review.items} empty="Nic nie czeka na weryfikację." waiting="czeka (dni)" />}
              {open === "moved" && <StoryList id="moved" items={d.moved_last_sprint?.items ?? []} empty="Brak przeniesień." />}

              <h2 className="dash-section">Spójność — czego nie pokaże Jira</h2>
              {tiles([
                { id: "order", label: "Zależności w złej kolejności", value: d.wrong_order.length, tone: d.wrong_order.length ? "warn" : "ok" },
                {
                  id: "stale",
                  label: "Do aktualizacji > 5 dni",
                  value: d.stale_review.items.length,
                  tone: d.stale_review.items.length ? "warn" : "ok",
                  note: `${d.stale_review.share}% aktywnych storek · cel < 5%`,
                },
              ])}
              {open === "order" && (
                <div className="dash-list" data-list="order">
                  <table>
                    <tbody>
                      {d.wrong_order.map((w) => (
                        <tr key={`${w.story.id}-${w.depends_on.id}`}>
                          <td>
                            <OpenKey id={w.story.id} k={w.story.key} /> <span className="small muted">{w.story.sprint_name}</span>
                          </td>
                          <td>zależy od</td>
                          <td>
                            <OpenKey id={w.depends_on.id} k={w.depends_on.key} /> <span className="small muted">{w.depends_on.sprint_name ?? "bez sprintu"}</span>{" "}
                            <StatusChip status={w.depends_on.status} />
                          </td>
                          <td className="reasons">{w.reason}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                  {d.wrong_order.length === 0 && <p className="muted small">Kolejność zależności jest w porządku.</p>}
                </div>
              )}
              {open === "stale" && <StoryList id="stale" items={d.stale_review.items} empty="Brak zaległych aktualizacji." waiting="dni rob." />}
              {d.scope === "team" && (
                <p className="small">
                  Koszt i przydatność AI: <Link to={`${base}/zuzycie-ai`}>Zużycie AI</Link>.
                </p>
              )}
            </>
          )}
        </>
      )}
    </>
  );
}

function OpenKey({ id, k }: { id: string; k: string }) {
  const open = useOpenArtifact();
  return (
    <button className="btn link" onClick={() => open(id)}>
      {k}
    </button>
  );
}

function StoryList({ id, items, empty, bare, waiting }: { id: string; items: DashboardStory[]; empty: string; bare?: boolean; waiting?: string }) {
  const table = (
    <table data-list={id}>
      <tbody>
        {items.map((i) => {
          const due = dueBadge({ due: i.due, due_state: i.due_state, due_days: i.days });
          return (
            <tr key={i.id} data-key={i.key}>
              <td>
                <OpenKey id={i.id} k={i.key} />
              </td>
              <td>
                {i.title}
                {i.reasons.length > 0 && <div className="reasons">{i.reasons.join(" · ")}</div>}
              </td>
              <td className="small">{i.owner_name ?? <span className="muted">bez analityka</span>}</td>
              <td className="small">{i.sprint_name ?? <span className="muted">bez sprintu</span>}</td>
              <td>
                {due && <span className={`chip ${due.tone}`}>{due.text}</span>}
                {i.risk && <span className="chip danger">ryzyko</span>}
                {waiting && i.waiting_days != null && (
                  <span className="chip" title={waiting}>
                    {i.waiting_days} {waiting}
                  </span>
                )}
              </td>
              <td>
                <StatusChip status={i.status} />
              </td>
            </tr>
          );
        })}
      </tbody>
    </table>
  );
  if (items.length === 0) return bare ? <p className="muted small">{empty}</p> : <div className="dash-list muted small">{empty}</div>;
  return bare ? table : <div className="dash-list">{table}</div>;
}

function QuestionList({ d }: { d: DashboardData }) {
  if (d.blocking_questions.items.length === 0) return <p className="muted small">Brak otwartych pytań przy storkach z bliskim terminem.</p>;
  return (
    <table>
      <tbody>
        {d.blocking_questions.items.map((q) => (
          <tr key={q.question_id}>
            <td>
              <OpenKey id={q.story.id} k={`${q.story.key} #${q.number}`} />
            </td>
            <td>{q.text}</td>
            <td className="small">{q.addressees.join(", ") || "—"}</td>
            <td className="small">{q.age_days} {q.age_days === 1 ? "dzień" : "dni"}</td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}

function StatusBar({ counts }: { counts: Record<string, number> }) {
  const total = Object.values(counts).reduce((a, b) => a + b, 0);
  if (!total) return null;
  return (
    <>
      <div className="status-bar" aria-label="Rozkład statusów">
        {STORY_STATUSES.filter((s) => counts[s]).map((s) => (
          <i key={s} className={`st-${s}`} style={{ width: `${(100 * counts[s]) / total}%` }} title={`${STATUS_LABEL[s]}: ${counts[s]}`} />
        ))}
      </div>
      <p className="small muted">
        {STORY_STATUSES.filter((s) => counts[s])
          .map((s) => `${STATUS_LABEL[s]}: ${counts[s]}`)
          .join(" · ")}
      </p>
    </>
  );
}

function Workload({ d }: { d: DashboardData }) {
  const [open, setOpen] = useState<string | null>(null);
  return (
    <div className="dash-list" data-list="workload" aria-label="Obłożenie analityków">
      <table>
        <thead>
          <tr>
            <th>Analityk</th>
            <th>W toku (limit {d.settings.wip_limit})</th>
            <th>Czeka na weryfikację</th>
            <th>Gotowe w trwającym sprincie</th>
          </tr>
        </thead>
        <tbody>
          {d.workload.map((w) => (
            <Fragment key={w.user_id}>
              <tr data-user={w.name} className={w.over_limit ? "over" : ""}>
                <td>
                  <button className="btn link" onClick={() => setOpen(open === w.user_id ? null : w.user_id)} aria-expanded={open === w.user_id}>
                    {w.name}
                  </button>
                </td>
                <td>
                  <div className={`wip${w.over_limit ? " over" : ""}`}>
                    <span className="bar">
                      <i style={{ width: `${Math.min(100, (100 * w.in_progress) / Math.max(1, w.limit))}%` }} />
                    </span>
                    <b>{w.in_progress}</b>
                    {w.over_limit && <span className="chip danger">ponad limit</span>}
                  </div>
                </td>
                <td>{w.in_review}</td>
                <td>{w.done_current}</td>
              </tr>
              {open === w.user_id && (
                <tr>
                  <td colSpan={4}>
                    <StoryList id={`wl-${w.user_id}`} items={w.items} empty="Brak storek w pracy." bare />
                  </td>
                </tr>
              )}
            </Fragment>
          ))}
        </tbody>
      </table>
      {d.workload.length === 0 && <p className="muted small">Brak analityków w zespole projektu.</p>}
    </div>
  );
}

function SprintLoad({ d }: { d: DashboardData }) {
  const { sprints, rows } = d.sprint_load;
  if (!sprints.length) return null;
  const level = (n: number) => (n === 0 ? 0 : n <= 2 ? 1 : n <= 4 ? 2 : 3);
  return (
    <div className="dash-list load-grid" data-list="sprint-load" aria-label="Obłożenie na sprinty">
      <table>
        <thead>
          <tr>
            <th>Storki na najbliższe sprinty</th>
            {sprints.map((s) => (
              <th key={s.id}>
                {s.name} <span className="small muted">{dateRange(s.starts_on, s.ends_on)}</span>
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((r) => (
            <tr key={r.user_id}>
              <td>{r.name}</td>
              {r.cells.map((c, i) => (
                <td key={sprints[i].id} className="cell" data-level={level(c.count)}>
                  {c.count}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
