import { useEffect, useRef, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import type { Source } from "../api/client";
import {
  useAddConfluenceSource,
  useAddTextSource,
  useAiStatus,
  useAnalyzeSource,
  useExampleSources,
  useExternalItems,
  useIntegrations,
  useLoadExample,
  useProposalCount,
  useSources,
  useUploadSource,
} from "../api/hooks";
import { AI_OPERATION_STATUS_LABEL, canEdit, formatClock, formatDate, pluralPl, SOURCE_KIND_LABEL } from "../lib/labels";
import { useMyRole } from "../lib/context";
import { ViewSwitch } from "../components/ViewSwitch";

const OP_TONE = { queued: "brand", running: "brand", succeeded: "ok", failed: "danger" } as const;

/** Wskaźnik stanu źródła: ostatnia ekstrakcja i propozycje czekające na decyzję. */
export function SourceState({ s }: { s: Source }) {
  const op = s.last_operation;
  return (
    <>
      {op ? (
        <span className={`chip ${OP_TONE[op.status]}`}>ekstrakcja: {AI_OPERATION_STATUS_LABEL[op.status]}</span>
      ) : (
        <span className="chip">bez ekstrakcji</span>
      )}
      {s.pending_proposals > 0 && (
        <span className="chip brand">
          {s.pending_proposals} {pluralPl(s.pending_proposals, "propozycja", "propozycje", "propozycji")} do decyzji
        </span>
      )}
    </>
  );
}

/** Przełącznik „Źródła | Propozycje” — jedna zakładka paska, dwa widoki (iteracja 13). */
export function AiViews({ current }: { current: "zrodla" | "propozycje" }) {
  const { workspaceId, projectId } = useParams();
  const pending = useProposalCount(projectId).data ?? 0;
  const base = `/w/${workspaceId}/p/${projectId}`;
  return (
    <ViewSwitch
      label="Widoki zakładki AI"
      current={current}
      views={[
        { id: "zrodla", to: `${base}/zrodla`, label: "Źródła" },
        { id: "propozycje", to: `${base}/propozycje`, label: <>Propozycje{pending > 0 ? ` (${pending})` : ""}</> },
      ]}
    />
  );
}

/** Źródła projektu: transkrypty spotkań, dokumenty i notatki, z których AI proponuje elementy modelu wymagań. */
export function Sources() {
  const { workspaceId, projectId } = useParams();
  const editable = canEdit(useMyRole(workspaceId));
  const [archived, setArchived] = useState(false);
  const list = useSources(projectId, archived);
  const base = `/w/${workspaceId}/p/${projectId}`;
  return (
    <>
      <AiViews current="zrodla" />
      <h1>Źródła</h1>
      <p className="lead">
        Materiały ze spotkań i dokumenty, z których AI wyodrębnia propozycje storek, reguł, pojęć, decyzji i pytań. Przed
        wysłaniem do modelu dane osobowe są maskowane, a każda propozycja trafia do{" "}
        <Link to={`${base}/propozycje`}>skrzynki propozycji</Link> — z cytatem, na którym się opiera.
      </p>
      {editable && <AddSource projectId={projectId!} />}
      <div className="filters">
        <h2 style={{ margin: 0, flex: 1 }}>Lista źródeł</h2>
        <label className="row small">
          <input type="checkbox" checked={archived} onChange={(e) => setArchived(e.target.checked)} /> pokaż wycofane
        </label>
      </div>
      {list.isPending && <p className="muted">Ładowanie…</p>}
      {list.isError && <p className="error">{list.error.message}</p>}
      {list.data && list.data.length === 0 && (
        <div className="empty">
          {archived ? "Brak wycofanych źródeł." : "Brak źródeł. Dodaj plik, wklej tekst albo wczytaj przykładowy transkrypt."}
        </div>
      )}
      <section className="group source-list">
        {list.data?.map((s) => (
          <Link key={s.id} to={`${base}/zrodla/${s.id}`} className="source-row">
            <span className="chip">{SOURCE_KIND_LABEL[s.kind]}</span>
            <b className="t">{s.title}</b>
            <span className="small muted">
              {s.fragment_count} {pluralPl(s.fragment_count, "fragment", "fragmenty", "fragmentów")}
              {s.created_by_name && ` · ${s.created_by_name}`} · {formatDate(s.created_at)}
            </span>
            <span className="row" style={{ gap: 4 }}>
              <SourceState s={s} />
              {s.archived && <span className="chip warn">wycofane</span>}
            </span>
          </Link>
        ))}
      </section>
    </>
  );
}

type Mode = "file" | "text" | "examples" | "confluence";

function AddSource({ projectId }: { projectId: string }) {
  const ai = useAiStatus();
  const demo = ai.data?.demo_materials ?? false;
  const integrations = useIntegrations(projectId);
  const confluence = !!integrations.data && integrations.data.mode !== "off";
  // Napis zależny od trybu projektu (ADR-34): w projekcie z prawdziwym Confluence bez „(symulacja)”.
  const confluenceLabel = integrations.data?.mode === "live" ? "Z Confluence" : "Z Confluence (symulacja)";
  const [mode, setMode] = useState<Mode>("file");
  const current = (!demo && mode === "examples") || (!confluence && mode === "confluence") ? "file" : mode;
  const tabs: [Mode, string][] = [
    ["file", "Plik"],
    ["text", "Wklej tekst"],
    ...(demo ? ([["examples", "Z Teams (symulacja)"]] as [Mode, string][]) : []),
    ...(confluence ? ([["confluence", confluenceLabel]] as [Mode, string][]) : []),
  ];
  return (
    <section className="panel add-source" aria-label="Dodaj źródło">
      <div className="subtabs" role="tablist" aria-label="Sposób dodania źródła" style={{ marginTop: 0 }}>
        {tabs.map(([m, label]) => (
          <button key={m} role="tab" aria-selected={current === m} className={current === m ? "on" : ""} onClick={() => setMode(m)}>
            {label}
          </button>
        ))}
      </div>
      {current === "file" && <FileForm projectId={projectId} />}
      {current === "text" && <TextForm projectId={projectId} />}
      {current === "examples" && <Examples projectId={projectId} />}
      {current === "confluence" && <ConfluenceForm projectId={projectId} />}
    </section>
  );
}

function useGoToSource() {
  const { workspaceId, projectId } = useParams();
  const navigate = useNavigate();
  return (s: Source) => navigate(`/w/${workspaceId}/p/${projectId}/zrodla/${s.id}`);
}

function FileForm({ projectId }: { projectId: string }) {
  const upload = useUploadSource(projectId);
  const analyze = useAnalyzeSource(projectId);
  const go = useGoToSource();
  const input = useRef<HTMLInputElement>(null);
  const [file, setFile] = useState<File | null>(null);
  const [title, setTitle] = useState("");
  return (
    <form
      className="form"
      onSubmit={(e) => {
        e.preventDefault();
        if (file) upload.mutate({ file, title: title.trim() || undefined }, { onSuccess: go });
      }}
    >
      <p className="small muted" style={{ margin: 0 }}>
        Obsługiwane formaty: VTT i SRT (napisy z nagrań), TXT (np. eksport transkryptu z Teams), MD. Maksymalnie 2 MB. Word i PDF
        — w kolejnych wersjach.
      </p>
      <div className="row">
        {/* Własny przycisk zamiast systemowego „Wybierz plik / Nie wybrano pliku” (przegląd 0.12.0, uwaga 5). */}
        <div className="file-pick" style={{ flex: 1 }}>
          <span className="file-pick-label">Plik</span>
          <div className="file-pick-box">
            <button type="button" className="btn sm" onClick={() => input.current?.click()}>
              {file ? "Zmień plik…" : "Wybierz plik…"}
            </button>
            <span className={file ? "" : "muted"}>{file ? `${file.name} · ${Math.max(1, Math.round(file.size / 1024))} KB` : "nie wybrano pliku"}</span>
            <input
              ref={input}
              type="file"
              className="sr-only"
              aria-label="Plik"
              accept=".vtt,.srt,.txt,.md"
              onChange={(e) => {
                const f = e.target.files?.[0] ?? null;
                setFile(f);
                if (f) analyze.mutate({ file: f });
                else analyze.reset();
              }}
            />
          </div>
        </div>
        <label style={{ flex: 1 }}>
          Tytuł (opcjonalnie)
          <input type="text" value={title} onChange={(e) => setTitle(e.target.value)} placeholder="domyślnie z nazwy pliku" />
        </label>
      </div>
      {file && <ImportPreview analyze={analyze} />}
      {upload.isError && <p className="error">{upload.error.message}</p>}
      <div className="row">
        <button className="btn pri" disabled={!file || upload.isPending}>
          {upload.isPending ? "Wczytywanie…" : "Dodaj źródło"}
        </button>
      </div>
    </form>
  );
}

function TextForm({ projectId }: { projectId: string }) {
  const add = useAddTextSource(projectId);
  const analyze = useAnalyzeSource(projectId);
  const { mutate: runAnalyze, reset: resetAnalyze } = analyze;
  const go = useGoToSource();
  const [text, setText] = useState("");
  const [title, setTitle] = useState("");
  useEffect(() => {
    if (!text.trim()) {
      resetAnalyze();
      return;
    }
    const t = setTimeout(() => runAnalyze({ text }), 500);
    return () => clearTimeout(t);
  }, [text, runAnalyze, resetAnalyze]);
  return (
    <form
      className="form"
      data-dirty={text.trim() !== ""}
      onSubmit={(e) => {
        e.preventDefault();
        add.mutate({ text, title: title.trim() || null }, { onSuccess: go });
      }}
    >
      <label>
        Tytuł (opcjonalnie)
        <input type="text" value={title} onChange={(e) => setTitle(e.target.value)} placeholder="np. Notatka z rozmowy z Compliance (domyślnie: rodzaj i data)" />
      </label>
      <label>
        Tekst
        <textarea
          rows={8}
          value={text}
          onChange={(e) => setText(e.target.value)}
          placeholder={"Wklej notatkę, fragment maila albo transkrypt.\nLinie w formacie „Osoba: wypowiedź” zostaną rozpoznane jako wypowiedzi uczestników."}
        />
      </label>
      {text.trim() && <ImportPreview analyze={analyze} />}
      {add.isError && <p className="error">{add.error.message}</p>}
      <div className="row">
        <button className="btn pri" disabled={!text.trim() || add.isPending}>
          Dodaj źródło
        </button>
      </div>
    </form>
  );
}

function Examples({ projectId }: { projectId: string }) {
  const examples = useExampleSources(projectId, true);
  const load = useLoadExample(projectId);
  const go = useGoToSource();
  const { workspaceId } = useParams();
  if (examples.isPending) return <p className="muted">Ładowanie…</p>;
  if (examples.isError) return <p className="error">{examples.error.message}</p>;
  return (
    <>
      <p className="small muted" style={{ marginTop: 0 }}>
        {examples.data.length} {pluralPl(examples.data.length, "fikcyjne spotkanie", "fikcyjne spotkania", "fikcyjnych spotkań")} z
        przykładowych projektów (kredyt gotówkowy i hipoteczny: warsztaty, przegląd ryzyka, komitet). Dobre do wypróbowania ekstrakcji bez
        własnych materiałów.
      </p>
      {load.isError && <p className="error">{load.error.message}</p>}
      <ul className="example-list">
        {examples.data.map((e) => (
          <li key={e.name}>
            <div>
              <b>{e.title}</b>
              <span className="small muted">{e.description}</span>
            </div>
            {e.loaded_source_id ? (
              <Link className="btn sm" to={`/w/${workspaceId}/p/${projectId}/zrodla/${e.loaded_source_id}`}>
                Otwórz
              </Link>
            ) : (
              <button className="btn sm pri" disabled={load.isPending} onClick={() => load.mutate({ name: e.name }, { onSuccess: go })}>
                Wczytaj
              </button>
            )}
          </li>
        ))}
      </ul>
    </>
  );
}

/** Strona Confluence jako źródło (ADR-30, Z14-8): treść strony staje się dokumentem, z którego AI proponuje elementy. */
function ConfluenceForm({ projectId }: { projectId: string }) {
  const pages = useExternalItems(projectId, "confluence");
  const sources = useSources(projectId);
  const add = useAddConfluenceSource(projectId);
  const go = useGoToSource();
  const { workspaceId } = useParams();
  if (pages.isPending) return <p className="muted">Ładowanie…</p>;
  if (pages.isError) return <p className="error">{pages.error.message}</p>;
  const existing = new Map(
    (sources.data ?? []).flatMap((s) => {
      const page = (s.meta as { confluence?: { page_id?: string } }).confluence?.page_id;
      return page ? [[page, s.id] as const] : [];
    }),
  );
  return (
    <>
      <p className="small muted" style={{ marginTop: 0 }}>
        Strony z domyślnej przestrzeni Confluence projektu. Treść strony staje się źródłem typu dokument — dalej jak każde źródło:
        maskowanie danych osobowych, ekstrakcja AI i propozycje do decyzji. Strona nie jest powiązana z elementem modelu.
      </p>
      {add.isError && <p className="error">{add.error.message}</p>}
      <ul className="example-list" aria-label="Strony Confluence">
        {pages.data.map((page) => {
          const sourceId = existing.get(page.external_id);
          return (
            <li key={page.external_id}>
              <div>
                <b>{page.title}</b>
                <span className="small muted">
                  strona {page.external_id} · wersja {page.revision}
                  {page.updated_at && <> · zmieniona {formatDate(page.updated_at)}</>}
                </span>
              </div>
              {sourceId ? (
                <Link className="btn sm" to={`/w/${workspaceId}/p/${projectId}/zrodla/${sourceId}`}>
                  Otwórz źródło
                </Link>
              ) : (
                <button
                  className="btn sm pri"
                  disabled={add.isPending}
                  aria-label={`Dodaj jako źródło: ${page.title}`}
                  onClick={() => add.mutate({ pageId: page.external_id }, { onSuccess: go })}
                >
                  Dodaj jako źródło
                </button>
              )}
            </li>
          );
        })}
      </ul>
    </>
  );
}

/** Podgląd przed importem: co rozpoznał skrypt i co zostanie zamaskowane przed wysłaniem do modelu (ADR-22). */
function ImportPreview({ analyze }: { analyze: ReturnType<typeof useAnalyzeSource> }) {
  if (analyze.isPending) return <p className="small muted">Sprawdzanie treści…</p>;
  if (analyze.isError) return <p className="error">{analyze.error.message}</p>;
  const a = analyze.data;
  if (!a) return null;
  return (
    <section className="import-preview" aria-label="Podgląd przed importem">
      <p style={{ margin: 0 }}>
        <b>Rozpoznano:</b> {a.format_label} · {a.fragment_count} {pluralPl(a.fragment_count, "fragment", "fragmenty", "fragmentów")}
        {a.speakers.length > 0 && <> · mówcy: {a.speakers.join(", ")}</>}
      </p>
      <p style={{ margin: "4px 0 0" }}>
        <b>Do zamaskowania przed modelem:</b>{" "}
        {a.people_to_mask.length ? a.people_to_mask.join(", ") : "brak rozpoznanych osób"}
        {Object.entries(a.replacements)
          .filter(([k, n]) => k !== "OSOBA" && n > 0)
          .map(([k, n]) => ` · ${k} ${n}`)
          .join("")}
      </p>
      {a.warnings.map((w) => (
        <p key={w} className="notice warn" role="alert" style={{ margin: "8px 0 0" }}>
          {w}
        </p>
      ))}
      {a.sample.length > 0 && (
        <p className="small muted" style={{ margin: "8px 0 0" }}>
          Podgląd pierwszych {a.sample.length} z {a.fragment_count} fragmentów — pełną treść zobaczysz po dodaniu źródła.
        </p>
      )}
      {a.sample.length > 0 && (
        <ol className="fragments" style={{ marginTop: 8 }}>
          {a.sample.map((f) => (
            <li key={f.seq}>
              <span className="fid">F-{String(f.seq).padStart(3, "0")}</span>
              <span className="clock">{f.start_ms != null ? formatClock(f.start_ms) : ""}</span>
              <div className="ftext">
                {f.speaker && <b>{f.speaker}: </b>}
                {f.text}
              </div>
            </li>
          ))}
        </ol>
      )}
    </section>
  );
}
