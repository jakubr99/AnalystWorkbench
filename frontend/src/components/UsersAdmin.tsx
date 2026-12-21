import { useState } from "react";
import type { Schemas } from "../api/client";
import { useAdminCreateUser, useAdminUpdateUser, useAdminUsers, useAdminUserState } from "../api/hooks";
import { ROLE_LABEL } from "../lib/labels";
import { confirmDialog } from "./ConfirmDialog";

type AdminUser = Schemas["AdminUserOut"];

/**
 * Ustawienia → Użytkownicy (ADR-32): jedyne miejsce zakładania kont. Lider zespołu i administrator wybierają osoby do
 * zespołów z tej listy. Konto ze śladami pracy (historia, storki, decyzje) można tylko dezaktywować.
 */
export function UsersAdmin({ meId }: { meId?: string }) {
  const users = useAdminUsers();
  const state = useAdminUserState();
  const [adding, setAdding] = useState(false);
  const [editing, setEditing] = useState<string | null>(null);
  const [showInactive, setShowInactive] = useState(false);
  const rows = (users.data ?? []).filter((u) => showInactive || u.is_active);
  const inactive = (users.data ?? []).filter((u) => !u.is_active).length;
  return (
    <>
      <p className="lead">
        Lista osób, które można dodać do zespołów. Konto zakłada tylko administrator — nie powstaje samo przy logowaniu ani przy
        dodawaniu do zespołu. Osobę, która już pracowała w systemie, dezaktywuj: znika z list i zespołów, a jej storki i historia
        zostają.
      </p>
      <div className="row" style={{ marginBottom: 12 }}>
        {!adding && (
          <button className="btn pri sm" onClick={() => setAdding(true)}>
            + Dodaj użytkownika
          </button>
        )}
        <span className="spacer" />
        {inactive > 0 && (
          <label className="toggle-pill">
            <input type="checkbox" checked={showInactive} onChange={(e) => setShowInactive(e.target.checked)} />
            <span aria-hidden="true" className="tick">
              ✓
            </span>
            Pokaż nieaktywne ({inactive})
          </label>
        )}
      </div>
      {adding && <UserForm onDone={() => setAdding(false)} />}
      {users.isPending && <p className="muted">Ładowanie…</p>}
      {users.isError && <p className="error">{users.error.message}</p>}
      <section className="group" role="region" aria-label="Użytkownicy">
        <div className="team-row users-row head" aria-hidden="true">
          <span>Osoba</span>
          <span>E-mail</span>
          <span>Zespoły</span>
          <span />
        </div>
        {rows.map((u) =>
          editing === u.id ? (
            <UserForm key={u.id} user={u} onDone={() => setEditing(null)} />
          ) : (
            <div className={`team-row users-row${u.is_active ? "" : " inactive"}`} key={u.id} data-email={u.email}>
              <span className="row" style={{ gap: 6, flexWrap: "wrap" }}>
                <b>{u.display_name}</b>
                {u.is_admin && <span className="chip brand">administrator</span>}
                {!u.is_active && <span className="chip warn">nieaktywny</span>}
                {u.id === meId && <span className="chip">to Ty</span>}
              </span>
              <span className="small muted">{u.email}</span>
              <span className="small">
                {u.teams.length ? u.teams.map((t) => `${t.name} (${ROLE_LABEL[t.role]})`).join(", ") : <span className="muted">—</span>}
              </span>
              <span className="row" style={{ gap: 6, justifyContent: "flex-end" }}>
                <button className="btn sm" aria-label={`Zmień: ${u.display_name}`} onClick={() => setEditing(u.id)}>
                  Zmień
                </button>
                {u.id !== meId && (u.is_active ? <Deactivate user={u} state={state} /> : <Activate user={u} state={state} />)}
                {u.id !== meId && u.can_delete && <Remove user={u} state={state} />}
              </span>
            </div>
          ),
        )}
      </section>
      {state.error && <p className="error">{state.error.message}</p>}
    </>
  );
}

