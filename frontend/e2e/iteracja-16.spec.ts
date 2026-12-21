import { expect, test, type Page } from "@playwright/test";
import { settle } from "./helpers";

/**
 * Iteracja 16 — dostęp do treści per projekt i konta zakładane przez administratora (ADR-32): panel „Użytkownicy”,
 * analityk HIPO nie widzi projektu KRED, powiązania z cudzym projektem są wyszarzone i bez usuwania, zmiana zakresu
 * elementu biblioteki przez lidera zespołu, typy zgłoszeń Jiry jako przełączniki.
 */

const SHOTS = process.env.AWB_SCREENSHOTS?.endsWith("iteracja-16") ? process.env.AWB_SCREENSHOTS : undefined;
const shot = async (page: Page, name: string, fullPage = true) => {
  if (SHOTS) await page.screenshot({ path: `${SHOTS}/${name}.png`, fullPage });
};

const ADMIN = "admin@bank.example.com";
const GRACJAN = "gracjan.dubowski@bank.example.com";
const HIPO_LEAD = "mateusz.nowak@bank.example.com";
const KRED_LEAD = "lider@bank.example.com";

async function loginAs(page: Page, email: string) {
  await page.addInitScript((e) => {
    if (!sessionStorage.getItem("awb.e2e")) {
      localStorage.setItem("awb.userEmail", e);
      sessionStorage.setItem("awb.e2e", "1");
    }
  }, email);
}

const nav = (page: Page) => page.getByRole("navigation", { name: "Sekcje" });

async function openLibraryItem(page: Page, key: string) {
  await nav(page).getByRole("link", { name: "Biblioteka" }).click();
  await page.locator(`.lib-row[data-key='${key}']`).click();
  return page.getByRole("dialog", { name: "Szczegóły artefaktu" });
}

test("administrator zakłada konto w panelu Użytkownicy i usuwa konto bez śladów", async ({ page }) => {
  await loginAs(page, ADMIN);
  await page.goto("/ustawienia");
  await page.getByRole("tab", { name: "Użytkownicy" }).click();
  const list = page.getByRole("region", { name: "Użytkownicy" });
  await expect(list.locator(".users-row[data-email='gracjan.dubowski@bank.example.com']")).toContainText("Zespół Hipoteka");

  await page.getByRole("button", { name: "+ Dodaj użytkownika" }).click();
  const form = page.getByRole("form", { name: "Nowy użytkownik" });
  await form.getByLabel("Imię i nazwisko").fill("Literówka Testowa");
  await form.getByLabel("E-mail").fill("literowka.testowa@bank.example.com");
  await form.getByRole("button", { name: "Dodaj użytkownika" }).click();
  const row = list.locator(".users-row[data-email='literowka.testowa@bank.example.com']");
  await expect(row).toBeVisible();
  await shot(page, "01-uzytkownicy");

  await row.getByRole("button", { name: "Usuń konto: Literówka Testowa" }).click();
  await page.getByRole("alertdialog").getByRole("button", { name: "Usuń konto" }).click();
  await expect(row).toHaveCount(0);
});

test("analityk HIPO widzi tylko swój projekt, a powiązania z KRED są wyszarzone", async ({ page }) => {
  await page.setViewportSize({ width: 1600, height: 1000 });
  await loginAs(page, GRACJAN);
  await page.goto("/");
  await settle(page);
  const projects = page.getByLabel("Projekt", { exact: true });
  if (await projects.count()) await expect(projects.locator("option")).toHaveText([/HIPO/]);
  await expect(page.getByText("KRED · ")).toHaveCount(0);

  const drawer = await openLibraryItem(page, "T-WNIOSKODAWCA");
  await expect(drawer.locator(".rel.restricted").first()).toContainText("w projekcie KRED — brak dostępu do projektu");
  await expect(drawer.locator(".rel:not(.restricted)").filter({ hasText: "H-01" })).toBeVisible();
  await expect(drawer.getByRole("button", { name: /Usuń powiązanie z A-0/ })).toHaveCount(0);
  await expect(drawer.locator(".rel.restricted").first()).toContainText("A-01"); // identyfikator widać, tytułu nie
  await expect(drawer.locator(".rel.restricted button")).toHaveCount(0);
  await shot(page, "02-powiazania-bez-dostepu");
});

test("lider zespołu HIPO widzi opcje zmiany zakresu pojęcia projektu", async ({ page }) => {
  await page.setViewportSize({ width: 1600, height: 1000 });
  await loginAs(page, HIPO_LEAD);
  await page.goto("/");
  await settle(page);
  const drawer = await openLibraryItem(page, "T-LTV");
  await drawer.getByRole("button", { name: "Zmień zakres…" }).click();
  const menu = drawer.getByRole("group", { name: "Zakres elementu" });
  await expect(menu.getByRole("button", { name: "Udostępnij całej przestrzeni" })).toBeEnabled();
  await shot(page, "03-zmiana-zakresu");
  // Bez potwierdzenia: T-LTV zostaje elementem projektu HIPO (inne testy liczą bibliotekę KRED).
  await menu.getByRole("button", { name: "Udostępnij całej przestrzeni" }).click();
  await page.getByRole("alertdialog").getByRole("button", { name: "Anuluj" }).click();
  await expect(page.getByRole("alertdialog")).toHaveCount(0);
});

test("typy zgłoszeń Jiry jako przełączniki", async ({ page }) => {
  await loginAs(page, KRED_LEAD);
  await page.goto("/");
  await settle(page);
  await nav(page).getByRole("link", { name: "Integracje" }).click();
  const pills = page.getByRole("group", { name: "typy zgłoszeń:" });
  await expect(pills.getByRole("checkbox").first()).toBeChecked();
  const first = pills.locator(".toggle-pill").first();
  await first.click();
  await expect(pills.getByRole("checkbox").first()).not.toBeChecked();
  await first.click();
  await expect(pills.getByRole("checkbox").first()).toBeChecked();
  await shot(page, "04-typy-zgloszen", false);
});
