import { IntegrationConnection } from "../components/IntegrationConnection";
import { IntegrationSettingsEditor } from "../components/IntegrationQueue";
import { useState } from "react";
import type { Schemas } from "../api/client";
import {
  fetchDeletionPreview,
  useAdminAddStep,
  useAdminCreateProcess,
  useAdminCreateProject,
  useAdminCreateWorkspace,
  useAdminDeleteStructure,
  useAdminDeletions,
  useAdminUpdateProcess,
  useAdminUpdateProject,
  useAdminUpdateWorkspace,
  useAdminUpdateStep,
  useAdminWorkspaces,
  useCreateTeam,
  useDeleteStep,
  useDeleteTeam,
  useMe,
  useRenameTeam,
  useSetProcessLead,
  useTeams,
} from "../api/hooks";
import { confirmDialog } from "../components/ConfirmDialog";
import { formatDate } from "../lib/labels";
import { PersonPicker, TeamCard } from "../components/TeamCard";
import { UsersAdmin } from "../components/UsersAdmin";

type Ws = Schemas["AdminWorkspaceOut"];
type Proj = Schemas["AdminProjectOut"];
type Proc = Schemas["ProcessOut"];
type TeamT = Schemas["TeamOut"];

const slugify = (s: string) =>
  s
    .toLowerCase()
    .normalize("NFD")
    .replace(/[̀-ͯ]/g, "")
    .replace(/ł/g, "l")
    .replace(/[^a-z0-9]+/g, "-")
    .replace(/^-|-$/g, "");

type Selection = { kind: "workspace" | "project" | "process"; id: string } | null;

/**
 * Administracja systemu (ADR-16, ADR-17, ADR-18, ADR-32): zakładki „Struktura” (Przestrzeń → Projekt → Proces), „Zespoły”
 * i „Użytkownicy” (katalog kont).
 * W strukturze po lewej drzewo, po prawej szczegóły zaznaczonego elementu; zespół wybiera się w projekcie.
 */
export function Admin() {
  const me = useMe();
  const isAdmin = !!me.data?.user.is_admin;
  const [tab, setTab] = useState<"structure" | "teams" | "users">("structure");
  if (me.isPending) return <p className="muted">Ładowanie…</p>;
  if (!isAdmin)
    return (
      <>
        <h1>Administracja</h1>
        <div className="empty">Ta sekcja jest dostępna tylko dla administratora systemu.</div>
      </>
    );
  return (
    <div className="page-narrow">
      <h1>Administracja</h1>
      <div className="segmented admin-tabs" role="tablist" aria-label="Administracja">
        <button role="tab" aria-selected={tab === "structure"} onClick={() => setTab("structure")}>
          Struktura
        </button>
        <button role="tab" aria-selected={tab === "teams"} onClick={() => setTab("teams")}>
          Zespoły
        </button>
        <button role="tab" aria-selected={tab === "users"} onClick={() => setTab("users")}>
          Użytkownicy
        </button>
      </div>
      {tab === "structure" && <Structure />}
      {tab === "teams" && <Teams meId={me.data?.user.id} />}
      {tab === "users" && <UsersAdmin meId={me.data?.user.id} />}
    </div>
  );
}

/** Zespoły (ADR-18): administrator zakłada zespół i wskazuje lidera; skład ustala lider (albo administrator). */
function Teams({ meId }: { meId?: string }) {
  const teams = useTeams();
  const [creating, setCreating] = useState(false);
  return (
    <>
      <p className="lead">
        Zespół to grupa osób z rolami. Przypisz go do projektu (zakładka „Struktura”) — jego członkowie dostaną dostęp do tego
        projektu i do elementów wspólnych jego przestrzeni. Skład zespołu ustala jego lider, wybierając osoby z listy w zakładce „Użytkownicy”.
      </p>
      <div className="row" style={{ marginBottom: 12 }}>
        {!creating && (
          <button className="btn pri sm" onClick={() => setCreating(true)}>
            + Nowy zespół
          </button>
        )}
      </div>
      {creating && <NewTeam onDone={() => setCreating(false)} />}
      {teams.isPending && <p className="muted">Ładowanie…</p>}
      {teams.isError && <p className="error">{teams.error.message}</p>}
      {teams.data?.length === 0 && !creating && <div className="empty">Brak zespołów. Zacznij od „+ Nowy zespół”.</div>}
      {teams.data?.map((t) => (
        <TeamCard key={t.id} team={t} canManage meId={meId}>
          <TeamActions team={t} />
        </TeamCard>
      ))}
    </>
  );
}

function TeamActions({ team }: { team: TeamT }) {
  const rename = useRenameTeam();
  const remove = useDeleteTeam();
  return (
    <>
      <Rename value={team.name} label="Nazwa zespołu" onSave={(name) => rename.mutateAsync({ teamId: team.id, name })} />
      <button
        className="btn sm danger"
        disabled={team.projects.length > 0 || remove.isPending}
        title={team.projects.length > 0 ? "Usunąć można tylko zespół bez projektów" : undefined}
        onClick={async () => {
          const ok = await confirmDialog({
            title: `Usunąć zespół „${team.name}”?`,
            message: "Zespół nie pracuje przy żadnym projekcie. Wpis zostanie w historii.",
            confirmLabel: "Usuń zespół",
            danger: true,
          });
          if (ok) remove.mutate(team.id);
        }}
      >
        Usuń zespół
      </button>
      {(rename.error ?? remove.error) && <p className="error">{(rename.error ?? remove.error)!.message}</p>}
    </>
  );
}

