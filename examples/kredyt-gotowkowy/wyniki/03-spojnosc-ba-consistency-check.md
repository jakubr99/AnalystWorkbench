# Spójność wymagań — Wniosek kredytowy online

> Wynik działania skilla `ba-consistency-check` na danych `wejscie/proces-i-storki.md`.

## Podsumowanie

**8 niespójności:** 2 krytyczne · 3 wysokie · 2 średnie · 1 niska

| Typ | Liczba |
|---|---|
| K1 Duplikat / nakładanie | 2 |
| K2 Konflikt pojęć | 1 |
| K3 Sprzeczne reguły / wartości | 1 |
| K4 Luka na styku | 3 |
| K5 Niespójne podejście | 1 |

Obszary najwyższego ryzyka: **styk S2–S3** (A → B: dane do oceny zdolności) i **styk S5–S6** (A → C: zaakceptowana oferta → umowa). Oba łączą kroki należące do różnych analityków i w obu brakuje opisu przekazywanych danych.

## Mapa właścicieli

| Krok | Storki | Właściciele | Przecięcie |
|---|---|---|---|
| S1 Identyfikacja klienta | A-01, A-02, (B-01 — walidacja PESEL) | A, B | ⚠️ tak |
| S2 Zgody i oświadczenia | A-03 | A | styk z B (zgoda BIK) |
| S3 Weryfikacja zdolności | B-01, B-02 | B | — |
| S4 Decyzja kredytowa | B-03 | B | styk z A (limit kwoty) |
| S5 Prezentacja oferty | A-04 | A | ⚠️ zależy od B-03 |
| S6 Zawarcie umowy | C-01 | C | styk z A (oferta) |
| S7 Wypłata środków | C-01, C-02 | C | — |

## Niespójności

### K-01 K3 Sprzeczne reguły — maksymalna kwota kredytu online (krytyczna, pewność: średnia)
- **Artefakty / właściciele:** R-01, A-01, A-04 (A) · B-03 (B)
- **Dowód:**
  - R-01: „Maksymalna kwota kredytu w kanale online wynosi 50 000 zł.”
  - A-04 AC2: „Wnioskodawca może zmienić kwotę w ramach limitu 50 000 zł.”
  - B-03 AC3: „Maksymalna kwota kredytu online dla Klienta wynosi 80 000 zł.”
- **Wpływ:** silnik decyzyjny może przyznać kwotę, której kanał nie pozwoli wnioskować ani zaprezentować; rozbieżność wyjdzie dopiero w testach integracyjnych.
- **Pewność średnia, bo:** sformułowanie „dla Klienta” w B-03 może oznaczać limit indywidualny (wg zdolności), a nie limit kanału. Wymaga potwierdzenia.
- **Propozycja rozwiązania:** ustalić, czy istnieją dwa różne limity (limit kanału i maksymalny limit indywidualny). Jeśli tak — zapisać je jako dwie osobne reguły i powiązać z A-01, A-04, B-03. Jeśli nie — jedna reguła R-01 jako jedyne źródło, B-03 AC3 odwołuje się do niej.
- **Decyduje:** Product Owner z Departamentem Ryzyka (pytanie P-20 w raporcie luk).

### K-02 K4 Luka na styku — dane wejściowe do oceny zdolności (krytyczna, pewność: wysoka)
- **Artefakty / właściciele:** A-03 (A) · B-02 (B)
- **Dowód:**
  - B-02 AC2: „Scoring jest wyliczany według modelu.” — wymaga danych o kliencie.
  - Żadna storka analityka A nie zbiera danych o dochodach ani zobowiązaniach (A-01–A-04).
  - A-03 AC1 zbiera „zgodę na zapytanie do BIK”, ale B-02 AC1 nie uzależnia od niej zapytania.
- **Wpływ:** scoring nie ma danych wejściowych; zapytanie do BIK może zostać wykonane bez sprawdzenia zgody. Blokuje integrację S2→S3.
- **Propozycja rozwiązania:** zdefiniować obiekt danych „Dane do oceny zdolności” (zawartość ustala Ryzyko — P-06, P-07); A dodaje storkę zbierającą oświadczenia w S2; B-02 deklaruje zależność od tego obiektu i od zgody z A-03.
- **Decyduje:** analitycy A i B, zawartość obiektu — Departament Ryzyka.

### K-03 K4 Luka na styku — kolejność realizacji oferty i decyzji (wysoka, pewność: wysoka)
- **Artefakty / właściciele:** A-04 (A, sprint 5) · B-02, B-03 (B, sprint 7)
- **Dowód:**
  - A-04 AC1: „Oferta jest prezentowana zgodnie z decyzją kredytową.”
  - B-03 (decyzja) i B-02 (scoring) zaplanowane na sprint 7.
- **Wpływ:** w sprincie 5 nie będzie decyzji, z której A-04 korzysta — zespół zbuduje ofertę na makiecie decyzji i będzie ją przerabiać.
- **Propozycja rozwiązania:** przesunąć A-04 na sprint ≥ 8 albo przyspieszyć B-02 i B-03; alternatywnie uzgodnić kontrakt API decyzji w sprincie 4, aby A-04 mogła pracować na uzgodnionym kontrakcie.
- **Decyduje:** Product Owner.

