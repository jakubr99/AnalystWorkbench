import { useEffect, useMemo, useRef, useState } from "react";
import { Link, useLocation, useNavigate, useParams, useSearchParams } from "react-router-dom";
import { api, ApiError, unwrap } from "../api/client";
import type { Artifact, ArtifactSummary, Process, Proposal, Schemas, StoryCheck, StoryTemplate } from "../api/client";
import {
  useArtifact,
  useArtifacts,
  useCreateArtifact,
  useCreateQuestion,
  useCreateRelation,
  useCreateStoryTemplate,
  useMe,
  useMembers,
  useNextKey,
  useProcesses,
  useQuestions,
  useRelations,
  useStoryCheck,
  useStoryTemplates,
  useUpdateArtifact,
} from "../api/hooks";
import { confirmDialog } from "../components/ConfirmDialog";
import { RichEditor } from "../components/RichText";
import { SprintFields } from "../components/SprintFields";
import { StoryAiPanel, type DraftChange } from "../components/StoryAi";
import { StatusChip } from "../components/Status";
import { useMyRole } from "../lib/context";
import { acceptanceCriteria, canEdit, flaggedKeys, RELATION_LABEL, TYPE_LABEL } from "../lib/labels";

const clock = (ms: number) => new Date(ms).toLocaleTimeString("pl-PL", { hour: "2-digit", minute: "2-digit" });
import { useOpenArtifact } from "../lib/navigation";

type RelationType = Schemas["RelationType"];
type PendingLink = { id: string; key: string; title: string; type: RelationType };
/** Odwołanie „#KLUCZ” wstawione w treści → proponowane powiązanie: typy jak LINK_FOR_TYPE w backend/app/services/artifacts.py, a odwołanie do innej storki — „zależy od”. */
const LINK_FOR_TYPE: Partial<Record<Schemas["ArtifactType"], RelationType>> = {
  rule: "applies",
  term: "uses_term",
  component: "touches",
  nfr: "constrained_by",
  data_object: "consumes",
  story: "depends_on",
};
type Fields = {
  key: string;
  title: string;
  body: string;
  ac: string;
  stepId: string;
  ownerId: string;
  sprintId: string; // pole planowania (ADR-27) — bez nowej wersji
  due: string; // ręczny termin gotowości (RRRR-MM-DD), pusty = ze sprintu
  templateId: string;
  note: string;
  links: PendingLink[];
  aiProposals: string[]; // przyjęte propozycje asystenta AI — pochodzenie wersji przy zapisie (ADR-25)
};
type Draft = Fields & { baseVersion: number | null; savedAt: number };

/** Szkic nowej storki jest osobny dla kroku i osoby — inaczej szkic z S3 wracał przy nowej storce w S5. */
const storageKey = (projectId: string, artifactId?: string, stepId?: string, userId?: string) =>
  `awb.draft.story.${artifactId ?? `new.${projectId}.${stepId || "bez-kroku"}.${userId || "anon"}`}`;
const readDraft = (k: string): Draft | null => {
  try {
    const raw = localStorage.getItem(k);
    return raw ? (JSON.parse(raw) as Draft) : null;
  } catch {
    return null;
  }
};
const same = (a: Fields, b: Fields) => JSON.stringify(a) === JSON.stringify(b);
const lines = (ac: string) => ac.split("\n").map((l) => l.trim()).filter(Boolean);

function useDebounced<T>(value: T, ms: number): T {
  const [v, setV] = useState(value);
  useEffect(() => {
    const t = setTimeout(() => setV(value), ms);
    return () => clearTimeout(t);
  }, [value, ms]);
  return v;
}

/** Odpowiedź biznesu na pytanie: ostatni wpis rodzaju „odpowiedź”. */
const answerOf = (q?: Schemas["QuestionOut"]) => [...(q?.entries ?? [])].reverse().find((e) => e.kind === "answer")?.text ?? "";

/**
 * Kreator storki (iteracja 9, Z-10): osobna strona do tworzenia i edycji storki. Po lewej treść i kryteria,
 * po prawej podpowiedzi liczone na żywo przez skrypt (szablon, jakość, biblioteka, podobne storki, pytania).
 * Szkic zapisuje się w przeglądarce, więc odświeżenie strony nie gubi pracy.
 */
