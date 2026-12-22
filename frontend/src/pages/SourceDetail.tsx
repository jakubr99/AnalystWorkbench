import { useEffect, useState } from "react";
import { Link, useLocation, useNavigate, useParams } from "react-router-dom";
import { api, unwrap, type AiOperation, type SourceDetail as SourceData } from "../api/client";
import type { components } from "../api/schema";
import { useAiOperation, useAiStatus, useAiUsage, useArchiveSource, useExtractionEstimate, useMaskedPreview, useMe, useSetMaskPeople, useSource, useStartExtraction } from "../api/hooks";
import { ModelChip, SecondaryOffer } from "../components/AiRouting";
import { confirmDialog } from "../components/ConfirmDialog";
import { FindingChip, ProposalList } from "../components/Proposals";
import {
  AI_OPERATION_KIND_LABEL,
  AI_OPERATION_STATUS_LABEL,
  canEdit,
  FINDING_STATUS_LABEL,
  type FindingStatus,
  formatClock,
  formatCost,
  formatDate,
  formatTokens,
  pluralPl,
  SOURCE_KIND_LABEL,
} from "../lib/labels";
import { useMyRole } from "../lib/context";
import { SourceState } from "./Sources";

const MASK_LABEL: Record<string, string> = {
  OSOBA: "osoby",
  PESEL: "PESEL",
  TELEFON: "telefony",
  EMAIL: "e-maile",
  NRB: "numery rachunków",
  DOWOD: "dowody osobiste",
  DANE: "wartości wskazane ręcznie",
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
  const usage = useAiUsage(s.project_id);
  // Routing (ADR-26): ekstrakcja ma swój model i limit; po jego wyczerpaniu — zapasowy dostawca za zgodą analityka.
  const route = usage.data?.routes?.find((r) => r.kind === "extract_from_source");
  const quotaBlocked = route?.blocked ?? usage.data?.blocked ?? false;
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
    start.mutate({ confirm });
  };
  // Zapasowy dostawca (ADR-26): zgoda na dostawcę już padła; koszt potwierdza się osobno, jeśli jego plan jest płatny.
  const runSecondary = async () => {
    const e = await unwrap(
      api.GET("/api/v1/sources/{source_id}/estimate", { params: { path: { source_id: s.id }, query: { provider_slot: "secondary" } } }),
    ).catch(() => null);
    // bez szacunku (np. błąd konfiguracji) — serwer sam odpowie komunikatem po polsku
    if (!e) return start.mutate({ confirm: false, secondary: true });
    if (e.needs_confirmation) {
      const ok = await confirmDialog({
        title: "Uruchomić ekstrakcję u zapasowego dostawcy?",
        message: `Źródło ma około ${formatTokens(e.estimated_input_tokens)} tokenów. Szacowany koszt: ${formatCost(e.estimated_cost)} (${e.model ?? e.provider}).`,
        confirmLabel: "Uruchom",
      });
      if (!ok) return;
    }
    start.mutate({ confirm: e.needs_confirmation, secondary: true });
  };
  return (
    <section className="panel extraction" aria-label="Ekstrakcja AI">
      <div className="row" style={{ justifyContent: "space-between", alignItems: "flex-start" }}>
        <div>
          <h2 style={{ margin: 0 }}>Propozycje AI z tego źródła</h2>
          <p className="small muted" style={{ margin: "4px 0 0" }}>
            {usage.data?.provider === "simulated" ? "AI: tryb symulacji" : (ai.data?.mode_label ?? "AI")} · skill ba-transcript-extract
            {estimate.data && (
              <>
                {" "}
                · <EstimateText e={estimate.data} />
              </>
            )}
          </p>
        </div>
        <button
          className="btn pri"
          disabled={!!active || start.isPending || !!estimate.data?.too_long || quotaBlocked}
          onClick={() => void run()}
        >
          {active ? "Ekstrakcja trwa…" : last ? "Uruchom ponownie" : "Wyodrębnij propozycje"}
        </button>
      </div>
      {route?.model && (
        <p className="small muted" style={{ margin: "4px 0 0" }} data-testid="extraction-route">
          Model ekstrakcji: {route.model} · poziom {route.tier_label}
          {route.limit != null && ` · dziś ${route.used} z ${route.limit} zapytań`}
        </p>
      )}
      {quotaBlocked && !active && (
        <div className="notice row" role="alert" style={{ gap: 8, alignItems: "center", flexWrap: "wrap" }}>
          <span>
            {usage.data?.blocked ? "Limit darmowego AI na dziś wyczerpany" : `Limit modelu ${route?.model} na dziś wyczerpany`}, wróci o{" "}
            {usage.data?.resets_at_label}.
          </span>
          <SecondaryOffer
            secondary={usage.data?.secondary}
            what="Treść źródła (po zamaskowaniu)"
            disabled={start.isPending || !!estimate.data?.too_long}
            onConfirm={() => void runSecondary()}
          />
        </div>
      )}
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

/** Wpis przebiegu ustaleń (ADR-24): stanowisko w sprawie w chwili rozmowy; `final` — obowiązuje na koniec spotkania. */
type DecisionEntry = {
  topic: string;
  statement: string;
  status: FindingStatus;
  final: boolean;
  seq: number;
  quote: string;
  speaker?: string | null;
  start_ms?: number | null;
};

/** Ocena wyniku na zestawie testowym (skrypt backend/app/ai/evaluate.py). */
type Evaluation = {
  zrodlo: string;
  wynik: number | null;
  spelnione: number;
  wszystkie: number;
  miary: Record<string, string | number | Record<string, number>>;
  niespelnione: { sekcja: string; id: string; opis: string }[];
};

type Summary = {
  decision_log?: DecisionEntry[];
  by_status?: Partial<Record<FindingStatus, number>>;
  criteria_dropped?: number;
  converted?: number;
  evaluation?: Evaluation;
  proposed?: number;
  dropped?: number;
  dropped_items?: { ref: string; title: string; reason: string }[];
  not_extracted?: string[];
  assumptions?: string[];
  open_uncovered?: { seq: number; text: string }[];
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
            {!!sum.criteria_dropped && `, ${sum.criteria_dropped} ${pluralPl(sum.criteria_dropped, "kryterium", "kryteria", "kryteriów")} bez cytatu usunięte`}
            {!!sum.converted && `, ${sum.converted} niepotwierdzone reguły zamienione na pytania`}
          </>
        )}
      </p>
      {op.status === "succeeded" && sum.by_status && Object.keys(sum.by_status).length > 0 && (
        <p className="small" style={{ margin: "4px 0 0" }} aria-label="Propozycje według statusu ustalenia">
          Status ustaleń:{" "}
          {(Object.entries(sum.by_status) as [FindingStatus, number][]).map(([k, n], i) => (
            <span key={k}>
              {i > 0 && " · "}
              {FINDING_STATUS_LABEL[k]} {n}
            </span>
          ))}
        </p>
      )}
      {op.status === "failed" && op.error && <p className="error" style={{ margin: "4px 0 0" }}>{op.error}</p>}
      {(op.status === "succeeded" || (op.status === "failed" && tokens > 0)) && (
        <p className="small muted" style={{ margin: "4px 0 0" }}>
          <ModelChip op={op} /> zużycie wg dostawcy: wejście {formatTokens(op.input_tokens ?? 0)}, wyjście z rozumowaniem{" "}
          {formatTokens(op.output_tokens ?? 0)}, razem {formatTokens(tokens)} tokenów
          {sum?.retries ? ` (${sum.retries + 1} zapytania)` : ""}
          {op.cache_read_tokens ? ` (z pamięci podręcznej: ${formatTokens(op.cache_read_tokens)})` : ""} · {formatCost(op.cost)}
          {op.latency_ms != null && ` · ${(op.latency_ms / 1000).toFixed(1)} s`}
          {op.finished_at && ` · ${formatDate(op.finished_at)}`}
        </p>
      )}
      {sum.evaluation && <EvaluationResult e={sum.evaluation} />}
      {!!sum.decision_log?.length && <DecisionLog log={sum.decision_log} sourceId={op.source_id} />}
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
      {!!sum.open_uncovered?.length && <OpenUncovered items={sum.open_uncovered} sourceId={op.source_id} />}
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

