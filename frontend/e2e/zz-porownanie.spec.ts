import { expect, test, type Page } from "@playwright/test";
import { settle } from "./helpers";

/** 0.8.4: porównanie „Wymagają uwagi” renderuje tabele i inne elementy, a różnice są podświetlone. Nie zależy od innych plików. */

const SHOTS = process.env.AWB_SCREENSHOTS?.endsWith("porownanie-confluence") ? process.env.AWB_SCREENSHOTS : undefined;
const shot = async (page: Page, name: string) => {
  if (SHOTS) await page.screenshot({ path: `${SHOTS}/${name}.png`, fullPage: true });
};

test("porównanie strony z Confluence zachowuje tabelę i koloruje różnice", async ({ page }) => {
  const email = "analityk.a@bank.example.com";
  await page.addInitScript((e) => localStorage.setItem("awb.userEmail", e), email);
  // Element biblioteki powiązany ze stroną „Słownik pojęć” (od iteracji 14 nie ma importu strony do biblioteki —
  // powiązanie zakłada analityk; tu przez API, z własnym elementem testu).
  const headers = { "X-User-Email": email };
  const me = await (await page.request.get("/api/v1/me", { headers })).json();
  const projects = await (await page.request.get(`/api/v1/workspaces/${me.workspaces[0].id}/projects`, { headers })).json();
  const project = projects.find((p: { key: string }) => p.key === "KRED").id as string;
  // Treść elementu = treść strony (jak po dawnym imporcie), żeby po obu stronach porównania była tabela.
  const pageItem = await (await page.request.get(`/api/v1/projects/${project}/integrations/confluence/items/98330`, { headers })).json();
  const term = await (
    await page.request.post(`/api/v1/projects/${project}/artifacts`, {
      headers,
      data: { type: "term", key: "POR-01", title: "Słownik pojęć — kredyty detaliczne", body: pageItem.body_html },
    })
  ).json();
  const link = await page.request.post(`/api/v1/projects/${project}/integrations/confluence/items/98330/link`, {
    headers,
    data: { artifact_id: term.id },
  });
  expect(link.ok()).toBeTruthy();
  await page.goto("/");
  await settle(page);
  await page.getByRole("navigation", { name: "Sekcje" }).getByRole("link", { name: "Integracje" }).click();
  await page.getByRole("tab", { name: "Confluence" }).click();
  await page.getByRole("list", { name: "Elementy w Confluence" }).getByRole("listitem").filter({ hasText: "Słownik pojęć" }).click();
  const preview = page.getByRole("article", { name: "Podgląd w Confluence" });
  await preview.getByRole("button", { name: "Symuluj zmianę w Confluence" }).click();
  const row = page.getByRole("region", { name: "Powiązania i synchronizacja" }).locator(".ext-link").filter({ hasText: "Słownik pojęć" });
  const diff = row.locator('[aria-label="Różnice między AWB a systemem"]');
  await diff.locator("> summary").click(); // różnice są domyślnie zwinięte
  await expect(diff.locator("table").first()).toBeVisible(); // tabela jest tabelą, nie tekstem
  await expect(diff.locator("table")).toHaveCount(2);
  await expect(diff.locator("mark.diff-add").first()).toBeVisible();
  await shot(page, "01-porownanie-tabela");
});
