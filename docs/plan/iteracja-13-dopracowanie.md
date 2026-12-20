# Iteracja 13 — dopracowanie (przegląd aplikacji i propozycja zakresu)

**Stan:** przyjęta — Jakub 2026-12-20 22:35: „Zatwierdzam wszystko zgodnie z sugestiami” (Z13-1…Z13-6 i rekomendacje dla backlogu z sekcji 6). Kod — iteracja 13, dwa PR. **Data:** 2026-12-20. **Wersja przeglądana:** `main` po iteracji 12 (0.13.0, PR 48).
**Wykonał:** Claude, model Opus 5.5. **Agenci pomocniczy:** nie używano (przegląd i dokumenty; bez zmian w kodzie).

## 1. Decyzja i zmiana kierunku

Jakub, 2026-12-20: „postaram się nie dokładać kolejnych funkcjonalności, bo mamy powoli kombajn, trzeba dopracować mocno to, co już mamy”. Doprecyzowanie tego samego wieczoru: „nie chcę obcinać rozwoju, który mieliśmy już zaplanowany. Planowałem po prostu nie dokładać kolejnych pomysłów”.

Co z tego wynika dla planu (sekcja 11 dokumentu głównego):

- **Zamrożony jest zakres, nie plan.** Wszystko, co było zaplanowane (integracje przez skrzynkę propozycji, prawdziwe adaptery, skille analityczne w aplikacji, tryb MCP, oddanie), zostaje.
- **Nowe pomysły spoza planu** trafiają do backlogu ze statusem „po oddaniu” i nie wchodzą do iteracji przed oddaniem, chyba że Jakub zdecyduje inaczej.
- **Dopracowanie jako iteracja 13**, przed integracjami. Kolejne iteracje przesuwają się o jeden numer: 14 — integracje przez skrzynkę propozycji, 15–17 — opcjonalne (adaptery, skille, MCP), 18 — szlif i oddanie.
- **Każda kolejna iteracja kończy się krótkim przeglądem spójności** (nawigacja, nazwy, przewodnik) — żeby nowy kawałek nie wracał do stanu „kombajnu”.

Pakiet A jakości źródeł (uwaga 125) idzie osobno, w swoim wątku, i nie jest częścią tej iteracji.

## 2. Jak zrobiono przegląd

- Aplikacja uruchomiona lokalnie na danych przykładowych (`AWB_SEED_ON_START`), tryb symulacji AI.
- 20 ekranów obejrzanych jako lider zespołu, analityk i administrator (zrzuty pełnych stron, tekst ekranów), panel storki i kreator.
- Kod: trasy (`App.tsx`), pasek zakładek (`Layout.tsx`), rozmiary komponentów, endpointy API bez użycia we froncie, skille bez podłączenia do aplikacji.
- Dokumenty: sekcja 11, `docs/iteracje.md` (przebieg i backlog), przewodnik (`frontend/src/guide/content.ts`), przeglądy z `docs/przeglady/`.

Priorytety: **P1** — psuje demo albo myli osobę oceniającą, do zrobienia w iteracji 13; **P2** — wyraźnie poprawia spójność, w iteracji 13, jeśli starczy czasu; **P3** — drobne lub do decyzji, backlog albo przy okazji.

## 3. Wykaz ustaleń

### A. Demo i dane przykładowe

| # | Pr. | Co widać | Propozycja |
|---|---|---|---|
| D-01 | P1 | Rdzeń AI nie jest widoczny po starcie demo: Źródła, Propozycje i Zużycie AI są puste. Żeby zobaczyć skrzynkę propozycji, trzeba samemu dodać transkrypt i uruchomić ekstrakcję. | Dane przykładowe z jednym przetworzonym transkryptem (nagranie symulacji 01): źródło z „Przebiegiem ustaleń”, kilka propozycji do decyzji, jedna przyjęta (pochodzenie w storce), kilka operacji AI w „Zużyciu AI”. Bez zmian w modelu, tylko `seed/`. |
| D-02 | P1 | Planowanie w danych przykładowych wygląda jak awaria: Sprinty 4 i 5 „przeterminowane”, storki „28 dni roboczych po terminie”, pulpit na czerwono, „Pytania blokujące — najstarsze: 0 dni” (pytania powstają w chwili ładowania danych). | Sprinty 4–5 zamknięte (z historią przeniesień), sprint 6 trwa, 1–2 storki realnie po terminie; pytania i wpisy z datami wstecz. Demo pokazuje typowy dzień lidera, a nie same alarmy. |

### B. Nawigacja i spójność ekranów

