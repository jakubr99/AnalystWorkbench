# Iteracja 14 — integracje Jira, Confluence i Teams przez skrzynkę propozycji (propozycja zakresu)

**Stan:** przyjęta — Jakub 2026-12-20 23:54: Z14-8 w wariancie „tylko źródło”, pozostałe założenia i rekomendacje backlogu zgodnie z rekomendacją, z jedną zmianą: uwagi 88 i 94 → iteracja 16, uwaga 95 → iteracja 18. Kod — iteracja 14, dwa PR. **Data:** 2026-12-20. **Baza:** `main` po iteracji 13 (0.14.0, PR 53).
**Wykonał:** Claude, model Opus 5.5. **Agenci pomocniczy:** nie używano (sam dokument planu, bez zmian w kodzie).

Źródła planu: sekcja 11 dokumentu głównego (wiersz 14), `docs/plan/iteracje-8-plus.md` (opis „Iteracja 12 — Integracje przez skrzynkę propozycji”, po przesunięciu = 14, i „Iteracja 13 — Prawdziwe adaptery”, po przesunięciu = 15), ADR-04, ADR-13, ADR-20, ADR-21, backlog (`docs/iteracje.md`). Zasada Jakuba z 2026-12-20: nie dokładamy pomysłów spoza planu, zaplanowanego rozwoju nie obcinamy — ten zakres to dokładnie to, co było w planie, plus uwaga 122 przypisana do tej iteracji.

## 1. Gdzie jesteśmy dziś (stan kodu na `main`)

| Obszar | Dziś | Co zmienia iteracja 14 |
|---|---|---|
| Adaptery | `integrations/base.py` (interfejs), `mock.py` (symulacja w bazie), `registry.py`: `AWB_INTEGRATIONS_MODE=mock\|off` | Interfejs dostaje metody potrzebne do wyboru miejsca publikacji (przestrzenie i strony nadrzędne). Symulacja je obsługuje. Tryb `live` — iteracja 15 |
| Jira → AWB | „Importuj do AWB” od razu tworzy storkę; „Przyjmij zmiany z Jiry” od razu tworzy nową wersję | Oba trafiają do **skrzynki propozycji** — analityk decyduje tak samo jak przy wynikach AI (ADR-02) |
| Konflikt (zmiany po obu stronach) | Komunikat i „nadpisz” w jedną albo drugą stronę | Propozycja z dwiema wersjami i wyborem, decyzja w historii |
| Confluence → AWB | Import strony jako element biblioteki | Strona Confluence jako **źródło** — ta sama ekstrakcja co dla transkryptu |
| Teams → AWB | Źródła → „Z Teams (symulacja)” (po iteracji 13, D-04) | Bez zmian |
| AWB → Jira / Confluence | Wysyłka synchroniczna w żądaniu HTTP | **Outbox** w bazie z ponawianiem (ADR-04), stan wysyłki widoczny w Integracjach |
| Publikacja w Confluence | Na sztywno: rejestr pytań i specyfikacja bieżącego procesu (uwaga 122) | Analityk wybiera **co** i **gdzie** (przestrzeń i strona nadrzędna) |

## 2. Prawdziwe adaptery czy symulacja?

**Rekomendacja (Z14-1): iteracja 14 na symulacji, prawdziwe adaptery Jira Cloud i Confluence Cloud zaraz po niej jako iteracja 15. Jakub zakłada witrynę Atlassian już teraz, żeby iteracja 15 nie czekała.**

Dlaczego tak:

1. **Demo musi działać bez sekretów (Z-2).** Skrzynka propozycji, konflikty i ponawianie trzeba pokazać na Renderze także wtedy, gdy token wygaśnie albo witryna będzie niedostępna. Symulacja ma „Symuluj zmianę w Jirze” i „Symuluj awarię”, których prawdziwa Jira nie da na zawołanie.
2. **Kolejność techniczna.** ADR-21 zapisał, że prawdziwa integracja potrzebuje obsługi częściowych niepowodzeń i ponawiania. To jest outbox z iteracji 14. Adapter REST zbudowany przed outboxem musiałby być przerabiany.
3. **Wielkość.** Iteracja 14 ma już migrację i dwa PR. Adaptery REST dodałyby trzeci PR, mapowanie pól (ADF w Jirze, format „storage” w Confluence) i testy kontraktu — to osobna, dobrze odcięta całość.
4. **Testy kontraktu w iteracji 15 potrzebują nagranych odpowiedzi z prawdziwej witryny.** Jeśli Jakub założy ją teraz, iteracja 15 zaczyna od nagrania odpowiedzi, a nie od czekania.