export function StoryEditor() {
  const { workspaceId, projectId, artifactId } = useParams();
  const [params] = useSearchParams();
  const artifact = useArtifact(artifactId);
  const processes = useProcesses(projectId);
  const me = useMe();
  const role = useMyRole(workspaceId);
  const fromStory = params.get("z") ?? undefined;
  const questionId = params.get("pytanie");
  const questions = useQuestions(questionId ? (artifactId ?? fromStory) : undefined);
  const source = useArtifact(!artifactId ? fromStory : undefined);

  const waiting =
    (artifactId && artifact.isPending) ||
    processes.isPending ||
    me.isPending ||
    (questionId && questions.isPending) ||
    (!artifactId && fromStory && source.isPending);
  if (waiting) return <p className="muted">Ładowanie…</p>;
  if (artifactId && artifact.isError) return <p className="error">{artifact.error.message}</p>;
  if (artifact.data && artifact.data.type !== "story") return <div className="empty">Kreator służy do storek. Ten artefakt edytujesz w panelu.</div>;
  if (!canEdit(role)) return <div className="empty">Tworzenie i zmiana storek wymaga roli co najmniej „analityk”.</div>;
  const question = questions.data?.find((q) => q.id === questionId);
  return (
    <StoryForm
      key={artifactId ?? "new"}
      workspaceId={workspaceId!}
      projectId={projectId!}
      artifact={artifact.data}
      processes={processes.data ?? []}
      meId={me.data?.user.id ?? ""}
      question={question}
      source={source.data}
      defaultStepId={params.get("krok") ?? undefined}
    />
  );
}

