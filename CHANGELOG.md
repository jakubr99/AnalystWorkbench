# Historia zmian

Wersjonowanie: `MAJOR.MINOR.PATCH` — **MINOR** rośnie z każdą iteracją, **PATCH** przy poprawkach między iteracjami, **1.0.0** oznacza pierwszą wersję produkcyjną. Wersja jest widoczna w stopce aplikacji. Szczegóły iteracji i backlog uwag: `docs/iteracje.md`.

## 0.19.3 — uwagi z testów przed oddaniem (2026-12-27, ADR-39)

Poprawki między iteracjami, bez numeru iteracji: PR 89–93. Bez migracji. Szczegóły i „Jak sprawdzić”: `docs/iteracje.md`.

- **Licznik storek na tablicy:** „Wszystkie statusy”, liczby przy statusach i „Moje storki” obejmują też storki bez kroku — zgadzają się z „Widać X z Y”.
- **Podpowiedzi „#” w edytorze:** pojawiają się także, gdy lista artefaktów wczyta się już po wpisaniu znaku.
- **Pomiary AI i progi ekstrakcji:** dziesięć akcji sprawdzonych na prawdziwym Gemini, porównanie modeli i progi akceptacji oceny (`docs/pomiary/`).
- **Odświeżanie po wysyłce do Jiry i Confluence:** powiązanie i klucz zgłoszenia pojawiają się bez przeładowania strony, także po zamknięciu panelu storki zaraz po przekazaniu i przy ponowieniu wysyłki.
- **Klucz z Jiry przy storkach (ADR-39):** obok klucza storki widać klucz zgłoszenia z odnośnikiem do Jiry; wyszukiwarka na tablicy znajduje storkę po obu kluczach.
- **Hasło dla gościa:** nowa zmienna `AWB_GUEST_PASSWORD` — osobne hasło dla loginu `guest` (np. dla prowadzącego), które można zmienić bez ruszania hasła demo.

## 0.19.2 — poprawki po przeglądzie 0.19.1 i nowy przewodnik (2026-12-26, ADR-35, ADR-36, ADR-37, ADR-38)

Poprawki między iteracjami, bez numeru iteracji: PR 81–87. Dwie migracje: `b4d1e7a2c9f6` (`ai_operations.model_calls`, PR 81) i `c3f8a1d6e4b7` (dziennik bez klucza obcego do przestrzeni, tabela `deleted_objects`, PR 82); żadna nie usuwa danych. Szczegóły i „Jak sprawdzić”: `docs/iteracje.md`.

### Zużycie AI (PR 81)

- **Liczone wszystkie próby:** `model_calls` zapisuje próby w podziale na modele; dzienny limit i panel „Zużycie AI” liczą z tego, więc próba na modelu zapasowym trafia do jego limitu. Próba liczy się przed wysłaniem (przekroczony czas też, brak połączenia nie).
- **Nieudane próby** (np. 503): szacunek tokenów wejścia pokazywany osobno, poza sumą i kosztem; tokeny z odpowiedzi odrzuconej są zapisywane; operacja przerwana restartem ma co najmniej 1 zapytanie.

### Trwałe usuwanie struktury (PR 82, ADR-35)

- **Administrator może trwale usunąć przestrzeń, projekt i proces** (zmienia „wycofywanie bez usuwania” z ADR-18). Okno potwierdzenia pokazuje, co zniknie, i wymaga przepisania nazwy (sprawdza ją też serwer). Projekt znika z treścią, a elementy wspólne przestrzeni zostają; proces z krokami i przypiętymi storkami, a biblioteka, źródła i sprinty zostają. Zespoły, konta, zgłoszenia w Jirze i strony w Confluence zostają zawsze.
- Blokada, gdy trwa operacja AI albo wysyłka; wpis w historii i lista „Trwale usunięte” w Strukturze; dane startowe nie odtwarzają usuniętych projektów.

### Przewodnik (PR 84, PR 87)

- **Część I — instrukcja:** 12 ćwiczeń z krokami i oczekiwanym efektem, wszystkie na projekcie HIPO (prawdziwe Gemini, Jira i Confluence); przy każdym czas i liczba zapytań do Gemini (krótka ścieżka 2, całość 5–6), ostrzeżenia przed zapisami do Jiry i Confluence, podpowiedzi, gdy ktoś przeszedł ćwiczenie wcześniej. KRED tylko do swobodnego klikania.
- **Część II — dokumentacja:** ekrany, statusy i przejścia, powiązania, uprawnienia, AI, integracje, architektura, model danych, API, konfiguracja i ADR; obrazy z aktualnej aplikacji.
- **Poprawki przy okazji:** „Zapisz” w kreatorze storki czeka, aż przyjęta propozycja AI trafi do szkicu (uwaga 148); symulacja „Dostosuj do zmiany (AI)” czyta „60 000 zł” jako jedną kwotę; komunikat po „Przekaż do Jiry” dopisuje „(symulacja)” tylko w symulacji; etykieta „z reguły” z polską literą.

### Poprawki z przeklikania 0.19.1 (PR 85, PR 86, ADR-36, ADR-37, ADR-38)

- **Zatwierdzona storka po zmianie treści wraca do weryfikacji** (ADR-36); przekazana do realizacji zostaje w statusie.
- **Równoległa edycja:** zapis od nieaktualnej wersji → 409 i „Nadpisz nowszą wersję” (ADR-37); nieaktualne propozycje AI są przenoszone na bieżącą wersję.
- **Skrzynka:** pytania z wyborem storki, decyzje zbiorcze z wyborami z kart i błędem tylko na jednej karcie, informacja o podobnych propozycjach z innych źródeł.
- **Bezpieczeństwo:** tytuł źródła maskowany przed modelem, domyślny tytuł wklejonego tekstu bez treści.
- **Historia:** wyszukiwanie, osoba, zakres dat i „Tylko ten projekt” po stronie serwera.
- **Usprawnienia:** „Do aktualizacji” mówi, co się zmieniło (`GET /projects/{id}/review-reasons`); wynik AI pod klikniętym przyciskiem; „Cofnij” po usunięciu powiązania; „Moje storki” i wyszukiwarka na tablicy procesu; filtr „Pytanie” (`kind`) i zwijane karty w skrzynce; „#R-01” w treści od razu proponuje powiązanie; porównanie wersji z bieżącą i „Przywróć tę wersję”; pasek „Tryb symulacji” w jednym wierszu; termin „gotowa za 2 dni”; terminy z polskimi świętami (ADR-38, `AWB_WORKDAY_CALENDAR`).
- **Inne:** ekran wyboru użytkownika i „brak dostępu do projektu”, blokada zamknięcia sprintu przed startem, „Model dziś” w zużyciu AI, liczba mnoga w komunikatach, układ na telefonie i w węższym oknie.

### Uwagi z przeglądu HIPO (PR 83, 2026-12-23)


- **Klucz nowej storki:** przedrostek storek projektu i najbliższy wolny numer (HIPO: `H-…`). Klucze przejęte z Jiry (`HIPO-12`) nie zmieniają przedrostka; projekt bez storek zaczyna od swojego klucza. Projekt numerujący inicjałami (KRED: `A-…`) daje inicjał właściciela, a osobie bez własnej serii — jak dotąd inicjał używany w przestrzeni albo `S-`. Gdy w projekcie są tylko storki z Jiry, numer może się pokryć z przyszłym zgłoszeniem — przy imporcie dostanie ono inny klucz. Podpowiedź daje serwer (`GET /projects/{id}/artifacts/next-key`) — ta sama zasada co przy propozycjach.
- **Tablica procesu:** status filtrują tylko chipy; zniknęły kafle „Storki w procesie”, „Do weryfikacji” i „Zatwierdzone”. Wybrany chip jest czytelny w ciemnym motywie.
- **Wygląd:** własny styl pól wyboru i opcji, styl pól tekstowych bez typu (klucz projektu w Jirze, etykiety), odstęp nad nagłówkiem skrzynki w Integracjach, panel „Uwagi do treści” i „Otwarte pytania w tym kroku” bez rozciągania.
- **Wycofany proces** nie blokuje zmiany zespołu projektu; przywrócenie wymaga lidera z aktualnego zespołu (albo „bez lidera”). Przy liderze z wyłączonym kontem dopisek „konto nieaktywne”.

