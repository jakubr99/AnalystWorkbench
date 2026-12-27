# Analyst Workbench

Projekt zaliczeniowy — szkolenie *AI-First Analityk Architekt*, wariant B (Aplikacja).

Uniwersalne narzędzie analityka biznesowo-systemowego oparte na **żywym modelu wymagań** i operacjach AI zapisanych jako przenośne skille. Budowane jako fundament pod użycie produkcyjne — plan etapów i stan prac: `docs/analyst-workbench.md`, sekcja 11.

## Dla prowadzącego — od czego zacząć

1. **Przewodnik w aplikacji** (`/przewodnik`, link w stopce): część I prowadzi przez aplikację krok po kroku (krótka ścieżka ok. 15 minut), część II to pełna dokumentacja z obrazami z aktualnej wersji.
2. **Scenariusz demo** na projekcie HIPO: `docs/oddanie/scenariusz-demo.md` (zrzuty: `docs/zrzuty/oddanie/`).
3. **Dokument główny** (wizja, moduły M0–M10, architektura, 38 ADR, ryzyka, plan i stan): `docs/analyst-workbench.md`.
4. **Przebieg 18 iteracji** i backlog uwag: `docs/iteracje.md`, `CHANGELOG.md`.

## Zawartość

```
analyst-workbench/
├── backend/                          ← API (Python, FastAPI, PostgreSQL) — zob. backend/README.md
├── frontend/                         ← interfejs (React, TypeScript) i przewodnik (src/guide/) — zob. frontend/README.md
├── Dockerfile, docker-compose.yml    ← cała aplikacja w jednym obrazie: docker compose up --build
├── docs/
│   ├── analyst-workbench.md          ← dokument do oddania: kontekst, specyfikacja, architektura, ADR, plan
│   ├── oddanie/                      ← scenariusz demo, konspekt prezentacji, lista kontrolna, przegląd repozytorium
│   ├── iteracje.md                   ← przebieg iteracji i backlog uwag
│   ├── dev/                          ← dokumentacja techniczna: architektura kodu, model danych, API, testy, słownik
│   ├── plan/, przeglady/, pomiary/   ← plany iteracji, przeglądy, pomiary modeli
│   ├── demo/                         ← dane do Jiry i Confluence (projekty demo, HIPO)
│   └── zrzuty/                       ← zrzuty ekranu każdej iteracji (z testów e2e)
├── skills/                           ← 10 skilli operacji AI (SKILL.md, schema.json, pakiety wiedzy); działają w aplikacji i w Claude Code
│   ├── ba-transcript-extract/        ← propozycje storek, reguł i pytań z transkryptu
│   ├── ba-story-assist/              ← kryteria akceptacji i redakcja storki ze szkicu
│   ├── ba-story-quality/             ← ocena jakości storki
│   ├── ba-story-update/              ← dostosowanie storki do zmiany w regule lub pojęciu
│   ├── ba-gap-discovery/             ← pytania do biznesu i obszary do potwierdzenia (Compliance, Prawny)
│   ├── ba-test-scenarios/            ← scenariusze testowe z kryteriów akceptacji
│   ├── ba-step-suggest/              ← krok procesu dla zgłoszeń z Jiry
│   ├── ba-library-draft/             ← treść reguły z kandydata do biblioteki
│   ├── ba-ai-coach/                  ← podsumowanie porad AI Coacha (panel „Zużycie AI”)
│   └── ba-consistency-check/         ← spójność między analitykami (przykład poza aplikacją)
├── prototype/index.html              ← pierwotny klikalny prototyp (jeden plik HTML)
├── CLAUDE.md, .claude/               ← instrukcje i agenci pomocniczy dla Claude Code
└── examples/
    ├── kredyt-gotowkowy/             ← dane wejściowe z celowymi problemami, transkrypty, wyniki skilli, zestawy oceny
    └── kredyt-hipoteczny/            ← transkrypty warsztatów projektu HIPO (demo do oddania)
```

## Aplikacja

```bash
docker compose up --build
```

