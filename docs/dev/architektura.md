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
| `services/workflow.py` | Tabele przejść statusów (storka / biblioteka), Definition of Ready, zmiana statusu; `GATED` (`in_review`, `approved`) i `gate_reason()` — braki względem szablonu blokują te przejścia (409) |
| `services/questions.py` | Pytania do biznesu w storkach, wpisy w wątku, słownik adresatów |
| `services/graph.py` | Otoczenie artefaktu, graf projektu (artefakty projektu oraz wszystkie elementy przestrzeni, także bez powiązań — jak w bibliotece), kandydaci do biblioteki (skrypt, bez AI — ADR-15), w tym brakujące powiązania i odciski odrzuconych sugestii |
| `services/content.py` | Oczyszczanie HTML treści (`sanitize_html`) |
| `services/team.py` | Zespoły i dostęp (ADR-17, ADR-18, ADR-28): `sync_workspace_access` (jedyne miejsce zmiany `memberships` — pochodnych od zespołów projektów), `ensure_leader` (lider procesu musi być w zespole projektu z rolą co najmniej analityka — nie dostaje roli lidera zespołu, ADR-28), `keep_process_leads`, `led_process_ids` (procesy prowadzone przez osobę — zakres jej uprawnień lidera procesu), `keep_an_owner`, `leads_outside` (blokada zmiany zespołu projektu), `person` (osoba z katalogu) |
| `services/integrations.py` | Integracje (ADR-21): `sync_history` — historia synchronizacji powiązań z dziennika audytu (`integration.*`, do 10 wpisów, z zakresem różnic); powiązania `ExternalLink`, stan synchronizacji liczony z odcisków treści (`remote_hash`), przekazanie storki do Jiry, wysyłanie i przyjmowanie zmian (przyjęcie = `update_artifact`, czyli nowa wersja), import zgłoszenia/strony, powiązanie z istniejącym artefaktem, publikacja rejestru pytań i specyfikacji procesu w Confluence, odłączenie; wpisy audytu `integration.*` |
| `services/sources.py`, `services/parsing.py`, `services/masking.py` | Źródła (iteracja 8): dodanie pliku / tekstu / przykładu z bazy transkryptów, duplikat po sha256 treści (409), parsowanie VTT/SRT/TXT/MD na fragmenty (skrypt; format `timestamped` „[10:00:04] Osoba (rola): tekst” także w Markdown z pandoc — zdejmowanie znaczników `**\[…\]**` i twardych łamań, wypowiedzi wieloliniowe, sekcja „Fragmenty czatu” z prefiksem „[czat]”, notatki po spotkaniu jako fragment z nazwą sekcji, metryczka jako pierwszy fragment bez mówcy; ADR-22), podgląd przed importem `analyze` / `analyze_text` (format, mówcy, osoby do zamaskowania, liczby zamian, ostrzeżenia, 3 pierwsze fragmenty — bez zapisu), `set_extra_people` (osoby dopisane do maskowania, bez nowej wersji), wycofanie; maskowanie danych osobowych przed modelem (`[OSOBA-n]`, `[PESEL-n]`, `[TELEFON-n]`, `[EMAIL-n]`, `[NRB-n]`, `[DOWOD-n]`, mapa tylko w pamięci; maskowane są też uczestnicy z metryczki, mówcy i `meta.extra_people`); wpisy `source.*` (m.in. `source.masking_updated`) |
| `services/ai_operations.py` | Kolejka i wykonanie operacji AI (ADR-20): szacunek tokenów i kosztu, `enqueue_extraction` (operacja `queued`), `run_next_operation` (potok: maskowanie → kontekst → dostawca → walidacja i odmaskowanie → deduplikacja → zapis propozycji), `fail_stale` (przerwane restartem → `failed`); wpisy `ai_operation.*` |
| `services/proposals.py` | Skrzynka propozycji: lista i licznik, akceptacja (także z poprawką) i odrzucenie, decyzje zbiorcze, `superseded`, podpowiedź `similar_to`, pochodzenie artefaktu; tworzy i zmienia artefakty wyłącznie przez `services/artifacts` (`origin=ai`, `artifact_versions.proposal_id`); wpisy `proposal.*` |
| `services/story_templates.py` | Szablony storek przestrzeni (iteracja 9, ADR-23): tworzenie, zmiana, wycofanie i przywrócenie (nazwa unikalna w przestrzeni — 409); wpisy `story_template.*` |
| `services/story_assist.py` | Asystent storki bez AI (ADR-15): `checklist()` — wymagania szablonu (albo minimum bez szablonu), używane przez `workflow.gate_reason()` i listę „Gotowość” w kreatorze; `content_problems()`; `assess()` — uwagi o jakości, odwołania do biblioteki (ten sam skrypt podobieństwa co kandydaci w `graph.py`), podobne storki, otwarte pytania kroku |
| `services/story_ai.py` | Asystent AI w edytorze (iteracja 10, ADR-25): `request_action` (bramka → pamięć wyników po odcisku → limit dzienny `ensure_quota` → kontekst → maskowanie → operacja w tle), `script_findings` + `score` (ocena 0–100 ze skryptu; model tylko Q04/Q07/Q08/Q09/Q11/Q12), `validate_quality` / `validate_assist` (odwołania muszą istnieć, duplikaty odpadają, odmaskowanie), `decide` (decyzja o propozycji `draft_change`), `assisted_note` i `mark_saved` (wersja „z pomocą AI”), `usage_today`, `preview` („Jak widzi model”) |
| `services/planning.py` | Planowanie (iteracja 12, ADR-27): dni robocze (`add_workdays`, `workdays_between`), termin gotowości (`sprint_due`, `planning_for` — sprint, termin efektywny i jego stan dla listy artefaktów), stany sprintu (`sprint_state`), sprinty (tworzenie, kolejne, zmiana z kontrolą nakładania, usunięcie, zamknięcie z decyzją o niegotowych storkach, ponowne otwarcie), ustawienia planowania, `set_planning` — jedyne miejsce zmiany `sprint_id` i `due_date`; wpisy `sprint.*`, `artifact.planning_changed`, `project.planning_settings_changed` |
| `services/dashboard.py` | Pulpit lidera (ADR-27): `build(project, Scope)` — KPI terminów, obłożenia, przepływu i spójności z bazy i audytu (bez AI); `Scope` = team / process / mine |
| `services/audit.py` | `record()` — jedyny sposób zapisu do dziennika; `to_out()` — odczyt historii (uzupełnia `full_text` starych wpisów) |