## 0.19.1 — jeden przełącznik symulacji na projekt (2026-12-22, ADR-34)

Bez migracji bazy. Decyzja Jakuba: symulacja projektu obejmuje też AI.

- **Projekt w symulacji ma AI w symulacji:** projekt, którego integracje działają w symulacji (KRED), używa symulowanego AI w estymacji, kolejce i wykonaniu operacji — bez zapytań do prawdziwego modelu i bez zużycia jego dziennego limitu. Projekt na Atlassian Cloud (HIPO) używa dostawcy z ustawień serwera (Gemini).
- **Znacznik w interfejsie:** w nagłówku projektu w symulacji pasek „Tryb symulacji” (Jira, Confluence, Teams i operacje AI bez prawdziwych systemów), na liście projektów dopisek „(symulacja)”; okno przełączania trybu integracji mówi, że zmienia się też AI.
- **Licznik „AI dziś”** liczy według projektu: `GET /ai/usage/today?project_id=…`; zapytania symulacji nie zużywają limitu prawdziwego dostawcy. `ProjectOut.simulation`.
- **Dokumenty pod demo na prawdziwych systemach (Z18-3):** scenariusz demo i lista kontrolna z budżetem zapytań Gemini, prezentacja, przewodnik.

## 0.19.0 — iteracja 18: szlif i oddanie (2026-12-22)

Bez migracji bazy i bez nowego ADR. Zakres Z18-1…Z18-9 (plan `docs/plan/iteracja-18-oddanie.md`, przyjęte przez Jakuba 2026-12-22; Z18-3 zmienione: demo na HIPO na prawdziwych systemach, zob. 0.19.1). PR 74 (plan), 75 (kod), 77 (dokumenty), 76 (propozycja zasilenia HIPO).

- **Komunikat o zmianie** (punkt 7 planu 17, sam skrypt): w zakładce „Wpływ zmiany” przycisk „Komunikat o zmianie” składa temat, „Było/Jest”, opis zmiany, listę zależnych storek (najpierw „Do aktualizacji”) i adresatów (właściciele); „Kopiuj komunikat”. API `GET /artifacts/{id}/change-notice`; elementy z niedostępnych projektów tylko policzone.
- **Warsztat HIPO z nagraniem symulacji:** transkrypt „HIPO: nieruchomość, wycena i LTV (2026-12-18)” w symulowanym Teams projektu HIPO → 5 propozycji (nowa storka wyceny, pytanie, zmiana R-H01 80% / 90%, pojęcie „Operat szacunkowy”, zmiana kryterium H-04).
- **Numeracja storek projektu:** nowa storka z propozycji i z kreatora dostaje przedrostek używany w projekcie (HIPO: H-xx zamiast S-xx).
- **„Pobierz .md”** przy scenariuszach testowych (AI).
- **Scenariusz oddania jako test e2e** (`scenariusz-oddania.spec.ts`): warsztat → propozycje → „Dostosuj do zmiany (AI)” → Jira → komunikat; zrzuty `docs/zrzuty/oddanie/`. Ten sam plik na żądanie (`AWB_GUIDE_IMG=1`) generuje obrazy przewodnika.
- **Przewodnik:** rozdział „0. Streszczenie” z „Jak sprawdzić w 15 minut”, pełny opis wszystkich ekranów z 20 obrazami z aktualnej aplikacji (HIPO), iteracja 18.
- **Dokumenty do oddania:** `docs/oddanie/` (scenariusz demo, konspekt prezentacji, lista kontrolna, przegląd repozytorium), dokument główny (stan na oddanie, sekcja 4, ryzyka, Bedrock i Vertex — uwaga 95), README.
- **Propozycja zasilenia HIPO** na Renderze: `docs/demo/hipo-dane-demo.md`, część 2 (Jira, Confluence, transkrypty, biblioteka, pytania, sprinty, kolejność).

## 0.18.0 — iteracja 17: operacje AI w pracy analityka (2026-12-22, ADR-33)

Jedna migracja: pięć nowych rodzajów operacji AI (`ai_operation_kind`). Zakres Z17-1…Z17-11 (plan `docs/plan/iteracja-17-skille-ai.md`).

- **„Dostosuj do zmiany (AI)”** (uwaga 88): przycisk w banerze „Do aktualizacji” otwiera kreator storki; AI porównuje zmianę w powiązanych elementach z treścią i kryteriami i proponuje poprawki do szkicu albo werdykt „bez wpływu”.
- **Pytania do storki** (uwagi 37, 87): „Zaproponuj pytania (AI)” (luki) i „Obszary do potwierdzenia (AI)” (Compliance, Prawny, Bezpieczeństwo, Ryzyko). Skrypt odrzuca duplikaty, adresatów spoza słownika i przesądzanie przepisów; „Dodaj do pytań” przyjmuje propozycję ze skrzynki.
- **Scenariusze testowe** (uwaga 89): raport Zakładając / Gdy / Wtedy z odwołaniami do kryteriów, „Kopiuj raport”; storka nie dostaje nowej wersji.
- **„Zaproponuj kroki”** (uwaga 132): propozycje z Jiry bez kroku dostają podpowiedź — najpierw skrypt, reszta jednym zapytaniem do AI; krok ustawia analityk („Użyj podpowiedzi”).
- **„Zaproponuj treść (AI)”** (uwaga 94): kandydat do biblioteki → tytuł i treść reguły w formularzu nowego elementu.
- **Ocena skilli skryptem** (uwaga 92): `python -m app.ai.evaluate_skills` i zestawy w `examples/kredyt-gotowkowy/ocena-skilli/` (luki, jakość storek, spójność).
- Przydział modeli: średni dla zmiany i pytań, mały dla scenariuszy, kroków i treści biblioteki (Z17-4). Nowe skille `ba-story-update`, `ba-test-scenarios`, `ba-step-suggest`, `ba-library-draft`, tryb pytań w `ba-gap-discovery`. Dane HIPO: dwa zgłoszenia z Jiry bez kroku. PR 71 (backend) i PR 72 (ekrany).

## 0.17.2 — poprawki z testu HIPO (2026-12-21)

Bez migracji bazy. PR 70.

- **Skrzynka propozycji:** „Pobierz nowe zgłoszenia” i „Sprawdź zmiany” wycofują czekające propozycje ze zgłoszeń usuniętych w Jirze (pole `withdrawn` w odpowiedziach). Ekran Integracje: dwie karty z opisem, co robi każdy przycisk.
- **Pytania do biznesu:** nie dodajemy ich do storek anulowanych, przekazanych do realizacji i wstrzymanych (API 409, przycisk wyszarzony z podpowiedzią).
- **Powiązania z projektów bez dostępu (zmiana ADR-32):** identyfikator elementu jest widoczny, wyszarzony i nieklikalny; tytuł nadal ukryty.
- **Ustawienia integracji projektu** (klucz Jiry, typy zgłoszeń, słownik etykiet, miejsce publikacji) edytuje administrator w Administracji → Struktura → projekt, w kartach; lider zespołu widzi podsumowanie i „Sprawdź połączenie”. Administrator widzi procesy i przestrzenie Confluence projektu.
- **Pochodzenie storki:** po odłączeniu od zgłoszenia identyfikator źródła nie jest już linkiem (zapis historii importu).
- **Wygląd:** odstęp w „Ustawieniach planowania”, przełącznik „Pokaż nieaktywne” w panelu Użytkownicy.

## 0.17.1 — poprawka: zgłoszenie usunięte w Jirze (2026-12-21)

Bez migracji bazy. Uwaga 140 z testu HIPO.

