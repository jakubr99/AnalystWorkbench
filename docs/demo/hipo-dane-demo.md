# Projekt HIPO — dane do Jiry, Confluence i AWB (przestrzeń na oddanie)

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

> **Stan na demo (Render) różni się od tego pliku.** Zespół Hipoteka: Mateusz Nowak (lider), analitycy Anna Przerwa, Jan Krasnystaw i Monika Bielawa, Julian Osik (kontrybutor), Gracjan Dubowski (czytelnik); Mariusza Kowalskiego nie ma. Gracjan i Mariusz jako analitycy są tylko w danych startowych nowej instalacji. Tam, gdzie kroki niżej mówią „jako Gracjan”, na demo użyj Mateusza Nowaka.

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

---

# Część 2. Pełne zasilenie HIPO (propozycja z 2026-12-22, do akceptacji)

**Po co:** żeby HIPO na Renderze nie świecił pustkami i żeby jeden projekt pokazywał prowadzącemu **wszystkie funkcje**, także operacje AI z iteracji 17 i scenariusz oddania z iteracji 18. Wszystko jest fikcyjne i spójne z częścią 1 (te same kroki S1–S7, osoby, etykiety, R-H01, T-LTV). Część 1 (4 zgłoszenia, 2 strony) robisz najpierw — część 2 ją rozszerza.

**Docelowy obraz projektu po zasileniu:**

| Obszar | Ile | Skąd |
|---|---|---|
| Storki | ~20 (2–4 na krok) | H-01…H-07 w AWB + 4 zgłoszenia z części 1 + 9 zgłoszeń z D1 + storki z transkryptów (D3) |
| Strony Confluence | 5 | 2 z części 1 + 3 z D2 (analiza, regulamin, słownik) |
| Transkrypty | 3 | D3 (warsztat wyceny z nagraniem + 2 krótsze) |
| Biblioteka projektu | 4 reguły, 5 pojęć, 1 wymaganie niefunkcjonalne | D4 |
| Pytania do biznesu | ~8 (2 z danych + 6 z D5 i z transkryptów) | D5 |
| Sprinty | 3 (jeden zamknięty, bieżący, następny) | D6 |

## D1. Jira — 9 kolejnych zgłoszeń (Story)

Format jak w części 1: **Summary**, **Labels**, opis „Jako… chcę… aby…”, nagłówek `## Kryteria akceptacji` i punkty `* `. Do słownika etykieta → krok (część C, krok 3) dopisz: `dane-wnioskodawcow` → S2, `zgody` → S5, `przyjecie` → S6, `umowa` → S7.

