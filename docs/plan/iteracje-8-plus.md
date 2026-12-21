# Plan iteracji od 8 wzwyż

> Status: **propozycja do przeglądu** (2026-12-14). Przygotowana bez udziału Jakuba — każde założenie jest oznaczone jako **Z-n** i zebrane na końcu. Po akceptacji plan trafia do sekcji 11 dokumentu głównego (`docs/analyst-workbench.md`), a ten plik zostaje jako uzasadnienie podziału.
>
> Szczegółowy projekt techniczny pierwszego kroku: [`iteracja-8-projekt.md`](iteracja-8-projekt.md).

## Skąd ten plan

| Wejście | Co z niego wynika |
|---|---|
| Sekcja 11 dokumentu głównego | Iteracja „Import + AI (MCP)”, „Jira + AI przez API”, „Szlif i oddanie” (po wstawieniu iteracji 7 „Zespoły” mają numery 8–10). Oba pierwsze kroki są za duże na jeden PR „od bazy do ekranu”, więc dzielę je na mniejsze |
| Uwaga 37 (backlog) | Skille w potoku, warstwa narzędzi (MCP), agent tylko jako „import pogłębiony”. Nowe skille: transkrypcja → propozycje, „wynieś do biblioteki”, pakiet na warsztat, AC → scenariusze testowe, komunikat o zmianie, obszary do potwierdzenia z Compliance |
| Uwaga 36 | Zużycie tokenów liczy kod (w trybie API dokładnie, z odpowiedzi modelu) |
| Uwaga 34 | Część skryptowa „wynieś do biblioteki” gotowa; propozycja treści reguły przez AI nadal otwarta |
| ADR-02, 03, 05, 07, 09, 13, 15 | Skrzynka propozycji, routing modeli, wersje promptów, skille, trzy tryby AI, podział AWB ↔ Jira, „najpierw skrypt” |
| Kierunek Jakuba (rozmowa 2026-12-14) | Wymienny dostawca AI, odczyt z Jiry (zakładany od początku), SSO (OIDC), hosting on-prem przez Docker |
| Prośba Jakuba (2026-12-14) | Baza transkryptów i materiały imitujące integracje Jira/Confluence, żeby w środowisku testowym pokazać integrację **w obie strony** (pobieranie i przesyłanie). Materiały powstają w osobnym wątku — plan się do nich odwołuje |
| Termin | Oddanie w połowie stycznia → ok. 4,5 tygodnia od dziś |

**Kolejność zależności:** iteracja z zespołami (ADR-18) i iteracja integracji symulowanych — obie w toku w osobnych wątkach; zespoły to iteracja 7 (PR 14, wersja 0.8.0) → 8 → 9 → 10 → 11 → 12 → 16. Iteracje 13, 14 i 15 są niezależne i wchodzą, jeśli starczy czasu (**Z-1**).

## Podsumowanie

| Iteracja | Temat | Must-have do oddania |
|---|---|---|
| 8 | Źródła, skrzynka propozycji, warstwa dostawcy AI — **storki z transkryptów** | ✅ |
| 9 | **Asystent storki I:** pełnoekranowy kreator, szablony i podpowiedzi na żywo (skrypt, bez AI) | ✅ |
| 10 | **Asystent storki II:** pomoc AI w edytorze storki | ✅ (rdzeń: kryteria akceptacji, scenariusze negatywne, ocena jakości) |
| 11 | Wymienny dostawca AI i pomiar zużycia | ✅ (drugi adapter i licznik); panel zużycia — jeśli czas |
| 12 | Integracje Jira/Confluence/Teams przez skrzynkę propozycji | ✅ |
| 13 | Prawdziwe adaptery Jira Cloud i Confluence | — |
| 14 | Skille analityczne na poziomie projektu (luki, spójność, Compliance) | — |
| 15 | Tryb MCP | — |
| 16 | Szlif i oddanie | ✅ |