- **„Sprawdź zmiany w Jirze i Confluence”** wykrywa elementy usunięte w systemie i tworzy w skrzynce propozycję „usunięte w Jirze” (dotąd liczone po cichu, a przy storce zostawał martwy link).
- **Decyzja analityka:** „Anuluj storkę i odłącz” (storka zatwierdzona lub przekazana przechodzi przez „w analizie” do „anulowanej”), „Tylko odłącz” albo „Utwórz ponownie w Jirze” (nowe zgłoszenie przez kolejkę wysyłki). Storki nie są kasowane — treść, wersje i historia zostają; odrzucona propozycja nie wraca.
- **Symulacja:** przycisk „Symuluj usunięcie” przy elemencie Jiry i Confluence (`…/simulation/remote-delete`).

## 0.17.0 — iteracja 16: dostęp per projekt, panel „Użytkownicy” i projekt HIPO (2026-12-21, ADR-32)

Bez migracji bazy. Uwagi z testu na projekcie HIPO (backlog 135–139), zakres Z16-1…Z16-11.

- **Dostęp do treści per projekt (PR 64):** rolę w projekcie wyznacza zespół projektu; osoba spoza zespołu dostaje 404 na projekt, procesy, storki, sprinty, integracje, pulpit i historię. Elementy wspólne przestrzeni widzą wszyscy z przestrzeni, ale powiązania, wpływ zmiany, „Do aktualizacji” i historia nie ujawniają kluczy ani tytułów z projektów bez dostępu.
- **Konta zakłada administrator:** panel „Użytkownicy” (dodaj, zmień, dezaktywuj, aktywuj, usuń konto bez śladów pracy); logowanie nieznanym adresem nie tworzy już konta, a zespół wybiera osoby tylko z listy. Dezaktywacja usuwa z zespołów (blokada dla lidera procesu, jedynego lidera zespołu i ostatniego administratora).
- **Zakres elementu biblioteki:** „Zmień zakres…” (lider zespołu) — udostępnienie całej przestrzeni albo zawężenie do projektu, bez nowej wersji; zawężenie blokują powiązania z innych projektów.
- **Ekrany (PR 65):** powiązania z cudzych projektów wyszarzone („brak dostępu do projektu”, bez ✕), węzły z kłódką na mapie; typy zgłoszeń Jiry jako przełączniki; chip pochodzenia „Jira”/„Confluence” zamiast „AI” dla propozycji z integracji; wycofane projekty i procesy ukryte w drzewie ustawień bez „pokaż wycofane”.
- **Projekt HIPO w danych przykładowych** (Zespół Hipoteka, 7 kroków, storki H-01…H-07) i treści do prawdziwej Jiry i Confluence HIPO (`docs/demo/hipo-dane-demo.md`). Poprawka licznika maskowania osób w podglądzie „jak widzi model”.

## 0.16.0 — iteracja 15: prawdziwe adaptery Jira Cloud i Confluence Cloud (2026-12-21, ADR-31)

Bez migracji bazy. Teams zostaje symulacją.

- **Adaptery REST (PR 59):** Jira Cloud (REST v3, wyszukiwanie `/rest/api/3/search/jql`, opis w ADF, kryteria akceptacji jako sekcja opisu, rewizja zgłoszenia liczona skryptem) i Confluence Cloud za tym samym interfejsem co symulacja; ponawianie w kolejce wysyłki zgodnie z `Retry-After`; błędy po polsku. Testy kontraktu na nagranych odpowiedziach — CI nie łączy się z Atlassian.
- **Tryb per projekt:** administrator przełącza projekt między symulacją a Atlassian Cloud (tylko projekt bez powiązań, otwartych zadań kolejki i czekających propozycji); `AWB_INTEGRATIONS_MODE=live` tylko na to pozwala, nieznana wartość oznacza symulację z ostrzeżeniem w logu (uwaga 134). Klucz projektu w Jirze w ustawieniach integracji projektu.
- **Połączenie:** adres, e-mail i token konta technicznego wyłącznie w zmiennych środowiska serwera (`AWB_ATLASSIAN_BASE_URL`, `AWB_ATLASSIAN_EMAIL`, `AWB_ATLASSIAN_API_TOKEN`), nigdy w bazie, logach ani komunikatach.
- **Ekrany (PR 60):** tryb integracji i „Sprawdź połączenie” w Ustawieniach projektu, znaczniki „Jira Cloud” / „Confluence Cloud” zamiast „symulacja”, bez przycisków symulacji w projekcie na Atlassian; instrukcja danych demo `docs/demo/atlassian-dane-demo.md`.
- **Poprawki logowania (PR 61):** dane logowania bez białych znaków i cudzysłowów, czytelny komunikat przy złym formacie e-maila i dokładniejsza podpowiedź przy 401.

## 0.15.0 — iteracja 14: integracje przez skrzynkę propozycji (2026-12-21, ADR-30)

Na symulacji (prawdziwe adaptery — kolejna iteracja). Migracja bazy: pochodzenie propozycji, kolejka wysyłki, ustawienia integracji projektu.

- **Z systemów do skrzynki propozycji (PR 55, PR 56):** „Pobierz z Jiry” (wybór typów zgłoszeń) tworzy propozycje storek z chipem systemu, linkiem do zgłoszenia i krokiem dobranym skryptem ze słownika etykieta → krok; bez dopasowania krok wybiera analityk przy akceptacji. „Sprawdź zmiany w Jirze i Confluence” tworzy propozycje aktualizacji z różnicami AWB ↔ system; konflikt (zmiany po obu stronach) rozstrzygasz: „Przyjmij wersję z Jiry”, „Zostaw wersję AWB i wyślij”, „Popraw i akceptuj” albo „Odrzuć”. Propozycje z integracji nie liczą się do „Zużycia AI”. Filtr „Pochodzenie” (AI / Jira / Confluence) w skrzynce.
- **Kolejka wysyłki:** wszystko, co wychodzi z AWB do Jiry i Confluence, idzie przez kolejkę z ponawianiem po 1, 5, 15 i 60 minutach; po 5 próbach „błąd — ponów ręcznie”, odrzucenie przez system bez ponawiania; „Ponów teraz”. Wysyła ten sam wątek roboczy co operacje AI.
- **Publikacja „co i gdzie” (uwaga 122):** okno „Opublikuj w Confluence…” — rejestr pytań, specyfikacja procesu, zestawienie wybranych storek lub elementów biblioteki; przestrzeń i strona nadrzędna (domyślne z ustawień). Ten sam zestaw aktualizuje tę samą stronę.
- **Ustawienia integracji projektu** (edytuje lider zespołu): typy zgłoszeń, słownik etykieta → krok, domyślne miejsce publikacji.
- **Confluence jako źródło:** Źródła → „Z Confluence (symulacja)” — strona jako źródło typu dokument (maskowanie i ekstrakcja jak przy transkrypcie).
- **Usunięte:** natychmiastowe „Importuj do AWB”, „Przyjmij zmiany z Jiry” i endpointy push/pull/import/publish (zmiana API niezgodna wstecz).
- Backlog: podpowiedź kroku przez AI (I-8) → uwaga 132.

## 0.14.0 — iteracja 13: dopracowanie (2026-12-20, ADR-29)

Bez nowych funkcji, bez migracji bazy i zmian API (decyzja Jakuba: dopracować to, co już jest; zaplanowany rozwój zostaje).

