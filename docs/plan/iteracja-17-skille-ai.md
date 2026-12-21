# Iteracja 17 — operacje AI w pracy analityka (propozycja zakresu)

**Stan:** przyjęta — Jakub 2026-12-21 22:52: wszystkie założenia Z17-1…Z17-11 i rekomendacje backlogu (sekcja 6) według rekomendacji. Kod — iteracja 17, dwa PR (+ trzeci, jeśli czas), po scaleniu poprawek z testu HIPO (Z17-9). **Data:** 2026-12-21. **Baza kodu:** `main` po poprawce 0.17.1 (PR 67).
**Wykonał:** Claude, model Opus 5.5. **Agenci pomocniczy:** nie używano (sam dokument planu, bez zmian w kodzie).
**Numery:** ADR-33 zarezerwowany (ostatni na `main`: ADR-32; otwartych PR brak), wpisy backlogu od 141.

Źródła planu: sekcja 11 dokumentu głównego (wiersze 17a i 17b), `docs/plan/iteracje-8-plus.md` (opis „Iteracja 14 — Skille analityczne projektu w aplikacji” i „Iteracja 15 — Tryb MCP”, po przesunięciach = 17a i 17b), Z15-10 (uwaga 132), Z16-11 (dawne „16” → 17, oddanie zostaje 18), backlog (`docs/iteracje.md`).

**Zasady, którymi kieruje się ten plan** (decyzje Jakuba z 2026-12-20 i 2026-12-21):

1. Nie dokładamy funkcji spoza planu, ale zaplanowanego rozwoju nie obcinamy. Wszystko, co niżej, było już w planie (wiersz 17a, uwagi 37, 88, 89, 92, 94, 132). Nowe pomysły trafiają do backlogu „po oddaniu”.
2. Projekt **HIPO** jest docelową przestrzenią na oddanie. Nagrania symulacji, scenariusze e2e, zrzuty i przewodnik dla nowych akcji opieramy na HIPO. KRED zostaje do testów, przykładów skilli (`examples/kredyt-gotowkowy/`) i symulacji.
3. **Najpierw skrypt, potem model** (ADR-15). Gdzie skrypt wystarcza, model nie jest wołany.
4. Darmowy Gemini ma ok. 20 zapytań dziennie dla modeli dużego i średniego (uwaga 97). Każda nowa akcja AI musi trafić do najtańszego modelu, który daje radę.
5. Jakub równolegle testuje aplikację na HIPO. **Jego uwagi mają pierwszeństwo przed tym planem** (Z17-9).

## 1. Gdzie jesteśmy dziś (stan kodu na `main`)

| Obszar | Dziś | Co zmienia iteracja 17 |
|---|---|---|
| Operacje AI | Cztery rodzaje (`ai_operation_kind`, enum w bazie): ekstrakcja ze źródła, ocena storki, kryteria, storka ze szkicu. Routing: duży / średni / mały model, dzienne limity, pamięć wyników (ADR-25, ADR-26) | Nowe rodzaje operacji w tym samym potoku (model → walidacja skryptem → propozycje). **Migracja**: nowe wartości enumu |
| „Do aktualizacji” | Baner w panelu storki pokazuje, co się zmieniło (różnica wersji celu), i przycisk „Potwierdzam aktualność” | Przycisk **„Dostosuj do zmiany (AI)”** (uwaga 88) |
| Propozycje z Jiry bez kroku | Słownik etykieta → krok przypisuje krok skryptem; reszta czeka w skrzynce na ręczny wybór (np. zgłoszenie 4 „Harmonogram spłat” w HIPO) | **„Zaproponuj kroki”**: najpierw skrypt podobieństwa, potem AI dla reszty (uwaga 132) |
| Kandydaci do biblioteki | Skrypt wykrywa powtarzające się warunki w kryteriach; okno „Dodaj element” trzeba wypełnić ręcznie | **„Zaproponuj treść (AI)”** w oknie tworzenia reguły z kandydata (uwaga 94) |
| Skille poza aplikacją | `ba-gap-discovery`, `ba-consistency-check` działają tylko w Claude Code; wyniki wzorcowe w `examples/kredyt-gotowkowy/wyniki/` | Luki i obszary Compliance jako **propozycje pytań** do storki; scenariusze testowe z kryteriów; spójność procesu (jeśli czas) |
| Ewaluacje skilli | Zestaw ocen tylko dla ekstrakcji (ADR-24, zestawy 01–09) | `schema.json`, wyniki oczekiwane i skrypt oceny dla `ba-gap-discovery`, `ba-story-quality`, `ba-consistency-check` (uwaga 92) |

