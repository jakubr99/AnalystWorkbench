import { useState } from "react";
import type { Sprint } from "../api/client";
import {
  useArtifacts,
  useCloseSprint,
  useCreateSprint,
  useDeleteSprint,
  useGenerateSprints,
  useReopenSprint,
  useSprints,
  useUpdatePlanningSettings,
  useUpdateSprint,
} from "../api/hooks";
import { CLOSE_KEEPS_STATUSES, dateRange, shortDate, SPRINT_STATE_LABEL, SPRINT_STATE_TONE, STATUS_LABEL } from "../lib/labels";
import { useOpenArtifact } from "../lib/navigation";
import { confirmDialog } from "./ConfirmDialog";

const addDays = (iso: string, n: number) => {
  const d = new Date(`${iso}T12:00:00`);
  d.setDate(d.getDate() + n);
  return d.toISOString().slice(0, 10);
};

/**
 * Sprinty projektu (iteracja 12, ADR-27): lista ze stanem, datami, celem i gotowością; „Dodaj sprint”,
 * „Dodaj kolejne sprinty”, edycja, zamknięcie z decyzją o niegotowych storkach, ustawienia planowania.
 * Zarządza lider zespołu projektu i administrator (Z12-1); pozostali widzą listę.
 */
export function SprintsManager({ projectId }: { projectId: string }) {
  const plan = useSprints(projectId);
  const [adding, setAdding] = useState<"one" | "many" | null>(null);
  const [editing, setEditing] = useState<string | null>(null);
  const [closing, setClosing] = useState<string | null>(null);
  if (plan.isPending) return <p className="muted">Ładowanie…</p>;
  if (plan.isError) return <p className="error">{plan.error.message}</p>;
  const { sprints, can_manage: canManage, settings } = plan.data;
  const lastEnd = [...sprints].reverse().find((s) => s.ends_on)?.ends_on;

  return (
    <section className="sprints" aria-label="Sprinty projektu">
      <div className="row" style={{ marginBottom: 12 }}>
        <p className="small muted" style={{ margin: 0, flex: 1 }}>
          Storka ma być gotowa (zatwierdzona) przed startem swojego sprintu: termin gotowości to start sprintu minus {settings.ready_buffer_days}{" "}
          {settings.ready_buffer_days === 1 ? "dzień roboczy" : "dni robocze"} na refinement. Po dacie końca sprint czeka na zamknięcie przez lidera.
        </p>
        {canManage && (
          <>
            <button className="btn" onClick={() => setAdding(adding === "one" ? null : "one")}>
              Dodaj sprint
            </button>
            <button className="btn pri" onClick={() => setAdding(adding === "many" ? null : "many")}>
              Dodaj kolejne sprinty
            </button>
          </>
        )}
      </div>
      {adding === "one" && <AddSprint projectId={projectId} start={lastEnd ? addDays(lastEnd, 1) : undefined} length={settings.sprint_length_days} onDone={() => setAdding(null)} />}
      {adding === "many" && <GenerateSprints projectId={projectId} start={lastEnd ? addDays(lastEnd, 1) : undefined} length={settings.sprint_length_days} onDone={() => setAdding(null)} />}

      {sprints.length === 0 ? (
        <div className="empty">Projekt nie ma jeszcze sprintów.{canManage ? " Dodaj pierwsze — np. 4 sprinty po 14 dni." : ""}</div>
      ) : (
        <div className="sprint-list">
          {sprints.map((s) => (
            <div key={s.id} className={`sprint-row s-${s.state}`} data-sprint-row={s.number}>
              <div className="row">
                <b>{s.name}</b>
                <span className="muted small">{dateRange(s.starts_on, s.ends_on)}</span>
                <span className={`chip ${SPRINT_STATE_TONE[s.state]}`}>{SPRINT_STATE_LABEL[s.state]}</span>
                {s.due && s.state !== "closed" && <span className="small muted">gotowość do {shortDate(s.due)}</span>}
                <span className="spacer" />
                <span className="small" title="Gotowe (zatwierdzone lub przekazane) z wszystkich storek sprintu">
                  {s.ready_count} z {s.story_count} gotowych
                </span>
                {canManage && s.state !== "closed" && (
                  <button className="btn sm" onClick={() => setEditing(editing === s.id ? null : s.id)}>
                    Zmień
                  </button>
                )}
                {canManage && s.state !== "closed" && s.state !== "undated" && s.state !== "planned" && (
                  <button className={`btn sm${s.state === "overdue" || s.state === "to_close" ? " pri" : ""}`} onClick={() => setClosing(closing === s.id ? null : s.id)}>
                    Zamknij sprint
                  </button>
                )}
                {canManage && s.state === "closed" && <ReopenButton sprint={s} />}
              </div>
              {s.goal && <div className="small">Cel: {s.goal}</div>}
              {s.story_count > 0 && <ReadyBar ready={s.ready_count} total={s.story_count} />}
              {editing === s.id && <EditSprint sprint={s} onDone={() => setEditing(null)} />}
              {closing === s.id && <CloseSprint projectId={projectId} sprint={s} next={sprints.find((x) => x.number > s.number && x.state !== "closed")} onDone={() => setClosing(null)} />}
            </div>
          ))}
        </div>
      )}
      {canManage && <PlanningSettings projectId={projectId} settings={settings} />}
    </section>
  );
}

