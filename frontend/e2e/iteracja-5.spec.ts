import { expect, test, type Page } from "@playwright/test";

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
  await page.locator(".item[data-key='B-02']").click();
  const drawer = drawerOf(page);
  await drawer.getByRole("button", { name: "Edytuj" }).click();
  const ac = drawer.getByLabel("Kryteria akceptacji (jedno w linii)");
  await ac.fill(`${await ac.inputValue()}\nIntegracja z systemem centralnym.`);
  await drawer.getByRole("button", { name: "Zapisz" }).click();
  await expect(page.getByRole("status")).toContainText("Zapisano wersję");
  await drawer.getByRole("button", { name: "Zamknij" }).click();

  await nav(page).getByRole("link", { name: /Biblioteka/ }).click();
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

test("edycja storki: przyciski przepływu po prawej, okno zamyka tylko „Anuluj” (uwagi 42, 44)", async ({ page }) => {
  await loginAs(page, "analityk.b@bank.example.com");
  await page.goto("/");
  await page.locator(".item[data-key='B-01']").click();
  const drawer = drawerOf(page);
  await drawer.getByRole("button", { name: "Edytuj" }).click();
  const bar = drawer.getByLabel("Przepływ statusu");
  const barBox = (await bar.boundingBox())!;
  const cancelBox = (await bar.getByRole("button", { name: "Anuluj storkę" }).boundingBox())!;
  expect(cancelBox.x + cancelBox.width).toBeGreaterThan(barBox.x + barBox.width - 40); // wyrównany do prawej
  await shot(page, "03-edycja-przyciski");

  // niezapisane zmiany: zamknięcie panelu pyta o potwierdzenie
  await drawer.getByLabel("Tytuł").fill("Weryfikacja danych klienta — zmiana robocza");
  page.once("dialog", (d) => d.dismiss());
  await drawer.getByRole("button", { name: "Zamknij" }).click();
  await expect(drawer).toBeVisible();
  page.once("dialog", (d) => d.accept());
  await drawer.getByRole("button", { name: "Anuluj", exact: true }).click();
  await expect(drawer.getByRole("button", { name: "Edytuj" })).toBeVisible();
  await drawer.getByRole("button", { name: "Zamknij" }).click();

  // okno tworzenia: kliknięcie obok nie zamyka
  await page.getByRole("button", { name: "+ Dodaj user story" }).click();
  const dialog = page.getByRole("dialog", { name: "Nowy artefakt" });
  await dialog.getByLabel("Tytuł").fill("Storka w trakcie pisania");
  await page.mouse.click(15, 450);
  await expect(dialog).toBeVisible();
  page.once("dialog", (d) => d.accept());
  await dialog.getByRole("button", { name: "Anuluj" }).click();
  await expect(dialog).toHaveCount(0);
});

test("historia: „rozwiń” pokazuje pełną treść skróconego wpisu (uwaga 43)", async ({ page }) => {
  await loginAs(page, "lider@bank.example.com");
  await page.goto("/");
  await nav(page).getByRole("link", { name: "Historia" }).click();
  await page.getByRole("group", { name: "Filtr historii" }).getByRole("button", { name: "Pytania" }).click();
  const row = page.locator(".h-row", { hasText: "Pytanie #2 do C-01 (adresat" });
  await expect(row.locator(".sum")).toContainText("…");
  await row.getByRole("button", { name: "rozwiń" }).click();
  await expect(row.locator(".full-text")).toContainText("silnego uwierzytelnienia?");
  await shot(page, "04-historia-pelna-tresc");
});

test("administrator: przestrzeń z liderem, projekt, proces i kroki (uwaga 45)", async ({ page }) => {
  await loginAs(page, "admin@bank.example.com");
  await page.goto("/");
  await expect(page.getByRole("heading", { name: "Administracja" })).toBeVisible();
  await expect(page.getByRole("region", { name: "Przestrzeń Departament Kredytów Detalicznych" })).toContainText(
    "Lider zespołu: Lider zespołu analityków",
  );

  await page.getByRole("button", { name: "+ Nowa przestrzeń" }).click();
  const wsForm = page.getByRole("form", { name: "Nowa przestrzeń" });
  await wsForm.getByLabel("Nazwa przestrzeni").fill("Departament Kart");
  await wsForm.getByLabel("E-mail lidera zespołu").fill("lider.kart@bank.example.com");
  await wsForm.getByLabel("Imię i nazwisko lidera").fill("Lider zespołu kart");
  await wsForm.getByRole("button", { name: "Utwórz przestrzeń" }).click();
  const ws = page.getByRole("region", { name: "Przestrzeń Departament Kart" });
  await expect(ws).toContainText("Lider zespołu: Lider zespołu kart");

  await ws.getByRole("button", { name: "+ Nowy projekt" }).click();
  await ws.getByLabel("Klucz").fill("KART");
  await ws.getByLabel("Nazwa projektu").fill("Karta kredytowa online");
  await ws.getByRole("button", { name: "Utwórz projekt" }).click();
  const project = ws.getByRole("group", { name: "Projekt KART" });
  await project.getByRole("button", { name: "+ Nowy proces" }).click();
  await project.getByLabel("Nazwa procesu").fill("Wniosek o kartę");
  await project.getByLabel(/Kroki procesu/).fill("Złożenie wniosku\nDecyzja\nWeryfikacja");
  await project.getByRole("button", { name: /Utwórz proces/ }).click();
  const proc = project.getByRole("group", { name: "Proces Wniosek o kartę" });
  await proc.getByRole("button", { name: "Przesuń wyżej: S3" }).click();
  await expect(proc.locator(".admin-steps li").nth(1)).toContainText("Weryfikacja");
  await proc.getByLabel("Nazwa nowego kroku").fill("Wydanie karty");
  await proc.getByRole("button", { name: "+ Dodaj krok" }).click();
  await expect(proc.locator(".admin-steps li")).toHaveCount(4);
  await shot(page, "05-administracja");
});

