# Analyst Workbench — instrukcje dla Claude

Projekt zaliczeniowy (szkolenie *AI-First Analityk Architekt*, wariant B — Aplikacja), realizowany samodzielnie.
Uniwersalne narzędzie analityka biznesowo-systemowego oparte na „żywym modelu wymagań” (graf: procesy, kroki, storki, reguły, pojęcia, pytania, właściciele) i operacjach AI zapisanych jako skille.

Ten plik jest krótki celowo: zasady, których nie wolno złamać, i mapa, gdzie szukać szczegółów. **Przed zmianą w danym obszarze przeczytaj odpowiedni dokument z `docs/dev/`.**

## Mapa dokumentów

| Dokument | Kiedy czytać |
|---|---|
| `docs/dev/architektura.md` | Każda zmiana kodu: warstwy backendu i frontu, przebieg żądania, gdzie co dodać |
| `docs/dev/model-danych.md` | Zmiana encji, słowników (enum), statusów, relacji; każda migracja Alembic |
| `docs/dev/konwencje-api.md` | Nowy lub zmieniony endpoint, schemat, błąd, uprawnienie, wpis audytu |
| `docs/dev/testy-i-ci.md` | Testy backendu i e2e, zrzuty ekranu, CI, wydanie wersji |
| `docs/dev/slownik.md` | Nazwy: pojęcie domenowe po polsku ↔ nazwa w kodzie ↔ etykieta w interfejsie |
| `docs/analyst-workbench.md` | Dokument do oddania: wizja, moduły M0–M10, ADR, plan (sekcja 11). Opisuje też stan **docelowy** — faktyczny stan kodu jest w `docs/dev/` |
| `docs/iteracje.md` | Przebieg iteracji i backlog uwag użytkownika |
| `frontend/src/guide/` | Treść przewodnika (`/przewodnik`) dla osób oceniających projekt: `walkthrough.ts` — część I, instrukcja klikania (sprawdza ją `e2e/zzz-przewodnik-instrukcja.spec.ts`), `content.ts` i `reference.ts` — część II, dokumentacja. **Aktualizuj przy każdej zmianie funkcji, decyzji (ADR) lub iteracji** — robi to `dokumentalista` |
| `docs/plan/` | Plany i projekty techniczne kolejnych iteracji (propozycje do przeglądu) — czytać przed rozpoczęciem iteracji |
| `docs/oddanie/` | Materiały do oddania: scenariusz demo (HIPO), konspekt prezentacji, lista kontrolna, przegląd repozytorium. Obrazy przewodnika generuje `AWB_GUIDE_IMG=1 npx playwright test e2e/scenariusz-oddania.spec.ts` |

## Zasady pracy

- **Język:** polski — dokumentacja, skille, interfejs, komunikaty błędów API, commity. **Kod** (nazwy, identyfikatory) po angielsku.
- **Domena przykładów:** bankowość detaliczna (proces „Wniosek o kredyt gotówkowy online”). Aplikacja ma pozostać uniwersalna — specyfika domeny tylko w pakietach wiedzy (`skills/*/references/`) i danych przykładowych (`backend/app/seed/`).
- **Nie przesądzaj treści przepisów** (prawo bankowe, RODO, DORA itd.) — formułuj jako obszary do potwierdzenia z Compliance/Prawnym.
- **Praca iteracyjna** (plan w `docs/analyst-workbench.md`, sekcja 11; przebieg i backlog w `docs/iteracje.md`):
  1. ustalenie zakresu iteracji z użytkownikiem — zawsze kawałek „od bazy do ekranu”: backend + frontend + testy,
  2. budowa na gałęzi `iteracja-N-<temat>`,
  3. pull request z sekcją „Jak sprawdzić” (co kliknąć, czego się spodziewać) i zrzutami ekranu,
  4. użytkownik sprawdza i zgłasza uwagi (rozmowa lub komentarze w PR) — każdą zapisz w `docs/iteracje.md` jako poprawkę bieżącej iteracji albo wpis do backlogu,
  5. merge wykonuje użytkownik; dopiero potem kolejna iteracja.
  Wersję (3 miejsca) i `CHANGELOG.md` podbijamy **raz, przy zamknięciu iteracji** — nie w każdym PR (każdy podbity numer powoduje konflikty z równoległymi PR).
  Lokalnie uruchamiaj **tylko testy e2e dotknięte zmianą** (`npx playwright test <plik>`); pełny zestaw zostaw CI, które i tak sprawdza wszystko przed scaleniem. Pełne e2e lokalnie tylko przed zgłoszeniem PR iteracji do przeglądu.
  Użytkownik jest analitykiem i dopiero uczy się gita — wyjaśniaj kroki prosto.
