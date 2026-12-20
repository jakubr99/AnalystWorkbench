import { expect, test, type Page } from "@playwright/test";
import { openProjectMap, settle } from "./helpers";

/** Iteracja 4 — odpowiedź na przegląd iteracji 3 (uwagi 27–34 w docs/iteracje.md). */

const SHOTS = process.env.AWB_SCREENSHOTS?.endsWith("iteracja-4") ? process.env.AWB_SCREENSHOTS : undefined;
const shot = async (page: Page, name: string) => {
  if (SHOTS) await page.screenshot({ path: `${SHOTS}/${name}.png` });
};

async function loginAs(page: Page, email: string) {
  await page.addInitScript((e) => localStorage.setItem("awb.userEmail", e), email);
}

const nav = (page: Page) => page.getByRole("navigation", { name: "Sekcje" });

test("rozdzielone dodawanie: storka na procesie, element biblioteki z powiązaniem ze storkami (uwagi 27–28)", async ({ page }) => {
  await loginAs(page, "lider@bank.example.com");
  await page.goto("/");
  await settle(page);
  await page.getByRole("button", { name: "+ Dodaj user story" }).click();
  const storyDialog = page.locator(".story-editor"); // kreator storki — osobna strona (iteracja 9)
  await expect(storyDialog.getByRole("heading", { name: "Nowa user story" })).toBeVisible();
  await expect(storyDialog.getByLabel("Typ")).toHaveCount(0); // z procesu tworzy się tylko storkę
  await storyDialog.getByRole("button", { name: "Anuluj" }).click();

  await nav(page).getByRole("link", { name: /Biblioteka/ }).click();
  await page.getByRole("button", { name: "+ Dodaj element biblioteki" }).click();
  const dialog = page.getByRole("dialog", { name: "Nowy artefakt" });
  await expect(dialog.getByLabel("Typ").locator("option[value='story']")).toHaveCount(0);
  await dialog.getByLabel("Typ").selectOption("nfr");
  await dialog.getByLabel("Klucz").fill("NFR-10");
  await dialog.getByLabel("Tytuł").fill("Dostępność usług wniosku online 99,5% w miesiącu");
  await dialog.getByLabel("Szukaj storki").fill("A-0");
  await dialog.getByRole("checkbox", { name: /A-01/ }).check();
  await dialog.getByRole("checkbox", { name: /A-02/ }).check();
  await expect(dialog.locator("legend")).toContainText("wybrano 2");
  await shot(page, "01-nowy-element-z-powiazaniem");
  await dialog.getByRole("button", { name: "Utwórz" }).click();

  const drawer = page.getByRole("dialog", { name: "Szczegóły artefaktu" });
  await expect(drawer.getByRole("heading", { name: /NFR-10/ })).toBeVisible();
  await expect(drawer.getByRole("tab", { name: /Powiązania/ })).toContainText("2");
  await expect(drawer).toContainText("A-01");
  await expect(drawer).toContainText("A-02");
});

test("kandydaci do biblioteki: powtórzony warunek i rozbieżna wartość reguły (uwaga 34)", async ({ page }) => {
  await loginAs(page, "lider@bank.example.com");
  await page.goto("/");
  await settle(page);
  await nav(page).getByRole("link", { name: /Biblioteka/ }).click();
  await page.locator("details.reuse > summary").click(); // kandydaci domyślnie zwinięci (przegląd 0.12.0, uwaga 10)
  const repeated = page.getByRole("article", { name: "Powtarzający się warunek" });
  await expect(repeated).toContainText("Numer PESEL jest walidowany");
  await expect(repeated).toContainText("A-02");
  await expect(repeated).toContainText("B-01");
  const match = page.getByRole("article", { name: "Podobne do R-01" });
  await expect(match).toContainText("B-03");
  await expect(match).toContainText("Różne wartości");
  await shot(page, "02-kandydaci-do-biblioteki");

  await repeated.getByRole("button", { name: "Utwórz regułę i powiąż ze storkami" }).click();
  const dialog = page.getByRole("dialog", { name: "Nowy artefakt" });
  await expect(dialog.getByLabel("Tytuł")).toHaveValue("Numer PESEL jest walidowany (11 cyfr, suma kontrolna).");
  await expect(dialog.locator("legend")).toContainText("wybrano 2");
  await dialog.getByLabel("Klucz").fill("R-PESEL");
  await dialog.getByRole("button", { name: "Utwórz" }).click();
  await expect(page.getByRole("dialog", { name: "Szczegóły artefaktu" }).getByRole("heading", { name: /R-PESEL/ })).toBeVisible();
  await page.getByRole("dialog", { name: "Szczegóły artefaktu" }).getByRole("button", { name: "Zamknij" }).click();
  await expect(page.getByRole("article", { name: "Powtarzający się warunek" })).toHaveCount(0);
});

