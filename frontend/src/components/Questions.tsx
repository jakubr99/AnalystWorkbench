import { useState } from "react";
import { useLocation, useNavigate } from "react-router-dom";
import { useCtx } from "../lib/context";
import type { Member, Schemas } from "../api/client";
import { useAddQuestionEntry, useAddressees, useCreateQuestion, useQuestions, useUpdateQuestion } from "../api/hooks";
import { ChipSelect } from "./ChipSelect";
import { ENTRY_KIND_LABEL, formatDate, NO_NEW_QUESTIONS_STATUSES, OPEN_QUESTION, PRIORITY_LABEL, QUESTION_STATUS_LABEL, QUESTION_STATUSES } from "../lib/labels";
import { Avatar } from "./Avatar";

type Question = Schemas["QuestionOut"];
const PRIORITY_TONE: Record<string, string> = { krytyczny: "danger", wysoki: "warn", sredni: "", niski: "" };

export function QuestionStatusChip({ status }: { status: Schemas["QuestionStatus"] }) {
  const tone = status === "closed" ? "ok" : status === "answered" ? "brand" : status === "obsolete" ? "" : "warn";
  return <span className={`chip ${tone}`}>{QUESTION_STATUS_LABEL[status]}</span>;
}

/** Zakładka „Pytania do biznesu” w storce: pytania ze statusami i wątkiem wpisów. */
export function QuestionsPanel({ storyId, storyStatus, members, canEdit, canWrite }: { storyId: string; storyStatus?: Schemas["ArtifactStatus"]; members?: Member[]; canEdit: boolean; canWrite: boolean }) {
  const questions = useQuestions(storyId);
  const [adding, setAdding] = useState(false);
  const blocked = !!storyStatus && NO_NEW_QUESTIONS_STATUSES.includes(storyStatus);
  if (questions.isPending) return <p className="muted">Ładowanie…</p>;
  if (questions.isError) return <p className="error">{questions.error.message}</p>;
  const sorted = [...questions.data].sort(
    (a, b) => Number(OPEN_QUESTION.includes(b.status)) - Number(OPEN_QUESTION.includes(a.status)) || a.number - b.number,
  );
  const open = questions.data.filter((q) => OPEN_QUESTION.includes(q.status)).length;
  return (
    <>
      <div className="row" style={{ justifyContent: "space-between", marginBottom: 8 }}>
        <span className="muted small">
          {questions.data.length === 0
            ? "Brak pytań do biznesu."
            : `${open} niezamkniętych z ${questions.data.length}. Storki z niezamkniętymi pytaniami nie można zatwierdzić.`}
        </span>
        {canEdit && !adding && (
          <button
            className="btn sm pri"
            disabled={blocked}
            title={blocked ? "Storka ma status końcowy lub wstrzymany — przywróć ją do szkicu, żeby dodać pytanie." : undefined}
            onClick={() => setAdding(true)}
          >
            + Dodaj pytanie
          </button>
        )}
      </div>
      {adding && <NewQuestion storyId={storyId} onDone={() => setAdding(false)} />}
      {sorted.map((q) => (
        <QuestionCard key={q.id} q={q} members={members} canEdit={canEdit} canWrite={canWrite} />
      ))}
    </>
  );
}

export function NewQuestion({ storyId, onDone }: { storyId: string; onDone: () => void }) {
  const create = useCreateQuestion(storyId);
  const dictionary = useAddressees();
  const [text, setText] = useState("");
  const [addressees, setAddressees] = useState<string[]>([]);
  const [priority, setPriority] = useState<"krytyczny" | "wysoki" | "sredni" | "niski">("sredni");
  return (
    <form
      className="inline-form form"
      aria-label="Nowe pytanie do biznesu"
      onSubmit={(e) => {
        e.preventDefault();
        create.mutateAsync({ text: text.trim(), addressees, priority }).then(onDone, () => undefined);
      }}
    >
      <label>
        Pytanie
        <textarea rows={3} value={text} onChange={(e) => setText(e.target.value)} required autoFocus />
      </label>
      <div className="field">
        <span>Adresaci (kliknij, aby zaznaczyć lub odznaczyć)</span>
        <ChipSelect label="Adresaci" options={dictionary.data ?? []} value={addressees} onChange={setAddressees} />
      </div>
      <div className="row">
        <label>
          Priorytet
          <select value={priority} onChange={(e) => setPriority(e.target.value as typeof priority)}>
            {Object.entries(PRIORITY_LABEL).map(([v, l]) => (
              <option key={v} value={v}>
                {l}
              </option>
            ))}
          </select>
        </label>
      </div>
      {create.isError && <p className="error">{create.error.message}</p>}
      <div className="row">
        <button className="btn sm pri" disabled={!text.trim() || create.isPending}>
          Dodaj pytanie
        </button>
        <button type="button" className="btn sm" onClick={onDone}>
          Anuluj
        </button>
      </div>
    </form>
  );
}

