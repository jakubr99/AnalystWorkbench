# Iteracja 10 — zakres: pomoc AI w edytorze storki (Asystent storki II)

> Status: **propozycja do akceptacji Jakuba** (2026-12-16), bez kodu. Przygotowana pod nieobecność Jakuba, dlatego każda decyzja, która zmienia zakres lub sposób działania, jest zapisana jako założenie **Z10-n** (sekcja 10) z rekomendacją. Kod powstaje dopiero po akceptacji.
>
> Plan całości: [`iteracje-8-plus.md`](iteracje-8-plus.md) (sekcja „Iteracja 10”, katalog funkcji). Ten dokument zawęża tamten opis do tego, co realnie da się zrobić i pokazać przy **darmowym Gemini z limitem około 20 zapytań dziennie**.

## 1. Cel i scenariusz demo

Analityk pisze storkę w kreatorze z iteracji 9 (osobna strona, panel podpowiedzi po prawej). Tam, gdzie skrypt już nie wystarcza, bo potrzebny jest język albo ocena, klika jeden z przycisków AI. Dostaje **propozycję zmiany** w postaci różnic „było → jest”. Każdy punkt może przyjąć, poprawić albo odrzucić (ADR-02). Nic nie trafia do treści storki bez jego kliknięcia.

**Scenariusz demo (tryb symulacji, bez klucza; ten sam przebieg na Gemini):**

1. Tablica → A-01 „Rozpoczęcie wniosku online” → „Edytuj”. Panel podpowiedzi (skrypt, iteracja 9) pokazuje „szybko” i brak scenariusza negatywnego.
2. **„Oceń storkę (AI)”** → wynik 62/100 jak w [`02-jakosc-ba-story-quality.md`](../../examples/kredyt-gotowkowy/wyniki/02-jakosc-ba-story-quality.md). Uwagi Q02 i Q05 pochodzą ze skryptu (oznaczone „skrypt”), a Q09 od modelu (oznaczone „AI”). Poprawki są propozycjami.
3. **„Uzupełnij kryteria akceptacji”** → 2–3 nowe kryteria (scenariusz negatywny: kwota spoza zakresu R-01, brzegowy: dokładnie 50 000 zł). Przy każdym widać **status biznesowy** („wynika z R-01” / „założenie, do potwierdzenia z biznesem”) i osobno **pewność**. Analityk przyjmuje dwa, jedno odrzuca z powodem.
4. „Zapisz” → nowa wersja A-01, w historii „zmiana z pomocą AI (2 z 3 propozycji przyjęte)”, pochodzenie z operacją AI.
5. **„Zredaguj ze szkicu”** w nowej storce: wklejona notatka w punktach → storka w szablonie „Formularz / ekran” z polami do uzupełnienia tam, gdzie notatka milczy.
6. Nad przyciskami licznik **„AI dziś: 4 z 20 zapytań”**.

## 2. Co przechodzi z iteracji 9

Iteracja 9 (PR 29, w przeglądzie) została zrobiona w pełnym zakresie planu, więc nie zostawiła niedokończonych punktów. Do iteracji 10 przechodzą:

| Skąd | Co | Jak w iteracji 10 |
|---|---|---|
| Uwaga 80 (backlog) | Pomoc AI w edytorze: uzupełnij kryteria, oceń storkę, zredaguj ze szkicu. Przycisk i panel w kreatorze są na to przygotowane | Rdzeń iteracji (must have) |
| Katalog funkcji, „Storka z odpowiedzi na pytanie” | Wersja bez AI zrobiona w 9; w katalogu oznaczona „AI (10)” | Później (sekcja 4): wersja skryptowa wystarcza na demo |
| Iteracja 9: `services/story_assist.py` (`assess`, `checklist`) | Sprawdzenia skryptowe Q01, Q02, Q03, Q05 (częściowo), Q06 i lista gotowości | Wejście dla AI: model nie powtarza tego, co policzył skrypt (sekcja 5) |
| Iteracja 9: szablony storek (ADR-23) | Sekcje i punkty szablonu | „Zredaguj ze szkicu” wypełnia szablon; wynik przechodzi przez tę samą kontrolę braków |

