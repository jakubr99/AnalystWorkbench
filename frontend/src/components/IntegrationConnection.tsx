import type { IntegrationSettings, Schemas } from "../api/client";
import { useCheckConnection, useIntegrationSettings, useSetIntegrationMode } from "../api/hooks";
import { confirmDialog } from "./ConfirmDialog";

type Check = Schemas["ConnectionCheckOut"];

/** Opis trybu integracji projektu w jednym zdaniu (ustawienia projektu i panel administracji). */
export function modeSummary(s: IntegrationSettings): string {
  if (s.server_mode === "off") return "integracje wyłączone na serwerze";
  if (s.effective_mode === "live") return `Atlassian Cloud (${s.atlassian_site ?? "witryna z ustawień serwera"})`;
  return "symulacja";
}

/**
 * Tryb integracji projektu i „Sprawdź połączenie” (iteracja 15, ADR-31, Z15-1, A-6).
 * Tryb przełącza administrator systemu; sprawdzić połączenie może też lider zespołu projektu.
 */
export function IntegrationConnection({ projectId, onDone }: { projectId: string; onDone: (m: string) => void }) {
  const settings = useIntegrationSettings(projectId);
  const setMode = useSetIntegrationMode(projectId);
  const check = useCheckConnection(projectId);
  if (!settings.data) return null;
  const s = settings.data;
  const live = s.effective_mode === "live";
  const canCheck = s.can_change_mode || s.can_edit;
  const blocked = !live
    ? s.server_mode !== "live"
      ? "Serwer działa w trybie symulacji (AWB_INTEGRATIONS_MODE=mock). Przełączenie na Atlassian Cloud wymaga trybu live w ustawieniach serwera."
      : !s.atlassian_configured
        ? "Serwer nie ma danych połączenia z Atlassian Cloud (adres witryny, e-mail i token API ustawia administrator serwera)."
        : null
    : null;
  const blockers = s.mode_blockers ?? [];

  async function switchMode() {
    const target = live ? "simulation" : "atlassian";
    const ok = await confirmDialog({
      title: live ? "Wrócić do symulacji?" : "Przełączyć projekt na Atlassian Cloud?",
      message: live
        ? "Jira, Confluence i operacje AI znów będą symulowane w aplikacji (ADR-34), a nagłówek projektu pokaże znacznik „Tryb symulacji”. Prawdziwe zgłoszenia i strony zostaną bez zmian."
        : `Jira i Confluence projektu będą prawdziwymi systemami w witrynie ${s.atlassian_site}. Wysyłka z AWB zmieni prawdziwe zgłoszenia i strony. Operacje AI pójdą do prawdziwego dostawcy z ustawień serwera i zużyją jego dzienny limit (ADR-34). Teams zostaje symulacją.`,
      confirmLabel: live ? "Wróć do symulacji" : "Przełącz na Atlassian Cloud",
    });
    if (!ok) return;
    setMode.mutate(target, {
      onSuccess: (data) => onDone(`Tryb integracji projektu: ${modeSummary(data)}.`),
    });
  }

  return (
    <div className="integration-connection" aria-label="Połączenie z systemami">
      <div className="row">
        <span className="small">
          Tryb integracji: <b data-testid="integration-mode">{modeSummary(s)}</b>
        </span>
        <span className="spacer" />
        {canCheck && s.server_mode !== "off" && (
          <button className="btn sm" disabled={check.isPending} onClick={() => check.mutate()}>
            {check.isPending ? "Sprawdzanie…" : "Sprawdź połączenie"}
          </button>
        )}
        {s.can_change_mode && s.server_mode !== "off" && (
          <button className="btn sm" disabled={setMode.isPending || (!live && (!!blocked || blockers.length > 0))} onClick={switchMode}>
            {live ? "Wróć do symulacji" : "Przełącz na Atlassian Cloud"}
          </button>
        )}
      </div>
      {s.can_change_mode && blocked && <p className="small muted hint">{blocked}</p>}
      {s.can_change_mode && !blocked && blockers.length > 0 && (
        <p className="small warn-text hint">
          Tryb można zmienić, gdy projekt nie ma: {blockers.join("; ")}.
        </p>
      )}
      {!s.can_change_mode && <p className="small muted hint">Tryb integracji projektu zmienia administrator systemu.</p>}
      {setMode.isError && <p className="error small">{setMode.error.message}</p>}
      {check.isError && <p className="error small">{check.error.message}</p>}
      {check.data && <CheckList result={check.data} />}
    </div>
  );
}

function CheckList({ result }: { result: Check }) {
  return (
    <div className="connection-check" role="status" aria-label="Wynik sprawdzenia połączenia">
      <p className="small">
        <b>{result.ok ? "Połączenie działa" : "Połączenie wymaga uwagi"}</b>{" "}
        <span className="muted">— sprawdzono {result.target === "atlassian" ? "Atlassian Cloud" : "symulację"}</span>
      </p>
      <ul className="check-list">
        {result.checks.map((c) => (
          <li key={c.label} data-ok={c.ok === null ? "warn" : String(c.ok)}>
            <span aria-hidden="true">{c.ok === true ? "✓" : c.ok === false ? "✗" : "!"}</span> <b>{c.label}</b>
            {c.detail && <span className="muted"> — {c.detail}</span>}
          </li>
        ))}
      </ul>
    </div>
  );
}
