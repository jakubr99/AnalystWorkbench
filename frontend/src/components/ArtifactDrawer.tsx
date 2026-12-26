import { useEffect, useState } from "react";
import { useLocation, useNavigate, useSearchParams } from "react-router-dom";
import type { Artifact, Member, Relation, Schemas, Version } from "../api/client";
import {
  useNextKey,
  useAddNote,
  useArtifact,
  useArtifactGraph,
  useArtifactHistory,
  useArtifacts,
  useCategories,
  useCreateRelation,
  useDeleteRelation,
  useChangeScope,
  useScopeOptions,
  useExtractRule,
  useChangeNotice,
  useImpact,
  useMembers,
  useNotes,
  useProcesses,
  useRelations,
  useReviewArtifact,
  useUpdateArtifact,
  useVersions,
} from "../api/hooks";
import { useCtx, useMyRole } from "../lib/context";
import {
  acceptanceCriteria,
  flaggedKeys,
  canEdit,
  dateRange,
  dueBadge,
  formatDate,
  ORIGIN_LABEL,
  pluralPl,
  RELATION_LABEL,
  RELATION_OPTIONS,
  SPRINT_STATE_LABEL,
  TYPE_LABEL,
} from "../lib/labels";
import { SprintFields } from "./SprintFields";
import { Avatar, TypePill } from "./Avatar";
import { HISTORY_FILTERS, PAGE } from "../lib/history";
import { HistoryList } from "./HistoryList";
import { ArtifactIntegrations } from "./Integrations";
import { LazyGraph } from "./LazyGraph";
import { Provenance } from "./Proposals";
import { QuestionsPanel } from "./Questions";
import { ChangePreview, DiffText } from "./ChangePreview";
import { RichContent, RichEditor } from "./RichText";
import { WorkflowBar } from "./Workflow";
import { useOpenArtifact } from "../lib/navigation";
import { confirmDiscard, hasUnsavedForm } from "../lib/unsaved";
import { confirmDialog } from "./ConfirmDialog";

type Tab = "relations" | "questions" | "history" | "impact";
type RelView = "list" | "map";
type HistView = "changes" | "versions" | "notes";

/** Panel szczegółów artefaktu — otwierany parametrem ?a=<id>, więc da się go podlinkować. */
export function ArtifactDrawer() {
  const [params, setParams] = useSearchParams();
  const id = params.get("a") ?? undefined;
  const close = async () => {
    if (!(await confirmDiscard(hasUnsavedForm()))) return;
    const next = new URLSearchParams(params);
    next.delete("a");
    next.delete("ac");
    setParams(next);
  };
  useEffect(() => {
    if (!id) return;
    const onKey = (e: KeyboardEvent) => e.key === "Escape" && !document.querySelector(".modal") && close();
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  });
  const [width, setWidth] = useDrawerWidth();
  if (!id) return null;
  const startResize = (e: React.PointerEvent<HTMLDivElement>) => {
    e.preventDefault();
    const move = (ev: PointerEvent) => setWidth(window.innerWidth - ev.clientX);
    const up = () => {
      window.removeEventListener("pointermove", move);
      window.removeEventListener("pointerup", up);
    };
    window.addEventListener("pointermove", move);
    window.addEventListener("pointerup", up);
  };
  return (
    <>
      <div className="drawer-bg" onClick={close} />
      <aside className="drawer" role="dialog" aria-label="Szczegóły artefaktu" style={{ width: `min(${width}px, 100%)` }}>
        <div
          className="drawer-resize"
          role="separator"
          aria-orientation="vertical"
          aria-label="Zmień szerokość panelu (przeciągnij lub użyj strzałek)"
          tabIndex={0}
          title="Przeciągnij, aby zmienić szerokość panelu"
          onPointerDown={startResize}
          onKeyDown={(e) => {
            if (e.key === "ArrowLeft") setWidth(width + 40);
            if (e.key === "ArrowRight") setWidth(width - 40);
          }}
        />
        <DrawerContent key={id} id={id} close={close} />
      </aside>
    </>
  );
}

const WIDTH_KEY = "awb.drawerWidth";
const MIN_WIDTH = 480;

/** Szerokość panelu storki: domyślnie około połowy ekranu, zmieniana przeciąganiem krawędzi i zapamiętywana. */
function useDrawerWidth() {
  const [w, setW] = useState(() => {
    const saved = Number(localStorage.getItem(WIDTH_KEY));
    return saved >= MIN_WIDTH ? saved : Math.max(620, Math.round(window.innerWidth * 0.5));
  });
  const set = (n: number) => {
    const v = Math.round(Math.min(Math.max(n, MIN_WIDTH), window.innerWidth * 0.9));
    setW(v);
    localStorage.setItem(WIDTH_KEY, String(v));
  };
  return [w, set] as const;
}

function useToast() {
  const [toast, setToast] = useState<string | null>(null);
  useEffect(() => {
    if (!toast) return;
    const t = setTimeout(() => setToast(null), 6000);
    return () => clearTimeout(t);
  }, [toast]);
  return [toast, setToast] as const;
}

