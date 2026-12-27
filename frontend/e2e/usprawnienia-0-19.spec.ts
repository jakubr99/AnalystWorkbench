import { expect, test, type APIRequestContext, type Page } from "@playwright/test";
import { settle } from "./helpers";

/** Usprawnienia z przeklikania 0.19.1 (raport z 23.12.2026, „Usprawnienia wygody”). */

const SHOTS = process.env.AWB_SCREENSHOTS?.endsWith("usprawnienia-0-19") ? process.env.AWB_SCREENSHOTS : undefined;
const shot = async (page: Page, name: string) => {
  if (SHOTS) await page.screenshot({ path: `${SHOTS}/${name}.png` });
};
const loginAs = (page: Page, email: string) => page.addInitScript((e) => localStorage.setItem("awb.userEmail", e), email);
const ANALYST = "analityk.a@bank.example.com";
const as = (email: string) => ({ headers: { "X-User-Email": email } });

async function kred(request: APIRequestContext) {
  const me = await (await request.get("/api/v1/me", as(ANALYST))).json();
  const ws = me.workspaces[0].id as string;
  const projects = await (await request.get(`/api/v1/workspaces/${ws}/projects`, as(ANALYST))).json();
  const project = projects.find((p: { key: string }) => p.key === "KRED");
  return { ws, project: project.id as string };
}

async function create(request: APIRequestContext, data: Record<string, unknown>) {
  const { project } = await kred(request);
  const res = await request.post(`/api/v1/projects/${project}/artifacts`, { ...as(ANALYST), data });
  expect(res.status()).toBe(201);
  return res.json();
}
const story = (request: APIRequestContext, key: string) =>
  create(request, {
    type: "story",
    key,
    title: `Storka testowa ${key}`,
    body: "<p>Jako klient chcę złożyć wniosek, aby dostać kredyt.</p>",
    attributes: { acceptance_criteria: ["Wniosek zapisuje się po kliknięciu „Wyślij”."] },
  });
const relate = (request: APIRequestContext, source: string, target: string) =>
  request.post("/api/v1/relations", { ...as(ANALYST), data: { type: "applies", source_id: source, target_id: target } });

test("tablica: „Moje storki”, wyszukiwarka i pasek symulacji w jednym wierszu", async ({ page }) => {
  await loginAs(page, ANALYST);
  await page.goto("/");
  await settle(page);
  const banner = page.locator(".sim-banner");
  await expect(banner.locator("summary")).toContainText("Tryb symulacji");
  await expect(banner.getByText("nic nie trafia do zewnętrznych systemów")).toBeHidden();
  await banner.locator("summary").click();
  await expect(banner.getByText(/nic nie\s+trafia do zewnętrznych systemów/)).toBeVisible();

  await page.getByRole("searchbox", { name: "Szukaj na tablicy" }).fill("B-02");
  await expect(page.locator(".item[data-key='B-02']").first()).toBeVisible();
  await expect(page.locator(".item[data-key='A-01']")).toHaveCount(0);
  await expect(page).toHaveURL(/szukaj=B-02/);
  await page.getByRole("searchbox", { name: "Szukaj na tablicy" }).fill("");
  await page.getByRole("button", { name: /^Moje storki/ }).click();
  await expect(page.getByRole("button", { name: /^Moje storki/ })).toHaveAttribute("aria-pressed", "true");
  await expect(page.locator(".item[data-key='A-01']").first()).toBeVisible(); // właściciel A-01: Analityk A
  await expect(page.locator(".item[data-key='B-02']")).toHaveCount(0);
  await shot(page, "01-moje-storki");
});

test("„Do aktualizacji” mówi, co się zmieniło", async ({ page, request }) => {
  const rule = await create(request, { type: "rule", key: "R-93", title: "Okres kredytu testowy", body: "<p>Maksymalny okres to 60 miesięcy.</p>" });
  const s = await story(request, "A-93");
  expect((await relate(request, s.id, rule.id)).status()).toBe(201);
  await request.patch(`/api/v1/artifacts/${rule.id}`, { ...as(ANALYST), data: { body: "<p>Maksymalny okres to 72 miesięcy.</p>" } });
  await loginAs(page, ANALYST);
  const { ws, project } = await kred(request);
  await page.goto(`/w/${ws}/p/${project}/aktualizacja`);
  await expect(page.locator(".review-reason", { hasText: "R-93" })).toContainText("R-93: 60 → 72 miesięcy.");
  await shot(page, "02-do-aktualizacji-powod");
});

