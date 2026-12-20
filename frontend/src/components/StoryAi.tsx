import { useState } from "react";
import type { Proposal, Schemas } from "../api/client";
import {
  useAiUsage,
  useDraftDecision,
  useStoryAssist,
  useStoryAssistPreview,
  useStoryAssistResult,
  type StoryAiAction,
} from "../api/hooks";
import { ModelChip, SecondaryOffer } from "./AiRouting";
import { FINDING_STATUS_HINT, FINDING_STATUS_LABEL, FINDING_STATUS_TONE, REJECT_REASONS, type FindingStatus } from "../lib/labels";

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
};

const ACTIONS: { action: StoryAiAction; label: string; hint: string }[] = [
  { action: "quality", label: "Oceń storkę (AI)", hint: "Ocena 0–100: skrypt sprawdza formę i język, model — testowalność, słownik, NFR, wartość." },
  { action: "criteria", label: "Uzupełnij kryteria", hint: "Brakujące scenariusze: negatywne, brzegowe i wynikające z powiązanych reguł." },
  { action: "draft", label: "Zredaguj ze szkicu", hint: "Notatka w punktach albo mail → storka w wybranym szablonie." },
];
const KIND: Record<StoryAiAction, Schemas["AiOperationKind"]> = { quality: "story_quality", criteria: "story_criteria", draft: "story_draft" };
const ACTION_LABEL: Record<StoryAiAction, string> = { quality: "Ocena storki", criteria: "Nowe kryteria akceptacji", draft: "Storka ze szkicu" };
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
  onAskQuestion?: (text: string) => Promise<void>;
}) {
  const usage = useAiUsage();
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
        {ACTIONS.map((a) => (
          <div key={a.action} className="ai-action">
            <button
              type="button"
              className="btn sm"
              title={a.hint}
              disabled={(blockedFor(a.action) && !(a.action === "draft" && u?.secondary && !u.secondary.blocked)) || run.isPending}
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
        ))}
      </div>
      {sketchOpen && (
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
      {(run.error || preview.error) && <p className="error small">{(run.error ?? preview.error)?.message}</p>}
      {shown && (
        <div className="ai-preview">
          <div className="row" style={{ justifyContent: "space-between" }}>
            <b className="small">Tak model zobaczy „{ACTIONS.find((a) => a.action === shown.action)?.label}” — bez zapytania</b>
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
      {results.map((r) => (
        <AiResult key={r.id} id={r.id} action={r.action} cached={r.cached} apply={props.apply} onAskQuestion={props.onAskQuestion} onRerun={() => start(r.action, true)} blocked={blocked} />
      ))}
    </section>
  );
}

function AiResult(props: {
  id: string;
  action: StoryAiAction;
  cached: boolean;
  apply: (p: Proposal, text?: string, dryRun?: boolean) => boolean;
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
  const pending = d.proposals.filter((p) => p.status === "pending");

  const accept = async (p: Proposal, text?: string) => {
    setError(null);
    // Najpierw sprawdzenie, potem decyzja na serwerze, na końcu zmiana szkicu — nieudana decyzja nie zostawia w szkicu
    // propozycji, której serwer nie uzna przy zapisie.
    if (!props.apply(p, text, true)) {
      setError("Treść storki zmieniła się od czasu propozycji — nie da się jej przyjąć automatycznie. Wprowadź zmianę ręcznie albo odrzuć.");
      return;
    }
    try {
      await decide.mutateAsync({ id: p.id, decision: text !== undefined ? "edited" : "accepted", text: text ?? null, reason: null });
    } catch (e) {
      setError((e as Error).message);
      return;
    }
    props.apply(p, text);
  };
  const acceptAll = async () => {
    for (const p of pending) await accept(p);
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
          {d.proposals.length === 0 && op.provider !== "skrypt" && <p className="small muted">Brak propozycji zmian.</p>}
          {pending.length > 1 && (
            <button type="button" className="btn sm" style={{ justifySelf: "start" }} onClick={() => void acceptAll()} disabled={decide.isPending}>
              Przyjmij wszystkie ({pending.length})
            </button>
          )}
          {error && <p className="error small">{error}</p>}
          <ul className="ai-proposals">
            {d.proposals.map((p) => (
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
        {c.kind_label && <span className="chip">{c.kind_label.replace("_", " ")}</span>}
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
