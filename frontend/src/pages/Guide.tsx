import { useState } from "react";
import { setUserEmail } from "../api/client";
import {
  DEMO_PLANS,
  GLOSSARY,
  MODULES,
  PRESENTER_MESSAGES,
  PRESENTER_PITFALLS,
  PRESENTER_QUESTIONS,
  PRINCIPLES,
  ROLES,
  SCENARIOS,
  SECTIONS,
  STATUS_ROWS,
} from "../guide/content";

/** Interaktywny przewodnik biznesowy po rozwiązaniu: role, moduły, scenariusze, przewodnik prowadzącego. */
export function Guide() {
  const [presenter, setPresenter] = useState(false);
  const [roleId, setRoleId] = useState(ROLES[2].id);
  const [done, setDone] = useState<Record<string, boolean>>({});
  const role = ROLES.find((r) => r.id === roleId)!;
  const sections = SECTIONS.filter((s) => presenter || !s.presenterOnly);

  const openDemo = (email: string) => {
    setUserEmail(email);
    window.location.assign("/");
  };

  return (
    <div className="guide">
      <aside className="guide-nav" aria-label="Spis treści przewodnika">
        <h2>Przewodnik</h2>
        <ul>
          {sections.map((s) => (
            <li key={s.id}>
              <a href={`#${s.id}`}>{s.title}</a>
            </li>
          ))}
        </ul>
        <label className="guide-toggle">
          <input type="checkbox" checked={presenter} onChange={(e) => setPresenter(e.target.checked)} /> Tryb prowadzącego
        </label>
      </aside>

      <article className="guide-body">
        <section id="po-co">
          <h1>Analyst Workbench — przewodnik biznesowy</h1>
          <p>
            Analityk biznesowo-systemowy utrzymuje „żywy model wymagań”: procesy, kroki, storki, reguły, pojęcia i pytania do biznesu
            połączone w graf. Gdy zmienia się jedna rzecz, narzędzie pokazuje, co jeszcze trzeba sprawdzić.
          </p>
          <div className="guide-cards">
            {PRINCIPLES.map((p) => (
              <div className="guide-card" key={p.title}>
                <h3>{p.title}</h3>
                <p>{p.text}</p>
              </div>
            ))}
          </div>
        </section>

        <section id="role">
          <h2>2. Role i uprawnienia</h2>
          <p>Wybierz rolę, aby zobaczyć, co może, a czego nie. Przycisk przełącza demo na przykładowe konto tej roli.</p>
          <div className="guide-pills" role="tablist" aria-label="Rola">
            {ROLES.map((r) => (
              <button
                key={r.id}
                role="tab"
                aria-selected={r.id === roleId}
                className={r.id === roleId ? "on" : ""}
                onClick={() => setRoleId(r.id)}
              >
                {r.name}
              </button>
            ))}
          </div>
          <div className="guide-card" data-testid="guide-role">
            <h3>{role.name}</h3>
            <p>{role.who}</p>
            <div className="guide-two">
              <div>
                <h4>Może</h4>
                <ul>{role.can.map((c) => <li key={c}>{c}</li>)}</ul>
              </div>
              <div>
                <h4>Nie może</h4>
                <ul>{role.cannot.map((c) => <li key={c}>{c}</li>)}</ul>
              </div>
            </div>
            {role.email ? (
              <button className="btn" onClick={() => openDemo(role.email!)}>
                Otwórz demo jako: {role.name}
              </button>
            ) : (
              <p className="muted">Ta rola nie ma osobnego konta w demo; nadaje się ją w zakładce Zespół.</p>
            )}
          </div>
        </section>

        <section id="moduly">
          <h2>3. Moduły krok po kroku</h2>
          {MODULES.map((m) => (
            <details className="guide-card" key={m.id} data-module={m.id}>
              <summary>
                <b>{m.name}</b> — {m.purpose}
              </summary>
              <p>
                <b>Kiedy użyć:</b> {m.when}
              </p>
              {m.tip && (
                <p className="muted">
                  <b>Wskazówka:</b> {m.tip}
                </p>
              )}
            </details>
          ))}
        </section>

        <section id="scenariusze">
          <h2>4. Scenariusze do przeklikania</h2>
          <p>Odhaczaj kroki w trakcie pokazu; zaznaczenia są tylko na tej stronie.</p>
          {SCENARIOS.map((s) => (
            <div className="guide-card" key={s.id} data-scenario={s.id}>
              <h3>{s.title}</h3>
              <p>{s.goal}</p>
              <ol className="guide-steps">
                {s.steps.map((step, i) => {
                  const k = `${s.id}-${i}`;
                  return (
                    <li key={k}>
                      <label>
                        <input type="checkbox" checked={!!done[k]} onChange={(e) => setDone({ ...done, [k]: e.target.checked })} /> {step}
                      </label>
                    </li>
                  );
                })}
              </ol>
              <p>
                <b>Efekt:</b> {s.result}
              </p>
              <button className="btn" onClick={() => openDemo(s.role)}>
                Otwórz demo jako {s.role.startsWith("admin") ? "administrator" : s.role.startsWith("lider") ? "lider zespołu" : "Analityk A"}
              </button>
            </div>
          ))}
        </section>

        {presenter && (
          <section id="prowadzacy" data-testid="guide-presenter">
            <h2>5. Przewodnik prowadzącego</h2>
            <div className="guide-cards">
              {DEMO_PLANS.map((p) => (
                <div className="guide-card" key={p.title}>
                  <h3>{p.title}</h3>
                  <ul>{p.agenda.map((a) => <li key={a}>{a}</li>)}</ul>
                </div>
              ))}
            </div>
            <div className="guide-cards">
              <div className="guide-card">
                <h3>Kluczowe komunikaty</h3>
                <ul>{PRESENTER_MESSAGES.map((a) => <li key={a}>{a}</li>)}</ul>
              </div>
              <div className="guide-card">
                <h3>Pytania do uczestników</h3>
                <ul>{PRESENTER_QUESTIONS.map((a) => <li key={a}>{a}</li>)}</ul>
              </div>
              <div className="guide-card">
                <h3>Pułapki</h3>
                <ul>{PRESENTER_PITFALLS.map((a) => <li key={a}>{a}</li>)}</ul>
              </div>
            </div>
          </section>
        )}

        <section id="slownik">
          <h2>6. Słownik i status prac</h2>
          <dl className="guide-dl">
            {GLOSSARY.map(([t, d]) => (
              <div key={t}>
                <dt>{t}</dt>
                <dd>{d}</dd>
              </div>
            ))}
          </dl>
          <table className="guide-table">
            <thead>
              <tr>
                <th>Obszar</th>
                <th>Stan</th>
              </tr>
            </thead>
            <tbody>
              {STATUS_ROWS.map(([a, s]) => (
                <tr key={a}>
                  <td>{a}</td>
                  <td>{s}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </section>
      </article>
    </div>
  );
}
