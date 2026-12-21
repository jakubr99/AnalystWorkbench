import { expect, test, type Page } from "@playwright/test";
import { settle, ensureUser } from "./helpers";

/**
 * Iteracja 7 — zespoły przypisywane do projektów (ADR-18), lider procesu z zespołu projektu, wycofywanie projektów
 * i procesów, usuwanie kroków, okna potwierdzenia zamiast komunikatów przeglądarki, przełączanie użytkownika bez dostępu.
 */

const SHOTS = process.env.AWB_SCREENSHOTS?.endsWith("iteracja-7") ? process.env.AWB_SCREENSHOTS : undefined;
const shot = async (page: Page, name: string, fullPage = true) => {
  if (SHOTS) await page.screenshot({ path: `${SHOTS}/${name}.png`, fullPage });
};

async function loginAs(page: Page, email: string) {
  await page.addInitScript((e) => {
    if (!sessionStorage.getItem("awb.e2e")) {
      localStorage.setItem("awb.userEmail", e);
      sessionStorage.setItem("awb.e2e", "1");
    }
  }, email);
}

const tree = (page: Page) => page.getByRole("navigation", { name: "Struktura" });
const node = (page: Page, name: string | RegExp) => tree(page).getByRole("button", { name });
const confirm = (page: Page, button: string) => page.getByRole("alertdialog").getByRole("button", { name: button }).click();

