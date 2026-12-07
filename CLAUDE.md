# Analyst Workbench — instrukcje dla Claude

Projekt zaliczeniowy (szkolenie *AI-First Analityk Architekt*, wariant B — Aplikacja), realizowany samodzielnie.
Uniwersalne narzędzie analityka biznesowo-systemowego oparte na „żywym modelu wymagań” (graf: procesy, kroki, storki, reguły, pojęcia, pytania, właściciele) i operacjach AI zapisanych jako skille.

## Zasady pracy

- **Język:** polski — dokumentacja, skille, interfejs prototypu, komunikaty commitów.
- **Domena przykładów:** bankowość detaliczna (proces „Wniosek o kredyt gotówkowy online”). Aplikacja ma pozostać uniwersalna — specyfika domeny tylko w pakietach wiedzy i danych przykładowych.
- **Nie przesądzaj treści przepisów** (prawo bankowe, RODO, DORA itd.) — formułuj jako obszary do potwierdzenia z Compliance/Prawnym.
- **Praca etapami** (plan w `docs/analyst-workbench.md`, sekcja 11): 0 fundamenty ✅ → 1 framework importu → 2 integracje (Jira, Confluence, SharePoint/Teams, zewnętrzny PostgreSQL) → 3 warstwa AI (MCP / API / symulacja) → 4 interfejs React. Każdy etap na osobnej gałęzi.
- **Kod po angielsku, komunikaty dla użytkownika i dokumentacja po polsku.**
- **Decyzje architektoniczne zapisuj jako kolejne ADR** w dokumencie; zaktualizuj sekcję 11 po każdym etapie.

## Struktura

| Ścieżka | Zawartość |
|---|---|
| `docs/analyst-workbench.md` | Główny dokument do oddania: kontekst biznesowy, specyfikacja (moduły M0–M10), architektura, ADR |
| `skills/` | Skille operacji AI; każdy zwraca raport Markdown lub JSON (schemat w `SKILL.md`) |
| `examples/kredyt-gotowkowy/` | Dane wejściowe z celowo wprowadzonymi problemami i wyniki skilli |
| `prototype/` | Klikalny prototyp (jeden plik HTML, dane przykładowe wbudowane) |
| `backend/` | API: Python 3.13, FastAPI, SQLAlchemy 2, Alembic, PostgreSQL 16 + pgvector, uv |
| `docker-compose.yml`, `.github/workflows/` | Uruchomienie w kontenerach, CI (lint, testy, budowa obrazu) |

## Spójność

Gdy zmieniasz skill lub dane przykładowe, sprawdź, czy wyniki w `examples/.../wyniki/`, prototyp i dokument (sekcje 4, 5, 7.5, 10) nadal się zgadzają — liczby i identyfikatory (P-xx, K-xx, Qxx, ID storek) są używane we wszystkich tych miejscach.

## Backend — praca w sesji Claude Code (chmura)

Każda sesja startuje w nowym kontenerze. Przed testami:

```bash
pg_ctlcluster 16 main start || (apt-get install -y postgresql-16-pgvector && pg_ctlcluster 16 main start)
```

Jeśli baz jeszcze nie ma: rola `awb`/`awb` z CREATEDB, bazy `awb` i `awb_test`, w obu `CREATE EXTENSION vector` (jako postgres). Potem w `backend/`: `uv sync`, `uv run pytest`.

- Testy muszą przechodzić na prawdziwym PostgreSQL — bez mockowania bazy.
- Nowa zmiana schematu = nowa migracja Alembic (`uv run alembic revision --autogenerate -m "..."`), sprawdzona w górę i w dół.
- `uv run ruff check app tests` i `uv run ruff format app tests` przed commitem.
- Docker w tej sesji: `dockerd` trzeba uruchomić ręcznie, a budowa obrazu wymaga certyfikatu proxy (zob. /root/.ccr/README.md) — nie dodawaj go do Dockerfile w repozytorium.