## 2. Zakres — co dokładnie powstaje

Kolejność według wartości dla analityka i dla demo na HIPO. Linia cięcia jest po punkcie 6 (Z17-1).

| # | Akcja (etykieta w interfejsie) | Gdzie | Skrypt / model | Wynik | Uwaga |
|---|---|---|---|---|---|
| 1 | **Dostosuj do zmiany (AI)** | Baner „Do aktualizacji” w panelu storki | Model średni. Na wejściu: storka, różnica wersji zmienionej reguły lub pojęcia | Otwiera edycję storki z **propozycjami zmian kryteriów** (przyjmij / popraw / odrzuć, jak w ADR-25) albo z werdyktem „bez wpływu” i uzasadnieniem, które wpisuje się jako notatka do „Potwierdzam aktualność”. Nic nie zapisuje się samo | 88 |
| 2 | **Zaproponuj kroki** | Skrzynka propozycji, propozycje z integracji bez kroku | Najpierw skrypt: podobieństwo tytułu i opisu zgłoszenia do nazw kroków i storek w krokach. Model mały **tylko dla reszty, jedno zapytanie na całą paczkę** | Przy karcie „Proponowany krok: S7 Podpisanie umowy — dlaczego”; analityk zatwierdza jednym kliknięciem albo wybiera inny. Etykieta „AI” albo „skrypt” przy podpowiedzi | 132 |
| 3 | **Zaproponuj treść (AI)** | Okno „Dodaj element biblioteki” otwarte z kandydata | Model mały. Na wejściu: powtarzające się fragmenty kryteriów i storki, w których występują | Wypełnia tytuł i treść reguły (lub pojęcia) w formularzu; analityk poprawia i zapisuje jak dziś. Powiązania ze storkami zaznaczone jak dziś | 94 |
| 4 | **Zaproponuj pytania (AI)** — tryb „luki w wymaganiach” | Zakładka „Pytania” storki | Model średni, skill `ba-gap-discovery` z pakietem wiedzy dla kroku storki | Propozycje **pytań do tej storki** (rodzaj `new_question`, już istnieje) w skrzynce, z adresatem ze słownika, priorytetem i uzasadnieniem | 37, częściowo 87 |
| 5 | **Zaproponuj pytania (AI)** — tryb „obszary do potwierdzenia z Compliance/Prawnym” | Jak wyżej, drugi tryb tej samej akcji | Model średni, ten sam skill z listą obszarów (bez przesądzania treści przepisów) | Propozycje pytań adresowanych do Compliance / Prawnego | 37 |
| 6 | **Scenariusze testowe (AI)** | Panel storki, menu „Więcej” | Model mały | Raport Markdown (scenariusze pozytywne, negatywne, brzegowe z odwołaniem do kryterium) z „Kopiuj” i „Pobierz .md”. **Nie zmienia treści storki** (bez nowej wersji); wynik pamięta operacja AI | 37, 89 |
| — | *linia cięcia — poniżej „jeśli czas” (Z17-1)* | | | | |
| 7 | **Komunikat o zmianie** | Po zapisaniu zmiany reguły / pojęcia, w „Wpływie zmiany” | **Sam skrypt, bez modelu**: lista storek „Do aktualizacji”, ich właściciele i kroki z analizy wpływu w gotowym szablonie wiadomości | Tekst do skopiowania (np. do Teams lub maila). Bez wysyłki | 37 |
| 8 | **Sprawdź spójność procesu (AI)** | Ekran procesu (grupa „AI”) | Najpierw skrypt (podobne storki, rozbieżne wartości tych samych parametrów — już liczone), potem model duży dla konfliktów opisowych | Raport z kartami „możliwy duplikat / konflikt / luka na styku kroków” z linkami do storek. **Bez automatycznych propozycji** — konflikt rozstrzyga człowiek | 37 |
| 9 | Ewaluacje skilli | `backend/app/ai/` (CLI), CI | Skrypt oceny wzorem ADR-24 | `schema.json` wyników dla `ba-gap-discovery` i `ba-consistency-check`, oczekiwane wyniki dla `examples/kredyt-gotowkowy/`, test w CI na nagraniach (bez sieci) | 92 |

**Poza zakresem (backlog „po oddaniu”, bez zmian):** pakiet na warsztat (agenda), podział storki, reguły jakości zespołu, storka z odpowiedzi na pytanie w wersji AI, jedno zapytanie „oceń i uzupełnij” (89), pytania procesu bez storki (pakiet B, 126), tryb MCP (Z17-6).

## 3. Założenia do akceptacji

