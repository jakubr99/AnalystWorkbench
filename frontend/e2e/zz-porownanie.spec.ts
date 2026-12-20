import { expect, test, type Page } from "@playwright/test";
import { settle } from "./helpers";

/** 0.8.4: porównanie „Wymagają uwagi” renderuje tabele i inne elementy, a różnice są podświetlone. Biegnie po zz-integracje. */

const SHOTS = process.env.AWB_SCREENSHOTS?.endsWith("porownanie-confluence") ? process.env.AWB_SCREENSHOTS : undefined;
const shot = async (page: Page, name: string) => {
  if (SHOTS) await page.screenshot({ path: `${SHOTS}/${name}.png`, fullPage: true });
};

test("porównanie strony z Confluence zachowuje tabelę i koloruje różnice", async ({ page }) => {
  await page.addInitScript((e) => localStorage.setItem("awb.userEmail", e), "analityk.a@bank.example.com");
  await page.goto("/");
  await settle(page);
  await page.getByRole("navigation", { name: "Sekcje" }).getByRole("link", { name: "Integracje" }).click();
  await page.getByRole("tab", { name: "Confluence" }).click();
  await page.getByRole("listitem").filter({ hasText: "Słownik pojęć" }).click();
  const preview = page.getByRole("article", { name: "Podgląd w Confluence" });
  await preview.getByRole("button", { name: "Importuj do biblioteki" }).click();
  await expect(page.getByRole("status")).toContainText("Zaimportowano stronę");
  await preview.getByRole("button", { name: "Symuluj zmianę w Confluence" }).click();
  const row = page.getByRole("region", { name: "Powiązania i synchronizacja" }).locator(".ext-link").filter({ hasText: "Słownik pojęć" });
  const diff = row.locator('[aria-label="Różnice między AWB a systemem"]');
  await diff.locator("> summary").click(); // różnice są domyślnie zwinięte
  await expect(diff.locator("table").first()).toBeVisible(); // tabela jest tabelą, nie tekstem
  await expect(diff.locator("table")).toHaveCount(2);
  await expect(diff.locator("mark.diff-add").first()).toBeVisible();
  await shot(page, "01-porownanie-tabela");
});
