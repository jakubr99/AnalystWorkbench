import { expect, test, type Page } from "@playwright/test";
import { settle } from "./helpers";

/**
 * Iteracja 12 — sprinty z datami, termin gotowości storki i pulpit lidera (ADR-27).
 * Dane przykładowe: sprinty 4–9 z datami względem dnia uruchomienia (Sprint 6 trwa, Sprint 7 następny, termin
 * gotowości Sprintu 7 za 2 dni robocze). Scenariusz nie zamyka sprintów z danymi (inne pliki liczą storki w sprintach)
 * — zamyka nowy, pusty sprint dodany w teście.
 */

const SHOTS = process.env.AWB_SCREENSHOTS?.endsWith("iteracja-12") ? process.env.AWB_SCREENSHOTS : undefined;
const shot = async (page: Page, name: string, fullPage = false) => {
  if (SHOTS) await page.screenshot({ path: `${SHOTS}/${name}.png`, fullPage });
};
const LEAD = "lider@bank.example.com";
const ANALYST_B = "analityk.b@bank.example.com";

async function loginAs(page: Page, email: string) {
  await page.addInitScript((e) => localStorage.setItem("awb.userEmail", e), email);
}

const nav = (page: Page) => page.getByRole("navigation", { name: "Sekcje" });

test("lider: pulpit — po terminie, zbliża się termin, obłożenie, zależności", async ({ page }) => {
  await loginAs(page, LEAD);
  await page.goto("/");
  await settle(page);
  await nav(page).getByRole("link", { name: "Pulpit" }).click();
  await expect(page.getByRole("heading", { name: "Pulpit" })).toBeVisible();
  await expect(page.getByText("Widok lidera zespołu")).toBeVisible();

  // Iteracja 13 (D-02): Sprinty 4–5 zamknięte, żaden sprint nie czeka na zamknięcie; po terminie tylko B-01 i A-04.
  await expect(page.locator('[data-kpi="sprints"] strong')).toHaveText("0");
  await shot(page, "01-pulpit-lidera", true);

  await page.locator('[data-kpi="overdue"]').click();
  await expect(page.locator('[data-list="overdue"] tr[data-key]')).toHaveCount(2);
  await expect(page.locator('[data-list="overdue"] tr[data-key="B-01"]')).toBeVisible();
  await expect(page.locator('[data-list="overdue"] tr[data-key="A-04"]')).toBeVisible();

  await page.locator('[data-kpi="due_soon"]').click();
  await expect(page.locator('[data-list="due_soon"] tr[data-key="A-03"]')).toContainText("otwarte pytanie do biznesu");
  const b02 = page.locator('[data-list="due_soon"] tr[data-key="B-02"]');
  await expect(b02).toContainText("za 2 dni");
  await expect(b02).toContainText("ryzyko");
  await shot(page, "02-zbliza-sie-termin");

  // Obłożenie: Analityk B ma więcej storek w toku niż limit (2 w danych demo).
  const rowB = page.locator('[data-list="workload"] tr[data-user="Analityk B — scoring i decyzja"]');
  await expect(rowB).toContainText("ponad limit");
  await rowB.getByRole("button").click();
  await expect(page.locator('[data-list="workload"] tr[data-key="B-02"]')).toBeVisible();

  await page.locator('[data-kpi="order"]').click();
  await expect(page.locator('[data-list="order"]')).toContainText("A-04");
  await expect(page.locator('[data-list="order"]')).toContainText("zależy od storki z późniejszego sprintu (Sprint 7)");
  await shot(page, "03-zaleznosci-w-zlej-kolejnosci");

  // Rozwinięta storka otwiera panel.
  await page.locator('[data-list="order"]').getByRole("button", { name: "A-04" }).first().click();
  await expect(page.getByRole("dialog", { name: "Szczegóły artefaktu" })).toContainText("Sprint 6");
});

test("lider: sprinty projektu — kolejne sprinty, zmiana celu, zamknięcie przed końcem", async ({ page }) => {
  await loginAs(page, LEAD);
  await page.goto("/");
  await settle(page);
  await nav(page).getByRole("link", { name: "Zespół" }).click();
  await page.getByRole("tab", { name: /Sprinty/ }).click();
  const list = page.getByRole("region", { name: "Sprinty projektu" });
  await expect(list.locator('[data-sprint-row="6"]')).toContainText("trwa");
  await expect(list.locator('[data-sprint-row="4"]')).toContainText("zamknięty");
  await expect(list.locator('[data-sprint-row="5"]')).toContainText("zamknięty");
  await shot(page, "04-sprinty-projektu", true);

  await page.getByRole("button", { name: "Dodaj kolejne sprinty" }).click();
  const form = page.getByRole("form", { name: "Kolejne sprinty" });
  await form.getByLabel("Liczba sprintów").fill("2");
  await shot(page, "05-dodaj-kolejne-sprinty");
  await form.getByRole("button", { name: "Dodaj sprinty" }).click();
  await expect(list.locator('[data-sprint-row="11"]')).toContainText("planowany");

  // Cel sprintu.
  const s10 = list.locator('[data-sprint-row="10"]');
  await s10.getByRole("button", { name: "Zmień" }).click();
  await s10.getByLabel("Cel sprintu").fill("Umowa i wypłata");
  await s10.getByRole("button", { name: "Zapisz" }).click();
  await expect(s10).toContainText("Cel: Umowa i wypłata");

  // Zamknięcie pustego sprintu przed datą końca — ostrzeżenie w oknie potwierdzenia, potem stan „zamknięty”.
  const s11 = list.locator('[data-sprint-row="11"]');
  await s11.getByRole("button", { name: "Zamknij sprint" }).click();
  await expect(s11.getByRole("region", { name: "Zamknięcie: Sprint 11" })).toContainText("Wszystkie storki sprintu są gotowe");
  await s11.getByRole("button", { name: "Zatwierdź zamknięcie" }).click();
  await page.getByRole("alertdialog").getByRole("button", { name: "Zamknij sprint" }).click();
  await expect(s11).toContainText("zamknięty");
  await s11.getByRole("button", { name: "Otwórz ponownie" }).click();
  await page.getByRole("alertdialog").getByRole("button", { name: "Otwórz ponownie" }).click();
  await expect(s11).toContainText("planowany");
});