| Nr | Pytanie | Rekomendacja | Alternatywa |
|---|---|---|---|
| **Z17-1** | Ile robimy w iteracji 17? | **Punkty 1–6 i 9 jako must have** (dwa PR). Punkty 7 i 8 — trzeci PR, jeśli zostanie czas przed iteracją 18; jeśli nie, wpis do backlogu z decyzją przy oddaniu. Nic nie jest wykreślane z planu, tylko ustawione w kolejności | (B) wszystkie 9 punktów jako must have — dłuższa iteracja, mniej czasu na oddanie; (C) tylko 1–3 (uwagi 88, 94, 132) |
| **Z17-2** | Gdzie trafiają wyniki AI? | **Wyłącznie do istniejących miejsc decyzji:** propozycje do szkicu (ADR-25) dla 1, podpowiedź na karcie skrzynki dla 2, formularz dla 3, skrzynka propozycji (`new_question`) dla 4–5, raport bez zapisu w treści dla 6 i 8. Żadnego nowego rodzaju propozycji, żadnej nowej skrzynki | Nowy rodzaj propozycji „scenariusze testowe” zapisywany w storce (wymaga nowego pola i wersji — odrzucam, bo to nowa funkcja modelu danych) |
| **Z17-3** | Podpowiedź kroku (132): skrypt czy od razu AI? | **Najpierw skrypt** (podobieństwo do nazw kroków i storek kroku), AI tylko dla propozycji, którym skrypt nic nie dał, **jednym zapytaniem dla całej paczki**. Podpowiedź nigdy nie przypisuje kroku sama | AI dla każdej propozycji osobno (prościej, ale zjada limit: 10 zgłoszeń = 10 zapytań) |
| **Z17-4** | Który model dla której akcji? | **Mały:** kroki (2), treść reguły (3), scenariusze (6). **Średni:** dostosuj do zmiany (1), pytania (4–5). **Duży:** tylko spójność procesu (8), z ostrzeżeniem o limicie przed uruchomieniem. Wszystkie akcje liczą się do dziennych limitów i korzystają z pamięci wyników | Wszystko na średnim (prostsza konfiguracja, ale 20 zapytań dziennie na całe demo) |
| **Z17-5** | Pytania z luk (4–5): do storki czy do kroku? | **Do storki** — pytania w modelu są dziś przypięte do storki; pytania procesu bez storki to pakiet B (126, po oddaniu). Przy okazji zamyka to większość uwagi 87 („pytania do biznesu dla storki”) | Do kroku procesu — wymaga zmiany modelu (pakiet B), odrzucam przed oddaniem |
| **Z17-6** | Tryb MCP (wiersz 17b) | **Po oddaniu (backlog).** Od początku był „jeśli czas” (Z-1); na publicznym demo wymaga tokenów osobistych i osobnego modelu bezpieczeństwa; trudno go pokazać prowadzącym, a skrzynka propozycji i tak przyjmuje wyniki z każdego źródła | Iteracja 17b między 17 a 18, minimalny serwer tylko do odczytu + „dodaj propozycję” (ok. jeden PR), jeśli zostanie czas |
| **Z17-7** | Model danych | **Jedna migracja:** nowe wartości `ai_operation_kind` (np. `story_rule_update`, `step_suggest`, `library_draft`, `story_questions`, `story_test_scenarios`, opcjonalnie `process_consistency`), sprawdzona w górę i w dół. Bez nowych tabel i kolumn (tryb pytań, podpowiedź kroku i raporty mieszczą się w `payload`/`result` operacji i propozycji). Etykiety w `enums.py` i `labels.ts` | Osobna tabela raportów (niepotrzebna — operacja AI już przechowuje wynik) |
| **Z17-8** | ADR | **ADR-33 „Operacje AI w przepływie pracy analityka”**: zasady wspólne dla nowych akcji (wynik zawsze do istniejącego miejsca decyzji, skrypt przed modelem, przydział modelu, pamięć wyników, nagrania symulacji na HIPO). Uzupełnia ADR-25 i ADR-26, niczego nie zmienia | Bez ADR, opis w `docs/dev` (wtedy zasady rozproszone po kodzie) |
| **Z17-9** | Uwagi z Twojego testu HIPO | **Mają pierwszeństwo.** Jeśli przyjdą przed startem kodu, robimy je najpierw jako osobny PR poprawek (bez numeru iteracji, PATCH 0.17.x); jeśli zmieniają model uprawnień lub danych — najpierw krótki plan jak w iteracji 16. Ten plan może się wtedy przesunąć o jeden PR | Dopisać uwagi do PR iteracji 17 (większy PR, trudniejszy przegląd) |
| **Z17-10** | Demo i dane | **HIPO:** nagrania symulacji dla akcji 1–6 na danych HIPO (np. zmiana reguły R-H01 „Maksymalny LTV” → H-01 „Do aktualizacji” → „Dostosuj do zmiany”; zgłoszenie 4 „Harmonogram spłat” bez etykiety → „Zaproponuj kroki” → S7; pytania dla H-04 „Nieruchomości”). E2E i zrzuty w `docs/zrzuty/iteracja-17/` na HIPO. Ewaluacje (9) na istniejących przykładach KRED — bez przepisywania `examples/` | Przenieść też przykłady skilli na HIPO (duża zmiana dokumentu i wyników tuż przed oddaniem — odrzucam, zgodnie z Z16-10) |
| **Z17-11** | Numeracja i oddanie | Iteracja 17 = ten zakres, **18 = szlif i oddanie** (bez zmian). Twój przegląd aplikacji z poprawkami (decyzja z 2026-12-21: „po 15 lub 16”) trwa teraz na HIPO — wyniki według Z17-9 | — |