/** Możliwe pominięte sprawy otwarte: fragmenty, w których ktoś zostawił sprawę otwartą, a żadna propozycja ich nie
 * cytuje (wyszukuje skrypt, bez modelu). Podpowiedź do przejrzenia — może brakować pytania do biznesu. */
function OpenUncovered({ items, sourceId }: { items: { seq: number; text: string }[]; sourceId: string | null }) {
  const { workspaceId, projectId } = useParams();
  return (
    <details className="small open-uncovered">
      <summary>Możliwe pominięte sprawy otwarte ({items.length})</summary>
      <p className="muted" style={{ margin: "4px 0" }}>
        W tych wypowiedziach ktoś zostawił sprawę otwartą, a żadna propozycja ich nie cytuje. Sprawdź, czy nie brakuje pytania do biznesu.
      </p>
      <ul aria-label="Możliwe pominięte sprawy otwarte">
        {items.map((x) => {
          const fid = `F-${String(x.seq).padStart(3, "0")}`;
          return (
            <li key={x.seq}>
              {sourceId && workspaceId && projectId ? (
                <Link to={`/w/${workspaceId}/p/${projectId}/zrodla/${sourceId}#${fid}`}>{fid}</Link>
              ) : (
                fid
              )}{" "}
              „{x.text}”
            </li>
          );
        })}
      </ul>
    </details>
  );
}

