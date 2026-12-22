# Iteracja 18 — szlif i oddanie (propozycja zakresu)

**Stan:** propozycja przygotowana w nocy 2026-12-21/22 na prośbę Jakuba („przygotuj plan i kod do następnej iteracji tak, żeby na jutro było gotowe”). **Jakub przyjął założenia Z18-1…Z18-9 i rekomendacje backlogu (2026-12-22), z jedną zmianą: Z18-3 — pokaz na HIPO na prawdziwych danych (Gemini, Jira, Confluence), symulacja tylko na KRED.** Tego samego dnia przyjął zestaw zasilenia projektu HIPO (`docs/demo/hipo-dane-demo.md`, część 2, PR 76). Kod iteracji 18 (PR 75, 77, 78) nie wymaga zmian; scenariusz demo, lista kontrolna, prezentacja i przewodnik dostosujemy do Z18-3 po scaleniu tych PR. Test e2e scenariusza oddania zostaje na symulacji (CI nie łączy się z Gemini ani Atlassian) — sprawdza przepływ, a nie pokaz.
**Data:** 2026-12-22. **Baza kodu:** `main` po iteracji 17 (PR 71, 72; zamknięcie 0.18.0 — PR 73).
**Wykonał:** Claude, model Opus 5.5. **Agenci pomocniczy:** nie używano (sam dokument planu).
**Numery:** bez nowego ADR (iteracja nie zmienia architektury; jeśli będzie potrzebny — ADR-34, ostatni na `main`: ADR-33, otwarte PR 72 i 73 nie dodają ADR). Wpisy backlogu od 143.

Źródła planu: sekcja 11 dokumentu głównego (wiersz 18 „Szlif i oddanie”: dokument do oddania, prezentacja, scenariusz demo „od transkryptu przez asystenta storki do Jiry”, poprawki z backlogu, opis adapterów Bedrock i Vertex — uwaga 95), plan iteracji 17 (punkty „jeśli czas”: 7 komunikat o zmianie, 8 spójność procesu), backlog (`docs/iteracje.md`).

**Zasady** (decyzje Jakuba z 2026-12-20 i 2026-12-21): nie dokładamy funkcji spoza planu; HIPO jest przestrzenią na oddanie; najpierw skrypt, potem model; **przegląd aplikacji Jakub robi po iteracji 18** — jego uwagi idą jako poprawki 0.19.x przed oddaniem.

## 1. Gdzie jesteśmy

| Obszar | Stan po iteracji 17 (0.18.0) | Co zmienia iteracja 18 |
|---|---|---|
| Funkcje | Moduły M0–M6, M8, M9 działają; M7 (eksport) i M10 (AI Coach) poza zakresem; M4 (spójność) częściowo | Jedna mała funkcja z planu 17 (komunikat o zmianie, sam skrypt) i szlif istniejących |
| Demo | KRED — symulacja z przetworzonymi transkryptami; HIPO — storki, pytania, zgłoszenia z Jiry, **bez transkryptu** | Transkrypt warsztatu HIPO w danych, scenariusz demo „transkrypt → propozycje → asystent storki → Jira” w całości na HIPO |
| Dokument do oddania | `docs/analyst-workbench.md` aktualizowany po każdej iteracji, ale streszczenie, sekcja 4 i ryzyka opisują stan z planu | Odświeżone streszczenie, stan modułów, ryzyka, akapit o Bedrock i Vertex (uwaga 95), sekcja 11 jako historia |
| Prezentacja | Brak | Konspekt prezentacji (Markdown, ze zrzutami) |
| Przygotowanie Jakuba | Uwagi 90, 96, 97 (test na prawdziwym Gemini, porównanie modeli, ustawienia Rendera) czekają | Lista kontrolna „przed oddaniem” z krokami |

## 2. Zakres