function NewTeam({ onDone }: { onDone: () => void }) {
  const create = useCreateTeam();
  const [name, setName] = useState("");
  const [leader, setLeader] = useState<Schemas["PersonRef"] | null>(null);
  return (
    <form
      className="inline-form admin-form"
      aria-label="Nowy zespół"
      onSubmit={(e) => {
        e.preventDefault();
        if (leader) create.mutateAsync({ name: name.trim(), leader }).then(onDone, () => undefined);
      }}
    >
      <label className="field" style={{ flex: "1 1 240px" }}>
        Nazwa zespołu
        <input type="text" value={name} onChange={(e) => setName(e.target.value)} required autoFocus placeholder="np. Zespół analityków kart" />
      </label>
      <PersonPicker label="Lider zespołu" onChange={setLeader} />
      {create.isError && <p className="error">{create.error.message}</p>}
      <div className="row">
        <button className="btn pri" disabled={!name.trim() || !leader || create.isPending}>
          Utwórz zespół
        </button>
        <button type="button" className="btn" onClick={onDone}>
          Anuluj
        </button>
      </div>
    </form>
  );
}

function Structure() {
  const [showArchived, setShowArchived] = useState(false);
  const structure = useAdminWorkspaces(true, showArchived);
  const [picked, setPicked] = useState<Selection>(null);
  const [creatingWs, setCreatingWs] = useState(false);
  const workspaces = structure.data ?? [];
  const found = locate(workspaces, picked) ?? locate(workspaces, workspaces[0] && { kind: "workspace", id: workspaces[0].id });
  const select = (s: Selection) => {
    setCreatingWs(false);
    setPicked(s);
  };
  return (
    <>
      <p className="lead">
        Struktura pracy: <b>przestrzeń</b> (np. departament) → <b>projekt</b> → <b>proces</b> z krokami. Każdy projekt ma{" "}
        <b>zespół</b> (zakładka „Zespoły”) — jego członkowie mają dostęp do treści tego projektu i do elementów wspólnych przestrzeni. Każdy proces ma <b>lidera</b> z zespołu
        projektu, który zmienia kroki swojego procesu. Administrator nie ma dostępu do treści (storek, biblioteki), chyba że należy do
        zespołu.
      </p>
      {structure.isError && <p className="error">{structure.error.message}</p>}
      <div className="admin-layout">
        <nav className="admin-tree" aria-label="Struktura">
          <div className="admin-tree-tools">
            <button className="btn pri sm" onClick={() => setCreatingWs(true)}>
              + Nowa przestrzeń
            </button>
            <label className="small muted row" style={{ gap: 4 }}>
              <input type="checkbox" checked={showArchived} onChange={(e) => setShowArchived(e.target.checked)} />
              pokaż wycofane
            </label>
          </div>
          {structure.isPending && <p className="muted small">Ładowanie…</p>}
          <ul role="tree" aria-label="Przestrzenie, projekty i procesy">
            {workspaces.map((w) => (
              <TreeNode
                key={w.id}
                level={1}
                label={w.name}
                hint={w.archived ? "wycofana" : count(w.projects.length, "projekt", "projekty", "projektów")}
                active={!creatingWs && found?.kind === "workspace" && found.ws.id === w.id}
                dim={w.archived}
                onClick={() => select({ kind: "workspace", id: w.id })}
              >
                {w.projects.map((p) => (
                  <TreeNode
                    key={p.id}
                    level={2}
                    label={`${p.key} · ${p.name}`}
                    hint={p.archived ? "wycofany" : p.team ? `zespół: ${p.team.name}` : "bez zespołu"}
                    warn={!p.archived && !p.team}
                    active={!creatingWs && found?.kind === "project" && found.project.id === p.id}
                    dim={p.archived}
                    onClick={() => select({ kind: "project", id: p.id })}
                  >
                    {p.processes.map((proc) => (
                      <TreeNode
                        key={proc.id}
                        level={3}
                        label={proc.name}
                        hint={proc.archived ? "wycofany" : proc.lead ? `lider: ${leadName(proc.lead)}` : "bez lidera"}
                        warn={!proc.archived && !proc.lead}
                        dim={proc.archived}
                        active={!creatingWs && found?.kind === "process" && found.process.id === proc.id}
                        onClick={() => select({ kind: "process", id: proc.id })}
                      />
                    ))}
                  </TreeNode>
                ))}
              </TreeNode>
            ))}
          </ul>
        </nav>
        <section className="admin-detail" aria-label="Szczegóły">
          {creatingWs ? (
            <NewWorkspace
              onDone={(id) => {
                setCreatingWs(false);
                if (id) setPicked({ kind: "workspace", id });
              }}
            />
          ) : !found ? (
            <div className="empty">Brak przestrzeni. Zacznij od „+ Nowa przestrzeń”.</div>
          ) : (
            <>
              <Breadcrumb found={found} onPick={select} />
              {found.kind === "workspace" && <WorkspaceDetail key={found.ws.id} w={found.ws} onPick={select} />}
              {found.kind === "project" && <ProjectDetail key={found.project.id} p={found.project} onPick={select} />}
              {found.kind === "process" && <ProcessDetail key={found.process.id} proc={found.process} project={found.project} onPick={select} />}
            </>
          )}
        </section>
      </div>
      <Deletions />
    </>
  );
}

