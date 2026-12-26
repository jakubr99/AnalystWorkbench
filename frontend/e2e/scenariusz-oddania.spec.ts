import { expect, test, type Page } from "@playwright/test";
import { settle } from "./helpers";

/**
 * Scenariusz demo do oddania projektu (iteracja 18) — cały przepływ na HIPO w trybie symulacji:
 * warsztat z Teams → propozycje AI z cytatami → decyzje analityka (nowa storka, pytanie, zmiana reguły R-H01, pojęcie)
 * → H-01 „Do aktualizacji” → „Dostosuj do zmiany (AI)” → zapis nowej wersji → przekazanie do Jiry → komunikat o zmianie.
 * Zrzuty (AWB_SCREENSHOTS=…/oddanie) trafiają do dokumentu i konspektu prezentacji.
 */

const SHOTS = process.env.AWB_SCREENSHOTS?.endsWith("oddanie") ? process.env.AWB_SCREENSHOTS : undefined;
const shot = async (page: Page, name: string, fullPage = false) => {
  if (SHOTS) await page.screenshot({ path: `${SHOTS}/${name}.png`, fullPage });
};

const MATEUSZ = "mateusz.nowak@bank.example.com"; // lider HIPO — ta sama rola w danych startowych i na wersji demonstracyjnej

async function loginAs(page: Page, email: string) {
  await page.addInitScript((e) => {
    if (!sessionStorage.getItem("awb.e2e")) {
      localStorage.setItem("awb.userEmail", e);
      sessionStorage.setItem("awb.e2e", "1");
    }
  }, email);
}

async function hipo(page: Page) {
  const headers = { "X-User-Email": MATEUSZ };
  const me = await (await page.request.get("/api/v1/me", { headers })).json();
  const ws = me.workspaces[0].id as string;
  const projects = await (await page.request.get(`/api/v1/workspaces/${ws}/projects`, { headers })).json();
  const project = projects.find((p: { key: string }) => p.key === "HIPO");
  return { base: `/w/${ws}/p/${project.id}` };
}

const card = (page: Page, title: string) => page.getByRole("article", { name: new RegExp(title) });
const drawer = (page: Page) => page.getByRole("dialog", { name: "Szczegóły artefaktu" });

