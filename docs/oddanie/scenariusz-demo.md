# Scenariusz demo dla prowadzącego (10–15 minut)

**Dla kogo:** Jakub, prezentujący projekt, i osoba oceniająca, która chce sama przejść aplikację. **Gdzie:** projekt **HIPO** („Kredyt hipoteczny”). Demo działa w **trybie symulacji AI** (nagrania i heurystyka), więc nie zależy od klucza ani limitu. Cały przebieg sprawdza test `frontend/e2e/scenariusz-oddania.spec.ts`, a zrzuty z niego są w `docs/zrzuty/oddanie/`.

> Na Renderze HIPO jest Twoim projektem (założonym ręcznie). Jeśli brakuje w nim danych, najpierw zasil go według `docs/demo/hipo-dane-demo.md` (część 2, kolejność D7).

## 0. Otwarcie (1 minuta)

- **Co kliknąć:** stopka → **Przewodnik**, rozdział „0. Streszczenie”.
- **Co powiedzieć:** „Wymagania w backlogu żyją jako luźne storki i się dezaktualizują. AWB trzyma je jako żywy model: storka zależy od reguły, a zmiana reguły automatycznie oznacza storkę do aktualizacji. AI pomaga tam, gdzie potrzebny jest język, ale niczego nie zapisuje bez decyzji analityka.”

## 1. Proces i storki (1 minuta)

- **Kto:** Gracjan Dubowski (analityk). Wybór osoby w prawym górnym rogu.
- **Co kliknąć:** **Proces**. Widać 7 kroków procesu „Wnioskowanie o kredyt hipoteczny” i storki H-01…H-07 ze statusami.
- **Co powiedzieć:** „Storki leżą w krokach procesu. Liczby nad tablicą liczy skrypt: do weryfikacji, otwarte pytania, do aktualizacji.”

## 2. Od warsztatu do propozycji (3 minuty)

- **Co kliknąć:** **Źródła i propozycje → Dodaj źródło → Z Teams (symulacja)** → „HIPO: nieruchomość, wycena i LTV (2026-12-18)” → **Wczytaj**. Widać 19 fragmentów z mówcami i czasem.
- Pokaż **„Jak widzi model”**: imiona i nazwiska są zamaskowane, zanim tekst trafi do modelu.
- **Wyodrębnij propozycje** → „zakończona — 5 propozycji”. Rozwiń „Przebieg ustaleń”: decyzja o progu LTV zmieniała się w trakcie rozmowy.
- **Co powiedzieć:** „Ekstrakcja to skill z repozytorium (`ba-transcript-extract`). Skrypt sprawdza wynik: cytat musi naprawdę być w transkrypcie, a odwołania do istniejących elementów muszą istnieć.”

## 3. Decyzje w skrzynce (2 minuty)

- **Co kliknąć:** **Propozycje**. Każda propozycja ma cytat, status ustalenia i pewność odczytu.
- Zaakceptuj kolejno: nową storkę „Zamówienie wyceny nieruchomości online” (krok S4 podpowiedziany), pytanie o koszt drugiej wyceny, zmianę reguły R-H01 (80% / 90%), pojęcie „Operat szacunkowy”, zmianę kryterium H-04.
- **Co powiedzieć:** „Akceptacja tworzy nową wersję zwykłym modelem — reguła R-H01 ma teraz wersję 2, więc storka H-01, która z niej korzysta, trafia do «Do aktualizacji».”

## 4. Aktualność i AI w storce (3 minuty)

- **Co kliknąć:** **Proces** → H-01. Baner „Do aktualizacji. Zmieniono: R-H01” → **Dostosuj do zmiany (AI)**.
- W kreatorze: propozycja zmiany kryterium „było → jest” z odwołaniem do R-H01 → **Przyjmij** → **Zapisz**. Nowa wersja ma dopisek „zmiana z pomocą AI”.
- W tym samym panelu pokaż krótko **Scenariusze testowe (AI)** (raport Zakładając / Gdy / Wtedy, „Pobierz .md”) i **Obszary do potwierdzenia (AI)** (pytania do Compliance i Prawnego, bez przesądzania przepisów).
- **Co powiedzieć:** „Każde kliknięcie to najwyżej jedno zapytanie. Przed nim jest bramka skryptowa, a ten sam wynik dla tej samej treści wraca z pamięci bez zapytania.”

## 5. Jira i komunikat o zmianie (2 minuty)

- **Co kliknąć:** H-01 → **Przekaż do Jiry**. Zadanie idzie przez kolejkę wysyłki z ponawianiem; w **Integracje** widać kolejkę i powiązania.
- **Biblioteka → R-H01 → Wpływ zmiany → Komunikat o zmianie**: temat, co było i co jest, lista storek do przejrzenia i adresaci. **Kopiuj komunikat**.
- **Co powiedzieć:** „Komunikat liczy skrypt z wersji i grafu. AWB nie wysyła go sam — analityk wkleja go do swojego kanału.”

## 6. Lider, administrator i historia (2 minuty)

- **Mateusz Nowak (lider zespołu):** **Pulpit** (terminy, obciążenie, pytania blokujące), **Zespół → Sprinty**, **Zużycie AI** (zapytania per model, akceptacja propozycji).
- **Administrator systemu:** **Ustawienia** → drzewo Przestrzeń → Projekt → Proces, **Użytkownicy**. Administrator nie widzi treści wymagań.
- **Historia:** wszystkie kroki demo z rozróżnieniem człowiek / AI; dziennik jest tylko do dopisywania (blokuje to wyzwalacz w bazie).

## Zamknięcie (1 minuta)

- **Co powiedzieć:** „18 iteracji, każda od bazy do ekranu z testami. 33 decyzje architektoniczne. Poza zakresem: tryb MCP, spójność całego procesu przez AI, eksport, SSO — to backlog po oddaniu.”

## Gdy coś pójdzie nie tak

| Objaw | Co zrobić |
|---|---|
| Pierwsze wejście na Render trwa minutę | Plan darmowy usypia usługę — wejdź 2 minuty przed demo |
| Brak transkryptu HIPO w Teams | Projekt na Renderze musi mieć klucz `HIPO`; inaczej dodaj plik `examples/kredyt-hipoteczny/transkrypty/10-warsztat-hipo-wycena-ltv.vtt` przez „Dodaj źródło → Plik” (wynik z tego samego nagrania) |
| Przycisk AI wyłączony („limit”) | Na prawdziwym Gemini skończył się dzienny limit; przełącz demo na symulację (`AWB_AI_PROVIDER=simulated`) |
| Jira nie odpowiada | Zadanie zostaje w kolejce z ponawianiem — to też jest funkcja; pokaż „Ponów teraz” |
