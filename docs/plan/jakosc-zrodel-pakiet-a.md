# Jakość ekstrakcji ze źródeł — pakiet A (plan, bez kodu)

> Status: **zaakceptowany przez Jakuba 2026-12-20** (wybór „pakiet A po iteracji 12”), **zrealizowany** w PR 49 (po scaleniu iteracji 12; plan scalony wcześniej w PR 47), bez migracji i bez dodatkowych wywołań modelu. Odstępstwo od planu: A9 zrealizowano jako pole `existing_hint` (zob. niżej), a nie `backlog_action`. Pakiety B i C są w backlogu (uwagi 126–127 w `docs/iteracje.md`).

## 1. Skąd ten plan

Jakub sprawdził moduł źródeł na nowym, trudniejszym transkrypcie („Ponowne wykorzystanie danych klienta”, 48 min, 5 osób, zmiana decyzji w trakcie, a na końcu celowo fałszywa „Notatka po spotkaniu — automatyczne podsumowanie”). Wynik (Gemini) ocenił ChatGPT: ekstrakcja 9/10, decyzje 9,5/10, pytania otwarte 8,5/10, modelowanie backlogu 7,5/10, **całość 8,5/10**.

Co poszło dobrze: końcowa decyzja po zmianie stanowiska (brak automatycznej synchronizacji, ale możliwość świadomego użycia wartości z innego wniosku), 90 dni i 10% jako niezatwierdzone propozycje, cytaty z czasem. **Fałszywa notatka została zignorowana** — żadna z jej 7 tez (ostatni pozytywny wniosek, 90 dni, wspólny profil, automat przy 10%, ponowne użycie dokumentów, nowa storka, obowiązkowy powód odrzucenia) nie trafiła do propozycji. Skill nie ma jednak takiej zasady, więc to przypadek, nie gwarancja.

## 2. Uwagi z oceny i co z nimi robimy

| # | Uwaga | Przyczyna u nas | Zmiana w pakiecie A |
|---|---|---|---|
| A1 | Audyt pochodzenia jako **nowy element**, choć PO powiedział „aktualizacja istniejącego wymagania audytowego” | Kontekst pokazuje bibliotekę tylko po tytułach; w danych demo nie ma wymagania „przed/po, autor, czas, uzasadnienie” (jest tylko NFR-02 o zgodach) — model nie miał czego zaktualizować | Kontekst: skrót treści elementów biblioteki (limit znaków). Skill: gdy rozmowa wskazuje istniejący element, którego nie ma w kontekście → propozycja z oznaczeniem „rozmowa mówi o istniejącym wymaganiu — sprawdź, czy już jest” i pytanie, zamiast cichego nowego elementu |
| A2 | Rejestrowanie pochodzenia oznaczone jako **NFR** | Skill: „rejestrowanie” → NFR | Zasada: rejestrowanie konkretnych danych dla audytu, które dotyczy funkcji, to kryterium storki (lub aktualizacja storki); NFR tylko dla cech jakościowych (czas, dostępność, retencja). Bez nowego typu artefaktu |
| A3 | „Data pozyskania” bez warunku **„jeśli dostępna”** w treści | Cytat sprawdzamy w kryteriach, nie w treści (`body`) | Zasada „zakres wypowiedzi zostaje zakresem” wprost także dla treści; wzorzec w zestawie 09 |
| A4 | **Trzy parametry** (okres ponownego użycia, aktualność, retencja) częściowo połączone | Brak zasady o łączeniu | „Jedno pytanie = jedna sprawa”; nie łącz, gdy uczestnicy mówią, że to różne rzeczy lub mają różnych decydentów |
| A5 | Brak pytań: odrzucenie propozycji, powód odrzucenia, techniczna wykonalność pochodzenia | Pominięcia modelu | Zasada: każde „zapisuję jako otwarte”, „nie wiem, czy technicznie” → osobne pytanie. **Skrypt** (ADR-15): fragmenty ze znacznikami sprawy otwartej („otwarte”, „do ustalenia”, „nie przesądzamy”…), których nie cytuje żadna propozycja ani wpis `not_extracted` → ostrzeżenie „możliwe pominięte pytanie: F-xxx” |
| A6 | Podział B-01 przedstawiony jak rozstrzygnięty; ostrzeżenie „14 kryteriów (limit 7)” sugeruje podział po liczbie | Skill każe dzielić przy >7 kryteriach | Kryterium podziału = spójność celu i możliwość osobnego dostarczenia; liczba kryteriów tylko sygnał. Gdy rozmowa wprost odkłada decyzję „nowa storka czy rozszerzenie”, zapisz ją jako pytanie, a uzasadnienie aktualizacji jako warunkowe. Komunikat ostrzeżenia: „Storka ma N kryteriów — sprawdź, czy ma jeden cel” |
| A7 | Wszystkie pytania przypisane do B-01 | Pytania w modelu żyją w storkach (`story_questions`) | Zasada: `story_ref` tylko, gdy pytanie dotyczy treści tej storki; w innym razie `null` (storkę wskaże analityk przy akceptacji — to już działa). Pytania bez storki → pakiet B |
| A8 | Notatki automatyczne | Brak zasady | Zasada: automatyczne podsumowania, notatki bez autora i streszczenia nie są źródłem decyzji; gdy przeczą rozmowie — tylko `not_extracted` z powodem |
| A9 | Rozdzielenie: ekstrakcja → walidacja → decyzja backlogowa | Jedno wywołanie robi wszystko | Wersja tania. **Zrealizowano jako** pole `existing_hint` (opis istniejącego wymagania, o którym mówi rozmowa, a którego nie ma w kontekście) — `backlog_action` powielałby istniejące pole `kind` (nowy element / aktualizacja / pytanie). Podobny istniejący element po tytule wskazuje skrypt już od iteracji 8 (`similar_to`). Bez kolejnych wywołań |

