import { useState } from "react";
import type { Schemas } from "../api/client";
import {
  useAdminAddStep,
  useAdminCreateProcess,
  useAdminCreateProject,
  useAdminCreateWorkspace,
  useAdminUpdateProcess,
  useAdminUpdateStep,
  useAdminWorkspaces,
  useMe,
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

/** Administracja systemu: przestrzenie, projekty, procesy i ich kroki (ADR-16). Zespoły konfigurują liderzy. */
export function Admin() {
  const me = useMe();
  const isAdmin = !!me.data?.user.is_admin;
  const structure = useAdminWorkspaces(isAdmin);
  if (me.isPending) return <p className="muted">Ładowanie…</p>;
  if (!isAdmin)
    return (
      <>
        <h1>Administracja</h1>
        <div className="empty">Ta sekcja jest dostępna tylko dla administratora systemu.</div>
      </>
    );
  return (
    <>
      <h1>Administracja</h1>
      <p className="lead">
        Struktura pracy: przestrzenie (np. departamenty), projekty i procesy z krokami. Zakładając przestrzeń, wskazujesz jej lidera
        zespołu — to on dodaje osoby i nadaje im role. Administrator nie ma dostępu do treści przestrzeni (storek, biblioteki), chyba
        że lider doda go do zespołu.
      </p>
      <NewWorkspace />
      {structure.isError && <p className="error">{structure.error.message}</p>}
      {structure.data?.map((w) => <WorkspaceCard key={w.id} w={w} />)}
    </>
  );
}

function NewWorkspace() {
  const create = useAdminCreateWorkspace();
  const [open, setOpen] = useState(false);
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [owner, setOwner] = useState("");
  if (!open)
    return (
      <button className="btn pri" style={{ marginBottom: 16 }} onClick={() => setOpen(true)}>
        + Nowa przestrzeń
      </button>
    );
  return (
    <form
      className="inline-form admin-form"
      aria-label="Nowa przestrzeń"
      onSubmit={(e) => {
        e.preventDefault();
        create
          .mutateAsync({ name: name.trim(), slug: slugify(name), owner_email: email.trim(), owner_name: owner.trim() || null })
          .then(() => {
            setOpen(false);
            setName("");
            setEmail("");
            setOwner("");
          }, () => undefined);
      }}
    >
      <label className="field">
        Nazwa przestrzeni
        <input type="text" value={name} onChange={(e) => setName(e.target.value)} required placeholder="np. Departament Kart" autoFocus />
      </label>
      <label className="field">
        E-mail lidera zespołu
        <input type="email" value={email} onChange={(e) => setEmail(e.target.value)} required placeholder="lider@bank.pl" />
      </label>
      <label className="field">
        Imię i nazwisko lidera
        <input type="text" value={owner} onChange={(e) => setOwner(e.target.value)} placeholder="opcjonalnie" />
      </label>
      {create.isError && <p className="error">{create.error.message}</p>}
      <div className="row">
        <button className="btn pri" disabled={slugify(name).length < 2 || !email.trim() || create.isPending}>
          Utwórz przestrzeń
        </button>
        <button type="button" className="btn" onClick={() => setOpen(false)}>
          Anuluj
        </button>
      </div>
    </form>
  );
}

function WorkspaceCard({ w }: { w: Ws }) {
  const [adding, setAdding] = useState(false);
  return (
    <section className="admin-ws" aria-label={`Przestrzeń ${w.name}`}>
      <div className="admin-ws-head">
        <div>
          <h2>{w.name}</h2>
          <span className="small muted">
            Lider zespołu: {w.owners.map((o) => o.display_name).join(", ") || "—"} · osób w zespole: {w.member_count}
          </span>
        </div>
        {!adding && (
          <button className="btn sm" onClick={() => setAdding(true)}>
            + Nowy projekt
          </button>
        )}
      </div>
      {adding && <NewProject workspaceId={w.id} onDone={() => setAdding(false)} />}
      {w.projects.length === 0 && !adding && <p className="muted small">Brak projektów.</p>}
      {w.projects.map((p) => (
        <ProjectCard key={p.id} p={p} />
      ))}
    </section>
  );
}

function NewProject({ workspaceId, onDone }: { workspaceId: string; onDone: () => void }) {
  const create = useAdminCreateProject();
  const [key, setKey] = useState("");
  const [name, setName] = useState("");
  return (
    <form
      className="inline-form admin-form"
      aria-label="Nowy projekt"
      onSubmit={(e) => {
        e.preventDefault();
        create.mutateAsync({ workspaceId, key: key.trim(), name: name.trim() }).then(onDone, () => undefined);
      }}
    >
      <label className="field" style={{ width: 130 }}>
        Klucz
        <input type="text" value={key} onChange={(e) => setKey(e.target.value.toUpperCase())} required placeholder="np. KART" autoFocus />
      </label>
      <label className="field" style={{ flex: "1 1 240px" }}>
        Nazwa projektu
        <input type="text" value={name} onChange={(e) => setName(e.target.value)} required />
      </label>
      {create.isError && <p className="error">{create.error.message}</p>}
      <div className="row">
        <button className="btn pri" disabled={!key.trim() || !name.trim() || create.isPending}>
          Utwórz projekt
        </button>
        <button type="button" className="btn" onClick={onDone}>
          Anuluj
        </button>
      </div>
    </form>
  );
}

function ProjectCard({ p }: { p: Proj }) {
  const [adding, setAdding] = useState(false);
  return (
    <div className="admin-project" aria-label={`Projekt ${p.key}`} role="group">
      <div className="row">
        <b>
          {p.key} · {p.name}
        </b>
        <span className="spacer" />
        {!adding && (
          <button className="btn sm" onClick={() => setAdding(true)}>
            + Nowy proces
          </button>
        )}
      </div>
      {adding && <NewProcess projectId={p.id} onDone={() => setAdding(false)} />}
      {p.processes.map((proc) => (
        <ProcessCard key={proc.id} proc={proc} />
      ))}
    </div>
  );
}

function NewProcess({ projectId, onDone }: { projectId: string; onDone: () => void }) {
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
          .then(onDone, () => undefined);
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
        <button type="button" className="btn" onClick={onDone}>
          Anuluj
        </button>
      </div>
    </form>
  );
}