- **Dane przykładowe (PR 51):** dwa transkrypty przetworzone z nagrań symulacji (bez zapytań do modelu), propozycje do decyzji (dwie przyjęte, z pochodzeniem w storce), operacje w „Zużyciu AI”; Sprinty 4–5 zamknięte z historią przeniesień, trwa Sprint 6 (B-01 i A-04 po terminie), praca w analizie w Sprincie 7; pytania mają realny wiek. Zmienna `AWB_SEED_AI_DEMO` (domyślnie `true`).
- **Stan modułów (PR 51):** tabela „moduł M0–M10 → stan w aplikacji” (działa / przykład skilla / poza zakresem) w dokumencie głównym i w Przewodniku.
- **Nawigacja (PR 52):** pasek w trzech grupach — Praca (Proces, Pytania, Do aktualizacji, Integracje), AI (Źródła i propozycje, Zużycie AI), Projekt (Biblioteka, Pulpit, Zespół, Historia); 10 pozycji u lidera zamiast 12. „Źródła i propozycje” to jedna zakładka z przełącznikiem; mapa powiązań to widok Biblioteki; szablony storek to zakładka w Zespole (dawne adresy `/szablony` i `/przeglad` przekierowują); transkrypty tylko przez Źródła → „Z Teams (symulacja)”, w Integracjach → Teams jest odnośnik.
- **Panel storki (PR 52):** cztery zakładki (Powiązania z przełącznikiem Lista | Mapa, Pytania do biznesu, Historia zmian z przełącznikiem Zmiany | Wersje | Notatki, Wpływ zmiany); „Wstrzymaj” i „Anuluj storkę” w menu „Więcej”; nagłówek kreatora storki w siatce 3×2.
- **Przewodnik:** skrócone opisy modułów z rozwinięciem „Więcej”, ADR-29, iteracja 13.
- Celowo bez zmian: kafle statystyk na tablicy (uwaga 102 z przeglądu 0.11.0).

## 0.13.0 — iteracja 12: sprinty, terminy gotowości i pulpit lidera (2026-12-20, ADR-27)

- **Sprinty z datami (PR 1):** sprint to byt projektu z numerem, nazwą, datami i celem (API: `/projects/{id}/sprints`, kolejne sprinty bez przerw, kontrola nakładania się dat). Po dacie końca sprint jest „do zamknięcia” albo „przeterminowany”, a zamknięcie zatwierdza lider zespołu z decyzją o niegotowych storkach.
- **Sprint i termin storki bez nowej wersji:** zmiana sprintu nie tworzy wersji treści ani „Do aktualizacji”; w historii wpis „Przeniesiono A-03 ze Sprintu 7 do Sprintu 8”. Termin gotowości = start sprintu minus bufor (dni robocze) albo termin ręczny. W kreatorze, oknie dodawania i panelu storki pole „Sprint” to lista sprintów projektu, obok „Termin gotowości”; na wierszach znaczek terminu.
- **Pulpit lidera (API):** `GET /projects/{id}/dashboard` — po terminie, zbliża się termin z ryzykiem, gotowość następnego sprintu, terminy dotrzymane, obłożenie analityków i na sprinty, dziury w planie, czeka na weryfikację, pytania blokujące terminy, przeniesienia, zależności w złej kolejności, „Do aktualizacji” > 5 dni; zakres wg roli.
- **Ekrany (PR 2):** Zespół → zakładka „Sprinty — {projekt}”: lista sprintów ze stanem i paskiem gotowości, dodawanie sprintu i kilku kolejnych naraz, zmiana dat i celu, usunięcie pustego sprintu, zamknięcie z decyzją dla każdej niegotowej storki (wcześniejsze zamknięcie — z potwierdzeniem), ponowne otwarcie, ustawienia planowania (długość sprintu, bufor, „zbliża się termin”, limit pracy w toku). Nowa zakładka „Pulpit” (od roli analityka): kafle KPI z rozwijanymi listami, tabela obłożenia z „ponad limit”, mapa obłożenia na sprinty, filtry proces / analityk / sprint; lider procesu widzi swój proces, analityk „Moje terminy”. Przewodnik: moduł „Sprinty i pulpit lidera”, ADR-27, iteracja 12, przesunięty plan.
- **Migracja:** liczby sprintu z treści storek → sprinty bez dat (lider uzupełnia daty); dane demo dostają daty względem dnia uruchomienia.

## 0.12.2 — poprawki po przeglądzie 0.12.0 (2026-12-20, ADR-28)

- **Szablony storek:** wymagane sekcje wybiera się spośród nagłówków szkieletu; podgląd „Co sprawdzi Gotowość” pokazuje wszystkie wymagania przed zapisem; nowy szablon domyślnie wymaga 1 kryterium i nie wymaga scenariusza negatywnego; serwer odrzuca (422) wymaganą sekcję spoza szkieletu.
- **Lider procesu (ADR-28):** wskazanie nie nadaje roli lidera zespołu (wystarczy analityk); uprawnienia — kroki i kandydaci do biblioteki — tylko w jego procesie.
- **Integracje:** filtry „Do podjęcia” (domyślny) i „Zsynchronizowane (historia)”; przy powiązaniu „Historia synchronizacji” z zakresem różnic także po synchronizacji (API: pole `history`).
- **Zużycie AI:** okres „od początku” (`days=0`).
- **Interfejs:** Biblioteka bez licznika na pasku, licznik pytań w kolorze; własny przycisk „Wybierz plik…” w Źródłach; kandydaci do biblioteki domyślnie zwinięci.
- **Poprawki po scaleniu PR 43 (PR 45, uwagi 123–124):** okres w „Zużyciu AI” nie sięga przed założenie projektu; maskowanie: lista uczestników z rolami daje same nazwiska, podgląd „pierwszych 5 z N fragmentów”, analityk może zamaskować dowolną wartość (`[DANE-n]`).
- Zapis przeglądu: `docs/przeglady/2026-12-20-przeglad-0.12.0.md`.

## 0.12.1 — poprawki UI po przeglądzie 0.11.0 (2026-12-20)

- **Integracje:** różnice AWB ↔ system w powiązaniach są domyślnie zwinięte w belkę do rozwinięcia.
- **Kafelki statystyk na tablicy procesu:** każdy ma ramkę na hover, wybrany jest podświetlony, ponowne kliknięcie zdejmuje filtr; usunięto zbędny opis widoku.
- **Panel storki:** domyślnie ok. połowy ekranu, szerokość zmieniana przeciąganiem krawędzi (lub strzałkami) i zapamiętywana.
- **Mapa powiązań:** uporządkowane filtry (trzy grupy) i słowna legenda „Jak czytać mapę”.
- **Źródła:** domyślna zakładka „Plik”.
- **Propozycje:** odrzucenie z powodem w osobnej ramce; okno „Popraw i akceptuj” pokazuje, czy element powstaje, czy jest modyfikowany, i jego typ.
- **Szablony storek:** link „← Powrót”, na pasku zostaje zaznaczona zakładka, z której przyszliśmy.
- **Historia:** filtr „Kto zmienił” (człowiek / AI / import / system).
- **Zespół:** marginesy karty zespołu. **Motyw jasny:** przyciemniony, kontrast zgodny z WCAG AA.
- Zapis przeglądu: `docs/przeglady/2026-12-20-przeglad-0.11.0.md`.

## 0.12.0 — iteracja 11: routing modeli, zapasowy dostawca i zużycie AI (2026-12-20, ADR-26)

- **Model dobrany do zadania:** ekstrakcja idzie do modelu dużego, ocena storki i kryteria do średniego, szkic do małego (tańszego, z większym limitem). Przy przyciskach „Pomocy AI” widać, który model i poziom wykona akcję, a wynik ma znacznik modelu i poziomu. Przypisanie i modele to konfiguracja, nie kod (ADR-26).
- **Limit osobno dla każdego modelu:** wyczerpanie limitu jednego modelu blokuje tylko jego akcje; pozostałe działają dalej, więc demo nie staje do 9:00.
- **Zapasowy dostawca za zgodą analityka:** po wyczerpaniu limitu obok akcji (i przy ekstrakcji na stronie źródła) pojawia się „Użyj zapasowego dostawcy (…)” z oknem zgody — dane trafią do innej firmy. Nic nie przełącza się po cichu; wynik nosi znacznik „zapasowy”.
- **Panel „Zużycie AI”** dla lidera zespołu (i administratora, bez tytułów i kluczy): zapytania dziś per model, routing, okres 7/30/90 dni, akceptacja propozycji osobno ze źródeł i z edytora, koszt faktyczny i szacunek „gdyby był płatny”, koszt na artefakt z pomocą AI, 10 najdroższych operacji.
- **Dla rozwoju:** test kontraktu adapterów (Gemini, Mistral, OpenAI) na wzorcowych odpowiedziach, skrypt porównania modeli `python -m app.ai.compare` (uruchamiany ręcznie, nigdy w CI), migracja `ai_operations.tier` i `provider_slot`.

