# Testy, CI i wydania

## Backend (`backend/tests/`)

- **Prawdziwy PostgreSQL** (`awb_test`), bez mockowania bazy. `conftest.py` na starcie sesji robi `alembic downgrade base` → `upgrade head`, po każdym teście czyści tabele (`TRUNCATE … CASCADE`).
- Testy przez API (`TestClient`), w imieniu konkretnego użytkownika: fikstura `owner`, `as_user("email")` → obiekt `Api` z metodami `get/post/patch/put/delete(path, expected_status, json=…)`.
- Fikstury `workspace`/`project` zakładają też zespół przypisany do projektu (ADR-18) — użytkownik w teście jest jego liderem; dostęp do przestrzeni wynika z zespołu. Scenariusze zespołów i wycofywania: `test_iteration7.py`.
- Gotowe fikstury danych: `workspace`, `project`, `process` (kroki S1–S3), `make_artifact(key, type=…)`. Od iteracji 9 `make_artifact` daje storce minimum wymagane do weryfikacji (treść „Jako… chcę… aby…” i jedno kryterium), żeby testy przepływu statusów nie zatrzymywały się na ADR-23; testy braków podają treść i kryteria jawnie.
- Nowy endpoint testuj także pod kątem uprawnień (rola za niska → 403, obca przestrzeń → 404) i wpisu w historii, jeśli zmiana ma być w niej widoczna.
- Pliki: tematyczne (`test_requirements_model.py`, `test_organization.py`, `test_seed.py`…) i per iteracja (`test_iterationN.py`). Nowe testy funkcji dopisuj do pliku tematycznego, jeśli taki istnieje; `test_iterationN.py` tylko dla przekrojowych scenariuszy iteracji.
- Iteracja 9: `test_iteration9.py` (szablony: uprawnienia, unikalność nazwy, wycofanie; wymuszanie przed weryfikacją i zatwierdzeniem; `story-check`: gotowość, niejednoznaczne słowa, odwołania do biblioteki, podobne storki).
- Iteracja 10: `test_iteration10.py` (asystent w edytorze: ocena A-01 = 62 zgodna z przykładem, bramka dla pustej storki i oceny bez kryteriów, pamięć wyników i `force`, dzienny limit z ponowieniami, decyzje o propozycjach `draft_change`, wersja z `ai_operation_id`, maskowanie, uprawnienia). Dostawca symulowany zwraca nagrania dla A-01 i heurystykę dla szkiców — testy nie zużywają limitu.
- Iteracja 14: `test_iteration14.py` (22 testy: propozycje z Jiry i słownik kroków, zmiany i konflikty w skrzynce, trzy decyzje w konflikcie, odrzucona wersja nie wraca, kolejka wysyłki z ponawianiem 1/5/15/60 min i stanem „błąd — ponów ręcznie”, jedno otwarte zadanie na przedmiot, publikacja zestawień i miejsca, ustawienia (lider zespołu), strona Confluence jako źródło, uprawnienia, dane demo integracji; migrację w górę i w dół sprawdza start sesji w `conftest.py`). Wątku roboczego w testach nie ma — test opróżnia kolejkę wysyłki przez `outbox.run_due(session)` (pomocnik `run_outbox()`); symulacja bez opóźnień.
- Iteracja 15: `test_iteration15.py` (36 przypadków, **bez sieci**: ADF i `storage`, adres tylko `*.atlassian.net`, błędy HTTP po polsku bez tokenu, odczyt z JQL i stronicowanie, tworzenie i aktualizacja Story, własne pole kryteriów, Confluence — przestrzenie, strony, tylko strony przestrzeni projektu, stronicowanie kursorem; przełączanie trybu projektu i jego blokady, uprawnienia, klucz Jiry, „Sprawdź połączenie”, test kontraktu przepływu na symulacji i na adapterach REST, `Retry-After` w kolejce, nieznany tryb w konfiguracji). **Atrapa Atlassian:** `tests/atlassian_fake.py` podstawia `httpx.MockTransport` w `integrations/atlassian/http.py` (`TRANSPORT`) i odtwarza zachowanie Jiry i Confluence w pamięci; odpowiedzi wzorcowe w `tests/fixtures/atlassian/` (kształty z dokumentacji Atlassian, dane fikcyjne; opis w README katalogu). CI nigdy nie łączy się z prawdziwym Atlassian.
- Iteracja 17: `test_iteration17.py` (na danych HIPO: „Dostosuj do zmiany” z bramką bez zmian w powiązanych elementach, pytania do storki i tryb Compliance — adresaci ze słownika, bez duplikatów i przesądzeń przepisów, propozycje widoczne tylko w projekcie storki, scenariusze testowe z bramką bez kryteriów, kroki dla propozycji z Jiry — skrypt przed AI, brak zapytania gdy skrypt dopasował wszystko, jedna paczka, pamięć wyników; treść elementu biblioteki z kandydata; uprawnienia) oraz **ocena skilli bez modelu** (`app.ai.evaluate_skills`): wynik wzorcowy z `examples/kredyt-gotowkowy/wyniki/` spełnia zestaw z `ocena-skilli/`, a wynik z usuniętą sprawą i przesądzeniem przepisu — nie.
- Iteracja 18: `test_iteration18.py` (komunikat o zmianie: treść i adresaci, brak zależnych, ukrywanie innych projektów; warsztat HIPO z nagraniem — 5 propozycji, przyjęcie N-03 oznacza H-01 „Do aktualizacji”; przedrostek klucza storki projektu).
- Integracje: `test_integrations.py` (przegląd systemów, przekazanie storki do Jiry, wysyłanie i przyjmowanie zmian, konflikt i `force`, import, publikacja w Confluence, awaria na żądanie i losowa, tryb `off`, uprawnienia, zgodność parserów z transkryptami z `examples/`). `conftest.py` ustawia `AWB_INTEGRATIONS_MOCK_LATENCY_MS=0` i `AWB_INTEGRATIONS_MOCK_FAILURE_RATE=0`, żeby testy były szybkie i powtarzalne.
- Źródła w Markdown z Worda (ADR-22): `test_sources_markdown.py` (zdejmowanie znaczników pandoc, wypowiedzi, czat i notatki, maskowanie uczestników z metryczki, podgląd przed importem bez zapisu, ręczne dopisanie osób); fikstura `backend/tests/data/transkrypt-markdown-pandoc.md` (fikcyjny transkrypt w układzie eksportu pandoc).
- Iteracja 8: `test_iteration8.py` (parsowanie i maskowanie, walidacja cytatów, spójność skilla i nagrań z przykładami, adapter Anthropic na fałszywych odpowiedziach HTTP — bez prawdziwego wywołania, koszt, duplikat źródła, uprawnienia, ekstrakcja z nagrania i decyzje, decyzja komitetu → „Do aktualizacji”, operacja w toku i przerwana, potwierdzenie kosztu, wycofanie źródła). `conftest.py` ustawia `AWB_AI_PROVIDER=simulated` i `AWB_AI_WORKER=false` — wątku roboczego w testach nie ma, test sam woła `run_next_operation` na prawdziwej bazie.
- Jakość ekstrakcji (ADR-24): `test_ocena_ekstrakcji.py` (zestaw testowy zgodny z kopią w aplikacji, wzorcowe nagrania spełniają oczekiwania, ocena wykrywa błędy z analizy eksperckiej i przy zmienianej decyzji, CLI, walidacja: status ustalenia, kryteria z cytatem, scalenie aktualizacji, ocena i przebieg w operacji na symulacji). Fixtury: `backend/tests/data/07-wynik-odtworzony-z-analizy.json` (wynik odtworzony z tekstu analizy eksperckiej — **nie** surowy wynik Gemini; ocena 56%) i `08-wynik-bledny.json`.
- **Zestaw testowy oceny:** `examples/kredyt-gotowkowy/ocena-ekstrakcji/` (transkrypty 07 i 08 oraz `*-oczekiwane.json`, opis w README tego katalogu); kopia w `backend/app/integrations/mock_data/ocena/` musi być identyczna (pilnuje test — zmieniając plik, zmień oba). **CLI oceny** (katalog `backend/`): `uv run python -m app.ai.evaluate WYNIK.json OCZEKIWANE.json [--md raport.md] [--json]`. W aplikacji ocena liczy się sama po ekstrakcji transkryptu z zestawu.
- Liczenie prób (zużycie AI): `test_usage_attempts.py` (nieudane, zapasowe i przerwane próby; panel — `test_iteration11.py`).
- Adapter zgodny z OpenAI: `test_ai_openai_compat.py` (fałszywe odpowiedzi HTTP, bez prawdziwego wywołania: tryby `json_schema`/`json_object`, ponowienia przy 429/5xx, limit dzienny, domyślne adresy, koszt 0 w darmowym planie).
- Uruchomienie: `uv run pytest` (cały zestaw), `uv run pytest tests/test_x.py -k nazwa` (wybrane).