**Priorytet: wsparcie analityka przy tworzeniu storek** (kierunek Jakuba z 2026-12-14: „takie narzędzie powinno wspierać analityka w tworzeniu storek jak najmocniej”, obecny edytor to „zwykły panel do pisania storki”). Dlatego asystent storki wchodzi zaraz po iteracji 8, przed wymiennością dostawcy i integracjami. Pełny katalog pomysłów z oceną: sekcja [Wsparcie tworzenia storek](#wsparcie-tworzenia-storek--katalog-funkcji).

## Zasady wspólne dla wszystkich iteracji

1. **Jedna iteracja = jeden PR „od bazy do ekranu”** z sekcją „Jak sprawdzić” i zrzutami w `docs/zrzuty/iteracja-N/`.
2. **Demo bez kluczy i bez prawdziwych systemów.** Każda funkcja AI i integracji ma tryb symulacji, w którym działa na Renderze bez sekretów: AI odpowiada deterministycznie, a Jira, Confluence i Teams to symulacja w bazie aplikacji z iteracji integracji symulowanych (**Z-2**). Prawdziwe adaptery włącza się zmienną środowiskową.
3. **Human-in-the-loop (ADR-02):** nic z AI ani z integracji nie zmienia modelu wymagań bez akceptacji analityka — wszystko trafia do jednej **skrzynki propozycji** budowanej w iteracji 8.
4. **Najpierw skrypt (ADR-15):** parsowanie, maskowanie, walidacja cytatów, deduplikacja, mapowanie pól Jiry i liczenie tokenów robi kod; model dostaje zawężone wejście.
5. **Wymienność przez porty i adaptery:** dostawca AI (`AiProvider`, `backend/app/ai/`) i system zewnętrzny (adapter z `backend/app/integrations/base.py`) to interfejsy w kodzie; logika domenowa nie zna konkretnego dostawcy.

## Iteracje

### Iteracja 8 — Źródła, skrzynka propozycji i warstwa dostawcy AI

- **Cel:** analityk wgrywa transkrypt warsztatu i dostaje propozycje storek, pytań do biznesu, reguł i pojęć z cytatem źródła; akceptuje, poprawia albo odrzuca każdą z nich (M1, US-1.1–1.3).
- **Zakres:**
  - źródła (transkrypt VTT/SRT/TXT, dokument TXT/MD/DOCX, wklejony tekst) podzielone skryptem na fragmenty (mówca, czas);
  - maskowanie danych osobowych przed wysłaniem do modelu (skrypt, odwracalne);
  - warstwa `AiProvider` z dwoma adapterami: **symulacja** (domyślna, bez klucza) i **Anthropic API** (włączana kluczem); każde wywołanie zapisuje operację AI z tokenami i kosztem;
  - nowy skill `ba-transcript-extract` (JSON ze schematem), uruchamiany w potoku skrypt → model → walidacja;
  - skrzynka propozycji: akceptuj / popraw i akceptuj / odrzuć z powodem, akcje zbiorcze; „możliwa aktualizacja” istniejącej storki z widokiem różnic;
  - pochodzenie w panelu artefaktu (źródło, cytat, operacja AI) i znacznik „AI” w historii (US-8.1);
  - „Wczytaj przykładowy transkrypt” z bazy transkryptów `examples/kredyt-gotowkowy/transkrypty/` (iteracja integracji symulowanych).
- **Poza zakresem:** PDF, BPMN, OpenAPI; embeddingi (deduplikacja skryptem z `services/graph.py`); drugi dostawca AI; panel zużycia; tryb MCP.
- **Gotowe, gdy:** na demo (tryb symulacji) wgrany przykładowy transkrypt daje propozycje z cytatami; akceptacja tworzy storkę na tablicy z pochodzeniem „AI” i wpisem w historii; odrzucenie zapisuje powód; po ustawieniu klucza API ta sama ścieżka działa na prawdziwym modelu, a operacja pokazuje tokeny i koszt; backend, front, e2e i obraz Docker przechodzą.

### Iteracja 9 — Asystent storki I: pełnoekranowy kreator, szablony i podpowiedzi na żywo (bez AI)

> **Stan (2026-12-15):** zrealizowana w pull requeście, do przeglądu. Zakres zaakceptowany w całości; założenia Z-7 (szablony na poziomie przestrzeni, zarządza lider, sześć szablonów startowych) i Z-10 (kreator jako osobna strona z adresem) zrealizowane. Dodatkowa decyzja: szablony są wymuszane przed weryfikacją (ADR-23). Szczegóły: `docs/iteracje.md`.

- **Cel:** pisanie storki przestaje być pustym polem tekstowym — analityk startuje z szablonu, a edytor na bieżąco pokazuje, czego brakuje, zanim ktokolwiek zajrzy do storki. Wszystko liczy skrypt (ADR-15), więc działa od razu na demo i bez kosztu.
- **Zakres:**
  - **pełnoekranowy kreator storki** zamiast małego okna (uwaga Jakuba z 2026-12-14: „na tym małym okienku tworzenie storki to będzie udręka”) — pierwszy krok tej iteracji, bo panel podpowiedzi potrzebuje miejsca. Osobna strona z własnym adresem (`…/storka/nowa`, `…/storka/:id/edycja`, **Z-10**): po lewej treść storki i kryteria akceptacji w dużym edytorze, po prawej panel podpowiedzi, u góry krok procesu, szablon, właściciel i status; szkic zapisywany na bieżąco w przeglądarce (odświeżenie strony nie gubi pracy), wyjście tylko przez „Zapisz” / „Anuluj” z ostrzeżeniem o niezapisanych zmianach (uwaga 44); ta sama strona służy do edycji istniejącej storki, a mały panel artefaktu zostaje do podglądu;
  - **szablony storek** na poziomie przestrzeni (lider zespołu zarządza, analityk wybiera przy „Dodaj user story”): nazwa, opis kiedy używać, treść z polami do uzupełnienia (np. „Jako {rola} chcę {cel}, aby {korzyść}”), domyślne sekcje i punkty kryteriów akceptacji (w tym scenariusz negatywny), sugerowane powiązania (np. „Zgody i oświadczenia” → pojęcie „Zgoda”). Startowy zestaw w danych przykładowych: formularz / ekran, integracja z systemem, zmiana parametru biznesowego, raport, powiadomienie, obsługa błędu (**Z-7**); „Zapisz storkę jako szablon”;
  - **panel podpowiedzi przy edytorze** (odświeżany w trakcie pisania, bez zapisu):
    - Definition of Ready na żywo — ta sama funkcja co blokada zatwierdzenia (`services/workflow.py`), pokazana jako lista kontrolna;
    - sprawdzenia jakości regułami: brak formy „Jako… chcę… aby…”, słowa niejednoznaczne („szybko”, „odpowiednio”, „itp.” — lista z `skills/ba-story-quality`), brak scenariusza negatywnego, kryterium bez wartości mierzalnej, za dużo kryteriów (sygnał „podziel storkę”);
    - **biblioteka w trakcie pisania:** liczby i frazy pasujące do reguł/NFR (skrypt podobieństwa z `services/graph.py`) → „Ten warunek to R-01 — powiąż”; pojęcia ze słownika rozpoznane w tekście → „powiąż pojęcie”, słowa bliskie pojęciu, ale inne („Klient” vs „Wnioskodawca”) → ostrzeżenie o spójności (M4 w wersji skryptowej);
    - **podobne storki** w projekcie (możliwy duplikat lub zależność) z odnośnikiem;
    - otwarte pytania do biznesu dotyczące kroku procesu;
  - **odwołania w treści:** wpisanie `#` w edytorze podpowiada artefakty (R-01, T-03…), wstawia odnośnik i proponuje powiązanie (decyzja analityka);
  - **storka z odpowiedzi na pytanie** (US-2.3, wersja bez AI): przy odpowiedzianym pytaniu „Utwórz storkę / dopisz kryterium” z wypełnioną treścią i powiązaniem.
- **Gotowe, gdy:** „Dodaj user story” otwiera pełnoekranowy kreator (osobna strona) z wyborem szablonu i storką z wypełnionym szkieletem; w trakcie pisania panel podpowiedzi pokazuje brakujące punkty DoR, niejednoznaczne słowa i „to wygląda jak R-01 — powiąż” (scenariusz z kwotą 50 000 zł); kliknięcie podpowiedzi tworzy powiązanie; testy jednostkowe reguł na storkach z danych przykładowych.

### Iteracja 10 — Asystent storki II: pomoc AI w edytorze

> **Zakres do akceptacji (2026-12-16):** [`iteracja-10-zakres.md`](iteracja-10-zakres.md) — zawężenie do trzech akcji must have przy darmowym Gemini (około 20 zapytań dziennie), założenia Z10-1…Z10-10.

- **Cel:** tam, gdzie potrzebny jest język, analityk prosi AI o konkretną pomoc przy **tej** storce i dostaje propozycję zmiany do zaakceptowania (różnice „było → jest”, ADR-02), a nie gotowy tekst wklejony bez kontroli.
- **Zakres** (przyciski w edytorze storki; każda akcja = skill w potoku z iteracji 8, kontekst z grafu: krok procesu, sąsiednie storki, powiązane reguły i pojęcia, otwarte pytania):
  - **„Uzupełnij kryteria akceptacji”** — brakujące scenariusze, w tym negatywne i brzegowe, w formacie Gherkin lub punktów (must-have);
  - **„Oceń storkę”** — `ba-story-quality` na danych aplikacji: ocena 0–100, uwagi z cytatem, poprawki jako propozycje (must-have);
  - **„Zredaguj ze szkicu”** — z notatki w punktach albo wklejonego maila analityk dostaje storkę w formacie zespołu (szablon z iteracji 9) — must-have;
  - **„Jakie pytania do biznesu?”** — `ba-gap-discovery` zawężony do kroku storki → propozycje pytań z adresatem;
  - **„Podziel storkę”** — propozycja podziału za dużej storki (wzorce podziału: ścieżka, reguła, dane, interfejs) z rozdziałem kryteriów;
  - **„Scenariusze testowe z AC”** (uwaga 37) — zapis jako załącznik/atrybut storki do przekazania testerom;
  - **„Popraw w wynikach zmiany”** — przy storce „Do aktualizacji” AI proponuje poprawkę kryteriów po zmianie reguły albo stwierdza „bez wpływu” (sekcja 10 dokumentu, krok 5);
  - wszystkie wyniki z tokenami i kosztem w rejestrze operacji AI.
- **Gotowe, gdy:** w trybie symulacji każda akcja daje propozycję z różnicami do akceptacji; akceptacja tworzy nową wersję z pochodzeniem „AI”; ocena storki na A-01 zgadza się z `examples/kredyt-gotowkowy/wyniki/02-jakosc-ba-story-quality.md`.

### Iteracja 11 — Wymienny dostawca AI i pomiar zużycia

> Zaktualizowany zakres (2026-12-16, po adapterze zgodnym z OpenAI i iteracji 10): [`iteracja-11-zakres.md`](iteracja-11-zakres.md).

- **Cel:** pokazać, że dostawcę modelu wybiera się konfiguracją (wymaganie banku: endpoint w UE albo model on-prem), i dać liderowi wgląd w koszt AI (M9, uwaga 36).
- **Zakres:**
  - ~~drugi adapter zgodny z OpenAI~~ — **zrobiony wcześniej, między iteracjami 8 i 9** (2026-12-15, na prośbę Jakuba; Z-6): Gemini, Groq, OpenRouter, Azure OpenAI, vLLM/Ollama; do zrobienia tu zostaje opis Bedrock/Vertex jako kolejnych adapterów tego samego interfejsu;
  - routing modeli per typ operacji (ADR-03): poziomy „mały / średni / duży” w konfiguracji;
  - tabela cen w konfiguracji, szacunek tokenów **przed** uruchomieniem (potwierdzenie przy dużym źródle);
  - panel „Zużycie AI” (lider): tokeny, koszt, liczba operacji, współczynnik akceptacji, koszt na zatwierdzony artefakt, top 10 operacji;
  - zestaw referencyjny (golden set): transkrypty z bazy + oczekiwane propozycje, skrypt porównujący wynik ekstrakcji (precyzja/kompletność) — uruchamiany ręcznie, nie w CI (koszt);
  - pierwsza operacja AI na danych aplikacji: **propozycja treści reguły** dla kandydata do biblioteki (domyka uwagę 34), wynik do skrzynki propozycji.
- **Gotowe, gdy:** zmiana `AWB_AI_PROVIDER` przełącza dostawcę bez zmian w kodzie (test kontraktu adapterów — adapter zgodny z OpenAI już jest, zob. `test_ai_openai_compat.py`); panel pokazuje operacje z iteracji 8–11; kandydat do biblioteki ma przycisk „Zaproponuj regułę (AI)”.

### Iteracja integracji symulowanych (równoległa, osobny wątek)

Budowana równolegle z tym planem (gałąź `claude/project-thread-4e8s8a`), więc nie jest częścią tego planu, ale kolejne iteracje na niej stoją. Według ustaleń z tamtym wątkiem (2026-12-14) dostarcza:

- warstwę adapterów `backend/app/integrations/` (`base.py` — interfejs, `mock.py` — symulacja, `registry.py`), przełącznik `AWB_INTEGRATIONS_MODE=mock|off`;
- dane symulowane w kształcie REST API: `backend/app/integrations/mock_data/jira.json`, `confluence.json` i transkrypty Teams w `mock_data/teams/`; stan symulacji w tabeli `mock_external_records` (Render nie ma dysku), opóźnienia i awarie z konfiguracji, „symuluj niedostępność”, „symuluj zmianę w Jirze”;
- powiązania AWB ↔ system zewnętrzny w tabeli `external_links` ze stanem synchronizacji (zsynchronizowane / zmiany w AWB / zmiany w systemie / konflikt / błąd);
- zapis: zatwierdzona storka → zgłoszenie w Jirze, pytania projektu i specyfikacja procesu → strony Confluence; zakładka projektu „Integracje”;
- bazę transkryptów `examples/kredyt-gotowkowy/transkrypty/` z `README.md` (co celowo zawiera każdy transkrypt) i `oczekiwane-wyniki.md` (zestaw referencyjny do ewaluacji).

- odczyt bez zmian w modelu: pobranie listy to tylko podgląd; do modelu trafia wyłącznie po kliknięciu analityka przy konkretnym elemencie — „Importuj do AWB” (storka z `origin = import` + `external_links`) i „Przyjmij zmiany z Jiry” (nowa wersja, `origin = import`); status i sprint z Jiry tylko do podglądu (ADR-13).

PR tej pracy nie zajmuje numeru iteracji („Symulowane integracje i baza transkryptów”, e2e w `frontend/e2e/integracje.spec.ts`, zrzuty w `docs/zrzuty/integracje/`); o wersji decyduje Jakub przy scalaniu.

### Iteracja 12 (dodana 2026-12-20) — Sprinty, terminy i pulpit lidera

- Odpowiedź na uwagi 2 i 3 do wersji 0.12.0. Zakres, model danych, lista KPI i założenia Z12-1…Z12-11: [`iteracja-12-sprinty-kpi.md`](iteracja-12-sprinty-kpi.md). Założenia przyjęte 2026-12-20 (Z12-11): iteracje opisane niżej mają numery o jeden większe niż w nagłówkach (integracje = 13, prawdziwe adaptery = 14, skille = 15, MCP = 16, oddanie = 17).

### Iteracja 12 — Integracje przez skrzynkę propozycji

> **Po przesunięciu numeracji = iteracja 14.** Zakres do akceptacji (2026-12-20): [`iteracja-14-integracje.md`](iteracja-14-integracje.md) — symulacja w 14, prawdziwe adaptery w 15, założenia Z14-1…Z14-13.

- **Cel:** jedno miejsce decyzji — to, co przychodzi z Jiry i Confluence, trafia do tej samej skrzynki propozycji co wyniki AI (ADR-02), a strony Confluence i transkrypty Teams zasilają potok ekstrakcji z iteracji 8.
- **Zakres:**
  - przyciski „Importuj do AWB” i „Przyjmij zmiany z Jiry” z iteracji integracji zastąpione propozycjami (adaptery bez zmian): import zbiorczy zgłoszeń jako propozycje storek, z mapowaniem kroków procesu skryptem (etykiety/komponenty) i podpowiedzią AI tylko dla nieprzypisanych;
  - stan „zmiany w systemie” → propozycja aktualizacji storki z widokiem różnic; „konflikt” (zmiany po obu stronach) → propozycja z wyborem wersji, decyzja w historii;
  - strony Confluence i transkrypty Teams jako **źródła** (przycisk „Pobierz z Confluence / Teams” w ekranie Źródła) — dalej ta sama ekstrakcja;
  - wysyłka do systemów przez **outbox w bazie** z ponawianiem (wzorzec zapowiedziany w ADR-04), jeśli warstwa integracji jeszcze go nie ma.
- **Gotowe, gdy:** w demo „Pobierz z Jiry” daje propozycje; „symuluj zmianę w Jirze” daje propozycję aktualizacji zamiast cichego nadpisania; strona Confluence i transkrypt Teams dają propozycje jak wgrany plik.

### Iteracja 13 — Prawdziwe adaptery Jira Cloud i Confluence (jeśli czas)

> **Po przesunięciu numeracji = iteracja 15.** Zakres do decyzji (2026-12-21): [`iteracja-15-atlassian.md`](iteracja-15-atlassian.md) — tryb symulacja / Atlassian per projekt, założenia Z15-1…Z15-11.

- **Cel:** pokazać, że symulacja i prawdziwy system to ten sam interfejs.
- **Zakres:** adaptery Jira Cloud REST i Confluence REST za interfejsem z `integrations/base.py`; konfiguracja połączenia per projekt (administrator; token w sekretach środowiska, nie w bazie); mapowanie typów i statusów; testy kontraktu na nagranych odpowiedziach (bez połączenia z siecią w CI).
- **Gotowe, gdy:** testy kontraktu przechodzą dla obu adapterów (symulacja i REST); z darmową instancją Jira Cloud (jeśli Jakub ją założy — **Z-6**) przekazanie storki tworzy prawdziwe zgłoszenie.

### Iteracja 14 — Skille analityczne projektu w aplikacji (jeśli czas)

- **Cel:** uruchamiać z aplikacji skille, które dziś działają tylko poza nią, na danych z grafu (sekcja 7.5).
- **Zakres (każdy punkt osobno, można ciąć):** luki w pytaniach (`ba-gap-discovery`) → pytania do biznesu jako propozycje; ocena storki (`ba-story-quality`) → ocena i poprawki jako propozycje; spójność (`ba-consistency-check`) na projekcie; nowe skille z uwagi 37: **AC → scenariusze testowe**, **komunikat o zmianie** (po „Do aktualizacji”), **obszary do potwierdzenia z Compliance** (bez przesądzania treści przepisów).
- **Gotowe, gdy:** każdy uruchomiony skill zapisuje operację AI i propozycje; wyniki na danych przykładowych zgadzają się z `examples/kredyt-gotowkowy/wyniki/`.

### Iteracja 15 — Tryb MCP (jeśli czas)

- **Cel:** analityk pracuje z AWB z poziomu Claude Code/claude.ai na swoim planie (ADR-09, ADR-15 p. 4).
- **Zakres:** serwer MCP w backendzie (narzędzia: wyszukaj storki, pokaż artefakt z otoczeniem, analiza wpływu, pobierz źródło, **dodaj propozycję**), uwierzytelnienie tokenem osobistym, operacje MCP rejestrowane bez tokenów (szacunek). Narzędzia to cienka warstwa nad serwisami z iteracji 8–14.
- **Gotowe, gdy:** sesja Claude Code podłączona do demo tworzy propozycję, która pojawia się w skrzynce.

### Iteracja 16 — Szlif i oddanie

- **Zakres:** dokument do oddania (sekcje 1, 4, 7, 9, 10, 11 zgodne ze stanem), prezentacja, scenariusz demo „od transkryptu przez asystenta storki do Jiry”, poprawki z backlogu, odłożone porządki w repo (po zgodzie Jakuba).
- **Gotowe, gdy:** demo przechodzi scenariusz end-to-end bez kluczy; dokument i wyniki skilli są spójne.

## Wsparcie tworzenia storek — katalog funkcji

Pomysły zebrane na prośbę Jakuba. **M** = must-have do oddania, **S** = jeśli czas, **P** = później (backlog). „Skrypt” = bez modelu (ADR-15).

| Funkcja | Na czym polega | Jak | Iteracja | Priorytet |
|---|---|---|---|---|
| Pełnoekranowy kreator storki | Osobna strona zamiast małego okna: duży edytor, kryteria, panel podpowiedzi obok, szkic zapisywany na bieżąco | front | 9 (pierwszy krok) | M |
| Storki z transkryptów | Transkrypt warsztatu → propozycje storek, pytań, reguł, pojęć z cytatem | AI (skill) | 8 | M |
| Szablony storek | Szkielet treści i kryteriów wg rodzaju storki, zarządzany przez lidera | skrypt | 9 | M |
| DoR na żywo | Lista kontrolna gotowości w trakcie pisania, nie dopiero przy zatwierdzaniu | skrypt | 9 | M |
| Sprawdzenia jakości na żywo | Forma storki, słowa niejednoznaczne, brak scenariusza negatywnego, rozmiar | skrypt | 9 | M |
| Biblioteka w trakcie pisania | „Ten warunek to R-01 — powiąż”, rozpoznane pojęcia, rozbieżne nazwy | skrypt | 9 | M |
| Podobne storki | Możliwy duplikat lub zależność w projekcie | skrypt | 9 | S |
| Odwołania `#` w treści | Wstawienie odnośnika do artefaktu i propozycja powiązania | skrypt | 9 | S |
| Storka z odpowiedzi na pytanie | US-2.3: odpowiedź → nowa storka lub kryterium | skrypt (9), AI (10) | 9 | S |
| Uzupełnij kryteria akceptacji | Brakujące scenariusze, negatywne i brzegowe | AI | 10 | M |
| Oceń storkę | Ocena 0–100 z poprawkami jako propozycje | AI (`ba-story-quality`) | 10 | M |
| Zredaguj ze szkicu | Notatka / mail → storka w formacie zespołu | AI | 10 | M |
| Pytania do biznesu dla storki | Luki dla kroku storki | AI (`ba-gap-discovery`) | 10 | S |
| Podziel storkę | Propozycja podziału z rozdziałem kryteriów | AI | 10 | S |
| Scenariusze testowe z AC | Dla testerów, przy przekazaniu | AI | 10 | S |
| Poprawka po zmianie reguły | Przy „Do aktualizacji”: propozycja zmiany AC albo „bez wpływu” | AI | 10 | S |
| Storki z Jiry / Confluence | Istniejący backlog i dokumentacja jako źródło | adapter + AI | 12 | M |
| Wariant storki | „Utwórz podobną” (kopia z innym kanałem/krokiem, powiązanie) | skrypt | — | P |
| Diagram sekwencji dla storki | Mermaid z kroków i komponentów (M7) | AI | — | P |
| Makieta ekranu z AC | Szkic interfejsu do rozmowy z biznesem | AI | — | P |
| Reguły jakości zespołu | US-3.2: lider definiuje własne sprawdzenia (np. „min. 1 scenariusz negatywny”) jako konfigurację reguł z iteracji 9 | skrypt | — | P |

## Później (backlog, poza terminem oddania)

| Temat | Uwagi |
|---|---|
| Logowanie SSO (OIDC, np. Entra ID) | Tryb `oidc` jest już w konfiguracji; role administratora z grup katalogu (ADR-16) |
| Hosting on-prem | Instrukcja wdrożenia obrazu Docker + PostgreSQL u klienta, wariant z lokalnym modelem (adapter zgodny z OpenAI z iteracji 11) |
| „Import pogłębiony” (agent w trybie API) | Gdy źródło lub projekt nie mieszczą się w jednym kontekście (ADR-15) |
| AI Coach, budżety i alerty | M9 etap 2, M10 |
| Embeddingi (pgvector) do deduplikacji | Gdy skrypt podobieństwa zacznie przeoczać parafrazy |
| PDF, BPMN, OpenAPI jako źródła | M1 etap 2 |
| Pakiet na warsztat (agenda) | US-2.2 |
| Eksport do Obsidiana, zewnętrzna baza jako źródło, OVH | Uwagi 2, 5, 38 |

## Założenia do potwierdzenia

| # | Założenie | Dlaczego tak |
|---|---|---|
| Z-1 | Rdzeń do oddania to 8, 9, 10, 11, 12 i 16 (plus iteracja integracji symulowanych); 13, 14 i 15 tylko jeśli starczy czasu | Termin w połowie stycznia; wsparcie tworzenia storek to priorytet Jakuba; integracja w obie strony była jego prośbą i powstaje równolegle; MCP trudno pokazać na demo |
| Z-2 | Kolejne iteracje używają warstwy `backend/app/integrations/` i symulacji w bazie z wątku integracji, bez własnej piaskownicy | Jedna warstwa adapterów, jeden obraz Docker (ADR-10), działa na Renderze |
| Z-3 | Drugim dostawcą AI jest adapter zgodny z OpenAI (Azure OpenAI, vLLM/Ollama), a nie Bedrock | Jeden adapter pokrywa i chmurę, i model on-prem; Bedrock/Vertex dla Claude dochodzą jako kolejne adaptery tego samego interfejsu |
| Z-6 | Adapter zgodny z OpenAI przesunięty z iteracji 11 przed iterację 9; na demo i do nauki Google Gemini (Flash, darmowy plan AI Studio) | Prośba Jakuba: prawdziwe AI bez opłat (subskrypcja Pro nie obejmuje API Anthropic). Powody wyboru i odrzucone opcje: ADR-19. Darmowy plan tylko dla danych fikcyjnych |
| Z-4 | Tryb MCP przesunięty z pierwszej iteracji AI (pierwotny plan) do 15 | Tryb API z symulacją daje się pokazać na demo i przetestować w CI; warstwa serwisów z 8 jest gotowa pod MCP bez przebudowy |
| Z-5 | Import i „zmiany w systemie” idą przez skrzynkę propozycji (12), a nie prosto do modelu | ADR-02 i ADR-13: zewnętrzna zmiana nie nadpisuje pracy analityka bez jego decyzji |
| Z-6 | Prawdziwą Jirę testujemy tylko, jeśli Jakub założy darmową instancję Jira Cloud | Bez niej wystarczą testy kontraktu na nagranych odpowiedziach |
| Z-7 | Szablony storek są na poziomie przestrzeni (wspólne dla zespołu), zarządza nimi lider zespołu; startowy zestaw sześciu szablonów w danych przykładowych | Spójność storek w zespole to główna teza AWB (ADR-13); przestrzeń jest granicą zespołu |
| Z-8 | Podpowiedzi na żywo (9) liczy skrypt po stronie serwera, wywoływany z opóźnieniem w trakcie pisania (bez zapisu wersji) | Jedno źródło reguł (te same co DoR i kandydaci do biblioteki), bez kosztu AI |
| Z-9 | Asystent AI (10) zwraca propozycje do akceptacji z różnicami, a nie wstawia tekst do edytora | ADR-02 i mierzalna skuteczność AI (współczynnik akceptacji) |
| Z-10 | Kreator to osobna strona (z adresem, do której można wrócić i dać link), a nie okno pełnoekranowe | Długa praca nad storką, panel podpowiedzi obok treści, przycisk „wstecz” przeglądarki działa przewidywalnie |