## 0.11.0 — iteracja 10: pomoc AI w edytorze storki (2026-12-20, ADR-25)

- **Panel „Pomoc AI” w kreatorze storki** z trzema akcjami; każde kliknięcie to najwyżej jedno zapytanie do modelu, a wynik to zawsze propozycje do przyjęcia, poprawienia albo odrzucenia:
  - **Oceń storkę (AI):** ocenę 0–100 liczy skrypt według wag z `ba-story-quality` (Q01, Q02, Q03, Q05, Q06 i Q10 sprawdza skrypt, resztę model); poprawki pokazane jako „było → jest”. A-01 dostaje 62, zgodnie z przykładem.
  - **Uzupełnij kryteria:** scenariusze negatywne, brzegowe i wynikające z reguł; każde kryterium ma status ustalenia (wspólny słownik z ADR-24) i osobno pewność. Kryterium bez źródła skrypt oznacza jako założenie; po przyjęciu można jednym kliknięciem zapytać biznes.
  - **Zredaguj ze szkicu:** z notatek analityka powstaje storka w formie „Jako… chcę… aby…” z kryteriami.
- **Propozycje trafiają do szkicu, nie do skrzynki:** przyjęcie zmienia treść w kreatorze; zapis tworzy wersję z notatką „zmiana z pomocą AI (n z m propozycji przyjęte)” i powiązaniem z operacją AI.
- **Oszczędzanie limitu darmowego planu:** bramka skryptowa (pusta storka nie idzie do modelu; ocena bez kryteriów kończy się wynikiem skryptu), pamięć wyników (ten sam szkic = wynik bez zapytania), dzienny limit zapytań w aplikacji (`AWB_AI_DAILY_REQUEST_LIMIT`, liczony od 9:00 czasu polskiego, `AWB_AI_DAILY_RESET_HOUR`) z komunikatem po polsku; na darmowym planie najwyżej jedno ponowienie.
- Podgląd „Jak widzi model” także w edytorze (maskowanie danych osobowych jak przy źródłach). Akcje AI wymagają roli analityka.
- Zmiany techniczne: migracja (`ai_operations`: storka, wejście, skrót wejścia, liczba zapytań; `artifact_versions.ai_operation_id`; nowe rodzaje operacji i propozycja `draft_change`), skill `ba-story-assist`, tryb aplikacji w `ba-story-quality`, endpointy `/projects/{id}/story-assist/{akcja}`, `/proposals/{id}/draft-decision`, `/ai/usage/today`.

## 0.10.1 — jakość ekstrakcji z transkryptów (2026-12-20, poprawka do iteracji 8, ADR-24)

- **Status ustalenia osobno od pewności:** przy każdej propozycji widać, czy sprawa jest potwierdzona, to tylko propozycja, założenie robocze, pytanie otwarte czy została odrzucona. „Pewność odczytu” mówi tylko, jak pewnie model odczytał wypowiedź — to inna informacja. Wartości „do potwierdzenia” nie zamieniają się już w reguły: niepotwierdzona reguła lub decyzja trafia jako pytanie „Czy potwierdzić: …?”.
- **Przebieg ustaleń** na stronie źródła: decyzja zmieniona w trakcie spotkania (np. SMS, potem autoryzacja w aplikacji, potem znów SMS z warunkami) pokazuje całą drogę z cytatami; odrzucone pomysły zostają tylko tutaj.
- **Kryteria akceptacji z cytatem:** kryterium bez dosłownego cytatu w źródle jest odrzucane. Aktualizacja istniejącej storki pokazuje tylko **zmiany z tej rozmowy** (zmienione, dodane, usuwane z cytatem), a niezmienioną treść zwija jako „Bez zmian”. Storki mają być małe — ostrzeżenie przy ponad 7 kryteriach (`AWB_AI_MAX_STORY_CRITERIA`, tymczasowo do czasu szablonów storek) i przy storce lub wymaganiu niefunkcjonalnym opartym na niepotwierdzonym ustaleniu.
- **Ocena jakości na zestawie testowym:** dwa transkrypty testowe (07 — warsztat weryfikacji danych klienta, 08 — fikcyjny warsztat podpisu umowy ze zmienianą decyzją) dostępne jako „Zestaw testowy: …” przy imporcie źródła. Po ekstrakcji aplikacja sama ocenia wynik (trafne decyzje, zachowane ograniczenia, wymagane elementy, wymyślone wymagania, duplikaty) i pokazuje go przy źródle. Ocenę można też uruchomić poleceniem `uv run python -m app.ai.evaluate WYNIK.json OCZEKIWANE.json [--md] [--json]`; opis zestawu: `examples/kredyt-gotowkowy/ocena-ekstrakcji/README.md`.
- Bez zmian w bazie danych (nowe pola w treści propozycji i podsumowaniu operacji). Poprawiono też nagrania symulacji dla transkryptów 01 i 05 oraz dodano 07 i 08.

## 0.10.0 — iteracja 9: asystent storki bez AI (2026-12-20, ADR-23)

- **Pełnoekranowy kreator storki:** „Dodaj user story” i „Edytuj” otwierają osobną stronę zamiast małego okna. Po lewej tytuł, treść w edytorze i kryteria akceptacji, u góry szablon, klucz, krok, właściciel i sprint, po prawej panel podpowiedzi. Szkic zapisuje się na bieżąco w przeglądarce i wraca po odświeżeniu („Przywrócono niezapisany szkic”, „Odrzuć szkic”); wyjście z niezapisanymi zmianami pyta o potwierdzenie. Po zapisie wracasz tam, skąd przyszedłeś, z komunikatem.
- **Szablony storek:** wspólne dla przestrzeni; sześć na start (Formularz / ekran, Integracja z systemem, Zmiana parametru biznesowego, Raport, Powiadomienie, Obsługa błędu). Lider zespołu tworzy, zmienia i wycofuje szablony na ekranie „Szablony storek” (także „Zapisz jako szablon” z kreatora); analityk ich używa.
- **Szablony są wymuszane:** storki nie da się przekazać do weryfikacji ani zatwierdzić, dopóki nie spełnia wymagań szablonu (forma „Jako… chcę… aby…”, liczba kryteriów, scenariusz negatywny, wymagane sekcje, brak nieuzupełnionych pól {…}); bez szablonu obowiązuje minimum — forma „Jako… chcę… aby…” i jedno kryterium. Zapis szkicu jest zawsze możliwy (ADR-23).
- **Podpowiedzi na żywo bez AI:** lista gotowości, niejednoznaczne słowa („szybko”, „intuicyjnie”…), kryteria czasu bez liczby, brak scenariusza negatywnego, zbyt wiele kryteriów, odwołania do elementów biblioteki (z ostrzeżeniem, gdy wartości się różnią), spójność nazw pojęć, podobne storki i otwarte pytania kroku; przycisk „Powiąż” tworzy powiązanie.
- **Odwołania „#” w edytorze:** wpisz „#”, by wstawić odnośnik do elementu projektu lub przestrzeni.
- **Storka z odpowiedzi na pytanie:** przy pytaniu z odpowiedzią „Dopisz kryterium z odpowiedzi” i „Utwórz storkę z odpowiedzi”.
- **Poprawka układu:** ekran Zespół na pełną szerokość w dwóch kolumnach (poniżej 1200 px jedna).
- Zmiany techniczne: tabela `story_templates`, `attributes.template_id` w wersji storki, endpointy szablonów i `POST /projects/{id}/story-check`.

## 0.9.2 — drugi dostawca AI: API zgodne z OpenAI (2026-12-15, zmiana między iteracjami 8 i 9)

