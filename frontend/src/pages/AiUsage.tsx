import { useState } from "react";
import { useParams } from "react-router-dom";
import type { Schemas } from "../api/client";
import { useAiCoach, useAiCoachSummary, useProjectAiUsage } from "../api/hooks";
import { AI_OPERATION_STATUS_LABEL, AI_PROVIDER_SLOT_LABEL, AI_TIER_LABEL, formatDate, formatTokens } from "../lib/labels";

type Acceptance = Schemas["AiAcceptanceOut"];

/** Okresy panelu; 0 — od początku projektu (uwaga 9 z przeglądu 0.12.0). */
const PERIODS = [7, 30, 90, 0];
const pct = (v?: number | null) => (v == null ? "—" : `${Math.round(v * 100)}%`);
const usd = (v?: number | null) => (v == null ? "—" : v === 0 ? "0 USD" : `${v < 0.01 ? v.toFixed(4) : v.toFixed(2)} USD`);

/**
 * Panel „Zużycie AI” (iteracja 11, ADR-26) — dla lidera zespołu i administratora (Z11-4). Liczby liczy skrypt
 * z operacji AI i decyzji o propozycjach; koszt „gdyby był płatny” to szacunek z cen w konfiguracji.
 */
export function AiUsage() {
  const { projectId } = useParams();
  const [days, setDays] = useState(30);
  const usage = useProjectAiUsage(projectId, days);
  const d = usage.data;

  return (
    <>
      <h1>Zużycie AI</h1>
      <p className="lead">
        Ile zapytań idzie do których modeli, ile to kosztuje i czy propozycje AI się przydają. Model wybiera konfiguracja według rodzaju
        operacji (ekstrakcja — duży, ocena i kryteria — średni, szkic — mały); zapasowy dostawca działa tylko po zgodzie analityka.
      </p>
      {usage.isError && <p className="error">{usage.error.message}</p>}
      {usage.isLoading && <p className="muted">Wczytywanie…</p>}
      {d && (
        <>
          <section className="panel" aria-label="Dziś">
            <h2 style={{ marginTop: 0 }}>
              Dziś <span className="small muted">(doba limitu do {d.today.resets_at_label}; wszystkie projekty)</span>
            </h2>
            <div className="kpis">
              <div className="kpi" data-testid="today-total">
                <span>Zapytania do głównego dostawcy</span>
                <strong>
                  {d.today.used}
                  {d.today.limit != null && ` z ${d.today.limit}`}
                </strong>
              </div>
              {d.today.by_model
                .filter((m) => m.provider_slot === "primary")
                .map((m) => (
                <div key={`${m.model}-${m.provider_slot}`} className={`kpi ${m.blocked ? "warn" : ""}`}>
                  <span>
                    {m.model}
                    {m.provider_slot === "secondary" && " (zapasowy)"}
                  </span>
                  <strong>
                    {m.used}
                    {m.limit != null && ` z ${m.limit}`}
                  </strong>
                </div>
              ))}
              {d.today.secondary && (
                <div className="kpi">
                  <span>Zapasowy dostawca: {d.today.secondary.label}</span>
                  <strong>
                    {d.today.secondary.used}
                    {d.today.secondary.limit != null && ` z ${d.today.secondary.limit}`}
                  </strong>
                </div>
              )}
            </div>
            <table className="guide-table" aria-label="Routing modeli">
              <thead>
                <tr>
                  <th>Rodzaj operacji</th>
                  <th>Poziom</th>
                  <th>Model</th>
                  <th title="Zapytania tego rodzaju operacji od początku doby limitu">Dziś</th>
                  <th title="Licznik modelu jest wspólny dla wszystkich rodzajów operacji, które z niego korzystają">Model dziś</th>
                </tr>
              </thead>
              <tbody>
                {d.today.routes.map((r) => (
                  <tr key={r.kind}>
                    <td>{r.kind_label}</td>
                    <td>{r.tier_label}</td>
                    <td>{r.model ?? "—"}</td>
                    <td className="num">{r.kind_used}</td>
                    <td>
                      {r.used}
                      {r.limit != null && ` z ${r.limit}`} {r.blocked && <span className="chip danger">limit wyczerpany</span>}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </section>

          <div className="row" style={{ gap: 8, alignItems: "center", margin: "0 0 12px" }}>
            <span className="small muted">Okres projektu:</span>
            <div className="segmented" role="group" aria-label="Okres">
              {PERIODS.map((p) => (
                <button key={p} type="button" aria-pressed={p === days} onClick={() => setDays(p)}>
                  {p === 0 ? "od początku" : `${p} ${p === 1 ? "dzień" : "dni"}`}
                </button>
              ))}
            </div>
            <span className="small muted">od {formatDate(d.since)}</span>
          </div>

          <div className="kpis">
            <div className="kpi">
              <span>Operacje AI</span>
              <strong>{d.totals.operations}</strong>
            </div>
            <div className="kpi">
              <span>Zapytania do modeli</span>
              <strong>{d.totals.requests}</strong>
            </div>
            <div className="kpi">
              <span>Tokeny (wejście / wyjście)</span>
              <strong style={{ fontSize: 20 }}>
                {formatTokens(d.totals.input_tokens)} / {formatTokens(d.totals.output_tokens)}
              </strong>
              {d.totals.unreported_requests > 0 && (
                <span className="small" data-testid="unreported-tokens">
                  + ok. {formatTokens(d.totals.unreported_input_tokens)} wej. (szacunek) z {d.totals.unreported_requests} prób bez
                  odpowiedzi
                </span>
              )}
            </div>
            <div className="kpi">
              <span>Koszt faktyczny</span>
              <strong>{usd(d.totals.cost)}</strong>
            </div>
            <div className="kpi brand" data-testid="list-cost">
              <span>Gdyby był płatny (szacunek)</span>
              <strong>{d.totals.list_cost_complete || d.totals.list_cost ? usd(d.totals.list_cost) : "brak cen"}</strong>
            </div>
            <div className="kpi">
              <span>Artefakty z pomocą AI</span>
              <strong>{d.totals.ai_artifacts}</strong>
            </div>
            <div className="kpi">
              <span>Koszt na artefakt (szacunek)</span>
              <strong>{usd(d.totals.list_cost_per_artifact)}</strong>
            </div>
          </div>
          {!d.totals.list_cost_complete && d.totals.unpriced_models.length > 0 && (
            <p className="small muted" role="note">
              Brak ceny dla: {d.totals.unpriced_models.join(", ")} — szacunek „gdyby był płatny” ich nie obejmuje. Ceny dopisuje się w
              konfiguracji (AWB_AI_EXTRA_PRICES).
            </p>
          )}

          {projectId && <AiCoach projectId={projectId} days={days} />}

          <section className="panel" aria-label="Akceptacja propozycji">
            <h2 style={{ marginTop: 0 }}>Czy propozycje AI się przydają</h2>
            <div className="kpis">
              <AcceptanceKpi title="Propozycje ze źródeł (skrzynka)" a={d.acceptance_sources} testId="acceptance-sources" />
              <AcceptanceKpi title="Propozycje w edytorze storki" a={d.acceptance_editor} testId="acceptance-editor" />
            </div>
            <p className="small muted" style={{ marginBottom: 0 }}>
              Przyjęte = zaakceptowane bez zmian i z poprawką, liczone wśród rozstrzygniętych. „Bez poprawki” mówi, jak często wynik modelu był
              gotowy do użycia.
            </p>
          </section>

          <section className="panel" aria-label="Modele">
            <h2 style={{ marginTop: 0 }}>Modele</h2>
            <table className="guide-table">
              <thead>
                <tr>
                  <th>Model</th>
                  <th>Dostawca</th>
                  <th>Poziomy</th>
                  <th>Operacje</th>
                  <th>Zapytania</th>
                  <th>Tokeny wej. / wyj.</th>
                  <th>Śr. czas</th>
                  <th>Koszt</th>
                  <th>Gdyby płatny</th>
                </tr>
              </thead>
              <tbody>
                {d.by_model.map((m) => (
                  <tr key={`${m.model}-${m.provider_slot}`}>
                    <td>{m.model}</td>
                    <td>{m.provider_slot_label}</td>
                    <td>{m.tiers.join(", ") || "—"}</td>
                    <td>{m.operations}</td>
                    <td>{m.requests}</td>
                    <td>
                      {formatTokens(m.input_tokens)} / {formatTokens(m.output_tokens)}
                      {m.unreported_requests > 0 && (
                        <div className="small muted">
                          + ok. {formatTokens(m.unreported_input_tokens)} wej. (szacunek, {m.unreported_requests} prób)
                        </div>
                      )}
                    </td>
                    <td>{m.latency_ms_avg != null ? `${(m.latency_ms_avg / 1000).toFixed(1)} s` : "—"}</td>
                    <td>{usd(m.cost)}</td>
                    <td>{m.list_cost_known ? usd(m.list_cost) : "brak ceny"}</td>
                  </tr>
                ))}
                {d.by_model.length === 0 && (
                  <tr>
                    <td colSpan={9} className="muted">
                      Brak operacji AI w tym okresie.
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
            <p className="small muted">
              Zapytania obejmują ponowienia i model zapasowy. Dla prób bez odpowiedzi (przeciążenie, przekroczony czas, restart
              aplikacji) dostawca nie odsyła zużycia, choć zwykle je nalicza — ich tokeny to nasz szacunek, poza sumą i kosztem. Liczby
              mogą się różnić od panelu dostawcy, bo ten pokazuje inny okres i wszystkie aplikacje na tym kluczu.
            </p>
            <h3>Rodzaje operacji</h3>
            <table className="guide-table">
              <thead>
                <tr>
                  <th>Rodzaj</th>
                  <th>Poziom</th>
                  <th>Operacje</th>
                  <th>Udane</th>
                  <th>Błędy</th>
                  <th>Sam skrypt</th>
                  <th>Zapytania</th>
                </tr>
              </thead>
              <tbody>
                {d.by_kind.map((k) => (
                  <tr key={k.kind}>
                    <td>{k.kind_label}</td>
                    <td>{AI_TIER_LABEL[k.tier]}</td>
                    <td>{k.operations}</td>
                    <td>{k.succeeded}</td>
                    <td>{k.failed}</td>
                    <td>{k.script_only}</td>
                    <td>{k.requests}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </section>

          <section className="panel" aria-label="Najdroższe operacje">
            <h2 style={{ marginTop: 0 }}>10 najdroższych operacji</h2>
            <table className="guide-table">
              <thead>
                <tr>
                  <th>Kiedy</th>
                  <th>Operacja</th>
                  <th>Czego dotyczy</th>
                  <th>Kto</th>
                  <th>Model</th>
                  <th>Zapytania</th>
                  <th>Tokeny</th>
                  <th>Gdyby płatny</th>
                </tr>
              </thead>
              <tbody>
                {d.top_operations.map((o) => (
                  <tr key={o.id}>
                    <td>{formatDate(o.created_at)}</td>
                    <td>
                      {o.kind_label}
                      {o.status === "failed" && <span className="chip danger"> {AI_OPERATION_STATUS_LABEL.failed}</span>}
                    </td>
                    <td>{o.subject ?? "—"}</td>
                    <td>{o.requested_by ?? "—"}</td>
                    <td>
                      {o.model ?? "—"}
                      {o.tier && <span className="muted"> · {AI_TIER_LABEL[o.tier]}</span>}
                      {o.provider_slot === "secondary" && <span className="chip warn"> {AI_PROVIDER_SLOT_LABEL.secondary}</span>}
                    </td>
                    <td>{o.requests}</td>
                    <td>{formatTokens(o.tokens)}</td>
                    <td>{usd(o.list_cost)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </section>
        </>
      )}
    </>
  );
}

function AcceptanceKpi({ title, a, testId }: { title: string; a: Acceptance; testId: string }) {
  return (
    <div className="kpi" data-testid={testId}>
      <span>{title}</span>
      <strong>{pct(a.acceptance_rate)}</strong>
      <span className="small">
        przyjęte {a.accepted + a.edited} (bez poprawki {a.accepted}, {pct(a.unchanged_rate)}) · odrzucone {a.rejected} · czeka {a.pending}
      </span>
    </div>
  );
}

const TIP_CHIP: Record<string, { cls: string; label: string }> = {
  warn: { cls: "warn", label: "do poprawy" },
  info: { cls: "", label: "warto wiedzieć" },
  ok: { cls: "ok", label: "działa dobrze" },
};

/**
 * AI Coach (ADR-40, M10 w wersji pośredniej): porady liczy skrypt z dziennika operacji AI projektu, bez modelu.
 * „Podsumuj z AI” wysyła jedno zapytanie do mniejszego modelu — tylko porady i liczby, bez treści storek i źródeł.
 */
function AiCoach({ projectId, days }: { projectId: string; days: number }) {
  const coach = useAiCoach(projectId, days);
  const summarize = useAiCoachSummary(projectId);
  const c = coach.data;
  if (!c) return null;
  const op = c.summary_operation;
  const running = op?.status === "queued" || op?.status === "running";
  const result = op?.status === "succeeded" ? (op.result_summary as { coach?: { summary: string; actions: { text: string; based_on: string }[] } })?.coach : undefined;
  const hasOps = !(c.tips.length === 1 && c.tips[0].code === "C00");
  return (
    <section className="panel" aria-label="AI Coach" data-testid="ai-coach">
      <div className="row" style={{ justifyContent: "space-between", alignItems: "baseline", gap: 8, flexWrap: "wrap" }}>
        <h2 style={{ margin: 0 }}>AI Coach</h2>
        {hasOps && (
          <button
            type="button"
            className="btn sm pri"
            disabled={running || summarize.isPending}
            onClick={() => summarize.mutate({ days, force: !!op && c.summary_current, provider_slot: "primary" })}
            title="Jedno zapytanie do mniejszego modelu. Model dostaje tylko porady i liczby z tej sekcji — bez treści storek i źródeł."
          >
            {running ? "Podsumowuję…" : op && c.summary_current ? "Podsumuj ponownie (AI)" : "Podsumuj z AI"}
          </button>
        )}
      </div>
      <p className="small muted">
        Porady liczy skrypt z operacji AI projektu w wybranym okresie (akceptacja propozycji, powtórzenia, błędy, limit dnia) — bez modelu i bez
        zużycia limitu.
      </p>
      {summarize.isError && <p className="error">{summarize.error.message}</p>}
      {op?.status === "failed" && <p className="error">Podsumowanie nie powiodło się: {op.error}</p>}
      {result && (
        <div className="ai-result" data-testid="ai-coach-summary">
          <p style={{ marginTop: 0 }}>
            <strong>Podsumowanie AI</strong>{" "}
            <span className="small muted">
              ({op?.model}, {op && formatDate(op.finished_at ?? op.created_at)}
              {!c.summary_current && " — porady zmieniły się od tego podsumowania"})
            </span>
          </p>
          <p>{result.summary}</p>
          {result.actions.length > 0 && (
            <ol style={{ marginBottom: 0 }}>
              {result.actions.map((a) => (
                <li key={a.text}>
                  {a.text} <span className="small muted">({a.based_on})</span>
                </li>
              ))}
            </ol>
          )}
        </div>
      )}
      <ul className="coach-tips" style={{ listStyle: "none", padding: 0, margin: 0 }}>
        {c.tips.map((t) => (
          <li key={t.code + (t.kind ?? "")} style={{ padding: "8px 0", borderTop: "1px solid var(--rule)" }} data-testid={`coach-tip-${t.code}`}>
            <span className={`chip ${TIP_CHIP[t.severity].cls}`}>{TIP_CHIP[t.severity].label}</span> <strong>{t.title}</strong>
            <div className="small">{t.detail}</div>
          </li>
        ))}
      </ul>
    </section>
  );
}
