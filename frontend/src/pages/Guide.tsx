import { Fragment, type ReactNode } from "react";
import {
  ADRS,
  DATA_GROUPS,
  GLOSSARY,
  INVARIANTS,
  ITERATIONS,
  KPIS,
  MODEL_CHOICE,
  MODULES,
  MODULE_STATE,
  PLAN,
  PRINCIPLES,
  PROBLEMS,
  ROLES,
  SECTIONS,
  SECURITY,
  SUMMARY,
} from "../guide/content";
import {
  AI_PIPELINE,
  API_GROUPS,
  API_RULES,
  CONFIG,
  ELEMENT_TYPES,
  FLOW_RULES,
  INTEGRATIONS,
  OTHER_STATES,
  PERMISSIONS,
  RELATIONS,
  RUN_LOCAL,
  SKILLS,
  SOURCE_FORMATS,
  STORY_FLOW,
} from "../guide/reference";
import { AI_BUDGET, EXERCISES, type Exercise, PERSONAS, PROJECTS, SKETCH, START, TROUBLE } from "../guide/walkthrough";

const images = import.meta.glob("../guide/img/*.jpg", { eager: true, import: "default" }) as Record<string, string>;
const img = (name: string) => images[`../guide/img/${name}.jpg`];

/** Tekst z **pogrubieniem** nazw przycisków i zakładek. */
function Rich({ text }: { text: string }) {
  return text.split("**").map((part, i) => (i % 2 ? <b key={i}>{part}</b> : <Fragment key={i}>{part}</Fragment>));
}

