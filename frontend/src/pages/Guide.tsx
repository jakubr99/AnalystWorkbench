import { ADRS, DATA_GROUPS, GLOSSARY, INVARIANTS, ITERATIONS, KPIS, MODEL_CHOICE, MODULES, MODULE_STATE, PLAN, PRINCIPLES, PROBLEMS, ROLES, SECTIONS, SECURITY, SUMMARY } from "../guide/content";

const images = import.meta.glob("../guide/img/*.jpg", { eager: true, import: "default" }) as Record<string, string>;
const img = (name: string) => images[`../guide/img/${name}.jpg`];

/** Dokumentacja biznesowa i projektowa rozwiązania — do przeglądu (np. przez prowadzącego zajęcia). */
export function Guide() {
  return (
    <div className="guide">
      <aside className="guide-nav" aria-label="Spis treści dokumentacji">
        <h2>Dokumentacja</h2>
        <ul>
          {SECTIONS.map((s) => (
            <li key={s.id}>
              <a href={`#${s.id}`}>{s.title}</a>
            </li>
          ))}
        </ul>
        <p className="muted">
          Pełny dokument: <code>docs/analyst-workbench.md</code>. Dokumentacja techniczna: <code>docs/dev/</code>. <a href="/docs">API</a>.
        </p>
      </aside>

      <article className="guide-body">
        <section id="streszczenie">
          <h1>Analyst Workbench — dokumentacja rozwiązania</h1>
          <p className="guide-lead">
            Narzędzie dla analityka biznesowo-systemowego, w którym wymagania są <b>żywym modelem</b> — grafem powiązanych procesów, kroków, storek,
            reguł, pojęć, pytań i właścicieli — a operacje AI są zapisane jako skille. Projekt zaliczeniowy szkolenia „AI-First Analityk Architekt”
            (wariant B — aplikacja). Przykładowa domena: bankowość detaliczna, proces „Wniosek o kredyt gotówkowy online”.
          </p>
          <h2>0. Streszczenie</h2>
          <p>{SUMMARY.what}</p>
          <div className="guide-cards">
            {SUMMARY.highlights.map(([t, d]) => (
              <div className="guide-card" key={t}>
                <h4>{t}</h4>
                <p>{d}</p>
              </div>
            ))}
          </div>
          <table className="guide-table" data-testid="guide-numbers">
            <tbody>
              {SUMMARY.numbers.map(([n, d]) => (
                <tr key={d}>
                  <td>
                    <b>{n}</b>
                  </td>
                  <td>{d}</td>
                </tr>
              ))}
            </tbody>
          </table>
          <h3>Jak sprawdzić w 15 minut (projekt HIPO)</h3>
          <ol data-testid="guide-demo">
            {SUMMARY.demo.map((d) => (
              <li key={d}>{d}</li>
            ))}
          </ol>
          <p className="muted">{SUMMARY.outOfScope}</p>
          <p className="muted">
            Dalsze rozdziały opisują cały system: problem i koncepcję (1–2), wszystkie ekrany z obrazami z aktualnej aplikacji (3), role (4),
            architekturę i model danych (5–6), AI i bezpieczeństwo (7), decyzje (8), jakość (9) i przebieg iteracji (10).
          </p>
        </section>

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
          <h2>3. Moduły</h2>
          <p>Stan wg wersji 0.19.1 (iteracja 18). Obrazy pochodzą z aktualnej aplikacji na danych projektu HIPO (generuje je test e2e, w którym wszystkie projekty są w symulacji — stąd pasek „Tryb symulacji”). „Symulacja” oznacza, że funkcja działa za wymiennym adapterem na danych przykładowych; o trybie decyduje jeden przełącznik na projekt (ADR-34): KRED — symulacja, HIPO — prawdziwe Gemini, Jira i Confluence.</p>
          <h3>Moduły z dokumentu głównego (M0–M10) a stan aplikacji</h3>
          <table className="guide-table" data-testid="guide-module-state">
            <thead>
              <tr>
                <th>Moduł</th>
                <th>Stan w aplikacji</th>
                <th>Co dokładnie</th>
              </tr>
            </thead>
            <tbody>
              {MODULE_STATE.map(([id, name, state, what]) => (
                <tr key={id}>
                  <td>
                    {id} {name}
                  </td>
                  <td>{state}</td>
                  <td>{what}</td>
                </tr>
              ))}
            </tbody>
          </table>
          <h3>Ekrany i funkcje</h3>
          {MODULES.map((m) => (
            <div className="guide-module" key={m.id} data-module={m.id}>
              <div>
                <h3>
                  {m.name} <span className="guide-badge">{m.state}</span>
                </h3>
                <p>{m.text}</p>
                {m.more && (
                  <details className="guide-more">
                    <summary>Więcej</summary>
                    <p>{m.more}</p>
                  </details>
                )}
              </div>
              {m.img && img(m.img) && <img src={img(m.img)} alt={`Ekran: ${m.name}`} loading="lazy" />}
            </div>
          ))}
        </section>

        <section id="role">
          <h2>4. Role i uprawnienia</h2>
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
        </section>

        <section id="architektura">
          <h2>5. Architektura</h2>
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
          <h2>6. Model danych</h2>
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

        <section id="ai">
          <h2>7. AI i bezpieczeństwo</h2>
          <p>
            Zasada nadrzędna: <b>AI proponuje, człowiek decyduje</b>, a deterministyczny kod robi wszystko, co da się policzyć bez modelu (ADR-15).
            Na demo AI działa w trybie symulacji, bez klucza: nagrania wyników dla dwóch przykładowych transkryptów i prosta heurystyka dla pozostałych.
          </p>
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

        <section id="adr">
          <h2>8. Decyzje architektoniczne (ADR)</h2>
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
          <h2>9. Jakość i testy</h2>
          <ul>
            <li>Testy backendu (pytest, ok. 300) działają na prawdziwym PostgreSQL, bez mockowania bazy; migracje są sprawdzane w górę i w dół.</li>
            <li>Testy end-to-end w przeglądarce (Playwright) obejmują scenariusze każdej iteracji (ok. 110 w 29 plikach, w CI w trzech częściach); z nich powstają zrzuty ekranu w repozytorium i obrazy tego przewodnika. Scenariusz oddania (<code>scenariusz-oddania.spec.ts</code>) przechodzi cały przepływ demo na HIPO.</li>
            <li>CI (GitHub Actions): lint i testy backendu, typy, lint i build frontu, e2e, budowa obrazu Docker; PR tylko z dokumentacją pomija ciężkie kroki.</li>
            <li>Pracę wspierają agenci pomocniczy: weryfikator (pełna kontrola przed PR), recenzent spójności (zgodność z niezmiennikami) i dokumentalista.</li>
            <li>Praca iteracyjna: każda iteracja to kawałek „od bazy do ekranu” (backend, front, testy) i osobny pull request z instrukcją sprawdzenia i zrzutami.</li>
          </ul>
        </section>

        <section id="iteracje">
          <h2>10. Przebieg iteracji, status i plan</h2>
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
          <p className="muted">Przebieg, uwagi z przeglądów i backlog: docs/iteracje.md; plany iteracji 8–18: docs/plan/; materiały do oddania: docs/oddanie/.</p>
        </section>

        <section id="slownik">
          <h2>11. Słownik</h2>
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
