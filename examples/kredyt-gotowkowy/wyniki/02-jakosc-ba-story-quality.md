# Ocena jakości user stories — Wniosek kredytowy online

> Wynik działania skilla `ba-story-quality` na danych `wejscie/proces-i-storki.md` (słownik: „Wnioskodawca”).

## Podsumowanie

| ID | Tytuł | Wynik | Status | Główne problemy |
|---|---|---|---|---|
| A-01 | Rozpoczęcie wniosku online | 62 | 🟠 Wymaga pracy | Q02, Q05, Q09 |
| A-02 | Dane osobowe Wnioskodawcy | 85 | ✅ Gotowa | Q05 |
| A-03 | Zgody i oświadczenia | 69 | 🟠 Wymaga pracy | Q04, Q11, Q09 |
| A-04 | Prezentacja oferty | 70 | 🟡 Drobne poprawki | Q04, Q05 |
| B-01 | Weryfikacja danych klienta | 59 | 🟠 Wymaga pracy | Q05, Q06, Q07, Q10 |
| B-02 | Scoring klienta | 54 | 🟠 Wymaga pracy | Q04, Q05, Q07, Q12 |
| B-03 | Decyzja kredytowa | 69 | 🟠 Wymaga pracy | Q02, Q07, Q09 |
| C-01 | Zawarcie umowy i wypłata | 51 | 🟠 Wymaga pracy | Q06, Q05, Q07, Q09, Q08 |
| C-02 | Harmonogram spłat | 92 | ✅ Gotowa | Q07 |

**Średnia: 68 / 100** · ✅ 2 · 🟡 1 · 🟠 6 · 🔴 0

> Niespójności **między** storkami (limit 50 000 vs 80 000 zł, duplikat walidacji PESEL, harmonogram w C-01 i C-02) nie są tu oceniane — zob. raport `03-spojnosc-ba-consistency-check.md`.

## Szczegóły

### A-01 Rozpoczęcie wniosku online — 62 🟠

| Sprawdzenie | Waga | Fragment | Uwaga |
|---|---|---|---|
| Q02 | wysoka (−15) | „Formularz wniosku ładuje się szybko” | Brak mierzalnego kryterium |
| Q05 | wysoka (−15) | brak | Nie opisano kwoty/okresu spoza zakresu ani braku dostępu do aplikacji |
| Q09 | średnia (−8) | „szybko” | Wymaganie wydajnościowe powinno być osobnym NFR z wartością |

**Propozycja poprawki:**
> **Jako** Wnioskodawca **chcę** rozpocząć wniosek o kredyt gotówkowy w aplikacji mobilnej, **aby** otrzymać kredyt bez wizyty w oddziale.
> **AC:**
> 1. Zakładając, że Wnioskodawca jest zalogowany do aplikacji mobilnej, gdy wybierze „Kredyt gotówkowy”, wtedy zobaczy formularz wniosku.
> 2. Wnioskodawca może wybrać kwotę od 1 000 zł do `[DO USTALENIA: limit online — 50 000 czy 80 000 zł, zob. K-01]` i okres od 6 do 60 miesięcy.
> 3. Gdy Wnioskodawca wpisze kwotę lub okres spoza zakresu, wtedy zobaczy komunikat z dopuszczalnym zakresem i nie przejdzie dalej.
> 4. Formularz spełnia NFR `[DO USTALENIA: czas ładowania, np. p95 ≤ X s]`.

### A-03 Zgody i oświadczenia — 69 🟠

| Sprawdzenie | Waga | Fragment | Uwaga |
|---|---|---|---|
| Q04 | wysoka (−15) | „Zgody wymagane muszą być zaznaczone” | Nie wiadomo, które zgody są wymagane — nie da się przetestować |
| Q11 | średnia (−8) | „aby móc kontynuować” | Wartość tautologiczna |
| Q09 | średnia (−8) | brak | Brak wymagań dot. zapisu zgód (audyt, dane osobowe) |

**Propozycja poprawki:**
> **Jako** Wnioskodawca **chcę** świadomie udzielić zgód potrzebnych do rozpatrzenia wniosku, **aby** bank mógł ocenić moją zdolność kredytową zgodnie z prawem.
> **AC:**
> 1. Wyświetlane są zgody z oznaczeniem obowiązkowa/dobrowolna: `[DO USTALENIA: lista i status zgód — pytanie P-04]`.
> 2. Gdy Wnioskodawca nie zaznaczy zgody obowiązkowej, wtedy przycisk „Dalej” jest nieaktywny, a przy zgodzie wyświetlana jest informacja, dlaczego jest wymagana.
> 3. Każda udzielona zgoda jest zapisywana z treścią, wersją, datą i kanałem `[DO USTALENIA: retencja — P-05]`.

### B-02 Scoring klienta — 54 🟠

| Sprawdzenie | Waga | Fragment | Uwaga |
|---|---|---|---|
| Q04 | wysoka (−15) | „Scoring jest wyliczany według modelu”, „Wynik jest zapisany” | Nie wiadomo, jakie dane wejściowe, jaki wynik i gdzie zapisany |
| Q05 | wysoka (−15) | brak | Brak obsługi niedostępności BIK |
| Q07 | średnia (−8) | „Klient” | Pojęcie spoza słownika (w słowniku: „Wnioskodawca”) |
| Q12 | średnia (−8) | „zapytanie do BIK” | Nie wskazano zależności od zgody z A-03 ani od danych o dochodach |