Aplikacja: http://localhost:8000 (dane przykładowe ładują się przy pierwszym starcie; w polu „Zalogowany jako” wybierz np. „Lider zespołu analityków”). Zakładka **Integracje** (symulacja Jiry, Confluence i Teams w obie strony: przekazanie storki do Jiry, publikacja rejestru pytań w Confluence, import zgłoszeń i stron, transkrypty spotkań) domyślnie działa bez dostępu do prawdziwych systemów — zob. ADR-21; wyłączenie: `AWB_INTEGRATIONS_MODE=off`. Od iteracji 15 (ADR-31) przy `AWB_INTEGRATIONS_MODE=live` i danych połączenia `AWB_ATLASSIAN_BASE_URL`, `AWB_ATLASSIAN_EMAIL`, `AWB_ATLASSIAN_API_TOKEN` administrator może przełączyć wybrany projekt na prawdziwą Jirę i Confluence Cloud (token tylko w ustawieniach serwera); lista zmiennych: `backend/README.md`. Zakładki **Źródła** i **Propozycje** (od 0.9.0): transkrypt lub tekst → propozycje storek, reguł i pytań z cytatami → decyzja analityka. Domyślnie działa **tryb symulacji AI** bez klucza (`AWB_AI_PROVIDER=simulated`; wyniki z nagrań dla przykładowych transkryptów); prawdziwy model: `AWB_AI_PROVIDER=anthropic` (płatne API) albo `AWB_AI_PROVIDER=openai` (API zgodne z OpenAI, np. darmowy plan Google Gemini — tylko dane fikcyjne) i `AWB_AI_API_KEY` — zob. `backend/README.md` (przepis „Darmowe AI: Gemini”) i ADR-19. Dokumentacja API: http://localhost:8000/docs. Szczegóły: `backend/README.md`, `frontend/README.md`. Przebieg iteracji i backlog uwag: `docs/iteracje.md`.

## Wersja demonstracyjna (Render)

Aplikacja jest wdrażana automatycznie na Render po każdym merge do `main` (konfiguracja: `render.yaml`, decyzja: ADR-11). Baza danych: zarządzany PostgreSQL w Neon (region Frankfurt) — adres w panelu Render, zmienna `AWB_DATABASE_URL`; zawartość tabel można podejrzeć w panelu Neon (*Tables*). Wejście wymaga hasła demo — nazwa użytkownika dowolna, hasło w panelu Render: usługa *analyst-workbench* → *Environment* → `AWB_DEMO_PASSWORD`. Dla osoby z zewnątrz (np. prowadzącego) można ustawić w tym samym miejscu `AWB_GUEST_PASSWORD`: działa z loginem `guest`, daje ten sam dostęp do aplikacji i można je zmienić lub usunąć bez ruszania hasła demo. Na planie darmowym aplikacja usypia po bezczynności, więc pierwsze wejście może potrwać około minuty.

## Prototyp

Link: https://claude.ai/artifact/4f3xK7WFusoxrJCAw31jGy — lub otwórz `prototype/index.html` w przeglądarce.

## Jak uruchomić skille

**Claude Code (lokalnie):** skopiuj foldery z `skills/` do `.claude/skills/` w swoim projekcie (lub do `~/.claude/skills/`, aby były dostępne wszędzie). Następnie poproś np.: *„Znajdź luki w wymaganiach w pliku examples/kredyt-gotowkowy/wejscie/proces-i-storki.md”*.

**claude.ai:** jeśli Twój plan obsługuje skille, spakuj folder wybranego skilla do ZIP i dodaj go w ustawieniach claude.ai (sekcja dotycząca skilli).

**Aplikacja:** skille są czytane z katalogu `skills/` i uruchamiane przez wymienną warstwę dostawcy AI (ADR-19): ekstrakcja z transkryptów, pomoc w storce, pytania, scenariusze testowe, dostosowanie do zmiany, podpowiedź kroków i treść reguły (`docs/analyst-workbench.md`, sekcja 7.5). Jakość skilli sprawdza skrypt bez modelu: `cd backend && uv run python -m app.ai.evaluate_skills <skill>`.

## Przykładowe wyniki

| Skill | Wynik na danych przykładowych |
|---|---|
| `ba-gap-discovery` | 23 pytania do biznesu (6 krytycznych), m.in. brak danych wejściowych do oceny zdolności |
| `ba-story-quality` | Średnia jakość 68/100, najczęstszy problem: brak scenariuszy negatywnych (6 z 9 storek) |
| `ba-consistency-check` | 8 niespójności, m.in. limit 50 000 vs 80 000 zł, trzy nazwy tej samej osoby, luki na styku analityków |

Wyniki wygenerował Claude, wykonując instrukcje skilli w sesji Claude Code.
