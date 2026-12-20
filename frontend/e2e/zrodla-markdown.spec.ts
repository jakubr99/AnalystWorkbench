import { readFileSync } from "node:fs";
import { expect, test } from "@playwright/test";
import { settle } from "./helpers";

/**
 * Transkrypt w Markdown wyeksportowany z Worda (pandoc): wklejony tekst dzieli się na wypowiedzi z czasem i mówcą,
 * metryczka i notatki to osobne fragmenty, a „jak widzi model” maskuje wszystkich uczestników.
 */

const SHOTS = process.env.AWB_SCREENSHOTS?.endsWith("zrodla-markdown") ? process.env.AWB_SCREENSHOTS : undefined;
const SAMPLE = readFileSync("../backend/tests/data/transkrypt-markdown-pandoc.md", "utf8");

test("transkrypt Markdown z Worda: wypowiedzi, czat, notatki i maskowanie uczestników", async ({ page }) => {
  await page.addInitScript(() => localStorage.setItem("awb.userEmail", "analityk.a@bank.example.com"));
  await page.goto("/");
  await settle(page);
  await page.getByRole("navigation", { name: "Sekcje" }).getByRole("link", { name: "Źródła" }).click();
  await page.getByRole("tab", { name: "Wklej tekst" }).click();
  await page.getByLabel("Tytuł (opcjonalnie)").fill("Warsztat: weryfikacja danych klienta");
  await page.getByLabel("Tekst").fill(SAMPLE);
  // podgląd przed importem: format, fragmenty, mówcy i osoby do zamaskowania (bez zapisu)
  const preview = page.getByRole("region", { name: "Podgląd przed importem" });
  await expect(preview).toContainText("Wypowiedzi z czasem");
  await expect(preview).toContainText("13 fragmentów");
  await expect(preview).toContainText("Ewa Lewandowska");
  await expect(preview.getByRole("alert")).toHaveCount(0);
  if (SHOTS) await page.screenshot({ path: `${SHOTS}/00-podglad-przed-importem.png`, fullPage: true });
  await page.getByRole("button", { name: "Dodaj źródło" }).click();
  await expect(page).toHaveURL(/\/zrodla\/[0-9a-f-]+$/);

  const rows = page.locator(".fragments li");
  await expect(rows).toHaveCount(13);
  await expect(rows.nth(1)).toContainText("10:00:04");
  await expect(rows.nth(1)).toContainText("Piotr Nowak:");
  await expect(page.locator(".fragments")).not.toContainText("**");
  await expect(rows.nth(9)).toContainText("[czat]");
  if (SHOTS) await page.screenshot({ path: `${SHOTS}/01-transkrypt-markdown.png` });

  await page.getByRole("button", { name: "Jak widzi model" }).click();
  await expect(page.getByRole("note")).toContainText("osoby 5");
  for (const person of ["Piotr Nowak", "Marta Zielińska", "Anna Kaczmarek", "Tomasz Wójcik", "Ewa Lewandowska"]) {
    await expect(page.locator(".fragments")).not.toContainText(person);
  }
  await expect(page.getByRole("region", { name: "Osoby do zamaskowania" })).toContainText("Ewa Lewandowska");
  if (SHOTS) await page.screenshot({ path: `${SHOTS}/02-jak-widzi-model.png` });

  // tekst bez mówców: ostrzeżenie w podglądzie, ale import nadal możliwy
  await page.getByRole("navigation", { name: "Sekcje" }).getByRole("link", { name: "Źródła" }).click();
  await page.getByRole("tab", { name: "Wklej tekst" }).click();
  await page.getByLabel("Tekst").fill("Rozmowa o dochodach klienta.\n\nJan Kowalski z Operacji potwierdził, że próg wymaga analizy.");
  await expect(preview.getByRole("alert")).toHaveCount(2);
  await expect(preview).toContainText("Nie rozpoznano wypowiedzi");
  await page.getByRole("button", { name: "Dodaj źródło" }).click();
  await expect(page).toHaveURL(/\/zrodla\/[0-9a-f-]+$/);

  // ręczne maskowanie: podpowiedź z treści → chip → podgląd modelu od razu bez nazwiska; × przywraca
  await page.getByRole("button", { name: "Jak widzi model" }).click();
  const people = page.getByRole("region", { name: "Osoby do zamaskowania" });
  await expect(page.locator(".fragments")).toContainText("Jan Kowalski");
  await people.getByRole("button", { name: "+ Jan Kowalski" }).click();
  await expect(page.locator(".fragments")).not.toContainText("Jan Kowalski");
  await expect(page.locator(".fragments")).toContainText("[OSOBA-1]");
  await people.getByLabel("Dodaj osobę do zamaskowania").fill("Karolina Nowicka");
  await people.getByLabel("Dodaj osobę do zamaskowania").press("Enter");
  await expect(people.getByRole("button", { name: "Usuń Karolina Nowicka" })).toBeVisible();
  if (SHOTS) await page.screenshot({ path: `${SHOTS}/03-reczne-maskowanie.png` });
  await people.getByRole("button", { name: "Usuń Jan Kowalski" }).click();
  await expect(page.locator(".fragments")).toContainText("Jan Kowalski");
});
