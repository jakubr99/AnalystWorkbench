import { expect, test, type Page } from "@playwright/test";

/**
 * Poprawka 0.17.1 (uwaga 140): zgłoszenie usunięte w Jirze. „Sprawdź zmiany” tworzy propozycję z decyzją analityka
 * (anuluj storkę i odłącz, tylko odłącz, utwórz ponownie) — bez cichego kasowania storki. Własna storka testu.
 */

const SHOTS = process.env.AWB_SCREENSHOTS?.endsWith("poprawki-0-17-1") ? process.env.AWB_SCREENSHOTS : undefined;
const shot = async (page: Page, name: string, fullPage = true) => {
  if (SHOTS) await page.screenshot({ path: `${SHOTS}/${name}.png`, fullPage });
};

const ANALYST = "analityk.a@bank.example.com";
const loginAs = (page: Page, email: string) => page.addInitScript((e) => localStorage.setItem("awb.userEmail", e), email);

async function kred(page: Page) {
  const headers = { "X-User-Email": ANALYST };
  const me = await (await page.request.get("/api/v1/me", { headers })).json();
  const ws = me.workspaces[0].id as string;
  const projects = await (await page.request.get(`/api/v1/workspaces/${ws}/projects`, { headers })).json();
  const project = projects.find((p: { key: string }) => p.key === "KRED");
  const processes = await (await page.request.get(`/api/v1/projects/${project.id}/processes`, { headers })).json();
  return { headers, ws, project: project.id as string, base: `/w/${ws}/p/${project.id}`, step: processes[0].steps[0].id as string };
}

test("zgłoszenie usunięte w Jirze → propozycja z decyzją → anuluj storkę i odłącz", async ({ page }) => {
  await page.setViewportSize({ width: 1400, height: 1000 });
  await loginAs(page, ANALYST);
  const k = await kred(page);
  const story = await (
    await page.request.post(`/api/v1/projects/${k.project}/artifacts`, {
      headers: k.headers,
      data: {
        type: "story",
        key: "DEL-01",
        title: "Przypomnienie o niedokończonym wniosku",
        body: "<p>Jako Wnioskodawca chcę dostać przypomnienie o niedokończonym wniosku, aby go dokończyć.</p>",
        attributes: { acceptance_criteria: ["Przypomnienie po 3 dniach bez aktywności.", "Bez kwoty kredytu w treści."] },
        status: "approved",
        step_id: k.step,
      },
    })
  ).json();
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
  const del = await page.request.post(`/api/v1/projects/${k.project}/integrations/jira/simulation/remote-delete`, {
    headers: k.headers,
    data: { external_id: key },
  });
  expect(del.status()).toBe(204);

  await page.goto(`${k.base}/integracje`);
  const row = page.getByRole("region", { name: "Powiązania i synchronizacja" }).locator(`[data-link='${key}']`);
  await expect(row.locator("[data-sync]")).toHaveText("usunięte w systemie");
  const inbox = page.getByRole("region", { name: "Z systemów do skrzynki propozycji" });
  await inbox.getByRole("button", { name: "Sprawdź zmiany w Jirze i Confluence" }).click();
  await expect(inbox.getByRole("note", { name: "Wynik" })).toContainText("usunięte w systemie: 1");
  await inbox.getByRole("link", { name: "Otwórz skrzynkę propozycji" }).click();

  const card = page.getByRole("article", { name: new RegExp(`^Propozycja ${key}:`) });
  await expect(card.locator(".chip.danger")).toHaveText("usunięte w Jirze");
  await expect(card.getByRole("button", { name: "Przyjmij wersję z Jiry" })).toHaveCount(0);
  const choices = card.getByRole("group", { name: "Decyzja dla usuniętego zgłoszenia" });
  await expect(choices.getByRole("button", { name: "Tylko odłącz" })).toBeVisible();
  await expect(choices.getByRole("button", { name: "Utwórz ponownie w Jirze" })).toBeVisible();
  await card.scrollIntoViewIfNeeded();
  await shot(page, "01-usuniete-w-jirze", false);

  await choices.getByRole("button", { name: "Anuluj storkę i odłącz" }).click();
  const confirm = page.getByRole("alertdialog");
  await expect(confirm).toContainText("Treść, wersje i historia zostają");
  await confirm.getByRole("button", { name: "Anuluj storkę i odłącz" }).click();
  await expect(page.getByRole("status")).toContainText("Anulowano storkę i odłączono powiązanie.");

  const after = await (await page.request.get(`/api/v1/artifacts/${story.id}`, { headers: k.headers })).json();
  expect(after.status).toBe("cancelled");
  const links = await (await page.request.get(`/api/v1/artifacts/${story.id}/integrations`, { headers: k.headers })).json();
  expect(links).toEqual([]);
});
