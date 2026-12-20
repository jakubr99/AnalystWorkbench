import { useState } from "react";
import { Link, useLocation, useNavigate, useParams } from "react-router-dom";
import type { Schemas, StoryTemplate } from "../api/client";
import { useCreateStoryTemplate, useMe, useStoryTemplates, useUpdateStoryTemplate } from "../api/hooks";
import { confirmDialog } from "../components/ConfirmDialog";
import { RichContent, RichEditor } from "../components/RichText";
import { useMyRole } from "../lib/context";
import { pluralPl } from "../lib/labels";

const split = (s: string) => s.split("\n").map((l) => l.trim()).filter(Boolean);
const DEFAULT_BODY = "<p>Jako {rola} chcę {cel}, aby {korzyść}.</p><h2>Kontekst</h2><p>{kontekst}</p>";
/** Nagłówki sekcji (H2–H4) w szkielecie treści — tylko spośród nich wybiera się wymagane sekcje. */
const headingsOf = (html: string) => [
  ...new Set([...html.matchAll(/<h[2-4][^>]*>(.*?)<\/h[2-4]>/gis)].map((m) => m[1].replace(/<[^>]+>/g, "").trim()).filter(Boolean)),
];
const fieldsOf = (text: string) => [...new Set(text.match(/\{[^{}\n]{1,40}\}/g) ?? [])];

/**
 * Szablony storek przestrzeni (iteracja 9, Z-7). Lider zespołu je tworzy i zmienia; wszyscy widzą, czego wymagają.
 * Wymagania szablonu blokują przekazanie storki do weryfikacji i zatwierdzenie.
 */
export function Templates() {
  const { workspaceId, projectId } = useParams();
  const location = useLocation();
  const navigate = useNavigate();
  const from = (location.state as { from?: string } | null)?.from;
  const me = useMe();
  const role = useMyRole(workspaceId);
  const manage = role === "owner";
  const [archived, setArchived] = useState(false);
  const templates = useStoryTemplates(workspaceId, archived);
  const [editing, setEditing] = useState<string | "new" | null>(null);
  const workspace = me.data?.workspaces.find((w) => w.id === workspaceId);

  return (
    <>
      <p style={{ margin: "0 0 8px" }}>
        {from ? (
          <button className="btn link" onClick={() => navigate(from)}>
            ← Powrót
          </button>
        ) : (
          <Link to={`/w/${workspaceId}${projectId ? `/p/${projectId}` : ""}/zespol`}>← Powrót do zespołu</Link>
        )}
      </p>
      <div className="page-head">
        <div>
          <h1>Szablony storek{workspace ? ` — ${workspace.name}` : ""}</h1>
          <p className="lead wide">
            Szablon to szkielet storki i wymagania, które storka musi spełnić, zanim trafi do weryfikacji: forma „Jako… chcę… aby…”,
            wymagane sekcje, liczba kryteriów akceptacji, scenariusz negatywny i minimalna długość treści.{" "}
            {manage ? "Jako lider zespołu dodajesz i zmieniasz szablony." : "Szablony ustala lider zespołu."}
          </p>
        </div>
        <div className="row">
          <label className="check small">
            <input type="checkbox" checked={archived} onChange={(e) => setArchived(e.target.checked)} /> pokaż wycofane
          </label>
          {manage && editing !== "new" && (
            <button className="btn pri" onClick={() => setEditing("new")}>
              + Nowy szablon
            </button>
          )}
        </div>
      </div>
      {editing === "new" && workspaceId && <TemplateForm workspaceId={workspaceId} onDone={() => setEditing(null)} />}
      {templates.isPending && <p className="muted">Ładowanie…</p>}
      {templates.isError && <p className="error">{templates.error.message}</p>}
      {templates.data?.length === 0 && <div className="empty">Brak szablonów.</div>}
      <div className="template-grid">
        {templates.data?.map((t) =>
          editing === t.id ? (
            <TemplateForm key={t.id} workspaceId={workspaceId!} template={t} onDone={() => setEditing(null)} />
          ) : (
            <TemplateCard key={t.id} t={t} manage={manage} onEdit={() => setEditing(t.id)} />
          ),
        )}
      </div>
    </>
  );
}

