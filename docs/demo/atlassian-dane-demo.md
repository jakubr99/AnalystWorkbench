# Dane demo do prawdziwej Jiry i Confluence — instrukcja

**Dla kogo:** Jakub (analityk). **Po co:** na darmowej witrynie Atlassian Cloud (osobne konto demo — `docs/plan/iteracja-15-atlassian.md`, sekcja 2) zakładasz ręcznie kilka zgłoszeń i stron, żeby w aplikacji zobaczyć „tę samą skrzynkę, ale z prawdziwą Jirą” (iteracja 15, ADR-31). Wszystkie dane są fikcyjne i spójne z przykładem „Wniosek o kredyt gotówkowy online” (limit 50 000 zł, okres 6–60 miesięcy, BIK, scoring). **Żadnych tokenów tu nie wpisuj** — token API wklejasz tylko w panelu Render.

**Zanim zaczniesz:** witryna ma język angielski (typy zgłoszeń „Story”, „Bug”…), w Jirze jest projekt Scrum o kluczu `KRED`, a w Confluence przestrzeń `KRED`. Jeśli klucze są inne, wpiszesz je w AWB (krok 3 w części C).

---

## A. Jira — 5 zgłoszeń typu Story

W Jirze: **Create** → projekt `KRED` → typ **Story** → wpisz **Summary** i **Description**. W opisie nagłówek „Kryteria akceptacji” wpisz jako nagłówek (w edytorze zacznij linię od `## ` i spacji), a punkty jako listę punktowaną (linie zaczynające się od `* ` i spacji). Opis ma wyglądać dokładnie tak, bo AWB wydziela z niego kryteria akceptacji po nagłówku „Kryteria akceptacji”.

### 1. Wybór kwoty i okresu kredytu

- **Summary:** `Wybór kwoty i okresu kredytu we wniosku online`
- **Labels:** `kredyt-online`
- **Description:**

  Jako Wnioskodawca chcę wybrać kwotę i okres kredytu, aby zobaczyć ratę dopasowaną do moich możliwości.

  ## Kryteria akceptacji
  * Wnioskodawca wybiera kwotę od 1 000 do 50 000 zł.
  * Wnioskodawca wybiera okres od 6 do 60 miesięcy.
  * Po zmianie kwoty lub okresu wysokość raty przelicza się na ekranie.
  * Kwota powyżej limitu kanału online jest odrzucana z komunikatem wskazującym limit.

### 2. Zapis i wznowienie przerwanego wniosku

- **Summary:** `Zapis i wznowienie przerwanego wniosku`
- **Labels:** `kredyt-online`
- **Description:**

  Jako Wnioskodawca chcę wrócić do przerwanego wniosku, aby nie wpisywać danych od początku.

  ## Kryteria akceptacji
  * Wniosek zapisuje się automatycznie po zakończeniu każdego kroku.
  * Po ponownym zalogowaniu Wnioskodawca widzi propozycję dokończenia wniosku.
  * Wniosek niedokończony przez 30 dni jest usuwany, a Wnioskodawca dostaje o tym informację.

### 3. Zgoda na zapytanie do BIK

- **Summary:** `Zgoda na zapytanie do BIK`
- **Labels:** `kredyt-online`, `zgody`
- **Description:**

  Jako Wnioskodawca chcę świadomie wyrazić zgodę na zapytanie do BIK, aby bank mógł ocenić moją zdolność kredytową.

  ## Kryteria akceptacji
  * Treść zgody jest wyświetlana przed przejściem do oceny zdolności kredytowej.
  * Bez zgody na zapytanie do BIK wniosek nie przechodzi dalej.
  * Moment wyrażenia zgody jest zapisywany razem z wnioskiem.
  * Wnioskodawca widzi, co się stanie po odmowie zgody. _(obszar do potwierdzenia z Compliance/Prawnym)_

### 4. Automatyczna decyzja kredytowa — etykieta `scoring`

- **Summary:** `Automatyczna decyzja kredytowa na podstawie scoringu`
- **Labels:** `kredyt-online`, **`scoring`** (to ta etykieta pokazuje dobór kroku skryptem)
- **Description:**

  Jako Bank chcę automatycznie podejmować decyzję kredytową na podstawie wyniku scoringu, aby skrócić czas obsługi wniosku.

  ## Kryteria akceptacji
  * Decyzja jest pozytywna, gdy wynik scoringu jest równy progowi lub wyższy.
  * Próg scoringu jest parametrem konfigurowanym przez Departament Ryzyka.
  * W pozostałych przypadkach decyzja jest negatywna, a Wnioskodawca dostaje informację o przyczynie w zrozumiałym języku.
  * Decyzja jest zapisywana razem z wersją modelu scoringowego.

