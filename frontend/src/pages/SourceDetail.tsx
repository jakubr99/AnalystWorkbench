import { useEffect, useState } from "react";
import { Link, useLocation, useNavigate, useParams } from "react-router-dom";
import type { AiOperation, SourceDetail as SourceData } from "../api/client";
import type { components } from "../api/schema";
import { useAiOperation, useAiStatus, useArchiveSource, useExtractionEstimate, useMaskedPreview, useMe, useSetMaskPeople, useSource, useStartExtraction } from "../api/hooks";
import { confirmDialog } from "../components/ConfirmDialog";
import { ProposalList } from "../components/Proposals";
import { AI_OPERATION_KIND_LABEL, AI_OPERATION_STATUS_LABEL, canEdit, formatClock, formatCost, formatDate, formatTokens, pluralPl, SOURCE_KIND_LABEL } from "../lib/labels";
import { useMyRole } from "../lib/context";
import { SourceState } from "./Sources";

const MASK_LABEL: Record<string, string> = {
  OSOBA: "osoby",
  PESEL: "PESEL",
  TELEFON: "telefony",
  EMAIL: "e-maile",
  NRB: "numery rachunków",
  DOWOD: "dowody osobiste",
};

/** Źródło: fragmenty (także „jak widzi model”), uruchomienie ekstrakcji i propozycje z tego źródła. */
export function SourceDetail() {
  const { workspaceId, projectId, sourceId } = useParams();
  const role = useMyRole(workspaceId);
  const editable = canEdit(role);
  const source = useSource(sourceId);
  const base = `/w/${workspaceId}/p/${projectId}`;
  if (source.isPending) return <p className="muted">Ładowanie…</p>;
  if (source.isError)
    return (
      <>
        <p className="error">{source.error.message}</p>
        <Link to={`${base}/zrodla`}>← Wróć do listy źródeł</Link>
      </>
    );
  const s = source.data;
  const meta = s.meta as { participants?: string[]; date?: string };
  return (
    <>
      <p className="small" style={{ margin: "0 0 6px" }}>
        <Link to={`${base}/zrodla`}>← Źródła</Link>
      </p>
      <h1>{s.title}</h1>
      <p className="row small muted" style={{ gap: 6, marginTop: -6 }}>
        <span className="chip">{SOURCE_KIND_LABEL[s.kind]}</span>
        {s.fragment_count} {pluralPl(s.fragment_count, "fragment", "fragmenty", "fragmentów")}
        {meta.date && <> · spotkanie {meta.date}</>}
        {s.filename && <> · plik {s.filename}</>}
        {s.created_by_name && <> · dodał(a) {s.created_by_name}, {formatDate(s.created_at)}</>}
        <SourceState s={s} />
        {s.archived && <span className="chip warn">wycofane</span>}
      </p>
      {meta.participants?.length ? <p className="small">Uczestnicy: {meta.participants.join(", ")}</p> : null}

      {editable && !s.archived && <Extraction s={s} />}
      {!editable && s.last_operation && <OperationResult op={s.last_operation} />}

      <h2>Propozycje z tego źródła</h2>
      <ProposalList
        projectId={projectId!}
        editable={editable}
        showSource={false}
        query={{ source_id: s.id, status: "pending" }}
        empty="Brak propozycji do decyzji z tego źródła."
      />
      {s.pending_proposals === 0 && s.last_operation?.status === "succeeded" && (
        <p className="small">
          <Link to={`${base}/propozycje`}>Wszystkie decyzje w skrzynce propozycji →</Link>
        </p>
      )}

      <Fragments s={s} editable={editable && !s.archived} />
      {editable && !s.archived && <ArchiveButton s={s} />}
    </>
  );
}

