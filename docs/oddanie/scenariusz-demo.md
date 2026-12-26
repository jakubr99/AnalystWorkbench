# Scenariusz demo dla prowadzącego (10–15 minut)

**Dla kogo:** Jakub, prezentujący projekt, i osoba oceniająca, która chce sama przejść aplikację. **Gdzie:** projekt **HIPO** („Kredyt hipoteczny”). HIPO działa na **prawdziwych systemach**: AI to Gemini z darmowego planu, Jira i Confluence to Atlassian Cloud (decyzja Jakuba 2026-12-22, Z18-3). Projekt KRED zostaje w całości symulacją — ma w nagłówku pasek „Tryb symulacji” (ADR-34) i służy tylko do swobodnego klikania. Przebieg na danych przykładowych sprawdza test `frontend/e2e/scenariusz-oddania.spec.ts` (w teście wszystko jest w symulacji), zrzuty z niego są w `docs/zrzuty/oddanie/`.

**Budżet zapytań Gemini na jedno przejście:** ekstrakcja 1–2 zapytania (duży model), „Dostosuj do zmiany” 1 (średni), „Scenariusze testowe” 1 i „Obszary do potwierdzenia” 1 (mały) — razem około 5. Na demo warsztat jest już po ekstrakcji, więc bez niej wychodzi 3. Krótka ścieżka w przewodniku (część I, ćwiczenia 1–3) to ten sam przebieg i 2 zapytania; wszystkie 12 ćwiczeń, też na HIPO, to 5–6 zapytań, jeden zapis do Jiry i jeden do Confluence. Darmowy plan ma osobny dzienny limit dla każdego modelu (duży i średni po ok. 20, mały ok. 500; licznik „AI dziś” nad przyciskami). Dlatego: na HIPO zrób jedną próbę dzień wcześniej, a w dniu demo nie klikaj tych samych akcji „na próbę”. Ten sam wynik dla tej samej treści wraca z pamięci bez zapytania, więc powtórne kliknięcie po próbie nic nie kosztuje.

> Na Renderze HIPO jest Twoim projektem (założonym ręcznie). Jeśli brakuje w nim danych, najpierw zasil go według `docs/demo/hipo-dane-demo.md` (część 2, kolejność D7).

> **Stan HIPO:** po próbie z 26 grudnia 2026 dane startowe są przywrócone. Propozycja zmiany R-H01 czeka w skrzynce, a H-01 jest zatwierdzona i nieprzekazana. Jeśli ktoś przejdzie przed Tobą ćwiczenia z przewodnika, zmień R-H01 ręcznie w Bibliotece (np. 80% na 75%). Jeśli H-01 jest już przekazana, w kroku 5 użyj **Wyślij zmiany do Jiry**.

## 0. Otwarcie (1 minuta)

- **Co kliknąć:** stopka → **Przewodnik**, „Streszczenie”.
- **Co powiedzieć:** „Wymagania w backlogu żyją jako luźne storki i się dezaktualizują. AWB trzyma je jako żywy model: storka zależy od reguły, a zmiana reguły automatycznie oznacza storkę do aktualizacji. AI pomaga tam, gdzie potrzebny jest język, ale niczego nie zapisuje bez decyzji analityka.”

## 1. Proces i storki (1 minuta)

- **Kto:** Mateusz Nowak (lider zespołu; na demo i w danych startowych ma tę samą rolę). Wybór osoby: prawy górny róg → **Menu użytkownika**. Gracjan Dubowski jest na demo tylko czytelnikiem.
- **Co kliknąć:** **Proces**. Widać 7 kroków procesu „Wnioskowanie o kredyt hipoteczny” i storki H-xx ze statusami.
- **Co powiedzieć:** „Storki leżą w krokach procesu. Liczby nad tablicą liczy skrypt: otwarte pytania, elementy do aktualizacji. Statusy filtruję chipami.”

## 2. Od warsztatu do propozycji (3 minuty)

> **Na demo ten transkrypt jest już wczytany** i ma gotowe propozycje, a drugi raz dodać go nie można. Otwórz go z listy źródeł („Warsztat HIPO: nieruchomość, wycena i LTV”) i pokaż wynik prawdziwego modelu: 0 zapytań. Kroki wczytania i ekstrakcji niżej dotyczą świeżej instalacji.

- **Co kliknąć:** **Źródła i propozycje → Dodaj źródło → Plik** → `examples/kredyt-hipoteczny/transkrypty/10-warsztat-hipo-wycena-ltv.vtt` → **Wczytaj**. Widać 19 fragmentów z mówcami i czasem. (Teams jest zawsze symulacją, więc na HIPO transkrypt wgrywamy jako plik.)
- Pokaż **„Jak widzi model”**: imiona i nazwiska są zamaskowane, zanim tekst trafi do modelu.
- **Wyodrębnij propozycje** → prawdziwy model zwraca propozycje (liczba może się różnić od testu, który ma 5; ekstrakcja trwa do kilku minut). Rozwiń „Przebieg ustaleń”: każda sprawa ma status (potwierdzone, otwarte, odrzucone), autora i cytat.
- **Co powiedzieć:** „Ekstrakcja to skill z repozytorium (`ba-transcript-extract`). Skrypt sprawdza wynik: cytat musi naprawdę być w transkrypcie, a odwołania do istniejących elementów muszą istnieć.”