/** Przebieg ustaleń: sprawy w kolejności z rozmowy, z historią zmienianych stanowisk (wcześniejsze są wyszarzone). */
function DecisionLog({ log, sourceId }: { log: DecisionEntry[]; sourceId: string | null }) {
  const { workspaceId, projectId } = useParams();
  const topics: [string, DecisionEntry[]][] = [];
  for (const e of log) {
    const found = topics.find(([t]) => t === e.topic);
    if (found) found[1].push(e);
    else topics.push([e.topic, [e]]);
  }
  const changed = topics.filter(([, es]) => es.length > 1).length;
  return (
    <details className="small decision-log">
      <summary>
        Przebieg ustaleń ({topics.length} {pluralPl(topics.length, "sprawa", "sprawy", "spraw")}
        {changed > 0 && `, w ${changed} stanowisko zmieniało się w trakcie`})
      </summary>
      <ol aria-label="Przebieg ustaleń">
        {topics.map(([topic, entries]) => (
          <li key={topic}>
            <b>{topic}</b>
            <ul>
              {entries.map((e, i) => {
                const fid = `F-${String(e.seq).padStart(3, "0")}`;
                return (
                  <li key={i} className={e.final ? "dl-final" : "dl-earlier"}>
                    <FindingChip status={e.status} /> {e.statement}
                    {!e.final && <span className="muted"> (wcześniejsze stanowisko)</span>}
                    <span className="muted">
                      {" "}
                      — {e.start_ms != null && `${formatClock(e.start_ms)} `}
                      {e.speaker && `${e.speaker}, `}„{e.quote}” ·{" "}
                      {sourceId && workspaceId && projectId ? (
                        <Link to={`/w/${workspaceId}/p/${projectId}/zrodla/${sourceId}#${fid}`}>{fid}</Link>
                      ) : (
                        fid
                      )}
                    </span>
                  </li>
                );
              })}
            </ul>
          </li>
        ))}
      </ol>
    </details>
  );
}

const EVAL_LABEL: Record<string, string> = {
  trafne_decyzje: "Trafne decyzje",
  wymyslone_wymagania: "Wymyślone wymagania",
  zachowane_ograniczenia: "Zachowane ograniczenia",
  wymagane_elementy: "Wymagane elementy",
  duplikaty: "Duplikaty zamiast aktualizacji",
  kryteria_bez_cytatu: "Kryteria bez cytatu",
  storki_ponad_limit: "Storki ponad limit kryteriów",
};

/** Ocena wyniku modelu na zestawie testowym — tylko dla transkryptów z zestawu (ten sam skrót treści). */
function EvaluationResult({ e }: { e: Evaluation }) {
  const pct = Math.round((e.wynik ?? 0) * 100);
  return (
    <details className="small eval-result" open>
      <summary>
        <b>
          Ocena na zestawie testowym: {e.spelnione}/{e.wszystkie} ({pct}%)
        </b>{" "}
        <span className="muted">— wynik modelu przed walidacją, porównany z oczekiwaniami z analizy eksperckiej</span>
      </summary>
      <div className="eval-metrics">
        {Object.entries(EVAL_LABEL).map(([k, label]) => (
          <span key={k} className="chip">
            {label}: {String(e.miary[k] ?? "—")}
          </span>
        ))}
      </div>
      {e.niespelnione.length > 0 && (
        <ul aria-label="Niespełnione oczekiwania">
          {e.niespelnione.map((n) => (
            <li key={n.id}>
              <b>{n.id}</b> {n.opis}
            </li>
          ))}
        </ul>
      )}
    </details>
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
          Tak treść trafia do modelu: dane osobowe są zastąpione znacznikami (np. [OSOBA-1], [PESEL-1], [DANE-1]). Po odpowiedzi modelu znaczniki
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
  const terms = (s.meta.extra_terms as string[] | undefined) ?? [];
  const [value, setValue] = useState("");
  const [termValue, setTermValue] = useState("");
  const update = (next: string[]) => save.mutate({ people: next, terms });
  const updateTerms = (next: string[]) => save.mutate({ people: extra, terms: next });
  const split = (raw: string) => raw.split(/[,;\n]/).map((p) => p.trim().replace(/\s+/g, " ")).filter(Boolean);
  const add = (raw: string) => {
    const names = split(raw).filter((p) => !extra.includes(p) && !detected.includes(p));
    if (names.length) update([...extra, ...names]);
    setValue("");
  };
  const addTerm = (raw: string) => {
    const next = split(raw).filter((p) => !terms.includes(p));
    if (next.length) updateTerms([...terms, ...next]);
    setTermValue("");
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
          placeholder="Dopisz imię i nazwisko osoby, Enter"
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
      <div className="chips">
        <span className="small muted">Inne zamaskowane wartości:</span>
        {terms.map((t) => (
          <span key={t} className="chip brand" title="Wskazana ręcznie — każde wystąpienie zamienia się na [DANE-n]">
            {t}
            <button type="button" className="chip-x" aria-label={`Usuń ${t}`} disabled={save.isPending} onClick={() => updateTerms(terms.filter((x) => x !== t))}>
              ×
            </button>
          </span>
        ))}
        <input
          type="text"
          aria-label="Dodaj dowolną wartość do zamaskowania"
          value={termValue}
          placeholder="Dowolna wartość (firma, projekt, numer), Enter"
          onChange={(e) => setTermValue(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === "Enter" || e.key === ",") {
              e.preventDefault();
              addTerm(termValue);
            }
          }}
          onBlur={() => termValue.trim() && addTerm(termValue)}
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