### 5. Podgląd statusu wniosku dla konsultanta infolinii

- **Summary:** `Podgląd statusu wniosku online dla konsultanta infolinii`
- **Labels:** `operacje`
- **Description:**

  Jako Konsultant infolinii chcę zobaczyć status wniosku klienta, aby odpowiedzieć na pytanie bez przekazywania rozmowy dalej.

  ## Kryteria akceptacji
  * Konsultant widzi status wniosku po numerze wniosku.
  * Konsultant nie widzi pełnego numeru PESEL ani numeru rachunku.
  * Każde wyświetlenie statusu jest zapisywane w dzienniku dostępu.

---

## B. Confluence — strony

W przestrzeni `KRED`:

### 1. Strona „Analiza — AWB” (tu AWB będzie publikować)

Utwórz stronę o tytule `Analiza — AWB` bez nadrzędnej (albo pod stroną główną przestrzeni). Treść wystarczy jedno zdanie, np.: „Strony poniżej tworzy Analyst Workbench (dane demo).”.

### 2. Strona źródłowa — regulamin promocji (do ekstrakcji)

Utwórz stronę `Regulamin promocji „Niższa prowizja na start” (dane fikcyjne)` — może leżeć obok, nie pod „Analiza — AWB”. Treść (nagłówki ustaw jako Heading 2):

> ## Zasady promocji
> Promocja „Niższa prowizja na start” obejmuje wnioski o kredyt gotówkowy złożone online w okresie promocji. Prowizja za udzielenie kredytu wynosi w promocji 0% kwoty kredytu. Promocja dotyczy kwot od 5 000 do 50 000 zł i okresów od 12 do 48 miesięcy.
>
> ## Kto może skorzystać
> Z promocji mogą skorzystać klienci, którzy mają w banku rachunek osobisty co najmniej 3 miesiące. Klient, który ma już kredyt gotówkowy w banku, może skorzystać z promocji tylko raz. Promocji nie łączy się z innymi promocjami na kredyt gotówkowy.
>
> ## Wniosek i decyzja
> Promocyjna prowizja jest ustalana w chwili złożenia wniosku. Jeśli decyzja kredytowa jest negatywna, promocja wygasa dla tego wniosku. Klient powinien dostać decyzję szybko.
>
> ## Sprawy otwarte
> Do ustalenia: czy promocja obejmuje klientów, którzy zrezygnowali z wniosku i złożyli nowy w okresie promocji; jak informować klienta o zmianie warunków promocji w trakcie wniosku (obszar do potwierdzenia z Compliance/Prawnym).

(„szybko” i „sprawy otwarte” są tu celowo — pokażą ostrzeżenie o niejednoznaczności i pytania do biznesu w propozycjach.)

---

## C. Sprawdzenie na Renderze (po scaleniu iteracji 15)

Zmienne w panelu Render (usługa *analyst-workbench* → *Environment*; `render.yaml` bez zmian): `AWB_ATLASSIAN_BASE_URL` (np. `https://awb-demo.atlassian.net`), `AWB_ATLASSIAN_EMAIL`, `AWB_ATLASSIAN_API_TOKEN` (token z id.atlassian.com → Security → API tokens, klasyczny), a **po scaleniu** także `AWB_INTEGRATIONS_MODE=live`. Zmienne `AWB_ATLASSIAN_*` możesz dodać wcześniej, `live` ustaw dopiero po scaleniu. Po zmianie zmiennych Render wdraża usługę od nowa (pierwsze wejście potrwa około minuty).

`live` niczego nie przełącza samo — tylko pozwala administratorowi przełączyć wybrany projekt. Zobacz dalej, dlaczego do próby lepiej użyć nowego projektu.