function DrawerContent({ id, close }: { id: string; close: () => void }) {
  const { projectId: routeProjectId } = useCtx();
  const artifact = useArtifact(id);
  const relations = useRelations(id);
  const notes = useNotes(id);
  const members = useMembers(artifact.data?.workspace_id, artifact.data?.project_id);
  const projectId = artifact.data?.project_id ?? routeProjectId;
  const processes = useProcesses(projectId ?? undefined);
  // Rola w projekcie elementu; dla elementu wspólnego — w przestrzeni (ADR-32).
  const role = useMyRole(artifact.data?.workspace_id, artifact.data ? artifact.data.project_id : undefined);
  const [tab, setTab] = useState<Tab>("relations");
  // Cztery zakładki zamiast siedmiu (iteracja 13, D-08): mapa i historia mają przełączniki wewnątrz zakładki.
  const [relView, setRelView] = useState<RelView>("list");
  const [histView, setHistView] = useState<HistView>("changes");
  const [editing, setEditing] = useState(false);
  const [toast, setToast] = useToast();
  const navigate = useNavigate();
  const location = useLocation();
  // komunikat z kreatora storki („Zapisano wersję 3.”) — po powrocie na tablicę z otwartym panelem
  const savedToast = (location.state as { toast?: string } | null)?.toast;
  useEffect(() => {
    if (!savedToast) return;
    setToast(savedToast);
    // Komunikat pokazujemy raz — bez tego wracał po odświeżeniu strony (stan historii przeglądarki zostaje).
    navigate(location.pathname + location.search, { replace: true, state: null });
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [savedToast]);

  if (artifact.isPending) return <p className="muted">Ładowanie…</p>;
  if (artifact.isError)
    return (
      <>
        <div className="drawer-head">
          <h2>Nie można otworzyć artefaktu</h2>
          <button className="btn sm" onClick={close} aria-label="Zamknij">
            Zamknij
          </button>
        </div>
        <p className="error">{artifact.error.message}</p>
        <p className="muted small">Link może być nieaktualny albo artefakt należy do przestrzeni, do której nie masz dostępu.</p>
      </>
    );
  const a = artifact.data;
  const due = dueBadge(a);
  const editable = canEdit(role);
  const canNote = !!role && role !== "viewer";
  const steps = (processes.data ?? []).flatMap((p) => p.steps);
  const step = steps.find((s) => s.id === a.step_id);
  const owner = members.data?.find((m) => m.user.id === a.owner_id)?.user.display_name;

  const tabs: [Tab, string, number | null][] = [
    ["relations", "Powiązania", relations.data?.length ?? null],
    ...(a.type === "story" ? ([["questions", "Pytania do biznesu", a.open_questions]] as [Tab, string, number][]) : []),
    ["history", "Historia zmian", null],
    ["impact", "Wpływ zmiany", null],
  ];

  return (
    <>
      <div className="drawer-head">
        <div>
          <TypePill type={a.type} label={TYPE_LABEL[a.type]} />
          <h2>
            {a.key} · {a.title}
          </h2>
        </div>
        <div className="row" style={{ flex: "none" }}>
          <button
            className="btn sm"
            title="Kopiuje adres, który otwiera tę storkę w panelu"
            onClick={() => {
              const url = new URL(window.location.href);
              url.searchParams.set("a", a.id);
              navigator.clipboard.writeText(url.toString()).then(
                () => setToast(`Skopiowano link do ${a.key}.`),
                () => setToast("Nie udało się skopiować — skopiuj adres z paska przeglądarki."),
              );
            }}
          >
            Kopiuj link
          </button>
          <button className="btn sm" onClick={close} aria-label="Zamknij">
            Zamknij
          </button>
        </div>
      </div>
      <div className="meta-row">
        <span className="chip">wersja {a.current_version}</span>
        {step && <span className="chip brand">Krok {step.code} · {step.name}</span>}
        {a.sprint && (
          <span className="chip" title={dateRange(a.sprint.starts_on, a.sprint.ends_on)}>
            {a.sprint.name} · {SPRINT_STATE_LABEL[a.sprint.state]}
          </span>
        )}
        {due && (
          <span className={`chip due ${due.tone}`} title={due.title} data-due={a.due_state}>
            {due.text}
          </span>
        )}
        {a.category && <span className="chip">{a.category}</span>}
        {!a.project_id && <span className="chip">wspólny dla przestrzeni</span>}
        {a.type !== "story" && a.type !== "question" && <ScopeControl a={a} onDone={setToast} />}
        {a.used_by_count > 0 && (
          <span className="chip">
            używany przez {a.used_by_count} {pluralPl(a.used_by_count, "element", "elementy", "elementów")}
          </span>
        )}
        {owner && (
          <span className="row" style={{ gap: 6 }}>
            <Avatar members={members.data} userId={a.owner_id} />
            {owner}
          </span>
        )}
      </div>

      <WorkflowBar a={a} onChanged={setToast} />
      <ArtifactIntegrations a={a} editable={editable} onDone={setToast} />

      {a.review_required && relations.data && (
        <ReviewBanner
          a={a}
          relations={relations.data}
          editable={editable}
          onDone={() => setToast(`${a.key}: potwierdzono aktualność.`)}
          onAdapt={
            a.type === "story" && projectId && role !== "contributor"
              ? () => navigate(`/w/${a.workspace_id}/p/${projectId}/storka/${a.id}/edycja?ai=rule_update`, { state: { from: location.pathname + location.search } })
              : undefined
          }
        />
      )}

      {editing ? (
        <EditForm
          a={a}
          members={members.data}
          steps={steps}
          projectId={projectId ?? undefined}
          onCancel={() => setEditing(false)}
          onSaved={(res) => {
            setEditing(false);
            const flagged = res.flagged_for_review ?? [];
            setToast(
              res.current_version > a.current_version
                ? `Zapisano wersję ${res.current_version}.` + (flagged.length ? ` Do aktualizacji: ${flaggedKeys(flagged)}.` : "")
                : "Zapisano zmiany.",
            );
          }}
        />
      ) : (
        <Content a={a} editable={editable} projectId={projectId ?? undefined} onExtracted={(key) => setToast(`Utworzono regułę ${key} i powiązano ją z ${a.key}.`)} onEdit={() =>
          a.type === "story" && projectId
            ? navigate(`/w/${a.workspace_id}/p/${projectId}/storka/${a.id}/edycja`, { state: { from: location.pathname + location.search } })
            : setEditing(true)
        } />
      )}

      <Provenance artifactId={a.id} canSee={canNote} />

      <div className="subtabs" role="tablist">
        {tabs.map(([k, label, count]) => (
          <button key={k} role="tab" aria-selected={tab === k} className={tab === k ? "on" : ""} onClick={() => setTab(k)}>
            {label}
            {count !== null && count > 0 && <span className="count">{count}</span>}
          </button>
        ))}
      </div>
      {tab === "relations" && (
        <>
          <PanelSwitch
            label="Widok powiązań"
            value={relView}
            onChange={setRelView}
            options={[
              ["list", "Lista"],
              ["map", "Mapa"],
            ]}
          />
          {relView === "list" ? (
            <Relations a={a} relations={relations.data} editable={editable} projectId={projectId ?? undefined} />
          ) : (
            <MapTab id={a.id} />
          )}
        </>
      )}
      {tab === "questions" && <QuestionsPanel storyId={a.id} storyStatus={a.status} members={members.data} canEdit={editable} canWrite={canNote} />}
      {tab === "history" && (
        <>
          <PanelSwitch
            label="Widok historii"
            value={histView}
            onChange={setHistView}
            options={[
              ["changes", "Zmiany"],
              ["versions", `Wersje (${a.current_version})`],
              ["notes", `Notatki${notes.data?.length ? ` (${notes.data.length})` : ""}`],
            ]}
          />
          {histView === "changes" && <History id={a.id} members={members.data} />}
          {histView === "versions" && <Versions a={a} editable={editable} />}
          {histView === "notes" && <Notes id={a.id} members={members.data} canNote={canNote} />}
        </>
      )}
      {tab === "impact" && <Impact id={a.id} />}
      {toast && (
        <div className="toast" role="status">
          {toast}
        </div>
      )}
    </>
  );
}

/* ------------------------------------------------------------ treść i wyodrębnianie reguły */

function Content({ a, editable, projectId, onEdit, onExtracted }: { a: Artifact; editable: boolean; projectId?: string; onEdit: () => void; onExtracted: (key: string) => void }) {
  const ac = acceptanceCriteria(a.attributes as Record<string, unknown>);
  const [extracting, setExtracting] = useState<number | null>(null);
  const [params] = useSearchParams();
  const hit = Number(params.get("ac")) - 1;
  return (
    <>
      <RichContent value={a.body} />
      {ac.length > 0 && (
        <>
          <h3>Kryteria akceptacji</h3>
          <ol className="ac">
            {ac.map((c, i) => (
              <li
                key={i}
                className={i === hit ? "ac-hit" : undefined}
                ref={i === hit ? (el) => el?.scrollIntoView({ block: "center" }) : undefined}
              >
                {c}
                {editable && a.type === "story" && !/\(reguła [^)]+\)$/.test(c) && (
                  <button className="btn link small act" onClick={() => setExtracting(i)} title="Wydziel ten punkt jako regułę współdzieloną przez wiele storek">
                    → reguła
                  </button>
                )}
              </li>
            ))}
          </ol>
          {extracting !== null && projectId && (
            <ExtractRuleForm
              a={a}
              index={extracting}
              text={ac[extracting]}
              projectId={projectId}
              onCancel={() => setExtracting(null)}
              onDone={(key) => {
                setExtracting(null);
                onExtracted(key);
              }}
            />
          )}
        </>
      )}
      {!a.body && ac.length === 0 && <p className="muted">Brak treści.</p>}
      {editable && (
        <button className="btn" onClick={onEdit}>
          Edytuj
        </button>
      )}
    </>
  );
}