Zależność: iteracja 10 startuje **po scaleniu PR 29** (kreator i szablony) i PR jakości ekstrakcji (sekcja 7).

## 3. Ograniczenie: darmowy Gemini, około 20 zapytań dziennie

Demo działa na darmowym planie Google AI Studio (ADR-19, `AWB_AI_FREE_PLAN=true`). Według dostępnych źródeł modele Flash mają dziś na tym planie około **20 zapytań dziennie** i kilka na minutę, a limit liczy się na projekt Google i model, z resetem o północy czasu pacyficznego (9:00 w Polsce). Google nie publikuje już prostej tabeli, więc liczbę trzeba sprawdzić w AI Studio (Z10-3). Ekstrakcja z transkryptu (iteracja 8) korzysta z tej samej puli.

Wniosek: **każde zapytanie musi być świadomym kliknięciem analityka**, a skrypt robi wszystko, co umie. Zasady:

| # | Zasada | Skutek |
|---|---|---|
| O-1 | **Jedno kliknięcie = najwyżej jedno zapytanie.** Bez wywołań w trakcie pisania i bez automatycznego uruchamiania przy otwarciu edytora | Podpowiedzi na żywo zostają skryptowe (iteracja 9) |
| O-2 | **Najpierw skrypt, potem bramka.** Przed wysłaniem skrypt sprawdza, czy zapytanie ma sens. Na przykład storka bez kryteriów przy „Oceń storkę” dostaje Q03 od razu, bez modelu, a „Uzupełnij kryteria” przy pustej treści prosi o treść | Brak zapytań, które z góry dadzą słaby wynik |
| O-3 | **Pamięć wyników.** Wynik jest zapisany z odciskiem wejścia (treść storki + kontekst + akcja + wersja skilla). To samo wejście zwraca zapisany wynik bez zapytania, z dopiskiem „wynik z 10:42, treść się nie zmieniła” i przyciskiem „Uruchom ponownie” | Ponowne kliknięcie i odświeżenie strony nic nie kosztują |
| O-4 | **Licznik dzienny w aplikacji.** `AWB_AI_DAILY_REQUEST_LIMIT` (domyślnie puste = bez limitu; na demo 20). Licznik liczy **wszystkie** zapytania do dostawcy, także ponowienia i model zapasowy, od 9:00 czasu polskiego. Po przekroczeniu przyciski AI są wyłączone z komunikatem „Limit darmowego AI na dziś wyczerpany, wróci o 9:00” | Analityk widzi limit, zanim trafi na błąd 429 od Google |
| O-5 | **Mniej ponowień na darmowym planie.** Przy `AI_FREE_PLAN` najwyżej jedno ponowienie przy 503, a przy 429 z limitem dziennym żadne (dziś do 2 ponowień) | Ponowienia nie zjadają puli |
| O-6 | **Krótki kontekst.** Model dostaje tylko tę storkę, jej krok, powiązane reguły i pojęcia w całości, tytuły sąsiednich storek i otwarte pytania kroku. Cel: poniżej 4 000 tokenów wejścia na akcję | Szybciej, mniej rozumowania, mniejsze ryzyko przekroczenia limitu tokenów na minutę |
| O-7 | **Symulacja jako domyślna** w CI, testach i lokalnie. Prawdziwy Gemini tylko na Renderze i ręcznie | Testy nie zużywają puli |

Szacunek na demo: scenariusz z sekcji 1 to **3 zapytania**. Dzień pracy jednego analityka (10–15 akcji AI przy ponownym użyciu wyników) mieści się w limicie, ale na prezentację z kilkoma osobami trzeba zostawić zapas (Z10-3).

