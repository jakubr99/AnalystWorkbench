# Przegląd repozytorium przed oddaniem (2026-12-22)

Stan po iteracji 18. **Niczego nie usunięto** — to lista kandydatów do decyzji Jakuba (zasada z 2026-12-14: przed usunięciem dokładnie potwierdzić).

## Co sprawdziłem

| Obszar | Wynik |
|---|---|
| Kod backendu | `vulture app --min-confidence 70`: brak martwego kodu |
| Kod frontu | `knip`: brak nieużywanych plików i zależności; kilka eksportów używanych tylko wewnątrz pliku (lista niżej) |
| Testy | ~300 testów backendu, ~110 scenariuszy e2e w 29 plikach; scenariusz oddania przechodzi cały przepływ demo |
| Dokumentacja | Dokument główny, `docs/dev/`, przewodnik i README zaktualizowane do 0.19.0; stan modułów spójny w dokumencie i przewodniku |
| Bezpieczeństwo | Repozytorium publiczne; w zmienionych plikach brak sekretów i danych osobowych (dane demo są fikcyjne, domena `bank.example.com`) |
| Obrazy przewodnika | Wszystkie 20 wygenerowane od nowa z aplikacji na HIPO testem `scenariusz-oddania.spec.ts` (`AWB_GUIDE_IMG=1`) i sprawdzone z opisami |

## Kandydaci do usunięcia albo uporządkowania

| # | Co | Dlaczego | Ryzyko | Rekomendacja |
|---|---|---|---|---|
| 1 | **61 gałęzi na GitHubie** po scalonych lub zamkniętych PR (`claude/project-thread-*`, `claude/zamkniecie-*`, `claude/plan-*` itd.) | Zaśmiecają listę gałęzi; ich commity są w `main` | Brak — zrzuty w opisach PR linkują do commitów, nie gałęzi | Usunąć po scaleniu iteracji 18 (GitHub: *Branches → Delete*, albo poproś mnie) |
| 2 | `docs/zrzuty/` — **97 MB**, 197 plików PNG z 29 iteracji i poprawek | Duże repozytorium, wolniejsze klonowanie | Zrzuty to materiał do oddania (instrukcja projektu) | Zostawić; ewentualnie po oddaniu zamienić starsze iteracje na JPG |
| 3 | `docs/zrzuty/przewodnik/01-dokumentacja.png` — 7,8 MB (cała strona przewodnika) | Najcięższy pojedynczy plik | Brak | Zostawić albo zastąpić zrzutem samego streszczenia |
| 4 | Eksporty frontu używane tylko w swoim pliku: `askSecondary` (AiRouting), `Citations`, `ProposalCard` (Proposals), `SYNC_STATUS_LABEL`, `PROPOSAL_ORIGIN_LABEL`, `DUE_STATE_LABEL` (labels), `diffMarks` (wordDiff) | Słowo `export` bez potrzeby | Brak | Kosmetyka — można zostawić |
| 5 | `docs/plan/iteracje-8-plus.md` | Plan sprzed iteracji 8; kolejność zmieniła się kilka razy (dziś opisana w sekcji 11 i `docs/iteracje.md`) | Brak | Zostawić jako historię albo dopisać na górze „nieaktualne — zob. sekcja 11” |
| 6 | `prototype/index.html` | Pierwotny prototyp; aplikacja go przerosła | Przykłady (P-xx, K-xx) są wspólne z dokumentem | **Zostawić** — materiał do oddania (sekcja 10) |
| 7 | Nieużywane wartości słowników (enum) w modelu | Model docelowy | Usunięcie wymaga migracji | **Zostawić** (decyzja 2026-12-14) |

## Zmiany w tym PR (bez usuwania)

- Przewodnik: nowy rozdział „0. Streszczenie” (co to jest, 6 najważniejszych cech, liczby, „Jak sprawdzić w 15 minut”), moduły „Operacje AI w pracy analityka” i „Komunikat o zmianie”, obraz przy każdym ekranie, iteracja 18 i plan.
- Dokument główny: streszczenie stanu na oddanie, sekcja 4 (stan modułów 0.19.0), sekcja 9 (ryzyka stanu na oddanie), akapit o Bedrock i Vertex (uwaga 95).
- README: struktura repozytorium (9 skilli, HIPO, `docs/oddanie/`), skrót „dla prowadzącego”.
- `docs/oddanie/`: scenariusz demo, konspekt prezentacji, lista kontrolna, ten przegląd.
