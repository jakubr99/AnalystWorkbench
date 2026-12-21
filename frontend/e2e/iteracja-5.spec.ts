import { expect, test, type Page } from "@playwright/test";
import { settle, ensureUser } from "./helpers";

/** Iteracja 5 — odpowiedź na przegląd iteracji 4 (uwagi 40–45 w docs/iteracje.md) i rola administratora (ADR-16). */

const SHOTS = process.env.AWB_SCREENSHOTS?.endsWith("iteracja-5") ? process.env.AWB_SCREENSHOTS : undefined;
const shot = async (page: Page, name: string) => {
  if (SHOTS) await page.screenshot({ path: `${SHOTS}/${name}.png` });
};

async function loginAs(page: Page, email: string) {
  await page.addInitScript((e) => localStorage.setItem("awb.userEmail", e), email);
}

const nav = (page: Page) => page.getByRole("navigation", { name: "Sekcje" });
const drawerOf = (page: Page) => page.getByRole("dialog", { name: "Szczegóły artefaktu" });

test("brakujące powiązanie z komponentem, odrzucenie i przywrócenie sugestii (uwagi 40–41)", async ({ page }) => {
  await loginAs(page, "analityk.b@bank.example.com");
  await page.goto("/");
  await settle(page);
  await page.locator(".item[data-key='B-02']").click();
  const drawer = drawerOf(page);
  await drawer.getByRole("button", { name: "Edytuj" }).click();
  const ac = page.getByLabel("Kryteria akceptacji (jedno w linii)"); // kreator storki (iteracja 9)
  await ac.fill(`${await ac.inputValue()}\nIntegracja z systemem centralnym.`);
  await page.getByRole("button", { name: "Zapisz" }).click();
  await expect(page.locator(".toast")).toContainText("Zapisano wersję");
  await drawer.getByRole("button", { name: "Zamknij" }).click();

  await nav(page).getByRole("link", { name: /Biblioteka/ }).click();
  await page.locator("details.reuse > summary").click(); // kandydaci domyślnie zwinięci (przegląd 0.12.0, uwaga 10)
  const core = page.getByRole("article", { name: "Brakujące powiązanie z C-CORE" });
  await expect(core).toContainText("B-02 wymienia C-CORE");
  await expect(core).toContainText("Integracja z systemem centralnym.");
  const client = page.getByRole("article", { name: "Brakujące powiązanie z T-KLIENT-BANKU" });
  await expect(client).toContainText("B-01");
  await shot(page, "01-brakujace-powiazanie");

  await core.getByRole("button", { name: /^Powiąż: B-02 dotyka komponentu C-CORE/ }).click();
  await expect(page.getByRole("article", { name: "Brakujące powiązanie z C-CORE" })).toHaveCount(0);

  await client.getByRole("button", { name: "Odrzuć" }).click();
  await client.getByLabel("Powód odrzucenia").fill("„Klient banku” to tu kontekst, nie pojęcie słownikowe");
  await client.getByRole("button", { name: "Odrzuć — nie sugeruj więcej" }).click();
  await expect(page.getByRole("article", { name: "Brakujące powiązanie z T-KLIENT-BANKU" })).toHaveCount(0);
  await page.getByRole("button", { name: "Pokaż odrzucone (1)" }).click();
  const dismissed = page.getByRole("list", { name: "Odrzucone sugestie" });
  await expect(dismissed).toContainText("B-01 → T-KLIENT-BANKU");
  await expect(dismissed).toContainText("nie pojęcie słownikowe");
  await shot(page, "02-odrzucone-sugestie");
  await dismissed.getByRole("button", { name: "przywróć" }).click();
  await expect(page.getByRole("article", { name: "Brakujące powiązanie z T-KLIENT-BANKU" })).toBeVisible();
});

