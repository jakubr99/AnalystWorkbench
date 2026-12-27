# Lista kontrolna przed oddaniem (dla Jakuba)

Zbiera otwarte wpisy backlogu, które wymagają Twojego działania (82, 90, 96, 97) i kroki przygotowania demo. Odhaczaj w PR albo lokalnie.

## A. Repozytorium

- [x] Scalone PR iteracji 17 i 18 oraz późniejsze poprawki (do PR 92).
- [ ] Wersja na `main` = 0.19.3, `CHANGELOG.md` bez „Niewydane”.
- [ ] CI na `main` zielone (backend, frontend, e2e w 3 częściach, Docker).

## B. Render (demo)

- [ ] Usługa wstała po scaleniu, stopka pokazuje `v0.19.3`.
- [ ] `AWB_DEMO_PASSWORD` i `AWB_GUEST_PASSWORD` ustawione; prowadzący dostaje osobno (nie przez repozytorium) login `guest` i hasło gościa.
- [ ] Po ocenie: `AWB_GUEST_PASSWORD` zmienione lub usunięte.
- [ ] **Uwaga 97 — routing modeli** (wymagane — demo HIPO idzie na prawdziwym Gemini): `AWB_AI_MODEL_LARGE`, `AWB_AI_MODEL_MEDIUM`, `AWB_AI_MODEL_SMALL`, `AWB_AI_DAILY_REQUEST_LIMITS`, `AWB_AI_DAILY_REQUEST_LIMIT`, `AWB_AI_EXTRA_PRICES` — wartości w `docs/iteracje.md`, wiersz 97. Nazwy modeli sprawdź w Google AI Studio (zmieniają się).
- [ ] Prawdziwe systemy (decyzja Z18-3, ADR-34): `AWB_AI_PROVIDER=openai` z kluczem Gemini i `AWB_INTEGRATIONS_MODE=live` z danymi Atlassian. HIPO przełączony na Atlassian Cloud — w nagłówku **nie ma** paska „Tryb symulacji”; KRED zostaje w symulacji — pasek **jest**.
- [ ] Projekt HIPO zasilony (`docs/demo/hipo-dane-demo.md`, kolejność D7) i przejście `scenariusz-demo.md` od początku do końca.

## C. Prawdziwe AI (uwagi 90 i 96)

- [ ] Próba demo na HIPO dzień przed oddaniem (ok. 5 zapytań Gemini, budżet w `scenariusz-demo.md`), w dniu demo tylko pokaz.

- [x] **Uwaga 90:** jedna akcja każdego rodzaju na prawdziwym Gemini (2026-12-26, Claude): 5 na Renderze w próbie ćwiczeń, 5 na lokalnej kopii HIPO, żeby nie zmieniać HIPO na Renderze. Wszystkie działają — `docs/pomiary/akcje-ai-gemini-2026-12-26.md`. Na Renderze zostaw `AWB_AI_TIMEOUT_S=300` (pierwsza ocena storki trwała 108 s).
- [ ] **Uwaga 90:** sprawdź faktyczny dzienny limit klucza w AI Studio i porównaj z `AWB_AI_DAILY_REQUEST_LIMITS`.
- [x] **Uwaga 96:** porównanie gemini-3.8-flash i gemini-3.5-flash-lite (2026-12-26, Claude): `docs/pomiary/porownanie-modeli.md`. Routing bez zmian — ekstrakcja na dużym modelu (88% wobec 75%). Wniosek dopisany do przewodnika.

## D. Jakość ekstrakcji (uwaga 82)

- [x] Progi akceptacji oceny na zestawie 07–09 przyjęte 2026-12-26: średnia trafność ≥ 85%, każdy transkrypt ≥ 80%, trafne decyzje ≥ 85%, wymyślone wymagania ≤ 1 i przejrzane ręcznie — `docs/pomiary/akcje-ai-gemini-2026-12-26.md`, sekcja 3. Kryterium w dokumentacji, bez blokady w kodzie.

## E. Materiały

- [x] Przegląd aplikacji przez Jakuba przed oddaniem (2026-12-27); uwagi poprawione w 0.19.3.
- [ ] Przewodnik w aplikacji (`/przewodnik`): przejdź sam krótką ścieżkę z części I (ćwiczenia 1–3, ok. 15 minut, na HIPO; 2 zapytania do Gemini i jeden zapis do prawdziwej Jiry; wszystkie 12 ćwiczeń: 5–6 zapytań, jeden zapis do Jiry i jeden do Confluence) i przejrzyj część II.
- [ ] W projekcie HIPO na demo Mateusz Nowak jest liderem zespołu i działa konto „Administrator systemu” — na tych osobach opiera się instrukcja.
- [x] Próba wszystkich 12 ćwiczeń na prawdziwych systemach (2026-12-26, przez Claude): 6 zapytań do Gemini, po jednym zapisie do Jiry i Confluence. Efekty próby cofnięte tego samego dnia. Wynik w `docs/iteracje.md`.
- [x] Usuń ręcznie zgłoszenie HIPO-19 w Jirze i stronę „Pytania do biznesu — Kredyt hipoteczny” w Confluence (ślady próby; usunięte przez Jakuba 2026-12-26).
- [x] Dane testowe w HIPO wyczyszczone (2026-12-26): pojęcie T-01 zarchiwizowane, „testowy szablon” wycofany, testowy dopisek usunięty z HIPO-8 w Jirze.
- [ ] Usuń ręcznie w Jirze zgłoszenia z ostatnich testów (np. [HIPO-20](https://jakubrojek.atlassian.net/browse/HIPO-20)).
- [ ] Tuż przed oddaniem sprawdź, czy propozycja zmiany R-H01 nadal czeka w skrzynce. Jeśli ktoś ją przyjął, prowadzący pójdzie drogą z podpowiedzi (ręczna zmiana progu).
- Slajdów nie robimy (2026-12-26): materiałem dla prowadzącego jest przewodnik w aplikacji (`/przewodnik`). `prezentacja.md` zostaje jako konspekt, jeśli będziesz omawiać projekt na żywo.
- [ ] Link do repozytorium (publiczne) i do demo z hasłem przygotowany dla prowadzącego.
