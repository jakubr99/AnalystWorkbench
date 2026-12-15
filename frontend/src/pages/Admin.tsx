import { useState } from "react";
import type { Schemas } from "../api/client";
import {
  useAdminAddStep,
  useAdminCreateProcess,
  useAdminCreateProject,
  useAdminCreateWorkspace,
  useAdminUpdateProcess,
  useAdminUpdateWorkspace,
  useAdminUpdateStep,
  useAdminWorkspaces,
  useMe,
  useMembers,
  useSetProcessLead,
} from "../api/hooks";

type Ws = Schemas["AdminWorkspaceOut"];
type Proj = Schemas["AdminProjectOut"];
type Proc = Schemas["ProcessOut"];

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
 * Administracja systemu (ADR-16, ADR-17): hierarchia Przestrzeń → Projekt → Proces.
 * Po lewej drzewo struktury, po prawej szczegóły zaznaczonego elementu. Liderów wskazuje się przy procesach.
 */
export function Admin() {
  const me = useMe();
  const isAdmin = !!me.data?.user.is_admin;
  const [showArchived, setShowArchived] = useState(false);
  const structure = useAdminWorkspaces(isAdmin, showArchived);
  const [picked, setPicked] = useState<Selection>(null);
  const [creatingWs, setCreatingWs] = useState(false);
  if (me.isPending) return <p className="muted">Ładowanie…</p>;
  if (!isAdmin)
    return (
      <>
        <h1>Administracja</h1>
        <div className="empty">Ta sekcja jest dostępna tylko dla administratora systemu.</div>
      </>
    );
  const workspaces = structure.data ?? [];
  const found = locate(workspaces, picked) ?? locate(workspaces, workspaces[0] && { kind: "workspace", id: workspaces[0].id });
  const select = (s: Selection) => {
    setCreatingWs(false);
    setPicked(s);
  };
  return (
    <>
      <h1>Administracja</h1>
      <p className="lead">
        Struktura pracy: <b>przestrzeń</b> (np. departament) → <b>projekt</b> → <b>proces</b> z krokami. Każdy proces ma{" "}
        <b>lidera</b> — trafia on do zespołu przestrzeni jako lider zespołu, dodaje osoby i zmienia kroki swojego procesu.
        Administrator nie ma dostępu do treści (storek, biblioteki), chyba że lider doda go do zespołu.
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
                    hint={p.archived ? "zarchiwizowany" : count(p.processes.length, "proces", "procesy", "procesów")}
                    active={!creatingWs && found?.kind === "project" && found.project.id === p.id}
                    dim={p.archived}
                    onClick={() => select({ kind: "project", id: p.id })}
                  >
                    {p.processes.map((proc) => (
                      <TreeNode
                        key={proc.id}
                        level={3}
                        label={proc.name}
                        hint={proc.lead ? `lider: ${proc.lead.display_name}` : "bez lidera"}
                        warn={!proc.lead}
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
              {found.kind === "process" && <ProcessDetail key={found.process.id} proc={found.process} workspaceId={found.ws.id} />}
            </>
          )}
        </section>
      </div>
    </>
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
  const [leader, setLeader] = useState("");
  const [leaderName, setLeaderName] = useState("");
  return (
    <form
      className="admin-form"
      aria-label="Nowa przestrzeń"
      onSubmit={(e) => {
        e.preventDefault();
        const owner = leader.trim()
          ? { owner_email: leader.trim(), owner_name: leaderName.trim() || null }
          : {};
        create.mutateAsync({ name: name.trim(), slug: slugify(name), ...owner }).then((ws) => onDone(ws.id), () => undefined);
      }}
    >
      <DetailHead kind="workspace" title="Nowa przestrzeń" />
      <p className="small muted" style={{ flex: "1 1 100%", margin: 0 }}>
        Przestrzeń to np. departament. Zespół powstaje, gdy wskażesz liderów procesów w jej projektach.
      </p>
      <label className="field" style={{ flex: "1 1 320px" }}>
        Nazwa przestrzeni
        <input type="text" value={name} onChange={(e) => setName(e.target.value)} required placeholder="np. Departament Kart" autoFocus />
      </label>
      <label className="field" style={{ flex: "1 1 240px" }}>
        Lider zespołu — e-mail (opcjonalnie)
        <input type="email" value={leader} onChange={(e) => setLeader(e.target.value)} placeholder="lider@bank.pl" />
      </label>
      {leader.trim() && (
        <label className="field" style={{ flex: "1 1 200px" }}>
          Imię i nazwisko lidera
          <input type="text" value={leaderName} onChange={(e) => setLeaderName(e.target.value)} />
        </label>
      )}
      <p className="small muted" style={{ flex: "1 1 100%", margin: 0 }}>
        Lidera możesz wskazać od razu albo później przy procesach — wtedy zostaje liderem zespołu przestrzeni.
      </p>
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
            onClick={() =>
              window.confirm(`Wycofać przestrzeń „${w.name}”? Zniknie z list; historia zostaje, można ją przywrócić.`) &&
              update.mutate({ workspaceId: w.id, archived: true })
            }
          >
            Wycofaj przestrzeń
          </button>
        )}
      </DetailHead>
      <dl className="admin-facts">
        <dt>Zespół</dt>
        <dd>{count(w.member_count, "osoba", "osoby", "osób")}</dd>
        <dt>Liderzy zespołu</dt>
        <dd>{w.owners.map((o) => o.display_name).join(", ") || <span className="muted">brak — wskaż liderów przy procesach</span>}</dd>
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
              {count(p.processes.length, "proces", "procesy", "procesów")}
              {p.archived && " · zarchiwizowany"}
            </span>
          </li>
        ))}
      </ul>
    </div>
  );
}

