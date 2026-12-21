# Iteracja 15 — prawdziwe adaptery Jira Cloud i Confluence Cloud (propozycja zakresu)

**Stan:** przyjęta — Jakub 2026-12-21 19:12: wszystkie założenia Z15-1…Z15-11 według rekomendacji (uwaga 132 → iteracja 16). Kod — iteracja 15, dwa PR. **Data:** 2026-12-21. **Baza:** `main` po iteracji 14 (0.15.0, PR 57).
**Wykonał:** Claude, model Opus 5.5. **Agenci pomocniczy:** nie używano (sam dokument planu, bez zmian w kodzie).

Źródła planu: sekcja 11 dokumentu głównego (wiersz 15), `docs/plan/iteracje-8-plus.md` (opis „Iteracja 13 — Prawdziwe adaptery”, po przesunięciu = 15), `docs/plan/iteracja-14-integracje.md` (Z14-1, Z14-10, Z14-12 i sekcja 3 „Co Jakub musi zrobić”), ADR-13, ADR-21, ADR-30, backlog (`docs/iteracje.md`). Zasada Jakuba z 2026-12-20: nie dokładamy pomysłów spoza planu, zaplanowanego rozwoju nie obcinamy. Ten zakres to dokładnie wiersz 15 planu: adaptery REST za tym samym interfejsem co symulacja, konfiguracja per projekt, testy kontraktu. Nic poza tym nie dochodzi; to, co niżej wygląda na „ekran”, to minimum potrzebne, żeby prawdziwe połączenie dało się włączyć i sprawdzić bez konsoli.

## 1. Gdzie jesteśmy dziś (stan kodu na `main`)

| Obszar | Dziś | Co zmienia iteracja 15 |
|---|---|---|
| Adaptery | `integrations/base.py` (interfejs), `mock.py` (Jira, Confluence, Teams w bazie), `registry.py`: `AWB_INTEGRATIONS_MODE=mock\|off` | Nowe klasy `JiraCloudAdapter` i `ConfluenceCloudAdapter` (REST, `httpx`). Teams zostaje symulacją (Z14-10) |
| Wybór adaptera | Jeden tryb dla całej aplikacji; `get_adapter(session, system, workspace_id)` | Tryb **per projekt** (symulacja / Atlassian Cloud) — Z15-1. Wywołania w serwisach dostają projekt zamiast przestrzeni (ok. 10 miejsc) |
| Klucz w Jirze | Klucz projektu AWB (`KRED`) = klucz projektu w Jirze | Osobne pole `jira_project_key` w ustawieniach integracji projektu (domyślnie klucz AWB) |
| Kryteria akceptacji | Symulacja trzyma je w polu `customfield_10100` | W prawdziwej Jirze — sekcja „Kryteria akceptacji” w opisie (Z14-12 przyjęte), opcjonalnie własne pole |
| Rewizja zgłoszenia | Licznik w tabeli `mock_external_records` | Jira nie ma numeru wersji — rewizja wyliczana skryptem (Z15-4) |
| Skrzynka propozycji, outbox, konflikty | Działają na symulacji (ADR-30) | **Bez zmian** — to był powód, dla którego outbox powstał przed adapterami |
| Ekran Integracje | Znacznik „symulacja”, „Symuluj awarię”, „Symuluj zmianę” | W projekcie na Atlassian: znacznik „Jira Cloud” / „Confluence Cloud”, bez przycisków symulacji, plus „Sprawdź połączenie” |

**Migracja bazy: nie jest potrzebna.** Tryb i klucz Jiry trafiają do istniejącej kolumny `projects.integration_settings` (JSONB), rewizja mieści się w dzisiejszym `Integer`.

## 2. Co Jakub musi zrobić po swojej stronie

To są kroki, których Claude nie zrobi za Ciebie — wymagają Twojego konta i panelu Render. Kroki 1–5 nie zależą od kodu i można je zrobić od razu; krok 6 dopiero po scaleniu iteracji.

