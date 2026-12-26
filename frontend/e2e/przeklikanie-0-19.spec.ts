import { expect, test, type APIRequestContext, type Page } from "@playwright/test";
import { ensureUser, settle } from "./helpers";

/** Poprawki z przeklikania 0.19.1 (raport z 23.12.2026): błędy 2, 5, 6, 8, 11, 12, 13, 18 i drobne. */

const SHOTS = process.env.AWB_SCREENSHOTS?.endsWith("przeklikanie-0-19") ? process.env.AWB_SCREENSHOTS : undefined;
const shot = async (page: Page, name: string) => {
  if (SHOTS) await page.screenshot({ path: `${SHOTS}/${name}.png` });
};
const loginAs = (page: Page, email: string) => page.addInitScript((e) => localStorage.setItem("awb.userEmail", e), email);
const ANALYST = "analityk.a@bank.example.com";
const LEADER = "lider@bank.example.com";
const HIPO = "gracjan.dubowski@bank.example.com";

const as = (email: string) => ({ headers: { "X-User-Email": email } });

async function kred(request: APIRequestContext) {
  const me = await (await request.get("/api/v1/me", as(ANALYST))).json();
  const ws = me.workspaces[0].id as string;
  const projects = await (await request.get(`/api/v1/workspaces/${ws}/projects`, as(ANALYST))).json();
  const project = projects.find((p: { key: string }) => p.key === "KRED");
  return { ws, project: project.id as string };
}

async function story(request: APIRequestContext, key: string, status?: string) {
  const { project } = await kred(request);
  const res = await request.post(`/api/v1/projects/${project}/artifacts`, {
    ...as(ANALYST),
    data: {
      type: "story",
      key,
      title: `Storka testowa ${key}`,
      body: "<p>Jako klient chcę złożyć wniosek, aby dostać kredyt.</p>",
      attributes: { acceptance_criteria: ["Wniosek zapisuje się po kliknięciu „Wyślij”."] },
      ...(status ? { status } : {}),
    },
  });
  expect(res.status()).toBe(201);
  return res.json();
}

test("wejście bez wybranej osoby: ekran wyboru użytkownika zamiast błędu (nr 6)", async ({ page }) => {
  // Jak w oknie prywatnym na Renderze: domyślne konto nie działa (tu: adres bez konta → 403).
  await page.goto("/przewodnik");
  await page.evaluate(() => localStorage.setItem("awb.userEmail", "nie-ma-takiego@bank.example.com"));
  await page.goto("/");
  await expect(page.getByRole("heading", { name: "Wybierz użytkownika" })).toBeVisible();
  await expect(page.getByText(/Kontrybutor/)).toBeVisible();
  await shot(page, "01-wybierz-uzytkownika");
  await page.getByRole("button", { name: /Analityk A/ }).click();
  await settle(page);
  await expect(page.getByRole("navigation", { name: "Sekcje" })).toBeVisible();
});

test("zatwierdzona storka po zmianie treści wraca do weryfikacji (nr 5, ADR-36)", async ({ page, request }) => {
  const a = await story(request, "A-90", "approved");
  await loginAs(page, ANALYST);
  const { ws, project } = await kred(request);
  await page.goto(`/w/${ws}/p/${project}/storka/${a.id}/edycja`);
  await expect(page.getByText("Storka jest zatwierdzona — zmiana treści cofnie ją do weryfikacji.")).toBeVisible();
  await page.getByLabel("Kryteria akceptacji (jedno w linii)").fill("Całkiem nowe kryterium po warsztacie.");
  await shot(page, "02-zatwierdzona-ostrzezenie");
  await page.getByRole("button", { name: "Zapisz" }).click();
  await expect(page.getByRole("status").filter({ hasText: "Storka wróciła do weryfikacji" })).toBeVisible();
  const after = await (await request.get(`/api/v1/artifacts/${a.id}`, as(ANALYST))).json();
  expect(after.status).toBe("in_review");
});

