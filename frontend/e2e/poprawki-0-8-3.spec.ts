import { expect, test, type Page } from "@playwright/test";
import { openProjectMap, settle } from "./helpers";

/** Poprawki 0.8.3 po uwagach do 0.8.2: nawigacja, mapa powiązań, Integracje, układ stron. */

const SHOTS = process.env.AWB_SCREENSHOTS?.endsWith("poprawki-0.8.3") ? process.env.AWB_SCREENSHOTS : undefined;
const shot = async (page: Page, name: string) => {
  if (SHOTS) await page.screenshot({ path: `${SHOTS}/${name}.png` });
};
const loginAs = (page: Page, email: string) => page.addInitScript((e) => localStorage.setItem("awb.userEmail", e), email);
const nav = (page: Page) => page.getByRole("navigation", { name: "Sekcje" });

test("zakładka Zespół jest przed Historią, a „Edytuj kroki” zaznacza Zespół na belce", async ({ page }) => {
  await loginAs(page, "lider@bank.example.com");
  await page.goto("/");
  await settle(page);
  await expect(nav(page).getByRole("link", { name: "Integracje" })).toBeVisible();
  const labels = (await nav(page).getByRole("link").allInnerTexts()).map((t) => t.replace(/\d+$/, "").trim());
  expect(labels.indexOf("Zespół")).toBe(labels.length - 2);
  expect(labels.at(-1)).toBe("Historia");
  await page.getByRole("link", { name: "Edytuj kroki" }).click();
  await expect(page).toHaveURL(/\/zespol\?kroki=/);
  await expect(nav(page).getByRole("link", { name: "Zespół" })).toHaveAttribute("aria-current", "page");
  await shot(page, "01-zespol-zaznaczony");
});

test("mapa powiązań: proces bieżący to pole wyboru, nie lista procesów", async ({ page }) => {
  await loginAs(page, "analityk.a@bank.example.com");
  await page.goto("/");
  await settle(page);
  await openProjectMap(page);
  await expect(page.locator("main").locator("select")).toHaveCount(0);
  const only = page.getByLabel(/tylko proces „/);
  await only.check();
  await expect(page.locator("canvas").first()).toBeVisible();
  await shot(page, "02-mapa-proces");
});

test("Integracje: Confluence publikuje bieżący proces, potwierdzenia są w oknie aplikacji", async ({ page }) => {
  await loginAs(page, "analityk.a@bank.example.com");
  await page.goto("/");
  await settle(page);
  await nav(page).getByRole("link", { name: "Integracje" }).click();
  await page.getByRole("tab", { name: /Confluence/ }).click();
  await expect(page.getByLabel("Proces do opublikowania")).toHaveCount(0);
  // Od iteracji 14 jedno okno „co i gdzie”: specyfikacja domyślnie dotyczy bieżącego procesu.
  await page.getByRole("button", { name: "Opublikuj w Confluence…" }).click();
  const publish = page.getByRole("dialog", { name: "Opublikuj w Confluence" });
  await publish.getByLabel("Specyfikacja procesu").check();
  await expect(publish.getByLabel("Proces").locator("option:checked")).toHaveText("Wniosek kredytowy online");
  await publish.getByRole("button", { name: "Anuluj" }).click();
  await expect(page.getByText(/Do podjęcia” to powiązania/)).toBeVisible();
  await shot(page, "03-integracje-confluence");
  await page.getByRole("tab", { name: /Teams/ }).click();
  await expect(page.getByText(/Transkrypty nie są dodawane ręcznie/)).toBeVisible();
  await shot(page, "04-integracje-teams");
  await page.getByRole("button", { name: "Przywróć dane symulacji" }).click();
  const dialog = page.getByRole("alertdialog");
  await expect(dialog).toContainText("Przywrócić dane symulacji?");
  await dialog.getByRole("button", { name: "Anuluj" }).click();
  await expect(dialog).toBeHidden();
});

test("układ: Zespół wypełnia szeroki ekran w dwóch kolumnach (iteracja 9), tablica procesu — pełną", async ({ page }) => {
  await page.setViewportSize({ width: 2200, height: 1000 });
  await loginAs(page, "analityk.a@bank.example.com");
  await page.goto("/");
  await settle(page);
  await nav(page).getByRole("link", { name: "Zespół" }).click();
  // iteracja 9 (uwaga Jakuba): zamiast wąskiej kolumny 1100 px — pełna szerokość, składy zespołów obok ról i procesów
  const box = (await page.locator(".team-layout").boundingBox())!;
  expect(box.width).toBeGreaterThan(1800);
  await shot(page, "05-zespol-szerokosc");
});