test("lider konfiguruje zespół, analityk widzi skład bez edycji (uwaga 45)", async ({ page, context }) => {
  await loginAs(page, "lider@bank.example.com");
  page.on("dialog", (d) => d.accept());
  await page.goto("/");
  await nav(page).getByRole("link", { name: "Zespół" }).click();
  await expect(page.getByRole("heading", { name: /Zespół/ })).toBeVisible();
  const add = page.getByRole("form", { name: "Dodaj osobę do zespołu" });
  await add.getByLabel("E-mail").fill("ewa.nowak@bank.example.com");
  await add.getByLabel("Imię i nazwisko").fill("Ewa Nowak — PO");
  await add.getByLabel("Rola").selectOption("contributor");
  await add.getByRole("button", { name: "Dodaj do zespołu" }).click();
  const row = page.locator(".team-row[data-email='ewa.nowak@bank.example.com']");
  await expect(row).toContainText("Ewa Nowak — PO");
  await row.getByLabel("Rola: Ewa Nowak — PO").selectOption("analyst");
  await expect(row.getByLabel("Rola: Ewa Nowak — PO")).toHaveValue("analyst");
  await shot(page, "06-zespol");
  await row.getByRole("button", { name: "Usuń z zespołu: Ewa Nowak — PO" }).click();
  await expect(row).toHaveCount(0);

  const other = await context.newPage();
  await other.addInitScript(() => localStorage.setItem("awb.userEmail", "analityk.a@bank.example.com"));
  await other.goto("/");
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
  await page.locator(".item[data-key='B-01']").click();
  const drawer = drawerOf(page);
  await drawer.getByRole("button", { name: "Edytuj" }).click();
  const ac = drawer.getByLabel("Kryteria akceptacji (jedno w linii)");
  // dwa podobne kryteria jednej storki — wcześniej dawały dwie karty z tym samym odciskiem
  await ac.fill(`${await ac.inputValue()}\nOkres kredytowania 15 miesięcy\nOkres kredytowania: 15 miesięcy.`);
  await drawer.getByRole("button", { name: "Zapisz" }).click();
  await expect(page.getByRole("status")).toContainText("Zapisano wersję");
  await drawer.getByRole("button", { name: "Zamknij" }).click();

  await nav(page).getByRole("link", { name: /Biblioteka/ }).click();
  const r03 = page.getByRole("article", { name: "Podobne do R-03" });
  await expect(r03).toHaveCount(1);
  await expect(r03.getByRole("listitem")).toHaveCount(2);
  const r01 = page.getByRole("article", { name: "Podobne do R-01" });
  await expect(r01).toContainText("Powiązanie z R-01 już istnieje");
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
  await page.locator(".item[data-key='B-03']").click();
  const drawer = drawerOf(page);
  await drawer.getByRole("button", { name: "Edytuj" }).click();
  const editor = drawer.getByRole("textbox", { name: "Treść" });
  await editor.click();
  await page.keyboard.press("ControlOrMeta+End");
  await page.keyboard.press("Enter");
  await drawer.getByRole("button", { name: "Wstaw tabelę" }).click();
  const headers = editor.locator("table tr").first().locator("th");
  await expect(headers).toHaveCount(3);
  await page.keyboard.type("Parametr");
  await drawer.getByRole("button", { name: "Dodaj kolumnę" }).click();
  await expect(headers).toHaveCount(4);
  await drawer.getByRole("button", { name: "Usuń kolumnę" }).click();
  await drawer.getByRole("button", { name: "Usuń kolumnę" }).click();
  await expect(headers).toHaveCount(2);
  await shot(page, "09-usuwanie-kolumny");
  await drawer.getByRole("button", { name: "Zapisz" }).click();
  await expect(page.getByRole("status")).toContainText("Zapisano wersję");
  await expect(drawer.locator(".rich table tr").first().locator("th")).toHaveCount(2);
});

test("zakładka „Historia zmian” w artefakcie: długi wpis ma „rozwiń” i „zwiń” (uwaga 49)", async ({ page }) => {
  await loginAs(page, "analityk.a@bank.example.com");
  await page.goto("/");
  await page.locator(".item[data-key='A-01']").click();
  const drawer = drawerOf(page);
  await drawer.getByRole("tab", { name: "Historia zmian" }).click();
  const row = drawer.locator(".h-row", { hasText: "Pytanie #1 do A-01 (adresat" });
  await expect(row.locator(".sum")).toContainText("…");
  await row.getByRole("button", { name: "rozwiń" }).click();
  await expect(row.locator(".full-text")).toContainText("także dla");
  await shot(page, "10-historia-zakladka-rozwin");
  await row.getByRole("button", { name: "zwiń" }).click();
  await expect(row.locator(".full-text")).toHaveCount(0);
});