test("scenariusz demo: warsztat HIPO → propozycje → Dostosuj do zmiany → Jira → komunikat o zmianie", async ({ page }) => {
  test.setTimeout(120_000);
  await page.setViewportSize({ width: 1600, height: 1000 });
  await loginAs(page, MATEUSZ);
  const h = await hipo(page);

  // 1. Źródło: nagranie warsztatu z Teams (symulacja)
  await page.goto(`${h.base}/zrodla`);
  await page.getByRole("tab", { name: "Z Teams (symulacja)" }).click();
  const example = page.locator(".example-list li", { hasText: "HIPO: nieruchomość, wycena i LTV" });
  await shot(page, "01-zrodla-teams");
  await example.getByRole("button", { name: "Wczytaj" }).click();
  await expect(page).toHaveURL(/\/zrodla\/[0-9a-f-]+$/);
  await expect(page.locator(".fragments li")).toHaveCount(19);

  // 2. Ekstrakcja: pięć propozycji z cytatami
  await page.getByRole("button", { name: "Wyodrębnij propozycje" }).click();
  const result = page.locator(".op-result");
  await expect(result).toContainText("Ekstrakcja ze źródła: zakończona", { timeout: 20_000 });
  await expect(result).toContainText("5 propozycji");
  await shot(page, "02-wynik-ekstrakcji");

  // 3. Skrzynka: decyzje analityka
  await page.goto(`${h.base}/propozycje?pochodzenie=ai`);
  const story = card(page, "Zamówienie wyceny nieruchomości online");
  await expect(story.locator("blockquote").first()).toBeVisible();
  await shot(page, "03-skrzynka-propozycji");
  await expect(story.getByRole("combobox", { name: /Krok procesu/ }).locator("option:checked")).toContainText("S4");
  await story.getByRole("button", { name: "Akceptuj", exact: true }).click();
  await expect(page.getByRole("status").first()).toContainText(/Zaakceptowano: H-\d+\./);
  for (const title of ["Kto płaci za drugą wycenę", "Maksymalny wskaźnik LTV", "Operat szacunkowy", "Dane nieruchomości"]) {
    await card(page, title).getByRole("button", { name: "Akceptuj", exact: true }).click();
    await expect(card(page, title)).toHaveCount(0);
  }

  // 4. Zmiana reguły R-H01 → H-01 „Do aktualizacji” → „Dostosuj do zmiany (AI)”
  await page.goto(h.base);
  await settle(page);
  await page.locator(".item[data-key='H-01']").first().click();
  const banner = drawer(page).locator(".notice", { hasText: "Do aktualizacji." });
  await expect(banner).toContainText("R-H01");
  await shot(page, "04-h01-do-aktualizacji");
  await banner.getByRole("button", { name: "Dostosuj do zmiany (AI)" }).click();
  const result2 = page.getByRole("region", { name: "Pomoc AI" }).getByTestId("ai-result-rule_update");
  const change = result2.getByTestId("ai-change").first();
  await expect(change).toContainText("80%");
  await change.getByRole("button", { name: "Przyjmij" }).click();
  await shot(page, "05-dostosuj-do-zmiany");
  await page.getByRole("button", { name: "Zapisz", exact: true }).click();
  await expect(page).not.toHaveURL(/edycja/);
  await drawer(page).getByRole("button", { name: "Potwierdzam aktualność" }).click();
  await expect(drawer(page).getByRole("button", { name: "Potwierdzam aktualność" })).toHaveCount(0);

  // 5. Przekazanie H-01 do Jiry (kolejka wysyłki, symulacja)
  await page.goto(h.base);
  await settle(page);
  await page.locator(".item[data-key='H-01']").first().click();
  // ADR-36: zmiana treści zatwierdzonej storki cofnęła ją do weryfikacji — zatwierdzenie trzeba powtórzyć
  await expect(page.getByLabel("Przepływ statusu")).toContainText("do weryfikacji");
  await drawer(page).getByRole("button", { name: "Zatwierdź" }).click();
  await drawer(page).getByRole("button", { name: "Potwierdź: zatwierdzona" }).click();
  await drawer(page).getByRole("button", { name: "Przekaż do Jiry" }).click();
  await expect(page.getByText("Zlecono przekazanie H-01 do Jiry")).toBeVisible();
  await shot(page, "06-przekazanie-do-jiry");

  // 6. Komunikat o zmianie R-H01 dla zespołu (sam skrypt, bez wysyłki)
  await page.goto(`${h.base}/biblioteka`);
  await settle(page);
  await page.locator(".lib-row[data-key='R-H01']").click();
  await drawer(page).getByRole("tab", { name: "Wpływ zmiany" }).click();
  await drawer(page).getByRole("button", { name: "Komunikat o zmianie" }).click();
  const notice = drawer(page).getByTestId("change-notice");
  await expect(notice.getByLabel("Treść komunikatu o zmianie")).toHaveValue(/Jest: Maksymalny wskaźnik LTV wynosi 80%/);
  await shot(page, "07-komunikat-o-zmianie");
});

/**
 * Obrazy przewodnika (`frontend/src/guide/img/*.jpg`) — generowane z aktualnej aplikacji na danych HIPO (podpowiedzi i ocena AI: KRED) po scenariuszu
 * powyżej (iteracja 18). Uruchamiane tylko na żądanie: `AWB_GUIDE_IMG=1 npx playwright test e2e/scenariusz-oddania.spec.ts`.
 * Każdy obraz pokazuje to, co opisuje moduł o tym samym id w `src/guide/content.ts`.
 */
const GUIDE_IMG = process.env.AWB_GUIDE_IMG ? new URL("../src/guide/img/", import.meta.url).pathname : undefined;

