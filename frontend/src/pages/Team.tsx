import { useState } from "react";
import { useParams, useSearchParams } from "react-router-dom";
import type { Schemas } from "../api/client";
import { useMe, useProcesses, useProjects, useTeams } from "../api/hooks";
import { SprintsManager } from "../components/SprintsManager";
import { ROLES, TeamCard } from "../components/TeamCard";
import { ROLE_LABEL } from "../lib/labels";
import { ProcessLead, ProcessSteps } from "./Admin";
import { Templates } from "./Templates";

const ROLE_HELP: Record<Schemas["Role"], string> = {
  owner: "ustala skład zespołu, wskazuje liderów procesów, pracuje jak analityk",
  analyst: "tworzy i zmienia storki oraz bibliotekę",
  contributor: "np. PO, architekt — weryfikuje, zatwierdza, odpowiada na pytania",
  viewer: "tylko odczyt",
};

/**
 * Zespoły pracujące przy projektach tej przestrzeni (ADR-18). Dostęp do przestrzeni mają ich członkowie.
 * Lider zespołu dodaje osoby, zmienia role i usuwa; pozostali widzą skład.
 */
export function Team() {
  const { workspaceId, projectId } = useParams();
  const [params, setParams] = useSearchParams();
  // Zakładka „Sprinty” (iteracja 12, ADR-27) — sprinty należą do projektu, więc tylko w widoku projektu.
  // Zakładka „Szablony storek” (iteracja 13, D-05) należy do przestrzeni — jest też w widoku bez projektu.
  const widok = params.get("widok");
  const view = projectId && widok === "sprinty" ? "sprinty" : widok === "szablony" ? "szablony" : "zespol";
  const projects = useProjects(workspaceId);
  const project = projects.data?.find((p) => p.id === projectId);
  const me = useMe();
  const teams = useTeams();
  const isAdmin = !!me.data?.user.is_admin;
  const workspace = me.data?.workspaces.find((w) => w.id === workspaceId);
  const here = (teams.data ?? []).filter((t) => t.projects.some((p) => p.workspace_id === workspaceId));

  // Układ na pełną szerokość (uwaga z iteracji 9): po lewej składy zespołów, po prawej role i procesy z liderami;
  // na węższym ekranie jedna kolumna.
  return (
    <>
      <div className="page-head">
        <div>
          <h1>Zespół{workspace ? ` — ${workspace.name}` : ""}</h1>
          <p className="lead wide">
            Dostęp do tej przestrzeni mają członkowie zespołów przypisanych do jej projektów. Zespoły zakłada administrator, a ich skład
            ustala lider zespołu.
          </p>
        </div>
      </div>
      <div className="segmented" role="tablist" aria-label="Widoki zespołu" style={{ marginBottom: 16 }}>
        <button role="tab" aria-selected={view === "zespol"} onClick={() => setParams({})}>
          Skład i role
        </button>
        {projectId && (
          <button role="tab" aria-selected={view === "sprinty"} onClick={() => setParams({ widok: "sprinty" })}>
            Sprinty{project ? ` — ${project.key}` : ""}
          </button>
        )}
        <button role="tab" aria-selected={view === "szablony"} onClick={() => setParams({ widok: "szablony" })}>
          Szablony storek
        </button>
      </div>
      {view === "szablony" ? (
        <Templates />
      ) : view === "sprinty" && projectId ? (
        <SprintsManager projectId={projectId} />
      ) : (
      <div className="team-layout">
        <div className="team-main">
          {teams.isPending && <p className="muted">Ładowanie…</p>}
          {teams.isError && <p className="error">{teams.error.message}</p>}
          {teams.data && here.length === 0 && <div className="empty">Nie należysz do żadnego zespołu tej przestrzeni.</div>}
          {here.map((t) => (
            <TeamCard key={t.id} team={t} canManage={isAdmin || t.role === "owner"} meId={me.data?.user.id} />
          ))}
        </div>
        <div className="team-side">
          <section className="group role-legend" aria-label="Role w zespole">
            <h2>Role w zespole</h2>
            <ul className="role-help small">
              {ROLES.map((r) => (
                <li key={r}>
                  <b>{ROLE_LABEL[r]}</b> — {ROLE_HELP[r]}
                </li>
              ))}
            </ul>
          </section>
          <ProcessLeads workspaceId={workspaceId!} teams={teams.data ?? []} myId={me.data?.user.id} isAdmin={isAdmin} />
        </div>
      </div>
      )}
    </>
  );
}

/** Procesy przestrzeni i ich liderzy (ADR-17, ADR-28): lider zespołu wskazuje liderów, lider procesu zmienia jego kroki. */
function ProcessLeads(props: { workspaceId: string; teams: Schemas["TeamOut"][]; myId?: string; isAdmin: boolean }) {
  const projects = useProjects(props.workspaceId);
  if (!projects.data?.length) return null;
  return (
    <section className="group team-leads" aria-label="Procesy i ich liderzy">
      <h2>Procesy i ich liderzy</h2>
      <p className="small muted" style={{ marginTop: 0 }}>
        Lider procesu zmienia kroki tylko swojego procesu i widzi propozycje do biblioteki z jego storek. Nie staje się liderem zespołu (kontrybutor lub czytelnik zostaje podniesiony do analityka). Wskazuje go lider zespołu.
      </p>
      {projects.data.map((p) => (
        <ProjectProcesses
          key={p.id}
          projectId={p.id}
          label={`${p.key} · ${p.name}${p.team ? ` — zespół „${p.team.name}”` : " — bez zespołu"}`}
          team={props.teams.find((t) => t.id === p.team?.id)}
          myId={props.myId}
          isAdmin={props.isAdmin}
        />
      ))}
    </section>
  );
}

function ProjectProcesses(props: { projectId: string; label: string; team?: Schemas["TeamOut"]; myId?: string; isAdmin: boolean }) {
  const canManage = props.isAdmin || props.team?.role === "owner";
  const processes = useProcesses(props.projectId);
  // ?kroki=<id procesu> — skrót „Edytuj kroki” z tablicy procesu otwiera od razu edycję kroków.
  const [params] = useSearchParams();
  const [open, setOpen] = useState<string | null>(params.get("kroki"));
  return (
    <div className="team-processes">
      <div className="small muted">{props.label}</div>
      {processes.data?.map((proc) => {
        const mine = props.isAdmin || proc.lead?.id === props.myId;
        return (
          <div key={proc.id} className="team-process" role="group" aria-label={`Proces ${proc.name}`}>
            <div className="row">
              <b>{proc.name}</b>
              {proc.lead?.id === props.myId && <span className="chip brand">prowadzisz</span>}
              <span className="spacer" />
              {mine && (
                <button className="btn sm" onClick={() => setOpen(open === proc.id ? null : proc.id)}>
                  {open === proc.id ? "Ukryj kroki" : "Kroki procesu"}
                </button>
              )}
            </div>
            {canManage ? (
              <ProcessLead proc={proc} team={props.team} />
            ) : (
              <span className="small muted">Lider procesu: {proc.lead?.display_name ?? "nie wskazano"}{proc.lead && !proc.lead.is_active && " (konto nieaktywne)"}</span>
            )}
            {mine && open === proc.id && <ProcessSteps proc={proc} />}
          </div>
        );
      })}
    </div>
  );
}
