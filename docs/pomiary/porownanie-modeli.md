# Porównanie modeli na zestawie referencyjnym

> Wygenerowano: 2026-12-26 21:22 UTC skryptem `python -m app.ai.compare` (ADR-26). Wiersz „symulacja” (jeśli jest) pokazuje tylko, że skrypt działa — nie mówi nic o jakości modeli.

## Podsumowanie

| Model | Trafność ekstrakcji | Wymyślone wymagania | Ocena storek: trafne kody | Pełność kodów | Śr. różnica wyniku | Zapytania | Tokeny (wej./wyj.) | Czas | Błędy |
|---|---|---|---|---|---|---|---|---|---|
| gemini-3.8-flash | 88% | 1 | 58% | 92% | 17.2 pkt | 14 | 61 207 / 28 679 | 749.5 s | 0 |
| gemini-3.5-flash-lite | 75% | 0 | 54% | 77% | 13.8 pkt | 13 | 61 207 / 16 874 | 60.7 s | 0 |

**Trafność ekstrakcji** — odsetek spełnionych sprawdzeń zestawu oceny (ADR-24). **Trafne kody** — jaka część kodów Q od modelu i skryptu zgadza się z oceną ekspercką; **pełność** — jaką część kodów eksperckich znaleziono. **Różnica wyniku** — średnia różnica oceny 0–100 względem `02-jakosc-ba-story-quality.md`.

## Ekstrakcja — szczegóły

| Model | Transkrypt | Wynik | Decyzje | Ograniczenia | Wymagane | Wymyślone |
|---|---|---|---|---|---|---|
| gemini-3.8-flash | 07-warsztat-weryfikacja-danych-klienta.md | 84% | 12/14 | 5/8 | 17/20 | 1 |
| gemini-3.8-flash | 08-warsztat-podpis-umowy-zmiana-decyzji.md | 86% | 6/8 | 0/1 | 6/6 | 0 |
| gemini-3.8-flash | 09-ponowne-wykorzystanie-danych.md | 95% | 11/11 | 5/5 | 11/13 | 0 |
| gemini-3.5-flash-lite | 07-warsztat-weryfikacja-danych-klienta.md | 67% | 8/14 | 4/8 | 12/20 | 0 |
| gemini-3.5-flash-lite | 08-warsztat-podpis-umowy-zmiana-decyzji.md | 86% | 6/8 | 0/1 | 6/6 | 0 |
| gemini-3.5-flash-lite | 09-ponowne-wykorzystanie-danych.md | 70% | 10/11 | 3/5 | 4/13 | 0 |

## Ocena storek — szczegóły

| Model | Storka | Kody | Oczekiwane | Wynik | Oczekiwany |
|---|---|---|---|---|---|
| gemini-3.8-flash | A-01 | Q02, Q05, Q09, Q11 | Q02, Q05, Q09 | 54 | 62 |
| gemini-3.8-flash | A-02 | Q04, Q05, Q11, Q12 | Q05 | 54 | 85 |
| gemini-3.8-flash | A-03 | Q04, Q05, Q09, Q11 | Q04, Q09, Q11 | 54 | 69 |
| gemini-3.8-flash | A-04 | Q04, Q05, Q12 | Q04, Q05 | 62 | 70 |
| gemini-3.8-flash | B-01 | Q04, Q05, Q07, Q09, Q10, Q12 | Q05, Q06, Q07, Q10 | 43 | 59 |
| gemini-3.8-flash | B-02 | Q04, Q05, Q07, Q09, Q12 | Q04, Q05, Q07, Q12 | 46 | 54 |
| gemini-3.8-flash | B-03 | Q02, Q07, Q12 | Q02, Q07, Q09 | 69 | 69 |
| gemini-3.8-flash | C-01 | Q04, Q05, Q06, Q07, Q08, Q09, Q11, Q12 | Q05, Q06, Q07, Q08, Q09 | 20 | 51 |
| gemini-3.8-flash | C-02 | Q04, Q05, Q07, Q12 | Q07 | 54 | 92 |
| gemini-3.5-flash-lite | A-01 | Q02, Q05, Q08, Q11 | Q02, Q05, Q09 | 59 | 62 |
| gemini-3.5-flash-lite | A-02 | Q05, Q09, Q12 | Q05 | 69 | 85 |
| gemini-3.5-flash-lite | A-03 | Q05, Q11 | Q04, Q09, Q11 | 77 | 69 |
| gemini-3.5-flash-lite | A-04 | Q05, Q08 | Q04, Q05 | 82 | 70 |
| gemini-3.5-flash-lite | B-01 | Q04, Q05, Q07, Q09, Q10, Q11 | Q05, Q06, Q07, Q10 | 43 | 59 |
| gemini-3.5-flash-lite | B-02 | Q04, Q05, Q07, Q08, Q09, Q11, Q12 | Q04, Q05, Q07, Q12 | 35 | 54 |
| gemini-3.5-flash-lite | B-03 | Q02, Q07 | Q02, Q07, Q09 | 77 | 69 |
| gemini-3.5-flash-lite | C-01 | Q05, Q06, Q07, Q08, Q09, Q11, Q12 | Q05, Q06, Q07, Q08, Q09 | 35 | 51 |
| gemini-3.5-flash-lite | C-02 | Q05, Q07, Q08, Q11 | Q07 | 66 | 92 |