## 4. Zakres: must have i później

| Funkcja | Na czym polega | Skrypt / AI | Priorytet |
|---|---|---|---|
| **Oceń storkę** | `ba-story-quality` na jednej storce. Skrypt liczy Q01, Q02, Q03, Q05 (wzorce), Q06 i Q10. Model ocenia tylko to, czego skrypt nie umie: Q04 (testowalność), Q07 (zgodność ze słownikiem w sensie znaczenia), Q08, Q09, Q11, Q12. Ocena 0–100 liczy **skrypt** według wag ze `SKILL.md`, a model nie podaje liczby. Poprawki są propozycjami | skrypt + AI | **Must have** |
| **Uzupełnij kryteria akceptacji** | Brakujące scenariusze: negatywne, brzegowe, z reguł powiązanych ze storką. Format zgodny z szablonem (punkty albo Gherkin). Każde kryterium ma status biznesowy i pewność (sekcja 7) | AI | **Must have** |
| **Zredaguj ze szkicu** | Notatka w punktach albo wklejony mail → storka w wybranym szablonie. Pola, o których szkic milczy, zostają jako `{do uzupełnienia}` i nie są zgadywane. Szkic przechodzi przez maskowanie | AI | **Must have** |
| **Propozycje w edytorze** | Panel „Propozycje AI” w kreatorze: różnice, przyjmij / popraw / odrzuć z powodem, przyjmij wszystkie. Przyjęcie zmienia szkic, a „Zapisz” tworzy wersję z pochodzeniem | front + skrypt | **Must have** |
| **Licznik i limit dzienny** | O-3, O-4, O-5 z sekcji 3 | skrypt | **Must have** |
| **Maskowanie i „Jak widzi model”** | Sekcja 6 | skrypt | **Must have** |
| Pytania do biznesu dla storki | `ba-gap-discovery` zawężony do kroku storki → propozycje pytań z adresatem | AI | Jeśli czas |
| Popraw po zmianie reguły | Przy storce „Do aktualizacji”: propozycja zmiany kryteriów albo „bez wpływu” z uzasadnieniem. Skrypt najpierw sprawdza, czy zmieniona wartość reguły w ogóle występuje w kryteriach | skrypt + AI | Jeśli czas |
| Podziel storkę | Propozycja podziału z rozdziałem kryteriów; skrypt już sygnalizuje „za dużo kryteriów” | AI | Później |
| Scenariusze testowe z AC | Dla testerów, jako atrybut storki | AI | Później |
| Storka z odpowiedzi na pytanie (AI) | Wersja skryptowa z iteracji 9 wystarcza | AI | Później |
| Jedno zapytanie „Oceń i uzupełnij” | Ocena i brakujące kryteria w jednym wywołaniu (oszczędność 1 zapytania) | AI | Później (Z10-6) |
| Reguły jakości zespołu | Lider dopisuje własne sprawdzenia (US-3.2) | skrypt | Później |

**Gotowe, gdy:** w trybie symulacji każda z trzech akcji must have daje propozycje z różnicami. Przyjęcie zmienia szkic, a zapis tworzy nową wersję z pochodzeniem „AI” i wpisem w historii. Ocena A-01 daje 62 i te same kody co plik `02-jakosc-…`. Drugie kliknięcie przy tej samej treści nie wysyła zapytania. Po ustawieniu limitu 2 trzecia akcja jest zablokowana z komunikatem po polsku. Przechodzą backend, front, e2e (`iteracja-10.spec.ts`) i obraz Docker. Ręcznie: jedna akcja każdego rodzaju na Gemini na Renderze, z zapisem zużytych zapytań w PR.

## 5. Potok akcji (ADR-15: skrypt → model → skrypt)