test("edycja storki: przyciski przepływu po prawej, wyjście z kreatora pyta o niezapisane zmiany (uwagi 42, 44)", async ({ page }) => {
  await loginAs(page, "analityk.b@bank.example.com");
  await page.goto("/");
  await settle(page);
  await page.locator(".item[data-key='B-01']").click();
  const drawer = drawerOf(page);
  const bar = drawer.getByLabel("Przepływ statusu");
  const barBox = (await bar.boundingBox())!;
  // „Anuluj storkę” schowane w menu „Więcej” (iteracja 13, D-09); menu jest wyrównane do prawej
  await expect(bar.getByRole("button", { name: "Anuluj storkę" })).toBeHidden();
  const moreBox = (await bar.getByText("Więcej ▾").boundingBox())!;
  expect(moreBox.x + moreBox.width).toBeGreaterThan(barBox.x + barBox.width - 40);
  await bar.getByText("Więcej ▾").click();
  await expect(bar.getByRole("button", { name: "Anuluj storkę" })).toBeVisible();
  await bar.getByText("Więcej ▾").click();
  await shot(page, "03-edycja-przyciski");

  // niezapisane zmiany w kreatorze (iteracja 9): „Anuluj” pyta o potwierdzenie
  await drawer.getByRole("button", { name: "Edytuj" }).click();
  await page.getByLabel("Tytuł").fill("Weryfikacja danych klienta — zmiana robocza");
  const confirm = page.getByRole("alertdialog");
  await page.getByRole("button", { name: "Anuluj", exact: true }).click();
  await expect(confirm).toContainText("Odrzucić zmiany?");
  await confirm.getByRole("button", { name: "Wróć do edycji" }).click();
  await expect(page.getByLabel("Tytuł")).toHaveValue("Weryfikacja danych klienta — zmiana robocza");
  await page.getByRole("button", { name: "Anuluj", exact: true }).click();
  await confirm.getByRole("button", { name: "Odrzuć zmiany" }).click();
  await expect(drawer.getByRole("button", { name: "Edytuj" })).toBeVisible();
  await expect(drawer.getByRole("heading", { name: /Weryfikacja danych klienta$/ })).toBeVisible();
  await drawer.getByRole("button", { name: "Zamknij" }).click();

  // nowa storka: wyjście linkiem z nawigacji pyta, szkic zostaje w przeglądarce
  await page.getByRole("button", { name: "+ Dodaj user story" }).click();
  await page.getByLabel("Tytuł").fill("Storka w trakcie pisania");
  await nav(page).getByRole("link", { name: /Biblioteka/ }).click();
  await expect(confirm).toContainText("Storka nie jest zapisana");
  await confirm.getByRole("button", { name: "Wyjdź bez zapisywania" }).click();
  await expect(page).toHaveURL(/\/biblioteka/);
});

test("historia: „rozwiń” pokazuje pełną treść skróconego wpisu (uwaga 43)", async ({ page }) => {
  await loginAs(page, "lider@bank.example.com");
  await page.goto("/");
  await settle(page);
  await nav(page).getByRole("link", { name: "Historia" }).click();
  const filter = page.getByRole("group", { name: "Filtr historii" }).getByRole("button", { name: "Pytania" });
  await filter.click();
  // Lista przeładowuje się po zmianie filtru (do tego czasu widać starą) — czekamy na nowy stan, a kliknięcie
  // powtarzamy, jeśli wiersz został w międzyczasie wyrenderowany od nowa (to była przyczyna niestabilności).
  await expect(filter).toHaveClass(/on/);
  const row = page.locator(".h-row", { hasText: "Pytanie #2 do C-01 (adresat" });
  await expect(row.locator(".sum")).toContainText("…");
  await expect(async () => {
    if (!(await row.evaluate((el) => el.classList.contains("open")))) await row.getByRole("button", { name: "rozwiń" }).click({ timeout: 2000 });
    await expect(page.locator(".h-row.open .sum")).toContainText("silnego uwierzytelnienia?", { timeout: 2000 });
  }).toPass({ timeout: 15_000 });
  await shot(page, "04-historia-pelna-tresc");
});

// Scenariusz administratora (uwaga 45) zastąpił w iteracji 6 widok hierarchii — zob. iteracja-6.spec.ts.

