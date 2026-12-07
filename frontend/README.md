# Analyst Workbench — interfejs

React + TypeScript (Vite), TanStack Query, typy API generowane z OpenAPI backendu (`src/api/schema.ts`).

## Uruchomienie deweloperskie

Backend musi działać na porcie 8000 (zob. `backend/README.md`) — Vite przekierowuje do niego zapytania `/api`.

```bash
npm ci
```

```bash
npm run dev
```

W produkcji interfejs jest budowany (`npm run build`) i serwowany przez backend — jeden adres, jeden obraz Docker (ADR-10).

## Polecenia

| Polecenie | Co robi |
|---|---|
| `npm run build` | Sprawdzenie typów i budowa do `dist/` |
| `npx eslint src e2e` | Lint |
| `npm run api:types` | Typy TypeScript z `src/api/openapi.json` (po zmianie API w backendzie) |
| `npx playwright test --trace off` | Testy end-to-end: startuje backend z bazą testową i danymi przykładowymi, klika scenariusze w przeglądarce |

## Struktura

| Ścieżka | Zawartość |
|---|---|
| `src/api/` | Klient API, typy, zapytania i zmiany (hooki TanStack Query) |
| `src/pages/` | Ekrany: tablica procesu, do przeglądu, historia, start |
| `src/components/` | Układ, karta artefaktu, panel szczegółów artefaktu |
| `src/lib/` | Etykiety po polsku, kontekst (przestrzeń/projekt/proces, rola) |
| `e2e/` | Scenariusze end-to-end |

## Logowanie

Na razie tryb deweloperski: wybrany w nagłówku użytkownik jest wysyłany w nagłówku `X-User-Email`. Logowanie firmowe (OIDC) — w kolejnych iteracjach.
