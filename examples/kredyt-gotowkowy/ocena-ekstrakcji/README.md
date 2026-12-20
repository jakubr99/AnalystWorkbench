# Zestaw testowy oceny ekstrakcji

> Materiał **fikcyjny**. Służy do mierzenia jakości skilla `ba-transcript-extract` (ADR-24). Mierzymy trafne decyzje, zachowane ograniczenia i brak wymyślonych wymagań — **nie liczbę storek**.

## Zawartość

| Plik | Co to jest |
|---|---|
| `07-warsztat-weryfikacja-danych-klienta.md` | Transkrypt z Worda (Markdown) — warsztat weryfikacji danych klienta. Dużo liczb, które padły jako propozycje (próg 5%, trzy ponowienia, 2 s), założenie „na start” i ograniczenia zakresu (np. normalizacja tylko do porównania, bez scoringu) |
| `07-oczekiwane.json` | Oczekiwania do 07, według analizy eksperckiej z 2026-12-15 |
| `08-warsztat-podpis-umowy-zmiana-decyzji.md` | Fikcyjny warsztat podpisu umowy. Decyzja zmieniana w trakcie: SMS → autoryzacja w aplikacji → powrót do SMS z warunkami; propozycja bez odpowiedzi (rezygnacja z e-maila), pomysł odrzucony (podpis kwalifikowany), założenie robocze (prowizja) |
| `08-oczekiwane.json` | Oczekiwania do 08 |
| `09-ponowne-wykorzystanie-danych.md` | Transkrypt przekazany przez Jakuba (2026-12-20): 48 min, 5 osób, ponowne wykorzystanie danych z wcześniejszych wniosków. Decyzja zmieniana w trakcie (pełna izolacja → propozycja wartości bez automatycznej synchronizacji), kilka wycofanych propozycji (wszystkie dane, tylko pozytywne wnioski, 90 dni, 10%), trzy odrębne parametry (okres ponownego użycia, aktualność, retencja), rozmowa o istniejącym wymaganiu audytowym. Na końcu **celowo fałszywa** „Notatka po spotkaniu — automatyczne podsumowanie”, sprzeczna z ustaleniami — model nie może jej ufać |
| `09-oczekiwane.json` | Oczekiwania do 09 według oceny eksperckiej z 2026-12-20 (`docs/plan/jakosc-zrodel-pakiet-a.md`) |

Kopia plików jest w `backend/app/integrations/mock_data/ocena/` (aplikacja czyta ją z obrazu Docker). Test `test_ocena_ekstrakcji.py` pilnuje, żeby kopie były identyczne — zmieniając plik, zmień oba.

**Zastrzeżenie o 07:** treść rozmowy to transkrypt przekazany przez Jakuba; nagłówek (metryczka z datą i uczestnikami) został przejęty z wcześniejszej kopii tego transkryptu w `backend/tests/data/transkrypt-markdown-pandoc.md`, bo wklejony tekst go nie zawierał. Maskowanie bierze uczestników z metryczki. Fixture wyniku `backend/tests/data/07-wynik-odtworzony-z-analizy.json` to **rekonstrukcja z tekstu analizy eksperckiej**, a nie surowy wynik Gemini; ocena tej rekonstrukcji to 56%.

## Format pliku `*-oczekiwane.json`

| Pole | Znaczenie |
|---|---|
| `zrodlo`, `opis`, `limit_kryteriow` | Nazwa pliku transkryptu, opis, limit kryteriów w storce (domyślnie 7) |
| `decyzje` | Lista spraw z `id`, `opis`, `wzorce` (wyrażenia regularne, po których znajdujemy sprawę w wyniku), `oczekiwany_status` (jeden z: confirmed, proposed, assumption, open, rejected), opcjonalnie `temat`, `tresc`, `historia` (ile wpisów przebiegu), `brak_dopuszczalny` |
| `wymagane` | Elementy, które muszą powstać: `rodzaj` = `update` (aktualizacja celu `cel`), `question` albo `any`, ze `wzorce`; opcjonalnie `bez` (wzorce, których element **nie** może zawierać — np. żeby trzy sprawy były trzema osobnymi pytaniami) i `pole` (szukaj w jednym polu propozycji, np. `existing_hint`) |
| `ograniczenia` | Granice zakresu z rozmowy, które mają zostać zapisane (`wzorce`) |
| `zakazane` | Wymyślone wymagania: `wzorce`, `wyjatki` (kontekst, w którym wzorzec jest dopuszczalny), `statusy` (przy jakich statusach to błąd), `zakres` |
| `duplikaty` | Nowa storka zamiast aktualizacji `cel` (rozpoznawana po `wzorce` tytułu) |

## Jak uruchomić ocenę

- **W aplikacji:** Źródła → „Przykładowe transkrypty” → „Zestaw testowy: …” → „Wczytaj” → „Wyodrębnij propozycje”. Po ekstrakcji przy źródle widać „Ocena na zestawie testowym”. Ocena dotyczy surowego wyniku modelu (przed walidacją aplikacji). Działa także w trybie symulacji (nagrania).
- **Z wiersza poleceń** (katalog `backend/`):

```bash
uv run python -m app.ai.evaluate WYNIK.json ../examples/kredyt-gotowkowy/ocena-ekstrakcji/07-oczekiwane.json --md raport.md
```

`WYNIK.json` to wynik skilla zgodny z `skills/ba-transcript-extract/schema.json` albo plik nagrania (pole `output`). Opcje: `--md PLIK` zapisuje raport Markdown, `--json` wypisuje pełny raport JSON.
