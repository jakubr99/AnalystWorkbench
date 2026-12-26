import { Fragment, useEffect, useRef, useState } from "react";
import type { Proposal, Schemas } from "../api/client";
import {
  useAcceptProposal,
  useAiUsage,
  useDraftDecision,
  useRejectProposal,
  useStoryAssist,
  useStoryAssistPreview,
  useStoryAssistResult,
  type StoryAiAction,
} from "../api/hooks";
import { ModelChip, SecondaryOffer } from "./AiRouting";
import { FINDING_STATUS_HINT, FINDING_STATUS_LABEL, FINDING_STATUS_TONE, pluralPl, REJECT_REASONS, type FindingStatus } from "../lib/labels";

/** Zmiana proponowana przez asystenta (payload propozycji `draft_change`, ADR-25). */
export type DraftChange = {
  field: "criterion" | "body" | "title";
  op: "add" | "replace" | "replace_all";
  index: number | null;
  before: string | null;
  after: string;
  title: string;
  finding_status: FindingStatus | null;
  source_refs: string[];
  kind_label: string | null;
  check?: string | null;
  rationale: string;
  warnings: string[];
  edited_after?: string;
};

type Finding = { check: string; severity: string; quote: string; comment: string; by: "skrypt" | "AI" };
type Summary = {
  score?: number;
  status_label?: string;
  findings?: Finding[];
  script_score?: number;
  script_only?: boolean;
  notice?: string;
  missing?: string[];
  warnings?: string[];
  dropped?: number;
  dropped_items?: { title: string; reason: string }[];
  open_points?: string[];
  // iteracja 17 (ADR-33)
  verdict?: "impact" | "no_impact";
  verdict_rationale?: string;
  changed_keys?: string[];
  mode?: "gaps" | "compliance";
  assumptions?: string[];
  scenario_count?: number;
  uncovered_criteria?: number[];
  markdown?: string;
};

/** Pytanie zaproponowane przez asystenta (payload propozycji `new_question`, ADR-33). */
type QuestionChange = {
  question: { text: string; addressees: string[]; priority: string };
  criterion: number | null;
  rationale: string;
  checklist_area: string | null;
  mode: "gaps" | "compliance";
  warnings: string[];
};

const ACTIONS: { action: StoryAiAction; label: string; hint: string }[] = [
  { action: "quality", label: "Oceń storkę (AI)", hint: "Ocena 0–100: skrypt sprawdza formę i język, model — testowalność, słownik, NFR, wartość." },
  { action: "criteria", label: "Uzupełnij kryteria", hint: "Brakujące scenariusze: negatywne, brzegowe i wynikające z powiązanych reguł." },
  { action: "draft", label: "Zredaguj ze szkicu", hint: "Notatka w punktach albo mail → storka w wybranym szablonie." },
  { action: "questions", label: "Zaproponuj pytania (AI)", hint: "Czego storka nie rozstrzyga: pytania do biznesu z adresatami. Trafiają do skrzynki propozycji." },
  { action: "compliance", label: "Obszary do potwierdzenia (AI)", hint: "Pytania do Compliance, Prawnego, Bezpieczeństwa i Ryzyka — bez przesądzania treści przepisów." },
  { action: "scenarios", label: "Scenariusze testowe (AI)", hint: "Scenariusze Zakładając / Gdy / Wtedy z odwołaniem do kryteriów. Raport, storka się nie zmienia." },
];
/** Akcja z banera „Do aktualizacji” — widoczna tylko dla storki, w której zmieniło się coś, od czego zależy. */
const UPDATE_ACTION = {
  action: "rule_update" as StoryAiAction,
  label: "Dostosuj do zmiany (AI)",
  hint: "Porównuje zmianę w powiązanych elementach z treścią i kryteriami storki: proponuje poprawki albo werdykt „bez wpływu”.",
};
/** Akcje, które potrzebują zapisanej storki (pytania trafiają do skrzynki, zmiana wynika z powiązań). */
const NEEDS_SAVED: StoryAiAction[] = ["rule_update", "questions", "compliance"];
const KIND: Record<StoryAiAction, Schemas["AiOperationKind"]> = {
  quality: "story_quality",
  criteria: "story_criteria",
  draft: "story_draft",
  rule_update: "story_rule_update",
  questions: "story_questions",
  compliance: "story_questions",
  scenarios: "story_test_scenarios",
};
const ACTION_LABEL: Record<StoryAiAction, string> = {
  quality: "Ocena storki",
  criteria: "Nowe kryteria akceptacji",
  draft: "Storka ze szkicu",
  rule_update: "Dostosowanie do zmiany",
  questions: "Pytania do storki",
  compliance: "Obszary do potwierdzenia z Compliance i Prawnym",
  scenarios: "Scenariusze testowe",
};
const PRIORITY_LABEL: Record<string, string> = { krytyczny: "krytyczny", wysoki: "wysoki", sredni: "średni", niski: "niski" };
const SEVERITY_TONE: Record<string, string> = { krytyczna: "danger", wysoka: "danger", średnia: "warn", niska: "" };
const SCORE_TONE = (score: number) => (score >= 85 ? "ok" : score >= 50 ? "warn" : "danger");
const requests = (n: number) => (n === 1 ? "zapytanie" : [2, 3, 4].includes(n % 10) && ![12, 13, 14].includes(n % 100) ? "zapytania" : "zapytań");
const time = (iso: string) => new Date(iso).toLocaleTimeString("pl-PL", { hour: "2-digit", minute: "2-digit" });
const plain = (html: string | null) => (html ?? "").replace(/<\/(p|h[1-6]|li)>/g, "\n").replace(/<[^>]+>/g, "").replace(/&amp;/g, "&").trim();