### K-04 K4 Luka na styku — zaakceptowana oferta → umowa (wysoka, pewność: wysoka)
- **Artefakty / właściciele:** A-04 (A) · C-01 (C)
- **Dowód:**
  - A-04 AC3: „Wyświetlany jest przycisk »Akceptuję«.” — nie określono, co powstaje po akceptacji.
  - C-01 AC1: „Generowana jest umowa w formacie PDF.” — nie wskazano, na podstawie jakich danych.
- **Wpływ:** brak zdefiniowanego obiektu przekazywanego między kanałem a core bankingiem (kwota, okres, rata, koszty, ważność oferty) — ryzyko umowy niezgodnej z zaakceptowaną ofertą.
- **Propozycja rozwiązania:** zdefiniować obiekt „Zaakceptowana oferta” (produkowany przez A-04, konsumowany przez C-01); dodać do A-04 AC opisujące jego utworzenie, a do C-01 — zależność.
- **Decyduje:** analitycy A i C.

### K-05 K2 Konflikt pojęć — osoba ubiegająca się o kredyt (wysoka, pewność: wysoka)
- **Artefakty / właściciele:** A-01…A-04, słownik (A) · B-01…B-03 (B) · C-01, C-02 (C)
- **Dowód:**
  - Słownik i A-01: „Wnioskodawca”
  - B-02: „ocenić zdolność kredytową Klienta”
  - C-01: „Jako Kredytobiorca chcę podpisać umowę”
- **Wpływ:** w modelu danych i API mogą powstać trzy różne byty dla tej samej osoby; niejasne, od kiedy „Wnioskodawca” staje się „Kredytobiorcą”.
- **Propozycja rozwiązania:** uzupełnić słownik (poniżej) i używać pojęć zgodnie z krokiem procesu.
- **Decyduje:** zespół analityków (uzgodnienie), zatwierdza lider.

### K-06 K1 Nakładanie — walidacja numeru PESEL (średnia, pewność: wysoka)
- **Artefakty / właściciele:** A-02 (A) · B-01 (B)
- **Dowód:**
  - A-02 AC2: „Numer PESEL jest walidowany (11 cyfr, suma kontrolna).”
  - B-01 AC1: „Numer PESEL jest walidowany.”
- **Wpływ:** podwójna implementacja; ryzyko różnych reguł walidacji w kanale i w scoringu.
- **Propozycja rozwiązania:** wydzielić regułę „Walidacja numeru PESEL” jako jeden artefakt; A-02 ją stosuje przy wprowadzaniu, B-01 usuwa AC1 i polega na zwalidowanych danych.
- **Decyduje:** analitycy A i B.

### K-07 K1 Nakładanie — harmonogram spłat (średnia, pewność: wysoka)
- **Artefakty / właściciele:** C-01, C-02 (C)
- **Dowód:**
  - C-01 AC7: „Tworzony jest harmonogram spłat.”
  - C-02 AC1: „Harmonogram jest tworzony według rat równych.”
- **Wpływ:** ten sam zakres w dwóch storkach — ryzyko podwójnego szacowania i niejasności, która storka go dostarcza.
- **Propozycja rozwiązania:** usunąć AC7 z C-01; C-01 deklaruje zależność od C-02.
- **Decyduje:** analityk C.

### K-08 K5 Niespójne podejście — role i styl storek (niska, pewność: wysoka)
- **Artefakty / właściciele:** A (storki z perspektywy klienta) · B (perspektywa „systemu” i „Banku”) · C (storki łączące UI i operacje backendowe)
- **Dowód:**
  - A-01: „Jako Wnioskodawca chcę…”
  - B-01: „Jako system scoringowy chcę…”
  - C-01: UI (podpis) i operacje księgowe w jednej storce.
- **Wpływ:** trudniejszy refinement i nierówny poziom szczegółu; problemy jakościowe opisane w raporcie jakości.
- **Propozycja rozwiązania:** wspólny standard zespołu: rola = interesariusz biznesowy (nie system), jedna storka = jeden krok procesu, obowiązkowy scenariusz negatywny.
- **Decyduje:** lider zespołu analityków.

## Proponowane uzupełnienia słownika

| Pojęcie | Proponowana definicja | Zastępuje / porządkuje |
|---|---|---|
| Wnioskodawca | Osoba fizyczna, która złożyła wniosek o kredyt, do momentu zawarcia umowy (S1–S5) | „Klient” w B-01–B-03 |
| Kredytobiorca | Osoba, która zawarła umowę kredytu (od S6) | — |
| Klient banku | Osoba posiadająca relację z bankiem; pojęcie ogólne, używane przy weryfikacji w bazie klientów | dotychczasowe ogólne użycie „Klient” |
| Zaakceptowana oferta | Parametry kredytu zaakceptowane przez Wnioskodawcę: kwota, okres, rata, koszty, data ważności | nowy obiekt (K-04) |

## Rekomendacje dla zespołu

1. **Uzgodnić styki przed planowaniem sprintów** — dla każdej pary kroków należących do różnych analityków opisać przekazywany obiekt danych (K-02, K-04).
2. **Reguły jako osobne artefakty** — limity i walidacje zapisywać raz i powiązywać ze storkami, zamiast powtarzać w AC (K-01, K-06).
3. **Weryfikować kolejność sprintów względem procesu** przed zatwierdzeniem planu (K-03).