export function ReadyBar({ ready, total }: { ready: number; total: number }) {
  const pct = total ? Math.round((100 * ready) / total) : 0;
  return (
    <div className="ready-bar" role="meter" aria-label="Gotowość sprintu" aria-valuenow={pct} aria-valuemin={0} aria-valuemax={100}>
      <i style={{ width: `${pct}%` }} />
    </div>
  );
}

function AddSprint({ projectId, start, length, onDone }: { projectId: string; start?: string; length: number; onDone: () => void }) {
  const create = useCreateSprint(projectId);
  const [from, setFrom] = useState(start ?? new Date().toISOString().slice(0, 10));
  const [to, setTo] = useState(addDays(start ?? new Date().toISOString().slice(0, 10), length - 1));
  const [goal, setGoal] = useState("");
  return (
    <form
      className="form panel sprint-form"
      aria-label="Nowy sprint"
      onSubmit={(e) => {
        e.preventDefault();
        create.mutate({ starts_on: from, ends_on: to, goal: goal.trim() || null }, { onSuccess: onDone });
      }}
    >
      <div className="row">
        <label>
          Początek
          <input type="date" value={from} required onChange={(e) => setFrom(e.target.value)} />
        </label>
        <label>
          Koniec
          <input type="date" value={to} required onChange={(e) => setTo(e.target.value)} />
        </label>
        <label style={{ flex: 1 }}>
          Cel sprintu (opcjonalnie)
          <input type="text" value={goal} maxLength={1000} onChange={(e) => setGoal(e.target.value)} />
        </label>
      </div>
      {create.error && <p className="error">{create.error.message}</p>}
      <div className="row">
        <button className="btn pri" disabled={create.isPending}>
          Dodaj
        </button>
        <button type="button" className="btn ghost" onClick={onDone}>
          Anuluj
        </button>
      </div>
    </form>
  );
}

function GenerateSprints({ projectId, start, length, onDone }: { projectId: string; start?: string; length: number; onDone: () => void }) {
  const generate = useGenerateSprints(projectId);
  const [count, setCount] = useState(4);
  const [from, setFrom] = useState(start ?? new Date().toISOString().slice(0, 10));
  const [days, setDays] = useState(length);
  return (
    <form
      className="form panel sprint-form"
      aria-label="Kolejne sprinty"
      onSubmit={(e) => {
        e.preventDefault();
        generate.mutate({ count, starts_on: from, length_days: days }, { onSuccess: onDone });
      }}
    >
      <div className="row">
        <label>
          Liczba sprintów
          <input type="number" min={1} max={12} value={count} onChange={(e) => setCount(Number(e.target.value))} />
        </label>
        <label>
          Od dnia
          <input type="date" value={from} required onChange={(e) => setFrom(e.target.value)} />
        </label>
        <label>
          Długość (dni)
          <input type="number" min={1} max={60} value={days} onChange={(e) => setDays(Number(e.target.value))} />
        </label>
      </div>
      <p className="small muted">
        Sprinty jeden po drugim, bez przerw: {count} × {days} {days === 1 ? "dzień" : "dni"} od {shortDate(from)} do {shortDate(addDays(from, count * days - 1))}.
      </p>
      {generate.error && <p className="error">{generate.error.message}</p>}
      <div className="row">
        <button className="btn pri" disabled={generate.isPending}>
          Dodaj sprinty
        </button>
        <button type="button" className="btn ghost" onClick={onDone}>
          Anuluj
        </button>
      </div>
    </form>
  );
}

