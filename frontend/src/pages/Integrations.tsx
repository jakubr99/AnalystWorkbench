import { useState } from "react";
import { Link, useOutletContext, useParams } from "react-router-dom";
import { getUserEmail, type ExternalItem, type ExternalLink, type IntegrationSystem, type Schemas } from "../api/client";
import {
  useArtifacts,
  useExternalItem,
  useExternalItems,
  useImportItem,
  useIntegrationLinks,
  useIntegrations,
  useLinkItem,
  useProcesses,
  usePublishPage,
  useSimulation,
  useUnlink,
} from "../api/hooks";
import { confirmDialog } from "../components/ConfirmDialog";
import { RemoteState, SimulationBadge, SyncActions, SyncChip, SyncDiff, SyncHistory } from "../components/Integrations";
import { RichContent } from "../components/RichText";
import { canEdit, DIRECTION_LABEL, formatDate, SYSTEM_GENITIVE, SYSTEM_LABEL, SYSTEM_LOCATIVE, TYPE_LABEL } from "../lib/labels";
import { useMyRole } from "../lib/context";
import { useOpenArtifact } from "../lib/navigation";

const SYSTEMS: IntegrationSystem[] = ["jira", "confluence", "teams"];
const LIBRARY_IMPORT: Schemas["ArtifactType"][] = ["decision", "rule", "term", "nfr", "component", "data_object"];

const SYSTEM_ABOUT: Record<IntegrationSystem, string> = {
  jira: "Jira: zgłoszenia (storki do realizacji). Zatwierdzoną storkę z AWB przekazujesz do Jiry, a zgłoszenie z Jiry możesz zaimportować jako storkę.",
  confluence:
    "Confluence: strony z dokumentacją. Z AWB publikujesz rejestr pytań i specyfikację bieżącego procesu (wybranego u góry), a istniejące strony możesz zaimportować do biblioteki.",
  teams:
    "Teams: nagrania i transkrypty spotkań, tylko do odczytu. Transkrypty nie są dodawane ręcznie — system sam je udostępnia po spotkaniu. W symulacji to 6 przykładowych spotkań z bazy transkryptów; w wersji docelowej AWB pobierze je z Teams przez API. Do ekstrakcji propozycji transkrypt wczytujesz jako źródło (Źródła → „Z Teams (symulacja)”).",
};

function useToast() {
  const [toast, setToast] = useState<string | null>(null);
  const show = (msg: string) => {
    setToast(msg);
    setTimeout(() => setToast((t) => (t === msg ? null : t)), 6000);
  };
  return [toast, show] as const;
}

/** Integracje z Jirą, Confluence i Teams — w tej wersji symulowane (ADR-21). */
export function Integrations() {
  const { workspaceId, projectId } = useParams();
  const overview = useIntegrations(projectId);
  const role = useMyRole(workspaceId);
  const editable = canEdit(role);
  const [system, setSystem] = useState<IntegrationSystem>("jira");
  const [toast, show] = useToast();
  const { currentProcess } = useOutletContext<{ currentProcess?: string }>();

  if (overview.isPending) return <p className="muted">Ładowanie…</p>;
  if (overview.isError) return <p className="error">{overview.error.message}</p>;
  if (overview.data.mode === "off")
    return (
      <>
        <h1>Integracje</h1>
        <p className="empty">Integracje są wyłączone w konfiguracji serwera (AWB_INTEGRATIONS_MODE=off).</p>
      </>
    );
  const info = overview.data.systems.find((s) => s.system === system)!;

  return (
    <>
      <h1 className="row" style={{ gap: 10 }}>
        Integracje <SimulationBadge />
      </h1>
      <div className="notice sim-notice" role="note">
        <b>Tryb symulacji.</b> Jira, Confluence i Teams są tu imitowane przez aplikację: dane są fikcyjne, odpowiedzi
        mają opóźnienie, a awarię można włączyć na żądanie. <b>Nic nie trafia do prawdziwych systemów.</b> Docelowo te
        same ekrany będą działać z prawdziwym API — po zmianie konfiguracji serwera.
      </div>
      <p className="lead wide">
        AWB jest źródłem prawdy dla treści wymagań, Jira — dla realizacji (ADR-13). Zatwierdzone storki przekazujesz do
        Jiry, rejestr pytań i specyfikację procesu publikujesz w Confluence; z systemów pobierasz zgłoszenia, strony i
        transkrypty spotkań. Zmiany po każdej stronie widać jako stan synchronizacji — decyzję, co przyjąć, podejmuje
        analityk.
      </p>

      <LinksSection projectId={projectId!} editable={editable} onDone={show} />

      <h2>Systemy</h2>
      <div className="subtabs" role="tablist" aria-label="Systemy zewnętrzne">
        {SYSTEMS.map((s) => {
          const st = overview.data.systems.find((x) => x.system === s);
          return (
            <button key={s} role="tab" aria-selected={system === s} className={system === s ? "on" : ""} onClick={() => setSystem(s)}>
              <span className={`dot ${st?.available ? "ok" : "danger"}`} aria-hidden="true" />
              {SYSTEM_LABEL[s]}
            </button>
          );
        })}
      </div>
      <p className="small muted hint">{SYSTEM_ABOUT[system]}</p>
      <SystemToolbar projectId={projectId!} info={info} editable={editable} onDone={show} />
      {system === "confluence" && editable && <PublishBar projectId={projectId!} currentProcess={currentProcess} onDone={show} />}
      <SystemPanel key={system} projectId={projectId!} system={system} editable={editable} onDone={show} />
      {toast && (
        <div className="toast" role="status">
          {toast}
        </div>
      )}
    </>
  );
}

