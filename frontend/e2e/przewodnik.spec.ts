import { expect, test } from "@playwright/test";
import { settle } from "./helpers";

/** Dokumentacja rozwiązania (/przewodnik): dostępna ze stopki, zawiera wszystkie rozdziały. */

const SHOTS = process.env.AWB_SCREENSHOTS?.endsWith("przewodnik") ? process.env.AWB_SCREENSHOTS : undefined;

test("dokumentacja: link w stopce, rozdziały, moduły ze zrzutami i ADR", async ({ page }) => {
  await page.addInitScript(() => localStorage.setItem("awb.userEmail", "analityk.a@bank.example.com"));
  await page.goto("/");
  await settle(page);
  await expect(page.locator(".item[data-key='A-01']")).toBeVisible();
  await page.getByRole("contentinfo").getByRole("link", { name: "Przewodnik" }).click();
  await expect(page).toHaveURL(/\/przewodnik$/);
  await expect(page.getByRole("heading", { name: /dokumentacja rozwiązania/ })).toBeVisible();

  const nav = page.getByRole("complementary", { name: "Spis treści dokumentacji" });
  await expect(nav.getByRole("list").getByRole("link")).toHaveCount(12);
  for (const id of ["streszczenie", "cel", "koncepcja", "moduly", "role", "architektura", "dane", "ai", "adr", "jakosc", "iteracje", "slownik"]) {
    await expect(page.locator(`section#${id}`)).toHaveCount(1);
  }
  await expect(page.locator("#adr tbody tr")).toHaveCount(33);
  await expect(page.locator("[data-module='zrodla'] img")).toBeVisible();
  // Iteracja 18: streszczenie dla oceniającego i obraz przy każdym ekranie.
  await expect(page.getByTestId("guide-demo").locator("li")).toHaveCount(6);
  await expect(page.locator("[data-module] img")).toHaveCount(20);
  // Stan modułów M0–M10 w aplikacji (iteracja 13, D-19): jedenaście wierszy, M4 i M10 jasno oznaczone.
  const stan = page.getByTestId("guide-module-state");
  await expect(stan.locator("tbody tr")).toHaveCount(11);
  await expect(stan.locator("tr", { hasText: "M4 Consistency" })).toContainText("przykład skilla");
  await expect(stan.locator("tr", { hasText: "M10 AI Coach" })).toContainText("poza zakresem");
  await expect(page.getByText("Tryb prowadzącego")).toHaveCount(0);
  const modelChoice = page.locator("#ai").getByRole("heading", { name: "Dlaczego ten model na demo" });
  await expect(modelChoice).toBeAttached();
  if (SHOTS) {
    await modelChoice.scrollIntoViewIfNeeded();
    await page.screenshot({ path: `${SHOTS}/04-wybor-modelu.png` });
  }

  await nav.getByRole("link", { name: "8. Decyzje (ADR)" }).click();
  await expect(page.locator("#adr")).toBeInViewport();
  if (SHOTS) {
    await page.goto("/przewodnik");
    await page.screenshot({ path: `${SHOTS}/01-dokumentacja.png`, fullPage: true });
    await page.locator("#architektura").scrollIntoViewIfNeeded();
    await page.waitForTimeout(400);
    await page.locator("#architektura").screenshot({ path: `${SHOTS}/02-architektura.png` });
    await page.locator("#moduly").scrollIntoViewIfNeeded();
    await page.waitForLoadState("networkidle");
    await page.locator("#moduly").screenshot({ path: `${SHOTS}/03-moduly.png` });
  }
});
