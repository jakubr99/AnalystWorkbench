import { useMemo, useState } from "react";
import { useParams } from "react-router-dom";
import type { Artifact, Member, Schemas } from "../api/client";
import { useArtifacts, useMembers, useProcesses } from "../api/hooks";
import { Avatar, TypePill } from "../components/Avatar";
import { StatusChip } from "../components/Status";
import { CreateArtifactDialog } from "../components/CreateArtifactDialog";
import { ReuseCandidates } from "../components/ReuseCandidates";
import { useOpenArtifact } from "../lib/navigation";
import { useMyRole } from "../lib/context";
import { ViewSwitch } from "../components/ViewSwitch";
import { canEdit, LIBRARY_TYPES, pluralPl, TYPE_LABEL, TYPE_LABEL_PLURAL } from "../lib/labels";

const NO_CATEGORY = "Bez kategorii";

/** Przełącznik „Lista | Mapa powiązań” — mapa projektu jest widokiem Biblioteki (iteracja 13, ADR-29). */
export function LibraryViews({ current }: { current: "lista" | "mapa" }) {
  const { workspaceId, projectId } = useParams();
  const base = `/w/${workspaceId}/p/${projectId}`;
  return (
    <ViewSwitch
      label="Widoki biblioteki"
      current={current}
      views={[
        { id: "lista", to: `${base}/biblioteka`, label: "Lista" },
        { id: "mapa", to: `${base}/mapa`, label: "Mapa powiązań" },
      ]}
    />
  );
}