Pakiet `integrations/` (poza warstwami — adaptery systemów zewnętrznych, ADR-21): `base.py` (interfejs `IntegrationAdapter`, `ExternalItem`, `OutboundItem`, wyjątki `IntegrationError` z kodami HTTP), `mock.py` (symulacja Jiry, Confluence i Teams: opóźnienia, awarie, walidacja po stronie „systemu”; dane w tabelach `mock_*`), `mock_data/` (dane startowe: `jira.json`, `confluence.json`, `teams.json`, pliki transkryptów w `teams/`), `registry.py` (wybór adaptera wg `AWB_INTEGRATIONS_MODE`, `get_simulator` do sterowania symulacją), `transcripts.py` (parser WebVTT/SRT/TXT z Teams na wypowiedzi — skrypt, ADR-15). Serwis i API znają tylko interfejs adaptera. **Podmiana symulacji na prawdziwe API:** nowa klasa dziedzicząca po `IntegrationAdapter` (np. klient REST Jiry z adresem i tokenem z konfiguracji), tryb w `Settings.integrations_mode` i gałąź w `registry.get_adapter`; serwis, router, schematy i ekran zostają bez zmian. Pliki transkryptów w `mock_data/teams/` są kopią `examples/kredyt-gotowkowy/transkrypty/` (test pilnuje zgodności).

Pakiet `ai/` (warstwa dostawcy AI, ADR-19; poza warstwami — używa go tylko `services/ai_operations.py`): `provider.py` (interfejs `AiProvider`, żądanie i odpowiedź z tokenami, `get_provider` wybiera adapter wg `AWB_AI_PROVIDER`, koszt z cennika `AWB_AI_PRICES`), `providers/simulated.py` (domyślny: nagrania `recordings/<skill>/*.json` wybierane skrótem sha256 przykładowego pliku, dla innych źródeł heurystyka), `providers/anthropic.py` (`httpx`, Messages API, wymuszony schemat wyniku, prompt caching, serwerowy model zapasowy przy odmowie), `providers/openai_compat.py` (Chat Completions zgodne z OpenAI: Gemini, Groq, OpenRouter, Azure, lokalne serwery; `json_schema` albo `json_object` wg `AWB_AI_JSON_MODE`, ponowienia przy 429/5xx wg `Retry-After`/`retryDelay` do `AWB_AI_RETRIES` i `AWB_AI_RETRY_MAX_WAIT_S`, dzienny limit → od razu błąd po polsku; `AWB_AI_MODEL` nadpisuje modele per poziom, `AWB_AI_FREE_PLAN` zeruje koszt i znosi potwierdzanie, `AWB_AI_REASONING_EFFORT` → `reasoning_effort`; logi przebiegu w loggerze `app`), `skills.py` (`load_skill`: `SKILL.md` + `references/` = prompt systemowy, `schema.json` = schemat wyniku, wersja = skrót katalogu `AWB_SKILLS_DIR`), `context.py` (kontekst projektu dla modelu, w tym obecne kryteria akceptacji storek — potrzebne do aktualizacji jako zmian), `validate.py` (skrypt odrzuca propozycje bez prawdziwego cytatu w źródle, duplikaty i nieznane cele; od ADR-24 także kryteria bez cytatu, „odrzucone” zostawia tylko w przebiegu ustaleń, niepotwierdzoną regułę/decyzję zamienia na pytanie „Czy potwierdzić: …?”, scala aktualizację z obecnymi kryteriami i ostrzega o limicie `AWB_AI_MAX_STORY_CRITERIA`), `evaluate.py` (ocena wyniku skilla względem pliku oczekiwań zestawu testowego — skrypt bez modelu i bazy, także CLI `python -m app.ai.evaluate`; ADR-24), `worker.py` (wątek roboczy uruchamiany w `lifespan` przy `AWB_AI_WORKER=true`; pobiera zadania `FOR UPDATE SKIP LOCKED` we własnej sesji i transakcji — jedyny wyjątek od „jednej transakcji na żądanie”).

