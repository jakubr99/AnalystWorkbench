import { IntegrationConnection, modeSummary } from "./IntegrationConnection";
import { useState } from "react";
import { Link, useParams } from "react-router-dom";
import type { IntegrationSettings, Schemas } from "../api/client";
import {
  useArtifacts,
  useCheckChanges,
  useConfluencePages,
  useConfluenceSpaces,
  useFetchJira,
  useIntegrationSettings,
  useOutbox,
  useProcesses,
  usePublish,
  useSaveIntegrationSettings,
} from "../api/hooks";
import { LIBRARY_TYPES, pluralPl, SYSTEM_LABEL } from "../lib/labels";
import { JobState } from "./Integrations";

/**
 * Integracje przez skrzynkę propozycji (iteracja 14, ADR-30): „Pobierz z Jiry” i „Sprawdź zmiany” — wynik trafia do
 * skrzynki, nic nie zmienia modelu bez decyzji analityka.
 */
export function InboxBar({ projectId, editable, onDone }: { projectId: string; editable: boolean; onDone: (m: string) => void }) {
  const { workspaceId } = useParams();
  const settings = useIntegrationSettings(projectId);
  const fetchJira = useFetchJira(projectId);
  const check = useCheckChanges(projectId);
  const [types, setTypes] = useState<string[] | null>(null);
  const [result, setResult] = useState<{ text: string; system?: string } | null>(null);
  const [error, setError] = useState<string | null>(null);
  if (!editable) return null;
  const chosen = types ?? settings.data?.jira_issue_types ?? ["Story"];
  const available = settings.data?.issue_types_available ?? ["Story"];
  const toggle = (t: string) => setTypes(chosen.includes(t) ? chosen.filter((x) => x !== t) : [...chosen, t]);
  const busy = fetchJira.isPending || check.isPending;
  const proposals = `/w/${workspaceId}/p/${projectId}/propozycje`;
  return (
    <section className="inbox-bar" aria-label="Z systemów do skrzynki propozycji">
      <h2>Z systemów do skrzynki propozycji</h2>
      <p className="small muted" style={{ margin: 0 }}>
        Nic z Jiry i Confluence nie zmienia storek samo — wyniki trafiają do skrzynki propozycji, gdzie decydujesz.
      </p>
      <div className="inbox-cards">
        <div className="inbox-card" role="group" aria-label="Nowe zgłoszenia z Jiry">
          <h3>Nowe zgłoszenia z Jiry</h3>
          <p className="small muted">
            Zgłoszenia, których nie ma jeszcze w AWB, trafią do skrzynki jako propozycje nowych storek. Zgłoszenia usunięte w
            Jirze znikają ze skrzynki.
          </p>
        <div className="row">
        <span className="small muted" id="jira-issue-types">
          Typy zgłoszeń:
        </span>
        <span className="toggle-pills" role="group" aria-labelledby="jira-issue-types">
          {available.map((t) => (
            <label key={t} className="toggle-pill">
              <input type="checkbox" checked={chosen.includes(t)} onChange={() => toggle(t)} />
              <span aria-hidden="true" className="tick">
                ✓
              </span>
              {t}
            </label>
          ))}
        </span>
        </div>

          <div className="row">
        <button
          className="btn pri sm"
          disabled={busy || chosen.length === 0}
          onClick={() => {
            setError(null);
            fetchJira.mutate(chosen, {
              onSuccess: (r) => {
                const skipped = r.linked + r.pending + r.rejected;
                const text =
                  `Pobrano z Jiry ${r.created} ${pluralPl(r.created, "propozycję", "propozycje", "propozycji")} storek` +
                  (r.without_step ? ` (bez dopasowanego kroku: ${r.without_step} — wybierzesz go przy akceptacji)` : "") +
                  (skipped ? `; pominięto ${skipped} (powiązane z AWB albo już w skrzynce)` : "") +
                  (r.withdrawn ? `; wycofano ${r.withdrawn} ${pluralPl(r.withdrawn, "propozycję", "propozycje", "propozycji")} ze zgłoszeń usuniętych w Jirze` : "") +
                  "." +
                  (r.truncated ? " W Jirze jest więcej zgłoszeń — pobrano najnowsze; kolejne pobierzesz po decyzji o tych." : "");
                setResult({ text, system: "jira" });
                onDone(text);
              },
              onError: (e) => setError(e.message),
            });
          }}
        >
          Pobierz nowe zgłoszenia
        </button>
          </div>
        </div>
        <div className="inbox-card" role="group" aria-label="Zmiany w powiązanych elementach">
          <h3>Zmiany w powiązanych elementach</h3>
          <p className="small muted">
            Porównuje storki powiązane z Jirą i Confluence z tym, co jest w systemach. Zmiany, konflikty i usunięcia trafią do
            skrzynki jako propozycje aktualizacji, z widokiem różnic.
          </p>
          <div className="row">
        <button
          className="btn pri sm"
          disabled={busy}
          onClick={() => {
            setError(null);
            check.mutate(undefined, {
              onSuccess: (r) => {
                const gone = r.withdrawn ? ` Wycofano ${r.withdrawn} ${pluralPl(r.withdrawn, "propozycję", "propozycje", "propozycji")} ze zgłoszeń usuniętych w Jirze.` : "";
                const text = r.unavailable.length
                  ? `Nie wszystkie systemy odpowiedziały: ${r.unavailable.join(" ")}`
                  : r.created
                    ? `Sprawdzono ${r.checked} ${pluralPl(r.checked, "powiązanie", "powiązania", "powiązań")}: ${r.created} ${pluralPl(r.created, "propozycja", "propozycje", "propozycji")} aktualizacji${r.conflicts ? `, w tym konflikty: ${r.conflicts}` : ""}${r.missing ? `, usunięte w systemie: ${r.missing}` : ""}.${gone}`
                    : `Sprawdzono ${r.checked} powiązań — brak nowych zmian w systemach${r.pending ? ` (czekające propozycje: ${r.pending})` : ""}.${gone}`;
                setResult({ text });
                onDone(text);
              },
              onError: (e) => setError(e.message),
            });
          }}
        >
          Sprawdź zmiany
        </button>
          </div>
        </div>
      </div>
      {busy && <p className="small muted">Łączenie z systemami…</p>}
      {result && (
        <p className="small" role="note" aria-label="Wynik">
          {result.text} <Link to={result.system ? `${proposals}?pochodzenie=${result.system}` : proposals}>Otwórz skrzynkę propozycji</Link>
        </p>
      )}
      {error && <p className="error small">{error}</p>}
    </section>
  );
}

