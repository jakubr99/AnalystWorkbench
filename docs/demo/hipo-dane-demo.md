# Projekt HIPO — dane do Jiry i Confluence (przestrzeń na oddanie)

**Dla kogo:** Jakub (analityk). **Po co:** projekt HIPO („Kredyt hipoteczny”, decyzja z 2026-12-21) jest docelową przestrzenią na oddanie projektu. Pokazuje pełną ścieżkę na prawdziwej Jirze i Confluence: storki w AWB, zgłoszenia w Jirze pobierane do skrzynki, strona Confluence jako źródło i dostęp per projekt (ADR-32). KRED zostaje demem symulacji. Wszystkie dane są fikcyjne. **Żadnych tokenów tu nie wpisuj**, bo token API jest tylko w panelu Render.

Treści są spójne z danymi przykładowymi (`backend/app/seed/hipoteka.py`):

| | |
|---|---|
| **Proces** | „Wnioskowanie o kredyt hipoteczny”, kroki S1–S7: Nowy wniosek, Dane wnioskodawców, Dochody i zobowiązania, Nieruchomości, Zgody i oświadczenia, Przyjęcie wniosku, Podpisanie umowy kredytowej |
| **Zespół** | „Zespół Hipoteka”: Mateusz Nowak (lider zespołu), Gracjan Dubowski i Mariusz Kowalski (analitycy) |
| **Storki w AWB** | H-01…H-07 (po jednej na krok) |
| **Biblioteka projektu** | T-LTV, R-H01 (próg LTV do potwierdzenia z Ryzykiem) |
| **Wspólne pojęcia przestrzeni** | T-WNIOSKODAWCA, T-KREDYTOBIORCA, T-RRSO (z projektu KRED) |

Na Renderze jest projekt HIPO, który założyłeś ręcznie, i dane przykładowe go nie nadpisują. Jeśli HIPO już istnieje, seed pomija ten projekt. Zgłoszenia poniżej **uzupełniają** H-01…H-07 i nie powtarzają ich, więc po pobraniu z Jiry nie powstaną duplikaty.

---

## A. Jira — projekt `HIPO`, 4 zgłoszenia typu Story

W Jirze kliknij **Create**, wybierz projekt `HIPO` i typ **Story**. Wpisz **Summary**, **Labels** i **Description**. Nagłówek „Kryteria akceptacji” ustaw jako nagłówek (linia zaczyna się od `## `), a punkty jako listę punktowaną (`* `).

Etykiety odpowiadają krokom, więc najpierw w AWB dodaj słownik etykieta → krok (część C, krok 3).

### 1. Wkład własny i wstępne LTV (etykieta `nowy-wniosek` → S1)

- **Summary:** `Wkład własny i wstępny wskaźnik LTV`
- **Labels:** `hipoteka`, `nowy-wniosek`
- **Description:**

  Jako Wnioskodawca chcę podać wysokość wkładu własnego, aby zobaczyć, czy wskaźnik LTV pozwala kontynuować wniosek online.

  ## Kryteria akceptacji
  * Wnioskodawca podaje wkład własny kwotowo albo procentowo.
  * System liczy wskaźnik LTV z kwoty kredytu i wartości nieruchomości.
  * Gdy LTV przekracza próg ustalony przez Departament Ryzyka, Wnioskodawca widzi informację o kontakcie z doradcą.
  * Wartość progu LTV jest parametrem, nie stałą w aplikacji.

### 2. Dokumenty dochodowe (etykieta `dochody` → S3)

- **Summary:** `Załączanie dokumentów potwierdzających dochód`
- **Labels:** `hipoteka`, `dochody`
- **Description:**

  Jako Wnioskodawca chcę załączyć dokumenty potwierdzające dochód, aby nie dostarczać ich w oddziale.

  ## Kryteria akceptacji
  * Lista wymaganych dokumentów zależy od źródła dochodu.
  * Wnioskodawca załącza pliki PDF lub zdjęcia o rozmiarze do ustalonego limitu.
  * Każdy wnioskodawca załącza dokumenty dotyczące swojego dochodu.
  * Brak dokumentu nie blokuje wysłania wniosku, ale trafia na listę brakujących dokumentów.

### 3. Zamówienie wyceny nieruchomości (etykieta `nieruchomosc` → S4)

- **Summary:** `Zamówienie wyceny nieruchomości online`
- **Labels:** `hipoteka`, `nieruchomosc`
- **Description:**

  Jako Wnioskodawca chcę zamówić wycenę nieruchomości z poziomu wniosku, aby szybko poznać decyzję.

  ## Kryteria akceptacji
  * Wnioskodawca wybiera termin oględzin z dostępnych terminów rzeczoznawcy.
  * Przed zamówieniem Wnioskodawca widzi koszt wyceny i kto go ponosi.
  * Po wykonaniu wyceny wartość nieruchomości we wniosku jest aktualizowana, a LTV przeliczane.

  (Celowo „szybko” i otwarta sprawa kosztu wyceny. To samo pytanie jest w AWB przy H-04, a skrzynka pokaże ostrzeżenie o niejednoznaczności.)

