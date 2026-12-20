import { expect, test, type Page } from "@playwright/test";
import { settle } from "./helpers";

/**
 * Iteracja 13 — dopracowanie (ADR-29): pasek zakładek w trzech grupach, „Źródła i propozycje”, mapa w Bibliotece,
 * szablony w Zespole, menu „Więcej” przy storce, panel storki w 4 zakładkach, kreator w siatce.
 */

const SHOTS = process.env.AWB_SCREENSHOTS?.endsWith("iteracja-13") ? process.env.AWB_SCREENSHOTS : undefined;
const shot = async (page: Page, name: string, fullPage = false) => {
  if (SHOTS) await page.screenshot({ path: `${SHOTS}/${name}.png`, fullPage });
};
const LEAD = "lider@bank.example.com";
const ANALYST = "analityk.a@bank.example.com";
const nav = (page: Page) => page.getByRole("navigation", { name: "Sekcje" });
const loginAs = (page: Page, email: string) => page.addInitScript((e) => localStorage.setItem("awb.userEmail", e), email);

test("pasek: lider 10 zakładek w trzech grupach, analityk 9 (bez Zużycia AI; Zespół widzi wszyscy)", async ({ page }) => {
  await page.setViewportSize({ width: 1600, height: 900 });
  await loginAs(page, LEAD);
  await page.goto("/");
  await settle(page);
  await expect(nav(page).getByRole("link")).toHaveText([
    /^Proces$/, /^Pytania/, /^Do aktualizacji/, /^Integracje$/, /^Źródła i propozycje/, /^Zużycie AI$/, /^Biblioteka$/, /^Pulpit$/, /^Zespół$/, /^Historia$/,
  ]);
  await expect(nav(page)).toContainText("Praca");
  await expect(nav(page)).toContainText("AI");
  await expect(nav(page)).toContainText("Projekt");
  await shot(page, "01-pasek-lidera");

  const analyst = await page.context().newPage();
  await analyst.setViewportSize({ width: 1600, height: 900 });
  await loginAs(analyst, ANALYST);
  await analyst.goto("/");
  await settle(analyst);
  await expect(nav(analyst).getByRole("link")).toHaveCount(9);
  await expect(nav(analyst).getByRole("link", { name: "Zużycie AI" })).toHaveCount(0);
  await expect(nav(analyst).getByRole("link", { name: "Zespół" })).toBeVisible();
  await shot(analyst, "02-pasek-analityka");
});

test("Źródła i propozycje: jedna zakładka, przełącznik, Teams w Źródłach; Biblioteka z mapą", async ({ page }) => {
  await loginAs(page, LEAD);
  await page.goto("/");
  await settle(page);
  await nav(page).getByRole("link", { name: /Źródła i propozycje/ }).click();
  const views = page.getByRole("navigation", { name: "Widoki zakładki AI" });
  await expect(views.getByRole("link", { name: "Źródła" })).toHaveAttribute("aria-current", "page");
  await page.getByRole("tab", { name: "Z Teams (symulacja)" }).click();
  await expect(page.getByRole("button", { name: "Wczytaj" }).first()).toBeVisible();
  await shot(page, "03-zrodla-z-teams");
  await views.getByRole("link", { name: /Propozycje/ }).click();
  await expect(page.getByRole("heading", { name: "Propozycje" })).toBeVisible();
  await expect(nav(page).getByRole("link", { name: /Źródła i propozycje/ })).toHaveAttribute("aria-current", "page");

  // Biblioteka → Mapa powiązań (widok biblioteki), zakładka Biblioteka pozostaje zaznaczona
  await nav(page).getByRole("link", { name: "Biblioteka" }).click();
  await page.getByRole("navigation", { name: "Widoki biblioteki" }).getByRole("link", { name: "Mapa powiązań" }).click();
  await expect(page.getByRole("heading", { name: "Mapa powiązań" })).toBeVisible();
  await expect(nav(page).getByRole("link", { name: "Biblioteka" })).toHaveAttribute("aria-current", "page");
  await shot(page, "04-biblioteka-mapa");
});

test("Zespół: szablony jako widok, stare adresy przekierowują", async ({ page }) => {
  await loginAs(page, LEAD);
  await page.goto("/");
  await settle(page);
  await nav(page).getByRole("link", { name: "Zespół" }).click();
  await page.getByRole("tab", { name: "Szablony storek" }).click();
  await expect(page.getByRole("heading", { name: /Szablony storek/ })).toBeVisible();
  await shot(page, "05-zespol-szablony");
  const url = page.url().replace(/\/zespol.*$/, "");
  await page.goto(`${url}/szablony`);
  await expect(page).toHaveURL(/\/zespol\?widok=szablony/);
  await page.goto(`${url}/przeglad`);
  await expect(page).toHaveURL(/\/aktualizacja$/);
});

test("panel storki: 4 zakładki, mapa i historia jako przełączniki, rzadkie akcje w „Więcej”", async ({ page }) => {
  await page.setViewportSize({ width: 1600, height: 900 });
  await loginAs(page, "analityk.b@bank.example.com");
  await page.goto("/");
  await settle(page);
  await page.locator(".item[data-key='B-01']").click();
  const drawer = page.getByRole("dialog", { name: "Szczegóły artefaktu" });
  await expect(drawer.getByRole("tab")).toHaveCount(4);
  await expect(drawer.getByRole("tab", { name: /Wpływ zmiany/ })).toBeInViewport();
  await drawer.getByRole("group", { name: "Widok powiązań" }).getByRole("button", { name: "Mapa" }).click();
  await drawer.getByRole("tab", { name: "Historia zmian" }).click();
  await drawer.getByRole("group", { name: "Widok historii" }).getByRole("button", { name: /^Wersje/ }).click();
  await shot(page, "06-panel-storki-4-zakladki");

  const bar = drawer.getByLabel("Przepływ statusu");
  await expect(bar.getByRole("button", { name: "Anuluj storkę" })).toBeHidden();
  await bar.getByText("Więcej ▾").click();
  await expect(bar.getByRole("button", { name: "Anuluj storkę" })).toBeVisible();
  await shot(page, "07-menu-wiecej");
});

test("kreator storki: pola nagłówka w siatce 3×2 bez ucinania sprintu", async ({ page }) => {
  await page.setViewportSize({ width: 1500, height: 900 });
  await loginAs(page, ANALYST);
  await page.goto("/");
  await settle(page);
  await page.getByRole("button", { name: "+ Dodaj user story" }).click();
  const meta = page.locator(".story-meta");
  await expect(meta).toBeVisible();
  const sprint = meta.getByLabel("Sprint");
  const due = meta.getByLabel("Termin gotowości");
  const [a, b] = [(await sprint.boundingBox())!, (await due.boundingBox())!];
  expect(a.width).toBeGreaterThan(250);
  expect(Math.abs(a.y - b.y)).toBeLessThan(60); // sprint i termin w jednym rzędzie siatki
  await shot(page, "08-kreator-naglowek");
});