1. **Osobne konto Atlassian tylko do demo** (inny e-mail niż służbowy). Powód: klasyczny token API ma wszystkie uprawnienia konta we wszystkich witrynach, do których konto ma dostęp. Jeśli to samo konto widzi Jirę pracodawcy, token z Rendera też by ją widział.
2. **Darmowa witryna Atlassian Cloud** z Jira i Confluence (plan Free), np. `awb-demo.atlassian.net`. Język witryny: **angielski** (nazwy typów zgłoszeń „Story”, „Bug”… są wtedy przewidywalne; adapter rozpozna też polskie, ale mniej pewnie — Z15-6).
   **Uwaga:** darmowa witryna nieużywana przez ok. 120 dni jest wyłączana i potem usuwana (zgłoszenia użytkowników na forum Atlassian). Do oddania w styczniu to nie grozi, ale warto zalogować się raz na kilka tygodni.
3. **Jira:** projekt Scrum „zarządzany przez firmę” (company-managed), klucz np. `KRED`. Pola „Kryteria akceptacji” nie trzeba dodawać — kryteria pójdą jako sekcja opisu.
   Dla demo: **4–5 zgłoszeń typu Story** ręcznie, z etykietą `scoring` przy jednym (żeby było widać dobór kroku skryptem). Gotowe treści do skopiowania przygotuje PR iteracji (Z15-9).
4. **Confluence:** przestrzeń np. `KRED` i strona „Analiza — AWB”, pod którą AWB będzie publikować; najlepiej jedna strona z tekstem wymagań (np. regulamin promocji) jako źródło do ekstrakcji.
5. **Token API:** id.atlassian.com → Security → API tokens → „Create API token” (**klasyczny, bez zakresów** — Z15-3). Ważność: do końca lutego 2027 (Atlassian pozwala na 1–365 dni). Token wklejasz **tylko** w panelu Render, nigdy w czacie, w repozytorium ani w ustawieniach sesji Claude.
6. **Zmienne w Renderze** (panel → Environment; `render.yaml` bez zmian):
   - `AWB_ATLASSIAN_BASE_URL` = `https://awb-demo.atlassian.net` (jeden adres dla Jiry i Confluence; Confluence to `…/wiki`, adapter dopisze sam),
   - `AWB_ATLASSIAN_EMAIL` = e-mail konta demo,
   - `AWB_ATLASSIAN_API_TOKEN` = token z kroku 5,
   - `AWB_INTEGRATIONS_MODE=live` — **dopiero po scaleniu iteracji 15**. Tryb `live` nie przełącza niczego sam: pozwala administratorowi przełączyć wybrany projekt na Atlassian (Z15-1). Projekt KRED z danymi demo zostaje na symulacji.
7. **Po wdrożeniu:** jako administrator → Ustawienia → projekt → „Integracje: Atlassian Cloud” → „Sprawdź połączenie”. Ekran powie po polsku, czy token działa, czy projekt Jiry i przestrzeń Confluence istnieją i czy konto może w nich pisać.

**Przy okazji, w tym samym panelu Render** (tylko przypomnienie, nie zakres iteracji): zmienne routingu modeli (uwaga 97) i — jeśli zdecydujesz — zapasowy dostawca AI (uwaga 99).

**Czego nie potrzebujesz:** płatnego planu, aplikacji w Atlassian Developer Console, OAuth, webhooków, dostępu sesji Claude do Twojej witryny (Z15-8).

## 3. Zakres iteracji 15

### Must have