/** Kolejka wysyłki (outbox): w kolejce / ponawianie / wysłane / błąd, z ręcznym ponowieniem. */
export function OutboxSection({ projectId, editable, onDone }: { projectId: string; editable: boolean; onDone: (m: string) => void }) {
  const jobs = useOutbox(projectId);
  const all = jobs.data ?? [];
  const open = all.filter((j) => j.status !== "sent");
  return (
    <section aria-label="Kolejka wysyłki">
      <h2>
        Kolejka wysyłki {open.length > 0 && <span className="chip warn">{open.length} do wysłania</span>}
      </h2>
      <p className="small muted hint">
        Wszystko, co wysyłasz z AWB do Jiry i Confluence, trafia najpierw tutaj. Gdy system nie odpowiada, wysyłka ponawia się
        sama po 1, 5, 15 i 60 minutach; po 5 nieudanych próbach czeka na „Ponów teraz”. Odrzucenie przez system (np. za długi
        tytuł) nie jest ponawiane — popraw przyczynę i ponów.
      </p>
      {jobs.isError && <p className="error">{jobs.error.message}</p>}
      {jobs.data && all.length === 0 && <p className="empty">Kolejka jest pusta — nic jeszcze nie wysłano.</p>}
      <ul className="outbox" aria-label="Zadania wysyłki">
        {all.map((j) => (
          <li key={j.id} data-outbox={j.status}>
            <div className="row">
              <span className="chip">{SYSTEM_LABEL[j.system]}</span>
              <b>{j.subject_label}</b>
              {j.force && <span className="chip warn">z nadpisaniem</span>}
              {j.result_external_id && <span className="small muted">→ {j.result_external_id}</span>}
              <span className="spacer" />
              {j.requested_by_name && <span className="small muted">zlecił(a): {j.requested_by_name}</span>}
            </div>
            <JobState job={j} editable={editable} onDone={onDone} />
          </li>
        ))}
      </ul>
    </section>
  );
}

type Mapping = { match: string; step_id: string };

/**
 * Ustawienia integracji projektu na ekranie Integracje: tylko podsumowanie i „Sprawdź połączenie”. Zmienia je
 * administrator systemu w Administracji (`IntegrationSettingsEditor`).
 */