- **Decyzje architektoniczne zapisuj jako kolejne ADR** w dokumencie; zaktualizuj sekcję 11 po każdym etapie. **Numer ADR rezerwuj na starcie pracy**: sprawdź ostatni numer na `main` i w otwartych PR (zob. `recenzent-spojnosci`, punkt 9) — dwa równoległe PR nie mogą użyć tego samego numeru.
- **Jedna praca z kodem iteracji naraz.** Dopóki PR iteracji czeka na przegląd, kolejną iterację budujemy na jego gałęzi albo robimy plany i dokumenty (nie zderzają się). Duże iteracje dzielimy na dwa PR: (1) backend + API + testy, (2) ekran + e2e + zrzuty.
- **Interfejs:** żadnych okien przeglądarkowych (`window.confirm`/`alert`/`prompt`) — potwierdzenia przez `confirmDialog` z `frontend/src/components/ConfirmDialog.tsx`. Komunikaty błędów dla użytkownika po polsku i w języku biznesu (nie komunikaty Pydantic ani wyrażenia regularne).
- **Najpierw skrypt, potem model** (ADR-15): deterministyczny kod wszędzie, gdzie się da; model językowy tylko tam, gdzie potrzebny jest język lub ocena.

## Niezmienniki domeny (nie łam bez nowego ADR)

1. **Treść żyje w wersjach.** Zmiana `title`, `body`, `attributes` → nowa `ArtifactVersion` i propagacja aktualności. Zmiana `status`, `step_id`, `owner_id`, `category` → bez nowej wersji; pola planowania `sprint_id`, `due_date` (ADR-27) też bez wersji — tylko przez `services/planning.set_planning` (wpis `artifact.planning_changed`). Zmiany treści tylko przez `services/artifacts.update_artifact`.
2. **Relacja jest skierowana: źródło zależy od celu.** Zmiana celu → relacja `suspect`, źródło `review_required` („Do aktualizacji”). Które typy relacji przenoszą zależność: `DEPENDENCY_RELATIONS` w `models/enums.py`.
3. **Każda zmiana stanu = wpis w dzienniku audytu** (`services/audit.record`), z podsumowaniem po polsku. Dziennik jest tylko do dopisywania — blokuje to wyzwalacz w bazie.
4. **Uprawnienia:** w przestrzeni czytelnik < kontrybutor < analityk < właściciel (w interfejsie „lider zespołu”). Osobno **administrator systemu** (`users.is_admin`, ADR-16): struktura (przestrzenie, projekty, procesy), bez dostępu do treści; tylko on trwale usuwa strukturę (`services/deletion.py`, ADR-35); **zespół** (ADR-18) to osobny byt przypisany do projektu (`projects.team_id`); skład ustala jego lider lub administrator (`require_team_manager(team_id)`), a `memberships` jest pochodne od zespołów projektów — zmienia je tylko `services/team.sync_workspace_access`; **lider procesu** (`processes.lead_id`, ADR-17, ADR-28) jest wybierany z zespołu projektu, ma w nim co najmniej rolę analityka (wskazanie **nie** nadaje roli lidera zespołu), a jego uprawnienia dotyczą tylko jego procesu: kroki (`require_process_editor`) i kandydaci do biblioteki ze storek tego procesu; dopóki prowadzi proces, nie wolno go usunąć z zespołu ani obniżyć roli poniżej analityka (`services/team.py`). **Dostęp do treści jest per projekt** (ADR-32): rolę w projekcie wyznacza zespół projektu (`require_role(…, project_id)`, `require_artifact_role`), `memberships` daje dostęp tylko do elementów wspólnych przestrzeni; konta zakłada administrator (`services/users.py`). Brak członkostwa → 404, za niska rola → 403. Sprawdzaj przez `load_*` / `require_role` / `require_artifact_role` / `require_admin` / `require_structure_admin` / `require_process_editor` / `load_team` / `require_team_manager` / `require_project_team_lead` z `api/deps.py`, nigdy ręcznie.
5. **Statusy i przejścia** są zdefiniowane w jednym miejscu: `services/workflow.py` (storka vs element biblioteki). Zatwierdzenie storki wymaga Definition of Ready. Jedyne przejście systemowe: zmiana treści zatwierdzonej storki cofa ją do weryfikacji (`workflow.on_content_changed`, ADR-36).
6. **Treść HTML jest oczyszczana na serwerze** (`services/content.sanitize_html`) — nigdy nie zapisuj surowego HTML z wejścia.
7. **Jedna transakcja na żądanie** (`db.get_session`) — serwisy robią `flush`, nie `commit`.