| # | Funkcja | Na czym polega |
|---|---|---|
| A-1 | **Adapter Jira Cloud** | REST API v3 przez `httpx`, uwierzytelnienie e-mail + token (Basic). Odczyt: wyszukiwanie JQL przez **`/rest/api/3/search/jql`** (stary `/search` został przez Atlassian usunięty — zwraca 410) ze stronicowaniem `nextPageToken`, pobranie zgłoszenia, listy typów zgłoszeń projektu. Zapis: utworzenie Story, aktualizacja tytułu i opisu, komentarz „Zaktualizowano z AWB…”. **Status, sprint i osoba w Jirze — tylko do odczytu** (ADR-13) |
| A-2 | **Opis w formacie ADF** | Jira v3 przyjmuje i zwraca opis jako ADF (JSON). Konwersja skryptem w obie strony (ADR-15): HTML/tekst AWB → ADF (akapity, nagłówki, listy, pogrubienie, odnośniki; reszta jako tekst) i ADF → tekst do porównań. Kryteria akceptacji: sekcja „Kryteria akceptacji” (nagłówek + lista punktowana) w opisie; przy odczycie skrypt wydziela ją z powrotem na listę (Z14-12). Opcjonalnie `AWB_JIRA_AC_FIELD` = identyfikator własnego pola |
| A-3 | **Adapter Confluence Cloud** | REST API v2 (`/wiki/api/v2/…`): przestrzenie (klucz → identyfikator), strony przestrzeni i strony nadrzędne (wybór „gdzie”, ADR-30), pobranie strony w formacie `storage`, utworzenie strony pod wskazanym rodzicem, aktualizacja z numerem wersji +1. Rewizja = `version.number` (jak w symulacji). Treść AWB → XHTML formatu `storage` skryptem (domknięte znaczniki, bez makr) |
| A-4 | **Tryb per projekt** (Z15-1) | `AWB_INTEGRATIONS_MODE=off\|mock\|live`. W `live` administrator przełącza projekt w panelu Ustawienia na „Atlassian Cloud” (zapis w `integration_settings.mode`, wpis audytu `integration.mode_changed`). Przełączenie tylko, gdy projekt nie ma powiązań, otwartych zadań kolejki ani czekających propozycji z integracji (inaczej 409 z wyjaśnieniem) — żeby powiązania z symulacji nie wskazywały na nieistniejące zgłoszenia. Teams zawsze symulacja |
| A-5 | **Błędy po polsku i ponawianie** | 429, 5xx, przekroczony czas → `IntegrationUnavailable` (outbox ponawia; nagłówek `Retry-After` przesuwa termin próby). 401 → „Token Atlassian wygasł albo jest nieprawidłowy — administrator musi wkleić nowy w ustawieniach serwera” (bez ponawiania). 403 → brak uprawnień konta do projektu/przestrzeni. 400 → odrzucenie z polskim podsumowaniem (pole + powód). 404 → „zgłoszenie / strona nie istnieje albo została usunięta”. Token nigdy w logach ani w komunikatach |
| A-6 | **„Sprawdź połączenie”** | Przycisk dla administratora (i podgląd dla lidera zespołu) w ustawieniach integracji projektu: kto jest zalogowany (`/myself`), czy projekt Jiry i przestrzeń Confluence istnieją, czy typ „Story” jest dostępny, czy konto może tworzyć zgłoszenia i strony. Wynik jako lista kontrolna po polsku. Bez tego Jakub nie miałby jak sprawdzić konfiguracji na Renderze (darmowy Render nie ma konsoli) |
| A-7 | **Testy kontraktu bez sieci** | Te same testy kontraktu dla symulacji i REST (wzorem testu kontraktu dostawców AI z iteracji 11): `httpx.MockTransport` z nagranymi odpowiedziami w `backend/tests/fixtures/atlassian/` (kształty z dokumentacji Atlassian, dane fikcyjne). Przypadki: pobranie z JQL i stronicowanie, ADF w obie strony z kryteriami, utworzenie i aktualizacja, 401/403/404/429 z `Retry-After`, konflikt tytułu strony w Confluence. CI nigdy nie łączy się z Atlassian |
| A-8 | **Ekran: znaczniki trybu** | Projekt na Atlassian: znacznik „Jira Cloud” / „Confluence Cloud” zamiast „symulacja”, odnośniki do prawdziwych zgłoszeń i stron, bez „Symuluj awarię / zmianę / Przywróć dane”. Wpisy historii bez dopisku „(symulacja)” |

### Should have

| # | Funkcja | Na czym polega |
|---|---|---|
| A-9 | Treści zgłoszeń do demo | Plik `docs/demo/atlassian-dane-demo.md`: 4–5 Story i strona Confluence do skopiowania ręcznie (Z15-9) |
| A-10 | Przewodnik i scenariusz demo | Przewodnik (`/przewodnik`): moduł integracji „symulacja albo Atlassian Cloud”, ADR-31, iteracja 15; w scenariuszu demo krok „ta sama skrzynka, prawdziwa Jira” |