```
kliknięcie ─► [1] bramka i pamięć ─► [2] kontekst ─► [3] maskowanie ─► [4] model ─► [5] walidacja ─► [6] propozycje w szkicu
               (skrypt: limit,        (skrypt)        (skrypt)         (1 zapytanie)   i odmaskowanie    (przyjmij / popraw / odrzuć)
                odcisk, sens)
```

| Krok | Co robi | Gdzie (proponowane) |
|---|---|---|
| 1. Bramka | Limit dzienny (O-4), odcisk wejścia (O-3), sprawdzenie sensu (O-2). Wynik skryptowy zwracany od razu, gdy model nie jest potrzebny | `services/story_ai.py` |
| 2. Kontekst | Storka ze **szkicu** (nie z bazy, bo analityk mógł nie zapisać), krok, powiązane reguły i pojęcia, tytuły sąsiednich storek, otwarte pytania, szablon. Wynik `assess` z iteracji 9 idzie do modelu jako „już sprawdzone przez skrypt” | `ai/context.py` (nowa funkcja `story_context`) |
| 3. Maskowanie | Ten sam `Masker` co przy źródłach (sekcja 6) | `services/masking.py` |
| 4. Model | Operacja AI w tle (ADR-20) z nowym rodzajem `AiOperationKind`; edytor odpytuje o stan. Skill: `ba-story-quality` (tryb jednej storki) i nowy `ba-story-assist` z dwoma trybami: `criteria` i `draft` (Z10-5) | `ai/skills.py`, `skills/ba-story-assist/` |
| 5. Walidacja | Schemat JSON; odwołania do reguł i pojęć muszą istnieć (inaczej punkt odrzucony przez skrypt i policzony jako `dropped`); kody Q muszą być ze skilla; kryterium identyczne z istniejącym jest usuwane; odmaskowanie | `ai/validate.py` |
| 6. Propozycje | Zapis w tabeli `proposals` (rodzaj `update_artifact` albo nowy `draft_change`, Z10-2), żeby współczynnik akceptacji liczył się jak w skrzynce. Przyjęcie zmienia szkic w przeglądarce; zapis storki zapisuje w wersji `ai_operation_id` i listę przyjętych propozycji | `services/proposals.py`, `pages/StoryEditor.tsx` |

Niezmienniki bez zmian: treść zmienia się tylko przez `update_artifact` (nowa wersja przy „Zapisz”), każda decyzja o propozycji i każda operacja to wpis audytu, HTML z modelu przechodzi przez `sanitize_html`.

## 6. Maskowanie

Treść storki ma mniej danych osobowych niż transkrypt, ale nadal może je mieć: nazwiska w kryteriach („zatwierdza Jan Kowalski”), przykładowe PESEL-e i numery kont w danych testowych, wklejony mail w „Zredaguj ze szkicu” (podpis, telefon).

- Ten sam skrypt co w iteracji 8 i ADR-22: PESEL z sumą kontrolną, NRB/IBAN, dowód, e-mail, telefon, osoby z katalogu użytkowników i z ręcznej listy przestrzeni.
- Właściciel storki i adresaci pytań idą do modelu jako **rola** („analityk”, „Compliance”), nie nazwisko.
- Mapa zamian tylko w pamięci operacji. Wynik jest odmaskowany przed pokazaniem; tokeny zamian (`[PESEL-1]`), których model nie oddał, skrypt zgłasza jako ostrzeżenie.
- Przycisk „Jak widzi model” przy każdej akcji pokazuje zamaskowane wejście **bez** zapytania (to samo co przy źródłach).
- „Zredaguj ze szkicu”: przed wysłaniem podgląd zamaskowanego szkicu i możliwość dopisania osoby do maskowania (chipy z PR 28).
- Darmowy plan Google może używać danych do trenowania, więc na demo tylko dane fikcyjne (ADR-19). Komunikat przy przyciskach AI, gdy `AI_FREE_PLAN=true`.

## 7. Status biznesowy oddzielony od pewności

