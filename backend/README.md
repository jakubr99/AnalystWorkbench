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
| `AWB_SEED_AI_DEMO` | `true` | Dane przykładowe z przetworzonymi transkryptami (nagrania symulacji, bez zapytań do modelu) |
| `AWB_DEMO_PASSWORD` | — | Hasło do publicznej wersji demonstracyjnej (HTTP Basic); puste = brak blokady |
| `AWB_GUEST_PASSWORD` | — | Osobne hasło dla loginu `guest` (np. dla prowadzącego), daje ten sam dostęp; puste = brak |
| `AWB_INTEGRATIONS_MODE` | `mock` | Integracje (ADR-21, ADR-31): `mock` — symulacja Jiry, Confluence i Teams; `off` — wyłączone; `live` — symulacja dalej domyślna, ale administrator może przełączyć wybrany projekt na Atlassian Cloud (Ustawienia → projekt). Nieznana wartość = ostrzeżenie w logu i `mock` |
| `AWB_ATLASSIAN_BASE_URL`, `AWB_ATLASSIAN_EMAIL`, `AWB_ATLASSIAN_API_TOKEN` | — | Jedno połączenie z Atlassian Cloud na instalację: adres witryny (`https://<nazwa>.atlassian.net`, ten sam dla Jiry i Confluence), e-mail konta technicznego i jego token API. **Token tylko w ustawieniach serwera (np. panel Render), nigdy w repozytorium ani w czacie** |
| `AWB_ATLASSIAN_TIMEOUT_S`, `AWB_JIRA_FETCH_LIMIT` | `10`, `200` | Limit czasu jednego zapytania do Atlassian (sekundy) i największa liczba zgłoszeń pobieranych jednym „Pobierz z Jiry” |
| `AWB_JIRA_AC_FIELD` | puste | Identyfikator własnego pola Jiry na kryteria akceptacji (np. `customfield_10050`); puste = sekcja „Kryteria akceptacji” w opisie zgłoszenia |
| `AWB_AI_PROVIDER` | `simulated` | Dostawca AI (ADR-19): `simulated` — bez klucza (nagrania i heurystyka, demo, testy); `anthropic` — Messages API, wymaga `AWB_AI_API_KEY`; `openai` — API zgodne z OpenAI (Chat Completions: Gemini, Groq, OpenRouter, Azure, serwery lokalne) |
| `AWB_AI_API_KEY`, `AWB_AI_BASE_URL` | — / puste = adres dostawcy (`api.anthropic.com`, `https://api.openai.com/v1`) | Klucz i opcjonalnie adres (brama korporacyjna; dla Gemini `https://generativelanguage.googleapis.com/v1beta/openai/`) |
| `AWB_AI_MODEL` | — | Jeden model dla wszystkich poziomów, gdy nie ustawiono modelu poziomu (`AWB_AI_MODEL_*` mają pierwszeństwo) |
| `AWB_AI_JSON_MODE` | `json_schema` | Adapter `openai`: `json_schema` (structured outputs) albo `json_object` (schemat w prompcie — dla dostawców bez obsługi schematu) |
| `AWB_AI_REASONING_EFFORT` | puste | Adapter `openai`: głębokość rozumowania (`none`, `minimal`, `low`, `medium`, `high`); dla Gemini Flash zalecane `low` — krótsza odpowiedź |
| `AWB_AI_FALLBACK_MODEL` | puste | Adapter `openai`: model zapasowy, gdy główny jest przeciążony (500/503) lub ma wyczerpany limit (429) także po ponowieniach |
| `AWB_AI_FREE_PLAN` | `false` | Darmowy plan: koszt 0 i brak potwierdzania kosztu przed uruchomieniem |
| `AWB_AI_RETRIES`, `AWB_AI_RETRY_MAX_WAIT_S` | `2`, `60` | Ponowienia przy 429/5xx (czekanie wg `Retry-After`/`retryDelay`, nie dłużej niż limit); dzienny limit dostawcy → od razu błąd po polsku |
| `AWB_AI_MODEL_SMALL` / `_MEDIUM` / `_LARGE` | puste (bez nich i bez `AWB_AI_MODEL`: `claude-haiku-5-5` / `claude-sonnet-5-5` / `claude-opus-5-5`) | Modele per poziom operacji (ADR-26); `AWB_AI_EFFORT` — głębokość rozumowania |
| `AWB_AI_TIER_OF` | puste | JSON nadpisujący przypisanie rodzaju operacji do poziomu (domyślnie ekstrakcja — duży, ocena i kryteria — średni, szkic — mały), np. `{"story_draft": "medium"}` |
| `AWB_AI_DAILY_REQUEST_LIMITS` | puste | JSON: dzienny limit zapytań per model, np. `{"gemini-2.5-flash": 20}`; wyczerpany limit blokuje tylko ten model |
| `AWB_AI_SECONDARY_PROVIDER`, `_BASE_URL`, `_API_KEY`, `_MODEL`, `_FREE_PLAN`, `_LABEL`, `_JSON_MODE` | puste | Zapasowy dostawca (ADR-26) — używany tylko po zgodzie analityka; `_LABEL` to nazwa w interfejsie |
| `AWB_AI_EXTRA_PRICES` | puste | JSON z cenami modeli spoza tabeli (szacunek „gdyby był płatny” w „Zużyciu AI”); ceny sprawdź u dostawcy |
| `AWB_AI_MAX_INPUT_TOKENS`, `AWB_AI_CONFIRM_ABOVE_TOKENS` | `60000`, `20000` | Limit wejścia jednej ekstrakcji (powyżej: 422) i próg, od którego prawdziwy dostawca wymaga potwierdzenia kosztu |
| `AWB_AI_WORKER` | `true` | Wątek roboczy operacji AI w tle (ADR-20); w testach `false` |
| `AWB_SKILLS_DIR` | `skills/` w repozytorium | Katalog skilli; w obrazie Docker `/app/skills` |
| `AWB_DEMO_MATERIALS` | `true` | „Wczytaj przykładowy transkrypt” (baza materiałów demo); w produkcji wyłącz |