/** Ślad trwałych usunięć (ADR-35): kto, co i kiedy — z dziennika audytu, także po usunięciu całej przestrzeni. */
function Deletions() {
  const deletions = useAdminDeletions();
  if (!deletions.data?.length) return null;
  return (
    <details className="admin-deletions">
      <summary>Trwale usunięte ({deletions.data.length})</summary>
      <ul className="admin-list" aria-label="Trwale usunięte">
        {deletions.data.map((d) => (
          <li key={d.id}>
            <span>{d.summary}</span>
            <span className="small muted">
              {d.actor_name ?? "—"} · {formatDate(d.occurred_at)}
            </span>
          </li>
        ))}
      </ul>
    </details>
  );
}

type Found =
  | { kind: "workspace"; ws: Ws }
  | { kind: "project"; ws: Ws; project: Proj }
  | { kind: "process"; ws: Ws; project: Proj; process: Proc };

function locate(workspaces: Ws[], s: Selection | undefined): Found | null {
  if (!s) return null;
  for (const ws of workspaces) {
    if (s.kind === "workspace" && ws.id === s.id) return { kind: "workspace", ws };
    for (const project of ws.projects) {
      if (s.kind === "project" && project.id === s.id) return { kind: "project", ws, project };
      for (const process of project.processes)
        if (s.kind === "process" && process.id === s.id) return { kind: "process", ws, project, process };
    }
  }
  return null;
}

/** Polska odmiana: 1 projekt, 2–4 projekty, 5+ projektów. */
function count(n: number, one: string, few: string, many: string) {
  const word = n === 1 ? one : n % 10 >= 2 && n % 10 <= 4 && (n % 100 < 12 || n % 100 > 14) ? few : many;
  return `${n} ${word}`;
}

function TreeNode(props: {
  level: number;
  label: string;
  hint: string;
  active: boolean;
  dim?: boolean;
  warn?: boolean;
  onClick: () => void;
  children?: React.ReactNode;
}) {
  const hasChildren = Array.isArray(props.children) ? props.children.length > 0 : !!props.children;
  const [open, setOpen] = useState(true);
  return (
    <li role="treeitem" aria-level={props.level} aria-selected={props.active} aria-expanded={hasChildren ? open : undefined}>
      <div className={`tree-row lvl-${props.level}${props.active ? " active" : ""}${props.dim ? " dim" : ""}`}>
        {hasChildren ? (
          <button className="tree-toggle" aria-label={open ? `Zwiń ${props.label}` : `Rozwiń ${props.label}`} onClick={() => setOpen(!open)}>
            {open ? "▾" : "▸"}
          </button>
        ) : (
          <span className="tree-toggle" />
        )}
        <button className="tree-label" onClick={props.onClick}>
          <span className="tree-name">{props.label}</span>
          <span className={`tree-hint${props.warn ? " warn" : ""}`}>{props.hint}</span>
        </button>
      </div>
      {hasChildren && open && <ul role="group">{props.children}</ul>}
    </li>
  );
}

function Breadcrumb({ found, onPick }: { found: Found; onPick: (s: Selection) => void }) {
  const parts: { label: string; s: Selection }[] = [{ label: found.ws.name, s: { kind: "workspace", id: found.ws.id } }];
  if (found.kind !== "workspace") parts.push({ label: found.project.key, s: { kind: "project", id: found.project.id } });
  if (found.kind === "process") parts.push({ label: found.process.name, s: { kind: "process", id: found.process.id } });
  return (
    <nav className="crumbs small" aria-label="Ścieżka">
      {parts.map((p, i) => (
        <span key={i}>
          {i > 0 && <span className="muted"> › </span>}
          {i < parts.length - 1 ? (
            <button className="btn link small" onClick={() => onPick(p.s)}>
              {p.label}
            </button>
          ) : (
            <b>{p.label}</b>
          )}
        </span>
      ))}
    </nav>
  );
}

const KIND_LABEL = { workspace: "Przestrzeń", project: "Projekt", process: "Proces" } as const;

function DetailHead({ kind, title, children }: { kind: keyof typeof KIND_LABEL; title: string; children?: React.ReactNode }) {
  return (
    <div className="admin-detail-head">
      <div>
        <span className="eyebrow">{KIND_LABEL[kind]}</span>
        <h2>{title}</h2>
      </div>
      <div className="row">{children}</div>
    </div>
  );
}