function StoryForm(props: {
  workspaceId: string;
  projectId: string;
  artifact?: Artifact;
  processes: Process[];
  meId: string;
  question?: Schemas["QuestionOut"];
  source?: Artifact;
  defaultStepId?: string;
}) {
  const [aiParams] = useSearchParams();
  const { workspaceId, projectId, artifact: a, processes, question, source } = props;
  const navigate = useNavigate();
  const location = useLocation();
  const open = useOpenArtifact();
  const role = useMyRole(workspaceId, projectId);
  const members = useMembers(workspaceId, projectId);
  const all = useArtifacts(projectId);
  const relations = useRelations(a?.id);
  const templates = useStoryTemplates(workspaceId);
  const create = useCreateArtifact(projectId);
  const update = useUpdateArtifact(a?.id ?? "");
  const relate = useCreateRelation();
  const attrs = (a?.attributes ?? {}) as Record<string, unknown>;
  const steps = processes.flatMap((p) => p.steps.map((s) => ({ ...s, processId: p.id, process: p.name })));
  const answer = answerOf(question);

  // Stan wyjściowy: storka z bazy, nowa storka albo storka z odpowiedzi na pytanie (US-2.3, bez AI).
  const initial = useMemo<Fields>(() => {
    if (a) {
      const ac = acceptanceCriteria(attrs);
      return {
        key: a.key,
        title: a.title,
        body: a.body ?? "",
        ac: (question && answer ? [...ac, answer] : ac).join("\n"),
        stepId: a.step_id ?? "",
        ownerId: a.owner_id ?? "",
        sprintId: a.sprint_id ?? "",
        due: a.due_date ?? "",
        templateId: typeof attrs.template_id === "string" ? attrs.template_id : "",
        note: question ? `Kryterium z odpowiedzi na pytanie #${question.number}` : "",
        links: [],
        aiProposals: [],
      };
    }
    const fromQuestion = question && source;
    return {
      key: "",
      title: fromQuestion ? question.text.replace(/\?+\s*$/, "").slice(0, 200) : "",
      body: fromQuestion
        ? `<p>Jako {rola} chcę {cel}, aby {korzyść}.</p><h2>Kontekst</h2><p>Pytanie do biznesu ${source.key} #${question.number}: ${question.text}</p>` +
          (answer ? `<p>Odpowiedź: ${answer}</p>` : "")
        : "",
      ac: answer,
      stepId: fromQuestion ? (source.step_id ?? "") : (props.defaultStepId ?? ""),
      ownerId: props.meId,
      sprintId: "",
      due: "",
      templateId: "",
      note: "",
      links: fromQuestion ? [{ id: source.id, key: source.key, title: source.title, type: "derived_from" }] : [],
      aiProposals: [],
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const storeKey = storageKey(projectId, a?.id, props.defaultStepId, props.meId);
  const [restored] = useState(() => {
    const d = readDraft(storeKey);
    return d && !question ? d : null;
  });
  const [fields, setFields] = useState<Fields>(() => (restored ? { ...initial, ...restored } : initial));
  const latest = useRef(fields);
  latest.current = fields;
  const [editorKey, setEditorKey] = useState(0);
  const [showRestored, setShowRestored] = useState(!!restored);
  const [savedAt, setSavedAt] = useState<number | null>(restored?.savedAt ?? null);
  const set = (patch: Partial<Fields>) => setFields((f) => ({ ...f, ...patch }));
  const dirty = !same(fields, initial);

  // Klucz nowej storki: przedrostek storek projektu i najbliższy wolny numer (podpowiada serwer).
  const keys = useMemo(() => (all.data ?? []).map((x) => x.key), [all.data]);
  const suggestedKey = useNextKey(a ? undefined : projectId, "story", fields.ownerId || props.meId).data?.key ?? "";
  const key = a ? a.key : fields.key || suggestedKey;
  const keyTaken = !a && keys.includes(key.trim());
  const keyValid = /^[A-Za-z0-9][A-Za-z0-9._-]*$/.test(key.trim());

  // Szkic w przeglądarce — zapisywany na bieżąco, usuwany po zapisie albo anulowaniu.
  useEffect(() => {
    if (!dirty) {
      localStorage.removeItem(storeKey);
      return;
    }
    const t = setTimeout(() => {
      const now = Date.now();
      localStorage.setItem(storeKey, JSON.stringify({ ...fields, baseVersion: a?.current_version ?? null, savedAt: now }));
      setSavedAt(now);
    }, 400);
    return () => clearTimeout(t);
  }, [fields, dirty, storeKey, a?.current_version]);

  const returnTo = useMemo(() => {
    const from = (location.state as { from?: string } | null)?.from;
    if (from) return from;
    const step = steps.find((s) => s.id === (a?.step_id ?? fields.stepId));
    return step ? `/w/${workspaceId}/p/${projectId}/proc/${step.processId}` : `/w/${workspaceId}/p/${projectId}`;
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);
  const leave = (artifactIdToOpen?: string, toast?: string) => {
    const url = new URL(returnTo, window.location.origin);
    if (artifactIdToOpen) url.searchParams.set("a", artifactIdToOpen);
    else url.searchParams.delete("a");
    navigate(url.pathname + url.search, { state: toast ? { toast } : null });
  };

  // Wyjście linkiem z nawigacji przy niezapisanych zmianach — pytamy (szkic i tak zostaje w przeglądarce).
  useEffect(() => {
    if (!dirty) return;
    const onClick = async (e: MouseEvent) => {
      const link = (e.target as HTMLElement).closest("a[href]") as HTMLAnchorElement | null;
      if (!link || link.closest(".story-editor") || link.target === "_blank" || e.ctrlKey || e.metaKey) return;
      const url = new URL(link.href);
      if (url.origin !== window.location.origin) return;
      e.preventDefault();
      e.stopPropagation();
      const ok = await confirmDialog({
        title: "Niezapisane zmiany",
        message: "Storka nie jest zapisana. Szkic zostaje w tej przeglądarce — wrócisz do niego, otwierając kreator ponownie.",
        confirmLabel: "Wyjdź bez zapisywania",
        cancelLabel: "Wróć do edycji",
      });
      if (ok) navigate(url.pathname + url.search);
    };
    document.addEventListener("click", onClick, true);
    return () => document.removeEventListener("click", onClick, true);
  }, [dirty, navigate]);

  // „Wróć bez zmian” pyta tak samo jak wyjście przez menu — szkic zostaje w przeglądarce.
  const back = async () => {
    const ok =
      !dirty ||
      (await confirmDialog({
        title: "Niezapisane zmiany",
        message: "Storka nie jest zapisana. Szkic zostaje w tej przeglądarce — wrócisz do niego, otwierając kreator ponownie.",
        confirmLabel: "Wyjdź bez zapisywania",
        cancelLabel: "Wróć do edycji",
      }));
    if (ok) leave(a?.id);
  };

  const cancel = async () => {
    const ok =
      !dirty ||
      (await confirmDialog({
        title: "Odrzucić zmiany?",
        message: "Zmiany w storce i szkic zapisany w przeglądarce zostaną usunięte.",
        confirmLabel: "Odrzuć zmiany",
        cancelLabel: "Wróć do edycji",
        danger: true,
      }));
    if (!ok) return;
    localStorage.removeItem(storeKey);
    leave(a?.id);
  };

  const template = templates.data?.find((t) => t.id === fields.templateId);
  const chooseTemplate = async (id: string) => {
    const t = templates.data?.find((x) => x.id === id);
    if (!t) return set({ templateId: "" });
    const empty = !fields.body.replace(/<[^>]+>/g, "").trim() && !fields.ac.trim();
    const replace =
      empty ||
      (await confirmDialog({
        title: `Szablon „${t.name}”`,
        message: "Wstawić szkielet szablonu? Obecna treść i kryteria akceptacji zostaną zastąpione. Możesz też tylko przypisać szablon — wtedy jego wymagania sprawdzimy na obecnej treści.",
        confirmLabel: "Wstaw szkielet",
        cancelLabel: "Tylko przypisz",
      }));
    if (replace) {
      set({ templateId: id, body: t.body ?? "", ac: t.criteria.join("\n") });
      setEditorKey((k) => k + 1);
    } else set({ templateId: id });
  };

  const criteria = lines(fields.ac);
  const checkInput = useDebounced<Schemas["StoryCheckIn"]>(
    {
      artifact_id: a?.id ?? null,
      template_id: fields.templateId || null,
      step_id: fields.stepId || null,
      title: fields.title,
      body: fields.body || null,
      acceptance_criteria: criteria,
    },
    500,
  );
  const check = useStoryCheck(projectId, checkInput);

  // Przyjęcie propozycji asystenta AI zmienia tylko szkic; wersja powstaje przy „Zapisz” (ADR-25).
  const applyProposal = (p: Proposal, text?: string, dryRun = false): boolean => {
    const c = p.payload as unknown as DraftChange;
    const value = text ?? c.after;
    const cur = latest.current;
    const next: Fields = { ...cur, aiProposals: [...cur.aiProposals, p.id] };
    const norm = (x: string) => x.trim().replace(/\.$/, "").toLowerCase();
    if (c.field === "criterion") {
      const ac = lines(cur.ac);
      if (c.op === "add") ac.push(value);
      else {
        const i = ac.findIndex((l) => norm(l) === norm(c.before ?? ""));
        if (i < 0) return false;
        ac[i] = value;
      }
      next.ac = ac.join("\n");
    } else if (c.field === "title") next.title = value;
    else if (c.op === "replace_all") next.body = value;
    else {
      if (!c.before || !cur.body.includes(c.before)) return false;
      next.body = cur.body.replace(c.before, value);
    }
    if (dryRun) return true;
    latest.current = next;
    setFields(next);
    if (c.field === "body") setEditorKey((k) => k + 1);
    return true;
  };
  // Licznik, bo „Przyjmij wszystkie” przyjmuje propozycje jedna po drugiej.
  const [applying, setApplying] = useState(0);
  const askQuestion = useCreateQuestion(a?.id ?? "");

  // Wersja, od której zaczęto edycję (ADR-37): szkic przywrócony z przeglądarki pamięta swoją wersję.
  const [baseVersion, setBaseVersion] = useState<number | null>(() => restored?.baseVersion ?? a?.current_version ?? null);
  const [conflict, setConflict] = useState(false);

  const save = async (overwrite = false) => {
    setConflict(false);
    const attributes: Record<string, unknown> = { ...attrs };
    if (criteria.length) attributes.acceptance_criteria = criteria;
    else delete attributes.acceptance_criteria;
    if (fields.templateId) attributes.template_id = fields.templateId;
    else delete attributes.template_id;
    let saved: Artifact;
    if (a) {
      let base = baseVersion ?? a.current_version;
      if (overwrite) {
        const fresh = await unwrap(api.GET("/api/v1/artifacts/{artifact_id}", { params: { path: { artifact_id: a.id } } }));
        base = fresh.current_version;
        setBaseVersion(base);
      }
      try {
        saved = await update.mutateAsync({
        base_version: base,
        title: fields.title.trim(),
        body: fields.body || null,
        attributes,
        step_id: fields.stepId || null,
        owner_id: fields.ownerId || null,
        change_note: fields.note.trim() || null,
        ai_proposal_ids: fields.aiProposals,
        ...(fields.sprintId !== (a.sprint_id ?? "") ? { sprint_id: fields.sprintId || null } : {}),
        ...(fields.due !== (a.due_date ?? "") ? { due_date: fields.due || null } : {}),
        });
      } catch (e) {
        if (e instanceof ApiError && e.status === 409 && /nowszą wersję/.test(e.message)) setConflict(true);
        return;
      }
    } else {
      saved = await create.mutateAsync({
        type: "story",
        key: key.trim(),
        title: fields.title.trim(),
        body: fields.body || null,
        attributes,
        status: null,
        owner_id: fields.ownerId || null,
        step_id: fields.stepId || null,
        link_story_ids: [],
        ai_proposal_ids: fields.aiProposals,
        sprint_id: fields.sprintId || null,
        due_date: fields.due || null,
      });
    }
    for (const l of fields.links) await relate.mutateAsync({ source_id: saved.id, target_id: l.id, type: l.type });
    localStorage.removeItem(storeKey);
    const flagged = saved.flagged_for_review ?? [];
    leave(
      saved.id,
      !a
        ? `Utworzono storkę ${saved.key}.`
        : saved.current_version > a.current_version
          ? `Zapisano wersję ${saved.current_version}.` +
            (a.status === "approved" && saved.status === "in_review"
              ? " Storka wróciła do weryfikacji — zatwierdzenie dotyczyło poprzedniej treści."
              : "") +
            (flagged.length ? ` Do aktualizacji: ${flaggedKeys(flagged)}.` : "")
          : "Zapisano zmiany.",
    );
  };
  const saving = create.isPending || update.isPending || relate.isPending;
  const saveError = create.error ?? update.error ?? relate.error;

  const refs: ArtifactSummary[] = (all.data ?? []).filter((x) => x.id !== a?.id && x.status !== "archived");
  // „#R-01” z podpowiedzi od razu proponuje powiązanie (usprawnienie z przeklikania 0.19.1) — do zapisu, z „✕”.
  const onReference = (r: ArtifactSummary) => {
    const type = LINK_FOR_TYPE[r.type];
    if (!type || fields.links.some((l) => l.id === r.id)) return;
    if ((relations.data ?? []).some((x) => x.source_id === r.id || x.target_id === r.id)) return;
    set({ links: [...fields.links, { id: r.id, key: r.key, title: r.title, type }] });
  };
  const linkNow = (s: Schemas["LinkSuggestionOut"]) => {
    if (!s.relation_type) return;
    if (a) relate.mutate({ source_id: a.id, target_id: s.artifact.id, type: s.relation_type });
    else if (!fields.links.some((l) => l.id === s.artifact.id))
      set({ links: [...fields.links, { id: s.artifact.id, key: s.artifact.key, title: s.artifact.title, type: s.relation_type }] });
  };

  return (
    <div className="story-editor" data-draft={dirty}>
      <div className="page-head">
        <div>
          <p className="small muted" style={{ margin: 0 }}>
            <button type="button" className="btn link" onClick={() => void back()}>
              ← Wróć bez zapisywania
            </button>
          </p>
          <h1>{a ? `Edycja storki ${a.key}` : "Nowa user story"}</h1>
          <p className="lead">
            Pisz po lewej — panel po prawej na bieżąco pokazuje, czego brakuje do weryfikacji, co jest niejednoznaczne i z czym w
            bibliotece warto powiązać storkę. Szkic zapisuje się w tej przeglądarce.
          </p>
        </div>
        {a && <StatusChip status={a.status} />}
      </div>

      {showRestored && restored && (
        <div className="banner" role="status">
          Przywrócono niezapisany szkic z {clock(restored.savedAt)}.
          {a && restored.baseVersion !== null && restored.baseVersion !== a.current_version && (
            <b> Uwaga: storka zmieniła się od tego czasu (wersja {a.current_version}) — przy zapisie zapytamy, czy nadpisać tamte zmiany.</b>
          )}{" "}
          <button
            className="btn sm"
            onClick={() => {
              setFields(initial);
              setEditorKey((k) => k + 1);
              setShowRestored(false);
              localStorage.removeItem(storeKey);
            }}
          >
            Odrzuć szkic
          </button>
        </div>
      )}
      {question && (
        <div className="banner" role="status">
          {a
            ? `Dopisano kryterium z odpowiedzi na pytanie #${question.number}. Sprawdź treść i zapisz.`
            : `Storka z odpowiedzi na pytanie #${question.number} w ${source?.key}. Uzupełnij rolę, cel i korzyść; po zapisaniu powiążemy ją ze storką ${source?.key}.`}
        </div>
      )}

      <form
        className="story-meta"
        aria-label="Ustawienia storki"
        onSubmit={(e) => e.preventDefault()}
      >
        <label>
          Szablon
          <select value={fields.templateId} onChange={(e) => void chooseTemplate(e.target.value)}>
            <option value="">— bez szablonu (minimum: „Jako… chcę… aby…” i kryteria) —</option>
            {(templates.data ?? []).map((t) => (
              <option key={t.id} value={t.id}>
                {t.name}
              </option>
            ))}
          </select>
          {template?.description && <span className="small muted">{template.description}</span>}
        </label>
        {!a && (
          <label>
            Klucz
            <input type="text" value={key} onChange={(e) => set({ key: e.target.value })} required />
            {keyTaken && <span className="error">Klucz „{key}” jest już zajęty.</span>}
            {key.trim() !== "" && !keyValid && (
              <span className="error">Klucz może zawierać tylko litery, cyfry oraz znaki „-”, „_” i „.” (bez spacji i ukośników).</span>
            )}
            <span className="small muted">Podpowiedź: przedrostek storek projektu i najbliższy wolny numer.</span>
          </label>
        )}
        <label>
          Krok procesu
          <select value={fields.stepId} onChange={(e) => set({ stepId: e.target.value })}>
            <option value="">— bez kroku —</option>
            {steps.map((s) => (
              <option key={s.id} value={s.id}>
                {s.code} · {s.name}
                {processes.length > 1 ? ` (${s.process})` : ""}
              </option>
            ))}
          </select>
        </label>
        <label>
          Właściciel
          <select value={fields.ownerId} onChange={(e) => set({ ownerId: e.target.value })}>
            <option value="">— brak —</option>
            {(members.data ?? []).map((m) => (
              <option key={m.user.id} value={m.user.id}>
                {m.user.display_name}
              </option>
            ))}
          </select>
        </label>
        <SprintFields
          projectId={projectId}
          sprintId={fields.sprintId ?? ""}
          due={fields.due ?? ""}
          onChange={(patch) => set(patch)}
        />
      </form>

      <div className="story-layout">
        <form
          className="form story-main"
          aria-label="Treść storki"
          onSubmit={(e) => {
            e.preventDefault();
            void save();
          }}
        >
          <label>
            Tytuł
            <input type="text" value={fields.title} onChange={(e) => set({ title: e.target.value })} required autoFocus={!a} />
          </label>
          <div className="form">
            <span className="small muted" style={{ fontWeight: 600 }}>
              Treść <span style={{ fontWeight: 400 }}>— wpisz „#”, aby odwołać się do reguły, pojęcia lub innej storki</span>
            </span>
            <RichEditor
              key={editorKey}
              value={fields.body}
              onChange={(body) => set({ body })}
              workspaceId={workspaceId}
              label="Treść"
              placeholder="Jako … chcę …, aby …"
              references={refs}
              onReference={onReference}
            />
          </div>
          <label>
            Kryteria akceptacji (jedno w linii)
            <textarea rows={Math.max(8, criteria.length + 3)} value={fields.ac} onChange={(e) => set({ ac: e.target.value })} />
          </label>
          {a && (
            <label>
              Opis zmiany (opcjonalnie — trafi do historii)
              <input type="text" value={fields.note} onChange={(e) => set({ note: e.target.value })} placeholder="np. decyzja z warsztatu 02.12" />
            </label>
          )}
          {fields.links.length > 0 && (
            <div className="small">
              Po zapisaniu powiążemy:{" "}
              {fields.links.map((l) => (
                <span key={l.id} className="chip">
                  {RELATION_LABEL[l.type].out} {l.key}{" "}
                  <button type="button" className="btn link small" aria-label={`Nie wiąż z ${l.key}`} onClick={() => set({ links: fields.links.filter((x) => x.id !== l.id) })}>
                    ✕
                  </button>
                </span>
              ))}
            </div>
          )}
          <div className="story-actions">
            <button className="btn pri" disabled={saving || applying > 0 || !fields.title.trim() || (!a && (keyTaken || !keyValid))}>
              Zapisz
            </button>
            <button type="button" className="btn" onClick={cancel}>
              Anuluj
            </button>
            {saveError && (
              <span className="error small" role="alert">
                {saveError.message}
                {saveError instanceof ApiError && saveError.status === 0 && " Szkic jest zachowany w tej przeglądarce."}
              </span>
            )}
            {conflict && (
              <button
                type="button"
                className="btn sm danger"
                onClick={async () => {
                  const ok = await confirmDialog({
                    title: "Nadpisać nowszą wersję?",
                    message: "Ktoś zapisał tę storkę po rozpoczęciu Twojej edycji. Zapis Twojej treści zastąpi tamte zmiany (zostaną w historii wersji).",
                    confirmLabel: "Nadpisz",
                    cancelLabel: "Wróć do edycji",
                    danger: true,
                  });
                  if (ok) void save(true);
                }}
              >
                Nadpisz nowszą wersję
              </button>
            )}
            {!saveError && (
            <span className="small muted">
              {dirty ? (savedAt ? `Szkic zapisany w przeglądarce o ${clock(savedAt)}.` : "Zmiany niezapisane.") : "Bez zmian."}
            </span>
            )}
            <span className="spacer" />
            {role === "owner" && <SaveAsTemplate workspaceId={workspaceId} body={fields.body} criteria={criteria} />}
          </div>
          {a && (
            <p className="muted small" style={{ margin: 0 }}>
              Zmiana tytułu, treści lub kryteriów tworzy nową wersję i oznacza zależne artefakty jako „do aktualizacji”.
              {a.status === "approved" && <b> Storka jest zatwierdzona — zmiana treści cofnie ją do weryfikacji.</b>} Status zmieniasz w
              panelu storki — przekazanie do weryfikacji wymaga kompletu z listy „Gotowość”.
            </p>
          )}
        </form>
        <div className="assist-col">
        <StoryAiPanel
          projectId={projectId}
          draft={{
            artifact_id: a?.id ?? null,
            template_id: fields.templateId || null,
            step_id: fields.stepId || null,
            title: fields.title,
            body: fields.body || null,
            acceptance_criteria: criteria,
          }}
          apply={applyProposal}
          onApplying={(active) => setApplying((n) => n + (active ? 1 : -1))}
          needsUpdate={!!a?.review_required}
          autoAction={a?.review_required && aiParams.get("ai") === "rule_update" ? "rule_update" : null}
          onAskQuestion={a ? async (text) => void (await askQuestion.mutateAsync({ text, addressees: ["Biznes/Produkt"], priority: "sredni" })) : undefined}
        />
        <AssistPanel
          check={check.data}
          loading={check.isFetching}
          error={check.error?.message}
          isNew={!a}
          pending={fields.links.map((l) => l.id)}
          onLink={linkNow}
          linking={relate.isPending}
          onOpen={(id) => open(id)}
          templatesHref={`/w/${workspaceId}/p/${projectId}/zespol?widok=szablony`}
        />
        </div>
      </div>
    </div>
  );
}

const SEVERITY_TONE: Record<string, string> = { wysoka: "danger", średnia: "warn", niska: "" };

/** Panel podpowiedzi: lista gotowości (wymuszana), uwagi do treści, biblioteka, podobne storki, pytania z kroku. */
function AssistPanel(props: {
  check?: StoryCheck;
  loading: boolean;
  error?: string;
  isNew: boolean;
  pending: string[];
  onLink: (s: Schemas["LinkSuggestionOut"]) => void;
  linking: boolean;
  onOpen: (id: string) => void;
  templatesHref: string;
}) {
  const c = props.check;
  if (!c) return <aside className="assist">{props.error ? <p className="error">{props.error}</p> : <p className="muted">Sprawdzam…</p>}</aside>;
  const reviewItems = c.checklist.filter((i) => i.gate === "review");
  const approvalItems = c.checklist.filter((i) => i.gate === "approval");
  const missing = reviewItems.filter((i) => !i.ok).length;
  return (
    <aside className="assist" aria-label="Podpowiedzi" aria-busy={props.loading}>
      <section>
        <h2>
          Gotowość {c.template_name ? <span className="chip brand">szablon „{c.template_name}”</span> : <span className="chip">bez szablonu</span>}
        </h2>
        <p className={`small ${missing ? "warn-text" : "ok-text"}`} role="status">
          {missing
            ? `Brakuje ${missing} ${missing === 1 ? "punktu" : "punktów"} — bez nich storki nie da się przekazać do weryfikacji.`
            : c.template_name
              ? "Storka spełnia wymagania szablonu — można ją przekazać do weryfikacji."
              : "Storka spełnia minimum (bez szablonu) — można ją przekazać do weryfikacji."}
        </p>
        <ul className="checklist" aria-label="Lista gotowości">
          {reviewItems.map((i, n) => (
            <li key={n} className={i.ok ? "ok" : "no"} title={i.ok ? undefined : i.problem}>
              <span aria-hidden>{i.ok ? "✓" : "✗"}</span> {i.label}
              {!i.ok && <span className="small muted"> — {i.problem}</span>}
            </li>
          ))}
          {approvalItems.map((i, n) => (
            <li key={`a${n}`} className="no">
              <span aria-hidden>✗</span> {i.label} <span className="small muted">(blokuje zatwierdzenie)</span>
            </li>
          ))}
        </ul>
        <Link className="small" to={props.templatesHref} state={{ from: window.location.pathname + window.location.search }}>
          Szablony storek w przestrzeni →
        </Link>
      </section>

      <section>
        <h2>Uwagi do treści {c.hints.length > 0 && <span className="count">{c.hints.length}</span>}</h2>
        {c.hints.length === 0 && <p className="small muted">Brak uwag — język jest jednoznaczny.</p>}
        <ul className="hints">
          {c.hints.map((h, n) => (
            <li key={n}>
              <span className={`chip ${SEVERITY_TONE[h.severity] ?? ""}`}>{h.severity}</span> {h.message}
              {h.quote && <q className="small muted">{h.quote}</q>}
            </li>
          ))}
        </ul>
      </section>

      <section>
        <h2>Biblioteka {c.links.length > 0 && <span className="count">{c.links.length}</span>}</h2>
        {c.links.length === 0 && <p className="small muted">Nic z biblioteki nie pasuje do treści albo wszystko jest już powiązane.</p>}
        <ul className="hints">
          {c.links.map((s) => {
            const pending = props.pending.includes(s.artifact.id);
            return (
              <li key={s.artifact.id} className="suggestion">
                <div>
                  <button type="button" className="btn link" onClick={() => props.onOpen(s.artifact.id)}>
                    {s.artifact.key}
                  </button>{" "}
                  <span className="small muted">{TYPE_LABEL[s.artifact.type]}</span>
                </div>
                <div className="small">{s.reason}</div>
                {s.quote && <q className="small muted">{s.quote}</q>}
                {s.relation_type &&
                  (pending ? (
                    <span className="chip ok">powiążemy po zapisaniu</span>
                  ) : (
                    <button type="button" className="btn sm" disabled={props.linking} onClick={() => props.onLink(s)}>
                      Powiąż: {RELATION_LABEL[s.relation_type].out} {s.artifact.key}
                    </button>
                  ))}
              </li>
            );
          })}
        </ul>
      </section>

      {c.similar.length > 0 && (
        <section>
          <h2>Podobne storki</h2>
          <p className="small muted" style={{ marginTop: 0 }}>Możliwy duplikat albo zależność — sprawdź przed zapisaniem.</p>
          <ul className="hints">
            {c.similar.map((s) => (
              <li key={s.artifact.id}>
                <button type="button" className="btn link" onClick={() => props.onOpen(s.artifact.id)}>
                  {s.artifact.key}
                </button>{" "}
                {s.artifact.title} <span className="small muted">({Math.round(s.score * 100)}% wspólnych słów)</span>
              </li>
            ))}
          </ul>
        </section>
      )}

      {c.questions.length > 0 && (
        <section>
          <h2>Otwarte pytania w tym kroku</h2>
          <ul className="hints">
            {c.questions.map((q) => (
              <li key={q.id}>
                <button type="button" className="btn link" onClick={() => props.onOpen(q.story.id)}>
                  {q.story.key} #{q.number}
                </button>{" "}
                {q.text}
              </li>
            ))}
          </ul>
        </section>
      )}
    </aside>
  );
}

/** Lider zespołu: „Zapisz storkę jako szablon” — sekcje z nagłówków treści, kryteria jako szkielet. */
function SaveAsTemplate({ workspaceId, body, criteria }: { workspaceId: string; body: string; criteria: string[] }) {
  const create = useCreateStoryTemplate(workspaceId);
  const [name, setName] = useState<string | null>(null);
  const [done, setDone] = useState<StoryTemplate | null>(null);
  if (done) return <span className="small ok-text">Zapisano szablon „{done.name}”.</span>;
  if (name === null)
    return (
      <button type="button" className="btn sm" onClick={() => setName("")}>
        Zapisz jako szablon
      </button>
    );
  const sections = [...body.matchAll(/<h[23][^>]*>(.*?)<\/h[23]>/g)].map((m) => m[1].replace(/<[^>]+>/g, "").trim()).filter(Boolean);
  return (
    <span className="row" style={{ gap: 6 }}>
      <input type="text" aria-label="Nazwa szablonu" placeholder="Nazwa szablonu" value={name} onChange={(e) => setName(e.target.value)} />
      <button
        type="button"
        className="btn sm pri"
        disabled={!name.trim() || create.isPending}
        onClick={() =>
          create.mutate(
            {
              name: name.trim(),
              body: body || null,
              criteria,
              required_sections: sections,
              min_criteria: Math.max(1, criteria.length),
              require_negative: true,
              require_story_form: true,
              min_body_words: 0,
              suggested_links: [],
            },
            { onSuccess: setDone },
          )
        }
      >
        Zapisz szablon
      </button>
      <button type="button" className="btn sm" onClick={() => setName(null)}>
        Anuluj
      </button>
      {create.isError && <span className="error small">{create.error.message}</span>}
    </span>
  );
}