function Extraction({ s }: { s: SourceData }) {
  const ai = useAiStatus();
  const estimate = useExtractionEstimate(s.id, true);
  const start = useStartExtraction(s.id);
  const last = s.last_operation;
  const op = useAiOperation(last && (last.status === "queued" || last.status === "running") ? last.id : undefined);
  const current = op.data ?? last;
  const active = current && (current.status === "queued" || current.status === "running");
  const run = async () => {
    const e = estimate.data;
    let confirm = false;
    if (e?.needs_confirmation) {
      confirm = await confirmDialog({
        title: "Uruchomić ekstrakcję?",
        message: `Źródło ma około ${formatTokens(e.estimated_input_tokens)} tokenów. Szacowany koszt: ${formatCost(e.estimated_cost)} (${e.model ?? e.provider}).`,
        confirmLabel: "Uruchom",
      });
      if (!confirm) return;
    }
    start.mutate(confirm);
  };
  return (
    <section className="panel extraction" aria-label="Ekstrakcja AI">
      <div className="row" style={{ justifyContent: "space-between", alignItems: "flex-start" }}>
        <div>
          <h2 style={{ margin: 0 }}>Propozycje AI z tego źródła</h2>
          <p className="small muted" style={{ margin: "4px 0 0" }}>
            {ai.data?.mode_label ?? "AI"} · skill ba-transcript-extract
            {estimate.data && (
              <>
                {" "}
                · <EstimateText e={estimate.data} />
              </>
            )}
          </p>
        </div>
        <button className="btn pri" disabled={!!active || start.isPending || !!estimate.data?.too_long} onClick={() => void run()}>
          {active ? "Ekstrakcja trwa…" : last ? "Uruchom ponownie" : "Wyodrębnij propozycje"}
        </button>
      </div>
      {estimate.data?.too_long && (
        <p className="notice" role="note">
          Źródło jest za długie na jedną operację (limit {formatTokens(estimate.data.max_input_tokens)} tokenów). Podziel je na części — dzielenie
          automatyczne pojawi się w kolejnej wersji.
        </p>
      )}
      {start.isError && <p className="error">{start.error.message}</p>}
      {op.isError && <p className="error">{op.error.message}</p>}
      {current && <OperationResult op={current} />}
      {last && last.status === "succeeded" && !active && (
        <p className="small muted" style={{ marginBottom: 0 }}>
          Ponowne uruchomienie doda nowe propozycje — wcześniejsze decyzje zostają.
        </p>
      )}
    </section>
  );
}

type Summary = {
  proposed?: number;
  dropped?: number;
  dropped_items?: { ref: string; title: string; reason: string }[];
  not_extracted?: string[];
  assumptions?: string[];
  retries?: number;
};

type Estimate = NonNullable<ReturnType<typeof useExtractionEstimate>["data"]>;

/** Szacunek przed uruchomieniem: zakresy tokenów, liczba zapytań do dostawcy i podstawa szacunku. */
function EstimateText({ e }: { e: Estimate }) {
  const range = ([a, b]: number[]) => `${formatTokens(a)}–${formatTokens(b)}`;
  const [r1, r2] = e.requests_range;
  return (
    <span title="Szacunek liczy cały prompt: instrukcje skilla, schemat wyniku, kontekst projektu i zamaskowaną treść.">
      szacunek: wejście ok. {formatTokens(e.estimated_input_tokens)} ({range(e.input_tokens_range)}), wyjście z rozumowaniem ok.{" "}
      {formatTokens(e.estimated_output_tokens)} ({range(e.output_tokens_range)}) tokenów
      {r2 > 0 && ` · ${r1 === r2 ? r1 : `${r1}–${r2}`} ${pluralPl(r2, "zapytanie", "zapytania", "zapytań")} do dostawcy`} ·{" "}
      {formatCost(e.estimated_cost)} ·{" "}
      {e.calibrated_from > 0
        ? `skalibrowany na ${e.calibrated_from} ${pluralPl(e.calibrated_from, "operacji", "operacjach", "operacjach")} tego modelu`
        : "bez historii modelu (znaki ÷ 4)"}
    </span>
  );
}

