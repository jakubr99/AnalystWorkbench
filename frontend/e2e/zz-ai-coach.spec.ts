import { expect, test, type Page } from "@playwright/test";
import { settle } from "./helpers";

/**
 * AI Coach (ADR-40) — porady liczone skryptem w panelu „Zużycie AI” i „Podsumuj z AI” (jedno zapytanie do mniejszego
 * modelu, tu w symulacji). Operacje do porad: trzy oceny tej samej storki zlecone przez API (powtórzenie → C03).
 */

const SHOTS = process.env.AWB_SCREENSHOTS?.endsWith("ai-coach") ? process.env.AWB_SCREENSHOTS : undefined;
const ANALYST = "analityk.a@bank.example.com";
const LEAD = "lider@bank.example.com";

async function loginAs(page: Page, email: string) {
  await page.addInitScript((e) => localStorage.setItem("awb.userEmail", e), email);
}

test("AI Coach: porady skryptu w panelu „Zużycie AI” i podsumowanie z AI na żądanie", async ({ page }) => {
  const headers = { "X-User-Email": ANALYST };
  const me = await (await page.request.get("/api/v1/me", { headers })).json();
  const ws = me.workspaces[0].id as string;
  const projects = await (await page.request.get(`/api/v1/workspaces/${ws}/projects`, { headers })).json();
  const project = projects.find((p: { key: string }) => p.key === "KRED").id as string;
  const stories = await (await page.request.get(`/api/v1/projects/${project}/artifacts`, { headers })).json();
  const story = stories.find((a: { key: string }) => a.key === "A-02");
  const draft = {
    artifact_id: story.id,
    step_id: story.step_id,
    title: story.title,
    body: story.body,
    acceptance_criteria: story.attributes?.acceptance_criteria ?? [],
    force: true,
  };
  for (let i = 0; i < 3; i++) {
    const r = await page.request.post(`/api/v1/projects/${project}/story-assist/quality`, { headers, data: draft });
    expect(r.ok()).toBeTruthy();
    const op = (await r.json()).operation.id as string;
    await expect
      .poll(async () => (await (await page.request.get(`/api/v1/story-assist/${op}`, { headers })).json()).operation.status, {
        timeout: 30_000,
      })
      .toBe("succeeded");
  }

  await loginAs(page, LEAD);
  await page.setViewportSize({ width: 1500, height: 1100 });
  await page.goto(`/w/${ws}/p/${project}/zuzycie-ai`);
  await settle(page);
  const coach = page.getByTestId("ai-coach");
  await expect(coach.getByRole("heading", { name: "AI Coach" })).toBeVisible();
  await expect(coach.getByTestId("coach-tip-C03")).toContainText("A-02");
  await expect(coach.getByTestId("coach-tip-C03")).toContainText("do poprawy");

  await coach.getByRole("button", { name: "Podsumuj z AI" }).click();
  const summary = coach.getByTestId("ai-coach-summary");
  await expect(summary).toContainText("Tryb symulacji", { timeout: 30_000 });
  await expect(summary.locator("li").first()).toContainText(/\(C0\d\)/); // krok opiera się na poradzie skryptu
  await expect(coach.getByRole("button", { name: "Podsumuj ponownie (AI)" })).toBeEnabled();
  if (SHOTS) await coach.screenshot({ path: `${SHOTS}/01-ai-coach.png` });
});
