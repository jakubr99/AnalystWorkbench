import { useEffect, useMemo, useState } from "react";
import type { Artifact, Process, Schemas } from "../api/client";
import { useArtifacts, useCategories, useCreateArtifact, useCreateWorkspaceArtifact, useMe, useMembers } from "../api/hooks";
import { person } from "../lib/context";
import { SprintFields } from "./SprintFields";
import { KEY_PREFIX, LIBRARY_TYPES, nextKey, storyPrefix, TYPE_LABEL } from "../lib/labels";
import { RichEditor } from "./RichText";
import { confirmDiscard } from "../lib/unsaved";

type Props = {
  workspaceId: string;
  projectId: string;
  processes?: Process[];
  /** „story” — z tablicy procesu; „library” — z biblioteki (reguła, pojęcie…). */
  kind: "story" | "library";
  defaultType?: Schemas["ArtifactType"];
  defaultStepId?: string;
  defaultTitle?: string;
  /** Treść (HTML) z „Zaproponuj treść (AI)” — do poprawy przed zapisem (ADR-33). */
  defaultBody?: string;
  defaultLinkStoryIds?: string[];
  onClose: () => void;
  onCreated: (a: Artifact) => void;
};

/** Tworzenie storki (w kroku procesu) albo elementu biblioteki, opcjonalnie od razu powiązanego ze storkami. */
export function CreateArtifactDialog({
  workspaceId,
  projectId,
  processes,
  kind,
  defaultType,
  defaultStepId,
  defaultTitle,
  defaultBody,
  defaultLinkStoryIds,
  onClose,
  onCreated,
}: Props) {
  const me = useMe();
  const members = useMembers(workspaceId, projectId);
  const all = useArtifacts(projectId);
  const categories = useCategories(projectId);
  const createInProject = useCreateArtifact(projectId);
  const createInWorkspace = useCreateWorkspaceArtifact(workspaceId);

  const [type, setType] = useState<Schemas["ArtifactType"]>(kind === "story" ? "story" : (defaultType ?? "rule"));
  const [linkIds, setLinkIds] = useState<string[]>(defaultLinkStoryIds ?? []);
  const [key, setKey] = useState("");
  const [keyTouched, setKeyTouched] = useState(false);
  const [title, setTitle] = useState(defaultTitle ?? "");
  const [body, setBody] = useState(defaultBody ?? "");
  const [ac, setAc] = useState("");
  const [sprintId, setSprintId] = useState("");
  const [dueDate, setDueDate] = useState("");
  const [stepId, setStepId] = useState(defaultStepId ?? "");
  const [category, setCategory] = useState("");
  const [shared, setShared] = useState(type === "term");
  const [sharedTouched, setSharedTouched] = useState(false);
  // Pojęcia (słownik) są domyślnie wspólne dla całej przestrzeni — dopóki użytkownik sam nie zdecyduje.
  useEffect(() => {
    if (!sharedTouched) setShared(type === "term");
  }, [type, sharedTouched]);

  const keys = useMemo(() => (all.data ?? []).map((a) => a.key), [all.data]);
  const letter = person(members.data, me.data?.user.id)?.letter;
  const suggested = useMemo(() => {
    const own = type === "story" ? storyPrefix((all.data ?? []).filter((a) => a.type === "story").map((a) => a.key), letter) : null;
    const prefix =
      own ?? (type === "story" && letter && keys.some((k) => k.startsWith(`${letter}-`)) ? `${letter}-` : KEY_PREFIX[type]);
    return nextKey(keys, prefix);
  }, [type, keys, letter, all.data]);
  useEffect(() => {
    if (!keyTouched) setKey(suggested);
  }, [suggested, keyTouched]);

  const steps = (processes ?? []).flatMap((p) => p.steps.map((s) => ({ ...s, process: p.name })));
  const isStory = type === "story";
  const taken = keys.includes(key.trim());
  // Klucz trafia do adresów, historii i tekstów powiązań — litery, cyfry, „-”, „_”, „.” (jak walidacja na serwerze).
  const keyValid = /^[A-Za-z0-9][A-Za-z0-9._-]*$/.test(key.trim());
  const mutation = shared && !isStory ? createInWorkspace : createInProject;

  // Okno zamyka się wyłącznie przyciskiem „Anuluj” (albo Esc) — kliknięcie obok nic nie robi; przy wpisanych danych pytamy.
  const dirty =
    title.trim() !== (defaultTitle ?? "").trim() ||
    body !== (defaultBody ?? "") ||
    ac.trim() !== "" ||
    sprintId !== "" ||
    dueDate !== "" ||
    category.trim() !== "" ||
    linkIds.join() !== (defaultLinkStoryIds ?? []).join();
  const cancel = async () => (await confirmDiscard(dirty)) && onClose();
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => e.key === "Escape" && cancel();
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  });

  return (
    <div className="modal-bg">
      <div className="modal" role="dialog" aria-modal="true" aria-label="Nowy artefakt">
        <h2>{isStory ? "Nowa user story" : "Nowy element biblioteki"}</h2>
        <p className="muted small" style={{ marginTop: 0 }}>
          {isStory
            ? "Storka trafia na tablicę procesu, do wybranego kroku."
            : "Element biblioteki projektu — wspólny dla wielu storek (reguła, pojęcie, wymaganie niefunkcjonalne…)."}
        </p>
        <form
          className="form"
          data-dirty={dirty}
          onSubmit={(e) => {
            e.preventDefault();
            const attributes: Record<string, unknown> = {};
            const lines = ac.split("\n").map((l) => l.trim()).filter(Boolean);
            if (isStory && lines.length) attributes.acceptance_criteria = lines;
            mutation.mutate(
              {
                type,
                key: key.trim(),
                title: title.trim(),
                body: body || null,
                attributes,
                status: null,
                owner_id: me.data?.user.id,
                step_id: isStory && stepId ? stepId : null,
                category: !isStory && category.trim() ? category.trim() : null,
                link_story_ids: isStory ? [] : linkIds,
                sprint_id: isStory && sprintId ? sprintId : null,
                due_date: isStory && dueDate ? dueDate : null,
              },
              { onSuccess: onCreated },
            );
          }}
        >
          <div className="row">
            {!isStory && (
              <label style={{ flex: 1 }}>
                Typ
                <select value={type} onChange={(e) => setType(e.target.value as Schemas["ArtifactType"])}>
                  {LIBRARY_TYPES.map((t) => (
                    <option key={t} value={t}>
                      {TYPE_LABEL[t]}
                    </option>
                  ))}
                </select>
              </label>
            )}
            <label style={isStory ? { width: 160 } : { width: 140 }}>
              Klucz
              <input
                type="text"
                value={key}
                onChange={(e) => {
                  setKey(e.target.value);
                  setKeyTouched(true);
                }}
                required
              />
            </label>
          </div>
          {taken && <span className="error">Klucz „{key}” jest już zajęty.</span>}
          {key.trim() !== "" && !keyValid && (
            <span className="error">Klucz może zawierać tylko litery, cyfry oraz znaki „-”, „_” i „.” (bez spacji i ukośników).</span>
          )}
          <span className="small muted">
            Klucz jest podpowiadany automatycznie: {isStory ? "litera to inicjał właściciela (np. A-05), potem kolejny numer" : "przedrostek typu i kolejny numer"}. Możesz go zmienić; spacje na brzegach są pomijane.
          </span>
          <label>
            Tytuł
            <input type="text" value={title} onChange={(e) => setTitle(e.target.value)} required autoFocus />
          </label>
          <div className="form">
            <span className="small muted" style={{ fontWeight: 600 }}>{isStory ? "Treść (Jako… chcę… aby…)" : "Opis"}</span>
            <RichEditor value="" onChange={setBody} workspaceId={workspaceId} label={isStory ? "Treść" : "Opis"} />
          </div>
          {isStory ? (
            <>
              <div className="row">
                <label style={{ flex: 1 }}>
                  Krok procesu
                  <select value={stepId} onChange={(e) => setStepId(e.target.value)}>
                    <option value="">— bez kroku (trafi do sekcji „Bez kroku” na tablicy) —</option>
                    {steps.map((s) => (
                      <option key={s.id} value={s.id}>
                        {s.code} · {s.name}
                        {processes && processes.length > 1 ? ` (${s.process})` : ""}
                      </option>
                    ))}
                  </select>
                </label>
                <SprintFields
                  projectId={projectId}
                  sprintId={sprintId}
                  due={dueDate}
                  onChange={(p) => {
                    if (p.sprintId !== undefined) setSprintId(p.sprintId);
                    if (p.due !== undefined) setDueDate(p.due);
                  }}
                />
              </div>
              <label>
                Kryteria akceptacji (jedno w linii)
                <textarea rows={4} value={ac} onChange={(e) => setAc(e.target.value)} />
              </label>
            </>
          ) : (
            <>
              <label>
                Kategoria
                <input type="text" list="awb-categories" value={category} onChange={(e) => setCategory(e.target.value)} placeholder="np. Limity i progi" />
                <datalist id="awb-categories">
                  {(categories.data ?? []).map((c) => (
                    <option key={c} value={c} />
                  ))}
                </datalist>
              </label>
              <label className="check">
                <input
                  type="checkbox"
                  checked={shared}
                  onChange={(e) => {
                    setShared(e.target.checked);
                    setSharedTouched(true);
                  }}
                />
                Wspólny dla całej przestrzeni (np. słownik pojęć używany w wielu projektach)
              </label>
              <StoryPicker stories={(all.data ?? []).filter((a) => a.type === "story")} value={linkIds} onChange={setLinkIds} />
            </>
          )}
          {mutation.isError && <p className="error">{mutation.error.message}</p>}
          <div className="row">
            <button className="btn pri" disabled={!key.trim() || !keyValid || !title.trim() || taken || mutation.isPending}>
              Utwórz
            </button>
            <button type="button" className="btn" onClick={cancel}>
              Anuluj
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}