| # | Pr. | Co widać | Propozycja |
|---|---|---|---|
| D-03 | P1 | Pasek ma **12 zakładek** u lidera (11 u analityka): Proces, Biblioteka, Mapa powiązań, Pytania do biznesu, Do aktualizacji, Źródła, Propozycje, Integracje, Zużycie AI, Pulpit, Zespół, Historia. Nie widać, co jest pracą codzienną, a co ustawieniami projektu. | Najwyżej 7–8 pozycji w trzech grupach: **praca** (Proces, Biblioteka, Pytania, Do aktualizacji), **AI** (Źródła i propozycje jako jedna zakładka z licznikiem), **projekt** (Pulpit, Zespół, Historia; Integracje i Zużycie AI jako widoki w „Projekcie” albo w menu). Mapa powiązań jako widok Biblioteki/Procesu. Ostateczny układ — do akceptacji na makiecie (Z13-2). |
| D-04 | P1 | Te same sześć transkryptów jest w dwóch miejscach: Źródła → „Przykładowe transkrypty” i Integracje → Teams (z przekazaniem do Źródeł). | Jedna droga: Źródła → „Z Teams (symulacja)”. Zakładka Teams w Integracjach znika albo tylko do niej odsyła. |
| D-05 | P2 | „Szablony storek” wyglądają jak zakładka Zespołu, ale przenoszą na osobną stronę z „← Powrót”; są dwie trasy (przestrzeń i projekt). Sprinty w tym samym miejscu są zwykłym widokiem. | Szablony jako widok w Zespole, tak jak Sprinty; jedna trasa. |
| D-06 | P2 | Zdublowane trasy: `/aktualizacja` i `/przeglad` (stara nazwa) prowadzą do tego samego ekranu; Zespół i Historia mają wersję przestrzeni i projektu. | `/przeglad` → przekierowanie; sprawdzić, czy widok przestrzeni jest potrzebny, gdy przestrzeń ma jeden projekt. |
| D-07 | P2 | Tablica procesu: kafle statystyk i chipy statusów filtrują to samo — dwa mechanizmy jeden pod drugim. | Jeden mechanizm (chipy), kafle tylko z liczbami albo z odnośnikiem do innego ekranu (pytania, „Do aktualizacji”, biblioteka). |
| D-08 | P2 | Panel storki ma **7 zakładek** (Powiązania, Mapa, Pytania, Historia zmian, Notatki, Wersje, Wpływ zmiany) — ostatnia jest ucięta przy domyślnej szerokości. „Historia zmian” i „Wersje” oraz „Mapa” i „Wpływ zmiany” częściowo się dublują. | 4 zakładki: Powiązania (z przełącznikiem „mapa”), Pytania, Historia (zmiany, wersje i notatki z filtrem), Wpływ zmiany. |
| D-09 | P2 | „Anuluj storkę” stoi w pasku statusu, blisko „Zamknij” panelu — łatwo pomylić anulowanie storki z zamknięciem okna. | Rzadkie przejścia (wstrzymaj, anuluj) w menu „Więcej”; okno potwierdzenia już jest. |
| D-10 | P2 | Kreator storki: pola nagłówka (szablon, klucz, krok, właściciel, sprint, termin) łamią się na dwa rzędy, „Sprint” jest ucięty („— bez spr…”), „Termin gotowości” stoi sam w drugim rzędzie. | Układ w siatce 3×2 bez ucinania. |
| D-11 | P3 | Integracje: „Symuluj awarię” i „Przywróć dane symulacji” są widoczne na równi z akcjami pracy. | Narzędzia symulacji w zwiniętej sekcji „Narzędzia demo”. |
| D-12 | P3 | Filtr typów w Propozycjach nie ma pozycji „pytanie do biznesu”, choć skrzynka zawiera propozycje pytań. | Do sprawdzenia na danych z D-01; ewentualnie filtr „rodzaj propozycji”. |
| D-13 | P3 | Administrator ma zakładkę „Zużycie AI” w projekcie, do którego treści nie ma dostępu (wejście w projekt pokazuje ekran blokady). | Sprawdzić ścieżkę administratora: zużycie z poziomu Administracji. |

### C. Martwe i niedokończone miejsca

