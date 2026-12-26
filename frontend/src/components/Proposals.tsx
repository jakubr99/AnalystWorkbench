import { useEffect, useMemo, useState } from "react";
import { Link, useParams } from "react-router-dom";
import type { Proposal, Schemas } from "../api/client";
import {
  useAcceptProposal,
  useArtifacts,
  useDecideProposals,
  useKeepAwb,
  useMissingDecision,
  useProcesses,
  useProposals,
  useArtifactIntegrations,
  useProvenance,
  useRejectProposal,
  useAiActionResult,
  useSuggestSteps,
  type ProposalQuery,
} from "../api/hooks";
import { wordDiff } from "../lib/diff";
import {
  formatClock,
  formatCost,
  formatTokens,
  SOURCE_KIND_LABEL,
  formatDate,
  FINDING_STATUS_HINT,
  FINDING_STATUS_LABEL,
  FINDING_STATUS_TONE,
  type FindingStatus,
  pluralPl,
  PROPOSAL_KIND_LABEL,
  PROPOSAL_STATUS_LABEL,
  PROPOSAL_STATUS_TONE,
  REJECT_REASONS,
  TYPE_LABEL,
  SYSTEM_GENITIVE,
  SYSTEM_LABEL,
  SYSTEM_LOCATIVE,
} from "../lib/labels";
import { useOpenArtifact } from "../lib/navigation";
import { confirmDiscard } from "../lib/unsaved";
import { TypePill } from "./Avatar";
import { confirmDialog } from "./ConfirmDialog";
import { DiffRows } from "./Integrations";

type Question = { text?: string; addressees?: string[]; priority?: string };
/** Kryterium z cytatem (ADR-24); `replaces` — zastępowane kryterium celu aktualizacji. */
type Evidence = { text: string; seq: number; quote: string; replaces?: string | null };
type Payload = {
  title?: string;
  body?: string | null;
  acceptance_criteria?: string[];
  rationale?: string;
  question?: Question;
  similar_to?: { id: string; key: string; title: string };
  finding_status?: FindingStatus;
  criteria_evidence?: Evidence[];
  criteria_removed?: Evidence[];
  criteria_dropped?: { text: string; reason: string }[];
  warnings?: string[];
  converted_from?: { artifact_type?: string | null; status?: string } | null;
  /** Propozycje z integracji (ADR-30). */
  conflict?: boolean;
  missing?: boolean;
  diff?: Schemas["ExternalLinkOut"]["diff"];
  labels?: string[];
  step_match?: { match: string; step: string } | null;
  /** Podpowiedź kroku (ADR-33): skrypt albo AI; krok ustawia analityk. */
  step_suggestion?: { step_id: string | null; step: string | null; by: "skrypt" | "AI"; confidence: number; rationale: string } | null;
};
/** Skąd przyszła propozycja z integracji: zgłoszenie Jiry albo strona Confluence. */
type ExternalRef = {
  system: Schemas["IntegrationSystem"];
  external_id: string;
  url?: string | null;
  kind?: string;
  revision?: string | number;
  status?: string | null;
  issue_type?: string | null;
  sprint?: string | null;
  assignee?: string | null;
};
type Step = { id: string; label: string };
/** Wybory z karty (krok, storka dla pytania) — trzyma je lista, żeby akceptacja zbiorcza ich nie gubiła. */
export type CardChoice = { step_id?: string; story_id?: string };
type StoryOption = { id: string; key: string; title: string };

const payloadOf = (p: Proposal) => p.payload as Payload;
const refOf = (p: Proposal) => (p.origin === "integration" ? ((p.external_ref ?? null) as ExternalRef | null) : null);

/** Kolejność zbiorczej akceptacji: najpierw nowe elementy (storki), potem aktualizacje, na końcu pytania do nich. */
const ORDER: Record<Schemas["ProposalKind"], number> = { new_artifact: 0, update_artifact: 1, new_question: 2, draft_change: 3 };

const PRIORITY_LABEL: Record<string, string> = { krytyczny: "krytyczny", wysoki: "wysoki", sredni: "średni", niski: "niski" };

/** Odnośnik do fragmentu źródła (F-012) — strona źródła przewija do niego i go podświetla. */
function fragmentLink(workspaceId: string, projectId: string, sourceId: string, seq: number) {
  return `/w/${workspaceId}/p/${projectId}/zrodla/${sourceId}#F-${String(seq).padStart(3, "0")}`;
}

/** Cytaty, na których opiera się propozycja (zweryfikowane skryptem z treścią źródła). */
export function Citations({ citations, sourceId }: { citations: Schemas["CitationOut"][]; sourceId: string | null }) {
  const { workspaceId, projectId } = useParams();
  if (!citations.length) return null;
  return (
    <div className="citations">
      {citations.map((c, i) => (
        <blockquote key={i}>
          „{c.quote}”
          <span className="small muted">
            {" "}
            —{" "}
            {sourceId && workspaceId && projectId ? (
              <Link to={fragmentLink(workspaceId, projectId, sourceId, c.seq)}>F-{String(c.seq).padStart(3, "0")}</Link>
            ) : (
              `F-${String(c.seq).padStart(3, "0")}`
            )}
            {c.start_ms != null && ` · ${formatClock(c.start_ms)}`}
            {c.speaker && ` · ${c.speaker}`}
          </span>
        </blockquote>
      ))}
    </div>
  );
}

function confidenceLabel(c?: number | null) {
  if (c == null) return null;
  const pct = Math.round(c * 100);
  const tone = c >= 0.75 ? "" : "warn";
  return (
    <span className={`chip ${tone}`} title="Pewność odczytu — jak pewnie model zrozumiał wypowiedź. Nie mówi, czy biznes to zatwierdził.">
      pewność odczytu {pct}%
    </span>
  );
}

/** Status ustalenia w rozmowie — najważniejsza informacja dla analityka, osobno od pewności modelu. */
export function FindingChip({ status }: { status?: FindingStatus | null }) {
  if (!status) return null;
  return (
    <span className={`chip finding ${FINDING_STATUS_TONE[status]}`} title={FINDING_STATUS_HINT[status]}>
      {FINDING_STATUS_LABEL[status]}
    </span>
  );
}