- Iteracja 11: `test_iteration11.py` (routing modeli, limity per model, zapasowy dostawca i zgoda, panel `ai-usage` z uprawnieniami) oraz **test kontraktu adapterów** na nagraniach w `backend/tests/data/kontrakt-dostawcow/` (`gemini.json`, `mistral.json`, `openai.json`): wzorcowe odpowiedzi w formacie dostawców, nie prawdziwe wywołania — sprawdzają, że adapter poprawnie czyta odpowiedź, tokeny i błędy. **Porównanie modeli (`app.ai.compare`) nigdy nie działa w CI** (koszt, limity, niestabilność); uruchamia je ręcznie człowiek, zob. `docs/pomiary/README.md`.

- **Konta testowe (ADR-32):** logowanie nieznanym adresem nie zakłada konta. Klient `Api` z `conftest.py` sam zakłada konto przez `ensure_user(email)`; osoby dodawane do zespołu po adresie (`add_member`, lider w `POST /teams`) też trzeba wcześniej założyć — `ensure_user`.

## End-to-end (`frontend/e2e/`)

- **Konta testowe (ADR-32):** adresy spoza danych przykładowych zakładaj przez `ensureUser(request, email, nazwa)` z `e2e/helpers.ts` (administrator `admin@bank.example.com`).

