import { expect, test, type Page } from "@playwright/test";
import { settle } from "./helpers";

/** Iteracja 2 — odpowiedź na przegląd iteracji 1 (uwagi 6–13 w docs/iteracje.md). */

// Zrzuty ekranu do pull requesta — tylko gdy katalog docelowy jest katalogiem tej iteracji.
const SHOTS = process.env.AWB_SCREENSHOTS?.endsWith("iteracja-2") ? process.env.AWB_SCREENSHOTS : undefined;
const shot = async (page: Page, name: string) => {
  if (SHOTS) await page.screenshot({ path: `${SHOTS}/${name}.png` });
};

async function loginAs(page: Page, email: string) {
  await page.addInitScript((e) => localStorage.setItem("awb.userEmail", e), email);
}

test("wersja systemu w stopce i przełącznik motywu (uwagi 6, 7)", async ({ page }) => {
  await loginAs(page, "lider@bank.example.com");
  await page.goto("/");
  await settle(page);
  await expect(page.locator("footer")).toContainText(/Analyst Workbench v\d+\.\d+\.\d+/);
  await shot(page, "01-tablica-kroki-jasny");

  await page.getByRole("button", { name: "Menu użytkownika" }).click();
  await page.getByRole("button", { name: "Ciemny" }).click();
  await expect(page.locator("html")).toHaveAttribute("data-theme", "dark");
  await page.reload();
  await expect(page.locator("html")).toHaveAttribute("data-theme", "dark"); // zapamiętany
  await shot(page, "02-tablica-kroki-ciemny");
  await page.getByRole("button", { name: "Menu użytkownika" }).click();
  await page.getByRole("button", { name: "Systemowy" }).click();
  await expect(page.locator("html")).not.toHaveAttribute("data-theme", /.+/);
});

test("widoki tablicy: kroki, sprinty, linia procesu (uwaga 10)", async ({ page }) => {
  await loginAs(page, "lider@bank.example.com");
  await page.goto("/");
  await settle(page);
  await expect(page.locator("[data-step] .code").first()).toHaveText("Krok S1");
  await page.getByRole("button", { name: "Sprinty" }).click();
  // Iteracja 13: Sprinty 4–5 zamknięte, niegotowe storki przeniesione (A-01, A-03 → Sprint 7, A-04 → Sprint 6).
  await expect(page.locator('[data-sprint="4"] .item')).toHaveCount(1);
  await expect(page.locator('[data-sprint="6"] .item')).toHaveCount(2);
  await expect(page.locator('[data-sprint="7"] .item')).toHaveCount(4);
  await expect(page.locator('[data-sprint="8"] .item')).toHaveCount(2);
  await shot(page, "03-widok-sprinty");
  await page.getByRole("button", { name: "Linia procesu" }).click();
  await expect(page.locator(".metro .st")).toHaveCount(7);
  // zwijanie grupy kroków
  await page.getByRole("button", { name: "Kroki procesu" }).click();
  await page.locator('[data-step="S1"] .group-head').click();
  await expect(page.locator('[data-step="S1"] .item')).toHaveCount(0);
});

test("historia zmian (automatyczna) i notatki (ręczne) — uwaga 8", async ({ page }) => {
  await loginAs(page, "analityk.b@bank.example.com");
  await page.goto("/");
  await settle(page);
  await page.locator(".item[data-key='B-01']").click();
  const drawer = page.getByRole("dialog", { name: "Szczegóły artefaktu" });
  await drawer.getByRole("button", { name: "Edytuj" }).click();
  const editor = page.locator(".story-editor"); // edycja storki w kreatorze (iteracja 9)
  // Sprint to pole planowania (ADR-27): zmiana bez nowej wersji treści.
  const sprintSelect = editor.locator(".sprint-field select");
  await sprintSelect.selectOption({ label: (await sprintSelect.locator("option", { hasText: "Sprint 7 ·" }).textContent())!.trim() });
  await editor.getByRole("button", { name: "Zapisz" }).click();
  await expect(page.locator(".toast")).toContainText("Zapisano zmiany.");
  await drawer.getByRole("button", { name: "Do analizy" }).click();
  await drawer.getByRole("button", { name: /Potwierdź/ }).click();

  await drawer.getByRole("tab", { name: "Historia zmian" }).click();
  await expect(drawer.locator(".history")).toContainText("Zmieniono status B-01: szkic → w analizie");
  await expect(drawer.locator(".history")).toContainText("Przeniesiono B-01 ze Sprintu 6 do Sprintu 7");

  await drawer.getByRole("group", { name: "Widok historii" }).getByRole("button", { name: /^Notatki/ }).click();
  await drawer.getByLabel("Treść notatki").fill("Uzgodnione z PO 05.12 — czekamy na odpowiedź Compliance w sprawie listy sankcyjnej.");
  await drawer.getByRole("button", { name: "Dodaj notatkę" }).click();
  await expect(drawer.locator(".note")).toContainText("czekamy na odpowiedź Compliance");
  await drawer.getByRole("group", { name: "Widok historii" }).getByRole("button", { name: "Zmiany", exact: true }).click();
  await expect(drawer.locator(".h-row").first()).toContainText("Notatka do B-01");
  await shot(page, "04-historia-zmian-i-notatki");
});

