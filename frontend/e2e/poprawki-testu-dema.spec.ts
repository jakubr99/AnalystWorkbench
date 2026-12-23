import { expect, test, type Page } from "@playwright/test";
import { openProjectMap, settle, ensureUser } from "./helpers";

/** Poprawki po teście eksploracyjnym dema (2026-12-15): błędy B1–B10 i usprawnienia QoL 1–13 z raportu. */

const SHOTS = process.env.AWB_SCREENSHOTS?.endsWith("poprawki-testu-dema") ? process.env.AWB_SCREENSHOTS : undefined;
const shot = async (page: Page, name: string) => {
  if (SHOTS) await page.screenshot({ path: `${SHOTS}/${name}.png` });
};
const loginAs = (page: Page, email: string) => page.addInitScript((e) => localStorage.setItem("awb.userEmail", e), email);
const nav = (page: Page) => page.getByRole("navigation", { name: "Sekcje" });
const drawerOf = (page: Page) => page.getByRole("dialog", { name: "Szczegóły artefaktu" });
const ANALYST = "analityk.a@bank.example.com";

/** Wywołanie API w imieniu użytkownika — do przygotowania danych (np. zmiany reguły). */
async function api(page: Page, email: string, method: "get" | "patch", path: string, data?: unknown) {
  const res = await page.request[method](`/api/v1${path}`, { headers: { "X-User-Email": email }, data });
  expect(res.ok(), await res.text()).toBeTruthy();
  return res.json();
}
async function artifactId(page: Page, email: string, key: string): Promise<string> {
  const me = await api(page, email, "get", "/me");
  const projects = await api(page, email, "get", `/workspaces/${me.workspaces[0].id}/projects`);
  const list = await api(page, email, "get", `/projects/${projects[0].id}/artifacts?limit=200`);
  return list.find((a: { key: string }) => a.key === key).id;
}

test("panel zajmuje pełną szerokość okna także na szerokim ekranie", async ({ page }) => {
  await page.setViewportSize({ width: 2200, height: 1000 });
  await loginAs(page, ANALYST);
  await page.goto("/");
  await settle(page);
  await expect(page.locator(".item[data-key='A-01']")).toBeVisible();
  const box = (await page.locator("main.wrap").boundingBox())!;
  expect(box.width).toBeGreaterThan(2200 - 4);
  await shot(page, "01-pelna-szerokosc");
});

test("B1: storka bez kroku jest widoczna w sekcji „Bez kroku” i w KPI", async ({ page }) => {
  await loginAs(page, ANALYST);
  await page.goto("/");
  await settle(page);
  await page.getByRole("button", { name: "+ Dodaj user story" }).click();
  const dialog = page.locator(".story-editor"); // kreator storki (iteracja 9)
  await dialog.getByLabel("Tytuł").fill("Storka bez kroku z testu");
  await dialog.getByRole("button", { name: "Zapisz" }).click();
  await drawerOf(page).getByRole("button", { name: "Zamknij" }).click();
  const section = page.locator("[data-step='bez-kroku']");
  await expect(section).toContainText("Storka bez kroku z testu");
  await expect(page.getByRole("link", { name: /Storki bez kroku/ })).toBeVisible();
  await shot(page, "02-storka-bez-kroku");
});

test("B2, QoL 8: klucz z niedozwolonymi znakami jest odrzucony w formularzu i w API", async ({ page }) => {
  await loginAs(page, ANALYST);
  await page.goto("/");
  await settle(page);
  await page.getByRole("button", { name: "+ Dodaj user story" }).click();
  const dialog = page.locator(".story-editor"); // kreator storki (iteracja 9)
  await dialog.getByLabel("Klucz").fill("r 99 / ?");
  await dialog.getByLabel("Tytuł").fill("x");
  await expect(dialog.getByText(/Klucz może zawierać tylko litery/)).toBeVisible();
  await expect(dialog.getByRole("button", { name: "Zapisz", exact: true })).toBeDisabled();
  await expect(dialog.getByText(/przedrostek storek projektu/)).toBeVisible();
  await shot(page, "03-klucz-walidacja");
  const res = await page.request.post(`/api/v1/projects/${(await api(page, ANALYST, "get", `/workspaces/${(await api(page, ANALYST, "get", "/me")).workspaces[0].id}/projects`))[0].id}/artifacts`, {
    headers: { "X-User-Email": ANALYST },
    data: { type: "rule", key: "  r 99 / ?", title: "x" },
  });
  expect(res.status()).toBe(422);
});