### Poza zakresem (z uzasadnieniem)

- Prawdziwy Teams — symulacja na stałe (Z14-10).
- OAuth 2.0 / aplikacja Atlassian, webhooki, odpytywanie w tle — zmiany sprawdza analityk przyciskiem (Z14-4); token wystarcza dla jednej witryny demo.
- Tokeny w bazie, osobne konto Atlassian na projekt — jedno połączenie na instalację, w zmiennych środowiska (Z15-2).
- Mapowanie osób AWB ↔ konta Jiry (accountId), zmiana statusu i sprintu w Jirze — ADR-13: realizacja żyje w Jirze.
- Ładowanie danych demo do Jiry przyciskiem lub skryptem — instrukcja ręczna wystarczy (Z15-9).
- Podpowiedź kroku przez AI (uwaga 132) — decyzja w Z15-10.

## 4. Projekt techniczny (skrót)

**ADR-31 (proponowany): Prawdziwe adaptery Atlassian Cloud — tryb per projekt, sekrety w środowisku.** Numer sprawdzony: ostatni na `main` to ADR-30, otwartych PR brak. Treść: (1) Jira i Confluence Cloud przez REST z tokenem API konta technicznego, jedno połączenie na instalację; (2) tryb integracji wybierany per projekt przez administratora, `AWB_INTEGRATIONS_MODE=live` tylko na to pozwala; (3) rewizja Jiry liczona skryptem; (4) opis w ADF i kryteria jako sekcja opisu; (5) CI bez sieci — kontrakt na nagranych odpowiedziach. Uzupełnia ADR-21 i ADR-30, niczego w nich nie zmienia.

**Pliki:**

- `integrations/atlassian/http.py` — wspólny klient: adres z konfiguracji (tylko `https://*.atlassian.net` — ochrona przed podstawieniem adresu), Basic auth, limit czasu 10 s, mapowanie kodów HTTP na wyjątki z `base.py`, odczyt `Retry-After`.
- `integrations/atlassian/jira.py`, `confluence.py` — adaptery; `adf.py` — konwersja ADF ↔ HTML/tekst i wydzielanie kryteriów; `storage.py` — HTML → XHTML formatu `storage`.
- `integrations/registry.py` — `get_adapter(session, system, project)`: tryb z `integration_settings.mode` projektu; Teams zawsze `MockTeams`; symulacja dalej per przestrzeń.
- `services/integration_proposals.py` — `settings_of` / `update_settings`: pola `mode` (tylko administrator), `jira_project_key`; walidacja przełączenia (A-4).
- `api/routes/integrations.py` — `POST …/integrations/check-connection` (A-6), zmiana trybu w istniejącym `PUT` ustawień.
- `config.py` — `integrations_mode: Literal["mock", "off", "live"]`, `atlassian_base_url`, `atlassian_email`, `atlassian_api_token` (`SecretStr`), `jira_ac_field`.
- Front: ustawienia integracji (tryb, klucz Jiry, „Sprawdź połączenie”), znaczniki trybu, ukrycie przycisków symulacji — `pages/Integrations.tsx`, `pages/Admin.tsx`.

**Uprawnienia** (bez zmian zasad): tryb integracji projektu — administrator systemu (`require_structure_admin`, to konfiguracja struktury, a nie treść); klucz Jiry, typy zgłoszeń, słownik kroków i miejsce publikacji — lider zespołu (jak dziś); „Sprawdź połączenie” — administrator i lider; reszta jak w ADR-30.

**Audyt:** nowy wpis `integration.mode_changed` („Projekt KRED przełączono na Atlassian Cloud (awb-demo.atlassian.net)”); `integration.connection_checked` tylko przy wyniku negatywnym. Pozostałe wpisy z ADR-30 bez zmian.

**Podział na dwa PR** (zasada dla dużych iteracji):