test("równoległa edycja: drugi zapis dostaje ostrzeżenie zamiast cofać zmiany (nr 2, ADR-37)", async ({ page, request }) => {
  const a = await story(request, "A-91");
  await loginAs(page, ANALYST);
  const { ws, project } = await kred(request);
  await page.goto(`/w/${ws}/p/${project}/storka/${a.id}/edycja`);
  await page.getByLabel("Tytuł").fill("Mój tytuł");
  // W tym czasie ktoś inny zapisuje kryteria.
  const other = await request.patch(`/api/v1/artifacts/${a.id}`, {
    ...as(ANALYST),
    data: { base_version: 1, attributes: { acceptance_criteria: ["Kryterium kolegi."] } },
  });
  expect(other.status()).toBe(200);
  await page.getByRole("button", { name: "Zapisz" }).click();
  await expect(page.getByRole("alert").filter({ hasText: "nowszą wersję A-91" })).toBeVisible();
  await shot(page, "03-rownolegla-edycja");
  const now = await (await request.get(`/api/v1/artifacts/${a.id}`, as(ANALYST))).json();
  expect(now.attributes.acceptance_criteria).toEqual(["Kryterium kolegi."]);
  await page.getByRole("button", { name: "Nadpisz nowszą wersję" }).click();
  await page.getByRole("button", { name: "Nadpisz", exact: true }).click();
  await expect(page.getByRole("status").filter({ hasText: "Zapisano wersję 3." })).toBeVisible();
});

test("Historia szuka w całym dzienniku i może pokazać tylko ten projekt (nr 12)", async ({ page }) => {
  await loginAs(page, ANALYST);
  await page.goto("/");
  await settle(page);
  await page.getByRole("navigation", { name: "Sekcje" }).getByRole("link", { name: "Historia" }).click();
  await expect(page.getByLabel("Tylko ten projekt")).toBeChecked();
  await page.getByLabel("Klucz lub tekst").fill("C-02");
  await expect(page.getByText(/C-02/).first()).toBeVisible();
  await expect(page.getByText("Brak zdarzeń")).toHaveCount(0);
  await shot(page, "04-historia-c02");
});

test("poprzednia wersja pokazuje sformatowaną treść, nie znaczniki HTML (nr 13)", async ({ page, request }) => {
  const a = await story(request, "A-92");
  await request.patch(`/api/v1/artifacts/${a.id}`, { ...as(ANALYST), data: { title: "Tytuł po zmianie" } });
  await loginAs(page, ANALYST);
  const { ws, project } = await kred(request);
  await page.goto(`/w/${ws}/p/${project}/biblioteka?a=${a.id}`);
  const drawer = page.getByRole("dialog", { name: "Szczegóły artefaktu" });
  await drawer.getByText("Historia zmian", { exact: true }).click();
  await drawer.getByRole("button", { name: /^Wersje/ }).click();
  await drawer.getByRole("button", { name: "pokaż treść" }).first().click();
  await expect(drawer.getByText("Jako klient chcę złożyć wniosek, aby dostać kredyt.").first()).toBeVisible();
  await expect(drawer.getByText("<p>")).toHaveCount(0);
});

test("link do cudzego projektu: komunikat o braku dostępu (nr 18)", async ({ page, request }) => {
  const { ws, project } = await kred(request);
  await loginAs(page, HIPO);
  await page.goto(`/w/${ws}/p/${project}/pytania`);
  await expect(page.getByText("Nie masz dostępu do tego projektu.")).toBeVisible();
  await shot(page, "05-brak-dostepu-do-projektu");
});

test("kontrybutor nie widzi „+ Dodaj pytanie” (nr 11)", async ({ page, request }) => {
  const email = "ewa.kontrybutor@bank.example.com";
  await ensureUser(request, email, "Ewa — PO");
  const teams = await (await request.get("/api/v1/teams", as(LEADER))).json();
  const team = teams.find((t: { projects: { key: string }[] }) => t.projects.some((p) => p.key === "KRED"));
  const res = await request.put(`/api/v1/teams/${team.id}/members`, { ...as(LEADER), data: { email, role: "contributor" } });
  expect(res.ok()).toBeTruthy();
  await loginAs(page, email);
  await page.goto("/");
  await settle(page);
  await page.getByRole("navigation", { name: "Sekcje" }).getByRole("link", { name: /Pytania/ }).click();
  await expect(page.getByRole("heading", { name: "Pytania do biznesu" })).toBeVisible();
  await expect(page.getByRole("button", { name: "+ Dodaj pytanie" })).toHaveCount(0);
});

test.describe("węższe okno", () => {
  test.use({ viewport: { width: 768, height: 900 } });
  test("biblioteka pokazuje nazwy, aktywna zakładka jest widoczna (nr 8)", async ({ page }) => {
    await loginAs(page, ANALYST);
    await page.goto("/");
    await settle(page);
    await page.getByRole("navigation", { name: "Sekcje" }).getByRole("link", { name: "Biblioteka" }).click();
    const row = page.locator("button.lib-row[data-key='R-01']");
    const title = (await row.locator(".title").boundingBox())!;
    expect(title.width).toBeGreaterThan(120);
    const active = (await page.locator("nav.tabs a.active").boundingBox())!;
    expect(active.x + active.width).toBeLessThanOrEqual(768);
    await shot(page, "06-biblioteka-768");
  });
});