function QuestionCard({ q, members, canEdit, canWrite }: { q: Question; members?: Member[]; canEdit: boolean; canWrite: boolean }) {
  const update = useUpdateQuestion();
  const addEntry = useAddQuestionEntry();
  const [writing, setWriting] = useState(false);
  const [kind, setKind] = useState<Schemas["QuestionEntryKind"]>("answer");
  const [text, setText] = useState("");
  const [editingAddressees, setEditingAddressees] = useState(false);
  const dictionary = useAddressees();
  const { workspaceId, projectId } = useCtx();
  const navigate = useNavigate();
  const location = useLocation();
  const answered = q.entries.some((e) => e.kind === "answer");
  // US-2.3 bez AI: z odpowiedzi biznesu nowa storka albo nowe kryterium tej storki — w kreatorze, do sprawdzenia przed zapisem.
  const toEditor = (path: string) =>
    navigate(`/w/${workspaceId}/p/${projectId}/${path}`, { state: { from: location.pathname + location.search } });
  const addresseeText = q.addressees.length ? `adresat: ${q.addressees.join(", ")}` : "bez adresata";
  return (
    <article className={`question q-${q.status}`} data-question={q.number} aria-label={`Pytanie ${q.number}`}>
      <div className="row">
        <b>#{q.number}</b>
        {q.priority && <span className={`chip ${PRIORITY_TONE[q.priority] ?? ""}`}>{PRIORITY_LABEL[q.priority] ?? q.priority}</span>}
        {canEdit ? (
          <button
            type="button"
            className="btn link small muted"
            aria-expanded={editingAddressees}
            title="Zmień adresatów"
            onClick={() => setEditingAddressees(!editingAddressees)}
          >
            {addresseeText} ✎
          </button>
        ) : (
          <span className="small muted">{addresseeText}</span>
        )}
        <span className="spacer" />
        {canEdit ? (
          <select
            aria-label={`Status pytania ${q.number}`}
            value={q.status}
            onChange={(e) => update.mutate({ id: q.id, status: e.target.value as Schemas["QuestionStatus"] })}
          >
            {QUESTION_STATUSES.map((s) => (
              <option key={s} value={s}>
                {QUESTION_STATUS_LABEL[s]}
              </option>
            ))}
          </select>
        ) : (
          <QuestionStatusChip status={q.status} />
        )}
      </div>
      {editingAddressees && (
        <ChipSelect
          label={`Adresaci pytania ${q.number}`}
          options={[...(dictionary.data ?? []), ...q.addressees.filter((a) => !dictionary.data?.includes(a))]}
          value={q.addressees}
          onChange={(addressees) => update.mutate({ id: q.id, addressees })}
        />
      )}
      <p className="qtext">{q.text}</p>
      {q.entries.length > 0 && (
        <ul className="entries">
          {q.entries.map((e) => (
            <li key={e.id}>
              <span className="row small muted" style={{ gap: 6 }}>
                <span className={`chip ${e.kind === "answer" ? "brand" : ""}`}>{ENTRY_KIND_LABEL[e.kind]}</span>
                <Avatar members={members} userId={e.author_id} />
                {e.author_name} · {formatDate(e.created_at)}
              </span>
              <p>{e.text}</p>
            </li>
          ))}
        </ul>
      )}
      {update.isError && <p className="error">{update.error.message}</p>}
      {canEdit && answered && workspaceId && projectId && (
        <div className="row" style={{ marginTop: 6 }}>
          <button type="button" className="btn sm" onClick={() => toEditor(`storka/${q.artifact_id}/edycja?pytanie=${q.id}`)}>
            Dopisz kryterium z odpowiedzi
          </button>
          <button type="button" className="btn sm" onClick={() => toEditor(`storka/nowa?z=${q.artifact_id}&pytanie=${q.id}`)}>
            Utwórz storkę z odpowiedzi
          </button>
        </div>
      )}
      {canWrite &&
        (writing ? (
          <form
            className="form"
            style={{ marginTop: 8 }}
            onSubmit={(e) => {
              e.preventDefault();
              addEntry.mutateAsync({ id: q.id, kind, text: text.trim() }).then(() => {
                setText("");
                setWriting(false);
              }, () => undefined);
            }}
          >
            <div className="row">
              <label className="small muted">
                Rodzaj wpisu{" "}
                <select value={kind} onChange={(e) => setKind(e.target.value as Schemas["QuestionEntryKind"])}>
                  {Object.entries(ENTRY_KIND_LABEL).map(([v, l]) => (
                    <option key={v} value={v}>
                      {l}
                    </option>
                  ))}
                </select>
              </label>
            </div>
            <textarea rows={3} aria-label={`Treść wpisu do pytania ${q.number}`} value={text} onChange={(e) => setText(e.target.value)} />
            {addEntry.isError && <p className="error">{addEntry.error.message}</p>}
            <div className="row">
              <button className="btn sm pri" disabled={!text.trim() || addEntry.isPending}>
                Dodaj wpis
              </button>
              <button type="button" className="btn sm" onClick={() => setWriting(false)}>
                Anuluj
              </button>
            </div>
          </form>
        ) : (
          <button className="btn link small" style={{ marginTop: 6 }} onClick={() => setWriting(true)}>
            + dopisz odpowiedź / doprecyzowanie / notatkę
          </button>
        ))}
    </article>
  );
}
