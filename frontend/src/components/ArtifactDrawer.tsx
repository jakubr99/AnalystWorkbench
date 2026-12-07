import { useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";
import type { Artifact, Relation, Schemas, Version } from "../api/client";
import {
  useArtifact,
  useImpact,
  useMembers,
  useRelations,
  useReviewArtifact,
  useUpdateArtifact,
  useVersions,
} from "../api/hooks";
import { acceptanceCriteria, canEdit, formatDate, ORIGIN_LABEL, RELATION_LABEL, STATUS_LABEL, TYPE_LABEL } from "../lib/labels";
import { useMyRole } from "../lib/context";

type Tab = "relations" | "versions" | "impact";

/** Panel szczegółów artefaktu — otwierany parametrem ?a=<id>, więc da się go podlinkować. */
export function ArtifactDrawer() {
  const [params, setParams] = useSearchParams();
  const id = params.get("a") ?? undefined;
  const close = () => {
    const next = new URLSearchParams(params);
    next.delete("a");
    setParams(next);
  };
  useEffect(() => {
    if (!id) return;
    const onKey = (e: KeyboardEvent) => e.key === "Escape" && close();
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  });
  if (!id) return null;
  return (
    <>
      <div className="drawer-bg" onClick={close} />
      <aside className="drawer" role="dialog" aria-label="Szczegóły artefaktu">
        <DrawerContent key={id} id={id} close={close} />
      </aside>
    </>
  );
}

function DrawerContent({ id, close }: { id: string; close: () => void }) {
  const artifact = useArtifact(id);
  const relations = useRelations(id);
  const members = useMembers(artifact.data?.workspace_id);
  const role = useMyRole(artifact.data?.workspace_id);
  const [tab, setTab] = useState<Tab>("relations");
  const [editing, setEditing] = useState(false);
  const [toast, setToast] = useState<string | null>(null);

  useEffect(() => {
    if (!toast) return;
    const t = setTimeout(() => setToast(null), 6000);
    return () => clearTimeout(t);
  }, [toast]);

  if (artifact.isPending) return <p className="muted">Ładowanie…</p>;
  if (artifact.isError) return <p className="error">{artifact.error.message}</p>;
  const a = artifact.data;
  const owner = members.data?.find((m) => m.user.id === a.owner_id)?.user.display_name;
  const ac = acceptanceCriteria(a.attributes as Record<string, unknown>);
  const sprint = (a.attributes as Record<string, unknown>).sprint;
  const editable = canEdit(role);

  return (
    <>
      <div className="drawer-head">
        <div>
          <span className="muted small">{TYPE_LABEL[a.type]}</span>
          <h2>
            {a.key} · {a.title}
          </h2>
        </div>
        <button className="btn sm" onClick={close} aria-label="Zamknij">
          Zamknij
        </button>
      </div>
      <div className="meta-row">
        <span className="chip">wersja {a.current_version}</span>
        <span className="chip">{STATUS_LABEL[a.status]}</span>
        {typeof sprint === "number" && <span className="chip">sprint {sprint}</span>}
        {owner && <span>właściciel: {owner}</span>}
        {a.source_system && <span>źródło: {a.source_system}</span>}
      </div>

      {a.review_required && relations.data && (
        <ReviewBanner a={a} relations={relations.data} editable={editable} onDone={() => setToast(`${a.key}: potwierdzono aktualność.`)} />
      )}

      {editing ? (
        <EditForm
          a={a}
          onCancel={() => setEditing(false)}
          onSaved={(res) => {
            setEditing(false);
            const flagged = res.flagged_for_review ?? [];
            setToast(
              res.current_version > a.current_version
                ? `Zapisano wersję ${res.current_version}.` +
                    (flagged.length ? ` Do przeglądu: ${flagged.map((f) => f.key).join(", ")}.` : "")
                : "Zapisano zmiany.",
            );
          }}
        />
      ) : (
        <>
          {a.body && <p className="body-text">{a.body}</p>}
          {ac.length > 0 && (
            <>
              <h3>Kryteria akceptacji</h3>
              <ol>
                {ac.map((c, i) => (
                  <li key={i}>{c}</li>
                ))}
              </ol>
            </>
          )}
          {!a.body && ac.length === 0 && <p className="muted">Brak treści.</p>}
          {editable && (
            <button className="btn" onClick={() => setEditing(true)}>
              Edytuj
            </button>
          )}
        </>
      )}

      <div className="subtabs" role="tablist">
        {(
          [
            ["relations", "Powiązania"],
            ["versions", "Wersje"],
            ["impact", "Wpływ zmiany"],
          ] as [Tab, string][]
        ).map(([k, label]) => (
          <button key={k} role="tab" aria-selected={tab === k} className={tab === k ? "on" : ""} onClick={() => setTab(k)}>
            {label}
          </button>
        ))}
      </div>
      {tab === "relations" && <Relations id={a.id} relations={relations.data} />}
      {tab === "versions" && <Versions id={a.id} />}
      {tab === "impact" && <Impact id={a.id} />}
      {toast && (
        <div className="toast" role="status">
          {toast}
        </div>
      )}
    </>
  );
}

function ReviewBanner({ a, relations, editable, onDone }: { a: Artifact; relations: Relation[]; editable: boolean; onDone: () => void }) {
  const review = useReviewArtifact(a.id);
  const [note, setNote] = useState("");
  const suspect = relations.filter((r) => r.source_id === a.id && r.status === "suspect");
  return (
    <div className="notice">
      <b>Do przeglądu.</b>{" "}
      {suspect.length > 0 ? (
        <>
          Zmieniło się:{" "}
          {suspect.map((r, i) => (
            <span key={r.id}>
              {i > 0 && ", "}
              <OpenLink id={r.target.id}>{r.target.key}</OpenLink> (wersja {r.target_version_at_link} → {r.target.current_version})
            </span>
          ))}
          . Sprawdź, czy ten artefakt nadal jest aktualny.
        </>
      ) : (
        <>Zmieniło się coś, od czego ten artefakt zależy pośrednio — sprawdź zakładkę „Powiązania”.</>
      )}
      {editable && (
        <form
          className="row"
          style={{ marginTop: 8 }}
          onSubmit={(e) => {
            e.preventDefault();
            // mutateAsync: baner znika po odświeżeniu danych, a komunikat ma się pokazać mimo to.
            review.mutateAsync(note.trim() || null).then(onDone, () => undefined);
          }}
        >
          <input type="text" aria-label="Notatka z przeglądu" placeholder="Notatka (opcjonalnie)" value={note} onChange={(e) => setNote(e.target.value)} style={{ flex: 1 }} />
          <button className="btn sm pri" disabled={review.isPending}>
            Potwierdzam aktualność
          </button>
        </form>
      )}
      {review.isError && <p className="error">{review.error.message}</p>}
    </div>
  );
}

function OpenLink({ id, children }: { id: string; children: React.ReactNode }) {
  const [params, setParams] = useSearchParams();
  return (
    <button
      className="btn link"
      onClick={() => {
        const next = new URLSearchParams(params);
        next.set("a", id);
        setParams(next);
      }}
    >
      {children}
    </button>
  );
}

function Relations({ id, relations }: { id: string; relations?: Relation[] }) {
  if (!relations) return <p className="muted">Ładowanie…</p>;
  if (relations.length === 0) return <p className="muted">Brak powiązań.</p>;
  const outgoing = relations.filter((r) => r.source_id === id);
  const incoming = relations.filter((r) => r.target_id === id);
  const row = (r: Relation, other: Schemas["ArtifactSummary"], label: string) => (
    <div className="rel" key={r.id}>
      <span className="lbl">{label}</span>
      <OpenLink id={other.id}>{other.key}</OpenLink>
      <span>{other.title}</span>
      {r.status === "suspect" && <span className="chip a">zmieniony od powiązania</span>}
      {other.review_required && <span className="chip a">do przeglądu</span>}
    </div>
  );
  return (
    <>
      {outgoing.length > 0 && (
        <>
          <h3>Ten artefakt…</h3>
          {outgoing.map((r) => row(r, r.target, RELATION_LABEL[r.type].out))}
        </>
      )}
      {incoming.length > 0 && (
        <>
          <h3>Zależą od niego</h3>
          {incoming.map((r) => row(r, r.source, RELATION_LABEL[r.type].in))}
        </>
      )}
    </>
  );
}

function changedFields(v: Version, prev?: Version): string[] {
  if (!prev) return ["utworzenie"];
  const out: string[] = [];
  if (v.title !== prev.title) out.push("tytuł");
  if ((v.body ?? "") !== (prev.body ?? "")) out.push("treść");
  if (JSON.stringify(v.attributes) !== JSON.stringify(prev.attributes)) out.push("atrybuty");
  return out;
}

function Versions({ id }: { id: string }) {
  const versions = useVersions(id);
  const [open, setOpen] = useState<number | null>(null);
  if (versions.isPending) return <p className="muted">Ładowanie…</p>;
  if (versions.isError) return <p className="error">{versions.error.message}</p>;
  const list = versions.data;
  return (
    <>
      {[...list].reverse().map((v) => {
        const prev = list.find((x) => x.version === v.version - 1);
        const ac = acceptanceCriteria(v.attributes as Record<string, unknown>);
        return (
          <div className="version" key={v.version}>
            <div className="row">
              <b>Wersja {v.version}</b>
              <span className="muted small">
                {formatDate(v.created_at)} · {ORIGIN_LABEL[v.origin]}
              </span>
              <span className="chip">{changedFields(v, prev).join(", ")}</span>
              <button className="btn link small" onClick={() => setOpen(open === v.version ? null : v.version)}>
                {open === v.version ? "zwiń" : "pokaż treść"}
              </button>
            </div>
            {v.change_note && <p style={{ margin: "6px 0 0" }}>„{v.change_note}”</p>}
            {open === v.version && (
              <div className="small" style={{ marginTop: 8 }}>
                <b>{v.title}</b>
                {v.body && <p className="body-text">{v.body}</p>}
                {ac.length > 0 && (
                  <ol>
                    {ac.map((c, i) => (
                      <li key={i}>{c}</li>
                    ))}
                  </ol>
                )}
                {Object.keys(v.attributes).length > 0 && (
                  <pre className="scroll muted" style={{ fontSize: 12 }}>
                    {JSON.stringify(v.attributes, null, 2)}
                  </pre>
                )}
              </div>
            )}
          </div>
        );
      })}
    </>
  );
}

function Impact({ id }: { id: string }) {
  const impact = useImpact(id, 3);
  if (impact.isPending) return <p className="muted">Ładowanie…</p>;
  if (impact.isError) return <p className="error">{impact.error.message}</p>;
  const items = impact.data.impacted;
  return (
    <>
      <p className="muted small">
        Co zależy od tego artefaktu — bezpośrednio (poziom 1) i pośrednio (do poziomu {impact.data.max_depth}). Zmiana treści oznacza
        artefakty z poziomu 1 jako „do przeglądu”.
      </p>
      {items.length === 0 ? (
        <p className="muted">Nic nie zależy od tego artefaktu.</p>
      ) : (
        items.map((i) => (
          <div className="rel" key={i.artifact.id}>
            <span className="lbl">poziom {i.depth}</span>
            <OpenLink id={i.artifact.id}>{i.artifact.key}</OpenLink>
            <span>{i.artifact.title}</span>
            {i.artifact.review_required && <span className="chip a">do przeglądu</span>}
          </div>
        ))
      )}
    </>
  );
}

function EditForm({ a, onCancel, onSaved }: { a: Artifact; onCancel: () => void; onSaved: (res: Artifact) => void }) {
  const attrs = a.attributes as Record<string, unknown>;
  const [title, setTitle] = useState(a.title);
  const [body, setBody] = useState(a.body ?? "");
  const [ac, setAc] = useState(acceptanceCriteria(attrs).join("\n"));
  const [sprint, setSprint] = useState(typeof attrs.sprint === "number" ? String(attrs.sprint) : "");
  const [status, setStatus] = useState(a.status);
  const [note, setNote] = useState("");
  const update = useUpdateArtifact(a.id);

  return (
    <form
      className="form"
      onSubmit={(e) => {
        e.preventDefault();
        const attributes: Record<string, unknown> = { ...attrs };
        const lines = ac.split("\n").map((l) => l.trim()).filter(Boolean);
        if (lines.length) attributes.acceptance_criteria = lines;
        else delete attributes.acceptance_criteria;
        if (sprint.trim()) attributes.sprint = Number(sprint);
        else delete attributes.sprint;
        update.mutate(
          { title: title.trim(), body: body.trim() || null, attributes, status, change_note: note.trim() || null },
          { onSuccess: onSaved },
        );
      }}
    >
      <label>
        Tytuł
        <input type="text" value={title} onChange={(e) => setTitle(e.target.value)} required />
      </label>
      <label>
        Treść
        <textarea rows={4} value={body} onChange={(e) => setBody(e.target.value)} />
      </label>
      <label>
        Kryteria akceptacji (jedno w linii)
        <textarea rows={6} value={ac} onChange={(e) => setAc(e.target.value)} />
      </label>
      <div className="row">
        <label>
          Sprint
          <input type="number" min={0} value={sprint} onChange={(e) => setSprint(e.target.value)} style={{ width: 90 }} />
        </label>
        <label>
          Status
          <select value={status} onChange={(e) => setStatus(e.target.value as typeof status)}>
            {(Object.keys(STATUS_LABEL) as (keyof typeof STATUS_LABEL)[]).map((s) => (
              <option key={s} value={s}>
                {STATUS_LABEL[s]}
              </option>
            ))}
          </select>
        </label>
      </div>
      <label>
        Opis zmiany (trafi do historii wersji)
        <input type="text" value={note} onChange={(e) => setNote(e.target.value)} placeholder="np. decyzja z warsztatu 02.12" />
      </label>
      <p className="muted small" style={{ margin: 0 }}>
        Zmiana tytułu, treści lub atrybutów tworzy nową wersję i oznacza zależne artefakty jako „do przeglądu”.
      </p>
      {update.isError && <p className="error">{update.error.message}</p>}
      <div className="row">
        <button className="btn pri" disabled={update.isPending}>
          Zapisz
        </button>
        <button type="button" className="btn" onClick={onCancel}>
          Anuluj
        </button>
      </div>
    </form>
  );
}