**Przebieg ekstrakcji:** `POST /sources/{id}/extract` zapisuje `ai_operations` (`queued`) i zwraca 202 → worker pobiera zadanie → maskowanie fragmentów → kontekst z grafu projektu → dostawca → (dla transkryptów z zestawu testowego: ocena surowego wyniku, `evaluate.py`) → walidacja → zapis `proposals` (`pending`) i podsumowania w `result_summary` → `succeeded` albo `failed` z komunikatem po polsku. Front odpytuje `GET /ai-operations/{id}` co 2 s. Źródło ponad `AWB_AI_MAX_INPUT_TOKENS` → 422 jeszcze przed kolejką; przy prawdziwym dostawcy powyżej `AWB_AI_CONFIRM_ABOVE_TOKENS` wymagane potwierdzenie kosztu (409 bez niego).

**Jakość ekstrakcji (ADR-24):** wynik skilla niesie `status` ustalenia osobno od `confidence` i `decision_log` (przebieg ustaleń). `services/ai_operations.py` po dostawcy liczy ocenę, jeśli skrót treści źródła jest w zestawie testowym (`expected_for`; kopia plików w `integrations/mock_data/ocena/`, pilnowana testem), potem woła `check(..., max_criteria=...)`, a `services/proposals.decision_log_out` odmaskowuje przebieg ustaleń. Podsumowanie (`result_summary`) trafia do strony źródła (`pages/SourceDetail.tsx`: „Przebieg ustaleń”, „Ocena na zestawie testowym”), a statusy, cytaty i zmiany w aktualizacji do skrzynki (`components/Proposals.tsx`). Przykłady „Zestaw testowy: …” przy imporcie źródła czytają pliki z tej samej kopii (`sources.example_path`). Dane w `docs/dev/model-danych.md`, uruchamianie oceny w `docs/dev/testy-i-ci.md`.

**Przebieg akcji asystenta w edytorze (ADR-25):** `POST /story-assist/{action}` → bramka skryptowa (422 / wynik skryptu bez modelu) → pamięć wyników (`input_hash`; trafienie = 200 bez zapytania) → `ensure_quota` (429) → kontekst storki (`ai/context.py: story_context`) → maskowanie → operacja `queued` (worker jak przy ekstrakcji, symulacja w `ai/providers/simulated_story.py`) → walidacja → propozycje `draft_change`. Przyjęcie zmienia szkic w przeglądarce (`draft-decision` tylko zapisuje decyzję); nowa wersja powstaje w „Zapisz” przez `update_artifact` z `ai_proposal_ids`.

**Nowy dostawca:** klasa implementująca `AiProvider` w `ai/providers/`, wartość w `Settings.ai_provider` i gałąź w `get_provider`; logika domenowa się nie zmienia. **Nowy skill:** katalog `skills/<nazwa>/` (`SKILL.md`, `schema.json`, `references/`), nowy rodzaj operacji w `AiOperationKind` (migracja enum) i serwis wywołujący `load_skill`. **Nagranie dla symulacji:** `ai/recordings/<skill>/<plik>.json` z polem `content_sha256` przykładowego pliku.