1. **Adaptery + API + testy:** klient HTTP, adaptery, ADF i `storage`, tryb per projekt, „Sprawdź połączenie” w API, testy kontraktu i testy przełączania trybu na PostgreSQL. Po scaleniu nic się nie zmienia na demo (domyślnie symulacja).
2. **Ekran + e2e + dokumenty:** ustawienia trybu i „Sprawdź połączenie”, znaczniki trybu, `frontend/e2e/iteracja-15.spec.ts` (na symulacji: przełącznik trybu zablokowany przy istniejących powiązaniach, widok ustawień; bez prawdziwej sieci), zrzuty `docs/zrzuty/iteracja-15/`, przewodnik, `docs/dev/*`, ADR-31, A-9.

Wersja 0.16.0 i CHANGELOG — raz, przy zamknięciu iteracji, osobnym PR.

**Gotowe, gdy:** testy kontraktu przechodzą dla symulacji i adapterów REST; backend, front, e2e i obraz Docker przechodzą w CI; na Renderze, po krokach z sekcji 2, projekt przełączony na Atlassian: „Pobierz z Jiry” daje propozycje z prawdziwych zgłoszeń, przyjęta storka po zmianie w AWB i „Wyślij do Jiry” zmienia prawdziwe zgłoszenie, edycja opisu w Jirze + „Sprawdź zmiany” daje propozycję aktualizacji, publikacja zestawienia tworzy stronę w Confluence pod wybraną stroną nadrzędną, a strona Confluence daje propozycje jak wgrany plik. Ostatni punkt sprawdza Jakub na Renderze (sekcja „Jak sprawdzić” w PR 2).

## 5. Ryzyka

| Ryzyko | Co z nim robimy |
|---|---|
| Testy kontraktu na odpowiedziach z dokumentacji mogą minąć się z prawdziwą witryną (np. inne pola) | „Sprawdź połączenie” i scenariusz „Jak sprawdzić” na Renderze; poprawki jako uwagi do PR 2. Opcja: nagranie odpowiedzi z witryny (Z15-8, wariant B) |
| Token wygaśnie przed oddaniem | Ważność do końca lutego; komunikat 401 mówi, co zrobić; projekt można przełączyć z powrotem na symulację (gdy nie ma powiązań — albo nowy projekt demo) |
| Limit zapytań Atlassian (429) | Ruch z tokenem API podlega limitom „burst”, nie nowym limitom punktowym z 2026 r.; outbox i tak ponawia z `Retry-After`. Pobieranie: maks. 200 zgłoszeń na raz (Z15-5) |
| Wolna odpowiedź Atlassian w żądaniu HTTP („Pobierz z Jiry”) | Limit czasu 10 s, komunikat „spróbuj ponownie”; wysyłka i tak idzie przez kolejkę w tle |
| Nazwy typów zgłoszeń zależne od języka witryny | Witryna po angielsku + tabela EN/PL w adapterze (Z15-6) |
| Stronicowanie `search/jql` — zgłoszone przypadki niekończącego się `nextPageToken` | Twardy limit stron i liczby zgłoszeń w adapterze |

## 6. Założenia do decyzji Jakuba