function LinksSection({ projectId, editable, onDone }: { projectId: string; editable: boolean; onDone: (m: string) => void }) {
  const links = useIntegrationLinks(projectId);
  const unlink = useUnlink();
  const open = useOpenArtifact();
  // Uwaga 6 z przeglądu 0.12.0: domyślnie to, co wymaga decyzji; zsynchronizowane osobno, jako historia.
  const [filter, setFilter] = useState<"attention" | "synced">("attention");
  const all = links.data ?? [];
  const attention = all.filter((l) => l.sync_status !== "synced");
  const synced = all.filter((l) => l.sync_status === "synced");
  const visible = filter === "attention" ? attention : synced;
  return (
    <section aria-label="Powiązania i synchronizacja">
      <h2>Powiązania i synchronizacja</h2>
      <div className="filters">
        <button className={`f${filter === "attention" ? " on" : ""}`} aria-pressed={filter === "attention"} onClick={() => setFilter("attention")}>
          Do podjęcia<span className="n">{attention.length}</span>
        </button>
        <button className={`f${filter === "synced" ? " on" : ""}`} aria-pressed={filter === "synced"} onClick={() => setFilter("synced")}>
          Zsynchronizowane (historia)<span className="n">{synced.length}</span>
        </button>
        {links.isFetching && <span className="small muted">Sprawdzanie stanu w systemach…</span>}
      </div>
      <p className="small muted hint">
        {filter === "attention"
          ? "„Do podjęcia” to powiązania, które nie są zsynchronizowane: ktoś zmienił treść po stronie systemu zewnętrznego albo w AWB, wystąpił konflikt (zmiany po obu stronach) lub system nie odpowiedział. Takie powiązanie rozstrzygasz przyciskami przy nim: przyjmij zmiany, wyślij wersję z AWB albo nadpisz."
          : "Powiązania zgodne z systemem zewnętrznym. W „Historii synchronizacji” przy każdym z nich zobaczysz, kto, kiedy i jaki zakres różnic przeniósł."}
      </p>
      {links.isError && <p className="error">{links.error.message}</p>}
      {links.data && all.length === 0 && (
        <p className="empty">
          Brak powiązań. Przekaż zatwierdzoną storkę do Jiry (przycisk w panelu storki), zaimportuj zgłoszenie z Jiry albo
          opublikuj rejestr pytań w Confluence.
        </p>
      )}
      {links.data && all.length > 0 && visible.length === 0 && (
        <p className="empty">
          {filter === "attention" ? "Nic do podjęcia — wszystkie powiązania są zsynchronizowane." : "Żadne powiązanie nie jest jeszcze zsynchronizowane."}
        </p>
      )}
      <div className="ext-links">
        {visible.map((link) => (
          <LinkRow key={link.id} link={link} editable={editable} onDone={onDone} onOpen={open} onUnlink={async () => {
            const ok = await confirmDialog({
              title: "Odłączyć powiązanie?",
              message: `${link.subject_label} przestanie być powiązane z ${link.external_id}. Element w ${SYSTEM_LOCATIVE[link.system]} zostanie bez zmian.`,
              confirmLabel: "Odłącz",
              danger: true,
            });
            if (!ok) return;
            unlink.mutate(link.id, { onSuccess: () => onDone(`Odłączono ${link.external_id}.`), onError: (e) => onDone(e.message) });
          }} />
        ))}
      </div>
    </section>
  );
}