function ProcessCard({ proc }: { proc: Proc }) {
  const rename = useAdminUpdateProcess();
  const updateStep = useAdminUpdateStep();
  const addStep = useAdminAddStep();
  const [editingName, setEditingName] = useState(false);
  const [name, setName] = useState(proc.name);
  const [newStep, setNewStep] = useState("");
  const steps = [...proc.steps].sort((a, b) => a.position - b.position);
  const nextCode = () => {
    const used = new Set(steps.map((s) => s.code));
    let i = steps.length + 1;
    while (used.has(`S${i}`)) i++;
    return `S${i}`;
  };
  const error = rename.error ?? updateStep.error ?? addStep.error;
  return (
    <div className="admin-process" role="group" aria-label={`Proces ${proc.name}`}>
      <div className="row">
        {editingName ? (
          <form
            className="row"
            onSubmit={(e) => {
              e.preventDefault();
              rename.mutateAsync({ processId: proc.id, name: name.trim() }).then(() => setEditingName(false), () => undefined);
            }}
          >
            <input type="text" aria-label="Nazwa procesu" value={name} onChange={(e) => setName(e.target.value)} autoFocus />
            <button className="btn sm pri" disabled={!name.trim()}>
              Zapisz
            </button>
            <button type="button" className="btn sm" onClick={() => setEditingName(false)}>
              Anuluj
            </button>
          </form>
        ) : (
          <>
            <span>
              Proces: <b>{proc.name}</b>
            </span>
            <button className="btn link small" onClick={() => setEditingName(true)}>
              zmień nazwę
            </button>
          </>
        )}
      </div>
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