test("lider: zamknięte Sprinty 4–5 z przeniesieniem niegotowych storek widać w historii", async ({ page }) => {
  await loginAs(page, LEAD);
  await page.goto("/");
  await settle(page);
  await nav(page).getByRole("link", { name: "Zespół" }).click();
  await page.getByRole("tab", { name: /Sprinty/ }).click();
  const s4 = page.locator('[data-sprint-row="4"]');
  await expect(s4).toContainText("zamknięty");
  await expect(s4.getByRole("button", { name: "Otwórz ponownie" })).toBeVisible();
  // Okno decyzji dla niegotowych storek sprawdza test backendu (zamknięcie sprintu) i zamknięcie nowego sprintu wyżej.
  // Wpis w dzienniku sprawdzamy przez API (historia w interfejsie stronicuje i filtruje wczytane wpisy).
  const headers = { "X-User-Email": LEAD };
  const me = await (await page.request.get("/api/v1/me", { headers })).json();
  const ws = me.workspaces[0].id;
  const closed = await (await page.request.get(`/api/v1/workspaces/${ws}/audit?action=sprint.closed&limit=50`, { headers })).json();
  expect(closed.map((e: { summary: string }) => e.summary).join("\n")).toContain("Zamknięto Sprint 5");
  await shot(page, "06-zamkniecie-sprintu");
});

test("analityk: moje terminy i znaczki terminów na tablicy", async ({ page }) => {
  await loginAs(page, ANALYST_B);
  await page.goto("/");
  await settle(page);
  await expect(page.locator('.item[data-key="B-02"] .chip.due')).toHaveText("za 2 dni");
  await page.getByRole("button", { name: "Sprinty" }).click();
  await expect(page.locator('[data-sprint="6"]')).toContainText("trwa");
  await shot(page, "07-tablica-sprinty-z-terminami");

  await nav(page).getByRole("link", { name: "Pulpit" }).click();
  await expect(page.getByText("Moje terminy:")).toBeVisible();
  await expect(page.locator('[data-kpi="workload"]')).toHaveCount(0);
  await expect(page.locator('[data-list="workload"]')).toHaveCount(0);
  await page.locator('[data-kpi="due_soon"]').click();
  await expect(page.locator('[data-list="due_soon"] tr[data-key="B-02"]')).toBeVisible();
  await expect(page.locator('[data-list="due_soon"] tr[data-key^="A-"]')).toHaveCount(0);
  await shot(page, "08-moje-terminy");

  // Sprinty projektu: analityk widzi listę, ale zarządza nimi tylko lider zespołu.
  await page.goto(page.url().replace(/\/pulpit.*$/, "/zespol?widok=sprinty"));
  await settle(page);
  await expect(page.locator('[data-sprint-row="6"]')).toBeVisible();
  await expect(page.getByRole("button", { name: "Dodaj sprint", exact: true })).toHaveCount(0);
  await expect(page.getByRole("button", { name: "Zamknij sprint" })).toHaveCount(0);
  await expect(page.getByRole("form", { name: "Ustawienia planowania" })).toHaveCount(0);
});

test("storka: sprint z listy i termin ręczny w kreatorze", async ({ page }) => {
  await loginAs(page, LEAD);
  await page.goto("/");
  await settle(page);
  await page.locator(".item[data-key='C-02']").click();
  const drawer = page.getByRole("dialog", { name: "Szczegóły artefaktu" });
  await drawer.getByRole("button", { name: "Edytuj" }).click();
  const editor = page.locator(".story-editor");
  await expect(editor.locator(".due-field .hint")).toContainText("ze sprintu:");
  await editor.locator(".due-field input").fill("2030-01-15");
  await expect(editor.locator(".due-field .hint")).toHaveText("termin ręczny (ma pierwszeństwo)");
  await shot(page, "09-kreator-sprint-i-termin");
  await editor.getByRole("button", { name: "Zapisz", exact: true }).click();
  await expect(page.locator(".toast")).toContainText("Zapisano zmiany.");
  await drawer.getByRole("tab", { name: "Historia zmian" }).click();
  await expect(drawer.locator(".history")).toContainText("Termin gotowości C-02: ze sprintu → 15 stycznia 2030");
});