/** Krótki cytat przy kryterium z odnośnikiem do fragmentu źródła. */
function CiteLink({ e, sourceId }: { e: Evidence; sourceId: string | null }) {
  const { workspaceId, projectId } = useParams();
  const id = `F-${String(e.seq).padStart(3, "0")}`;
  return (
    <span className="crit-cite small muted">
      {" "}
      — „{e.quote}” ·{" "}
      {sourceId && workspaceId && projectId ? <Link to={fragmentLink(workspaceId, projectId, sourceId, e.seq)}>{id}</Link> : id}
    </span>
  );
}

const asText = (title?: string, body?: string | null, ac?: string[]) =>
  [title, body, ...(ac ?? []).map((x) => `• ${x}`)].filter(Boolean).join("\n");

/** Różnica słowo po słowie — dla propozycji sprzed ADR-24 (bez kryteriów z cytatem) i dla tytułu i opisu. */
function WordDiff({ before, after, label }: { before: string; after: string; label: string }) {
  const parts = wordDiff(before, after);
  return (
    <p className="diff-text" aria-label={label}>
      {parts.map((x, i) =>
        x.kind === "same" ? <span key={i}>{x.text} </span> : x.kind === "del" ? <del key={i}>{x.text} </del> : <ins key={i}>{x.text} </ins>,
      )}
    </p>
  );
}

/** Aktualizacja: co zmienia ta rozmowa (z cytatami), a co jest obecną treścią elementu, której nie omawiano. */
function UpdateChanges({ p }: { p: Proposal }) {
  const t = p.target;
  if (!t) return null;
  const pl = payloadOf(p);
  if (!pl.criteria_evidence) {
    return (
      <WordDiff
        label={`Proponowana zmiana ${t.key}`}
        before={asText(t.title, t.body, t.acceptance_criteria)}
        after={asText(pl.title ?? t.title, pl.body ?? t.body, pl.acceptance_criteria?.length ? pl.acceptance_criteria : t.acceptance_criteria)}
      />
    );
  }
  const replaced = pl.criteria_evidence.filter((e) => e.replaces);
  const added = pl.criteria_evidence.filter((e) => !e.replaces);
  const removed = pl.criteria_removed ?? [];
  const touched = new Set([...replaced.map((e) => e.replaces), ...removed.map((e) => e.text)]);
  const kept = t.acceptance_criteria.filter((c) => !touched.has(c));
  const titleChanged = !!pl.title && pl.title !== t.title;
  const bodyChanged = !!pl.body && pl.body !== t.body;
  const nothing = !titleChanged && !bodyChanged && !replaced.length && !added.length && !removed.length;
  return (
    <div className="update-changes" aria-label={`Proponowana zmiana ${t.key}`}>
      <p className="small upd-h">Zmiany z tej rozmowy</p>
      {(titleChanged || bodyChanged) && (
        <WordDiff label={`Zmiana treści ${t.key}`} before={asText(t.title, t.body)} after={asText(pl.title ?? t.title, pl.body ?? t.body)} />
      )}
      {(replaced.length > 0 || added.length > 0 || removed.length > 0) && (
        <ul className="small upd-list" aria-label="Zmienione kryteria akceptacji">
          {replaced.map((e, i) => (
            <li key={`r${i}`} className="upd-replaced">
              <span className="upd-tag">zmienione</span> <del>{e.replaces}</del> → <ins>{e.text}</ins>
              <CiteLink e={e} sourceId={p.source_id} />
            </li>
          ))}
          {added.map((e, i) => (
            <li key={`a${i}`} className="upd-added">
              <span className="upd-tag">dodane</span> <ins>{e.text}</ins>
              <CiteLink e={e} sourceId={p.source_id} />
            </li>
          ))}
          {removed.map((e, i) => (
            <li key={`d${i}`} className="upd-removed">
              <span className="upd-tag">usuwane</span> <del>{e.text}</del>
              <CiteLink e={e} sourceId={p.source_id} />
            </li>
          ))}
        </ul>
      )}
      {nothing && <p className="small muted">Bez zmian w kryteriach.</p>}
      {kept.length > 0 && (
        <details className="upd-kept">
          <summary className="small">
            Bez zmian — obecna treść {t.key} ({kept.length} {pluralPl(kept.length, "kryterium", "kryteria", "kryteriów")}), nie omawiana na
            spotkaniu
          </summary>
          <ul className="small">
            {kept.map((c, i) => (
              <li key={i}>{c}</li>
            ))}
          </ul>
        </details>
      )}
    </div>
  );
}

type CardProps = {
  p: Proposal;
  steps: Step[];
  stories: StoryOption[];
  editable: boolean;
  selected: boolean;
  onToggle: () => void;
  onDone: (msg: string, artifactId?: string | null) => void;
  showSource: boolean;
  choice: CardChoice;
  onChoice: (patch: CardChoice) => void;
  bulkError?: string;
  /** Widok zwinięty (usprawnienie z przeklikania 0.19.1): tylko nagłówek karty; `onToggleCollapsed` rozwija ją. */
  collapsed?: boolean;
  onToggleCollapsed?: () => void;
};

/** Pytanie, którego AI nie przypisało do storki (brak `story_ref`) — trzeba ją wskazać na karcie. */
const needsStoryChoice = (p: Proposal, choice: CardChoice) => p.kind === "new_question" && !p.story_ref && !choice.story_id;

