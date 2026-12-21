import { expect, test, type Page } from "@playwright/test";

/**
 * Iteracja 14 (ADR-30): integracje przez skrzynkę propozycji — pobieranie zgłoszeń z Jiry, konflikt AWB ↔ Jira,
 * kolejka wysyłki, strona Confluence jako źródło, publikacja „co i gdzie”. Scenariusze tworzą własne storki i nie
 * zależą od innych plików (CI dzieli pliki na części); numery nowych zgłoszeń w Jirze nie są zakładane.
 */

const SHOTS = process.env.AWB_SCREENSHOTS?.endsWith("iteracja-14") ? process.env.AWB_SCREENSHOTS : undefined;
const shot = async (page: Page, name: string, fullPage = true) => {
  if (SHOTS) await page.screenshot({ path: `${SHOTS}/${name}.png`, fullPage });
};

const ANALYST = "analityk.a@bank.example.com";
const LEAD = "lider@bank.example.com";
const loginAs = (page: Page, email: string) => page.addInitScript((e) => localStorage.setItem("awb.userEmail", e), email);

async function kred(page: Page, email = ANALYST) {
  const headers = { "X-User-Email": email };
  const me = await (await page.request.get("/api/v1/me", { headers })).json();
  const ws = me.workspaces[0].id as string;
  const projects = await (await page.request.get(`/api/v1/workspaces/${ws}/projects`, { headers })).json();
  const project = projects.find((p: { key: string }) => p.key === "KRED");
  const processes = await (await page.request.get(`/api/v1/projects/${project.id}/processes`, { headers })).json();
  return { headers, ws, project: project.id as string, base: `/w/${ws}/p/${project.id}`, step: processes[0].steps[0].id as string };
}

const outbox = (page: Page) => page.getByRole("region", { name: "Kolejka wysyłki" });

test("Pobierz z Jiry → skrzynka propozycji → storka z krokiem i powiązaniem", async ({ page }) => {
  await loginAs(page, LEAD);
  const k = await kred(page, LEAD);
  await page.goto(`${k.base}/integracje`);
  // Ustawienia integracji projektu (lider zespołu): słownik etykieta → krok i domyślne miejsce publikacji.
  const settings = page.getByRole("group", { name: "Ustawienia integracji projektu" });
  await settings.locator("summary").click();
  await expect(settings).toContainText("Słownik: etykieta lub komponent zgłoszenia → krok procesu");
  await expect(settings.locator("input[value='scoring']")).toBeVisible();
  await expect(settings.getByRole("button", { name: "Zapisz ustawienia" })).toBeVisible();
  await shot(page, "01-integracje-ustawienia");
  await settings.locator("summary").click();

  const inbox = page.getByRole("region", { name: "Z systemów do skrzynki propozycji" });
  await inbox.getByRole("button", { name: "Pobierz z Jiry" }).click();
  await expect(inbox.getByRole("note", { name: "Wynik" })).toContainText(/Pobrano z Jiry \d+ propozycji storek/);
  await inbox.getByRole("link", { name: "Otwórz skrzynkę propozycji" }).click();
  await expect(page).toHaveURL(/propozycje\?pochodzenie=jira/);

  // KRED-131 ma etykietę „scoring” — krok dobrał skrypt ze słownika; KRED-147 nie ma dopasowania — krok wybiera analityk.
  const matched = page.getByRole("article", { name: /^Propozycja KRED-131:/ });
  await expect(matched.locator("[data-origin='jira']")).toHaveText("Jira");
  await expect(matched).toContainText("krok dopasowany po „scoring”");
  const card = page.getByRole("article", { name: /^Propozycja KRED-147:/ });
  await expect(card).toContainText("Zapisanie i wznowienie przerwanego wniosku");
  await expect(card).toContainText("Zgłoszenie w Jirze: KRED-147 · Story");
  await expect(card.locator(".citations")).toHaveCount(0); // propozycja z integracji nie ma cytatów
  await expect(card.getByRole("button", { name: "Akceptuj", exact: true })).toBeDisabled();
  await expect(card).toContainText("musi mieć krok procesu");
  await shot(page, "02-skrzynka-propozycje-z-jiry");

  await card.getByLabel("Krok procesu dla KRED-147").selectOption({ index: 1 });
  await card.getByRole("button", { name: "Akceptuj", exact: true }).click();
  await expect(page.getByRole("status")).toContainText("Zaakceptowano: KRED-147.");
  // Pozostałe zgłoszenia odrzucamy zbiorczo z powodem — odrzucone nie wrócą przy kolejnym pobraniu, dopóki się nie zmienią.
  // (Też po to, by skrzynka nie zawyżała liczników w scenariuszach innych plików.)
  await page.getByRole("button", { name: "Zaznacz wszystkie" }).click();
  await page.getByRole("button", { name: /^Odrzuć zaznaczone/ }).click();
  await expect(page.getByRole("status")).toContainText(/Odrzucono: \d+ propozycj/);
  await expect(page.getByRole("article", { name: /^Propozycja KRED-131:/ })).toHaveCount(0);

  // Filtr pochodzenia: propozycje AI nie mieszają się z propozycjami z Jiry.
  await page.getByLabel("Pochodzenie").selectOption("ai");
  await expect(page).toHaveURL(/pochodzenie=ai/);

  // Storka powstała z powiązaniem „pobrane do AWB”.
  await page.goto(`${k.base}/integracje`);
  const links = page.getByRole("region", { name: "Powiązania i synchronizacja" });
  await links.getByRole("button", { name: /^Zsynchronizowane \(historia\)/ }).click();
  await expect(links.locator("[data-link='KRED-147']")).toContainText("pobrane do AWB");
});

