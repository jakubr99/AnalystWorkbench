import { expect, test, type Page } from "@playwright/test";
import { settle } from "./helpers";

/** Iteracja 3 — odpowiedź na przegląd iteracji 2 (uwagi 16–23 w docs/iteracje.md). */

const SHOTS = process.env.AWB_SCREENSHOTS?.endsWith("iteracja-3") ? process.env.AWB_SCREENSHOTS : undefined;
const shot = async (page: Page, name: string) => {
  if (SHOTS) await page.screenshot({ path: `${SHOTS}/${name}.png` });
};

async function loginAs(page: Page, email: string) {
  await page.addInitScript((e) => localStorage.setItem("awb.userEmail", e), email);
}

// 1×1 PNG
const PNG = Buffer.from(
  "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg==",
  "base64",
);

test("menu użytkownika: rola, przełącznik i motyw w jednym miejscu (uwaga 16)", async ({ page }) => {
  await loginAs(page, "lider@bank.example.com");
  await page.goto("/");
  await settle(page);
  await page.getByRole("button", { name: "Menu użytkownika" }).click();
  const menu = page.getByRole("dialog", { name: "Ustawienia użytkownika" });
  await expect(menu).toContainText("lider zespołu");
  await expect(menu.getByRole("group", { name: "Motyw" })).toBeVisible();
  await shot(page, "01-menu-uzytkownika");
  await page.keyboard.press("Escape");
  await expect(menu).toHaveCount(0);
});

test("statusy na tablicy i filtr statusu (uwagi 19, 20, 22)", async ({ page }) => {
  await loginAs(page, "lider@bank.example.com");
  await page.goto("/");
  await settle(page);
  await expect(page.locator(".item[data-key='A-02'] .status")).toHaveText("zatwierdzona");
  await expect(page.locator(".item[data-key='C-01'] .status")).toHaveText("do poprawy");
  await expect(page.locator(".item[data-key='B-02']")).toContainText("2 pytania");
  await expect(page.getByRole("button", { name: "Dodaj user story w kroku S1" })).toBeVisible();
  await shot(page, "02-tablica-statusy");
  await page.getByRole("group", { name: "Filtr statusu" }).getByRole("button", { name: /zatwierdzona/ }).click();
  await expect(page.locator(".item[data-key]")).toHaveCount(2);
});

test("przepływ: weryfikacja i zatwierdzenie blokowane przez otwarte pytanie (uwagi 19, 21)", async ({ page }) => {
  await loginAs(page, "analityk.b@bank.example.com");
  await page.goto("/");
  await settle(page);
  await page.locator(".item[data-key='B-03']").click();
  const drawer = page.getByRole("dialog", { name: "Szczegóły artefaktu" });
  await drawer.getByRole("button", { name: "Przekaż do weryfikacji" }).click();
  await drawer.getByLabel("Komentarz do zmiany statusu").fill("gotowe do przeglądu PO");
  await drawer.getByRole("button", { name: /Potwierdź/ }).click();
  await expect(drawer.locator(".workflow .status")).toHaveText("do weryfikacji");
  await expect(drawer.locator(".workflow")).toContainText("„Zatwierdź” niedostępne: Storka ma niezamknięte pytanie do biznesu");
  await shot(page, "03-zatwierdzenie-zablokowane");

  // pytanie: odpowiedź biznesu → „odpowiedziane”, analityk zamyka
  await drawer.getByRole("tab", { name: /Pytania do biznesu/ }).click();
  const q1 = drawer.getByRole("article", { name: "Pytanie 1" });
  await q1.getByRole("button", { name: /dopisz/ }).click();
  await q1.getByLabel("Treść wpisu do pytania 1").fill("Tak — wnioski w szarej strefie trafiają do analityka kredytowego, decyzja w 1 dzień roboczy.");
  await q1.getByRole("button", { name: "Dodaj wpis" }).click();
  await expect(q1.getByLabel("Status pytania 1")).toHaveValue("answered");
  await shot(page, "04-pytanie-z-watkiem");
  await q1.getByLabel("Status pytania 1").selectOption("closed");
  // Drugi warunek gotowości: jeśli wcześniejsza zmiana reguły R-01 oznaczyła storkę do aktualizacji — potwierdzamy.
  const confirm = drawer.getByRole("button", { name: "Potwierdzam aktualność" });
  if (await confirm.isVisible()) {
    await expect(drawer.locator(".workflow")).toContainText("wymaga aktualizacji");
    await confirm.click();
  }
  await expect(drawer.locator(".workflow")).not.toContainText("niedostępne");

  await drawer.getByRole("button", { name: "Zatwierdź" }).click();
  await drawer.getByRole("button", { name: /Potwierdź/ }).click();
  await expect(drawer.locator(".workflow .status")).toHaveText("zatwierdzona");
  await expect(page.locator(".item[data-key='B-03'] .status")).toHaveText("zatwierdzona");
});

