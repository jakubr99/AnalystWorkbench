import { expect, test, type Page } from "@playwright/test";
import { settle } from "./helpers";

/**
 * Iteracja 10 — pomoc AI w edytorze storki (ADR-25), w trybie symulacji: ocena liczona skryptem (62 dla A-01 jak
 * w examples/.../02-jakosc-ba-story-quality.md), wynik z pamięci bez zapytania, kryteria ze statusem ustalenia,
 * przyjmij / popraw / odrzuć do szkicu, wersja z pochodzeniem AI, storka ze szkicu, „jak widzi model”, limit dzienny.
 */

const SHOTS = process.env.AWB_SCREENSHOTS?.endsWith("iteracja-10") ? process.env.AWB_SCREENSHOTS : undefined;
const shot = async (page: Page, name: string, fullPage = false) => {
  if (SHOTS) await page.screenshot({ path: `${SHOTS}/${name}.png`, fullPage });
};

async function loginAs(page: Page, email: string) {
  await page.addInitScript((e) => localStorage.setItem("awb.userEmail", e), email);
}

const ai = (page: Page) => page.getByRole("region", { name: "Pomoc AI" });
const drawer = (page: Page) => page.getByRole("dialog", { name: "Szczegóły artefaktu" });
const criteria = (page: Page) => page.getByLabel("Kryteria akceptacji (jedno w linii)");

async function editStory(page: Page, key: string) {
  await page.goto("/");
  await settle(page);
  await page.locator(`.item[data-key='${key}']`).click();
  await drawer(page).getByRole("button", { name: "Edytuj" }).click();
  await expect(page.getByRole("heading", { name: `Edycja storki ${key}` })).toBeVisible();
}

test("A-01: ocena AI 62/100 (skrypt + model), drugie kliknięcie z pamięci, kryteria ze statusem, zapis z pochodzeniem AI", async ({ page }) => {
  await loginAs(page, "analityk.a@bank.example.com");
  await page.setViewportSize({ width: 1600, height: 1100 });
  await editStory(page, "A-01");
  const panel = ai(page);
  const usage = panel.getByTestId("ai-usage");
  await expect(usage).toContainText("AI dziś:");
  const before = Number((await usage.innerText()).match(/(\d+)/)![1]);

  await panel.getByRole("button", { name: "Oceń storkę (AI)" }).click();
  const quality = panel.getByTestId("ai-result-quality");
  await expect(quality.getByTestId("ai-score")).toHaveText("62/100");
  const findings = quality.getByRole("list", { name: "Uwagi oceny" });
  await expect(findings.locator("li", { hasText: "Q02" })).toContainText("skrypt");
  await expect(findings.locator("li", { hasText: "Q05" })).toContainText("skrypt");
  await expect(findings.locator("li", { hasText: "Q09" })).toContainText("AI");
  await expect(quality).toContainText("sam skrypt: 70");
  await expect(quality.getByTestId("ai-change").first()).toContainText("Formularz wniosku ładuje się szybko.");
  await expect(usage).toContainText(String(before + 1));
  await shot(page, "01-ocena-storki");

  // Ta sama treść — wynik z pamięci, licznik bez zmian.
  await panel.getByRole("button", { name: "Oceń storkę (AI)" }).click();
  await expect(quality).toContainText("treść się nie zmieniła, bez nowego zapytania");
  await expect(usage).toContainText(String(before + 1));

  await panel.getByRole("button", { name: "Uzupełnij kryteria" }).click();
  const crit = panel.getByTestId("ai-result-criteria");
  const changes = crit.getByTestId("ai-change");
  await expect(changes).toHaveCount(3);
  await expect(changes.nth(0)).toContainText("potwierdzone · wynika z R-01");
  await expect(changes.nth(1)).toContainText("brzegowy");
  await expect(changes.nth(2)).toContainText("założenie · do potwierdzenia z biznesem");
  await shot(page, "02-propozycje-kryteriow");

  // Przyjęte kryteria nie mogą powtarzać warunku R-01 — inaczej zapis A-01 dodałby drugą grupę „Podobne do R-01”
  // w kandydatach do biblioteki, na której liczy iteracja-4.spec.ts (pliki e2e dzielą jedną bazę).
  await changes.nth(0).getByRole("button", { name: "Odrzuć" }).click();
  await changes.nth(0).getByLabel("Powód odrzucenia").selectOption("duplikat");
  await changes.nth(0).getByRole("button", { name: "Odrzuć propozycję" }).click();
  await expect(changes.nth(0)).toContainText("Powód: duplikat");
  await changes.nth(1).getByRole("button", { name: "Popraw" }).click();
  await changes.nth(1).getByLabel("Poprawiona treść").fill("Wnioskodawca widzi podsumowanie wniosku przed jego wysłaniem.");
  await changes.nth(1).getByRole("button", { name: "Przyjmij poprawione" }).click();
  await expect(criteria(page)).toHaveValue(/Wnioskodawca widzi podsumowanie wniosku przed jego wysłaniem/);
  await changes.nth(2).getByRole("button", { name: "Przyjmij" }).click();
  await expect(changes.nth(2)).toContainText("przyjęta do szkicu");
  await expect(changes.nth(2).getByRole("button", { name: "Zapytaj biznes o potwierdzenie" })).toBeVisible();
  await expect(criteria(page)).toHaveValue(/zapisanie danych się nie powiedzie/);
  await shot(page, "03-decyzje-w-szkicu");

  await page.getByRole("button", { name: "Zapisz" }).click();
  await expect(page.locator(".toast")).toContainText(/Zapisano wersję \d+/);
  await drawer(page).getByRole("tab", { name: "Historia zmian" }).click();
  await expect(drawer(page)).toContainText("zmiana z pomocą AI (2 z 3 propozycji przyjęte)");
});

