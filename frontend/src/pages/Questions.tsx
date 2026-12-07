import { useState } from "react";
import { useParams } from "react-router-dom";
import type { Schemas } from "../api/client";
import { useProjectQuestions } from "../api/hooks";
import { QuestionStatusChip } from "../components/Questions";
import { useOpenArtifact } from "../lib/navigation";
import { OPEN_QUESTION, PRIORITY_LABEL, QUESTION_STATUS_LABEL, QUESTION_STATUSES } from "../lib/labels";

type Q = Schemas["ProjectQuestionOut"];
const PRIORITY_ORDER = ["krytyczny", "wysoki", "sredni", "niski"];
const NO_ADDRESSEE = "Bez adresata";

/** Pytania do biznesu ze wszystkich storek projektu — np. do przygotowania warsztatu z danym adresatem. */
export function Questions() {
  const { projectId } = useParams();
  const questions = useProjectQuestions(projectId);
  const open = useOpenArtifact();
  const [status, setStatus] = useState<"open" | "all" | Schemas["QuestionStatus"]>("open");
  const [addressee, setAddressee] = useState("");
  const [byAddressee, setByAddressee] = useState(false);
  const [query, setQuery] = useState("");

  const all = questions.data ?? [];
  const who = (q: Q) => q.addressee ?? NO_ADDRESSEE;
  const addressees = [...new Set(all.map(who))].sort((a, b) => a.localeCompare(b, "pl"));
  const q = query.trim().toLowerCase();
  const visible = all
    .filter((x) => (status === "all" ? true : status === "open" ? OPEN_QUESTION.includes(x.status) : x.status === status))
    .filter((x) => !addressee || who(x) === addressee)
    .filter((x) => !q || x.text.toLowerCase().includes(q) || x.story.key.toLowerCase().includes(q))
    .sort((a, b) => PRIORITY_ORDER.indexOf(a.priority) - PRIORITY_ORDER.indexOf(b.priority));
  const groups = byAddressee
    ? [...new Set(visible.map(who))].map((g) => ({ g, items: visible.filter((x) => who(x) === g) }))
    : [{ g: "", items: visible }];

  return (
    <>
      <h1>Pytania do biznesu</h1>
      <p className="lead">
        Pytania zadawane w storkach projektu — w jednym miejscu, np. do przygotowania warsztatu z Ryzykiem czy Compliance.
        Odpowiedzi i statusy prowadzi się w storce (zakładka „Pytania do biznesu”).
      </p>
      <div className="filters" role="group" aria-label="Status pytania">
        <button className={`f${status === "open" ? " on" : ""}`} onClick={() => setStatus("open")}>
          Niezamknięte<span className="n">{all.filter((x) => OPEN_QUESTION.includes(x.status)).length}</span>
        </button>
        {QUESTION_STATUSES.map((s) => (
          <button key={s} className={`f${status === s ? " on" : ""}`} onClick={() => setStatus(s)}>
            {QUESTION_STATUS_LABEL[s]}
            <span className="n">{all.filter((x) => x.status === s).length}</span>
          </button>
        ))}
        <button className={`f${status === "all" ? " on" : ""}`} onClick={() => setStatus("all")}>
          Wszystkie<span className="n">{all.length}</span>
        </button>
      </div>
      <div className="filters">
        <label className="field">
          Adresat
          <select value={addressee} onChange={(e) => setAddressee(e.target.value)}>
            <option value="">Wszyscy adresaci</option>
            {addressees.map((a) => (
              <option key={a} value={a}>
                {a}
              </option>
            ))}
          </select>
        </label>
        <label className="field" style={{ flex: "1 1 240px" }}>
          Szukaj
          <input type="search" value={query} onChange={(e) => setQuery(e.target.value)} placeholder="treść pytania lub klucz storki" />
        </label>
        <label className="row small" style={{ alignSelf: "flex-end", paddingBottom: 6 }}>
          <input type="checkbox" checked={byAddressee} onChange={(e) => setByAddressee(e.target.checked)} /> Grupuj według adresata
        </label>
      </div>
      {questions.isPending && <p className="muted">Ładowanie…</p>}
      {questions.isError && <p className="error">{questions.error.message}</p>}
      {questions.data && visible.length === 0 && <div className="empty">Brak pytań spełniających filtry.</div>}
      {groups.map(
        ({ g, items }) =>
          items.length > 0 && (
            <section className="group" key={g || "all"} data-addressee={g || undefined}>
              {g && (
                <div className="group-head" style={{ cursor: "default" }}>
                  <span className="name">{g}</span>
                  <span className="spacer" />
                  <span className="chip">{items.length}</span>
                </div>
              )}
              <div className="qrow head" aria-hidden="true">
                <span>Storka</span>
                <span>Pytanie</span>
                <span>Adresat</span>
                <span>Priorytet</span>
                <span>Status</span>
              </div>
              {items.map((x) => (
                <button key={x.id} className="qrow" data-story={x.story.key} onClick={() => open(x.story.id)} title={`Otwórz ${x.story.key}`}>
                  <span className="key">
                    {x.story.key} <span className="muted small">#{x.number}</span>
                  </span>
                  <span>{x.text}</span>
                  <span className="small muted">{x.addressee ?? "—"}</span>
                  <span className={`small${x.priority === "krytyczny" ? " error" : ""}`}>{PRIORITY_LABEL[x.priority] ?? x.priority}</span>
                  <span>
                    <QuestionStatusChip status={x.status} />
                  </span>
                </button>
              ))}
            </section>
          ),
      )}
    </>
  );
}