test("administrator zakłada zespół z liderem analityków i wybiera go w projekcie", async ({ page }) => {
  await loginAs(page, "admin@bank.example.com");
  await page.goto("/ustawienia");
  await page.getByRole("tab", { name: "Zespoły" }).click();
  await expect(page.getByRole("region", { name: "Zespół Zespół analityków kredytowych" })).toContainText("KRED · Cyfrowy kredyt gotówkowy");

  await page.getByRole("button", { name: "+ Nowy zespół" }).click();
  const form = page.getByRole("form", { name: "Nowy zespół" });
  await form.getByLabel("Nazwa zespołu").fill("Zespół analityków kart");
  await form.getByLabel("Lider zespołu").selectOption({ label: "Lider zespołu analityków (lider@bank.example.com)" });
  await form.getByRole("button", { name: "Utwórz zespół" }).click();
  const team = page.getByRole("region", { name: "Zespół Zespół analityków kart" });
  await expect(team.locator(".team-row[data-email='lider@bank.example.com']")).toContainText("lider zespołu");
  const add = team.getByRole("form", { name: "Dodaj osobę do zespołu" });
  await add.getByLabel("Osoba").selectOption({ label: "Analityk C — core banking (analityk.c@bank.example.com)" });
  await add.getByRole("button", { name: "Dodaj do zespołu" }).click();
  await expect(team.locator(".team-row[data-email='analityk.c@bank.example.com']")).toBeVisible();
  await shot(page, "01-administracja-zespoly");

  // struktura: nowy projekt z zespołem, proces, lider wybrany z zespołu projektu
  await page.getByRole("tab", { name: "Struktura" }).click();
  await page.getByRole("button", { name: "+ Nowa przestrzeń" }).click();
  await page.getByRole("form", { name: "Nowa przestrzeń" }).getByLabel("Nazwa przestrzeni").fill("Departament Kart Debetowych");
  await page.getByRole("button", { name: "Utwórz przestrzeń" }).click();
  const ws = page.getByRole("region", { name: "Przestrzeń Departament Kart Debetowych" });
  await ws.getByRole("button", { name: "+ Nowy projekt" }).click();
  await ws.getByLabel("Klucz").fill("DEB");
  await ws.getByLabel("Nazwa projektu").fill("Karta debetowa online");
  await ws.getByRole("button", { name: "Utwórz projekt" }).click();
  const project = page.getByRole("region", { name: "Projekt DEB" });
  await expect(node(page, /DEB · Karta debetowa online.*bez zespołu/)).toBeVisible();
  await project.getByRole("combobox", { name: "Zespół projektu" }).selectOption({ label: "Zespół analityków kart (2 osoby)" });
  await expect(node(page, /DEB · Karta debetowa online.*zespół: Zespół analityków kart/)).toBeVisible();
  await shot(page, "02-projekt-z-zespolem");

  await project.getByRole("button", { name: "+ Nowy proces" }).click();
  await project.getByLabel("Nazwa procesu").fill("Wniosek o kartę debetową");
  await project.getByLabel(/Kroki procesu/).fill("Złożenie wniosku\nWeryfikacja\nWydanie karty");
  await project.getByRole("button", { name: /Utwórz proces/ }).click();
  const proc = page.getByRole("region", { name: "Proces Wniosek o kartę debetową" });
  await proc.getByRole("button", { name: "Wskaż lidera" }).click();
  const lead = proc.getByRole("form", { name: "Wskaż lidera procesu" }).getByLabel("Osoba z zespołu");
  await expect(lead.locator("option")).toHaveText([
    "— bez lidera —",
    "Analityk C — core banking (analityk.c@bank.example.com)",
    "Lider zespołu analityków (lider@bank.example.com)",
  ]);
  await lead.selectOption({ label: "Lider zespołu analityków (lider@bank.example.com)" });
  await proc.getByRole("button", { name: "Zapisz lidera" }).click();
  await expect(node(page, /Wniosek o kartę debetową.*lider: Lider zespołu analityków/)).toBeVisible();

  // usunięcie kroku — własne okno potwierdzenia zamiast komunikatu przeglądarki
  await proc.getByRole("button", { name: "Usuń krok: S2" }).click();
  await expect(page.getByRole("alertdialog")).toContainText("Usunąć krok S2 „Weryfikacja”?");
  await shot(page, "03-potwierdzenie-usuniecia-kroku", false);
  await confirm(page, "Usuń krok");
  await expect(proc.locator(".admin-steps li")).toHaveCount(2);

  // wycofanie procesu, potem projektu (projekt tylko bez aktywnych procesów), na końcu przestrzeni
  await node(page, /^DEB · Karta debetowa online/).click();
  await expect(project.getByRole("button", { name: "Wycofaj projekt" })).toBeDisabled();
  await node(page, /^Wniosek o kartę debetową/).click();
  await proc.getByRole("button", { name: "Wycofaj proces" }).click();
  await confirm(page, "Wycofaj");
  // wycofany proces znika z drzewa; widać go dopiero z „pokaż wycofane” (uwaga 138)
  await expect(node(page, /^Wniosek o kartę debetową/)).toHaveCount(0);
  await node(page, /^DEB · Karta debetowa online/).click();
  await project.getByRole("button", { name: "Wycofaj projekt" }).click();
  await confirm(page, "Wycofaj");
  await expect(node(page, /^DEB · Karta debetowa online/)).toHaveCount(0);
  await page.getByLabel("pokaż wycofane").check();
  await expect(node(page, /Wniosek o kartę debetową.*wycofany/)).toBeVisible();
  await expect(node(page, /DEB · Karta debetowa online.*wycofany/)).toBeVisible();
  await shot(page, "04-wycofany-projekt-i-proces");
  await page.getByLabel("pokaż wycofane").uncheck();
  await node(page, /^Departament Kart Debetowych/).click();
  await ws.getByRole("button", { name: "Wycofaj przestrzeń" }).click();
  await confirm(page, "Wycofaj");
  await expect(node(page, /^Departament Kart Debetowych/)).toHaveCount(0);
});