## 4. Podział pracy (po akceptacji)

1. **PR 1 — backend + API + testy** (gałąź od `main`): migracja enumu, operacje 1–6 w potoku AI (prompty jako tryby istniejących skilli `ba-story-assist`, `ba-gap-discovery`, nowy tryb kroków), skrypt podobieństwa kroków, walidacja wyników, przydział modeli, nagrania symulacji na HIPO, ewaluacje (9), ADR-33, `docs/dev/*`. Testy: każda akcja na symulacji, limit dzienny i pamięć wyników, skrypt kroków przed AI (brak zapytania, gdy skrypt dopasował wszystko), propozycje pytań widoczne tylko w projekcie storki (ADR-32), uprawnienia (kontrybutor nie uruchamia, czytelnik nie widzi przycisków).
2. **PR 2 — ekrany + e2e + zrzuty** (na gałęzi PR 1): przyciski i panele akcji 1–6, podpowiedź kroku na karcie skrzynki, formularz z „Zaproponuj treść”, raport scenariuszy, e2e `iteracja-17.spec.ts` na HIPO, zrzuty, przewodnik (`content.ts`: moduły M3/M5, scenariusz demo), `docs/iteracje.md`.
3. **PR 3 (jeśli czas, Z17-1)** — komunikat o zmianie (7) i spójność procesu (8).

Wersję (0.18.0) i CHANGELOG podbija osobny PR zamykający, po scaleniu PR 1 i 2.

## 5. Ryzyka

- **Limit darmowego Gemini.** Sześć nowych akcji konkuruje o te same ok. 20 zapytań dziennie w modelach średnim i dużym. Dlatego Z17-4 (mały model, gdzie się da), Z17-3 (jedno zapytanie na paczkę) i pamięć wyników. Przed demo przyda się Twój test z uwag 90 i 97.
- **Jakość podpowiedzi kroku w prawdziwej Jirze.** Zgłoszenia bez etykiet bywają krótkie; dlatego podpowiedź zawsze pokazuje uzasadnienie i nigdy nie przypisuje kroku sama.
- **Treści regulacyjne.** Tryb „obszary Compliance” formułuje pytania, nie odpowiedzi (zasada projektu); walidacja skryptowa odrzuca wynik, który przesądza treść przepisu (np. cytuje konkretny artykuł jako wymóg).
- **Rozmiar iteracji przed oddaniem.** Linia cięcia po punkcie 6 pozwala skończyć 17 w dwóch PR, nawet jeśli uwagi z testu HIPO zajmą część czasu.

## 6. Wszystkie otwarte wpisy backlogu (`docs/iteracje.md`, stan na `main` 0.17.1)

Wpisy, które nie są „zrobione”, oraz te, których status był nieaktualny. Otwartych PR nie ma (sprawdzone 2026-12-21), więc nie ma wpisów spoza `main`. Rekomendacje przyjęte przez Jakuba 2026-12-21; statusy w tabeli backlogu zmienione według tej kolumny.

