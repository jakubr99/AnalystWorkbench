# Architektura — stan kodu

Dokumentacja techniczna dla osób (i sesji Claude) zmieniających kod. Opisuje **faktyczny stan repozytorium**; wizja i stan docelowy są w `docs/analyst-workbench.md` (sekcja 7 i ADR). Gdy zmieniasz strukturę opisaną tutaj, zaktualizuj ten plik w tym samym PR.

## Całość

```
przeglądarka ──► FastAPI (backend/app) ──► PostgreSQL 16 (+pgvector)
                  │  /api/v1/*   – API REST (OpenAPI)
                  │  /health     – stan aplikacji i bazy
                  │  /assets, /* – zbudowany frontend (frontend/dist), powrót do index.html
```

- **Jeden obraz Docker** (ADR-10): etap 1 buduje front (`npm run build`), etap 2 to backend z `frontend_dist`. Przy starcie kontenera: `alembic upgrade head`, potem `uvicorn`.
- **Demo:** Render buduje obraz z `main` po każdym merge (`render.yaml`, ADR-11); baza w Neon. Hasło demo (`AWB_DEMO_PASSWORD`) to middleware HTTP Basic w `main.py`.
- **Uwierzytelnianie:** tryb `dev` — użytkownik z nagłówka `X-User-Email` (front ustawia go z `localStorage["awb.userEmail"]`). Nieznany e-mail tworzy użytkownika; e-mail z `AWB_ADMIN_EMAILS` dostaje flagę administratora. OIDC zaplanowane.

## Backend (`backend/app/`)

Warstwy — zależności idą tylko w dół:

| Warstwa | Pliki | Odpowiedzialność | Nie robi |
|---|---|---|---|
| Wejście | `main.py` | Tworzy aplikację, rejestruje routery z prefiksem `/api/v1`, serwuje front, hasło demo | Logiki domenowej |
| API | `api/routes/*.py`, `api/deps.py` | Ścieżki, walidacja wejścia (schematy), **uprawnienia** (`load_*`, `require_role`), mapowanie na schemat wyjściowy | Zapisu historii i wersji na własną rękę |
| Schematy | `schemas/__init__.py` | Pydantic: `*Create`, `*Update` (pola opcjonalne), `*Out` (`ORM`, `from_attributes`) | — |
| Serwisy | `services/*.py` | Logika domenowa: wersje, propagacja aktualności, przejścia statusów, pytania, graf, audyt | `commit` (tylko `flush`), sprawdzania ról użytkownika (to robi API) |
| Model | `models/entities.py`, `models/enums.py` | Encje SQLAlchemy, słowniki wartości i etykiety po polsku | — |
| Baza | `db.py`, `alembic/` | Silnik, sesja na żądanie, konwencja nazw ograniczeń, migracje | — |
| Dane przykładowe | `seed/kredyt.py` | Proces kredytowy, użytkownicy demo; bezpieczny do ponownego uruchomienia (gdy przestrzeń istnieje, tylko uzupełnia bibliotekę) | — |

Serwisy:

| Plik | Zakres |
|---|---|
| `services/artifacts.py` | Tworzenie i zmiana artefaktu (wersje, historia „było → jest”), propagacja aktualności, przegląd, relacje, analiza wpływu (rekurencyjne CTE), wyodrębnianie reguły, notatki |
| `services/workflow.py` | Tabele przejść statusów (storka / biblioteka), Definition of Ready, zmiana statusu |
| `services/questions.py` | Pytania do biznesu w storkach, wpisy w wątku, słownik adresatów |
| `services/graph.py` | Otoczenie artefaktu, graf projektu (artefakty projektu oraz wszystkie elementy przestrzeni, także bez powiązań — jak w bibliotece), kandydaci do biblioteki (skrypt, bez AI — ADR-15), w tym brakujące powiązania i odciski odrzuconych sugestii |
| `services/content.py` | Oczyszczanie HTML treści (`sanitize_html`) |
| `services/team.py` | Zespoły i dostęp (ADR-17, ADR-18): `sync_workspace_access` (jedyne miejsce zmiany `memberships` — pochodnych od zespołów projektów), `ensure_leader` (lider procesu musi być w zespole projektu, dostaje rolę lidera), `keep_process_leads`, `keep_an_owner`, `leads_outside` (blokada zmiany zespołu projektu), `person` (osoba z katalogu) |
| `services/integrations.py` | Integracje (ADR-21): powiązania `ExternalLink`, stan synchronizacji liczony z odcisków treści (`remote_hash`), przekazanie storki do Jiry, wysyłanie i przyjmowanie zmian (przyjęcie = `update_artifact`, czyli nowa wersja), import zgłoszenia/strony, powiązanie z istniejącym artefaktem, publikacja rejestru pytań i specyfikacji procesu w Confluence, odłączenie; wpisy audytu `integration.*` |
| `services/audit.py` | `record()` — jedyny sposób zapisu do dziennika; `to_out()` — odczyt historii (uzupełnia `full_text` starych wpisów) |

