# Dane przykładowe — Wniosek o kredyt gotówkowy online

> Materiał fikcyjny, przygotowany do testu skilli. Zawiera **celowo wprowadzone problemy** typowe dla prawdziwych backlogów: luki, sprzeczności, niejednoznaczności, duplikaty.

**Przestrzeń:** Departament Kredytów Detalicznych · **Projekt:** Cyfrowy kredyt gotówkowy
**Analitycy:** A — kanał cyfrowy · B — scoring i decyzja · C — core banking

## Proces: Wniosek kredytowy online

| Krok | Nazwa |
|---|---|
| S1 | Identyfikacja klienta |
| S2 | Zgody i oświadczenia |
| S3 | Weryfikacja zdolności kredytowej |
| S4 | Decyzja kredytowa |
| S5 | Prezentacja oferty |
| S6 | Zawarcie umowy |
| S7 | Wypłata środków |

## Słownik

| Pojęcie | Definicja | Autor |
|---|---|---|
| Wnioskodawca | Osoba składająca wniosek o kredyt w kanale online | A |

## Reguły biznesowe

| ID | Właściciel | Reguła |
|---|---|---|
| R-01 | A | Maksymalna kwota kredytu w kanale online wynosi 50 000 zł. |
| R-02 | B | Próg scoringu dla decyzji pozytywnej jest parametrem konfigurowalnym przez Departament Ryzyka. |

## User stories

### A-01 Rozpoczęcie wniosku online
- **Właściciel:** A · **Krok:** S1 · **Sprint:** 4
- **Treść:** Jako Wnioskodawca chcę rozpocząć wniosek o kredyt w aplikacji mobilnej, aby szybko otrzymać kredyt.
- **AC:**
  1. Wnioskodawca jest zalogowany do aplikacji mobilnej.
  2. Formularz wniosku ładuje się szybko.
  3. Wnioskodawca wybiera kwotę od 1 000 do 50 000 zł.
  4. Wnioskodawca wybiera okres od 6 do 60 miesięcy.

### A-02 Dane osobowe Wnioskodawcy
- **Właściciel:** A · **Krok:** S1 · **Sprint:** 4
- **Treść:** Jako Wnioskodawca chcę, aby moje dane osobowe zostały uzupełnione automatycznie, aby nie wpisywać ich ręcznie.
- **AC:**
  1. Dane osobowe są uzupełniane z danych banku.
  2. Numer PESEL jest walidowany (11 cyfr, suma kontrolna).
  3. Wnioskodawca może edytować adres korespondencyjny.

### A-03 Zgody i oświadczenia
- **Właściciel:** A · **Krok:** S2 · **Sprint:** 4
- **Treść:** Jako Wnioskodawca chcę zaznaczyć wymagane zgody, aby móc kontynuować.
- **AC:**
  1. Wyświetlane są zgody: na przetwarzanie danych, na zapytanie do BIK, marketingowa.
  2. Zgody wymagane muszą być zaznaczone, aby przejść dalej.

### A-04 Prezentacja oferty
- **Właściciel:** A · **Krok:** S5 · **Sprint:** 5
- **Treść:** Jako Wnioskodawca chcę zobaczyć ofertę z RRSO, wysokością raty i całkowitym kosztem kredytu, aby podjąć decyzję.
- **AC:**
  1. Oferta jest prezentowana zgodnie z decyzją kredytową.
  2. Wnioskodawca może zmienić kwotę w ramach limitu 50 000 zł.
  3. Wyświetlany jest przycisk „Akceptuję”.

### B-01 Weryfikacja danych klienta
- **Właściciel:** B · **Krok:** S3 · **Sprint:** 6
- **Treść:** Jako system scoringowy chcę zweryfikować dane Klienta, aby ocena była rzetelna.
- **AC:**
  1. Numer PESEL jest walidowany.
  2. Klient jest wyszukiwany w bazie klientów banku.
  3. Klient jest sprawdzany na liście sankcyjnej.

### B-02 Scoring klienta
- **Właściciel:** B · **Krok:** S3 · **Sprint:** 7
- **Treść:** Jako Bank chcę ocenić zdolność kredytową Klienta, aby ograniczyć ryzyko kredytowe.
- **AC:**
  1. Wykonywane jest zapytanie do BIK.
  2. Scoring jest wyliczany według modelu.
  3. Wynik jest zapisany.

### B-03 Decyzja kredytowa
- **Właściciel:** B · **Krok:** S4 · **Sprint:** 7
- **Treść:** Jako Bank chcę automatycznie podejmować decyzję kredytową, aby skrócić czas obsługi wniosku.
- **AC:**
  1. Decyzja jest pozytywna, gdy scoring ≥ próg (R-02).
  2. W pozostałych przypadkach decyzja jest negatywna.
  3. Maksymalna kwota kredytu online dla Klienta wynosi 80 000 zł.
  4. Decyzja jest wyświetlana szybko i intuicyjnie.

### C-01 Zawarcie umowy i wypłata
- **Właściciel:** C · **Krok:** S6, S7 · **Sprint:** 8
- **Treść:** Jako Kredytobiorca chcę podpisać umowę i otrzymać środki, aby zrealizować swoje plany.
- **AC:**
  1. Generowana jest umowa w formacie PDF.
  2. Umowa jest podpisywana kodem SMS.
  3. W systemie centralnym tworzony jest rachunek kredytowy.
  4. Środki są wypłacane na rachunek Kredytobiorcy.
  5. Umowa jest wysyłana e-mailem.
  6. Księgowana jest prowizja.
  7. Tworzony jest harmonogram spłat.

### C-02 Harmonogram spłat
- **Właściciel:** C · **Krok:** S7 · **Sprint:** 8
- **Treść:** Jako Kredytobiorca chcę widzieć harmonogram spłat w aplikacji, aby planować swoje wydatki.
- **AC:**
  1. Harmonogram jest tworzony według rat równych.
  2. Harmonogram jest dostępny w aplikacji mobilnej.