- Można uruchomić **prawdziwe AI za darmo**: `AWB_AI_PROVIDER=openai` obsługuje dowolne API zgodne z OpenAI (Chat Completions), m.in. darmowy plan Google Gemini (klucz z AI Studio, bez karty). Przepis „Darmowe AI: Gemini” jest w `backend/README.md`; powody wyboru dostawcy — w ADR-19 i w przewodniku.
- Nowe ustawienia: `AWB_AI_MODEL` (jeden model dla wszystkich poziomów), `AWB_AI_JSON_MODE` (`json_schema` albo `json_object`), `AWB_AI_FREE_PLAN` (koszt 0, bez potwierdzania kosztu), `AWB_AI_RETRIES` i `AWB_AI_RETRY_MAX_WAIT_S`; `AWB_AI_BASE_URL` jest teraz opcjonalny. Przy chwilowym limicie (429/5xx) aplikacja czeka i ponawia; przy limicie dziennym od razu pokazuje komunikat po polsku.
- `AWB_AI_REASONING_EFFORT` (np. `low` dla Gemini Flash) skraca czas ekstrakcji; przebieg operacji AI (start, czas odpowiedzi, tokeny, błędy) jest w logach aplikacji. Operacja „w toku” jest uznawana za porzuconą dopiero po czasie uwzględniającym ponowienia.
- Ponowne dodanie tej samej treści, z której nie ma jeszcze propozycji, dzieli istniejące źródło od nowa aktualnym parserem (np. transkrypt wczytany przed obsługą formatu z Worda) — z wpisem w historii. Ręczne maskowanie jako „chipy”: Enter dodaje, × usuwa, podpowiedzi „Imię Nazwisko” z treści; każda zmiana od razu odświeża podgląd „jak widzi model”.
- Szacunek przed ekstrakcją liczy cały prompt (instrukcje skilla, schemat wyniku, kontekst, zamaskowana treść), pokazuje zakresy wejścia i wyjścia z rozumowaniem oraz 1–2 zapytania do dostawcy; po kilku operacjach modelu jest kalibrowany na ich rzeczywistym zużyciu. Po operacji widać rzeczywiste tokeny wg dostawcy (wyjście z rozumowaniem — dla Gemini z `total_tokens`), także przy błędzie.
- Przeciążony model (503): dłuższe odstępy ponowień (15 s, 30 s), model zapasowy `AWB_AI_FALLBACK_MODEL` i komunikat z podpowiedzią, co zrobić.
- Stopka pokazuje „AI: API zgodne z OpenAI · <model> (darmowy plan)”. Symulacja zostaje domyślna w demo, testach i CI; maskowanie danych osobowych działa bez zmian. Darmowy plan tylko dla danych fikcyjnych.
- **Transkrypty z Worda w Markdown:** rozpoznawane są wypowiedzi „[10:00:04] Imię Nazwisko (rola): tekst” (także z pogrubieniami i łamaniami z eksportu), fragmenty czatu, notatki po spotkaniu i metryczka spotkania. Maskowanie obejmuje uczestników z metryczki i mówców (ADR-22).
- **Podgląd przed importem:** w „Dodaj źródło” (plik i wklejony tekst) widać rozpoznany format, mówców, osoby do zamaskowania i ostrzeżenia; import nadal jest możliwy.
- **Dopisywanie osób do maskowania:** w „Jak widzi model” pole „Dodatkowe osoby do zamaskowania” — na wypadek form, których skrypt nie wykrył (np. odmienionych imion).
- Treść fragmentów źródła zajmuje całą szerokość, zachowuje wiersze i pogrubienia.

## 0.9.1 — przewodnik jako dokumentacja rozwiązania (2026-12-15, uwaga 11 do 0.8.2)

- **Dokumentacja w aplikacji** (`/przewodnik`, link „Przewodnik” w stopce obok Dokumentacji API): czytelny opis biznesowy i projektowy do przeglądu — cel i problem, koncepcja, moduły ze zrzutami ekranu, role, architektura, model danych, AI i bezpieczeństwo, 21 decyzji (ADR), jakość i testy, przebieg iteracji i plan, słownik. Treść w `frontend/src/guide/content.ts`; aktualizuje ją agent `dokumentalista` przy zmianie funkcji, ADR lub iteracji.

## 0.9.0 — iteracja 8 (storki z transkryptów)

- Nowa zakładka **Źródła**: dodaj transkrypt spotkania (plik VTT, SRT, TXT lub MD do 2 MB), wklej tekst albo użyj „Wczytaj przykładowy transkrypt” (sześć fikcyjnych spotkań). Ten sam plik nie wejdzie do projektu dwa razy. Źródło widać jako fragmenty z mówcą i czasem; wycofać je może autor albo lider zespołu.
- **Dane osobowe są maskowane, zanim tekst trafi do modelu** (imiona i nazwiska, PESEL, telefon, e-mail, numer rachunku, numer dowodu). Podgląd „Jak widzi model” pokazuje, co dokładnie zobaczy AI; mapa zamian żyje tylko w pamięci operacji.
- **Wyodrębnianie propozycji ze źródła** (skill `ba-transcript-extract`): operacja idzie w tle, ekran odświeża stan sam. Przed uruchomieniem widać szacunek tokenów i kosztu; przy prawdziwym dostawcy powyżej progu trzeba potwierdzić. Skrypt odrzuca propozycje bez prawdziwego cytatu, duplikaty i odwołania do nieistniejących elementów — lista „Odrzucone przez walidację” jest widoczna.
- Nowa zakładka **Propozycje** (z licznikiem): nowy element, „możliwa aktualizacja” (z widokiem różnic) i pytanie do biznesu. Każdą propozycję można zaakceptować, poprawić i zaakceptować albo odrzucić z powodem; są też decyzje zbiorcze. Akceptacja tworzy storkę lub nową wersję przez zwykły model wymagań, więc aktualność zależnych elementów liczy się jak zawsze. Karta podpowiada podobny istniejący element. Jeśli cel aktualizacji zmienił się po ekstrakcji, propozycja staje się „nieaktualna” i nic nie jest nadpisywane.
- W panelu artefaktu sekcja **Pochodzenie** (źródło, cytaty, kto i kiedy zdecydował), a w historii znacznik AI.
- Warstwa dostawcy AI z wymiennymi adapterami (ADR-19): domyślnie **symulacja** bez klucza (nagrania dla dwóch przykładowych transkryptów, dla reszty heurystyka), opcjonalnie Anthropic API (`AWB_AI_PROVIDER=anthropic`, `AWB_AI_API_KEY`). Stopka pokazuje „AI: tryb symulacji”. Koszt liczy kod z cennika w konfiguracji. Operacje AI w tle (ADR-20) przerwane restartem kończą się błędem do ponowienia.
- Zmiany techniczne: nowe tabele `sources`, `source_fragments`, `ai_operations`, `proposals` i kolumna `artifact_versions.proposal_id`; obraz Docker zawiera katalog `skills/`; `httpx` w głównych zależnościach.
- Poza zakresem (backlog): DOCX/PDF, dzielenie długich transkryptów na okna, filtr historii człowiek/AI, skrypt oceny jakości ekstrakcji, odpowiedzi na istniejące pytania jako rodzaj propozycji.

## 0.8.3 — poprawki nawigacji i Integracji po uwagach do 0.8.2 (2026-12-15)

- **Mapa powiązań:** zamiast listy procesów jest pole „tylko proces „…”” — proces bierze się z menu u góry (uwaga 2).
- **Integracje:** publikacja w Confluence dotyczy procesu wybranego u góry, bez własnej listy (3); przy każdym systemie krótki opis, czym jest (Teams: transkrypty udostępnia system, nie dodaje się ich ręcznie) (4); objaśnienie „Wymagają uwagi” (6); potwierdzenia „Odłącz”, „Nadpisz”, „Przywróć dane symulacji” w oknie aplikacji zamiast okna przeglądarki (5); wstęp na całą szerokość (7).
- **Porównanie AWB ↔ Jira/Confluence:** zachowuje akapity, nagłówki i listy, a różnice są podświetlone kolorem słowo po słowie (usunięte na czerwono, dodane na zielono) (uwaga 12).
- **Układ:** strony Zespół i Administracja mają ograniczoną szerokość (1100 px), tablice i listy zostają na pełną (8).
- **Zakładki:** Zespół przed Historią (9); „Edytuj kroki” prowadzi na adres projektu, więc zakładka Zespół jest zaznaczona (10).