| # | Wpis (skrót) | Stan dziś | Rekomendacja |
|---|---|---|---|
| 2 | Zewnętrzna baza PostgreSQL jako źródło danych | po oddaniu | bez zmian |
| 5 | Wdrożenie na infrastrukturze UE (OVH) | daleki backlog | bez zmian |
| 14 | Import: CSV/XLSX, BPMN (Jira i Confluence zrobione) | po oddaniu | bez zmian |
| 36 | AI Coach (tokeny i panel zużycia zrobione) | częściowo zrobiona | bez zmian (po oddaniu) |
| 37 | Nowe skille: pakiet na warsztat, AC → scenariusze, komunikat o zmianie, Compliance | zaplanowana (iteracja 16) | **iteracja 17**: scenariusze (6), Compliance (5), komunikat (7, jeśli czas); **pakiet na warsztat — po oddaniu** |
| 38 | Eksport do Obsidiana | po oddaniu | bez zmian |
| 69 | Długie transkrypty (okna) | po oddaniu | bez zmian |
| 70 | DOCX i PDF jako źródła | po oddaniu | bez zmian |
| 72 | Ocena ekstrakcji — pozostałe nagrania symulacji | częściowo zrobiona | bez zmian (sprawdzić w iteracji 18) |
| 73 | Odpowiedzi na pytania jako czwarty rodzaj propozycji | po oddaniu (z pakietem B) | bez zmian |
| 82 | Progi oceny ekstrakcji | nowa (Jakub, po teście zestawu 09) | zostaje dla Ciebie — wymaga testu na Gemini (razem z 90); jeśli nie zdążysz, **po oddaniu** |
| 83 | Porównanie wielu uruchomień i modeli (reszta) | częściowo zrobiona | bez zmian (po oddaniu) |
| 84 | Eksport ocen z aplikacji | po oddaniu | bez zmian |
| 87 | Pytania do biznesu dla storki z kryterium-założenia | po oddaniu | **iteracja 17 — w większości** przez „Zaproponuj pytania (AI)” (Z17-5); „jednym kliknięciem z kryterium” zostaje po oddaniu |
| 88 | Poprawka storki po zmianie reguły (AI) | zaplanowana (iteracja 16) | **iteracja 17** (punkt 1) |
| 89 | Podział storki, scenariusze testowe, reguły jakości zespołu… | scenariusze — iteracja 16, reszta po oddaniu | **scenariusze — iteracja 17** (punkt 6), reszta po oddaniu |
| 90 | Ręczny test na prawdziwym Gemini i faktyczny limit | nowa (Jakub) | przed oddaniem, **najlepiej po PR 2 iteracji 17** (sprawdzisz też nowe akcje) |
| 92 | Ewaluacje skilli gap/quality/consistency | zaplanowana (iteracja 16) | **iteracja 17** (punkt 9) |
| 94 | „Zaproponuj regułę (AI)” | zaplanowana (iteracja 16) | **iteracja 17** (punkt 3) |
| 95 | Opis adapterów Bedrock i Vertex | iteracja 18 | bez zmian |
| 96 | Porównanie Flash i Flash-Lite (Jakub, z kluczem) | nowa (Jakub) | przed oddaniem; wynik do przewodnika w iteracji 18 |
| 97 | Zmienne Rendera dla routingu modeli (Jakub) | nowa (Jakub) | przed oddaniem — **warunek sensownego demo nowych akcji** (Z17-4) |
| 99 | Zapasowy dostawca AI na demo (Mistral) | backlog | bez zmian — Twoja decyzja przed oddaniem |
| 126 | Pakiet B: „powiąż z istniejącym”, pytania procesu bez storki | po oddaniu | bez zmian |
| 127 | Pakiet C: trzy wywołania modelu | po oddaniu | bez zmian |
| 132 | „Zaproponuj kroki (AI)” dla propozycji z Jiry (I-8) | zaplanowana (iteracja 16) | **iteracja 17** (punkt 2, Z17-3) |
| — | Tryb MCP (wiersz 17b planu, bez numeru w backlogu) | planowany (jeśli czas) | **po oddaniu** (Z17-6); nowy wpis 142 |
| 141 | Plan iteracji 17 (ten dokument) | nowa | do decyzji (Z17-1…Z17-11) |

**Poprawione w tym PR, bo stan w tabeli był nieaktualny (fakty, nie decyzje):** 135–139 → zrobione (iteracja 16, PR 64–65, 0.17.0); wiersz 16 w sekcji 11 dokumentu głównego → „gotowe (0.17.0)”. Numery 98, 100–121, 123–124 i 128–129 nie mają wierszy w tabeli: 100–121 opisują przeglądy w `docs/przeglady/` (0.11.0 i 0.12.0, wszystkie zrobione), a 98, 123–124 i 128–129 zostały zajęte przez PR 40 i 45 albo pominięte przy przenumerowaniu — nie kryją się za nimi otwarte sprawy.

**Wpisy dla Ciebie przed oddaniem:** 82, 90, 96, 97 i decyzja w sprawie 99. Wszystkie wymagają Twojego klucza albo panelu Rendera; najwygodniej zrobić je razem, po iteracji 17.
