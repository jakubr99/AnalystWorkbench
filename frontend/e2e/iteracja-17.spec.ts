import { expect, test, type Page } from "@playwright/test";
import { settle } from "./helpers";

/**
 * Iteracja 17 — operacje AI w pracy analityka (ADR-33), na danych HIPO w trybie symulacji: „Dostosuj do zmiany (AI)”
 * z banera „Do aktualizacji”, pytania do storki (luki i Compliance) przyjmowane do zakładki „Pytania”, scenariusze
 * testowe jako raport bez nowej wersji, „Zaproponuj kroki” dla zgłoszeń z Jiry (skrypt, potem AI) i „Zaproponuj treść
 * (AI)” dla kandydata do biblioteki. Każdy scenariusz używa innych storek HIPO — pliki e2e dzielą jedną bazę.
 */

const SHOTS = process.env.AWB_SCREENSHOTS?.endsWith("iteracja-17") ? process.env.AWB_SCREENSHOTS : undefined;
const shot = async (page: Page, name: string, fullPage = false) => {
  if (SHOTS) await page.screenshot({ path: `${SHOTS}/${name}.png`, fullPage });
};

const GRACJAN = "gracjan.dubowski@bank.example.com";
const MARIUSZ = "mariusz.kowalski@bank.example.com";
const HIPO_LEAD = "mateusz.nowak@bank.example.com";

async function loginAs(page: Page, email: string) {
  await page.addInitScript((e) => {
    if (!sessionStorage.getItem("awb.e2e")) {
      localStorage.setItem("awb.userEmail", e);
      sessionStorage.setItem("awb.e2e", "1");
    }
  }, email);
}

async function hipo(page: Page, email: string) {
  const headers = { "X-User-Email": email };
  const me = await (await page.request.get("/api/v1/me", { headers })).json();
  const ws = me.workspaces[0].id as string;
  const projects = await (await page.request.get(`/api/v1/workspaces/${ws}/projects`, { headers })).json();
  const project = projects.find((p: { key: string }) => p.key === "HIPO");
  const artifacts = await (await page.request.get(`/api/v1/projects/${project.id}/artifacts?include_workspace=true`, { headers })).json();
  const byKey = Object.fromEntries(artifacts.map((a: { key: string }) => [a.key, a]));
  return { headers, base: `/w/${ws}/p/${project.id}`, byKey };
}

const ai = (page: Page) => page.getByRole("region", { name: "Pomoc AI" });
const drawer = (page: Page) => page.getByRole("dialog", { name: "Szczegóły artefaktu" });

async function openStory(page: Page, base: string, key: string) {
  await page.goto(base);
  await settle(page);
  await page.locator(`.item[data-key='${key}']`).first().click();
  await expect(drawer(page)).toContainText(key);
}

test("Do aktualizacji → „Dostosuj do zmiany (AI)” proponuje poprawkę kryterium po zmianie reguły", async ({ page }) => {
  await page.setViewportSize({ width: 1600, height: 1100 });
  await loginAs(page, GRACJAN);
  const h = await hipo(page, GRACJAN);
  // Mariusz zmienia regułę LTV, od której zależy H-01 — storka dostaje „Do aktualizacji”.
  const rule = h.byKey["R-H01"];
  const res = await page.request.patch(`/api/v1/artifacts/${rule.id}`, {
    headers: { "X-User-Email": MARIUSZ },
    data: { title: "Maksymalny wskaźnik LTV wynosi 80% (90% z ubezpieczeniem niskiego wkładu)" },
  });
  expect(res.ok()).toBeTruthy();

  await openStory(page, h.base, "H-01");
  const banner = drawer(page).locator(".notice", { hasText: "Do aktualizacji." });
  await expect(banner).toContainText("R-H01");
  await shot(page, "01-baner-do-aktualizacji");
  await banner.getByRole("button", { name: "Dostosuj do zmiany (AI)" }).click();

  await expect(page.getByRole("heading", { name: "Edycja storki H-01" })).toBeVisible();
  const result = ai(page).getByTestId("ai-result-rule_update");
  await expect(result.getByTestId("ai-verdict")).toContainText("Zmiana dotyczy storki.");
  await expect(result.getByTestId("ai-verdict")).toContainText("R-H01");
  const change = result.getByTestId("ai-change").first();
  await expect(change).toContainText("80%");
  await expect(change).toContainText("wynika z R-H01");
  await shot(page, "02-dostosuj-do-zmiany");
  // Wolny serwer: „Zapisz” czeka, aż przyjęta propozycja trafi do szkicu (inaczej storka zapisałaby się bez niej).
  await page.route("**/draft-decision", async (route) => {
    await new Promise((r) => setTimeout(r, 1500));
    await route.continue();
  });
  const save = page.getByRole("button", { name: "Zapisz", exact: true });
  await expect(save).toBeEnabled();
  await change.getByRole("button", { name: "Przyjmij" }).click();
  await expect(save).toBeDisabled();
  await expect(change).toContainText("przyjęta do szkicu");
  await expect(save).toBeEnabled();
  await expect(page.getByLabel("Kryteria akceptacji (jedno w linii)")).toHaveValue(/80%/);
});