## 0.8.2 — poprawki po teście eksploracyjnym dema (2026-12-15)

Błędy: storka „bez kroku” ma sekcję na tablicy i licznik (B1); klucz artefaktu jest przycinany i walidowany (B2); komunikat 403 używa nazw ról z interfejsu (B3); administrator na adresie przestrzeni widzi wyjaśnienie i link do Administracji (B4); paski zakładek mają cień na krawędzi (B5); Zespół, Historia i strony poza przestrzenią zachowują wybrany projekt (B6); link do nieistniejącej storki pokazuje komunikat w panelu, a parametr `?a=` przechodzi przez przekierowania (B7); uprawnienia są sprawdzane przed walidacją treści (B8); mapa pokazuje też pojęcia przestrzeni bez powiązań, bez ostrzeżenia biblioteki grafu (B9); przełącznik użytkowników (tryb dev) — konta bez dostępu oznacza „(bez dostępu)” (B10, rozwiązane zmianą zespołów z 0.8.0).

Usprawnienia: przewijane zakładki, tytuły kart przeglądarki, podgląd zmiany (przed/po) w banerze „Do aktualizacji”, zbiorcze potwierdzenie aktualności i filtr „moje storki”, zwijanie serii i filtry w Historii, objaśnienie sugestii biblioteki, „Kopiuj link”, podpowiedź i walidacja klucza, szukanie węzła i filtr procesu na mapie, „+ Dodaj pytanie” na liście pytań, „Edytuj kroki” na tablicy, walidacja klucza projektu w formularzu.

Układ: usunięto górny limit szerokości (`max-width: 1480px`) — panel zajmuje całą szerokość okna, jak na zrzutach.
Test e2e „rozwiń” w historii (uwaga 43) ustabilizowany.

## 0.8.1 — symulowane integracje i baza transkryptów (materiały demo, ADR-21)

- Nowa zakładka **Integracje** w projekcie: podgląd Jiry, Confluence i Microsoft Teams w obie strony. Systemy są **symulowane** (oznaczone na ekranie i w historii „(symulacja)”), więc demo działa bez dostępu do prawdziwych systemów; przejście na prawdziwe API nie zmieni ekranów (ADR-21).
- Z AWB do systemów: zatwierdzoną storkę można **przekazać do Jiry** jako zgłoszenie i potem wysyłać jej zmiany; **rejestr pytań do biznesu** i **specyfikację procesu** można opublikować jako strony w Confluence.
- Z systemów do AWB: zgłoszenie z Jiry importuje się jako storkę, stronę z Confluence jako element biblioteki; zgłoszenie można też powiązać z istniejącą storką i zobaczyć różnice. Zmiany z Jiry wchodzą do AWB jako nowa wersja dopiero po „Przyjmij zmiany z …”; status realizacji z Jiry jest tylko podglądem.
- Stan synchronizacji przy każdym powiązaniu: zsynchronizowane, zmiany w AWB, zmiany w systemie, konflikt, system niedostępny, usunięte w systemie. Nadpisanie zmian drugiej strony wymaga świadomej zgody.
- Symulacja zachowuje się jak prawdziwe usługi: opóźnienia, awaria systemu włączana jednym przyciskiem, losowe awarie (konfiguracja), odrzucenie zapisu przez „system”, zmiana wprowadzona „po stronie Jiry”, przywracanie danych startowych. Wyłączenie integracji: `AWB_INTEGRATIONS_MODE=off`.
- **Baza transkryptów** (`examples/kredyt-gotowkowy/transkrypty/`): sześć fikcyjnych spotkań (WebVTT, SRT, TXT z Teams) z warsztatów, komitetu i refinementu, z celowymi pułapkami (dane osobowe, sprzeczne ustalenia, niepotwierdzone wartości) i opisem oczekiwanych wyników. Spotkania są też dostępne w zakładce Teams jako nagrania z podglądem wypowiedzi. Import transkryptów i propozycje storek z AI — iteracja 8.

## 0.8.0 — iteracja 7 (odpowiedź na przegląd iteracji 6)

- **Zespoły** (ADR-18): zespół jest osobnym bytem. Administrator zakłada go w Administracji → Zespoły, wskazując lidera z katalogu użytkowników; skład (osoby i role) ustala lider zespołu lub administrator. Zespół można usunąć tylko wtedy, gdy nie ma projektów.
- Projekt ma przypisany jeden zespół (wybór w szczegółach projektu i przy tworzeniu projektu). Dostęp do przestrzeni wynika z zespołów jej projektów (najwyższa rola); biblioteka i pytania zostają wspólne dla przestrzeni. Dotychczasowy zespół każdej przestrzeni stał się zespołem „Zespół: <nazwa przestrzeni>” przypisanym do jej projektów.
- Ekran „Zespół” w przestrzeni pokazuje zespoły jej projektów; edycja składu przez lidera danego zespołu.
- Lider procesu jest wybierany tylko spośród zespołu projektu (bez ręcznego e-maila, nie w formularzu tworzenia procesu). Zmiana zespołu projektu jest blokowana, gdy lider procesu nie należy do nowego zespołu.
- Wycofywanie projektów (bez aktywnych procesów) i procesów zamiast usuwania — z przywracaniem i podglądem „pokaż wycofane”.
- Usuwanie kroków procesu przez lidera procesu i administratora; krok z przypiętymi artefaktami nie może zostać usunięty.
- Okno potwierdzenia w aplikacji zamiast okna przeglądarki.
- Poprawka błędu: po usunięciu osoby z zespołu i przełączeniu się na nią pojawiał się pusty ekran, a przełączenie na innego użytkownika nie działało. Teraz strona przeładowuje się w całości, a przełącznik oznacza osoby „(bez dostępu)”. Osoba zostaje w katalogu użytkowników.
- Zmiana techniczna: usunięto `PUT/DELETE /workspaces/{id}/members` (skład zmienia się w zespołach).
## 0.7.2 — poprawki po iteracji 6 (uwagi 54–57)

- Klucz projektu może zawierać znak „_”. Błędy walidacji wejścia (422) mają w całym API polskie, zrozumiałe komunikaty zamiast komunikatów Pydantic i wyrażeń regularnych.
- Historia: „rozwiń” rozszerza wpis w miejscu (pełny tekst w tym samym wierszu), bez osobnego pola.
- Wspólne okno potwierdzenia w aplikacji zamiast okien przeglądarki (usuwanie z zespołu, wycofanie przestrzeni, zamykanie z niezapisanymi zmianami).
- Karta „Treść podobna do R-xx” (powiązanie istnieje, wartości różne): „Popraw wartość w storce” otwiera storkę z podświetlonym kryterium; nic nie zmienia się automatycznie.

## 0.7.1 — poprawki po iteracji 6 (uwagi 52–53)

- Historia: „rozwiń” działa też dla starszych wpisów o pytaniach, odpowiedziach i notatkach (sprzed iteracji 5), które nie miały zapisanej pełnej treści — serwer odtwarza ją przy odczycie (dziennik pozostaje tylko do dopisywania).
- Kandydaci do biblioteki: lider zespołu widzi wszystkie propozycje w przestrzeni, pozostali członkowie tylko te, które dotyczą storek, których są właścicielami. Odrzucać można tylko widoczne propozycje. Odrzucenia są osobiste (migracja): każdy widzi i przywraca własne, lider widzi wszystkie z osobą i datą.

## 0.7.0 — iteracja 6 (odpowiedź na przegląd iteracji 5)

