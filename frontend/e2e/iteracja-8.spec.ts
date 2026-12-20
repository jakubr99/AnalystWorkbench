import { expect, test, type Page } from "@playwright/test";

/**
 * Iteracja 8 — storki z transkryptów (ADR-19, ADR-20): źródło (przykładowy transkrypt), podgląd „jak widzi model”,
 * ekstrakcja w tle w trybie symulacji, skrzynka propozycji (akceptuj, popraw i akceptuj, odrzuć, zbiorczo),
 * pochodzenie storki w panelu i znacznik AI w historii.
 */

const SHOTS = process.env.AWB_SCREENSHOTS?.endsWith("iteracja-8") ? process.env.AWB_SCREENSHOTS : undefined;
const shot = async (page: Page, name: string, fullPage = true) => {
  if (SHOTS) await page.screenshot({ path: `${SHOTS}/${name}.png`, fullPage });
};

const ANALYST = "analityk.a@bank.example.com";

async function loginAs(page: Page, email: string) {
  await page.addInitScript((e) => localStorage.setItem("awb.userEmail", e), email);
}

async function kred(page: Page) {
  const headers = { "X-User-Email": ANALYST };
  const me = await (await page.request.get("/api/v1/me", { headers })).json();
  const ws = me.workspaces[0].id as string;
  const projects = await (await page.request.get(`/api/v1/workspaces/${ws}/projects`, { headers })).json();
  const project = projects.find((p: { key: string }) => p.key === "KRED");
  return { ws, project: project.id as string, base: `/w/${ws}/p/${project.id}` };
}

const nav = (page: Page) => page.getByRole("navigation", { name: "Sekcje" });
const card = (page: Page, title: string) => page.getByRole("article", { name: new RegExp(title) });