/** Opcjonalne powiązanie nowego elementu biblioteki ze storkami (storka będzie z niego korzystać). */
function StoryPicker({ stories, value, onChange }: { stories: Artifact[]; value: string[]; onChange: (ids: string[]) => void }) {
  const [q, setQ] = useState("");
  const needle = q.trim().toLowerCase();
  const visible = stories.filter((s) => !needle || `${s.key} ${s.title}`.toLowerCase().includes(needle));
  const toggle = (id: string) => onChange(value.includes(id) ? value.filter((v) => v !== id) : [...value, id]);
  return (
    <fieldset className="story-picker">
      <legend>
        Powiąż ze storkami <span className="muted">(opcjonalnie{value.length ? ` · wybrano ${value.length}` : ""})</span>
      </legend>
      <input type="search" aria-label="Szukaj storki" placeholder="szukaj po kluczu lub tytule" value={q} onChange={(e) => setQ(e.target.value)} />
      <div className="picker-list">
        {visible.map((s) => (
          <label key={s.id} className="check">
            <input type="checkbox" checked={value.includes(s.id)} onChange={() => toggle(s.id)} />
            <b>{s.key}</b> {s.title}
          </label>
        ))}
        {visible.length === 0 && <span className="muted small">Brak storek.</span>}
      </div>
    </fieldset>
  );
}