### Darmowe AI: Gemini

1. W Google AI Studio utwórz klucz API (bez karty płatniczej).
2. Ustaw: `AWB_AI_PROVIDER=openai`, `AWB_AI_BASE_URL=https://generativelanguage.googleapis.com/v1beta/openai/`, `AWB_AI_API_KEY=<klucz>`, `AWB_AI_MODEL=<aktualny model z rodziny Flash>`, `AWB_AI_FREE_PLAN=true`.
3. Zalecane: `AWB_AI_REASONING_EFFORT=low` (bez tego model długo „myśli” i ekstrakcja trwa kilka minut).
4. Zalecane: `AWB_AI_FALLBACK_MODEL=<lżejszy model, np. z rodziny Flash-Lite>` — najnowsze modele w darmowym planie bywają przeciążone (503); wtedy po ponowieniach (15 s, 30 s) aplikacja próbuje modelu zapasowego. Limity dzienne Gemini są liczone osobno dla każdego modelu.
5. Gdy dostawca odrzuca schemat: `AWB_AI_JSON_MODE=json_object`.
6. Routing modeli i zapasowy dostawca (ADR-26), przykład konfiguracji demo: `AWB_AI_MODEL_LARGE=<Flash>`, `AWB_AI_MODEL_MEDIUM=<Flash>`, `AWB_AI_MODEL_SMALL=<Flash-Lite>`, `AWB_AI_DAILY_REQUEST_LIMITS={"<Flash>": 20, "<Flash-Lite>": 500}` (wartości do sprawdzenia w AI Studio), zapasowy: `AWB_AI_SECONDARY_PROVIDER=openai`, `AWB_AI_SECONDARY_BASE_URL=https://api.mistral.ai/v1`, `AWB_AI_SECONDARY_MODEL=mistral-small-latest`, `AWB_AI_SECONDARY_API_KEY=<klucz>`, `AWB_AI_SECONDARY_LABEL=Mistral, UE`. Ręczne porównanie modeli: `docs/pomiary/README.md`.
7. Przebieg operacji widać w logach aplikacji (Render → Logs): `Operacja AI … start`, `Dostawca AI: odpowiedź … po … ms`, a przy błędzie — komunikat i kod HTTP.
8. Stopka pokaże „AI: API zgodne z OpenAI · <model> (darmowy plan)”.

Uwaga: w darmowym planie Google może wykorzystywać treści do ulepszania produktów — **tylko dane fikcyjne**; w banku wyłącznie płatny endpoint w UE z umową wykluczającą trenowanie. Limity i nazwy modeli zmieniają się bez zapowiedzi (dlatego model jest w konfiguracji). Uzasadnienie wyboru: ADR-19 w `docs/analyst-workbench.md`.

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
