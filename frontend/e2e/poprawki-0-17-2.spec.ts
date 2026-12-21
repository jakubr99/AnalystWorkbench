import { expect, test, type Page } from "@playwright/test";

/**
 * Poprawki 0.17.2 (test HIPO): zablokowane dodawanie pytań w storkach wstrzymanych/anulowanych/przekazanych, przełącznik
 * „Pokaż nieaktywne”, dwie karty „Pobierz nowe zgłoszenia / Sprawdź zmiany”, wyszarzony identyfikator powiązania z
 * projektu bez dostępu (iteracja-16) i ustawienia integracji w Administracji (iteracja-15). Własna storka testu.
 */

const SHOTS = process.env.AWB_SCREENSHOTS?.endsWith("poprawki-0-17-2") ? process.env.AWB_SCREENSHOTS : undefined;
const shot = async (page: Page, name: string, fullPage = true) => {
  if (SHOTS) await page.screenshot({ path: `${SHOTS}/${name}.png`, fullPage });
};

const ANALYST = "analityk.a@bank.example.com";
const ADMIN = "admin@bank.example.com";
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

test("storka wstrzymana: dodawanie pytań do biznesu zablokowane; skrzynka z dwiema kartami", async ({ page }) => {
  await page.setViewportSize({ width: 1400, height: 1000 });
  await loginAs(page, ANALYST);
  const k = await kred(page);
  const story = await (
    await page.request.post(`/api/v1/projects/${k.project}/artifacts`, {
      headers: k.headers,
      data: {
        type: "story",
        key: "PYT-01",
        title: "Blokada pytań w storce wstrzymanej",
        body: "<p>Jako Wnioskodawca chcę sprawdzić status wniosku, aby wiedzieć, na jakim jest etapie.</p>",
        status: "approved",
        step_id: k.step,
      },
    })
  ).json();
  const hold = await page.request.post(`/api/v1/artifacts/${story.id}/status`, { headers: k.headers, data: { status: "on_hold" } });
  expect(hold.status()).toBe(200);
  const refused = await page.request.post(`/api/v1/artifacts/${story.id}/questions`, {
    headers: k.headers,
    data: { text: "Czy to nadal aktualne?", addressees: [], priority: "sredni" },
  });
  expect(refused.status()).toBe(409);

  await page.goto(`${k.base}/integracje`);
  const inbox = page.getByRole("region", { name: "Z systemów do skrzynki propozycji" });
  await expect(inbox.getByRole("group", { name: "Nowe zgłoszenia z Jiry" })).toContainText("Zgłoszenia usunięte w Jirze znikają ze skrzynki");
  await expect(inbox.getByRole("group", { name: "Zmiany w powiązanych elementach" }).getByRole("button", { name: "Sprawdź zmiany" })).toBeVisible();
  await shot(page, "01-integracje-dwie-karty", false);

  await page.goto(`${k.base}`);
  await page.locator(".item[data-key='PYT-01']").first().click();
  const drawer = page.getByRole("dialog", { name: "Szczegóły artefaktu" });
  await drawer.getByRole("tab", { name: "Pytania do biznesu" }).click();
  await expect(drawer.getByRole("button", { name: "+ Dodaj pytanie" })).toBeDisabled();
  await shot(page, "03-pytania-zablokowane", false);
});

test("administrator: „Pokaż nieaktywne” jako przełącznik", async ({ page }) => {
  await page.setViewportSize({ width: 1400, height: 900 });
  await loginAs(page, ADMIN);
  const headers = { "X-User-Email": ADMIN };
  const stamp = Date.now();
  const created = await (
    await page.request.post("/api/v1/admin/users", { headers, data: { email: `nieaktywny.${stamp}@bank.example.com`, display_name: "Osoba nieaktywna" } })
  ).json();
  expect((await page.request.post(`/api/v1/admin/users/${created.id}/deactivate`, { headers })).status()).toBe(200);
  await page.goto("/ustawienia");
  await page.getByRole("tab", { name: "Użytkownicy" }).click();
  const pill = page.locator("label.toggle-pill", { hasText: "Pokaż nieaktywne" });
  await expect(pill).toBeVisible();
  await pill.click();
  await expect(page.getByText("Osoba nieaktywna")).toBeVisible();
  await shot(page, "02-uzytkownicy-pokaz-nieaktywne", false);
});