Alternatywa (B): prawdziwe adaptery już w iteracji 14 (trzeci PR). Szybciej „prawdziwa Jira” na demo, ale większe ryzyko, że iteracja 14 rozciągnie się na kilka dni, a skrzynka propozycji — rdzeń tej iteracji — będzie testowana na dwóch frontach naraz.

Teams zostaje symulacją na stałe (Z14-10): prawdziwe transkrypty wymagają płatnego Microsoft 365, rejestracji aplikacji w Entra ID i zgody administratora na Microsoft Graph — tego nie da się założyć za darmo jak Atlassian Free.

## 3. Co Jakub musi zrobić po swojej stronie

**Teraz nic nie jest wymagane do iteracji 14** — działa na symulacji. Poniższe kroki są potrzebne do iteracji 15; warto je zrobić od razu, bo nie zależą od kodu.

1. **Osobne konto Atlassian tylko do demo** (inny e-mail niż służbowy). Powód: klasyczny token API ma wszystkie uprawnienia konta we **wszystkich** witrynach, do których to konto ma dostęp. Jeśli to samo konto widzi Jirę pracodawcy, token z Rendera też by ją widział.
2. **Darmowa witryna Atlassian Cloud** z Jira i Confluence (plan Free), np. `awb-demo.atlassian.net`.
3. **Jira:** projekt Scrum, najlepiej „zarządzany przez firmę” (company-managed), klucz np. `KRED` (jak w symulacji). Opcjonalnie pole tekstowe „Kryteria akceptacji” dodane do ekranu Story — jeśli go nie będzie, kryteria trafią jako sekcja opisu (Z14-12).
4. **Confluence:** przestrzeń np. `KRED` i strona nadrzędna „Analiza — AWB”, pod którą AWB będzie publikować.
5. **Token API:** id.atlassian.com → Bezpieczeństwo → Tokeny API → „Utwórz token API” (klasyczny, bez zakresów — prostszy; token z zakresami wymaga adresu `api.atlassian.com/ex/jira/{cloudId}` i listy zakresów). Ważność ustaw do końca lutego (Atlassian pozwala na 1–365 dni; po wygaśnięciu integracja przestanie działać, demo wróci do symulacji). Token wklejasz **tylko** w panelu Render, nigdy w czacie ani w repozytorium.
6. **Zmienne w Renderze** (nazwy ostateczne ustali iteracja 15; `render.yaml` bez zmian — sam panel):
   - `AWB_JIRA_BASE_URL` = `https://awb-demo.atlassian.net`, `AWB_JIRA_EMAIL`, `AWB_JIRA_API_TOKEN`;
   - `AWB_CONFLUENCE_BASE_URL` = `https://awb-demo.atlassian.net/wiki` (ten sam e-mail i token);
   - `AWB_INTEGRATIONS_MODE=live` — **dopiero po scaleniu iteracji 15**; do tego czasu zostaje `mock`.
7. **Przy okazji, w tym samym panelu (tylko odnośnik, nie zakres iteracji 14):** zmienne routingu modeli i limitów (uwaga 97) i — jeśli zdecydujesz — zapasowy dostawca AI `AWB_AI_SECONDARY_*` (uwaga 99, opis zmiennych w `docs/plan/iteracja-11-zakres.md` i `docs/dev/testy-i-ci.md`).

## 4. Zakres iteracji 14

### Must have

