import { useState } from "react";
import { Link, useParams, useSearchParams } from "react-router-dom";
import type { Artifact, Member, Process } from "../api/client";
import { useArtifacts, useMe, useMembers, useProcesses } from "../api/hooks";
import { CreateArtifactDialog } from "../components/CreateArtifactDialog";
import { ArtifactCard, ItemRow } from "../components/ItemRow";
import { useOpenArtifact } from "../lib/navigation";
import { useMyRole } from "../lib/context";
import type { Schemas } from "../api/client";
import { canEdit, LIBRARY_TYPES, pluralPl, STATUS_LABEL, STORY_STATUSES } from "../lib/labels";

type View = "kroki" | "sprinty" | "linia";
const VIEWS: [View, string][] = [
  ["kroki", "Kroki procesu"],
  ["sprinty", "Sprinty"],
  ["linia", "Linia procesu"],
];

/** Tablica procesu: storki w krokach procesu — jako lista kroków, według sprintów albo jako linia procesu. */
export function Board() {
  const { workspaceId, projectId, processId } = useParams();
  const [params, setParams] = useSearchParams();
  const processes = useProcesses(projectId);
  const artifacts = useArtifacts(projectId);
  const members = useMembers(workspaceId);
  const role = useMyRole(workspaceId);
  const me = useMe();
  const open = useOpenArtifact();
  const [creating, setCreating] = useState<{ stepId?: string } | null>(null);
  const process = processes.data?.find((p) => p.id === processId);
  const view = (VIEWS.some(([v]) => v === params.get("widok")) ? params.get("widok") : "kroki") as View;
  const statusFilter = params.get("status") as Schemas["ArtifactStatus"] | null;
  const setStatusFilter = (s: Schemas["ArtifactStatus"] | null) => {
    const next = new URLSearchParams(params);
    if (s) next.set("status", s);
    else next.delete("status");
    setParams(next, { replace: true });
  };

  if (processes.isPending || artifacts.isPending) return <p className="muted">Ładowanie…</p>;
  if (processes.isError) return <p className="error">{processes.error.message}</p>;
  if (artifacts.isError) return <p className="error">{artifacts.error.message}</p>;
  if (!process) return <div className="empty">Nie znaleziono procesu.</div>;

  const all = artifacts.data;
  const stepIds = new Set(process.steps.map((s) => s.id));
  const allInProcess = all.filter((a) => a.step_id && stepIds.has(a.step_id) && a.status !== "archived");
  const allStories = allInProcess.filter((a) => a.type === "story");
  const inProcess = statusFilter ? allInProcess.filter((a) => a.status === statusFilter) : allInProcess;
  const stories = inProcess.filter((a) => a.type === "story");
  // Storki projektu bez kroku (opcja „— bez kroku —” w formularzu) — pokazujemy je, żeby nie ginęły z widoku.
  const unassignedAll = all.filter((a) => a.type === "story" && !a.step_id && a.status !== "archived");
  const unassigned = statusFilter ? unassignedAll.filter((a) => a.status === statusFilter) : unassignedAll;
  const canEditSteps = !!me.data && (me.data.user.is_admin || process.lead?.id === me.data.user.id);
  const openQuestions = allStories.reduce((n, a) => n + a.open_questions, 0);
  const review = all.filter((a) => a.review_required);
  const library = all.filter((a) => LIBRARY_TYPES.includes(a.type));
  const editable = canEdit(role);
  const setView = (v: View) => {
    const next = new URLSearchParams(params);
    next.set("widok", v);
    setParams(next, { replace: true });
  };

  return (
    <>
      <div className="page-head">
        <div>
          <h1>{process.name}</h1>
          <p className="lead">
            Proces ma {process.steps.length} {pluralPl(process.steps.length, "krok", "kroki", "kroków")}. Storki są przypisane
            do kroków procesu; reguły, pojęcia i inne wspólne elementy są w <Link to={`/w/${workspaceId}/p/${projectId}/biblioteka`}>bibliotece projektu</Link>.
          </p>
        </div>
        <div className="row">
          {canEditSteps && (
            <Link className="btn" to={`/w/${workspaceId}/p/${projectId}/zespol?kroki=${process.id}`}>
              Edytuj kroki
            </Link>
          )}
          {editable && (
            <button className="btn pri" onClick={() => setCreating({})}>
              + Dodaj user story
            </button>
          )}
        </div>
      </div>

      <div className="kpis">
        <button className="kpi brand" style={{ textAlign: "left", cursor: "pointer" }} onClick={() => setStatusFilter(null)}>
          <span>Storki w procesie</span>
          <strong>{allStories.length}</strong>
        </button>
        <button className="kpi" style={{ textAlign: "left", cursor: "pointer" }} onClick={() => setStatusFilter("in_review")}>
          <span>Do weryfikacji</span>
          <strong>{allStories.filter((a) => a.status === "in_review").length}</strong>
        </button>
        <button className="kpi" style={{ textAlign: "left", cursor: "pointer" }} onClick={() => setStatusFilter("approved")}>
          <span>Zatwierdzone</span>
          <strong>{allStories.filter((a) => a.status === "approved").length}</strong>
        </button>
        {unassignedAll.length > 0 && (
          <a className="kpi warn" href="#bez-kroku">
            <span>Storki bez kroku</span>
            <strong>{unassignedAll.length}</strong>
          </a>
        )}
        <Link className={`kpi${openQuestions ? " warn" : ""}`} to={`/w/${workspaceId}/p/${projectId}/pytania`}>
          <span>Otwarte pytania do biznesu</span>
          <strong>{openQuestions}</strong>
        </Link>
        <Link className={`kpi${review.length ? " warn" : ""}`} to={`/w/${workspaceId}/p/${projectId}/aktualizacja`}>
          <span>Do aktualizacji</span>
          <strong>{review.length}</strong>
        </Link>
        <Link className="kpi" to={`/w/${workspaceId}/p/${projectId}/biblioteka`}>
          <span>W bibliotece projektu</span>
          <strong>{library.length}</strong>
        </Link>
      </div>

      {review.length > 0 && (
        <div className="notice">
          <b>
            {review.length} {pluralPl(review.length, "artefakt wymaga", "artefakty wymagają", "artefaktów wymaga")} aktualizacji
          </b>{" "}
          — zmieniło się coś, od czego zależą. Otwórz artefakt, sprawdź zmianę i potwierdź aktualność.
        </div>
      )}

      <div className="filters" role="group" aria-label="Filtr statusu">
        <button className={`f${!statusFilter ? " on" : ""}`} onClick={() => setStatusFilter(null)}>
          Wszystkie statusy<span className="n">{allStories.length}</span>
        </button>
        {STORY_STATUSES.map((s) => {
          const n = allStories.filter((a) => a.status === s).length;
          if (!n) return null;
          return (
            <button key={s} className={`f${statusFilter === s ? " on" : ""}`} onClick={() => setStatusFilter(statusFilter === s ? null : s)}>
              <span className={`status st-${s}`} style={{ border: 0, background: "none", padding: 0 }}>
                {STATUS_LABEL[s]}
              </span>
              <span className="n">{n}</span>
            </button>
          );
        })}
      </div>

      <div className="toolbar">
        <div className="segmented" role="group" aria-label="Widok tablicy">
          {VIEWS.map(([v, label]) => (
            <button key={v} type="button" aria-pressed={view === v} onClick={() => setView(v)}>
              {label}
            </button>
          ))}
        </div>
        <span className="hint">
          {view === "kroki" && "Storki pogrupowane według kroków procesu — czytelne przy dowolnej liczbie kroków."}
          {view === "sprinty" && "Storki pogrupowane według sprintów — do planowania realizacji."}
          {view === "linia" && "Poglądowy widok procesu jako linii — najlepszy przy krótkich procesach."}
        </span>
      </div>

      {view === "kroki" && (
        <StepsView process={process} items={inProcess} members={members.data} editable={editable} onAdd={(stepId) => setCreating({ stepId })} />
      )}
      {view === "sprinty" && <SprintsView process={process} items={[...stories, ...unassigned]} members={members.data} />}
      {view === "linia" && <LineView process={process} items={inProcess} members={members.data} />}
      {view !== "sprinty" && unassigned.length > 0 && (
        <div id="bez-kroku" data-step="bez-kroku">
          <Group count={unassigned.length} head={<span className="name">Bez kroku — przypisz storkę do kroku w jej szczegółach</span>}>
            {unassigned.map((a) => (
              <ItemRow key={a.id} a={a} members={members.data} />
            ))}
          </Group>
        </div>
      )}

      {creating && (
        <CreateArtifactDialog
          workspaceId={workspaceId!}
          projectId={projectId!}
          processes={[process, ...(processes.data ?? []).filter((p) => p.id !== process.id)]}
          kind="story"
          defaultStepId={creating.stepId}
          onClose={() => setCreating(null)}
          onCreated={(a) => {
            setCreating(null);
            open(a.id);
          }}
        />
      )}
    </>
  );
}

