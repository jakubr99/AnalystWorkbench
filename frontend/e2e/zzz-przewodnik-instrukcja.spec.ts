import { expect, type Page, test } from "@playwright/test";
import { SKETCH } from "../src/guide/walkthrough";
import { settle } from "./helpers";

/**
 * Przechodzi część I przewodnika („Instrukcja krok po kroku”, `src/guide/walkthrough.ts`) tak, jak zrobi to osoba
 * oceniająca projekt. Zmiana przycisku w aplikacji ma tu wywrócić test, zanim instrukcja się zdezaktualizuje.
 * Plik uruchamia się ostatni (`zzz-`), bo zmienia R-01 i dodaje storki do danych, na których liczą inne scenariusze.
 */

const nav = (page: Page, name: string) => page.getByRole("navigation", { name: "Sekcje" }).getByRole("link", { name });
const btn = (page: Page, name: string) => page.getByRole("button", { name, exact: true });

/** Przełączenie osoby tak jak w instrukcji: menu użytkownika, nie localStorage. */
async function switchTo(page: Page, name: string) {
  await btn(page, "Menu użytkownika").click();
  await page.getByRole("combobox", { name: /Przełącz użytkownika/ }).selectOption({ label: name });
  await expect(page.getByRole("banner")).toContainText(name);
  await page.waitForLoadState("networkidle");
}

async function startAs(page: Page, name: string) {
  await page.goto("/");
  await page.waitForLoadState("networkidle");
  await switchTo(page, name);
  await page.goto("/");
  if (name !== "Administrator systemu") await settle(page);
}

/** Wiersz R-01 na liście biblioteki (klucz bywa też w zwiniętych kandydatach). */
const openRule = (page: Page) => page.locator(".lib-row[data-key='R-01']").click();

async function setStatus(page: Page, action: string, target: string) {
  await btn(page, action).click();
  await btn(page, `Potwierdź: ${target}`).click();
  await expect(page.getByLabel("Przepływ statusu")).toContainText(target);
}

test.use({ actionTimeout: 15_000 });
test.beforeEach(() => test.setTimeout(90_000));

test("instrukcja 1: od notatki do zgłoszenia w Jirze", async ({ page }) => {
  await startAs(page, "Lider zespołu analityków");
  await expect(page.getByText("Tryb symulacji").first()).toBeVisible();
  await page.getByRole("button", { name: "+ Dodaj user story" }).or(page.getByRole("link", { name: "+ Dodaj user story" })).first().click();
  await btn(page, "Zredaguj ze szkicu").click();
  await page.getByLabel(/Szkic storki/).fill(SKETCH);
  await btn(page, "Zredaguj storkę").click();
  const accept = btn(page, "Przyjmij");
  await expect(accept.first()).toBeVisible({ timeout: 20_000 });
  while (await accept.count()) {
    const left = await accept.count();
    await accept.first().click();
    await expect(accept).toHaveCount(left - 1);
  }
  await btn(page, "Zapisz").click();
  const flow = page.getByLabel("Przepływ statusu");
  await expect(flow).toContainText("szkic");
  await expect(page.locator(".drawer")).toContainText("Potwierdzenie SMS po złożeniu wniosku");
  await expect(page.locator(".drawer")).not.toContainText("{cel}");
  await setStatus(page, "Do analizy", "w analizie");
  await setStatus(page, "Przekaż do weryfikacji", "do weryfikacji");
  await setStatus(page, "Zatwierdź", "zatwierdzona");
  await btn(page, "Przekaż do Jiry").click();
  await expect(page.locator(".drawer")).toContainText(/Jira · KRED-\d+/, { timeout: 20_000 });
  await expect(page.locator(".drawer")).toContainText("zsynchronizowane");
});

test("instrukcja 2: zmiana reguły i jej skutki", async ({ page }) => {
  await startAs(page, "Lider zespołu analityków");
  await nav(page, "Biblioteka").click();
  await openRule(page);
  await btn(page, "Edytuj").click();
  const title = page.getByLabel("Tytuł", { exact: true });
  const before = await title.inputValue();
  await title.fill(before.replace(/\d+[ \u00a0]000/, before.includes("55 000") ? "65 000" : "55 000"));
  await btn(page, "Zapisz").click();
  await expect(page.locator(".drawer")).toContainText(/(55|65) 000 zł/);
  await btn(page, "Zamknij").click();

  await nav(page, "Do aktualizacji").click();
  await expect(page.getByRole("main")).toContainText("A-04");
  await page.getByRole("main").getByRole("button", { name: /^A-04/ }).click();
  await btn(page, "pokaż zmianę").first().click();
  await btn(page, "Dostosuj do zmiany (AI)").click();
  await btn(page, "Przyjmij").first().click({ timeout: 20_000 });
  await btn(page, "Zapisz").click();
  await expect(page.locator(".drawer")).toContainText(/w ramach limitu (55|65) 000 zł/);
  await btn(page, "Potwierdzam aktualność").click();
  await expect(btn(page, "Potwierdzam aktualność")).toHaveCount(0);

  await page.goto(page.url().split("?")[0]);
  await nav(page, "Biblioteka").click();
  await openRule(page);
  await page.getByRole("tab", { name: /Wpływ zmiany/ }).click();
  await btn(page, "Komunikat o zmianie").click();
  await expect(btn(page, "Kopiuj komunikat")).toBeVisible();
});