| # | Pytanie | Rekomendacja |
|---|---|---|
| Z15-1 | Gdzie przełączać symulację na prawdziwy system: cała aplikacja czy **projekt**? | **Projekt** (administrator w Ustawieniach, dopiero gdy serwer ma `live` i dane Atlassian). Demo KRED zostaje na symulacji — z awarią na żądanie i powtarzalnymi testami e2e — a obok można założyć projekt na prawdziwej Jirze. Alternatywa: przełącznik globalny (prościej, ale demo traci symulację i dane przykładowe wskazywałyby na nieistniejące zgłoszenia) |
| Z15-2 | Połączenie (adres, e-mail, token): jedno na instalację w zmiennych środowiska czy per projekt w bazie? | **Jedno, w zmiennych środowiska** — bez przechowywania sekretów w bazie (szyfrowanie, rotacja, audyt to osobny temat). Per projekt w bazie — po oddaniu, jeśli kiedyś |
| Z15-3 | Token klasyczny czy z zakresami (scoped)? | **Klasyczny** na osobnym koncie demo (krok 1). Token z zakresami wymaga adresu `api.atlassian.com/ex/{jira\|confluence}/{cloudId}` i listy zakresów — adapter może go obsłużyć później zmianą adresu bazowego |
| Z15-4 | Rewizja zgłoszenia w Jirze (Jira nie ma numeru wersji) | **Liczba wpisów historii zmian zgłoszenia + 1** (z `changelog.total`) — rośnie przy każdej zmianie, mieści się w obecnej kolumnie i czyta się jak „wersja 7”. O tym, czy zmieniła się treść, i tak decyduje odcisk treści (`remote_hash`), więc zmiana samego statusu nie tworzy propozycji. Alternatywa: znacznik czasu `updated` (wymaga migracji kolumny i jest nieczytelny w komunikatach) |
| Z15-5 | Ile zgłoszeń pobiera „Pobierz z Jiry”? | **Maks. 200** najnowszych z wybranych typów, bez już powiązanych; komunikat, gdy jest ich więcej |
| Z15-6 | Typy zgłoszeń: jak rozpoznać „Story” w witrynie po polsku? | **Witryna po angielsku** + tabela nazw EN/PL w adapterze (Story/Historyjka, Epic/Epik, Task/Zadanie, Bug/Błąd); „Sprawdź połączenie” ostrzeże, gdy typu nie znajdzie |
| Z15-7 | API Jiry v3 (opis w ADF) czy v2 (opis jako tekst w składni wiki)? | **v3 z konwersją ADF skryptem** — v3 jest wersją rozwijaną przez Atlassian, a konwersja jest deterministyczna i testowalna. v2 nadal działa, ale składnia wiki to osobny format do utrzymania |
| Z15-8 | Czy dać sesji Claude dostęp do witryny demo (host `*.atlassian.net` w ustawieniach sieci środowiska + token jako sekret środowiska), żeby nagrać prawdziwe odpowiedzi do testów? | **Nie** — token zostaje tylko w Renderze, nagrania z dokumentacji Atlassian, a zgodność z prawdziwą witryną sprawdza „Sprawdź połączenie” i Twój przegląd na Renderze. Wariant B (dostęp na czas iteracji, potem usunięcie tokenu) daje pewniejsze testy, ale token trafia do kolejnego miejsca |
| Z15-9 | Dane demo w prawdziwej Jirze: ręcznie czy przyciskiem / skryptem? | **Ręcznie, według gotowej instrukcji** (A-9) — 4–5 zgłoszeń to kilka minut, a przycisk zapisujący hurtowo do zewnętrznego systemu to nowa funkcja spoza planu |
| Z15-10 | Uwaga 132 (I-8): „Zaproponuj kroki (AI)” dla propozycji z Jiry bez dopasowanego kroku — kiedy? | **Iteracja 16**, razem z innymi operacjami AI w aplikacji (skille projektu): ta sama warstwa AI, ewaluacje i limit dzienny. Iteracja 15 zostaje „czysto sieciowa”, bo ryzyko leży po stronie Atlassian. Warianty: (B) iteracja 15 jako should-have — w prawdziwej Jirze etykiet bywa mniej, więc podpowiedź byłaby przydatniejsza; (C) po oddaniu — mniej pracy przed terminem |
| Z15-11 | Podział: PR 1 adaptery + API + testy, PR 2 ekran + e2e + dokumenty; bez migracji; ADR-31? | **Tak** |

## 7. Wszystkie otwarte wpisy backlogu (`docs/iteracje.md`, stan na `main` 0.15.0)

Wpisy, które nie są „zrobione” ani „odrzucone”, oraz te, których status jest już nieaktualny. Rekomendacje przyjęte przez Jakuba 2026-12-21; statusy w tabeli backlogu zmienione według tej kolumny.