- Administracja: czytelna hierarchia **Przestrzeń → Projekt → Proces** — drzewo po lewej, szczegóły zaznaczonego elementu po prawej (ścieżka, lider procesu, kroki z zmianą kolejności).
- **Lider procesu** (ADR-17): administrator lub lider zespołu wskazuje go przy procesie; osoba trafia do zespołu przestrzeni z rolą lidera zespołu. Lidera procesu nie można usunąć z zespołu ani obniżyć mu roli, dopóki prowadzi proces. Istniejące procesy dostały lidera zespołu przestrzeni.
- Lider procesu zmienia kroki swojego procesu; w „Zespole” nowa sekcja „Procesy i ich liderzy”. Zespół i dostęp do treści zostają na poziomie przestrzeni.
- Nowa przestrzeń powstaje bez lidera — administrator nie zostaje nim automatycznie; liderów wskazuje się przy procesach.
- Wycofywanie przestrzeni zamiast usuwania: tylko bez aktywnych projektów, z podglądem „pokaż wycofane” i przywracaniem; zmiana nazwy przestrzeni.

## 0.6.1 — poprawki po iteracji 5 (uwagi 47–48)

- Storka z kilkoma kryteriami podobnymi do tej samej reguły ma teraz jedną kartę (z wszystkimi tymi kryteriami) zamiast kilku identycznych. Identyczne karty mieszały się przy odrzucaniu: sąsiednia karta traciła przycisk „Powiąż”, a po przywróceniu i ponownym odrzuceniu formularz zostawał na ekranie z wyszarzonym przyciskiem.
- Odrzucenie i przywrócenie sugestii od razu aktualizuje obie listy; przycisk nie czeka na odświeżenie całej aplikacji.
- Karta „treść podobna” dla storki już powiązanej z regułą wyjaśnia, dlaczego nie ma przycisku „Powiąż”.
- Uwaga: sugestia, która łączy teraz kilka kryteriów jednej storki, ma nowy odcisk — jeśli wcześniej odrzucono ją w częściach, wróci na listę (stare wpisy zostają w „Odrzuconych” i można je usunąć przez „przywróć”).
- Edytor tekstu: przycisk „− kolumna” usuwa kolumnę tabeli, w której stoi kursor (uwaga 48).

## 0.6.0 — iteracja 5 (odpowiedź na przegląd iteracji 4)

- Role: **administrator systemu** zakłada przestrzenie (ze wskazaniem lidera zespołu), projekty i procesy z krokami (nowa sekcja „Administracja”); **lider zespołu** konfiguruje swój zespół (sekcja „Zespół”: dodawanie osób, zmiana ról, usuwanie). Administrator nie ma dostępu do treści przestrzeni, dopóki lider nie doda go do zespołu (ADR-16).
- Kandydaci do biblioteki: nowy rodzaj „brakujące powiązanie” — storka wymienia element biblioteki z nazwy (np. „system centralny” → C-CORE), ale nie jest z nim powiązana; powiązanie jednym kliknięciem.
- Odrzucanie sugestii („nie sugeruj więcej”, z powodem) — aplikacja zapamiętuje odcisk sugestii; lista odrzuconych z możliwością przywrócenia; wpis w historii.
- Historia: „rozwiń” pokazuje pełną treść wpisów skróconych na serwerze (pytania, odpowiedzi, notatki).
- Pasek statusu: przyciski zawsze po prawej; „Anuluj storkę” zamiast „Anuluj”.
- Okna: tworzenie storki / elementu biblioteki zamyka tylko „Anuluj” (lub Esc), z pytaniem przy wpisanych danych; zamknięcie panelu z niezapisaną edycją też pyta.

## 0.5.0 — iteracja 4 (odpowiedź na przegląd iteracji 3)

- Mapa powiązań: zakładka „Mapa” w każdym artefakcie (zasięg 1–3 kroki) i widok całego projektu z filtrem typów i trybem „tylko do aktualizacji”; podejrzane powiązania i artefakty do aktualizacji wyróżnione.
- Kandydaci do biblioteki (bez AI, ADR-15): ten sam warunek w kryteriach akceptacji kilku storek oraz treść podobna do istniejącej reguły — z ostrzeżeniem o rozbieżnych wartościach; „Utwórz regułę i powiąż ze storkami”.
- Rozdzielone dodawanie: na procesie „Dodaj user story”, w bibliotece „Dodaj element biblioteki” z opcjonalnym powiązaniem ze storkami.
- Pytania do biznesu: adresaci ze stałego słownika, wielowybór (klik / odklik), także przy zmianie istniejącego pytania; widok zbiorczy bez grupowania, z filtrem adresatów; poprawiony filtr „Niezamknięte” / „otwarte”.
- Historia: „rozwiń” dla obciętych wpisów; szczegóły tylko tam, gdzie pokazują coś nowego (np. różnica treści).

## 0.4.0 — iteracja 3 (odpowiedź na przegląd iteracji 2)

- Przepływ statusów storki: szkic → w analizie → do weryfikacji → do poprawy → zatwierdzona → przekazana do realizacji (+ wstrzymana, anulowana); elementy biblioteki: szkic → obowiązuje → wycofany. Przejścia z rolami (zatwierdza kontrybutor, np. PO) i komentarzem.
- Kontrola Definition of Ready: storki z niezamkniętymi pytaniami do biznesu albo oczekującej aktualizacji nie można zatwierdzić.
- Kolorowe etykiety statusów na tablicy (czerwony → zielony wg gotowości), filtr statusu, nowe wskaźniki.
- Pytania do biznesu przypięte do storek: adresat, priorytet, statusy (otwarte → zadane → odpowiedziane → zamknięte, nieaktualne), wątek wpisów (odpowiedź biznesu, doprecyzowanie, notatka); widok zbiorczy projektu z grupowaniem według adresata. Pytania z biblioteki przeniesione do storek (migracja).
- Edytor treści z formatowaniem: pogrubienie, kursywa, podkreślenie, kolor, wyróżnienie, nagłówki, listy, cytaty, tabele i grafiki (wklejanie, przeciąganie, wybór pliku); treść oczyszczana na serwerze.
- Menu użytkownika (rola, przełącznik użytkownika, motyw); „Do aktualizacji” zamiast „Do przeglądu”; „Dodaj user story”.
- Zwarta historia: grupowanie po dniach, filtry kategorii, stronicowanie, szczegóły „było → jest” po kliknięciu.

## 0.3.0 — iteracja 2 (odpowiedź na przegląd iteracji 1)

- Wersja systemu w stopce aplikacji; ten plik.
- Przełącznik motywu (jasny / ciemny / systemowy) i odświeżony wygląd: kolory typów artefaktów i statusów.
- Historia zmian artefaktu (automatyczna, z wartościami „było → jest”) i ręczne notatki.
- Dodawanie i usuwanie powiązań w interfejsie, z wyjaśnieniem.
- Widoki tablicy: kroki procesu (lista), sprinty, linia procesu.
- Biblioteka projektu: reguły, pojęcia i inne artefakty jako lista z kategoriami, filtrami i wyszukiwaniem.
- Tworzenie reguł, pojęć i innych artefaktów w interfejsie; „Wyodrębnij jako regułę” z kryteriów akceptacji.
- Baza wersji demonstracyjnej przeniesiona do Neon (darmowa, bez daty wygaśnięcia, podgląd tabel w przeglądarce).

## 0.2.0 — iteracja 1

- Interfejs React na prawdziwym API: tablica procesu, panel artefaktu (treść, powiązania, wersje, wpływ zmiany), edycja, przegląd aktualności, historia, role.
- Jeden obraz Docker (interfejs + backend), testy end-to-end w przeglądarce.
- Wdrożenie demonstracyjne na Render z hasłem.

## 0.1.0 — iteracja 0

- Backend: model domeny, REST API, role i uprawnienia, wersjonowanie artefaktów, aktualność (podejrzane powiązania), analiza wpływu, dziennik audytu tylko do dopisywania, migracje, dane przykładowe, Docker, CI.