test("B4, QoL 10: administrator na adresie przestrzeni widzi wyjaśnienie i link do Administracji", async ({ page }) => {
  await loginAs(page, ANALYST);
  await page.goto("/");
  await settle(page);
  const me = await api(page, ANALYST, "get", "/me");
  await loginAs(page, "admin@bank.example.com");
  await page.goto(`/w/${me.workspaces[0].id}`);
  await expect(page.getByText("Administrator systemu nie ma dostępu do treści przestrzeni.")).toBeVisible();
  await expect(nav(page)).toHaveCount(0);
  await shot(page, "04-admin-bez-dostepu");
  await page.getByRole("link", { name: "Przejdź do Administracji" }).click();
  await expect(page).toHaveURL(/\/ustawienia$/);
});

test("B5, QoL 1: paski zakładek przewijają się i mają cień na krawędzi", async ({ page }) => {
  await loginAs(page, ANALYST);
  await page.goto("/");
  await settle(page);
  await page.locator(".item[data-key='A-01']").click();
  const tabs = drawerOf(page).locator(".subtabs");
  await expect(tabs).toBeVisible();
  expect(await tabs.evaluate((el) => getComputedStyle(el).backgroundImage)).toContain("gradient");
  await shot(page, "05-zakladki-szuflady");
  await page.setViewportSize({ width: 390, height: 800 });
  await drawerOf(page).getByRole("button", { name: "Zamknij" }).click();
  const main = nav(page);
  expect(await main.evaluate((el) => el.scrollWidth > el.clientWidth)).toBeTruthy();
  expect(await main.evaluate((el) => getComputedStyle(el).backgroundImage)).toContain("gradient");
  await shot(page, "06-zakladki-mobile");
});

test("B6: Zespół i Historia zachowują wybrany projekt; QoL 2: tytuły kart", async ({ page }) => {
  await loginAs(page, ANALYST);
  await page.goto("/");
  await settle(page);
  await expect(page.getByLabel("Projekt")).not.toHaveValue("");
  const project = await page.getByLabel("Projekt").inputValue();
  await nav(page).getByRole("link", { name: "Zespół" }).click();
  await expect(page).toHaveURL(/zespol$/);
  await expect(page.getByLabel("Projekt")).toHaveValue(project);
  await expect(page).toHaveTitle("Zespół — Analyst Workbench");
  await page.goto("/ustawienia");
  await expect(page.getByLabel("Przestrzeń")).not.toHaveValue("");
  await page.goto("/");
  await settle(page);
  await nav(page).getByRole("link", { name: "Historia" }).click();
  await expect(page).toHaveTitle("Historia — Analyst Workbench");
  await page.locator("body").press("Control+Home");
  await page.goto("/");
  await settle(page);
  await page.locator(".item[data-key='A-01']").click();
  await expect(page).toHaveTitle(/^A-01 · .* — .*Analyst Workbench$/);
});

test("B7, QoL 7: nieistniejąca storka w linku pokazuje komunikat w panelu; „Kopiuj link”", async ({ page, context }) => {
  await context.grantPermissions(["clipboard-read", "clipboard-write"]);
  await loginAs(page, ANALYST);
  await page.goto("/?a=00000000-0000-0000-0000-000000000000"); // przekierowanie z / zachowuje parametr
  await settle(page);
  const drawer = drawerOf(page);
  await expect(drawer.getByText("Nie można otworzyć artefaktu")).toBeVisible();
  await shot(page, "07-brak-storki-w-linku");
  await drawer.getByRole("button", { name: "Zamknij" }).click();
  await expect(drawer).toHaveCount(0);
  await page.locator(".item[data-key='A-01']").click();
  await drawerOf(page).getByRole("button", { name: "Kopiuj link" }).click();
  await expect(page.getByRole("status")).toContainText("Skopiowano link do A-01");
  expect(await page.evaluate(() => navigator.clipboard.readText())).toMatch(/\?a=[0-9a-f-]{36}/);
});

