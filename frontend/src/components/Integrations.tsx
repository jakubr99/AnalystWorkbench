import { htmlDiff, wordDiff, type Piece } from "../lib/wordDiff";
import { confirmDialog } from "./ConfirmDialog";
import { useState } from "react";
import type { Artifact, ExternalLink } from "../api/client";
import { useArtifactIntegrations, useIntegrations, usePushToJira, useSyncLink } from "../api/hooks";
import { formatDate, SYNC_TONE, syncLabel, SYSTEM_GENITIVE, SYSTEM_LABEL, SYSTEM_LOCATIVE } from "../lib/labels";

/** Wyraźne oznaczenie, że systemy zewnętrzne są symulowane (dane fikcyjne, nic nie wychodzi poza aplikację). */
export function SimulationBadge() {
  return (
    <span className="chip sim" title="Jira, Confluence i Teams są imitowane w aplikacji — dane fikcyjne, nic nie trafia do prawdziwych systemów.">
      symulacja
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
function DiffRows({ diff, where }: { diff: Diff[]; where: string }) {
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

/** Przyciski synchronizacji zależne od stanu: wyślij / przyjmij, przy konflikcie z wyborem strony. */
export function SyncActions({ link, editable, onDone }: { link: ExternalLink; editable: boolean; onDone: (msg: string) => void }) {
  const sync = useSyncLink();
  const [error, setError] = useState<string | null>(null);
  if (!editable) return null;
  const gen = SYSTEM_GENITIVE[link.system];
  const loc = SYSTEM_LOCATIVE[link.system];
  const run = (direction: "push" | "pull", force = false) => {
    setError(null);
    // mutateAsync, nie mutate z wywołaniami zwrotnymi: po synchronizacji wiersz znika z listy „Do podjęcia”
    // (przegląd 0.12.0, uwaga 6), a wywołania zwrotne mutate nie działają po odmontowaniu komponentu.
    sync.mutateAsync({ id: link.id, direction, force }).then(
      () => onDone(direction === "push" ? `Wysłano zmiany do ${gen} (${link.external_id}).` : `Przyjęto zmiany z ${gen} (${link.external_id}).`),
      (e: Error) => setError(e.message),
    );
  };
  const canPull = link.subject_type === "artifact";
  const s = link.sync_status;
  return (
    <span className="row sync-actions">
      {s === "local_changes" && (
        <button className="btn sm pri" disabled={sync.isPending} onClick={() => run("push")}>
          Wyślij zmiany do {gen}
        </button>
      )}
      {s === "remote_changes" && canPull && (
        <button className="btn sm pri" disabled={sync.isPending} onClick={() => run("pull")}>
          Przyjmij zmiany z {gen}
        </button>
      )}
      {(s === "remote_changes" || s === "conflict") && (
        <button
          className="btn sm"
          disabled={sync.isPending}
          onClick={async () => {
            if (await confirmDialog({ title: "Nadpisać zmiany?", message: `Zmiany wprowadzone w ${loc} zostaną nadpisane wersją z AWB.`, confirmLabel: "Nadpisz", danger: true }))
              run("push", true);
          }}
        >
          Nadpisz wersją z AWB
        </button>
      )}
      {s === "conflict" && canPull && (
        <button
          className="btn sm"
          disabled={sync.isPending}
          onClick={async () => {
            if (await confirmDialog({ title: "Nadpisać zmiany w AWB?", message: `Zmiany w AWB zostaną nadpisane wersją z ${gen}. Powstanie nowa wersja artefaktu.`, confirmLabel: "Nadpisz", danger: true }))
              run("pull", true);
          }}
        >
          Przyjmij wersję z {gen}
        </button>
      )}
      {sync.isPending && <span className="small muted">Łączenie z {gen}…</span>}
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
  const push = usePushToJira(a.id);
  const [error, setError] = useState<string | null>(null);
  if (overview.data?.mode !== "mock" && overview.data?.mode !== undefined) return null;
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
            <SimulationBadge />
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
            Storka jest zatwierdzona — można ją przekazać do realizacji w Jirze <SimulationBadge />
          </span>
          {editable && (
            <button
              className="btn sm pri"
              disabled={push.isPending}
              onClick={() => {
                setError(null);
                push.mutate(false, {
                  onSuccess: (l) => onDone(`Przekazano ${a.key} do Jiry jako ${l.external_id} (symulacja).`),
                  onError: (e) => setError(e.message),
                });
              }}
            >
              {push.isPending ? "Łączenie z Jirą…" : "Przekaż do Jiry"}
            </button>
          )}
          {error && <span className="error small">{error}</span>}
        </div>
      )}
    </section>
  );
}