**Propozycja poprawki:**
> **Jako** Departament Ryzyka **chcę**, aby zdolność kredytowa Wnioskodawcy była oceniana automatycznie, **aby** ograniczyć ryzyko kredytowe przy krótkim czasie obsługi.
> **Zależności:** zgoda z A-03; dane o dochodach i zobowiązaniach `[DO USTALENIA: źródło — P-06, P-07]`.
> **AC:**
> 1. Zakładając, że Wnioskodawca udzielił zgody wymaganej do zapytania BIK, gdy wniosek przejdzie do kroku S3, wtedy wykonywane jest zapytanie do BIK.
> 2. Scoring jest wyliczany na podstawie: `[DO USTALENIA: lista danych wejściowych modelu]`; wynik zawiera wartość scoringu, wersję modelu i datę wyliczenia i jest dostępny dla kroku S4.
> 3. Gdy BIK nie odpowie w ciągu `[DO USTALENIA: czas — P-08]`, wtedy `[DO USTALENIA: ponowienie / decyzja manualna / komunikat]`.

### C-01 Zawarcie umowy i wypłata — 51 🟠

| Sprawdzenie | Waga | Fragment | Uwaga |
|---|---|---|---|
| Q06 | wysoka (−15) | Kroki S6 i S7, 7 AC | Storka obejmuje dwa kroki procesu i kilka niezależnych celów |
| Q05 | wysoka (−15) | brak | Brak obsługi nieudanego podpisu, błędu utworzenia rachunku, nieudanej wypłaty |
| Q07 | średnia (−8) | „Kredytobiorca” | Pojęcie spoza słownika |
| Q09 | średnia (−8) | „podpisywana kodem SMS” | Brak wymagań bezpieczeństwa dla zawarcia umowy |
| Q08 | niska (−3) | „w formacie PDF”, „kodem SMS” | Mechanizm przesądzony bez uzasadnienia biznesowego |

**Propozycja poprawki — podział na 3 storki:**
> **C-01a Zawarcie umowy (S6)** — Jako Wnioskodawca chcę zawrzeć umowę kredytu w aplikacji, aby nie odwiedzać oddziału.
> AC: umowa generowana na podstawie zaakceptowanej oferty (A-04); autoryzacja mechanizmem `[DO USTALENIA: P-16]`; po autoryzacji klient otrzymuje umowę trwałym nośnikiem `[DO USTALENIA: forma]`; przy nieudanej autoryzacji umowa nie jest zawarta, a klient może ponowić próbę.
>
> **C-01b Uruchomienie kredytu w systemie centralnym (S7)** — Jako Departament Operacji chcę, aby po zawarciu umowy rachunek kredytowy, harmonogram i prowizja były utworzone automatycznie, aby nie obsługiwać ich ręcznie.
> AC: utworzenie rachunku kredytowego; księgowanie prowizji; przy błędzie systemu centralnego `[DO USTALENIA: P-18]`.
>
> **C-01c Wypłata środków (S7)** — Jako Kredytobiorca chcę otrzymać środki na wskazany rachunek, aby zrealizować swoje plany.
> AC: wypłata na rachunek `[DO USTALENIA: P-19]`; powiadomienie klienta o wypłacie; przy nieudanej wypłacie `[DO USTALENIA: P-18]`.
>
> Tworzenie harmonogramu usunąć z C-01 — opisuje je C-02 (zob. K-07).

### Pozostałe storki (krótko)

- **A-02 (85 ✅)** — Q05: brak zachowania przy niepoprawnym PESEL lub braku danych w banku.
- **A-04 (70 🟡)** — Q04: nie wiadomo, co się dzieje po kliknięciu „Akceptuję” (jaki obiekt powstaje, dokąd przechodzi klient); Q05: brak obsługi wygasłej oferty i zmiany kwoty ponad limit.
- **B-01 (59 🟠)** — Q06: trzy niezależne cele (walidacja, wyszukanie klienta, sankcje); Q05: brak obsługi trafienia sankcyjnego; Q07: „Klient”; Q10: „Jako system scoringowy”.
- **B-03 (69 🟠)** — Q02: „szybko i intuicyjnie”; Q07: „Klient”; Q09: brak NFR czasu decyzji. AC3 to reguła — powinna być osobnym artefaktem powiązanym ze storką.
- **C-02 (92 ✅)** — Q07: „Kredytobiorca” spoza słownika.

## Najczęstsze problemy i rekomendacje

| Sprawdzenie | Liczba storek |
|---|---|
| Q05 Brak scenariusza negatywnego | 6 |
| Q07 Pojęcie spoza słownika | 5 |
| Q09 Brak NFR | 4 |
| Q04 AC nietestowalne | 3 |

1. **Wprowadzić do Definition of Ready wymóg co najmniej jednego scenariusza negatywnego** dla storek z walidacją, integracją lub decyzją — to najczęstszy problem (6 z 9 storek).
2. **Uzupełnić słownik** o pojęcia „Klient” i „Kredytobiorca” albo ujednolicić nazewnictwo (zob. K-05).
3. **Zastąpić „szybko” mierzalnymi NFR** wspólnymi dla procesu i powiązać je ze storkami, zamiast powtarzać w AC.
