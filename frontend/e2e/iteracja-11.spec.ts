import { expect, test, type Page, type Route } from "@playwright/test";
import { settle } from "./helpers";

/**
 * Iteracja 11 — routing modeli, zapasowy dostawca i panel „Zużycie AI” (ADR-26), w trybie symulacji.
 * Zapasowy dostawca w e2e to symulacja z modelem „mistral-small-latest” (playwright.config.ts). Wyczerpany limit
 * podstawiamy w odpowiedzi licznika, jak w iteracji 10 — serwer i tak przyjmuje zgodę na zapasowego dostawcę.
 */

const SHOTS = process.env.AWB_SCREENSHOTS?.endsWith("iteracja-11") ? process.env.AWB_SCREENSHOTS : undefined;
const shot = async (page: Page, name: string, fullPage = false) => {
  if (SHOTS) await page.screenshot({ path: `${SHOTS}/${name}.png`, fullPage });
};
const ANALYST = "analityk.a@bank.example.com";
const LEAD = "lider@bank.example.com";

async function loginAs(page: Page, email: string) {
  await page.addInitScript((e) => localStorage.setItem("awb.userEmail", e), email);
}

const ai = (page: Page) => page.getByRole("region", { name: "Pomoc AI" });
const drawer = (page: Page) => page.getByRole("dialog", { name: "Szczegóły artefaktu" });
const nav = (page: Page) => page.getByRole("navigation", { name: "Sekcje" });

async function editStory(page: Page, key: string) {
  await page.goto("/");
  await settle(page);
  await page.locator(`.item[data-key='${key}']`).click();
  await drawer(page).getByRole("button", { name: "Edytuj" }).click();
  await expect(page.getByRole("heading", { name: `Edycja storki ${key}` })).toBeVisible();
}

/** Licznik z wyczerpanym limitem jednego modelu: blokuje podane rodzaje operacji, zapasowy dostawca wolny. */
async function blockModel(page: Page, kinds: string[]) {
  await page.route("**/api/v1/ai/usage/today*", async (route: Route) => {
    const real = await (await route.fetch()).json();
    const routes = real.routes.map((r: { kind: string }) =>
      kinds.includes(r.kind) ? { ...r, model: "gemini-flash", used: 20, limit: 20, blocked: true } : r,
    );
    await route.fulfill({ json: { ...real, routes, by_model: [{ model: "gemini-flash", provider_slot: "primary", used: 20, limit: 20, remaining: 0, blocked: true }] } });
  });
}

test("akcje asystenta pokazują model i poziom; po limicie modelu — zapasowy dostawca za zgodą analityka", async ({ page }) => {
  await loginAs(page, ANALYST);
  await page.setViewportSize({ width: 1600, height: 1100 });
  await editStory(page, "A-03");
  const panel = ai(page);
  // Przy przyciskach widać trasę: kryteria — poziom średni, szkic — poziom mały.
  await expect(panel.locator(".ai-action", { hasText: "Uzupełnij kryteria" })).toContainText("poziom średni");
  await expect(panel.locator(".ai-action", { hasText: "Zredaguj ze szkicu" })).toContainText("poziom mały");
  await panel.getByRole("button", { name: "Uzupełnij kryteria" }).click();
  const crit = panel.getByTestId("ai-result-criteria");
  await expect(crit.getByTestId("model-chip")).toContainText("poziom średni");
  await shot(page, "01-model-przy-akcji");
  await page.getByRole("button", { name: "Anuluj" }).click();

  await blockModel(page, ["story_quality", "story_criteria", "extract_from_source"]);
  await editStory(page, "A-04");
  await expect(panel.getByRole("alert")).toContainText("Limit modelu gemini-flash na dziś wyczerpany");
  await expect(panel.getByRole("button", { name: "Uzupełnij kryteria" })).toBeDisabled();
  await expect(panel.getByRole("button", { name: "Zredaguj ze szkicu" })).toBeEnabled();
  const offer = panel.locator(".ai-action", { hasText: "Uzupełnij kryteria" }).getByRole("button", { name: "Użyj zapasowego dostawcy (Mistral, UE)" });
  await offer.click();
  const dialog = page.getByRole("alertdialog");
  await expect(dialog).toContainText("Użyć zapasowego dostawcy (Mistral, UE)?");
  await expect(dialog).toContainText("Treść trafi do innej firmy niż zwykle");
  await shot(page, "02-zgoda-na-zapasowego-dostawce");
  await dialog.getByRole("button", { name: "Użyj zapasowego" }).click();
  const result = panel.getByTestId("ai-result-criteria");
  await expect(result.getByTestId("model-chip")).toContainText("mistral-small-latest");
  await expect(result.getByTestId("model-chip")).toContainText("zapasowy dostawca");
  await expect(result.getByTestId("ai-change").first()).toBeVisible();
  await shot(page, "03-wynik-u-zapasowego-dostawcy");
  await page.getByRole("button", { name: "Anuluj" }).click();
});