function TemplateCard({ t, manage, onEdit }: { t: StoryTemplate; manage: boolean; onEdit: () => void }) {
  const update = useUpdateStoryTemplate();
  const rules = [
    t.require_story_form && "forma „Jako… chcę… aby…”",
    `co najmniej ${t.min_criteria} ${pluralPl(t.min_criteria, "kryterium", "kryteria", "kryteriów")} akceptacji`,
    t.require_negative && "scenariusz negatywny",
    t.min_body_words > 0 && `treść od ${t.min_body_words} słów`,
  ].filter(Boolean);
  return (
    <article className={`group template-card${t.archived ? " archived" : ""}`} aria-label={`Szablon ${t.name}`}>
      <div className="row">
        <h2>{t.name}</h2>
        {t.archived && <span className="chip">wycofany</span>}
        <span className="spacer" />
        <span className="small muted">
          {t.used_by} {pluralPl(t.used_by, "storka", "storki", "storek")}
        </span>
      </div>
      {t.description && <p className="small muted">{t.description}</p>}
      <p className="small">
        <b>Wymaga:</b> {rules.join(", ")}
        {t.required_sections.length > 0 && (
          <>
            ; sekcje: {t.required_sections.map((s) => `„${s}”`).join(", ")}
          </>
        )}
        {t.suggested_links.length > 0 && <>; sugerowane powiązania: {t.suggested_links.join(", ")}</>}
      </p>
      <details>
        <summary className="small">Szkielet treści i kryteriów</summary>
        <RichContent value={t.body} />
        {t.criteria.length > 0 && (
          <ul className="small">
            {t.criteria.map((c, i) => (
              <li key={i}>{c}</li>
            ))}
          </ul>
        )}
      </details>
      {manage && (
        <div className="row">
          <button className="btn sm" onClick={onEdit}>
            Zmień
          </button>
          <button
            className="btn sm danger"
            disabled={update.isPending}
            onClick={async () => {
              if (
                !t.archived &&
                !(await confirmDialog({
                  title: `Wycofać szablon „${t.name}”?`,
                  message: "Szablonu nie będzie można wybrać dla nowych storek. Storki, które go używają, nadal muszą spełniać jego wymagania.",
                  confirmLabel: "Wycofaj",
                  danger: true,
                }))
              )
                return;
              update.mutate({ id: t.id, body: { archived: !t.archived } });
            }}
          >
            {t.archived ? "Przywróć" : "Wycofaj"}
          </button>
        </div>
      )}
      {update.isError && <p className="error">{update.error.message}</p>}
    </article>
  );
}

