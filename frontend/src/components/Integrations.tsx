import { htmlDiff, wordDiff, type Piece } from "../lib/wordDiff";
import { confirmDialog } from "./ConfirmDialog";
import { useState } from "react";
import { Link, useParams } from "react-router-dom";
import type { Artifact, ExternalLink, OutboxJob } from "../api/client";
import { useArtifactIntegrations, useCheckChanges, useIntegrations, useOutbox, useRetryJob, useSendLink, useSendToJira } from "../api/hooks";
import {
  formatDate,
  OUTBOX_STATUS_LABEL,
  OUTBOX_STATUS_TONE,
  pluralPl,
  SYNC_TONE,
  syncLabel,
  SYSTEM_GENITIVE,
  SYSTEM_LABEL,
  SYSTEM_LOCATIVE,
} from "../lib/labels";

/** Wyraźne oznaczenie trybu: systemy symulowane (dane fikcyjne, nic nie wychodzi poza aplikację) albo prawdziwa
 * Jira / Confluence Cloud (ADR-31). Teams jest zawsze symulacją (Z14-10). */
export function SimulationBadge({ live = false, system }: { live?: boolean; system?: ExternalLink["system"] }) {
  if (live && system !== "teams")
    return (
      <span className="chip cloud" title="Projekt korzysta z prawdziwej witryny Atlassian Cloud — zmiany trafiają do Jiry i Confluence.">
        {system === "jira" ? "Jira Cloud" : system === "confluence" ? "Confluence Cloud" : "Atlassian Cloud"}
      </span>
    );
  return (
    <span className="chip sim" title="Jira, Confluence i Teams są imitowane w aplikacji — dane fikcyjne, nic nie trafia do prawdziwych systemów.">
      symulacja
    </span>
  );
}

/** Adres elementu w systemie: prawdziwy — odnośnik otwierany w nowej karcie, symulowany — sam tekst. */
export function ExternalUrl({ url, live }: { url?: string | null; live: boolean }) {
  if (!url) return null;
  if (live)
    return (
      <a className="small ext-url" href={url} target="_blank" rel="noopener noreferrer">
        {url}
      </a>
    );
  return (
    <span className="small muted ext-url" title="Adres symulowany — nie otwiera się">
      {url}
    </span>
  );
}

export function SyncChip({ link }: { link: ExternalLink }) {
  return (
    <span className={`chip ${SYNC_TONE[link.sync_status]}`} data-sync={link.sync_status}>
      {syncLabel(link.sync_status, link.system)}
    </span>
  );
}

function DiffText({ lines, kind }: { lines: Piece[][]; kind: "add" | "del" }) {
  if (lines.every((l) => l.length === 0)) return <div className="diff-text">—</div>;
  return (
    <div className="diff-text">
      {lines.map((words, n) => (
        <p key={n} className={words[0]?.text === "##" ? "diff-h" : undefined}>
          {words.map((w, i) => (
            <span key={i}>
              {w.changed ? <mark className={`diff-${kind}`}>{w.text}</mark> : w.text}{" "}
            </span>
          ))}
        </p>
      ))}
    </div>
  );
}

type Diff = ExternalLink["diff"][number];

/** Wiersze różnic AWB ↔ system (pole po polu, kolorem zmienione słowa). */
export function DiffRows({ diff, where }: { diff: Diff[]; where: string }) {
  return (
    <>
      <p className="small muted diff-legend">
        Kolorem zaznaczono słowa, które różnią się między wersjami: <span className="diff-del">usunięte lub zmienione</span> po lewej,{" "}
        <span className="diff-add">dodane lub zmienione</span> po prawej.
      </p>
      {diff.map((d) => {
        if (d.awb_html != null && d.remote_html != null) {
          const { left, right } = htmlDiff(d.awb_html, d.remote_html);
          return (
            <div key={d.field} className="sync-diff-row">
              <span className="lbl">{d.label}</span>
              <div>
                <span className="small muted">w AWB</span>
                <div className="diff-text rich" dangerouslySetInnerHTML={{ __html: left || "—" }} />
              </div>
              <div>
                <span className="small muted">w {where}</span>
                <div className="diff-text rich" dangerouslySetInnerHTML={{ __html: right || "—" }} />
              </div>
            </div>
          );
        }
        const { left, right } = wordDiff(String(d.awb ?? ""), String(d.remote ?? ""));
        return (
          <div key={d.field} className="sync-diff-row">
            <span className="lbl">{d.label}</span>
            <div>
              <span className="small muted">w AWB</span>
              <DiffText lines={left} kind="del" />
            </div>
            <div>
              <span className="small muted">w {where}</span>
              <DiffText lines={right} kind="add" />
            </div>
          </div>
        );
      })}
    </>
  );
}