test("nowe pytanie i widok zbiorczy pytań do biznesu (uwaga 21)", async ({ page }) => {
  await loginAs(page, "analityk.a@bank.example.com");
  await page.goto("/");
  await settle(page);
  await page.locator(".item[data-key='A-02']").click();
  const drawer = page.getByRole("dialog", { name: "Szczegóły artefaktu" });
  await drawer.getByRole("tab", { name: /Pytania do biznesu/ }).click();
  await drawer.getByRole("button", { name: "+ Dodaj pytanie" }).click();
  const form = drawer.getByRole("form", { name: "Nowe pytanie do biznesu" });
  await form.getByLabel("Pytanie").fill("Czy adres korespondencyjny ma być weryfikowany z rejestrem?");
  await form.getByRole("group", { name: "Adresaci" }).getByRole("button", { name: "Compliance" }).click();
  await form.getByLabel("Priorytet").selectOption("wysoki");
  await form.getByRole("button", { name: "Dodaj pytanie" }).click();
  await expect(drawer.getByRole("article", { name: "Pytanie 1" })).toContainText("adresat: Compliance");
  await drawer.getByRole("button", { name: "Zamknij" }).click();

  await page.getByRole("navigation", { name: "Sekcje" }).getByRole("link", { name: /^Pytania/ }).click();
  await expect(page.getByRole("heading", { name: "Pytania do biznesu" })).toBeVisible();
  // iteracja 4: adresaci jako wielowybór, bez grupowania (uwagi 31–32)
  const addressees = page.getByRole("group", { name: "Filtr adresatów" });
  await addressees.getByRole("button", { name: /^Compliance/ }).click();
  await expect(page.locator(".qrow[data-story]")).toHaveCount(4); // A-01, A-02 (nowe), A-03, C-01 — także pytania wspólne z innymi działami
  await addressees.getByRole("button", { name: /^Compliance/ }).click();
  await shot(page, "05-pytania-do-biznesu");
  await page.locator(".qrow[data-story='A-02']").click();
  await expect(page.getByRole("dialog", { name: "Szczegóły artefaktu" }).getByRole("heading", { name: /A-02/ })).toBeVisible();
});

test("treść z formatowaniem, tabelą i grafiką (uwaga 17)", async ({ page }) => {
  await loginAs(page, "analityk.c@bank.example.com");
  await page.goto("/");
  await settle(page);
  await page.locator(".item[data-key='C-02']").click();
  const drawer = page.getByRole("dialog", { name: "Szczegóły artefaktu" });
  await drawer.getByRole("button", { name: "Edytuj" }).click();
  const form = page.locator(".story-editor"); // edycja storki w kreatorze (iteracja 9)
  const editor = form.getByRole("textbox", { name: "Treść" });
  await editor.click();
  await page.keyboard.press("ControlOrMeta+End");
  await page.keyboard.press("Enter");
  await form.getByRole("button", { name: "Pogrubienie" }).click();
  await page.keyboard.type("Raty równe");
  await form.getByRole("button", { name: "Pogrubienie" }).click();
  await page.keyboard.type(" — przykład dla 12 rat:");
  await form.getByRole("button", { name: "Wstaw tabelę" }).click();
  await page.keyboard.type("Rata");
  await page.keyboard.press("Tab");
  await page.keyboard.type("Kwota");
  await form.getByLabel("Plik grafiki").setInputFiles({ name: "harmonogram.png", mimeType: "image/png", buffer: PNG });
  await expect(editor.locator("img")).toHaveCount(1);
  await shot(page, "06-edytor-formatowanie");
  await form.getByRole("button", { name: "Zapisz" }).click();
  await expect(page.locator(".toast")).toContainText("Zapisano wersję 2.");
  const content = drawer.locator(".rich");
  await expect(content.locator("strong")).toHaveText("Raty równe");
  await expect(content.locator("table th").first()).toHaveText("Rata");
  await expect(content.locator("img")).toHaveAttribute("src", /^\/api\/v1\/files\//);
});

test("zwarta historia: grupy dni, filtry, stronicowanie (uwaga 23)", async ({ page }) => {
  await loginAs(page, "lider@bank.example.com");
  await page.goto("/");
  await settle(page);
  await page.getByRole("link", { name: "Historia" }).click();
  await expect(page.locator(".history-day").first()).toBeVisible();
  // strona ma 40 wpisów; serie tej samej akcji (np. 6 szablonów storek z danych przykładowych) zwijają się w jeden wiersz
  await expect.poll(() => page.locator(".h-row").count()).toBeGreaterThanOrEqual(20);
  const firstPage = await page.locator(".h-row").count();
  await page.getByRole("button", { name: "Pokaż starsze" }).click();
  await expect.poll(() => page.locator(".h-row").count()).toBeGreaterThan(firstPage);
  await page.getByRole("group", { name: "Filtr historii" }).getByRole("button", { name: "Pytania" }).click();
  await expect(page.locator(".h-row").first()).toContainText("Pytanie");
  // iteracja 4: zmiana statusu nie ma „szczegółów” (wszystko jest w opisie); zmiana treści — „rozwiń” pokazuje różnicę
  await expect(page.locator(".h-row", { hasText: "status:" }).first().getByRole("button", { name: "rozwiń" })).toHaveCount(0);
  await page.getByRole("group", { name: "Filtr historii" }).getByRole("button", { name: "Treść" }).click();
  const detail = page.locator(".h-row", { hasText: "C-02" }).first();
  await detail.getByRole("button", { name: "rozwiń" }).click();
  await expect(detail.locator(".diff")).toBeVisible();
  await shot(page, "07-historia");
});
