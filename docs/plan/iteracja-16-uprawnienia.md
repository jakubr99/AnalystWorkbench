# Iteracja 16 — użytkownicy, dostęp per projekt i dane HIPO (propozycja zakresu)

**Stan:** przyjęta — Jakub 2026-12-21 20:46: wszystkie założenia Z16-1…Z16-11 według rekomendacji. Kod — iteracja 16, dwa PR. **Data:** 2026-12-21. **Baza kodu:** `main` po zamknięciu iteracji 15 (0.16.0).
**Wykonał:** Claude, model Opus 5.5. **Agenci pomocniczy:** nie używano (sam dokument planu, bez zmian w kodzie).
**Numery:** ADR-32 (ostatni na `main`: ADR-31, zamknięcie iteracji 15 nie dodaje ADR), wpisy backlogu od 135.

Źródło: uwagi Jakuba z testu na Renderze (2026-12-21, projekt HIPO), sześć punktów. Punkty 1, 2 i 5 zmieniają model uprawnień (ADR-16, ADR-18, ADR-28), dlatego najpierw ten plan, potem kod. Punkty 3, 4 i 6 to drobne poprawki ekranów.

## 1. Uwagi i przyczyny (sprawdzone w kodzie)

| # | Uwaga | Przyczyna |
|---|---|---|
| 1 | Użytkowników dodaje się „dziwnie” przez listę zespołu, nie da się ich usunąć | Konto powstaje samo: przy wyborze „Osoba spoza listy (podaj e-mail)” w zespole i przy każdym logowaniu nowym e-mailem (`get_current_user`). Nie ma ekranu użytkowników ani usuwania |
| 2 | Gracjan jest w zespole HIPO, a widzi KRED i jego procesy | **Zgodnie z ADR-18 dostęp jest per przestrzeń**: członek zespołu dowolnego projektu dostaje dostęp do całej przestrzeni. HIPO i KRED są w jednej przestrzeni „Departament Kredytów Detalicznych” |
| 3 | Checkboxy typów zgłoszeń w Integracjach są brzydkie | Zwykłe `input type=checkbox` przeglądarki |
| 4 | Etykieta „AI” przy pochodzeniu storki z Jiry | Sekcja „Pochodzenie” ma na sztywno chip „AI”, choć wersja powstała z propozycji integracji (bez AI, ADR-30) |
| 5 | W HIPO można usunąć powiązanie pojęcia wspólnego z storką KRED; nie da się zmienić zakresu pojęcia; powiązania do cudzych projektów są klikalne | Usunięcie relacji sprawdza tylko rolę w przestrzeni; zmiany zakresu (projekt ↔ przestrzeń) nie ma w ogóle; panel nie wie nic o dostępie do projektu |
| 6 | Wycofany proces widać w drzewie bez „pokaż wycofane” | Do poprawy w panelu ustawień (filtr pomija zaznaczony/proces z wycofanym znacznikiem) |

## 2. Założenia do akceptacji