function NewWorkspace({ onDone }: { onDone: (id?: string) => void }) {
  const create = useAdminCreateWorkspace();
  const [name, setName] = useState("");
  return (
    <form
      className="admin-form"
      aria-label="Nowa przestrzeń"
      onSubmit={(e) => {
        e.preventDefault();
        create.mutateAsync({ name: name.trim(), slug: slugify(name) }).then((ws) => onDone(ws.id), () => undefined);
      }}
    >
      <DetailHead kind="workspace" title="Nowa przestrzeń" />
      <p className="small muted" style={{ flex: "1 1 100%", margin: 0 }}>
        Przestrzeń to np. departament. Dostęp do niej dają zespoły przypisane do jej projektów.
      </p>
      <label className="field" style={{ flex: "1 1 320px" }}>
        Nazwa przestrzeni
        <input type="text" value={name} onChange={(e) => setName(e.target.value)} required placeholder="np. Departament Kart" autoFocus />
      </label>
      {create.isError && <p className="error">{create.error.message}</p>}
      <div className="row">
        <button className="btn pri" disabled={slugify(name).length < 2 || create.isPending}>
          Utwórz przestrzeń
        </button>
        <button type="button" className="btn" onClick={() => onDone()}>
          Anuluj
        </button>
      </div>
    </form>
  );
}

function Rename({ value, label, onSave }: { value: string; label: string; onSave: (v: string) => Promise<unknown> }) {
  const [editing, setEditing] = useState(false);
  const [name, setName] = useState(value);
  if (!editing)
    return (
      <button
        className="btn sm"
        onClick={() => {
          setName(value);
          setEditing(true);
        }}
      >
        Zmień nazwę
      </button>
    );
  return (
    <form
      className="row"
      onSubmit={(e) => {
        e.preventDefault();
        onSave(name.trim()).then(() => setEditing(false), () => undefined);
      }}
    >
      <input type="text" aria-label={label} value={name} onChange={(e) => setName(e.target.value)} autoFocus />
      <button className="btn sm pri" disabled={!name.trim()}>
        Zapisz
      </button>
      <button type="button" className="btn sm" onClick={() => setEditing(false)}>
        Anuluj
      </button>
    </form>
  );
}

function WorkspaceDetail({ w, onPick }: { w: Ws; onPick: (s: Selection) => void }) {
  const update = useAdminUpdateWorkspace();
  const [adding, setAdding] = useState(false);
  const active = w.projects.filter((p) => !p.archived).length;
  return (
    <div role="region" aria-label={`Przestrzeń ${w.name}`}>
      <DetailHead kind="workspace" title={w.name}>
        <Rename value={w.name} label="Nazwa przestrzeni" onSave={(name) => update.mutateAsync({ workspaceId: w.id, name })} />
        {w.archived ? (
          <button className="btn sm" onClick={() => update.mutate({ workspaceId: w.id, archived: false })}>
            Przywróć
          </button>
        ) : (
          <button
            className="btn sm"
            disabled={active > 0 || update.isPending}
            title={active > 0 ? "Wycofać można tylko przestrzeń bez aktywnych projektów" : undefined}
            onClick={async () =>
              (await confirmDialog({
                title: `Wycofać przestrzeń „${w.name}”?`,
                message: "Zniknie z list; historia zostaje, można ją przywrócić.",
                confirmLabel: "Wycofaj",
                danger: true,
              })) && update.mutate({ workspaceId: w.id, archived: true })
            }
          >
            Wycofaj przestrzeń
          </button>
        )}
        <DeleteButton kind="workspace" id={w.id} />
      </DetailHead>
      <dl className="admin-facts">
        <dt>Zespoły</dt>
        <dd>
          {[...new Set(w.projects.filter((p) => p.team).map((p) => p.team!.name))].join(", ") || (
            <span className="muted">brak — przypisz zespoły w projektach</span>
          )}
        </dd>
        <dt>Dostęp</dt>
        <dd>{count(w.member_count, "osoba", "osoby", "osób")}</dd>
        <dt>Liderzy</dt>
        <dd>{w.owners.map((o) => o.display_name).join(", ") || <span className="muted">brak</span>}</dd>
      </dl>
      {update.isError && <p className="error">{update.error.message}</p>}
      <div className="admin-section-head">
        <h3>Projekty</h3>
        {!adding && !w.archived && (
          <button className="btn sm" onClick={() => setAdding(true)}>
            + Nowy projekt
          </button>
        )}
      </div>
      {adding && (
        <NewProject
          workspaceId={w.id}
          onDone={(id) => {
            setAdding(false);
            if (id) onPick({ kind: "project", id });
          }}
        />
      )}
      {w.projects.length === 0 && !adding && <p className="muted small">Brak projektów.</p>}
      <ul className="admin-list">
        {w.projects.map((p) => (
          <li key={p.id}>
            <button className="btn link" onClick={() => onPick({ kind: "project", id: p.id })}>
              <b>{p.key}</b> · {p.name}
            </button>
            <span className="small muted">
              {p.team ? `zespół: ${p.team.name}` : "bez zespołu"} · {count(p.processes.length, "proces", "procesy", "procesów")}
              {p.archived && " · wycofany"}
            </span>
          </li>
        ))}
      </ul>
    </div>
  );
}