| # | Funkcja | Na czym polega |
|---|---|---|
| I-1 | **„Pobierz z Jiry” → propozycje storek** | Zbiorczy odczyt zgłoszeń projektu (Story; epiki, zadania techniczne i błędy pominięte albo do wyboru filtrem) → propozycje „nowy element” w skrzynce, z odnośnikiem do zgłoszenia zamiast cytatu z transkryptu. Zgłoszenia już powiązane z AWB są pomijane; propozycja dla tego samego zgłoszenia nie powstaje drugi raz, dopóki poprzednia czeka. Przyjęcie tworzy storkę z pochodzeniem „import” i powiązaniem w `external_links` (jak dziś import, tylko po decyzji w skrzynce) |
| I-2 | **Krok procesu skryptem** | Mapowanie etykiet i komponentów Jiry na kroki procesu (słownik w ustawieniach integracji projektu, np. `scoring` → „Ocena zdolności”). Propozycja bez dopasowania ma krok pusty, analityk wybiera go przy akceptacji (jak dziś w „popraw i akceptuj”) |
| I-3 | **„Sprawdź zmiany w Jirze / Confluence” → propozycje aktualizacji** | Przycisk w Integracjach przegląda powiązania. Stan „zmiany w systemie” → propozycja „aktualizacja” z widokiem różnic (ten sam widok co przy AI). Przyjęcie = nowa wersja z pochodzeniem „import”, propagacja aktualności (niezmiennik 1–2). Jedna propozycja na powiązanie i rewizję po stronie systemu |
| I-4 | **Konflikt jako propozycja z wyborem** | Stan „konflikt” → propozycja pokazująca wersję AWB i wersję z systemu. Decyzje: „Przyjmij wersję z Jiry” (nowa wersja w AWB), „Zostaw wersję AWB i wyślij do Jiry” (wpis do outboxu), „Popraw i akceptuj” (analityk scala ręcznie, wynik idzie do AWB i do outboxu). Każda decyzja w historii i dzienniku audytu |
| I-5 | **Strona Confluence jako źródło** | Źródła → „Z Confluence”: lista stron przestrzeni, wybór strony → źródło typu „dokument” (HTML strony zamieniony skryptem na tekst ze strukturą nagłówków), z odnośnikiem do strony i rewizją. Dalej ta sama ekstrakcja, maskowanie i propozycje. Dotychczasowy „Importuj jako element biblioteki” znika (Z14-8) |
| I-6 | **Outbox wysyłki do systemów** | „Wyślij do Jiry”, „Opublikuj w Confluence” i decyzje z I-4 zapisują zadanie w tabeli outboxu w tej samej transakcji; wysyła je wątek roboczy z ADR-20. Ponawianie: 1, 5, 15, 60 minut, po 5 próbach „błąd — ponów ręcznie”. Integracje pokazują stan: w kolejce / wysłane / ponawianie / błąd. W symulacji „Symuluj awarię” pokazuje ponawianie na żywo |
| I-7 | **Publikacja w Confluence: co i gdzie (uwaga 122)** | Okno „Opublikuj w Confluence”: **co** — rejestr pytań, specyfikacja procesu, zestawienie wybranych storek, zestawienie wybranych elementów biblioteki; **gdzie** — przestrzeń i strona nadrzędna (lista z adaptera). Domyślne miejsce ustawia lider zespołu w ustawieniach integracji projektu, analityk może je zmienić przy publikacji. Ponowna publikacja tego samego zestawu aktualizuje tę samą stronę |

### Should have

| # | Funkcja | Na czym polega |
|---|---|---|
| I-8 | Podpowiedź kroku przez AI | Dla propozycji z I-1 bez dopasowanego kroku: przycisk „Zaproponuj kroki (AI)” — **jedno** zapytanie dla wszystkich nieprzypisanych (limit darmowego Gemini), wynik jako podpowiedź na karcie, nie automatyczne przypisanie |
| I-9 | Filtr „pochodzenie” w Propozycjach | AI / Jira / Confluence, licznik na pasku obejmuje wszystkie |

### Poza zakresem (z uzasadnieniem)

- Prawdziwe adaptery REST — iteracja 15 (Z14-1).
- Prawdziwy Teams — symulacja na stałe (Z14-10).
- Odpytywanie systemów w tle i webhooki — zmiany sprawdza analityk przyciskiem (Z14-4); darmowy Render i tak usypia usługę.
- Status i sprint z Jiry nadal tylko do podglądu (ADR-13); sprinty AWB (ADR-27) nie synchronizują się z Jirą.
- Długie transkrypty (uwaga 69) i pakiet B (uwaga 126) — po oddaniu (Z14-11, Z14-12 — patrz sekcja 7).

