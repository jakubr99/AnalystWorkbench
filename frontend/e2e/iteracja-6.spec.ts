import { expect, test, type Page } from "@playwright/test";
import { settle, ensureUser } from "./helpers";

/** Iteracja 6 — panel administracji jako hierarchia Przestrzeń → Projekt → Proces, liderzy przy procesach (ADR-17), zespół w projekcie (ADR-18). */

const SHOTS = process.env.AWB_SCREENSHOTS?.endsWith("iteracja-6") ? process.env.AWB_SCREENSHOTS : undefined;
const shot = async (page: Page, name: string, fullPage = true) => {
  if (SHOTS) await page.screenshot({ path: `${SHOTS}/${name}.png`, fullPage });
};

async function loginAs(page: Page, email: string) {
  await page.addInitScript((e) => localStorage.setItem("awb.userEmail", e), email);
}

const tree = (page: Page) => page.getByRole("navigation", { name: "Struktura" });
const detail = (page: Page) => page.getByRole("region", { name: "Szczegóły" });
const node = (page: Page, name: string | RegExp) => tree(page).getByRole("button", { name });

test("administrator: przestrzeń, projekt i proces w drzewie, lider przy procesie", async ({ page, context, request }) => {
  // zespół (ADR-18) zakładany przez API — ekran zespołów sprawdza iteracja-7.spec.ts; konto lidera — administrator
  await ensureUser(request, "lider.kart@bank.example.com", "Lider zespołu kart");
  await request.post("/api/v1/teams", {
    headers: { "X-User-Email": "admin@bank.example.com" },
    data: { name: "Zespół kart", leader: { email: "lider.kart@bank.example.com", display_name: "Lider zespołu kart" } },
  });
  await loginAs(page, "admin@bank.example.com");
  await page.goto("/ustawienia");

  // dane przykładowe: proces ma lidera; szczegóły pierwszej przestrzeni otwarte od razu
  await expect(node(page, /Wniosek kredytowy online.*lider: Lider zespołu analityków/)).toBeVisible();
  await node(page, /Wniosek kredytowy online/).click();
  await expect(detail(page).getByRole("navigation", { name: "Ścieżka" })).toContainText("Departament Kredytów Detalicznych › KRED › Wniosek kredytowy online");
  await expect(detail(page).getByRole("group", { name: "Lider procesu" })).toContainText("Lider zespołu analityków");
  await shot(page, "01-administracja-proces");

  await page.getByRole("button", { name: "+ Nowa przestrzeń" }).click();
  const wsForm = page.getByRole("form", { name: "Nowa przestrzeń" });
  await wsForm.getByLabel("Nazwa przestrzeni").fill("Departament Kart");
  await wsForm.getByRole("button", { name: "Utwórz przestrzeń" }).click();
  const ws = page.getByRole("region", { name: "Przestrzeń Departament Kart" });
  await expect(ws).toContainText("brak — przypisz zespoły w projektach");

  await ws.getByRole("button", { name: "+ Nowy projekt" }).click();
  await ws.getByLabel("Klucz").fill("KART");
  await ws.getByLabel("Nazwa projektu").fill("Karta kredytowa online");
  await ws.getByRole("combobox", { name: "Zespół", exact: true }).selectOption({ label: "Zespół kart" });
  await ws.getByRole("button", { name: "Utwórz projekt" }).click();
  const project = page.getByRole("region", { name: "Projekt KART" });
  await project.getByRole("button", { name: "+ Nowy proces" }).click();
  await project.getByLabel("Nazwa procesu").fill("Wniosek o kartę");
  await project.getByLabel(/Kroki procesu/).fill("Złożenie wniosku\nDecyzja\nWeryfikacja");
  await project.getByRole("button", { name: /Utwórz proces/ }).click();

  const proc = page.getByRole("region", { name: "Proces Wniosek o kartę" });
  await expect(node(page, /Wniosek o kartę.*bez lidera/)).toBeVisible();
  await proc.getByRole("button", { name: "Przesuń wyżej: S3" }).click();
  await expect(proc.locator(".admin-steps li").nth(1)).toContainText("Weryfikacja");
  await proc.getByLabel("Nazwa nowego kroku").fill("Wydanie karty");
  await proc.getByRole("button", { name: "+ Dodaj krok" }).click();
  await expect(proc.locator(".admin-steps li")).toHaveCount(4);

  await proc.getByRole("button", { name: "Wskaż lidera" }).click();
  const leadForm = proc.getByRole("form", { name: "Wskaż lidera procesu" });
  await leadForm.getByLabel("Osoba z zespołu").selectOption({ label: "Lider zespołu kart (lider.kart@bank.example.com)" });
  await leadForm.getByRole("button", { name: "Zapisz lidera" }).click();
  await expect(proc.getByRole("group", { name: "Lider procesu" })).toContainText("Lider zespołu kart");
  await expect(node(page, /Wniosek o kartę.*lider: Lider zespołu kart/)).toBeVisible();
  await shot(page, "02-nowy-proces-z-liderem");

  await detail(page).getByRole("navigation", { name: "Ścieżka" }).getByRole("button", { name: "Departament Kart" }).click();
  await expect(ws).toContainText("Lider zespołu kart");
  await expect(ws).toContainText("1 osoba");

  // lider procesu: przestrzeń w swoim menu, rola lidera w zespole, edycja kroków swojego procesu
  const lead = await context.newPage();
  await lead.addInitScript(() => localStorage.setItem("awb.userEmail", "lider.kart@bank.example.com"));
  await lead.goto("/");
  await settle(lead);
  await lead.getByRole("navigation", { name: "Sekcje" }).getByRole("link", { name: "Zespół" }).click();
  await expect(lead.locator(".team-row[data-email='lider.kart@bank.example.com']")).toBeVisible();
  const mine = lead.getByRole("group", { name: "Proces Wniosek o kartę" });
  await expect(mine).toContainText("prowadzisz");
  await mine.getByRole("button", { name: "Kroki procesu" }).click();
  await mine.getByLabel("Nazwa nowego kroku").fill("Aktywacja karty");
  await mine.getByRole("button", { name: "+ Dodaj krok" }).click();
  await expect(mine.locator(".admin-steps li")).toHaveCount(5);
  await lead.getByRole("region", { name: "Procesy i ich liderzy" }).scrollIntoViewIfNeeded();
  await shot(lead, "03-zespol-procesy-i-liderzy", false);
});