function ProjectDetail({ p, onPick }: { p: Proj; onPick: (s: Selection) => void }) {
  const [adding, setAdding] = useState(false);
  const update = useAdminUpdateProject();
  const active = p.processes.filter((x) => !x.archived).length;
  return (
    <div role="region" aria-label={`Projekt ${p.key}`}>
      <DetailHead kind="project" title={`${p.key} · ${p.name}`}>
        <Rename value={p.name} label="Nazwa projektu" onSave={(name) => update.mutateAsync({ projectId: p.id, name })} />
        <ArchiveButton
          what="projekt"
          name={`${p.key} · ${p.name}`}
          archived={p.archived}
          blocked={active > 0 ? "Wycofać można tylko projekt bez aktywnych procesów — najpierw wycofaj procesy" : undefined}
          pending={update.isPending}
          onChange={(archived) => update.mutate({ projectId: p.id, archived })}
        />
        <DeleteButton kind="project" id={p.id} onDeleted={() => onPick({ kind: "workspace", id: p.workspace_id })} />
      </DetailHead>
      {update.isError && <p className="error">{update.error.message}</p>}
      <ProjectTeam p={p} />
      <ProjectIntegrations p={p} />
      <div className="admin-section-head">
        <h3>Procesy</h3>
        {!adding && !p.archived && (
          <button className="btn sm" onClick={() => setAdding(true)}>
            + Nowy proces
          </button>
        )}
      </div>
      {adding && (
        <NewProcess
          projectId={p.id}
          onDone={(id) => {
            setAdding(false);
            if (id) onPick({ kind: "process", id });
          }}
        />
      )}
      {p.processes.length === 0 && !adding && <p className="muted small">Brak procesów.</p>}
      <ul className="admin-list">
        {p.processes.map((proc) => (
          <li key={proc.id}>
            <button className="btn link" onClick={() => onPick({ kind: "process", id: proc.id })}>
              {proc.name}
            </button>
            <span className={`small ${proc.lead || proc.archived ? "muted" : "warn-text"}`}>
              {proc.archived ? "wycofany" : proc.lead ? `lider: ${leadName(proc.lead)}` : "bez lidera"} ·{" "}
              {count(proc.steps.length, "krok", "kroki", "kroków")}
            </span>
          </li>
        ))}
      </ul>
    </div>
  );
}

/** Integracje projektu (iteracja 15, ADR-31): tryb — symulacja albo Atlassian Cloud — i „Sprawdź połączenie”. */
function ProjectIntegrations({ p }: { p: Proj }) {
  const [message, setMessage] = useState<string | null>(null);
  return (
    <section aria-label="Integracje projektu">
      <h3>Integracje: Atlassian Cloud</h3>
      <p className="small muted">
        Jira i Confluence projektu działają w symulacji albo — gdy serwer ma dane połączenia — w prawdziwej witrynie Atlassian
        Cloud. Teams zawsze w symulacji.
      </p>
      <IntegrationConnection projectId={p.id} onDone={setMessage} />
      <h3>Ustawienia integracji</h3>
      <IntegrationSettingsEditor projectId={p.id} onDone={setMessage} />
      {message && (
        <p className="small" role="status">
          {message}
        </p>
      )}
    </section>
  );
}

const DELETE_TEXT = {
  workspace: { what: "przestrzeń", note: "Zespoły i konta zostają." },
  project: { what: "projekt", note: "Elementy wspólne przestrzeni i zespół zostają." },
  process: { what: "proces", note: "Biblioteka, źródła i sprinty projektu zostają." },
} as const;

/** Skutki usunięcia jako lista zdań: tylko niezerowe pozycje. */
function deletionDetails({ counts: c }: Schemas["DeletionPreview"]) {
  const rows: [number, string, string, string][] = [
    [c.projects, "projekt", "projekty", "projektów"],
    [c.processes, "proces", "procesy", "procesów"],
    [c.stories, "storka", "storki", "storek"],
    [c.library, "element biblioteki", "elementy biblioteki", "elementów biblioteki"],
    [c.questions, "pytanie do biznesu", "pytania do biznesu", "pytań do biznesu"],
    [c.sources, "źródło", "źródła", "źródeł"],
    [c.sprints, "sprint", "sprinty", "sprintów"],
    [c.pending_proposals, "propozycja do decyzji", "propozycje do decyzji", "propozycji do decyzji"],
    [c.external_links, "powiązanie z Jirą lub Confluence", "powiązania z Jirą lub Confluence", "powiązań z Jirą lub Confluence"],
    [c.unsent_jobs, "niewysłane zadanie do Jiry lub Confluence", "niewysłane zadania do Jiry lub Confluence", "niewysłanych zadań do Jiry lub Confluence"],
  ];
  const out = rows.filter(([n]) => n > 0).map(([n, one, few, many]) => count(n, one, few, many));
  if (c.outside_relations)
    out.push(`powiązania z tą treścią straci ${count(c.outside_relations, "element", "elementy", "elementów")} spoza usuwanego zakresu`);
  return out.length ? out : ["brak zawartości"];
}