## Nowa funkcja „od bazy do ekranu” — lista kontrolna

Szczegóły kroków w `docs/dev/architektura.md`. Miejsca, które **muszą zmienić się razem**:

- [ ] Model: `models/entities.py`, `models/enums.py` → **migracja Alembic** (nowa wartość enum też wymaga migracji), sprawdzona w górę i w dół.
- [ ] Logika w `services/`, endpoint w `api/routes/`, schemat w `schemas/`, wpis audytu.
- [ ] Nowa wartość słownika (status, typ, relacja, rola) → etykiety w **obu** miejscach: `backend/app/models/enums.py` (`*_LABEL_PL`) i `frontend/src/lib/labels.ts`; ewentualnie przejścia w `services/workflow.py` i kolory w `frontend/src/styles.css`.
- [ ] Kontrakt API: `openapi.json` + `schema.ts` (polecenia niżej), hook w `frontend/src/api/hooks.ts` z unieważnieniem właściwych zapytań.
- [ ] Ekran w `frontend/src/pages/` lub komponent w `components/`, trasa w `App.tsx`; teksty po polsku.
- [ ] Testy: backend (`backend/tests/`), scenariusz e2e (`frontend/e2e/iteracja-N.spec.ts`) i zrzuty w `docs/zrzuty/iteracja-N/`.
- [ ] Dane przykładowe (`seed/kredyt.py`), jeśli funkcja ma być widoczna od razu w demo.
- [ ] Przewodnik w aplikacji (`/przewodnik`, treść w `frontend/src/guide/content.ts`): zaktualizuj moduły, role, ADR, iteracje i plan, gdy zmienia się funkcja, decyzja (ADR) lub iteracja
- [ ] Dokumenty: `docs/dev/*` (gdy zmienia się model, API lub konwencja), `CHANGELOG.md`, `docs/iteracje.md`, sekcja 11 dokumentu głównego.
- [ ] Nowa iteracja → wersja w 3 miejscach: `backend/pyproject.toml`, `backend/app/__init__.py`, `frontend/package.json` (+ `uv lock`, `npm install --package-lock-only`).

## Agenci pomocniczy (`.claude/agents/`)

| Agent | Model | Kiedy wywołać |
|---|---|---|
| `weryfikator` | haiku | Tryb **szybki** (domyślny): lint, testy backendu, kontrakt, build, e2e dotknięte zmianą. Tryb **pełny** przed PR iteracji: + całe e2e i Docker. Lista błędów, nie poprawia kodu |
| `recenzent-spojnosci` | opus | Przed PR i po zmianie modelu/API: diff względem niezmienników i listy kontrolnej. Tylko czyta |
| `dokumentalista` | sonnet | Koniec iteracji, uwagi z przeglądu, zmiana modelu/API: `iteracje.md`, CHANGELOG, sekcja 11, `docs/dev`. Pliki `.md` i treść przewodnika (`frontend/src/guide/`) |