function EditSprint({ sprint, onDone }: { sprint: Sprint; onDone: () => void }) {
  const update = useUpdateSprint();
  const remove = useDeleteSprint();
  const [name, setName] = useState(sprint.name);
  const [from, setFrom] = useState(sprint.starts_on ?? "");
  const [to, setTo] = useState(sprint.ends_on ?? "");
  const [goal, setGoal] = useState(sprint.goal ?? "");
  return (
    <form
      className="form sprint-form"
      aria-label={`Zmień ${sprint.name}`}
      onSubmit={(e) => {
        e.preventDefault();
        update.mutate(
          { sprintId: sprint.id, name: name.trim() || null, starts_on: from || null, ends_on: to || null, goal: goal.trim() || null },
          { onSuccess: onDone },
        );
      }}
    >
      <div className="row">
        <label>
          Nazwa
          <input type="text" value={name} maxLength={80} onChange={(e) => setName(e.target.value)} />
        </label>
        <label>
          Początek
          <input type="date" value={from} onChange={(e) => setFrom(e.target.value)} />
        </label>
        <label>
          Koniec
          <input type="date" value={to} onChange={(e) => setTo(e.target.value)} />
        </label>
        <label style={{ flex: 1 }}>
          Cel sprintu
          <input type="text" value={goal} maxLength={1000} onChange={(e) => setGoal(e.target.value)} />
        </label>
      </div>
      <p className="small muted">Zmiana dat od razu przelicza terminy gotowości storek tego sprintu.</p>
      {(update.error ?? remove.error) && <p className="error">{(update.error ?? remove.error)!.message}</p>}
      <div className="row">
        <button className="btn pri" disabled={update.isPending}>
          Zapisz
        </button>
        <button type="button" className="btn ghost" onClick={onDone}>
          Anuluj
        </button>
        <span className="spacer" />
        <button
          type="button"
          className="btn danger"
          onClick={async () => {
            if (!(await confirmDialog({ title: `Usunąć ${sprint.name}?`, message: "Usunąć można tylko sprint bez storek.", confirmLabel: "Usuń sprint", danger: true }))) return;
            remove.mutate(sprint.id, { onSuccess: onDone });
          }}
        >
          Usuń sprint
        </button>
      </div>
    </form>
  );
}

