import { expect, test } from "@playwright/test";
import { settle } from "./helpers";

/** Przewodnik (/przewodnik): dostępny ze stopki, część I (instrukcja) i część II (dokumentacja) ze wszystkimi rozdziałami. */

const SHOTS = process.env.AWB_SCREENSHOTS?.endsWith("przewodnik") ? process.env.AWB_SCREENSHOTS : undefined;
const SECTIONS = [
  ...["streszczenie", "start", "cwiczenia", "problemy"],
  ...["cel", "koncepcja", "moduly", "przeplywy", "role", "ai", "integracje", "architektura", "dane", "api", "adr", "jakosc", "iteracje", "slownik"],
];

test("przewodnik: link w stopce, instrukcja i pełna dokumentacja", async ({ page }) => {
  await page.addInitScript(() => localStorage.setItem("awb.userEmail", "analityk.a@bank.example.com"));
  await page.goto("/");
  await settle(page);
  await expect(page.locator(".item[data-key='A-01']")).toBeVisible();
  await page.getByRole("contentinfo").getByRole("link", { name: "Przewodnik" }).click();
  await expect(page).toHaveURL(/\/przewodnik$/);
  await expect(page.getByRole("heading", { name: "Analyst Workbench — przewodnik" })).toBeVisible();

  // Spis treści prowadzi do istniejących rozdziałów.
  const nav = page.getByRole("complementary", { name: "Spis treści przewodnika" });
  await expect(nav.getByRole("link")).toHaveCount(SECTIONS.length);
  for (const id of SECTIONS) {
    await expect(nav.locator(`a[href="#${id}"]`)).toHaveCount(1);
    await expect(page.locator(`section#${id}`)).toHaveCount(1);
  }

  // Część I: dwanaście ćwiczeń, trzy na krótkiej ścieżce (HIPO, prawdziwe systemy). Osoby mają tę samą rolę lokalnie i na wersji demonstracyjnej.
  await expect(page.locator("[data-exercise]")).toHaveCount(12);
  const quick = page.locator("[data-exercise]", { hasText: "krótka ścieżka" });
  await expect(quick).toHaveCount(3);
  for (const card of await quick.all()) await expect(card).toContainText(/projekt HIPO.*do Gemini/);
  await expect(page.locator("#cw-jira").getByRole("note")).toContainText("prawdziwej Jiry");
  await expect(page.getByTestId("guide-ai-budget")).toContainText("2 zapytania do Gemini");
  await expect(page.locator("[data-exercise]", { hasText: "projekt HIPO" })).toHaveCount(11); // dwunaste to administracja
  await expect(page.locator("[data-exercise]", { hasText: "projekt KRED" })).toHaveCount(0);
  await expect(page.locator("#cw-integracje").getByRole("note")).toContainText("prawdziwym Confluence");
  await expect(page.getByTestId("guide-personas").locator("tbody tr")).toHaveCount(2);
  await expect(page.locator("#start, #cwiczenia")).not.toContainText(["Gracjan", "Gracjan"]);

  // Część II: każdy ekran ma opis i obraz, tabele są kompletne.
  await expect(page.locator("[data-module]")).toHaveCount(22);
  await expect(page.locator("[data-module] img")).toHaveCount(22);
  await expect(page.locator("#adr tbody tr")).toHaveCount(40);
  await expect(page.getByTestId("guide-skills").locator("tbody tr")).toHaveCount(10);
  await expect(page.getByTestId("guide-module-state").locator("tbody tr")).toHaveCount(11);
  await expect(page.getByTestId("guide-module-state").locator("tr", { hasText: "M10 AI Coach" })).toContainText("działa częściowo");
  await expect(page.locator("#ai").getByRole("heading", { name: "Dlaczego ten model na demo" })).toBeAttached();

  await nav.getByRole("link", { name: "11. Decyzje (ADR)" }).click();
  await expect(page.locator("#adr")).toBeInViewport();
  // Skok ze spisu treści nie chowa tytułu rozdziału pod przyklejonym nagłówkiem.
  const header = (await page.getByRole("banner").boundingBox())!;
  await expect.poll(async () => (await page.locator("#adr h2").boundingBox())!.y).toBeGreaterThanOrEqual(header.y + header.height);

  if (SHOTS) {
    await page.goto("/przewodnik");
    await page.waitForLoadState("networkidle");
    await page.screenshot({ path: `${SHOTS}/01-streszczenie.png` });
    await page.setViewportSize({ width: 1360, height: 3000 }); // rozdział w całości, bez przyklejonego nagłówka na środku
    for (const [id, name] of [
      ["start", "02-zanim-zaczniesz"],
      ["cw-integracje", "03-cwiczenie"],
      ["ekran-tablica", "04-opis-ekranu"],
      ["przeplywy", "05-statusy-i-powiazania"],
      ["role", "06-role-i-uprawnienia"],
      ["architektura", "07-architektura"],
    ]) {
      const part = page.locator(`#${id}`);
      await part.scrollIntoViewIfNeeded();
      await page.waitForLoadState("networkidle");
      await part.screenshot({ path: `${SHOTS}/${name}.png` });
    }
  }
});