test("transkrypt warsztatu → propozycje AI → decyzje analityka → storka z pochodzeniem", async ({ page }) => {
  await loginAs(page, ANALYST);
  const k = await kred(page);
  await page.goto(`${k.base}/zrodla`);
  await expect(page.locator("footer")).toContainText("AI: tryb symulacji");

  // źródło: przykładowy transkrypt spotkania
  await page.getByRole("tab", { name: "Z Teams (symulacja)" }).click();
  const example = page.locator(".example-list li", { hasText: "Warsztat" }).first();
  await shot(page, "01-zrodla-przykladowe-transkrypty");
  await example.getByRole("button", { name: "Wczytaj" }).click();
  await expect(page).toHaveURL(/\/zrodla\/[0-9a-f-]+$/);
  await expect(page.locator(".fragments li")).toHaveCount(31);
  await expect(page.getByRole("heading", { level: 1 })).toContainText("Warsztat");
  const sourceTitle = ((await page.getByRole("heading", { level: 1 }).textContent()) ?? "").trim();

  // jak widzi model: dane osobowe zamaskowane
  await page.getByRole("button", { name: "Jak widzi model" }).click();
  await expect(page.getByRole("note")).toContainText("Zamaskowano:");
  await expect(page.locator(".fragments")).toContainText("[OSOBA-");
  await shot(page, "02-zrodlo-jak-widzi-model");
  await page.getByRole("button", { name: "Oryginał" }).click();

  // ekstrakcja w tle (symulacja: nagranie odpowiedzi modelu)
  await page.getByRole("button", { name: "Wyodrębnij propozycje" }).click();
  const result = page.locator(".op-result");
  await expect(result).toContainText("Ekstrakcja ze źródła: zakończona", { timeout: 20_000 });
  await expect(result).toContainText("8 propozycji, 1 odrzucone przez walidację");
  await result.getByText("Odrzucone przez walidację (1)").click();
  await expect(result).toContainText("Wniosek wygasa po 30 dniach");
  await expect(page.locator("article.proposal")).toHaveCount(8);
  await shot(page, "03-zrodlo-wynik-ekstrakcji");

  // skrzynka propozycji z licznikiem w nawigacji
  await expect(nav(page).getByRole("link", { name: /Źródła i propozycje/ })).toContainText("8");
  await nav(page).getByRole("link", { name: /Źródła i propozycje/ }).click();
  await page.getByRole("navigation", { name: "Widoki zakładki AI" }).getByRole("link", { name: /Propozycje/ }).click();
  await expect(page).toHaveTitle(/^Propozycje \(8\) — Analyst Workbench$/);
  const update = card(page, "Prezentacja oferty");
  await expect(update).toContainText("możliwa aktualizacja");
  await expect(update.locator(".upd-list ins, .diff-text ins").first()).toBeVisible();
  await shot(page, "04-skrzynka-propozycji");

  // akceptacja nowej storki z wybranym krokiem
  const save = card(page, "Zapisanie i wznowienie przerwanego wniosku");
  await expect(save.locator("blockquote").first()).toBeVisible();
  await save.getByRole("combobox", { name: /Krok procesu/ }).selectOption({ index: 1 });
  await save.getByRole("button", { name: "Akceptuj", exact: true }).click();
  // klucz z inicjałem właściciela (A-xx), jak podpowiada formularz nowej storki
  await expect(page.getByRole("status")).toContainText(/Zaakceptowano: A-\d+\./);
  const key = /A-\d+/.exec((await page.getByRole("status").textContent()) ?? "")![0];
  await expect(save).toHaveCount(0);

  // popraw i akceptuj: okno zamyka się tylko przyciskiem
  const remind = card(page, "Przypomnienie o niedokończonym wniosku");
  await remind.getByRole("button", { name: "Popraw i akceptuj" }).click();
  const dialog = page.getByRole("dialog", { name: "Popraw propozycję" });
  await dialog.getByLabel("Tytuł").fill("Przypomnienie o niedokończonym wniosku (push i e-mail)");
  await shot(page, "05-popraw-i-akceptuj");
  await dialog.getByRole("button", { name: "Zapisz i akceptuj" }).click();
  await expect(dialog).toHaveCount(0);
  await expect(page.getByRole("status")).not.toContainText(key);
  await expect(page.getByRole("status")).toContainText(/Zaakceptowano: A-\d+\./);

  // odrzucenie z powodem
  const marketing = card(page, "komunikacja marketingow");
  await marketing.getByRole("button", { name: "Odrzuć" }).click();
  await marketing.getByLabel("Powód odrzucenia").selectOption("już zadane");
  await marketing.getByRole("button", { name: "Odrzuć propozycję" }).click();
  await expect(page.getByRole("status")).toContainText("Odrzucono propozycję");

  // zbiorczo: dwa pytania do biznesu
  await card(page, "2 s \\(p95\\)").getByRole("checkbox").check();
  await card(page, "dowód osobisty").getByRole("checkbox").check();
  await page.getByRole("button", { name: "Akceptuj zaznaczone (2)" }).click();
  await expect(page.getByRole("status")).toContainText("Zaakceptowano: 2 propozycje");
  await expect(page.locator("article.proposal")).toHaveCount(3);

  // wszystkie decyzje: stany i kto zdecydował
  await page.getByRole("button", { name: "Wszystkie", exact: true }).click();
  // tylko to źródło — inne scenariusze (np. iteracja 11) mogą mieć w projekcie własne rozstrzygnięte propozycje
  await page.getByRole("combobox", { name: "Źródło" }).selectOption({ label: sourceTitle });
  await expect(page.locator("article.proposal")).toHaveCount(8);
  await expect(card(page, "komunikacja marketingow")).toContainText("odrzucona");
  await expect(card(page, "komunikacja marketingow")).toContainText("już zadane");
  await expect(card(page, "Przypomnienie o niedokończonym wniosku")).toContainText("zaakceptowana z poprawką");
  await shot(page, "06-skrzynka-wszystkie-decyzje");

  // pochodzenie storki w panelu + znacznik AI w historii
  await card(page, "Zapisanie i wznowienie przerwanego wniosku").getByRole("button", { name: key }).click();
  const drawer = page.getByRole("dialog", { name: "Szczegóły artefaktu" });
  await expect(drawer.getByRole("heading", { level: 2 })).toContainText(key);
  const provenance = drawer.getByRole("region", { name: "Pochodzenie z AI" });
  await expect(provenance).toContainText("Wersja 1");
  await expect(provenance).toContainText("symulacja (nagranie)");
  await expect(provenance.locator("blockquote").first()).toBeVisible();
  await shot(page, "07-panel-pochodzenie-storki", false);
  await drawer.getByRole("tab", { name: "Historia zmian" }).click();
  await expect(drawer.locator(".h-row .chip.ai").first()).toBeVisible();

  // cytat prowadzi do fragmentu źródła
  await provenance.locator("blockquote a").first().click();
  await expect(page).toHaveURL(/\/zrodla\/[0-9a-f-]+#F-\d{3}$/);
  await expect(page.locator(".fragments li.hl")).toHaveCount(1);
});