/** Zamknięcie sprintu przez lidera (Z12-2): decyzja dla każdej niegotowej storki — następny sprint albo bez sprintu. */
function CloseSprint({ projectId, sprint, next, onDone }: { projectId: string; sprint: Sprint; next?: Sprint; onDone: () => void }) {
  const stories = useArtifacts(projectId, { type: ["story"], sprint_id: sprint.id });
  const close = useCloseSprint();
  const open = useOpenArtifact();
  const [choice, setChoice] = useState<Record<string, "move" | "unassign">>({});
  const notReady = (stories.data ?? []).filter((a) => !CLOSE_KEEPS_STATUSES.includes(a.status));
  const fallback: "move" | "unassign" = next ? "move" : "unassign";
  const early = sprint.state === "active" || sprint.state === "planned";
  const [result, setResult] = useState<string | null>(null);

  const submit = async () => {
    if (early && !(await confirmDialog({ title: `Zamknąć ${sprint.name} przed datą końca?`, message: `Sprint trwa do ${shortDate(sprint.ends_on)}. Zamknięcie wcześniej zostanie zapisane w historii.`, confirmLabel: "Zamknij sprint" })))
      return;
    const decisions = Object.fromEntries(notReady.map((a) => [a.id, choice[a.id] ?? fallback]));
    close.mutate(
      { sprintId: sprint.id, default_action: fallback, decisions },
      {
        onSuccess: (res) => {
          setResult(`Zamknięto ${sprint.name}. Przeniesione: ${res.moved_count}, bez sprintu: ${res.unassigned_count}.`);
          setTimeout(onDone, 1500);
        },
      },
    );
  };

  return (
    <div className="panel sprint-close" role="region" aria-label={`Zamknięcie: ${sprint.name}`}>
      <h3 style={{ marginTop: 0 }}>Zamknij {sprint.name}</h3>
      {stories.isPending ? (
        <p className="muted">Ładowanie storek…</p>
      ) : notReady.length === 0 ? (
        <p className="small">Wszystkie storki sprintu są gotowe — zamknięcie niczego nie przenosi.</p>
      ) : (
        <>
          <p className="small">
            Niegotowe storki ({notReady.length}) — zdecyduj, co z nimi zrobić.
            {!next && " Nie ma następnego sprintu, więc storki zostaną bez sprintu (albo dodaj sprint)."}
          </p>
          <ul className="close-list">
            {notReady.map((a) => (
              <li key={a.id} data-key={a.key}>
                <button className="btn link" onClick={() => open(a.id)}>
                  {a.key}
                </button>{" "}
                {a.title} <span className="chip">{STATUS_LABEL[a.status]}</span>
                <span className="spacer" />
                <select
                  aria-label={`Decyzja dla ${a.key}`}
                  value={choice[a.id] ?? fallback}
                  onChange={(e) => setChoice({ ...choice, [a.id]: e.target.value as "move" | "unassign" })}
                >
                  {next && <option value="move">przenieś do następnego ({next.name})</option>}
                  <option value="unassign">zostaw bez sprintu</option>
                </select>
              </li>
            ))}
          </ul>
        </>
      )}
      {close.error && <p className="error">{close.error.message}</p>}
      {result && <p className="ok-text">{result}</p>}
      <div className="row">
        <button className="btn pri" disabled={close.isPending || stories.isPending || !!result} onClick={() => void submit()}>
          Zatwierdź zamknięcie
        </button>
        <button className="btn ghost" onClick={onDone}>
          Anuluj
        </button>
      </div>
    </div>
  );
}

function ReopenButton({ sprint }: { sprint: Sprint }) {
  const reopen = useReopenSprint();
  return (
    <button
      className="btn sm"
      disabled={reopen.isPending}
      onClick={async () => {
        if (!(await confirmDialog({ title: `Otworzyć ponownie ${sprint.name}?`, message: "Storki przeniesione przy zamknięciu zostają tam, gdzie są.", confirmLabel: "Otwórz ponownie" }))) return;
        reopen.mutate(sprint.id);
      }}
    >
      Otwórz ponownie
    </button>
  );
}

function PlanningSettings({ projectId, settings }: { projectId: string; settings: { sprint_length_days: number; ready_buffer_days: number; due_soon_days: number; wip_limit: number } }) {
  const save = useUpdatePlanningSettings(projectId);
  const [v, setV] = useState(settings);
  const dirty = JSON.stringify(v) !== JSON.stringify(settings);
  const field = (k: keyof typeof v, label: string, min: number, max: number) => (
    <label>
      {label}
      <input type="number" min={min} max={max} value={v[k]} onChange={(e) => setV({ ...v, [k]: Number(e.target.value) })} />
    </label>
  );
  return (
    <form
      className="form group planning-settings"
      aria-label="Ustawienia planowania"
      onSubmit={(e) => {
        e.preventDefault();
        save.mutate(v);
      }}
    >
      <h2>Ustawienia planowania</h2>
      <div className="row">
        {field("sprint_length_days", "Długość sprintu (dni)", 1, 60)}
        {field("ready_buffer_days", "Bufor gotowości (dni robocze)", 0, 20)}
        {field("due_soon_days", "„Zbliża się termin” od (dni robocze)", 0, 20)}
        {field("wip_limit", "Limit storek w toku na analityka", 1, 50)}
      </div>
      {save.error && <p className="error">{save.error.message}</p>}
      <div className="row">
        <button className="btn" disabled={!dirty || save.isPending}>
          Zapisz ustawienia
        </button>
        {save.isSuccess && !dirty && <span className="small muted">Zapisano.</span>}
      </div>
    </form>
  );
}