## 5. Projekt techniczny (skrót)

**Model danych — jedna migracja, proponowany ADR-30** (numer sprawdzony: ostatni na `main` to ADR-29, otwartych PR brak):

- `proposals`: nowa kolumna `origin` (`ai` | `integration`), `operation_id` może być pusty dla propozycji z integracji, nowe pola `external_link_id` (dla aktualizacji i konfliktu) oraz `external_ref` (system, identyfikator, rewizja, adres — dla nowych elementów). Rodzaje propozycji bez zmian (`new_artifact`, `update_artifact`); konflikt = `update_artifact` z dwiema wersjami w `payload` (bez nowej wartości enum). Alternatywa odrzucona: „udawana” operacja AI z zerowymi tokenami — zafałszowałaby „Zużycie AI”.
- `integration_outbox`: zadanie wysyłki (powiązanie lub przedmiot publikacji, rodzaj: utwórz / zaktualizuj / opublikuj, odcisk treści, stan, liczba prób, termin kolejnej próby, ostatni błąd po polsku, kto zlecił). Pobieranie `FOR UPDATE SKIP LOCKED`, ten sam wątek co operacje AI (ADR-20).
- `project_integration_settings` (albo kolumna JSON w `projects` — do wyboru w PR 1): domyślna przestrzeń i strona nadrzędna Confluence, klucz projektu Jira, słownik etykieta/komponent → krok.
- `external_links`: nowy rodzaj przedmiotu publikacji „zestawienie” (lista identyfikatorów artefaktów w powiązaniu) — rozszerzenie ograniczenia `subject`.
- `sources`: odnośnik do strony Confluence i rewizji w `meta` (bez nowej kolumny).

**Interfejs adaptera:** `list_containers()` (przestrzenie), `list_parents(container)` (strony nadrzędne), `create_item` z miejscem docelowym. Symulacja dostaje drugą stronę nadrzędną, żeby wybór był widoczny.

**Uprawnienia** (bez zmian zasad): pobieranie, sprawdzanie zmian, decyzje i publikacja — analityk (jak dziś); ustawienia integracji projektu — lider zespołu (`require_project_team_lead`); podgląd stanu i kolejki — czytelnik.

**Audyt:** nowe wpisy `integration.proposals_created`, `integration.queued`, `integration.sent`, `integration.failed`, `integration.conflict_resolved`, `integration.settings_changed` — z podsumowaniem po polsku. Akceptacja propozycji korzysta z istniejących wpisów skrzynki.

**Podział na dwa PR** (zasada dla dużych iteracji):

1. **Backend + API + testy:** migracja (w górę i w dół), serwisy, outbox, endpointy, kontrakt API, testy na PostgreSQL (w tym ponawianie i konflikt), dane przykładowe: 2–3 zgłoszenia z Jiry czekające jako propozycje i jedno powiązanie w stanie „zmiany w systemie”.
2. **Ekrany + e2e + zrzuty:** Integracje (Pobierz z Jiry, Sprawdź zmiany, kolejka wysyłki, ustawienia), Propozycje (karta z Jiry, karta konfliktu, filtr pochodzenia), Źródła → „Z Confluence”, okno publikacji, `frontend/e2e/iteracja-14.spec.ts` (bez zależności od innych plików — CI dzieli e2e na 3 części), `docs/zrzuty/iteracja-14/`, przewodnik (moduł integracji, ADR-30, iteracja 14), przegląd spójności nawigacji na koniec (zasada z iteracji 13).

Wersja 0.15.0 i CHANGELOG — raz, przy zamknięciu iteracji, osobnym PR.

**Gotowe, gdy** (na demo, tryb symulacji): „Pobierz z Jiry” daje propozycje storek z krokiem dobranym skryptem; „Symuluj zmianę w Jirze” + „Sprawdź zmiany” daje propozycję aktualizacji z różnicami zamiast cichego nadpisania; konflikt da się rozstrzygnąć w obie strony; strona Confluence daje propozycje jak wgrany plik; „Symuluj awarię” + „Wyślij do Jiry” pokazuje ponawianie i wysyłkę po przywróceniu; rejestr pytań i zestawienie storek publikują się pod wybraną stroną nadrzędną; backend, front, e2e i obraz Docker przechodzą.