type StateMutation = ReturnType<typeof useAdminUserState>;

function Deactivate({ user, state }: { user: AdminUser; state: StateMutation }) {
  return (
    <button
      className="btn sm danger"
      aria-label={`Dezaktywuj: ${user.display_name}`}
      disabled={state.isPending}
      onClick={async () => {
        const teams = user.teams.map((t) => `„${t.name}”`).join(", ");
        const ok = await confirmDialog({
          title: `Dezaktywować konto ${user.display_name}?`,
          message:
            (teams ? `Osoba zostanie usunięta z zespołów: ${teams}. ` : "") +
            "Nie będzie mogła się zalogować ani zostać wybrana do zespołu. Jej storki, wersje i historia zostają.",
          confirmLabel: "Dezaktywuj",
          danger: true,
        });
        if (ok) state.mutate({ userId: user.id, action: "deactivate" });
      }}
    >
      Dezaktywuj
    </button>
  );
}

function Activate({ user, state }: { user: AdminUser; state: StateMutation }) {
  return (
    <button
      className="btn sm"
      aria-label={`Aktywuj: ${user.display_name}`}
      disabled={state.isPending}
      onClick={() => state.mutate({ userId: user.id, action: "activate" })}
    >
      Aktywuj
    </button>
  );
}

function Remove({ user, state }: { user: AdminUser; state: StateMutation }) {
  return (
    <button
      className="btn sm danger"
      aria-label={`Usuń konto: ${user.display_name}`}
      title="Konto bez śladów pracy (np. literówka w adresie) — można je usunąć"
      disabled={state.isPending}
      onClick={async () => {
        const ok = await confirmDialog({
          title: `Usunąć konto ${user.display_name}?`,
          message: "Konto nie ma żadnych śladów pracy w systemie. Wpis o usunięciu zostanie w historii.",
          confirmLabel: "Usuń konto",
          danger: true,
        });
        if (ok) state.mutate({ userId: user.id, action: "delete" });
      }}
    >
      Usuń
    </button>
  );
}

function UserForm({ user, onDone }: { user?: AdminUser; onDone: () => void }) {
  const create = useAdminCreateUser();
  const update = useAdminUpdateUser();
  const [name, setName] = useState(user?.display_name ?? "");
  const [email, setEmail] = useState(user?.email ?? "");
  const [admin, setAdmin] = useState(user?.is_admin ?? false);
  const pending = create.isPending || update.isPending;
  const error = create.error ?? update.error;
  return (
    <form
      className="inline-form admin-form"
      aria-label={user ? `Zmień użytkownika ${user.display_name}` : "Nowy użytkownik"}
      onSubmit={(e) => {
        e.preventDefault();
        const body = { display_name: name.trim(), email: email.trim(), is_admin: admin };
        const done = user ? update.mutateAsync({ userId: user.id, ...body }) : create.mutateAsync(body);
        done.then(onDone, () => undefined);
      }}
    >
      <label className="field" style={{ flex: "1 1 220px" }}>
        Imię i nazwisko
        <input type="text" value={name} onChange={(e) => setName(e.target.value)} required autoFocus placeholder="np. Gracjan Dubowski" />
      </label>
      <label className="field" style={{ flex: "1 1 220px" }}>
        E-mail
        <input type="email" value={email} onChange={(e) => setEmail(e.target.value)} required placeholder="np. gracjan.dubowski@bank.pl" />
      </label>
      <label className="small check" style={{ alignSelf: "end", paddingBottom: 8 }}>
        <input type="checkbox" checked={admin} onChange={(e) => setAdmin(e.target.checked)} /> administrator systemu
      </label>
      {error && <p className="error" style={{ flexBasis: "100%" }}>{error.message}</p>}
      <div className="row">
        <button className="btn pri" disabled={!name.trim() || !email.trim() || pending}>
          {user ? "Zapisz" : "Dodaj użytkownika"}
        </button>
        <button type="button" className="btn" onClick={onDone}>
          Anuluj
        </button>
      </div>
    </form>
  );
}