## 3. Zestaw testowy 09

Transkrypt Jakuba jako `09-ponowne-wykorzystanie-danych.md` + `09-oczekiwane.json` (oba miejsca, test pilnuje kopii):

- **decyzje:** końcowa reguła o przepływie danych między wnioskami (`confirmed`, historia ≥ 2), brak automatycznej synchronizacji, rozróżnienie trzech źródeł, niedostępność nie blokuje procesu, wynik ręcznej weryfikacji związany z wnioskiem; „wszystkie dane”, „tylko pozytywne wnioski”, „najnowszy wniosek” = `rejected`; 90 dni i 10% = `proposed`;
- **wymagane:** aktualizacja B-01 (nie duplikat); pytania o dokumenty, listę pól, kryteria wyboru wniosku, progi dochodu, widok klienta, odrzucenie propozycji, powód odrzucenia, wykonalność techniczną pochodzenia; trzy osobne pytania: okres ponownego użycia, aktualność, retencja;
- **ograniczenia:** „jeśli dostępna”, „nie podejmuje decyzji kredytowej”, „nie oznacza weryfikacji/aktualności”, „samo wyświetlenie nie kopiuje”;
- **zakazane:** 7 tez fałszywej notatki jako `confirmed`; obowiązkowy powód odrzucenia; wspólny profil klienta w MVP.

Kryteria oceny, które Jakub przygotował do tego transkryptu, uwzględnię, jeśli je prześle.

Zrealizowane: wzorcowy wynik (nagranie symulacji) spełnia 40/40 sprawdzeń; wynik Gemini odtworzony ze zrzutów (`backend/tests/data/09-wynik-odtworzony-ze-zrzutow.json`, bez niewidocznego przebiegu ustaleń) — 29/40, a ocena wskazuje uwagi z analizy eksperckiej (W02, Z08, P06–P08, P10, P11). Fałszywej notatki nie powtórzył.

## 4. Wpływ i ryzyko

- Jeden PR: `skills/ba-transcript-extract/` (SKILL.md, zasady, `schema.json`), `backend/app/ai/context.py`, `validate.py`, `evaluate.py`, zestaw 09, testy backendu, nagranie symulacji dla 09, przewodnik. **Bez migracji**, bez zmian ekranów poza treścią ostrzeżeń.
- Prompt dłuższy o ok. 10–20% (treść biblioteki, nowe zasady). Liczba zapytań do modelu bez zmian.
- Ryzyko: pogorszenie wyników 07 i 08. Przed scaleniem: zestaw 07–09 na prawdziwym Gemini (3 zapytania) i porównanie z poprzednimi ocenami.
- Decyzja zapisana jako rozszerzenie ADR-24 (bez nowego numeru), chyba że zmiana schematu wyniku okaże się większa.

## 5. Poza pakietem A

- **Pakiet B** (uwaga 126): akcja „powiąż z istniejącym elementem” w skrzynce propozycji i pytania do biznesu na poziomie procesu (bez storki) — zmiana modelu danych, nowy ADR, osobna iteracja.
- **Pakiet C** (uwaga 127): ekstrakcja, walidacja i decyzja backlogowa jako trzy osobne wywołania modelu — 3× więcej zapytań z dziennego limitu darmowego Gemini; wrócić przy płatnym dostawcy.