## 3. Decyzje w skrzynce (2 minuty)

- **Co kliknąć:** **Propozycje**. Każda propozycja ma cytat, status ustalenia i pewność odczytu.
- Zaakceptuj propozycje, które pokazują przepływ: nowa storka wyceny (krok podpowiedziany), pytanie do biznesu, **zmiana reguły R-H01 (80% / 90%)** — ta jest kluczowa dla kroku 4 — i nowe pojęcie. Gdyby model nie zaproponował zmiany R-H01, zmień regułę ręcznie w Bibliotece (efekt dla kroku 4 jest ten sam).
- **Co powiedzieć:** „Akceptacja tworzy nową wersję zwykłym modelem — reguła R-H01 ma teraz wersję 2, więc storka H-01, która z niej korzysta, trafia do «Do aktualizacji».”

## 4. Aktualność i AI w storce (3 minuty)

- **Co kliknąć:** **Proces** → H-01. Baner „Do aktualizacji. Zmieniono: R-H01” → **Dostosuj do zmiany (AI)**.
- W kreatorze: propozycja zmiany kryterium „było → jest” z odwołaniem do R-H01 → **Przyjmij** → **Zapisz**. Nowa wersja ma dopisek „zmiana z pomocą AI”. Na końcu **Potwierdzam aktualność** — dopiero to zdejmuje storkę z listy.
- W tym samym panelu pokaż krótko **Scenariusze testowe (AI)** (raport Zakładając / Gdy / Wtedy, „Pobierz .md”) i **Obszary do potwierdzenia (AI)** (pytania do Compliance i Prawnego, bez przesądzania przepisów).
- **Co powiedzieć:** „Każde kliknięcie to najwyżej jedno zapytanie. Przed nim jest bramka skryptowa, a ten sam wynik dla tej samej treści wraca z pamięci bez zapytania.”

## 5. Jira i komunikat o zmianie (2 minuty)

- **Co kliknąć:** H-01 → **Zatwierdź** → **Potwierdź: zatwierdzona** (po zmianie treści storka wróciła do weryfikacji, ADR-36) → **Przekaż do Jiry**. Zadanie idzie przez kolejkę wysyłki z ponawianiem; w **Integracje** widać kolejkę i powiązania. **Uwaga: na HIPO to zapis do prawdziwej Jiry** — zrób go raz. Jeśli H-01 ma już zgłoszenie, przycisk nazywa się **Wyślij zmiany do Jiry** i aktualizuje istniejące.
- **Biblioteka → R-H01 → Wpływ zmiany → Komunikat o zmianie**: temat, co było i co jest, lista storek do przejrzenia i adresaci. **Kopiuj komunikat**.
- **Co powiedzieć:** „Komunikat liczy skrypt z wersji i grafu. AWB nie wysyła go sam — analityk wkleja go do swojego kanału.”

## 6. Lider, administrator i historia (2 minuty)

- **Mateusz Nowak:** **Pulpit** (terminy, obciążenie, pytania blokujące), **Zespół → Sprinty**, **Zużycie AI** (zapytania per model, akceptacja propozycji).
- **Administrator systemu:** **Administracja** → drzewo Przestrzeń → Projekt → Proces, **Użytkownicy**. Administrator nie widzi treści wymagań.
- **Historia:** wszystkie kroki demo z rozróżnieniem człowiek / AI; dziennik jest tylko do dopisywania (blokuje to wyzwalacz w bazie).

## Zamknięcie (1 minuta)

- **Co powiedzieć:** „18 iteracji, każda od bazy do ekranu z testami. 38 decyzji architektonicznych. Poza zakresem: tryb MCP, spójność całego procesu przez AI, eksport, SSO — to backlog po oddaniu.”

## Gdy coś pójdzie nie tak

| Objaw | Co zrobić |
|---|---|
| Pierwsze wejście na Render trwa minutę | Plan darmowy usypia usługę — wejdź 2 minuty przed demo |
| Nagłówek HIPO pokazuje „Tryb symulacji” | Projekt nie jest przełączony na Atlassian Cloud: administrator → integracje projektu → „Przełącz na Atlassian Cloud” (serwer musi mieć `AWB_INTEGRATIONS_MODE=live`) |
| Przycisk AI wyłączony („limit”) | Skończył się dzienny limit modelu Gemini. Pokaż zapisany wynik wcześniejszej operacji albo zrzut z `docs/zrzuty/oddanie/`; limit wraca o godzinie podanej przy liczniku |
| Ekstrakcja trwa długo albo kończy się błędem 503 | Gemini bywa przeciążony; operacja ponawia się sama. Gdy nie przejdzie, użyj modelu zapasowego (`AWB_AI_FALLBACK_MODEL`) albo pokaż wcześniejszy wynik na HIPO |
| Jira nie odpowiada | Zadanie zostaje w kolejce z ponawianiem — to też jest funkcja; pokaż „Ponów teraz” |