test("B8, B10: bez uprawnień 403 przed walidacją; przełącznik nie pokazuje przypadkowych kont", async ({ page }) => {
  await loginAs(page, ANALYST);
  await page.goto("/");
  await settle(page);
  const res = await page.request.post("/api/v1/workspaces", { headers: { "X-User-Email": ANALYST }, data: {} });
  expect(res.status()).toBe(403);
  // nieznany adres nie zakłada konta (ADR-32) — konto bez zespołu zakłada administrator
  expect((await page.request.get("/api/v1/me", { headers: { "X-User-Email": "ktos.przypadkowy@example.com" } })).status()).toBe(403);
  await ensureUser(page.request, "ktos.przypadkowy@example.com", "Ktoś Przypadkowy");
  const users = await (await page.request.get("/api/v1/auth/dev-users")).json();
  const byEmail = Object.fromEntries(users.map((u: { email: string; has_access: boolean }) => [u.email, u.has_access]));
  expect(byEmail["ktos.przypadkowy@example.com"]).toBe(false); // w przełączniku oznaczone „(bez dostępu)”
  expect(byEmail[ANALYST]).toBe(true);
});

test("B9, QoL 9: mapa pokazuje pojęcia bez powiązań, szuka węzła i filtruje po procesie", async ({ page }) => {
  await loginAs(page, "lider@bank.example.com");
  await page.goto("/");
  await settle(page);
  await openProjectMap(page);
  const me = await api(page, "lider@bank.example.com", "get", "/me");
  const projects = await api(page, "lider@bank.example.com", "get", `/workspaces/${me.workspaces[0].id}/projects`);
  const graph = await api(page, "lider@bank.example.com", "get", `/projects/${projects[0].id}/graph`);
  expect(graph.nodes.map((n: { key: string }) => n.key)).toContain("T-KLIENT-BANKU");
  await expect(page.locator("canvas").first()).toBeVisible();
  await page.getByLabel("Szukaj węzła").fill("zzzz-brak");
  await expect(page.getByText("Brak elementów spełniających filtry.")).toBeVisible();
  await page.getByLabel("Szukaj węzła").fill("R-01");
  await expect(page.locator("canvas").first()).toBeVisible();
  await page.getByLabel("Szukaj węzła").fill("");
  await page.locator("main").getByLabel(/tylko proces/).check();
  await expect(page.locator("canvas").first()).toBeVisible();
  await shot(page, "08-mapa-filtry");
});

test("QoL 3, 4: podgląd zmiany w banerze i zbiorcze potwierdzenie aktualności", async ({ page }) => {
  await loginAs(page, ANALYST);
  await page.goto("/");
  await settle(page);
  const ruleId = await artifactId(page, ANALYST, "R-01");
  const rule = await api(page, ANALYST, "get", `/artifacts/${ruleId}`);
  await api(page, ANALYST, "patch", `/artifacts/${ruleId}`, { title: `${rule.title} (zmiana testowa)` });
  await page.goto("/");
  await settle(page);
  await nav(page).getByRole("link", { name: /Do aktualizacji/ }).click();
  await expect(page).toHaveTitle(/^Do aktualizacji \(\d+\) — Analyst Workbench$/);
  const rows = page.locator(".pick-row");
  await expect(rows.first()).toBeVisible();
  await rows.first().locator(".item").click();
  const drawer = drawerOf(page);
  await drawer.getByRole("button", { name: "pokaż zmianę" }).first().click();
  await expect(drawer.locator(".diff-text ins").filter({ hasText: "zmiana testowa" }).first()).toBeVisible();
  await shot(page, "09-podglad-zmiany");
  await drawer.getByRole("button", { name: "Zamknij" }).click();
  const n = await rows.count();
  await page.getByRole("button", { name: "Zaznacz wszystkie" }).click();
  await page.getByRole("button", { name: /Potwierdzam aktualność zaznaczonych/ }).click();
  await expect(page.getByRole("status").filter({ hasText: `Potwierdzono aktualność: ${n}` })).toBeVisible();
  await expect(page.getByText("Wszystko aktualne")).toBeVisible();
  await shot(page, "10-zbiorcze-potwierdzenie");
});

