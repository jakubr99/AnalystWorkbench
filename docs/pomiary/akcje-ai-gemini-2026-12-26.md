# Akcje AI na prawdziwym Gemini i progi oceny ekstrakcji (2026-12-26)

Uwagi backlogu 90, 96 i 82 (`docs/iteracje.md`). Dane fikcyjne, klucz tylko w ustawieniach sesji (nie w repozytorium).

## 1. Jedna akcja każdego rodzaju (uwaga 90)

Pięć akcji sprawdziła próba ćwiczeń na Renderze (2026-12-26, `docs/iteracje.md`). Pozostałe pięć uruchomiono na **lokalnej kopii** danych przykładowych HIPO (`AWB_INTEGRATIONS_MODE=off`, ten sam klucz i te same modele co na Renderze), żeby nie zostawić propozycji w HIPO na Renderze, który ma zostać w stanie startowym dla prowadzącego.

| Akcja | Gdzie | Model (poziom) | Wynik | Czas | Uwagi |
|---|---|---|---|---|---|
| Ekstrakcja ze źródła | Render | gemini-3.8-flash (duży) | działa | 39 s | wierna źródłu |
| Dostosuj do zmiany | Render | gemini-3.6-flash (średni) | działa | 53 s | wierna zmianie R-H01 |
| Scenariusze testowe | Render | gemini-3.5-flash-lite (mały) | działa | — | aplikacja ponowiła próbę raz |
| Storka ze szkicu | Render | gemini-3.5-flash-lite (mały) | działa | — | nietrafiony tytuł, dlatego ćwiczenie każe czytać propozycje |
| Treść reguły z kandydata | Render | gemini-3.5-flash-lite (mały) | działa | — | — |
| Oceń storkę (H-04) | lokalnie | gemini-3.6-flash (średni) | działa | 108 s | wynik 62 („Wymaga pracy”), trafne uwagi: nietestowalny format księgi wieczystej (Q04), brak scenariusza negatywnego, 2 propozycje do szkicu z `[DO USTALENIA]` zamiast zmyślonego wzorca |
| Uzupełnij kryteria (H-03) | lokalnie | gemini-3.6-flash (średni) | działa | 24 s | 4 kryteria w formie „Gdy…, wtedy…”; niedostępność BIK jako `[DO USTALENIA]` |
| Zaproponuj pytania (H-02) | lokalnie | gemini-3.6-flash (średni) | działa | 21 s | 5 pytań o zaproszenie współwnioskodawcy, odmowę, dane i edycję; adresaci sensowni |
| Obszary do potwierdzenia (H-05) | lokalnie | gemini-3.6-flash (średni) | działa | 33 s | 4 pytania do Compliance/Prawnego (podstawy zgód, przechowywanie dowodów, obowiązki informacyjne, PEP/AML) — jako pytania, bez przesądzania przepisów |
| Zaproponuj kroki | lokalnie | gemini-3.5-flash-lite (mały) | działa | 1 s | HIPO-4 dopasował skrypt (bez modelu), HIPO-5 (raport dla zarządu) model słusznie zostawił bez kroku |

Nic nie zawiodło. Drobne spostrzeżenia:

- **Pierwsze zapytanie do średniego modelu trwało 108 s.** Na Renderze `AWB_AI_TIMEOUT_S` powinno zostać na 300 (domyślne 180 s jest blisko granicy).
- Mały model w „Zaproponuj kroki” pisze uzasadnienie bez polskich znaków („Zgloszenie… zadnego kroku”). Treść jest poprawna; poprawka skilla niepotrzebna przed oddaniem.
- Zużycie: 5 zapytań (4 średni, 1 mały).

Do sprawdzenia przez Jakuba (nie widać tego z aplikacji): faktyczne dzienne limity klucza w AI Studio i porównanie z `AWB_AI_DAILY_REQUEST_LIMITS` (zakładamy 20/20/500).

## 2. Porównanie modeli (uwaga 96)