| # | Wpis (skrót) | Stan dziś | Rekomendacja |
|---|---|---|---|
| 2 | Zewnętrzna baza PostgreSQL jako źródło danych | po oddaniu | bez zmian |
| 5 | Wdrożenie na infrastrukturze UE (OVH) | daleki backlog | bez zmian |
| 14 | Import danych: CSV/XLSX, BPMN (Jira i Confluence zrobione w iteracji 14) | po oddaniu | bez zmian; część Jira/Confluence **zamknąć jako zrobioną** |
| 36 | AI Coach (reszta; tokeny i panel zużycia zrobione) | częściowo zrobiona | bez zmian (po oddaniu) |
| 37 | Nowe skille: pakiet na warsztat, AC → scenariusze, komunikat o zmianie, Compliance | zaplanowana (iteracja 16) | bez zmian |
| 38 | Eksport do Obsidiana | po oddaniu | bez zmian |
| 69 | Długie transkrypty (okna) | po oddaniu (Z14-11) | bez zmian |
| 70 | DOCX i PDF jako źródła | po oddaniu | bez zmian |
| 72 | Ocena ekstrakcji — pozostałe nagrania symulacji | częściowo zrobiona | bez zmian (sprawdzić przy oddaniu, iteracja 18) |
| 73 | Odpowiedzi na pytania jako czwarty rodzaj propozycji | po oddaniu (z pakietem B) | bez zmian |
| 82 | Progi oceny ekstrakcji | nowa (Jakub, po teście zestawu 09) | zostaje dla Jakuba — wymaga testu na Gemini (razem z 90) |
| 83 | Porównanie wielu uruchomień i modeli (reszta) | częściowo zrobiona | bez zmian (po oddaniu) |
| 84 | Eksport ocen z aplikacji | po oddaniu | bez zmian |
| 87 | Pytania do biznesu dla storki z kryterium-założenia | po oddaniu | bez zmian |
| 88 | Poprawka storki po zmianie reguły (AI) | iteracja 16 | bez zmian |
| 89 | Podział storki, scenariusze testowe z AC, reguły jakości zespołu… | scenariusze — iteracja 16, reszta po oddaniu | bez zmian |
| 90 | Ręczny test na prawdziwym Gemini i faktyczny limit | nowa (Jakub) | przed oddaniem — **w tym samym kroku co zmienne z uwagi 97 i Atlassian (sekcja 2, p. 6)** |
| 92 | Ewaluacje skilli gap/quality/consistency | iteracja 16 | bez zmian |
| 94 | „Zaproponuj regułę (AI)” | iteracja 16 | bez zmian |
| 95 | Opis adapterów Bedrock i Vertex | iteracja 18 | bez zmian |
| 96 | Porównanie Flash i Flash-Lite (Jakub, z kluczem) | nowa (Jakub) | przed oddaniem; wynik do przewodnika w iteracji 18 |
| 97 | Zmienne Rendera dla routingu modeli (Jakub) | nowa (Jakub) | przed oddaniem — **ten sam panel co Atlassian** (sekcja 2) |
| 99 | Zapasowy dostawca AI na demo (Mistral) | backlog | bez zmian — decyzja Jakuba, czy ustawić przed oddaniem |
| 126 | Pakiet B: „powiąż z istniejącym” i pytania procesu bez storki | po oddaniu | bez zmian |
| 127 | Pakiet C: trzy wywołania modelu | po oddaniu | bez zmian |
| **132** | **„Zaproponuj kroki (AI)” dla propozycji z Jiry (I-8)** | **nowa — do decyzji** | **iteracja 16** (Z15-10); warianty: iteracja 15 albo po oddaniu |
| 133 | Plan iteracji 15 (ten dokument) | nowa | do decyzji Jakuba (Z15-1…Z15-11) |

Poprawione w tym PR, bo stan w tabeli był nieaktualny (fakty, nie decyzje): 81 (poprawka jakości wydana w 0.10.1), 122 (zrobiona w iteracji 14, PR 56), 125 (pakiet A scalony, PR 49), 131 (iteracja 14 zamknięta, 0.15.0).

Po iteracji 15 zostają zaplanowane: 16 (skille analityczne + uwagi 88, 92, 94 i — według rekomendacji — 132), 17 (MCP), 18 (oddanie). Wpisy dla Jakuba przed oddaniem: 82, 90, 96, 97, decyzja w sprawie 99 oraz kroki Atlassian z sekcji 2. Przegląd z poprawkami — po iteracji 15 albo 16 (decyzja Jakuba z 2026-12-21).