function Group({ head, count, children, foot }: { head: React.ReactNode; count: number; children: React.ReactNode; foot?: React.ReactNode }) {
  const [collapsed, setCollapsed] = useState(false);
  return (
    <section className={`group${collapsed ? " collapsed" : ""}`}>
      <button className="group-head" aria-expanded={!collapsed} onClick={() => setCollapsed(!collapsed)}>
        <span className="caret">{collapsed ? "▸" : "▾"}</span>
        {head}
        <span className="spacer" />
        <span className="chip">{count}</span>
      </button>
      {!collapsed && (
        <>
          {children}
          {foot && <div className="group-foot">{foot}</div>}
        </>
      )}
    </section>
  );
}

function StepsView({ process, items, members, editable, onAdd }: { process: Process; items: Artifact[]; members?: Member[]; editable: boolean; onAdd: (stepId: string) => void }) {
  return (
    <>
      {process.steps.map((step) => {
        const here = items.filter((a) => a.step_id === step.id);
        const warn = here.some((a) => a.review_required);
        return (
          <div key={step.id} data-step={step.code}>
            <Group
              count={here.length}
              head={
                <>
                  <span className="code">Krok {step.code}</span>
                  <span className="name">{step.name}</span>
                  {warn && <span className="chip warn">do aktualizacji</span>}
                </>
              }
              foot={
                editable && (
                  <button className="add" onClick={() => onAdd(step.id)}>
                    Dodaj user story w kroku {step.code}
                  </button>
                )
              }
            >
              {here.length === 0 && <p className="muted small" style={{ margin: "8px 14px" }}>Brak user stories w tym kroku.</p>}
              {here.map((a) => (
                <ItemRow key={a.id} a={a} members={members} showType={a.type !== "story"} />
              ))}
            </Group>
          </div>
        );
      })}
    </>
  );
}