| # | Summary | Labels | Co pokazuje |
|---|---|---|---|
| 5 | Dodanie współkredytobiorcy do wniosku | `hipoteka`, `dane-wnioskodawcow` | krok z etykiety (S2) |
| 6 | Weryfikacja tożsamości przez bankowość elektroniczną | `hipoteka`, `dane-wnioskodawcow` | pytanie do Compliance (AI: „Obszary do potwierdzenia”) |
| 7 | Zobowiązania kredytowe w innych bankach | `hipoteka`, `dochody` | kandydat do biblioteki (to samo kryterium co #8) |
| 8 | Wyliczenie zdolności kredytowej dla dwóch wnioskodawców | `hipoteka`, `dochody` | kandydat do biblioteki, „Zaproponuj treść (AI)” |
| 9 | Oświadczenie o stanie cywilnym i rozdzielności majątkowej | `hipoteka`, `zgody` | obszar do potwierdzenia z Prawnym |
| 10 | Zgody marketingowe przy wniosku hipotecznym | `hipoteka`, `zgody` | „Zaproponuj pytania (AI)” |
| 11 | Potwierdzenie przyjęcia wniosku e-mailem i SMS | `hipoteka`, `przyjecie` | zależność od H-05 (zgody) |
| 12 | Wybór terminu podpisania umowy w oddziale | `hipoteka`, `umowa` | „Scenariusze testowe (AI)” |
| 13 | Raport miesięczny wniosków hipotecznych dla zarządu | `hipoteka` | **bez kroku i bez dopasowania** → „Zaproponuj kroki” przez AI |

Opisy i kryteria:

**5. Dodanie współkredytobiorcy do wniosku**
Jako Wnioskodawca chcę dodać współkredytobiorcę, aby wspólnie ubiegać się o kredyt.
* Do wniosku można dodać najwyżej trzech współkredytobiorców.
* Każdy współkredytobiorca podaje swoje dane i dochody osobno.
* Współkredytobiorca potwierdza udział we wniosku w swojej bankowości elektronicznej.

**6. Weryfikacja tożsamości przez bankowość elektroniczną**
Jako Wnioskodawca chcę potwierdzić tożsamość przez bankowość elektroniczną, aby nie iść do oddziału.
* Wnioskodawca loguje się do bankowości elektronicznej swojego banku.
* Dane z banku uzupełniają formularz i nie można ich zmienić ręcznie.
* Przy nieudanej weryfikacji Wnioskodawca dostaje możliwość wizyty w oddziale.

**7. Zobowiązania kredytowe w innych bankach**
Jako Wnioskodawca chcę wpisać zobowiązania w innych bankach, aby bank poprawnie policzył zdolność kredytową.
* Wnioskodawca podaje rodzaj zobowiązania, ratę i saldo.
* Limity na kartach kredytowych są wliczane do zobowiązań.
* Zdolność kredytowa jest liczona zgodnie z rekomendacją nadzorczą — do potwierdzenia z Ryzykiem.

**8. Wyliczenie zdolności kredytowej dla dwóch wnioskodawców**
Jako Wnioskodawca chcę zobaczyć wstępną zdolność kredytową razem ze współkredytobiorcą, aby wiedzieć, na jaką kwotę mogę liczyć.
* Dochody i zobowiązania wszystkich wnioskodawców są sumowane.
* Limity na kartach kredytowych są wliczane do zobowiązań.
* Wynik jest orientacyjny i nie jest decyzją kredytową.

**9. Oświadczenie o stanie cywilnym i rozdzielności majątkowej**
Jako Wnioskodawca chcę złożyć oświadczenie o stanie cywilnym, aby bank wiedział, czy potrzebna jest zgoda małżonka.
* Wnioskodawca wybiera stan cywilny z listy.
* Przy wspólności majątkowej system prosi o dane małżonka.
* Wymagane dokumenty przy rozdzielności majątkowej — do potwierdzenia z Prawnym.

**10. Zgody marketingowe przy wniosku hipotecznym**
Jako Wnioskodawca chcę zdecydować o zgodach marketingowych, aby dostawać tylko oferty, które mnie interesują.
* Każda zgoda jest osobnym polem i domyślnie nie jest zaznaczona.
* Brak zgód marketingowych nie blokuje wniosku.
* Wnioskodawca może później wycofać zgodę.

**11. Potwierdzenie przyjęcia wniosku e-mailem i SMS**
Jako Wnioskodawca chcę dostać potwierdzenie przyjęcia wniosku, aby mieć pewność, że bank go otrzymał.
* Po wysłaniu wniosku Wnioskodawca dostaje e-mail i SMS z numerem wniosku.
* Potwierdzenie trafia do wszystkich wnioskodawców.
* Powiadomienie zostaje wysłane szybko.

(„szybko” celowo — ostrzeżenie o niejednoznaczności i pytanie.)

**12. Wybór terminu podpisania umowy w oddziale**
Jako Kredytobiorca chcę wybrać termin podpisania umowy w oddziale, aby dopasować go do swojego kalendarza.
* Kredytobiorca widzi wolne terminy w wybranym oddziale na 14 dni naprzód.
* Kredytobiorca może raz zmienić termin bez kontaktu z doradcą.
* Dzień przed terminem Kredytobiorca dostaje przypomnienie SMS.

**13. Raport miesięczny wniosków hipotecznych dla zarządu**
Jako dyrektor sprzedaży chcę co miesiąc dostać zestawienie liczby i kwot wniosków, aby oceniać wyniki kanału online.
* Zestawienie pokazuje liczbę wniosków, średnią kwotę i odsetek wniosków przyjętych.
* Dane są w podziale na miesiące.
* Zestawienie jest dostępne w pliku do pobrania.

## D2. Confluence — 3 strony w przestrzeni `HIPO`

Wszystkie pod stroną główną, nagłówki jako Heading 2, dopisek „(dane fikcyjne)” w tytule.

**1. `Analiza biznesowa: kredyt hipoteczny online (dane fikcyjne)`** — źródło do ekstrakcji storek.
> ## Cel
> Klient składa wniosek o kredyt hipoteczny online, od wyboru celu kredytu do podpisania umowy w oddziale. Doradca przejmuje wniosek dopiero przy decyzji.
> ## Zakres
> Wniosek obejmuje do czterech wnioskodawców. Wkład własny, wycena nieruchomości i dokumenty dochodowe są obsługiwane online. Umowę podpisuje się w oddziale.
> ## Wymagania
> Wniosek zapisuje się automatycznie co minutę. Klient widzi listę brakujących dokumentów. Po zmianie wartości nieruchomości LTV jest przeliczane od razu. System powinien działać szybko także w godzinach szczytu.
> ## Sprawy otwarte
> Czy kanał online obsługuje kredyt na budowę domu systemem gospodarczym? Kto zatwierdza wyjątki od progu LTV?

**2. `Regulamin kredytu hipotecznego — wyciąg (dane fikcyjne)`** — źródło reguł do biblioteki.
> ## Okres kredytowania
> Okres kredytowania wynosi od 5 do 35 lat. Wiek kredytobiorcy w dniu spłaty ostatniej raty nie może przekroczyć wartości ustalonej przez bank.
> ## Waluta
> Kredyt jest udzielany wyłącznie w złotych.
> ## Ubezpieczenie
> Nieruchomość musi być ubezpieczona przez cały okres kredytowania, a prawa z polisy są cedowane na bank.
> ## Postanowienia do potwierdzenia
> Treść informacji przedumownych i okres na odstąpienie od umowy — obszar do potwierdzenia z Prawnym.

**3. `Słownik pojęć — kredyt hipoteczny (dane fikcyjne)`** — źródło pojęć.
> ## Operat szacunkowy
> Dokument rzeczoznawcy majątkowego z wyceną nieruchomości.
> ## Współkredytobiorca
> Osoba, która razem z wnioskodawcą odpowiada za spłatę kredytu.
> ## Księga wieczysta
> Rejestr praw do nieruchomości, w którym wpisuje się hipotekę banku.
> ## Wkład własny
> Część ceny nieruchomości pokrywana ze środków kredytobiorcy.

## D3. Transkrypty warsztatów (3)

| Plik | Co daje | Jak wprowadzić |
|---|---|---|
| `10-warsztat-hipo-wycena-ltv.vtt` (PR 75) | 5 propozycji **z nagrania** (pewny wynik): nowa storka wyceny, pytanie, zmiana R-H01 80%/90% → H-01 „Do aktualizacji”, pojęcie, zmiana H-04 | Źródła → Teams → „HIPO: nieruchomość, wycena i LTV” (symulacja Teams działa też w projekcie na Atlassian) |
| `11-warsztat-hipo-zgody.vtt` | zgody, stan cywilny, pytania do Prawnego (heurystyka symulacji albo prawdziwy model) | Źródła → Dodaj źródło → Plik |
| `12-warsztat-hipo-umowa.vtt` | podpisanie umowy, harmonogram, termin w oddziale | Źródła → Dodaj źródło → Plik |

Pliki 11 i 12 są w `examples/kredyt-hipoteczny/transkrypty-do-wgrania/` (ten PR; osobny katalog, bo nie są częścią symulacji Teams). Bez nagrania dają wynik heurystyki symulacji; z prawdziwym modelem (Gemini) — pełną ekstrakcję.

## D4. Biblioteka projektu

| Klucz | Typ | Nazwa | Treść | Kategoria |
|---|---|---|---|---|
| R-H02 | reguła | Okres kredytowania od 5 do 35 lat | Okres kredytowania wynosi od 5 do 35 lat (Regulamin, wyciąg). | Limity i progi |
| R-H03 | reguła | Limity kart kredytowych wliczane do zobowiązań | Przy zdolności kredytowej limity na kartach liczą się jak zobowiązanie. Sposób liczenia — do potwierdzenia z Ryzykiem. | Zdolność kredytowa |
| R-H04 | reguła | Kredyt wyłącznie w złotych | Kredyt hipoteczny jest udzielany tylko w PLN. | Produkt |
| T-OPERAT | pojęcie | Operat szacunkowy | Dokument rzeczoznawcy z wyceną nieruchomości. | Słownik |
| T-WSPOLKREDYTOBIORCA | pojęcie | Współkredytobiorca | Osoba, która razem z wnioskodawcą odpowiada za spłatę. | Słownik |
| T-KW | pojęcie | Księga wieczysta | Rejestr praw do nieruchomości. | Słownik |
| T-WKLAD | pojęcie | Wkład własny | Część ceny pokrywana ze środków kredytobiorcy. | Słownik |
| NFR-H01 | wymaganie niefunkcjonalne | Autozapis wniosku | Wniosek zapisuje się co minutę; utrata połączenia nie traci danych. | Niezawodność |

Część z nich **nie wpisuj ręcznie** — pokaż, jak powstają: R-H03 z kandydata (zgłoszenia #7 i #8 mają to samo kryterium → Biblioteka → Kandydaci → „Zaproponuj treść (AI)”), T-OPERAT z transkryptu 10, T-KW i T-WKLAD z ekstrakcji strony „Słownik pojęć”. Ręcznie: R-H02, R-H04, NFR-H01, T-WSPOLKREDYTOBIORCA.

Powiązania do dodania: H-07 → R-H04, #12 → T-KREDYTOBIORCA, #5 → T-WSPOLKREDYTOBIORCA, #7 i #8 → R-H03, H-01 → NFR-H01.

## D5. Pytania do biznesu

Obok 2 pytań z danych (H-04, H-05):

| Storka | Pytanie | Do kogo | Priorytet |
|---|---|---|---|
| H-01 | Kto zatwierdza wyjątki od progu LTV i w jakim trybie? | Ryzyko | wysoki |
| H-03 | Czy dochód z najmu nieruchomości jest akceptowany? | Ryzyko | średni |
| #6 | Czy weryfikacja tożsamości przez bank zewnętrzny jest wystarczająca? | Compliance | krytyczny |
| #9 | Jakich dokumentów wymagamy przy rozdzielności majątkowej? | Prawny | wysoki |
| #11 | W jakim czasie potwierdzenie musi dotrzeć do klienta? | Biznes/Produkt | niski |
| H-07 | Czy klient może podpisać umowę kwalifikowanym podpisem elektronicznym? | Prawny | średni |

Dwa ostatnie zostaw otwarte. Na pytanie z H-01 odpowiedz „Komitet ryzyka, raz w miesiącu” i utwórz z odpowiedzi storkę — pokazuje „storkę z odpowiedzi”. Kilka kolejnych pytań wygeneruje „Zaproponuj pytania (AI)” i „Obszary do potwierdzenia (AI)”.

## D6. Sprinty (Zespół → Sprinty)

| Sprint | Daty | Cel | Storki | Stan |
|---|---|---|---|---|
| HIPO Sprint 1 | 2026-12-07 – 2026-12-18 | Start wniosku i wkład własny | H-01, #1 | zamknij (zatwierdza lider) |
| HIPO Sprint 2 | 2026-12-21 – 2027-01-08 | Dochody, nieruchomość, wycena | H-02, H-03, H-04, #2, #3, #7, #8 | bieżący |
| HIPO Sprint 3 | 2027-01-11 – 2027-01-22 | Zgody, przyjęcie, umowa | H-05, H-06, #9, #10, #11 | następny |

Pulpit lidera pokaże wtedy postęp sprintu, terminy i obciążenie analityków (Gracjan / Mariusz).

## D7. Kolejność wprowadzania (ok. 60–90 minut)

1. Część 1, kroki C1–C4 (konta, zespół, integracje, Atlassian).
2. **Jira:** 4 zgłoszenia z części 1 + 9 z D1. Słownik etykiet uzupełniony o 4 nowe.
3. **Confluence:** 2 strony z części 1 + 3 z D2.
4. AWB jako Gracjan: **Integracje → Pobierz z Jiry** → skrzynka: przyjmij propozycje z krokiem; dla #4 i #13 kliknij „Zaproponuj kroki” (skrypt dobierze S7 dla #4, AI zaproponuje krok dla #13).
5. **Źródła:** strony „Analiza biznesowa”, „Regulamin”, „Słownik pojęć” → przyjmij reguły, pojęcia, pytania.
6. **Źródła → Teams:** transkrypt 10 (warsztat wyceny) → przyjmij 5 propozycji. Potem dodaj 11 i 12 jako plik (Dodaj źródło → Plik).
7. **Biblioteka** (Mateusz jako lider): R-H02, R-H04, NFR-H01, T-WSPOLKREDYTOBIORCA ręcznie; R-H03 z kandydata przez „Zaproponuj treść (AI)”; powiązania z D4.
8. **Pytania** z D5, odpowiedź na pytanie H-01 i storka z odpowiedzi.
9. **Sprinty** z D6; zamknięcie Sprintu 1.
10. **Pokaz AI (iteracja 17–18)** na tak przygotowanych danych: H-01 „Do aktualizacji” → „Dostosuj do zmiany (AI)” → „Przekaż do Jiry”; R-H01 → Wpływ zmiany → „Komunikat o zmianie”; #12 → „Scenariusze testowe (AI)” → „Pobierz .md”; #6 → „Obszary do potwierdzenia (AI)”.

## D8. Co można zrobić automatycznie (do Twojej decyzji, nic nie jest uruchomione)

- **Jira i Confluence (D1, D2):** masz podłączony konektor Atlassian. Po Twojej akceptacji tej listy mogę w osobnym kroku założyć 9 zgłoszeń i 3 strony przez konektor — to zapis w Twojej prawdziwej Jirze i Confluence, więc tylko na wyraźne „tak”.
- **Biblioteka, pytania, sprinty (D4–D6):** da się to wprowadzić skryptem przez API aplikacji (logowanie jako lider, potem `POST /projects/{id}/artifacts`, `POST /relations`, `POST /artifacts/{id}/questions`, `POST /projects/{id}/sprints`). Proponuję tego **nie** robić: ręczne wprowadzenie albo przez skrzynkę propozycji pokazuje funkcje, a skrypt zostawiłby dane bez historii „skąd się wzięły”. Wyjątek do rozważenia: sprinty (czysta administracja).
- **Transkrypty (D3):** nie wymagają skryptu — import w aplikacji.
