import { expect, test, type Page } from "@playwright/test";

/**
 * Symulowane integracje (ADR-21): Jira, Confluence i Teams w obie strony — przekazanie, zmiany, import, awaria.
 * Prefiks „zz-”: plik uruchamia się jako ostatni, bo dodaje storki do danych przykładowych, na których liczą
 * wcześniejsze scenariusze (np. liczba storek w kroku S1).
 */

const SHOTS = process.env.AWB_SCREENSHOTS?.endsWith("integracje") ? process.env.AWB_SCREENSHOTS : undefined;
const shot = async (page: Page, name: string, fullPage = true) => {
  if (SHOTS) await page.screenshot({ path: `${SHOTS}/${name}.png`, fullPage });
};

const ANALYST = "analityk.a@bank.example.com";

async function loginAs(page: Page, email: string) {
  await page.addInitScript((e) => localStorage.setItem("awb.userEmail", e), email);
}

/** Projekt KRED z danych przykładowych: adres i identyfikatory (przez API, w imieniu analityka). */
async function kred(page: Page) {
  const headers = { "X-User-Email": ANALYST };
  const me = await (await page.request.get("/api/v1/me", { headers })).json();
  const ws = me.workspaces[0].id as string;
  const projects = await (await page.request.get(`/api/v1/workspaces/${ws}/projects`, { headers })).json();
  const project = projects.find((p: { key: string }) => p.key === "KRED");
  const processes = await (await page.request.get(`/api/v1/projects/${project.id}/processes`, { headers })).json();
  return { headers, ws, project: project.id as string, base: `/w/${ws}/p/${project.id}`, step: processes[0].steps[0].id as string };
}

const links = (page: Page) => page.getByRole("region", { name: "Powiązania i synchronizacja" });
/** Filtr listy powiązań (0.12.1): domyślnie „Do podjęcia”, zsynchronizowane osobno jako historia. */
const showSynced = (page: Page) => links(page).getByRole("button", { name: /^Zsynchronizowane \(historia\)/ }).click();
const showPending = (page: Page) => links(page).getByRole("button", { name: /^Do podjęcia/ }).click();
const DIFF = '[aria-label="Różnice między AWB a systemem"]';

test("storka zatwierdzona → Jira, zmiana w Jirze → przyjęcie do AWB", async ({ page }) => {
  await loginAs(page, ANALYST);
  const k = await kred(page);
  // Własna storka testu (zatwierdzona) — nie zmieniamy statusów storek z danych przykładowych używanych w innych testach.
  const story = await (
    await page.request.post(`/api/v1/projects/${k.project}/artifacts`, {
      headers: k.headers,
      data: {
        type: "story",
        key: "INT-01",
        title: "Powiadomienie o decyzji kredytowej",
        body: "<p>Jako Wnioskodawca chcę dostać powiadomienie o decyzji, aby nie sprawdzać aplikacji.</p>",
        attributes: { acceptance_criteria: ["Powiadomienie push po decyzji.", "Treść bez kwoty kredytu."] },
        status: "approved",
        step_id: k.step,
      },
    })
  ).json();

  await page.goto(`${k.base}/integracje?a=${story.id}`);
  const drawer = page.getByRole("dialog", { name: "Szczegóły artefaktu" });
  const ext = drawer.getByRole("region", { name: "Systemy zewnętrzne" });
  await expect(ext).toContainText("można ją przekazać do realizacji w Jirze");
  await expect(ext.locator(".chip.sim").first()).toHaveText("symulacja");
  await ext.getByRole("button", { name: "Przekaż do Jiry" }).click();
  await expect(page.getByRole("status")).toContainText("Przekazano INT-01 do Jiry jako KRED-150 (symulacja).");
  await expect(drawer.locator(".workflow .status")).toHaveText("przekazana do realizacji");
  await expect(ext).toContainText("Jira · KRED-150");
  await expect(ext.locator("[data-sync]")).toHaveText("zsynchronizowane");
  await shot(page, "01-storka-przekazana-do-jiry", false);
  await drawer.getByRole("button", { name: "Zamknij" }).click();

  await expect(page.getByRole("note")).toContainText("Nic nie trafia do prawdziwych systemów.");
  const row = links(page).locator("[data-link='KRED-150']");
  await expect(links(page).getByRole("button", { name: /^Do podjęcia/ })).toHaveAttribute("aria-pressed", "true");
  await expect(row).toHaveCount(0); // zsynchronizowane nie zaśmiecają listy „Do podjęcia”
  await showSynced(page);
  await expect(row.locator("[data-sync]")).toHaveText("zsynchronizowane");
  await expect(row).toContainText("status: Do zrobienia");

  // Ktoś pracuje w Jirze: status i sprint (tylko podgląd) oraz nowe kryterium akceptacji (zmiana treści).
  await page.getByRole("listitem").filter({ hasText: "KRED-150" }).click();
  const preview = page.getByRole("article", { name: "Podgląd w Jirze" });
  await expect(preview).toContainText("Powiadomienie o decyzji kredytowej");
  await preview.getByRole("button", { name: "Symuluj zmianę w Jirze" }).click();
  await showPending(page);
  await expect(row.locator("[data-sync]")).toHaveText("zmiany w Jirze");
  await expect(row).toContainText("status: W toku · Sprint 8");
  await row.locator(`${DIFF} > summary`).click(); // różnice są domyślnie zwinięte (0.11.1)
  await expect(row.locator(DIFF)).toContainText("Dokument tożsamości klienta musi być ważny.");
  await expect(row.locator(`${DIFF} mark.diff-add`).first()).toBeVisible(); // różnice podświetlone kolorem (0.8.3)
  await shot(page, "02-zmiany-w-jirze");

  await row.getByRole("button", { name: "Przyjmij zmiany z Jiry" }).click();
  await expect(page.getByRole("status")).toContainText("Przyjęto zmiany z Jiry (KRED-150).");
  await showSynced(page);
  await expect(row.locator("[data-sync]")).toHaveText("zsynchronizowane");
  // Zakres różnic zostaje w historii synchronizacji także po przyjęciu zmian (uwaga 7 z przeglądu 0.12.0).
  await expect(row.locator(DIFF)).toHaveCount(0);
  const history = row.getByRole("group", { name: "Historia synchronizacji" });
  await history.locator("> summary").click();
  await expect(history.locator(".sync-events > li")).toHaveCount(2);
  await expect(history.locator(".sync-events > li").first()).toContainText("przyjęto zmiany do AWB");
  await history.locator(".sync-events > li").first().locator("details > summary").click();
  await expect(history.locator(".sync-events > li").first()).toContainText("Dokument tożsamości klienta musi być ważny.");
  await shot(page, "07-historia-synchronizacji");
  await row.getByRole("button", { name: /INT-01/ }).click();
  await expect(drawer.getByText("Dokument tożsamości klienta musi być ważny.")).toBeVisible();
  await expect(drawer.locator(".meta-row")).toContainText("wersja 2");
});