/** Trwałe usunięcie (ADR-35): podgląd skutków, potem okno z przepisaniem nazwy. Wycofanie zostaje łagodniejszą opcją. */
function DeleteButton({ kind, id, onDeleted }: { kind: keyof typeof DELETE_TEXT; id: string; onDeleted?: () => void }) {
  const remove = useAdminDeleteStructure();
  const [error, setError] = useState<string | null>(null);
  const [checking, setChecking] = useState(false);
  const { what, note } = DELETE_TEXT[kind];
  const onClick = async () => {
    setError(null);
    setChecking(true);
    try {
      const preview = await fetchDeletionPreview(kind, id);
      if (preview.blocked) return setError(preview.blocked);
      const ok = await confirmDialog({
        title: `Trwale usunąć ${what} „${preview.name}”?`,
        message: "Tego nie da się cofnąć. Zniknie:",
        details: deletionDetails(preview),
        note: `${note} Zgłoszenia w Jirze i strony w Confluence też. W historii zostaje wpis, kto i kiedy usunął.`,
        requireText: preview.name,
        confirmLabel: "Usuń trwale",
        danger: true,
      });
      if (!ok) return;
      await remove.mutateAsync({ kind, id, confirm: preview.name });
      onDeleted?.();
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setChecking(false);
    }
  };
  return (
    <>
      <button className="btn sm danger" disabled={checking || remove.isPending} onClick={onClick}>
        Usuń {what}
      </button>
      {error && (
        <p className="error" role="alert">
          {error}
        </p>
      )}
    </>
  );
}

const leadName = (lead: NonNullable<Proc["lead"]>) => `${lead.display_name}${lead.is_active ? "" : " (konto nieaktywne)"}`;

/** Wycofanie / przywrócenie elementu struktury — odwracalne, treść i historia zostają. Trwałe usunięcie: DeleteButton. */
function ArchiveButton(props: {
  what: string;
  name: string;
  archived: boolean;
  blocked?: string;
  pending: boolean;
  onChange: (archived: boolean) => void;
}) {
  if (props.archived)
    return (
      <button className="btn sm" disabled={props.pending} onClick={() => props.onChange(false)}>
        Przywróć
      </button>
    );
  return (
    <button
      className="btn sm"
      disabled={!!props.blocked || props.pending}
      title={props.blocked}
      onClick={async () => {
        const ok = await confirmDialog({
          title: `Wycofać ${props.what} „${props.name}”?`,
          message: "Zniknie z list i tablicy; treść i historia zostają, można go przywrócić.",
          confirmLabel: "Wycofaj",
        });
        if (ok) props.onChange(true);
      }}
    >
      Wycofaj {props.what}
    </button>
  );
}

/** Zespół projektu (ADR-18, ADR-32): jego członkowie mają dostęp do treści projektu; liderów procesów wybiera się z niego. */
function ProjectTeam({ p }: { p: Proj }) {
  const teams = useTeams();
  const update = useAdminUpdateProject();
  return (
    <div className="admin-lead" role="group" aria-label="Zespół projektu">
      <div className="row">
        <span className="eyebrow">Zespół projektu</span>
        <select
          aria-label="Zespół projektu"
          value={p.team?.id ?? ""}
          disabled={update.isPending}
          onChange={(e) => update.mutate({ projectId: p.id, team_id: e.target.value || null })}
        >
          <option value="">— bez zespołu —</option>
          {teams.data?.map((t) => (
            <option key={t.id} value={t.id}>
              {t.name} ({count(t.members.length, "osoba", "osoby", "osób")})
            </option>
          ))}
        </select>
      </div>
      <p className="small muted" style={{ margin: "4px 0 0" }}>
        Członkowie zespołu mają dostęp do treści tego projektu (i do elementów wspólnych przestrzeni). Nowy zespół załóż w zakładce „Zespoły”.
      </p>
      {update.isError && <p className="error">{update.error.message}</p>}
    </div>
  );
}

function ProcessDetail({ proc, project, onPick }: { proc: Proc; project: Proj; onPick: (s: Selection) => void }) {
  const rename = useAdminUpdateProcess();
  const teams = useTeams();
  return (
    <div role="region" aria-label={`Proces ${proc.name}`}>
      <DetailHead kind="process" title={proc.name}>
        <Rename value={proc.name} label="Nazwa procesu" onSave={(name) => rename.mutateAsync({ processId: proc.id, name })} />
        <ArchiveButton
          what="proces"
          name={proc.name}
          archived={proc.archived}
          pending={rename.isPending}
          onChange={(archived) => rename.mutate({ processId: proc.id, archived })}
        />
        <DeleteButton kind="process" id={proc.id} onDeleted={() => onPick({ kind: "project", id: project.id })} />
      </DetailHead>
      {rename.isError && <p className="error">{rename.error.message}</p>}
      <ProcessLead proc={proc} team={teams.data?.find((t) => t.id === project.team?.id)} noTeam={!project.team} />
      <h3>Kroki procesu</h3>
      <ProcessSteps proc={proc} />
    </div>
  );
}

