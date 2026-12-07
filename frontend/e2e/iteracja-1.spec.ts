import { expect, test, type Page } from "@playwright/test";

/** Scenariusz z dokumentu (sekcja 10): zmiana reguły R-01 → storki do przeglądu → przegląd → historia. */

const SHOTS = process.env.AWB_SCREENSHOTS; // katalog na zrzuty ekranu do pull requestu (opcjonalnie)
const shot = async (page: Page, name: string) => {
  if (SHOTS) await page.screenshot({ path: `${SHOTS}/${name}.png` });
};

async function loginAs(page: Page, email: string) {
  await page.addInitScript((e) => localStorage.setItem("awb.userEmail", e), email);
}

test("lider widzi proces kredytowy na tablicy", async ({ page }) => {
  await loginAs(page, "lider@bank.example.com");
  await page.goto("/");
  await expect(page.getByRole("heading", { name: "Wniosek kredytowy online" })).toBeVisible();
  await expect(page.locator("[data-step]")).toHaveCount(7);
  await expect(page.locator('[data-step="S1"] .card')).toHaveCount(2);
  await expect(page.locator(".card[data-key='C-02']")).toBeVisible();
  await expect(page.locator(".card[data-key='R-01']")).toBeVisible(); // reguły pod tablicą
  await shot(page, "01-tablica-procesu");
});

test("zmiana reguły R-01 oznacza storki do przeglądu, przegląd zdejmuje flagę", async ({ page }) => {
  await loginAs(page, "lider@bank.example.com");
  await page.goto("/");
  await page.locator(".card[data-key='R-01']").click();
  const drawer = page.getByRole("dialog", { name: "Szczegóły artefaktu" });
  await expect(drawer.getByRole("heading", { name: /R-01/ })).toBeVisible();

  await drawer.getByRole("button", { name: "Edytuj" }).click();
  await drawer.getByLabel("Tytuł").fill("Maksymalna kwota kredytu w kanale online wynosi 60 000 zł.");
  await drawer.getByLabel("Opis zmiany").fill("decyzja biznesu z warsztatu 02.12");
  await drawer.getByRole("button", { name: "Zapisz" }).click();
  await expect(page.getByRole("status")).toContainText("Zapisano wersję 2. Do przeglądu: A-01, A-04, B-03.");

  await drawer.getByRole("tab", { name: "Wpływ zmiany" }).click();
  await expect(drawer.locator(".rel")).toHaveCount(4); // A-01, A-04, B-03 (poziom 1) + C-01 (poziom 2)
  await shot(page, "02-zmiana-reguly-wplyw");

  await drawer.getByRole("button", { name: "Zamknij" }).click();
  await expect(page.getByRole("link", { name: /Do przeglądu/ })).toContainText("3");
  await expect(page.locator(".card.review")).toHaveCount(3);
  await shot(page, "03-tablica-do-przegladu");

  await page.locator(".card[data-key='A-04']").click();
  await expect(drawer).toContainText("R-01 (wersja 1 → 2)");
  await shot(page, "04-przeglad-storki");
  await drawer.getByLabel("Notatka z przeglądu").fill("AC2 — limit do aktualizacji w kolejnym kroku");
  await drawer.getByRole("button", { name: "Potwierdzam aktualność" }).click();
  await expect(page.getByRole("status")).toContainText("A-04: potwierdzono aktualność.");
  await expect(drawer.getByText("Do przeglądu.")).toHaveCount(0);

  await drawer.getByRole("tab", { name: "Wersje" }).click();
  await drawer.getByRole("button", { name: "Zamknij" }).click();
  await page.getByRole("link", { name: /Do przeglądu/ }).click();
  await expect(page.locator(".card")).toHaveCount(2);

  await page.getByRole("link", { name: "Historia" }).click();
  await expect(page.locator(".timeline li").first()).toContainText("Przejrzano A-04");
  await expect(page.locator(".timeline")).toContainText("Zmiana R-01: do przeglądu A-01, A-04, B-03");
  await shot(page, "05-historia");
});

test("nowa storka dodana w kroku procesu", async ({ page }) => {
  await loginAs(page, "analityk.a@bank.example.com");
  await page.goto("/");
  const s2 = page.locator('[data-step="S2"]');
  await s2.getByRole("button", { name: "+ storka" }).click();
  await s2.getByLabel("Klucz").fill("A-05");
  await s2.getByLabel("Tytuł").fill("Oświadczenie o dochodach i zobowiązaniach");
  await s2.getByRole("button", { name: "Dodaj" }).click();
  await expect(page.getByRole("dialog").getByRole("heading", { name: /A-05/ })).toBeVisible();
  await expect(s2.locator(".card[data-key='A-05']")).toBeVisible();
});

test("czytelnik nie może edytować", async ({ page, request }) => {
  // lider nadaje rolę czytelnika nowej osobie
  const lead = { "X-User-Email": "lider@bank.example.com" };
  const me = await (await request.get("/api/v1/me", { headers: lead })).json();
  await request.put(`/api/v1/workspaces/${me.workspaces[0].id}/members`, {
    headers: lead,
    data: { email: "audytor@bank.example.com", display_name: "Audytor", role: "viewer" },
  });
  await loginAs(page, "audytor@bank.example.com");
  await page.goto("/");
  await expect(page.getByText("rola: czytelnik")).toBeVisible();
  await page.locator(".card[data-key='A-01']").click();
  await expect(page.getByRole("dialog").getByRole("heading", { name: /A-01/ })).toBeVisible();
  await expect(page.getByRole("button", { name: "Edytuj" })).toHaveCount(0);
  await expect(page.getByRole("button", { name: "+ storka" })).toHaveCount(0);
});