test("QoL 5: historia zwija serie i filtruje po osobie oraz kluczu", async ({ page }) => {
  await loginAs(page, "lider@bank.example.com");
  await page.goto("/");
  await settle(page);
  // seria wpisów tej samej akcji tej samej osoby na początku historii (dane demo mogą już nie mieć jej na pierwszej stronie)
  const me = await api(page, "lider@bank.example.com", "get", "/me");
  const projects = await api(page, "lider@bank.example.com", "get", `/workspaces/${me.workspaces[0].id}/projects`);
  for (let i = 1; i <= 5; i++) {
    const res = await page.request.post(`/api/v1/projects/${projects[0].id}/artifacts`, {
      headers: { "X-User-Email": "lider@bank.example.com" },
      data: { type: "term", key: `ZZ-HIST-${i}`, title: `Pojęcie do serii ${i}` },
    });
    expect(res.ok()).toBeTruthy();
  }
  await nav(page).getByRole("link", { name: "Historia" }).click();
  await expect(page.locator(".h-row").first()).toBeVisible();
  await expect(page.locator(".h-run").first()).toBeVisible();
  await page.getByRole("button", { name: "pokaż serię" }).first().click();
  await expect(page.locator(".h-run .h-row").nth(3)).toBeVisible();
  await shot(page, "11-historia-serie");
  await page.getByLabel("Klucz lub tekst").fill("zzzz-brak");
  await expect(page.getByText("Brak zdarzeń.")).toBeVisible();
});

test("QoL 6, 11, 12: objaśnienie sugestii, dodawanie pytania z listy i skrót „Edytuj kroki”", async ({ page }) => {
  await loginAs(page, ANALYST);
  await page.goto("/");
  await settle(page);
  await nav(page).getByRole("link", { name: /Biblioteka/ }).click();
  await expect(page.getByText(/widzisz sugestie dotyczące swoich storek/)).toBeVisible();
  await nav(page).getByRole("link", { name: /^Pytania/ }).click();
  await page.getByRole("button", { name: "+ Dodaj pytanie" }).click();
  await page.getByLabel("Storka, której dotyczy pytanie").selectOption({ index: 1 });
  await page.getByLabel("Pytanie", { exact: true }).fill("Czy limit dotyczy też klientów z jednej rodziny?");
  await page.getByRole("button", { name: "Dodaj pytanie" }).click();
  await expect(page.getByText("Czy limit dotyczy też klientów z jednej rodziny?")).toBeVisible();
  await shot(page, "12-dodaj-pytanie");
  await expect(page.getByRole("link", { name: "Edytuj kroki" })).toHaveCount(0); // analityk nie prowadzi procesu

  await loginAs(page, "lider@bank.example.com");
  await page.goto("/");
  await settle(page);
  await page.getByRole("link", { name: "Edytuj kroki" }).click();
  await expect(page.getByRole("button", { name: "Ukryj kroki" })).toBeVisible();
  await shot(page, "13-edytuj-kroki");
});

test("QoL 13: walidacja klucza projektu w formularzu", async ({ page }) => {
  await loginAs(page, "admin@bank.example.com");
  await page.goto("/ustawienia");
  await page.getByRole("button", { name: "+ Nowy projekt" }).first().click();
  const form = page.getByRole("form", { name: "Nowy projekt" });
  await form.getByLabel("Klucz").fill("t");
  await form.getByLabel("Nazwa projektu").fill("Test");
  await expect(form.getByRole("button", { name: "Utwórz projekt" })).toBeDisabled();
  await form.getByLabel("Klucz").fill("TEST1");
  await expect(form.getByRole("button", { name: "Utwórz projekt" })).toBeEnabled();
  await shot(page, "15-klucz-projektu");
});