function ExtractRuleForm({ a, index, text, projectId, onCancel, onDone }: { a: Artifact; index: number; text: string; projectId: string; onCancel: () => void; onDone: (key: string) => void }) {
  const categories = useCategories(projectId);
  const extract = useExtractRule(a.id);
  const suggested = useNextKey(projectId, "rule").data?.key ?? "";
  const [key, setKey] = useState<string | null>(null);
  const [title, setTitle] = useState(text);
  const [category, setCategory] = useState("");
  const [shared, setShared] = useState(false);
  const k = key ?? suggested;
  return (
    <form
      className="inline-form form"
      aria-label="Wyodrębnij jako regułę"
      onSubmit={(e) => {
        e.preventDefault();
        extract
          .mutateAsync({ criterion_index: index, key: k.trim(), title: title.trim() || null, category: category.trim() || null, workspace_level: shared })
          .then(() => onDone(k.trim()), () => undefined);
      }}
    >
      <b>Wyodrębnij punkt {index + 1} jako regułę</b>
      <span className="small muted">
        Reguła trafi do biblioteki projektu i zostanie powiązana z {a.key}. Inne storki będą mogły z niej korzystać, a jej zmiana
        oznaczy je wszystkie do aktualizacji.
      </span>
      <div className="row">
        <label style={{ width: 120 }}>
          Klucz
          <input type="text" value={k} onChange={(e) => setKey(e.target.value)} required />
        </label>
        <label style={{ flex: 1 }}>
          Kategoria
          <input type="text" list="awb-extract-categories" value={category} onChange={(e) => setCategory(e.target.value)} placeholder="np. Limity i progi" />
          <datalist id="awb-extract-categories">
            {(categories.data ?? []).map((c) => (
              <option key={c} value={c} />
            ))}
          </datalist>
        </label>
      </div>
      <label>
        Nazwa reguły
        <input type="text" value={title} onChange={(e) => setTitle(e.target.value)} />
      </label>
      <label className="check">
        <input type="checkbox" checked={shared} onChange={(e) => setShared(e.target.checked)} />
        Wspólna dla całej przestrzeni (wiele projektów)
      </label>
      {extract.isError && <p className="error">{extract.error.message}</p>}
      <div className="row">
        <button className="btn sm pri" disabled={extract.isPending || !k.trim()}>
          Utwórz regułę
        </button>
        <button type="button" className="btn sm" onClick={onCancel}>
          Anuluj
        </button>
      </div>
    </form>
  );
}