| # | Pr. | Co widać | Propozycja |
|---|---|---|---|
| D-14 | P2 | Skille `ba-gap-discovery`, `ba-consistency-check` (i częściowo `ba-story-quality`) są w repo i w dokumencie (moduły M2, M4), ale aplikacja ich nie używa — mają tylko przykładowe wyniki w `examples/`. | Bez podłączania (to zaplanowana iteracja „skille analityczne”). W przewodniku i dokumencie jasny stan: „przykład skilla, w aplikacji od iteracji 16”. |
| D-15 | P3 | Endpointy bez ekranu: rejestr operacji AI projektu (`GET /projects/{id}/ai-operations`) i plik elementu integracji (`…/items/{id}/file`). | Zostawić (są w API i testach); zapis w `docs/dev/konwencje-api.md`, że nie mają ekranu. |
| D-16 | P3 | Zapasowy dostawca (Mistral): kod, okno zgody i testy są, ale na demo jest wyłączony (uwaga 99). | Bez zmian w kodzie; przewodnik opisuje to jako opcję konfiguracji, nie funkcję demo. |
| D-17 | P3 | Zaszłości z przeglądu 2026-12-14: nieużywana zależność `@tiptap/extension-link`, scalone gałęzie na GitHubie. | Usunąć po potwierdzeniu Jakuba (zasada: przed usunięciem potwierdzić). |

### D. Dokumentacja

| # | Pr. | Co widać | Propozycja |
|---|---|---|---|
| D-18 | P1 | Nieaktualne stany: sekcja 11 — iteracja 7 „gotowe (do przeglądu)”, iteracja 8 „do przeglądu”, poprawki 0.12.0 „PR do przeglądu”; `docs/iteracje.md` — iteracje 7 i 11 „PR do uzupełnienia” (to PR 14 i PR 38). | Poprawione w tym PR. |
| D-19 | P1 | Dokument główny opisuje moduły M0–M10 w stanie docelowym; oceniający nie widzi od razu, co działa w aplikacji, a co jest przykładem skilla lub planem. | Tabela „moduł → stan w aplikacji” (działa / przykład skilla / poza zakresem) w dokumencie i przewodniku. |
| D-20 | P2 | Opisy modułów w przewodniku są bardzo długie (akapity po kilkanaście zdań). | Skrócić do 2–3 zdań na moduł, szczegóły pod „więcej”. |

### E. Kod (utrzymanie)

| # | Pr. | Co widać | Propozycja |
|---|---|---|---|
| D-21 | P3 | Największe komponenty: `ArtifactDrawer.tsx` (945 linii), `Admin.tsx` (900), `StoryEditor.tsx` (769), `Proposals.tsx` (744). | Dzielić tylko przy okazji zmian z D-08 i D-10, nie jako osobne zadanie. |

## 4. Proponowany zakres iteracji 13

Bez nowych funkcji, bez migracji bazy, bez nowych endpointów. Zmiany: interfejs, dane przykładowe, dokumenty.

**Must have:** D-01, D-02, D-03, D-04, D-18, D-19.
**Should have:** D-05, D-06, D-07, D-08, D-09, D-10, D-14, D-20.
**Przy okazji / backlog:** D-11, D-12, D-13, D-15, D-16, D-17, D-21.

Podział na dwa PR (zasada dla dużych iteracji):
1. **Dane przykładowe i dokumenty** (D-01, D-02, D-14, D-19) — test backendu na danych przykładowych, e2e dotknięte zmianą seeda.
2. **Nawigacja i ekrany** (D-03–D-10, D-20) — e2e (wiele scenariuszy klika zakładki, więc zmiana paska dotknie większości plików), zrzuty `docs/zrzuty/iteracja-13/`, przewodnik.

Proponowany ADR-29: „Zamrożenie zakresu przed oddaniem i układ nawigacji w trzech grupach” — numer sprawdzony na `main` i w otwartych PR (ostatni: ADR-28).

## 5. Założenia do decyzji Jakuba

| # | Pytanie | Rekomendacja |
|---|---|---|
| Z13-1 | Dopracowanie jako osobna iteracja 13, a plan przesunięty o jeden numer (integracje 14, opcjonalne 15–17, oddanie 18)? | Tak. Alternatywa: integracje zostają jako 13, a dopracowanie rozkłada się na końcówki kolejnych iteracji — wtedy pasek i demo poprawiamy dopiero przy oddaniu. |
| Z13-2 | Nowy układ paska (D-03): najpierw makieta do akceptacji, potem kod? | Tak — makieta (zrzut z próbnej gałęzi lub szkic) w PR 2 przed e2e. |
| Z13-3 | Zakładka Teams w Integracjach (D-04): usunąć czy zostawić jako odnośnik do Źródeł? | Zostawić jako odnośnik — zachowuje obraz trzech systemów w symulacji. |
| Z13-4 | Dane przykładowe z przetworzonym transkryptem (D-01): dane ładowane przy każdym starcie demo? | Tak, z nagrania symulacji (bez zapytań do modelu, bez kosztu). |
| Z13-5 | Nowe pomysły od dziś do oddania: backlog „po oddaniu”, chyba że Jakub zdecyduje inaczej? | Tak. |
| Z13-6 | Pakiet A jakości źródeł (uwaga 125): kończymy w osobnym wątku, przed kodem iteracji 13? | Tak — to zaplanowana praca, nie nowy pomysł. |