- Playwright startuje prawdziwy backend na porcie 8765: migracje od zera, dane przykładowe (`AWB_SEED_ON_START`), zbudowany front. Wymaga `npm run build` przed uruchomieniem.
- Jeden plik na iterację: `iteracja-N.spec.ts`, nazwy testów po polsku z numerami uwag z `docs/iteracje.md`.
- Logowanie: `loginAs(page, email)` ustawia `localStorage["awb.userEmail"]`. Użytkownicy demo: `admin@bank.example.com` (administrator systemu, poza zespołem), `lider@bank.example.com` (lider zespołu), `analityk.a|b|c@bank.example.com` (analitycy).
- Scenariusz iteracji 7: `iteracja-7.spec.ts` (zespoły, wycofywanie, usuwanie kroku, użytkownik bez dostępu).
- Lokatory po rolach i polskich nazwach (`getByRole("button", { name: "…" })`) — zmiana tekstu w interfejsie wymaga zmiany testu.
- Testy działają kolejno na jednej bazie (`workers: 1`) — test nie może zakładać czystego stanu po poprzednich testach w pliku; korzysta z danych przykładowych albo tworzy własne z unikalnym kluczem.
- **Zrzuty ekranu:** `AWB_SCREENSHOTS=<repo>/docs/zrzuty/iteracja-N npx playwright test e2e/iteracja-N.spec.ts --trace off` — funkcja `shot()` zapisuje tylko, gdy katalog kończy się na `iteracja-N`. Skala 2×.
- Źródła w Markdown: `zrodla-markdown.spec.ts` (podgląd przed importem z ostrzeżeniami, wypowiedzi, czat i notatki, maskowanie uczestników).
- Scenariusz iteracji 9: `iteracja-9.spec.ts` (kreator, szkic po odświeżeniu, szablon, blokada weryfikacji, odwołanie „#”, storka z odpowiedzi, szablony, ekran Zespół); zrzuty w `docs/zrzuty/iteracja-9/`. Scenariusze edycji storek z wcześniejszych iteracji korzystają z kreatora (adres `/storka/:id/edycja`).
- Scenariusz iteracji 11: `iteracja-11.spec.ts` (model i poziom przy akcji, limit modelu, zgoda na zapasowego dostawcę, ekstrakcja po limicie, panel „Zużycie AI” lidera); `playwright.config.ts` ustawia `AWB_AI_SECONDARY_*` na zapasowego dostawcę w symulacji; zrzuty w `docs/zrzuty/iteracja-11/`.
- Scenariusz iteracji 12: `iteracja-12.spec.ts` (pulpit lidera i rozwijane listy, sprinty projektu: kolejne sprinty, cel, wcześniejsze zamknięcie i ponowne otwarcie nowego sprintu, okno zamknięcia Sprintu 4 bez zatwierdzenia, „Moje terminy” analityka, termin ręczny w kreatorze); zrzuty w `docs/zrzuty/iteracja-12/`. Pliki e2e uruchamiają się alfabetycznie (`iteracja-12` przed `iteracja-2`), więc scenariusz nie zamyka sprintów z danych przykładowych — dodaje własne (10, 11).
- Scenariusz iteracji 10: `iteracja-10.spec.ts` (A-01: ocena 62, wynik z pamięci, kryteria ze statusem, przyjmij / popraw / odrzuć, zapis „z pomocą AI”; nowa storka ze szkicu i „Jak widzi model”; blokada po wyczerpaniu limitu — odpowiedź `/ai/usage/today` podstawiona w teście); zrzuty w `docs/zrzuty/iteracja-10/`. Test przewodnika (`przewodnik.spec.ts`) liczy wiersze ADR — przy nowym ADR zmień liczbę.
- Scenariusz iteracji 8: `iteracja-8.spec.ts` (przykładowy transkrypt → „Jak widzi model” → ekstrakcja → skrzynka propozycji: akceptuj, popraw, odrzuć, zbiorczo → Pochodzenie w panelu storki); działa w trybie symulacji AI (domyślnym), więc nie potrzeba klucza. Zrzuty: `docs/zrzuty/iteracja-8/`.
- Jakość ekstrakcji: `zrodla-ocena-ekstrakcji.spec.ts` (przebieg ustaleń i ocena przy źródle, statusy i zmiany w aktualizacji w skrzynce); zrzuty: `docs/zrzuty/jakosc-ekstrakcji/`.
- Integracje (ADR-21): `zz-integracje.spec.ts` (nie jest numerowany iteracją; prefiks `zz-`, bo uruchamia się jako ostatni — dodaje storki do danych przykładowych, na których liczą wcześniejsze scenariusze); zrzuty: `AWB_SCREENSHOTS=<repo>/docs/zrzuty/integracje` — `shot()` zapisuje, gdy katalog kończy się na `integracje`. W e2e działa symulacja z domyślnym opóźnieniem (300 ms). Od iteracji 14 plik jest przepisany na skrzynkę i kolejkę (2 scenariusze); zrzuty w `docs/zrzuty/integracje/` odświeżone (04, 05, 06-awaria-confluence-kolejka). `zz-porownanie.spec.ts` sam powiązuje stronę „Słownik pojęć” z własnym elementem przez API — nie zależy od innych plików.
- Scenariusz iteracji 15: `iteracja-15.spec.ts` (3 scenariusze: administrator — tryb integracji w Ustawieniach i „Sprawdź połączenie”; lider — klucz projektu w Jirze; projekt na Atlassian Cloud — znaczniki, prawdziwe adresy, brak przycisków symulacji). E2E nie łączy się z Atlassian — odpowiedzi serwera dla ostatniego scenariusza są podstawiane w przeglądarce (`page.route`), tak powstał też zrzut 03; zrzuty w `docs/zrzuty/iteracja-15/`.
- Scenariusz oddania (iteracja 18): `scenariusz-oddania.spec.ts` — cały przebieg demo na HIPO: transkrypt warsztatu z Teams („HIPO: nieruchomość, wycena i LTV”) → 5 propozycji → skrzynka → H-01 „Do aktualizacji” → „Dostosuj do zmiany (AI)” → „Przekaż do Jiry” → R-H01 „Wpływ zmiany” → „Komunikat o zmianie”. Zrzuty: `AWB_SCREENSHOTS=<repo>/docs/zrzuty/oddanie`.
- Scenariusz iteracji 14: `iteracja-14.spec.ts` (3 scenariusze: ustawienia i pobranie z Jiry do skrzynki, konflikt i rozstrzygnięcie, kolejka wysyłki z ponawianiem, źródło z Confluence, okno publikacji). Zasada dla testów integracji: nie zakładaj numerów nowych zgłoszeń (KRED-xxx — numeracja zależy od kolejności testów) i wybieraj elementy w liście „Elementy w Jirze/Confluence/Teams”; listitem kolejki wysyłki też jest `listitem`, więc zawężaj selektor do właściwej listy.
- **Instrukcja z przewodnika:** `zzz-przewodnik-instrukcja.spec.ts` przechodzi ćwiczenia z `src/guide/walkthrough.ts`. Zmiana nazwy przycisku wymaga poprawki kroku i testu. Wszystkie ćwiczenia idą na HIPO (w teście w symulacji). Prefiks `zzz-`, bo zmienia R-H01 i T-LTV oraz dodaje storki. Obrazy przewodnika generuj z `LANGUAGE=pl`, żeby pola dat miały polski format.
- **Stabilność:** po `page.goto("/")` zawsze `await settle(page)` (`e2e/helpers.ts`) — aplikacja przekierowuje „/” → przestrzeń → projekt → proces i pobiera dane; kliknięcie w trakcie przekierowania bywało nadpisywane (losowe porażki w CI). Przekierowanie przenosi parametry adresu z chwili renderu, więc np. „Zamknij” panel otwarty linkiem `?a=…` przed końcem przekierowania otwierało panel ponownie; `settle` czeka więc aż adres wyjdzie poza przystanki „/”, „/w/<id>”, „/w/<id>/p/<id>”. Także po `goto` z parametrami (`/?a=…`). Limit `expect` to 10 s. Nie naprawiaj niestabilnego testu podnoszeniem limitu — znajdź, na co test nie czeka (przekierowanie, odpowiedź sieci, stan z poprzedniego testu).
- **Podział na części w CI:** pliki `e2e/*.spec.ts` dzielą się na 3 części, więc plik nie może zależeć od danych z innego pliku (poza kolejnością w obrębie części); sprawdź lokalnie `npx playwright test --trace off --shard=N/3` dla N = 1, 2, 3.
- Lokalnie w sesji Claude: `PW_CHROMIUM_PATH=/opt/pw-browsers/chromium`.

## CI (`.github/workflows/ci.yml`)

| Zadanie | Sprawdza |
|---|---|
| Backend | `ruff check`, `ruff format --check`, `pytest` na `pgvector/pgvector:pg16`, aktualność `openapi.json` |
| Frontend | aktualność `schema.ts`, `eslint src e2e`, `npm run build` (typy + budowa) |
| E2E | Playwright na Chromium, 3 równoległe części (`--shard=N/3`, każda z własną bazą i serwerem); zrzuty jako artefakty `zrzuty-ekranu-N`, a przy porażce `e2e-porazki-N` (zrzut ekranu z miejsca błędu) |
| Docker | `docker build` całego obrazu |

**Zmiany tylko w dokumentacji.** Zadanie „Rodzaj zmian” sprawdza, co zmienia pull request. Jeśli wszystkie zmienione pliki to `*.md` lub `docs/**`, zadania Backend, Frontend, E2E i Docker są pomijane (w GitHubie widać je jako „skipped”, co nie blokuje merge, także gdy są wymaganymi kontrolami). Wyjątek: `CHANGELOG.md` — test backendu porównuje jego wersję z kodem, więc taka zmiana uruchamia pełne CI. Push na `main` zawsze uruchamia wszystko.

Zmiany w CI, `Dockerfile`, `docker-compose.yml`, `render.yaml` — tylko po zgodzie użytkownika.

## Środowisko i hooki Claude Code

- `scripts/dev-setup.sh` — idempotentne przygotowanie środowiska (baza, rola i bazy `awb`/`awb_test`, `vector`, `uv sync`, `npm ci` tylko gdy zmienił się `package-lock.json`). Kończy się kodem 0 i wypisuje, czego nie udało się zrobić.
- `.claude/settings.json` — hook `SessionStart` (tylko w sesji w chmurze, `CLAUDE_CODE_REMOTE=true`) uruchamia skrypt; hook `PostToolUse` po każdej edycji uruchamia `.claude/hooks/format-after-edit.sh` (`ruff format` + `ruff check --fix` dla `backend/**/*.py`, `eslint --fix` dla `frontend/**/*.ts(x)` poza `src/api/schema.ts`). Zezwolenia obejmują polecenia testów i budowy oraz edycję `docs/**` i przewodnika; zmiany CI i plików wdrożenia wymagają potwierdzenia; force push jest zablokowany.
- Docker w sesji w chmurze zwykle się nie zbuduje (brak sieci w obrazie przez proxy) — obraz sprawdza CI.

## Przed PR do przeglądu

1. `uv run ruff check app tests && uv run ruff format app tests && uv run pytest`
2. kontrakt API aktualny (zob. `konwencje-api.md`)
3. `npm run build && npx eslint src e2e`
4. `npx playwright test --trace off` (całość) + zrzuty nowej iteracji — w trakcie pracy tylko pliki dotknięte zmianą
5. `docker build --network host .` (w sesji w chmurze — CI)

Agent `weryfikator` robi kroki 1–3 i dotknięte e2e w trybie szybkim, a całość w trybie pełnym.

## Wersje i wydania

- `MAJOR.MINOR.PATCH`: MINOR rośnie z każdą iteracją, PATCH przy poprawkach między iteracjami, 1.0.0 = pierwsza wersja produkcyjna. Wersja widoczna w stopce.
- Zmiana wersji w trzech miejscach: `backend/pyproject.toml`, `backend/app/__init__.py`, `frontend/package.json`; potem `uv lock` i `npm install --package-lock-only`.
- Wpis w `CHANGELOG.md` (po polsku, z punktu widzenia użytkownika), wiersz w `docs/iteracje.md` i sekcji 11 dokumentu głównego.
- Merge do `main` wykonuje użytkownik; Render wdraża automatycznie.

- Scenariusze `poprawki-testu-dema.spec.ts` zmieniają dane demo (R-01, nowe pojęcia i pytanie), więc muszą biec po `iteracja-*.spec.ts` (kolejność alfabetyczna).
