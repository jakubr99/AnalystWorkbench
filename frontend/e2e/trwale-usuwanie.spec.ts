import { expect, test, type APIRequestContext, type Page } from "@playwright/test";

/**
 * Trwałe usuwanie przestrzeni, projektów i procesów przez administratora (ADR-35). Test zakłada własną przestrzeń,
 * żeby nie ruszać danych przykładowych, z których korzystają inne scenariusze.
 */

const ADMIN = "admin@bank.example.com";
const LEAD = "lider@bank.example.com";
const SHOTS = process.env.AWB_SCREENSHOTS?.endsWith("trwale-usuwanie") ? process.env.AWB_SCREENSHOTS : undefined;
const shot = async (page: Page, name: string) => {
  if (SHOTS) await page.screenshot({ path: `${SHOTS}/${name}.png`, fullPage: false });
};

async function call(request: APIRequestContext, path: string, data: object, user = ADMIN) {
  const res = await request.post(`/api/v1${path}`, { headers: { "X-User-Email": user }, data });
  expect(res.ok(), await res.text()).toBeTruthy();
  return res.json();
}

test("administrator trwale usuwa proces, projekt i przestrzeń po wpisaniu nazwy", async ({ page, request }) => {
  const teams = await (await request.get("/api/v1/teams", { headers: { "X-User-Email": ADMIN } })).json();
  const team = teams.find((t: { name: string }) => t.name === "Zespół analityków kredytowych");
  const ws = await call(request, "/workspaces", { name: "Departament próbny", slug: `probny-${Date.now()}` });
  const project = await call(request, `/workspaces/${ws.id}/projects`, { key: "PROBNY", name: "Karta kredytowa", team_id: team.id });
  const process = await call(request, `/projects/${project.id}/processes`, {
    name: "Wydanie karty",
    steps: [{ code: "S1", name: "Wniosek" }],
  });
  const artifacts = `/projects/${project.id}/artifacts`;
  for (const n of [1, 2])
    await call(request, artifacts, { type: "story", key: `Z-0${n}`, title: `Storka karty ${n}`, step_id: process.steps[0].id }, LEAD);
  await call(request, artifacts, { type: "rule", key: "R-K1", title: "Limit karty" }, LEAD);

  await page.addInitScript((email) => localStorage.setItem("awb.userEmail", email), ADMIN);
  await page.goto("/ustawienia");
  const tree = page.getByRole("navigation", { name: "Struktura" });
  const dialog = page.getByRole("alertdialog");
  const confirm = dialog.getByRole("button", { name: "Usuń trwale" });

  // Proces: znikają jego storki, element biblioteki projektu zostaje.
  await tree.getByRole("button", { name: /^Wydanie karty/ }).click();
  await page.getByRole("button", { name: "Usuń proces" }).click();
  await expect(dialog).toContainText("2 storki");
  await expect(dialog).not.toContainText("element biblioteki");
  await dialog.getByRole("button", { name: "Anuluj" }).click();
  await expect(tree.getByRole("button", { name: /^Wydanie karty/ })).toBeVisible();
  await page.getByRole("button", { name: "Usuń proces" }).click();
  await dialog.getByLabel("Nazwa do potwierdzenia").fill("Wydanie karty");
  await confirm.click();
  await expect(tree.getByRole("button", { name: /^Wydanie karty/ })).toHaveCount(0);
  await expect(page.getByRole("region", { name: "Projekt PROBNY" })).toBeVisible();

  // Projekt: przycisk działa dopiero po przepisaniu nazwy.
  await tree.getByRole("button", { name: /^PROBNY/ }).click();
  await page.getByRole("button", { name: "Usuń projekt" }).click();
  await expect(dialog).toContainText("1 element biblioteki");
  await expect(confirm).toBeDisabled();
  await dialog.getByLabel("Nazwa do potwierdzenia").fill("Karta");
  await expect(confirm).toBeDisabled();
  await dialog.getByLabel("Nazwa do potwierdzenia").fill("Karta kredytowa");
  await expect(confirm).toBeEnabled();
  await confirm.click();
  await expect(tree.getByRole("button", { name: /^PROBNY/ })).toHaveCount(0);

  await tree.getByRole("button", { name: /^Departament próbny/ }).click();
  await page.getByRole("button", { name: "Usuń przestrzeń" }).click();
  await expect(dialog).toContainText("brak zawartości");
  await dialog.getByLabel("Nazwa do potwierdzenia").fill("Departament próbny");
  await confirm.click();
  await expect(tree.getByRole("button", { name: /^Departament próbny/ })).toHaveCount(0);

  await page.getByText(/^Trwale usunięte \(/).click();
  const log = page.getByRole("list", { name: "Trwale usunięte" });
  await expect(log).toContainText("Trwale usunięto przestrzeń „Departament próbny”");
  await expect(log).toContainText("Administrator systemu");
  await log.scrollIntoViewIfNeeded();
  await shot(page, "02-slad-usuniec");

  // Okno na danych przykładowych — tylko podgląd, bez usuwania.
  await tree.getByRole("button", { name: /^KRED/ }).click();
  await page.getByRole("button", { name: "Usuń projekt" }).click();
  await dialog.getByLabel("Nazwa do potwierdzenia").fill("Cyfrowy kredyt");
  await shot(page, "01-okno-usuwania-projektu");
  await dialog.getByRole("button", { name: "Anuluj" }).click();
  await expect(tree.getByRole("button", { name: /^KRED/ })).toBeVisible();
});