test("administrator wycofuje pustą przestrzeń i może ją przywrócić", async ({ page }) => {
  await loginAs(page, "admin@bank.example.com");
  await page.goto("/ustawienia");
  await page.getByRole("button", { name: "+ Nowa przestrzeń" }).click();
  await page.getByRole("form", { name: "Nowa przestrzeń" }).getByLabel("Nazwa przestrzeni").fill("Próba");
  await page.getByRole("button", { name: "Utwórz przestrzeń" }).click();
  const ws = page.getByRole("region", { name: "Przestrzeń Próba" });
  await expect(ws.getByRole("button", { name: "Wycofaj przestrzeń" })).toBeEnabled();
  await ws.getByRole("button", { name: "Wycofaj przestrzeń" }).click();
  await page.getByRole("alertdialog").getByRole("button", { name: "Wycofaj", exact: true }).click();
  await expect(node(page, /^Próba/)).toHaveCount(0);

  await page.getByLabel("pokaż wycofane").check();
  await node(page, /^Próba.*wycofana/).click();
  await page.getByRole("region", { name: "Przestrzeń Próba" }).getByRole("button", { name: "Przywróć" }).click();
  await page.getByLabel("pokaż wycofane").uncheck();
  await expect(node(page, /^Próba/)).toBeVisible();

  // przestrzeń z projektami nie może zostać wycofana
  await node(page, /^Departament Kredytów Detalicznych/).click();
  await expect(page.getByRole("region", { name: "Przestrzeń Departament Kredytów Detalicznych" }).getByRole("button", { name: "Wycofaj przestrzeń" })).toBeDisabled();
});

test("poprawki 0.7.2: klucz projektu ze znakiem „_”, komunikat po polsku, potwierdzenie w oknie aplikacji (uwagi 54, 56)", async ({ page }) => {
  await loginAs(page, "admin@bank.example.com");
  let nativeDialogs = 0;
  page.on("dialog", (d) => {
    nativeDialogs++;
    void d.dismiss();
  });
  await page.goto("/ustawienia");
  await page.getByRole("button", { name: "+ Nowa przestrzeń" }).click();
  await page.getByRole("form", { name: "Nowa przestrzeń" }).getByLabel("Nazwa przestrzeni").fill("Kontrola");
  await page.getByRole("button", { name: "Utwórz przestrzeń" }).click();
  const ws = page.getByRole("region", { name: "Przestrzeń Kontrola" });

  await ws.getByRole("button", { name: "+ Nowy projekt" }).click();
  await ws.getByLabel("Klucz").fill("KART-1");
  await ws.getByLabel("Nazwa projektu").fill("Karty");
  // Formularz sam wyłącza przycisk dla niepoprawnego klucza (poprawki po teście dema, QoL 13); polski komunikat serwera
  // dla takiego klucza sprawdza test backendu (test_validation_messages.py).
  await expect(ws.getByRole("button", { name: "Utwórz projekt" })).toBeDisabled();
  await expect(ws.locator(".error")).toContainText("wielkie litery");
  await shot(page, "04-klucz-projektu-komunikat");
  await ws.getByLabel("Klucz").fill("KART_ONLINE");
  await ws.getByRole("button", { name: "Utwórz projekt" }).click();
  await expect(page.getByRole("region", { name: "Projekt KART_ONLINE" })).toBeVisible();

  await page.getByRole("button", { name: "+ Nowa przestrzeń" }).click();
  await page.getByRole("form", { name: "Nowa przestrzeń" }).getByLabel("Nazwa przestrzeni").fill("Pusta");
  await page.getByRole("button", { name: "Utwórz przestrzeń" }).click();
  await page.getByRole("region", { name: "Przestrzeń Pusta" }).getByRole("button", { name: "Wycofaj przestrzeń" }).click();
  await expect(page.getByRole("alertdialog")).toContainText("Wycofać przestrzeń „Pusta”?");
  await shot(page, "05-potwierdzenie-w-oknie");
  expect(nativeDialogs).toBe(0);
});