test("lider konfiguruje zespół, analityk widzi skład bez edycji (uwaga 45)", async ({ page, context }) => {
  await ensureUser(page.request, "ewa.nowak@bank.example.com", "Ewa Nowak — PO");
  await loginAs(page, "lider@bank.example.com");
  await page.goto("/");
  await settle(page);
  await nav(page).getByRole("link", { name: "Zespół" }).click();
  await expect(page.getByRole("heading", { level: 1, name: /Zespół/ })).toBeVisible();
  const add = page.getByRole("form", { name: "Dodaj osobę do zespołu" });
  // osoby wybiera się tylko z katalogu użytkowników (ADR-32) — konto założył administrator
  await expect(add.getByLabel("Osoba").locator("option", { hasText: "ewa.nowak@bank.example.com" })).toHaveCount(1);
  await add.getByLabel("Osoba").selectOption({ label: "Ewa Nowak — PO (ewa.nowak@bank.example.com)" });
  await add.getByLabel("Rola").selectOption("contributor");
  await add.getByRole("button", { name: "Dodaj do zespołu" }).click();
  const row = page.locator(".team-row[data-email='ewa.nowak@bank.example.com']");
  await expect(row).toContainText("Ewa Nowak — PO");
  await row.getByLabel("Rola: Ewa Nowak — PO").selectOption("analyst");
  await expect(row.getByLabel("Rola: Ewa Nowak — PO")).toHaveValue("analyst");
  await shot(page, "06-zespol");
  // potwierdzenie we własnym oknie, nie przeglądarkowym (uwaga 56): „Anuluj” nic nie zmienia, „Usuń z zespołu” usuwa
  let nativeDialogs = 0;
  page.on("dialog", (d) => {
    nativeDialogs++;
    void d.dismiss();
  });
  await row.getByRole("button", { name: "Usuń z zespołu: Ewa Nowak — PO" }).click();
  const confirm = page.getByRole("alertdialog");
  await expect(confirm).toContainText("Usunąć Ewa Nowak — PO z zespołu");
  await confirm.getByRole("button", { name: "Anuluj" }).click();
  await expect(row).toHaveCount(1);
  await row.getByRole("button", { name: "Usuń z zespołu: Ewa Nowak — PO" }).click();
  await page.getByRole("alertdialog").getByRole("button", { name: "Usuń z zespołu" }).click();
  await expect(row).toHaveCount(0);
  expect(nativeDialogs).toBe(0);

  const other = await context.newPage();
  await other.addInitScript(() => localStorage.setItem("awb.userEmail", "analityk.a@bank.example.com"));
  await other.goto("/");
  await settle(other);
  await nav(other).getByRole("link", { name: "Zespół" }).click();
  await expect(other.locator(".team-row[data-email='lider@bank.example.com']")).toContainText("lider zespołu");
  await expect(other.getByRole("form", { name: "Dodaj osobę do zespołu" })).toHaveCount(0);
});

test("odrzucanie sugestii: jedna karta na storkę i regułę, ponowne odrzucenie po przywróceniu (uwaga 47)", async ({ page }) => {
  const duplicateKeys: string[] = [];
  page.on("console", (m) => {
    if (m.type() === "error" && m.text().includes("same key")) duplicateKeys.push(m.text());
  });
  await loginAs(page, "analityk.b@bank.example.com");
  await page.goto("/");
  await settle(page);
  await page.locator(".item[data-key='B-01']").click();
  const drawer = drawerOf(page);
  await drawer.getByRole("button", { name: "Edytuj" }).click();
  const ac = page.getByLabel("Kryteria akceptacji (jedno w linii)"); // kreator storki (iteracja 9)
  // dwa podobne kryteria jednej storki — wcześniej dawały dwie karty z tym samym odciskiem
  await ac.fill(`${await ac.inputValue()}\nOkres kredytowania 15 miesięcy\nOkres kredytowania: 15 miesięcy.`);
  await page.getByRole("button", { name: "Zapisz" }).click();
  await expect(page.locator(".toast")).toContainText("Zapisano wersję");
  await drawer.getByRole("button", { name: "Zamknij" }).click();

  await nav(page).getByRole("link", { name: /Biblioteka/ }).click();
  await page.locator("details.reuse > summary").click(); // kandydaci domyślnie zwinięci (przegląd 0.12.0, uwaga 10)
  const r03 = page.getByRole("article", { name: "Podobne do R-03" });
  await expect(r03).toHaveCount(1);
  await expect(r03.getByRole("listitem")).toHaveCount(2);
  const r01 = page.getByRole("article", { name: "Podobne do R-01" });
  await expect(r01).toContainText("Powiązanie z R-01 już istnieje");
  // uwaga 57: przy różnych wartościach przycisk otwiera storkę z podświetlonym kryterium, nic nie zmienia automatycznie
  await r01.getByRole("button", { name: /^Popraw wartość w storce/ }).first().click();
  await expect(page.getByRole("dialog", { name: "Szczegóły artefaktu" }).locator(".ac-hit")).toHaveCount(1);
  await page.getByRole("dialog", { name: "Szczegóły artefaktu" }).getByRole("button", { name: "Zamknij" }).click();
  const client = page.getByRole("article", { name: "Brakujące powiązanie z T-KLIENT-BANKU" });
  await shot(page, "07-jedna-karta-na-regule");

  // odrzucenie nie zmienia sąsiednich kart
  await r03.getByRole("button", { name: "Odrzuć", exact: true }).click();
  await r03.getByLabel("Powód odrzucenia").fill("test1");
  await r03.getByRole("button", { name: "Odrzuć — nie sugeruj więcej" }).click();
  await expect(r03).toHaveCount(0);
  await expect(client.getByRole("button", { name: /^Powiąż: B-01 używa pojęcia T-KLIENT-BANKU/ })).toBeVisible();
  await expect(r01.getByRole("button", { name: "Odrzuć", exact: true })).toBeVisible();

  // przywrócenie i ponowne odrzucenie
  await page.getByRole("button", { name: "Pokaż odrzucone (1)" }).click();
  const dismissed = page.getByRole("list", { name: "Odrzucone sugestie" });
  await dismissed.getByRole("button", { name: "przywróć" }).click();
  await expect(r03).toHaveCount(1);
  await expect(r03.getByRole("button", { name: /^Powiąż: B-01 stosuje regułę R-03/ })).toBeVisible();
  await r03.getByRole("button", { name: "Odrzuć", exact: true }).click();
  await r03.getByLabel("Powód odrzucenia").fill("test2");
  await r03.getByRole("button", { name: "Odrzuć — nie sugeruj więcej" }).click();
  await expect(r03).toHaveCount(0);
  await expect(page.getByRole("form", { name: "Odrzucenie sugestii" })).toHaveCount(0);
  await expect(dismissed).toContainText("test2");
  await expect(client.getByRole("button", { name: /^Powiąż: B-01 używa pojęcia T-KLIENT-BANKU/ })).toBeVisible();
  await shot(page, "08-ponowne-odrzucenie");
  expect(duplicateKeys).toEqual([]);
});