test("pytania do storki (luki i Compliance) trafiają do pytań, scenariusze testowe to raport bez nowej wersji", async ({ page }) => {
  await page.setViewportSize({ width: 1600, height: 1100 });
  await loginAs(page, GRACJAN);
  const h = await hipo(page, GRACJAN);
  const h02 = h.byKey["H-02"];
  await page.goto(`${h.base}/storka/${h02.id}/edycja`);
  await expect(page.getByRole("heading", { name: "Edycja storki H-02" })).toBeVisible();
  const panel = ai(page);

  await panel.getByRole("button", { name: "Zaproponuj pytania (AI)" }).click();
  const questions = panel.getByTestId("ai-result-questions");
  const first = questions.getByTestId("ai-question").first();
  await expect(first).toContainText("priorytet");
  await expect(questions).toContainText("Pytania czekają też w skrzynce propozycji projektu");
  await shot(page, "03-pytania-do-storki");
  const text = (await first.locator(":scope > span").first().innerText()).trim();
  await first.getByRole("button", { name: "Dodaj do pytań" }).click();
  await expect(first).toContainText("dodane do pytań");

  await panel.getByRole("button", { name: "Obszary do potwierdzenia (AI)" }).click();
  const compliance = panel.getByTestId("ai-result-compliance");
  await expect(compliance.getByTestId("ai-question").first()).toContainText(/Compliance|Prawny|Bezpieczeństwo|Ryzyko/);

  await panel.getByRole("button", { name: "Scenariusze testowe (AI)" }).click();
  const scenarios = panel.getByTestId("ai-result-scenarios").getByTestId("ai-scenarios");
  await expect(scenarios).toContainText("# Scenariusze testowe — H-02");
  await expect(scenarios).toContainText("Raport nie zmienia storki");
  await shot(page, "04-scenariusze-testowe");

  // Przyjęte pytanie jest w zakładce „Pytania” storki; wersja storki bez zmian (scenariusze to raport).
  const after = await (await page.request.get(`/api/v1/artifacts/${h02.id}`, { headers: h.headers })).json();
  expect(after.current_version).toBe(h02.current_version);
  const asked = await (await page.request.get(`/api/v1/artifacts/${h02.id}/questions`, { headers: h.headers })).json();
  expect(asked.some((q: { text: string }) => q.text === text)).toBeTruthy();
});

test("„Zaproponuj kroki”: skrypt podpowiada krok HIPO-4, reszta idzie do AI; krok ustawia analityk", async ({ page }) => {
  await page.setViewportSize({ width: 1600, height: 1100 });
  await loginAs(page, GRACJAN);
  const h = await hipo(page, GRACJAN);
  await page.goto(`${h.base}/propozycje?pochodzenie=jira`);
  const bar = page.getByRole("group", { name: "Podpowiedź kroków" });
  await expect(bar).toContainText("2 propozycje z integracji bez kroku.");
  await bar.getByRole("button", { name: "Zaproponuj kroki" }).click();
  await expect(bar.getByRole("status")).toContainText("Skrypt podpowiedział krok dla 1 propozycji; 1 przekazano AI jednym zapytaniem.");

  const card = page.getByRole("article", { name: /^Propozycja HIPO-4:/ });
  const hint = card.getByTestId("step-suggestion");
  await expect(hint).toContainText("Podpowiedź: S7 Podpisanie umowy kredytowej");
  await expect(hint).toContainText("skrypt");
  await expect(page.getByRole("article", { name: /^Propozycja HIPO-5:/ }).getByTestId("step-suggestion")).toContainText("AI");
  await shot(page, "05-zaproponuj-kroki", true);

  // Podpowiedź nie przypisuje kroku sama — analityk klika „Użyj podpowiedzi”, potem akceptuje.
  await expect(card.getByRole("button", { name: "Akceptuj", exact: true })).toBeDisabled();
  await hint.getByRole("button", { name: "Użyj podpowiedzi" }).click();
  await expect(card.getByLabel("Krok procesu dla HIPO-4")).not.toHaveValue("");
  await card.getByRole("button", { name: "Akceptuj", exact: true }).click();
  await expect(page.getByRole("status").first()).toContainText("Zaakceptowano: HIPO-4.");
});

test("kandydat do biblioteki → „Zaproponuj treść (AI)” wypełnia formularz nowej reguły", async ({ page }) => {
  await page.setViewportSize({ width: 1600, height: 1100 });
  await loginAs(page, HIPO_LEAD);
  const h = await hipo(page, HIPO_LEAD);
  // Ten sam warunek w dwóch storkach — skrypt pokaże kandydata do biblioteki.
  for (const key of ["H-03", "H-04"]) {
    const story = await (await page.request.get(`/api/v1/artifacts/${h.byKey[key].id}`, { headers: h.headers })).json();
    const crit = [...story.attributes.acceptance_criteria, "Okres kredytowania wynosi od 5 do 35 lat."];
    const r = await page.request.patch(`/api/v1/artifacts/${story.id}`, {
      headers: { "X-User-Email": MARIUSZ },
      data: { attributes: { acceptance_criteria: crit } },
    });
    expect(r.ok()).toBeTruthy();
  }
  await page.goto(`${h.base}/biblioteka`);
  await settle(page);
  await page.locator("details.reuse > summary").click();
  const card = page.getByRole("article", { name: "Powtarzający się warunek" }).filter({ hasText: "35 lat" });
  await card.getByRole("button", { name: "Zaproponuj treść (AI)" }).click();
  const draft = card.getByTestId("library-draft");
  await expect(draft).toContainText("35 lat");
  await shot(page, "06-zaproponuj-tresc-reguly");
  await draft.getByRole("button", { name: "Utwórz regułę z tej treści" }).click();
  const dialog = page.getByRole("dialog", { name: "Nowy artefakt" });
  await expect(dialog.getByLabel("Tytuł")).toHaveValue(/35 lat/);
  await dialog.getByRole("button", { name: "Anuluj" }).click();
});
