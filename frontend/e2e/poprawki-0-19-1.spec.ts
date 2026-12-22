import { expect, test, type Page } from "@playwright/test";
import { settle } from "./helpers";

/**
 * Poprawka 0.19.1 (ADR-34): jeden przełącznik symulacji na projekt. Projekt w symulacji (KRED) ma znacznik
 * „Tryb symulacji” w nagłówku i dopisek „(symulacja)” na liście projektów, a Pomoc AI pokazuje symulację.
 */

const SHOTS = process.env.AWB_SCREENSHOTS?.endsWith("poprawki-0-19-1") ? process.env.AWB_SCREENSHOTS : undefined;
const shot = async (page: Page, name: string) => {
  if (SHOTS) await page.screenshot({ path: `${SHOTS}/${name}.png`, fullPage: false });
};

test("projekt w symulacji ma znacznik w nagłówku i na liście projektów", async ({ page }) => {
  await page.addInitScript(() => localStorage.setItem("awb.userEmail", "analityk.a@bank.example.com"));
  await page.goto("/");
  await settle(page);
  await expect(page.locator(".item[data-key='A-01']")).toBeVisible();

  const banner = page.locator(".sim-banner");
  await expect(banner).toBeVisible();
  await expect(banner).toContainText("Tryb symulacji");
  await expect(banner).toContainText("Jira, Confluence, Teams i operacje AI");
  await expect(page.getByLabel("Projekt").locator("option:checked")).toContainText("(symulacja)");
  await shot(page, "01-znacznik-symulacji");
});