/** Różnice treści AWB ↔ system (tylko pola, które się różnią). */
export function SyncDiff({ link }: { link: ExternalLink }) {
  if (!link.diff.length) return null;
  const where = SYSTEM_LOCATIVE[link.system];
  return (
    <details className="sync-diff" aria-label="Różnice między AWB a systemem">
      <summary>
        <b>Różnice między AWB a {where}</b>
        <span className="small muted"> — {link.diff.map((d) => d.label).join(", ")} · kliknij, aby rozwinąć</span>
      </summary>
      <DiffRows diff={link.diff} where={where} />
    </details>
  );
}

/**
 * Historia synchronizacji powiązania (uwaga 7 z przeglądu 0.12.0): kto, kiedy, w którą stronę i jaki zakres różnic
 * przeniesiono. Zakres zostaje dostępny także wtedy, gdy powiązanie jest już zsynchronizowane.
 */
export function SyncHistory({ link }: { link: ExternalLink }) {
  const history = link.history ?? [];
  if (!history.length) return null;
  const where = SYSTEM_LOCATIVE[link.system];
  return (
    <details className="sync-diff sync-history" aria-label="Historia synchronizacji">
      <summary>
        <b>Historia synchronizacji</b>
        <span className="small muted">
          {" "}
          — {history.length} {history.length === 1 ? "wpis" : history.length < 5 ? "wpisy" : "wpisów"} · ostatnio{" "}
          {formatDate(history[0].occurred_at)}
        </span>
      </summary>
      <ol className="sync-events">
        {history.map((e, i) => (
          <li key={i}>
            <div className="row small">
              <b>{formatDate(e.occurred_at)}</b>
              <span className="chip">{e.label}</span>
              {e.actor && <span className="muted">{e.actor}</span>}
            </div>
            <p className="small muted" style={{ margin: "2px 0" }}>
              {e.summary}
            </p>
            {e.diff.length > 0 ? (
              <details className="sync-diff" aria-label={`Zakres synchronizacji z ${formatDate(e.occurred_at)}`}>
                <summary className="small">
                  Zakres synchronizacji — {e.diff.map((d) => d.label).join(", ")} (stan przed synchronizacją)
                </summary>
                <DiffRows diff={e.diff} where={where} />
              </details>
            ) : (
              <p className="small muted" style={{ margin: 0 }}>
                Bez porównania — to początek powiązania, wcześniej nie było wersji do zestawienia.
              </p>
            )}
          </li>
        ))}
      </ol>
    </details>
  );
}

/** Zadanie wysyłki w kolejce (ADR-30): stan, liczba prób, ostatni błąd, „Ponów teraz”. */
export function JobState({ job, editable, onDone }: { job: OutboxJob; editable: boolean; onDone?: (msg: string) => void }) {
  const retry = useRetryJob();
  const waiting = job.status === "queued" || job.status === "retrying";
  return (
    <span className="row job-state" data-job={job.status}>
      <span className={`chip ${OUTBOX_STATUS_TONE[job.status]}`}>{OUTBOX_STATUS_LABEL[job.status]}</span>
      {job.attempts > 0 && job.status !== "sent" && (
        <span className="small muted">
          próba {job.attempts} z {job.max_attempts}
          {job.status === "retrying" && job.next_attempt_at && `, kolejna ${formatDate(job.next_attempt_at)}`}
        </span>
      )}
      {job.status === "sent" && job.sent_at && <span className="small muted">{formatDate(job.sent_at)}</span>}
      {job.last_error && job.status !== "sent" && <span className="small error">{job.last_error}</span>}
      {editable && job.status !== "sent" && job.status !== "queued" && (
        <button
          className="btn sm"
          disabled={retry.isPending}
          onClick={() => retry.mutate(job.id, { onSuccess: () => onDone?.(`Ponowiono wysyłkę: ${job.subject_label}.`) })}
        >
          Ponów teraz
        </button>
      )}
      {waiting && job.status === "queued" && <span className="small muted">wysyłanie w ciągu kilku sekund…</span>}
    </span>
  );
}