test("konflikt AWB ↔ Jira: różnice w skrzynce, „Zostaw wersję AWB i wyślij” przez kolejkę", async ({ page }) => {
  await loginAs(page, ANALYST);
  const k = await kred(page);
  const story = await (
    await page.request.post(`/api/v1/projects/${k.project}/artifacts`, {
      headers: k.headers,
      data: {
        type: "story",
        key: "INT-14",
        title: "Zgoda marketingowa we wniosku",
        body: "<p>Jako Wnioskodawca chcę świadomie wyrazić zgodę marketingową, aby bank kontaktował się tylko za moją zgodą.</p>",
        attributes: { acceptance_criteria: ["Zgoda nie jest zaznaczona domyślnie.", "Brak zgody nie blokuje wniosku."] },
        status: "approved",
        step_id: k.step,
      },
    })
  ).json();
  // Wysyłka przez kolejkę (API) — czekamy, aż wątek roboczy założy zgłoszenie.
  expect((await page.request.post(`/api/v1/artifacts/${story.id}/integrations/jira/send`, { headers: k.headers, data: {} })).status()).toBe(202);
  let key = "";
  await expect
    .poll(
      async () => {
        const links = await (await page.request.get(`/api/v1/artifacts/${story.id}/integrations`, { headers: k.headers })).json();
        key = links[0]?.external_id ?? "";
        return key;
      },
      { timeout: 20_000 },
    )
    .toMatch(/^KRED-\d+$/);
  // Zmiana po obu stronach: treść w AWB i nowe kryterium w Jirze.
  const patch = await page.request.patch(`/api/v1/artifacts/${story.id}`, {
    headers: k.headers,
    data: { body: `${story.body}<p>Zgoda może być wycofana w każdej chwili w bankowości elektronicznej.</p>` },
  });
  expect(patch.ok()).toBeTruthy();
  const change = await page.request.post(`/api/v1/projects/${k.project}/integrations/jira/simulation/remote-change`, {
    headers: k.headers,
    data: { external_id: key },
  });
  expect(change.ok()).toBeTruthy();

  await page.goto(`${k.base}/integracje`);
  const row = page.getByRole("region", { name: "Powiązania i synchronizacja" }).locator(`[data-link='${key}']`);
  await expect(row.locator("[data-sync]")).toHaveText("konflikt");
  const inbox = page.getByRole("region", { name: "Z systemów do skrzynki propozycji" });
  await inbox.getByRole("button", { name: "Sprawdź zmiany w Jirze i Confluence" }).click();
  await expect(inbox.getByRole("note", { name: "Wynik" })).toContainText("w tym konflikty");
  await inbox.getByRole("link", { name: "Otwórz skrzynkę propozycji" }).click();

  const card = page.getByRole("article", { name: new RegExp(`^Propozycja ${key}:`) });
  await expect(card.locator(".chip.warn").filter({ hasText: "konflikt" })).toBeVisible();
  await expect(card).toContainText("Dotyczy: INT-14");
  await expect(card.locator(".sync-diff")).toContainText("Zgoda może być wycofana");
  await expect(card.locator(".sync-diff")).toContainText("Dokument tożsamości klienta musi być ważny.");
  await expect(card.getByRole("button", { name: "Przyjmij wersję z Jiry" })).toBeVisible();
  await expect(card.getByRole("button", { name: "Popraw i akceptuj" })).toBeVisible();
  await shot(page, "03-konflikt-w-skrzynce");

  await card.getByRole("button", { name: "Zostaw wersję AWB i wyślij" }).click();
  const confirm = page.getByRole("alertdialog");
  await expect(confirm).toContainText("nadpisze treść w Jirze");
  await confirm.getByRole("button", { name: "Zostaw wersję AWB i wyślij" }).click();
  await expect(page.getByRole("status")).toContainText("Zostawiono wersję AWB — wysyłka do Jiry w kolejce");

  await page.goto(`${k.base}/integracje`);
  const job = outbox(page).locator("li").filter({ hasText: "INT-14" }).filter({ hasText: "z nadpisaniem" });
  await expect(job).toHaveAttribute("data-outbox", "sent", { timeout: 20_000 });
  await shot(page, "04-kolejka-wysylki");
  const links = page.getByRole("region", { name: "Powiązania i synchronizacja" });
  await links.getByRole("button", { name: /^Zsynchronizowane \(historia\)/ }).click();
  await expect(row.locator("[data-sync]")).toHaveText("zsynchronizowane");
});