test("dodawanie i usuwanie powiązań z wyjaśnieniem (uwaga 9)", async ({ page }) => {
  await loginAs(page, "analityk.a@bank.example.com");
  await page.goto("/");
  await settle(page);
  await page.locator(".item[data-key='A-02']").click();
  const drawer = page.getByRole("dialog", { name: "Szczegóły artefaktu" });
  await drawer.getByText("Czym są powiązania?").click();
  await expect(drawer.locator("details.explain")).toContainText("od czego zależy");

  await drawer.getByRole("button", { name: "+ Dodaj powiązanie" }).click();
  const form = drawer.getByRole("form", { name: "Dodaj powiązanie" });
  await form.getByRole("combobox").selectOption({ label: "stosuje regułę…" });
  await form.getByPlaceholder("szukaj po kluczu lub nazwie").fill("okres");
  await form.getByRole("button", { name: /R-03/ }).click();
  await shot(page, "05-dodawanie-powiazania");
  await form.getByRole("button", { name: "Dodaj powiązanie" }).click();
  const row = drawer.locator('[data-rel="stosuje regułę R-03"]');
  await expect(row).toBeVisible();

  await row.getByRole("button", { name: "Usuń powiązanie z R-03" }).click();
  await expect(row).toHaveCount(0);
});

test("biblioteka projektu: kategorie, filtry, nowy element (uwagi 12, 13)", async ({ page }) => {
  await loginAs(page, "lider@bank.example.com");
  await page.goto("/");
  await settle(page);
  await page.getByRole("link", { name: /Biblioteka/ }).click();
  await expect(page.getByRole("heading", { name: "Biblioteka projektu" })).toBeVisible();
  await expect(page.locator('[data-category="Słownik"] .lib-row[data-key]')).toHaveCount(4);
  await shot(page, "06-biblioteka");

  await page.getByRole("button", { name: /^Reguły/ }).click();
  await expect(page.locator(".lib-row[data-key]")).toHaveCount(3);
  await page.getByLabel("Kategoria").selectOption("Limity i progi");
  await expect(page.locator(".lib-row[data-key]")).toHaveCount(2);
  await page.getByRole("button", { name: /^Wszystkie/ }).click();
  await page.getByLabel("Kategoria").selectOption("");
  await page.getByLabel("Szukaj").fill("BIK");
  await expect(page.locator(".lib-row[data-key]")).toHaveCount(1);
  await page.getByLabel("Szukaj").fill("");

  await page.getByRole("button", { name: "+ Dodaj element biblioteki" }).click();
  const dialog = page.getByRole("dialog", { name: "Nowy artefakt" });
  await dialog.getByLabel("Typ").selectOption("term");
  await expect(dialog.getByLabel("Klucz")).toHaveValue("T-01");
  await dialog.getByLabel("Klucz").fill("T-HARMONOGRAM");
  await dialog.getByLabel("Tytuł").fill("Harmonogram spłat");
  await dialog.getByLabel("Kategoria").fill("Słownik");
  await dialog.getByRole("button", { name: "Utwórz" }).click();
  await expect(page.getByRole("dialog", { name: "Szczegóły artefaktu" })).toContainText("wspólny dla przestrzeni");
  await expect(page.locator('[data-category="Słownik"] .lib-row[data-key]')).toHaveCount(5);
});

test("wyodrębnienie reguły z kryteriów akceptacji (uwaga 11)", async ({ page }) => {
  await loginAs(page, "analityk.a@bank.example.com");
  await page.goto("/");
  await settle(page);
  await page.locator(".item[data-key='A-04']").click();
  const drawer = page.getByRole("dialog", { name: "Szczegóły artefaktu" });
  const criterion = drawer.locator("ol.ac li").nth(1);
  await criterion.hover();
  await criterion.getByRole("button", { name: "→ reguła" }).click();
  const form = drawer.getByRole("form", { name: "Wyodrębnij jako regułę" });
  await expect(form.getByLabel("Klucz")).toHaveValue("R-04");
  await form.getByLabel("Kategoria").fill("Limity i progi");
  await form.getByLabel("Nazwa reguły").fill("Zmiana kwoty na ekranie oferty tylko w ramach limitu online");
  await shot(page, "07-wyodrebnij-regule");
  await form.getByRole("button", { name: "Utwórz regułę" }).click();
  await expect(page.getByRole("status")).toContainText("Utworzono regułę R-04 i powiązano ją z A-04.");
  await expect(criterion).toContainText("(reguła R-04)");
  await expect(drawer.locator('[data-rel="stosuje regułę R-04"]')).toBeVisible();
});