/**
 * Przyciski zależne od stanu (ADR-30): zmiany w AWB wysyłasz przez kolejkę; zmiany w systemie i konflikty rozstrzygasz
 * w skrzynce propozycji („Sprawdź zmiany”). Strony generowane z AWB można tylko nadpisać wersją z AWB.
 */
export function SyncActions({ link, editable, onDone }: { link: ExternalLink; editable: boolean; onDone: (msg: string) => void }) {
  const send = useSendLink();
  const check = useCheckChanges(link.project_id);
  const { workspaceId } = useParams();
  const [error, setError] = useState<string | null>(null);
  const [checked, setChecked] = useState(false);
  if (!editable) return null;
  const gen = SYSTEM_GENITIVE[link.system];
  const loc = SYSTEM_LOCATIVE[link.system];
  const run = (force = false) => {
    setError(null);
    // mutateAsync: po zleceniu wiersz może zniknąć z listy (filtr „Do podjęcia”), a wywołania zwrotne mutate nie
    // działają po odmontowaniu komponentu (przegląd 0.12.0, uwaga 6).
    send.mutateAsync({ id: link.id, force }).then(
      () => onDone(`Zlecono wysyłkę do ${gen} (${link.external_id}) — w kolejce wysyłki.`),
      (e: Error) => setError(e.message),
    );
  };
  const isArtifact = link.subject_type === "artifact";
  const s = link.sync_status;
  const busy = send.isPending || check.isPending;
  const queued = link.pending_job?.status === "queued";
  return (
    <span className="row sync-actions">
      {s === "local_changes" && (
        <button className="btn sm pri" disabled={busy || queued} onClick={() => run()}>
          Wyślij zmiany do {gen}
        </button>
      )}
      {(s === "remote_changes" || s === "conflict") && isArtifact && (
        <>
          <button
            className="btn sm pri"
            disabled={busy}
            onClick={() => {
              setError(null);
              check.mutateAsync().then(
                (r) => {
                  setChecked(true);
                  onDone(
                    r.created
                      ? `Sprawdzono zmiany: ${r.created} ${pluralPl(r.created, "propozycja", "propozycje", "propozycji")} w skrzynce${r.conflicts ? ` (konflikty: ${r.conflicts})` : ""}.`
                      : "Sprawdzono zmiany — propozycje już czekają w skrzynce.",
                  );
                },
                (e: Error) => setError(e.message),
              );
            }}
          >
            Sprawdź zmiany
          </button>
          <span className="small muted">
            {s === "conflict" ? "Konflikt" : `Zmiany z ${gen}`} rozstrzygasz w{" "}
            <Link to={`/w/${workspaceId}/p/${link.project_id}/propozycje?pochodzenie=${link.system}`}>skrzynce propozycji</Link>
            {checked && " — propozycja czeka na decyzję"}.
          </span>
        </>
      )}
      {(s === "remote_changes" || s === "conflict") && !isArtifact && (
        <button
          className="btn sm"
          disabled={busy || queued}
          onClick={async () => {
            if (
              await confirmDialog({
                title: "Nadpisać zmiany?",
                message: `Ta strona jest generowana z AWB. Zmiany wprowadzone w ${loc} zostaną nadpisane wersją z AWB.`,
                confirmLabel: "Nadpisz",
                danger: true,
              })
            )
              run(true);
          }}
        >
          Nadpisz wersją z AWB
        </button>
      )}
      {link.pending_job && <JobState job={link.pending_job} editable={editable} onDone={onDone} />}
      {busy && <span className="small muted">Łączenie z {gen}…</span>}
      {error && <span className="error small">{error}</span>}
    </span>
  );
}