/** Wynik operacji: stan, liczby, tokeny i koszt; odrzucone przez walidację z powodem. */
function OperationResult({ op }: { op: AiOperation }) {
  const sum = op.result_summary as Summary;
  const tokens = (op.input_tokens ?? 0) + (op.output_tokens ?? 0);
  return (
    <div className={`op-result ${op.status}`} role="status" aria-live="polite">
      <p style={{ margin: 0 }}>
        <b>
          {AI_OPERATION_KIND_LABEL[op.kind][0].toUpperCase() + AI_OPERATION_KIND_LABEL[op.kind].slice(1)}: {AI_OPERATION_STATUS_LABEL[op.status]}
        </b>
        {(op.status === "queued" || op.status === "running") && (
          <span className="muted"> — model czyta źródło; możesz w tym czasie pracować dalej, wynik pojawi się sam.</span>
        )}
        {op.status === "succeeded" && (
          <>
            {" "}
            — {sum.proposed ?? 0} {pluralPl(sum.proposed ?? 0, "propozycja", "propozycje", "propozycji")}
            {!!sum.dropped && `, ${sum.dropped} odrzucone przez walidację`}
          </>
        )}
      </p>
      {op.status === "failed" && op.error && <p className="error" style={{ margin: "4px 0 0" }}>{op.error}</p>}
      {(op.status === "succeeded" || (op.status === "failed" && tokens > 0)) && (
        <p className="small muted" style={{ margin: "4px 0 0" }}>
          {op.model ?? op.provider} · zużycie wg dostawcy: wejście {formatTokens(op.input_tokens ?? 0)}, wyjście z rozumowaniem{" "}
          {formatTokens(op.output_tokens ?? 0)}, razem {formatTokens(tokens)} tokenów
          {sum?.retries ? ` (${sum.retries + 1} zapytania)` : ""}
          {op.cache_read_tokens ? ` (z pamięci podręcznej: ${formatTokens(op.cache_read_tokens)})` : ""} · {formatCost(op.cost)}
          {op.latency_ms != null && ` · ${(op.latency_ms / 1000).toFixed(1)} s`}
          {op.finished_at && ` · ${formatDate(op.finished_at)}`}
        </p>
      )}
      {!!sum.dropped_items?.length && (
        <details className="small">
          <summary>Odrzucone przez walidację ({sum.dropped_items.length})</summary>
          <ul>
            {sum.dropped_items.map((d, i) => (
              <li key={i}>
                <b>{d.title}</b> — {d.reason}
              </li>
            ))}
          </ul>
        </details>
      )}
      {!!sum.not_extracted?.length && (
        <details className="small">
          <summary>Model nie wyodrębnił ({sum.not_extracted.length})</summary>
          <ul>
            {sum.not_extracted.map((x, i) => (
              <li key={i}>{x}</li>
            ))}
          </ul>
        </details>
      )}
      {!!sum.assumptions?.length && (
        <details className="small">
          <summary>Założenia modelu ({sum.assumptions.length})</summary>
          <ul>
            {sum.assumptions.map((x, i) => (
              <li key={i}>{x}</li>
            ))}
          </ul>
        </details>
      )}
    </div>
  );
}

function Fragments({ s, editable }: { s: SourceData; editable: boolean }) {
  const [masked, setMasked] = useState(false);
  const preview = useMaskedPreview(s.id, masked);
  const { hash } = useLocation();
  const highlighted = hash.startsWith("#F-") ? hash.slice(1) : null;
  useEffect(() => {
    if (highlighted) document.getElementById(highlighted)?.scrollIntoView({ block: "center" });
  }, [highlighted, s.id]);
  const rows = masked ? preview.data?.fragments : s.fragments;
  const replacements = Object.entries(preview.data?.replacements ?? {}).filter(([, n]) => n > 0);
  return (
    <>
      <div className="filters" style={{ marginTop: 24 }}>
        <h2 style={{ margin: 0, flex: 1 }}>Treść źródła</h2>
        <div className="segmented" role="group" aria-label="Widok treści">
          <button type="button" aria-pressed={!masked} onClick={() => setMasked(false)}>
            Oryginał
          </button>
          <button type="button" aria-pressed={masked} onClick={() => setMasked(true)}>
            Jak widzi model
          </button>
        </div>
      </div>
      {masked && (
        <div className="notice b" role="note">
          Tak treść trafia do modelu: dane osobowe są zastąpione znacznikami (np. [OSOBA-1], [PESEL-1]). Po odpowiedzi modelu znaczniki
          wracają do oryginalnych wartości — tylko w pamięci serwera, nic nie jest zapisywane.
          {preview.data && (
            <>
              {" "}
              Zamaskowano:{" "}
              {replacements.length
                ? replacements.map(([k, n]) => `${MASK_LABEL[k] ?? k} ${n}`).join(", ")
                : "nic (brak danych osobowych do ukrycia)"}
              .
            </>
          )}
        </div>
      )}
      {masked && editable && <MaskPeople s={s} preview={preview.data} />}
      {masked && preview.isPending && <p className="muted">Ładowanie…</p>}
      {masked && preview.isError && <p className="error">{preview.error.message}</p>}
      <ol className="fragments">
        {rows?.map((f) => {
          const id = `F-${String(f.seq).padStart(3, "0")}`;
          return (
            <li key={f.id} id={id} className={highlighted === id ? "hl" : undefined}>
              <span className="fid">{id}</span>
              <span className="clock">{f.start_ms != null ? formatClock(f.start_ms) : ""}</span>
              <div className="ftext">
                {f.speaker && <b>{f.speaker}: </b>}
                <InlineMarkdown text={f.text} />
              </div>
            </li>
          );
        })}
      </ol>
    </>
  );
}