test("import z Jiry, publikacja w Confluence, transkrypt z Teams, awaria systemu", async ({ page }) => {
  await loginAs(page, ANALYST);
  const k = await kred(page);
  await page.goto(`${k.base}/integracje`);
  await expect(page.getByRole("heading", { name: /Integracje/ })).toBeVisible();

  // Jira → AWB: zgłoszenie założone przez PO w Jirze trafia do AWB jako storka (decyzja analityka).
  await page.getByRole("listitem").filter({ hasText: "KRED-147" }).click();
  const jira = page.getByRole("article", { name: "Podgląd w Jirze" });
  await expect(jira).toContainText("Zapisanie i wznowienie przerwanego wniosku");
  await expect(jira).toContainText("Po 30 dniach wniosek wygasa.");
  await shot(page, "03-podglad-w-jirze");
  await jira.getByRole("button", { name: "Importuj do AWB jako storkę" }).click();
  await expect(page.getByRole("status")).toContainText("Zaimportowano KRED-147 jako storkę KRED-147.");
  await expect(page.getByRole("listitem").filter({ hasText: "KRED-147" })).toContainText("AWB: KRED-147");
  await showSynced(page);
  await expect(links(page).locator("[data-link='KRED-147']")).toContainText("pobrane do AWB");

  // AWB → Confluence: rejestr pytań do biznesu jako strona.
  await page.getByRole("tab", { name: "Confluence" }).click();
  await page.getByRole("button", { name: "Opublikuj rejestr pytań" }).click();
  await expect(page.getByRole("status")).toContainText("Opublikowano w Confluence: „Pytania do biznesu — Cyfrowy kredyt gotówkowy”");
  await page.getByRole("listitem").filter({ hasText: "Pytania do biznesu" }).click();
  const conf = page.getByRole("article", { name: "Podgląd w Confluence" });
  await expect(conf.locator("table")).toContainText("Czy wniosek online jest dostępny tylko dla obecnych klientów banku");
  await shot(page, "04-confluence-rejestr-pytan");

  // Teams: nagranie warsztatu z transkryptem podzielonym na wypowiedzi.
  await page.getByRole("tab", { name: "Microsoft Teams" }).click();
  await page.getByRole("listitem").filter({ hasText: "Warsztat z Ryzykiem" }).click();
  const teams = page.getByRole("article", { name: "Podgląd w Teams" });
  await expect(teams.locator(".transcript li").first()).toContainText("Paweł Krawczyk");
  await expect(teams).toContainText("Adam Mazur");
  await shot(page, "05-teams-transkrypt");

  // Awaria Jiry na żądanie: lista i stan powiązań pokazują błąd, po zakończeniu awarii wszystko wraca.
  await page.getByRole("tab", { name: "Jira" }).click();
  await page.getByRole("button", { name: "Symuluj awarię" }).click();
  await expect(page.locator(".sim-toolbar")).toContainText("niedostępny (symulowana awaria)");
  await expect(page.getByText(/Jira nie odpowiada/).first()).toBeVisible();
  await showPending(page);
  await expect(links(page).locator("[data-link='KRED-147'] [data-sync]")).toHaveText("system niedostępny");
  await shot(page, "06-awaria-jiry");
  await page.getByRole("button", { name: "Zakończ awarię" }).click();
  await showSynced(page);
  await expect(links(page).locator("[data-link='KRED-147'] [data-sync]")).toHaveText("zsynchronizowane");
});
