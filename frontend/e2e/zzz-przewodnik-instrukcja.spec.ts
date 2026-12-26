import { expect, type Page, test } from "@playwright/test";
import { MEETING_NOTE, SKETCH } from "../src/guide/walkthrough";
import { settle } from "./helpers";

/**
 * Przechodzi część I przewodnika („Instrukcja krok po kroku”, `src/guide/walkthrough.ts`) tak, jak zrobi to osoba
 * oceniająca projekt. Zmiana przycisku w aplikacji ma tu wywrócić test, zanim instrukcja się zdezaktualizuje.
 * Wszystkie ćwiczenia idą na HIPO; w teście HIPO jest w symulacji, więc nie zużywa Gemini ani nie pisze do Jiry i
 * Confluence. Gdy inny scenariusz wcześniej przyjął zmianę R-H01 lub przekazał H-01, test idzie drogą z podpowiedzi `tip`.
 * Plik uruchamia się ostatni (`zzz-`), bo zmienia R-H01 i T-LTV oraz dodaje storki do danych, na których liczą inne scenariusze.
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

async function setStatus(page: Page, action: string, target: string) {
  await btn(page, action).click();
  await btn(page, `Potwierdź: ${target}`).click();
  await expect(page.getByLabel("Przepływ statusu")).toContainText(target);
}

test.use({ actionTimeout: 15_000 });
test.beforeEach(() => test.setTimeout(90_000));

test("krótka ścieżka 1–3 (HIPO): warsztat → R-H01 → H-01 → Jira", async ({ page }) => {
  await startAs(page, "Mateusz Nowak");
  const main = page.getByRole("main");
  const drawer = page.locator(".drawer");
  await expect(page.getByRole("heading", { name: "Wnioskowanie o kredyt hipoteczny" })).toBeVisible();

  // Przygotowanie: na wersji demonstracyjnej warsztat jest już wczytany i po ekstrakcji, w danych startowych — nie.
  await nav(page, "Źródła i propozycje").click();
  const projectId = /\/p\/([0-9a-f-]+)/.exec(page.url())![1];
  const read = async (path: string) =>
    (await page.request.get(`/api/v1/projects/${projectId}/${path}`, { headers: { "X-User-Email": "mateusz.nowak@bank.example.com" } })).json();
  const source = main.getByRole("link", { name: /HIPO: nieruchomość, wycena i LTV/ });
  if (!(await read("sources")).some((x: { title: string }) => x.title.startsWith("HIPO: nieruchomość, wycena i LTV"))) {
    await page.getByRole("tab", { name: "Z Teams (symulacja)" }).click();
    await page.locator(".example-list li", { hasText: "HIPO: nieruchomość, wycena i LTV" }).getByRole("button", { name: "Wczytaj" }).click();
    await btn(page, "Wyodrębnij propozycje").click();
    await expect(main).toContainText("Przebieg ustaleń", { timeout: 30_000 });
    await nav(page, "Źródła i propozycje").click();
  }

  // Ćwiczenie 1
  await source.first().click();
  await btn(page, "Jak widzi model").click();
  await expect(main).toContainText(/\[OSOBA-\d+\]/);
  await page.getByText(/^Przebieg ustaleń/).first().click();
  await nav(page, "Źródła i propozycje").click();
  await main.getByRole("link", { name: /^Propozycje/ }).click();
  await expect(main.getByRole("article").first()).toBeVisible(); // w skrzynce HIPO zawsze coś czeka (zgłoszenia z Jiry)
  const change = page.getByRole("article", { name: /Maksymalny wskaźnik LTV/ });
  const rules = await read("artifacts?limit=200");
  const rule = (Array.isArray(rules) ? rules : rules.items).find((x: { key: string }) => x.key === "R-H01");
  if (rule.current_version === 1) {
    await expect(change.locator("blockquote").first()).toBeVisible();
    await change.getByRole("button", { name: "Akceptuj", exact: true }).click();
    await expect(change).toHaveCount(0);
  } else {
    await nav(page, "Biblioteka").click();
    await page.locator(".lib-row[data-key='R-H01']").click();
    await btn(page, "Edytuj").click();
    const title = page.getByLabel("Tytuł", { exact: true });
    await title.fill((await title.inputValue()).replace(/80 ?%/, "75%"));
    await btn(page, "Zapisz").click();
    await expect(drawer).toContainText("75%");
  }

  // Ćwiczenie 2
  await page.goto(page.url().split("?")[0]);
  await nav(page, "Do aktualizacji").click();
  await main.getByRole("button", { name: /^H-01/ }).click();
  await btn(page, "pokaż zmianę").first().click();
  await btn(page, "Dostosuj do zmiany (AI)").click();
  await btn(page, "Przyjmij").first().click({ timeout: 20_000 });
  await btn(page, "Zapisz").click();
  await btn(page, "Potwierdzam aktualność").click();
  await expect(btn(page, "Potwierdzam aktualność")).toHaveCount(0);
  await btn(page, "Edytuj").click();
  await btn(page, "Scenariusze testowe (AI)").click();
  await expect(page.getByTestId("ai-result-scenarios")).toBeVisible({ timeout: 20_000 });
  await btn(page, "Anuluj").first().click();
  await expect(page).not.toHaveURL(/edycja/);
  await page.goto(page.url().split("?")[0]);
  await nav(page, "Biblioteka").click();
  await page.locator(".lib-row[data-key='R-H01']").click();
  await page.getByRole("tab", { name: /Wpływ zmiany/ }).click();
  await btn(page, "Komunikat o zmianie").click();
  await expect(btn(page, "Kopiuj komunikat")).toBeVisible();

  // Ćwiczenie 3
  await page.goto(page.url().split("?")[0]);
  await nav(page, "Proces").click();
  await page.locator(".item[data-key='H-01']").first().click();
  // ADR-36: zmiana treści z ćwiczenia 2 cofnęła zatwierdzoną storkę do weryfikacji
  // (po scenariuszu demo w tym samym przebiegu H-01 bywa już zatwierdzona albo przekazana)
  const flow = page.getByLabel("Przepływ statusu");
  await expect(flow).toContainText(/do weryfikacji|zatwierdzona|przekazana do realizacji/);
  if ((await flow.textContent())?.includes("do weryfikacji")) await setStatus(page, "Zatwierdź", "zatwierdzona");
  await btn(page, "Przekaż do Jiry").or(btn(page, "Wyślij zmiany do Jiry")).click();
  await expect(drawer).toContainText(/Jira · HIPO-\d+/, { timeout: 20_000 });
  await expect(drawer).toContainText("zsynchronizowane", { timeout: 20_000 });
  await expect(page.getByLabel("Przepływ statusu")).toContainText("przekazana do realizacji");
  await btn(page, "Zamknij").click();
  await nav(page, "Integracje").click();
  await expect(main).toContainText("Kolejka wysyłki");
  await nav(page, "Zużycie AI").click();
  await expect(page.getByRole("heading", { name: "Zużycie AI" })).toBeVisible();
  await nav(page, "Historia").click();
  await expect(main).toContainText("H-01");
});

test("instrukcja 4: przegląd HIPO", async ({ page }) => {
  await startAs(page, "Mateusz Nowak");
  await expect(page.getByRole("heading", { name: "Wnioskowanie o kredyt hipoteczny" })).toBeVisible();
  for (const view of ["Sprinty", "Linia procesu", "Kroki procesu"]) await page.getByRole("main").getByText(view, { exact: true }).first().click();
  await page.locator(".item[data-key='H-01']").first().click();
  for (const tab of [/Powiązania/, /Pytania do biznesu/, /Historia zmian/, /Wpływ zmiany/]) await page.getByRole("tab", { name: tab }).click();
});

test("instrukcja 5: od notatki do zatwierdzonej storki", async ({ page }) => {
  await startAs(page, "Mateusz Nowak");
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
  const drawer = page.locator(".drawer");
  await expect(page.getByLabel("Przepływ statusu")).toContainText("szkic");
  await expect(drawer).toContainText("Przypomnienie o brakujących dokumentach");
  await expect(drawer).not.toContainText(/[{}]/); // szkic wystarcza: nic nie zostaje do uzupełnienia
  await setStatus(page, "Do analizy", "w analizie");
  await setStatus(page, "Przekaż do weryfikacji", "do weryfikacji");
  await setStatus(page, "Zatwierdź", "zatwierdzona");
  // Podpowiedź: posprzątanie po sobie
  await setStatus(page, "Do analizy", "w analizie");
  await page.getByText("Więcej ▾").click();
  await setStatus(page, "Anuluj storkę", "anulowana");
});

test("instrukcja 6: zmiana pojęcia, od którego zależy kilka storek", async ({ page }) => {
  await startAs(page, "Mateusz Nowak");
  await nav(page, "Biblioteka").click();
  await page.locator(".lib-row[data-key='T-LTV']").click();
  await btn(page, "Edytuj").click();
  const body = page.locator(".drawer [contenteditable='true']").first();
  await body.click();
  await page.keyboard.press("Control+End");
  await page.keyboard.type(` Wartość nieruchomości pochodzi z operatu (${Date.now()}).`);
  await btn(page, "Zapisz").click();
  await expect(btn(page, "Edytuj")).toBeVisible(); // formularz zamknięty = zapisane
  await btn(page, "Zamknij").click();
  for (const key of ["H-04", "H-01"]) {
    await nav(page, "Do aktualizacji").click();
    await page.getByRole("main").getByRole("button", { name: new RegExp(`^${key}`) }).click();
    await btn(page, "pokaż zmianę").first().click();
    await btn(page, "Potwierdzam aktualność").click();
    await expect(btn(page, "Potwierdzam aktualność")).toHaveCount(0);
    await btn(page, "Zamknij").click();
  }
});

test("instrukcja 7: własna ekstrakcja z rozmowy", async ({ page }) => {
  await startAs(page, "Mateusz Nowak");
  await nav(page, "Źródła i propozycje").click();
  await page.getByRole("tab", { name: "Wklej tekst" }).click();
  await page.getByLabel("Tekst", { exact: true }).fill(MEETING_NOTE);
  await btn(page, "Dodaj źródło").click();
  await expect(page).toHaveURL(/\/zrodla\/[0-9a-f-]+/);
  await btn(page, "Jak widzi model").click();
  await expect(page.getByRole("main")).toContainText(/\[OSOBA-\d+\]/);
  await btn(page, "Wyodrębnij propozycje").click();
  await expect(page.locator(".op-result")).toContainText("zakończona", { timeout: 30_000 });
  await nav(page, "Źródła i propozycje").click();
  await page.getByRole("main").getByRole("link", { name: /^Propozycje/ }).click();
  const card = page.getByRole("article").filter({ hasText: "Klient powinien widzieć status wniosku" }).first();
  for (const name of ["Akceptuj", "Popraw i akceptuj", "Odrzuć"]) await expect(btn(page, name).first()).toBeVisible();
  await expect(card.locator("blockquote").first()).toBeVisible();
});

test("instrukcja 8: pytania do biznesu", async ({ page }) => {
  await startAs(page, "Mateusz Nowak");
  await nav(page, "Pytania").click();
  await expect(page.getByRole("heading", { name: "Pytania do biznesu" })).toBeVisible();
  await nav(page, "Proces").click();
  await page.locator(".item[data-key='H-02']").first().click();
  await page.getByRole("tab", { name: /Pytania do biznesu/ }).click();
  await btn(page, "+ Dodaj pytanie").click();
  const form = page.getByRole("form", { name: "Nowe pytanie do biznesu" });
  await form.getByLabel("Pytanie", { exact: true }).fill("Czy współkredytobiorca może mieć konto w innym banku? (instrukcja)");
  await form.getByText("Prawny", { exact: true }).click();
  await btn(page, "Dodaj pytanie").click();
  const q = page.getByRole("article", { name: /^Pytanie \d+/ }).filter({ hasText: "(instrukcja)" });
  await q.getByRole("button", { name: /dopisz odpowiedź/ }).click();
  await q.getByLabel(/Treść wpisu/).fill("Tak, potwierdza tożsamość w swoim banku.");
  await q.locator("button.pri").click();
  await expect(q).toContainText("Tak, potwierdza tożsamość w swoim banku.");
  await q.getByLabel(/^Status pytania/).selectOption({ label: "zamknięte" });
  await expect(q).toHaveClass(/q-closed/);
});

test("instrukcja 9: zmiany z Jiry i publikacja w Confluence", async ({ page }) => {
  await startAs(page, "Mateusz Nowak");
  await nav(page, "Integracje").click();
  await btn(page, "Sprawdź zmiany").first().click();
  await expect(page.getByRole("note", { name: "Wynik" })).toContainText(/Sprawdzono \d+/);
  await btn(page, "Pobierz nowe zgłoszenia").click();
  await expect(page.getByRole("note", { name: "Wynik" })).toContainText("Pobrano z Jiry");
  await page.getByRole("tab", { name: "Confluence" }).click();
  await btn(page, "Opublikuj w Confluence…").click();
  const dialog = page.getByRole("dialog", { name: "Opublikuj w Confluence" });
  await expect(dialog.getByRole("radio", { name: "Rejestr pytań do biznesu" })).toBeChecked();
  await dialog.getByRole("button", { name: "Opublikuj" }).click();
  await expect(page.locator("li[data-outbox='sent']").filter({ hasText: /pyta/i }).first()).toBeVisible({ timeout: 20_000 });
});

test("instrukcja 10: biblioteka i mapa", async ({ page }) => {
  await startAs(page, "Mateusz Nowak");
  // Przygotowanie: na wersji demonstracyjnej warunek powtarza się w dwóch storkach, w danych startowych HIPO — nie.
  const headers = { "X-User-Email": "mateusz.nowak@bank.example.com" };
  const projectId = /\/p\/([0-9a-f-]+)/.exec(page.url())![1];
  const criterion = "Współkredytobiorca potwierdza udział we wniosku w swojej bankowości elektronicznej.";
  for (const n of [1, 2]) {
    const { key } = await (await page.request.get(`/api/v1/projects/${projectId}/artifacts/next-key?type=story`, { headers })).json();
    const res = await page.request.post(`/api/v1/projects/${projectId}/artifacts`, {
      headers,
      data: { type: "story", key, title: `Udział współkredytobiorcy — wariant ${n}`, body: "Jako Wnioskodawca chcę dodać współkredytobiorcę.", attributes: { acceptance_criteria: [criterion] } },
    });
    expect(res.ok(), await res.text()).toBe(true);
  }
  await nav(page, "Biblioteka").click();
  await page.getByText(/^Kandydaci do biblioteki/).first().click();
  await btn(page, "Zaproponuj treść (AI)").first().click();
  await btn(page, "Utwórz regułę z tej treści").first().click({ timeout: 20_000 });
  await btn(page, "Anuluj").first().click();
  await page.getByRole("link", { name: "Mapa powiązań" }).click();
  await expect(page.getByRole("heading", { name: "Mapa powiązań" })).toBeVisible();
});

test("instrukcja 11: ekrany lidera", async ({ page }) => {
  await startAs(page, "Mateusz Nowak");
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

test("instrukcja 12: administracja i granice ról", async ({ page }) => {
  await startAs(page, "Administrator systemu");
  await expect(page.getByRole("heading", { name: "Administracja" })).toBeVisible();
  for (const view of ["Zespoły", "Użytkownicy", "Struktura"]) await page.getByRole("main").getByText(view, { exact: true }).first().click();
  await switchTo(page, "Mateusz Nowak");
  await page.goto("/");
  await settle(page);
  const projects = page.getByRole("combobox", { name: "Projekt" });
  await expect(projects).toContainText("HIPO");
  await expect(projects).not.toContainText("KRED");
});