test("lider procesu usuwa krok bez storek; krok ze storkami jest chroniony", async ({ page }) => {
  await loginAs(page, "lider@bank.example.com");
  await page.goto("/");
  await settle(page);
  await page.getByRole("combobox", { name: "Przestrzeń" }).selectOption({ label: "Departament Kredytów Detalicznych" });
  await page.getByRole("navigation", { name: "Sekcje" }).getByRole("link", { name: "Zespół" }).click();
  const mine = page.getByRole("group", { name: "Proces Wniosek kredytowy online" });
  await mine.getByRole("button", { name: "Kroki procesu" }).click();
  await mine.getByLabel("Nazwa nowego kroku").fill("Krok roboczy");
  await mine.getByRole("button", { name: "+ Dodaj krok" }).click();
  await expect(mine.locator(".admin-steps li")).toHaveCount(8);

  await mine.getByRole("button", { name: "Usuń krok: S1" }).click();
  await confirm(page, "Usuń krok");
  await expect(mine.getByText(/Do kroku S1 są przypięte elementy/)).toBeVisible();
  await mine.getByRole("button", { name: "Usuń krok: S8" }).click();
  await confirm(page, "Usuń krok");
  await expect(mine.locator(".admin-steps li")).toHaveCount(7);
});

test("osoba usunięta z zespołu: przełącznik pokazuje „bez dostępu”, powrót na innego użytkownika działa", async ({ page }) => {
  await ensureUser(page.request, "imie.nazwisko@bank.example.com", "Imię Nazwisko");
  await loginAs(page, "lider@bank.example.com");
  await page.goto("/");
  await settle(page);
  await page.getByRole("combobox", { name: "Przestrzeń" }).selectOption({ label: "Departament Kredytów Detalicznych" });
  await page.getByRole("navigation", { name: "Sekcje" }).getByRole("link", { name: "Zespół" }).click();
  const team = page.getByRole("region", { name: "Zespół Zespół analityków kredytowych" });
  const add = team.getByRole("form", { name: "Dodaj osobę do zespołu" });
  // lista osób w formularzu ładuje się asynchronicznie — czekamy na opcję, zanim ją wybierzemy
  await expect(add.getByLabel("Osoba").locator("option", { hasText: "imie.nazwisko@bank.example.com" })).toHaveCount(1);
  await expect(add.getByLabel("Osoba").locator("option", { hasText: "Osoba spoza listy" })).toHaveCount(0);
  await add.getByLabel("Osoba").selectOption({ label: "Imię Nazwisko (imie.nazwisko@bank.example.com)" });
  await add.getByRole("button", { name: "Dodaj do zespołu" }).click();
  await expect(team.locator(".team-row[data-email='imie.nazwisko@bank.example.com']")).toHaveCount(1);
  await team.getByRole("button", { name: "Usuń z zespołu: Imię Nazwisko" }).click();
  await expect(page.getByRole("alertdialog")).toContainText("Osoba straci dostęp");
  await confirm(page, "Usuń z zespołu");
  await expect(team.locator(".team-row[data-email='imie.nazwisko@bank.example.com']")).toHaveCount(0);

  const switcher = () => page.getByRole("dialog", { name: "Ustawienia użytkownika" }).getByLabel(/Przełącz użytkownika/);
  // lista użytkowników odświeża się po zmianie składu — jeśli menu otwarto przed odświeżeniem, otwieramy je ponownie
  await expect(async () => {
    if (!(await switcher().isVisible())) await page.getByRole("button", { name: "Menu użytkownika" }).click();
    await expect(switcher().locator("option", { hasText: "Imię Nazwisko" })).toHaveText("Imię Nazwisko (bez dostępu)", { timeout: 2000 });
  }).toPass({ timeout: 15_000 });
  await switcher().selectOption({ label: "Imię Nazwisko (bez dostępu)" });
  await expect(page.getByRole("heading", { name: "Witaj, Imię Nazwisko" })).toBeVisible();
  await shot(page, "05-uzytkownik-bez-dostepu", false);

  // z ekranu „Witaj” (strona startowa) przełączenie na innego użytkownika musi zadziałać
  await page.getByRole("button", { name: "Menu użytkownika" }).click();
  await switcher().selectOption({ label: "Lider zespołu analityków" });
  await expect(page.getByRole("navigation", { name: "Sekcje" })).toBeVisible();
  await expect(page.getByRole("button", { name: "Menu użytkownika" })).toContainText("Lider zespołu analityków");
});
