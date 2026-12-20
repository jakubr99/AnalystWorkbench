# Iteracja 11 — zakres: drugi dostawca AI, routing modeli i pomiar

> Status: **zaakceptowany przez Jakuba 2026-12-20** razem z założeniami Z11-1…Z11-7 według rekomendacji (propozycja z 2026-12-16). Dokument nie zawiera kodu. Powstał pod nieobecność Jakuba, więc każda decyzja zmieniająca zakres jest zapisana jako założenie **Z11-n** z rekomendacją (sekcja 9). Iteracja 10 jest w wersji 0.11.0, więc można zaczynać kod.
>
> Punkt wyjścia: plan całości [`iteracje-8-plus.md`](iteracje-8-plus.md), sekcja „Iteracja 11”. Tamten opis powstał, zanim Gemini zaczął działać przez adapter zgodny z OpenAI. Ten dokument zawęża go do tego, czego jeszcze brakuje.

## 1. Co już jest (nie robimy drugi raz)

| Element z planu iteracji 11 | Stan | Gdzie |
|---|---|---|
| Adapter API zgodnego z OpenAI (Gemini, Groq, OpenRouter, Azure, vLLM/Ollama) | **Gotowy** (PR 25–27) | `ai/providers/openai_compat.py`, ADR-19 |
| Model zapasowy przy 503, `reasoning_effort`, tryb `json_object` | Gotowe (PR 26–27) | `AWB_AI_FALLBACK_MODEL`, `AWB_AI_REASONING_EFFORT`, `AWB_AI_JSON_MODE` |
| Szacunek tokenów przed uruchomieniem, kalibracja na historii | Gotowy (PR 27) | `services/ai_operations.estimate` |
| Tabela cen w konfiguracji, koszt liczy kod | Gotowa (iteracja 8) | `AWB_AI_PRICES`, `cost_of` |
| Poziomy modeli „mały / średni / duży” | **Tylko w konfiguracji.** `AWB_AI_MODEL` nadpisuje wszystkie poziomy, więc na demo każda operacja idzie do jednego modelu | `config.py`, `tier_model` |
| Zestaw referencyjny ekstrakcji i skrypt oceny | W PR 31 (ADR-24), czeka na przegląd | `examples/.../ocena-ekstrakcji/`, `python -m app.ai.evaluate` |
| Licznik zapytań i dzienny limit, pamięć wyników | W wersji 0.11.0 (iteracja 10, PR #33, ADR-25) | `ai_operations.requests`, `AWB_AI_DAILY_REQUEST_LIMIT` |

Z tego wynika, że „drugi dostawca” nie oznacza już nowego kodu adaptera. Brakuje trzech rzeczy: **wyboru modelu do rodzaju operacji**, **przełączenia na drugiego dostawcę po wyczerpaniu limitu** i **pomiaru**, który pokaże, czy tańszy lub drugi model wystarcza.

## 2. Cel i scenariusz demo

**Cel:** pokazać, że model wybiera konfiguracja i pomiar, a nie kod. Bank może tak wymagać endpointu w UE albo modelu on-prem. Lider zespołu ma widzieć, ile kosztuje AI i czy się opłaca (M9, uwaga 36).

**Scenariusz demo:**
1. Panel **„Zużycie AI”** (lider): dziś 14 z 20 zapytań do modelu głównego i 37 zapytań do lżejszego modelu. Widać współczynnik akceptacji propozycji (osobno ze źródeł i z edytora), koszt na zatwierdzony artefakt i 10 najdroższych operacji.
2. „Zredaguj ze szkicu” idzie do **lżejszego modelu** (np. Flash-Lite), a ekstrakcja z transkryptu do modelu głównego. Przy operacji widać nazwę modelu.
3. Gdy dzienny limit modelu głównego się wyczerpie, ekstrakcja proponuje **drugiego dostawcę** (np. Mistral w UE) z ostrzeżeniem o danych, zamiast blokady do 9:00.
4. Raport **„Porównanie modeli”** w dokumentacji: ten sam zestaw referencyjny uruchomiony na 2–3 modelach (trafność, wymyślone wymagania, zapytania, czas). To argument, dlaczego na demo używamy takiej, a nie innej konfiguracji.

## 3. Ograniczenia, które kształtują zakres

- **Darmowe plany mają różne limity dla różnych modeli.** Według źródeł z listopada i grudnia 2026 Gemini Flash ma na darmowym planie około 20 zapytań dziennie, a Flash-Lite około 500. Google nie publikuje jednej tabeli, więc liczby trzeba sprawdzić w AI Studio (Z11-2). Limit liczy się osobno dla każdego modelu w projekcie Google. Dlatego routing jest najtańszym sposobem, żeby demo nie stawało.
- **Drugi darmowy dostawca też trenuje na danych.** Mistral (darmowy plan Experiment, serwery w UE) może używać zapytań do trenowania, tak jak darmowy Gemini. Zasada „tylko dane fikcyjne” (ADR-19) zostaje bez zmian. Jako dostawca w UE Mistral jest dobrym argumentem w narracji bankowej, ale nie zmienia zasad dla danych.
- **Pomiar kosztuje zapytania.** Zestaw referencyjny uruchamiamy ręcznie i rzadko, nigdy w CI. Wynik zapisujemy w repozytorium jako raport.

## 4. Zakres: must have i później

| Funkcja | Na czym polega | Priorytet |
|---|---|---|
| **Routing modeli według rodzaju operacji** | Konfiguracja przypisuje rodzaj operacji do poziomu: ekstrakcja → duży, ocena storki i kryteria → średni, szkic → mały. Poziom przypisuje model: `AWB_AI_MODEL_SMALL/MEDIUM/LARGE`. `AWB_AI_MODEL` zostaje jako „jeden model dla wszystkiego”. Model zapisuje się przy operacji, tak jak dziś | **Must have** |
| **Limit dzienny dla każdego modelu** | Licznik z iteracji 10 rozbity na modele: `AWB_AI_DAILY_REQUEST_LIMITS={"gemini-…-flash": 20, "gemini-…-flash-lite": 500}`. Wspólny `AWB_AI_DAILY_REQUEST_LIMIT` zostaje jako górna granica | **Must have** |
| **Drugi dostawca jako zapas** | Drugi zestaw ustawień (`AWB_AI_SECONDARY_*`: adres, klucz, model) w tym samym adapterze zgodnym z OpenAI. Gdy limit głównego modelu się wyczerpie, analityk widzi „Użyj zapasowego dostawcy (Mistral, UE)” z ostrzeżeniem o danych. Przełączenie nie dzieje się po cichu | **Must have** |
| **Panel „Zużycie AI”** (lider zespołu) | Dziś i 30 dni: zapytania w podziale na model, tokeny, koszt, liczba operacji według rodzaju, współczynnik akceptacji (źródła i edytor osobno), koszt na zatwierdzony artefakt, 10 najdroższych operacji. Dane z `ai_operations` i `proposals`, bez nowych tabel | **Must have** |
| **Test kontraktu adapterów** | Ten sam zestaw nagranych odpowiedzi (Gemini, Mistral, OpenAI) przechodzi przez adapter i parser. Bez sieci w CI | **Must have** |
| **Porównanie modeli** | Skrypt `python -m app.ai.compare` uruchamia zestaw referencyjny (ekstrakcja z PR 31 i oceny storek A-01…C-02 z `02-jakosc-ba-story-quality.md`) na liście modeli i zapisuje raport Markdown w `docs/pomiary/`. Uruchamiany ręcznie | **Must have** (skrypt), raport po uruchomieniu przez Jakuba |
| „Zaproponuj regułę (AI)” dla kandydata do biblioteki | Pierwsza operacja AI na danych aplikacji (uwaga 34), wynik trafia do skrzynki | Jeśli czas |
| Opis adapterów Bedrock i Vertex | Tylko dokumentacja: ten sam interfejs `AiProvider`, czego brakuje | Jeśli czas |
| Automatyczny wybór modelu po pomiarze | Na przykład „szkic na Flash-Lite, jeśli trafność ≥ 90% Flash” | Później |
| Budżet kosztowy zespołu (płatne API) | Limit USD na miesiąc | Później (demo jest darmowe) |

**Gotowe, gdy:**
- w trybie symulacji każdy rodzaj operacji zapisuje model ze swojego poziomu;
- limit jednego modelu blokuje tylko ten model;
- po wyczerpaniu limitu pojawia się propozycja zapasowego dostawcy, a po zgodzie analityka operacja wykonuje się u drugiego dostawcy (symulowanego w testach);
- panel „Zużycie AI” pokazuje operacje z iteracji 8–11;
- test kontraktu przechodzi dla trzech nagrań;
- skrypt porównania działa na symulacji i tworzy raport;
- przechodzą backend, front, e2e (`iteracja-11.spec.ts`) i obraz Docker.

Ręcznie, poza CI: jedno porównanie Flash i Flash-Lite na Gemini, raport w PR.

## 5. Zmiany w modelu i API (szkic)

- `ai_operations.tier` (mały / średni / duży) i `ai_operations.provider_slot` (główny / zapasowy). Model i dostawca są już zapisywane.
- Konfiguracja:
  - `AWB_AI_TIER_OF` (rodzaj operacji → poziom; domyślne wartości w kodzie);
  - `AWB_AI_DAILY_REQUEST_LIMITS` (JSON: model → limit);
  - `AWB_AI_SECONDARY_PROVIDER`, `_BASE_URL`, `_API_KEY`, `_MODEL`, `_FREE_PLAN`.
- API:
  - `GET /ai/usage/today` zwraca podział na modele;
  - `GET /projects/{id}/ai-usage?days=30` (lider zespołu);
  - `POST …/extract` i akcje asystenta przyjmują `provider_slot: "secondary"`.
- Uprawnienia: panel „Zużycie AI” widzi lider zespołu i administrator. Analityk widzi tylko licznik nad przyciskami.
- ADR-26 „Routing modeli i zapasowy dostawca”: status „przyjęta” przy starcie kodu iteracji 11 (założenia zaakceptowane 2026-12-20). ADR-24 i ADR-25 są zajęte przez PR 31 i PR #33.

## 6. Pomiar: co i jak liczymy

| Miara | Skąd | Uwagi |
|---|---|---|
| Trafność ekstrakcji (decyzje, ograniczenia, brak wymyślonych wymagań) | Skrypt oceny z PR 31 na zestawie referencyjnym | Nie liczba storek (ADR-24) |
| Zgodność oceny storki | Kody Q i wynik 0–100 dla A-01…C-02 z `02-jakosc-ba-story-quality.md` | Wynik liczy skrypt, więc porównujemy kody od modelu |
| Odsetek propozycji przyjętych bez poprawki | `proposals` (źródła i `draft_change`) | Miara z użycia, nie z zestawu |
| Zapytania, tokeny, czas, koszt | `ai_operations` | Także ponowienia (iteracja 10) |

## 7. Ryzyka

- **Limity darmowych planów zmieniają się bez zapowiedzi.** Dlatego limity są w konfiguracji, a nie w kodzie, a licznik w aplikacji ostrzega wcześniej niż błąd 429.
- **Mistral nie musi być w pełni zgodny z OpenAI** (format JSON ze schematem, `reasoning_effort`). Test kontraktu na nagraniach wykryje to przed wdrożeniem. W razie potrzeby wystarczy tryb `json_object`.
- **Panel kosztów na darmowym planie pokazuje zawsze 0 USD.** Dlatego pokazujemy też koszt „gdyby był płatny” (cena z `AWB_AI_PRICES`), oznaczony jako szacunek.

## 8. Testy i oddanie

- Backend: routing (każdy rodzaj → poziom → model), limity dla każdego modelu, zapasowy dostawca w symulacji, kontrakt adapterów na nagraniach, agregaty panelu.
- E2E `iteracja-11.spec.ts`: panel „Zużycie AI”, model przy operacji, propozycja zapasowego dostawcy po limicie (limit podstawiony jak w iteracji 10).
- Zrzuty w `docs/zrzuty/iteracja-11/`. Przewodnik: rozdział „Dlaczego ten model na demo” uzupełniony o routing i wynik porównania.
- Wersja podbita raz, przy zamknięciu iteracji.

## 9. Założenia do akceptacji Jakuba

| # | Decyzja | Rekomendacja | Alternatywa |
|---|---|---|---|
| Z11-1 | Drugi dostawca to zapas po wyczerpaniu limitu, a przełączenie wymaga zgody analityka | Tak: nic nie wysyła danych do nowego dostawcy po cichu | Automatyczne przełączanie: wygodniej, ale dane trafiają do innego dostawcy bez wiedzy analityka |
| Z11-2 | Na demo: Flash (duży i średni) oraz Flash-Lite (mały), limity 20 i 500. Jakub sprawdza faktyczne liczby w AI Studio | Tak | Jeden model dla wszystkiego, jak dziś: prościej, ale limit 20 szybko się kończy |
| Z11-3 | Drugi dostawca na demo: Mistral (darmowy plan Experiment, UE). Jakub zakłada konto i dodaje klucz w Renderze | Tak, ze względu na narrację „endpoint w UE” | Groq lub OpenRouter: odrzucone w PR 25 (limity) |
| Z11-4 | Panel „Zużycie AI” widzi lider zespołu i administrator | Tak | Każdy analityk: więcej osób widzi koszty |
| Z11-5 | Porównanie modeli uruchamiane ręcznie, raport w `docs/pomiary/` | Tak, bo każde uruchomienie zjada limit | W CI: koszt i niestabilność |
| Z11-6 | „Zaproponuj regułę (AI)” tylko jeśli starczy czasu | Tak: rdzeniem iteracji jest pomiar | Must have: dłuższa iteracja |
| Z11-7 | Iteracja startuje po scaleniu PR 29, 31 i 33 | Tak, unikamy kaskady zmian przez kilka PR | Start równolegle: konflikty w `ai_operations`, `config.py` i przewodniku |
