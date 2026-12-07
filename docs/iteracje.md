# Iteracje i backlog uwag

Model pracy: każda iteracja dostarcza kawałek „od bazy do ekranu” (backend + interfejs + testy) i kończy się pull requestem z instrukcją sprawdzenia. Uwagi z przeglądu trafiają tutaj — jako poprawka w bieżącej iteracji albo wpis do backlogu.

## Przebieg

| Iteracja | Zakres | Pull request | Stan |
|---|---|---|---|
| 0 | Fundamenty backendu: model domeny, API, uprawnienia, wersje, aktualność, analiza wpływu, audyt, Docker, CI | [#1](https://github.com/jakubr99/AnalystWorkbench/pull/1) | ✅ połączona 2026-12-07 |
| 1 | Interfejs React na prawdziwym API: tablica procesu, szczegóły artefaktu, edycja, przegląd aktualności, wpływ zmian, historia, role; jeden obraz Docker; testy end-to-end; wdrożenie demo na Render | [#2](https://github.com/jakubr99/AnalystWorkbench/pull/2) | ✅ połączona 2026-12-07 |
| 2 | Odpowiedź na przegląd iteracji 1: wersja systemu, wygląd i motywy, historia zmian i notatki, powiązania w interfejsie, widoki tablicy, biblioteka projektu, tworzenie artefaktów, wyodrębnianie reguł; baza demo w Neon | [#3](https://github.com/jakubr99/AnalystWorkbench/pull/3) | do przeglądu |

## Backlog uwag

Uwagi autora i decyzje z przeglądów. Status: **nowa** → **zaplanowana (iteracja N)** → **zrobiona (PR)**.

| # | Data | Uwaga / decyzja | Źródło | Status |
|---|---|---|---|---|
| 1 | 2026-12-07 | Kolejność: interfejs przed importem — każda iteracja ma dawać coś do kliknięcia | rozmowa | zrobiona (zmiana planu) |
| 2 | 2026-12-07 | Integracja „PostgreSQL” = zewnętrzna baza jako źródło danych | rozmowa | zaplanowana (iteracja integracji) |
| 3 | 2026-12-07 | Sekcja 10 dokumentu: zaktualizować liczby do wyników skilli i prototypu (5 propozycji, 3 storki do przeglądu, 38%) | przegląd stanu | zrobiona (iteracja 1) |
| 4 | 2026-12-07 | Hosting do klikania aplikacji bez uruchamiania lokalnie → Render (region UE), wdrożenie po każdym merge, hasło do demo; decyzja ADR-11 | rozmowa | zrobiona (iteracja 1) |
| 5 | 2026-12-07 | Wdrożenie na infrastrukturze europejskiej (OVH) — przećwiczenie pod przyszłe usługi dla firm | rozmowa | daleki backlog (po projekcie zaliczeniowym) |
| 6 | 2026-12-08 | Wersjonowanie systemu; nazwa i wersja widoczne w stopce | przegląd iteracji 1 | zrobiona (iteracja 2) |
| 7 | 2026-12-08 | Wygląd zbyt ciemny i jednokolorowy, mało rzeczy się wyróżnia → przełącznik motywu, kolory z funkcją; styl dochodzony metodą prób (autor pracuje głównie w Jirze, ale nie kopiujemy) | przegląd iteracji 1 | zrobiona (iteracja 2) |
| 8 | 2026-12-08 | Zmiany na storkach (np. status, przegląd) nie widać w ich historii → automatyczna historia zmian każdej zmiany + osobne ręczne notatki | przegląd iteracji 1 | zrobiona (iteracja 2) |
| 9 | 2026-12-08 | Niejasne, czym są powiązania i jak je dodać → dodawanie/usuwanie w interfejsie z wyjaśnieniem | przegląd iteracji 1 | zrobiona (iteracja 2) |
| 10 | 2026-12-08 | Pozioma linia odczytana jako sprinty; przy wielu krokach nieczytelna → przełącznik widoku: kroki (pionowo), sprinty, linia procesu; wyraźne oznaczenie kroków | przegląd iteracji 1 | zrobiona (iteracja 2) |
| 11 | 2026-12-08 | Sens osobnych reguł niejasny (warunek zwykle jest punktem AC) → reguła tylko dla rzeczy współdzielonych/parametrów; „Wyodrębnij jako regułę” z AC; wyjaśnienie w interfejsie | przegląd iteracji 1 | zrobiona (iteracja 2) |
| 12 | 2026-12-08 | Tworzenie reguł, pojęć i innych artefaktów z poziomu aplikacji | przegląd iteracji 1 | zrobiona (iteracja 2) |
| 13 | 2026-12-08 | Kafelki reguł/pojęć nie skalują się → osobna biblioteka projektu: lista z kategoriami, filtrami i wyszukiwaniem | przegląd iteracji 1 | zrobiona (iteracja 2) |
| 14 | 2026-12-08 | Import danych (pliki, CSV/XLSX, BPMN, AWB-JSON) przesunięty za iterację 2 — najpierw wygodna praca z modelem | przegląd iteracji 1 | zaplanowana (iteracja 3) |
| 15 | 2026-12-08 | Podgląd zawartości tabel bazy + darmowa baza Rendera wygasa 7 stycznia → baza demo w Neon (darmowa, region Frankfurt, edytor tabel w przeglądarce); Render bez zmian poza adresem bazy | rozmowa | zrobiona (iteracja 2) |

## Iteracja 1 — jak sprawdzić

Pełna instrukcja w opisie pull requesta. W skrócie: otwórz aplikację, jako „Lider zespołu analityków” zmień regułę R-01 (kwota 60 000 zł) i zobacz, które storki trafiają do przeglądu; potwierdź aktualność jednej z nich; zajrzyj do historii; przełącz się na innego użytkownika i porównaj uprawnienia.

Zrzuty ekranu: `docs/zrzuty/iteracja-1/`.

## Iteracja 2 — jak sprawdzić

Pełna instrukcja w opisie pull requesta: każda uwaga z przeglądu (6–13) ma swój krok do przeklikania. Zrzuty ekranu: `docs/zrzuty/iteracja-2/`.