Routery (`api/routes/`), każdy z polskim tagiem OpenAPI: `workspaces` (`/me`, przestrzenie z `PATCH` nazwy i wycofania, `/admin/workspaces`, `GET /workspaces/{id}/members` tylko do odczytu), `teams` (`/users`, zespoły, ich skład; ADR-18), `projects` (projekty z zespołem i wycofywaniem, procesy z wycofywaniem, kroki z usuwaniem, `PUT /processes/{id}/lead` — zmiany struktury administrator, kroki także lider procesu), `artifacts` (artefakty, wersje, historia, notatki, przegląd, wpływ, relacje), `workflow` (statusy, pytania, słowniki, pliki), `graph` (mapa, kandydaci, odrzucone sugestie), `audit` (historia przestrzeni), `integrations` (tag „Integracje”: przegląd systemów, podgląd elementów, powiązania, przekazanie do Jiry, publikacja w Confluence, wysyłanie i przyjmowanie zmian, import, powiązanie z artefaktem, sterowanie symulacją), `sources` (tag „Źródła”: źródła, podgląd po maskowaniu, szacunek, ekstrakcja), `ai` (stan AI, operacje), `proposals` (tag „Propozycje”: skrzynka, decyzje, pochodzenie artefaktu), `story_templates` (tag „Szablony i asystent storki”: szablony przestrzeni i `POST /projects/{id}/story-check`), `planning` (tag „Planowanie i pulpit lidera”: sprinty, ustawienia planowania, pulpit — ADR-27).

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

Trasy (`App.tsx`): `/w/:workspaceId` → `/p/:projectId` → `proc/:processId` (tablica), oraz `historia`, `aktualizacja`, `pytania`, `biblioteka`, `mapa`, `integracje` (`pages/Integrations.tsx`: powiązania i stan synchronizacji, zakładki Jira / Confluence / Teams z podglądem elementów, pasek stanu symulacji z awarią na żądanie), `zespol` (panel lidera, `pages/Team.tsx`), `zrodla` (`pages/Sources.tsx`: lista, dodawanie pliku / tekstu / przykładu), `zrodla/:id` (`pages/SourceDetail.tsx`: fragmenty, „Jak widzi model”, ekstrakcja z wynikiem i odrzuconymi przez walidację, propozycje z tego źródła), `propozycje` (`pages/Proposals.tsx`: skrzynka z filtrami stan / typ / źródło; licznik w nawigacji w `Layout.tsx`); `/ustawienia` — panel administratora (`pages/Admin.tsx`, zakładki „Struktura” i „Zespoły”: drzewo Przestrzeń → Projekt → Proces i szczegóły zaznaczonego elementu — zespół projektu, lider procesu, kroki; przełącznik „pokaż wycofane”). Ekran Zespół pokazuje zespoły projektów przestrzeni (`components/TeamCard.tsx`, wspólny z zakładką „Zespoły”) i sekcję „Procesy i ich liderzy” (`ProcessLead`, `ProcessSteps` wspólne z `Admin.tsx`). Potwierdzenia (wycofanie, usunięcie kroku, usunięcie z zespołu) — `confirmDialog`, zob. wyżej. Zmiana użytkownika w menu (tryb dev) przeładowuje stronę w całości — inaczej widok osoby bez dostępu nie odświeżał się. W panelu artefaktu sekcja „Powiązania i synchronizacja” (`components/Integrations.tsx`: znacznik symulacji, stan synchronizacji, przekazanie do Jiry, wysyłanie i przyjmowanie zmian). Karta propozycji, okno „Popraw i akceptuj” i sekcja „Pochodzenie” w panelu artefaktu: `components/Proposals.tsx`; `lib/diff.ts` (`wordDiff`, wspólny z `ChangePreview`); stopka pokazuje tryb AI (`GET /ai/status`). Panel artefaktu otwiera parametr `?a=<id>` na dowolnym ekranie. Ścieżki w adresach są po polsku.

**Nawigacja (iteracja 13, ADR-29):** pasek `nav.tabs` w `components/Layout.tsx` ma trzy grupy (Praca, AI, Projekt) z nieklikalnymi etykietami; `Tab` ma parametr `also` (ścieżki, na których zakładka zostaje zaznaczona: Źródła i propozycje → `/propozycje`, Biblioteka → `/mapa`). Widoki w obrębie zakładki to `components/ViewSwitch.tsx` (linki, osobne trasy) albo przełączniki stanu (Zespół: `?widok=sprinty|szablony`; panel storki: `PanelSwitch`). Dawne trasy `/szablony` i `/przeglad` przekierowują.

