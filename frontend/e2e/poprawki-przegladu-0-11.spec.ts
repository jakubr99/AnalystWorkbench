import { expect, test, type Page } from "@playwright/test";
import { openProjectMap, settle } from "./helpers";

/** Poprawki po przeglądzie wersji 0.11.0 (2026-12-20): kafelki, panel storki, źródła, mapa, historia, szablony, motyw. */

const SHOTS = process.env.AWB_SCREENSHOTS?.endsWith("poprawki-przegladu-0-11") ? process.env.AWB_SCREENSHOTS : undefined;
const shot = async (page: Page, name: string) => {
  if (SHOTS) await page.screenshot({ path: `${SHOTS}/${name}.png` });
};
const loginAs = (page: Page, email: string) => page.addInitScript((e) => localStorage.setItem("awb.userEmail", e), email);
const nav = (page: Page) => page.getByRole("navigation", { name: "Sekcje" });
const LEAD = "lider@bank.example.com";
const ANALYST = "analityk.a@bank.example.com";

test("filtr statusu: jeden rząd chipów, klik ponownie zdejmuje filtr; zbędny opis widoku zniknął", async ({ page }) => {
  await loginAs(page, ANALYST);
  await page.goto("/");
  await settle(page);
  const filters = page.getByRole("group", { name: "Filtr statusu" });
  const all = filters.getByRole("button", { name: /^Wszystkie statusy/ });
  const status = filters.getByRole("button").nth(1);
  await expect(all).toHaveAttribute("aria-pressed", "true");
  await status.click();
  await expect(status).toHaveAttribute("aria-pressed", "true");
  await expect(all).toHaveAttribute("aria-pressed", "false");
  await shot(page, "01-kafelki");
  await status.click();
  await expect(all).toHaveAttribute("aria-pressed", "true");
  // Kafle nie dublują filtra statusu — prowadzą tylko do miejsc, gdzie jest coś do zrobienia.
  await expect(page.locator(".kpi", { hasText: "Zatwierdzone" })).toHaveCount(0);
  await expect(page.getByText("czytelne przy dowolnej liczbie kroków")).toHaveCount(0);
});

test("panel storki: domyślnie ok. połowy ekranu, szerokość zmieniana klawiszami i zapamiętywana", async ({ page }) => {
  await page.setViewportSize({ width: 1600, height: 900 });
  await loginAs(page, ANALYST);
  await page.goto("/");
  await settle(page);
  await page.locator(".item[data-key='A-01']").click();
  const drawer = page.getByRole("dialog", { name: "Szczegóły artefaktu" });
  await expect(drawer).toBeVisible();
  const w0 = (await drawer.boundingBox())!.width;
  expect(w0).toBeGreaterThan(1600 * 0.45);
  expect(w0).toBeLessThan(1600 * 0.6);
  await shot(page, "02-panel-storki");
  const handle = drawer.getByRole("separator");
  await handle.focus();
  await page.keyboard.press("ArrowLeft");
  await expect.poll(async () => (await drawer.boundingBox())!.width).toBeGreaterThan(w0 + 30);
  expect(await page.evaluate(() => Number(localStorage.getItem("awb.drawerWidth")))).toBeGreaterThan(w0 + 30);
});

test("Źródła: domyślna zakładka to „Plik”, przykłady są pod ręką obok", async ({ page }) => {
  await loginAs(page, ANALYST);
  await page.goto("/");
  await settle(page);
  await nav(page).getByRole("link", { name: "Źródła" }).click();
  await expect(page.getByRole("tab", { name: "Plik" })).toHaveAttribute("aria-selected", "true");
  await shot(page, "03-zrodla");
});

test("Mapa powiązań: uporządkowane filtry i słowna legenda", async ({ page }) => {
  await loginAs(page, ANALYST);
  await page.goto("/");
  await settle(page);
  await openProjectMap(page);
  const filters = page.getByRole("group", { name: "Filtry mapy" });
  await expect(filters).toContainText("Co pokazać");
  await expect(filters).toContainText("Zawęź");
  await expect(filters.getByLabel("Szukaj węzła")).toBeVisible();
  const legend = page.getByRole("region", { name: "Legenda mapy" });
  await expect(legend).toContainText("Strzałka");
  await expect(legend).toContainText("Czerwona obwódka węzła");
  await expect(page.locator(".graph-canvas")).toBeVisible();
  await page.waitForTimeout(800);
  await shot(page, "04-mapa");
});

test("Historia: filtr „Kto zmienił” wysyła zapytanie o wybrane pochodzenie zmian", async ({ page }) => {
  await loginAs(page, ANALYST);
  await page.goto("/");
  await settle(page);
  await nav(page).getByRole("link", { name: "Historia" }).click();
  const req = page.waitForRequest((r) => r.url().includes("/audit") && r.url().includes("actor_type=ai"));
  await page.getByLabel("Kto zmienił").selectOption("ai");
  await req;
  await shot(page, "05-historia-ai");
});

test("Szablony storek: widok w Zespole (zakładka Zespół pozostaje zaznaczona, stary adres przekierowuje)", async ({ page }) => {
  await loginAs(page, LEAD);
  await page.goto("/");
  await settle(page);
  await nav(page).getByRole("link", { name: "Zespół" }).click();
  await page.getByRole("tab", { name: "Szablony storek" }).click();
  await expect(page.getByRole("heading", { name: /Szablony storek/ })).toBeVisible();
  await expect(nav(page).getByRole("link", { name: "Zespół" })).toHaveAttribute("aria-current", "page");
  await expect(page.getByRole("tab", { name: "Szablony storek" })).toHaveAttribute("aria-selected", "true");
  await shot(page, "06-szablony-powrot");
  await page.getByRole("tab", { name: "Skład i role" }).click();
  await expect(page).toHaveURL(/\/zespol$/);
  // dawny adres /szablony przekierowuje do widoku w Zespole
  await page.goto(page.url().replace(/\/zespol$/, "/szablony"));
  await expect(page).toHaveURL(/\/zespol\?widok=szablony/);
});

test("zespół: karta ma wewnętrzne marginesy", async ({ page }) => {
  await loginAs(page, LEAD);
  await page.goto("/");
  await settle(page);
  await nav(page).getByRole("link", { name: "Zespół" }).click();
  const card = page.locator(".team-card").first();
  await expect(card).toBeVisible();
  const pad = await card.evaluate((el) => parseFloat(getComputedStyle(el).paddingLeft));
  expect(pad).toBeGreaterThanOrEqual(16);
  await shot(page, "07-zespol");
});