function LinkRow(props: { link: ExternalLink; editable: boolean; onDone: (m: string) => void; onOpen: (id: string) => void; onUnlink: () => void }) {
  const { link } = props;
  return (
    <div className="ext-link" data-link={link.external_id}>
      <div className="row">
        <span className="chip">{SYSTEM_LABEL[link.system]}</span>
        <b>{link.external_id}</b>
        <span className="muted">↔</span>
        {link.artifact ? (
          <button className="btn link" onClick={() => props.onOpen(link.artifact!.id)}>
            {link.subject_label}
          </button>
        ) : (
          <span>{link.subject_label}</span>
        )}
        <SyncChip link={link} />
        <span className="spacer" />
        <span className="small muted">{DIRECTION_LABEL[link.direction]}</span>
      </div>
      <div className="row">
        <RemoteState link={link} />
        <span className="small muted">ostatnia synchronizacja {formatDate(link.last_synced_at)}</span>
        {link.external_url && <span className="small muted ext-url" title="Adres w systemie (symulowany — nie otwiera się)">{link.external_url}</span>}
      </div>
      {link.message && <p className="small error">{link.message}</p>}
      <SyncDiff link={link} />
      <SyncHistory link={link} />
      <div className="row">
        <SyncActions link={link} editable={props.editable} onDone={props.onDone} />
        <span className="spacer" />
        {props.editable && (
          <button className="btn sm ghost danger" onClick={props.onUnlink}>
            Odłącz
          </button>
        )}
      </div>
    </div>
  );
}

function SystemToolbar(props: { projectId: string; info: Schemas["IntegrationSystemOut"]; editable: boolean; onDone: (m: string) => void }) {
  const { info } = props;
  const sim = useSimulation(props.projectId, info.system);
  return (
    <div className="sim-toolbar row" aria-label={`Stan systemu ${info.label}`}>
      <span className={`chip ${info.available ? "ok" : "danger"}`}>{info.available ? "dostępny" : "niedostępny (symulowana awaria)"}</span>
      <span className="small muted">
        {info.base_url} · opóźnienie ok. {info.latency_ms} ms · {info.can_write ? "odczyt i zapis" : "tylko odczyt"}
      </span>
      <span className="spacer" />
      {props.editable && (
        <>
          <button
            className="btn sm"
            disabled={sim.outage.isPending}
            onClick={() =>
              sim.outage.mutate(info.available, {
                onSuccess: () => props.onDone(info.available ? `Symulacja: ${info.label} nie odpowiada.` : `Symulacja: ${info.label} znów działa.`),
              })
            }
          >
            {info.available ? "Symuluj awarię" : "Zakończ awarię"}
          </button>
          <button
            className="btn sm ghost"
            disabled={sim.reset.isPending}
            onClick={async () => {
              const ok = await confirmDialog({
                title: "Przywrócić dane symulacji?",
                message: `Dane startowe symulacji ${info.label} zostaną przywrócone. Elementy utworzone z AWB znikną z symulowanego systemu.`,
                confirmLabel: "Przywróć",
                danger: true,
              });
              if (ok) sim.reset.mutate(undefined, { onSuccess: () => props.onDone(`Przywrócono dane startowe symulacji ${info.label}.`) });
            }}
          >
            Przywróć dane symulacji
          </button>
        </>
      )}
    </div>
  );
}