function SprintsView({ process, items, members }: { process: Process; items: Artifact[]; members?: Member[] }) {
  const sprintOf = (a: Artifact) => {
    const s = (a.attributes as Record<string, unknown>).sprint;
    return typeof s === "number" ? s : null;
  };
  const sprints = [...new Set(items.map(sprintOf))].sort((x, y) => (x ?? Infinity) - (y ?? Infinity));
  const stepCode = (a: Artifact) => process.steps.find((s) => s.id === a.step_id)?.code;
  if (items.length === 0) return <div className="empty">Brak storek w tym procesie.</div>;
  return (
    <>
      {sprints.map((sprint) => {
        const here = items
          .filter((a) => sprintOf(a) === sprint)
          .sort((x, y) => (stepCode(x) ?? "").localeCompare(stepCode(y) ?? "", "pl", { numeric: true }));
        return (
          <div key={String(sprint)} data-sprint={sprint ?? "brak"}>
            <Group
              count={here.length}
              head={sprint === null ? <span className="name">Bez sprintu</span> : <><span className="code">Sprint {sprint}</span></>}
            >
              {here.map((a) => (
                <ItemRow key={a.id} a={a} members={members} extra={<span className={`chip${a.step_id ? " brand" : ""}`}>{a.step_id ? `krok ${stepCode(a)}` : "bez kroku"}</span>} />
              ))}
            </Group>
          </div>
        );
      })}
    </>
  );
}

function LineView({ process, items, members }: { process: Process; items: Artifact[]; members?: Member[] }) {
  return (
    <div className="scroll">
      <div className="metro" style={{ "--n": process.steps.length } as React.CSSProperties}>
        {process.steps.map((step) => {
          const here = items.filter((a) => a.step_id === step.id);
          return (
            <section className="st" key={step.id} data-step={step.code}>
              <div className="stop">
                <i className={here.some((a) => a.review_required) ? "warn" : ""} />
              </div>
              <h3>
                <small>Krok {step.code}</small>
                {step.name}
              </h3>
              {here.map((a) => (
                <ArtifactCard key={a.id} a={a} members={members} />
              ))}
            </section>
          );
        })}
      </div>
    </div>
  );
}