function ProjectDetail({ p, onPick }: { p: Proj; onPick: (s: Selection) => void }) {
  const [adding, setAdding] = useState(false);
  return (
    <div role="region" aria-label={`Projekt ${p.key}`}>
      <DetailHead kind="project" title={`${p.key} · ${p.name}`} />
      <div className="admin-section-head">
        <h3>Procesy</h3>
        {!adding && (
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
            <span className={`small ${proc.lead ? "muted" : "warn-text"}`}>
              {proc.lead ? `lider: ${proc.lead.display_name}` : "bez lidera"} · {count(proc.steps.length, "krok", "kroki", "kroków")}
            </span>
          </li>
        ))}
      </ul>
    </div>
  );
}

function ProcessDetail({ proc, workspaceId }: { proc: Proc; workspaceId: string }) {
  const rename = useAdminUpdateProcess();
  return (
    <div role="region" aria-label={`Proces ${proc.name}`}>
      <DetailHead kind="process" title={proc.name}>
        <Rename value={proc.name} label="Nazwa procesu" onSave={(name) => rename.mutateAsync({ processId: proc.id, name })} />
      </DetailHead>
      {rename.isError && <p className="error">{rename.error.message}</p>}
      <ProcessLead proc={proc} workspaceId={workspaceId} />
      <h3>Kroki procesu</h3>
      <ProcessSteps proc={proc} />
    </div>
  );
}

const OTHER = "__other__";

