import { expect, test } from "@playwright/test";

/**
 * Klucz zgłoszenia z Jiry przy storce (ADR-39). Scenariusz tworzy własną storkę i przekazuje ją do (symulowanej) Jiry;
 * numeru zgłoszenia nie zakłada. Storka KLJ-01 zostaje w KRED, dlatego plik ma przedrostek „zz-” (biegnie pod koniec);
 * powiązanie z Jirą na końcu odłącza.
 */

const SHOTS = process.env.AWB_SCREENSHOTS?.endsWith("klucz-z-jiry") ? process.env.AWB_SCREENSHOTS : undefined;

test("Tablica pokazuje klucz z Jiry obok klucza storki i szuka po nim", async ({ page }) => {
  const email = "analityk.a@bank.example.com";
  await page.addInitScript((e) => localStorage.setItem("awb.userEmail", e), email);
  const headers = { "X-User-Email": email };
  const get = async (url: string) => (await page.request.get(`/api/v1${url}`, { headers })).json();
  const ws = (await get("/me")).workspaces[0].id;
  const project = (await get(`/workspaces/${ws}/projects`)).find((p: { key: string }) => p.key === "KRED").id;
  const process = (await get(`/projects/${project}/processes`))[0];
  const story = await (
    await page.request.post(`/api/v1/projects/${project}/artifacts`, {
      headers,
      data: {
        type: "story",
        key: "KLJ-01",
        title: "Potwierdzenie złożenia wniosku e-mailem",
        attributes: { acceptance_criteria: ["E-mail wychodzi po złożeniu wniosku."] },
        status: "approved",
        step_id: process.steps[0].id,
      },
    })
  ).json();
  await page.request.post(`/api/v1/artifacts/${story.id}/integrations/jira/send`, { headers, data: {} });
  // Zadanie z kolejki wysyła wątek roboczy.
  await expect.poll(async () => (await get(`/artifacts/${story.id}`)).jira?.key, { timeout: 20_000 }).toMatch(/^KRED-\d+$/);
  const jira: string = (await get(`/artifacts/${story.id}`)).jira.key;

  await page.goto(`/w/${ws}/p/${project}/proc/${process.id}`);
  const row = page.locator(".item[data-key='KLJ-01']");
  await expect(row.locator(".jira-key")).toHaveText(jira); // symulacja: sam tekst, bez odnośnika
  await expect(row.locator("a")).toHaveCount(0);
  if (SHOTS) await page.screenshot({ path: `${SHOTS}/01-tablica.png` });

  await page.getByRole("searchbox", { name: "Szukaj na tablicy" }).fill(jira.toLowerCase());
  await expect(page.locator(".item[data-key]")).toHaveCount(1);
  if (SHOTS) await page.screenshot({ path: `${SHOTS}/02-szukaj-po-kluczu-z-jiry.png` });

  // Wiersz nadal otwiera panel — także z klawiatury.
  await row.getByRole("button", { name: /^KLJ-01 / }).press("Enter");
  await expect(page.getByRole("dialog", { name: "Szczegóły artefaktu" })).toContainText(jira);

  const links = await get(`/projects/${project}/integrations/links`);
  const link = links.find((l: { external_id: string }) => l.external_id === jira);
  await page.request.delete(`/api/v1/integrations/links/${link.id}`, { headers });
});

test("Klucz z Jiry pojawia się na tablicy bez odświeżania, także po zamknięciu panelu zaraz po przekazaniu", async ({ page }) => {
  const email = "analityk.a@bank.example.com";
  await page.addInitScript((e) => localStorage.setItem("awb.userEmail", e), email);
  const headers = { "X-User-Email": email };
  const get = async (url: string) => (await page.request.get(`/api/v1${url}`, { headers })).json();
  const ws = (await get("/me")).workspaces[0].id;
  const project = (await get(`/workspaces/${ws}/projects`)).find((p: { key: string }) => p.key === "KRED").id;
  const process = (await get(`/projects/${project}/processes`))[0];
  await page.request.post(`/api/v1/projects/${project}/artifacts`, {
    headers,
    data: {
      type: "story",
      key: "KLJ-02",
      title: "Potwierdzenie odrzucenia wniosku e-mailem",
      attributes: { acceptance_criteria: ["E-mail wychodzi po odrzuceniu wniosku."] },
      status: "approved",
      step_id: process.steps[0].id,
    },
  });

  await page.goto(`/w/${ws}/p/${project}/proc/${process.id}`);
  const row = page.locator(".item[data-key='KLJ-02']");
  await row.click();
  const drawer = page.getByRole("dialog", { name: "Szczegóły artefaktu" });
  await drawer.getByRole("button", { name: "Przekaż do Jiry" }).click();
  await drawer.getByRole("button", { name: "Zamknij" }).click();
  // Panel jest zamknięty, zanim wątek roboczy wyśle zadanie — tablica musi odświeżyć się sama.
  await expect(row.locator(".jira-key")).toHaveText(/^KRED-\d+$/, { timeout: 20_000 });

  const jira = await row.locator(".jira-key").textContent();
  const links = await get(`/projects/${project}/integrations/links`);
  const link = links.find((l: { external_id: string }) => l.external_id === jira);
  await page.request.delete(`/api/v1/integrations/links/${link.id}`, { headers });
});

test("Licznik „Wszystkie statusy” obejmuje storki bez kroku", async ({ page }) => {
  const email = "analityk.a@bank.example.com";
  await page.addInitScript((e) => localStorage.setItem("awb.userEmail", e), email);
  const headers = { "X-User-Email": email };
  const get = async (url: string) => (await page.request.get(`/api/v1${url}`, { headers })).json();
  const ws = (await get("/me")).workspaces[0].id;
  const project = (await get(`/workspaces/${ws}/projects`)).find((p: { key: string }) => p.key === "KRED").id;
  const process = (await get(`/projects/${project}/processes`))[0];
  await page.request.post(`/api/v1/projects/${project}/artifacts`, {
    headers,
    data: { type: "story", key: "KLJ-03", title: "Storka bez kroku" },
  });

  await page.goto(`/w/${ws}/p/${project}/proc/${process.id}`);
  await expect(page.locator("#bez-kroku .item[data-key='KLJ-03']")).toBeVisible();
  const all = Number(await page.getByRole("button", { name: /^Wszystkie statusy/ }).locator(".n").textContent());
  await page.getByRole("searchbox", { name: "Szukaj na tablicy" }).fill("KLJ-03");
  await expect(page.getByText(`Widać 1 z ${all} storek`)).toBeVisible();
});