### 4. Harmonogram spłat przed podpisaniem (bez etykiety kroku)

- **Summary:** `Podgląd harmonogramu spłat przed podpisaniem umowy`
- **Labels:** `hipoteka`
- **Description:**

  Jako Kredytobiorca chcę zobaczyć harmonogram spłat w wariancie rat równych i malejących, aby wybrać wariant przed podpisaniem umowy.

  ## Kryteria akceptacji
  * Harmonogram pokazuje każdą ratę z podziałem na kapitał i odsetki.
  * Kredytobiorca przełącza wariant rat równych i malejących.
  * Harmonogram pokazuje RRSO i całkowity koszt kredytu.

  (Bez etykiety kroku, więc w skrzynce trzeba wskazać krok ręcznie, tu S7.)

---

## B. Confluence — przestrzeń `HIPO`

### 1. Strona „Analiza — AWB” (miejsce publikacji)

Utwórz stronę `Analiza — AWB` pod stroną główną przestrzeni. Wystarczy jedno zdanie: „Strony poniżej tworzy Analyst Workbench (dane demo).”.

### 2. Strona źródłowa — procedura wkładu własnego (do ekstrakcji)

Utwórz stronę `Procedura: wkład własny i zabezpieczenie kredytu hipotecznego (dane fikcyjne)`. Nagłówki ustaw jako Heading 2:

> ## Wkład własny
> Wnioskodawca wnosi wkład własny ze środków własnych. Wysokość wymaganego wkładu własnego zależy od wskaźnika LTV i jest ustalana przez Departament Ryzyka. Wkładem własnym może być także wartość działki, na której powstaje budowany dom.
>
> ## Zabezpieczenie
> Zabezpieczeniem kredytu jest hipoteka na nieruchomości. Do czasu wpisu hipoteki do księgi wieczystej bank może pobierać dodatkową opłatę. Nieruchomość musi być ubezpieczona od ognia i innych zdarzeń losowych, a polisa jest cedowana na bank.
>
> ## Wycena
> Wartość nieruchomości ustala rzeczoznawca na podstawie operatu szacunkowego. Bank może przyjąć operat dostarczony przez Wnioskodawcę, jeśli nie jest starszy niż ustalony okres. Wycena powinna być wykonana sprawnie.
>
> ## Sprawy otwarte
> Do ustalenia: czy opłata do czasu wpisu hipoteki jest dopuszczalna i w jakiej formie (obszar do potwierdzenia z Compliance/Prawnym); jaki jest maksymalny wiek operatu przyjmowanego przez bank; czy ubezpieczenie z oferty banku jest obowiązkowe.

Słowo „sprawnie” i sprawy otwarte są tu celowo. Pokażą ostrzeżenie o niejednoznaczności i pytania do biznesu w propozycjach.

---

## C. Sprawdzenie na Renderze

1. **Konta.** Jako administrator otwórz **Ustawienia → Użytkownicy** i upewnij się, że są konta Mateusza Nowaka, Gracjana Dubowskiego i Mariusza Kowalskiego. Po iteracji 16 konta zakłada tylko administrator, więc zespół wybiera osoby z tej listy.
2. **Zespół i dostęp.** „Zespół Hipoteka” przypisz do projektu HIPO. Zaloguj się jako Gracjan Dubowski. Powinien widzieć tylko projekt HIPO. W pojęciu wspólnym (np. T-WNIOSKODAWCA) powiązania ze storkami KRED są wyszarzone z dopiskiem „brak dostępu do projektu”, bez klucza i bez ✕.
3. **Integracje projektu** (lider zespołu, zakładka Integracje): klucz projektu w Jirze `HIPO`, przestrzeń Confluence `HIPO`, strona nadrzędna „Analiza — AWB”. Słownik kroków: `nowy-wniosek` → Nowy wniosek, `dochody` → Dochody i zobowiązania, `nieruchomosc` → Nieruchomości. Typ zgłoszenia: Story.
4. **Sprawdź połączenie i przełącz** projekt na Atlassian Cloud (Ustawienia → HIPO), tak jak w `atlassian-dane-demo.md`, część C, kroki 2 i 4. Przełączenie działa tylko w projekcie bez powiązań z symulacji.
5. **Pobierz z Jiry** (typ Story). W skrzynce są 4 propozycje: trzy mają dobrany krok z etykiety, a czwarta (harmonogram) czeka na wybór kroku. Chip pochodzenia pokazuje „Jira”, nie „AI”.
6. **Strona jako źródło.** Źródła → „Z Confluence” → „Procedura: wkład własny…”. Ekstrakcja powinna zaproponować regułę o wkładzie własnym powiązaną z T-LTV lub R-H01 oraz pytania do Compliance/Prawnego i Ryzyka.
7. **Zakres pojęcia.** Jako lider zespołu HIPO otwórz T-LTV → „Zmień zakres…” → „Cała przestrzeń”. Pojęcie staje się wspólne i widzą je też analitycy KRED. Zawężenie z powrotem jest zablokowane, gdy używa go storka z innego projektu.