Raport: [`porownanie-modeli.md`](porownanie-modeli.md) — gemini-3.8-flash (duży) i gemini-3.5-flash-lite (mały), zestaw 07–09 i ocena storek A-01…C-02.

| | 3.8-flash | 3.5-flash-lite |
|---|---|---|
| Trafność ekstrakcji (średnio) | **88%** (84 / 86 / 95) | 75% (67 / 86 / 70) |
| Wymyślone wymagania | 1 (transkrypt 07) | 0 |
| Trafne decyzje | 29/33 | 24/33 |
| Ograniczenia zakresu | 10/14 | 7/14 |
| Ocena storek: trafne kody / pełność | 58% / 92% | 54% / 77% |
| Czas, zapytania | 750 s, 14 (2 ponowienia po 503) | 61 s, 13 |

Wnioski:

- **Routing zostaje, jak jest:** ekstrakcja na dużym modelu. Flash-Lite pomija wymagane elementy (4/13 w transkrypcie 09) i decyzje (8/14 w 07), więc nie nadaje się do ekstrakcji; do szkiców, scenariuszy i kroków wystarcza.
- Duży model w ocenie storek znajduje prawie wszystkie problemy wskazane przez eksperta (pełność 92%), ale dorzuca nadmiarowe kody (zwłaszcza Q04 i Q12), przez co wynik wychodzi surowszy niż ocena ekspercka (C-02: 54 zamiast 92). Dlatego ocenę liczy skrypt z kodów, a analityk widzi każdą uwagę z cytatem.
- Słabe miejsce obu modeli: ograniczenie z transkryptu 08 („autoryzacja w aplikacji poza MVP”) nie zostało zapisane (0/1).
- Jeden przebieg to próbka — modele odpowiadają niepowtarzalnie. Skrypt nie zapisuje surowego wyniku, więc treści wymyślonego wymagania z 07 nie da się tu przytoczyć bez ponownego zapytania.

## 3. Progi oceny ekstrakcji (uwaga 82) — przyjęte

**Status:** przyjęte przez Jakuba 2026-12-26 („Zgadzam się”), w wersji poniżej.

Progi to **kryterium w dokumentacji**, bez blokady w kodzie przed oddaniem. Stosujemy je przy zmianie modelu dużego poziomu albo skilla `ba-transcript-extract`: uruchom `app.ai.compare` na zestawie 07–09 i przyjmij zmianę tylko wtedy, gdy spełnia wszystkie progi.

| Miara (zestaw 07–09) | Próg | 3.8-flash dziś | 3.5-flash-lite dziś |
|---|---|---|---|
| Trafność ekstrakcji, średnio | ≥ 85% | 88% ✓ | 75% ✗ |
| Trafność w każdym transkrypcie | ≥ 80% | min. 84% ✓ | min. 67% ✗ |
| Trafne decyzje (status ustalenia) | ≥ 85% | 88% ✓ | 73% ✗ |
| Wymyślone wymagania, na cały zestaw | ≤ 1, a każde przejrzane ręcznie | 1 ✓ | 0 ✓ |

Dlaczego tak:

- Progi ustawione tak, by **obecny model produkcyjny przechodził z niewielkim zapasem**, a model wyraźnie słabszy odpadał. Wyżej (np. 90%) odrzucilibyśmy model, który dziś daje dobre wyniki na HIPO.
- **Wymyślone wymagania** to najgroźniejszy błąd (treść bez pokrycia w rozmowie). Cel to 0; próg 1 zostawia margines na niepowtarzalność modelu, ale wymaga przejrzenia przypadku. Gdyby dwa kolejne przebiegi dały ≥ 1, zaostrzamy skill, a nie próg.
- Bez osobnego progu dla ograniczeń i duplikatów: są w trafności ogólnej, a pojedyncze sprawdzenia (np. 0/1 w 08) za bardzo zależą od jednego zdania.
- Ocena storek bez progu — to pomocnicza informacja dla analityka, a wynik liczy skrypt.