test("instrukcja 3: od spotkania do propozycji", async ({ page }) => {
  await startAs(page, "Lider zespołu analityków");
  await nav(page, "Źródła i propozycje").click();
  await page.getByRole("tab", { name: "Z Teams (symulacja)" }).or(btn(page, "Z Teams (symulacja)")).first().click();
  await btn(page, "Wczytaj").first().click();
  await expect(page).toHaveURL(/\/zrodla\/[0-9a-f-]+/);
  await btn(page, "Jak widzi model").click();
  await expect(page.getByRole("main")).toContainText(/\[OSOBA-\d+\]/);
  await btn(page, "Wyodrębnij propozycje").click();
  await expect(page.getByRole("main")).toContainText("Przebieg ustaleń", { timeout: 30_000 });
  await nav(page, "Źródła i propozycje").click();
  await page.getByRole("main").getByRole("link", { name: /^Propozycje/ }).click();
  for (const name of ["Akceptuj", "Popraw i akceptuj", "Odrzuć"]) await expect(btn(page, name).first()).toBeVisible();
});

test("instrukcja 4 i 9: przegląd HIPO i administracja", async ({ page }) => {
  await startAs(page, "Mateusz Nowak");
  await expect(page.getByRole("heading", { name: "Wnioskowanie o kredyt hipoteczny" })).toBeVisible();
  for (const view of ["Sprinty", "Linia procesu", "Kroki procesu"]) await page.getByRole("main").getByText(view, { exact: true }).first().click();
  await page.locator(".item[data-key='H-01']").first().click();
  for (const tab of [/Powiązania/, /Pytania do biznesu/, /Historia zmian/, /Wpływ zmiany/]) await page.getByRole("tab", { name: tab }).click();
  await btn(page, "Zamknij").click();
  await nav(page, "Zużycie AI").click();
  await expect(page.getByRole("heading", { name: "Zużycie AI" })).toBeVisible();

  await switchTo(page, "Administrator systemu");
  await page.goto("/");
  await expect(page.getByRole("heading", { name: "Administracja" })).toBeVisible();
  for (const view of ["Zespoły", "Użytkownicy", "Struktura"]) await page.getByRole("main").getByText(view, { exact: true }).first().click();
});

test("instrukcja 5: pytania do biznesu", async ({ page }) => {
  await startAs(page, "Lider zespołu analityków");
  await nav(page, "Pytania").click();
  await expect(page.getByRole("heading", { name: "Pytania do biznesu" })).toBeVisible();
  await nav(page, "Proces").click();
  await page.locator(".item[data-key='B-02']").first().click();
  await page.getByRole("tab", { name: /Pytania do biznesu/ }).click();
  await btn(page, "+ Dodaj pytanie").click();
  const form = page.getByRole("form", { name: "Nowe pytanie do biznesu" });
  await form.getByLabel("Pytanie", { exact: true }).fill("Czy scoring jest liczony ponownie po zmianie kwoty? (instrukcja)");
  await form.getByText("Ryzyko", { exact: true }).click();
  await btn(page, "Dodaj pytanie").click();
  const q = page.getByRole("article", { name: /^Pytanie \d+/ }).filter({ hasText: "(instrukcja)" });
  await q.getByRole("button", { name: /dopisz odpowiedź/ }).click();
  await q.getByLabel(/Treść wpisu/).fill("Tak, przy każdej zmianie kwoty.");
  await q.locator("button.pri").click();
  await expect(q).toContainText("Tak, przy każdej zmianie kwoty.");
  await q.getByLabel(/^Status pytania/).selectOption({ label: "zamknięte" });
  await expect(q).toHaveClass(/q-closed/);
});

test("instrukcja 6: Jira i Confluence w obie strony", async ({ page }) => {
  await startAs(page, "Lider zespołu analityków");
  await nav(page, "Integracje").click();
  await btn(page, "Pobierz nowe zgłoszenia").click();
  await page.getByRole("tab", { name: "Confluence" }).click();
  await btn(page, "Opublikuj w Confluence…").click();
  const dialog = page.getByRole("dialog", { name: "Opublikuj w Confluence" });
  await dialog.getByRole("button", { name: "Opublikuj" }).click();
  await expect(page.locator("li[data-outbox='sent']").first()).toBeVisible({ timeout: 20_000 });
});

test("instrukcja 7 i 8: biblioteka, mapa i ekrany lidera", async ({ page }) => {
  await startAs(page, "Lider zespołu analityków");
  await nav(page, "Biblioteka").click();
  await page.getByText(/^Kandydaci do biblioteki/).first().click();
  await expect(btn(page, "Zaproponuj treść (AI)").first()).toBeVisible();
  await page.getByRole("link", { name: "Mapa powiązań" }).click();
  await expect(page.getByRole("heading", { name: "Mapa powiązań" })).toBeVisible();
  await nav(page, "Pulpit").click();
  await expect(page.getByRole("main")).toContainText("Zbliża się termin");
  await nav(page, "Zespół").click();
  await page.getByRole("main").getByText(/^Sprinty/).first().click();
  await expect(btn(page, "Dodaj sprint")).toBeVisible();
  await page.getByRole("main").getByText("Szablony storek", { exact: true }).click();
  await expect(btn(page, "+ Nowy szablon")).toBeVisible();
  await nav(page, "Zużycie AI").click();
  await expect(page.getByRole("heading", { name: "Zużycie AI" })).toBeVisible();
  await nav(page, "Historia").click();
  await page.getByLabel("Kto zmienił").selectOption({ label: "tylko AI" });
});
