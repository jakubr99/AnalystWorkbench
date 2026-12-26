import { useState } from "react";
import { useParams } from "react-router-dom";
import type { Schemas } from "../api/client";
import { useProjectAiUsage } from "../api/hooks";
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