/** Opis stanu realizacji po stronie systemu (status, sprint, osoba) — tylko do podglądu (ADR-13). */
export function RemoteState({ link }: { link: ExternalLink }) {
  const f = link.remote_fields as Record<string, unknown>;
  const parts = [
    link.remote_status && `status: ${link.remote_status}`,
    typeof f.sprint === "string" && f.sprint,
    typeof f.assignee === "string" && f.assignee,
    typeof f.version === "number" && `wersja strony ${f.version}`,
  ].filter(Boolean);
  return parts.length ? <span className="small muted">{parts.join(" · ")}</span> : null;
}

/** Sekcja w panelu storki: powiązanie z Jirą, stan synchronizacji, przekazanie zatwierdzonej storki. */
export function ArtifactIntegrations({ a, editable, onDone }: { a: Artifact; editable: boolean; onDone: (msg: string) => void }) {
  const overview = useIntegrations(a.project_id ?? undefined);
  const links = useArtifactIntegrations(a.id);
  const push = useSendToJira(a.id);
  const queuedStory = useOutboxForArtifact(a);
  const [error, setError] = useState<string | null>(null);
  if (overview.data?.mode === "off") return null;
  const jira = links.data?.find((l) => l.system === "jira");
  const others = links.data?.filter((l) => l.system !== "jira") ?? [];
  const canHandOver = a.type === "story" && !!a.project_id && !jira && (a.status === "approved" || a.status === "handed_over");
  if (!links.data?.length && !canHandOver) return null;

  return (
    <section className="ext-box" aria-label="Systemy zewnętrzne">
      {[...(jira ? [jira] : []), ...others].map((link) => (
        <div key={link.id} className="ext-link">
          <div className="row">
            <b>
              {SYSTEM_LABEL[link.system]} · {link.external_id}
            </b>
            <SimulationBadge live={!link.simulated} system={link.system} />
            <SyncChip link={link} />
            <RemoteState link={link} />
          </div>
          {link.message && <p className="small error">{link.message}</p>}
          <SyncDiff link={link} />
          <SyncHistory link={link} />
          <div className="row">
            <SyncActions link={link} editable={editable} onDone={onDone} />
            <span className="small muted">ostatnia synchronizacja {formatDate(link.last_synced_at)}</span>
          </div>
        </div>
      ))}
      {canHandOver && (
        <div className="row">
          <span className="small">
            Storka jest zatwierdzona — można ją przekazać do realizacji w Jirze{" "}
            <SimulationBadge live={overview.data?.mode === "live"} system="jira" />
          </span>
          {editable && !queuedStory && (
            <button
              className="btn sm pri"
              disabled={push.isPending}
              onClick={() => {
                setError(null);
                push.mutate(false, {
                  onSuccess: () => onDone(`Zlecono przekazanie ${a.key} do Jiry — w kolejce wysyłki${overview.data?.mode === "live" ? "" : " (symulacja)"}.`),
                  onError: (e) => setError(e.message),
                });
              }}
            >
              Przekaż do Jiry
            </button>
          )}
          {queuedStory && <JobState job={queuedStory} editable={editable} onDone={onDone} />}
          {error && <span className="error small">{error}</span>}
        </div>
      )}
    </section>
  );
}

/** Otwarte zadanie „przekaż do Jiry” storki, której jeszcze nie ma w Jirze (powiązanie powstaje po wysłaniu). */
function useOutboxForArtifact(a: Artifact): OutboxJob | undefined {
  const jobs = useOutbox(a.type === "story" ? (a.project_id ?? undefined) : undefined);
  return jobs.data?.find((j) => j.artifact_id === a.id && j.action === "push_story" && j.status !== "sent");
}
