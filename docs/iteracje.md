# Iteracje i backlog uwag

Model pracy: każda iteracja dostarcza kawałek „od bazy do ekranu” (backend + interfejs + testy) i kończy się pull requestem z instrukcją sprawdzenia. Uwagi z przeglądu trafiają tutaj — jako poprawka w bieżącej iteracji albo wpis do backlogu.

## Przebieg

| Iteracja | Zakres | Pull request | Stan |
|---|---|---|---|
| 0 | Fundamenty backendu: model domeny, API, uprawnienia, wersje, aktualność, analiza wpływu, audyt, Docker, CI | [#1](https://github.com/jakubr99/AnalystWorkbench/pull/1) | ✅ połączona 2026-12-07 |
| 1 | Interfejs React na prawdziwym API: tablica procesu, szczegóły artefaktu, edycja, przegląd aktualności, wpływ zmian, historia, role; jeden obraz Docker; testy end-to-end; wdrożenie demo na Render | [#2](https://github.com/jakubr99/AnalystWorkbench/pull/2) | do przeglądu |

## Backlog uwag

Uwagi autora i decyzje z przeglądów. Status: **nowa** → **zaplanowana (iteracja N)** → **zrobiona (PR)**.

| # | Data | Uwaga / decyzja | Źródło | Status |
|---|---|---|---|---|
| 1 | 2026-12-07 | Kolejność: interfejs przed importem — każda iteracja ma dawać coś do kliknięcia | rozmowa | zrobiona (zmiana planu) |
| 2 | 2026-12-07 | Integracja „PostgreSQL” = zewnętrzna baza jako źródło danych | rozmowa | zaplanowana (iteracja 3) |
| 3 | 2026-12-07 | Sekcja 10 dokumentu: zaktualizować liczby do wyników skilli i prototypu (5 propozycji, 3 storki do przeglądu, 38%) | przegląd stanu | zrobiona (iteracja 1) |
| 4 | 2026-12-07 | Hosting do klikania aplikacji bez uruchamiania lokalnie → Render (region UE), wdrożenie po każdym merge, hasło do demo; decyzja ADR-11 | rozmowa | zrobiona (iteracja 1) |
| 5 | 2026-12-07 | Wdrożenie na infrastrukturze europejskiej (OVH) — przećwiczenie pod przyszłe usługi dla firm | rozmowa | daleki backlog (po projekcie zaliczeniowym) |

## Iteracja 1 — jak sprawdzić

Pełna instrukcja w opisie pull requesta. W skrócie: otwórz aplikację, jako „Lider zespołu analityków” zmień regułę R-01 (kwota 60 000 zł) i zobacz, które storki trafiają do przeglądu; potwierdź aktualność jednej z nich; zajrzyj do historii; przełącz się na innego użytkownika i porównaj uprawnienia.

Zrzuty ekranu: `docs/zrzuty/iteracja-1/`.