Pakiet `integrations/` (poza warstwami — adaptery systemów zewnętrznych, ADR-21): `base.py` (interfejs `IntegrationAdapter`, `ExternalItem`, `OutboundItem`, wyjątki `IntegrationError` z kodami HTTP), `mock.py` (symulacja Jiry, Confluence i Teams: opóźnienia, awarie, walidacja po stronie „systemu”; dane w tabelach `mock_*`), `mock_data/` (dane startowe: `jira.json`, `confluence.json`, `teams.json`, pliki transkryptów w `teams/`), `registry.py` (wybór adaptera wg `AWB_INTEGRATIONS_MODE`, `get_simulator` do sterowania symulacją), `transcripts.py` (parser WebVTT/SRT/TXT z Teams na wypowiedzi — skrypt, ADR-15). Serwis i API znają tylko interfejs adaptera. **Podmiana symulacji na prawdziwe API:** nowa klasa dziedzicząca po `IntegrationAdapter` (np. klient REST Jiry z adresem i tokenem z konfiguracji), tryb w `Settings.integrations_mode` i gałąź w `registry.get_adapter`; serwis, router, schematy i ekran zostają bez zmian. Pliki transkryptów w `mock_data/teams/` są kopią `examples/kredyt-gotowkowy/transkrypty/` (test pilnuje zgodności).

Routery (`api/routes/`), każdy z polskim tagiem OpenAPI: `workspaces` (`/me`, przestrzenie z `PATCH` nazwy i wycofania, `/admin/workspaces`, `GET /workspaces/{id}/members` tylko do odczytu), `teams` (`/users`, zespoły, ich skład; ADR-18), `projects` (projekty z zespołem i wycofywaniem, procesy z wycofywaniem, kroki z usuwaniem, `PUT /processes/{id}/lead` — zmiany struktury administrator, kroki także lider procesu), `artifacts` (artefakty, wersje, historia, notatki, przegląd, wpływ, relacje), `workflow` (statusy, pytania, słowniki, pliki), `graph` (mapa, kandydaci, odrzucone sugestie), `audit` (historia przestrzeni), `integrations` (tag „Integracje”: przegląd systemów, podgląd elementów, powiązania, przekazanie do Jiry, publikacja w Confluence, wysyłanie i przyjmowanie zmian, import, powiązanie z artefaktem, sterowanie symulacją).

### Przebieg żądania zmieniającego dane

1. `get_session` otwiera sesję (jedna transakcja na żądanie). `SessionDep` używa `Depends(get_session, scope="function")`, żeby `commit` nastąpił **przed** wysłaniem odpowiedzi — bez tego przeglądarka mogła odczytać stan sprzed zapisu (losowe błędy e2e). Nie zmieniaj tego.
2. `get_current_user` ustala użytkownika.
3. Handler ładuje zasób przez `load_artifact(session, user, id, Role.analyst)` — 404 przy braku członkostwa, 403 przy zbyt niskiej roli.
4. Handler woła serwis, np. `update_artifact(...)`: nowa wersja → `propagate_change` → `audit.record`.
5. Handler zwraca schemat `*Out`; `get_session` robi `commit` (albo `rollback` przy wyjątku).

### Gdzie dodać nową funkcję w backendzie

1. Encja / pole → `models/entities.py` (+ eksport w `models/__init__.py`), słownik → `models/enums.py`.
2. Migracja → zob. `model-danych.md`.
3. Logika → nowy lub istniejący plik w `services/`; zapis audytu w tej samej funkcji.
4. Schematy → `schemas/__init__.py`.
5. Endpoint → `api/routes/<obszar>.py`; nowy router dopisz do pętli w `main.py`.
6. Test → `backend/tests/`.
7. Kontrakt → `export_openapi` + `npm run api:types`.

## Frontend (`frontend/src/`)