function PublishBar({ projectId, currentProcess, onDone }: { projectId: string; currentProcess?: string; onDone: (m: string) => void }) {
  const processes = useProcesses(projectId);
  const publish = usePublishPage(projectId);
  const [error, setError] = useState<string | null>(null);
  const run = (body: Schemas["IntegrationPublish"]) => {
    setError(null);
    publish.mutate(body, {
      onSuccess: (l) => onDone(`Opublikowano w Confluence: „${l.remote_title}” (strona ${l.external_id}).`),
      onError: (e) => setError(e.message),
    });
  };
  const chosen = currentProcess ?? processes.data?.[0]?.id ?? "";
  const chosenName = processes.data?.find((p) => p.id === chosen)?.name;
  return (
    <div className="row publish-bar">
      <span className="small muted">Publikuj z AWB:</span>
      <button className="btn sm" disabled={publish.isPending} onClick={() => run({ subject: "question_register", force: false })}>
        Opublikuj rejestr pytań
      </button>
      <button className="btn sm" disabled={publish.isPending || !chosen} onClick={() => run({ subject: "process_spec", process_id: chosen, force: false })}>
        Opublikuj specyfikację procesu{chosenName ? ` „${chosenName}”` : ""}
      </button>
      {publish.isPending && <span className="small muted">Łączenie z Confluence…</span>}
      {error && <span className="error small">{error}</span>}
    </div>
  );
}

function SystemPanel(props: { projectId: string; system: IntegrationSystem; editable: boolean; onDone: (m: string) => void }) {
  const items = useExternalItems(props.projectId, props.system);
  const [selected, setSelected] = useState<string>();
  const current = selected ?? items.data?.[0]?.external_id;
  return (
    <div className="ext-split">
      <div className="ext-list" role="list" aria-label={`Elementy w ${SYSTEM_LOCATIVE[props.system]}`}>
        {items.isPending && <p className="muted">Łączenie z {SYSTEM_GENITIVE[props.system]}…</p>}
        {items.isError && <p className="error">{items.error.message}</p>}
        {items.data?.map((i) => (
          <button
            key={i.external_id}
            role="listitem"
            className={`ext-item${i.external_id === current ? " on" : ""}`}
            onClick={() => setSelected(i.external_id)}
          >
            <span className="row">
              <b>{props.system === "teams" ? formatDate(i.updated_at!) : i.external_id}</b>
              {typeof i.fields.issue_type === "string" && <span className="chip">{i.fields.issue_type}</span>}
              {i.status && <span className="chip">{i.status}</span>}
              {i.linked && <span className="chip brand">AWB: {i.linked.artifact?.key ?? i.linked.subject_label}</span>}
            </span>
            <span className="t">{i.title}</span>
          </button>
        ))}
      </div>
      {current && <Preview {...props} externalId={current} />}
    </div>
  );
}

function Preview(props: { projectId: string; system: IntegrationSystem; externalId: string; editable: boolean; onDone: (m: string) => void }) {
  const item = useExternalItem(props.projectId, props.system, props.externalId);
  if (item.isPending) return <div className="ext-preview muted">Łączenie z {SYSTEM_GENITIVE[props.system]}…</div>;
  if (item.isError) return <div className="ext-preview error">{item.error.message}</div>;
  const i = item.data;
  return (
    <article className={`ext-preview sys-${props.system}`} aria-label={`Podgląd w ${SYSTEM_LOCATIVE[props.system]}`}>
      <div className="ext-preview-head">
        <span className="small">
          Podgląd: {SYSTEM_LABEL[props.system]} <SimulationBadge />
        </span>
        <span className="small muted ext-url" title="Adres symulowany — nie otwiera się">
          {i.url}
        </span>
      </div>
      {props.system === "jira" && <JiraIssue i={i} />}
      {props.system === "confluence" && <ConfluencePage i={i} />}
      {props.system === "teams" && <TeamsMeeting i={i} projectId={props.projectId} />}
      <ItemActions {...props} i={i} />
    </article>
  );
}