export function IntegrationSettingsPanel({ projectId, onDone }: { projectId: string; onDone: (m: string) => void }) {
  const settings = useIntegrationSettings(projectId);
  if (!settings.data) return null;
  return (
    <details className="settings-panel" aria-label="Ustawienia integracji projektu">
      <summary>
        <b>Ustawienia integracji projektu</b>
        <span className="small muted">
          {" "}
          — tryb: {modeSummary(settings.data)} · projekt w Jirze: {settings.data.jira_project_key} ·{" "}
          {settings.data.step_mapping?.length ?? 0} {pluralPl(settings.data.step_mapping?.length ?? 0, "etykieta", "etykiety", "etykiet")} w słowniku kroków · publikacja: {settings.data.confluence_space}
          {settings.data.confluence_parent_title ? ` / ${settings.data.confluence_parent_title}` : ""}
        </span>
      </summary>
      <IntegrationConnection projectId={projectId} onDone={onDone} />
      <p className="small muted" style={{ margin: "10px 0 0" }}>
        Klucz projektu w Jirze, typy zgłoszeń, słownik etykiet i miejsce publikacji zmienia administrator systemu w
        Administracji (Struktura → projekt).
      </p>
    </details>
  );
}

/** Edytor ustawień integracji projektu — w Administracji (Struktura → projekt). */
export function IntegrationSettingsEditor({ projectId, onDone }: { projectId: string; onDone: (m: string) => void }) {
  const settings = useIntegrationSettings(projectId);
  if (!settings.data) return null;
  return <SettingsForm key={JSON.stringify(settings.data)} projectId={projectId} initial={settings.data} onDone={onDone} />;
}

function SettingsForm({ projectId, initial, onDone }: { projectId: string; initial: IntegrationSettings; onDone: (m: string) => void }) {
  const processes = useProcesses(projectId);
  const save = useSaveIntegrationSettings(projectId);
  const [mapping, setMapping] = useState<Mapping[]>(initial.step_mapping ?? []);
  const [types, setTypes] = useState<string[]>(initial.jira_issue_types ?? []);
  const [jiraKey, setJiraKey] = useState(initial.jira_project_key ?? "");
  const [space, setSpace] = useState(initial.confluence_space ?? "");
  const [parent, setParent] = useState(initial.confluence_parent_id ?? "");
  const [error, setError] = useState<string | null>(null);
  const spaces = useConfluenceSpaces(projectId);
  const pages = useConfluencePages(projectId, space || undefined);
  const steps = (processes.data ?? []).flatMap((p) => p.steps.map((s) => ({ ...s, process: p.name })));
  const ro = !initial.can_edit;
  return (
    <div className="settings-cards">
      <section className="settings-card" aria-label="Projekt w Jirze">
        <h4>Projekt w Jirze</h4>
        <div className="row">
          <input
            aria-label="Klucz projektu w Jirze"
            value={jiraKey}
            maxLength={50}
            style={{ width: 120, textTransform: "uppercase" }}
            onChange={(e) => setJiraKey(e.target.value.toUpperCase())}
          />
          <span className="small muted">klucz projektu, z którego pobieramy zgłoszenia i w którym tworzymy nowe (domyślnie klucz projektu AWB)</span>
        </div>
      </section>
      <section className="settings-card" aria-label="Typy zgłoszeń">
        <h4>Typy zgłoszeń pobieranych domyślnie z Jiry</h4>
        <div className="toggle-pills">
          {initial.issue_types_available.map((t) => (
            <label key={t} className="toggle-pill">
              <input
                type="checkbox"
                disabled={ro}
                checked={types.includes(t)}
                onChange={() => setTypes(types.includes(t) ? types.filter((x) => x !== t) : [...types, t])}
              />
              <span aria-hidden="true" className="tick">
                ✓
              </span>
              {t}
            </label>
          ))}
        </div>
      </section>
      <section className="settings-card" aria-label="Słownik etykiet">
        <h4>Słownik: etykieta lub komponent zgłoszenia → krok procesu</h4>
        <p className="small muted" style={{ margin: "0 0 6px" }}>
          Krok propozycji dobiera skrypt (bez AI): pierwsza etykieta zgłoszenia, która jest w słowniku. Bez dopasowania krok
          wybierasz przy akceptacji.
        </p>
        {mapping.map((m, n) => (
          <div key={n} className="row">
            <input
              aria-label={`Etykieta ${n + 1}`}
              value={m.match}
              placeholder="np. scoring"
              onChange={(e) => setMapping(mapping.map((x, i) => (i === n ? { ...x, match: e.target.value } : x)))}
            />
            <span className="muted">→</span>
            <select
              aria-label={`Krok dla etykiety ${n + 1}`}
              value={m.step_id}
              onChange={(e) => setMapping(mapping.map((x, i) => (i === n ? { ...x, step_id: e.target.value } : x)))}
            >
              <option value="">— krok —</option>
              {steps.map((s) => (
                <option key={s.id} value={s.id}>
                  {s.code} · {s.name}
                </option>
              ))}
            </select>
            {!ro && (
              <button className="btn sm ghost" onClick={() => setMapping(mapping.filter((_, i) => i !== n))}>
                Usuń
              </button>
            )}
          </div>
        ))}
        {!ro && (
          <button className="btn sm" onClick={() => setMapping([...mapping, { match: "", step_id: steps[0]?.id ?? "" }])}>
            Dodaj etykietę
          </button>
        )}
      </section>
      <section className="settings-card" aria-label="Miejsce publikacji w Confluence">
        <h4>Domyślne miejsce publikacji w Confluence</h4>
        <div className="row">
          <select aria-label="Domyślna przestrzeń" value={space} onChange={(e) => (setSpace(e.target.value), setParent(""))}>
            {(spaces.data ?? [{ key: space, name: space }]).map((s) => (
              <option key={s.key} value={s.key}>
                {s.name} ({s.key})
              </option>
            ))}
          </select>
          <select aria-label="Domyślna strona nadrzędna" value={parent} onChange={(e) => setParent(e.target.value)}>
            <option value="">— bez strony nadrzędnej —</option>
            {pages.data?.map((p) => (
              <option key={p.id} value={p.id}>
                {p.title}
              </option>
            ))}
          </select>
        </div>
      </section>
      {!ro && (
        <div className="row settings-foot">
          <button
            className="btn pri"
            disabled={save.isPending}
            onClick={() => {
              setError(null);
              const body: Schemas["IntegrationSettingsIn"] = {
                jira_project_key: jiraKey.trim() || null,
                jira_issue_types: types,
                step_mapping: mapping.filter((m) => m.match.trim() && m.step_id),
                confluence_space: space || null,
                confluence_parent_id: parent || null,
                confluence_parent_title: pages.data?.find((p) => p.id === parent)?.title ?? null,
              };
              save.mutate(body, { onSuccess: () => onDone("Zapisano ustawienia integracji projektu."), onError: (e) => setError(e.message) });
            }}
          >
            Zapisz ustawienia
          </button>
          {error && <span className="error small">{error}</span>}
        </div>
      )}
    </div>
  );
}