test("pytania: filtr statusu bez podwójnego podświetlenia, adresaci z listy (uwagi 30–31)", async ({ page }) => {
  await loginAs(page, "lider@bank.example.com");
  await page.goto("/");
  await settle(page);
  await nav(page).getByRole("link", { name: /^Pytania/ }).click();
  const statusFilter = page.getByRole("group", { name: "Status pytania" });
  await statusFilter.getByRole("button", { name: /^otwarte/ }).click();
  await expect(statusFilter.getByRole("button", { name: /^otwarte/ })).toHaveAttribute("aria-pressed", "true");
  await expect(statusFilter.getByRole("button", { name: /^Niezamknięte/ })).toHaveAttribute("aria-pressed", "false");
  const openCount = await page.locator(".qrow[data-story]").count();
  await statusFilter.getByRole("button", { name: /^Niezamknięte/ }).click();
  await expect.poll(() => page.locator(".qrow[data-story]").count()).toBeGreaterThan(openCount);

  const addressees = page.getByRole("group", { name: "Filtr adresatów" });
  await addressees.getByRole("button", { name: /^Ryzyko/ }).click();
  await addressees.getByRole("button", { name: /^Prawny/ }).click();
  await expect(page.locator(".qrow[data-story='B-02']").first()).toBeVisible();
  await expect(page.locator(".qrow[data-story='C-01']").first()).toBeVisible();
  await expect(page.locator(".qrow[data-story='A-01']")).toHaveCount(0);
  await expect(page.locator("section[data-addressee]")).toHaveCount(0); // bez grupowania
  await shot(page, "03-pytania-adresaci");

  // zmiana adresatów istniejącego pytania w storce
  await page.locator(".qrow[data-story='C-01']").first().click();
  const drawer = page.getByRole("dialog", { name: "Szczegóły artefaktu" });
  await drawer.getByRole("tab", { name: /Pytania do biznesu/ }).click();
  const q2 = drawer.getByRole("article", { name: "Pytanie 2" });
  await q2.getByRole("button", { name: /^adresat:/ }).click();
  await q2.getByRole("group", { name: "Adresaci pytania 2" }).getByRole("button", { name: "IT/Architektura" }).click();
  await expect(q2.getByRole("button", { name: /^adresat:/ })).toContainText("IT/Architektura");
});

test("mapa powiązań: w storce i dla całego projektu (uwaga 33)", async ({ page }) => {
  await loginAs(page, "lider@bank.example.com");
  await page.goto("/");
  await settle(page);
  await page.locator(".item[data-key='B-03']").click();
  const drawer = page.getByRole("dialog", { name: "Szczegóły artefaktu" });
  await drawer.getByRole("button", { name: "Mapa", exact: true }).click();
  const canvas = drawer.locator(".graph-canvas");
  await expect(canvas.locator("canvas").first()).toBeVisible();
  const near = Number(await canvas.getAttribute("data-nodes"));
  expect(near).toBeGreaterThan(3);
  await drawer.getByRole("group", { name: "Zasięg mapy" }).getByRole("button", { name: "1 krok" }).click();
  await expect.poll(async () => Number(await canvas.getAttribute("data-nodes"))).toBeLessThan(near);
  await drawer.getByRole("group", { name: "Zasięg mapy" }).getByRole("button", { name: "2 kroki" }).click();
  await page.waitForTimeout(300);
  await shot(page, "04-mapa-w-storce");
  // lista elementów mapy (dla czytników ekranu) — przejście do powiązanej reguły
  await drawer.getByRole("list", { name: "Elementy na mapie" }).getByRole("button", { name: /^R-02/ }).focus();
  await page.keyboard.press("Enter");
  await expect(drawer.getByRole("heading", { name: /R-02/ })).toBeVisible();
  await drawer.getByRole("button", { name: "Zamknij" }).click();

  await openProjectMap(page);
  await expect(page.getByRole("heading", { name: "Mapa powiązań" })).toBeVisible();
  const projectCanvas = page.locator(".graph-canvas");
  await expect(projectCanvas.locator("canvas").first()).toBeVisible();
  const all = Number(await projectCanvas.getAttribute("data-nodes"));
  await page.waitForTimeout(300);
  await shot(page, "05-mapa-projektu");
  await page.getByRole("group", { name: "Typy na mapie" }).getByRole("button", { name: "Reguły" }).click();
  await expect.poll(async () => Number(await projectCanvas.getAttribute("data-nodes"))).toBeLessThan(all);
});

test("historia: „rozwiń” pokazuje pełny wpis i różnicę treści (uwaga 29)", async ({ page }) => {
  await loginAs(page, "lider@bank.example.com");
  await page.goto("/");
  await settle(page);
  // Test nie zależy od innych plików (podział na części w CI się zmienia): sam wprowadza zmianę treści C-02.
  const headers = { "X-User-Email": "lider@bank.example.com" };
  const me = await (await page.request.get("/api/v1/me", { headers })).json();
  const projects = await (await page.request.get(`/api/v1/workspaces/${me.workspaces[0].id}/projects`, { headers })).json();
  const stories = await (await page.request.get(`/api/v1/projects/${projects[0].id}/artifacts?type=story`, { headers })).json();
  const c02 = stories.find((a: { key: string }) => a.key === "C-02");
  const res = await page.request.patch(`/api/v1/artifacts/${c02.id}`, { headers, data: { body: `${c02.body ?? ""}<p>Zmiana testowa treści.</p>` } });
  expect(res.ok()).toBeTruthy();
  await nav(page).getByRole("link", { name: "Historia" }).click();
  await page.getByRole("group", { name: "Filtr historii" }).getByRole("button", { name: "Treść" }).click();
  // Wpis o C-02 z różnicą treści może leżeć poza pierwszą stroną (kolejność plików w CI zmienia liczbę wpisów).
  const row = page.locator(".h-row", { hasText: "C-02" }).filter({ has: page.getByRole("button", { name: /^(rozwiń|zwiń)$/ }) }).first();
  for (let i = 0; i < 8 && (await row.count()) === 0; i++) {
    const more = page.getByRole("button", { name: "Pokaż starsze" });
    if (!(await more.isVisible())) break;
    await more.click();
    await page.waitForLoadState("networkidle");
  }
  await row.getByRole("button", { name: "rozwiń" }).click();
  await expect(row.locator(".diff")).toBeVisible();
  await expect(row.getByRole("button", { name: "zwiń" })).toBeVisible();
  await shot(page, "06-historia-rozwin");
});
