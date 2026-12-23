import { expect, test, type Page } from "@playwright/test";
import { ensureUser, settle } from "./helpers";

/** Uwagi z przeglądu HIPO: klucz storki, panel podpowiedzi, filtr statusu, style pól, wycofany proces. */

const SHOTS = process.env.AWB_SCREENSHOTS?.endsWith("przeglad-hipo") ? process.env.AWB_SCREENSHOTS : undefined;
const shot = async (page: Page, name: string) => {
  if (SHOTS) await page.screenshot({ path: `${SHOTS}/${name}.png` });
};
const loginAs = (page: Page, email: string) => page.addInitScript((e) => localStorage.setItem("awb.userEmail", e), email);
const HIPO = "gracjan.dubowski@bank.example.com";
const ANALYST = "analityk.a@bank.example.com";
const ADMIN = "admin@bank.example.com";

test.use({ colorScheme: "dark", viewport: { width: 1400, height: 900 } });

test("nowa storka HIPO: klucz z przedrostkiem projektu; pytania i uwagi nie są rozciągnięte", async ({ page }) => {
  await loginAs(page, HIPO);
  await page.goto("/");
  await settle(page);
  await page.getByRole("button", { name: "+ Dodaj user story" }).click();
  await expect(page.getByLabel("Klucz")).toHaveValue("H-08");
  await expect(page.getByText("Podpowiedź: przedrostek storek projektu i najbliższy wolny numer.")).toBeVisible();
  await shot(page, "01-klucz-nowej-storki");

  await page.getByLabel("Tytuł").fill("Wycena nieruchomości");
  await page.getByRole("textbox", { name: "Treść" }).fill("Jako klient chcę szybko podać dochód z najmu, aby dostać ofertę.");
  await page.getByLabel("Krok procesu").selectOption({ label: "S4 · Nieruchomości" });
  const assist = page.getByRole("complementary", { name: "Podpowiedzi" });
  const question = assist.getByRole("button", { name: /^H-04 #/ }).first();
  await expect(question).toBeVisible();
  const row = question.locator("xpath=..");
  const [q, r] = [(await question.boundingBox())!, (await row.boundingBox())!];
  expect(q.x - r.x).toBeLessThan(16); // klucz pytania przy lewej krawędzi, nie na środku
  await question.scrollIntoViewIfNeeded();
  await shot(page, "02-pytania-i-uwagi");
  await page.getByRole("button", { name: "Anuluj" }).click();
  await page.getByRole("button", { name: "Odrzuć zmiany" }).click();
});

test("tablica: status filtrują tylko chipy, wybrany chip jest czytelny", async ({ page }) => {
  await loginAs(page, ANALYST);
  await page.goto("/");
  await settle(page);
  const approved = page.getByRole("group", { name: "Filtr statusu" }).getByRole("button", { name: /^zatwierdzona/ });
  await approved.click();
  await expect(approved).toHaveAttribute("aria-pressed", "true");
  await shot(page, "03-filtr-statusu-po");
});

test("Integracje i Administracja: odstęp nagłówka i wystylizowane pola", async ({ page }) => {
  await loginAs(page, ANALYST);
  await page.goto("/");
  await settle(page);
  await page.getByRole("navigation", { name: "Sekcje" }).getByRole("link", { name: "Integracje" }).click();
  const inbox = page.getByRole("region", { name: "Z systemów do skrzynki propozycji" });
  await expect(inbox.getByRole("heading", { level: 2 })).toHaveCSS("margin-top", "0px");
  await shot(page, "04-integracje-skrzynka");

  await page.evaluate((e) => localStorage.setItem("awb.userEmail", e), ADMIN);
  await page.addInitScript((e) => localStorage.setItem("awb.userEmail", e), ADMIN);
  await page.setViewportSize({ width: 1400, height: 1200 });
  await page.goto("/ustawienia");
  await page.getByRole("navigation", { name: "Struktura" }).getByRole("button", { name: /^KRED ·/ }).click();
  const jira = page.getByRole("textbox", { name: "Klucz projektu w Jirze" });
  await expect(jira).toHaveCSS("border-top-left-radius", "8px");
  await expect(page.getByRole("checkbox", { name: "pokaż wycofane" })).toHaveCSS("appearance", "none");
  await shot(page, "05-administracja-pola");
});

test("wycofany proces z nieaktywnym liderem: dopisek przy liderze, przywrócenie wymaga lidera z zespołu", async ({ page, request }) => {
  const headers = { "X-User-Email": ADMIN };
  const api = async (method: "get" | "post" | "put" | "patch", url: string, data?: object) => {
    const res = await request[method](`/api/v1${url}`, { headers, data });
    expect(res.ok(), `${method} ${url}: ${res.status()}`).toBeTruthy();
    return res.json();
  };
  await ensureUser(request, "byly.lider@bank.example.com", "Były Lider");
  const workspaces: { projects: { key: string; id: string; team: { id: string } }[] }[] = await api("get", "/admin/workspaces");
  const project = workspaces.flatMap((w) => w.projects).find((p) => p.key === "KRED")!;
  const member = await api("put", `/teams/${project.team.id}/members`, { email: "byly.lider@bank.example.com", role: "analyst" });
  const proc = await api("post", `/projects/${project.id}/processes`, { name: "Proces próbny", steps: [{ code: "P1", name: "Start" }] });
  await api("put", `/processes/${proc.id}/lead`, { user_id: member.user.id });
  await api("patch", `/processes/${proc.id}`, { archived: true });
  await api("post", `/admin/users/${member.user.id}/deactivate`);

  await loginAs(page, ADMIN);
  await page.goto("/ustawienia");
  await page.getByRole("checkbox", { name: "pokaż wycofane" }).check();
  await page.getByRole("navigation", { name: "Struktura" }).getByRole("button", { name: /Proces próbny/ }).click();
  const detail = page.getByRole("region", { name: "Proces Proces próbny" });
  await expect(detail.getByRole("group", { name: "Lider procesu" })).toContainText("konto nieaktywne");
  await detail.getByRole("button", { name: "Przywróć" }).click();
  await expect(detail.getByText(/nie należy do zespołu projektu/)).toBeVisible();
  await shot(page, "06-nieaktywny-lider");

  // To, co każe komunikat: „bez lidera”, potem przywrócenie.
  await detail.getByRole("button", { name: "Zmień lidera" }).click();
  await detail.getByRole("button", { name: "Zapisz lidera" }).click();
  await expect(detail.getByRole("group", { name: "Lider procesu" })).toContainText("nie wskazano");
  await detail.getByRole("button", { name: "Przywróć" }).click();
  await expect(detail.getByRole("button", { name: "Wycofaj proces" })).toBeVisible();
  await api("patch", `/processes/${proc.id}`, { archived: true }); // nie zostawiamy aktywnego procesu kolejnym testom
});