| # | Co | Gdzie | Skrypt / model | PR |
|---|---|---|---|---|
| 1 | **Komunikat o zmianie** (uwaga 37, punkt 7 planu 17): po zmianie reguły lub pojęcia gotowy tekst do skopiowania — co się zmieniło (wersja, różnica tytułu), które storki są „Do aktualizacji”, ich właściciele i kroki | Panel elementu → „Wpływ zmiany” | **Sam skrypt**, bez modelu, bez wysyłki | PR B |
| 2 | **Transkrypt warsztatu HIPO** (fikcyjny, wycena nieruchomości i LTV) w bazie transkryptów i w symulacji Teams; nagranie wyniku skilla `ba-transcript-extract` (jak 01 i 05), żeby demo dawało stabilne propozycje z cytatami | `examples/kredyt-hipoteczny/transkrypty/`, `backend/app/integrations/mock_data/teams/`, `backend/app/ai/recordings/` | Nagranie przygotowane skillem poza aplikacją (Claude) | PR B |
| 3 | **Scenariusz demo jako test e2e** na HIPO: import transkryptu z Teams → ekstrakcja → decyzje w skrzynce → storka w kreatorze z pomocą AI → wysyłka do Jiry (symulacja) → zmiana reguły → „Dostosuj do zmiany” → komunikat o zmianie. Zrzuty do dokumentu i prezentacji | `frontend/e2e/scenariusz-oddania.spec.ts`, `docs/zrzuty/oddanie/` | — | PR B |
| 4 | **Szlif drobny**: „Pobierz .md” przy scenariuszach testowych (obiecane w planie 17, zrobione tylko „Kopiuj”) | Kreator storki | — | PR B |
| 5 | **Dokument do oddania**: streszczenie, sekcja 4 (stan modułów), 9 (ryzyka i ograniczenia), akapit o Bedrock i Vertex (uwaga 95), sekcja 11 jako historia iteracji; README | `docs/analyst-workbench.md`, `README.md` | — | PR C |
| 6 | **Scenariusz demo dla prowadzącego** (10–15 minut, krok po kroku, co kliknąć i co powiedzieć) i **konspekt prezentacji** (slajdy w Markdown ze zrzutami) | `docs/oddanie/scenariusz-demo.md`, `docs/oddanie/prezentacja.md` | — | PR C |
| 7 | **Lista kontrolna przed oddaniem** dla Jakuba (uwagi 82, 90, 96, 97): ustawienia Rendera, test każdej akcji AI na prawdziwym Gemini, porównanie modeli, progi oceny | `docs/oddanie/lista-kontrolna.md` | — | PR C |
| 8 | Przewodnik w aplikacji: iteracja 18, plan, stan modułów | `frontend/src/guide/content.ts` | — | PR C |
| — | *linia cięcia* | | | |
| 9 | Sprawdź spójność procesu (AI) — punkt 8 planu 17 | — | model duży | **po oddaniu** (Z18-2) |

**Poza zakresem:** tryb MCP (142), pakiety B i C jakości ekstrakcji (126, 127), DOCX/PDF (70), długie transkrypty (69), eksport (M7), AI Coach (M10), zapasowy dostawca w demo (99).

## 3. Założenia (przyjęte przez Jakuba 2026-12-22)

| # | Temat | Rekomendacja (przyjęta) | Alternatywa |
|---|---|---|---|
| **Z18-1** | Zakres | Iteracja 18 = szlif i oddanie; jedyna „nowa” funkcja to komunikat o zmianie (punkt 7 planu 17, sam skrypt, mały) | Bez komunikatu — czysty szlif |
| **Z18-2** | Spójność procesu (AI) | **Po oddaniu.** Wymaga dużego modelu (limit ~20 zapytań dziennie na darmowym Gemini), a M4 ma już kandydatów do biblioteki i ocenę skilla skryptem | Zrobić w iteracji 18 jako trzeci PR (raport bez propozycji) |
| **Z18-3** | Demo | **Zmiana Jakuba (2026-12-22):** pokaz na oddanie idzie na **HIPO na prawdziwych danych** — prawdziwy Gemini oraz prawdziwa Jira i Confluence HIPO; żadnych prac w symulacji na HIPO. Symulacja zostaje tylko na KRED („dla zabawy”). Uwaga: dostawca AI jest ustawieniem całej aplikacji (`AWB_AI_PROVIDER` na Renderze), więc przy Gemini także KRED korzysta z prawdziwego modelu — tryb symulacji per projekt dotyczy tylko integracji Jira i Confluence (ADR-31). Scenariusz demo musi zmieścić się w dziennych limitach zapytań Gemini | (pierwotna rekomendacja) cały scenariusz na HIPO w symulacji, prawdziwe systemy jako opcja |
| **Z18-4** | Transkrypt HIPO | Nowy fikcyjny warsztat „wycena nieruchomości i LTV” (VTT, ~10 minut, 3–4 osoby), spójny z regułami R-H01 i storkami H-01…H-07, z nagraniem wyniku skilla (stabilne cytaty) | Użyć transkryptu KRED w HIPO (niespójna domena) |
| **Z18-5** | Prezentacja | Konspekt w Markdown w repozytorium (`docs/oddanie/prezentacja.md`) ze zrzutami; slajdy Jakub składa sam albo na prośbę jako osobne zadanie | Slajdy jako plik PowerPoint w repozytorium |
| **Z18-6** | Wersja | Zamknięcie iteracji 18 = **0.19.0**; uwagi z przeglądu Jakuba = 0.19.x; **1.0.0** zostaje dla pierwszej wersji produkcyjnej (zasada z CHANGELOG) | 1.0.0 przy oddaniu |
| **Z18-7** | ADR | Bez nowego ADR; akapit o Bedrock i Vertex jako uzupełnienie ADR-19 (wymienny dostawca), nie osobna decyzja | ADR-34 „Dostawcy chmurowi” |
| **Z18-8** | Podział PR | Cztery PR: A — ten plan (docs), B — kod (komunikat, transkrypt HIPO, e2e scenariusza, „Pobierz .md”), C — dokumenty do oddania i przewodnik, D — zamknięcie 0.19.0. Bez migracji bazy | B i C razem |
| **Z18-9** | Przegląd Jakuba | Po scaleniu iteracji 18 Jakub robi przegląd aplikacji na HIPO; uwagi zapisujemy w `docs/iteracje.md` i robimy jako 0.19.x przed oddaniem | — |