/** Lider procesu (ADR-17/18/28): wybierany spośród zespołu projektu; rola w zespole zostaje (co najmniej analityk). */
export function ProcessLead({ proc, team, noTeam }: { proc: Proc; team?: TeamT; noTeam?: boolean }) {
  const setLead = useSetProcessLead();
  const [editing, setEditing] = useState(false);
  const [choice, setChoice] = useState("");
  const people = [...(team?.members ?? [])].sort((a, b) => a.user.display_name.localeCompare(b.user.display_name, "pl"));
  return (
    <div className="admin-lead" role="group" aria-label="Lider procesu">
      <div className="row">
        <span className="eyebrow">Lider procesu</span>
        {proc.lead ? (
          <b>
            {proc.lead.display_name} <span className="small muted">({proc.lead.email})</span>{" "}
            {!proc.lead.is_active && <span className="chip warn">konto nieaktywne</span>}
          </b>
        ) : (
          <span className="warn-text">nie wskazano</span>
        )}
        <span className="spacer" />
        {!editing && (!noTeam || proc.lead) && (
          <button
            className="btn sm"
            onClick={() => {
              // Lider spoza zespołu nie ma swojej opcji na liście — zaczynamy od „bez lidera”, żeby stan zgadzał się z widokiem.
              setChoice(people.some((m) => m.user.id === proc.lead?.id) ? proc.lead!.id : "");
              setEditing(true);
            }}
          >
            {proc.lead ? "Zmień lidera" : "Wskaż lidera"}
          </button>
        )}
      </div>
      <p className="small muted" style={{ margin: "4px 0 0" }}>
        {noTeam
          ? "Projekt nie ma zespołu — przypisz go w szczegółach projektu, potem wybierz lidera z jego członków."
          : `Lider wybierany z zespołu projektu${team ? ` „${team.name}”` : ""}: zmienia kroki tylko tego procesu i widzi propozycje do biblioteki z jego storek. Kontrybutor lub czytelnik zostaje podniesiony do analityka; liderem zespołu nie zostaje.`}
      </p>
      {editing && (
        <form
          className="admin-form"
          aria-label="Wskaż lidera procesu"
          style={{ marginTop: 10 }}
          onSubmit={(e) => {
            e.preventDefault();
            setLead.mutateAsync({ processId: proc.id, user_id: choice || null }).then(() => setEditing(false), () => undefined);
          }}
        >
          <label className="field" style={{ flex: "1 1 260px" }}>
            Osoba z zespołu
            <select value={choice} onChange={(e) => setChoice(e.target.value)}>
              <option value="">— bez lidera —</option>
              {people.map((m) => (
                <option key={m.user.id} value={m.user.id}>
                  {m.user.display_name} ({m.user.email})
                </option>
              ))}
            </select>
          </label>
          {setLead.isError && <p className="error">{setLead.error.message}</p>}
          <div className="row">
            <button className="btn pri" disabled={setLead.isPending}>
              Zapisz lidera
            </button>
            <button type="button" className="btn" onClick={() => setEditing(false)}>
              Anuluj
            </button>
          </div>
        </form>
      )}
    </div>
  );
}

function NewProject({ workspaceId, onDone }: { workspaceId: string; onDone: (id?: string) => void }) {
  const create = useAdminCreateProject();
  const teams = useTeams();
  const [key, setKey] = useState("");
  const [name, setName] = useState("");
  // Klucz projektu: 2–20 znaków, wielkie litery i cyfry, zaczyna się od litery (jak walidacja na serwerze).
  const keyOk = /^[A-Z][A-Z0-9_]{1,19}$/.test(key.trim());
  const [team, setTeam] = useState("");
  return (
    <form
      className="inline-form admin-form"
      aria-label="Nowy projekt"
      onSubmit={(e) => {
        e.preventDefault();
        create.mutateAsync({ workspaceId, key: key.trim(), name: name.trim(), team_id: team || null }).then((p) => onDone(p.id), () => undefined);
      }}
    >
      <label className="field" style={{ width: 210 }}>
        Klucz
        <input type="text" value={key} onChange={(e) => setKey(e.target.value.toUpperCase())} required placeholder="np. KART" maxLength={20} autoFocus />
        <span className={`small${key.trim() && !keyOk ? " error" : " muted"}`} style={{ fontWeight: 400 }}>
          2–20 znaków: wielkie litery, cyfry i „_”, pierwsza litera.
        </span>
      </label>
      <label className="field" style={{ flex: "1 1 240px" }}>
        Nazwa projektu
        <input type="text" value={name} onChange={(e) => setName(e.target.value)} required />
      </label>
      <label className="field" style={{ flex: "1 1 200px" }}>
        Zespół
        <select value={team} onChange={(e) => setTeam(e.target.value)}>
          <option value="">— bez zespołu —</option>
          {teams.data?.map((t) => (
            <option key={t.id} value={t.id}>
              {t.name}
            </option>
          ))}
        </select>
      </label>
      {create.isError && <p className="error">{create.error.message}</p>}
      <div className="row">
        <button className="btn pri" disabled={!keyOk || !name.trim() || create.isPending}>
          Utwórz projekt
        </button>
        <button type="button" className="btn" onClick={() => onDone()}>
          Anuluj
        </button>
      </div>
    </form>
  );
}

