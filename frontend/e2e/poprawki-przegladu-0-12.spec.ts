import { expect, test, type Page } from "@playwright/test";
import { settle } from "./helpers";

/**
 * Poprawki po przeglądzie wersji 0.12.0 (2026-12-20): szablon wymaga tylko tego, co widać w szkielecie (uwaga 1),
 * pasek nawigacji (4), przycisk wyboru pliku (5), „Zużycie AI” od początku (9), kandydaci do biblioteki zwinięci (10),
 * lider procesu bez roli lidera zespołu (11, ADR-28). Uwagi 6 i 7 (integracje) — w zz-integracje.spec.ts.
 */

const SHOTS = process.env.AWB_SCREENSHOTS?.endsWith("poprawki-przegladu-0-12") ? process.env.AWB_SCREENSHOTS : undefined;
const shot = async (page: Page, name: string, fullPage = false) => {
  if (SHOTS) await page.screenshot({ path: `${SHOTS}/${name}.png`, fullPage });
};
const loginAs = (page: Page, email: string) => page.addInitScript((e) => localStorage.setItem("awb.userEmail", e), email);
const nav = (page: Page) => page.getByRole("navigation", { name: "Sekcje" });
const LEAD = "lider@bank.example.com";
const ANALYST = "analityk.a@bank.example.com";

test("szablon: wymagania wynikają ze szkieletu i są widoczne przed zapisem; Gotowość sprawdza tylko je (uwaga 1)", async ({ page }) => {
  await loginAs(page, LEAD);
  await page.setViewportSize({ width: 1600, height: 1000 });
  await page.goto("/");
  await settle(page);
  await nav(page).getByRole("link", { name: "Zespół" }).click();
  await page.getByRole("link", { name: "Szablony storek" }).click();
  await page.getByRole("button", { name: "+ Nowy szablon" }).click();
  const form = page.getByRole("form", { name: "Nowy szablon storki" });
  await form.getByLabel("Nazwa").fill("Testowy szablon");
  const summary = form.getByRole("region", { name: "Co sprawdzi Gotowość" });
  // domyślny szkielet: sekcja „Kontekst” wymagana, bo jest nagłówkiem; wszystko widać w podglądzie
  await expect(form.getByRole("checkbox", { name: "Kontekst" })).toBeChecked();
  await expect(summary).toContainText("ma uzupełnioną sekcję „Kontekst”");
  await expect(summary).toContainText("ma co najmniej 1 kryterium akceptacji");
  await expect(summary).not.toContainText("scenariusz negatywny");

  // własny szkielet bez nagłówków i bez formy „Jako… chcę… aby…”: sekcja przestaje być wymagana, forma ma ostrzeżenie
  const skeleton = form.getByRole("textbox", { name: "Szkielet treści" });
  await skeleton.click();
  await page.keyboard.press("Control+A");
  await page.keyboard.type("Opis: {kontekst}, kluczowa cecha: {cecha produktu}");
  await expect(form.getByRole("checkbox", { name: "Kontekst" })).toHaveCount(0);
  await expect(summary).not.toContainText("sekcję");
  await expect(summary).toContainText("szkielet jej nie zawiera");
  await expect(summary).toContainText("ma uzupełnione pola: {kontekst}, {cecha produktu}");
  await shot(page, "01-szablon-podglad-wymagan");
  await form.getByLabel(/Wymagaj formy/).uncheck();
  await expect(summary).not.toContainText("Jako");
  await form.getByRole("button", { name: "Dodaj szablon" }).click();
  await expect(page.getByRole("article", { name: "Szablon Testowy szablon" })).toContainText("co najmniej 1 kryterium akceptacji");

  await page.goto("/");
  await settle(page);
  await page.getByRole("button", { name: "+ Dodaj user story" }).click();
  await page.getByLabel("Szablon").selectOption({ label: "Testowy szablon" });
  const ready = page.getByRole("complementary", { name: "Podpowiedzi" }).getByRole("list", { name: "Lista gotowości" });
  await expect(ready.getByRole("listitem")).toHaveCount(2);
  await expect(ready).toContainText("Kryteria akceptacji (co najmniej 1)");
  await expect(ready).toContainText("nieuzupełnione pola szablonu: {cecha produktu}, {kontekst}");
  await expect(ready).not.toContainText("Kontekst”");
  await expect(ready).not.toContainText("Scenariusz negatywny");
  await shot(page, "02-gotowosc-wybranego-szablonu");
});

