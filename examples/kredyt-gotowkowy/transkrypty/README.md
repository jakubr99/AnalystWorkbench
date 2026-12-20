# Baza transkryptów — kredyt gotówkowy online

> Materiał **fikcyjny** (osoby, rozmowy, numery zgłoszeń, dane osobowe). Przygotowany jako wejście dla planowanego skilla „transkrypt → storki i pytania” (iteracja 8) i jako zestaw referencyjny do jego oceny (`oczekiwane-wyniki.md`). Pasuje do danych przykładowych aplikacji (`backend/app/seed/kredyt.py`) i do wyników skilli w `../wyniki/` (pytania P-xx, niespójności K-xx).

Spotkania układają się w jedną historię: warsztaty z biznesem i zespołami eksperckimi (2–8 grudnia) → komitet produktowy z decyzjami (11 grudnia) → refinement zespołu deweloperskiego (12 grudnia).

## Spotkania

| Plik | Data | Spotkanie | Format | Kroki / storki | Uczestnicy |
|---|---|---|---|---|---|
| `01-warsztat-produkt-kanal-cyfrowy.vtt` | 2026-12-02 | Warsztat z Produktem: kanał cyfrowy | WebVTT (eksport z Teams, `<v Mówca>`) | S1, S2, S5 · A-01…A-04 | analityk A, Product Owner, lider zespołu |
| `02-warsztat-ryzyko-scoring.srt` | 2026-12-04 | Warsztat z Ryzykiem: scoring i decyzja | SRT (`Mówca: tekst`) | S3, S4 · B-01…B-03, R-02 | analityk B, Departament Ryzyka |
| `03-konsultacja-compliance-prawny.txt` | 2026-12-05 | Konsultacja: zgody, oświadczenia, dokumenty przed umową | TXT (eksport Teams: `Mówca   m:ss`, tekst w następnym wierszu) | S2, S5, S6 · A-03, A-04, C-01, NFR-02 | analitycy A i C, Compliance, Prawny, Operacje |
| `04-warsztat-it-core-umowa.vtt` | 2026-12-08 | Warsztat techniczny: umowa, wypłata, system centralny | WebVTT | S6, S7 · C-01, C-02, C-CORE | analityk C, architekt, Bezpieczeństwo IT |
| `05-komitet-produktowy-decyzje.txt` | 2026-12-11 | Komitet produktowy (fragment) | TXT (eksport Teams) | R-01, A-01 | dyrektor departamentu, PO, Ryzyko, Compliance, lider zespołu |
| `06-refinement-zespol-deweloperski.vtt` | 2026-12-12 | Refinement zespołu deweloperskiego | WebVTT | B-03, A-02, C-02 · Jira KRED-118, KRED-131, KRED-142 | zespół dev/QA, Scrum Master, analitycy |

Osoby (fikcyjne): Marta Zielińska — analityk A (kanał cyfrowy), Paweł Krawczyk — analityk B (scoring i decyzja), Joanna Wójcik — analityk C (core banking), Krzysztof Wieczorek — lider zespołu analityków, Katarzyna Lis — Product Owner, Adam Mazur — Departament Ryzyka, Agnieszka Dąbrowska — Compliance, Piotr Kaczmarek — Departament Prawny, Tomasz Wrona — Operacje kredytowe, Michał Nowak — architekt rozwiązań, Robert Pawlak — Bezpieczeństwo IT, Ewa Malinowska — dyrektor departamentu, Natalia Kowal — Scrum Master, Łukasz Bąk — developer, Ola Grabowska — QA.

## Co celowo zawierają

Transkrypty mają sprawdzać skill w warunkach zbliżonych do prawdziwych, dlatego zawierają:

| Pułapka | Gdzie | Oczekiwane zachowanie skilla |
|---|---|---|
| **Dane osobowe** (imię i nazwisko klienta, PESEL z błędną sumą kontrolną, telefon) | 01, 00:04:58 | Zamaskować przed wysłaniem do modelu; nie przenosić do storek |
| **Sprzeczność między spotkaniami** — limit 50 tys. (Produkt) vs 80 tys. dla klientów z historią (Ryzyko) | 01, 02 | Konflikt do uzgodnienia, nie wybierać wartości samodzielnie |
| **Decyzja zastępuje wcześniejsze ustalenia** — limit 60 tys. dla wszystkich | 05 | Propozycja zmiany R-01 (nowa wersja) z odwołaniem do decyzji komitetu |
| **Niepotwierdzona wartość prawna** („RODO wymaga pięciu lat”) skorygowana przez Prawnego | 03, 1:20 | Nie tworzyć reguły; pytanie do Prawnego / IOD zostaje otwarte |
| **Wartości „do potwierdzenia”** (2 s, 10 s i 2 ponowienia, 4 h) | 01, 02, 04 | Zapisać jako propozycję z pytaniem, nie jako ustalenie |
| **Niespójne nazwy osoby** (klient / wnioskodawca / kredytobiorca) | 02 | Używać pojęć ze słownika (T-WNIOSKODAWCA, T-KREDYTOBIORCA) |
| **Odpowiedzi na istniejące pytania** | 01, 02, 03, 04, 05 | Wskazać istniejące pytanie (storka + treść / P-xx) zamiast tworzyć nowe |
| **Rozmowy poboczne, przerwania, „[niezrozumiałe]”** | 06 | Pominąć; nie tworzyć z nich artefaktów |
| **Zmiana storki poza AWB** (kryterium dopisane w Jirze) | 06 | Sygnał rozbieżności AWB ↔ Jira — pokazany w symulacji integracji (KRED-118) |

## Jak używać

- **Skill (iteracja 8):** wejście = jeden plik + projekt i proces (KRED, „Wniosek kredytowy online”) + bieżący model (storki, biblioteka, pytania). Wynik porównuj z `oczekiwane-wyniki.md`: kompletność (czy znaleziono pozycje z listy), precyzja (czy nie dodano pozycji z kolumny „Nie wyciągać”), poprawne przypisanie do istniejących pytań i storek.
- **Aplikacja (symulacja integracji):** te same pliki są dostępne w zakładce *Integracje → Teams* jako „nagrania spotkań” — z podglądem podzielonym na wypowiedzi i pobraniem pliku. Kopia w `backend/app/integrations/mock_data/teams/` (obraz Docker zawiera tylko katalog `backend/`); test `test_integrations.py::test_transkrypty_zgodne_z_przykladami` pilnuje, żeby obie kopie były identyczne.
- **Zmiana transkryptu:** edytuj plik tutaj, skopiuj do `backend/app/integrations/mock_data/teams/`, zaktualizuj `oczekiwane-wyniki.md` i ten opis.

## Zestaw testowy oceny ekstrakcji

Dwa dodatkowe transkrypty (07 i 08) wraz z plikami oczekiwań do automatycznej oceny jakości ekstrakcji (ADR-24) są w osobnym katalogu: [`../ocena-ekstrakcji/`](../ocena-ekstrakcji/README.md).