test("strona Confluence jako źródło i publikacja zestawienia storek pod wybraną stroną", async ({ page }) => {
  await loginAs(page, ANALYST);
  const k = await kred(page);
  await page.goto(`${k.base}/zrodla`);
  await page.getByRole("tab", { name: "Z Confluence (symulacja)" }).click();
  const pages = page.getByRole("list", { name: "Strony Confluence" });
  await expect(pages).toContainText("Notatka z komitetu produktowego 11.12.2026");
  await shot(page, "05-zrodlo-z-confluence");
  await pages.getByRole("button", { name: "Dodaj jako źródło: Notatka z komitetu produktowego 11.12.2026" }).click();
  await expect(page).toHaveURL(/\/zrodla\/[0-9a-f-]+/);
  await expect(page.getByRole("heading", { level: 1 })).toContainText("Notatka z komitetu produktowego");

  // Publikacja „co i gdzie” (uwaga 122): zestawienie wybranych storek pod domyślną stroną nadrzędną projektu.
  await page.goto(`${k.base}/integracje`);
  await page.getByRole("tab", { name: "Confluence" }).click();
  await page.getByRole("button", { name: "Opublikuj w Confluence…" }).click();
  const dialog = page.getByRole("dialog", { name: "Opublikuj w Confluence" });
  await dialog.getByLabel("Zestawienie wybranych storek").check();
  const pick = dialog.getByRole("group", { name: "Storki do zestawienia" });
  await pick.locator("label").filter({ hasText: "A-01" }).getByRole("checkbox").check();
  await pick.locator("label").filter({ hasText: "A-02" }).getByRole("checkbox").check();
  await dialog.getByLabel("Tytuł strony").fill("Storki do przeglądu z Architekturą (e2e)");
  await expect(dialog.getByLabel("Przestrzeń")).toHaveValue("KRED");
  await expect(dialog.getByLabel("Strona nadrzędna")).toHaveValue("98340");
  await shot(page, "06-publikacja-co-i-gdzie", false);
  await dialog.getByRole("button", { name: "Opublikuj" }).click();
  await expect(page.getByRole("status")).toContainText("Zlecono publikację: Storki do przeglądu z Architekturą (e2e)");
  const job = outbox(page).locator("li").filter({ hasText: "Storki do przeglądu z Architekturą (e2e)" });
  await expect(job).toHaveAttribute("data-outbox", "sent", { timeout: 20_000 });

  await page.getByRole("list", { name: "Elementy w Confluence" }).getByRole("listitem").filter({ hasText: "Storki do przeglądu z Architekturą (e2e)" }).click();
  const conf = page.getByRole("article", { name: "Podgląd w Confluence" });
  await expect(conf).toContainText("A-01");
  await expect(conf).toContainText("Analiza — Analyst Workbench");
});