test("nowa storka ze szkicu: „Jak widzi model” bez zapytania, szablon z polami do uzupełnienia", async ({ page }) => {
  await loginAs(page, "analityk.a@bank.example.com");
  await page.setViewportSize({ width: 1600, height: 1100 });
  await page.goto("/");
  await settle(page);
  await page.getByRole("button", { name: "Dodaj user story w kroku S5" }).click();
  await expect(page.getByRole("heading", { name: "Nowa user story" })).toBeVisible();
  await page.getByLabel("Szablon").selectOption({ label: "Formularz / ekran" });
  await expect(criteria(page)).toHaveValue(/Ekran wyświetla pola/);

  const panel = ai(page);
  await panel.getByRole("button", { name: "Zredaguj ze szkicu" }).click();
  await panel
    .getByLabel("Szkic storki (notatka w punktach, wklejony mail)")
    .fill(
      "Zmiana kwoty na ekranie oferty\n- Wnioskodawca chce zmienić kwotę na ekranie oferty\n" +
        "- nowa kwota nie może przekroczyć limitu z R-01\n- pytania: jan.kowalski@bank.example.com",
    );
  await panel.locator(".ai-sketch").getByRole("button", { name: "Jak widzi model" }).click();
  await expect(panel.getByTestId("ai-preview")).toContainText("[EMAIL-1]");
  await expect(panel.getByTestId("ai-preview")).not.toContainText("jan.kowalski");
  await expect(panel).toContainText("Zamaskowano: EMAIL × 1");
  await shot(page, "04-jak-widzi-model");

  await panel.getByRole("button", { name: "Zredaguj storkę" }).click();
  const draft = panel.getByTestId("ai-result-draft");
  await expect(draft.getByTestId("ai-change").first()).toContainText("Tytuł");
  await expect(draft).toContainText("Czego szkic nie mówi");
  await draft.getByRole("button", { name: /Przyjmij wszystkie/ }).click();
  await expect(page.getByLabel("Tytuł")).toHaveValue("Zmiana kwoty na ekranie oferty");
  await expect(page.getByRole("textbox", { name: "Treść", exact: true })).toContainText("{do uzupełnienia}");
  await expect(criteria(page)).toHaveValue(/nowa kwota nie może przekroczyć limitu z R-01/);
  await shot(page, "05-storka-ze-szkicu");
  await page.getByRole("button", { name: "Anuluj" }).click();
  await page.getByRole("button", { name: "Odrzuć zmiany" }).click();
});

test("po wyczerpaniu dziennego limitu przyciski AI są wyłączone z komunikatem po polsku", async ({ page }) => {
  await loginAs(page, "analityk.a@bank.example.com");
  await page.route("**/api/v1/ai/usage/today*", (route) =>
    route.fulfill({
      json: {
        used: 20,
        limit: 20,
        remaining: 0,
        blocked: true,
        resets_at: "2026-12-17T08:00:00Z",
        resets_at_label: "09:00",
        provider: "openai",
        free_plan: true,
      },
    }),
  );
  await page.setViewportSize({ width: 1600, height: 1000 });
  await editStory(page, "A-02");
  const panel = ai(page);
  await expect(panel.getByTestId("ai-usage")).toHaveText("AI dziś: 20 z 20 zapytań");
  await expect(panel.getByRole("alert")).toContainText("Limit darmowego AI na dziś wyczerpany, wróci o 09:00");
  await expect(panel).toContainText("wpisuj tylko dane fikcyjne");
  await expect(panel.getByRole("button", { name: "Oceń storkę (AI)" })).toBeDisabled();
  await expect(panel.getByRole("button", { name: "Uzupełnij kryteria" })).toBeDisabled();
  await shot(page, "06-limit-dzienny");
});