## 6. Założenia do decyzji Jakuba

| # | Pytanie | Rekomendacja |
|---|---|---|
| Z14-1 | Iteracja 14 na symulacji, prawdziwe adaptery jako iteracja 15? | **Tak** (sekcja 2). Jakub zakłada witrynę Atlassian teraz (sekcja 3). Alternatywa: adaptery już w 14 jako trzeci PR |
| Z14-2 | Import z Jiry i przyjmowanie zmian tylko przez skrzynkę propozycji (przyciski „Importuj do AWB” i „Przyjmij zmiany z Jiry” znikają)? | **Tak** — jedno miejsce decyzji (ADR-02). „Powiąż z istniejącym” i „Wyślij do Jiry” zostają |
| Z14-3 | Które zgłoszenia z Jiry stają się propozycjami? | **Story** domyślnie; epiki, zadania i błędy do wyboru filtrem przy pobieraniu |
| Z14-4 | Zmiany po stronie systemu: przycisk „Sprawdź zmiany” czy odpytywanie w tle? | **Przycisk** — przewidywalne, bez kosztu, bez webhooków |
| Z14-5 | Konflikt: trzy decyzje (wersja z Jiry / wersja AWB i wyślij / popraw i akceptuj)? | **Tak** |
| Z14-6 | Propozycje z integracji jako `origin = integration` bez operacji AI (ADR-30, migracja)? | **Tak** — „Zużycie AI” liczy tylko AI |
| Z14-7 | Outbox także w trybie symulacji (wysyłka nie od razu, tylko przez kolejkę)? | **Tak** — demo pokazuje ponawianie; w symulacji wątek wysyła w ciągu sekund |
| Z14-8 | Strona Confluence tylko jako źródło (import strony wprost do biblioteki znika)? | **Tak** — reguły i pojęcia ze strony przychodzą jako propozycje z cytatem, jak z transkryptu. **Przyjęte przez Jakuba 2026-12-20** (wariant „dołącz stronę jako odnośnik” odrzucony — zostaje samo źródło) |
| Z14-9 | Publikacja (uwaga 122): cztery rodzaje treści, miejsce = przestrzeń + strona nadrzędna, domyślne miejsce ustawia lider zespołu? | **Tak** |
| Z14-10 | Teams zostaje symulacją na stałe (także po iteracji 15)? | **Tak** — prawdziwy Teams wymaga płatnego Microsoft 365 i aplikacji w Entra ID |
| Z14-11 | Długie transkrypty (uwaga 69): w iteracji 14 czy po oddaniu? | **Po oddaniu** — strony i transkrypty z symulacji mieszczą się w limicie; komunikat 422 zostaje |
| Z14-12 | Kryteria akceptacji w prawdziwej Jirze (iteracja 15): osobne pole czy sekcja opisu? | **Sekcja opisu domyślnie**, osobne pole opcjonalnie (zmienna z identyfikatorem pola) — nie wymaga konfiguracji Jiry |
| Z14-13 | Podział: PR 1 backend + API, PR 2 ekrany + e2e; jedna migracja; ADR-30? | **Tak** |

Pakiet B jakości ekstrakcji (uwaga 126) — decyzja „przy planie iteracji 14”: patrz backlog niżej.

## 7. Wszystkie otwarte wpisy backlogu (`docs/iteracje.md`, stan na `main` 0.14.0)

Wpisy, które nie są „zrobione” ani „odrzucone”. Rekomendacja — propozycja, decyduje Jakub. Statusy w tabeli backlogu zmienione według tej kolumny po akceptacji Jakuba (2026-12-20).

