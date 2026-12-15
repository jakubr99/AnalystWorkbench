import { useState } from "react";
import type { Schemas } from "../api/client";
import { useRemoveMember, useSetMember, useUsers } from "../api/hooks";
import { ROLE_LABEL } from "../lib/labels";
import { Avatar } from "./Avatar";
import { confirmDialog } from "./ConfirmDialog";

export const ROLES: Schemas["Role"][] = ["owner", "analyst", "contributor", "viewer"];
const OTHER = "__other__";

type Team = Schemas["TeamOut"];

/**
 * Wybór osoby: z katalogu użytkowników albo „inna osoba” po adresie e-mail (tryb dev; docelowo katalog OIDC).
 * Zwraca `PersonRef` dla API.
 */
export function PersonPicker(props: {
  label: string;
  exclude?: string[];
  onChange: (p: Schemas["PersonRef"] | null) => void;
}) {
  const users = useUsers();
  const [choice, setChoice] = useState("");
  const [email, setEmail] = useState("");
  const [name, setName] = useState("");
  const options = (users.data ?? []).filter((u) => !props.exclude?.includes(u.id));
  const emit = (c: string, e: string, n: string) => {
    if (c === OTHER) props.onChange(e.trim() ? { email: e.trim(), display_name: n.trim() || null } : null);
    else props.onChange(c ? { user_id: c } : null);
  };
  return (
    <>
      <label className="field" style={{ flex: "1 1 240px" }}>
        {props.label}
        <select
          value={choice}
          onChange={(e) => {
            setChoice(e.target.value);
            emit(e.target.value, email, name);
          }}
        >
          <option value="">— wybierz osobę —</option>
          {options.map((u) => (
            <option key={u.id} value={u.id}>
              {u.display_name} ({u.email})
            </option>
          ))}
          <option value={OTHER}>Osoba spoza listy (podaj e-mail)…</option>
        </select>
      </label>
      {choice === OTHER && (
        <>
          <label className="field">
            E-mail
            <input
              type="email"
              value={email}
              required
              placeholder="np. jan.kowalski@bank.pl"
              onChange={(e) => {
                setEmail(e.target.value);
                emit(choice, e.target.value, name);
              }}
            />
          </label>
          <label className="field">
            Imię i nazwisko
            <input
              type="text"
              value={name}
              placeholder="opcjonalnie"
              onChange={(e) => {
                setName(e.target.value);
                emit(choice, email, e.target.value);
              }}
            />
          </label>
        </>
      )}
    </>
  );
}

/** Zespół (ADR-18): skład z rolami; lider zespołu i administrator dodają osoby, zmieniają role i usuwają. */
export function TeamCard({ team, canManage, meId, children }: { team: Team; canManage: boolean; meId?: string; children?: React.ReactNode }) {
  const setMember = useSetMember(team.id);
  const remove = useRemoveMember(team.id);
  const error = setMember.error ?? remove.error;
  return (
    <section className="group team-card" role="region" aria-label={`Zespół ${team.name}`}>
      <div className="row">
        <h2 style={{ fontSize: 18, margin: "4px 0" }}>{team.name}</h2>
        {team.role && <span className="chip brand">Twoja rola: {ROLE_LABEL[team.role]}</span>}
        <span className="spacer" />
        {children}
      </div>
      <p className="small muted" style={{ margin: "0 0 8px" }}>
        {team.projects.length
          ? `Projekty: ${team.projects.map((p) => `${p.key} · ${p.name} (${p.workspace_name})${p.archived ? " — wycofany" : ""}`).join("; ")}`
          : "Zespół nie pracuje jeszcze przy żadnym projekcie — przypisz go w szczegółach projektu."}
      </p>
      <div className="team-row head" aria-hidden="true">
        <span>Osoba</span>
        <span>E-mail</span>
        <span>Rola</span>
        <span />
      </div>
      {team.members.map((m) => (
        <div className="team-row" key={m.user.id} data-email={m.user.email}>
          <span className="row" style={{ gap: 8 }}>
            <Avatar members={team.members} userId={m.user.id} />
            <b>{m.user.display_name}</b>
            {m.user.id === meId && <span className="chip">to Ty</span>}
          </span>
          <span className="small muted">{m.user.email}</span>
          {canManage ? (
            <select
              aria-label={`Rola: ${m.user.display_name}`}
              value={m.role}
              onChange={(e) => setMember.mutate({ user_id: m.user.id, role: e.target.value as Schemas["Role"] })}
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
              onClick={async () => {
                const ok = await confirmDialog({
                  title: `Usunąć ${m.user.display_name} z zespołu „${team.name}”?`,
                  message: "Osoba straci dostęp do projektów tego zespołu (chyba że należy do innego). Jej storki i historia zostają.",
                  confirmLabel: "Usuń z zespołu",
                  danger: true,
                });
                if (ok) remove.mutate(m.user.id);
              }}
            >
              Usuń
            </button>
          ) : (
            <span />
          )}
        </div>
      ))}
      {canManage && (
        <AddMember exclude={team.members.map((m) => m.user.id)} pending={setMember.isPending} onAdd={(b) => setMember.mutateAsync(b)} />
      )}
      {error && <p className="error">{error.message}</p>}
    </section>
  );
}

function AddMember(props: { exclude: string[]; pending: boolean; onAdd: (b: Schemas["MemberAdd"]) => Promise<unknown> }) {
  const [person, setPerson] = useState<Schemas["PersonRef"] | null>(null);
  const [role, setRole] = useState<Schemas["Role"]>("analyst");
  const [key, setKey] = useState(0);
  return (
    <form
      key={key}
      className="inline-form team-add"
      aria-label="Dodaj osobę do zespołu"
      onSubmit={(e) => {
        e.preventDefault();
        if (person)
          props.onAdd({ ...person, role }).then(() => {
            setPerson(null);
            setKey(key + 1);
          }, () => undefined);
      }}
    >
      <PersonPicker label="Osoba" exclude={props.exclude} onChange={setPerson} />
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
      <button className="btn pri" disabled={!person || props.pending}>
        Dodaj do zespołu
      </button>
    </form>
  );
}
