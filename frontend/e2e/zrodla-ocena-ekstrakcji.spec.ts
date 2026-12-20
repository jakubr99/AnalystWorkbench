import { expect, test, type Page } from "@playwright/test";

/**
 * Jakość ekstrakcji (ADR-24): status ustalenia osobno od pewności odczytu, kryteria z cytatem, aktualizacja pokazana
 * jako zmiany z rozmowy + niezmieniona obecna treść, przebieg ustaleń i ocena na zestawie testowym (symulacja).
 * Test niczego nie akceptuje — nie zmienia danych przykładowych, na których liczą inne pliki.
 */

const SHOTS = process.env.AWB_SCREENSHOTS?.endsWith("jakosc-ekstrakcji") ? process.env.AWB_SCREENSHOTS : undefined;
const shot = async (page: Page, name: string, fullPage = true) => {
  if (SHOTS) await page.screenshot({ path: `${SHOTS}/${name}.png`, fullPage });
};

const ANALYST = "analityk.a@bank.example.com";

async function base(page: Page) {
  const headers = { "X-User-Email": ANALYST };
  const me = await (await page.request.get("/api/v1/me", { headers })).json();
  const ws = me.workspaces[0].id as string;
  const projects = await (await page.request.get(`/api/v1/workspaces/${ws}/projects`, { headers })).json();
  const project = projects.find((p: { key: string }) => p.key === "KRED");
  return `/w/${ws}/p/${project.id}`;
}

async function extractExample(page: Page, k: string, title: RegExp) {
  await page.goto(`${k}/zrodla`);
  await page.getByRole("tab", { name: "Przykładowe transkrypty" }).click();
  await page.locator(".example-list li", { hasText: title }).getByRole("button", { name: "Wczytaj" }).click();
  await expect(page).toHaveURL(/\/zrodla\/[0-9a-f-]+$/);
  await page.getByRole("button", { name: "Wyodrębnij propozycje" }).click();
  const result = page.locator(".op-result");
  await expect(result).toContainText("Ekstrakcja ze źródła: zakończona", { timeout: 20_000 });
  return result;
}

const card = (page: Page, title: string) => page.getByRole("article", { name: new RegExp(title) });

test("decyzja zmieniana w trakcie spotkania: przebieg ustaleń, zmiany C-01 i ocena na zestawie testowym", async ({ page }) => {
  await page.addInitScript((e) => localStorage.setItem("awb.userEmail", e), ANALYST);
  const k = await base(page);
  const result = await extractExample(page, k, /podpis umowy/);
  await expect(result).toContainText("Ocena na zestawie testowym: 22/22 (100%)");
  await expect(result.getByLabel("Propozycje według statusu ustalenia")).toContainText("potwierdzone 4");

  // przebieg ustaleń: decyzja o podpisie zmieniała się dwa razy, wcześniejsze stanowiska zostają w historii
  await result.getByText(/^Przebieg ustaleń/).click();
  const log = result.getByRole("list", { name: "Przebieg ustaleń" });
  const signing = log.locator(":scope > li", { hasText: "Sposób podpisu umowy" });
  await expect(signing.locator(".dl-earlier")).toHaveCount(2);
  await expect(signing.locator(".dl-final")).toContainText("Powrót do kodu SMS");
  await expect(log).toContainText("Podpis kwalifikowany odrzucony");
  await shot(page, "01-przebieg-ustalen-i-ocena");

  // aktualizacja C-01: zmienione kryterium z cytatem, reszta storki jako niezmieniona obecna treść
  const update = card(page, "Zawarcie umowy i wypłata");
  await expect(update.locator(".chip.finding")).toHaveText("potwierdzone");
  await expect(update).toContainText("pewność odczytu 90%");
  const changes = update.getByLabel("Zmienione kryteria akceptacji");
  await expect(changes.locator(".upd-replaced del")).toHaveText("Umowa jest podpisywana kodem SMS.");
  await expect(changes.locator(".upd-replaced ins")).toHaveText("Umowa jest podpisywana jednorazowym kodem SMS ważnym 5 minut.");
  await expect(changes).toContainText("„Decyzja: kod SMS ważny pięć minut, trzy próby wpisania.”");
  await update.getByText(/Bez zmian — obecna treść C-01 \(6 kryteriów\)/).click();
  await expect(update.locator(".upd-kept")).toContainText("Umowa jest wysyłana e-mailem.");

  // propozycja bez odpowiedzi to nie akceptacja — pytanie ze statusem „propozycja”
  const email = card(page, "Czy rezygnujemy z wysyłki umowy e-mailem");
  await expect(email.locator(".chip.finding")).toHaveText("propozycja");
  await update.scrollIntoViewIfNeeded();
  await shot(page, "02-aktualizacja-c01-zmiany-i-status", false);
});