## 6. Otwarte wpisy backlogu do przejrzenia

Wszystkie wpisy z `docs/iteracje.md`, które nie są „zrobione” (stan na `main` + PR 48). Kolumna „Rekomendacja” to propozycja — Jakub decyduje.

| # | Wpis (skrót) | Stan dziś | Rekomendacja |
|---|---|---|---|
| 2 | Zewnętrzna baza PostgreSQL jako źródło danych | zaplanowana (integracje) | po oddaniu — nie było w zakresie iteracji integracji |
| 5 | Wdrożenie na infrastrukturze UE (OVH) | daleki backlog | bez zmian |
| 14 | Import danych (CSV/XLSX, BPMN, AWB-JSON) | zaplanowana | Jira/Confluence — iteracja 14; CSV/BPMN — po oddaniu |
| 36 | AI Coach | backlog | po oddaniu |
| 37 | Nowe skille (pakiet na warsztat, AC → scenariusze, komunikat o zmianie, Compliance) | zaplanowana | iteracja 16 (skille analityczne) |
| 38 | Eksport do Obsidiana | nowa | po oddaniu |
| 63 | Kierunek: wsparcie tworzenia storek | zaplanowana (8–10) | zamknąć jako zrobione (iteracje 8–10) |
| 64 | Kreator na osobnej stronie | zaplanowana (9) | zamknąć — zrobione w iteracji 9 (uwaga 77) |
| 69 | Długie transkrypty (okna) | nowa | iteracja 14 (transkrypty Teams będą dłuższe) albo po oddaniu |
| 70 | DOCX i PDF jako źródła | nowa | po oddaniu |
| 71 | Filtr historii człowiek / AI | nowa | zamknąć — zrobione (uwaga 112) |
| 72 | Ocena ekstrakcji — reszta (nagrania dla 6 transkryptów) | częściowo | pakiet A (zestaw 09) — sprawdzić po scaleniu |
| 73 | Odpowiedzi na pytania jako czwarty rodzaj propozycji | nowa | razem z pakietem B |
| 82 | Progi oceny ekstrakcji | nowa | po pakiecie A, decyzja Jakuba (liczby) |
| 83 | Wiele uruchomień Gemini, rozrzut | nowa | częściowo w skrypcie porównania (it. 11); reszta po oddaniu |
| 84 | Eksport ocen z aplikacji | nowa | po oddaniu |
| 87 | Pytania do biznesu dla storki z kryterium-założenia | nowa | po oddaniu (nowa akcja) |
| 88 | Poprawka storki po zmianie reguły (AI) | nowa | po oddaniu |
| 89 | Podział storki, scenariusze testowe, reguły jakości zespołu | nowa | iteracja 16 (scenariusze z AC), reszta po oddaniu |
| 90 | Ręczny test na prawdziwym Gemini i faktyczny limit | nowa (Jakub) | przed oddaniem — potrzebne do demo |
| 92 | Ewaluacje dla skilli gap/quality/consistency | zaplanowana | iteracja 16 |
| 94 | „Zaproponuj regułę (AI)” | nowa | po oddaniu |
| 95 | Opis adapterów Bedrock i Vertex | nowa | po oddaniu |
| 96 | Porównanie Flash i Flash-Lite (Jakub, z kluczem) | nowa (Jakub) | przed oddaniem — wynik do przewodnika |
| 97 | Zmienne Rendera dla routingu (Jakub) | nowa (Jakub) | przed oddaniem — warunek demo z prawdziwym AI |
| 99 | Zapasowy dostawca na demo | backlog | bez zmian (D-16) |
| 122 | Wybór, co i gdzie publikować w Confluence | backlog | iteracja 14 (integracje) |
| 125 | Pakiet A jakości ekstrakcji | zrobiona (PR 49) | bez zmian |
| 126 | Pakiet B (powiąż z istniejącym, pytania procesu) | backlog | po oddaniu albo po iteracji 14 — decyzja Jakuba |
| 127 | Pakiet C (trzy wywołania modelu) | backlog | po oddaniu |

Statusy w tabeli backlogu (`docs/iteracje.md`) zmienione zgodnie z tą kolumną po akceptacji Jakuba (2026-12-20). Uwaga 125 (pakiet A) — zrobiona w PR 49.
