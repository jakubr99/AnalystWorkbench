import { expect, test, type Page } from "@playwright/test";
import { settle } from "./helpers";

/**
 * Scenariusz demo do oddania projektu (iteracja 18) — cały przepływ na HIPO w trybie symulacji:
 * warsztat z Teams → propozycje AI z cytatami → decyzje analityka (nowa storka, pytanie, zmiana reguły R-H01, pojęcie)
 * → H-01 „Do aktualizacji” → „Dostosuj do zmiany (AI)” → zapis nowej wersji → przekazanie do Jiry → komunikat o zmianie.
 * Zrzuty (AWB_SCREENSHOTS=…/oddanie) trafiają do dokumentu i konspektu prezentacji.
 */

const SHOTS = process.env.AWB_SCREENSHOTS?.endsWith("oddanie") ? process.env.AWB_SCREENSHOTS : undefined;
const shot = async (page: Page, name: string, fullPage = false) => {
  if (SHOTS) await page.screenshot({ path: `${SHOTS}/${name}.png`, fullPage });
};

const GRACJAN = "gracjan.dubowski@bank.example.com";

async function loginAs(page: Page, email: string) {
  await page.addInitScript((e) => {
    if (!sessionStorage.getItem("awb.e2e")) {
      localStorage.setItem("awb.userEmail", e);
      sessionStorage.setItem("awb.e2e", "1");
    }
  }, email);
}

async function hipo(page: Page) {
  const headers = { "X-User-Email": GRACJAN };
  const me = await (await page.request.get("/api/v1/me", { headers })).json();
  const ws = me.workspaces[0].id as string;
  const projects = await (await page.request.get(`/api/v1/workspaces/${ws}/projects`, { headers })).json();
  const project = projects.find((p: { key: string }) => p.key === "HIPO");
  return { base: `/w/${ws}/p/${project.id}` };
}

const card = (page: Page, title: string) => page.getByRole("article", { name: new RegExp(title) });
const drawer = (page: Page) => page.getByRole("dialog", { name: "Szczegóły artefaktu" });

test("scenariusz demo: warsztat HIPO → propozycje → Dostosuj do zmiany → Jira → komunikat o zmianie", async ({ page }) => {
  test.setTimeout(120_000);
  await page.setViewportSize({ width: 1600, height: 1000 });
  await loginAs(page, GRACJAN);
  const h = await hipo(page);

  // 1. Źródło: nagranie warsztatu z Teams (symulacja)
  await page.goto(`${h.base}/zrodla`);
  await page.getByRole("tab", { name: "Z Teams (symulacja)" }).click();
  const example = page.locator(".example-list li", { hasText: "HIPO: nieruchomość, wycena i LTV" });
  await shot(page, "01-zrodla-teams");
  await example.getByRole("button", { name: "Wczytaj" }).click();
  await expect(page).toHaveURL(/\/zrodla\/[0-9a-f-]+$/);
  await expect(page.locator(".fragments li")).toHaveCount(19);

  // 2. Ekstrakcja: pięć propozycji z cytatami
  await page.getByRole("button", { name: "Wyodrębnij propozycje" }).click();
  const result = page.locator(".op-result");
  await expect(result).toContainText("Ekstrakcja ze źródła: zakończona", { timeout: 20_000 });
  await expect(result).toContainText("5 propozycji");
  await shot(page, "02-wynik-ekstrakcji");

  // 3. Skrzynka: decyzje analityka
  await page.goto(`${h.base}/propozycje?pochodzenie=ai`);
  const story = card(page, "Zamówienie wyceny nieruchomości online");
  await expect(story.locator("blockquote").first()).toBeVisible();
  await shot(page, "03-skrzynka-propozycji");
  await expect(story.getByRole("combobox", { name: /Krok procesu/ }).locator("option:checked")).toContainText("S4");
  await story.getByRole("button", { name: "Akceptuj", exact: true }).click();
  await expect(page.getByRole("status").first()).toContainText(/Zaakceptowano: H-\d+\./);
  for (const title of ["Kto płaci za drugą wycenę", "Maksymalny wskaźnik LTV", "Operat szacunkowy", "Dane nieruchomości"]) {
    await card(page, title).getByRole("button", { name: "Akceptuj", exact: true }).click();
    await expect(card(page, title)).toHaveCount(0);
  }

  // 4. Zmiana reguły R-H01 → H-01 „Do aktualizacji” → „Dostosuj do zmiany (AI)”
  await page.goto(h.base);
  await settle(page);
  await page.locator(".item[data-key='H-01']").first().click();
  const banner = drawer(page).locator(".notice", { hasText: "Do aktualizacji." });
  await expect(banner).toContainText("R-H01");
  await shot(page, "04-h01-do-aktualizacji");
  await banner.getByRole("button", { name: "Dostosuj do zmiany (AI)" }).click();
  const result2 = page.getByRole("region", { name: "Pomoc AI" }).getByTestId("ai-result-rule_update");
  const change = result2.getByTestId("ai-change").first();
  await expect(change).toContainText("80%");
  await change.getByRole("button", { name: "Przyjmij" }).click();
  await shot(page, "05-dostosuj-do-zmiany");
  await page.getByRole("button", { name: "Zapisz" }).click();
  await expect(page).not.toHaveURL(/edycja/);

  // 5. Przekazanie H-01 do Jiry (kolejka wysyłki, symulacja)
  await page.goto(h.base);
  await settle(page);
  await page.locator(".item[data-key='H-01']").first().click();
  await drawer(page).getByRole("button", { name: "Przekaż do Jiry" }).click();
  await expect(page.getByText("Zlecono przekazanie H-01 do Jiry")).toBeVisible();
  await shot(page, "06-przekazanie-do-jiry");

  // 6. Komunikat o zmianie R-H01 dla zespołu (sam skrypt, bez wysyłki)
  await page.goto(`${h.base}/biblioteka`);
  await settle(page);
  await page.locator(".lib-row[data-key='R-H01']").click();
  await drawer(page).getByRole("tab", { name: "Wpływ zmiany" }).click();
  await drawer(page).getByRole("button", { name: "Komunikat o zmianie" }).click();
  const notice = drawer(page).getByTestId("change-notice");
  await expect(notice.getByLabel("Treść komunikatu o zmianie")).toHaveValue(/Jest: Maksymalny wskaźnik LTV wynosi 80%/);
  await shot(page, "07-komunikat-o-zmianie");
});