## 4. Kolejność scalania (gdy Jakub zaakceptuje)

1. PR 72 (ekrany iteracji 17) → PR 73 (zamknięcie 0.18.0).
2. PR A (ten plan, tylko docs) — można w dowolnym momencie.
3. PR B (kod iteracji 18) → PR C (dokumenty do oddania) → PR D (zamknięcie 0.19.0). Każdy kolejny jest zbudowany na gałęzi poprzedniego.

## 5. Ryzyka

- Nagranie wyniku skilla dla nowego transkryptu przygotowuje Claude „jako skill”, poza aplikacją — jak dla 01, 05 i 07–09. Cytaty muszą być dosłowne (sprawdza walidacja w aplikacji i test).
- Prezentacja i scenariusz mówią o stanie 0.19.0 — uwagi z przeglądu mogą zmienić zrzuty; odświeżenie zrzutów to jedno uruchomienie e2e z `AWB_SCREENSHOTS`.
- Prawdziwe AI w demo zależy od ustawień Rendera i dziennego limitu (uwaga 97). Po zmianie Z18-3 symulacja nie jest planem B dla HIPO: planem B jest próba generalna dzień wcześniej i zapas limitu (pamięć wyników zwraca zapisany wynik bez zapytania).

## 6. Otwarty backlog — rekomendacje (przyjęte 2026-12-22)

| Nr | Wpis (skrót) | Rekomendacja |
|---|---|---|
| 2 | Zewnętrzna baza PostgreSQL jako źródło | po oddaniu (bez zmian) |
| 5 | Wdrożenie na infrastrukturze europejskiej (OVH) | daleki backlog (bez zmian) |
| 14 | Import CSV/XLSX, BPMN | po oddaniu (bez zmian) |
| 37 | Agenci i nowe skille | komunikat o zmianie — iteracja 18 (Z18-1); spójność procesu — po oddaniu (Z18-2); pakiet na warsztat — po oddaniu; po iteracji 18 zamknąć |
| 38 | Obsidian | po oddaniu (bez zmian) |
| 69 | Długie transkrypty | po oddaniu (bez zmian) |
| 70 | DOCX i PDF | po oddaniu (bez zmian) |
| 72 | Ocena ekstrakcji dla pozostałych nagrań | zamknąć jako zrobione częściowo (ADR-24, zestawy 07–09); reszta po oddaniu |
| 73 | Odpowiedzi na pytania jako propozycje | po oddaniu (bez zmian) |
| 82 | Progi oceny | Jakub przed oddaniem — lista kontrolna (punkt 7), razem z progami oceny skilli z iteracji 17 |
| 84 | Eksport ocen | po oddaniu (bez zmian) |
| 87 | Pytania „jednym kliknięciem z kryterium” | resztka po oddaniu; wpis zamknąć |
| 89 | Podział storki, reguły zespołu… | resztka po oddaniu; wpis zamknąć |
| 90 | Ręczny test na prawdziwym Gemini | Jakub przed oddaniem — lista kontrolna (punkt 7); teraz także 5 akcji z iteracji 17 |
| 95 | Bedrock i Vertex | iteracja 18 — akapit w dokumencie (punkt 5) |
| 96 | Porównanie Flash i Flash-Lite | Jakub przed oddaniem — lista kontrolna |
| 97 | Ustawienia Rendera dla routingu | Jakub przed oddaniem — lista kontrolna (warunek demo z prawdziwym AI) |
| 99 | Zapasowy dostawca (Mistral) | po oddaniu |
| 126, 127 | Pakiety B i C jakości ekstrakcji | po oddaniu (bez zmian) |
| 133 | Plan iteracji 15 | zamknąć — zrobione (0.16.0) |
| 141 | Plan iteracji 17 | zamknąć — zrobione (0.18.0) |
| 142 | Tryb MCP | po oddaniu (bez zmian) |
| 143 | *nowy:* plan iteracji 18 (ten dokument) | przyjąć po potwierdzeniu Jakuba |