export function ProposalCard({ p, steps, stories, editable, selected, onToggle, onDone, showSource, choice, onChoice, bulkError, collapsed, onToggleCollapsed }: CardProps) {
  const { workspaceId, projectId } = useParams();
  const open = useOpenArtifact();
  const accept = useAcceptProposal();
  const reject = useRejectProposal();
  const keepAwb = useKeepAwb();
  const missingDecision = useMissingDecision();
  const stepId = choice.step_id ?? p.step_id ?? "";
  const setStepId = (v: string) => onChoice({ step_id: v });
  const storyId = choice.story_id ?? "";
  const needsStory = needsStoryChoice(p, choice);
  const [rejecting, setRejecting] = useState(false);
  const [reason, setReason] = useState(REJECT_REASONS[0]);
  const [other, setOther] = useState("");
  const [editing, setEditing] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const pl = payloadOf(p);
  const pending = p.status === "pending";
  const isStory = p.kind === "new_artifact" && p.artifact_type === "story";
  const title = pl.title ?? pl.question?.text ?? p.ref;
  const ext = refOf(p);
  const sys = ext?.system ?? "jira";
  const needsStep = !!ext && isStory && !stepId;
  const doKeepAwb = async () => {
    const ok = await confirmDialog({
      title: "Zostawić wersję AWB?",
      message: `Zmiany z ${SYSTEM_GENITIVE[sys]} (${ext?.external_id}) zostaną odrzucone, a wersja z AWB trafi do kolejki wysyłki i nadpisze treść w ${SYSTEM_LOCATIVE[sys]}.`,
      confirmLabel: "Zostaw wersję AWB i wyślij",
      danger: true,
    });
    if (!ok) return;
    setError(null);
    keepAwb
      .mutateAsync(p.id)
      .then(() => onDone(`Zostawiono wersję AWB — wysyłka do ${SYSTEM_GENITIVE[sys]} w kolejce.`))
      .catch((e: Error) => setError(e.message));
  };

  const MISSING_CHOICES: Record<"cancel" | "unlink" | "recreate", { label: string; message: string; done: string }> = {
    cancel: {
      label: "Anuluj storkę i odłącz",
      message: `Storka ${p.target?.key ?? ""} dostanie status „anulowana” (zatwierdzona lub przekazana — przez „w analizie”), a powiązanie z ${ext?.external_id} zostanie usunięte. Treść, wersje i historia zostają.`,
      done: "Anulowano storkę i odłączono powiązanie.",
    },
    unlink: {
      label: "Tylko odłącz",
      message: `Powiązanie z ${ext?.external_id} zostanie usunięte, storka ${p.target?.key ?? ""} zostaje bez zmian.`,
      done: "Odłączono powiązanie.",
    },
    recreate: {
      label: `Utwórz ponownie w ${SYSTEM_LOCATIVE[sys]}`,
      message: `Powiązanie z ${ext?.external_id} zostanie usunięte, a storka ${p.target?.key ?? ""} trafi do kolejki wysyłki jako nowe zgłoszenie.`,
      done: `Storka w kolejce wysyłki do ${SYSTEM_GENITIVE[sys]}.`,
    },
  };
  const doMissing = async (decision: keyof typeof MISSING_CHOICES) => {
    const c = MISSING_CHOICES[decision];
    const ok = await confirmDialog({ title: `${c.label}?`, message: c.message, confirmLabel: c.label, danger: decision === "cancel" });
    if (!ok) return;
    setError(null);
    missingDecision
      .mutateAsync({ id: p.id, decision })
      .then(() => onDone(c.done))
      .catch((e: Error) => setError(e.message));
  };

  const doAccept = (body: Omit<Schemas["ProposalAcceptIn"], "id"> = {}) => {
    setError(null);
    // mutateAsync: karta znika z listy po odświeżeniu, a wynik ma trafić do komunikatu listy (onDone).
    accept
      .mutateAsync({ id: p.id, step_id: isStory && stepId ? stepId : null, story_id: storyId || null, ...body })
      .then((r) =>
        onDone(
          r.status === "superseded"
            ? `Propozycja „${title}” jest nieaktualna — ${r.target?.key ?? "element"} zmienił się w międzyczasie. Nic nie zapisano.`
            : `Zaakceptowano: ${r.result_artifact_key ?? title}.`,
          r.status === "superseded" ? null : r.result_artifact_id,
        ),
      )
      .catch((e: Error) => setError(e.message));
  };
  const doReject = () => {
    const r = reason === "inny" ? other.trim() : reason;
    reject
      .mutateAsync({ id: p.id, reason: r || null })
      .then(() => onDone(`Odrzucono propozycję „${title}”.`))
      .catch((e: Error) => setError(e.message));
  };

  return (
    <article className={`proposal ${pending ? "" : "decided"}`} aria-label={`Propozycja ${p.ref}: ${title}`}>
      <header className="proposal-head">
        {editable && pending && !pl.missing && <input type="checkbox" aria-label={`Zaznacz propozycję ${p.ref}`} checked={selected} onChange={onToggle} />}
        {ext ? (
          <span className="chip sim" data-origin={ext.system} title={`Propozycja z ${SYSTEM_GENITIVE[ext.system]} — bez udziału AI`}>
            {SYSTEM_LABEL[ext.system]}
          </span>
        ) : (
          <span className="chip ai" title="Propozycja wygenerowana przez model językowy">AI</span>
        )}
        <span className="chip">{PROPOSAL_KIND_LABEL[p.kind]}</span>
        {p.artifact_type && p.kind !== "update_artifact" && <TypePill type={p.artifact_type} label={TYPE_LABEL[p.artifact_type]} />}
        {p.kind === "update_artifact" && p.target && <TypePill type={p.target.type} label={TYPE_LABEL[p.target.type]} />}
        {p.kind === "new_question" && <TypePill type="question" label="Pytanie" />}
        <b className="proposal-title">{title}</b>
        {pl.conflict && <span className="chip warn">konflikt</span>}
        {pl.missing && <span className="chip danger">usunięte w {SYSTEM_LOCATIVE[sys]}</span>}
        <FindingChip status={pl.finding_status} />
        {confidenceLabel(p.confidence)}
        {!pending && <span className={`chip ${PROPOSAL_STATUS_TONE[p.status]}`}>{PROPOSAL_STATUS_LABEL[p.status]}</span>}
        {onToggleCollapsed && (
          <button className="btn sm ghost card-toggle" aria-expanded={!collapsed} onClick={onToggleCollapsed}>
            {collapsed ? "rozwiń" : "zwiń"}
          </button>
        )}
      </header>
      {collapsed ? (
        bulkError && <p className="error small">{bulkError}</p>
      ) : (
      <>

      {ext && (
        <p className="small muted ext-ref" style={{ margin: "2px 0 6px" }}>
          {ext.kind === "page" ? "Strona" : "Zgłoszenie"} w {SYSTEM_LOCATIVE[ext.system]}:{" "}
          {ext.url && !pl.missing ? (
            <a href={ext.url} target="_blank" rel="noreferrer">
              {ext.external_id}
            </a>
          ) : (
            ext.external_id
          )}
          {ext.issue_type && <> · {ext.issue_type}</>}
          {ext.status && <> · status: {ext.status}</>}
          {ext.sprint && <> · {ext.sprint}</>}
          {ext.assignee && <> · {ext.assignee}</>}
          {ext.revision != null && <> · wersja {ext.revision}</>}
        </p>
      )}
      {showSource && !ext && p.source_title && p.source_id && workspaceId && projectId && (
        <p className="small muted" style={{ margin: "2px 0 6px" }}>
          Źródło: <Link to={`/w/${workspaceId}/p/${projectId}/zrodla/${p.source_id}`}>{p.source_title}</Link>
        </p>
      )}

      {pl.similar_to && pending && (
        <div className="notice" role="note">
          Podobny element już istnieje:{" "}
          <button className="btn link" onClick={() => open(pl.similar_to!.id)}>
            {pl.similar_to.key} · {pl.similar_to.title}
          </button>
          . Sprawdź, czy to nie duplikat — wtedy odrzuć z powodem „duplikat”.
        </div>
      )}

      {pending && (p.twins?.length ?? 0) > 0 && (
        <div className="notice" role="note" aria-label="Podobna propozycja">
          {(p.twins ?? []).map((t) => (
            <div key={t.id}>
              {t.status === "pending" ? "Podobna propozycja czeka" : "Podobną propozycję już przyjęto"} ({t.origin_label}): „{t.title}”
              {t.artifact_key && <> → {t.artifact_key}</>}.
            </div>
          ))}
          Możliwy duplikat — przyjmij jedną, a drugą odrzuć z powodem „duplikat”.
        </div>
      )}

      {p.kind === "update_artifact" && p.target ? (
        <>
          <p className="small" style={{ margin: "4px 0" }}>
            Dotyczy:{" "}
            <button className="btn link" onClick={() => open(p.target!.id)}>
              {p.target.key} · {p.target.title}
            </button>{" "}
            <span className="muted">
              (wersja {p.target_version} w chwili {ext ? "sprawdzenia zmian" : "ekstrakcji"})
            </span>
          </p>
          {!ext && p.target.changed_since && pending && (
            <div className="notice" role="note">
              {p.target.key} zmienił się po ekstrakcji (teraz wersja {p.target.version}). Akceptacja przeniesie na aktualną wersję tylko to,
              co zmienia ta propozycja — zmiany wprowadzone w międzyczasie zostają. Różnice poniżej są liczone względem aktualnej wersji.
            </div>
          )}
          {ext ? (
            pl.missing ? null : pl.diff?.length ? (
              <div className="sync-diff" aria-label={`Różnice ${p.target.key} ↔ ${ext.external_id}`}>
                <DiffRows diff={pl.diff} where={SYSTEM_LOCATIVE[sys]} />
              </div>
            ) : (
              <p className="small muted">Treść w {SYSTEM_LOCATIVE[sys]} nie różni się od AWB.</p>
            )
          ) : (
            <UpdateChanges p={p} />
          )}
        </>
      ) : (
        <>
          {pl.body && <p className="proposal-body">{pl.body}</p>}
          {pl.criteria_evidence?.length ? (
            <ul className="small proposal-ac" aria-label="Kryteria akceptacji">
              {pl.criteria_evidence.map((e, i) => (
                <li key={i}>
                  {e.text}
                  <CiteLink e={e} sourceId={p.source_id} />
                </li>
              ))}
            </ul>
          ) : (
            !!pl.acceptance_criteria?.length && (
              <ul className="small proposal-ac" aria-label="Kryteria akceptacji">
                {pl.acceptance_criteria.map((x, i) => (
                  <li key={i}>{x}</li>
                ))}
              </ul>
            )
          )}
          {pl.question && (
            <p className="small">
              {pl.question.addressees?.length ? <>Do: {pl.question.addressees.join(", ")} · </> : null}
              priorytet {PRIORITY_LABEL[pl.question.priority ?? "sredni"] ?? pl.question.priority}
              {p.story_ref && <> · do {/^N-\d+$/.test(p.story_ref) ? "proponowanej storki" : "storki"} {p.story_ref}</>}
            </p>
          )}
        </>
      )}

      {pending && !!pl.warnings?.length && (
        <ul className="notice small proposal-warnings" aria-label="Uwagi walidacji">
          {pl.warnings.map((w, i) => (
            <li key={i}>{w}</li>
          ))}
        </ul>
      )}
      {!!pl.criteria_dropped?.length && (
        <details className="small dropped-criteria">
          <summary>
            Usunięte przez walidację: {pl.criteria_dropped.length}{" "}
            {pluralPl(pl.criteria_dropped.length, "kryterium", "kryteria", "kryteriów")} bez pokrycia w źródle
          </summary>
          <ul>
            {pl.criteria_dropped.map((d, i) => (
              <li key={i}>
                {d.text} <span className="muted">— {d.reason}</span>
              </li>
            ))}
          </ul>
        </details>
      )}
      {ext && !!pl.labels?.length && (
        <p className="small muted">
          Etykiety: {pl.labels.join(", ")}
          {pl.step_match && (
            <>
              {" "}
              · krok dopasowany po „{pl.step_match.match}”: {pl.step_match.step}
            </>
          )}
        </p>
      )}
      {pl.rationale && (
        <p className="small muted">
          <b>{ext ? "Skąd ta propozycja:" : "Uzasadnienie modelu:"}</b> {pl.rationale}
        </p>
      )}
      <Citations citations={p.citations} sourceId={p.source_id} />

      {pending && editable && isStory && (
        <label className="field small" style={{ maxWidth: 420 }}>
          Krok procesu
          <select value={stepId} onChange={(e) => setStepId(e.target.value)} aria-label={`Krok procesu dla ${p.ref}`}>
            <option value="">{ext ? "— wybierz krok —" : "— bez kroku —"}</option>
            {steps.map((s) => (
              <option key={s.id} value={s.id}>
                {s.label}
              </option>
            ))}
          </select>
          {pl.step_suggestion && (
            <span className="step-hint small" data-testid="step-suggestion">
              {pl.step_suggestion.step_id ? (
                <>
                  Podpowiedź: <b>{pl.step_suggestion.step}</b>
                  <span className={`chip ${pl.step_suggestion.by === "AI" ? "ai" : ""}`}>{pl.step_suggestion.by}</span>
                  <span className="chip">pewność {Math.round(pl.step_suggestion.confidence * 100)}%</span>
                  {stepId !== pl.step_suggestion.step_id && (
                    <button type="button" className="btn link small" onClick={() => setStepId(pl.step_suggestion!.step_id!)}>
                      Użyj podpowiedzi
                    </button>
                  )}
                </>
              ) : (
                <>
                  <span className={`chip ${pl.step_suggestion.by === "AI" ? "ai" : ""}`}>{pl.step_suggestion.by}</span> nie pasuje do żadnego kroku
                </>
              )}
              {pl.step_suggestion.rationale && <span className="muted">— {pl.step_suggestion.rationale}</span>}
            </span>
          )}
          {needsStep && <span className="small muted">Storka z {SYSTEM_GENITIVE[sys]} musi mieć krok procesu — wybierz go przed akceptacją.</span>}
        </label>
      )}

      {pending && editable && p.kind === "new_question" && (
        <label className="field small" style={{ maxWidth: 420 }}>
          Storka, do której dodać pytanie
          <select value={storyId} onChange={(e) => onChoice({ story_id: e.target.value })} aria-label={`Storka dla pytania ${p.ref}`}>
            <option value="">{p.story_ref ? `storka ${p.story_ref} (z propozycji)` : "— wybierz storkę —"}</option>
            {stories.map((s) => (
              <option key={s.id} value={s.id}>
                {s.key} · {s.title}
              </option>
            ))}
          </select>
          {needsStory && <span className="small muted">AI nie przypisało pytania do storki — wybierz ją przed akceptacją.</span>}
        </label>
      )}

      {(error ?? bulkError) && <p className="error">{error ?? bulkError}</p>}

      {pending && editable && !rejecting && pl.missing && (
        <div className="row proposal-actions" role="group" aria-label="Decyzja dla usuniętego zgłoszenia">
          {(Object.keys(MISSING_CHOICES) as (keyof typeof MISSING_CHOICES)[]).map((d) => (
            <button key={d} className={`btn sm${d === "cancel" ? " pri" : ""}`} disabled={missingDecision.isPending} onClick={() => void doMissing(d)}>
              {MISSING_CHOICES[d].label}
            </button>
          ))}
          <button className="btn sm danger" onClick={() => setRejecting(true)}>
            Odrzuć
          </button>
        </div>
      )}
      {pending && editable && !rejecting && !pl.missing && (
        <div className="row proposal-actions">
          <button className="btn sm pri" disabled={accept.isPending || needsStep || needsStory} onClick={() => doAccept()}>
            {ext && p.kind === "update_artifact" ? `Przyjmij wersję z ${SYSTEM_GENITIVE[sys]}` : "Akceptuj"}
          </button>
          {ext && p.kind === "update_artifact" && (
            <button className="btn sm" disabled={keepAwb.isPending} onClick={() => void doKeepAwb()}>
              Zostaw wersję AWB i wyślij
            </button>
          )}
          <button className="btn sm" disabled={needsStep && p.kind !== "update_artifact"} onClick={() => setEditing(true)}>
            Popraw i akceptuj
          </button>
          <button className="btn sm danger" onClick={() => setRejecting(true)}>
            Odrzuć
          </button>
        </div>
      )}
      {pending && editable && rejecting && (
        <div className="row proposal-actions reject-group" role="group" aria-label="Odrzucenie propozycji">
          <span className="small muted">Powód odrzucenia:</span>
          <select value={reason} onChange={(e) => setReason(e.target.value)} aria-label="Powód odrzucenia">
            {REJECT_REASONS.map((r) => (
              <option key={r}>{r}</option>
            ))}
            <option value="inny">inny…</option>
          </select>
          {reason === "inny" && (
            <input type="text" aria-label="Inny powód" placeholder="Opisz powód" value={other} onChange={(e) => setOther(e.target.value)} />
          )}
          <button className="btn sm danger-fill" disabled={reject.isPending} onClick={doReject}>
            Odrzuć propozycję
          </button>
          <button className="btn sm" onClick={() => setRejecting(false)}>
            Anuluj
          </button>
        </div>
      )}

      {!pending && (
        <p className="small muted">
          {p.decided_by_name && <>{p.decided_by_name}, </>}
          {p.decided_at && formatDate(p.decided_at)}
          {p.decision_note && <> · {p.decision_note}</>}
          {p.result_artifact_id && p.result_artifact_key && (
            <>
              {" "}
              ·{" "}
              <button className="btn link" onClick={() => open(p.result_artifact_id!)}>
                {p.result_artifact_key}
              </button>
            </>
          )}
        </p>
      )}

      {editing && (
        <EditProposalDialog
          p={p}
          steps={steps}
          stepId={stepId}
          pending={accept.isPending}
          error={accept.isError ? accept.error.message : null}
          onCancel={() => setEditing(false)}
          onSave={(body) => doAccept(body)}
        />
      )}
      </>
      )}
    </article>
  );
}

