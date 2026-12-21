import { expect, test, type Page } from "@playwright/test";

/**
 * Iteracja 15 (ADR-31): tryb integracji projektu (symulacja / Atlassian Cloud) i „Sprawdź połączenie”.
 * Serwer e2e działa w symulacji — prawdziwej sieci nie ma. Zachowanie adapterów REST sprawdzają testy kontraktu
 * backendu (atrapa Atlassian); tutaj ekran ustawień, blokada przełączenia i wygląd projektu na Atlassian Cloud
 * (ostatni scenariusz podstawia odpowiedzi serwera dla przeglądu i ustawień, bo e2e nie łączy się z Atlassian).
 */

const SHOTS = process.env.AWB_SCREENSHOTS?.endsWith("iteracja-15") ? process.env.AWB_SCREENSHOTS : undefined;
const shot = async (page: Page, name: string, fullPage = true) => {
  if (SHOTS) await page.screenshot({ path: `${SHOTS}/${name}.png`, fullPage });
};

const ADMIN = "admin@bank.example.com";
const LEAD = "lider@bank.example.com";
const loginAs = (page: Page, email: string) => page.addInitScript((e) => localStorage.setItem("awb.userEmail", e), email);

async function kred(page: Page, email = LEAD) {
  const headers = { "X-User-Email": email };
  const me = await (await page.request.get("/api/v1/me", { headers })).json();
  const ws = me.workspaces[0].id as string;
  const projects = await (await page.request.get(`/api/v1/workspaces/${ws}/projects`, { headers })).json();
  const project = projects.find((p: { key: string }) => p.key === "KRED");
  return { project: project.id as string, base: `/w/${ws}/p/${project.id}` };
}

test("Administrator: tryb integracji projektu i sprawdzenie połączenia w panelu Ustawienia", async ({ page }) => {
  await loginAs(page, ADMIN);
  await page.goto("/ustawienia");
  await page.getByRole("navigation", { name: "Struktura" }).getByRole("button", { name: /^KRED/ }).click();
  const section = page.getByRole("region", { name: "Projekt KRED" }).getByRole("region", { name: "Integracje projektu" });
  await expect(section.getByTestId("integration-mode")).toHaveText("symulacja");
  // Serwer w trybie symulacji: przełącznik zablokowany z wyjaśnieniem po polsku.
  await expect(section.getByRole("button", { name: "Przełącz na Atlassian Cloud" })).toBeDisabled();
  await expect(section).toContainText("AWB_INTEGRATIONS_MODE=mock");

  await section.getByRole("button", { name: "Sprawdź połączenie" }).click();
  const result = section.getByRole("status", { name: "Wynik sprawdzenia połączenia" });
  await expect(result).toContainText("Połączenie działa");
  await expect(result).toContainText("Jira: symulacja");
  await expect(result).toContainText("Confluence: symulacja");
  await shot(page, "01-administracja-tryb-integracji");

  // Ustawienia integracji projektu zmienia administrator: klucz Jiry, typy zgłoszeń, słownik, miejsce publikacji.
  const editor = page.getByRole("region", { name: "Projekt KRED" });
  await expect(editor.getByRole("textbox", { name: "Klucz projektu w Jirze" })).toHaveValue("KRED");
  await expect(editor.getByRole("region", { name: "Słownik etykiet" }).locator("input[value='scoring']")).toBeVisible();
  await expect(editor.getByRole("region", { name: "Typy zgłoszeń" }).getByLabel("Story")).toBeChecked();
  // Zły klucz — komunikat po polsku, bez zapisu.
  await editor.getByRole("textbox", { name: "Klucz projektu w Jirze" }).fill("1ZŁY");
  await editor.getByRole("button", { name: "Zapisz ustawienia" }).click();
  await expect(editor).toContainText("Klucz projektu w Jirze to wielkie litery i cyfry");
});

test("Lider zespołu: podsumowanie ustawień i „Sprawdź połączenie” na ekranie Integracje", async ({ page }) => {
  await loginAs(page, LEAD);
  const k = await kred(page);
  await page.goto(`${k.base}/integracje`);
  const settings = page.getByRole("group", { name: "Ustawienia integracji projektu" });
  await expect(settings.locator("summary")).toContainText("tryb: symulacja · projekt w Jirze: KRED");
  await settings.locator("summary").click();
  await expect(settings.getByRole("textbox", { name: "Klucz projektu w Jirze" })).toHaveCount(0); // edycja w Administracji
  await expect(settings).toContainText("Tryb integracji projektu zmienia administrator systemu.");
  await expect(settings.getByRole("button", { name: "Przełącz na Atlassian Cloud" })).toHaveCount(0);

  await settings.getByRole("button", { name: "Sprawdź połączenie" }).click();
  await expect(settings.getByRole("status", { name: "Wynik sprawdzenia połączenia" })).toContainText("Połączenie działa");
  await shot(page, "02-integracje-polaczenie-lider");
});

test("Projekt na Atlassian Cloud: znaczniki Jira Cloud, prawdziwe adresy, bez przycisków symulacji", async ({ page }) => {
  await loginAs(page, LEAD);
  const k = await kred(page);
  // Odpowiedzi serwera dla projektu przełączonego na Atlassian (e2e nie łączy się z prawdziwą witryną).
  await page.route(`**/api/v1/projects/${k.project}/integrations`, async (route) => {
    const res = await route.fetch();
    const body = await res.json();
    body.mode = "live";
    for (const s of body.systems)
      if (s.system !== "teams") {
        s.simulated = false;
        s.latency_ms = null;
        s.base_url = s.system === "jira" ? "https://awb-demo.atlassian.net" : "https://awb-demo.atlassian.net/wiki";
      }
    await route.fulfill({ response: res, json: body });
  });
  await page.route(`**/api/v1/projects/${k.project}/integrations/settings`, async (route) => {
    const res = await route.fetch();
    const body = await res.json();
    Object.assign(body, { mode: "atlassian", server_mode: "live", effective_mode: "live", atlassian_configured: true, atlassian_site: "awb-demo.atlassian.net" });
    await route.fulfill({ response: res, json: body });
  });
  await page.goto(`${k.base}/integracje`);
  await expect(page.getByRole("heading", { name: /Integracje/ }).locator(".chip.cloud")).toHaveText("Atlassian Cloud");
  await expect(page.getByRole("note")).toContainText("Wysyłka z AWB zmienia prawdziwe zgłoszenia i strony.");
  const toolbar = page.getByLabel("Stan systemu Jira");
  await expect(toolbar.getByRole("link", { name: "https://awb-demo.atlassian.net" })).toBeVisible();
  await expect(toolbar).toContainText("Jira Cloud");
  await expect(page.getByRole("button", { name: "Symuluj awarię" })).toHaveCount(0);
  await expect(page.getByRole("button", { name: "Przywróć dane symulacji" })).toHaveCount(0);
  await expect(page.getByRole("button", { name: /^Symuluj zmianę/ })).toHaveCount(0);
  const settings = page.getByRole("group", { name: "Ustawienia integracji projektu" });
  await expect(settings.locator("summary")).toContainText("tryb: Atlassian Cloud (awb-demo.atlassian.net)");
  await shot(page, "03-integracje-atlassian-cloud", false);

  // Teams zostaje symulacją (Z14-10).
  await page.getByRole("tab", { name: "Teams" }).click();
  await expect(page.getByRole("button", { name: "Symuluj awarię" })).toBeVisible();
});
