import type { Page } from "@playwright/test";

/**
 * Czeka, aż aplikacja skończy przekierowania startowe („/” → przestrzeń → projekt → proces) i pobierze dane.
 * Bez tego test klikał element, a chwilę później przekierowanie albo odpowiedź serwera nadpisywały to kliknięcie
 * — na wolniejszej maszynie (CI) kończyło się losowym niepowodzeniem innego testu za każdym razem.
 */
export async function settle(page: Page) {
  await page.waitForURL((url) => url.pathname !== "/");
  await page.waitForLoadState("networkidle");
}