/** „Popraw i akceptuj”: szerokie okno, zamykane tylko przyciskiem (nie kliknięciem w tło) — żeby nie stracić poprawek. */
function EditProposalDialog({
  p,
  steps,
  stepId: initialStep,
  pending,
  error,
  onCancel,
  onSave,
}: {
  p: Proposal;
  steps: Step[];
  stepId: string;
  pending: boolean;
  error: string | null;
  onCancel: () => void;
  onSave: (body: Omit<Schemas["ProposalAcceptIn"], "id">) => void;
}) {
  const { projectId } = useParams();
  const pl = payloadOf(p);
  const isQuestion = p.kind === "new_question";
  const isStory = p.artifact_type === "story" || (p.kind === "update_artifact" && p.target?.type === "story");
  const stories = useArtifacts(isQuestion ? projectId : undefined, { type: ["story"] });
  const [title, setTitle] = useState(pl.title ?? "");
  const [body, setBody] = useState(pl.body ?? "");
  const [ac, setAc] = useState((pl.acceptance_criteria ?? []).join("\n"));
  const [question, setQuestion] = useState(pl.question?.text ?? "");
  const [stepId, setStepId] = useState(initialStep);
  const [storyId, setStoryId] = useState("");
  const dirty =
    title !== (pl.title ?? "") ||
    body !== (pl.body ?? "") ||
    ac !== (pl.acceptance_criteria ?? []).join("\n") ||
    question !== (pl.question?.text ?? "") ||
    storyId !== "";
  const cancel = async () => {
    if (await confirmDiscard(dirty)) onCancel();
  };
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") void cancel();
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  });
  return (
    <div className="modal-bg">
      <div className="modal wide" role="dialog" aria-modal="true" aria-label="Popraw propozycję">
        <h2>Popraw i akceptuj</h2>
        <p className="row small" style={{ margin: "0 0 6px", gap: 6 }}>
          {p.kind === "update_artifact" && p.target ? (
            <>
              <span className="chip warn">modyfikacja istniejącego elementu</span>
              <TypePill type={p.target.type} label={TYPE_LABEL[p.target.type]} />
              <b>
                {p.target.key} · {p.target.title}
              </b>
            </>
          ) : isQuestion ? (
            <>
              <span className="chip ok">nowe pytanie do biznesu</span>
              <TypePill type="question" label="Pytanie" />
            </>
          ) : (
            <>
              <span className="chip ok">nowy element</span>
              {p.artifact_type && <TypePill type={p.artifact_type} label={TYPE_LABEL[p.artifact_type]} />}
            </>
          )}
        </p>
        <p className="muted small" style={{ marginTop: 0 }}>
          {p.origin === "integration"
            ? "Zmień treść przed przyjęciem. Po zapisie element powstaje (albo zmienia się) z Twoją poprawką, a poprawiona wersja trafia do kolejki wysyłki, żeby system zewnętrzny miał tę samą treść."
            : "Zmień treść zaproponowaną przez model. Po zapisie element powstaje (albo zmienia się) z Twoją poprawką, a w historii zostaje ślad, że pochodzi z propozycji AI."}
        </p>
        <form
          className="form"
          data-dirty={dirty}
          onSubmit={(e) => {
            e.preventDefault();
            const lines = ac.split("\n").map((l) => l.trim()).filter(Boolean);
            onSave({
              payload: isQuestion
                ? { question: { text: question.trim() } }
                : { title: title.trim(), body: body.trim() || null, acceptance_criteria: isStory ? lines : null },
              step_id: p.kind === "new_artifact" && isStory && stepId ? stepId : null,
              story_id: isQuestion && storyId ? storyId : null,
            });
          }}
        >
          {isQuestion ? (
            <>
              <label>
                Treść pytania
                <textarea rows={4} value={question} onChange={(e) => setQuestion(e.target.value)} required autoFocus />
              </label>
              <label>
                Storka, do której należy pytanie
                <select value={storyId} onChange={(e) => setStoryId(e.target.value)}>
                  <option value="">{p.story_ref ? `storka ${p.story_ref} (z propozycji)` : "— wybierz storkę —"}</option>
                  {(stories.data ?? []).map((s) => (
                    <option key={s.id} value={s.id}>
                      {s.key} · {s.title}
                    </option>
                  ))}
                </select>
              </label>
            </>
          ) : (
            <>
              <label>
                Tytuł
                <input type="text" value={title} onChange={(e) => setTitle(e.target.value)} required autoFocus />
              </label>
              <label>
                {isStory ? "Treść (Jako… chcę… aby…)" : "Opis"}
                <textarea rows={6} value={body} onChange={(e) => setBody(e.target.value)} />
              </label>
              {isStory && (
                <label>
                  Kryteria akceptacji (jedno w linii)
                  <textarea rows={5} value={ac} onChange={(e) => setAc(e.target.value)} />
                </label>
              )}
              {p.kind === "new_artifact" && isStory && (
                <label>
                  Krok procesu
                  <select value={stepId} onChange={(e) => setStepId(e.target.value)}>
                    <option value="">— bez kroku —</option>
                    {steps.map((s) => (
                      <option key={s.id} value={s.id}>
                        {s.label}
                      </option>
                    ))}
                  </select>
                </label>
              )}
            </>
          )}
          <Citations citations={p.citations} sourceId={null} />
          {error && <p className="error">{error}</p>}
          <div className="row">
            <button className="btn pri" disabled={pending || (isQuestion ? question.trim().length < 3 : !title.trim())}>
              Zapisz i akceptuj
            </button>
            <button type="button" className="btn" onClick={() => void cancel()}>
              Anuluj
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}