| # | Wpis (skrót) | Stan dziś | Rekomendacja |
|---|---|---|---|
| 2 | Zewnętrzna baza PostgreSQL jako źródło danych | po oddaniu | bez zmian |
| 5 | Wdrożenie na infrastrukturze UE (OVH) | daleki backlog | bez zmian |
| 14 | Import danych: Jira/Confluence — iteracja 14; CSV/XLSX, BPMN — po oddaniu | zaplanowana | część Jira/Confluence **zrobiona w iteracji 14** (I-1, I-5); reszta bez zmian |
| 36 | AI Coach (reszta; tokeny i panel zużycia zrobione) | częściowo zrobiona | bez zmian (po oddaniu) |
| 37 | Nowe skille: pakiet na warsztat, AC → scenariusze, komunikat o zmianie, Compliance | zaplanowana (iteracja 16) | bez zmian |
| 38 | Eksport do Obsidiana | po oddaniu | bez zmian |
| 69 | Długie transkrypty (okna) | iteracja 14 albo po oddaniu | **po oddaniu** (Z14-11) |
| 70 | DOCX i PDF jako źródła | po oddaniu | bez zmian |
| 72 | Ocena ekstrakcji — pozostałe nagrania symulacji | częściowo zrobiona | bez zmian (sprawdzić przy oddaniu, iteracja 18) |
| 73 | Odpowiedzi na pytania jako czwarty rodzaj propozycji | po oddaniu (z pakietem B) | bez zmian |
| 82 | Progi oceny ekstrakcji | nowa (Jakub, po teście zestawu 09) | zostaje dla Jakuba — wymaga testu na Gemini (razem z 90) |
| 84 | Eksport ocen z aplikacji | po oddaniu | bez zmian |
| 87 | Pytania do biznesu dla storki z kryterium-założenia | po oddaniu | bez zmian |
| 88 | Poprawka storki po zmianie reguły (AI) | po oddaniu | **iteracja 16** (decyzja Jakuba 2026-12-20 — była w pierwotnym planie iteracji 10) |
| 89 | Podział storki, scenariusze testowe z AC, reguły jakości zespołu… | scenariusze — iteracja 16, reszta po oddaniu | bez zmian |
| 90 | Ręczny test na prawdziwym Gemini i faktyczny limit | nowa (Jakub) | przed oddaniem — **warto zrobić w tym samym kroku co zmienne z uwagi 97** |
| 92 | Ewaluacje skilli gap/quality/consistency | iteracja 16 | bez zmian |
| 94 | „Zaproponuj regułę (AI)” | po oddaniu | **iteracja 16** (decyzja Jakuba 2026-12-20 — była w pierwotnym planie iteracji 11) |
| 95 | Opis adapterów Bedrock i Vertex | po oddaniu | **iteracja 18** — akapit w dokumencie, bez kodu (decyzja Jakuba 2026-12-20) |
| 96 | Porównanie Flash i Flash-Lite (Jakub, z kluczem) | nowa (Jakub) | przed oddaniem; wynik do przewodnika w iteracji 18 |
| 97 | Zmienne Rendera dla routingu modeli (Jakub) | nowa (Jakub) | przed oddaniem — **odnośnik w sekcji 3, p. 7** (ten sam panel co Atlassian) |
| 99 | Zapasowy dostawca AI na demo (Mistral) | backlog | bez zmian — **tylko odnośnik** w sekcji 3, p. 7; decyzja Jakuba, czy ustawić przed oddaniem |
| 122 | Wybór, co i gdzie publikować w Confluence | zaplanowana (iteracja 14) | **w zakresie: I-7** (Z14-9) |
| 126 | Pakiet B: „powiąż z istniejącym” i pytania procesu bez storki | po oddaniu albo po iteracji 14 | **po oddaniu** — zmienia model propozycji równolegle z ADR-30; po iteracji 14 lepiej domknąć zaplanowane 15–18 |
| 127 | Pakiet C: trzy wywołania modelu | po oddaniu | bez zmian |
| 130 | Decyzja o zamrożeniu zakresu, iteracja 13 | przyjęta | **zamknąć jako zrobione** — iteracja 13 scalona (0.14.0) |
| 131 | Plan iteracji 14 (ten dokument) | nowa | przyjęta 2026-12-20, kod — iteracja 14 |

Po iteracji 14 zostają zaplanowane: 15 (adaptery), 16 (skille), 17 (MCP), 18 (oddanie). Wpisy dla Jakuba przed oddaniem: 82, 90, 96, 97 i decyzja w sprawie 99.
