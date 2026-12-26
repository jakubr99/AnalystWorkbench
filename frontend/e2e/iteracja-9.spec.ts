import { expect, test, type Page } from "@playwright/test";
import { settle } from "./helpers";

/**
 * Iteracja 9 — asystent storki bez AI: pełnoekranowy kreator (osobna strona), szablony storek wymuszane przed
 * weryfikacją, podpowiedzi na żywo (jakość, biblioteka, „#” odwołania), storka z odpowiedzi na pytanie,
 * widok Zespół na pełną szerokość.
 */

const SHOTS = process.env.AWB_SCREENSHOTS?.endsWith("iteracja-9") ? process.env.AWB_SCREENSHOTS : undefined;
const shot = async (page: Page, name: string, fullPage = false) => {
  if (SHOTS) await page.screenshot({ path: `${SHOTS}/${name}.png`, fullPage });
};

async function loginAs(page: Page, email: string) {
  await page.addInitScript((e) => localStorage.setItem("awb.userEmail", e), email);
}

const assist = (page: Page) => page.getByRole("complementary", { name: "Podpowiedzi" });
const drawer = (page: Page) => page.getByRole("dialog", { name: "Szczegóły artefaktu" });
const body = (page: Page) => page.getByRole("textbox", { name: "Treść", exact: true });

test("„Dodaj user story” otwiera kreator: podpowiedzi na żywo, „to wygląda jak R-01 — powiąż”, zapis", async ({ page }) => {
  await loginAs(page, "analityk.a@bank.example.com");
  await page.setViewportSize({ width: 1600, height: 1000 });
  await page.goto("/");
  await settle(page);
  await page.getByRole("button", { name: "Dodaj user story w kroku S5" }).click();
  await expect(page).toHaveURL(/\/storka\/nowa\?krok=/);
  await expect(page.getByRole("heading", { name: "Nowa user story" })).toBeVisible();
  await expect(page.getByLabel("Klucz")).toHaveValue(/^A-\d+$/); // inicjał właściciela i kolejny numer
  const key = await page.getByLabel("Klucz").inputValue();
  await expect(page.getByLabel("Krok procesu")).toHaveValue(/.+/);

  await page.getByLabel("Tytuł").fill("Zmiana kwoty kredytu na ekranie oferty");
  await body(page).click();
  await page.keyboard.type("Jako Wnioskodawca chcę zmienić kwotę kredytu na ekranie oferty, aby dopasować ratę do budżetu.");
  await page
    .getByLabel("Kryteria akceptacji (jedno w linii)")
    .fill("Maksymalna kwota kredytu online wynosi 80 000 zł.\nNowa rata wyświetla się szybko.");

  const panel = assist(page);
  await expect(panel).toContainText("„szybko” jest niejednoznaczne");
  await expect(panel).toContainText("Brak scenariusza negatywnego");
  await expect(panel).toContainText("Ten warunek wygląda jak R-01");
  await expect(panel).toContainText(/wartości się różnią \(\d+ vs 80000\)/);
  await expect(panel).toContainText("Storka spełnia minimum (bez szablonu)");
  await shot(page, "01-kreator-podpowiedzi");

  await panel.getByRole("button", { name: "Powiąż: stosuje regułę R-01" }).click();
  await expect(panel.getByText("powiążemy po zapisaniu")).toBeVisible();
  await page.getByRole("button", { name: "Zapisz" }).click();

  await expect(page).toHaveURL(/\/proc\/.*a=/);
  await expect(drawer(page).getByRole("heading", { name: new RegExp(key) })).toBeVisible();
  await expect(page.locator(".toast")).toContainText(`Utworzono storkę ${key}.`);
  await expect(drawer(page).locator(".rel", { hasText: "R-01" })).toBeVisible();
  await expect(page.locator(`[data-step="S5"] .item[data-key="${key}"]`)).toBeVisible();
});