W raporcie dla użytkownika (wiadomość, opis PR) zawsze napisz, którzy agenci pracowali i z jakim wynikiem. Nowego agenta dodaj dopiero po akceptacji propozycji (z uzasadnieniem) przez użytkownika.

## Spójność treści przykładowych

Gdy zmieniasz skill lub dane przykładowe, sprawdź, czy wyniki w `examples/.../wyniki/`, prototyp i dokument (sekcje 4, 5, 7.5, 10) nadal się zgadzają — liczby i identyfikatory (P-xx, K-xx, Qxx, ID storek) są używane we wszystkich tych miejscach. Klucze artefaktów w `seed/kredyt.py` (A-01, R-01…) są też używane w testach e2e.

## Struktura

| Ścieżka | Zawartość |
|---|---|
| `backend/` | API: Python 3.13, FastAPI, SQLAlchemy 2, Alembic, PostgreSQL 16 + pgvector, uv |
| `frontend/` | React + TypeScript (Vite), TanStack Query, typy API generowane z OpenAPI; w produkcji serwowany przez backend |
| `skills/` | Skille operacji AI; każdy zwraca raport Markdown lub JSON (schemat w `SKILL.md`) |
| `examples/kredyt-gotowkowy/` | Dane wejściowe z celowo wprowadzonymi problemami i wyniki skilli |
| `prototype/` | Pierwotny klikalny prototyp (jeden plik HTML, dane przykładowe wbudowane) |
| `docs/` | Dokument główny, iteracje, `dev/` (dokumentacja techniczna), `zrzuty/` |
| `Dockerfile`, `docker-compose.yml`, `render.yaml`, `.github/workflows/` | Jeden obraz, uruchomienie lokalne, demo na Render, CI — **zmiany tylko po zgodzie użytkownika** |

## Polecenia w sesji Claude Code (chmura)

Każda sesja startuje w nowym kontenerze. Środowisko przygotowuje **`scripts/dev-setup.sh`** (PostgreSQL 16 + pgvector, rola `awb`/`awb`, bazy `awb` i `awb_test` z rozszerzeniem `vector`, `uv sync`, `npm ci`). W sesji w chmurze uruchamia go sam hook `SessionStart` z `.claude/settings.json`; skrypt jest idempotentny, więc można go wywołać ręcznie w każdej chwili.

Ustawienia Claude Code w repozytorium (`.claude/settings.json`): zezwolenia na polecenia z tabeli niżej i edycję dokumentacji, pytanie przed zmianą CI i plików wdrożenia, zakaz force push; hook `PostToolUse` (`.claude/hooks/format-after-edit.sh`) formatuje każdy zmieniony plik (`ruff` dla Pythona, `eslint --fix` dla TypeScriptu).

| Co | Polecenie (katalog) |
|---|---|
| Testy backendu | `uv sync`, `uv run pytest` (`backend/`) |
| Lint backendu | `uv run ruff check app tests` i `uv run ruff format app tests` (`backend/`) |
| Migracja | `uv run alembic revision --autogenerate -m "opis"` — przejrzyj wynik ręcznie (`backend/`) |
| Kontrakt API | `AWB_FRONTEND_DIST=/nonexistent uv run python -m app.export_openapi ../frontend/src/api/openapi.json` (`backend/`), potem `npm run api:types` (`frontend/`) |
| Front | `npm ci`, `npm run build`, `npx eslint src e2e` (`frontend/`) |
| E2E | `PW_CHROMIUM_PATH=/opt/pw-browsers/chromium npx playwright test --trace off` (`frontend/`, po `npm run build`) |
| Obraz | `dockerd` w tle, potem `docker build --network host .` (katalog główny). Nie dodawaj certyfikatów proxy do Dockerfile. **W sesji w chmurze budowa zwykle nie przechodzi** (instalacja pakietów w obrazie nie ma dostępu przez proxy) — jedna próba, potem obraz sprawdza CI |

Testy muszą przechodzić na prawdziwym PostgreSQL — bez mockowania bazy. Przed PR do przeglądu: backend, front, obraz Docker i e2e muszą przechodzić (obraz i pełne e2e — co najmniej w CI).