/** Biblioteka projektu: wspólne elementy (reguły, pojęcia, pytania, NFR, komponenty…) z kategoriami i filtrami. */
export function Library() {
  const { workspaceId, projectId } = useParams();
  const artifacts = useArtifacts(projectId, { type: LIBRARY_TYPES });
  const members = useMembers(workspaceId);
  const processes = useProcesses(projectId);
  const role = useMyRole(workspaceId);
  const open = useOpenArtifact();
  const [type, setType] = useState<Schemas["ArtifactType"] | "all">("all");
  const [category, setCategory] = useState("");
  const [query, setQuery] = useState("");
  const [creating, setCreating] = useState<false | { title?: string; body?: string; storyIds?: string[]; type?: Schemas["ArtifactType"] }>(false);

  const all = useMemo(() => artifacts.data ?? [], [artifacts.data]);
  const categories = [...new Set(all.map((a) => a.category ?? NO_CATEGORY))].sort((a, b) =>
    a === NO_CATEGORY ? 1 : b === NO_CATEGORY ? -1 : a.localeCompare(b, "pl"),
  );
  const q = query.trim().toLowerCase();
  const visible = all.filter(
    (a) =>
      (type === "all" || a.type === type) &&
      (!category || (a.category ?? NO_CATEGORY) === category) &&
      (!q || a.key.toLowerCase().includes(q) || a.title.toLowerCase().includes(q) || (a.body ?? "").toLowerCase().includes(q)),
  );
  const groups = categories
    .map((c) => ({ c, items: visible.filter((a) => (a.category ?? NO_CATEGORY) === c) }))
    .filter((g) => g.items.length);

  return (
    <>
      <LibraryViews current="lista" />
      <div className="page-head">
        <div>
          <h1>Biblioteka projektu</h1>
          <p className="lead">
            Wiedza projektu, z której korzysta wiele storek: reguły, pojęcia, wymagania niefunkcjonalne, komponenty, decyzje.
            Pytania do biznesu prowadzi się w storkach. Zmiana elementu biblioteki automatycznie oznacza do aktualizacji storki, które z niego korzystają.
          </p>
        </div>
        {canEdit(role) && (
          <button className="btn pri" onClick={() => setCreating({})}>
            + Dodaj element biblioteki
          </button>
        )}
      </div>

      <details className="explain">
        <summary>Kiedy tworzyć element biblioteki, a kiedy wpisać warunek w kryteria akceptacji storki?</summary>
        <ul>
          <li>
            <b>Zwykły warunek jednej storki</b> zostaw w jej kryteriach akceptacji — to większość przypadków.
          </li>
          <li>
            <b>Regułę</b> wydziel, gdy ta sama rzecz występuje w kilku storkach (zwłaszcza u różnych analityków) albo jest
            parametrem biznesowym, który się zmienia: limity, progi, terminy, stawki. Wtedy zmieniasz ją w jednym miejscu.
          </li>
          <li>
            <b>Pojęcie</b> dodaj, gdy różne osoby mogą rozumieć słowo inaczej (np. „Wnioskodawca” vs „Kredytobiorca”).
          </li>
          <li>
            Najszybciej: w storce przy punkcie kryteriów akceptacji kliknij <b>„→ reguła”</b> — aplikacja utworzy regułę i ją
            powiąże.
          </li>
        </ul>
      </details>

      <p className="muted small" style={{ margin: "0 0 8px" }}>
        {role === "owner"
          ? "Sugestie kandydatów do biblioteki: jako lider zespołu widzisz sugestie dotyczące wszystkich storek projektu."
          : "Sugestie kandydatów do biblioteki: widzisz sugestie dotyczące swoich storek (tych, których jesteś właścicielem). Lider zespołu widzi wszystkie."}
      </p>
      <ReuseCandidates
        projectId={projectId}
        canCreate={canEdit(role)}
        onOpen={open}
        onCreateRule={(title, storyIds, body, type) => setCreating({ title, storyIds, body, type: type ?? "rule" })}
      />

      <div className="filters" role="group" aria-label="Typ">
        <button className={`f${type === "all" ? " on" : ""}`} onClick={() => setType("all")}>
          Wszystkie<span className="n">{all.length}</span>
        </button>
        {LIBRARY_TYPES.map((t) => {
          const n = all.filter((a) => a.type === t).length;
          if (!n) return null;
          return (
            <button key={t} className={`f${type === t ? " on" : ""}`} onClick={() => setType(t)}>
              {TYPE_LABEL_PLURAL[t]}
              <span className="n">{n}</span>
            </button>
          );
        })}
      </div>
      <div className="filters">
        <label className="field">
          Kategoria
          <select value={category} onChange={(e) => setCategory(e.target.value)}>
            <option value="">Wszystkie kategorie</option>
            {categories.map((c) => (
              <option key={c} value={c}>
                {c}
              </option>
            ))}
          </select>
        </label>
        <label className="field" style={{ flex: "1 1 260px" }}>
          Szukaj
          <input type="search" value={query} onChange={(e) => setQuery(e.target.value)} placeholder="klucz, nazwa lub opis" />
        </label>
      </div>

      {artifacts.isPending && <p className="muted">Ładowanie…</p>}
      {artifacts.isError && <p className="error">{artifacts.error.message}</p>}
      {artifacts.data && groups.length === 0 && (
        <div className="empty">{all.length ? "Nic nie pasuje do filtrów." : "Biblioteka jest pusta — dodaj pierwszy element."}</div>
      )}
      {groups.map((g) => (
        <section className="group" key={g.c} data-category={g.c}>
          <div className="group-head" style={{ cursor: "default" }}>
            <span className="name">{g.c}</span>
            <span className="spacer" />
            <span className="chip">{g.items.length}</span>
          </div>
          <div className="lib-row head" aria-hidden="true">
            <span>Klucz</span>
            <span>Nazwa</span>
            <span>Typ</span>
            <span>Zakres</span>
            <span>Używane przez</span>
            <span />
          </div>
          {g.items.map((a) => (
            <LibraryRow key={a.id} a={a} members={members.data} onOpen={() => open(a.id)} />
          ))}
        </section>
      ))}

      {creating && (
        <CreateArtifactDialog
          workspaceId={workspaceId!}
          projectId={projectId!}
          processes={processes.data}
          kind="library"
          defaultType={creating.type ?? (type === "all" ? "rule" : type)}
          defaultTitle={creating.title}
          defaultBody={creating.body}
          defaultLinkStoryIds={creating.storyIds}
          onClose={() => setCreating(false)}
          onCreated={(a) => {
            setCreating(false);
            open(a.id);
          }}
        />
      )}
    </>
  );
}

function LibraryRow({ a, members, onOpen }: { a: Artifact; members?: Member[]; onOpen: () => void }) {
  return (
    <button className={`lib-row t-${a.type}`} data-key={a.key} onClick={onOpen}>
      <span className="key">{a.key}</span>
      <span className="title">
        {a.title} {a.review_required && <span className="chip warn">do aktualizacji</span>}
        {a.status !== "active" && <StatusChip status={a.status} />}
      </span>
      <span>
        <TypePill type={a.type} label={TYPE_LABEL[a.type]} />
      </span>
      <span className="small muted">{a.project_id ? "projekt" : "cała przestrzeń"}</span>
      <span className="small num">
        {a.used_by_count} {pluralPl(a.used_by_count, "element", "elementy", "elementów")}
      </span>
      <Avatar members={members} userId={a.owner_id} />
    </button>
  );
}