Równolegle powstaje PR „Popraw jakość ekstrakcji z transkryptów”, który rozdziela w propozycjach **status biznesowy** (co wiemy o treści: potwierdzone w rozmowie, wynika z reguły, założenie do potwierdzenia) od **pewności** (jak bardzo model i skrypt ufają, że propozycja jest poprawna). Iteracja 10 **przejmuje ten sam słownik i te same pola** zamiast tworzyć własne, bo kryteria dopisane przez AI to dokładnie ten problem.

| | Status biznesowy | Pewność |
|---|---|---|
| Pytanie | Czy biznes to potwierdził? | Czy AI dobrze to zrozumiało? |
| Kto ustala | Skrypt na podstawie źródła (reguła istnieje → „wynika z R-01”; brak źródła → „założenie”) i analityk | Model (ocena) skorygowana przez skrypt (np. brak odwołania → niższa) |
| Kiedy się zmienia | Po odpowiedzi biznesu albo decyzji analityka | Nie zmienia się po decyzji |
| Skutek w edytorze | Kryterium „założenie” po przyjęciu może utworzyć **pytanie do biznesu** przy storce (jedno kliknięcie, bez AI) | Niska pewność = zwinięta karta i ostrzeżenie |

Dla edytora to szczególnie ważne: kryterium dopisane przez AI bez źródła to założenie, nawet jeśli brzmi wiarygodnie i ma wysoką pewność. Nie może po cichu stać się „wymaganiem”.

Jeśli PR jakości ekstrakcji zmieni nazwy, iteracja 10 je przejmuje. Jeśli nie zostanie scalony przed startem, iteracja 10 czeka z tą częścią albo dodaje pola sama według tej tabeli (Z10-4).

## 8. Zmiany w modelu i API (szkic)

- `AiOperationKind`: `story_quality`, `story_criteria`, `story_draft` (migracja enum, etykiety PL w `enums.py` i `labels.ts`).
- `ai_operations`: `input_hash` (odcisk, O-3), `artifact_id` (storka, opcjonalnie), `requests` (liczba zapytań do dostawcy razem z ponowieniami, O-4).
- `proposals`: pola statusu biznesowego i pewności z PR jakości ekstrakcji; ewentualnie rodzaj `draft_change` (Z10-2).
- `artifact_versions`: `ai_operation_id` lub atrybut pochodzenia (do ustalenia przy projekcie technicznym).
- API (wzór w `docs/dev/konwencje-api.md`): `POST …/stories/assist/{action}` (szkic w treści żądania, odpowiedź: operacja albo wynik z pamięci), `GET …/ai/usage/today`, decyzje o propozycjach przez istniejące endpointy skrzynki.
- Uprawnienia: akcje AI od roli kontrybutora wzwyż (jak edycja storki); limit dzienny wspólny dla całej instalacji.
- Nowa decyzja architektoniczna: **ADR-24 „Asystent AI w edytorze: propozycje do szkicu, pamięć wyników i dzienny limit zapytań”** (status „proponowana”, wpis do dokumentu głównego przy starcie iteracji; ADR-22 i ADR-23 są zajęte).

## 9. Testy i oddanie

- Backend: dostawca symulowany z nagraniami dla A-01 (ocena, kryteria) i jednego szkicu; testy bramki (pusty szkic, brak kryteriów), pamięci (drugie wywołanie bez zapytania), limitu (blokada, liczenie ponowień), maskowania i odmaskowania, walidacji odwołań; migracja w górę i w dół.
- Spójność treści: ocena A-01 zgodna z `examples/kredyt-gotowkowy/wyniki/02-jakosc-ba-story-quality.md` (62, Q02, Q05, Q09).
- E2E: `iteracja-10.spec.ts` (scenariusz z sekcji 1); lokalnie tylko ten plik i dotknięte pliki iteracji 9, pełny zestaw w CI.
- Zrzuty: `docs/zrzuty/iteracja-10/` (ocena, propozycje kryteriów z różnicami, szkic → storka, licznik, blokada po limicie).
- Przewodnik (`frontend/src/guide/content.ts`): moduł „Asystent storki”, ADR-24, zasady oszczędzania zapytań.
- Wersja: podbicie przy zamknięciu iteracji (następna po wersji iteracji 9), jeden wpis w CHANGELOG.