test("szablon wymusza komplet: storki bez wymaganych sekcji nie da się przekazać do weryfikacji", async ({ page }) => {
  await loginAs(page, "analityk.c@bank.example.com");
  await page.setViewportSize({ width: 1600, height: 1000 });
  await page.goto("/");
  await settle(page);
  await page.getByRole("button", { name: "+ Dodaj user story" }).click();
  await page.getByLabel("Szablon").selectOption({ label: "Integracja z systemem" });
  await expect(body(page)).toContainText("Obsługa błędów");
  await expect(page.getByLabel("Kryteria akceptacji (jedno w linii)")).toHaveValue(/System \{system\} zwraca/);
  const panel = assist(page);
  await expect(panel).toContainText("szablon „Integracja z systemem”");
  await expect(panel.getByRole("list", { name: "Lista gotowości" })).toContainText("Sekcja „System i interfejs”");
  await expect(panel).toContainText("nieuzupełnione pola szablonu");
  await page.getByLabel("Tytuł").fill("Zapytanie do BIK");
  await shot(page, "02-kreator-szablon");

  await page.getByRole("button", { name: "Zapisz" }).click(); // szkic zapisać można zawsze
  const d = drawer(page);
  await expect(d.getByRole("heading", { name: /Zapytanie do BIK/ })).toBeVisible();
  await d.getByRole("button", { name: "Do analizy" }).click();
  await d.getByRole("button", { name: /Potwierdź/ }).click();
  await expect(d.locator(".workflow")).toContainText("„Przekaż do weryfikacji” niedostępne: Uzupełnij storkę: sekcja „Kontekst” jest pusta");
  await expect(d.locator(".workflow")).toContainText("nieuzupełnione pola szablonu");
  await shot(page, "03-blokada-weryfikacji");
});

test("edycja w kreatorze: „#” wstawia odwołanie, szkic przetrwa odświeżenie, wyjście pyta o zmiany", async ({ page }) => {
  await loginAs(page, "analityk.b@bank.example.com");
  await page.setViewportSize({ width: 1600, height: 1000 });
  await page.goto("/");
  await settle(page);
  await page.locator(".item[data-key='B-03']").click();
  await drawer(page).getByRole("button", { name: "Edytuj" }).click();
  await expect(page).toHaveURL(/\/storka\/.+\/edycja/);
  await expect(page.getByRole("heading", { name: "Edycja storki B-03" })).toBeVisible();

  const panel = assist(page);
  await expect(panel).toContainText("„szybko” jest niejednoznaczne"); // B-03: „Decyzja jest wyświetlana szybko i intuicyjnie.”
  await expect(panel).toContainText(/wartości się różnią \(\d+ vs 80000\)/); // R-01 już powiązana — tylko ostrzeżenie

  await body(page).click();
  await page.keyboard.press("End");
  await page.keyboard.type(" Limit okresu: #R-03");
  const menu = page.getByRole("listbox", { name: "Odwołanie do artefaktu" });
  await expect(menu.getByRole("option").first()).toContainText("R-03");
  await page.keyboard.press("Enter");
  await expect(body(page).getByRole("link", { name: "R-03" })).toBeVisible();
  await expect(panel).toContainText("Treść odwołuje się do R-03");
  await shot(page, "04-odwolanie-hash");
  // Odwołanie wybrane z podpowiedzi „#” od razu proponuje powiązanie (usprawnienie z przeklikania 0.19.1).
  await expect(panel.getByText("powiążemy po zapisaniu")).toBeVisible();
  await expect(page.getByRole("button", { name: "Nie wiąż z R-03" })).toBeVisible();

  // szkic w przeglądarce: odświeżenie nie gubi pracy
  await expect(page.getByText(/Szkic zapisany w przeglądarce/)).toBeVisible();
  await page.reload();
  await expect(page.getByText(/Przywrócono niezapisany szkic/)).toBeVisible();
  await expect(body(page).getByRole("link", { name: "R-03" })).toBeVisible();

  // wyjście linkiem z nawigacji przy niezapisanych zmianach — pytanie
  await page.getByRole("link", { name: /Biblioteka/ }).click();
  const confirm = page.getByRole("alertdialog");
  await expect(confirm).toContainText("Storka nie jest zapisana");
  await confirm.getByRole("button", { name: "Wróć do edycji" }).click();
  await expect(page).toHaveURL(/\/edycja/);

  await page.getByLabel("Opis zmiany").fill("odwołanie do R-03");
  await page.getByRole("button", { name: "Zapisz" }).click();
  await expect(page.locator(".toast")).toContainText(/Zapisano wersję \d+\./);
  await expect(drawer(page).getByRole("heading", { name: /B-03/ })).toBeVisible();
  await expect(drawer(page).locator(".rel", { hasText: "R-03" })).toBeVisible();
});