export function ProcessLead({ proc, workspaceId }: { proc: Proc; workspaceId: string }) {
  const members = useMembers(workspaceId);
  const setLead = useSetProcessLead();
  const [editing, setEditing] = useState(false);
  const [choice, setChoice] = useState("");
  const [email, setEmail] = useState("");
  const [name, setName] = useState("");
  const team = [...(members.data ?? [])].sort((a, b) => a.user.display_name.localeCompare(b.user.display_name, "pl"));
  const save = (body: Schemas["ProcessLeadSet"]) =>
    setLead.mutateAsync({ processId: proc.id, ...body }).then(() => setEditing(false), () => undefined);
  return (
    <div className="admin-lead" role="group" aria-label="Lider procesu">
      <div className="row">
        <span className="eyebrow">Lider procesu</span>
        {proc.lead ? (
          <b>
            {proc.lead.display_name} <span className="small muted">({proc.lead.email})</span>
          </b>
        ) : (
          <span className="warn-text">nie wskazano</span>
        )}
        <span className="spacer" />
        {!editing && (
          <button
            className="btn sm"
            onClick={() => {
              setChoice(proc.lead?.email ?? "");
              setEditing(true);
            }}
          >
            {proc.lead ? "Zmień lidera" : "Wskaż lidera"}
          </button>
        )}
      </div>
      <p className="small muted" style={{ margin: "4px 0 0" }}>
        Lider procesu jest liderem zespołu przestrzeni: dodaje osoby, nadaje role i zmienia kroki tego procesu.
      </p>
      {editing && (
        <form
          className="admin-form"
          aria-label="Wskaż lidera procesu"
          style={{ marginTop: 10 }}
          onSubmit={(e) => {
            e.preventDefault();
            if (choice === OTHER) save({ email: email.trim(), display_name: name.trim() || null });
            else save({ email: choice || null });
          }}
        >
          <label className="field" style={{ flex: "1 1 260px" }}>
            Osoba
            <select value={choice} onChange={(e) => setChoice(e.target.value)}>
              <option value="">— bez lidera —</option>
              {team.map((m) => (
                <option key={m.user.id} value={m.user.email}>
                  {m.user.display_name} ({m.user.email})
                </option>
              ))}
              <option value={OTHER}>Inna osoba (spoza zespołu)…</option>
            </select>
          </label>
          {choice === OTHER && (
            <>
              <label className="field">
                E-mail lidera
                <input type="email" value={email} onChange={(e) => setEmail(e.target.value)} required placeholder="lider@bank.pl" />
              </label>
              <label className="field">
                Imię i nazwisko
                <input type="text" value={name} onChange={(e) => setName(e.target.value)} placeholder="opcjonalnie" />
              </label>
            </>
          )}
          {setLead.isError && <p className="error">{setLead.error.message}</p>}
          <div className="row">
            <button className="btn pri" disabled={setLead.isPending || (choice === OTHER && !email.trim())}>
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
  const [key, setKey] = useState("");
  const [name, setName] = useState("");
  // Klucz projektu: 2–20 znaków, wielkie litery i cyfry, zaczyna się od litery (jak walidacja na serwerze).
  const keyOk = /^[A-Z][A-Z0-9]{1,19}$/.test(key.trim());
  return (
    <form
      className="inline-form admin-form"
      aria-label="Nowy projekt"
      onSubmit={(e) => {
        e.preventDefault();
        create.mutateAsync({ workspaceId, key: key.trim(), name: name.trim() }).then((p) => onDone(p.id), () => undefined);
      }}
    >
      <label className="field" style={{ width: 210 }}>
        Klucz
        <input type="text" value={key} onChange={(e) => setKey(e.target.value.toUpperCase())} required placeholder="np. KART" maxLength={20} autoFocus />
        <span className={`small${key.trim() && !keyOk ? " error" : " muted"}`} style={{ fontWeight: 400 }}>
          2–20 znaków: wielkie litery i cyfry, pierwsza litera.
        </span>
      </label>
      <label className="field" style={{ flex: "1 1 240px" }}>
        Nazwa projektu
        <input type="text" value={name} onChange={(e) => setName(e.target.value)} required />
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
  const [newStep, setNewStep] = useState("");
  const steps = [...proc.steps].sort((a, b) => a.position - b.position);
  const nextCode = () => {
    const used = new Set(steps.map((s) => s.code));
    let i = steps.length + 1;
    while (used.has(`S${i}`)) i++;
    return `S${i}`;
  };
  const error = updateStep.error ?? addStep.error;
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