test("„Cofnij” po usunięciu powiązania oraz porównanie i przywrócenie wersji", async ({ page, request }) => {
  const rule = await create(request, { type: "rule", key: "R-94", title: "Reguła testowa R-94", body: "<p>Treść reguły.</p>" });
  const s = await story(request, "A-94");
  await relate(request, s.id, rule.id);
  await request.patch(`/api/v1/artifacts/${s.id}`, { ...as(ANALYST), data: { title: "Tytuł po pomyłce" } });
  await loginAs(page, ANALYST);
  const { ws, project } = await kred(request);
  await page.goto(`/w/${ws}/p/${project}/biblioteka?a=${s.id}`);
  const drawer = page.getByRole("dialog", { name: "Szczegóły artefaktu" });

  await drawer.getByRole("tab", { name: /Powiązania/ }).click();
  await drawer.getByRole("button", { name: "Usuń powiązanie z R-94" }).click();
  await expect(drawer.getByRole("status")).toContainText("Usunięto powiązanie z R-94.");
  await drawer.getByRole("button", { name: "Cofnij" }).click();
  await expect(drawer.getByRole("button", { name: "Usuń powiązanie z R-94" })).toBeVisible();

  await drawer.getByText("Historia zmian", { exact: true }).click();
  await drawer.getByRole("button", { name: /^Wersje/ }).click();
  await drawer.getByRole("button", { name: "porównaj z bieżącą" }).click();
  await expect(drawer.getByLabel("Różnica: wersja 1 → bieżąca 2").locator("del")).toContainText("Storka");
  await shot(page, "03-porownanie-wersji");
  await drawer.getByRole("button", { name: "Przywróć tę wersję" }).click();
  await page.getByRole("button", { name: "Przywróć wersję 1" }).click();
  await expect(drawer.getByRole("status")).toContainText("Przywrócono treść wersji 1 jako wersję 3.");
  await expect(drawer.getByRole("heading", { name: /Storka testowa A-94/ })).toBeVisible();
});

test("skrzynka: filtr „Pytanie” i zwinięte karty", async ({ page, request }) => {
  const { ws, project } = await kred(request);
  // Notatka z pytaniami → ekstrakcja w symulacji daje propozycje pytań do biznesu.
  const src = await (
    await request.post(`/api/v1/projects/${project}/sources/text`, {
      ...as(ANALYST),
      data: { text: "Czy limit kwoty obejmuje klientów bez historii w banku?\nKto zatwierdza wyjątki od limitu?\nKlient musi podać dochód netto.\n" },
    })
  ).json();
  const op = await request.post(`/api/v1/sources/${src.id}/extract`, { ...as(ANALYST), data: { confirm_estimate: true } });
  expect(op.status()).toBe(202);
  await expect
    .poll(async () => (await (await request.get(`/api/v1/projects/${project}/proposals?kind=new_question&source_id=${src.id}`, as(ANALYST))).json()).length, { timeout: 20_000 })
    .toBeGreaterThan(0);
  await loginAs(page, ANALYST);
  await page.goto(`/w/${ws}/p/${project}/propozycje`);
  await page.getByLabel("Typ").selectOption({ label: "Pytanie" });
  const cards = page.locator("article.proposal");
  await expect(cards.first()).toBeVisible();
  for (const c of await cards.all()) await expect(c.locator(".proposal-head")).toContainText("Pytanie");
  await page.getByRole("button", { name: "Zwiń karty" }).click();
  const first = cards.first();
  await expect(first.getByRole("button", { name: "rozwiń" })).toBeVisible();
  await expect(first.getByRole("button", { name: "Akceptuj", exact: true })).toHaveCount(0);
  await shot(page, "04-skrzynka-zwiniete-pytania");
  await first.getByRole("button", { name: "rozwiń" }).click();
  await expect(first.getByRole("button", { name: "Akceptuj", exact: true })).toBeVisible();
});

test("kreator: „#R-01” proponuje powiązanie, wynik AI pod klikniętym przyciskiem", async ({ page, request }) => {
  const s = await story(request, "A-95");
  await loginAs(page, ANALYST);
  const { ws, project } = await kred(request);
  await page.goto(`/w/${ws}/p/${project}/storka/${s.id}/edycja`);
  const editor = page.locator(".ProseMirror").first();
  await editor.click();
  await page.keyboard.press("End");
  await page.keyboard.type(" Limit z #R-0");
  // Lista odwołań pojawia się dopiero po wczytaniu artefaktów — Enter przed nią wstawia tylko nową linię.
  await expect(page.getByRole("option", { name: /^R-01/ })).toBeVisible();
  await page.keyboard.press("Enter");
  await expect(page.getByRole("button", { name: "Nie wiąż z R-01" })).toBeVisible();
  await expect(page.getByText("Po zapisaniu powiążemy:")).toContainText("stosuje regułę R-01");

  const panel = page.getByRole("region", { name: "Pomoc AI" });
  await panel.getByRole("button", { name: "Oceń storkę (AI)" }).click();
  const result = panel.getByTestId("ai-result-quality");
  await expect(result).toBeVisible();
  const resultBox = await result.boundingBox();
  const nextBox = await panel.getByRole("button", { name: "Uzupełnij kryteria" }).boundingBox();
  expect(resultBox!.y).toBeLessThan(nextBox!.y);
  await shot(page, "05-wynik-ai-pod-przyciskiem");
});
