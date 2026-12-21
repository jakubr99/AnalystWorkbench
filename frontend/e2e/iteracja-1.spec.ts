import { expect, test, type Page } from "@playwright/test";
import { settle, ensureUser } from "./helpers";

/** Iteracja 1 — scenariusz z dokumentu (sekcja 10): zmiana reguły R-01 → storki do przeglądu → przegląd → historia. */

async function loginAs(page: Page, email: string) {
  await page.addInitScript((e) => localStorage.setItem("awb.userEmail", e), email);
}

test("lider widzi proces kredytowy na tablicy", async ({ page }) => {
  await loginAs(page, "lider@bank.example.com");
  await page.goto("/");
  await settle(page);
  await expect(page.getByRole("heading", { name: "Wniosek kredytowy online" })).toBeVisible();
  await expect(page.locator("[data-step]")).toHaveCount(7);
  await expect(page.locator('[data-step="S1"] .item')).toHaveCount(2);
  await expect(page.locator(".item[data-key='C-02']")).toBeVisible();
});

test("zmiana reguły R-01 oznacza storki do przeglądu, przegląd zdejmuje flagę", async ({ page }) => {
  await loginAs(page, "lider@bank.example.com");
  await page.goto("/");
  await settle(page);
  await page.getByRole("link", { name: /Biblioteka/ }).click();
  await page.locator(".lib-row[data-key='R-01']").click();
  const drawer = page.getByRole("dialog", { name: "Szczegóły artefaktu" });
  await expect(drawer.getByRole("heading", { name: /R-01/ })).toBeVisible();

  await drawer.getByRole("button", { name: "Edytuj" }).click();
  await drawer.getByLabel("Tytuł").fill("Maksymalna kwota kredytu w kanale online wynosi 60 000 zł.");
  await drawer.getByLabel("Opis zmiany").fill("decyzja biznesu z warsztatu 02.12");
  await drawer.getByRole("button", { name: "Zapisz" }).click();
  await expect(page.getByRole("status")).toContainText("Zapisano wersję 2. Do aktualizacji: A-01, A-04, B-03.");

  await drawer.getByRole("tab", { name: "Wpływ zmiany" }).click();
  await expect(drawer.locator(".rel")).toHaveCount(4); // A-01, A-04, B-03 (poziom 1) + C-01 (poziom 2)
  await drawer.getByRole("button", { name: "Zamknij" }).click();

  await page.getByRole("link", { name: "Proces" }).click();
  await expect(page.getByRole("navigation", { name: "Sekcje" }).getByRole("link", { name: /Do aktualizacji/ })).toContainText("3");
  await expect(page.locator(".item.review")).toHaveCount(3);

  await page.locator(".item[data-key='A-04']").click();
  await expect(drawer).toContainText("R-01 (wersja 1 → 2)");
  await drawer.getByLabel("Notatka z przeglądu").fill("AC2 — limit do aktualizacji w kolejnym kroku");
  await drawer.getByRole("button", { name: "Potwierdzam aktualność" }).click();
  await expect(page.getByRole("status")).toContainText("A-04: potwierdzono aktualność.");
  await expect(drawer.getByText("Do aktualizacji.")).toHaveCount(0);
  await drawer.getByRole("button", { name: "Zamknij" }).click();

  await page.getByRole("navigation", { name: "Sekcje" }).getByRole("link", { name: /Do aktualizacji/ }).click();
  await expect(page.locator(".item")).toHaveCount(2);

  await page.getByRole("link", { name: "Historia" }).click();
  await expect(page.locator(".h-row").first()).toContainText("Przejrzano A-04");
  await expect(page.locator(".history")).toContainText("Zmiana R-01: do aktualizacji A-01, A-04, B-03");
});

test("nowa storka dodana w kroku procesu", async ({ page }) => {
  await loginAs(page, "analityk.a@bank.example.com");
  await page.goto("/");
  await settle(page);
  await page.getByRole("button", { name: "Dodaj user story w kroku S2" }).click();
  const dialog = page.locator(".story-editor"); // pełnoekranowy kreator (iteracja 9)
  await expect(dialog.getByLabel("Klucz")).toHaveValue("A-05"); // podpowiedź: następny klucz analityka A
  await dialog.getByLabel("Tytuł").fill("Oświadczenie o dochodach i zobowiązaniach");
  await dialog.getByRole("button", { name: "Zapisz" }).click();
  await expect(page.getByRole("dialog", { name: "Szczegóły artefaktu" }).getByRole("heading", { name: /A-05/ })).toBeVisible();
  await expect(page.locator('[data-step="S2"] .item[data-key="A-05"]')).toBeVisible();
});

test("czytelnik nie może edytować", async ({ page, request }) => {
  const lead = { "X-User-Email": "lider@bank.example.com" };
  const teams = await (await request.get("/api/v1/teams", { headers: lead })).json();
  await ensureUser(request, "audytor@bank.example.com", "Audytor");
  await request.put(`/api/v1/teams/${teams[0].id}/members`, {
    headers: lead,
    data: { email: "audytor@bank.example.com", display_name: "Audytor", role: "viewer" },
  });
  await loginAs(page, "audytor@bank.example.com");
  await page.goto("/");
  await settle(page);
  await page.getByRole("button", { name: "Menu użytkownika" }).click();
  await expect(page.getByRole("dialog", { name: "Ustawienia użytkownika" })).toContainText("czytelnik");
  await page.keyboard.press("Escape");
  await page.locator(".item[data-key='A-01']").click();
  await expect(page.getByRole("dialog").getByRole("heading", { name: /A-01/ })).toBeVisible();
  await expect(page.getByRole("button", { name: "Edytuj" })).toHaveCount(0);
  await expect(page.getByRole("button", { name: "+ Dodaj user story" })).toHaveCount(0);
  await expect(page.getByRole("button", { name: "+ Dodaj powiązanie" })).toHaveCount(0);
});