test("ekstrakcja po wyczerpaniu limitu modelu: propozycja zapasowego dostawcy zamiast blokady", async ({ page }) => {
  await loginAs(page, ANALYST);
  const headers = { "X-User-Email": ANALYST };
  const me = await (await page.request.get("/api/v1/me", { headers })).json();
  const ws = me.workspaces[0].id as string;
  const projects = await (await page.request.get(`/api/v1/workspaces/${ws}/projects`, { headers })).json();
  const project = projects.find((p: { key: string }) => p.key === "KRED").id as string;
  const created = await page.request.post(`/api/v1/projects/${project}/sources/examples/06-refinement-zespol-deweloperski.vtt`, {
    headers,
    data: {},
  });
  expect(created.status()).toBe(201);
  const source = (await created.json()).id as string;

  const count = async () => (await (await page.request.get(`/api/v1/projects/${project}/proposals/count`, { headers })).json()) as number;
  const before = await count();

  await blockModel(page, ["extract_from_source"]);
  await page.goto(`/w/${ws}/p/${project}/zrodla/${source}`);
  const extraction = page.getByRole("region", { name: "Ekstrakcja AI" });
  await expect(extraction.getByTestId("extraction-route")).toContainText("poziom duży");
  await expect(extraction.getByRole("alert")).toContainText("Limit modelu gemini-flash na dziś wyczerpany");
  await expect(extraction.getByRole("button", { name: "Wyodrębnij propozycje" })).toBeDisabled();
  await shot(page, "04-ekstrakcja-po-limicie");
  await extraction.getByRole("button", { name: "Użyj zapasowego dostawcy (Mistral, UE)" }).click();
  await page.getByRole("alertdialog").getByRole("button", { name: "Użyj zapasowego" }).click();
  await expect(extraction.getByTestId("model-chip")).toContainText("zapasowy dostawca", { timeout: 30_000 });
  await expect(extraction.getByTestId("model-chip")).toContainText("mistral-small-latest");

  // Sprzątanie: propozycje z tego źródła odrzucone, żeby licznik skrzynki w innych scenariuszach się nie zmienił
  // (odrzucenia zostają w statystyce akceptacji panelu „Zużycie AI”).
  const pending = await (await page.request.get(`/api/v1/projects/${project}/proposals?status=pending&source_id=${source}`, { headers })).json();
  for (const p of pending as { id: string; source_id: string }[]) {
    if (p.source_id !== source) continue;
    const r = await page.request.post(`/api/v1/proposals/${p.id}/reject`, { headers, data: { reason: "scenariusz e2e iteracji 11" } });
    expect(r.ok()).toBeTruthy();
  }
  expect(await count()).toBe(before);
});

test("panel „Zużycie AI”: lider widzi modele, routing, akceptację i najdroższe operacje; analityk nie ma zakładki", async ({ page }) => {
  await loginAs(page, LEAD);
  await page.setViewportSize({ width: 1500, height: 1100 });
  await page.goto("/");
  await settle(page);
  await nav(page).getByRole("link", { name: "Zużycie AI" }).click();
  await expect(page.getByRole("heading", { name: "Zużycie AI", level: 1 })).toBeVisible();
  const routing = page.getByRole("table", { name: "Routing modeli" });
  await expect(routing.locator("tr", { hasText: "storka ze szkicu" })).toContainText("mały");
  await expect(routing.locator("tr", { hasText: "ekstrakcja ze źródła" })).toContainText("duży");
  const models = page.getByRole("region", { name: "Modele" });
  await expect(models).toContainText("mistral-small-latest");
  await expect(models).toContainText("zapasowy");
  await expect(page.getByTestId("acceptance-editor")).toBeVisible();
  await expect(page.getByRole("region", { name: "Najdroższe operacje" }).locator("tbody tr").first()).toBeVisible();
  await page.getByRole("button", { name: "7 dni" }).click();
  await expect(page.getByRole("button", { name: "7 dni" })).toHaveAttribute("aria-pressed", "true");
  await shot(page, "05-panel-zuzycie-ai", true);

  const analyst = await page.context().newPage();
  await loginAs(analyst, ANALYST);
  await analyst.goto("/");
  await settle(analyst);
  await expect(nav(analyst).getByRole("link", { name: "Historia" })).toBeVisible();
  await expect(nav(analyst).getByRole("link", { name: "Zużycie AI" })).toHaveCount(0);
});