/** Lista propozycji z zaznaczaniem i decyzjami zbiorczymi (skrzynka i strona źródła). */
export function ProposalList({
  projectId,
  query,
  editable,
  showSource = true,
  empty,
}: {
  projectId: string;
  query: ProposalQuery;
  editable: boolean;
  showSource?: boolean;
  empty: string;
}) {
  const list = useProposals(projectId, query);
  const processes = useProcesses(projectId);
  const decide = useDecideProposals(projectId);
  const [picked, setPicked] = useState<string[]>([]);
  const [reason, setReason] = useState(REJECT_REASONS[0]);
  const [message, setMessageState] = useState<{ text: string; artifactId?: string | null } | null>(null);
  const setMessage = (text: string | null, artifactId?: string | null) => setMessageState(text ? { text, artifactId } : null);
  const openArtifact = useOpenArtifact();
  useEffect(() => {
    if (!message) return;
    const t = setTimeout(() => setMessageState(null), 8000);
    return () => clearTimeout(t);
  }, [message]);
  const [choices, setChoices] = useState<Record<string, CardChoice>>({});
  const [failures, setFailures] = useState<Record<string, string>>({});
  // Zwinięte karty: cała lista mieści się na paru ekranach; pojedynczą kartę można rozwinąć.
  const [compact, setCompact] = useState(false);
  const [expanded, setExpanded] = useState<string[]>([]);
  const hasQuestions = (list.data ?? []).some((p) => p.kind === "new_question" && p.status === "pending");
  const storyList = useArtifacts(hasQuestions ? projectId : undefined, { type: ["story"] });
  const stories = useMemo<StoryOption[]>(() => (storyList.data ?? []).map((a) => ({ id: a.id, key: a.key, title: a.title })), [storyList.data]);
  const steps = useMemo<Step[]>(
    () =>
      (processes.data ?? []).flatMap((proc) =>
        proc.steps.map((s) => ({ id: s.id, label: `${s.code} · ${s.name}${(processes.data?.length ?? 0) > 1 ? ` (${proc.name})` : ""}` })),
      ),
    [processes.data],
  );
  if (list.isPending) return <p className="muted">Ładowanie…</p>;
  if (list.isError) return <p className="error">{list.error.message}</p>;
  const pending = list.data.filter((p) => p.status === "pending");
  const chosen = picked.filter((id) => pending.some((p) => p.id === id));
  const toggle = (id: string) => setPicked(picked.includes(id) ? picked.filter((x) => x !== id) : [...picked, id]);
  const bulk = (action: "accept" | "reject") => {
    const items = pending
      .filter((p) => chosen.includes(p.id))
      .sort((a, b) => ORDER[a.kind] - ORDER[b.kind])
      .map((p) => {
        // Wybory z karty (krok, storka) idą razem z decyzją — jak przy akceptacji pojedynczej (przegląd 0.19.1, nr 4).
        const c = choices[p.id] ?? {};
        const step = c.step_id ?? p.step_id ?? "";
        return {
          id: p.id,
          action,
          reason: action === "reject" ? reason : null,
          step_id: action === "accept" && p.kind === "new_artifact" && p.artifact_type === "story" && step ? step : null,
          story_id: action === "accept" && c.story_id ? c.story_id : null,
        };
      });
    setMessage(null);
    setFailures({});
    decide.mutate(items, {
      onSuccess: ({ done, failed }) => {
        setPicked(failed.map((f) => f.id));
        setFailures(Object.fromEntries(failed.map((f) => [f.id, f.message])));
        const superseded = done.filter((d) => d.status === "superseded").length;
        const n = done.length - superseded;
        setMessage(
          `${action === "accept" ? "Zaakceptowano" : "Odrzucono"}: ${n} ${pluralPl(n, "propozycję", "propozycje", "propozycji")}` +
            (superseded ? `; ${superseded} nieaktualne (element zmienił się w międzyczasie)` : "") +
            (failed.length
              ? `. ${failed.length} ${pluralPl(failed.length, "propozycja czeka", "propozycje czekają", "propozycji czeka")} na poprawkę — błąd jest opisany na karcie i zostaje zaznaczona.`
              : "."),
        );
      },
    });
  };
  return (
    <>
      {message && (
        // Na dole ekranu, nie na górze listy — po akceptacji karty z końca długiej skrzynki komunikat był niewidoczny.
        <div className="toast" role="status">
          {message.text}{" "}
          {message.artifactId && (
            <button className="btn link toast-link" onClick={() => openArtifact(message.artifactId!)}>
              otwórz
            </button>
          )}
        </div>
      )}
      {editable && pending.length > 0 && (
        <div className="filters">
          <button className="btn sm" aria-pressed={compact} onClick={() => { setCompact(!compact); setExpanded([]); }}>
            {compact ? "Rozwiń karty" : "Zwiń karty"}
          </button>
          <button className="btn sm" onClick={() => setPicked(chosen.length === pending.length ? [] : pending.map((p) => p.id))}>
            {chosen.length === pending.length ? "Odznacz wszystkie" : "Zaznacz wszystkie"}
          </button>
          <button className="btn sm pri" disabled={!chosen.length || decide.isPending} onClick={() => bulk("accept")}>
            Akceptuj zaznaczone{chosen.length ? ` (${chosen.length})` : ""}
          </button>
          <span className="reject-group" role="group" aria-label="Odrzucenie zaznaczonych propozycji">
            <label className="small muted" htmlFor="bulk-reason">
              Odrzuć z powodem:
            </label>
            <select id="bulk-reason" value={reason} onChange={(e) => setReason(e.target.value)} aria-label="Powód zbiorczego odrzucenia">
              {REJECT_REASONS.map((r) => (
                <option key={r}>{r}</option>
              ))}
            </select>
            <button className="btn sm danger" disabled={!chosen.length || decide.isPending} onClick={() => bulk("reject")}>
              Odrzuć zaznaczone{chosen.length ? ` (${chosen.length})` : ""}
            </button>
          </span>
        </div>
      )}
      {decide.isError && <p className="error">{decide.error.message}</p>}
      {editable && (
        <StepSuggestBar
          projectId={projectId}
          waiting={pending.filter((p) => p.origin === "integration" && p.kind === "new_artifact" && p.artifact_type === "story" && !p.step_id)}
        />
      )}
      {list.data.length === 0 && <div className="empty">{empty}</div>}
      {list.data.map((p) => (
        <ProposalCard
          key={p.id}
          p={p}
          steps={steps}
          stories={stories}
          editable={editable}
          selected={chosen.includes(p.id)}
          onToggle={() => toggle(p.id)}
          onDone={setMessage}
          showSource={showSource}
          choice={choices[p.id] ?? {}}
          onChoice={(patch) => setChoices((all) => ({ ...all, [p.id]: { ...all[p.id], ...patch } }))}
          bulkError={failures[p.id]}
          collapsed={compact && !expanded.includes(p.id) && !failures[p.id]}
          onToggleCollapsed={
            compact ? () => setExpanded((e) => (e.includes(p.id) ? e.filter((x) => x !== p.id) : [...e, p.id])) : undefined
          }
        />
      ))}
    </>
  );
}

