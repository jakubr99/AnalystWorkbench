# Analyst Workbench — żywy model wymagań wspierany przez AI

> **Projekt zaliczeniowy** — szkolenie *AI-First Analityk Architekt*, wariant B (Aplikacja)
> **Autor:** _[imię i nazwisko]_ · **Realizacja:** samodzielna · **Wersja dokumentu:** 0.9 (2026-12-14)
> **Skille i przykładowe wyniki:** katalogi `skills/` i `examples/` w repozytorium projektu
> **Prototyp:** https://claude.ai/artifact/4f3xK7WFusoxrJCAw31jGy (kod: `prototype/index.html`)

---

## Spis treści

1. [Streszczenie](#1-streszczenie)
2. [Kontekst biznesowy](#2-kontekst-biznesowy)
3. [Koncepcja rozwiązania](#3-koncepcja-rozwiązania)
4. [Zakres i etapy](#4-zakres-i-etapy)
5. [Specyfikacja funkcjonalna](#5-specyfikacja-funkcjonalna)
6. [Wymagania niefunkcjonalne](#6-wymagania-niefunkcjonalne)
7. [Architektura rozwiązania](#7-architektura-rozwiązania)
8. [Decyzje architektoniczne (ADR)](#8-decyzje-architektoniczne-adr)
9. [Ryzyka i ograniczenia](#9-ryzyka-i-ograniczenia)
10. [Przykład użycia — bankowość](#10-przykład-użycia--bankowość)
11. [Plan realizacji i stan prac](#11-plan-realizacji-i-stan-prac)
12. [Słownik](#12-słownik)

---

## 1. Streszczenie

**Analyst Workbench (AWB)** to uniwersalne narzędzie pracy analityka biznesowo-systemowego, w którym wymagania nie są luźną listą user stories, lecz **żywym modelem**: grafem powiązanych ze sobą procesów, kroków, storek, reguł biznesowych, pojęć, komponentów, pytań otwartych i ich właścicieli.

Na tym wspólnym modelu działają moduły wspierane przez AI:

- **Zasilanie** — import notatek, transkryptów, dokumentów, BPMN, Jiry/Confluence i automatyczna ekstrakcja artefaktów,
- **Discovery** — wykrywanie luk w pytaniach do biznesu,
- **Quality** — ocena jakości wymagań,
- **Consistency** — spójność obszarów rozbitych między wielu analityków,
- **Proces i zależności** — kolejność realizacji storek względem procesu,
- **Aktualność** — wykrywanie storek, które zdezaktualizowały się w trakcie rozwoju,
- **Diagramy i eksport**,
- **Historia, dashboard zużycia AI i AI Coach** — przejrzystość kosztów AI i wsparcie analityka w optymalizacji pracy i promptowania.

Aplikacja obsługuje **wiele przestrzeni roboczych, projektów i procesów** — nie jest budowana pod jeden konkretny proces. Przykłady w dokumencie pochodzą z sektora bankowego.

Kluczowa zasada: **AI proponuje, analityk zatwierdza** (human-in-the-loop). Każdy artefakt ma źródło pochodzenia, wersję i historię.

**Stan na oddanie (wersja 0.19.0, iteracja 18).** Aplikacja działa od bazy do ekranu: przestrzenie, projekty, procesy i zespoły z rolami per projekt; storki w krokach procesu z wersjami, kreatorem, szablonami i bramką gotowości; biblioteka reguł i pojęć z grafem powiązań, „Do aktualizacji” i analizą wpływu (z komunikatem o zmianie); źródła (transkrypty) z maskowaniem danych osobowych, ekstrakcją przez skill i skrzynką propozycji z cytatami; pomoc AI w storce (ocena, kryteria, redakcja, pytania, obszary do potwierdzenia, scenariusze testowe, dostosowanie do zmiany); Jira i Confluence przez skrzynkę i kolejkę wysyłki (symulacja albo Atlassian Cloud); sprinty, pulpit lidera, panel zużycia AI i niezmienny dziennik audytu. Co działa, a co jest planem — sekcja 4; przebieg — sekcja 11; scenariusz demo na projekcie HIPO — `docs/oddanie/scenariusz-demo.md`; ta sama treść w skrócie — przewodnik w aplikacji (`/przewodnik`, rozdział „0. Streszczenie”).

---

## 2. Kontekst biznesowy

### 2.1 Problem

W zespołach wytwarzających oprogramowanie (szczególnie w bankowości — wiele systemów, regulacje, wielu analityków na jednej inicjatywie) wymagania żyją jako **niepowiązane ze sobą storki** w narzędziu do zarządzania backlogiem. Skutki obserwowane w praktyce:

| # | Problem | Skutek biznesowy |
|---|---|---|
| P1 | **Luki w pytaniach do biznesu** — brakujące scenariusze wyjątków, aspekty regulacyjne, uprawnienia, wymagania niefunkcjonalne wychodzą na jaw w trakcie developmentu lub testów | Rework, przesunięte terminy, defekty produkcyjne, ryzyko niezgodności z regulacjami |
| P2 | **Dezaktualizacja storek** — w trakcie rozwoju zmieniają się reguły, procesy, kontrakty API, a storki nie są aktualizowane | Zespół implementuje nieaktualne wymagania, testerzy testują według złej specyfikacji, dokumentacja przestaje być wiarygodna |
| P3 | **Realizacja storek w złej kolejności** — storki planowane do sprintów bez uwzględnienia procesu i zależności; storka „trudna w implementacji” trafia do realizacji przed swoimi poprzednikami | Blokady w sprincie, mocki i obejścia, dług techniczny, niedotrzymane cele sprintu |
| P4 | **Obszar przecinający się rozbity między wielu analityków** — jeden przekrojowy obszar (np. zgody klienta, limity, uprawnienia) opisany w storkach kilku analityków, różnym językiem i z różnym podejściem | Duplikaty, sprzeczne reguły, różne definicje tych samych pojęć, konflikty wychodzące dopiero na integracji |
| P5 | **Ręczne przepisywanie ustaleń** z warsztatów i spotkań na storki, kryteria akceptacji i diagramy | Czasochłonność, utrata informacji, opóźnienie między ustaleniem a backlogiem |
| P6 | **Nieprzejrzyste i nieoptymalne użycie AI** — analitycy używają AI ad hoc, bez wiedzy o kosztach, skuteczności i dobrych praktykach promptowania | Niekontrolowane koszty, niska powtarzalność wyników, brak dzielenia się dobrymi promptami w zespole |
| P7 | **Każdy analityk „we własnym Copilocie”** — AI używane indywidualnie, bez wspólnego kontekstu projektu (słownik, reguły, decyzje), wspólnych standardów i śladu, co wygenerowało AI | Rozjazd stylu i jakości wymagań między analitykami, utrata spójności zespołu, brak kontroli i audytu nad pracą AI |

**Teza rozwiązania:** Analyst Workbench jest **wspólnym frontem pracy analitycznej z AI** — warsztatem, w którym analitycy przygotowują, doprecyzowują i weryfikują wymagania z pomocą AI na wspólnym kontekście (biblioteka projektu, skille zespołu), zanim trafią do narzędzi realizacji (Jira, Confluence). Zamiast wielu prywatnych promptów: wspólne skille, wspólna wiedza projektu, historia z oznaczeniem pracy AI i kontrola kosztów (ADR-13).

### 2.2 Proces obecny (AS-IS) vs docelowy (TO-BE)

```mermaid
flowchart LR
    subgraph AS-IS
        A1[Warsztat z biznesem] --> A2[Notatki w różnych miejscach]
        A2 --> A3[Ręczne pisanie storek w Jirze]
        A3 --> A4[Planowanie sprintu<br/>bez widoku zależności]
        A4 --> A5[Development]
        A5 -. zmiana reguły .-> A6[Storki nieaktualizowane]
        A5 -. brakujące info .-> A1
    end
```

```mermaid
flowchart LR
    subgraph TO-BE
        B0[Discovery: lista pytań<br/>wg checklisty domenowej] --> B1[Warsztat z biznesem]
        B1 --> B2[Zasilenie AWB<br/>transkrypt / notatki]
        B2 --> B3[AI: propozycje storek, reguł,<br/>pojęć, pytań]
        B3 --> B4[Analityk: przegląd i akceptacja]
        B4 --> B5[Model wymagań<br/>+ Quality + Consistency]
        B5 --> B6[Kolejność realizacji<br/>wg procesu i zależności]
        B6 --> B7[Eksport do Jiry]
        B7 --> B8[Development]
        B8 -. zmiana .-> B9[Aktualność: flagi<br/>„do przeglądu” na zależnych storkach]
        B9 --> B4
    end
```

### 2.3 Persony

| Persona | Potrzeby | Główne moduły |
|---|---|---|
| **Analityk biznesowo-systemowy** (użytkownik główny) | Szybko przejść od ustaleń do spójnego backlogu, nie zgubić pytań, utrzymywać aktualność, kontrolować koszt AI | Wszystkie |
| **Lider zespołu analityków** | Spójność podejścia między analitykami, widok obszarów i właścicieli, standardy promptów | Consistency, Dashboard, Biblioteka promptów |
| **Product Owner** | Wiedzieć, co można realizować teraz, a co jest zablokowane; status otwartych pytań do biznesu | Proces i zależności, Discovery |
| **Architekt** | Powiązanie wymagań z komponentami, wpływ zmian | Graf, Aktualność, Diagramy |
| **Developer / Tester** (odbiorca) | Aktualna storka z kryteriami akceptacji i kontekstem procesu | Eksport, Historia |

### 2.4 Cele i mierniki sukcesu

| Cel | Miernik (KPI) | Wartość docelowa (hipoteza) |
|---|---|---|
| Skrócenie czasu od warsztatu do backlogu | Mediana czasu od zasilenia materiału do zatwierdzonych storek | −50% |
| Mniej luk w wymaganiach | Liczba pytań do biznesu zidentyfikowanych **przed** sprintem vs **w trakcie** | Stosunek ≥ 3:1 |
| Aktualne wymagania | % storek w statusie „do przeglądu” dłużej niż 5 dni roboczych | < 5% |
| Poprawna kolejność realizacji | Liczba storek w sprincie z niezrealizowanymi zależnościami | → 0 |
| Spójność między analitykami | Liczba wykrytych i rozwiązanych konfliktów przed developmentem | Trend rosnący w pierwszych 3 mies., potem malejący |
| Kontrolowane i efektywne użycie AI | Koszt AI na zatwierdzony artefakt; współczynnik akceptacji propozycji AI | Koszt malejący, akceptacja ≥ 70% |

---

## 3. Koncepcja rozwiązania

### 3.1 Żywy model wymagań

Sercem AWB jest **graf wiedzy o wymaganiach**. Każdy artefakt jest węzłem, a relacje między nimi są obiektami pierwszej klasy (z typem, wersją i statusem).

```mermaid
flowchart LR
    PROC[Proces] -->|składa się z| STEP[Krok procesu]
    STORY[User story] -->|realizuje| STEP
    STORY -->|zależy od| STORY2[User story]
    STORY -->|stosuje| RULE[Reguła biznesowa]
    STORY -->|używa pojęcia| TERM[Pojęcie ze słownika]
    STORY -->|dotyka| COMP[Komponent / system]
    STORY -->|produkuje / konsumuje| DATA[Obiekt danych]
    Q[Pytanie otwarte] -->|dotyczy| STEP
    Q -->|blokuje| STORY
    NFR[Wymaganie niefunkcjonalne] -->|ogranicza| STORY
    STORY -->|właściciel| USER[Analityk]
    SRC[Źródło: transkrypt, dokument] -->|pochodzenie| STORY
```

Typy artefaktów: **proces, krok procesu, user story (z kryteriami akceptacji), reguła biznesowa, pojęcie, obiekt danych, komponent, wymaganie niefunkcjonalne, pytanie otwarte, decyzja**.

### 3.2 Hierarchia organizacyjna

```
Przestrzeń robocza (Workspace)      np. „Departament Kredytów Detalicznych”
 ├── Słownik domenowy (współdzielony przez wszystkie projekty)
 ├── Pakiety wiedzy (checklisty Discovery, np. „Bankowość — regulacje”)
 ├── Biblioteka promptów zespołu
 └── Projekt                         np. „Cyfrowy kredyt gotówkowy”
      ├── Źródła (dokumenty, transkrypty, importy)
      ├── Proces                     np. „Wniosek kredytowy online”
      │    └── Kroki procesu
      ├── Proces                     np. „Wypłata środków”
      └── Artefakty (storki, reguły, pytania…) powiązane z procesami i krokami
```

- Analityk może prowadzić **dowolną liczbę projektów i procesów** równolegle.
- Słownik i pakiety wiedzy są na poziomie przestrzeni roboczej, dzięki czemu spójność pojęć obejmuje wiele projektów.
- Artefakt należy do jednego projektu, ale może być powiązany z wieloma procesami i krokami (np. storka o zgodach dotyczy kilku procesów).

### 3.3 Zasady projektowe

1. **AI proponuje, człowiek zatwierdza** — żaden wynik AI nie trafia do modelu bez akceptacji analityka (skrzynka propozycji).
2. **Pochodzenie każdej informacji** — każdy artefakt wskazuje fragment źródła, z którego powstał („skąd to wiemy?”).
3. **Model jest źródłem prawdy, dokumenty są widokami** — diagramy, eksporty i raporty generowane z modelu, więc zawsze aktualne.
4. **Przejrzystość AI** — każda operacja AI jest mierzona (tokeny, koszt, czas, wynik) i widoczna w historii.
5. **Domena jako konfiguracja** — specyfika branżowa (np. bankowa) to wymienne pakiety wiedzy, a nie kod aplikacji.
6. **Operacje AI jako skille** — wiedza i procedura każdej operacji analitycznej (np. analiza luk, ocena jakości, spójność) jest zapisana jako przenośny skill, który działa w aplikacji i poza nią (Claude Code, claude.ai). Szczegóły: ADR-07.

---

## 4. Zakres i etapy

| Moduł | MVP (prototyp) | Etap 2 | Etap 3 |
|---|---|---|---|
| M0 Projekty i procesy | ✅ Workspace, projekty, procesy, kroki | Role i uprawnienia | Multi-workspace, SSO |
| M1 Zasilanie | ✅ Wklejony tekst, upload TXT/MD/DOCX | BPMN XML, import z Jiry | Confluence, synchronizacja dwukierunkowa |
| M2 Discovery | ✅ Pytania wg checklisty + cykl życia pytań | Agenda warsztatu | Własne pakiety wiedzy |
| M3 Quality | ✅ Ocena storki | Ocena całego procesu | Reguły jakości zespołu |
| M4 Consistency | ✅ Duplikaty i konflikty pojęć | Sprzeczne reguły, mapa właścicieli | Spójność między projektami |
| M5 Proces i zależności | ✅ Graf zależności, kolejność | Walidacja planu sprintów z Jiry | Symulacja „co jeśli” |
| M6 Aktualność | ✅ Podejrzane powiązania po zmianie | Okresowa weryfikacja (TTL) | Sygnały z repozytorium / kontraktów API |
| M7 Diagramy i eksport | ✅ Mermaid, Markdown | CSV/Jira | Confluence |
| M8 Historia | ✅ Oś zdarzeń, wersje | Diff i przywracanie | — |
| M9 Dashboard zużycia AI | ✅ Tokeny, koszt, operacje | Budżety i alerty | Raporty zespołowe |
| M10 AI Coach | ✅ Prompt lint + rekomendacje | Biblioteka promptów z metrykami | Porównanie wersji promptów (A/B) |

**Stan modułów w aplikacji (wersja 0.19.0, oddanie).** Tabela powyżej opisuje zakres docelowy i prototyp; poniżej to, co faktycznie działa w aplikacji — żeby osoba oceniająca od razu widziała różnicę między funkcją, przykładem skilla i planem. Ta sama tabela jest w przewodniku (`/przewodnik`, rozdział 3).

| Moduł | Stan w aplikacji | Co dokładnie |
|---|---|---|
| M0 Projekty i procesy | działa | Przestrzenie, projekty, procesy z krokami, zespoły przypisane do projektów, role per projekt (ADR-32), lider procesu, administrator systemu zakładający konta |
| M1 Zasilanie | działa (część w symulacji) | Pliki TXT, MD, VTT, SRT i wklejony tekst, podgląd przed importem, maskowanie danych osobowych, skrzynka propozycji; Jira i Confluence w symulacji albo na Atlassian Cloud (ADR-31), Teams zawsze w symulacji; DOCX/PDF, BPMN i CSV — po oddaniu |
| M2 Discovery | działa | Pytania do biznesu (cykl życia, adresaci, wątek), propozycje pytań z transkryptów, „Zaproponuj pytania (AI)” i „Obszary do potwierdzenia (AI)” do storki (iteracja 17) |
| M3 Quality | działa | Ocena storki (wynik liczy skrypt, model uzupełnia uwagi), podpowiedzi na żywo, bramka gotowości, szablony wymuszane, scenariusze testowe z kryteriów; ocena skilli skryptem (`app.ai.evaluate_skills`) |
| M4 Consistency | działa częściowo | Kandydaci do biblioteki ze skryptu i „Zaproponuj treść (AI)” reguły z kandydata; pełna kontrola spójności procesu przez AI — przykład skilla `ba-consistency-check` w `examples/`, w aplikacji po oddaniu (Z18-2) |
| M5 Proces i zależności | działa | Graf powiązań, mapa, kolejność realizacji i storki w złej kolejności, sprinty i pulpit lidera (ADR-27), podpowiedź kroku dla zgłoszeń z Jiry |
| M6 Aktualność | działa | Podejrzane powiązania, „Do aktualizacji” z „Dostosuj do zmiany (AI)”, analiza wpływu i komunikat o zmianie dla zespołu (iteracja 18) |
| M7 Diagramy i eksport | poza zakresem | Mermaid, Markdown i CSV są w prototypie; w aplikacji mapa powiązań i raport scenariuszy „Pobierz .md”, eksport — po oddaniu |
| M8 Historia | działa | Oś zdarzeń (dziennik audytu z filtrem człowiek/AI), wersje i historia zmian storki |
| M9 Dashboard zużycia AI | działa | Panel „Zużycie AI” lidera: zapytania per model, tokeny, koszt, akceptacja propozycji, limity i routing modeli (ADR-26) |
| M10 AI Coach | działa częściowo | Porady liczone skryptem w panelu „Zużycie AI” (akceptacja propozycji, powtórzenia, błędy, limit dnia, skrzynka) i „Podsumuj z AI” — jedno zapytanie do mniejszego modelu, na żądanie (ADR-40). Prompt lint, biblioteka promptów i raport tygodniowy — po oddaniu |

---

## 5. Specyfikacja funkcjonalna

> Konwencja: **US** — user story, **AC** — kryteria akceptacji (Gherkin). Dla czytelności pełne AC podano dla storek kluczowych.

### M0. Przestrzenie robocze, projekty i procesy

**Cel:** pozwolić analitykowi prowadzić wiele inicjatyw i procesów w jednym narzędziu.

- **US-0.1** Jako analityk chcę utworzyć projekt i zdefiniować w nim procesy z krokami, aby osadzić wymagania w kontekście procesu.
- **US-0.2** Jako analityk chcę zaimportować proces z pliku BPMN 2.0 albo opisać go tekstem i pozwolić AI zaproponować kroki.
- **US-0.3** Jako analityk chcę przełączać się między projektami i widzieć dla każdego podsumowanie: liczba storek, otwartych pytań, konfliktów, storek do przeglądu.
- **US-0.4** Jako lider chcę nadawać role (Właściciel, Analityk, Kontrybutor, Czytelnik) na poziomie przestrzeni i projektu.

**Widok projektu** (główny ekran):
- lewy panel: lista procesów i kroków,
- środek: przełączane widoki — **lista / tablica procesu (storki pod krokami) / graf**,
- prawy panel: szczegóły artefaktu, powiązania, źródło, historia, wyniki analiz.

### M1. Zasilanie (Ingest)

**Cel:** zamienić surowy materiał w propozycje artefaktów osadzone w modelu.

**Obsługiwane źródła:**

| Źródło | Format | Etap |
|---|---|---|
| Wklejony tekst / notatka | tekst | MVP |
| Plik | TXT, MD, DOCX, PDF | MVP (PDF — etap 2) |
| Transkrypt spotkania | VTT, SRT, TXT (np. eksport z Teams) | MVP |
| Model procesu | BPMN 2.0 XML (Camunda, Signavio, Bizagi) | Etap 2 |
| Kontrakt API | OpenAPI / JSON Schema | Etap 2 |
| Backlog | Jira / Azure DevOps (import, później synchronizacja) | Etap 2–3 |
| Dokumentacja | Confluence | Etap 3 |

**Przebieg:**

```mermaid
flowchart LR
    S[Źródło] --> P[Parsowanie<br/>i podział na fragmenty]
    P --> M[Maskowanie danych<br/>wrażliwych]
    M --> X[AI: ekstrakcja<br/>artefaktów + powiązań]
    X --> D[Deduplikacja<br/>z istniejącym modelem]
    D --> I[Skrzynka propozycji]
    I -->|akceptuj / edytuj / odrzuć| G[Model wymagań]
```

- **US-1.1** Jako analityk chcę wgrać transkrypt warsztatu i wskazać projekt oraz proces, aby AI zaproponowało storki, reguły, pojęcia i pytania otwarte.
- **US-1.2** Jako analityk chcę przeglądać propozycje w skrzynce, widzieć fragment źródła, z którego powstały, i zaakceptować, poprawić lub odrzucić każdą z nich.
- **US-1.3** Jako analityk chcę, aby propozycja podobna do istniejącego artefaktu była oznaczona jako „możliwa aktualizacja” zamiast nowego elementu.

```gherkin
Scenariusz: Ekstrakcja artefaktów z transkryptu
  Zakładając, że w projekcie "Cyfrowy kredyt gotówkowy" istnieje proces "Wniosek kredytowy online"
  Gdy analityk wgra transkrypt warsztatu i uruchomi ekstrakcję
  Wtedy w skrzynce propozycji pojawią się storki, reguły, pojęcia i pytania otwarte
  Oraz każda propozycja wskazuje fragment transkryptu, z którego pochodzi
  Oraz każda propozycja jest przypisana do kroku procesu lub oznaczona jako "do przypisania"
  Oraz żadna propozycja nie trafia do modelu bez akceptacji analityka

Scenariusz: Propozycja zbieżna z istniejącą storką
  Zakładając, że w modelu istnieje storka "Klient wyraża zgodę na zapytanie do BIK"
  Gdy ekstrakcja zaproponuje storkę o podobnej treści
  Wtedy propozycja jest oznaczona jako "możliwa aktualizacja" z widokiem różnic
```

### M2. Discovery — luki w pytaniach do biznesu

**Cel:** zanim zacznie się development, wiedzieć, o co jeszcze trzeba zapytać.

**Mechanizm:**
1. **Pakiety wiedzy** — konfigurowalne checklisty obszarów. Pakiet *Ogólny*: wyjątki i błędy, uprawnienia i role, audyt i logowanie, dane i migracja, raportowanie, powiadomienia, wydajność, dostępność, wycofanie zmiany. Pakiet *Bankowość*: KYC/AML, RODO (podstawa przetwarzania, retencja), zgody klienta, DORA (ciągłość działania, incydenty ICT), PSD2/SCA, limity i progi, reklamacje, wymogi informacyjne wobec klienta, kanały (oddział, aplikacja, contact center).
2. AI porównuje **model procesu i storki** z checklistą i generuje **pytania przypięte do konkretnych kroków**, z uzasadnieniem i priorytetem.
3. **Cykl życia pytania:** `otwarte → zaplanowane na spotkanie → zadane → odpowiedziane → przekształcone` (w regułę, storkę lub decyzję). Pytanie może **blokować** storkę.

- **US-2.1** Jako analityk chcę wygenerować listę brakujących pytań dla procesu, aby przygotować się do warsztatu.
- **US-2.2** Jako analityk chcę wygenerować agendę spotkania z pytaniami pogrupowanymi wg interesariusza i priorytetu.
- **US-2.3** Jako analityk chcę zamienić odpowiedź na pytanie w regułę biznesową lub poprawkę storki jednym kliknięciem (z propozycją AI).
- **US-2.4** Jako PO chcę widzieć, które storki są zablokowane przez nieodpowiedziane pytania.

```gherkin
Scenariusz: Wykrycie luki regulacyjnej
  Zakładając, że proces "Wniosek kredytowy online" ma krok "Weryfikacja zdolności kredytowej"
  Oraz projekt korzysta z pakietu wiedzy "Bankowość"
  Gdy analityk uruchomi analizę luk
  Wtedy otrzyma pytanie dotyczące podstawy prawnej i zgody na zapytanie do biura informacji kredytowej
  Oraz pytanie jest przypięte do kroku "Weryfikacja zdolności kredytowej" z uzasadnieniem
```

### M3. Quality — jakość wymagań

**Cel:** wychwycić słabe wymagania przed ich realizacją.

Sprawdzenia:
- kryteria **INVEST** (m.in. storka za duża, niezależność, testowalność),
- **niejednoznaczne sformułowania** („szybko”, „intuicyjnie”, „odpowiednio”, „itp.”),
- brak kryteriów akceptacji lub AC nietestowalne, brak scenariuszy negatywnych,
- brak powiązanych **wymagań niefunkcjonalnych**,
- **pojęcia spoza słownika**.

Wynik: ocena 0–100, lista uwag z poziomem ważności i **propozycją poprawki** do akceptacji.

- **US-3.1** Jako analityk chcę ocenić storkę lub cały proces i otrzymać uwagi z propozycjami poprawek.
- **US-3.2** Jako lider chcę zdefiniować reguły jakości zespołu (np. „każda storka ma min. 1 scenariusz negatywny”).

### M4. Consistency — spójność między analitykami

**Cel:** jeden obszar opisany przez kilku analityków ma być spójny.

Wykrywane problemy:
| Typ | Przykład | Metoda |
|---|---|---|
| Duplikat / nakładanie | Dwie storki dwóch analityków opisują walidację numeru PESEL | Podobieństwo semantyczne (embeddingi) + ocena LLM |
| Konflikt pojęć | „Klient” vs „Wnioskodawca” vs „Kredytobiorca” użyte zamiennie | Porównanie ze słownikiem, analiza LLM |
| Sprzeczne reguły | Limit kwoty online 50 tys. zł w jednej storce, 80 tys. zł w innej | Analiza reguł dotyczących tego samego obiektu |
| Różne podejście | Jeden analityk opisuje błędy w AC, drugi w osobnych storkach | Reguły jakości zespołu |

- **Mapa obszarów i właścicieli** — widok, kto opisuje który obszar/krok, gdzie obszary się przecinają.
- **Przepływ uzgodnienia** — konflikt jest zadaniem przypisanym do właścicieli obu artefaktów, z komentarzami i decyzją (decyzja zapisana jako artefakt typu *decyzja*).

- **US-4.1** Jako analityk chcę być powiadomiony, gdy inny analityk tworzy storkę nakładającą się na moją.
- **US-4.2** Jako lider chcę widzieć mapę przecinających się obszarów i listę nierozwiązanych konfliktów.

```gherkin
Scenariusz: Wykrycie sprzecznych reguł
  Zakładając, że analityk A zatwierdził regułę "Maksymalna kwota kredytu online wynosi 50 000 zł"
  Gdy analityk B zatwierdzi storkę z kryterium "kwota do 80 000 zł w kanale online"
  Wtedy system utworzy konflikt typu "sprzeczne reguły" przypisany do analityków A i B
  Oraz oba artefakty będą oznaczone jako "w konflikcie" do czasu podjęcia decyzji
```

### M5. Proces i zależności

**Cel:** realizować storki w kolejności wynikającej z procesu i zależności.

Mechanizm:
- Każda storka jest przypięta do kroku procesu i deklaruje **obiekty danych, które produkuje i konsumuje** (AI proponuje, analityk potwierdza). Np. *„Zgoda na zapytanie BIK”* produkuje obiekt `zgoda_BIK`, a *„Scoring”* go konsumuje → zależność.
- Zależności jawne (ręczne) + wywnioskowane (z danych i kolejności kroków).
- **Sortowanie topologiczne** → proponowana kolejność realizacji; wykrywanie **cykli**.
- **Walidacja planu** — porównanie z przypisaniem do sprintów/wydań (z Jiry): ostrzeżenie, gdy storka jest zaplanowana przed swoimi poprzednikami.
- Widok **tablicy procesu** (story map): kroki w poziomie, storki pod krokami, kolorami status i blokady.

- **US-5.1** Jako analityk chcę zobaczyć graf zależności storek procesu i proponowaną kolejność realizacji.
- **US-5.2** Jako PO chcę dostać ostrzeżenie, gdy planuję do sprintu storkę, której poprzedniki nie są zrealizowane ani zaplanowane wcześniej.

```gherkin
Scenariusz: Naruszenie kolejności w planie sprintów
  Zakładając, że storka "Prezentacja oferty" zależy od storki "Scoring klienta"
  Oraz "Prezentacja oferty" jest zaplanowana na sprint 5
  Oraz "Scoring klienta" jest zaplanowany na sprint 7
  Gdy analityk uruchomi walidację planu
  Wtedy otrzyma ostrzeżenie o naruszeniu kolejności z propozycją przesunięcia jednej ze storek
```

### M6. Aktualność — storki nie mogą się dezaktualizować

**Cel:** zmiana gdziekolwiek w modelu ma być widoczna wszędzie, gdzie ma znaczenie.

Mechanizm **podejrzanych powiązań** (*suspect links*):
1. Każda relacja zapamiętuje **wersję** artefaktu docelowego w chwili powiązania.
2. Gdy artefakt się zmienia (nowa wersja), wszystkie relacje do niego przechodzą w status **„podejrzana”**, a artefakty zależne dostają flagę **„do przeglądu”**.
3. Propagacja przechodzi przez graf (z ograniczeniem głębokości) — to jednocześnie **analiza wpływu zmiany**.
4. AI dla każdej oznaczonej storki proponuje **konkretną poprawkę (diff)** albo stwierdza „bez wpływu” z uzasadnieniem — analityk akceptuje.

Dodatkowe sygnały:
- **Okresowa weryfikacja** — TTL wg typu artefaktu (np. reguła regulacyjna co 90 dni),
- **Zmiany zewnętrzne** — zmiana storki w Jirze, nowa wersja kontraktu API (etap 3),
- **Wskaźnik aktualności** artefaktu: f(podejrzane powiązania, dni od weryfikacji, otwarte pytania).

- **US-6.1** Jako analityk po zmianie reguły chcę zobaczyć wszystkie storki, na które wpływa, z propozycją aktualizacji.
- **US-6.2** Jako analityk chcę widzieć listę swoich artefaktów „do przeglądu” posortowaną wg ważności.
- **US-6.3** Jako architekt chcę przed zatwierdzeniem zmiany zobaczyć jej zasięg (analiza wpływu „co jeśli”).

```gherkin
Scenariusz: Propagacja zmiany reguły
  Zakładając, że reguła "Maksymalna kwota kredytu online" jest powiązana z 4 storkami
  Gdy analityk zmieni wartość reguły z 50 000 zł na 60 000 zł
  Wtedy 4 powiązania otrzymają status "podejrzane"
  Oraz 4 storki otrzymają flagę "do przeglądu" z propozycją poprawki od AI
  Oraz po zaakceptowaniu poprawki lub oznaczeniu "bez wpływu" flaga zostaje zdjęta
```

### M7. Diagramy i eksport

- Generowane z modelu: **diagram procesu** (flowchart/BPMN-like), **diagram sekwencji** dla storki, **graf zależności**, **mapa kontekstu** (komponenty).
- Format: Mermaid (podgląd w aplikacji, wklejenie do Confluence/GitLab), PNG/SVG.
- Eksport: Markdown (specyfikacja procesu), CSV (import do Jiry), etap 2–3: bezpośrednio do Jiry i Confluence.

### M8. Historia

**Cel:** pełna identyfikowalność — kto, co, kiedy, na jakiej podstawie (człowiek czy AI).

- **Oś zdarzeń** projektu i artefaktu: utworzenie, zmiana, akceptacja propozycji AI, zmiana statusu, rozwiązanie konfliktu, import.
- **Wersjonowanie artefaktów** — podgląd różnic między wersjami, przywrócenie wersji.
- **Dziennik operacji AI** — każda operacja z: typem, użytkownikiem, projektem, wersją promptu, modelem, tokenami, kosztem, czasem, podglądem wejścia/wyjścia (po maskowaniu) i **wynikiem** (ile propozycji zaakceptowano, poprawiono, odrzucono).
- Filtry: projekt, proces, użytkownik, typ zdarzenia, źródło (człowiek / AI), zakres dat.

- **US-8.1** Jako analityk chcę zobaczyć historię storki i sprawdzić, która zmiana pochodzi od AI, a która od człowieka.
- **US-8.2** Jako analityk chcę otworzyć dowolną operację AI i zobaczyć, co zostało wysłane, co wróciło i co z tym zrobiłem.

### M9. Dashboard zużycia AI

**Cel:** analityk i lider widzą, ile i na co zużywane jest AI.

**Wskaźniki (KPI tiles):** tokeny wejściowe / wyjściowe / z cache, koszt szacunkowy, liczba operacji, średni czas odpowiedzi, **współczynnik akceptacji propozycji**, **koszt na zatwierdzony artefakt**.

**Wykresy i tabele:**
- zużycie w czasie (dzień/tydzień) z podziałem na moduły,
- podział wg typu operacji (ekstrakcja, luki, jakość, spójność, aktualność…),
- podział wg projektu i procesu,
- **najdroższe operacje** (top 10) z linkiem do dziennika,
- porównanie **wersji promptów** (koszt, akceptacja),
- udział modeli (mały / duży).

**Budżety (etap 2):** limit na użytkownika/projekt/miesiąc, alert przy 80%, blokada lub przełączenie na tańszy model przy 100% (konfigurowalne).

- **US-9.1** Jako analityk chcę zobaczyć, ile tokenów i jaki koszt wygenerowały moje operacje w tym tygodniu, z podziałem na typ operacji.
- **US-9.2** Jako lider chcę porównać zużycie AI między projektami i analitykami oraz ustawić budżety.

```gherkin
Scenariusz: Rejestracja zużycia operacji AI
  Gdy analityk uruchomi ekstrakcję z transkryptu
  Wtedy w dzienniku powstaje wpis z liczbą tokenów wejściowych, wyjściowych i z cache, modelem, wersją promptu, czasem i kosztem
  Oraz po przeglądzie propozycji wpis zostaje uzupełniony o liczbę zaakceptowanych, poprawionych i odrzuconych propozycji
  Oraz dashboard uwzględnia operację w ciągu 1 minuty
```

### M10. AI Coach — optymalizacja pracy i promptowania

**Cel:** aplikacja aktywnie pomaga analitykowi używać AI lepiej i taniej.

**a) Prompt Lint** — przy promptach pisanych ręcznie (tryb „zapytaj model”) analiza przed wysłaniem:
- brak kontekstu (jaki proces, jaki odbiorca), brak oczekiwanego formatu wyniku,
- niejednoznaczne polecenia, kilka zadań w jednym prompcie,
- zbyt szeroki kontekst (np. cały projekt zamiast jednego procesu) → szacunek tokenów i kosztu **przed** wysłaniem,
- propozycja ulepszonej wersji promptu (do akceptacji).

**b) Rekomendacje na podstawie historii** — reguły + analiza AI nad dziennikiem operacji, np.:

| Wzorzec w danych | Rekomendacja |
|---|---|
| Ta sama operacja powtarzana wielokrotnie z drobnymi zmianami | „Zapisz jako szablon w bibliotece promptów” |
| Niski współczynnik akceptacji dla danego typu operacji | „Propozycje są często odrzucane — doprecyzuj kontekst / zobacz najlepszy prompt zespołu” |
| Duży kontekst przy prostych operacjach | „Zawęź zakres do procesu — oszczędność ~X tokenów” |
| Proste operacje na dużym modelu | „Ta operacja daje te same wyniki na mniejszym modelu przy niższym koszcie” |
| Wiele pojedynczych ocen jakości | „Uruchom ocenę zbiorczo dla procesu” |
| Duże poprawki po akceptacji (wysoka odległość edycyjna) | „Propozycje wymagają wielu poprawek — sprawdź słownik/przykłady w prompcie” |

**c) Biblioteka promptów** — szablony zespołu ze zmiennymi (`{proces}`, `{krok}`, `{odbiorca}`), wersjonowane, z metrykami skuteczności (koszt, akceptacja) i oceną użytkowników.

**d) Tygodniowy raport analityka** — co zrobił z AI, ile kosztowało, co można poprawić (3 najważniejsze rekomendacje).

- **US-10.1** Jako analityk chcę przed wysłaniem promptu zobaczyć jego ocenę, szacowany koszt i propozycję ulepszenia.
- **US-10.2** Jako analityk chcę dostawać rekomendacje, jak ograniczyć koszt i poprawić skuteczność moich operacji AI.
- **US-10.3** Jako lider chcę promować najskuteczniejsze prompty jako standard zespołu.

---

## 6. Wymagania niefunkcjonalne

| Obszar | Wymaganie |
|---|---|
| **Bezpieczeństwo danych** | Maskowanie danych osobowych i tajemnicy bankowej (PESEL, numery rachunków, imiona i nazwiska, kwoty powiązane z klientem) **przed** wysłaniem do modelu; odwracalna pseudonimizacja po stronie aplikacji |
| **Dostawca LLM** | Wywołania przez korporacyjny endpoint w regionie UE (np. Claude przez AWS Bedrock lub Google Vertex AI) z umową wykluczającą trenowanie na danych i z ograniczoną retencją; dostawca wpisany do rejestru dostawców ICT (DORA) |
| **Wdrożenie** | Chmura banku (tenant prywatny) lub on-premise; zgodność z komunikatem chmurowym KNF |
| **Uwierzytelnianie i autoryzacja** | SSO (OIDC, np. Entra ID), RBAC na poziomie przestrzeni i projektu, zasada najmniejszych uprawnień |
| **Audytowalność** | Niezmienialny dziennik zdarzeń (append-only), retencja konfigurowalna (domyślnie 5 lat) |
| **Szyfrowanie** | TLS 1.2+ w tranzycie, szyfrowanie danych w spoczynku (klucze w KMS banku) |
| **Wydajność** | Interfejs < 300 ms dla operacji bez AI (p95); operacje AI asynchroniczne z postępem; ekstrakcja transkryptu 1 h < 2 min |
| **Skalowalność** | Do 500 użytkowników, 200 projektów, 50 000 artefaktów na przestrzeń |
| **Dostępność** | 99,5% w godzinach pracy; brak dostępności LLM nie blokuje pracy na modelu (degradacja łagodna) |
| **Koszty** | Pomiar kosztu każdej operacji; budżety; cache promptów; routing modeli |
| **Jakość AI** | Zestaw referencyjny (golden set) do ewaluacji promptów przed wdrożeniem nowej wersji; strukturalne wyjście walidowane schematem |
| **Użyteczność** | Interfejs po polsku (i18n gotowe na EN); WCAG 2.1 AA |

---

## 7. Architektura rozwiązania

### 7.1 Diagram kontekstu (C4 — poziom 1)

```mermaid
flowchart TB
    BA([Analityk / Lider / PO])
    AWB[[Analyst Workbench]]
    LLM[(Dostawca LLM<br/>endpoint korporacyjny UE)]
    JIRA[Jira / Azure DevOps]
    CONF[Confluence]
    IDP[Dostawca tożsamości<br/>SSO]
    BPMN[Narzędzia BPMN<br/>eksport XML]

    BA -->|praca na modelu wymagań| AWB
    AWB -->|operacje AI| LLM
    AWB <-->|import / eksport storek, sprinty| JIRA
    AWB -->|publikacja specyfikacji| CONF
    AWB -->|uwierzytelnianie| IDP
    BPMN -->|import procesów| AWB
```

### 7.2 Diagram kontenerów (C4 — poziom 2)

```mermaid
flowchart TB
    subgraph Klient
        WEB[Aplikacja webowa SPA<br/>React + TypeScript]
    end

    subgraph AWB[Analyst Workbench]
        API[API aplikacji<br/>REST + WebSocket]
        ORCH[Orkiestrator AI<br/>pipeline'y, rejestr promptów,<br/>routing modeli, maskowanie]
        SKR[Rejestr skilli<br/>wersjonowane skille<br/>+ pakiety wiedzy]
        WORK[Workery zadań<br/>ekstrakcja, analizy,<br/>propagacja zmian]
        METER[Usługa pomiaru zużycia<br/>tokeny, koszt, wyniki]
        COACH[AI Coach<br/>reguły + analiza historii]
        INT[Konektory integracji<br/>Jira, Confluence, BPMN]
        Q[[Kolejka / szyna zdarzeń]]
        DB[(PostgreSQL<br/>model + graf + historia<br/>+ pgvector)]
        OBJ[(Magazyn plików<br/>źródła)]
    end

    LLM[(Dostawca LLM)]

    WEB --> API
    API --> DB
    API --> Q
    API --> OBJ
    Q --> WORK
    WORK --> ORCH
    ORCH --> SKR
    SKR -. publikacja wersji .-> LLM
    ORCH --> LLM
    ORCH --> METER
    METER --> DB
    WORK --> DB
    COACH --> DB
    COACH --> ORCH
    INT --> Q
    INT --> DB
    API -. powiadomienia na żywo .-> WEB
```

| Kontener | Odpowiedzialność | Technologia (propozycja) |
|---|---|---|
| Aplikacja webowa | UI: projekty, tablica procesu, graf, skrzynka propozycji, historia, dashboard; serwowana przez API (ADR-10) | React, TypeScript, Vite, TanStack Query, typy z OpenAPI |
| API aplikacji | CRUD modelu, uprawnienia, wersjonowanie, zapytania grafowe, powiadomienia | Python 3.13, FastAPI, SQLAlchemy 2, Alembic (ADR-08) |
| Orkiestrator AI | Budowa kontekstu z grafu, szablony promptów, maskowanie PII, wywołanie modelu, walidacja wyjścia (JSON Schema), ponowienia | Python, SDK dostawcy LLM |
| Rejestr skilli | Przechowuje skille (instrukcje, pakiety wiedzy, schematy wyjścia) z wersjami; publikuje zatwierdzone wersje do Skills API dostawcy LLM; przypisuje skill do typu operacji | Repozytorium Git + Skills API |
| Workery | Zadania asynchroniczne: ekstrakcja, analizy, propagacja zmian, embeddingi | Python, kolejka zadań |
| Usługa pomiaru | Rejestracja zużycia z odpowiedzi API modelu, wyliczanie kosztu wg cennika, agregaty do dashboardu, budżety | Python, tabele agregatów |
| AI Coach | Reguły nad dziennikiem operacji, prompt lint, rekomendacje | Python |
| Konektory | Integracje z systemami zewnętrznymi | Python |
| PostgreSQL | Model wymagań (tabele węzłów i relacji), wersje, historia, embeddingi (pgvector), dziennik AI | PostgreSQL 16 + pgvector |
| Magazyn plików | Oryginały źródeł | S3-kompatybilny |
| Kolejka / szyna zdarzeń | Zadania i zdarzenia domenowe (wzorzec outbox) | Redis Streams / RabbitMQ |

### 7.3 Model danych (uproszczony)

```mermaid
erDiagram
    WORKSPACE ||--o{ PROJECT : zawiera
    WORKSPACE ||--o{ GLOSSARY_TERM : "słownik"
    WORKSPACE ||--o{ KNOWLEDGE_PACK : "pakiety wiedzy"
    WORKSPACE ||--o{ PROMPT_TEMPLATE : "biblioteka"
    PROJECT ||--o{ PROCESS : zawiera
    PROCESS ||--o{ PROCESS_STEP : "składa się z"
    PROJECT ||--o{ ARTIFACT : zawiera
    PROJECT ||--o{ SOURCE : zawiera
    SOURCE ||--o{ SOURCE_CHUNK : "dzielone na"
    ARTIFACT ||--o{ ARTIFACT_VERSION : wersje
    ARTIFACT ||--o{ RELATION : "źródło relacji"
    ARTIFACT ||--o{ RELATION : "cel relacji"
    ARTIFACT }o--o{ SOURCE_CHUNK : "pochodzenie"
    ARTIFACT ||--o{ FINDING : "uwagi analiz"
    PROJECT ||--o{ SUGGESTION : "skrzynka propozycji"
    AI_OPERATION ||--o{ SUGGESTION : generuje
    AI_OPERATION }o--|| PROMPT_VERSION : używa
    PROMPT_TEMPLATE ||--o{ PROMPT_VERSION : wersje
    USER ||--o{ AI_OPERATION : wykonuje
    USER ||--o{ AUDIT_EVENT : wykonuje

    ARTIFACT {
        uuid id
        string type "story|rule|term|data|component|nfr|question|decision"
        string title
        uuid owner_id
        string status
        int current_version
        float freshness_score
        uuid step_id
    }
    RELATION {
        uuid id
        string type "realizes|depends_on|applies|uses_term|touches|produces|consumes|blocks"
        uuid source_id
        uuid target_id
        int target_version_at_link
        string status "ok|suspect"
        string origin "human|ai"
    }
    FINDING {
        uuid id
        string module "quality|consistency|discovery|freshness"
        string severity
        string status "open|resolved|dismissed"
        json details
    }
    AI_OPERATION {
        uuid id
        string operation_type
        uuid project_id
        string model
        int input_tokens
        int output_tokens
        int cache_read_tokens
        decimal cost
        int latency_ms
        int suggestions_accepted
        int suggestions_edited
        int suggestions_rejected
    }
```

### 7.4 Kluczowe przepływy

**a) Zasilanie i ekstrakcja**

```mermaid
sequenceDiagram
    actor A as Analityk
    participant W as Aplikacja web
    participant API as API
    participant Q as Kolejka
    participant WK as Worker
    participant O as Orkiestrator AI
    participant L as LLM
    participant M as Pomiar
    participant DB as Baza

    A->>W: Wgraj transkrypt (projekt, proces)
    W->>API: POST /sources
    API->>DB: Zapis źródła
    API->>Q: Zadanie "extract"
    Q->>WK: Zadanie
    WK->>DB: Kontekst: kroki procesu, słownik, istniejące artefakty
    WK->>O: Ekstrakcja (fragmenty + kontekst)
    O->>O: Maskowanie PII
    O->>L: Prompt + schemat wyjścia
    L-->>O: Artefakty (JSON) + usage
    O->>M: Zapis zużycia
    O->>O: Walidacja schematu, odmaskowanie
    O-->>WK: Propozycje
    WK->>DB: Deduplikacja (embeddingi), zapis propozycji
    WK-->>W: Powiadomienie "propozycje gotowe"
    A->>W: Akceptuj / edytuj / odrzuć
    W->>API: Decyzje
    API->>DB: Artefakty + relacje + historia
    API->>M: Uzupełnienie wyniku operacji
```

**b) Propagacja zmiany (Aktualność)**

```mermaid
sequenceDiagram
    actor A as Analityk
    participant API as API
    participant DB as Baza
    participant Q as Szyna zdarzeń
    participant WK as Worker
    participant O as Orkiestrator AI

    A->>API: Zmiana reguły (nowa wersja)
    API->>DB: Zapis wersji + zdarzenie w outbox
    DB-->>Q: ArtifactVersionCreated
    Q->>WK: Zdarzenie
    WK->>DB: Relacje wskazujące na regułę → status "suspect"
    WK->>DB: Artefakty zależne → flaga "do przeglądu" (propagacja do głębokości N)
    WK->>O: Dla każdej storki: oceń wpływ, zaproponuj diff
    O-->>WK: "bez wpływu" / propozycja zmiany
    WK->>DB: Propozycje w skrzynce właściciela
    WK-->>A: Powiadomienie: N storek do przeglądu
```

### 7.5 Warstwa AI

**Typy operacji i routing modeli** — każda operacja ma przypisany model wg złożoności (konfigurowalne):

| Operacja | Złożoność | Model |
|---|---|---|
| Klasyfikacja fragmentu, wykrycie pojęć, prompt lint | Niska | Mały, szybki model |
| Ekstrakcja artefaktów, ocena jakości, propozycje poprawek | Średnia | Model średni |
| Analiza luk, spójność między analitykami, wpływ zmian | Wysoka | Największy dostępny model |
| Deduplikacja / podobieństwo | — | Model embeddingowy |

**Budowa kontekstu z grafu (GraphRAG):** zamiast wysyłać cały projekt, orkiestrator pobiera z grafu tylko to, co dotyczy zadania — krok procesu, sąsiednie kroki, powiązane storki i reguły, pojęcia ze słownika — oraz najbardziej podobne fragmenty (pgvector). Ogranicza to tokeny i poprawia trafność.

**Ustrukturyzowane wyjście:** każda operacja definiuje JSON Schema wyniku (np. lista artefaktów z typem, treścią, krokiem, cytatem źródła, pewnością). Wynik niezgodny ze schematem → ponowienie z informacją o błędzie.

**Prompty jako wersjonowane artefakty:** rejestr promptów (systemowe + zespołowe) z wersjami; każda operacja zapisuje wersję promptu → metryki skuteczności per wersja.

**Skille jako nośnik wiedzy operacji:** każda operacja analityczna ma swój skill (folder z `SKILL.md`, pakietami wiedzy i schematem wyjścia JSON). Orkiestrator wywołuje model z odpowiednim skillem, przekazując dane z grafu (skill nie ma dostępu do bazy aplikacji). Ten sam skill analityk może uruchomić poza aplikacją — w Claude Code lub claude.ai — co ułatwia rozwój i testowanie. Zaimplementowane skille (MVP):

| Skill | Moduł | Wynik |
|---|---|---|
| `ba-gap-discovery` | M2 Discovery | Pytania do biznesu przypięte do kroków procesu, z priorytetem i adresatem |
| `ba-story-quality` | M3 Quality | Ocena 0–100 wg 12 sprawdzeń, uwagi z cytatami, propozycje poprawek; w aplikacji (iteracja 10) tryb jednej storki, ocenę liczy skrypt |
| `ba-story-assist` | Asystent storki | Uzupełnienie kryteriów akceptacji (status ustalenia, źródła, pewność) i redakcja storki ze szkicu (iteracja 10, ADR-25) |
| `ba-consistency-check` | M4 Consistency | Mapa właścicieli, niespójności K1–K5 z dowodami, propozycje do słownika |

Przykładowe wyniki na danych procesu kredytowego: `examples/kredyt-gotowkowy/wyniki/`.

**Optymalizacja kosztu:** stała część promptu (instrukcje, schemat, słownik) na początku i oznaczona do **cache promptów**; zmienna część na końcu. Szacowanie tokenów przed wysłaniem.

**Pomiar zużycia:** każde wywołanie modelu przechodzi przez jedną bramkę w orkiestratorze, która z odpowiedzi API odczytuje liczbę tokenów (wejście, wyjście, zapis/odczyt cache), wylicza koszt wg **konfigurowalnej tabeli cen** i zapisuje rekord `AI_OPERATION` powiązany z użytkownikiem, projektem, typem operacji i wersją promptu. Wynik biznesowy (akceptacje/odrzucenia) dopisywany po przeglądzie — to pozwala liczyć **koszt na zatwierdzony artefakt**.

**Guardrails:** maskowanie PII, wymuszenie cytatu źródła dla każdego wyekstrahowanego faktu (ograniczenie halucynacji), oznaczenie pewności, brak automatycznych zmian w modelu bez akceptacji.

**Ewaluacja:** zestaw referencyjny (transkrypty + oczekiwane artefakty) uruchamiany przy zmianie wersji promptu lub modelu; metryki: precyzja/kompletność ekstrakcji, zgodność ze schematem, koszt.

### 7.6 Model grafu w relacyjnej bazie

- Węzły: tabela `artifact` (+ `process`, `process_step`), relacje: tabela `relation` z typem i statusem.
- Przejścia grafu (zależności, propagacja, analiza wpływu): rekurencyjne CTE w PostgreSQL z limitem głębokości.
- Kolejność realizacji: sortowanie topologiczne w warstwie aplikacji na podgrafie procesu.
- Podobieństwo: kolumna wektorowa (pgvector) na artefaktach i fragmentach źródeł.

---

## 8. Decyzje architektoniczne (ADR)

### ADR-01: PostgreSQL z tabelą relacji zamiast dedykowanej bazy grafowej
- **Kontekst:** model jest grafem, ale skala (dziesiątki tysięcy węzłów na przestrzeń) jest umiarkowana; potrzebne są też transakcje, wersjonowanie, wyszukiwanie wektorowe i raporty.
- **Decyzja:** PostgreSQL + rekurencyjne CTE + pgvector.
- **Konsekwencje:** ➕ jedna baza, prostsza eksploatacja w banku, transakcyjność; ➖ złożone zapytania grafowe trudniejsze niż w Cypher. Możliwa migracja do bazy grafowej, jeśli analizy grafowe staną się wąskim gardłem.

### ADR-02: Human-in-the-loop — skrzynka propozycji
- **Kontekst:** wyniki LLM mogą być błędne; w bankowości wymagania mają konsekwencje regulacyjne.
- **Decyzja:** AI nigdy nie zapisuje bezpośrednio do modelu; wszystkie wyniki trafiają do skrzynki propozycji z cytatem źródła.
- **Konsekwencje:** ➕ kontrola, zaufanie, mierzalna skuteczność AI (akceptacje); ➖ dodatkowy krok pracy analityka (łagodzony akceptacją zbiorczą).

### ADR-03: Routing modeli per typ operacji
- **Kontekst:** operacje różnią się złożonością; koszt dużego modelu dla prostych zadań jest nieuzasadniony.
- **Decyzja:** konfigurowalne przypisanie modelu do typu operacji + rekomendacje AI Coacha oparte na danych.
- **Konsekwencje:** ➕ niższy koszt, krótszy czas; ➖ konieczność ewaluacji jakości per model.

### ADR-04: Propagacja zmian zdarzeniami (outbox)
- **Kontekst:** zmiana artefaktu musi niezawodnie oznaczyć zależne elementy, bez spowalniania interfejsu.
- **Decyzja:** zapis wersji i zdarzenia w jednej transakcji (wzorzec outbox), asynchroniczne przetwarzanie przez workery.
- **Konsekwencje:** ➕ niezawodność, brak utraty zdarzeń, skalowalność; ➖ opóźnienie (sekundy) między zmianą a flagami.
- **Stan realizacji (etap 0):** propagacja działa synchronicznie, w tej samej transakcji co zmiana (głębokość konfigurowalna, domyślnie 1). Przy obecnej skali to wystarcza i daje natychmiastową spójność. Outbox i workery zostaną wprowadzone w etapie 3 razem z analizami AI, które są wolne i muszą działać w tle.

### ADR-05: Prompty jako wersjonowane, mierzone artefakty
- **Kontekst:** jakość i koszt AI zależą od promptów; bez wersjonowania nie da się porównać ani poprawiać.
- **Decyzja:** rejestr promptów z wersjami, każda operacja AI zapisuje wersję promptu i wynik.
- **Konsekwencje:** ➕ możliwy AI Coach, A/B, ewaluacja; ➖ dodatkowa złożoność zarządzania promptami.

### ADR-06: Domena jako pakiety wiedzy
- **Kontekst:** narzędzie ma być uniwersalne, a jednocześnie użyteczne w konkretnej branży.
- **Decyzja:** wiedza domenowa (checklisty, słowniki startowe, reguły jakości) jako wymienne pakiety na poziomie przestrzeni roboczej.
- **Konsekwencje:** ➕ jedna aplikacja dla wielu domen; ➖ jakość Discovery zależy od jakości pakietu.

### ADR-07: Operacje AI jako przenośne skille
- **Kontekst:** wiedza analityczna (jak szukać luk, jak oceniać jakość, jak wykrywać konflikty) jest najcenniejszą i najczęściej zmienianą częścią rozwiązania. Zaszyta w kodzie aplikacji byłaby trudna do rozwijania, testowania i współdzielenia przez analityków.
- **Decyzja:** każda operacja AI jest opisana jako skill (`SKILL.md` + pakiety wiedzy + schemat wyjścia) w repozytorium. Skill ma dwa tryby wyjścia: raport Markdown (dla człowieka) i JSON (dla aplikacji). Aplikacja korzysta z opublikowanej wersji skilla przez Skills API; analitycy mogą używać tego samego skilla w Claude Code lub claude.ai.
- **Alternatywy:** prompty zaszyte w kodzie (odrzucone — brak przenośności); sam rejestr promptów bez skilli (odrzucone — brak dołączanych materiałów referencyjnych i trybu pracy poza aplikacją).
- **Konsekwencje:** ➕ jedna wersja wiedzy w aplikacji i poza nią; rozwój skilli przez analityków bez zmian w kodzie; wersjonowanie i metryki per wersja skilla (ADR-05); pakiety domenowe jako pliki referencyjne (ADR-06). ➖ zależność od mechanizmu skilli i code execution u dostawcy LLM — dostępność różni się między platformami (API Anthropic, AWS Bedrock, Google Vertex AI) i trzeba ją potwierdzić dla wybranego wariantu wdrożenia; dane do analizy muszą być przekazywane w wywołaniu.

### ADR-08: Stos technologiczny — Python, FastAPI, PostgreSQL
- **Kontekst:** aplikacja ma być fundamentem pod użycie produkcyjne, rozwijanym przez jedną osobę z pomocą AI; kluczowe obszary to integracje, przetwarzanie dokumentów (DOCX, PDF, transkrypty) i warstwa AI.
- **Decyzja:** backend w Pythonie 3.13 (FastAPI, SQLAlchemy 2, Alembic, Pydantic), PostgreSQL 16 z pgvector, zarządzanie zależnościami przez uv, frontend React + TypeScript. Uruchamianie w kontenerach (Docker Compose), CI w GitHub Actions: lint, testy na prawdziwym PostgreSQL z migracjami, budowa obrazu.
- **Alternatywy:** Java/Kotlin + Spring Boot — standard w wielu bankach, łatwiejsze przejęcie przez IT banku, ale wolniejszy rozwój i słabszy ekosystem AI/parsowania dokumentów; TypeScript + NestJS — jeden język, ale słabsze biblioteki do dokumentów i danych.
- **Konsekwencje:** ➕ najszybszy rozwój, najlepsze biblioteki AI i dokumentów, kontrakt API opisany automatycznie (OpenAPI); ➖ w banku z dominującą Javą potrzebna zgoda na nową technologię — łagodzi to konteneryzacja i jawny kontrakt API.

### ADR-09: Trzy tryby warstwy AI — MCP, API, symulacja
- **Kontekst:** produkcyjne wywołania modelu wymagają klucza API lub dostępu przez chmurę banku, a analitycy już pracują z Claude (np. w Claude Code). Testy automatyczne nie mogą zależeć od zewnętrznej usługi.
- **Decyzja:** warstwa AI za jednym interfejsem z trzema trybami: **MCP** — aplikacja udostępnia swoje dane i operacje jako narzędzia MCP, a analizę wykonuje Claude w narzędziu analityka (w ramach jego planu), zapisując wyniki do skrzynki propozycji; **API** — backend sam wywołuje model (Anthropic API, docelowo AWS Bedrock / Google Vertex AI) i uruchamia analizy automatycznie; **symulacja** — przewidywalne odpowiedzi do testów.
- **Konsekwencje:** ➕ AI dostępne od pierwszego dnia bez klucza API; aplikacja pozostaje jedynym źródłem prawdy niezależnie od trybu; ➖ w trybie MCP aplikacja nie zna liczby tokenów — rejestruje operacje, ale dokładny koszt na dashboardzie (M9) jest dostępny tylko w trybie API; automatyczne analizy w tle wymagają trybu API.

### ADR-10: Jedna aplikacja do wdrożenia i kontrakt API generowany z kodu
- **Kontekst:** aplikacja ma być łatwa do uruchomienia i wdrożenia przez jedną osobę (także na serwerze demonstracyjnym), a interfejs i backend rozwijają się równolegle w każdej iteracji.
- **Decyzja:** backend serwuje zbudowany interfejs React (jeden obraz Docker, jeden adres, brak problemów CORS); w trybie deweloperskim interfejs działa osobno z przekierowaniem zapytań do API. Typy TypeScript interfejsu są generowane z opisu OpenAPI backendu, a CI blokuje zmianę, jeśli kontrakt i typy się rozjadą.
- **Alternatywy:** osobne wdrożenie interfejsu (np. CDN) — lepsza skalowalność statycznych plików, ale dwa wdrożenia i konfiguracja CORS; ręcznie pisane typy — ryzyko niezgodności z API.
- **Konsekwencje:** ➕ jedno wdrożenie, prostsza konfiguracja, błąd w kontrakcie wychodzi przy kompilacji, a nie u użytkownika; ➖ przy dużym ruchu pliki statyczne warto przenieść do CDN — bez zmian w kodzie interfejsu.

### ADR-11: Przenośność wdrożenia — demo na Render, produkcja u klienta
- **Kontekst:** aplikacja ma być dostępna do klikania po każdej iteracji (autor nie uruchamia jej lokalnie), a docelowo wdrażana w środowiskach o różnych wymaganiach: od małych firm po banki z własną chmurą i regulacjami (DORA, wymogi nadzoru wobec chmury).
- **Decyzja:** wersja demonstracyjna na platformie Render (region UE — Frankfurt), wdrażana automatycznie po każdym merge do `main`; konfiguracja w jednym pliku `render.yaml`. Aplikacja pozostaje niezależna od dostawcy: jeden obraz Docker, standardowy PostgreSQL, konfiguracja wyłącznie przez zmienne środowiskowe (w tym adres bazy w formacie hostingów). Do czasu wdrożenia logowania firmowego (OIDC) demo chroni hasło (HTTP Basic, generowane przez Render).
- **Warianty wdrożenia:**

| Wariant | Dla kogo | Jak |
|---|---|---|
| Render (PaaS) | demo, małe firmy, narzędzia wewnętrzne | `render.yaml`, wdrożenie po merge |
| Infrastruktura europejska (np. OVH) | klienci wymagający dostawcy z UE | VPS + `docker compose` + serwer pośredniczący z HTTPS albo zarządzany Kubernetes + zarządzany PostgreSQL |
| Chmura klienta (Azure, AWS, GCP) | średnie i duże firmy | obraz w rejestrze klienta, usługa kontenerowa + zarządzany PostgreSQL |
| Serwery klienta | bank, sektor publiczny | obraz Docker + PostgreSQL w infrastrukturze i procedurach klienta |

- **Aktualizacja (iteracja 2):** darmowa baza Rendera wygasa po określonym czasie, więc baza demo została przeniesiona do zarządzanego PostgreSQL w Neon (region Frankfurt, darmowy plan bez daty wygaśnięcia, podgląd tabel w przeglądarce). Aplikacja na Renderze bez zmian — zmienił się tylko adres bazy w konfiguracji, co potwierdza przenośność.
- **Konsekwencje:** ➕ zero administracji na etapie rozwoju, klikanie każdej iteracji, przeniesienie do innego środowiska bez zmian w kodzie; ➖ plan darmowy Render usypia aplikację po bezczynności (pierwsze wejście trwa dłużej) i ma ograniczenia bazy — do demonstracji wystarczy, produkcja wymaga planu płatnego lub innego wariantu; hasło HTTP Basic to zabezpieczenie demonstracyjne, nie produkcyjne.

### ADR-12: Reguły i pojęcia jako opcjonalna biblioteka projektu
- **Kontekst:** przegląd iteracji 1 pokazał, że osobne reguły budzą wątpliwości — większość warunków naturalnie jest punktem kryteriów akceptacji storki, a lista kafelków reguł i pojęć nie skaluje się przy setkach elementów.
- **Decyzja:** wspólne elementy (reguły, pojęcia, pytania, wymagania niefunkcjonalne, komponenty, decyzje, obiekty danych) żyją w **bibliotece projektu** — osobnym ekranie z kategoriami, filtrami i wyszukiwaniem; tablica procesu pokazuje tylko storki. Element biblioteki tworzy się świadomie, gdy coś jest współdzielone przez wiele storek albo jest zmiennym parametrem biznesowym; najszybciej przez „→ reguła” przy punkcie kryteriów akceptacji (punkt zostaje w storce z odnośnikiem, reguła jest powiązana). Pojęcia domyślnie są wspólne dla całej przestrzeni (słownik).
- **Konsekwencje:** ➕ storki pozostają samowystarczalne, a biblioteka rośnie tylko tam, gdzie daje wartość (jedno źródło prawdy, propagacja zmian, spójność między analitykami); ➖ wymaga dyscypliny zespołu — wsparciem będą podpowiedzi AI („ten warunek występuje w 3 storkach”) i import istniejących słowników.

### ADR-13: AWB jako warsztat analityczny, Jira/Confluence jako system realizacji
- **Kontekst:** zespoły już pracują w Jirze i Confluence; nowe narzędzie nie może stać się „drugą Jirą” ani systemem przejściowym, w którym te same dane edytuje się w dwóch miejscach.
- **Decyzja:** jasny podział odpowiedzialności. **AWB** jest źródłem prawdy dla pracy analitycznej: treści wymagania, powiązań, biblioteki projektu, pytań do biznesu i historii analizy — aż do zatwierdzenia storki. Po zatwierdzeniu storka jest **przekazywana** do Jiry (storka) i Confluence (specyfikacja); **Jira** jest źródłem prawdy dla realizacji (sprinty, status wykonania), który wraca do AWB tylko do podglądu. Przepływ statusów storki w AWB kończy się na „Przekazana do realizacji”.
- **Alternatywy:** praca analityczna bezpośrednio w Jirze z wtyczkami (brak wspólnego kontekstu dla AI, słabe powiązania i analiza wpływu); AWB jako pełny zamiennik Jiry (dublowanie systemu realizacji, opór zespołów).
- **Konsekwencje:** ➕ AWB nie konkuruje z Jirą, tylko ją zasila lepszymi wymaganiami; jasne, kto i gdzie edytuje; ➖ adopcja wymaga, by praca w AWB była wygodniejsza niż bezpośrednio w Jirze — stąd import z Jiry, przekazywanie jednym kliknięciem i AI na wspólnym kontekście.

### ADR-14: Treść z formatowaniem — HTML oczyszczany na serwerze, grafiki w bazie
- **Kontekst:** storki rzadko są płaskim tekstem — potrzebne są wyróżnienia, tabele i grafiki (np. makiety, schematy). Treść wprowadzana w przeglądarce nie może pozwolić na wstrzyknięcie złośliwego kodu, a hosting demo nie ma trwałego dysku.
- **Decyzja:** edytor WYSIWYG (Tiptap) zapisuje HTML; serwer oczyszcza go do bezpiecznego podzbioru (biblioteka nh3: dozwolone znaczniki, atrybuty i właściwości stylu; grafiki tylko z magazynu plików aplikacji). Grafiki są przechowywane w bazie danych (limit 2 MB, PNG/JPEG/GIF/WebP) i serwowane pod nieodgadywalnym adresem (UUID), żeby ładowały się w treści bez nagłówków logowania; demo dodatkowo chroni hasło. Kryteria akceptacji pozostają listą punktów (pod „→ reguła” i przyszłe generowanie testów).
- **Konsekwencje:** ➕ bogata treść bez ryzyka XSS, trwałość grafik niezależnie od hostingu, przenośność (wszystko w PostgreSQL); ➖ baza rośnie o grafiki — przy większej skali przeniesienie do magazynu obiektowego (S3-kompatybilnego) bez zmian w interfejsie; przy logowaniu OIDC dostęp do plików powinien być sprawdzany sesją zamiast samym adresem.

### ADR-15: Najpierw skrypt, potem model, agent tylko gdy kontekst się nie mieści
- **Kontekst:** w bankowości liczy się przewidywalność, koszt i ślad audytowy. Wiele „inteligentnych” funkcji (aktualność storek, analiza wpływu, gotowość do zatwierdzenia, wykrywanie powtórzeń) da się policzyć bez modelu językowego. Pojawiło się też pytanie, czy budować agentów (model w pętli z narzędziami) zamiast skilli.
- **Decyzja:** (1) wszystko, co da się policzyć regułą, liczy kod deterministyczny — aktualność, analiza wpływu, Definition of Ready, graf powiązań, kandydaci do biblioteki (podobieństwo zdań: wspólne rdzenie słów, porównanie wartości liczbowych), zużycie tokenów; (2) model językowy dostaje tylko to, co wymaga języka lub oceny — i to na wejściu już zawężonym przez skrypt (np. skrypt znajduje powtórzenia, model proponuje treść reguły); (3) operacje AI są skillami w potoku (skrypt zbiera kontekst → jedno wywołanie modelu → walidacja wyniku → propozycja do akceptacji analityka); (4) narzędzia (wyszukaj storki, pokaż regułę, analiza wpływu, dodaj propozycję) budujemy jako osobną warstwę — używa ich tryb MCP (sesja Claude Code działa wtedy jak agent sterowany przez analityka), a w trybie API ta sama warstwa pozwoli dodać „import pogłębiony” z pętlą agenta, gdy projekt przestanie mieścić się w jednym kontekście; (5) żaden automat nie zmienia modelu wymagań bez akceptacji człowieka.
- **Konsekwencje:** ➕ niższy koszt i powtarzalne wyniki, łatwe testy (wyniki skryptów sprawdzają testy automatyczne), zrozumiały ślad audytowy, gotowość na agenta bez przebudowy; ➖ heurystyki skryptów (np. podobieństwo zdań) mogą przeoczyć parafrazy — wtedy pomaga model jako drugi krok; agent w trybie API dopiero w iteracji z AI przez API.

### ADR-16: Administrator systemu i lider zespołu — rozdzielenie struktury od zespołu
- **Kontekst:** dotąd każdy analityk mógł zakładać projekty i procesy, a nowych przestrzeni nie dało się założyć z interfejsu; brakowało też panelu zespołu. W banku struktura pracy (departamenty, projekty, procesy) jest decyzją organizacyjną, a skład zespołu — decyzją jego lidera.
- **Decyzja:** dwie role o różnym zasięgu. **Administrator systemu** (flaga użytkownika, nadawana też konfiguracją `AWB_ADMIN_EMAILS` przy nowej instalacji) zakłada przestrzenie — wskazując ich lidera — oraz projekty i procesy z krokami; nie widzi treści przestrzeni (storek, biblioteki, pytań), dopóki lider nie doda go do zespołu. **Lider zespołu** (rola „właściciel” w przestrzeni) dodaje osoby, zmienia ich role i usuwa z zespołu; przestrzeń musi mieć co najmniej jednego lidera. Pozostałe role bez zmian (analityk, kontrybutor, czytelnik). Każda zmiana struktury i zespołu trafia do historii.
- **Konsekwencje:** ➕ zasada najmniejszych uprawnień i rozdział obowiązków (administrator nie czyta wymagań, lider nie przebudowuje struktury), czytelny ślad audytowy; ➖ zmiana kroków procesu wymaga administratora — jeśli w praktyce będzie to wąskie gardło, uprawnienie można przekazać liderom; przy logowaniu OIDC role administratora warto mapować z grup katalogu (np. Entra ID).
- **Uzupełnienie (2026-12-14, uwaga 53):** widoczność propozycji do biblioteki zależy od roli w przestrzeni — lider zespołu widzi wszystkie, pozostali tylko te, w których występuje storka, której są właścicielami (`owner_id`). Odrzucenie propozycji spoza własnych storek kończy się odpowiedzią 404. Odrzucenia są osobiste: odrzucona sugestia znika tylko osobie, która ją odrzuciła; każdy widzi i przywraca własne odrzucenia, lider widzi wszystkie (z osobą i datą) i może je przywrócić.

### ADR-17: Hierarchia przestrzeń → projekt → proces i lider przy procesie
- **Zmiana:** rola lidera procesu w zespole (pkt 2) zmieniona przez **ADR-28** — wskazanie nie nadaje roli lidera zespołu.
- **Kontekst:** w przeglądzie iteracji 5 panel administracji okazał się nieczytelny (płaska lista kart), a przypisanie lidera do całej przestrzeni nie odpowiadało praktyce: w banku za proces odpowiada konkretny lider zespołu. Założenie przestrzeni bez wskazania lidera czyniło liderem administratora (w demo pojawiła się próbna przestrzeń „As” z liderem „Analityk (tryb deweloperski)”), a przestrzeni nie dało się wycofać.
- **Decyzja:** (1) panel administracji to drzewo Przestrzeń → Projekt → Proces ze szczegółami zaznaczonego elementu; (2) każdy proces ma **lidera procesu** (`processes.lead_id`); wskazanie go (administrator lub lider zespołu) dodaje osobę do zespołu przestrzeni z rolą lidera zespołu, a lidera procesu nie można usunąć z zespołu ani odebrać mu tej roli bez zmiany lidera procesu; (3) lider procesu zmienia kroki swojego procesu (nazwę procesu i projekty nadal zmienia administrator); (4) zespół i dostęp do treści (storki, biblioteka, pytania) zostają na poziomie przestrzeni — wariant „osobny zespół dla procesu” odrzucony przez użytkownika jako zbyt duża zmiana uprawnień; (5) przestrzeń zakłada się bez lidera — administrator nie staje się nim automatycznie; (6) pustą przestrzeń (bez aktywnych projektów) administrator **wycofuje** zamiast usuwać, bo dziennik audytu jest tylko do dopisywania; wycofaną można przywrócić.
- **Konsekwencje:** ➕ czytelna struktura i odpowiedzialność za proces, odciążenie administratora przewidziane w ADR-16, brak przypadkowych liderów; ➖ wszyscy liderzy procesów w przestrzeni mają tę samą rolę w zespole (widzą i konfigurują cały zespół departamentu) — osobne zespoły per proces można dodać później, gdy biblioteka i pytania zostaną rozdzielone.

### ADR-18: Zespoły przypisywane do projektów
- **Zmiana:** punkt 7 („wycofywanie zamiast usuwania”) zmieniony przez **ADR-35** — administrator może też trwale usuwać.
- **Zmiana:** rola lidera procesu w zespole projektu zmieniona przez **ADR-28** (co najmniej analityk, nie lider zespołu).
- **Kontekst:** w przeglądzie iteracji 6 (punkty 2, 3, 5) okazało się, że zespół na poziomie przestrzeni (ADR-17, pkt 4) jest za gruby: lider zespołu wskazywany „przy procesie” trafiał do jednego zespołu całej przestrzeni, a administrator nie miał jak założyć zespołu ze wskazanym liderem. Chodziło też o możliwość wycofywania projektów i procesów oraz usuwania kroków.
- **Decyzja:** (1) **zespół to osobny byt** (tabele `teams`, `team_members` z rolami); zakłada go administrator, wskazując lidera z katalogu użytkowników; skład (osoby, role) ustala lider zespołu albo administrator; (2) **projekt ma przypisany jeden zespół** (`projects.team_id`); (3) **dostęp do przestrzeni** (`memberships`) jest pochodny — członkowie zespołów jej projektów z najwyższą rolą (`services/team.sync_workspace_access`), dzięki czemu kontrola uprawnień w `api/deps.py` się nie zmienia; (4) biblioteka i pytania zostają wspólne dla przestrzeni; (5) **lider procesu** jest wybierany tylko spośród zespołu projektu (dostaje w nim rolę lidera), nie w formularzu tworzenia procesu i bez ręcznego e-maila; zmiana zespołu projektu jest blokowana, gdy lider procesu nie należy do nowego zespołu, a gdy należy z niższą rolą — dostaje w nim rolę lidera; (6) zespół można usunąć tylko wtedy, gdy nie ma projektów; (7) **wycofywanie zamiast usuwania** także dla projektów (tylko bez aktywnych procesów) i procesów (`processes.archived`), z przywracaniem — spójnie z wycofywaniem przestrzeni (dziennik audytu jest tylko do dopisywania); (8) **kroki procesu** może usuwać lider procesu i administrator; gdy do kroku przypięte są artefakty — 409. (9) katalog użytkowników (`GET /users`) widzą administrator i liderzy zespołów. Migracja: dotychczasowy zespół każdej przestrzeni stał się zespołem „Zespół: <nazwa przestrzeni>” przypisanym do wszystkich jej projektów; członkostwa w przestrzeniach bez projektów usunięto (osoby zostały w zespole). Zmienia punkt 4 ADR-17.
- **Konsekwencje:** ➕ odpowiedzialność i skład zespołu zgodne z organizacją (różne projekty — różne zespoły), administrator zakłada zespoły bez wchodzenia do treści, minimalna zmiana w kontroli uprawnień; ➖ zespoły różnych projektów tej samej przestrzeni widzą tę samą bibliotekę i pytania (dostęp jest na poziomie przestrzeni); osoba w wielu zespołach przestrzeni ma w niej najwyższą z ról — lider zespołu jednego projektu ma rolę lidera w całej przestrzeni (np. widzi i przywraca odrzucone sugestie biblioteki innych projektów); wycofany projekt nadal daje dostęp swojemu zespołowi (żeby treść i historia były czytelne); administrator jako zarządca zespołów technicznie może dodać do zespołu sam siebie — to zostaje w dzienniku audytu, przy OIDC warto to zablokować regułą organizacyjną; zmiany zespołu bez projektów trafiają do dziennika bez przestrzeni (nie ma ich w żadnej historii przestrzeni); `memberships` nie wolno już zmieniać ręcznie — tylko przez synchronizację.

### ADR-19: Wymienny dostawca AI — interfejs z adapterami, skille z repozytorium
- **Status:** Przyjęta (2026-12-15), zrealizowana w iteracji 8 (0.9.0): pakiet `backend/app/ai/` z adapterami `simulated` (domyślny; nagrania w `ai/recordings/` wybierane skrótem sha256 pliku, inaczej heurystyka) i `anthropic` (HTTP przez `httpx`, structured outputs, prompt caching, model zapasowy po stronie serwera przy odmowie); skille czytane z `AWB_SKILLS_DIR`; koszt z cennika w konfiguracji. **Adapter zgodny z OpenAI wszedł wcześniej niż planowano** (zmiana między iteracjami 8 i 9, 2026-12-15, na prośbę Jakuba — żeby uruchomić prawdziwe AI bez opłat): `ai/providers/openai_compat.py`, Chat Completions, konfiguracja `AWB_AI_PROVIDER=openai`. W iteracji 11 zostają routing modeli, zestaw referencyjny i panel zużycia. Szczegóły projektu: `docs/plan/iteracja-8-projekt.md`, sekcja 4.
- **Kontekst:** bank może wymagać endpointu w UE, własnej bramy albo modelu na własnych serwerach; testy i demo nie mogą zależeć od zewnętrznej usługi i klucza. ADR-07 zakładał korzystanie ze skilli przez Skills API dostawcy, a ADR-09 wymieniał konkretne tryby wywołań — oba rozwiązania wiążą aplikację z jednym dostawcą. Koszt AI ma liczyć kod, nie model (uwaga 36).
- **Decyzja:** (1) warstwa AI to interfejs `AiProvider` (`complete(request) → response` z tokenami, modelem i opóźnieniem) z wymiennymi adapterami wybieranymi konfiguracją (`AWB_AI_PROVIDER`): **symulacja** (domyślny: nagrania dla przykładowych transkryptów i heurystyka skryptowa, bez klucza), **Anthropic API** (iteracja 7) i adapter **zgodny z OpenAI** (zrealizowany przed iteracją 9) — obsługujący Gemini, Groq, OpenRouter, Azure OpenAI i lokalne serwery modeli (wariant on-prem); Bedrock i Vertex jako kolejne adaptery tego samego interfejsu; (2) skille wczytujemy z repozytorium (`SKILL.md`, `references/`, `schema.json`) i składamy z nich prompt systemowy; wersja skilla to skrót zawartości katalogu (ADR-05) — Skills API dostawcy nie jest wymagane; (3) koszt liczy kod z tabeli cen w konfiguracji na podstawie tokenów z odpowiedzi dostawcy; (4) logika domenowa nie zna konkretnego dostawcy, a ten sam zestaw testów kontraktu obejmuje każdy adapter.
- **Wpływ na wcześniejsze ADR:** doprecyzowuje **ADR-07** (aplikacja czyta skille z repozytorium zamiast z Skills API; poza aplikacją nadal działają w Claude Code i claude.ai) oraz **ADR-09** (tryb „API” staje się wymienną warstwą adapterów, symulacja jest jednym z adapterów; tryb MCP — bez zmian, iteracja 14). Zamyka ryzyko „niedostępność skilli na platformie banku” z sekcji 9.
- **Alternatywy:** SDK jednego dostawcy w kodzie domenowym (odrzucone — brak wymienności, trudne testy); Skills API dostawcy (odrzucone — niedostępne na części platform, ADR-07); wspólna biblioteka do wielu modeli (odrzucone na tym etapie — dodatkowa zależność, a własny interfejs jest mały i testowalny).
- **Uzupełnienie (2026-12-15):** Jakub zgodził się na zmianę `Dockerfile` — obraz zawiera katalog `skills/` i bazę transkryptów, więc aplikacja wdrożona na Renderze czyta skille z obrazu (nie z repozytorium w czasie działania) i ma dostęp do przykładowych transkryptów.
- **Bedrock i Vertex (uzupełnienie 2026-12-22, uwaga 95, Z18-7):** bank, który ma umowę z AWS albo Google Cloud, może użyć modeli przez **Amazon Bedrock** albo **Google Vertex AI** w regionie UE, bez zmiany logiki domenowej. Dwie drogi: (1) **przez istniejący adapter zgodny z OpenAI** — wskazać w `AWB_AI_BASE_URL` endpoint zgodny z OpenAI udostępniany przez platformę albo wewnętrzną bramę banku (np. proxy LLM), z kluczem lub tokenem w `AWB_AI_API_KEY`; (2) **przez nowy adapter** `AiProvider` (np. `bedrock`, `vertex`) z uwierzytelnieniem platformy (rola IAM / konto serwisowe zamiast klucza), wybierany w `AWB_AI_PROVIDER` i objęty tym samym testem kontraktu co pozostałe adaptery. Model dla poziomu (`AWB_AI_MODEL_*`), cennik (`AWB_AI_EXTRA_PRICES`) i limity pozostają w konfiguracji. Dostępność konkretnych modeli i regionów oraz warunki przetwarzania danych — do potwierdzenia u dostawcy i z Compliance (rejestr dostawców ICT); nie jest to osobna decyzja architektoniczna, tylko konfiguracja ADR-19.
- **Konsekwencje:** ➕ zmiana dostawcy bez zmian w kodzie, demo i CI bez kluczy, dokładny koszt z odpowiedzi modelu, jedna wiedza (skille) w aplikacji i poza nią; ➖ własny kod adapterów do utrzymania (format wymuszania JSON różni się między dostawcami — sprawdzany przy implementacji z aktualną dokumentacją), a jakość wyników różni się między modelami (stąd zestaw referencyjny z iteracji 11).
- **Wybór dostawcy na demo i do nauki (2026-12-15):** **Google Gemini (rodzina Flash) z darmowego planu Google AI Studio**, przez endpoint zgodny z OpenAI. Powody: klucz bez karty płatniczej; duży limit tokenów na minutę i długi kontekst — cały transkrypt (ok. 5–15 tys. tokenów z promptem skilla) idzie w jednym zapytaniu; dzienny limit zapytań wystarcza na demo (jedna ekstrakcja to 1–2 zapytania); structured outputs (`json_schema`) przez warstwę zgodną z OpenAI, a gdy zawiodą — tryb `json_object` (`AWB_AI_JSON_MODE`); walidacja i jedno ponowienie w potoku (ADR-15) chronią przed słabszym JSON. **Odrzucone:** Anthropic API (najlepsza jakość i już zaimplementowane, ale płatne — subskrypcja Pro nie obejmuje API; zostaje opcją jednego przełącznika), Groq (nie trenuje na danych i jest szybki, ale darmowy limit ok. 6–12 tys. tokenów na minutę nie wystarcza na jedną ekstrakcję), OpenRouter `:free` (ok. 50 zapytań dziennie bez doładowania, darmowe modele często znikają, zmienni podwykonawcy). **Ryzyka:** w darmowym planie Google może wykorzystywać treści do ulepszania produktów (możliwy przegląd przez ludzi) — dopuszczalne tylko dla danych fikcyjnych; w banku wyłącznie płatny endpoint w UE z umową wykluczającą trenowanie (sekcja o dostawcy LLM). Warunki Google dla EOG/UK mogą ograniczać darmowy plan w aplikacjach udostępnianych użytkownikom z EOG — obszar do potwierdzenia, bez przesądzania. Limity i nazwy modeli zmieniają się bez zapowiedzi, dlatego model jest w konfiguracji (`AWB_AI_MODEL`), nie w kodzie. Jakość jest słabsza niż modeli Claude — różnicę zmierzy zestaw referencyjny (iteracja 11).

### ADR-20: Operacje AI w tle — kolejka w bazie i wątek roboczy
- **Status:** Przyjęta (2026-12-15), zrealizowana w iteracji 8 (0.9.0): tabela `ai_operations` jako kolejka, wątek roboczy uruchamiany w `lifespan` (`AWB_AI_WORKER`, `ai/worker.py`), pobieranie `FOR UPDATE SKIP LOCKED`, `POST /sources/{id}/extract` → 202, odpytywanie `GET /ai-operations/{id}`; po restarcie operacje „w toku” przechodzą w błąd. W testach wątek jest wyłączony (`AWB_AI_WORKER=false`). Szczegóły projektu: `docs/plan/iteracja-8-projekt.md`, sekcja 5.
- **Kontekst:** ekstrakcja ze źródła trwa od kilku do kilkudziesięciu sekund i nie może blokować żądania HTTP; zadanie nie może ginąć przy restarcie (darmowy Render usypia usługę), a ADR-10 i ADR-11 wymagają jednego obrazu i standardowego PostgreSQL bez dodatkowych usług.
- **Decyzja:** tabela `ai_operations` jest jednocześnie rejestrem operacji (tokeny, koszt, wynik) i **kolejką zadań**. Żądanie zapisuje operację w stanie „w kolejce” i zwraca **202** z jej identyfikatorem; **wątek roboczy w procesie aplikacji** pobiera zadania zapytaniem `FOR UPDATE SKIP LOCKED` i wykonuje potok we własnej sesji i transakcji (wyjątek od zasady „jedna transakcja na żądanie” — to nie jest żądanie HTTP); interfejs odpytuje stan operacji do zakończenia. Operacje „w toku” przerwane restartem przechodzą w błąd z komunikatem po polsku. W testach wątek jest wyłączony, a test wywołuje funkcję wykonującą kolejne zadanie bezpośrednio, na prawdziwej bazie.
- **Alternatywy:** `BackgroundTasks` FastAPI (odrzucone — zadanie ginie przy restarcie, brak stanu i postępu); Celery/Redis lub inna kolejka (odrzucone — drugi kontener i dodatkowa usługa, sprzeczne z ADR-10 na tym etapie).
- **Konsekwencje:** ➕ brak nowej infrastruktury, stan operacji trwały i widoczny w interfejsie, bezpieczeństwo przy wielu instancjach (`SKIP LOCKED`); ➖ zadania i obsługa żądań dzielą proces (przy dużym obciążeniu trzeba wydzielić proces roboczy z tym samym kodem), a operacja przerwana restartem wymaga ręcznego ponowienia. **Częściowa realizacja ADR-04:** ta sama tabela-kolejka może posłużyć jako outbox dla wysyłki do systemów zewnętrznych (iteracja 11) i propagacji zdarzeniami.

### ADR-21: Integracje przez warstwę adapterów; symulacja zamiast prawdziwych systemów w demo
- **Kontekst:** AWB ma być warsztatem przed Jirą i Confluence (ADR-13), ale w środowisku testowym i na demo nie ma dostępu do tych systemów. Chcemy pokazać przepływ w obie strony: pobieranie (zgłoszenia, strony, nagrania spotkań) i przesyłanie (storka → zgłoszenie, rejestr pytań i specyfikacja procesu → strona), z awariami i konfliktami, które zdarzają się w prawdziwej integracji.
- **Decyzja:** (1) reszta aplikacji zna tylko interfejs `IntegrationAdapter` (`backend/app/integrations/base.py`: lista, odczyt, tworzenie, aktualizacja elementu); wybór implementacji w `registry.py` według `AWB_INTEGRATIONS_MODE` = `mock` (domyślnie) albo `off`; tryb `live` (prawdziwe API) dodany w iteracji 15 (ADR-31) — nowe klasy adaptera, bez zmian w serwisie i ekranach decyzji; (2) symulacja (`mock`) trzyma „zasoby systemów” w bazie AWB (tabele `mock_external_records`, `mock_system_state`), bo hosting demo (Render) nie ma trwałego dysku; każda przestrzeń ma własną kopię symulowanych systemów (treść nie przecieka między przestrzeniami), a awarią i resetem symulacji steruje analityk w swojej przestrzeni (reset zapisuje się w historii); dane startowe ładują się z plików i można je przywrócić; zachowuje się jak zewnętrzne API: opóźnienie odpowiedzi, awaria włączana na żądanie w ekranie, losowe awarie (konfiguracja), odrzucenie zapisu przez walidację systemu; ekran jednoznacznie oznacza tryb symulacji, a wpisy w historii mają dopisek „(symulacja)”; (3) stan synchronizacji powiązania (`external_links`) nie jest zapisywany, tylko liczony przy odczycie z odcisków treści (`synced_hash` z ostatniej synchronizacji porównany z odciskiem treści w AWB i w systemie): zsynchronizowane, zmiany w AWB, zmiany w systemie, konflikt, system niedostępny, usunięte w systemie; (4) status realizacji z Jiry (np. „W toku”) jest tylko do podglądu — nie zmienia statusu storki w AWB (ADR-13); (5) nic z zewnątrz nie zmienia modelu wymagań bez akcji analityka: zmiany z systemu wchodzą jako nowa wersja artefaktu dopiero po „Przyjmij zmiany”, nadpisanie zmian drugiej strony wymaga jawnej zgody (`force`, inaczej 409); (6) transkrypty spotkań (WebVTT, SRT, TXT z Teams) mają skryptowy parser na wypowiedzi z mówcą i czasem (ADR-15) — baza fikcyjnych spotkań służy jako wejście dla skilla z iteracji 8.
- **Konsekwencje:** ➕ pełny przepływ w obie strony da się pokazać i testować bez dostępu do systemów, a przejście na prawdziwe API to jedna klasa adaptera; kontrakt i ekrany sprawdzone wcześniej; ➖ symulacja działa w transakcji żądania AWB — w przeciwieństwie do prawdziwego systemu wycofanie zmian w AWB wycofuje też „zapis w systemie” (prawdziwa integracja potrzebuje obsługi częściowych niepowodzeń i ponawiania); prawdziwe API będzie wymagać uwierzytelniania, limitów zapytań i mapowania pól do potwierdzenia z zespołem Jiry/Confluence; mapowanie pól i treści stron to uproszczenie.

### ADR-22: Rozpoznawanie mówców i maskowanie skryptem przed modelem; podgląd przed importem
- **Status:** Przyjęta (2026-12-15), zrealizowana w poprawce do iteracji 8 (0.9.2): parser formatu „[czas] Osoba (rola): tekst” także w Markdown z Worda (pandoc), `POST /projects/{id}/sources/analyze` i `/sources/analyze-text`, `PUT /sources/{id}/mask-people`.
- **Kontekst:** prawdziwy transkrypt wyeksportowany z Worda do Markdown trafił do aplikacji jako jeden blok bez mówców, a maskowanie nic w nim nie znalazło — dane osobowe mogłyby dojść do modelu. Maskowanie musi poprzedzać model, a żeby zamaskować nazwiska, trzeba wiedzieć, kto mówi.
- **Decyzja:** (1) skrypt rozpoznaje typowe formaty: WebVTT, SRT, Teams, „[czas] Osoba:”, „Osoba (rola):” i Markdown z pogrubieniami; (2) przed importem aplikacja pokazuje podgląd z ostrzeżeniami (nierozpoznane wypowiedzi, brak osób do zamaskowania), bez zapisu; (3) analityk może ręcznie dopisać osoby do maskowania przed ekstrakcją (`meta.extra_people`); (4) brak twardej blokady — nierozpoznany plik można świadomie zaimportować jako zwykły tekst.
- **Alternatywy:** rozpoznawanie mówców przez model (odrzucone — model dostałby surowe dane osobowe, a darmowy limit zapytań, ok. 20 dziennie, byłby zużywany jeszcze przed ekstrakcją; sprzeczne z ADR-15 „najpierw skrypt”); twarda blokada nierozpoznanych plików (odrzucona — analityk traci możliwość importu nietypowego pliku, a podgląd i tak ostrzega).
- **Konsekwencje:** ➕ maskowanie działa przed modelem, a analityk widzi z góry, co zostanie zamaskowane; ➖ każdy nowy format wymaga kodu i testu (fikstura w `backend/tests/data`), a maskowanie nie wykryje odmienionych form imion — analityk widzi to w podglądzie i dopisuje osoby ręcznie.
### ADR-23: Szablony storek wymuszane przed weryfikacją
- **Status:** Przyjęta (2026-12-15, decyzja Jakuba), zrealizowana w iteracji 9 (0.10.0): `services/story_assist.checklist()`, `services/workflow.py` (`GATED`, `gate_reason()`), tabela `story_templates`.
- **Kontekst:** spójność storek w zespole to główna teza AWB (ADR-13). Szablon, który tylko podpowiada, bywa ignorowany; analityk potrzebuje jednak swobody pisania szkicu i zapisywania go w dowolnym momencie.
- **Decyzja:** (1) szablon storki należy do przestrzeni, zarządza nim lider zespołu; storka wskazuje go w `attributes.template_id` bieżącej wersji (zmiana szablonu = zmiana treści, więc nowa wersja); (2) wymagania liczy skrypt (ADR-15): forma „Jako… chcę… aby…”, minimalna liczba kryteriów akceptacji, scenariusz negatywny, wymagane sekcje z co najmniej trzema słowami treści, brak nieuzupełnionych pól {…}, minimalna liczba słów; storka bez szablonu musi spełnić minimum — formę „Jako… chcę… aby…” i co najmniej jedno kryterium; (3) braki **blokują przejście do „do weryfikacji” i zatwierdzenie** (409 z listą braków po polsku), zatwierdzenie dodatkowo wymaga dotychczasowego Definition of Ready (pytania, aktualność); (4) **zapis szkicu jest zawsze możliwy** — blokada dotyczy statusów, nie zapisu treści; (5) ta sama funkcja zasila listę „Gotowość” w kreatorze, więc analityk widzi braki przed próbą zmiany statusu.
- **Alternatywy:** szablon tylko jako podpowiedź (odrzucone — nie gwarantuje spójności); blokada zapisu (odrzucone — utrudnia pracę nad szkicem); ocena braków przez model (odrzucone — ADR-15, wynik ma być powtarzalny i darmowy).
- **Konsekwencje:** ➕ jednolita jakość storek wchodzących do weryfikacji, braki widoczne w trakcie pisania; ➖ zbyt rygorystyczny szablon może irytować (lider ustawia progi per szablon), a istniejące storki bez „Jako… chcę… aby…” nie przejdą dalej bez uzupełnienia (obszar do omówienia z zespołem); progi dotyczą formy, nie merytorycznej poprawności treści. Wymagania szablonu nie zastępują oceny człowieka ani Compliance/Prawnego.

### ADR-24: Jakość ekstrakcji — status ustalenia osobno od pewności, cytat przy kryterium, ocena na zestawie testowym
- **Status:** Przyjęta (2026-12-16), zrealizowana jako poprawka jakości do iteracji 8 (0.10.1, poza numeracją iteracji; bez migracji bazy).
- **Kontekst:** Jakub przekazał ekspercką analizę wyniku Gemini na swoim transkrypcie (warsztat weryfikacji danych klienta): ekstrakcja 8/10, gotowość backlogu 6,5/10. Błędy: zbyt duża aktualizacja istniejącej storki (B-01), wartości „do potwierdzenia” zapisane jako reguły, wymaganie 2 s bez obciążenia, maker-checker dla „każdego” zamiast „wybranych”, „pełen ślad audytowy wszystkich zmian”. Wniosek analizy: optymalizować trafne decyzje, zachowane ograniczenia i brak wymyślonych wymagań — nie liczbę storek.
- **Decyzja:** (1) każda propozycja ma **status ustalenia** (potwierdzone / propozycja / założenie / otwarte / odrzucone) **osobno** od pewności odczytu modelu (`confidence`); (2) skill zwraca **przebieg ustaleń** (`decision_log`) — temat, stanowisko, status, czy to stanowisko końcowe, fragment i cytat — żeby decyzja zmieniona w trakcie spotkania nie zginęła; (3) **kryterium akceptacji** to obiekt z cytatem i fragmentem; aktualizacja storki zawiera tylko **zmiany** (nowe, zmienione przez `replaces`, usuwane przez `removed_criteria` — tylko z cytatem); małe storki (do 7 kryteriów), ograniczenia jako kryteria negatywne; (4) **walidator skryptowy** (ADR-15) odrzuca kryteria bez cytatu w źródle, zostawia propozycje „odrzucone” tylko w przebiegu ustaleń, zamienia niepotwierdzoną regułę lub decyzję na pytanie do biznesu „Czy potwierdzić: …?”, scala zmiany z obecnymi kryteriami i ostrzega o przekroczeniu limitu kryteriów (`AWB_AI_MAX_STORY_CRITERIA`, domyślnie 7 — tymczasowo, do czasu szablonów storek z iteracji 9) oraz o storkach i NFR o statusie innym niż potwierdzone; (5) **ocena skryptem** (`app.ai.evaluate`, bez modelu i bazy) na zestawie testowym `examples/kredyt-gotowkowy/ocena-ekstrakcji/` mierzy trafne decyzje, wymagane elementy, zachowane ograniczenia, wymyślone wymagania i duplikaty; dla transkryptów z zestawu wynik widać przy źródle po każdej ekstrakcji.
- **Założenia przyjęte pod nieobecność Jakuba (do potwierdzenia):** limit 7 kryteriów; ocena liczona na surowym wyniku modelu (przed walidacją), by mierzyć rozumienie rozmowy, a nie poprawki aplikacji; wynik „wzorcowy” to nagrania symulacji, a fixture transkryptu 07 to rekonstrukcja z tekstu analizy, nie surowy wynik Gemini; progi akceptowalnej oceny nie są jeszcze ustalone.
- **Rozszerzenie — pakiet A (2026-12-20, `docs/plan/jakosc-zrodel-pakiet-a.md`):** po drugiej ocenie eksperckiej (transkrypt 09, 8,5/10) Jakub wybrał zmiany bez migracji i bez dodatkowych zapytań do modelu: (1) kontekst ekstrakcji pokazuje skrót treści elementów biblioteki (200 znaków); (2) pole `existing_hint` — nowy element, choć rozmowa mówi o istniejącym wymaganiu spoza kontekstu, dostaje ostrzeżenie dla analityka; (3) podział storki według celu, nie liczby kryteriów (ostrzeżenie „sprawdź, czy ma jeden cel”), a odłożona decyzja o podziale staje się pytaniem; (4) zasady skilla: automatyczne notatki doklejone do transkryptu nie są źródłem decyzji, każda sprawa otwarta to osobne pytanie, `story_ref` tylko dla pytań o treść storki, warunek „jeśli dostępna” także w treści elementu, audyt klasyfikowany jak istniejące wymagania audytowe projektu; (5) skrypt wskazuje „możliwe pominięte sprawy otwarte” (fragmenty ze znacznikiem sprawy otwartej, których nie cytuje żadna propozycja ani przebieg ustaleń); (6) zestaw testowy 09 z fałszywą notatką końcową, a ocena zna warunki `bez` i `pole`. Trzy osobne wywołania modelu (ekstrakcja → walidacja → decyzja backlogowa) i propozycja „powiąż z istniejącym” odłożone (backlog 126–127).
- **Alternatywy:** jedna wspólna miara „pewność” (odrzucone — model pewnie odczytuje także propozycje, które nie są decyzjami); ocena przez drugi model (odrzucone — sprzeczne z ADR-15 i kosztowne); mierzenie liczby storek (odrzucone — zachęca do nadprodukcji).
- **Konsekwencje:** ➕ analityk widzi, co ustalono, a co tylko padło; niepotwierdzone wartości nie stają się regułami; jakość da się porównywać między modelami i wersjami skilla; ➖ więcej pól w wyniku modelu (słabszy model częściej je psuje — wtedy odrzuca je walidator); wzorce w plikach oczekiwań są kruche przy innych sformułowaniach, a zestaw obejmuje tylko dwa transkrypty.

### ADR-25: Asystent AI w edytorze: propozycje do szkicu, pamięć wyników i dzienny limit zapytań
- **Status:** Przyjęta w iteracji 10 (2026-12-16) według rekomendacji z planu (`docs/plan/iteracja-10-zakres.md`, decyzje Z10-1…Z10-10), pod nieobecność Jakuba; **Jakub zaakceptował wszystkie założenia Z10-1…Z10-10 i tę decyzję 2026-12-20**. Numer: plan nazywał tę decyzję ADR-24, ale ADR-24 (jakość ekstrakcji, status ustalenia) powstał w PR 31; ta iteracja używa wspólnego słownika statusu ustalenia z tego PR. Zrealizowana w iteracji 10: `services/story_ai.py`, `api/routes/story_ai.py`, `ai/providers/simulated_story.py`, skill `ba-story-assist`, panel `StoryAi.tsx`.
- **Kontekst:** w kreatorze storki (ADR-23) skrypt nie wystarcza tam, gdzie potrzebny jest język lub ocena (scenariusze negatywne, redakcja z notatki). Demo działa na darmowym planie Gemini (ADR-19) z niskim dziennym limitem zapytań, dzielonym z ekstrakcją ze źródeł, więc każde zapytanie musi być świadomym wyborem analityka.
- **Decyzja:** (1) trzy akcje, każda jedno kliknięcie i najwyżej jedno zapytanie: **oceń storkę** (`ba-story-quality`, jedna storka), **uzupełnij kryteria** i **zredaguj ze szkicu** (nowy skill `ba-story-assist`, tryby `criteria` i `draft`); (2) **ocenę 0–100 liczy skrypt** z kodów Q według wag skilla: skrypt sprawdza Q01, Q02, Q03, Q05, Q06 i Q10, model tylko Q04, Q07, Q08, Q09, Q11 i Q12 (A-01 = 62, jak w przykładowym wyniku); (3) wyniki to **propozycje do szkicu** (`proposals.kind = draft_change`, poza skrzynką): przyjęcie, poprawka lub odrzucenie zmienia szkic w przeglądarce, a nowa wersja powstaje przy „Zapisz” przez `update_artifact`, z opisem „zmiana z pomocą AI (n z m propozycji przyjętych)” i `artifact_versions.ai_operation_id`; (4) kryteria mają **status ustalenia** (potwierdzone / założenie / otwarte, wspólny słownik z ADR-24) i źródła, pewność osobno; bez źródła to założenie; (5) **bramka skryptowa** przed modelem (pusta storka → 422; ocena bez kryteriów → wynik skryptu), **pamięć wyników** (odcisk wejścia w `ai_operations.input_hash`, „Uruchom ponownie” wymusza zapytanie) i **dzienny limit** `AWB_AI_DAILY_REQUEST_LIMIT` (puste = bez limitu) liczony z `ai_operations.requests` od 9:00 czasu polskiego (`AWB_AI_DAILY_RESET_HOUR`), z odpowiedzią 429 po polsku i licznikiem w interfejsie; (6) na darmowym planie najwyżej jedno ponowienie przy 503; (7) maskowanie jak przy źródłach (ADR-22) i „Jak widzi model” bez zapytania; (8) akcje wymagają roli analityka; (9) jeden model z konfiguracji, bez routingu (iteracja 11).
- **Alternatywy:** propozycje w skrzynce (odrzucone — kontekst edycji ginie, a przyjęcie od razu tworzyłoby wersje, kłócąc się ze szkicem); ocena liczona przez model (odrzucone — wynik niepowtarzalny); jedno zapytanie „oceń i uzupełnij” (odrzucone — dłuższy, mniej stabilny wynik); brak limitu w aplikacji (odrzucone — pierwszym sygnałem byłby błąd 429 od dostawcy).
- **Konsekwencje:** ➕ analityk zachowuje kontrolę nad treścią, ocena jest powtarzalna, ponowne kliknięcie nic nie kosztuje, limit widać przed błędem dostawcy; ➖ licznik dotyczy całej instalacji (nie użytkownika), a limit w aplikacji jest przybliżeniem limitu dostawcy (liczy się na projekt Google i model — wartość do sprawdzenia w AI Studio); jakość propozycji zależy od modelu. Zakres obejmuje też obszary do potwierdzenia z Compliance/Prawnym: kryteria dotyczące przepisów są oznaczane jako „otwarte”, nie przesądzamy ich treści.


### ADR-26: Routing modeli według rodzaju operacji, limity per model i zapasowy dostawca za zgodą analityka
- **Status:** Przyjęta w iteracji 11 (2026-12-20). Zakres i założenia Z11-1…Z11-7 (`docs/plan/iteracja-11-zakres.md`) **Jakub zaakceptował 2026-12-20** według rekomendacji. Zrealizowana: `ai/routing.py`, `services/ai_usage.py`, kolumny `ai_operations.tier` i `ai_operations.provider_slot`, panel `pages/AiUsage.tsx`, skrypt `python -m app.ai.compare`.
- **Kontekst:** na demo każda operacja AI szła do jednego modelu (`AWB_AI_MODEL`), a darmowe plany liczą dzienny limit osobno dla każdego modelu (Gemini Flash ok. 20 zapytań, Flash-Lite ok. 500 — do sprawdzenia w AI Studio). Po wyczerpaniu limitu demo stawało do 9:00. Lider zespołu nie widział, ile AI kosztuje i czy propozycje się przydają (M9). Bank może wymagać innego dostawcy (np. endpoint w UE).
- **Decyzja:** (1) **rodzaj operacji → poziom → model**: domyślnie ekstrakcja — duży, ocena storki i kryteria — średni, szkic — mały (`DEFAULT_TIER_OF`, nadpisanie `AWB_AI_TIER_OF`); model poziomu z `AWB_AI_MODEL_SMALL/MEDIUM/LARGE`, a gdy pusty — z `AWB_AI_MODEL` (model poziomu ma pierwszeństwo); poziom i dostawca zapisują się przy operacji; (2) **limit per model** `AWB_AI_DAILY_REQUEST_LIMITS` (JSON) — wyczerpany limit blokuje tylko ten model, a `AWB_AI_DAILY_REQUEST_LIMIT` zostaje górną granicą zapytań do głównego dostawcy; (3) **zapasowy dostawca** `AWB_AI_SECONDARY_*` to drugi zestaw ustawień dla tego samego adaptera; używa się go **tylko po zgodzie analityka** (Z11-1): po wyczerpaniu limitu interfejs proponuje „Użyj zapasowego dostawcy” z ostrzeżeniem, że dane trafią do innej firmy, a żądanie niesie `provider_slot: "secondary"`; nic nie przełącza się po cichu; (4) **panel „Zużycie AI”** (lider zespołu projektu i administrator, Z11-4) liczy skrypt z `ai_operations` i `proposals`, bez nowych tabel: dziś per model, routing, okres 7/30/90 dni, akceptacja propozycji osobno ze źródeł i z edytora, koszt faktyczny i szacunek „gdyby był płatny” z cen w konfiguracji (`AWB_AI_EXTRA_PRICES`), koszt na artefakt z pomocą AI, 10 najdroższych operacji; administrator spoza przestrzeni widzi liczby bez tytułów źródeł i kluczy storek (ADR-16); (5) **test kontraktu** adaptera na wzorcowych odpowiedziach Gemini, Mistral i OpenAI (bez sieci w CI); (6) **porównanie modeli** `python -m app.ai.compare` na zestawie referencyjnym (ekstrakcja z ADR-24 i ocena storek A-01…C-02) uruchamiane ręcznie, raport w `docs/pomiary/` (Z11-5).
- **Alternatywy:** automatyczne przełączanie na zapasowego dostawcę (odrzucone — dane trafiałyby do innej firmy bez wiedzy analityka); jeden model dla wszystkiego (odrzucone — limit 20 zapytań kończy się w trakcie demo); porównanie w CI (odrzucone — koszt, limity i niestabilność); budżet USD zespołu (później — demo jest darmowe).
- **Konsekwencje:** ➕ model wybiera konfiguracja, nie kod; szkic idzie do tańszego modelu z większym limitem; demo nie staje po wyczerpaniu limitu; lider widzi koszt i przydatność AI; ➖ limity w aplikacji są przybliżeniem limitów dostawcy (mogą się zmienić bez zapowiedzi); zapasowy dostawca na darmowym planie też może trenować na danych — zasada „tylko dane fikcyjne” (ADR-19) obowiązuje bez zmian; ceny w konfiguracji trzeba utrzymywać ręcznie. Ustawienia w Renderze (klucz Mistral, limity) dodaje Jakub — `render.yaml` bez zmian.

### ADR-27: Sprinty jako byt projektu, termin gotowości storki i pulpit lidera liczony skryptem
- **Status:** Przyjęta 2026-12-20, zrealizowana w iteracji 12 (0.13.0; PR 44: model i API, PR 46: ekrany). Zakres i założenia Z12-1…Z12-11 (`docs/plan/iteracja-12-sprinty-kpi.md`) Jakub zaakceptował 2026-12-20, Z12-2 w swojej wersji (zamknięcie sprintu zatwierdza lider). W kodzie: tabela `sprints`, kolumny `artifacts.sprint_id` i `artifacts.due_date`, ustawienia planowania w `projects`, `services/planning.py`, `services/dashboard.py`, router `planning`.
- **Kontekst:** sprint był liczbą w treści storki (`attributes.sprint`): przesunięcie do innego sprintu tworzyło nową wersję treści i oznaczało zależne storki jako „Do aktualizacji”, a sprint nie miał dat. Bez dat nie było terminów, a bez terminów lider nie miał czego pilnować (uwagi 2 i 3 z przeglądu 0.12.0).
- **Decyzja:** (1) tabela `sprints` per projekt (numer, nazwa, daty, cel), sprinty projektu nie zachodzą na siebie; stany „planowany” / „trwa” wynikają z dat, po dacie końca sprint jest „do zamknięcia” (wszystko gotowe) albo **„przeterminowany”** (są niegotowe storki), a **zamknięcie zatwierdza lider zespołu projektu** z decyzją o niegotowych storkach (następny sprint albo bez sprintu); ponowne otwarcie — lider, z wpisem audytu; (2) `artifacts.sprint_id` i `artifacts.due_date` to **pola planowania bez nowej wersji** (rozszerzenie listy w niezmienniku 1), zmiana zapisuje `artifact.planning_changed`; (3) termin gotowości = start sprintu minus bufor w dniach roboczych (pon–pt, bez świąt), chyba że wpisano termin ręczny; termin nie jest zapisywany, więc zmiana dat sprintu od razu przelicza terminy; (4) pulpit lidera liczy skrypt z bazy i dziennika audytu (ADR-15), bez AI i bez migawek; zakres: lider zespołu — całość, lider procesu — storki swojego procesu (ADR-28), analityk — „Moje terminy”, administrator bez członkostwa nie widzi pulpitu (ADR-16); (5) sprint w Jirze pozostaje podglądem do iteracji integracji (`sprints.external_id` przygotowane, Z12-10).
- **Alternatywy:** sprinty per proces (odrzucone, Z12-1 — dwa kalendarze w jednym zespole); stan sprintu wyłącznie z dat, bez zamykania (odrzucone przez Jakuba, Z12-2); migracja zgadująca daty (odrzucone, Z12-3 — fałszywe terminy); wycena pracochłonności S/M/L (backlog, Z12-6); ranking analityków (odrzucony, Z12-7).
- **Konsekwencje:** ➕ przesunięcie storki nie zaśmieca historii treści i nie wywołuje „Do aktualizacji”; terminy przeliczają się po zmianie dat; lider widzi terminy, obłożenie, wąskie gardła i zależności w złej kolejności w jednym miejscu; ➖ stare wersje zachowują liczbę sprintu w atrybutach (historia), sprinty z migracji nie mają dat, dopóki lider ich nie uzupełni; dni robocze bez kalendarza świąt (zmienione przez ADR-38).

### ADR-28: Uprawnienia lidera procesu tylko w jego procesie (zmienia ADR-17 i ADR-18)
- **Status:** Przyjęta 2026-12-20 (uwaga 11 z przeglądu 0.12.0; Jakub wybrał wariant „lider procesu bez roli lidera zespołu”). Numer 27 zarezerwował równoległy plan iteracji 12 (sprinty).
- **Kontekst:** wskazanie lidera procesu podnosiło jego rolę w zespole projektu do lidera zespołu (ADR-17, pkt 2; ADR-18), a rola ta obejmuje całą przestrzeń. W efekcie dwóch liderów różnych procesów miało wzajemnie uprawnienia lidera w swoich procesach (skład zespołu, szablony, wskazywanie liderów, „Zużycie AI”, wszystkie propozycje do biblioteki). Konsekwencję tę ADR-17 odnotował jako minus.
- **Decyzja:** (1) wskazanie lidera procesu **nie zmienia roli na lidera zespołu**; wymaga co najmniej roli **analityka** w zespole projektu — kontrybutor lub czytelnik jest podnoszony do analityka (wpis audytu „kontrybutor → analityk”), lider zespołu zostaje liderem; (2) dopóki osoba prowadzi proces, nie można jej usunąć z zespołu ani obniżyć roli **poniżej analityka** (wcześniej: poniżej lidera); (3) uprawnienia lidera procesu dotyczą tylko jego procesu: zmiana kroków (`require_process_editor`, bez zmian) i podgląd kandydatów do biblioteki ze storek w krokach jego procesu (oprócz własnych storek); (4) skład zespołu, szablony storek, wskazywanie liderów procesów i panel „Zużycie AI” zostają przy liderze zespołu i administratorze; (5) dane istniejące: osoby awansowane wcześniej automatycznie zachowują rolę lidera zespołu — lider zespołu może ją teraz obniżyć do analityka bez zmiany lidera procesu.
- **Alternatywy:** osobne role w każdym procesie (członkostwo per proces) — odrzucone na teraz: zmiana modelu i wszystkich sprawdzeń uprawnień (storka bez kroku nie ma procesu), osobna iteracja; pozostawienie stanu z ADR-17 z wyjaśnieniem w interfejsie — odrzucone przez Jakuba.
- **Konsekwencje:** ➕ lider procesu nie konfiguruje cudzych procesów ani zespołu; rola lidera zespołu znów oznacza jedną osobę odpowiedzialną za zespół; bez migracji bazy; ➖ zatwierdzanie i edycja storek nadal wynikają z roli w przestrzeni (analityk edytuje storki wszystkich procesów projektu) — ograniczenie per proces wymagałoby wariantu „role w procesie”.
### ADR-29: Zamrożenie zakresu przed oddaniem i nawigacja w trzech grupach
- **Status:** Przyjęta w iteracji 13 (2026-12-20). Decyzja Jakuba: „mamy powoli kombajn, trzeba dopracować mocno to, co już mamy”, z doprecyzowaniem, że zaplanowany rozwój (integracje, adaptery, skille, MCP) zostaje. Układ paska zaakceptował Jakub na makiecie (wersja 3, 10 pozycji, Integracje na pasku, Zużycie AI w grupie AI, Biblioteka w grupie Projekt).
- **Kontekst:** po iteracji 12 pasek miał 12 zakładek bez podziału, te same transkrypty były w dwóch miejscach, a część widoków (Szablony, Mapa, Sprinty) zachowywała się inaczej niż reszta.
- **Decyzja:** (1) **zamrożony jest zakres, nie plan** — nowe pomysły spoza planu trafiają do backlogu „po oddaniu”, a każda kolejna iteracja kończy się krótkim przeglądem spójności (nawigacja, nazwy, przewodnik); (2) pasek zakładek w trzech grupach: **Praca** (Proces, Pytania, Do aktualizacji, Integracje), **AI** (Źródła i propozycje, Zużycie AI — tylko lider), **Projekt** (Biblioteka, Pulpit, Zespół, Historia); (3) widoki w obrębie zakładki są przełącznikami, nie osobnymi zakładkami: Źródła | Propozycje, Biblioteka: Lista | Mapa powiązań, Zespół: Skład i role | Sprinty | Szablony storek; dawne adresy (`/szablony`, `/przeglad`) przekierowują; (4) jedna droga dla transkryptów: Źródła → „Z Teams (symulacja)”, a zakładka Teams w Integracjach odsyła do Źródeł; (5) rzadkie przejścia storki (wstrzymaj, anuluj) w menu „Więcej”, panel storki ma 4 zakładki.
- **Alternatywy:** menu „Więcej” na pasku (odrzucone — Integracje to praca operacyjna, a po przeniesieniu Zużycia AI zostałaby w nim sama Historia); zostawienie 12 zakładek (odrzucone — nie widać, co jest pracą, a co ustawieniami); filtrowanie statusów tylko chipami zamiast kafli (D-07, odrzucone — kafle z podświetleniem to świadoma uwaga 102 z przeglądu 0.11.0).
- **Konsekwencje:** ➕ mniej pozycji do wyboru, jedna droga do każdej funkcji, jasny stan modułów; ➖ zmiana nazw zakładek (Pytania, Źródła i propozycje) wymagała poprawek testów e2e i przewodnika; bez migracji bazy i zmian API.


### ADR-30: Integracje przez skrzynkę propozycji i kolejkę wysyłki (outbox)
- **Status:** Przyjęta (iteracja 14). Zakres przyjął Jakub 2026-12-20 (Z14-1…Z14-13, plan: `docs/plan/iteracja-14-integracje.md`; Z14-8 w wariancie „tylko źródło”). Numer 30 sprawdzony na `main` (ostatni: ADR-29), otwartych PR z ADR brak.
- **Kontekst:** po ADR-21 integracja z Jirą i Confluence działała synchronicznie, w jednej transakcji żądania: „Importuj do AWB” i „Przyjmij zmiany z Jiry” zmieniały model z pominięciem skrzynki propozycji (ADR-02), a awaria systemu zewnętrznego od razu kończyła się błędem bez ponawiania. Publikacja do Confluence była ustawiona na sztywno (uwaga 122).
- **Decyzja:** (1) **wszystko, co przychodzi z systemu zewnętrznego, trafia do skrzynki propozycji** (nowe storki z Jiry, zmiany w systemie, konflikty) — propozycja ma `origin = integration` i **nie ma operacji AI** (`operation_id` puste, „Zużycie AI” liczy tylko AI); konflikt to propozycja aktualizacji z trzema decyzjami: przyjmij wersję z systemu, „Zostaw wersję AWB i wyślij”, „popraw i akceptuj”; odrzucona wersja nie wraca, dopóki system jej nie zmieni; zmiany sprawdza analityk przyciskiem, bez odpytywania w tle i webhooków; (2) **wysyłka do systemu zewnętrznego idzie przez kolejkę** (`integration_outbox`): jedno otwarte zadanie na przedmiot, treść budowana w chwili wysyłki, wątek roboczy z ADR-20, ponawianie po 1, 5, 15 i 60 minutach, po 5 próbach „błąd — ponów ręcznie”; dotyczy też symulacji; (3) **publikacja w Confluence wybiera, co i gdzie**: rejestr pytań, specyfikacja procesu, zestawienie storek, zestawienie elementów biblioteki; miejsce = przestrzeń + strona nadrzędna, domyślne ustawia lider zespołu w ustawieniach integracji projektu, ten sam zestaw to ta sama strona; (4) **strona Confluence jest tylko źródłem** — „Źródła → z Confluence” tworzy źródło typu „dokument” i dalej obowiązuje zwykła ekstrakcja, maskowanie i propozycje; import strony wprost do biblioteki znika; (5) Teams pozostaje symulacją.
- **Alternatywy:** propozycje z integracji jako udawana operacja AI z zerowymi tokenami (odrzucone — fałszuje zużycie AI i współczynnik akceptacji); odpytywanie systemów w tle i webhooki (odrzucone — koszt, nieprzewidywalność, darmowy hosting usypia usługę); wysyłka synchroniczna jak dotąd (odrzucone — brak ponawiania, wycofanie transakcji AWB cofa „zapis w systemie”).
- **Konsekwencje:** ➕ jedno miejsce decyzji o treści z zewnątrz, pełne pochodzenie wersji (`origin` import, `proposal_id`), awarie systemu nie gubią pracy analityka, ta sama ścieżka dla symulacji i prawdziwych adapterów (iteracja 15); ➖ wysyłka nie jest natychmiastowa (wątek roboczy, kilka sekund), nowa tabela i migracja (`proposals.origin`, `operation_id` opcjonalne, `integration_outbox`), dotychczasowe synchroniczne endpointy są oznaczone jako przestarzałe do usunięcia w PR 2; ⚠ zakres treści przesyłanej do zewnętrznych systemów — obszar do potwierdzenia z Compliance/Prawnym przy prawdziwych adapterach.

### ADR-31: Prawdziwe adaptery Atlassian Cloud — tryb per projekt, sekrety w środowisku
- **Status:** Przyjęta (iteracja 15). Zakres przyjął Jakub 2026-12-21 (Z15-1…Z15-11, plan: `docs/plan/iteracja-15-atlassian.md`). Numer 31 sprawdzony na `main` (ostatni: ADR-30), otwarty PR 59 (backend iteracji 15) nie dodaje ADR. Uzupełnia ADR-21 i ADR-30, niczego w nich nie zmienia.
- **Kontekst:** po iteracji 14 cały przepływ (skrzynka propozycji, konflikty, kolejka wysyłki) działa na symulacji. Zostało podłączenie prawdziwej Jiry i Confluence — bez zmian w serwisach i na ekranach decyzji, i tak, żeby demo z danymi przykładowymi (KRED) dalej działało na symulacji z awarią na żądanie.
- **Decyzja:** (1) **Jira i Confluence Cloud przez REST** (`backend/app/integrations/atlassian/`: klient HTTP, adaptery, konwersja ADF i `storage`) z tokenem API konta technicznego; **jedno połączenie na instalację** — adres witryny, e-mail i token w zmiennych środowiska serwera (`AWB_ATLASSIAN_BASE_URL`, `AWB_ATLASSIAN_EMAIL`, `AWB_ATLASSIAN_API_TOKEN`), nigdy w bazie, logach ani komunikatach; adres tylko `https://*.atlassian.net`; (2) **tryb integracji wybierany per projekt**: `AWB_INTEGRATIONS_MODE` = `mock` (domyślnie), `off` albo `live`; `live` samo niczego nie przełącza — pozwala administratorowi systemu przełączyć wybrany projekt na Atlassian Cloud (`integration_settings.mode`, wpis audytu `integration.mode_changed`); przełączenie jest możliwe tylko dla projektu bez powiązań, otwartych zadań kolejki i czekających propozycji z integracji (inaczej 409 z wyjaśnieniem); nieznana wartość zmiennej nie wywraca startu — ostrzeżenie w logu i symulacja; Teams zawsze symulacja; (3) **rewizja zgłoszenia w Jirze liczona skryptem** (liczba wpisów historii zmian + 1), o zmianie treści decyduje odcisk treści; status, sprint i osoba w Jirze tylko do odczytu (ADR-13); (4) **opis w formacie ADF** konwertowany skryptem w obie strony, kryteria akceptacji jako sekcja „Kryteria akceptacji” w opisie (opcjonalnie własne pole `AWB_JIRA_AC_FIELD`); klucz projektu w Jirze (`jira_project_key`) jest osobnym ustawieniem projektu i nie zmienia się, dopóki istnieją powiązania; strony Confluence tylko z przestrzeni projektu (token widzi całą witrynę, użytkownik projektu nie); (5) **„Sprawdź połączenie”** (administrator i lider zespołu) — lista kontrolna po polsku; błędy systemu mapowane na komunikaty po polsku (401 — wygasły token, bez ponawiania; 429 i 5xx — ponawianie z uwzględnieniem `Retry-After`); (6) **CI nigdy nie łączy się z Atlassian** — testy kontraktu na nagranych odpowiedziach (`httpx.MockTransport`).
- **Alternatywy:** przełącznik globalny (odrzucone — demo traci symulację, a dane przykładowe wskazywałyby na nieistniejące zgłoszenia); sekrety per projekt w bazie (odrzucone — szyfrowanie, rotacja i audyt to osobny temat; po oddaniu); OAuth 2.0, webhooki i odpytywanie w tle (odrzucone — jedna witryna demo, koszt, usypianie darmowego hostingu); API Jiry v2 z opisem w składni wiki (odrzucone — v3 jest rozwijana, konwersja ADF jest deterministyczna).
- **Konsekwencje:** ➕ te same ekrany i ta sama skrzynka na symulacji i prawdziwej Jirze, projekt demo zostaje na symulacji, bez migracji bazy; ➖ zgodność z prawdziwą witryną sprawdza dopiero „Sprawdź połączenie” i przegląd na Renderze (nagrania odpowiedzi pochodzą z dokumentacji Atlassian); klasyczny token ma uprawnienia całego konta, więc potrzebne jest osobne konto demo; ⚠ zakres treści przesyłanej do zewnętrznych systemów oraz przechowywanie tokenu — obszar do potwierdzenia z Compliance/Prawnym przy wdrożeniu produkcyjnym.

### ADR-32: Dostęp do treści per projekt, katalog użytkowników u administratora, zakres elementów biblioteki (zmienia ADR-18)
- **Status:** Przyjęta 2026-12-21 (iteracja 16; uwagi Jakuba z testu projektu HIPO na Renderze, założenia Z16-1…Z16-11 przyjęte wg rekomendacji, plan: `docs/plan/iteracja-16-uprawnienia.md`). Numer 32 sprawdzony na `main` (ostatni: ADR-31) i w otwartych PR (62 — zamknięcie 0.16.0, 63 — plan; żaden nie dodaje ADR).
- **Kontekst:** według ADR-18 członek zespołu dowolnego projektu dostawał dostęp do całej przestrzeni — osoba z zespołu HIPO widziała projekt KRED, jego procesy i storki. Konta powstawały same (wybór „Osoba spoza listy” w zespole, logowanie nowym adresem), bez możliwości usunięcia. W panelu pojęcia wspólnego dało się usunąć powiązanie storki z cudzego projektu, a zakresu elementu (projekt ↔ przestrzeń) nie dało się zmienić.
- **Decyzja:** (1) **dostęp do treści per projekt**: projekt i jego treść (procesy, storki, elementy biblioteki projektu, pytania, źródła, propozycje, sprinty, integracje, pulpit, historia) widzą członkowie **zespołu projektu**, a rola w projekcie = rola w jego zespole (`require_role(…, project_id)`, `services/access.py`); `memberships` zostaje pochodną od zespołów i daje dostęp do **elementów wspólnych przestrzeni** (najwyższa rola); osoba spoza zespołu projektu dostaje 404; (2) **powiązania z elementami niedostępnych projektów** są widoczne z identyfikatorem, ale bez tytułu (typ, klucz elementu, klucz projektu, `restricted`; identyfikator pokazany wyszarzony od 0.17.2) — w liście powiązań, mapie i wpływie zmiany; (3) **powiązanie należy do elementu, który zależy** (źródła) — usuwa je analityk projektu źródła; (4) **zakres elementu biblioteki** zmienia lider zespołu (`POST /artifacts/{id}/scope`, bez nowej wersji, wpis `artifact.scope_changed`): udostępnia lider projektu, do którego element należy; zawęża lider projektu docelowego, tylko gdy z elementu nie korzystają elementy innych projektów; (5) **katalog użytkowników prowadzi administrator** (Ustawienia → Użytkownicy): dodaje, zmienia, dezaktywuje (znika z list i zespołów, nie loguje się, historia zostaje) i usuwa konta bez śladów pracy; zespół wybiera osoby tylko z katalogu, a logowanie nieznanym adresem nie zakłada konta (wyjątek: domyślny użytkownik trybu dev i `AWB_ADMIN_EMAILS`); (6) dziennik audytu nie ma kolumny projektu — historia przestrzeni ukrywa wpisy o niedostępnych projektach po encji wpisu albo `data.project_id`.
- **Alternatywy:** przeniesienie HIPO do osobnej przestrzeni (odrzucone — znika wspólna biblioteka pojęć, sens przestrzeni); ukrycie powiązań z niedostępnymi projektami (odrzucone — analityk nie wiedziałby, że zmiana pojęcia oznaczy cudze storki „Do aktualizacji”); fizyczne usuwanie wszystkich kont (niemożliwe przy dzienniku tylko do dopisywania); osobne role w procesie (nadal poza zakresem, zob. ADR-28).
- **Konsekwencje:** ➕ osoba widzi tylko projekty swoich zespołów, ta sama osoba może mieć różne role w różnych projektach, bez migracji bazy (wystarczą `team_members` i `projects.team_id`), jedna lista użytkowników; ➖ projekt bez zespołu widzi tylko administrator (struktura), edycję treści elementu wspólnego nadal ma analityk dowolnego projektu przestrzeni, filtr historii jest wyliczany przy odczycie (bez kolumny projektu w dzienniku).

### ADR-33: Operacje AI w przepływie pracy analityka (uzupełnia ADR-25 i ADR-26)
- **Status:** Przyjęta 2026-12-21 (iteracja 17; zakres Z17-1…Z17-11 przyjęty przez Jakuba wg rekomendacji, plan: `docs/plan/iteracja-17-skille-ai.md`). Numer 33 sprawdzony na `main` (ostatni: ADR-32) i w otwartych PR (69 — akceptacja planu, 70 — poprawki z testu HIPO; żaden nie dodaje ADR). Niczego w ADR-25 i ADR-26 nie zmienia.
- **Kontekst:** po iteracji 16 AI działa w dwóch miejscach: ekstrakcja ze źródeł i asystent w edytorze storki (ocena, kryteria, szkic). Skille projektowe (luki w pytaniach, scenariusze testowe, obszary Compliance) istniały tylko jako pliki do uruchomienia poza aplikacją, a w miejscach, w których analityk podejmuje decyzję (baner „Do aktualizacji”, propozycje z Jiry bez kroku, kandydaci do biblioteki), AI nie pomagało wcale. Brakowało też miary jakości skilli innych niż ekstrakcja (uwaga 92).
- **Decyzja:** (1) **wynik zawsze trafia do istniejącego miejsca decyzji** — nowe akcje nie mają własnych ekranów wyników: „Dostosuj do zmiany” daje propozycje do szkicu (`draft_change`, decyzja w edytorze), pytania do storki — propozycje pytań w skrzynce (`new_question`), a scenariusze testowe — raport przy storce; „Zaproponuj kroki” zapisuje podpowiedź w propozycji z integracji (`payload.step_suggestion`), decyzję podejmuje analityk przy przyjęciu; „Zaproponuj treść” wypełnia formularz nowego elementu biblioteki; nic nie zmienia treści modelu wymagań bez decyzji człowieka (zapisywane są tylko podpowiedzi i propozycje); (2) **skrypt przed modelem** (ADR-15): bramka po polsku przed kolejką (brak zmiany w powiązanych elementach, brak kryteriów, pusta storka), kroki najpierw dopasowuje skrypt (słowa nazwy kroku i storek w kroku; jednoznaczny najlepszy wynik), a model dostaje **jedną paczkę** pozostałych propozycji (najwyżej 30); wynik modelu zawsze sprawdza skrypt (odwołania muszą istnieć, duplikaty i sformułowania przesądzające przepisy odpadają, adresaci tylko ze słownika, najwyżej 5 pytań); (3) **pięć nowych rodzajów operacji** (`story_rule_update`, `story_questions`, `story_test_scenarios`, `step_suggest`, `library_draft`) z poziomem modelu według Z17-4: średni dla zmiany po regule i pytań, mały dla scenariuszy, kroków i treści biblioteki — ten sam routing, limity dzienne, pamięć wyników po odcisku wejścia i maskowanie co w ADR-25/26; (4) **tryby istniejących skilli zamiast nowych promptów w kodzie**: pytania to tryb skilla `ba-gap-discovery` (luki albo obszary Compliance/Prawny), nowe skille `ba-story-update`, `ba-test-scenarios`, `ba-step-suggest`, `ba-library-draft` mają ścisłe schematy JSON; (5) **scenariusze testowe nie są wersją storki** — to raport (Markdown) z odwołaniami do kryteriów akceptacji, który analityk może skopiować; nie zmienia storki ani jej wersji; (6) **ocena skilli skryptem bez modelu** (`app/ai/evaluate_skills.py`, zestawy w `examples/kredyt-gotowkowy/ocena-skilli/`): pokrycie wymaganych spraw, oceny storek w tolerancji, typy niespójności, zakazane sformułowania; wynik wzorcowy pilnuje test w CI.
- **Alternatywy:** osobny ekran „Raporty AI” z wynikami skilli (odrzucone — kolejne miejsce bez decyzji, „kombajn”, ADR-29); jedno zapytanie na każdą propozycję z Jiry (odrzucone — limit darmowego planu); scenariusze jako osobny artefakt z wersjami (odrzucone — nowy typ w modelu danych przed oddaniem); ocena skilli przez drugi model (odrzucone — koszt i brak powtarzalności).
- **Konsekwencje:** ➕ AI pomaga tam, gdzie analityk i tak decyduje, bez nowych tabel (jedna migracja: wartości `ai_operation_kind`), działa na symulacji w demo i CI; ➖ jakość podpowiedzi na prawdziwym modelu sprawdza dopiero test na Renderze, progi oceny skilli do ustalenia po pierwszych pomiarach (uwaga 82); ⚠ pytania o obszary Compliance/Prawny są pytaniami do potwierdzenia — skrypt odrzuca odpowiedzi przesądzające treść przepisów.

### ADR-34: Jeden przełącznik symulacji na projekt — integracje i AI razem (zmienia ADR-19 i ADR-31)
- **Status:** Przyjęta 2026-12-22 (poprawka 0.19.1; decyzja Jakuba: „Tak, jeden przełącznik na projekt”). Numer 34 sprawdzony na `main` i w otwartych PR (ostatni: ADR-33).
- **Kontekst:** tryb integracji jest ustawiany per projekt (ADR-31: symulacja albo Atlassian Cloud), a dostawca AI był globalny (`AWB_AI_PROVIDER`, ADR-19). Przy prawdziwym Gemini na serwerze projekt KRED „w symulacji” wołał prawdziwy model i zużywał jego dzienny limit — mylące dla osoby klikającej. Decyzja Z18-3 (zmieniona): HIPO działa na prawdziwych systemach, KRED zostaje symulacją.
- **Decyzja:** (1) **jeden przełącznik** — projekt, którego integracje działają w symulacji (`registry.effective_mode == "mock"`), ma też AI w symulacji (`routing.for_project`): estymacja, kolejka, wykonanie i koszt używają adaptera symulacji, bez limitów prawdziwego dostawcy; (2) projekt na Atlassian Cloud używa dostawcy z ustawień serwera; serwer bez integracji (`off`) to nie symulacja — AI idzie do dostawcy z ustawień; (3) licznik „AI dziś” liczy osobno: dla projektu w symulacji — operacje symulacji, dla prawdziwego dostawcy — tylko jego zapytania (`GET /ai/usage/today?project_id=…`); (4) **znacznik w interfejsie**: projekt w symulacji ma w nagłówku pasek „Tryb symulacji” (Jira, Confluence, Teams i AI bez prawdziwych systemów) i dopisek „(symulacja)” na liście projektów (`ProjectOut.simulation`); okno przełączania trybu mówi, że zmienia się też AI.
- **Alternatywy:** osobny przełącznik AI per projekt (odrzucone — dwa przełączniki to więcej kombinacji do wyjaśnienia, a pytanie Jakuba dotyczyło właśnie spójności); opis w dokumentacji bez zmiany kodu (odrzucone — mylące w demo, KRED zużywałby limit Gemini potrzebny na HIPO).
- **Konsekwencje:** ➕ jasny podział: KRED = symulacja w całości, HIPO = prawdziwe Gemini, Jira i Confluence; zabawa na KRED nie zużywa limitu darmowego planu; ➖ bez migracji, ale wynik operacji zależy od trybu projektu w chwili kolejkowania (zmiana trybu nie zmienia operacji już w kolejce); w e2e i CI wszystkie projekty są w symulacji, więc obrazy przewodnika pokazują znacznik.

### ADR-35: Trwałe usuwanie przestrzeni, projektów i procesów przez administratora (zmienia ADR-17 i ADR-18)
- **Status:** Przyjęta 2026-12-23 (decyzja Jakuba: „na odpowiedzialność administratora powinniśmy móc po prostu usuwać dane przestrzenie/projekty/procesy”). Numer 35 sprawdzony na `main` (ostatni: ADR-34) i w otwartych PR. Szczegóły zakresu (punkty 2–7) zaproponowane przy realizacji, do potwierdzenia w przeglądzie PR.
- **Kontekst:** ADR-18 (pkt 7) dopuszczał tylko wycofywanie, bo dziennik audytu jest tylko do dopisywania. Próbne przestrzenie i projekty zostawały więc w bazie na zawsze. Technicznie usunięcie przestrzeni blokował klucz obcy dziennika (`ON DELETE SET NULL` to zmiana wpisu), a dane startowe (`AWB_SEED_ON_START`) odtworzyłyby usunięty projekt HIPO albo całą przestrzeń po restarcie.
- **Decyzja:** (1) **administrator systemu może trwale usunąć** przestrzeń, projekt i proces, także niewycofane; wycofanie zostaje odwracalną opcją; (2) **okno potwierdzenia** pokazuje liczby tego, co zniknie (bez treści — administrator jej nie widzi, ADR-16), i wymaga przepisania nazwy; nazwę sprawdza też serwer; (3) **zakres:** przestrzeń — wszystko w niej; projekt — cała jego treść, a elementy wspólne przestrzeni zostają; proces — kroki i storki przypięte do jego kroków, a biblioteka, źródła i sprinty projektu zostają; zespoły i konta zostają zawsze; znikają też grafiki używane tylko w usuwanych storkach; (4) **zgłoszeń w Jirze i stron w Confluence nie ruszamy** — znika tylko powiązanie po stronie AWB; (5) **blokada (409)**, gdy w projekcie trwa operacja AI albo wysyłka do Jiry lub Confluence; zadania czekające w kolejce znikają razem z zakresem; (6) **dziennik audytu zostaje bez zmian**: wpis `workspace.deleted` / `project.deleted` / `process.deleted` (kto, kiedy, liczby, identyfikatory storek), klucz obcy `audit_events.workspace_id` usunięty; administrator widzi ostatnie usunięcia w Strukturze („Trwale usunięte”); tabela `deleted_objects` pamięta projekt usuniętych obiektów, żeby historia nie odsłoniła ich wpisów osobom spoza projektu (ADR-32); (7) **dane startowe nie odtwarzają** tego, co usunięto (sprawdzają dziennik); świadome przywrócenie całej przestrzeni przykładowej albo projektu HIPO: `python -m app.seed.kredyt`.
- **Alternatywy:** usuwanie tylko wycofanych elementów (odrzucone — dodatkowy krok, a przed pomyłką chroni przepisanie nazwy); kosz z terminem przywrócenia (odrzucone — tę rolę pełni wycofanie); storki usuwanego procesu zostają bez kroku (odrzucone — zostawałyby osierocone, administrator oczekuje, że znikną); usuwanie zgłoszeń w Jirze (odrzucone — systemem zarządza kto inny, a skutku nie da się cofnąć).
- **Konsekwencje:** ➕ administrator sprząta próbne dane bez dostępu do bazy, historia usunięcia zostaje; ➖ nie da się cofnąć (tylko z kopii bazy); wpisy historii usuniętego projektu widzi już tylko baza, a w aplikacji zostaje ślad usunięcia u administratora; wpisy dziennika nadal zawierają treść usuniętych storek (prawo do usunięcia danych — obszar do potwierdzenia z Compliance/Prawnym); znika też rejestr operacji AI projektu, więc licznik „AI dziś” może pokazać mniej, niż naliczył dostawca; po usunięciu procesu „Pobierz nowe zgłoszenia” może ponownie zaproponować zgłoszenia jego storek.

### ADR-36: Zmiana treści zatwierdzonej storki cofa ją do weryfikacji
- **Status:** Przyjęta 2026-12-26 (decyzja Jakuba w raporcie z przeklikania 0.19.1, punkt 5: „Cofać do weryfikacji”). Numer 36 sprawdzony na `main` (ostatni: ADR-35) i w otwartych PR. Zachowanie dla storki przekazanej do realizacji zaproponowane przy realizacji, do potwierdzenia w przeglądzie PR.
- **Kontekst:** zatwierdzenie storki (ADR-13) dotyczy konkretnej treści. Do 0.19.1 po zatwierdzeniu można było podmienić wszystkie kryteria akceptacji, a status zostawał „zatwierdzona”, więc do realizacji mogła trafić treść, której nikt nie sprawdził.
- **Decyzja:** (1) każda zmiana **treści** (tytuł, treść, atrybuty — czyli nowa wersja) storki w statusie „zatwierdzona” przenosi ją do statusu **„do weryfikacji”**, w tym samym zapisie, w `services/artifacts.update_artifact` — także gdy zmianę wprowadza propozycja AI albo propozycja z integracji; (2) zmiana metadanych (krok, właściciel, sprint, termin) statusu nie zmienia, bo nie tworzy wersji; (3) cofnięcie ma osobny wpis w dzienniku `artifact.status_changed` z powodem („zmieniono treść zatwierdzonej storki (wersja N), zatwierdzenie trzeba powtórzyć”, `data.reason = content_changed`); (4) **storka przekazana do realizacji zostaje w swoim statusie** — praca nad nią już trwa w Jirze, a zmiana treści trafia tam przez kolejkę integracji (ADR-30) i komunikat o zmianie; świadomy powrót do analizy to istniejące przejście „przekazana → w analizie”; (5) kreator pokazuje przy zatwierdzonej storce ostrzeżenie przed zapisem, a komunikat po zapisie mówi, że storka wróciła do weryfikacji.
- **Alternatywy:** cofanie do „w analizie” (odrzucone — treść zwykle jest gotowa, wystarczy ponowne spojrzenie weryfikującego); blokada edycji zatwierdzonej storki (odrzucone — wymusza dwa kroki: zmiana statusu, potem edycja); cofanie także storek przekazanych do realizacji (odrzucone na teraz — rozjechałoby się ze statusem w Jirze; do decyzji Jakuba).
- **Konsekwencje:** ➕ zatwierdzenie zawsze dotyczy aktualnej treści, DoR nie da się obejść zmianą po fakcie; ➖ drobna poprawka literówki też wymaga ponownego zatwierdzenia; KPI „czas oczekiwania na weryfikację” liczy też takie powroty.

### ADR-37: Zapis treści od wersji, od której zaczęto edycję (równoległa edycja)
- **Status:** Przyjęta 2026-12-26 (raport z przeklikania 0.19.1, punkt 2, wdrożenie wg rekomendacji przyjętej przez Jakuba). Numer 37 sprawdzony razem z ADR-36.
- **Kontekst:** edycja wysyłała całą treść storki. Gdy dwie osoby edytowały tę samą storkę, zapis drugiej (np. tylko tytułu) cofał bez ostrzeżenia kryteria zapisane przez pierwszą; poprzednia treść zostawała tylko w wersjach.
- **Decyzja:** (1) `PATCH /artifacts/{id}` przyjmuje opcjonalne `base_version` — wersję, od której zaczęto edycję; (2) gdy żądanie zmienia treść, a bieżąca wersja jest inna, serwer odpowiada **409** z opisem („Ktoś zapisał w międzyczasie nowszą wersję…”) i niczego nie zapisuje; sprawdzenie blokuje wiersz (`SELECT … FOR UPDATE`), więc dwa równoczesne zapisy nie przejdą obok siebie; (3) kreator storki i edycja w panelu zawsze wysyłają `base_version` (szkic przywrócony z przeglądarki — wersję, od której powstał); po 409 kreator zostawia szkic i proponuje **„Nadpisz nowszą wersję”** z potwierdzeniem; (4) bez `base_version` (integracje, propozycje AI, starsze wywołania) zachowanie się nie zmienia; metadane bez treści nie są sprawdzane; (5) ta sama zasada dla propozycji AI: aktualizacja, której cel zmienił się po ekstrakcji, nie jest już odrzucana jako „nieaktualna” (`superseded`, iteracja 8), tylko przenoszona na bieżącą wersję — tytuł i treść tylko, gdy propozycja je zmieniała, kryteria przez scalenie trójstronne względem wersji bazowej, notatka „przeniesiono z wersji X na wersję Y”; propozycje z integracji zachowują `superseded`.
- **Alternatywy:** scalanie zmian pole po polu (odrzucone na teraz — treść jest jednym HTML, scalanie byłoby zgadywaniem); blokada edycji („ktoś edytuje”) (odrzucone — wymaga sesji i wygasania blokad).
- **Konsekwencje:** ➕ nic nie ginie po cichu; ➖ druga osoba musi porównać i świadomie nadpisać albo nanieść zmiany od nowa.

### ADR-38: Dni robocze w terminach gotowości z kalendarzem polskich świąt
- **Status:** Przyjęta 2026-12-26 (raport z przeklikania 0.19.1, usprawnienie „Terminy z polskimi świętami”, przyjęte przez Jakuba wg rekomendacji). Zmienia konsekwencję ADR-27 („dni robocze bez kalendarza świąt”). Numer sprawdzony na `main` i w otwartych PR.
- **Kontekst:** termin gotowości liczony jako start sprintu minus bufor w dniach roboczych pomijał tylko weekendy. Sprint 7 w danych przykładowych miał termin 25 grudnia, a „zostało 2 dni robocze” obejmowało święta.
- **Decyzja:** (1) `services/planning.is_workday` pomija też dni wolne z kalendarza wybranego ustawieniem `AWB_WORKDAY_CALENDAR` (domyślnie `pl`, `none` = tylko weekendy); (2) kalendarz `pl` liczy skrypt: święta stałe (w tym Wigilia od 2025 r.) i ruchome od Wielkanocy (poniedziałek wielkanocny, Zielone Świątki, Boże Ciało) — bez zewnętrznej usługi i bez tabeli w bazie; (3) zmienia się tylko liczenie terminów, stanów „zbliża się / po terminie” i dni na pulpicie lidera; nic nie jest zapisywane, więc zmiana działa wstecz bez migracji.
- **Alternatywy:** biblioteka `holidays` (odrzucona — nowa zależność dla kilkunastu dat); kalendarz w bazie edytowany przez administratora (odrzucony na teraz — dni wolne banku to backlog po oddaniu); zostawić bez świąt (odrzucone — błędne terminy w okresie świąt).
- **Konsekwencje:** ➕ terminy w grudniu i w okolicach Wielkanocy są prawdziwe; aplikacja zostaje uniwersalna (kalendarz to ustawienie); ➖ dni wolne specyficzne dla banku i zmiany ustawy wymagają zmiany kodu; lista dni to dane kalendarza do potwierdzenia przy zmianie przepisów, nie ich interpretacja.

### ADR-39: Klucz storki się nie zmienia; klucz z Jiry widać obok
- **Status:** Przyjęta 2026-12-26 (decyzja Jakuba). Numer 39 sprawdzony na `main` (ostatni: ADR-38) i w otwartych PR.
- **Kontekst:** storka utworzona w AWB zachowuje po wysłaniu do Jiry swój klucz (np. H-01), a w Jirze ma inny (np. HIPO-19). Storki pobrane z Jiry mają od razu klucz jirowy. Na tablicy były obie numeracje, a numeru zgłoszenia storki H-01 nie było widać.
- **Decyzja:** (1) klucz storki w AWB **nie zmienia się**; (2) na tablicy (kroki, sprinty, linia procesu) i liście „Do aktualizacji” obok klucza storki widać klucz powiązanego zgłoszenia z odnośnikiem do Jiry (w symulacji sam tekst, bo adres się nie otwiera); (3) wyszukiwarka tablicy i parametr `q` listy elementów znajdują storkę także po kluczu z Jiry; (4) gdy klucz storki już jest kluczem z Jiry, nie pokazujemy go drugi raz; (5) klucz z Jiry nie jest polem storki — pochodzi z powiązania (`external_links`), więc znika po odłączeniu i nie tworzy wersji.
- **Alternatywy:** podmiana klucza storki na klucz z Jiry (odrzucona — stare wzmianki w treściach, historii i dokumentach przestałyby pasować, zwolniony numer mogłaby dostać inna storka, a klucz zmieniałby się przy każdym ponownym wysłaniu).
- **Konsekwencje:** ➕ widać, co jest w Jirze, bez zmian w danych i bez migracji; ➖ na tablicy zostają dwie numeracje.

### ADR-40: AI Coach w wersji pośredniej — porady skryptu i podsumowanie z AI na żądanie
- **Status:** Przyjęta 2026-12-27 (decyzja Jakuba: „Zróbmy pośrednią”). Zmienia status M10 z „po oddaniu” (Z13-5, uwaga 36) na „działa częściowo”. Numer 40 sprawdzony na `main` (ostatni: ADR-39) i w otwartych PR.
- **Kontekst:** M10 (AI Coach) odłożono 20.12 razem z innymi pomysłami spoza planu. Panel „Zużycie AI” ma już wszystkie dane (operacje, zapytania, akceptacja propozycji, limity), brakowało warstwy rad. Prompt lint i biblioteka promptów nie mają dziś zastosowania, bo analityk nie pisze w aplikacji własnych promptów, tylko uruchamia gotowe operacje. Darmowy Gemini ma dzienny limit zapytań, więc rady nie mogą zużywać limitu przy każdym otwarciu panelu.
- **Decyzja:** (1) sekcja **„AI Coach”** w panelu „Zużycie AI” (lider zespołu, administrator), ten sam okres co panel; (2) porady liczy **skrypt** (`services/ai_coach.py`) z dziennika operacji AI i decyzji o propozycjach — reguły C01–C09: niska akceptacja per rodzaj operacji, dużo poprawek, ta sama operacja ≥ 3 razy na jednym elemencie, dużo błędów, rodzaj operacji zużywający większość zapytań, limit dnia ≥ 80%, ≥ 10 propozycji bez decyzji, dobra akceptacja i operacje bez modelu; bez modelu i bez limitu (ADR-15); (3) przycisk **„Podsumuj z AI”** — nowy rodzaj operacji `coach_summary`, skill `ba-ai-coach`, **mały model**, jedno zapytanie w tle (ADR-20); model dostaje tylko porady i liczby (bez treści storek i źródeł; klucze storek tylko dla członka przestrzeni), zwraca 2–4 zdania i najwyżej 3 kroki; skrypt po modelu odrzuca kroki, które nie opierają się na poradzie z wejścia; (4) te same porady → wynik z pamięci bez nowego zapytania; zmiana porad oznacza podsumowanie jako nieaktualne; (5) wynik tylko do odczytu, nic nie zmienia w projekcie; wpisy audytu jak przy innych operacjach AI.
- **Alternatywy:** pełny M10 z biblioteką promptów i raportem tygodniowym (odrzucony przed oddaniem — wymaga miejsca na własne prompty, a na HIPO jest za mało operacji na sensowny raport); rady pisane przez model przy każdym otwarciu panelu (odrzucone — zużywałyby limit ćwiczeń); same reguły bez AI (mniej efektowne dla „AI Coacha”).
- **Konsekwencje:** ➕ M10 działa bez zużycia limitu, AI tylko na żądanie i na małym modelu; ➕ jedna migracja (nowa wartość `ai_operation_kind`), bez nowych tabel; ➖ przy małej liczbie operacji porad jest niewiele; ➖ progi reguł są stałe w kodzie.

---

## 9. Ryzyka i ograniczenia

| Ryzyko | Prawdopodobieństwo | Wpływ | Mitygacja |
|---|---|---|---|
| Halucynacje / błędne propozycje AI | Średnie | Wysoki | Human-in-the-loop, wymagany cytat źródła, oznaczenie pewności, golden set |
| Wyciek danych wrażliwych do LLM | Niskie | Bardzo wysoki | Maskowanie PII, endpoint korporacyjny w UE, brak retencji, audyt |
| Niska adopcja — „kolejne narzędzie” | Średnie | Wysoki | Integracja z Jirą (praca w znanym miejscu), szybka wartość z zasilania |
| Zbyt wiele flag „do przeglądu” (zmęczenie alertami) | Średnie | Średni | Ograniczenie głębokości propagacji, ocena AI „bez wpływu”, priorytetyzacja |
| Niekontrolowane koszty AI | Średnie | Średni | Dashboard, budżety, routing modeli, cache, AI Coach |
| Utrzymanie modelu wymaga dyscypliny | Wysokie | Średni | Automatyczne powiązania proponowane przez AI, minimalna liczba pól obowiązkowych |
| Wymogi regulacyjne wobec dostawcy chmury/LLM | Średnie | Wysoki | Wariant wdrożenia w chmurze banku, rejestr dostawców ICT (DORA) |
| Niedostępność skilli lub code execution na platformie wymaganej przez bank | Średnie | Średni | Skille przechowywane w repozytorium jako źródło prawdy; tryb awaryjny: orkiestrator wkleja treść `SKILL.md` i pakietu wiedzy do promptu systemowego |

| Demo AI na darmowym planie (niski dzienny limit, zmienne nazwy modeli) | Wysokie | Średni | Projekt ćwiczeniowy w symulacji bez zużycia limitu (KRED, ADR-34), budżet zapytań w scenariuszu demo, bramka skryptowa, pamięć wyników, limity per model w aplikacji, model w konfiguracji |
| Jeden autor i krótki czas realizacji | Wysokie | Średni | Praca iteracyjna z PR i testami, agenci pomocniczy (weryfikator, recenzent spójności, dokumentalista), zamrożenie zakresu przed oddaniem (ADR-29) |

**Ograniczenia stanu na oddanie (0.19.1):** logowanie deweloperskie (osoba z listy) i hasło HTTP Basic na demo zamiast SSO (OIDC); AI na demo (HIPO) to Gemini z darmowego planu — dzienny limit zapytań i jakość zależna od modelu (porównanie w `docs/pomiary/`); projekt KRED w całości w symulacji (nagrania dla wybranych transkryptów, heurystyka dla pozostałych); Teams tylko w symulacji; maskowanie danych osobowych regułami (typowe formaty), nie modelem; kontrola spójności całego procesu, eksport, pełny AI Coach (biblioteka promptów, raport tygodniowy) i tryb MCP — po oddaniu. Dane w repozytorium i na demo są fikcyjne.

**Ograniczenia prototypu (`prototype/`):** jeden użytkownik, brak integracji z Jirą (eksport CSV), dane przykładowe, maskowanie PII uproszczone.

---

## 10. Przykład użycia — bankowość

**Przestrzeń:** Departament Kredytów Detalicznych · **Projekt:** Cyfrowy kredyt gotówkowy · **Procesy:** *Wniosek kredytowy online*, *Wcześniejsza spłata kredytu* · **Analitycy:** A (kanał cyfrowy), B (scoring i decyzja), C (core banking).

**Proces „Wniosek kredytowy online”:**
```mermaid
flowchart LR
    S1[Identyfikacja klienta] --> S2[Zgody i oświadczenia]
    S2 --> S3[Weryfikacja zdolności<br/>BIK + scoring]
    S3 --> S4[Decyzja kredytowa]
    S4 --> S5[Prezentacja oferty]
    S5 --> S6[Zawarcie umowy]
    S6 --> S7[Wypłata środków]
```

**Przebieg w AWB** (w nawiasach — gdzie to dziś działa: skill, prototyp, backend):

1. **Discovery** *(skill `ba-gap-discovery`)* — przed warsztatem AWB generuje 23 pytania, w tym 6 krytycznych, m.in.:
   - *(S2)* „Jaka jest podstawa przetwarzania i treść zgody na zapytanie do BIK? Co, jeśli klient jej nie udzieli?”
   - *(S3)* „Jaki jest maksymalny czas oczekiwania na odpowiedź z BIK i co widzi klient po przekroczeniu?”
   - *(S4)* „Czy istnieje ścieżka decyzji manualnej (underwriter) i jak klient jest o niej informowany?”
   - *(S6)* „Jakie dokumenty informacyjne muszą być przekazane przed zawarciem umowy i w jakiej formie?”
2. **Zasilanie** *(prototyp; w aplikacji — iteracja 2)* — analityk A wgrywa fragment transkryptu warsztatu → 5 propozycji (2 storki, 1 reguła, 1 pytanie otwarte, 1 pojęcie), każda z cytatem źródła; analityk akceptuje lub odrzuca każdą z nich.
3. **Consistency** *(skill `ba-consistency-check`)* — 8 niespójności, m.in.: trzy nazwy tej samej osoby („Wnioskodawca” u A, „Klient” u B, „Kredytobiorca” u C); limit kwoty online 50 tys. zł (A) vs 80 tys. zł (B) → konflikt do uzgodnienia, decyzja zapisana jako artefakt; luki na styku analityków (dane do oceny zdolności, zaakceptowana oferta → umowa).
4. **Proces i zależności** *(skill `ba-consistency-check`, K-03)* — „Prezentacja oferty” (sprint 5) zależy od decyzji kredytowej i scoringu (sprint 7) → ostrzeżenie i propozycja przesunięcia.
5. **Aktualność** *(backend — działa; prototyp)* — po decyzji biznesu reguła R-01 zmieniona na 60 tys. zł → 3 storki „do przeglądu” (A-01, A-04, B-03), a analiza wpływu wskazuje dodatkowo C-01 na drugim poziomie zależności; w docelowej wersji AI proponuje poprawki kryteriów akceptacji lub stwierdza „bez wpływu”.
6. **Dashboard** *(prototyp, dane symulowane)* — analityk widzi, że analiza spójności to 38% kosztu w ostatnich 14 dniach; **AI Coach** rekomenduje uruchamianie jej zbiorczo raz dziennie zamiast po każdej zmianie i zawężenie kontekstu do procesu.

---

## 11. Plan realizacji i stan prac

Aplikacja jest budowana jako fundament pod użycie produkcyjne, **iteracyjnie**: każda iteracja dostarcza kawałek „od bazy do ekranu” (backend + interfejs + testy), kończy się pull requestem z instrukcją sprawdzenia, a uwagi autora z przeglądu trafiają do backlogu kolejnych iteracji. Przebieg iteracji i backlog uwag: `docs/iteracje.md`. Kod: `backend/` (API), `frontend/` (interfejs), `prototype/` (pierwotny klikalny prototyp), `skills/` (operacje AI).

| Iteracja | Zakres | Stan |
|---|---|---|
| **0. Fundamenty** | Model domeny (przestrzeń → projekt → proces → krok → artefakt → wersja → relacja), REST API (21 endpointów, OpenAPI), role i uprawnienia (RBAC), wersjonowanie artefaktów, aktualność (podejrzane powiązania), analiza wpływu (rekurencyjne zapytanie w PostgreSQL), dziennik audytu tylko do dopisywania (blokada w bazie), migracje, dane przykładowe, testy na prawdziwej bazie, Docker Compose, CI | ✅ gotowe |
| **1. Interfejs na prawdziwym API** | Aplikacja React: wybór przestrzeni/projektu/procesu, tablica procesu, szczegóły artefaktu z wersjami i relacjami, edycja i dodawanie storek, przegląd aktualności, analiza wpływu, historia, role w interfejsie; front serwowany przez backend (jeden obraz, ADR-10); testy end-to-end w przeglądarce | ✅ gotowe |
| **2. Odpowiedź na przegląd iteracji 1** | Wersja systemu w stopce i `CHANGELOG.md`, przełącznik motywu i odświeżony wygląd, historia zmian artefaktu (automatyczna, „było → jest”) i notatki (ręczne), dodawanie/usuwanie powiązań, widoki tablicy (kroki / sprinty / linia), biblioteka projektu z kategoriami (ADR-12), tworzenie dowolnych artefaktów, wyodrębnianie reguł z kryteriów akceptacji; baza demo w Neon | ✅ gotowe |
| **3. Odpowiedź na przegląd iteracji 2** | Przepływ statusów storki z kontrolą Definition of Ready, pytania do biznesu per storka (statusy, wątek wpisów, widok zbiorczy), edytor treści z formatowaniem, tabelami i grafikami (ADR-14), menu użytkownika, zwarta historia ze stronicowaniem, „Do aktualizacji” | ✅ gotowe |
| **4. Porządki i mapa powiązań** | Odpowiedź na przegląd iteracji 3: mapa powiązań (w artefakcie i dla projektu), kandydaci do biblioteki wykrywani skryptem (ADR-15), rozdzielone dodawanie storek i elementów biblioteki z powiązaniem ze storkami, adresaci pytań ze słownika (wielowybór), historia z „rozwiń” | ✅ gotowe |
| **5. Administracja i zespół** | Odpowiedź na przegląd iteracji 4: administrator systemu (przestrzenie, projekty, procesy z krokami) i panel zespołu lidera (ADR-16); kandydaci do biblioteki — brakujące powiązania i odrzucanie sugestii; pełna treść w historii; bezpieczne zamykanie okien | ✅ gotowe |
| **6. Struktura i liderzy procesów** | Odpowiedź na przegląd iteracji 5: panel administracji jako drzewo Przestrzeń → Projekt → Proces, lider przy procesie (ADR-17), liderzy procesów i edycja kroków w „Zespole”, wycofywanie pustych przestrzeni | ✅ gotowe |
| **7. Zespoły i porządki struktury** | Odpowiedź na przegląd iteracji 6: zespoły jako osobny byt przypisywany do projektów, zakładany przez administratora ze wskazanym liderem (ADR-18), lider procesu wybierany z zespołu projektu, wycofywanie projektów i procesów, usuwanie kroków, okno potwierdzenia, poprawka przełączania użytkownika bez dostępu | ✅ gotowe (0.8.0, PR 14) |
| **Symulowane integracje i baza transkryptów** (0.8.1, osobny PR bez numeru iteracji, ADR-21) | Warstwa adapterów `backend/app/integrations/` z symulacją Jiry, Confluence i Teams w bazie aplikacji; przekazywanie storek do Jiry i specyfikacji do Confluence oraz odczyt (podgląd, import, „przyjmij zmiany”) — integracja w obie strony na demo; baza transkryptów w `examples/kredyt-gotowkowy/transkrypty/` | ✅ gotowe (0.8.1) |
| **8. Źródła i skrzynka propozycji** | Storki z transkryptów: źródła (transkrypt, dokument, tekst), maskowanie danych osobowych, skrzynka propozycji (ADR-02), warstwa dostawcy AI z symulacją i Anthropic API (ADR-19), operacje AI w tle (ADR-20), skill `ba-transcript-extract`, pochodzenie w artefakcie; poza zakresem (backlog): DOCX/PDF, okna dla długich transkryptów, filtr historii człowiek/AI, skrypt oceny jakości (iteracja 11), odpowiedzi na istniejące pytania jako propozycje | ✅ gotowe (0.9.0, PR 19) |
| **9. Asystent storki I** | Pełnoekranowy kreator storki jako osobna strona (szkic zapisywany w przeglądarce), szablony storek przestrzeni z wymuszaniem przed weryfikacją (ADR-23; sześć szablonów startowych), podpowiedzi na żywo bez AI (gotowość, jakość, biblioteka w trakcie pisania, podobne storki), odwołania `#` w edytorze, storka z odpowiedzi na pytanie; ekran Zespół na pełną szerokość | ✅ gotowe (0.10.0, PR 29) |
| **10. Asystent storki II** | Pomoc AI w panelu kreatora: „Oceń storkę (AI)” (ocenę 0–100 liczy skrypt), „Uzupełnij kryteria” (status ustalenia + źródła), „Zredaguj ze szkicu”; propozycje do szkicu (przyjmij / popraw / odrzuć), wersja „z pomocą AI”, pamięć wyników, dzienny limit zapytań z licznikiem, „Jak widzi model”; skill `ba-story-assist` (ADR-25). Poza zakresem: pytania do biznesu dla storki, poprawka po zmianie reguły, podział storki, scenariusze testowe | ✅ gotowe (0.11.0, PR 33) |
| **11. Wymienny dostawca AI i zużycie** | Routing modeli według rodzaju operacji (ekstrakcja — duży, ocena i kryteria — średni, szkic — mały), dzienne limity per model, zapasowy dostawca (np. Mistral, UE) tylko za zgodą analityka, panel „Zużycie AI” dla lidera, test kontraktu adapterów (Gemini, Mistral, OpenAI), skrypt porównania modeli (ADR-26). Poza zakresem (Z11-6): „Zaproponuj regułę (AI)”, opis adapterów Bedrock/Vertex | ✅ gotowe (0.12.0, PR 38); zakres: [`docs/plan/iteracja-11-zakres.md`](plan/iteracja-11-zakres.md), założenia Z11-1…Z11-7 przyjęte 2026-12-20 |
| **Poprawki po przeglądzie 0.12.0** (osobny PR bez numeru iteracji, ADR-28) | Szablon wymaga tylko tego, co widać w szkielecie (wymagane sekcje = nagłówki szkieletu, podgląd „Co sprawdzi Gotowość”), lider procesu bez roli lidera zespołu i z uprawnieniami tylko w swoim procesie (ADR-28), Integracje: „Do podjęcia” i „Zsynchronizowane (historia)” z historią zakresu synchronizacji, „Zużycie AI” od początku, drobne poprawki paska, wyboru pliku i kandydatów do biblioteki. Uwagi 114–122, przegląd: `docs/przeglady/2026-12-20-przeglad-0.12.0.md` | ✅ gotowe (0.12.2) |
| **12. Sprinty, terminy i pulpit lidera** | Sprinty projektu z datami definiowane przez lidera zespołu, termin gotowości storki wyliczany ze sprintu (sprint i termin jako pola planowania bez nowej wersji, ADR-27), pulpit lidera: po terminie, zbliżające się terminy, gotowość sprintu, obłożenie analityków, wąskie gardła, zależności w złej kolejności. Kolejne iteracje przesunięte o jeden numer (Z12-11) | ✅ gotowe (0.13.0, PR 44 i PR 46); zakres: [`docs/plan/iteracja-12-sprinty-kpi.md`](plan/iteracja-12-sprinty-kpi.md), założenia Z12-1…Z12-11 przyjęte 2026-12-20 (Z12-2 zmienione przez Jakuba) |
| **13. Dopracowanie** | Bez nowych funkcji (decyzja Jakuba 2026-12-20, ADR-29): dane przykładowe pokazujące rdzeń AI i realistyczne planowanie, uproszczona nawigacja (pasek w trzech grupach, jedna droga do transkryptów), spójne widoki w Zespole i panelu storki, stan modułów w dokumencie i przewodniku | ✅ gotowe (0.14.0, PR 51 i PR 52); zakres przyjęty 2026-12-20 (Z13-1…Z13-6): [`docs/plan/iteracja-13-dopracowanie.md`](plan/iteracja-13-dopracowanie.md) |
| **14. Integracje przez skrzynkę propozycji** | Import z Jiry, „zmiany w systemie” i konflikty jako propozycje; strony Confluence i transkrypty Teams jako źródła; outbox z ponawianiem; wybór, co i gdzie publikować w Confluence (uwaga 122) | ✅ gotowe (0.15.0, PR 55 i PR 56; I-8 → uwaga 132); zakres przyjęty 2026-12-20 (Z14-1…Z14-13): [`docs/plan/iteracja-14-integracje.md`](plan/iteracja-14-integracje.md) |
| **15. Prawdziwe adaptery Jira Cloud i Confluence** | Adaptery REST za tym samym interfejsem co symulacja, tryb integracji per projekt (administrator; `AWB_INTEGRATIONS_MODE=live`), połączenie w zmiennych środowiska, opis w ADF, „Sprawdź połączenie”, testy kontraktu bez sieci (ADR-31); bez migracji | ✅ gotowe (0.16.0, PR 59, PR 60 i PR 61); zakres przyjęty 2026-12-21 (Z15-1…Z15-11): [`docs/plan/iteracja-15-atlassian.md`](plan/iteracja-15-atlassian.md) |
| **16. Użytkownicy, dostęp per projekt i dane HIPO** | Uwagi z testu HIPO (backlog 135–139): panel administratora „Użytkownicy”, dostęp do treści per projekt (zespół projektu), wyszarzone powiązania z niedostępnymi projektami, usuwanie powiązań przez analityka projektu elementu zależnego, zmiana zakresu elementu biblioteki, drobne poprawki ekranów, projekt HIPO w danych przykładowych (ADR-32). Dotychczasowe „16” przesunięte na 17 (Z16-11) | ✅ gotowe (0.17.0, PR 64 i PR 65; poprawka 0.17.1, PR 67); zakres przyjęty 2026-12-21 (Z16-1…Z16-11): [`docs/plan/iteracja-16-uprawnienia.md`](plan/iteracja-16-uprawnienia.md) |
| **17a. Skille analityczne projektu w aplikacji** | Luki w pytaniach, spójność, scenariusze testowe z AC, komunikat o zmianie, obszary do potwierdzenia z Compliance/Prawnym; ewaluacje skilli (uwaga 92); poprawka storki po zmianie reguły (uwaga 88), „Zaproponuj regułę (AI)” (uwaga 94) i podpowiedź kroku przez AI dla propozycji z Jiry (uwaga 132) | ✅ gotowe (0.18.0, PR 71 i PR 72, ADR-33); zakres przyjęty 2026-12-21 (Z17-1…Z17-11): [`docs/plan/iteracja-17-skille-ai.md`](plan/iteracja-17-skille-ai.md) |
| **17b. Tryb MCP** | Serwer MCP nad serwisami z iteracji 8–16, dodawanie propozycji z Claude Code | po oddaniu (Z17-6, decyzja Jakuba 2026-12-21; backlog 142) |
| **18. Szlif i oddanie** | Dokument do oddania, prezentacja, scenariusz demo „od transkryptu przez asystenta storki do Jiry”, poprawki z backlogu, opis adapterów Bedrock i Vertex (uwaga 95) | ✅ gotowe (0.19.0, PR 75 i PR 77, bez nowego ADR); zakres Z18-1…Z18-9 przyjęty 2026-12-22 (Z18-3 zmienione: demo na HIPO na prawdziwych systemach; poprawka 0.19.1, ADR-34): [`docs/plan/iteracja-18-oddanie.md`](plan/iteracja-18-oddanie.md); materiały: `docs/oddanie/` |
| **Poprawki po przeglądzie 0.19.1** (0.19.2, bez numeru iteracji, ADR-35–ADR-38) | Zużycie AI liczące wszystkie próby (PR 81); uwagi z przeglądu HIPO (PR 83); trwałe usuwanie przestrzeni, projektów i procesów przez administratora (PR 82, ADR-35); przewodnik: instrukcja 12 ćwiczeń na HIPO i pełna dokumentacja (PR 84, PR 87);  Raport z 23.12.2026, przyjęty w całości 26.12: 19 błędów i drobne (m.in. maskowanie tytułu źródła, równoległa edycja, cofanie zatwierdzonej storki do weryfikacji, akceptacja pytań i zbiorcza z wyborami z kart, ekran wyboru użytkownika, Historia szukająca na serwerze) — PR 85; 11 usprawnień wygody (m.in. powód „Do aktualizacji” w jednym wierszu, wynik AI pod przyciskiem, „Cofnij” powiązanie, „Moje storki”, filtr pytań, przywracanie wersji, terminy z polskimi świętami) — PR 86 | ✅ gotowe (0.19.2, PR 81–87) |
| **Przed oddaniem** (niewydane, PR 89–92, ADR-39, ADR-40) | Klucz z Jiry obok klucza storki (ADR-39), odświeżanie po wysyłce do Jiry, hasło dla gościa; AI Coach w wersji pośredniej (decyzja Jakuba 2026-12-27): porady skryptu w „Zużycie AI” i „Podsumuj z AI” na mniejszym modelu (ADR-40) | w toku |
| **Później** | Logowanie SSO (OIDC), hosting on-prem, „import pogłębiony” (agent), reszta AI Coacha (prompt lint, biblioteka promptów, raport tygodniowy), budżety i alerty, embeddingi (pgvector), PDF/BPMN/OpenAPI jako źródła, pakiet na warsztat, eksport do Obsidiana, zewnętrzna baza jako źródło, wdrożenie na infrastrukturze UE; wspieranie tworzenia storek: wariant storki, diagram sekwencji, makieta ekranu, reguły jakości zespołu | backlog |

Plan iteracji 8–16 (propozycja do przeglądu, z założeniami do potwierdzenia, katalogiem funkcji wsparcia tworzenia storek i projektem technicznym iteracji 8): [`docs/plan/iteracje-8-plus.md`](plan/iteracje-8-plus.md) i [`docs/plan/iteracja-8-projekt.md`](plan/iteracja-8-projekt.md). Po akceptacji plan zastępuje dawny podział na iteracje „Import + AI”, „Jira + AI przez API” i „Szlif i oddanie”. Iteracja 7 to zespoły i porządki struktury (ADR-18, osobny PR). Iteracja 8 zrealizowana według projektu, z jednym odstępstwem: podobny istniejący element jest podpowiedzią na karcie propozycji (`similar_to`), a nie automatyczną zamianą na aktualizację; ADR-19 i ADR-20 przyjęte 2026-12-15. Iteracja 9 zrealizowana w pełnym zakresie planu (Z-7, Z-10), z jedną decyzją dodatkową: wymuszanie szablonów przed weryfikacją (ADR-23). Iteracja 10 zrealizowana według planu (`docs/plan/iteracja-10-zakres.md`, Z10-1…Z10-10 przyjęte według rekomendacji pod nieobecność Jakuba) z ADR-25; ADR-24 (jakość ekstrakcji) jest w osobnym PR 31.

**Poprawka jakości ekstrakcji (0.10.1, poza numeracją iteracji):** do iteracji 8 dołożono status ustalenia osobno od pewności, cytat przy kryteriach, przebieg ustaleń, walidację skryptową i ocenę na zestawie testowym (ADR-24). To częściowa realizacja zapowiadanego „skryptu oceny jakości” z iteracji 11 (zestaw referencyjny dla pozostałych skilli i porównanie dostawców zostają w iteracji 11).

**Weryfikacja etapu 0:** 19 testów automatycznych na PostgreSQL (migracje w górę i w dół, uprawnienia, wersjonowanie, propagacja zmian, analiza wpływu z cyklami, niezmienność audytu). Scenariusz z sekcji 10 — zmiana reguły R-01 — odtworzony przez API na danych przykładowych: do przeglądu trafiają A-01, A-04 i B-03, a analiza wpływu wskazuje dodatkowo C-01 (poziom 2).

---

## 12. Słownik

| Pojęcie | Definicja |
|---|---|
| **Artefakt** | Dowolny element modelu wymagań: storka, reguła, pojęcie, pytanie, komponent itd. |
| **Model wymagań / graf** | Zbiór artefaktów i relacji między nimi w ramach projektu |
| **Skrzynka propozycji** | Miejsce, w którym analityk przegląda wyniki AI przed włączeniem do modelu |
| **Podejrzane powiązanie** | Relacja, której artefakt docelowy zmienił się od chwili powiązania |
| **Pakiet wiedzy** | Konfigurowalny zestaw checklist, pojęć i reguł jakości dla domeny |
| **Pochodzenie** | Wskazanie fragmentu źródła, z którego powstał artefakt |
| **Operacja AI** | Pojedyncze, mierzone użycie modelu językowego w aplikacji |
| **Współczynnik akceptacji** | Udział propozycji AI zaakceptowanych (bez lub z drobną edycją) |
| **GraphRAG** | Budowa kontekstu dla modelu na podstawie powiązań w grafie i wyszukiwania podobieństwa |
| **Human-in-the-loop** | Zasada, że decyzję o wyniku AI zawsze podejmuje człowiek |