test("storka i kryterium z odpowiedzi na pytanie do biznesu (bez AI)", async ({ page }) => {
  await loginAs(page, "analityk.a@bank.example.com");
  await page.setViewportSize({ width: 1600, height: 1000 });
  await page.goto("/");
  await settle(page);
  await page.locator(".item[data-key='A-03']").click();
  const d = drawer(page);
  await d.getByRole("tab", { name: /Pytania do biznesu/ }).click();
  const q = d.getByRole("article", { name: "Pytanie 1" });
  await q.getByRole("button", { name: "Utwórz storkę z odpowiedzi" }).click();

  await expect(page).toHaveURL(/\/storka\/nowa\?z=/);
  await expect(page.getByText("Storka z odpowiedzi na pytanie #1 w A-03")).toBeVisible();
  await expect(page.getByLabel("Tytuł")).toHaveValue(/Które zgody są obowiązkowe/);
  await expect(page.getByLabel("Kryteria akceptacji (jedno w linii)")).toHaveValue(/Bez zgody na zapytanie do BIK/);
  await expect(page.getByText("Po zapisaniu powiążemy:")).toContainText("wywodzi się z A-03");
  await shot(page, "05-storka-z-odpowiedzi");
  await page.getByLabel("Tytuł").fill("Zgody obowiązkowe i dobrowolne");
  await page.getByRole("button", { name: "Zapisz" }).click();
  await expect(drawer(page).getByRole("heading", { name: /Zgody obowiązkowe/ })).toBeVisible();
  await expect(drawer(page).locator(".rel", { hasText: "A-03" })).toBeVisible();
});

test("szablony storek w przestrzeni i widok Zespół na pełną szerokość", async ({ page }) => {
  await loginAs(page, "lider@bank.example.com");
  await page.setViewportSize({ width: 1920, height: 1000 });
  await page.goto("/");
  await settle(page);
  await page.getByRole("link", { name: "Zespół" }).click();
  const layout = page.locator(".team-layout");
  await expect(layout.getByRole("region", { name: "Role w zespole" })).toBeVisible();
  // dwie kolumny: role i procesy obok składu zespołu
  const main = await page.locator(".team-main").boundingBox();
  const side = await page.locator(".team-side").boundingBox();
  expect(side!.x).toBeGreaterThan(main!.x + main!.width - 1);
  await shot(page, "06-zespol-szeroki");
  await page.setViewportSize({ width: 1100, height: 1000 });
  await shot(page, "07-zespol-1100", true);

  await page.setViewportSize({ width: 1600, height: 1000 });
  await page.getByRole("tab", { name: "Szablony storek" }).click();
  await expect(page.getByRole("heading", { name: /Szablony storek/ })).toBeVisible();
  await expect(page.getByRole("article", { name: /Szablon / })).toHaveCount(6);
  await page.getByRole("article", { name: "Szablon Raport" }).getByRole("button", { name: "Zmień" }).click();
  const form = page.getByRole("form", { name: "Zmiana szablonu Raport" });
  await form.getByLabel("Min. liczba kryteriów").fill("4");
  await form.getByRole("button", { name: "Zapisz szablon" }).click();
  await expect(page.getByRole("article", { name: "Szablon Raport" })).toContainText("co najmniej 4 kryteria akceptacji");
  await shot(page, "08-szablony", true);
});