/**
 * „Zaproponuj kroki” (uwaga 132, ADR-33): propozycje z integracji bez kroku dostają podpowiedź — najpierw skrypt
 * (słowa nazwy kroku i storek w kroku), resztę jedną paczką AI. Krok ustawia analityk przy akceptacji.
 */
function StepSuggestBar({ projectId, waiting }: { projectId: string; waiting: Proposal[] }) {
  const suggest = useSuggestSteps(projectId);
  const [opId, setOpId] = useState<string | undefined>();
  const [info, setInfo] = useState<string | null>(null);
  const result = useAiActionResult(opId);
  const withoutHint = waiting.filter((p) => !payloadOf(p).step_suggestion);
  if (waiting.length === 0) return null;
  const op = result.data?.operation;
  const running = op && (op.status === "queued" || op.status === "running");
  const run = (force: boolean) =>
    suggest.mutate(
      { use_ai: true, force, provider_slot: "primary" },
      {
        onSuccess: (d) => {
          setOpId(d.operation?.id);
          setInfo(
            `Skrypt podpowiedział krok dla ${d.by_script} ${pluralPl(d.by_script, "propozycji", "propozycji", "propozycji")}` +
              (d.for_ai ? `; ${d.for_ai} ${d.cached ? "z zapamiętanego wyniku AI" : "przekazano AI jednym zapytaniem"}.` : "; AI nie było potrzebne."),
          );
        },
      },
    );
  return (
    <div className="notice step-suggest" role="group" aria-label="Podpowiedź kroków">
      <b>{waiting.length} {pluralPl(waiting.length, "propozycja", "propozycje", "propozycji")} z integracji bez kroku.</b>{" "}
      {withoutHint.length > 0 ? (
        <button type="button" className="btn sm" disabled={suggest.isPending || !!running} onClick={() => run(false)}>
          Zaproponuj kroki
        </button>
      ) : (
        <>
          Każda ma podpowiedź — wybierz krok i zaakceptuj.{" "}
          <button type="button" className="btn link small" disabled={suggest.isPending || !!running} onClick={() => run(true)}>
            Podpowiedz ponownie
          </button>
        </>
      )}
      <span className="small muted"> Najpierw skrypt, a dla reszty jedno zapytanie do AI. Krok ustawiasz Ty.</span>
      {info && (
        <p className="small" role="status" style={{ margin: "4px 0 0" }}>
          {info}
          {running && " Model pracuje…"}
          {op?.status === "failed" && <span className="error"> {op.error}</span>}
        </p>
      )}
      {suggest.isError && <p className="error small">{suggest.error.message}</p>}
    </div>
  );
}