/**
 * Panel „Pomoc AI” w kreatorze storki (iteracja 10). Każde kliknięcie to najwyżej jedno zapytanie do modelu; ten sam
 * szkic zwraca wynik z pamięci. Propozycje przyjmuje się do szkicu — do bazy trafiają dopiero przy „Zapisz”.
 */
export function StoryAiPanel(props: {
  projectId: string;
  draft: Schemas["StoryCheckIn"];
  apply: (p: Proposal, text?: string, dryRun?: boolean) => boolean;
  /** Trwa przyjmowanie propozycji — do tego czasu kreator nie pozwala zapisać storki bez niej. */
  onApplying: (active: boolean) => void;
  onAskQuestion?: (text: string) => Promise<void>;
  /** Storka „Do aktualizacji” — pokazuje „Dostosuj do zmiany (AI)”. */
  needsUpdate?: boolean;
  /** Akcja uruchamiana raz po otwarciu (np. z banera „Do aktualizacji” w panelu storki). */
  autoAction?: StoryAiAction | null;
}) {
  const usage = useAiUsage(props.projectId);
  const run = useStoryAssist(props.projectId);
  const preview = useStoryAssistPreview(props.projectId);
  const [results, setResults] = useState<{ action: StoryAiAction; id: string; cached: boolean }[]>([]);
  const [sketchOpen, setSketchOpen] = useState(false);
  const [sketch, setSketch] = useState("");
  const [people, setPeople] = useState("");
  const [shown, setShown] = useState<{ action: StoryAiAction; text: string; replacements: Record<string, number> } | null>(null);

  const u = usage.data;
  const blocked = !!u?.blocked;
  // Routing (ADR-26): każda akcja ma swój model; wyczerpany limit jednego modelu blokuje tylko jego akcje.
  const route = (a: StoryAiAction) => u?.routes?.find((r) => r.kind === KIND[a]);
  const blockedFor = (a: StoryAiAction) => route(a)?.blocked ?? blocked;
  const modelBlocked = !blocked ? (u?.routes ?? []).filter((r) => r.blocked && r.kind !== "extract_from_source") : [];
  const body = (action: StoryAiAction, force = false, secondary = false): Schemas["StoryAssistIn"] => ({
    ...props.draft,
    sketch: action === "draft" ? sketch : null,
    extra_people: people.split(",").map((p) => p.trim()).filter(Boolean),
    force,
    provider_slot: secondary ? "secondary" : "primary",
  });
  const start = (action: StoryAiAction, force = false, secondary = false) =>
    run.mutate(
      { action, body: body(action, force, secondary) },
      {
        onSuccess: (data) => {
          setShown(null);
          setResults((r) => [{ action, id: data.operation.id, cached: data.cached }, ...r.filter((x) => x.action !== action)]);
        },
      },
    );
  const saved = !!props.draft.artifact_id;
  const actions = props.needsUpdate ? [UPDATE_ACTION, ...ACTIONS] : ACTIONS;
  const autoStarted = useRef(false);
  useEffect(() => {
    if (!props.autoAction || autoStarted.current || !usage.data || !saved) return;
    autoStarted.current = true;
    start(props.autoAction);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [props.autoAction, usage.data, saved]);
  const showInput = (action: StoryAiAction) =>
    preview.mutate(
      { action, body: body(action) },
      { onSuccess: (d) => setShown({ action, text: d.user_message, replacements: d.replacements }) },
    );

  return (
    <section className="assist ai-panel" aria-label="Pomoc AI">
      <h2>
        Pomoc AI{" "}
        {u && (
          <span className={`chip ${blocked ? "danger" : "ai"}`} data-testid="ai-usage">
            {u.limit != null ? `AI dziś: ${u.used} z ${u.limit} ${requests(u.limit)}` : `AI dziś: ${u.used} ${requests(u.used)}`}
          </span>
        )}
        {u?.provider === "simulated" && <span className="chip sim">symulacja</span>}
      </h2>
      {blocked ? (
        <p className="error small" role="alert">
          Limit darmowego AI na dziś wyczerpany, wróci o {u?.resets_at_label}. Podpowiedzi skryptu poniżej działają dalej.
        </p>
      ) : modelBlocked.length > 0 ? (
        <p className="error small" role="alert">
          {[...new Set(modelBlocked.map((r) => r.model))].map((m) => `Limit modelu ${m} na dziś wyczerpany`).join("; ")}, wróci o{" "}
          {u?.resets_at_label}. Pozostałe akcje działają na swoich modelach.
        </p>
      ) : (
        <p className="small muted" style={{ marginTop: 0 }}>
          Jedno kliknięcie = najwyżej jedno zapytanie. Wynik to propozycje — nic nie trafi do storki bez Twojej decyzji.
        </p>
      )}
      {u?.free_plan && (
        <p className="small warn-text">Darmowy plan AI: dostawca może używać danych do trenowania — wpisuj tylko dane fikcyjne.</p>
      )}
      <div className="ai-actions">
        {actions.map((a) => (
          <Fragment key={a.action}>
          <div className="ai-action">
            <button
              type="button"
              className={`btn sm${a.action === "rule_update" ? " pri" : ""}`}
              title={!saved && NEEDS_SAVED.includes(a.action) ? "Najpierw zapisz storkę." : a.hint}
              disabled={
                (blockedFor(a.action) && !(a.action === "draft" && u?.secondary && !u.secondary.blocked)) ||
                run.isPending ||
                (!saved && NEEDS_SAVED.includes(a.action))
              }
              onClick={() => (a.action === "draft" ? setSketchOpen((o) => !o) : start(a.action))}
            >
              {a.label}
            </button>
            {route(a.action)?.model && (
              <span className="small muted" title="Model wybrany dla tej akcji (routing według rodzaju operacji)">
                {route(a.action)?.model} · poziom {route(a.action)?.tier_label}
              </span>
            )}
            {a.action !== "draft" && blockedFor(a.action) && (
              <SecondaryOffer secondary={u?.secondary} what="Storkę" disabled={run.isPending} onConfirm={() => start(a.action, false, true)} />
            )}
            {a.action !== "draft" && (
              <button type="button" className="btn link small" onClick={() => showInput(a.action)} disabled={preview.isPending}>
                Jak widzi model
              </button>
            )}
          </div>
          {a.action === "draft" && sketchOpen && (
        <div className="ai-sketch form">
          <label>
            Szkic storki (notatka w punktach, wklejony mail)
            <textarea rows={6} value={sketch} onChange={(e) => setSketch(e.target.value)} placeholder={"np.\n- klient chce zmienić kwotę na ekranie oferty\n- nowa kwota nie może przekroczyć limitu z R-01"} />
          </label>
          <label>
            Dodatkowe osoby do zamaskowania (po przecinku)
            <input type="text" value={people} onChange={(e) => setPeople(e.target.value)} placeholder="np. Jan Kowalski, Anna Nowak" />
          </label>
          <div className="row" style={{ gap: 8 }}>
            <button type="button" className="btn sm pri" disabled={blockedFor("draft") || run.isPending || !sketch.trim()} onClick={() => start("draft")}>
              Zredaguj storkę
            </button>
            {blockedFor("draft") && (
              <SecondaryOffer secondary={u?.secondary} what="Szkic" disabled={run.isPending || !sketch.trim()} onConfirm={() => start("draft", false, true)} />
            )}
            <button type="button" className="btn link small" disabled={!sketch.trim() || preview.isPending} onClick={() => showInput("draft")}>
              Jak widzi model
            </button>
          </div>
        </div>
      )}
          {/* Wynik i podgląd tuż pod klikniętym przyciskiem (usprawnienie z przeklikania 0.19.1), nie pod całą listą. */}
          {run.isPending && run.variables?.action === a.action && (
            <p className="small muted ai-working" role="status">
              Pracuję nad „{a.label}”…
            </p>
          )}
            {shown?.action === a.action && (
              <div className="ai-preview">
                <div className="row" style={{ justifyContent: "space-between" }}>
                  <b className="small">Tak model zobaczy „{actions.find((a) => a.action === shown.action)?.label}” — bez zapytania</b>
                  <button type="button" className="btn link small" onClick={() => setShown(null)}>
                    Zamknij
                  </button>
                </div>
                <p className="small muted" style={{ margin: "4px 0" }}>
                  Zamaskowano:{" "}
                  {Object.keys(shown.replacements).length
                    ? Object.entries(shown.replacements).map(([k, n]) => `${k} × ${n}`).join(", ")
                    : "nic (brak danych osobowych)"}
                </p>
                <pre data-testid="ai-preview">{shown.text}</pre>
              </div>
      )}
          {results
            .filter((r) => r.action === a.action)
            .map((r) => (
              <AiResult key={r.id} id={r.id} action={r.action} cached={r.cached} apply={props.apply} onApplying={props.onApplying} onAskQuestion={props.onAskQuestion} onRerun={() => start(r.action, true)} blocked={blocked} />
            ))}
          </Fragment>
        ))}
      </div>
      {(run.error || preview.error) && <p className="error small">{(run.error ?? preview.error)?.message}</p>}
    </section>
  );
}

function AiResult(props: {
  id: string;
  action: StoryAiAction;
  cached: boolean;
  apply: (p: Proposal, text?: string, dryRun?: boolean) => boolean;
  /** Trwa przyjmowanie propozycji — do tego czasu kreator nie pozwala zapisać storki bez niej. */
  onApplying: (active: boolean) => void;
  onAskQuestion?: (text: string) => Promise<void>;
  onRerun: () => void;
  blocked: boolean;
}) {
  const result = useStoryAssistResult(props.id);
  const decide = useDraftDecision();
  const [error, setError] = useState<string | null>(null);
  const d = result.data;
  if (!d) return <p className="small muted">Ładowanie wyniku…</p>;
  const op = d.operation;
  const s = op.result_summary as Summary;
  const questions = d.proposals.filter((p) => p.kind === "new_question");
  const changes = d.proposals.filter((p) => p.kind !== "new_question");
  const pending = changes.filter((p) => p.status === "pending");

  const accept = async (p: Proposal, text?: string) => {
    setError(null);
    // Najpierw sprawdzenie, potem decyzja na serwerze, na końcu zmiana szkicu — nieudana decyzja nie zostawia w szkicu
    // propozycji, której serwer nie uzna przy zapisie.
    if (!props.apply(p, text, true)) {
      setError("Treść storki zmieniła się od czasu propozycji — nie da się jej przyjąć automatycznie. Wprowadź zmianę ręcznie albo odrzuć.");
      return;
    }
    props.onApplying(true);
    try {
      await decide.mutateAsync({ id: p.id, decision: text !== undefined ? "edited" : "accepted", text: text ?? null, reason: null });
      props.apply(p, text);
    } catch (e) {
      setError((e as Error).message);
    } finally {
      props.onApplying(false);
    }
  };
  const acceptAll = async () => {
    props.onApplying(true);
    try {
      for (const p of pending) await accept(p);
    } finally {
      props.onApplying(false);
    }
  };

  return (
    <div className="ai-result" data-testid={`ai-result-${props.action}`}>
      <h3>
        {ACTION_LABEL[props.action]}
        {op.provider === "skrypt" ? <span className="chip">skrypt</span> : <span className="chip ai">AI</span>}
        <ModelChip op={op} />
      </h3>
      {(op.status === "queued" || op.status === "running") && (
        <p className="small muted" role="status">
          Model pracuje… (na darmowym planie bywa to kilkadziesiąt sekund)
        </p>
      )}
      {op.status === "failed" && <p className="error small">{op.error}</p>}
      {op.status === "succeeded" && (
        <>
          {props.cached && (
            <p className="small muted ai-cached">
              Wynik z {time(op.finished_at ?? op.created_at)} — treść się nie zmieniła, bez nowego zapytania.{" "}
              <button type="button" className="btn link small" onClick={props.onRerun} disabled={props.blocked}>
                Uruchom ponownie
              </button>
            </p>
          )}
          {s.notice && <p className="small warn-text">{s.notice}</p>}
          {s.score !== undefined && (
            <div className="ai-score">
              <span className={`score ${SCORE_TONE(s.score)}`} data-testid="ai-score">
                {s.score}/100
              </span>
              <span>
                <b>{s.status_label}</b>
                {s.script_score !== undefined && s.script_score !== s.score && (
                  <span className="small muted"> · sam skrypt: {s.script_score}</span>
                )}
              </span>
            </div>
          )}
          {s.findings && s.findings.length > 0 && (
            <ul className="hints" aria-label="Uwagi oceny">
              {s.findings.map((f, n) => (
                <li key={n}>
                  <span>
                    <b>{f.check}</b> <span className={`chip ${SEVERITY_TONE[f.severity] ?? ""}`}>{f.severity}</span>{" "}
                    <span className={`chip ${f.by === "AI" ? "ai" : ""}`}>{f.by}</span> {f.comment}
                  </span>
                  {f.quote && f.quote !== "brak" && <q className="small muted">{f.quote}</q>}
                </li>
              ))}
            </ul>
          )}
          {s.missing && s.missing.length > 0 && (
            <>
              <p className="small" style={{ marginBottom: 2 }}>
                <b>Czego szkic nie mówi</b> (do uzupełnienia):
              </p>
              <ul className="small" style={{ marginTop: 0 }}>
                {s.missing.map((m, n) => (
                  <li key={n}>{m}</li>
                ))}
              </ul>
            </>
          )}
          {(s.warnings ?? []).map((w, n) => (
            <p key={n} className="small warn-text">
              {w}
            </p>
          ))}
          {!!s.dropped && (
            <details className="small muted">
              <summary>Walidacja odrzuciła {s.dropped} {s.dropped === 1 ? "punkt" : "punkty"} modelu</summary>
              <ul>
                {(s.dropped_items ?? []).map((x, n) => (
                  <li key={n}>
                    {x.title} — {x.reason}
                  </li>
                ))}
              </ul>
            </details>
          )}
          {s.verdict && (
            <p className={`small ${s.verdict === "no_impact" ? "ok-text" : "warn-text"}`} data-testid="ai-verdict">
              <b>{s.verdict === "no_impact" ? "Bez wpływu na storkę." : "Zmiana dotyczy storki."}</b>{" "}
              {s.changed_keys && s.changed_keys.length > 0 && <>Zmienione: {s.changed_keys.join(", ")}. </>}
              {s.verdict_rationale}
            </p>
          )}
          {s.markdown !== undefined && <ScenariosReport s={s} />}
          {questions.length > 0 && (
            <p className="small muted" style={{ marginBottom: 0 }}>
              Pytania czekają też w skrzynce propozycji projektu. Dodane trafiają do zakładki „Pytania” storki.
            </p>
          )}
          {(s.assumptions ?? []).length > 0 && (
            <details className="small">
              <summary>Założenia modelu ({s.assumptions!.length})</summary>
              <ul>
                {s.assumptions!.map((x, n) => (
                  <li key={n}>{x}</li>
                ))}
              </ul>
            </details>
          )}
          {d.proposals.length === 0 && op.provider !== "skrypt" && s.markdown === undefined && s.verdict !== "no_impact" && (
            <p className="small muted">Brak propozycji{props.action === "questions" || props.action === "compliance" ? " pytań" : " zmian"}.</p>
          )}
          {pending.length > 1 && (
            <button type="button" className="btn sm" style={{ justifySelf: "start" }} onClick={() => void acceptAll()} disabled={decide.isPending}>
              Przyjmij wszystkie ({pending.length})
            </button>
          )}
          {error && <p className="error small">{error}</p>}
          {questions.length > 0 && (
            <ul className="ai-proposals">
              {questions.map((p) => (
                <QuestionCard key={p.id} p={p} />
              ))}
            </ul>
          )}
          <ul className="ai-proposals">
            {changes.map((p) => (
              <ChangeCard
                key={p.id}
                p={p}
                busy={decide.isPending}
                onAccept={(text) => void accept(p, text)}
                onReject={(reason) => decide.mutate({ id: p.id, decision: "rejected", text: null, reason })}
                onAskQuestion={props.onAskQuestion}
              />
            ))}
          </ul>
        </>
      )}
    </div>
  );
}

const CHANGE_LABEL = (c: DraftChange) =>
  c.field === "title"
    ? "Tytuł"
    : c.field === "body"
      ? c.op === "replace_all"
        ? "Treść storki"
        : "Fragment treści"
      : c.op === "add"
        ? "Nowe kryterium"
        : `Kryterium ${(c.index ?? 0) + 1}`;

function ChangeCard(props: {
  p: Proposal;
  busy: boolean;
  onAccept: (text?: string) => void;
  onReject: (reason: string | null) => void;
  onAskQuestion?: (text: string) => Promise<void>;
}) {
  const { p } = props;
  const c = p.payload as unknown as DraftChange;
  const [mode, setMode] = useState<"view" | "edit" | "reject">("view");
  const [text, setText] = useState(c.after);
  const [reason, setReason] = useState("");
  const [asked, setAsked] = useState(false);
  const lowConfidence = (p.confidence ?? 1) < 0.5;
  const [open, setOpen] = useState(!lowConfidence);
  const decided = p.status !== "pending";
  const shownAfter = c.edited_after ?? c.after;
  const html = c.field === "body" && c.op === "replace_all";

  return (
    <li className={`ai-change ${decided ? `decided ${p.status}` : ""}`} data-testid="ai-change">
      <div className="row" style={{ gap: 6, flexWrap: "wrap" }}>
        <b>{CHANGE_LABEL(c)}</b>
        {c.kind_label && <span className="chip">{c.kind_label.replace("z_reguly", "z reguły").replace("_", " ")}</span>}
        {c.finding_status && (
          <span className={`chip ${FINDING_STATUS_TONE[c.finding_status]}`} title={FINDING_STATUS_HINT[c.finding_status]}>
            {FINDING_STATUS_LABEL[c.finding_status]}
            {c.source_refs.length > 0 ? ` · wynika z ${c.source_refs.join(", ")}` : c.finding_status === "assumption" ? " · do potwierdzenia z biznesem" : ""}
          </span>
        )}
        {c.check && <span className="chip">{c.check}</span>}
        {p.confidence != null && (
          <span className={`chip ${lowConfidence ? "warn" : ""}`} title="Jak bardzo model i skrypt ufają, że propozycja jest poprawna">
            pewność {Math.round(p.confidence * 100)}%
          </span>
        )}
        {decided && (
          <span className={`chip ${p.status === "rejected" ? "" : "ok"}`}>
            {p.status === "rejected" ? "odrzucona" : p.status === "edited" ? "przyjęta z poprawką" : "przyjęta do szkicu"}
          </span>
        )}
        {lowConfidence && !decided && (
          <button type="button" className="btn link small" onClick={() => setOpen((o) => !o)}>
            {open ? "Zwiń" : "Pokaż (niska pewność)"}
          </button>
        )}
      </div>
      {open && !decided && (
        <>
          {c.before && (
            <del className="diff-before" aria-label="Było">
              {html ? plain(c.before) : c.before}
            </del>
          )}
          <ins className="diff-after" aria-label="Jest">
            {html ? plain(c.after) : c.after}
          </ins>
          {c.rationale && <span className="small muted">{c.rationale}</span>}
          {c.warnings.map((w, n) => (
            <span key={n} className="small warn-text">
              {w}
            </span>
          ))}
          {mode === "view" && (
            <div className="row" style={{ gap: 6 }}>
              <button type="button" className="btn sm pri" disabled={props.busy} onClick={() => props.onAccept()}>
                Przyjmij
              </button>
              <button type="button" className="btn sm" onClick={() => setMode("edit")}>
                Popraw
              </button>
              <button type="button" className="btn sm" onClick={() => setMode("reject")}>
                Odrzuć
              </button>
            </div>
          )}
          {mode === "edit" && (
            <div className="form">
              <textarea aria-label="Poprawiona treść" rows={html ? 8 : 3} value={text} onChange={(e) => setText(e.target.value)} />
              <div className="row" style={{ gap: 6 }}>
                <button type="button" className="btn sm pri" disabled={!text.trim() || props.busy} onClick={() => props.onAccept(text.trim())}>
                  Przyjmij poprawione
                </button>
                <button type="button" className="btn sm" onClick={() => setMode("view")}>
                  Anuluj
                </button>
              </div>
            </div>
          )}
          {mode === "reject" && (
            <div className="row" style={{ gap: 6, flexWrap: "wrap" }}>
              <select aria-label="Powód odrzucenia" value={reason} onChange={(e) => setReason(e.target.value)}>
                <option value="">— powód (opcjonalnie) —</option>
                {[...REJECT_REASONS, "założenie bez potwierdzenia"].map((r) => (
                  <option key={r} value={r}>
                    {r}
                  </option>
                ))}
              </select>
              <button type="button" className="btn sm danger" disabled={props.busy} onClick={() => props.onReject(reason || null)}>
                Odrzuć propozycję
              </button>
              <button type="button" className="btn sm" onClick={() => setMode("view")}>
                Anuluj
              </button>
            </div>
          )}
        </>
      )}
      {decided && p.status !== "rejected" && <span className="small">{html ? plain(shownAfter).slice(0, 160) : shownAfter}</span>}
      {decided && p.status === "rejected" && p.decision_note && <span className="small muted">Powód: {p.decision_note}</span>}
      {decided && p.status !== "rejected" && c.finding_status === "assumption" && props.onAskQuestion && (
        asked ? (
          <span className="small ok-text">Dodano pytanie do biznesu.</span>
        ) : (
          <button
            type="button"
            className="btn sm"
            onClick={async () => {
              await props.onAskQuestion!(`Czy potwierdzacie kryterium akceptacji: „${shownAfter}”?`);
              setAsked(true);
            }}
          >
            Zapytaj biznes o potwierdzenie
          </button>
        )
      )}
    </li>
  );
}

/** Scenariusze testowe (ADR-33): raport do skopiowania — storka i jej wersje się nie zmieniają. */
function ScenariosReport({ s }: { s: Summary }) {
  const [copied, setCopied] = useState(false);
  const uncovered = s.uncovered_criteria ?? [];
  return (
    <div className="ai-scenarios" data-testid="ai-scenarios">
      <p className="small" style={{ margin: "4px 0" }}>
        <b>{s.scenario_count ?? 0}</b> {pluralPl(s.scenario_count ?? 0, "scenariusz", "scenariusze", "scenariuszy")}
        {uncovered.length === 0 ? " — każde kryterium ma co najmniej jeden." : ""} Raport nie zmienia storki — skopiuj go do narzędzia testów.
      </p>
      <pre className="ai-report">{s.markdown}</pre>
      <div className="row" style={{ gap: 6 }}>
        <button
          type="button"
          className="btn sm"
          onClick={() => void navigator.clipboard?.writeText(s.markdown ?? "").then(() => setCopied(true), () => setCopied(false))}
        >
          Kopiuj raport
        </button>
        <button
          type="button"
          className="btn sm"
          onClick={() => {
            const url = URL.createObjectURL(new Blob([s.markdown ?? ""], { type: "text/markdown;charset=utf-8" }));
            const a = document.createElement("a");
            a.href = url;
            a.download = `${(s.markdown ?? "").match(/— ([A-Z]+-\d+)/)?.[1] ?? "storka"}-scenariusze-testowe.md`;
            a.click();
            URL.revokeObjectURL(url);
          }}
        >
          Pobierz .md
        </button>
        {copied && <span className="small ok-text">Skopiowano.</span>}
      </div>
      {(s.open_points ?? []).length > 0 && (
        <>
          <p className="small" style={{ marginBottom: 2 }}>
            <b>Do ustalenia przed testami:</b>
          </p>
          <ul className="small" style={{ marginTop: 0 }}>
            {s.open_points!.map((x, n) => (
              <li key={n}>{x}</li>
            ))}
          </ul>
        </>
      )}
    </div>
  );
}

/** Pytanie z asystenta: „Dodaj do pytań” przyjmuje propozycję ze skrzynki (powstaje pytanie przy storce). */
function QuestionCard({ p }: { p: Proposal }) {
  const c = p.payload as unknown as QuestionChange;
  const accept = useAcceptProposal();
  const reject = useRejectProposal();
  const [error, setError] = useState<string | null>(null);
  const decided = p.status !== "pending";
  const busy = accept.isPending || reject.isPending;
  const fail = (e: Error) => setError(e.message);
  return (
    <li className={`ai-change ${decided ? `decided ${p.status}` : ""}`} data-testid="ai-question">
      <div className="row" style={{ gap: 6, flexWrap: "wrap" }}>
        <b>Pytanie</b>
        {c.question.addressees.map((a) => (
          <span key={a} className="chip">
            {a}
          </span>
        ))}
        <span className="chip">priorytet {PRIORITY_LABEL[c.question.priority] ?? c.question.priority}</span>
        {c.criterion && <span className="chip">kryterium {c.criterion}</span>}
        {c.checklist_area && <span className="chip">{c.checklist_area}</span>}
        {decided && <span className={`chip ${p.status === "rejected" ? "" : "ok"}`}>{p.status === "rejected" ? "odrzucone" : "dodane do pytań"}</span>}
      </div>
      <span>{c.question.text}</span>
      {!decided && c.rationale && <span className="small muted">{c.rationale}</span>}
      {!decided &&
        c.warnings.map((w, n) => (
          <span key={n} className="small warn-text">
            {w}
          </span>
        ))}
      {!decided && (
        <div className="row" style={{ gap: 6 }}>
          <button type="button" className="btn sm pri" disabled={busy} onClick={() => accept.mutate({ id: p.id }, { onError: fail })}>
            Dodaj do pytań
          </button>
          <button type="button" className="btn sm" disabled={busy} onClick={() => reject.mutate({ id: p.id, reason: null }, { onError: fail })}>
            Odrzuć
          </button>
        </div>
      )}
      {error && <span className="error small">{error}</span>}
    </li>
  );
}