test("obrazy przewodnika z aktualnej aplikacji (HIPO)", async ({ browser }) => {
  test.skip(!GUIDE_IMG, "tylko na żądanie (AWB_GUIDE_IMG=1)");
  test.setTimeout(240_000);
  const open = async (email: string) => {
    const ctx = await browser.newContext({ viewport: { width: 1600, height: 1000 }, deviceScaleFactor: 1, locale: "pl-PL" });
    await ctx.addInitScript((e) => localStorage.setItem("awb.userEmail", e), email);
    return ctx.newPage();
  };
  const save = async (target: Page | ReturnType<Page["locator"]>, name: string) => {
    await (target as Page).screenshot({ path: `${GUIDE_IMG}${name}.jpg`, type: "jpeg", quality: 78 });
  };
  const g = await open(MATEUSZ);
  const h = await hipo(g);
  const headers = { "X-User-Email": MATEUSZ };
  const arts = await (await g.request.get(`/api/v1/projects/${h.base.split("/p/")[1]}/artifacts?limit=200`, { headers })).json();
  const items = (Array.isArray(arts) ? arts : arts.items) as { id: string; key: string; title: string }[];
  const byKey = (k: string) => items.find((a) => a.key === k)!;

  // Zmiana pojęcia T-LTV (lider) — H-01 i H-04 trafiają do „Do aktualizacji”, żeby ekran aktualności miał treść.
  await g.request.patch(`/api/v1/artifacts/${byKey("T-LTV").id}`, {
    headers,
    data: {
      body: "Stosunek kwoty kredytu do wartości nieruchomości z operatu szacunkowego, w procentach.",
      change_note: "Doprecyzowanie: wartość nieruchomości z operatu szacunkowego (warsztat 18.12).",
    },
  });

  // Dwa sprinty projektu (lider) i storki w sprintach — pulpit lidera i widok „Sprinty” mają treść.
  const day = (d: number) => new Date(Date.now() + d * 86_400_000).toISOString().slice(0, 10);
  const projectId = h.base.split("/p/")[1];
  const sprints: string[] = [];
  for (const [from, to, goal] of [
    [-4, 9, "Wniosek, dochody i nieruchomość"],
    [10, 23, "Zgody, przyjęcie wniosku i umowa"],
  ] as const) {
    const r = await g.request.post(`/api/v1/projects/${projectId}/sprints`, { headers, data: { starts_on: day(from), ends_on: day(to), goal } });
    sprints.push((await r.json()).id);
  }
  for (const [k, i] of [["H-01", 0], ["H-02", 0], ["H-03", 0], ["H-04", 0], ["H-05", 1], ["H-06", 1], ["H-07", 1]] as const) {
    await g.request.patch(`/api/v1/artifacts/${byKey(k).id}`, { headers, data: { sprint_id: sprints[i] } });
  }

  // Tablica procesu
  await g.goto(h.base);
  await settle(g);
  await save(g, "tablica");

  // Panel storki z powiązaniami
  await g.locator(".item[data-key='H-01']").first().click();
  await expect(drawer(g)).toContainText(/Jira · HIPO-\d+/);
  await settle(g);
  await save(g, "panel");

  // Kreator storki, podpowiedzi i pomoc AI (H-04)
  await g.goto(`${h.base}/storka/${byKey("H-04").id}/edycja`);
  await settle(g);
  await save(g, "kreator");
  const ai = g.getByRole("region", { name: "Pomoc AI" });
  const idle = () => expect(ai).not.toContainText("Model pracuje", { timeout: 30_000 });
  await ai.getByRole("button", { name: "Zaproponuj pytania (AI)" }).click();
  await expect(ai.getByTestId("ai-result-questions")).toBeVisible({ timeout: 20_000 });
  await idle();
  await ai.getByRole("button", { name: "Scenariusze testowe (AI)" }).click();
  await expect(ai.getByRole("button", { name: "Pobierz .md" })).toBeVisible({ timeout: 20_000 });
  await idle();
  await ai.getByTestId("ai-result-questions").scrollIntoViewIfNeeded();
  await save(g, "operacje-ai");

  // Do aktualizacji
  await g.goto(`${h.base}/aktualizacja`);
  await settle(g);
  await save(g, "aktualnosc");

  // Pytania, źródło po ekstrakcji, skrzynka (zgłoszenia z Jiry bez kroku), integracje, historia
  await g.goto(`${h.base}/pytania`);
  await settle(g);
  await save(g, "pytania");
  await g.goto(`${h.base}/zrodla`);
  await settle(g);
  await g.getByRole("link", { name: /HIPO: nieruchomość, wycena i LTV/ }).first().click();
  await expect(g.locator(".fragments li").first()).toBeVisible();
  await settle(g);
  await g.getByText(/^Przebieg ustaleń/).click();
  await expect(g.getByRole("main")).not.toContainText("Ładowanie");
  await save(g, "zrodla");
  await g.goto(`${h.base}/propozycje`);
  await settle(g);
  await save(g, "propozycje");
  await g.goto(`${h.base}/integracje`);
  await settle(g);
  await save(g, "integracje");
  await g.goto(`${h.base}/historia`);
  await settle(g);
  await save(g, "historia");

  // Pochodzenie: storka z warsztatu
  await g.goto(h.base);
  await settle(g);
  await g.locator(".item", { hasText: "Zamówienie wyceny nieruchomości online" }).first().click();
  await expect(drawer(g)).toContainText("Pochodzenie");
  await save(g, "pochodzenie");

  // Lider zespołu: biblioteka, mapa, komunikat o zmianie, pulpit, zespół, szablony, zużycie AI
  const m = await open(MATEUSZ);
  await m.goto(`${h.base}/biblioteka`);
  await settle(m);
  await save(m, "biblioteka");
  await m.locator(".lib-row[data-key='T-LTV']").click();
  await drawer(m).getByRole("tab", { name: "Wpływ zmiany" }).click();
  await drawer(m).getByRole("button", { name: "Komunikat o zmianie" }).click();
  await expect(drawer(m).getByTestId("change-notice").getByLabel("Treść komunikatu o zmianie")).toHaveValue(/Opis zmiany/);
  await drawer(m).getByTestId("change-notice").scrollIntoViewIfNeeded();
  await save(m, "komunikat");
  await m.goto(`${h.base}/mapa`);
  await settle(m);
  await m.waitForTimeout(800);
  await m.getByRole("button", { name: "Dopasuj widok" }).evaluate((el) => el.scrollIntoView({ block: "start" }));
  await m.mouse.wheel(0, -160);
  await m.waitForTimeout(400);
  await save(m, "mapa");
  await m.goto(`${h.base}/pulpit`);
  await settle(m);
  await save(m, "planowanie");
  await m.goto(`${h.base}/zespol`);
  await settle(m);
  await save(m, "zespol");
  await m.goto(`${h.base}/zespol?widok=sprinty`);
  await settle(m);
  await save(m, "sprinty");
  await m.goto(`${h.base}/zespol?widok=szablony`);
  await settle(m);
  await save(m, "szablony");
  await m.goto(`${h.base}/zuzycie-ai`);
  await settle(m);
  await save(m, "zuzycie-ai");

  // Podpowiedzi i ocena AI na storce z uwagami (KRED, A-01): słowa niejednoznaczne, różne wartości, propozycje poprawek
  const k = await open("lider@bank.example.com");
  await k.goto("/");
  await settle(k);
  await k.locator(".item[data-key='A-01']").first().click();
  await drawer(k).getByRole("button", { name: "Edytuj", exact: true }).click();
  await settle(k);
  const hints = k.getByRole("heading", { name: "Gotowość" });
  await hints.evaluate((el) => el.scrollIntoView({ block: "start" }));
  await k.mouse.wheel(0, -190);
  await k.waitForTimeout(400);
  await save(k, "podpowiedzi");
  const kai = k.getByRole("region", { name: "Pomoc AI" });
  await kai.getByRole("button", { name: "Oceń storkę (AI)" }).click();
  await expect(kai.getByTestId("ai-result-quality")).toBeVisible({ timeout: 20_000 });
  await expect(kai).not.toContainText("Model pracuje", { timeout: 30_000 });
  await kai.getByTestId("ai-result-quality").evaluate((el) => el.scrollIntoView({ block: "start" }));
  await k.mouse.wheel(0, -190);
  await k.waitForTimeout(400);
  await save(k, "pomoc-ai");

  // Administrator: struktura i konta
  const a = await open("admin@bank.example.com");
  await a.goto("/ustawienia");
  await settle(a);
  await a.getByRole("treeitem", { name: /HIPO/ }).first().click().catch(() => undefined);
  await settle(a);
  await save(a, "admin");
});