type What = "question_register" | "process_spec" | "stories" | "library";

/** „Opublikuj w Confluence…” (uwaga 122): co i gdzie. */
export function PublishButton({ projectId, currentProcess, onDone }: { projectId: string; currentProcess?: string; onDone: (m: string) => void }) {
  const [open, setOpen] = useState(false);
  return (
    <div className="row publish-bar">
      <span className="small muted">Publikuj z AWB:</span>
      <button className="btn sm pri" onClick={() => setOpen(true)}>
        Opublikuj w Confluence…
      </button>
      {open && <PublishDialog projectId={projectId} currentProcess={currentProcess} onClose={() => setOpen(false)} onDone={onDone} />}
    </div>
  );
}

function PublishDialog(props: { projectId: string; currentProcess?: string; onClose: () => void; onDone: (m: string) => void }) {
  const { projectId } = props;
  const settings = useIntegrationSettings(projectId);
  const processes = useProcesses(projectId);
  const stories = useArtifacts(projectId, { type: ["story"] });
  const library = useArtifacts(projectId, { type: LIBRARY_TYPES });
  const spaces = useConfluenceSpaces(projectId);
  const publish = usePublish(projectId);
  const [what, setWhat] = useState<What>("question_register");
  const [processId, setProcessId] = useState(props.currentProcess ?? "");
  const [chosen, setChosen] = useState<string[]>([]);
  const [title, setTitle] = useState("");
  const [space, setSpace] = useState<string | null>(null);
  const [parent, setParent] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const where = space ?? settings.data?.confluence_space ?? "";
  const defaultParent = where === settings.data?.confluence_space ? (settings.data?.confluence_parent_id ?? "") : "";
  const parentId = parent ?? defaultParent;
  const pages = useConfluencePages(projectId, where || undefined);
  const proc = processId || processes.data?.[0]?.id || "";
  const items = what === "stories" ? (stories.data ?? []).filter((a) => a.project_id === projectId) : what === "library" ? (library.data ?? []) : [];
  const toggle = (id: string) => setChosen(chosen.includes(id) ? chosen.filter((x) => x !== id) : [...chosen, id]);
  const collection = what === "stories" || what === "library";
  const submit = () => {
    setError(null);
    const parentTitle = pages.data?.find((p) => p.id === parentId)?.title ?? null;
    const body: Schemas["PublicationIn"] = {
      subject: collection ? "collection" : what,
      process_id: what === "process_spec" ? proc : null,
      kind: collection ? (what as "stories" | "library") : null,
      artifact_ids: collection ? chosen : [],
      title: collection && title.trim() ? title.trim() : null,
      space: where || null,
      parent_id: parentId || null,
      parent_title: parentTitle,
      force: false,
    };
    publish.mutate(body, {
      onSuccess: (job) => {
        props.onDone(`Zlecono publikację: ${job.subject_label} — w kolejce wysyłki.`);
        props.onClose();
      },
      onError: (e) => setError(e.message),
    });
  };
  const OPTIONS: [What, string][] = [
    ["question_register", "Rejestr pytań do biznesu"],
    ["process_spec", "Specyfikacja procesu"],
    ["stories", "Zestawienie wybranych storek"],
    ["library", "Zestawienie wybranych elementów biblioteki"],
  ];
  return (
    <div className="modal-bg">
      <div className="modal wide" role="dialog" aria-modal="true" aria-label="Opublikuj w Confluence">
        <h2>Opublikuj w Confluence</h2>
        <p className="small muted">
          Strona jest generowana z AWB. Ponowna publikacja tego samego zestawu aktualizuje tę samą stronę — tam, gdzie została
          opublikowana za pierwszym razem.
        </p>
        <fieldset>
          <legend>Co publikujesz</legend>
          {OPTIONS.map(([value, label]) => (
            <label key={value} className="check">
              <input type="radio" name="what" checked={what === value} onChange={() => (setWhat(value), setChosen([]))} /> {label}
            </label>
          ))}
        </fieldset>
        {what === "process_spec" && (
          <label>
            Proces{" "}
            <select aria-label="Proces" value={proc} onChange={(e) => setProcessId(e.target.value)}>
              {processes.data?.map((p) => (
                <option key={p.id} value={p.id}>
                  {p.name}
                </option>
              ))}
            </select>
          </label>
        )}
        {collection && (
          <>
            <div className="pick-list" role="group" aria-label={what === "stories" ? "Storki do zestawienia" : "Elementy biblioteki do zestawienia"}>
              {items.map((a) => (
                <label key={a.id} className="check small">
                  <input type="checkbox" checked={chosen.includes(a.id)} onChange={() => toggle(a.id)} /> <b>{a.key}</b> {a.title}
                </label>
              ))}
              {items.length === 0 && <p className="muted small">Brak elementów do wyboru.</p>}
            </div>
            <div className="row">
              <button className="btn sm ghost" onClick={() => setChosen(items.map((a) => a.id))}>
                Zaznacz wszystkie
              </button>
              <span className="small muted">wybrano: {chosen.length}</span>
            </div>
            <label>
              Tytuł strony (opcjonalnie){" "}
              <input aria-label="Tytuł strony" value={title} onChange={(e) => setTitle(e.target.value)} placeholder="domyślnie „Zestawienie … — projekt”" />
            </label>
          </>
        )}
        <fieldset>
          <legend>Gdzie</legend>
          <div className="row">
            <select aria-label="Przestrzeń" value={where} onChange={(e) => (setSpace(e.target.value), setParent(""))}>
              {(spaces.data ?? []).map((s) => (
                <option key={s.key} value={s.key}>
                  {s.name} ({s.key})
                </option>
              ))}
            </select>
            <select aria-label="Strona nadrzędna" value={parentId} onChange={(e) => setParent(e.target.value)}>
              <option value="">— bez strony nadrzędnej —</option>
              {pages.data?.map((p) => (
                <option key={p.id} value={p.id}>
                  {p.title}
                </option>
              ))}
            </select>
          </div>
          {settings.data?.confluence_parent_title && (
            <p className="small muted" style={{ margin: "4px 0 0" }}>
              Domyślne miejsce (ustawia lider zespołu): {settings.data.confluence_space} / {settings.data.confluence_parent_title}
            </p>
          )}
        </fieldset>
        {error && <p className="error small">{error}</p>}
        <div className="row" style={{ justifyContent: "flex-end" }}>
          <button className="btn" onClick={props.onClose}>
            Anuluj
          </button>
          <button className="btn pri" disabled={publish.isPending || (collection && chosen.length === 0)} onClick={submit}>
            Opublikuj
          </button>
        </div>
      </div>
    </div>
  );
}
