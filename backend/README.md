# Analyst Workbench — backend

API żywego modelu wymagań: przestrzenie robocze, projekty, procesy, artefakty z wersjami, relacje, aktualność (podejrzane powiązania), analiza wpływu i dziennik audytu.

**Stos:** Python 3.13 · FastAPI · SQLAlchemy 2 · Alembic · PostgreSQL 16 (+ pgvector) · uv — uzasadnienie w ADR-08 (`docs/analyst-workbench.md`).

## Uruchomienie

### Docker (najprościej)

Z katalogu głównego repozytorium — obraz zawiera backend i zbudowany interfejs, dane przykładowe ładują się przy pierwszym starcie:

```bash
docker compose up --build
```

Aplikacja: http://localhost:8000 · API: http://localhost:8000/docs (interaktywna dokumentacja Swagger).

### Bez Dockera

Wymaga PostgreSQL 16 z bazą `awb` (użytkownik/hasło `awb`) lub własnego adresu w `AWB_DATABASE_URL`.

```bash
uv sync
```

```bash
uv run alembic upgrade head
```

```bash
uv run python -m app.seed.kredyt
```

```bash
uv run uvicorn app.main:app --reload
```

## Konfiguracja

Zmienne środowiskowe z prefiksem `AWB_` (lub plik `.env`):

| Zmienna | Domyślnie | Opis |
|---|---|---|
| `AWB_DATABASE_URL` | `postgresql+psycopg://awb:awb@localhost:5432/awb` | Adres bazy |
| `AWB_ENVIRONMENT` | `dev` | `dev` / `test` / `prod` |
| `AWB_AUTH_MODE` | `dev` | `dev` — użytkownik z nagłówka `X-User-Email` (tylko rozwój i testy); `oidc` — planowany (etap 4) |
| `AWB_FRESHNESS_PROPAGATION_DEPTH` | `1` | Jak daleko w grafie propagować flagę „do przeglądu” |
| `AWB_IMPACT_MAX_DEPTH` | `5` | Maksymalna głębokość analizy wpływu |
| `AWB_FRONTEND_DIST` | `../frontend/dist` | Katalog zbudowanego interfejsu; jeśli istnieje, backend serwuje go pod `/` |
| `AWB_SEED_ON_START` | `false` | Załaduj dane przykładowe przy starcie, jeśli ich nie ma |
| `AWB_DEMO_PASSWORD` | — | Hasło do publicznej wersji demonstracyjnej (HTTP Basic); puste = brak blokady |
| `AWB_AI_PROVIDER` | `simulated` | Dostawca AI (ADR-19): `simulated` — bez klucza (nagrania i heurystyka, demo, testy); `anthropic` — Messages API, wymaga `AWB_AI_API_KEY` |
| `AWB_AI_API_KEY`, `AWB_AI_BASE_URL` | — / adres API dostawcy | Klucz i opcjonalnie adres (np. brama korporacyjna) |
| `AWB_AI_MODEL_SMALL` / `_MEDIUM` / `_LARGE` | `claude-haiku-5-5` / `claude-sonnet-5-5` / `claude-opus-5-5` | Modele per poziom operacji; `AWB_AI_EFFORT` — głębokość rozumowania |
| `AWB_AI_MAX_INPUT_TOKENS`, `AWB_AI_CONFIRM_ABOVE_TOKENS` | `60000`, `20000` | Limit wejścia jednej ekstrakcji (powyżej: 422) i próg, od którego prawdziwy dostawca wymaga potwierdzenia kosztu |
| `AWB_AI_WORKER` | `true` | Wątek roboczy operacji AI w tle (ADR-20); w testach `false` |
| `AWB_SKILLS_DIR` | `skills/` w repozytorium | Katalog skilli; w obrazie Docker `/app/skills` |
| `AWB_DEMO_MATERIALS` | `true` | „Wczytaj przykładowy transkrypt” (baza materiałów demo); w produkcji wyłącz |

Adres bazy w formacie `postgres://…` (typowy dla hostingów) jest akceptowany.

## Testy

Testy działają na **prawdziwym PostgreSQL** (baza `awb_test`), z migracjami Alembic wykonywanymi w górę i w dół na starcie.

```bash
uv run pytest
```

```bash
uv run ruff check app tests && uv run ruff format --check app tests
```

## Struktura

| Ścieżka | Zawartość |
|---|---|
| `app/models/` | Model domeny (encje SQLAlchemy) i słowniki wartości |
| `app/schemas/` | Schematy wejścia/wyjścia API |
| `app/services/` | Logika domenowa: wersjonowanie, propagacja zmian, analiza wpływu, audyt |
| `app/api/` | Endpointy i kontrola uprawnień |
| `app/seed/` | Dane przykładowe (proces kredytowy) |
| `alembic/` | Migracje bazy danych |
| `tests/` | Testy API i logiki na prawdziwej bazie |

## Kluczowe zasady

- **Treść artefaktu żyje w wersjach.** Zmiana tytułu, treści lub atrybutów tworzy nową wersję; zmiana statusu, właściciela lub kroku — nie.
- **Relacja jest skierowana: źródło zależy od celu.** Gdy cel się zmienia, relacja staje się „podejrzana”, a źródło dostaje flagę „do przeglądu”. `POST /artifacts/{id}/review` potwierdza aktualność.
- **Uprawnienia:** czytelnik < kontrybutor < analityk < właściciel. Brak członkostwa w przestrzeni → 404 (nie ujawniamy istnienia zasobu).
- **Dziennik audytu jest tylko do dopisywania** — wymusza to wyzwalacz w bazie, nie tylko kod aplikacji.
