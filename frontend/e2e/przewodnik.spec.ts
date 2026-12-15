import { expect, test } from "@playwright/test";
import { settle } from "./helpers";

/** Przewodnik biznesowy (/przewodnik): dostępny ze stopki, role, scenariusze, tryb prowadzącego. */

const SHOTS = process.env.AWB_SCREENSHOTS?.endsWith("przewodnik") ? process.env.AWB_SCREENSHOTS : undefined;

test("przewodnik: link w stopce, role, scenariusze i tryb prowadzącego", async ({ page }) => {
  await page.addInitScript(() => localStorage.setItem("awb.userEmail", "analityk.a@bank.example.com"));
  await page.goto("/");
  await settle(page);
  await expect(page.locator(".item[data-key='A-01']")).toBeVisible();
  await page.getByRole("contentinfo").getByRole("link", { name: "Przewodnik" }).click();
  await expect(page).toHaveURL(/\/przewodnik$/);
  await expect(page.getByRole("heading", { name: /przewodnik biznesowy/ })).toBeVisible();
  if (SHOTS) await page.screenshot({ path: `${SHOTS}/01-przewodnik.png`, fullPage: true });

  await page.getByRole("tab", { name: "Administrator systemu" }).click();
  await expect(page.getByTestId("guide-role")).toContainText("Celowo nie ma dostępu do treści");
  await page.getByRole("tab", { name: "Lider procesu" }).click();
  await expect(page.getByTestId("guide-role")).toContainText("nie ma osobnego konta");
  if (SHOTS) await page.locator("#role").screenshot({ path: `${SHOTS}/02-role.png` });

  await expect(page.locator("[data-scenario='zmiana-reguly']")).toContainText("R-01");
  await expect(page.getByTestId("guide-presenter")).toHaveCount(0);
  await page.getByLabel("Tryb prowadzącego").check();
  await expect(page.getByTestId("guide-presenter")).toContainText("Wersja 15 minut");
  if (SHOTS) await page.locator("#prowadzacy").screenshot({ path: `${SHOTS}/03-prowadzacy.png` });

  await page.locator("[data-scenario='zmiana-reguly']").getByRole("button", { name: /Otwórz demo/ }).click();
  await expect(page).toHaveURL(/\/$|\/w\//);
});