function JiraIssue({ i }: { i: ExternalItem }) {
  const f = i.fields as Record<string, unknown>;
  const comments = ((i.detail as Record<string, unknown>).comments ?? []) as { author: { displayName: string }; created: string; body: string }[];
  const fields: [string, unknown][] = [
    ["Typ", f.issue_type],
    ["Status", i.status],
    ["Sprint", f.sprint],
    ["Przypisany", f.assignee],
    ["Zgłaszający", f.reporter],
    ["Priorytet", f.priority],
    ["Story points", f.story_points],
    ["Epik", f.epic],
    ["Etykiety", (f.labels as string[] | undefined)?.join(", ")],
  ];
  return (
    <>
      <h3>
        <span className="muted">{i.external_id}</span> {i.title}
      </h3>
      <dl className="ext-fields">
        {fields.map(([k, v]) => (
          <div key={k}>
            <dt>{k}</dt>
            <dd>{v === null || v === undefined || v === "" ? "—" : String(v)}</dd>
          </div>
        ))}
      </dl>
      <h4>Opis</h4>
      <p className="pre">{i.description || "—"}</p>
      <h4>Kryteria akceptacji</h4>
      {i.acceptance_criteria.length ? (
        <ol>
          {i.acceptance_criteria.map((c, n) => (
            <li key={n}>{c}</li>
          ))}
        </ol>
      ) : (
        <p className="muted">—</p>
      )}
      <h4>Komentarze ({comments.length})</h4>
      {comments.map((c, n) => (
        <div key={n} className="ext-comment">
          <span className="small muted">
            {c.author.displayName} · {formatDate(c.created)}
          </span>
          <p>{c.body}</p>
        </div>
      ))}
    </>
  );
}

function ConfluencePage({ i }: { i: ExternalItem }) {
  const f = i.fields as Record<string, unknown>;
  return (
    <>
      <h3>{i.title}</h3>
      <p className="small muted">
        Przestrzeń {String(f.space)} · wersja {String(f.version)} · {String(f.author ?? "")}
        {i.updated_at && ` · ${formatDate(i.updated_at)}`}
        {typeof f.parent === "string" && ` · strona nadrzędna: ${f.parent}`}
      </p>
      <RichContent value={i.body_html} />
    </>
  );
}

async function downloadFile(projectId: string, externalId: string, filename: string) {
  const headers: Record<string, string> = {};
  const email = getUserEmail();
  if (email) headers["X-User-Email"] = email;
  const resp = await fetch(`/api/v1/projects/${projectId}/integrations/teams/items/${externalId}/file`, { headers });
  if (!resp.ok) throw new Error("Nie udało się pobrać pliku.");
  const url = URL.createObjectURL(await resp.blob());
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  a.click();
  URL.revokeObjectURL(url);
}

function TeamsMeeting({ i, projectId }: { i: ExternalItem; projectId: string }) {
  const { workspaceId } = useParams();
  const f = i.fields as Record<string, unknown>;
  const d = i.detail as { format?: string; segments?: { start: string; speaker: string | null; text: string }[] };
  const [error, setError] = useState<string | null>(null);
  return (
    <>
      <h3>{i.title}</h3>
      <p className="small muted">
        {formatDate(String(f.start))} · {String(f.duration_min)} min · organizator: {String(f.organizer)}
      </p>
      <p className="small">Uczestnicy: {(f.participants as string[]).join(", ")}</p>
      <div className="row">
        <button className="btn sm" onClick={() => downloadFile(projectId, i.external_id, String(f.file)).catch((e) => setError(e.message))}>
          Pobierz transkrypt ({String(f.file)})
        </button>
        <span className="small muted">format: {d.format?.toUpperCase()} · {d.segments?.length ?? 0} wypowiedzi</span>
        {error && <span className="error small">{error}</span>}
      </div>
      <p className="small muted">
        Propozycje storek i pytań z tego transkryptu wyodrębnisz w <Link to={`/w/${workspaceId}/p/${projectId}/zrodla`}>Źródłach</Link>{" "}
        (zakładka „Z Teams (symulacja)”) — to jedyna droga, żeby transkrypt trafił do skrzynki propozycji.
      </p>
      <ol className="transcript">
        {d.segments?.map((s, n) => (
          <li key={n}>
            <span className="small muted">{s.start}</span> <b>{s.speaker ?? "—"}</b>
            <p>{s.text}</p>
          </li>
        ))}
      </ol>
    </>
  );
}

