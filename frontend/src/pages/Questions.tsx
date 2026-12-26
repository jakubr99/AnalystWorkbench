import { useState } from "react";
import { useParams } from "react-router-dom";
import type { Schemas } from "../api/client";
import { useAddressees, useArtifacts, useProjectQuestions } from "../api/hooks";
import { ChipSelect } from "../components/ChipSelect";
import { NewQuestion, QuestionStatusChip } from "../components/Questions";
import { useMyRole } from "../lib/context";
import { useOpenArtifact } from "../lib/navigation";
import { NO_NEW_QUESTIONS_STATUSES, OPEN_QUESTION, PRIORITY_LABEL, QUESTION_STATUS_LABEL, QUESTION_STATUSES, canEdit } from "../lib/labels";

type Q = Schemas["ProjectQuestionOut"];
const PRIORITY_ORDER = ["krytyczny", "wysoki", "sredni", "niski"];
const NO_ADDRESSEE = "Bez adresata";

/** Pytania do biznesu ze wszystkich storek projektu — np. do przygotowania warsztatu z danym adresatem. */
export function Questions() {
  const { workspaceId, projectId } = useParams();
  const questions = useProjectQuestions(projectId);
  const role = useMyRole(workspaceId);
  const stories = useArtifacts(projectId, { type: ["story"] });
  const [adding, setAdding] = useState(false);
  const [storyId, setStoryId] = useState("");
  const open = useOpenArtifact();
  // „unclosed” to filtr zbiorczy (otwarte + zadane + odpowiedziane) — nie myli się ze statusem „otwarte”
  const [status, setStatus] = useState<"unclosed" | "all" | Schemas["QuestionStatus"]>("unclosed");
  const [addressees, setAddressees] = useState<string[]>([]);
  const [query, setQuery] = useState("");
  const dictionary = useAddressees();

  const all = questions.data ?? [];
  const who = (q: Q) => (q.addressees.length ? q.addressees : [NO_ADDRESSEE]);
  const used = new Set(all.flatMap(who));
  const options = [...(dictionary.data ?? []), ...[...used].filter((a) => a !== NO_ADDRESSEE && !dictionary.data?.includes(a))];
  if (used.has(NO_ADDRESSEE)) options.push(NO_ADDRESSEE);
  const byStatus = all.filter((x) =>
    status === "all" ? true : status === "unclosed" ? OPEN_QUESTION.includes(x.status) : x.status === status,
  );
  const counts = Object.fromEntries(options.map((o) => [o, byStatus.filter((x) => who(x).includes(o)).length]));
  const q = query.trim().toLowerCase();
  const visible = byStatus
    .filter((x) => addressees.length === 0 || who(x).some((a) => addressees.includes(a)))
    .filter((x) => !q || x.text.toLowerCase().includes(q) || x.story.key.toLowerCase().includes(q))
    .sort((a, b) => PRIORITY_ORDER.indexOf(a.priority) - PRIORITY_ORDER.indexOf(b.priority));

  return (
    <>
      <h1>Pytania do biznesu</h1>
      <p className="lead">
        Pytania zadawane w storkach projektu — w jednym miejscu, np. do przygotowania warsztatu z Ryzykiem czy Compliance.
        Zaznacz adresatów, aby zobaczyć pytania skierowane do nich (także wspólne z innymi działami).
        Odpowiedzi i statusy prowadzi się w storce (zakładka „Pytania do biznesu”).
      </p>
      {/* Pytanie dodaje analityk (jak w storce) — kontrybutor widział przycisk i dostawał odmowę po wypełnieniu. */}
      {canEdit(role) && (
        <div style={{ marginBottom: 12 }}>
          {!adding ? (
            <button className="btn pri" onClick={() => setAdding(true)}>
              + Dodaj pytanie
            </button>
          ) : (
            <div className="group" style={{ padding: 12 }}>
              <label className="field" style={{ maxWidth: 420 }}>
                Storka, której dotyczy pytanie
                <select value={storyId} onChange={(e) => setStoryId(e.target.value)} autoFocus>
                  <option value="">— wybierz storkę —</option>
                  {(stories.data ?? []).filter((s) => !NO_NEW_QUESTIONS_STATUSES.includes(s.status)).map((s) => (
                    <option key={s.id} value={s.id}>
                      {s.key} · {s.title}
                    </option>
                  ))}
                </select>
              </label>
              {storyId && <NewQuestion key={storyId} storyId={storyId} onDone={() => setAdding(false)} />}
              {!storyId && (
                <button className="btn sm" style={{ marginTop: 8 }} onClick={() => setAdding(false)}>
                  Anuluj
                </button>
              )}
            </div>
          )}
        </div>
      )}
      <div className="filters" role="group" aria-label="Status pytania">
        <button className={`f${status === "unclosed" ? " on" : ""}`} aria-pressed={status === "unclosed"} onClick={() => setStatus("unclosed")}>
          Niezamknięte<span className="n">{all.filter((x) => OPEN_QUESTION.includes(x.status)).length}</span>
        </button>
        {QUESTION_STATUSES.map((s) => (
          <button key={s} className={`f${status === s ? " on" : ""}`} aria-pressed={status === s} onClick={() => setStatus(s)}>
            {QUESTION_STATUS_LABEL[s]}
            <span className="n">{all.filter((x) => x.status === s).length}</span>
          </button>
        ))}
        <button className={`f${status === "all" ? " on" : ""}`} aria-pressed={status === "all"} onClick={() => setStatus("all")}>
          Wszystkie<span className="n">{all.length}</span>
        </button>
      </div>
      <div className="filters addressees">
        <span className="small muted">Adresaci:</span>
        <ChipSelect label="Filtr adresatów" options={options} value={addressees} onChange={setAddressees} counts={counts} />
        {addressees.length > 0 && (
          <button className="btn link small" onClick={() => setAddressees([])}>
            wyczyść
          </button>
        )}
      </div>
      <div className="filters">
        <label className="field" style={{ flex: "1 1 240px" }}>
          Szukaj
          <input type="search" value={query} onChange={(e) => setQuery(e.target.value)} placeholder="treść pytania lub klucz storki" />
        </label>
      </div>
      {questions.isPending && <p className="muted">Ładowanie…</p>}
      {questions.isError && <p className="error">{questions.error.message}</p>}
      {questions.data && visible.length === 0 && <div className="empty">Brak pytań spełniających filtry.</div>}
      {visible.length > 0 && (
        <section className="group">
          <div className="qrow head" aria-hidden="true">
            <span>Storka</span>
            <span>Pytanie</span>
            <span>Adresaci</span>
            <span>Priorytet</span>
            <span>Status</span>
          </div>
          {visible.map((x) => (
            <button key={x.id} className="qrow" data-story={x.story.key} onClick={() => open(x.story.id)} title={`Otwórz ${x.story.key}`}>
              <span className="key">
                {x.story.key} <span className="muted small">#{x.number}</span>
              </span>
              <span>{x.text}</span>
              <span className="small muted">{x.addressees.join(", ") || "—"}</span>
              <span className={`small${x.priority === "krytyczny" ? " error" : ""}`}>{PRIORITY_LABEL[x.priority] ?? x.priority}</span>
              <span>
                <QuestionStatusChip status={x.status} />
              </span>
            </button>
          ))}
        </section>
      )}
    </>
  );
}
