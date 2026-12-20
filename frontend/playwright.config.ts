import { defineConfig } from "@playwright/test";

/**
 * Testy end-to-end: prawdziwy backend (z bazą testową i danymi przykładowymi) serwuje zbudowany interfejs.
 * Wymagają zbudowanego frontu (npm run build) i PostgreSQL z bazą awb_test.
 */
const port = 8765;
const db = process.env.AWB_E2E_DATABASE_URL ?? "postgresql+psycopg://awb:awb@localhost:5432/awb_test";

export default defineConfig({
  testDir: "./e2e",
  fullyParallel: false,
  workers: 1,
  retries: 0,
  // CI jest 2–3 razy wolniejsze od laptopa: 5 s (domyślnie) bywało za mało na pierwsze pobranie danych po przekierowaniach.
  expect: { timeout: 10_000 },
  reporter: [["list"]],
  use: {
    baseURL: `http://localhost:${port}`,
    locale: "pl-PL",
    viewport: { width: 1360, height: 900 },
    screenshot: "only-on-failure", // zrzut przy porażce trafia do test-results (artefakt w CI), żeby było widać, co było na ekranie
    deviceScaleFactor: process.env.AWB_SCREENSHOTS ? 2 : 1,
    launchOptions: process.env.PW_CHROMIUM_PATH ? { executablePath: process.env.PW_CHROMIUM_PATH } : {},
  },
  webServer: {
    cwd: "../backend",
    command: `uv run alembic downgrade base && uv run alembic upgrade head && uv run uvicorn app.main:app --port ${port}`,
    url: `http://localhost:${port}/health`,
    timeout: 120_000,
    reuseExistingServer: false,
    env: {
      AWB_DATABASE_URL: db,
      AWB_SEED_ON_START: "true",
      AWB_SEED_AI_DEMO: "false", // scenariusze e2e same wczytują transkrypty — zaczynają od pustych źródeł
      AWB_FRONTEND_DIST: "../frontend/dist",
      AWB_AUTH_MODE: "dev",
      // Zapasowy dostawca AI (ADR-26) w symulacji — scenariusz „limit wyczerpany → zapasowy za zgodą analityka”.
      AWB_AI_SECONDARY_PROVIDER: "simulated",
      AWB_AI_SECONDARY_MODEL: "mistral-small-latest",
      AWB_AI_SECONDARY_LABEL: "Mistral, UE",
    },
  },
});