1. **Nowy projekt bez powiązań.** Projekt KRED z danymi demo ma powiązania zgłoszeń utworzone w symulacji (np. A-02 ↔ KRED-118), więc AWB nie pozwoli go przełączyć (powiązania wskazywałyby na zgłoszenia, których w prawdziwej Jirze nie ma) — to zamierzone zabezpieczenie. Jako administrator dodaj w tej samej przestrzeni **nowy projekt** (np. klucz `DEMO`) z zespołem, procesem i kilkoma krokami (np. „Wniosek”, „Zgody”, „Scoring i decyzja”, „Oferta”). Projekt KRED zostaje na symulacji (z awarią na żądanie i danymi do testów).
2. **Sprawdź połączenie:** Ustawienia → ten projekt → sekcja **Integracje: Atlassian Cloud** → **Sprawdź połączenie**. Oczekiwany wynik: lista ze znacznikami ✓ — konto zalogowane, projekt Jiry i przestrzeń Confluence istnieją, typ Story dostępny, konto może tworzyć zgłoszenia i strony. Przy ✗ komunikat po polsku mówi, co poprawić (np. wygasły token — nowy wkleja się w panelu Render).
3. **Klucz projektu w Jirze i miejsce publikacji:** zakładka **Integracje** → ustawienia integracji projektu (lider zespołu): „klucz projektu w Jirze” = `KRED` (bo AWB-owy projekt nazywa się inaczej), domyślna przestrzeń Confluence `KRED` i strona nadrzędna „Analiza — AWB”, słownik kroków: etykieta `scoring` → krok „Scoring i decyzja”.
4. **Przełącz:** Ustawienia → projekt → **Przełącz na Atlassian Cloud** i potwierdź. W wierszu „Tryb integracji” pojawi się nazwa witryny; w zakładce Integracje znaczniki „Jira Cloud” i „Confluence Cloud”, a przyciski symulacji znikną. Gdy przycisk jest nieaktywny, pod nim jest powód (brak `live`, brak danych połączenia albo powiązania / zadania / propozycje projektu).
5. **Pobierz z Jiry:** Integracje → „Pobierz z Jiry” (typ Story). W skrzynce propozycji (filtr „Pochodzenie: Jira”) powinno być 5 propozycji z cytowanymi numerami zgłoszeń; ta z etykietą `scoring` ma już dobrany krok, pozostałe wymagają wskazania kroku.
6. **Przyjęcie:** przyjmij propozycje (przy każdej wskaż krok, jeśli trzeba). Storki z kryteriami trafiają do procesu, a każda jest powiązana ze zgłoszeniem w Jirze.
7. **Wyślij do Jiry:** zmień opis jednej storki w AWB (nowa wersja), przejdź przez statusy do „zatwierdzona” (jeśli wymaga tego przepływ) i w powiązaniach użyj „Wyślij zmiany do Jiry”. W kolejce wysyłki zadanie przejdzie w „wysłane”; w Jirze zgłoszenie ma zmieniony opis i komentarz „Zaktualizowano z AWB…”.
8. **Zmiana w Jirze + Sprawdź zmiany:** w Jirze edytuj opis innego powiązanego zgłoszenia (np. dopisz kryterium) i wróć do AWB: „Sprawdź zmiany w Jirze i Confluence” → w skrzynce propozycja aktualizacji z różnicami; po zmianach po obu stronach — konflikt z trzema decyzjami.
9. **Publikacja zestawienia:** „Opublikuj w Confluence…” → zestawienie storek (albo rejestr pytań) → przestrzeń `KRED`, strona nadrzędna „Analiza — AWB”. W Confluence pod tą stroną pojawia się nowa strona; ponowna publikacja tego samego zestawu aktualizuje tę samą stronę.
10. **Strona jako źródło:** Źródła → „Z Confluence” → wybierz stronę „Regulamin promocji…”. Dalej zwykła ekstrakcja (maskowanie danych osobowych, propozycje reguł, storek i pytań). AWB czyta tylko strony z przestrzeni ustawionej dla projektu.

**Jeśli coś nie działa:** zacznij od „Sprawdź połączenie”. 401 = nieprawidłowy lub wygasły token; 403 = konto bez uprawnień do projektu lub przestrzeni; „typ Story nie znaleziony” = witryna w innym języku niż angielski. Powrót do symulacji (przycisk „Wróć do symulacji”) jest możliwy tylko w projekcie bez powiązań, otwartych zadań kolejki i czekających propozycji z integracji. Darmowa witryna Atlassian nieużywana przez około 120 dni jest wyłączana — zaloguj się na nią co kilka tygodni.