function ItemActions(props: { projectId: string; system: IntegrationSystem; i: ExternalItem; editable: boolean; onDone: (m: string) => void }) {
  const { i, system } = props;
  const processes = useProcesses(props.projectId);
  const stories = useArtifacts(props.projectId, { type: ["story"] });
  const importItem = useImportItem(props.projectId, system);
  const linkItem = useLinkItem(props.projectId, system);
  const sim = useSimulation(props.projectId, system);
  const steps = (processes.data ?? []).flatMap((p) => p.steps.map((s) => ({ ...s, process: p.name })));
  const [stepId, setStepId] = useState("");
  const [type, setType] = useState<Schemas["ArtifactType"]>("decision");
  const [storyId, setStoryId] = useState("");
  const [error, setError] = useState<string | null>(null);
  if (!props.editable) return null;
  const fail = (e: Error) => setError(e.message);
  const busy = importItem.isPending || linkItem.isPending || sim.remoteChange.isPending;
  const gen = SYSTEM_GENITIVE[system];
  const loc = SYSTEM_LOCATIVE[system];
  return (
    <div className="ext-actions">
      {i.linked ? (
        <p className="small">
          Powiązane z AWB: <b>{i.linked.subject_label}</b> — stan synchronizacji w sekcji „Powiązania i synchronizacja”.
        </p>
      ) : system === "jira" ? (
        <>
          <div className="row">
            <select aria-label="Krok procesu dla importowanej storki" value={stepId || steps[0]?.id || ""} onChange={(e) => setStepId(e.target.value)}>
              {steps.map((s) => (
                <option key={s.id} value={s.id}>
                  {s.code} · {s.name}
                </option>
              ))}
            </select>
            <button
              className="btn sm pri"
              disabled={busy}
              onClick={() =>
                importItem.mutate(
                  { externalId: i.external_id, step_id: stepId || steps[0]?.id },
                  { onSuccess: (l) => props.onDone(`Zaimportowano ${i.external_id} jako storkę ${l.artifact?.key}.`), onError: fail },
                )
              }
            >
              Importuj do AWB jako storkę
            </button>
          </div>
          <div className="row">
            <select aria-label="Storka do powiązania" value={storyId} onChange={(e) => setStoryId(e.target.value)}>
              <option value="">— istniejąca storka —</option>
              {stories.data?.map((s) => (
                <option key={s.id} value={s.id}>
                  {s.key} · {s.title}
                </option>
              ))}
            </select>
            <button
              className="btn sm"
              disabled={busy || !storyId}
              onClick={() =>
                linkItem.mutate(
                  { externalId: i.external_id, artifactId: storyId },
                  { onSuccess: (l) => props.onDone(`Powiązano ${i.external_id} z ${l.artifact?.key}.`), onError: fail },
                )
              }
            >
              Powiąż z istniejącą storką
            </button>
          </div>
        </>
      ) : system === "confluence" ? (
        <div className="row">
          <select aria-label="Typ elementu biblioteki" value={type} onChange={(e) => setType(e.target.value as Schemas["ArtifactType"])}>
            {LIBRARY_IMPORT.map((t) => (
              <option key={t} value={t}>
                {TYPE_LABEL[t]}
              </option>
            ))}
          </select>
          <button
            className="btn sm pri"
            disabled={busy}
            onClick={() =>
              importItem.mutate(
                { externalId: i.external_id, type },
                { onSuccess: (l) => props.onDone(`Zaimportowano stronę jako ${l.artifact?.key}.`), onError: fail },
              )
            }
          >
            Importuj do biblioteki
          </button>
        </div>
      ) : null}
      {system !== "teams" && (
        <div className="row">
          <button
            className="btn sm ghost"
            disabled={busy}
            onClick={() =>
              sim.remoteChange.mutate(i.external_id, {
                onSuccess: () => props.onDone(`Symulacja: ktoś zmienił ${i.external_id} w ${loc}.`),
                onError: fail,
              })
            }
          >
            Symuluj zmianę w {loc}
          </button>
          <span className="small muted">
            {system === "jira"
              ? "zespół przesuwa status i sprint, a PO dopisuje kryterium akceptacji"
              : "ktoś dopisuje akapit na stronie"}
          </span>
        </div>
      )}
      {busy && <span className="small muted">Łączenie z {gen}…</span>}
      {error && <p className="error small">{error}</p>}
    </div>
  );
}