## 10. Założenia do akceptacji Jakuba

Rekomendacja jest przy każdym punkcie. Jeśli Jakub nie zgłosi uwag, iteracja startuje z rekomendacjami.

| # | Decyzja | Rekomendacja | Alternatywa |
|---|---|---|---|
| Z10-1 | Must have to trzy akcje: oceń, uzupełnij kryteria, zredaguj ze szkicu; pytania do biznesu i poprawka po zmianie reguły tylko jeśli czas | Tak: trzy akcje pokrywają scenariusz demo i mieszczą się w limicie | Wszystkie z planu (7 akcji): dłuższa iteracja, więcej zapytań przy testach na Gemini |
| Z10-2 | Propozycje z edytora zapisują się w tej samej tabeli co propozycje z transkryptów, ale przyjęcie zmienia **szkic**, a wersja powstaje dopiero przy „Zapisz” | Tak: jeden współczynnik akceptacji, a analityk zachowuje kontrolę nad zapisem | Przyjęcie od razu tworzy wersję: więcej wersji, kłóci się ze szkicem w kreatorze |
| Z10-3 | Limit dzienny w aplikacji ustawiony na 20 na demo, z resetem o 9:00 czasu polskiego; Jakub sprawdzi faktyczny limit swojego klucza w AI Studio | Tak, plus zapas: przed prezentacją nie testować na produkcji | Bez limitu w aplikacji: pierwszy sygnał to błąd 429 od Google |
| Z10-4 | Status biznesowy i pewność z PR jakości ekstrakcji; iteracja 10 startuje po jego scaleniu | Tak, jeden słownik w aplikacji | Iteracja 10 dodaje pola sama: ryzyko dwóch słowników |
| Z10-5 | Jeden nowy skill `ba-story-assist` (tryby `criteria` i `draft`) oraz istniejący `ba-story-quality` w trybie jednej storki | Tak: mniej plików, wspólne zasady formatu | Osobny skill na każdą akcję |
| Z10-6 | Ocena i uzupełnianie kryteriów to osobne przyciski (dwa zapytania), a nie jedno „Oceń i uzupełnij” | Osobne: prostsze prompty, wynik oceny zgodny z przykładem | Jedno zapytanie: oszczędność, ale dłuższy i mniej stabilny wynik na Flash |
| Z10-7 | Ocenę 0–100 liczy skrypt z kodów Q, model nie podaje liczby | Tak: wynik powtarzalny i zgodny z wagami skilla | Liczba od modelu: różna przy każdym uruchomieniu |
| Z10-8 | Na darmowym planie najwyżej jedno ponowienie przy 503, żadne przy dziennym 429 (zmiana działania z PR 26/27 tylko przy `AI_FREE_PLAN`) | Tak | Zostawić 2 ponowienia: mniej błędów, szybciej znika limit |
| Z10-9 | Kryterium „założenie” po przyjęciu proponuje pytanie do biznesu jednym kliknięciem (bez AI) | Tak: zamyka pętlę „założenie → potwierdzenie” | Bez tego: założenie zostaje w kryteriach bez śladu |
| Z10-10 | Model routingu „mały / średni / duży” (iteracja 11) nie wchodzi; wszystkie akcje na jednym modelu Flash z konfiguracji | Tak; ewentualny Flash-Lite dla „Zredaguj ze szkicu” po pomiarze w iteracji 11 | Od razu Flash-Lite dla prostych akcji: większy limit dzienny, ale gorsza jakość bez pomiaru |