/** Tabela przewodnika: pierwsza kolumna pogrubiona. */
function Table({ head, rows, testId, center }: { head?: string[]; rows: ReactNode[][]; testId?: string; center?: boolean }) {
  return (
    <div className="guide-scroll">
      <table className={`guide-table${center ? " guide-matrix" : ""}`} data-testid={testId}>
        {head && (
          <thead>
            <tr>
              {head.map((h) => (
                <th key={h}>{h}</th>
              ))}
            </tr>
          </thead>
        )}
        <tbody>
          {rows.map((row, i) => (
            <tr key={i}>
              {row.map((cell, j) => (
                <td key={j}>{j === 0 ? <b>{cell}</b> : cell}</td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function List({ items }: { items: string[] }) {
  return (
    <ul>
      {items.map((x) => (
        <li key={x}>{x}</li>
      ))}
    </ul>
  );
}

function ExerciseCard({ e, n }: { e: Exercise; n: number }) {
  return (
    <section className="guide-card guide-exercise" id={e.id} data-exercise={e.id}>
      <h3>
        Ćwiczenie {n}. {e.title} {e.quick && <span className="guide-badge">krótka ścieżka</span>}
      </h3>
      <p className="muted">
        {e.who} · projekt {e.project} · ok. {e.time}
        {e.cost && ` · ${e.cost}`}
      </p>
      {e.warning && (
        <p className="notice guide-warning" role="note">
          <b>Uwaga:</b> {e.warning}
        </p>
      )}
      <p>{e.goal}</p>
      <ol>
        {e.steps.map((s) => (
          <li key={s}>
            <Rich text={s} />
          </li>
        ))}
      </ol>
      {e.sketch && (
        <>
          <p className="small muted">Tekst do wklejenia:</p>
          <pre className="guide-sketch" data-testid="guide-sketch">
            {SKETCH}
          </pre>
        </>
      )}
      <p className="guide-result">
        <b>Efekt:</b> <Rich text={e.result} />
      </p>
      {e.tip && (
        <p className="muted">
          <Rich text={e.tip} />
        </p>
      )}
    </section>
  );
}

/** Przewodnik (/przewodnik): część I — instrukcja do przeklikania, część II — pełna dokumentacja aplikacji. */
export function Guide() {
  const quick = EXERCISES.map((e, i) => ({ e, n: i + 1 })).filter(({ e }) => e.quick);
  return (
    <div className="guide">
      <aside className="guide-nav" aria-label="Spis treści przewodnika">
        <h2>Przewodnik</h2>
        {SECTIONS.map((g) => (
          <nav key={g.title} aria-label={g.title}>
            <h3>{g.title}</h3>
            <ul>
              {g.items.map((s) => (
                <li key={s.id}>
                  <a href={`#${s.id}`}>{s.title}</a>
                </li>
              ))}
            </ul>
          </nav>
        ))}
      </aside>

      <article className="guide-body">
        <section id="streszczenie">
          <h1>Analyst Workbench — przewodnik</h1>
          <p className="guide-lead">{SUMMARY.what}</p>
          <p>
            Projekt zaliczeniowy szkolenia „AI-First Analityk Architekt”, wariant B (aplikacja). Przykłady pochodzą z bankowości detalicznej, ale
            aplikacja nie jest z nią związana.
          </p>
          <div className="guide-cards guide-parts">
            <a className="guide-card" href="#start">
              <b>Chcę poklikać</b>
              <span>Część I prowadzi przez aplikację krok po kroku. Krótka ścieżka zajmuje ok. 15 minut, całość ok. godziny.</span>
            </a>
            <a className="guide-card" href="#cel">
              <b>Chcę poznać szczegóły</b>
              <span>Część II opisuje cały system: ekrany, reguły, role, AI, architekturę, decyzje i testy.</span>
            </a>
          </div>
          <h2>Co potrafi</h2>
          <div className="guide-cards">
            {SUMMARY.highlights.map(([t, d]) => (
              <div className="guide-card" key={t}>
                <h4>{t}</h4>
                <p>{d}</p>
              </div>
            ))}
          </div>
          <h2>Skala projektu</h2>
          <Table testId="guide-numbers" rows={SUMMARY.numbers} />
          <p className="muted">{SUMMARY.outOfScope}</p>
        </section>

        <h1 className="guide-part">Część I. Instrukcja krok po kroku</h1>
        <section id="start">
          <h2>Zanim zaczniesz</h2>
          <ol>
            {START.map((s) => (
              <li key={s}>
                <Rich text={s} />
              </li>
            ))}
          </ol>
          <h3>Dwa projekty</h3>
          <Table testId="guide-projects" head={["Projekt", "Co z nim robić", "Dlaczego"]} rows={PROJECTS} />
          <h3>Limit zapytań do Gemini</h3>
          <ul data-testid="guide-ai-budget">
            {AI_BUDGET.map((s) => (
              <li key={s}>
                <Rich text={s} />
              </li>
            ))}
          </ul>
          <h3>Osoby, w które się wcielisz</h3>
          <Table testId="guide-personas" head={["Osoba", "Rola", "Do czego"]} rows={PERSONAS} />
        </section>

        <section id="cwiczenia">
          <h2>Ćwiczenia krok po kroku</h2>
          <p>
            Jeśli masz 15 minut, zrób po kolei krótką ścieżkę na prawdziwym projekcie HIPO:{" "}
            {quick.map(({ e, n }, i) => (
              <Fragment key={e.id}>
                {i > 0 && (i === quick.length - 1 ? " i " : ", ")}
                <a href={`#${e.id}`}>{n}</a>
              </Fragment>
            ))}
            . Pozostałe ćwiczenia są niezależne; te w KRED działają na symulacji, więc możesz klikać dowolnie.
          </p>
          <ol className="guide-toc">
            {EXERCISES.map((e) => (
              <li key={e.id}>
                <a href={`#${e.id}`}>{e.title}</a>{" "}
                <span className="muted">
                  {e.project === "—" ? "administracja" : e.project} · ok. {e.time}
                </span>
              </li>
            ))}
          </ol>
          {EXERCISES.map((e, i) => (
            <ExerciseCard key={e.id} e={e} n={i + 1} />
          ))}
        </section>

        <section id="problemy">
          <h2>Gdy coś wygląda inaczej</h2>
          <Table head={["Co widzisz", "Co zrobić"]} rows={TROUBLE} />
        </section>

        <h1 className="guide-part">Część II. Dokumentacja</h1>
        <section id="cel">
          <h2>1. Cel i problem</h2>
          <p>Wymagania w backlogu żyją jako niepowiązane storki. W praktyce prowadzi to do sześciu powtarzalnych problemów:</p>
          <table className="guide-table">
            <thead>
              <tr>
                <th>#</th>
                <th>Problem</th>
                <th>Skutek</th>
              </tr>
            </thead>
            <tbody>
              {PROBLEMS.map(([id, t, d]) => (
                <tr key={id}>
                  <td>{id}</td>
                  <td>
                    <b>{t}</b>
                  </td>
                  <td>{d}</td>
                </tr>
              ))}
            </tbody>
          </table>
          <p>
            <b>Teza:</b> AWB jest wspólnym frontem pracy analitycznej z AI — warsztatem przed Jirą i Confluence, w którym analitycy przygotowują i
            weryfikują wymagania na wspólnym kontekście, zanim trafią do systemu realizacji.
          </p>
          <h3>Mierniki sukcesu (hipotezy)</h3>
          <table className="guide-table">
            <thead>
              <tr>
                <th>Cel</th>
                <th>Miernik</th>
                <th>Wartość docelowa</th>
              </tr>
            </thead>
            <tbody>
              {KPIS.map(([a, b, c]) => (
                <tr key={a}>
                  <td>{a}</td>
                  <td>{b}</td>
                  <td>{c}</td>
                </tr>
              ))}
            </tbody>
          </table>
          <p className="muted">Wartości są założeniami do zweryfikowania; aplikacja nie mierzy jeszcze wszystkich tych wskaźników.</p>
        </section>

        <section id="koncepcja">
          <h2>2. Koncepcja</h2>
          <p>
            Sercem jest <b>graf wiedzy o wymaganiach</b>: artefakt (storka, reguła, pojęcie, pytanie…) to węzeł, a relacja to obiekt z typem, wersją i
            statusem. Hierarchia organizacyjna: <b>Przestrzeń → Projekt → Proces → Krok</b>, a artefakty należą do projektu i są powiązane z krokami.
          </p>
          <div className="guide-flow" aria-label="Schemat modelu">
            <span>Proces</span>→<span>Krok</span>←<span>Storka</span>→<span>Reguła / Pojęcie</span>
            <span className="guide-flow-note">storka zależy od reguły: zmiana reguły → storka „Do aktualizacji”</span>
          </div>
          <h3>Zasady projektowe</h3>
          <div className="guide-cards">
            {PRINCIPLES.map(([t, d]) => (
              <div className="guide-card" key={t}>
                <h4>{t}</h4>
                <p>{d}</p>
              </div>
            ))}
          </div>
        </section>

        <section id="moduly">
          <h2>3. Ekrany i funkcje</h2>
          <p>
            Obrazy pokazują dane przykładowe, głównie projekt HIPO. W tych danych wszystko działa w symulacji, stąd pasek „Tryb symulacji”. Kliknij obraz,
            żeby go powiększyć. Znacznik przy nazwie mówi, czy ekran korzysta z modelu językowego lub zewnętrznych systemów.
          </p>
          {MODULES.map((m) => (
            <div className="guide-module" key={m.id} id={`ekran-${m.id}`} data-module={m.id}>
              <div>
                <h3>
                  {m.name} <span className="guide-badge">{m.state}</span>
                </h3>
                <p className="small muted">Gdzie: {m.where}</p>
                <p>{m.text}</p>
                <List items={m.points} />
              </div>
              {m.img && img(m.img) && (
                <a href={img(m.img)} target="_blank" rel="noreferrer" aria-label={`Powiększ obraz: ${m.name}`}>
                  <img src={img(m.img)} alt={`Ekran: ${m.name}`} loading="lazy" />
                </a>
              )}
            </div>
          ))}
          <h3>Zakres z dokumentu głównego a stan aplikacji</h3>
          <p>Dokument główny opisuje także stan docelowy. Tabela pokazuje, co z niego działa.</p>
          <Table
            testId="guide-module-state"
            head={["Moduł", "Stan", "Co dokładnie"]}
            rows={MODULE_STATE.map(([id, name, state, what]) => [`${id} ${name}`, state, what])}
          />
        </section>

        <section id="przeplywy">
          <h2>4. Statusy i powiązania</h2>
          <h3>Droga storki</h3>
          <div className="guide-flow" aria-label="Droga storki">
            <span>szkic</span>→<span>w analizie</span>→<span>do weryfikacji</span>→<span>zatwierdzona</span>→<span>przekazana do realizacji</span>
          </div>
          <Table testId="guide-flow" head={["Status", "Dostępne akcje", "Rola co najmniej", "Warunek"]} rows={STORY_FLOW} />
          <List items={FLOW_RULES} />
          <h3>Pozostałe statusy</h3>
          <Table rows={OTHER_STATES} />
          <h3>Rodzaje elementów</h3>
          <Table rows={ELEMENT_TYPES} />
          <h3>Rodzaje powiązań</h3>
          <p>Powiązanie ma kierunek: element po lewej zależy od elementu po prawej, więc zmiana prawego oznacza lewy „do aktualizacji”.</p>
          <Table head={["Powiązanie", "Z czym", "Czy przenosi „do aktualizacji”"]} rows={RELATIONS} />
        </section>

        <section id="role">
          <h2>5. Role i uprawnienia</h2>
          <p>
            Hierarchia ról to czytelnik &lt; kontrybutor &lt; analityk &lt; lider zespołu. Rolę w projekcie wyznacza zespół tego projektu (ADR-32):
            osoba spoza zespołu nie widzi projektu, a elementy wspólne przestrzeni widzi z wyszarzonymi powiązaniami do cudzych projektów. Osobno
            istnieje administrator systemu, który jako jedyny zakłada konta. Brak dostępu daje odpowiedź 404, zbyt niska rola — 403.
          </p>
          <table className="guide-table">
            <thead>
              <tr>
                <th>Rola</th>
                <th>Może</th>
                <th>Nie może</th>
              </tr>
            </thead>
            <tbody>
              {ROLES.map(([r, a, b]) => (
                <tr key={r}>
                  <td>
                    <b>{r}</b>
                  </td>
                  <td>{a}</td>
                  <td>{b}</td>
                </tr>
              ))}
            </tbody>
          </table>
          <h3>Kto co może</h3>
          <Table
            testId="guide-permissions"
            center
            head={["Czynność", "Czytelnik", "Kontrybutor", "Analityk", "Lider zespołu", "Administrator"]}
            rows={PERMISSIONS}
          />
          <p className="muted">
            Administrator widzi w „Zużyciu AI” same liczby. Lider procesu dodatkowo zmienia kroki i widzi sugestie oraz pulpit tylko swojego procesu.
          </p>
        </section>

        <section id="ai">
          <h2>6. AI i bezpieczeństwo</h2>
          <p>
            Zasada nadrzędna: <b>AI proponuje, człowiek decyduje</b>, a deterministyczny kod robi wszystko, co da się policzyć bez modelu (ADR-15).
            O tym, czy odpowiada prawdziwy model, decyduje tryb projektu: KRED ma symulację, HIPO na wersji demonstracyjnej używa Google Gemini.
          </p>
          <h3>Droga jednego zapytania</h3>
          <Table rows={AI_PIPELINE} />
          <h3>Skille</h3>
          <p>
            Skill to przepis na jedną operację: instrukcja, wiedza domenowa i schemat wyniku. Leżą w katalogu <code>skills/</code> i działają też poza
            aplikacją. Rodzaj zadania wyznacza wielkość modelu, więc proste zadania nie zużywają limitu dużego.
          </p>
          <Table testId="guide-skills" head={["Skill", "Przycisk", "Co robi", "Model"]} rows={SKILLS} />
          <h3>Formaty źródeł</h3>
          <Table rows={SOURCE_FORMATS} />
          <h3>Bezpieczeństwo i kontrola</h3>
          <table className="guide-table">
            <tbody>
              {SECURITY.map(([t, d]) => (
                <tr key={t}>
                  <td>
                    <b>{t}</b>
                  </td>
                  <td>{d}</td>
                </tr>
              ))}
            </tbody>
          </table>
          <h3>Dlaczego ten model na demo</h3>
          <p>
            <b>Wybór:</b> {MODEL_CHOICE.chosen} Powody:
          </p>
          <ul>
            {MODEL_CHOICE.why.map((w) => (
              <li key={w}>{w}</li>
            ))}
          </ul>
          <p>Odrzucone opcje:</p>
          <table className="guide-table">
            <tbody>
              {MODEL_CHOICE.rejected.map(([t, d]) => (
                <tr key={t}>
                  <td>
                    <b>{t}</b>
                  </td>
                  <td>{d}</td>
                </tr>
              ))}
            </tbody>
          </table>
          <p>Ryzyka i ograniczenia:</p>
          <ul>
            {MODEL_CHOICE.risks.map((w) => (
              <li key={w}>{w}</li>
            ))}
          </ul>
        </section>

        <section id="integracje">
          <h2>7. Integracje</h2>
          <Table rows={INTEGRATIONS} />
        </section>

        <section id="architektura">
          <h2>8. Architektura</h2>
          <div className="guide-arch" aria-label="Diagram architektury">
            <div className="guide-box">
              <b>Przeglądarka</b>
              <span>React + TypeScript (Vite), TanStack Query, typy z OpenAPI</span>
            </div>
            <div className="guide-arrow">REST /api/v1</div>
            <div className="guide-box wide">
              <b>Backend — jeden obraz Docker (FastAPI, Python 3.13)</b>
              <span>API (ścieżki, uprawnienia) → Schematy (Pydantic) → Serwisy (logika, audyt) → Model (SQLAlchemy 2)</span>
              <span>Wątek roboczy operacji AI · warstwa dostawcy AI · adaptery integracji · serwowanie frontu</span>
            </div>
            <div className="guide-arrow">SQL</div>
            <div className="guide-box">
              <b>PostgreSQL 16 + pgvector</b>
              <span>dane, kolejka zadań AI, audyt, grafiki</span>
            </div>
          </div>
          <ul>
            <li>
              <b>Warstwy backendu</b> mają jednokierunkowe zależności. Uprawnienia sprawdza tylko warstwa API przez wspólne funkcje, a serwisy nie robią commit
              (jedna transakcja na żądanie).
            </li>
            <li>
              <b>Wdrożenie:</b> jeden obraz Docker (front budowany w pierwszym etapie), migracje Alembic przy starcie; demo na Render z bazą w Neon; kod
              niezależny od dostawcy (ADR-11).
            </li>
            <li>
              <b>Kontrakt API</b> jest generowany z kodu (OpenAPI), a CI blokuje rozjazd z typami frontu (ADR-10).
            </li>
            <li>
              <b>Warstwa AI</b> to wymienne adaptery (symulacja, Anthropic API, adapter zgodny z OpenAI — np. Gemini); skille czytane z repozytorium <code>skills/</code>; operacje idą w tle przez kolejkę w bazie, z bramką skryptową, pamięcią wyników, limitem i routingiem modeli (ADR-19, ADR-20, ADR-25, ADR-26, ADR-33).
            </li>
            <li>
              <b>Integracje</b> Jira, Confluence i Teams są za interfejsem adaptera; domyślnie działa symulacja (ADR-21), a Jira i Confluence mogą w wybranym projekcie działać na prawdziwym Atlassian Cloud (ADR-31).
            </li>
          </ul>
        </section>

        <section id="dane">
          <h2>9. Model danych</h2>
          <table className="guide-table">
            <tbody>
              {DATA_GROUPS.map(([g, d]) => (
                <tr key={g}>
                  <td>
                    <b>{g}</b>
                  </td>
                  <td>{d}</td>
                </tr>
              ))}
            </tbody>
          </table>
          <h3>Niezmienniki domeny</h3>
          <ol>
            {INVARIANTS.map((i) => (
              <li key={i}>{i}</li>
            ))}
          </ol>
          <p className="muted">Schemat szczegółowy: docs/dev/model-danych.md. Zmiany schematu idą przez migracje Alembic sprawdzane w górę i w dół.</p>
        </section>

        <section id="api">
          <h2>10. API i konfiguracja</h2>
          <p>
            Interfejs korzysta wyłącznie z tego samego API, które jest dostępne dla innych systemów. Interaktywna dokumentacja: <a href="/docs">/docs</a>.
          </p>
          <Table head={["Obszar", "Najważniejsze trasy"]} rows={API_GROUPS} />
          <List items={API_RULES} />
          <h3>Uruchomienie u siebie</h3>
          <ol>
            {RUN_LOCAL.map((x) => (
              <li key={x}>{x}</li>
            ))}
          </ol>
          <h3>Najważniejsze ustawienia serwera</h3>
          <Table testId="guide-config" head={["Zmienna", "Znaczenie"]} rows={CONFIG.map(([k, d]) => [<code key={k}>{k}</code>, d])} />
          <p className="muted">
            Pełna lista z opisami jest w <code>backend/app/config.py</code>.
          </p>
        </section>

        <section id="adr">
          <h2>11. Decyzje architektoniczne (ADR)</h2>
          <p>Pełne uzasadnienia, alternatywy i konsekwencje: sekcja 8 dokumentu głównego.</p>
          <table className="guide-table">
            <thead>
              <tr>
                <th>ADR</th>
                <th>Decyzja</th>
                <th>W skrócie</th>
              </tr>
            </thead>
            <tbody>
              {ADRS.map(([n, t, d]) => (
                <tr key={n}>
                  <td>{n}</td>
                  <td>
                    <b>{t}</b>
                  </td>
                  <td>{d}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </section>

        <section id="jakosc">
          <h2>12. Jakość i testy</h2>
          <ul>
            <li>Testy backendu (pytest, ok. 330) działają na prawdziwym PostgreSQL, bez mockowania bazy; migracje są sprawdzane w górę i w dół.</li>
            <li>Testy end-to-end w przeglądarce (Playwright) obejmują scenariusze każdej iteracji (ok. 120, w CI w trzech częściach); z nich powstają zrzuty ekranu w repozytorium i obrazy tego przewodnika. Osobny test przechodzi instrukcję z części I, więc zmiana przycisku w aplikacji wymusza poprawkę przewodnika. Scenariusz oddania (<code>scenariusz-oddania.spec.ts</code>) przechodzi cały przepływ demo na HIPO.</li>
            <li>CI (GitHub Actions): lint i testy backendu, typy, lint i build frontu, e2e, budowa obrazu Docker; PR tylko z dokumentacją pomija ciężkie kroki.</li>
            <li>Pracę wspierają agenci pomocniczy: weryfikator (pełna kontrola przed PR), recenzent spójności (zgodność z niezmiennikami) i dokumentalista.</li>
            <li>Praca iteracyjna: każda iteracja to kawałek „od bazy do ekranu” (backend, front, testy) i osobny pull request z instrukcją sprawdzenia i zrzutami.</li>
          </ul>
        </section>

        <section id="iteracje">
          <h2>13. Iteracje i plan</h2>
          <table className="guide-table">
            <thead>
              <tr>
                <th>Iteracja</th>
                <th>Temat</th>
                <th>Zakres</th>
              </tr>
            </thead>
            <tbody>
              {ITERATIONS.map(([n, t, d]) => (
                <tr key={t}>
                  <td>{n}</td>
                  <td>
                    <b>{t}</b>
                  </td>
                  <td>{d}</td>
                </tr>
              ))}
            </tbody>
          </table>
          <h3>Plan</h3>
          <table className="guide-table">
            <tbody>
              {PLAN.map(([n, d]) => (
                <tr key={n}>
                  <td>{n}</td>
                  <td>{d}</td>
                </tr>
              ))}
            </tbody>
          </table>
          <p className="muted">Przebieg, uwagi z przeglądów i backlog: docs/iteracje.md; plany iteracji 8–18: docs/plan/; materiały do oddania: docs/oddanie/. Pełny dokument projektu: docs/analyst-workbench.md, dokumentacja techniczna: docs/dev/.</p>
        </section>

        <section id="slownik">
          <h2>14. Słownik</h2>
          <dl className="guide-dl">
            {GLOSSARY.map(([t, d]) => (
              <div key={t}>
                <dt>{t}</dt>
                <dd>{d}</dd>
              </div>
            ))}
          </dl>
        </section>
      </article>
    </div>
  );
}
