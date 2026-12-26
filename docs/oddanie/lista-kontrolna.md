# Lista kontrolna przed oddaniem (dla Jakuba)

Zbiera otwarte wpisy backlogu, które wymagają Twojego działania (82, 90, 96, 97) i kroki przygotowania demo. Odhaczaj w PR albo lokalnie.

## A. Repozytorium

- [ ] Scalone PR iteracji 17 i 18 w kolejności z raportu (72 → 73 → 74 → 75 → C → D; 76 niezależnie).
- [ ] Wersja na `main` = 0.19.2, `CHANGELOG.md` bez „Niewydane”.
- [ ] CI na `main` zielone (backend, frontend, e2e w 3 częściach, Docker).

## B. Render (demo)

- [ ] Usługa wstała po scaleniu, stopka pokazuje `v0.19.2`.
- [ ] `AWB_DEMO_PASSWORD` ustawione; hasło przekazane prowadzącemu osobno (nie w repozytorium).
- [ ] **Uwaga 97 — routing modeli** (wymagane — demo HIPO idzie na prawdziwym Gemini): `AWB_AI_MODEL_LARGE`, `AWB_AI_MODEL_MEDIUM`, `AWB_AI_MODEL_SMALL`, `AWB_AI_DAILY_REQUEST_LIMITS`, `AWB_AI_DAILY_REQUEST_LIMIT`, `AWB_AI_EXTRA_PRICES` — wartości w `docs/iteracje.md`, wiersz 97. Nazwy modeli sprawdź w Google AI Studio (zmieniają się).
- [ ] Prawdziwe systemy (decyzja Z18-3, ADR-34): `AWB_AI_PROVIDER=openai` z kluczem Gemini i `AWB_INTEGRATIONS_MODE=live` z danymi Atlassian. HIPO przełączony na Atlassian Cloud — w nagłówku **nie ma** paska „Tryb symulacji”; KRED zostaje w symulacji — pasek **jest**.
- [ ] Projekt HIPO zasilony (`docs/demo/hipo-dane-demo.md`, kolejność D7) i przejście `scenariusz-demo.md` od początku do końca.

## C. Prawdziwe AI (uwagi 90 i 96)

- [ ] Próba demo na HIPO dzień przed oddaniem (ok. 5 zapytań Gemini, budżet w `scenariusz-demo.md`), w dniu demo tylko pokaz.

- [ ] **Uwaga 90:** jedna akcja każdego rodzaju na prawdziwym Gemini, na HIPO (na KRED AI jest symulowane) (ekstrakcja, ocena, kryteria, szkic, pytania, obszary, scenariusze, dostosowanie, kroki, treść reguły). Zanotuj w `docs/iteracje.md`, co nie zadziałało.
- [ ] **Uwaga 90:** sprawdź faktyczny dzienny limit klucza w AI Studio i porównaj z `AWB_AI_DAILY_REQUEST_LIMITS`.
- [ ] **Uwaga 96:** porównanie modeli: `cd backend && uv run python -m app.ai.compare <model1> <model2> --md ../docs/pomiary/porownanie-modeli.md` (z kluczem w zmiennej środowiska, nie w pliku). Wynik dopisz do przewodnika (rozdział 7, „Ryzyka”) — mogę to zrobić po Twoim uruchomieniu.

## D. Jakość ekstrakcji (uwaga 82)

- [ ] Ustal progi akceptacji oceny na zestawie testowym, np. trafne decyzje ≥ 80%, wymyślone wymagania = 0, duplikaty ≤ 1. Dziś ocena tylko pokazuje wynik. Rekomendacja: zapisać progi jako kryterium w dokumentacji (bez blokady w kodzie przed oddaniem).

## E. Materiały

- [ ] Przewodnik w aplikacji (`/przewodnik`): przejdź sam krótką ścieżkę z części I (ćwiczenia 1–3, ok. 15 minut, na HIPO; 2 zapytania do Gemini i jeden zapis do prawdziwej Jiry; wszystkie 12 ćwiczeń: 5–6 zapytań, jeden zapis do Jiry i jeden do Confluence) i przejrzyj część II.
- [ ] W projekcie HIPO na demo Mateusz Nowak jest liderem zespołu i działa konto „Administrator systemu” — na tych osobach opiera się instrukcja.
- [x] Próba wszystkich 12 ćwiczeń na prawdziwych systemach (2026-12-26, przez Claude): 6 zapytań do Gemini, po jednym zapisie do Jiry i Confluence. Efekty próby cofnięte tego samego dnia. Wynik w `docs/iteracje.md`.
- [x] Usuń ręcznie zgłoszenie HIPO-19 w Jirze i stronę „Pytania do biznesu — Kredyt hipoteczny” w Confluence (ślady próby; usunięte przez Jakuba 2026-12-26).
- [x] Dane testowe w HIPO wyczyszczone (2026-12-26): pojęcie T-01 zarchiwizowane, „testowy szablon” wycofany, testowy dopisek usunięty z HIPO-8 w Jirze.
- [ ] Tuż przed oddaniem sprawdź, czy propozycja zmiany R-H01 nadal czeka w skrzynce. Jeśli ktoś ją przyjął, prowadzący pójdzie drogą z podpowiedzi (ręczna zmiana progu).
- [ ] Slajdy wg `prezentacja.md` (opcjonalnie: poproś o wersję PowerPoint jako osobne zadanie).
- [ ] Link do repozytorium (publiczne) i do demo z hasłem przygotowany dla prowadzącego.