/** Pochodzenie elementu w panelu: które wersje powstały z propozycji AI, z jakiego źródła i cytatu, jakim modelem i kosztem. */
export function Provenance({ artifactId, canSee }: { artifactId: string; canSee: boolean }) {
  const prov = useProvenance(artifactId, canSee);
  const links = useArtifactIntegrations(artifactId);
  const { workspaceId, projectId } = useParams();
  if (!prov.data?.length) return null;
  // Chip mówi, skąd są wersje: AI tylko przy operacji AI; propozycje z integracji (ADR-30) — nazwa systemu.
  const hasAi = prov.data.some((v) => v.operation);
  const systems = [
    ...new Set(
      prov.data
        .filter((v) => !v.operation)
        .map((v) => ((v.external_ref ?? {}) as { system?: string }).system === "confluence" ? "Confluence" : "Jira"),
    ),
  ];
  return (
    <section className="provenance" aria-label={hasAi ? "Pochodzenie z AI" : "Pochodzenie"}>
      <h3>
        {hasAi && <span className="chip ai">AI</span>}
        {systems.map((s) => (
          <span key={s} className="chip brand">
            {s}
          </span>
        ))}{" "}
        Pochodzenie
      </h3>
      {prov.data.map((v) => {
        const op = v.operation;
        if (!op) {
          // Propozycja z integracji (ADR-30): zamiast operacji AI — element systemu zewnętrznego.
          const ref = (v.external_ref ?? {}) as { system?: string; external_id?: string; url?: string };
          const system = ref.system === "confluence" ? "Confluence" : "Jira";
          return (
            <div key={v.version} className="prov-item">
              <p className="small" style={{ margin: 0 }}>
                <b>Wersja {v.version}</b> — {v.proposal_kind === "update_artifact" ? "zmiana" : "utworzono"} z propozycji z
                integracji ({PROPOSAL_STATUS_LABEL[v.proposal_status]}
                {v.decided_by_name && `: ${v.decided_by_name}`}
                {v.decided_at && `, ${formatDate(v.decided_at)}`})
              </p>
              <p className="small" style={{ margin: "2px 0" }}>
                Źródło: {system}{" "}
                {ref.url && (!links.data || links.data.some((l) => l.external_id === ref.external_id && l.system === ref.system)) ? (
                  <a href={ref.url} target="_blank" rel="noreferrer">
                    {ref.external_id}
                  </a>
                ) : (
                  <>
                    <span className="muted">{ref.external_id}</span>{" "}
                    <span className="small muted">(storka odłączona od zgłoszenia — to zapis historii importu)</span>
                  </>
                )}
              </p>
            </div>
          );
        }
        const tokens = (op.input_tokens ?? 0) + (op.output_tokens ?? 0);
        return (
          <div key={v.version} className="prov-item">
            <p className="small" style={{ margin: 0 }}>
              <b>Wersja {v.version}</b> — {v.proposal_kind === "update_artifact" ? "zmiana" : "utworzono"} z propozycji AI (
              {PROPOSAL_STATUS_LABEL[v.proposal_status]}
              {v.decided_by_name && `: ${v.decided_by_name}`}
              {v.decided_at && `, ${formatDate(v.decided_at)}`})
            </p>
            {v.source_title && (
              <p className="small" style={{ margin: "2px 0" }}>
                Źródło:{" "}
                {v.source_id && workspaceId && projectId ? (
                  <Link to={`/w/${workspaceId}/p/${projectId}/zrodla/${v.source_id}`}>{v.source_title}</Link>
                ) : (
                  v.source_title
                )}
                {v.source_kind && <span className="muted"> ({SOURCE_KIND_LABEL[v.source_kind]})</span>}
              </p>
            )}
            <Citations citations={v.citations} sourceId={v.source_id} />
            {v.rationale && <p className="small muted" style={{ margin: "2px 0" }}>Uzasadnienie modelu: {v.rationale}</p>}
            <p className="small muted" style={{ margin: "2px 0 0" }}>
              {op.model ?? op.provider} · skill {op.skill}
              {op.skill_version && ` (${op.skill_version})`} · {formatTokens(tokens)} tokenów · {formatCost(op.cost)}
              {v.confidence != null && ` · pewność ${Math.round(v.confidence * 100)}%`}
            </p>
          </div>
        );
      })}
    </section>
  );
}