test("edytor tekstu: kolumny tabeli można dodawać i usuwać (uwaga 48)", async ({ page }) => {
  await loginAs(page, "analityk.b@bank.example.com");
  await page.goto("/");
  await settle(page);
  await page.locator(".item[data-key='B-03']").click();
  const drawer = drawerOf(page);
  await drawer.getByRole("button", { name: "Edytuj" }).click();
  const form = page.locator(".story-editor"); // kreator storki (iteracja 9)
  const editor = form.getByRole("textbox", { name: "Treść" });
  await editor.click();
  await page.keyboard.press("ControlOrMeta+End");
  await page.keyboard.press("Enter");
  await form.getByRole("button", { name: "Wstaw tabelę" }).click();
  const headers = editor.locator("table tr").first().locator("th");
  await expect(headers).toHaveCount(3);
  await page.keyboard.type("Parametr");
  await form.getByRole("button", { name: "Dodaj kolumnę" }).click();
  await expect(headers).toHaveCount(4);
  await form.getByRole("button", { name: "Usuń kolumnę" }).click();
  await form.getByRole("button", { name: "Usuń kolumnę" }).click();
  await expect(headers).toHaveCount(2);
  await shot(page, "09-usuwanie-kolumny");
  await form.getByRole("button", { name: "Zapisz" }).click();
  await expect(page.locator(".toast")).toContainText("Zapisano wersję");
  await expect(drawer.locator(".rich table tr").first().locator("th")).toHaveCount(2);
});

test("zakładka „Historia zmian” w artefakcie: długi wpis ma „rozwiń” i „zwiń” (uwaga 52)", async ({ page }) => {
  await loginAs(page, "analityk.a@bank.example.com");
  await page.goto("/");
  await settle(page);
  await page.locator(".item[data-key='A-01']").click();
  const drawer = drawerOf(page);
  await drawer.getByRole("tab", { name: "Historia zmian" }).click();
  const row = drawer.locator(".h-row", { hasText: "Pytanie #1 do A-01 (adresat" });
  await expect(row.locator(".sum")).toContainText("…");
  await row.getByRole("button", { name: "rozwiń" }).click();
  await expect(drawer.locator(".h-row.open .sum")).toContainText("także dla");
  await shot(page, "10-historia-zakladka-rozwin");
  await drawer.locator(".h-row.open").getByRole("button", { name: "zwiń" }).click();
  await expect(row.locator(".sum")).toContainText("…");
});
