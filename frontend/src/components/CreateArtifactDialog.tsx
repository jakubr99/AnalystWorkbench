import { useEffect, useMemo, useState } from "react";
import type { Artifact, Process, Schemas } from "../api/client";
import { useArtifacts, useCategories, useCreateArtifact, useCreateWorkspaceArtifact, useMe, useMembers } from "../api/hooks";
import { person } from "../lib/context";
import { KEY_PREFIX, nextKey, TYPE_LABEL } from "../lib/labels";
import { RichEditor } from "./RichText";

type Props = {
  workspaceId: string;
  projectId: string;
  processes?: Process[];
  defaultType?: Schemas["ArtifactType"];
  defaultStepId?: string;
  onClose: () => void;
  onCreated: (a: Artifact) => void;
};

/** Pytania do biznesu dodaje się w storkach, nie jako osobne artefakty. */
const TYPES = (Object.keys(TYPE_LABEL) as Schemas["ArtifactType"][]).filter((t) => t !== "question");

/** Tworzenie dowolnego artefaktu: storki (w kroku procesu) albo elementu biblioteki (reguła, pojęcie…). */
export function CreateArtifactDialog({ workspaceId, projectId, processes, defaultType = "story", defaultStepId, onClose, onCreated }: Props) {
  const me = useMe();
  const members = useMembers(workspaceId);
  const all = useArtifacts(projectId);
  const categories = useCategories(projectId);
  const createInProject = useCreateArtifact(projectId);
  const createInWorkspace = useCreateWorkspaceArtifact(workspaceId);

  const [type, setType] = useState(defaultType);
  const [key, setKey] = useState("");
  const [keyTouched, setKeyTouched] = useState(false);
  const [title, setTitle] = useState("");
  const [body, setBody] = useState("");
  const [ac, setAc] = useState("");
  const [sprint, setSprint] = useState("");
  const [stepId, setStepId] = useState(defaultStepId ?? "");
  const [category, setCategory] = useState("");
  const [shared, setShared] = useState(defaultType === "term");
  const [sharedTouched, setSharedTouched] = useState(false);
  // Pojęcia (słownik) są domyślnie wspólne dla całej przestrzeni — dopóki użytkownik sam nie zdecyduje.
  useEffect(() => {
    if (!sharedTouched) setShared(type === "term");
  }, [type, sharedTouched]);

  const keys = useMemo(() => (all.data ?? []).map((a) => a.key), [all.data]);
  const letter = person(members.data, me.data?.user.id)?.letter;
  const suggested = useMemo(() => {
    const prefix =
      type === "story" && letter && keys.some((k) => k.startsWith(`${letter}-`)) ? `${letter}-` : KEY_PREFIX[type];
    return nextKey(keys, prefix);
  }, [type, keys, letter]);
  useEffect(() => {
    if (!keyTouched) setKey(suggested);
  }, [suggested, keyTouched]);

  const steps = (processes ?? []).flatMap((p) => p.steps.map((s) => ({ ...s, process: p.name })));
  const isStory = type === "story";
  const taken = keys.includes(key.trim());
  const mutation = shared && !isStory ? createInWorkspace : createInProject;

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => e.key === "Escape" && onClose();
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [onClose]);

  return (
    <div className="modal-bg" onClick={onClose}>
      <div className="modal" role="dialog" aria-label="Nowy artefakt" onClick={(e) => e.stopPropagation()}>
        <h2>{isStory ? "Nowa user story" : "Nowy element biblioteki"}</h2>
        <p className="muted small" style={{ marginTop: 0 }}>
          {isStory
            ? "Storka trafia na tablicę procesu, do wybranego kroku."
            : "Element biblioteki projektu — wspólny dla wielu storek (reguła, pojęcie, pytanie…)."}
        </p>
        <form
          className="form"
          onSubmit={(e) => {
            e.preventDefault();
            const attributes: Record<string, unknown> = {};
            const lines = ac.split("\n").map((l) => l.trim()).filter(Boolean);
            if (isStory && lines.length) attributes.acceptance_criteria = lines;
            if (isStory && sprint.trim()) attributes.sprint = Number(sprint);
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
              },
              { onSuccess: onCreated },
            );
          }}
        >
          <div className="row">
            <label style={{ flex: 1 }}>
              Typ
              <select value={type} onChange={(e) => setType(e.target.value as Schemas["ArtifactType"])}>
                {TYPES.map((t) => (
                  <option key={t} value={t}>
                    {TYPE_LABEL[t]}
                  </option>
                ))}
              </select>
            </label>
            <label style={{ width: 140 }}>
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
                    <option value="">— bez kroku —</option>
                    {steps.map((s) => (
                      <option key={s.id} value={s.id}>
                        {s.code} · {s.name}
                        {processes && processes.length > 1 ? ` (${s.process})` : ""}
                      </option>
                    ))}
                  </select>
                </label>
                <label style={{ width: 100 }}>
                  Sprint
                  <input type="number" min={0} value={sprint} onChange={(e) => setSprint(e.target.value)} />
                </label>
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
            </>
          )}
          {mutation.isError && <p className="error">{mutation.error.message}</p>}
          <div className="row">
            <button className="btn pri" disabled={!key.trim() || !title.trim() || taken || mutation.isPending}>
              Utwórz
            </button>
            <button type="button" className="btn" onClick={onClose}>
              Anuluj
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