**Routing modeli i zużycie AI (iteracja 11, ADR-26):** `ai/routing.py` (rodzaj operacji → poziom → model, wybór dostawcy głównego lub zapasowego, etykieta zapasowego), `services/ai_usage.py` (dzienny licznik — przeniesiony ze `story_ai` — z limitami per model oraz agregaty panelu), `ai/compare.py` (ręczne porównanie modeli: `python -m app.ai.compare`, nigdy w CI), `ai/zestaw/kontekst-projektu.txt` (stały kontekst projektu dla porównania). Front: `pages/AiUsage.tsx` (trasa `/w/:ws/p/:p/zuzycie-ai`, zakładka dla lidera), `components/AiRouting.tsx` (model i poziom przy akcji, „Użyj zapasowego dostawcy (…)” z `confirmDialog`), użyte w `StoryAi.tsx` i `SourceDetail.tsx`. Endpointy: `konwencje-api.md`.

**Pomoc AI w kreatorze (iteracja 10):** `components/StoryAi.tsx` — panel „Pomoc AI” w `StoryEditor.tsx` (licznik „AI dziś”, trzy akcje, wynik oceny, karty propozycji z przyjmij / popraw / odrzuć, „Jak widzi model”, „Uruchom ponownie”); hooki akcji i `useAiUsage` w `api/hooks.ts`; etykiety rodzajów operacji i statusu ustalenia w `lib/labels.ts`.

**Sprinty i pulpit lidera (iteracja 12, ADR-27):** `pages/Dashboard.tsx` (trasa `/w/:ws/p/:p/pulpit`, zakładka „Pulpit” od roli analityka; kafle KPI z atrybutem `data-kpi` i listy `data-list`, filtry proces / analityk / sprint; zakres liczy serwer), `components/SprintsManager.tsx` (zakładka „Sprinty — {projekt}” w `pages/Team.tsx`, parametr `?widok=sprinty`: lista sprintów, dodawanie, kolejne sprinty, zmiana, zamknięcie z decyzją dla niegotowych storek i `confirmDialog` przy wcześniejszym zamknięciu, ponowne otwarcie, ustawienia planowania), `components/SprintFields.tsx` (pole „Sprint” i „Termin gotowości” w kreatorze, oknie dodawania i panelu storki), etykiety i znaczki terminu w `lib/labels.ts` (`dueBadge`, `SPRINT_STATE_LABEL`).

**Kreator storki (iteracja 9):** `pages/StoryEditor.tsx` — osobna strona, trasy `storka/nowa` (parametry `?krok=`, `?z=<storka>&pytanie=<id>`) i `storka/:id/edycja` (opcjonalnie `?pytanie=`) pod `/w/:ws/p/:project/`; „Dodaj user story” i „Edytuj” prowadzą tu, elementy biblioteki nadal edytuje się w panelu. Szkic w `localStorage` (`awb.draft.story.<id|new.projectId>`), ostrzeżenie przy wyjściu (`confirmDialog`, `lib/unsaved.ts`), panel podpowiedzi woła `POST /projects/{id}/story-check`. `pages/Templates.tsx` — trasy `/w/:ws/szablony` i `/w/:ws/p/:p/szablony` (link „Szablony storek” w Zespole i w panelu podpowiedzi). `components/RichText.tsx` — odwołania „#” (podpowiedź artefaktów, odnośnik `?a=<id>`) i rozszerzenie Link. `components/Questions.tsx` — „Dopisz kryterium z odpowiedzi” i „Utwórz storkę z odpowiedzi” otwierają kreator. Ekran Zespół (`pages/Team.tsx`) jest na pełną szerokość w dwóch kolumnach (poniżej 1200 px jedna).

### Gdzie dodać nową funkcję we froncie

1. Po zmianie API: `npm run api:types`, ewentualnie alias typu w `client.ts`.
2. Hook w `api/hooks.ts`; klucz zapytania dopisz do `useRefresh()`, jeśli inne zmiany mogą go unieważnić.
3. Ekran w `pages/` + trasa w `App.tsx` + link w nawigacji (`Layout.tsx`); albo komponent w `components/`.
4. Etykiety słowników w `lib/labels.ts`, kolory w `styles.css`.
5. Scenariusz e2e — zob. `testy-i-ci.md`.

## Skille i przykłady

`skills/<nazwa>/SKILL.md` — przenośne operacje AI (ADR-07), na razie uruchamiane poza aplikacją (Claude Code / claude.ai). Wyniki na danych przykładowych: `examples/kredyt-gotowkowy/wyniki/`. Od iteracji 8 aplikacja czyta skill `ba-transcript-extract` z `AWB_SKILLS_DIR` (w obrazie Docker `/app/skills`) i składa z niego prompt systemowy (ADR-19); pozostałe skille na razie tylko poza aplikacją (iteracje 10 i 14).
