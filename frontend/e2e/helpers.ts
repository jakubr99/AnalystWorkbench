import type { Page } from "@playwright/test";

/**
 * Czeka, aż aplikacja skończy przekierowania startowe („/” → przestrzeń → projekt → proces) i pobierze dane.
 * Bez tego test klikał element, a chwilę później przekierowanie albo odpowiedź serwera nadpisywały to kliknięcie
 * — na wolniejszej maszynie (CI) kończyło się losowym niepowodzeniem innego testu za każdym razem.
 */
export async function settle(page: Page) {
  // „/”, „/w/<id>” i „/w/<id>/p/<id>” to tylko przystanki przekierowania (Home → WorkspaceHome → ProjectHome → proces).
  // Przekierowanie przenosi parametry adresu z chwili renderu, więc kliknięcie przed jego końcem (np. „Zamknij” panel
  // otwarty linkiem ?a=…) było nadpisywane i panel otwierał się ponownie.
  await page.waitForURL((url) => !/^\/(w\/[^/]+(\/p\/[^/]+)?)?$/.test(url.pathname));
  await page.waitForLoadState("networkidle");
}

/** Mapa powiązań projektu jest widokiem Biblioteki (iteracja 13): Biblioteka → „Mapa powiązań”. */
export async function openProjectMap(page: Page) {
  await page.getByRole("navigation", { name: "Sekcje" }).getByRole("link", { name: "Biblioteka" }).click();
  await page.getByRole("navigation", { name: "Widoki biblioteki" }).getByRole("link", { name: "Mapa powiązań" }).click();
}