type MaskedPreview = components["schemas"]["MaskedPreviewOut"];

/** Osoby do maskowania jako „chipy”: wykryte przez skrypt (stałe) i dopisane ręcznie (Enter dodaje, × usuwa),
 *  z podpowiedziami nazw z treści. Każda zmiana zapisuje się od razu i odświeża podgląd „jak widzi model”. */
function MaskPeople({ s, preview }: { s: SourceData; preview?: MaskedPreview }) {
  const save = useSetMaskPeople(s.id);
  const extra = (s.meta.extra_people as string[] | undefined) ?? [];
  const detected = (preview?.people ?? []).filter((p) => !extra.includes(p));
  const [value, setValue] = useState("");
  const update = (next: string[]) => save.mutate(next);
  const add = (raw: string) => {
    const names = raw
      .split(/[,;\n]/)
      .map((p) => p.trim().replace(/\s+/g, " "))
      .filter((p) => p && !extra.includes(p) && !detected.includes(p));
    if (names.length) update([...extra, ...names]);
    setValue("");
  };
  return (
    <section className="mask-people" aria-label="Osoby do zamaskowania">
      <div className="chips">
        <span className="small muted">Maskowane osoby:</span>
        {detected.map((p) => (
          <span key={p} className="chip" title="Wykryte automatycznie (uczestnicy, mówcy)">
            {p}
          </span>
        ))}
        {extra.map((p) => (
          <span key={p} className="chip brand" title="Dopisane ręcznie">
            {p}
            <button type="button" className="chip-x" aria-label={`Usuń ${p}`} disabled={save.isPending} onClick={() => update(extra.filter((x) => x !== p))}>
              ×
            </button>
          </span>
        ))}
        <input
          type="text"
          aria-label="Dodaj osobę do zamaskowania"
          value={value}
          placeholder="Dopisz imię i nazwisko, Enter"
          onChange={(e) => setValue(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === "Enter" || e.key === ",") {
              e.preventDefault();
              add(value);
            }
          }}
          onBlur={() => value.trim() && add(value)}
        />
      </div>
      {!!preview?.suggestions.length && (
        <div className="chips">
          <span className="small muted">Podpowiedzi z treści:</span>
          {preview.suggestions.map((p) => (
            <button key={p} type="button" className="chip suggest" disabled={save.isPending} onClick={() => add(p)}>
              + {p}
            </button>
          ))}
        </div>
      )}
      {save.isError && <p className="error">{save.error.message}</p>}
    </section>
  );
}

/** Lekki Markdown w treści fragmentu: **pogrubienie** i *kursywa*; wiersze (np. listy) zostają — bez HTML z wejścia. */
function InlineMarkdown({ text }: { text: string }) {
  const parts = text.split(/(\*\*[^*\n]+\*\*|\*[^*\s][^*\n]*\*)/g);
  return (
    <>
      {parts.map((part, i) =>
        part.startsWith("**") && part.endsWith("**") && part.length > 4 ? (
          <b key={i}>{part.slice(2, -2)}</b>
        ) : part.startsWith("*") && part.endsWith("*") && part.length > 2 ? (
          <i key={i}>{part.slice(1, -1)}</i>
        ) : (
          part
        ),
      )}
    </>
  );
}

function ArchiveButton({ s }: { s: SourceData }) {
  const archive = useArchiveSource();
  const me = useMe();
  const navigate = useNavigate();
  const { workspaceId, projectId } = useParams();
  const role = useMyRole(workspaceId);
  if (s.created_by !== me.data?.user.id && role !== "owner") return null;
  return (
    <div className="row" style={{ marginTop: 20 }}>
      <button
        className="btn danger"
        disabled={archive.isPending}
        onClick={async () => {
          const ok = await confirmDialog({
            title: "Wycofać źródło?",
            message: "Źródło zniknie z listy, a ekstrakcji nie da się już uruchomić. Zaakceptowane elementy i historia decyzji zostają.",
            confirmLabel: "Wycofaj",
            danger: true,
          });
          if (ok) archive.mutate(s.id, { onSuccess: () => navigate(`/w/${workspaceId}/p/${projectId}/zrodla`) });
        }}
      >
        Wycofaj źródło
      </button>
      {archive.isError && <p className="error">{archive.error.message}</p>}
    </div>
  );
}