| Nr | Pytanie | Rekomendacja | Alternatywa |
|---|---|---|---|
| **Z16-1** | Kto zakłada konta? | **Tylko administrator**, nowy panel **Ustawienia → Użytkownicy**: lista (imię i nazwisko, e-mail, administrator, aktywny, zespoły), „Dodaj użytkownika”, edycja nazwy i e-maila, nadanie/odebranie administratora | Zostawić zakładanie z poziomu zespołu (odrzucone przez Jakuba) |
| **Z16-2** | Usuwanie użytkownika | **„Usuń”** tylko dla konta bez śladów pracy (brak wpisów w historii, storek, wersji) — np. literówka w e-mailu. Pozostałe: **„Dezaktywuj”** — osoba znika z list wyboru i ze wszystkich zespołów, nie może się zalogować, a jej storki i historia zostają (dziennik audytu jest tylko do dopisywania). Blokada, gdy jest liderem procesu albo jedynym liderem zespołu (komunikat, kogo najpierw zmienić). „Aktywuj” przywraca konto bez zespołów | Fizyczne usuwanie wszystkich (niemożliwe przy dzienniku tylko do dopisywania) |
| **Z16-3** | Zespół: skąd osoby? | Lider zespołu i administrator **wybierają tylko z listy aktywnych użytkowników**; znika „Osoba spoza listy (podaj e-mail)” | — |
| **Z16-4** | Logowanie (tryb deweloperski / demo) nieznanym e-mailem | **Brak automatycznego zakładania konta** — komunikat „Nie ma takiego konta. Poproś administratora o dodanie”. Wyjątek: adresy z `AWB_ADMIN_EMAILS` i domyślny użytkownik deweloperski (żeby pusta instalacja dała się uruchomić). Przełącznik użytkownika pokazuje tylko istniejące konta | Zostawić zakładanie przy logowaniu (wtedy lista użytkowników znowu się „rozjedzie”) |
| **Z16-5** | Dostęp do projektów (uwaga 2) | **Dostęp per projekt:** projekt i jego treść (procesy, storki, elementy biblioteki projektu, pytania, źródła, propozycje, sprinty, integracje, pulpit, historia) widzą tylko członkowie **zespołu tego projektu**, a rola w projekcie = rola w jego zespole. **Przestrzeń** zostaje wspólna: elementy „wspólne dla przestrzeni” widzą członkowie zespołów wszystkich jej projektów. Administrator — bez zmian (struktura, bez treści). Bez migracji: wystarczą istniejące `team_members` i `projects.team_id`; sprawdzanie w `api/deps.py` (`load_project`, `load_artifact`, …) i w listach | Przenieść HIPO do osobnej przestrzeni (zero kodu, ale HIPO traci wspólną bibliotekę z KRED — odrzucam, bo wspólne pojęcia to sens przestrzeni) |
| **Z16-6** | Powiązania z elementami projektu, do którego nie mam dostępu (uwaga 5) | Pokazane **wyszarzone, nieklikalne**: typ i projekt, np. „storka projektu KRED — brak dostępu do projektu”, **bez tytułu i klucza** (tytuł storki to już treść). Licznik „używany przez N elementów” zostaje pełny, żeby było widać, że zmiana pojęcia dotknie innych. To samo w mapie powiązań (szary węzeł) i „Wpływie zmiany” (liczba elementów w niedostępnych projektach). Przestrzeni to nie dotyczy | Ukryć je całkiem (wtedy analityk HIPO nie wie, że zmiana pojęcia oznaczy storki KRED „Do aktualizacji”) |
| **Z16-7** | Kto usuwa powiązanie | Powiązanie należy do **elementu, który zależy** (źródła relacji). Usuwa je analityk projektu tego elementu (dla elementu wspólnego — analityk dowolnego projektu przestrzeni). W HIPO krzyżyk przy storkach KRED znika, API zwraca 403 | Każdy analityk przestrzeni (dzisiejszy stan, odrzucony uwagą 5) |
| **Z16-8** | Kto zmienia zakres elementu biblioteki (projekt ↔ przestrzeń) | Nowa akcja w panelu elementu, **bez nowej wersji** (jak status; wpis audytu `artifact.scope_changed`): **„Udostępnij całej przestrzeni”** — lider zespołu projektu, do którego element należy; **„Zawęź do projektu X”** — lider zespołu projektu X, i tylko gdy z elementu nie korzystają elementy innych projektów (inaczej blokada z liczbą powiązań). Edycja treści elementu wspólnego bez zmian: analityk dowolnego projektu przestrzeni; zmiana i tak oznacza zależne storki „Do aktualizacji” | Zakres zmienia tylko administrator (odrzucam: administrator nie widzi treści, ADR-16) |
| **Z16-9** | Drobne: checkboxy, chip „AI”, wycofany proces | Checkboxy jako **przełączane pigułki** (jak filtry „Wszystkie / Pojęcia” w Bibliotece). W „Pochodzeniu” chip zależy od źródła wersji: **„AI”** dla operacji AI, **„Jira” / „Confluence”** dla propozycji z integracji, bez chipu dla ręcznej. Wycofany proces ukryty bez „pokaż wycofane” | — |
| **Z16-10** | HIPO jako przestrzeń na oddanie (Twoja propozycja) | **Tak, dobry pomysł** — jedna spójna historia zamiast danych testowych. Konkretnie: (a) dane przykładowe (`seed`) dostają projekt **HIPO „Kredyt hipoteczny”** z Twoimi 7 krokami, zespołem HIPO i kilkoma storkami korzystającymi ze wspólnych pojęć z KRED — od razu widać dostęp per projekt i wyszarzone powiązania; (b) KRED zostaje jako drugi projekt przestrzeni (testy e2e i przykłady używają jego kluczy); (c) `docs/demo/hipo-dane-demo.md` — treści storek do Jiry HIPO i strona źródłowa do Confluence HIPO, spójne z seedem; (d) od tej iteracji nowe przykłady, zrzuty i przewodnik opieramy na HIPO. Dane na Renderze nie są nadpisywane (seed nie rusza istniejącej przestrzeni) | Przepisać całe dane demo z KRED na HIPO (duża zmiana testów e2e i przykładów skilli tuż przed oddaniem — odrzucam) |
| **Z16-11** | Numer iteracji | **Iteracja 16** = te poprawki. Dotychczas zaplanowana treść 16 (uwaga 132 „Zaproponuj kroki (AI)”, backlog 88, 94) przesuwa się na **17**; oddanie zostaje 18 | Zrobić to jako poprawki iteracji 15 (za duże, zmienia model uprawnień) |

## 3. Podział pracy (po akceptacji)

1. **PR 1 — backend + API + testy** (gałąź od `main` po 0.16.0): użytkownicy (Z16-1…4), dostęp per projekt (Z16-5), powiązania i zakres (Z16-6…8), ADR-32, `docs/dev/*`. Testy: osoba z zespołu HIPO dostaje 404 na projekt, storkę i proces KRED; widzi element wspólny; nie usuwa relacji storki KRED; zmiana zakresu i jej blokady; dezaktywacja i blokady.
2. **PR 2 — ekrany + e2e + zrzuty** (na gałęzi PR 1): panel Użytkownicy, wybór osób w zespole, wyszarzone powiązania, akcja zakresu, poprawki Z16-9, seed HIPO i `docs/demo/hipo-dane-demo.md` (Z16-10), przewodnik, `docs/iteracje.md`, zrzuty w `docs/zrzuty/iteracja-16/`.

Wersję (0.17.0) i CHANGELOG podbija osobny PR zamykający, po scaleniu obu.

## 4. Ryzyka

- **Zmiana zakresu sprawdzeń uprawnień** dotyka niemal wszystkich endpointów projektu. Dlatego sprawdzanie zostaje w jednym miejscu (`api/deps.py`), a testy backendu sprawdzają każdą grupę endpointów z perspektywy osoby spoza zespołu projektu.
- **Testy e2e** logują się nagłówkiem z dowolnym e-mailem — po Z16-4 konta testowe muszą istnieć w danych przykładowych (już istnieją dla KRED; dojdą konta HIPO).
- **Render:** po wdrożeniu Gracjan przestanie widzieć KRED od razu (dostęp liczony z zespołów, bez migracji). Osoby założone dotąd przez logowanie zostaną na liście użytkowników — możesz je usunąć albo dezaktywować w nowym panelu.