test("transkrypt z Worda: założenie jako pytanie, storka B-01 bez rozdęcia, propozycja z ostrzeżeniem", async ({ page }) => {
  await page.addInitScript((e) => localStorage.setItem("awb.userEmail", e), ANALYST);
  const k = await base(page);
  const result = await extractExample(page, k, /weryfikacji danych klienta/);
  await expect(result).toContainText("Ocena na zestawie testowym: 55/55 (100%)");
  await expect(result).toContainText("26 propozycji");

  const b01 = card(page, "Weryfikacja danych klienta");
  await expect(b01.getByLabel("Zmienione kryteria akceptacji").locator(".upd-added")).toHaveCount(4);
  // liczba obecnych kryteriów zależy od tego, czy w tej samej części CI scenariusz iteracji 5 dopisał je do B-01
  await expect(b01).toContainText(/Bez zmian — obecna treść B-01 \(\d+ kryteri/);
  await expect(b01.getByLabel("Zmienione kryteria akceptacji")).toContainText("nie jest potwierdzeniem zgodności");

  const income = card(page, "Osobne pozycje źródeł dochodu");
  await expect(income.locator(".chip.finding")).toHaveText("propozycja");
  await expect(income.getByLabel("Uwagi walidacji")).toContainText("przed akceptacją potwierdź je z biznesem");
  await expect(income.getByLabel("Kryteria akceptacji")).toContainText("F-029");

  const reuse = card(page, "Czy w MVP każdy wniosek ma osobny zestaw wyników");
  await expect(reuse.locator(".chip.finding")).toHaveText("założenie");
  await b01.scrollIntoViewIfNeeded();
  await shot(page, "03-b01-i-propozycje-ze-statusem", false);
  await income.scrollIntoViewIfNeeded();
  await shot(page, "04-propozycja-z-ostrzezeniem", false);
});

test("ponowne wykorzystanie danych: fałszywa notatka pominięta, wymaganie audytowe spoza kontekstu, osobne pytania", async ({ page }) => {
  await page.addInitScript((e) => localStorage.setItem("awb.userEmail", e), ANALYST);
  const k = await base(page);
  const result = await extractExample(page, k, /ponowne wykorzystanie danych/);
  await expect(result).toContainText("Ocena na zestawie testowym: 40/40 (100%)");
  await expect(result).not.toContainText("Możliwe pominięte sprawy otwarte");
  await result.getByText(/^Model nie wyodrębnił/).click();
  await expect(result).toContainText("F-227: automatyczna notatka po spotkaniu przeczy ustaleniom");
  await shot(page, "05-ponowne-wykorzystanie-ocena-i-notatka", false);

  // pochodzenie wartości: nowy element, ale z ostrzeżeniem, że rozmowa mówi o istniejącym wymaganiu audytowym
  const audit = card(page, "Pochodzenie wartości w śladzie audytowym");
  await expect(audit.getByLabel("Uwagi walidacji")).toContainText("Rozmowa wskazuje istniejący element");
  await expect(audit).toContainText("jeśli jest dostępna w źródle");
  // trzy parametry jako trzy osobne pytania
  await expect(card(page, "Okres ponownego wykorzystania danych")).toBeVisible();
  await expect(card(page, "Aktualność typów danych")).toBeVisible();
  await expect(card(page, "Retencja danych i dokumentów")).toBeVisible();
  await audit.scrollIntoViewIfNeeded();
  await shot(page, "06-wymaganie-audytowe-spoza-kontekstu", false);
});
