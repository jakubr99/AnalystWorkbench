# Analyst Workbench

Projekt zaliczeniowy — szkolenie *AI-First Analityk Architekt*, wariant B (Aplikacja).

Uniwersalne narzędzie analityka biznesowo-systemowego oparte na **żywym modelu wymagań** i operacjach AI zapisanych jako przenośne skille. Budowane jako fundament pod użycie produkcyjne — plan etapów i stan prac: `docs/analyst-workbench.md`, sekcja 11.

## Zawartość

```
analyst-workbench/
├── backend/                          ← API (Python, FastAPI, PostgreSQL) — zob. backend/README.md
├── frontend/                         ← interfejs (React, TypeScript) — zob. frontend/README.md
├── Dockerfile, docker-compose.yml    ← cała aplikacja w jednym obrazie: docker compose up --build
├── docs/
│   ├── analyst-workbench.md          ← dokument do oddania: kontekst, specyfikacja, architektura
│   └── dev/                          ← dokumentacja techniczna: architektura kodu, model danych, API, testy, słownik
├── skills/                           ← skille operacji AI (działają w aplikacji i w Claude Code / claude.ai)
│   ├── ba-gap-discovery/             ← luki w pytaniach do biznesu
│   │   ├── SKILL.md
│   │   └── references/               ← pakiety wiedzy: ogólny, bankowość
│   ├── ba-story-quality/             ← ocena jakości user stories
│   │   └── SKILL.md
│   ├── ba-story-assist/              ← kryteria akceptacji i redakcja storki ze szkicu (używany w aplikacji)
│   │   ├── SKILL.md
│   │   └── schema.json
│   ├── ba-consistency-check/         ← spójność między analitykami
│   │   └── SKILL.md
│   └── ba-transcript-extract/        ← propozycje storek, reguł i pytań z transkryptu (używany w aplikacji)
│       ├── SKILL.md
│       ├── schema.json
│       └── references/
├── prototype/index.html            ← klikalny prototyp (jeden plik HTML, dane przykładowe)
├── CLAUDE.md                         ← instrukcje dla Claude w kolejnych sesjach
└── examples/kredyt-gotowkowy/
    ├── wejscie/proces-i-storki.md    ← dane przykładowe (z celowo wprowadzonymi problemami)
    ├── transkrypty/                  ← baza fikcyjnych transkryptów spotkań (VTT, SRT, TXT) z oczekiwanymi wynikami
    └── wyniki/                       ← przykładowe wyniki działania każdego skilla
```

## Aplikacja

```bash
docker compose up --build
```

Aplikacja: http://localhost:8000 (dane przykładowe ładują się przy pierwszym starcie; w polu „Zalogowany jako” wybierz np. „Lider zespołu analityków”). Zakładka **Integracje** (symulacja Jiry, Confluence i Teams w obie strony: przekazanie storki do Jiry, publikacja rejestru pytań w Confluence, import zgłoszeń i stron, transkrypty spotkań) domyślnie działa bez dostępu do prawdziwych systemów — zob. ADR-21; wyłączenie: `AWB_INTEGRATIONS_MODE=off`. Od iteracji 15 (ADR-31) przy `AWB_INTEGRATIONS_MODE=live` i danych połączenia `AWB_ATLASSIAN_BASE_URL`, `AWB_ATLASSIAN_EMAIL`, `AWB_ATLASSIAN_API_TOKEN` administrator może przełączyć wybrany projekt na prawdziwą Jirę i Confluence Cloud (token tylko w ustawieniach serwera); lista zmiennych: `backend/README.md`. Zakładki **Źródła** i **Propozycje** (od 0.9.0): transkrypt lub tekst → propozycje storek, reguł i pytań z cytatami → decyzja analityka. Domyślnie działa **tryb symulacji AI** bez klucza (`AWB_AI_PROVIDER=simulated`; wyniki z nagrań dla przykładowych transkryptów); prawdziwy model: `AWB_AI_PROVIDER=anthropic` (płatne API) albo `AWB_AI_PROVIDER=openai` (API zgodne z OpenAI, np. darmowy plan Google Gemini — tylko dane fikcyjne) i `AWB_AI_API_KEY` — zob. `backend/README.md` (przepis „Darmowe AI: Gemini”) i ADR-19. Dokumentacja API: http://localhost:8000/docs. Szczegóły: `backend/README.md`, `frontend/README.md`. Przebieg iteracji i backlog uwag: `docs/iteracje.md`.

## Wersja demonstracyjna (Render)

Aplikacja jest wdrażana automatycznie na Render po każdym merge do `main` (konfiguracja: `render.yaml`, decyzja: ADR-11). Baza danych: zarządzany PostgreSQL w Neon (region Frankfurt) — adres w panelu Render, zmienna `AWB_DATABASE_URL`; zawartość tabel można podejrzeć w panelu Neon (*Tables*). Wejście wymaga hasła demo — nazwa użytkownika dowolna, hasło w panelu Render: usługa *analyst-workbench* → *Environment* → `AWB_DEMO_PASSWORD`. Na planie darmowym aplikacja usypia po bezczynności, więc pierwsze wejście może potrwać około minuty.

## Prototyp

Link: https://claude.ai/artifact/4f3xK7WFusoxrJCAw31jGy — lub otwórz `prototype/index.html` w przeglądarce.

## Jak uruchomić skille

**Claude Code (lokalnie):** skopiuj foldery z `skills/` do `.claude/skills/` w swoim projekcie (lub do `~/.claude/skills/`, aby były dostępne wszędzie). Następnie poproś np.: *„Znajdź luki w wymaganiach w pliku examples/kredyt-gotowkowy/wejscie/proces-i-storki.md”*.

**claude.ai:** jeśli Twój plan obsługuje skille, spakuj folder wybranego skilla do ZIP i dodaj go w ustawieniach claude.ai (sekcja dotycząca skilli).

**Aplikacja:** skill `ba-transcript-extract` jest czytany z katalogu `skills/` i uruchamiany przez wymienną warstwę dostawcy AI (ADR-19); kolejne skille — iteracje 10 i 14 (`docs/analyst-workbench.md`, sekcja 7.5).

## Przykładowe wyniki

| Skill | Wynik na danych przykładowych |
|---|---|
| `ba-gap-discovery` | 23 pytania do biznesu (6 krytycznych), m.in. brak danych wejściowych do oceny zdolności |
| `ba-story-quality` | Średnia jakość 68/100, najczęstszy problem: brak scenariuszy negatywnych (6 z 9 storek) |
| `ba-consistency-check` | 8 niespójności, m.in. limit 50 000 vs 80 000 zł, trzy nazwy tej samej osoby, luki na styku analityków |

Wyniki wygenerował Claude, wykonując instrukcje skilli w sesji Claude Code.