test("pasek nawigacji, przycisk pliku, kandydaci zwinięci, „Zużycie AI” od początku (uwagi 4, 5, 9, 10)", async ({ page }) => {
  await loginAs(page, LEAD);
  await page.setViewportSize({ width: 1500, height: 1000 });
  await page.goto("/");
  await settle(page);
  // 4: Biblioteka bez licznika; Pytania do biznesu z kolorowym licznikiem jak Propozycje
  await expect(nav(page).getByRole("link", { name: "Biblioteka", exact: true })).toBeVisible();
  await expect(nav(page).getByRole("link", { name: /Pytania do biznesu/ }).locator("b")).toHaveText(/^\d+$/);
  await expect(nav(page).locator(".count")).toHaveCount(0);
  await shot(page, "03-pasek-nawigacji");

  // 10: kandydaci do biblioteki domyślnie zwinięci
  await nav(page).getByRole("link", { name: "Biblioteka", exact: true }).click();
  const reuse = page.locator("details.reuse");
  await expect(reuse).not.toHaveAttribute("open", /.*/);
  await expect(page.getByRole("article", { name: "Powtarzający się warunek" })).toBeHidden();
  await shot(page, "04-kandydaci-zwinieci");

  // 5: przycisk wyboru pliku w stylu aplikacji
  await nav(page).getByRole("link", { name: "Źródła" }).click();
  const pick = page.locator(".file-pick-box");
  await expect(pick.getByRole("button", { name: "Wybierz plik…" })).toBeVisible();
  await expect(pick).toContainText("nie wybrano pliku");
  await page.getByLabel("Plik", { exact: true }).setInputFiles({ name: "warsztat.txt", mimeType: "text/plain", buffer: Buffer.from("Anna: Dzień dobry.\nJan: Zaczynamy.") });
  await expect(pick).toContainText("warsztat.txt");
  await expect(pick.getByRole("button", { name: "Zmień plik…" })).toBeVisible();
  await shot(page, "05-przycisk-pliku");

  // 9: okres „od początku”
  await nav(page).getByRole("link", { name: "Zużycie AI" }).click();
  const periods = page.getByRole("group", { name: "Okres" });
  await periods.getByRole("button", { name: "od początku" }).click();
  await expect(periods.getByRole("button", { name: "od początku" })).toHaveAttribute("aria-pressed", "true");
  await shot(page, "06-zuzycie-ai-od-poczatku");
});

test("lider procesu: opis uprawnień tylko w swoim procesie, bez roli lidera zespołu (uwaga 11, ADR-28)", async ({ page }) => {
  await loginAs(page, LEAD);
  await page.setViewportSize({ width: 1600, height: 1000 });
  await page.goto("/");
  await settle(page);
  await nav(page).getByRole("link", { name: "Zespół" }).click();
  const leads = page.getByRole("region", { name: "Procesy i ich liderzy" });
  await expect(leads).toContainText("Nie staje się liderem zespołu");
  // analityk wskazany jako lider procesu zostaje analitykiem w zespole
  const proc = leads.getByRole("group", { name: "Proces Wniosek kredytowy online" });
  await proc.getByRole("button", { name: "Zmień lidera" }).click();
  await proc.getByLabel("Osoba z zespołu").selectOption({ label: `Analityk A — kanał cyfrowy (${ANALYST})` });
  await proc.getByRole("button", { name: "Zapisz lidera" }).click();
  await expect(proc.getByRole("group", { name: "Lider procesu" })).toContainText("Analityk A");
  await expect(page.locator(`.team-row[data-email='${ANALYST}'] select`)).toHaveValue("analyst");
  await shot(page, "07-lider-procesu-analityk", true);
  // przywrócenie danych przykładowych dla kolejnych testów
  await proc.getByRole("button", { name: "Zmień lidera" }).click();
  await proc.getByLabel("Osoba z zespołu").selectOption({ label: `Lider zespołu analityków (${LEAD})` });
  await proc.getByRole("button", { name: "Zapisz lidera" }).click();
  await expect(proc.getByRole("group", { name: "Lider procesu" })).toContainText("Lider zespołu analityków");
});