function NewProcess({ projectId, onDone }: { projectId: string; onDone: (id?: string) => void }) {
  const create = useAdminCreateProcess();
  const [name, setName] = useState("");
  const [steps, setSteps] = useState("");
  const names = steps
    .split("\n")
    .map((s) => s.trim())
    .filter(Boolean);
  return (
    <form
      className="inline-form admin-form"
      aria-label="Nowy proces"
      onSubmit={(e) => {
        e.preventDefault();
        create
          .mutateAsync({ projectId, name: name.trim(), steps: names.map((n, i) => ({ code: `S${i + 1}`, name: n })) })
          .then((p) => onDone(p.id), () => undefined);
      }}
    >
      <label className="field" style={{ flex: "1 1 100%" }}>
        Nazwa procesu
        <input type="text" value={name} onChange={(e) => setName(e.target.value)} required autoFocus placeholder="np. Wniosek o kartę" />
      </label>
      <label className="field" style={{ flex: "1 1 100%" }}>
        Kroki procesu (jeden w linii — kody S1, S2… nadawane automatycznie)
        <textarea rows={4} value={steps} onChange={(e) => setSteps(e.target.value)} placeholder={"Złożenie wniosku\nWeryfikacja\nDecyzja"} />
      </label>
      {create.isError && <p className="error">{create.error.message}</p>}
      <div className="row">
        <button className="btn pri" disabled={!name.trim() || create.isPending}>
          Utwórz proces{names.length ? ` (${names.length} kroków)` : ""}
        </button>
        <button type="button" className="btn" onClick={() => onDone()}>
          Anuluj
        </button>
      </div>
    </form>
  );
}

export function ProcessSteps({ proc }: { proc: Proc }) {
  const updateStep = useAdminUpdateStep();
  const addStep = useAdminAddStep();
  const deleteStep = useDeleteStep();
  const [newStep, setNewStep] = useState("");
  const steps = [...proc.steps].sort((a, b) => a.position - b.position);
  const nextCode = () => {
    const used = new Set(steps.map((s) => s.code));
    let i = steps.length + 1;
    while (used.has(`S${i}`)) i++;
    return `S${i}`;
  };
  const error = updateStep.error ?? addStep.error ?? deleteStep.error;
  return (
    <div className="admin-process">
      <ol className="admin-steps">
        {steps.map((s, i) => (
          <li key={s.id}>
            <StepName step={s} onSave={(n) => updateStep.mutateAsync({ stepId: s.id, name: n })} />
            <span className="spacer" />
            <button
              className="btn sm"
              aria-label={`Przesuń wyżej: ${s.code}`}
              disabled={i === 0 || updateStep.isPending}
              onClick={() => updateStep.mutate({ stepId: s.id, position: i - 1 })}
            >
              ↑
            </button>
            <button
              className="btn sm"
              aria-label={`Przesuń niżej: ${s.code}`}
              disabled={i === steps.length - 1 || updateStep.isPending}
              onClick={() => updateStep.mutate({ stepId: s.id, position: i + 1 })}
            >
              ↓
            </button>
            <button
              className="btn sm danger"
              aria-label={`Usuń krok: ${s.code}`}
              disabled={deleteStep.isPending}
              onClick={async () => {
                const ok = await confirmDialog({
                  title: `Usunąć krok ${s.code} „${s.name}”?`,
                  message: "Krok zniknie z procesu. Kroku, do którego są przypięte storki, nie można usunąć — najpierw je przenieś.",
                  confirmLabel: "Usuń krok",
                  danger: true,
                });
                if (ok) deleteStep.mutate(s.id);
              }}
            >
              Usuń
            </button>
          </li>
        ))}
      </ol>
      <form
        className="row"
        aria-label={`Nowy krok procesu ${proc.name}`}
        onSubmit={(e) => {
          e.preventDefault();
          addStep.mutateAsync({ processId: proc.id, code: nextCode(), name: newStep.trim() }).then(() => setNewStep(""), () => undefined);
        }}
      >
        <input type="text" aria-label="Nazwa nowego kroku" placeholder="Nowy krok, np. Wydanie karty" value={newStep} onChange={(e) => setNewStep(e.target.value)} />
        <button className="btn sm" disabled={!newStep.trim() || addStep.isPending}>
          + Dodaj krok
        </button>
      </form>
      {error && <p className="error">{error.message}</p>}
    </div>
  );
}

function StepName({ step, onSave }: { step: Schemas["StepOut"]; onSave: (name: string) => Promise<unknown> }) {
  const [editing, setEditing] = useState(false);
  const [name, setName] = useState(step.name);
  if (!editing)
    return (
      <span>
        <span className="chip brand">{step.code}</span> {step.name}{" "}
        <button className="btn link small" aria-label={`Zmień nazwę kroku ${step.code}`} onClick={() => setEditing(true)}>
          ✎
        </button>
      </span>
    );
  return (
    <form
      className="row"
      onSubmit={(e) => {
        e.preventDefault();
        onSave(name.trim()).then(() => setEditing(false), () => undefined);
      }}
    >
      <span className="chip brand">{step.code}</span>
      <input type="text" aria-label={`Nazwa kroku ${step.code}`} value={name} onChange={(e) => setName(e.target.value)} autoFocus />
      <button className="btn sm pri" disabled={!name.trim()}>
        Zapisz
      </button>
      <button type="button" className="btn sm" onClick={() => setEditing(false)}>
        Anuluj
      </button>
    </form>
  );
}