| Katalog / plik | Odpowiedzialność |
|---|---|
| `main.tsx`, `App.tsx` | Start, `QueryClient`, trasy |
| `api/client.ts` | Klient `openapi-fetch` z typami z `schema.ts`, nagłówek użytkownika, `unwrap()` → `ApiError` z komunikatem z backendu, aliasy typów (`Artifact`, `Relation`…) |
| `api/hooks.ts` | **Jedyne miejsce wywołań API**: hooki TanStack Query (`useX` do odczytu, `useCreateX`/`useUpdateX` do zmian). Po zmianie `useRefresh()` unieważnia powiązane klucze |
| `api/openapi.json`, `api/schema.ts` | Kontrakt generowany — **nie edytuj ręcznie** |
| `pages/` | Ekrany przypięte do tras |
| `components/` | Elementy wielokrotnego użytku: `Layout` (nawigacja, menu użytkownika), `ArtifactDrawer` (panel szczegółów, `?a=<id>`), `RichText` (edytor TipTap), `GraphView`/`LazyGraph`, `Workflow`, `Questions`, `HistoryList`… |
| `lib/labels.ts` | Etykiety po polsku dla słowników z API — **zsynchronizowane z `backend/app/models/enums.py`** |
| `lib/context.ts` | Kontekst z adresu (przestrzeń / projekt / proces), rola użytkownika |
| `lib/navigation.ts`, `history.ts`, `text.ts`, `theme.ts`, `unsaved.ts` | Pomocnicze: adresy, opisy historii, tekst, motyw, ostrzeżenie przed zamknięciem okna z niezapisanymi zmianami |
| `styles.css` | Jeden arkusz; kolory jako zmienne CSS `light-dark(...)` (motyw jasny / ciemny) |

**Potwierdzenia:** nigdy `window.confirm` / `alert` / `prompt`. Używaj `confirmDialog({ title, message, confirmLabel, danger })` z `components/ConfirmDialog.tsx` (zwraca `Promise<boolean>`; `<ConfirmHost />` jest w `main.tsx`). Operacje usuwające lub nieodwracalne: `danger: true`.

Trasy (`App.tsx`): `/w/:workspaceId` → `/p/:projectId` → `proc/:processId` (tablica), oraz `historia`, `aktualizacja`, `pytania`, `biblioteka`, `mapa`, `integracje` (`pages/Integrations.tsx`: powiązania i stan synchronizacji, zakładki Jira / Confluence / Teams z podglądem elementów, pasek stanu symulacji z awarią na żądanie), `zespol` (panel lidera, `pages/Team.tsx`); `/ustawienia` — panel administratora (`pages/Admin.tsx`, zakładki „Struktura” i „Zespoły”: drzewo Przestrzeń → Projekt → Proces i szczegóły zaznaczonego elementu — zespół projektu, lider procesu, kroki; przełącznik „pokaż wycofane”). Ekran Zespół pokazuje zespoły projektów przestrzeni (`components/TeamCard.tsx`, wspólny z zakładką „Zespoły”) i sekcję „Procesy i ich liderzy” (`ProcessLead`, `ProcessSteps` wspólne z `Admin.tsx`). Potwierdzenia (wycofanie, usunięcie kroku, usunięcie z zespołu) — `confirmDialog`, zob. wyżej. Zmiana użytkownika w menu (tryb dev) przeładowuje stronę w całości — inaczej widok osoby bez dostępu nie odświeżał się. W panelu artefaktu sekcja „Powiązania i synchronizacja” (`components/Integrations.tsx`: znacznik symulacji, stan synchronizacji, przekazanie do Jiry, wysyłanie i przyjmowanie zmian). Panel artefaktu otwiera parametr `?a=<id>` na dowolnym ekranie. Ścieżki w adresach są po polsku.

### Gdzie dodać nową funkcję we froncie

1. Po zmianie API: `npm run api:types`, ewentualnie alias typu w `client.ts`.
2. Hook w `api/hooks.ts`; klucz zapytania dopisz do `useRefresh()`, jeśli inne zmiany mogą go unieważnić.
3. Ekran w `pages/` + trasa w `App.tsx` + link w nawigacji (`Layout.tsx`); albo komponent w `components/`.
4. Etykiety słowników w `lib/labels.ts`, kolory w `styles.css`.
5. Scenariusz e2e — zob. `testy-i-ci.md`.

## Skille i przykłady

`skills/<nazwa>/SKILL.md` — przenośne operacje AI (ADR-07), na razie uruchamiane poza aplikacją (Claude Code / claude.ai). Wyniki na danych przykładowych: `examples/kredyt-gotowkowy/wyniki/`. Integracja z aplikacją: iteracje 5 i 8 (sekcja 11 dokumentu głównego).