function TemplateForm({ workspaceId, template: t, onDone }: { workspaceId: string; template?: StoryTemplate; onDone: () => void }) {
  const create = useCreateStoryTemplate(workspaceId);
  const update = useUpdateStoryTemplate();
  const [name, setName] = useState(t?.name ?? "");
  const [description, setDescription] = useState(t?.description ?? "");
  const [body, setBody] = useState(t?.body ?? DEFAULT_BODY);
  // Wymagane sekcje wybiera się spośród nagłówków szkieletu (uwaga 1 z przeglądu 0.12.0): usunięcie nagłówka
  // ze szkieletu zdejmuje wymaganie, nowy nagłówek jest domyślnie wymagany.
  const [optional, setOptional] = useState<Set<string>>(
    () => new Set(t ? headingsOf(t.body ?? "").filter((h) => !t.required_sections.includes(h)) : []),
  );
  const headings = headingsOf(body);
  const required = headings.filter((h) => !optional.has(h));
  const orphaned = (t?.required_sections ?? []).filter((s) => !headings.includes(s));
  const [criteria, setCriteria] = useState((t?.criteria ?? []).join("\n"));
  const [minCriteria, setMinCriteria] = useState(String(t?.min_criteria ?? 1));
  const [minWords, setMinWords] = useState(String(t?.min_body_words ?? 0));
  const [negative, setNegative] = useState(t?.require_negative ?? false);
  const [form, setForm] = useState(t?.require_story_form ?? true);
  const [links, setLinks] = useState((t?.suggested_links ?? []).join(", "));
  const mutation = t ? update : create;
  const dirty = !t || name !== t.name; // nowe lub zmienione — dokładne porównanie nie jest tu potrzebne
  return (
    <form
      className="group form template-form"
      data-dirty={dirty}
      aria-label={t ? `Zmiana szablonu ${t.name}` : "Nowy szablon storki"}
      onSubmit={(e) => {
        e.preventDefault();
        const data: Schemas["StoryTemplateCreate"] = {
          name: name.trim(),
          description: description.trim() || null,
          body: body || null,
          required_sections: required,
          criteria: split(criteria),
          min_criteria: Math.max(1, Number(minCriteria) || 1),
          min_body_words: Math.max(0, Number(minWords) || 0),
          require_negative: negative,
          require_story_form: form,
          suggested_links: links.split(/[,\s]+/).map((s) => s.trim()).filter(Boolean),
        };
        const done = { onSuccess: onDone };
        if (t) update.mutate({ id: t.id, body: data }, done);
        else create.mutate(data, done);
      }}
    >
      <h2>{t ? `Zmiana szablonu „${t.name}”` : "Nowy szablon storki"}</h2>
      <label>
        Nazwa
        <input type="text" value={name} onChange={(e) => setName(e.target.value)} required />
      </label>
      <label>
        Kiedy używać
        <input type="text" value={description} onChange={(e) => setDescription(e.target.value)} />
      </label>
      <div className="form">
        <span className="small muted" style={{ fontWeight: 600 }}>
          Szkielet treści — pola do uzupełnienia w nawiasach klamrowych, np. {"{rola}"}; sekcje jako nagłówki H2
        </span>
        <RichEditor value={body} onChange={setBody} label="Szkielet treści" workspaceId={workspaceId} />
      </div>
      <div className="row" style={{ alignItems: "flex-start" }}>
        <fieldset className="template-sections" style={{ flex: 1 }}>
          <legend>Wymagane sekcje (nagłówki ze szkieletu)</legend>
          {headings.length === 0 && <p className="small muted">Szkielet nie ma nagłówków — dodaj nagłówek H2, aby wymagać sekcji.</p>}
          {headings.map((h) => (
            <label key={h} className="check">
              <input
                type="checkbox"
                checked={!optional.has(h)}
                onChange={(e) => {
                  const next = new Set(optional);
                  if (e.target.checked) next.delete(h);
                  else next.add(h);
                  setOptional(next);
                }}
              />{" "}
              {h}
            </label>
          ))}
          {orphaned.length > 0 && (
            <p className="small warn-text">
              Bez nagłówka w szkielecie — przestanie być wymagana: {orphaned.map((s) => `„${s}”`).join(", ")}
            </p>
          )}
        </fieldset>
        <label style={{ flex: 2 }}>
          Szkielet kryteriów akceptacji (jedno w linii)
          <textarea rows={4} value={criteria} onChange={(e) => setCriteria(e.target.value)} />
        </label>
      </div>
      <div className="row">
        <label style={{ width: 200 }}>
          Min. liczba kryteriów
          <input type="number" min={1} max={30} value={minCriteria} onChange={(e) => setMinCriteria(e.target.value)} />
        </label>
        <label style={{ width: 200 }}>
          Min. liczba słów treści
          <input type="number" min={0} max={2000} value={minWords} onChange={(e) => setMinWords(e.target.value)} />
        </label>
        <label style={{ flex: 1 }}>
          Sugerowane powiązania (klucze, np. T-WNIOSKODAWCA)
          <input type="text" value={links} onChange={(e) => setLinks(e.target.value)} />
        </label>
      </div>
      <label className="check">
        <input type="checkbox" checked={form} onChange={(e) => setForm(e.target.checked)} /> Wymagaj formy „Jako… chcę… aby…”
      </label>
      <label className="check">
        <input type="checkbox" checked={negative} onChange={(e) => setNegative(e.target.checked)} /> Wymagaj scenariusza negatywnego w
        kryteriach
      </label>
      <TemplateSummary
        body={body}
        criteria={split(criteria)}
        sections={required}
        minCriteria={Math.max(1, Number(minCriteria) || 1)}
        minWords={Math.max(0, Number(minWords) || 0)}
        negative={negative}
        form={form}
      />
      {mutation.isError && <p className="error">{mutation.error.message}</p>}
      <div className="row">
        <button className="btn pri" disabled={!name.trim() || mutation.isPending}>
          {t ? "Zapisz szablon" : "Dodaj szablon"}
        </button>
        <button type="button" className="btn" onClick={onDone}>
          Anuluj
        </button>
      </div>
    </form>
  );
}

/**
 * Podgląd na żywo: co dokładnie sprawdzi panel „Gotowość” w storce z tym szablonem (uwaga 1 z przeglądu 0.12.0 —
 * wymagania nie mogą być ukryte w domyślnych ustawieniach formularza).
 */
function TemplateSummary(p: {
  body: string;
  criteria: string[];
  sections: string[];
  minCriteria: number;
  minWords: number;
  negative: boolean;
  form: boolean;
}) {
  const text = p.body.replace(/<[^>]+>/g, " ");
  const fields = fieldsOf([text, ...p.criteria].join(" "));
  const hasForm = /\bjako\b[\s\S]*\bchc[eę]\b/i.test(text);
  return (
    <section className="template-summary" aria-label="Co sprawdzi Gotowość">
      <b className="small">Storka z tym szablonem przejdzie do weryfikacji, gdy:</b>
      <ul className="small">
        {p.form && (
          <li>
            ma formę „Jako… chcę… aby…”
            {!hasForm && <span className="warn-text"> — szkielet jej nie zawiera; odznacz, jeśli nie jest potrzebna</span>}
          </li>
        )}
        <li>
          ma co najmniej {p.minCriteria} {pluralPl(p.minCriteria, "kryterium", "kryteria", "kryteriów")} akceptacji
        </li>
        {p.negative && <li>ma scenariusz negatywny w kryteriach</li>}
        {p.sections.map((s) => (
          <li key={s}>ma uzupełnioną sekcję „{s}”</li>
        ))}
        {fields.length > 0 && <li>ma uzupełnione pola: {fields.join(", ")}</li>}
        {p.minWords > 0 && <li>treść ma co najmniej {p.minWords} słów</li>}
      </ul>
    </section>
  );
}