/* ------------------------------------------------------------ przegląd aktualności */

function ReviewBanner({
  a,
  relations,
  editable,
  onDone,
  onAdapt,
}: {
  a: Artifact;
  relations: Relation[];
  editable: boolean;
  onDone: () => void;
  /** „Dostosuj do zmiany (AI)” — otwiera kreator storki i uruchamia akcję (ADR-33). */
  onAdapt?: () => void;
}) {
  const review = useReviewArtifact(a.id);
  const open = useOpenArtifact();
  const [note, setNote] = useState("");
  const suspect = relations.filter((r) => r.source_id === a.id && r.status === "suspect");
  return (
    <div className="notice">
      <b>Do aktualizacji.</b>{" "}
      {suspect.length > 0 ? (
        <>
          Zmieniło się:{" "}
          {suspect.map((r, i) => (
            <span key={r.id}>
              {i > 0 && ", "}
              <button className="btn link" onClick={() => open(r.target.id)}>
                {r.target.key}
              </button>{" "}
              (wersja {r.target_version_at_link} → {r.target.current_version})
            </span>
          ))}
          . Sprawdź, czy ten artefakt nadal jest aktualny — popraw go albo potwierdź aktualność.
          {editable && onAdapt && (
            <>
              {" "}
              <button type="button" className="btn sm" onClick={onAdapt} title="Otwiera kreator storki: AI porówna zmianę z treścią i kryteriami i zaproponuje poprawki albo werdykt „bez wpływu”.">
                Dostosuj do zmiany (AI)
              </button>
            </>
          )}
          {suspect.map((r) => (
            <div key={r.id}>
              <b className="small">{r.target.key}:</b>{" "}
              <ChangePreview targetId={r.target.id} from={r.target_version_at_link} to={r.target.current_version} />
            </div>
          ))}
        </>
      ) : (
        <>Zmieniło się coś, od czego ten artefakt zależy pośrednio — sprawdź zakładkę „Historia zmian”.</>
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

/* ------------------------------------------------------------ zakres elementu (ADR-32) */

/**
 * „Zmień zakres”: udostępnienie elementu projektu całej przestrzeni albo zawężenie elementu wspólnego do projektu.
 * Decyduje lider zespołu; niedostępne opcje są widoczne z powodem (np. „Korzystają z niego elementy projektów: KRED”).
 */
function ScopeControl({ a, onDone }: { a: Artifact; onDone: (msg: string) => void }) {
  const [open, setOpen] = useState(false);
  const options = useScopeOptions(a.id, true);
  const change = useChangeScope(a.id);
  if (!options.data?.length) return null;
  return (
    <span className="scope-control">
      <button className="btn sm ghost" aria-expanded={open} onClick={() => setOpen(!open)}>
        Zmień zakres…
      </button>
      {open && (
        <span className="scope-menu" role="group" aria-label="Zakres elementu">
          {options.data.map((o) => (
            <span key={o.project_id ?? "workspace"} className="scope-option">
              <button
                className="btn sm"
                disabled={!o.allowed || change.isPending}
                onClick={async () => {
                  const ok = await confirmDialog({
                    title: `${o.label}: ${a.key}?`,
                    message: o.project_id
                      ? "Element zobaczą tylko osoby z zespołu tego projektu. Treść i wersja się nie zmieniają."
                      : "Element zobaczą i będą mogli powiązać członkowie wszystkich projektów przestrzeni. Treść i wersja się nie zmieniają.",
                    confirmLabel: o.label,
                  });
                  if (!ok) return;
                  await change.mutateAsync(o.project_id ?? null);
                  setOpen(false);
                  onDone(`Zakres ${a.key}: ${o.project_id ? o.label.toLowerCase() : "cała przestrzeń"}.`);
                }}
              >
                {o.label}
              </button>
              {o.reason && <span className="small muted">{o.reason}</span>}
            </span>
          ))}
          {change.isError && <span className="error small">{change.error.message}</span>}
        </span>
      )}
    </span>
  );
}

/* ------------------------------------------------------------ powiązania */

function Relations({ a, relations, editable, projectId }: { a: Artifact; relations?: Relation[]; editable: boolean; projectId?: string }) {
  const open = useOpenArtifact();
  const remove = useDeleteRelation();
  const restore = useCreateRelation();
  const [adding, setAdding] = useState(false);
  // Ostatnio usunięte powiązanie — „Cofnij” zakłada je ponownie (usprawnienie z przeklikania 0.19.1); wraca jako aktualne
  // (wersja celu z chwili cofnięcia), nawet jeśli przed usunięciem było oznaczone „zmieniony od powiązania”.
  const [undo, setUndo] = useState<{ body: Schemas["RelationCreate"]; key: string } | null>(null);
  const removeRel = (r: Relation, other: Schemas["ArtifactSummary"]) =>
    remove.mutate(r.id, {
      onSuccess: () => setUndo({ body: { type: r.type, source_id: r.source_id, target_id: r.target_id }, key: other.key }),
    });
  if (!relations) return <p className="muted">Ładowanie…</p>;
  const outgoing = relations.filter((r) => r.source_id === a.id);
  const incoming = relations.filter((r) => r.target_id === a.id);
  const row = (r: Relation, other: Schemas["ArtifactSummary"], label: string) =>
    other.restricted ? (
      // Element projektu, do którego osoba nie należy (ADR-32): bez klucza, tytułu i usuwania — widać, że istnieje.
      <div className="rel restricted" key={r.id} data-rel={`${label} ${other.project_key}`} title="Brak dostępu do projektu">
        <span className="lbl">{label}</span>
        <span className={`type-pill t-${other.type}`}>{other.key}</span>
        <span className="muted">
          {TYPE_LABEL[other.type]} w projekcie <b>{other.project_key}</b> — brak dostępu do projektu
        </span>
        {r.status === "suspect" && <span className="chip warn">zmieniony od powiązania</span>}
        {other.review_required && <span className="chip warn">do aktualizacji</span>}
      </div>
    ) : (
    <div className="rel" key={r.id} data-rel={`${label} ${other.key}`}>
      <span className="lbl">{label}</span>
      <span className={`type-pill t-${other.type}`}>{other.key}</span>
      <button className="btn link" onClick={() => open(other.id)}>
        {other.title}
      </button>
      {r.status === "suspect" && <span className="chip warn">zmieniony od powiązania</span>}
      {other.review_required && <span className="chip warn">do aktualizacji</span>}
      <span className="spacer" />
      {editable && (
        <button className="btn sm ghost danger" aria-label={`Usuń powiązanie z ${other.key}`} title="Usuń powiązanie" onClick={() => removeRel(r, other)}>
          ✕
        </button>
      )}
    </div>
    );
  return (
    <>
      <details className="explain">
        <summary>Czym są powiązania?</summary>
        Powiązanie mówi, <b>od czego zależy</b> ten artefakt. Dzięki temu aplikacja:
        <ul>
          <li>po zmianie reguły, pojęcia czy innej storki oznacza do aktualizacji wszystko, co od nich zależy,</li>
          <li>pokazuje wpływ zmiany (zakładka „Wpływ zmiany”),</li>
          <li>w przyszłości podpowie kolejność realizacji storek.</li>
        </ul>
        Przykład: <i>A-04 Prezentacja oferty</i> <b>zależy od</b> <i>B-03 Decyzja kredytowa</i> i <b>stosuje regułę</b> <i>R-01 limit kwoty</i>.
      </details>
      {relations.length === 0 && <p className="muted">Brak powiązań.</p>}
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
      {remove.isError && <p className="error">{remove.error.message}</p>}
      {undo && (
        <p className="notice g" role="status" style={{ marginTop: 12 }}>
          Usunięto powiązanie z {undo.key}.{" "}
          <button
            className="btn sm"
            disabled={restore.isPending}
            onClick={() => restore.mutate(undo.body, { onSuccess: () => setUndo(null) })}
          >
            Cofnij
          </button>
          {restore.isError && <span className="error small"> {restore.error.message}</span>}
        </p>
      )}
      {editable &&
        (adding && projectId ? (
          <AddRelation a={a} relations={relations} projectId={projectId} onDone={() => setAdding(false)} />
        ) : (
          <button className="btn" style={{ marginTop: 12 }} onClick={() => setAdding(true)}>
            + Dodaj powiązanie
          </button>
        ))}
    </>
  );
}

function AddRelation({ a, relations, projectId, onDone }: { a: Artifact; relations: Relation[]; projectId: string; onDone: () => void }) {
  const all = useArtifacts(projectId);
  const create = useCreateRelation();
  const [optionId, setOptionId] = useState(RELATION_OPTIONS[0].id);
  const [query, setQuery] = useState("");
  const [target, setTarget] = useState<Artifact | null>(null);
  const option = RELATION_OPTIONS.find((o) => o.id === optionId)!;
  const linked = new Set(
    relations
      .filter((r) => r.type === option.type && (option.outgoing ? r.source_id === a.id : r.target_id === a.id))
      .map((r) => (option.outgoing ? r.target_id : r.source_id)),
  );
  const q = query.trim().toLowerCase();
  const candidates = (all.data ?? [])
    .filter((x) => x.id !== a.id && !linked.has(x.id))
    .filter((x) => !option.targetTypes || option.targetTypes.includes(x.type))
    .filter((x) => !q || x.key.toLowerCase().includes(q) || x.title.toLowerCase().includes(q))
    .slice(0, 8);
  return (
    <form
      className="inline-form form"
      aria-label="Dodaj powiązanie"
      onSubmit={(e) => {
        e.preventDefault();
        if (!target) return;
        const body = option.outgoing
          ? { type: option.type, source_id: a.id, target_id: target.id }
          : { type: option.type, source_id: target.id, target_id: a.id };
        create.mutateAsync(body).then(onDone, () => undefined);
      }}
    >
      <label>
        {a.key}…
        <select
          value={optionId}
          onChange={(e) => {
            setOptionId(e.target.value);
            setTarget(null);
          }}
        >
          {RELATION_OPTIONS.map((o) => (
            <option key={o.id} value={o.id}>
              {o.label}
            </option>
          ))}
        </select>
      </label>
      <span className="small muted">{option.help}</span>
      {target ? (
        <div className="row">
          <span className={`type-pill t-${target.type}`}>{target.key}</span>
          <b>{target.title}</b>
          <button type="button" className="btn link small" onClick={() => setTarget(null)}>
            zmień
          </button>
        </div>
      ) : (
        <>
          <label>
            Wybierz artefakt
            <input type="search" value={query} onChange={(e) => setQuery(e.target.value)} placeholder="szukaj po kluczu lub nazwie" autoFocus />
          </label>
          <div>
            {candidates.length === 0 && <p className="muted small">Brak pasujących artefaktów.</p>}
            {candidates.map((x) => (
              <button key={x.id} type="button" className="rel btn ghost" style={{ width: "100%", justifyContent: "flex-start" }} onClick={() => setTarget(x)}>
                <span className={`type-pill t-${x.type}`}>{x.key}</span>
                <span>{x.title}</span>
              </button>
            ))}
          </div>
        </>
      )}
      {create.isError && <p className="error">{create.error.message}</p>}
      <div className="row">
        <button className="btn sm pri" disabled={!target || create.isPending}>
          Dodaj powiązanie
        </button>
        <button type="button" className="btn sm" onClick={onDone}>
          Anuluj
        </button>
      </div>
    </form>
  );
}

/* ------------------------------------------------------------ historia zmian (automatyczna) */

function History({ id, members }: { id: string; members?: Member[] }) {
  const [filter, setFilter] = useState("all");
  const [limit, setLimit] = useState(PAGE);
  const actions = HISTORY_FILTERS.find(([k]) => k === filter)![2];
  const history = useArtifactHistory(id, actions, limit);
  return (
    <>
      <p className="muted small">Każda zmiana zapisywana automatycznie: treść, status, krok, właściciel, powiązania, pytania, przeglądy i notatki.</p>
      <HistoryList
        events={history.data}
        loading={history.isFetching}
        error={history.error?.message}
        members={members}
        filter={filter}
        onFilter={(k) => {
          setFilter(k);
          setLimit(PAGE);
        }}
        hasMore={(history.data?.length ?? 0) >= limit}
        onMore={() => setLimit(limit + PAGE)}
      />
    </>
  );
}

/* ------------------------------------------------------------ notatki (ręczne) */

function Notes({ id, members, canNote }: { id: string; members?: Member[]; canNote: boolean }) {
  const notes = useNotes(id);
  const add = useAddNote(id);
  const [text, setText] = useState("");
  return (
    <>
      <p className="muted small">Ręczne notatki: ustalenia, pytania, kontekst — niezależne od wersji treści.</p>
      {canNote && (
        <form
          className="form"
          style={{ marginBottom: 12 }}
          onSubmit={(e) => {
            e.preventDefault();
            add.mutateAsync(text.trim()).then(() => setText(""), () => undefined);
          }}
        >
          <textarea rows={3} aria-label="Treść notatki" value={text} onChange={(e) => setText(e.target.value)} placeholder="np. Uzgodnione z PO 05.12 — czekamy na odpowiedź Compliance" />
          {add.isError && <p className="error">{add.error.message}</p>}
          <div>
            <button className="btn sm pri" disabled={!text.trim() || add.isPending}>
              Dodaj notatkę
            </button>
          </div>
        </form>
      )}
      {notes.isPending && <p className="muted">Ładowanie…</p>}
      {notes.data && notes.data.length === 0 && <p className="muted">Brak notatek.</p>}
      {notes.data?.map((n) => (
        <div className="note" key={n.id}>
          <div className="row small muted">
            <Avatar members={members} userId={n.author_id} />
            <b style={{ color: "var(--ink)" }}>{n.author_name ?? "—"}</b> · {formatDate(n.created_at)}
          </div>
          <p>{n.text}</p>
        </div>
      ))}
    </>
  );
}

/* ------------------------------------------------------------ wersje i wpływ */

function changedFields(v: Version, prev?: Version): string[] {
  if (!prev) return ["utworzenie"];
  const out: string[] = [];
  if (v.title !== prev.title) out.push("tytuł");
  if ((v.body ?? "") !== (prev.body ?? "")) out.push("treść");
  if (JSON.stringify(v.attributes) !== JSON.stringify(prev.attributes)) out.push("atrybuty");
  return out;
}

function Versions({ a, editable }: { a: Artifact; editable: boolean }) {
  const versions = useVersions(a.id);
  const update = useUpdateArtifact(a.id);
  const [open, setOpen] = useState<number | null>(null);
  const [compare, setCompare] = useState<number | null>(null);
  const [restored, setRestored] = useState<string | null>(null);
  // „Przywróć tę wersję” (usprawnienie z przeklikania 0.19.1): treść starej wersji zapisana jako nowa wersja.
  const restore = async (v: Version) => {
    const ok = await confirmDialog({
      title: `Przywrócić wersję ${v.version} ${a.key}?`,
      message:
        `Tytuł, treść i kryteria z wersji ${v.version} zostaną zapisane jako nowa wersja ${a.current_version + 1}. ` +
        "Historia zostaje bez zmian; storki zależne trafią do „Do aktualizacji”" +
        (a.type === "story" && a.status === "approved" ? ", a zatwierdzona storka wróci do weryfikacji (ADR-36)." : "."),
      confirmLabel: `Przywróć wersję ${v.version}`,
    });
    if (!ok) return;
    setRestored(null);
    update
      .mutateAsync({
        title: v.title,
        body: v.body,
        attributes: v.attributes as Schemas["ArtifactUpdate"]["attributes"],
        change_note: `Przywrócono treść wersji ${v.version}`,
        base_version: a.current_version,
      })
      .then(() => setRestored(`Przywrócono treść wersji ${v.version} jako wersję ${a.current_version + 1}.`))
      .catch(() => undefined);
  };
  if (versions.isPending) return <p className="muted">Ładowanie…</p>;
  if (versions.isError) return <p className="error">{versions.error.message}</p>;
  const list = versions.data;
  return (
    <>
      <p className="muted small">Migawki treści: nowa wersja powstaje przy zmianie tytułu, treści lub atrybutów (np. kryteriów). Sprint i termin to pola planowania — bez nowej wersji.</p>
      {restored && (
        <p className="notice g" role="status">
          {restored}
        </p>
      )}
      {update.isError && <p className="error">{update.error.message}</p>}
      {[...list].reverse().map((v) => {
        const current = list.find((x) => x.version === a.current_version);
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
              {v.version !== a.current_version && current && (
                <button className="btn link small" onClick={() => setCompare(compare === v.version ? null : v.version)}>
                  {compare === v.version ? "ukryj porównanie" : "porównaj z bieżącą"}
                </button>
              )}
              {editable && v.version !== a.current_version && (
                <button className="btn sm" disabled={update.isPending} onClick={() => restore(v)}>
                  Przywróć tę wersję
                </button>
              )}
            </div>
            {compare === v.version && current && (
              <DiffText before={v} after={current} label={`Różnica: wersja ${v.version} → bieżąca ${current.version}`} />
            )}
            {v.change_note && <p style={{ margin: "6px 0 0" }}>„{v.change_note}”</p>}
            {open === v.version && (
              <div className="small" style={{ marginTop: 8 }}>
                <b>{v.title}</b>
                {v.body && <RichContent value={v.body} />}
                {ac.length > 0 && (
                  <ol>
                    {ac.map((c, i) => (
                      <li key={i}>{c}</li>
                    ))}
                  </ol>
                )}
              </div>
            )}
          </div>
        );
      })}
    </>
  );
}

/** Komunikat o zmianie (iteracja 18): gotowy tekst do Teams albo maila — sam skrypt, bez wysyłki. */
function ChangeNotice({ id }: { id: string }) {
  const [open, setOpen] = useState(false);
  const [copied, setCopied] = useState(false);
  const notice = useChangeNotice(id, open);
  if (!open)
    return (
      <button type="button" className="btn sm" onClick={() => setOpen(true)} title="Gotowy tekst do Teams albo maila: co się zmieniło i kto ma przejrzeć swoje storki. Bez wysyłki.">
        Komunikat o zmianie
      </button>
    );
  return (
    <div className="change-notice" data-testid="change-notice">
      {notice.isPending && <p className="muted small">Składam komunikat…</p>}
      {notice.isError && <p className="error small">{notice.error.message}</p>}
      {notice.data && (
        <>
          <p className="small" style={{ margin: "0 0 4px" }}>
            <b>Temat:</b> {notice.data.subject}
            {notice.data.recipients.length > 0 && (
              <>
                {" "}
                · <b>Do:</b> {notice.data.recipients.join(", ")}
              </>
            )}
          </p>
          <textarea aria-label="Treść komunikatu o zmianie" readOnly rows={Math.min(14, notice.data.text.split("\n").length + 1)} value={notice.data.text} />
          <div className="row" style={{ gap: 6 }}>
            <button
              type="button"
              className="btn sm pri"
              onClick={() =>
                void navigator.clipboard?.writeText(`${notice.data.subject}\n\n${notice.data.text}`).then(() => setCopied(true), () => setCopied(false))
              }
            >
              Kopiuj komunikat
            </button>
            <button type="button" className="btn sm" onClick={() => setOpen(false)}>
              Zamknij
            </button>
            {copied && <span className="small ok-text">Skopiowano — wklej w Teams albo w mailu.</span>}
          </div>
        </>
      )}
    </div>
  );
}

function Impact({ id }: { id: string }) {
  const impact = useImpact(id, 3);
  const open = useOpenArtifact();
  if (impact.isPending) return <p className="muted">Ładowanie…</p>;
  if (impact.isError) return <p className="error">{impact.error.message}</p>;
  const items = impact.data.impacted;
  return (
    <>
      <p className="muted small">
        Co zależy od tego artefaktu — bezpośrednio (poziom 1) i pośrednio (do poziomu {impact.data.max_depth}). Zmiana treści oznacza
        artefakty z poziomu 1 jako „do aktualizacji”.
      </p>
      {items.length > 0 && <ChangeNotice id={id} />}
      {items.length === 0 ? (
        <p className="muted">Nic nie zależy od tego artefaktu.</p>
      ) : (
        items.map((i) => (
          <div className={`rel${i.artifact.restricted ? " restricted" : ""}`} key={i.artifact.id}>
            <span className="lbl">poziom {i.depth}</span>
            {i.artifact.restricted ? (
              <>
                <span className={`type-pill t-${i.artifact.type}`}>{i.artifact.key}</span>
                <span className="muted">
                  {TYPE_LABEL[i.artifact.type]} w projekcie <b>{i.artifact.project_key}</b> — brak dostępu do projektu
                </span>
              </>
            ) : (
              <>
                <span className={`type-pill t-${i.artifact.type}`}>{i.artifact.key}</span>
                <button className="btn link" onClick={() => open(i.artifact.id)}>
                  {i.artifact.title}
                </button>
              </>
            )}
            {i.artifact.review_required && <span className="chip warn">do aktualizacji</span>}
          </div>
        ))
      )}
    </>
  );
}

/* ------------------------------------------------------------ edycja */

function EditForm({ a, members, steps, projectId, onCancel, onSaved }: {
  a: Artifact;
  members?: Member[];
  steps: { id: string; code: string; name: string }[];
  projectId?: string;
  onCancel: () => void;
  onSaved: (res: Artifact) => void;
}) {
  const attrs = a.attributes as Record<string, unknown>;
  const categories = useCategories(projectId);
  const [title, setTitle] = useState(a.title);
  const [body, setBody] = useState(a.body ?? "");
  const [ac, setAc] = useState(acceptanceCriteria(attrs).join("\n"));
  const [sprintId, setSprintId] = useState(a.sprint_id ?? "");
  const [dueDate, setDueDate] = useState(a.due_date ?? "");
  const [stepId, setStepId] = useState(a.step_id ?? "");
  const [ownerId, setOwnerId] = useState(a.owner_id ?? "");
  const [category, setCategory] = useState(a.category ?? "");
  const [note, setNote] = useState("");
  const [baseVersion] = useState(a.current_version); // wersja, od której zaczęto edycję (ADR-37)
  const update = useUpdateArtifact(a.id);
  const isStory = a.type === "story";
  const dirty =
    title !== a.title ||
    body !== (a.body ?? "") ||
    ac !== acceptanceCriteria(attrs).join("\n") ||
    sprintId !== (a.sprint_id ?? "") ||
    dueDate !== (a.due_date ?? "") ||
    stepId !== (a.step_id ?? "") ||
    ownerId !== (a.owner_id ?? "") ||
    category !== (a.category ?? "") ||
    note !== "";

  return (
    <form
      className="form"
      data-dirty={dirty}
      onSubmit={(e) => {
        e.preventDefault();
        const attributes: Record<string, unknown> = { ...attrs };
        const lines = ac.split("\n").map((l) => l.trim()).filter(Boolean);
        if (lines.length) attributes.acceptance_criteria = lines;
        else delete attributes.acceptance_criteria;
        update.mutate(
          {
            base_version: baseVersion,
            title: title.trim(),
            body: body || null,
            attributes,
            step_id: stepId || null,
            owner_id: ownerId || null,
            category: category.trim() || null,
            change_note: note.trim() || null,
            ...(isStory && sprintId !== (a.sprint_id ?? "") ? { sprint_id: sprintId || null } : {}),
            ...(isStory && dueDate !== (a.due_date ?? "") ? { due_date: dueDate || null } : {}),
          },
          { onSuccess: onSaved },
        );
      }}
    >
      <label>
        Tytuł
        <input type="text" value={title} onChange={(e) => setTitle(e.target.value)} required />
      </label>
      <div className="form">
        <span className="small muted" style={{ fontWeight: 600 }}>Treść</span>
        <RichEditor value={a.body} onChange={setBody} workspaceId={a.workspace_id} label="Treść" placeholder="Opis wymagania — formatowanie, tabele, grafiki (wklej ze schowka)" />
      </div>
      {isStory && (
        <label>
          Kryteria akceptacji (jedno w linii)
          <textarea rows={6} value={ac} onChange={(e) => setAc(e.target.value)} />
        </label>
      )}
      <div className="row">
        {isStory && (
          <label style={{ flex: 1 }}>
            Krok procesu
            <select value={stepId} onChange={(e) => setStepId(e.target.value)}>
              <option value="">— bez kroku —</option>
              {steps.map((s) => (
                <option key={s.id} value={s.id}>
                  {s.code} · {s.name}
                </option>
              ))}
            </select>
          </label>
        )}
        {isStory && a.project_id && (
          <SprintFields
            projectId={a.project_id}
            sprintId={sprintId}
            due={dueDate}
            onChange={(p) => {
              if (p.sprintId !== undefined) setSprintId(p.sprintId);
              if (p.due !== undefined) setDueDate(p.due);
            }}
          />
        )}
        {!isStory && (
          <label style={{ flex: 1 }}>
            Kategoria
            <input type="text" list="awb-edit-categories" value={category} onChange={(e) => setCategory(e.target.value)} />
            <datalist id="awb-edit-categories">
              {(categories.data ?? []).map((c) => (
                <option key={c} value={c} />
              ))}
            </datalist>
          </label>
        )}
      </div>
      <div className="row">
        <label style={{ flex: 1 }}>
          Właściciel
          <select value={ownerId} onChange={(e) => setOwnerId(e.target.value)}>
            <option value="">— brak —</option>
            {(members ?? []).map((m) => (
              <option key={m.user.id} value={m.user.id}>
                {m.user.display_name}
              </option>
            ))}
          </select>
        </label>
      </div>
      <label>
        Opis zmiany (opcjonalnie — trafi do historii)
        <input type="text" value={note} onChange={(e) => setNote(e.target.value)} placeholder="np. decyzja z warsztatu 02.12" />
      </label>
      <p className="muted small" style={{ margin: 0 }}>
        Każda zmiana trafia do historii. Zmiana tytułu, treści lub atrybutów tworzy też nową wersję i oznacza zależne artefakty
        jako „do aktualizacji”. Status zmieniasz przyciskami przepływu nad treścią.
      </p>
      {update.isError && <p className="error">{update.error.message}</p>}
      <div className="row">
        <button className="btn pri" disabled={update.isPending}>
          Zapisz
        </button>
        <button type="button" className="btn" onClick={async () => (await confirmDiscard(dirty)) && onCancel()}>
          Anuluj
        </button>
      </div>
    </form>
  );
}

/** Mapa powiązań artefaktu: on w środku, sąsiedzi do wybranej głębokości. */
/** Mały przełącznik widoków wewnątrz zakładki panelu. */
function PanelSwitch<T extends string>({ label, value, onChange, options }: { label: string; value: T; onChange: (v: T) => void; options: [T, string][] }) {
  return (
    <div className="segmented" role="group" aria-label={label} style={{ marginBottom: 10 }}>
      {options.map(([k, text]) => (
        <button key={k} type="button" aria-pressed={value === k} onClick={() => onChange(k)}>
          {text}
        </button>
      ))}
    </div>
  );
}

function MapTab({ id }: { id: string }) {
  const [depth, setDepth] = useState(2);
  const graph = useArtifactGraph(id, depth);
  const open = useOpenArtifact();
  return (
    <>
      <div className="row" style={{ marginBottom: 8 }}>
        <span className="small muted">Zasięg:</span>
        <div className="segmented" role="group" aria-label="Zasięg mapy">
          {[1, 2, 3].map((d) => (
            <button key={d} className={depth === d ? "on" : ""} aria-pressed={depth === d} onClick={() => setDepth(d)}>
              {d} {d === 1 ? "krok" : "kroki"}
            </button>
          ))}
        </div>
      </div>
      {graph.isError && <p className="error">{graph.error.message}</p>}
      {graph.data && graph.data.nodes.length <= 1 && <div className="empty">Ten artefakt nie ma jeszcze powiązań.</div>}
      {graph.data && graph.data.nodes.length > 1 && (
        <LazyGraph graph={graph.data} onOpen={(x) => x !== id && open(x)} layout="concentric" height={380} label="Mapa powiązań artefaktu" />
      )}
    </>
  );
}
