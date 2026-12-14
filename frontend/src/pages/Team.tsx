import { useState } from "react";
import { useParams } from "react-router-dom";
import type { Schemas } from "../api/client";
import { useMe, useMembers, useProcesses, useProjects, useRemoveMember, useSetMember } from "../api/hooks";
import { Avatar } from "../components/Avatar";
import { useMyRole } from "../lib/context";
import { confirmDialog } from "../components/ConfirmDialog";
import { ROLE_LABEL } from "../lib/labels";
import { ProcessLead, ProcessSteps } from "./Admin";

const ROLES: Schemas["Role"][] = ["owner", "analyst", "contributor", "viewer"];
const ROLE_HELP: Record<Schemas["Role"], string> = {
  owner: "konfiguruje zespół, pracuje jak analityk",
  analyst: "tworzy i zmienia storki oraz bibliotekę",
  contributor: "np. PO, architekt — weryfikuje, zatwierdza, odpowiada na pytania",
  viewer: "tylko odczyt",
};

/** Zespół przestrzeni: lider (właściciel) dodaje osoby, zmienia role i usuwa z zespołu; pozostali widzą skład. */
export function Team() {
  const { workspaceId } = useParams();
  const me = useMe();
  const members = useMembers(workspaceId);
  const role = useMyRole(workspaceId);
  const canManage = role === "owner" || !!me.data?.user.is_admin;
  const setMember = useSetMember(workspaceId!);
  const remove = useRemoveMember(workspaceId!);
  const workspace = me.data?.workspaces.find((w) => w.id === workspaceId);
  const sorted = [...(members.data ?? [])].sort(
    (a, b) => ROLES.indexOf(a.role) - ROLES.indexOf(b.role) || a.user.display_name.localeCompare(b.user.display_name, "pl"),
  );
  const error = setMember.error ?? remove.error;

  return (
    <>
      <h1>Zespół{workspace ? ` — ${workspace.name}` : ""}</h1>
      <p className="lead">
        Osoby z dostępem do tej przestrzeni i ich role. {canManage ? "Jako lider zespołu dodajesz osoby, zmieniasz role i usuwasz z zespołu." : "Skład zespołu konfiguruje lider zespołu."}
      </p>
      <ul className="role-help small muted">
        {ROLES.map((r) => (
          <li key={r}>
            <b>{ROLE_LABEL[r]}</b> — {ROLE_HELP[r]}
          </li>
        ))}
      </ul>
      {canManage && <AddMember onAdd={(body) => setMember.mutateAsync(body)} pending={setMember.isPending} />}
      {error && <p className="error">{error.message}</p>}
      {members.isPending && <p className="muted">Ładowanie…</p>}
      <section className="group">
        <div className="team-row head" aria-hidden="true">
          <span>Osoba</span>
          <span>E-mail</span>
          <span>Rola</span>
          <span />
        </div>
        {sorted.map((m) => (
          <div className="team-row" key={m.user.id} data-email={m.user.email}>
            <span className="row" style={{ gap: 8 }}>
              <Avatar members={members.data} userId={m.user.id} />
              <b>{m.user.display_name}</b>
              {m.user.id === me.data?.user.id && <span className="chip">to Ty</span>}
            </span>
            <span className="small muted">{m.user.email}</span>
            {canManage ? (
              <select
                aria-label={`Rola: ${m.user.display_name}`}
                value={m.role}
                onChange={(e) => setMember.mutate({ email: m.user.email, role: e.target.value as Schemas["Role"] })}
              >
                {ROLES.map((r) => (
                  <option key={r} value={r}>
                    {ROLE_LABEL[r]}
                  </option>
                ))}
              </select>
            ) : (
              <span className="chip brand">{ROLE_LABEL[m.role]}</span>
            )}
            {canManage ? (
              <button
                className="btn sm danger"
                aria-label={`Usuń z zespołu: ${m.user.display_name}`}
                disabled={remove.isPending}
                onClick={async () =>
                  (await confirmDialog({
                    title: `Usunąć ${m.user.display_name} z zespołu?`,
                    message: "Jego storki i historia zostają.",
                    confirmLabel: "Usuń z zespołu",
                    danger: true,
                  })) && remove.mutate(m.user.id)
                }
              >
                Usuń
              </button>
            ) : (
              <span />
            )}
          </div>
        ))}
      </section>
      <ProcessLeads workspaceId={workspaceId!} canManage={canManage} myId={me.data?.user.id} isAdmin={!!me.data?.user.is_admin} />
    </>
  );
}

/** Procesy przestrzeni i ich liderzy (ADR-17): lider zespołu wskazuje liderów, lider procesu zmienia jego kroki. */
function ProcessLeads(props: { workspaceId: string; canManage: boolean; myId?: string; isAdmin: boolean }) {
  const projects = useProjects(props.workspaceId);
  if (!projects.data?.length) return null;
  return (
    <section className="group team-leads" aria-label="Procesy i ich liderzy">
      <h2 style={{ fontSize: 18, margin: "18px 0 6px" }}>Procesy i ich liderzy</h2>
      <p className="small muted" style={{ marginTop: 0 }}>
        Lider procesu jest liderem zespołu tej przestrzeni i zmienia kroki swojego procesu.
      </p>
      {projects.data.map((p) => (
        <ProjectProcesses key={p.id} projectId={p.id} label={`${p.key} · ${p.name}`} {...props} />
      ))}
    </section>
  );
}

function ProjectProcesses(props: { projectId: string; label: string; workspaceId: string; canManage: boolean; myId?: string; isAdmin: boolean }) {
  const processes = useProcesses(props.projectId);
  const [open, setOpen] = useState<string | null>(null);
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
            {props.canManage ? (
              <ProcessLead proc={proc} workspaceId={props.workspaceId} />
            ) : (
              <span className="small muted">Lider procesu: {proc.lead?.display_name ?? "nie wskazano"}</span>
            )}
            {mine && open === proc.id && <ProcessSteps proc={proc} />}
          </div>
        );
      })}
    </div>
  );
}

function AddMember({ onAdd, pending }: { onAdd: (b: Schemas["MemberAdd"]) => Promise<unknown>; pending: boolean }) {
  const [email, setEmail] = useState("");
  const [name, setName] = useState("");
  const [role, setRole] = useState<Schemas["Role"]>("analyst");
  return (
    <form
      className="inline-form team-add"
      aria-label="Dodaj osobę do zespołu"
      onSubmit={(e) => {
        e.preventDefault();
        onAdd({ email: email.trim(), display_name: name.trim() || null, role }).then(() => {
          setEmail("");
          setName("");
        }, () => undefined);
      }}
    >
      <label className="field">
        E-mail
        <input type="email" value={email} onChange={(e) => setEmail(e.target.value)} required placeholder="np. jan.kowalski@bank.pl" />
      </label>
      <label className="field">
        Imię i nazwisko
        <input type="text" value={name} onChange={(e) => setName(e.target.value)} placeholder="opcjonalnie" />
      </label>
      <label className="field">
        Rola
        <select value={role} onChange={(e) => setRole(e.target.value as Schemas["Role"])}>
          {ROLES.map((r) => (
            <option key={r} value={r}>
              {ROLE_LABEL[r]}
            </option>
          ))}
        </select>
      </label>
      <button className="btn pri" disabled={!email.trim() || pending}>
        Dodaj do zespołu
      </button>
    </form>
  );
}
