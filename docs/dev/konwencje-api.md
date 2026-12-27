# Konwencje API

Dotyczy `backend/app/api/` i `backend/app/schemas/`. Kontrakt OpenAPI jest generowany z kodu i jest źródłem typów frontu (ADR-10).

## Ścieżki

- Prefiks `/api/v1`; wyjątek: `/health` (dla hostingu).
- Zasoby w liczbie mnogiej, po angielsku, `snake_case` w parametrach: `/projects/{project_id}/artifacts`.
- Tworzenie w kontekście rodzica (`POST /projects/{id}/artifacts`), operacje na zasobie po jego id (`PATCH /artifacts/{id}`).
- Akcje domenowe, które nie są zwykłą zmianą pola, jako podzasób z `POST`: `/artifacts/{id}/review`, `/artifacts/{id}/status`, `/artifacts/{id}/extract-rule`.
- Słowniki: `GET /dictionaries/<nazwa>`.
- Każdy router ma polski `tags=[...]`; endpointy, których nazwa nie jest oczywista, mają polskie `summary=`.

## Metody i kody

| Operacja | Metoda | Kod |
|---|---|---|
| Odczyt | `GET` | 200 |
| Utworzenie | `POST` | **201** (`status_code=status.HTTP_201_CREATED`) |
| Zmiana częściowa | `PATCH` z `body.model_dump(exclude_unset=True)` | 200 |
| Ustawienie (idempotentne) | `PUT` | 200 |
| Usunięcie | `DELETE` | **204** |
| Brak zasobu **lub brak członkostwa w przestrzeni** | — | 404 „Nie znaleziono zasobu.” |
| Za niska rola | — | 403 |
| Naruszenie reguły domenowej (np. niedozwolone przejście statusu, DoR) | — | 409 lub 422 z opisem po polsku |
| Błąd walidacji schematu | — | 422, `detail` po polsku (`api/errors.py` zamienia błędy Pydantic na zdania; podpowiedzi do pól z wzorcem w `PATTERN_HINT`) |

Komunikaty `HTTPException(..., "…")` są **po polsku i dla użytkownika** — front pokazuje `detail` bez zmian (`client.ts` → `ApiError`).

## Uprawnienia

- Zawsze przez `api/deps.py`: `load_project`, `load_process`, `load_step`, `load_artifact` (ładują i sprawdzają rolę) albo `require_role(session, user, workspace_id, Role.x, project_id)`.
- **Dostęp per projekt (ADR-32):** treść z `project_id` (projekt, proces, krok, artefakt projektu, źródło, propozycja, operacja AI, sprint) sprawdza rolę w **zespole projektu** — przekaż `project_id` do `require_role` albo użyj `require_artifact_role(artifact)`; bez `project_id` liczy się rola w przestrzeni (`memberships`, najwyższa z zespołów) — tylko dla elementów wspólnych (`project_id` puste), szablonów i plików. Osoba spoza zespołu projektu → 404. Listy przestrzeni filtrują projekty (`accessible_project_ids`), historia ukrywa wpisy o niedostępnych projektach (`audit_visible_clause`). Elementy niedostępnych projektów w powiązaniach, mapie i wpływie zmiany zwracaj przez `Visibility.summary` (`restricted`, pusty klucz i tytuł, `project_key`). `ProjectOut.my_role` — rola bieżącej osoby w projekcie (dla interfejsu). `GET /workspaces/{id}/members?project_id=` — zespół projektu z rolami w projekcie.
- **Powiązania i zakres (ADR-32):** `DELETE /relations/{id}` — analityk projektu elementu, który zależy (źródła), osoba widząca powiązanie tylko od strony celu → 403. `GET /artifacts/{id}/scope-options` i `POST /artifacts/{id}/scope` (`project_id` albo `null` = cała przestrzeń) — lider zespołu projektu (udostępnia projekt elementu, zawęża projekt docelowy); zawężenie przy powiązaniach z innymi projektami → 409; storki i pytania → 422.
- **Powody „Do aktualizacji”:** `GET /projects/{id}/review-reasons` — dla storek z flagą: element, od którego zależą (relacja `suspect`), wersje „od → do” i pierwsza różnica słów (`change`, np. „60 → 72 miesięcy.”). Element projektu bez dostępu — bez klucza i bez `change` (ADR-32). Skrzynka propozycji przyjmuje filtr `kind` (np. `new_question`).
- **Wersja bazowa zapisu (ADR-37):** `PATCH /artifacts/{id}` przyjmuje `base_version` — wersję, od której zaczęto edycję. Zmiana treści przy innej bieżącej wersji → 409 („Ktoś zapisał w międzyczasie nowszą wersję…”), nic się nie zapisuje; sprawdzenie blokuje wiersz (`FOR UPDATE`). Bez `base_version` (integracje, propozycje) — bez sprawdzenia. Zmiana treści zatwierdzonej storki cofa ją do „do weryfikacji” z osobnym wpisem `artifact.status_changed` (`data.reason = content_changed`, ADR-36).
- **Decyzje zbiorcze w skrzynce:** `POST /projects/{id}/proposals/decisions` — każda pozycja może mieć `step_id` i `story_id` (jak akceptacja pojedyncza); każda karta ma własny punkt zapisu (`SAVEPOINT`), więc błąd jednej nie cofa pozostałych. Odpowiedź `{done: [...], failed: [{id, message}]}`. `ProposalOut.twins` — podobne propozycje nowych elementów z innych źródeł (czekające albo przyjęte).
- **Historia:** `GET /workspaces/{id}/audit` filtruje na serwerze: `actor_id`, `q` (tekst w opisie, ILIKE), `since`, `until`, `project_id` (wpisy projektu i elementów wspólnych, bez innych projektów — `services/access.audit_project_clause`).
- **Trwałe usuwanie (ADR-35):** `DELETE /workspaces/{id}`, `/projects/{id}`, `/processes/{id}` z parametrem `confirm` (nazwa elementu; inna → 422) — tylko administrator, 204; 409, gdy trwa operacja AI albo wysyłka. Podgląd skutków (same liczby, `blocked` — powód blokady): `GET /admin/workspaces|projects|processes/{id}/deletion`. Ślad: `GET /admin/deletions`.
- **Użytkownicy (ADR-32):** `GET/POST /admin/users`, `PATCH /admin/users/{id}`, `POST /admin/users/{id}/deactivate|activate`, `DELETE /admin/users/{id}` — tylko administrator. Usunięcie tylko konta bez śladów pracy (żadnego odwołania w tabelach poza `memberships`/`team_members`), inaczej 409 i dezaktywacja. Dezaktywacja usuwa z zespołów; blokada (409), gdy osoba prowadzi proces, jest jedynym liderem zespołu, ostatnim administratorem albo to własne konto. `PUT /teams/{id}/members` i lider w `POST /teams` przyjmują tylko istniejące, aktywne konto (`user_id` albo `email`), inaczej 404. Logowanie (`X-User-Email`) nieznanym adresem → 403, poza domyślnym użytkownikiem trybu dev i `AWB_ADMIN_EMAILS`.
- Minimalne role: odczyt `viewer`; komentarze i decyzje weryfikacji `contributor`; zmiana modelu wymagań `analyst`; skład zespołu (osoby, role) lider tego zespołu lub administrator — `require_team_manager(team_id)`; zespół widzą jego członkowie i administrator (`load_team`, obcy → 404). Zespoły nie są częścią przestrzeni (ADR-18): `memberships` zmienia wyłącznie synchronizacja, więc nie ma endpointów `PUT/DELETE /workspaces/{id}/members`.
- **Struktura** (tworzenie przestrzeni, zmiany projektów, procesów i kroków) — tylko administrator systemu: `require_admin` (poza przestrzenią) lub `require_structure_admin` (członek bez flagi → 403, obcy → 404). Administrator nie widzi treści przestrzeni, dopóki nie jest jej członkiem (ADR-16).
- **Lider procesu** (`processes.lead_id`, ADR-17, ADR-28): nie jest rolą w zespole — wskazanie wymaga co najmniej analityka i nie nadaje roli lidera zespołu; uprawnienia dotyczą tylko jego procesu (kroki, kandydaci do biblioteki ze storek w jego krokach). Kroki swojego procesu zmienia też on — `require_process_editor` (administrator albo lider tego procesu będący członkiem zespołu projektu; inaczej 403). Samego lidera procesu wskazuje (`PUT /processes/{id}/lead`, body `user_id` — osoba z zespołu projektu) administrator albo lider zespołu projektu (`require_project_team_lead`); nazwę procesu, projekty i przestrzenie nadal zmienia tylko administrator. Usunięcie z zespołu lub obniżenie roli lidera procesu poniżej analityka → 409. Wycofywanie projektów i procesów: `PATCH` z `archived` (nie ma `DELETE`; dziennik jest tylko do dopisywania); listy z `include_archived`. `DELETE /steps/{id}` — lider procesu lub administrator, 409 przy przypiętych artefaktach. Zespoły: `GET /users` (administrator i liderzy zespołów, inaczej 403), `GET/POST /teams`, `GET/PATCH/DELETE /teams/{id}`, `PUT /teams/{id}/members`, `DELETE /teams/{id}/members/{user_id}`; `/auth/dev-users` zwraca `has_access`.
- Endpointy tylko dla administratora mają prefiks `/admin/` lub opis „(administrator)” w `summary`. Rola dla przejść statusów jest w tabelach `services/workflow.py`.

- **Uprawnienia przed walidacją:** endpointy tworzenia przestrzeni, projektów i procesów, zmiany przestrzeni i projektu oraz dodawania członków deklarują sprawdzenie w `dependencies=[Depends(...)]` (`admin_only`, `structure_admin_in_workspace`, `structure_admin_in_project`, `team_manager_in_workspace` z `api/deps.py`) — FastAPI wykonuje je przed walidacją treści, więc brak uprawnień daje 403/404, nie 422. Handler nadal sprawdza uprawnienia sam. Pozostałe endpointy z treścią (np. `PUT /processes/{id}/lead`, kroki) jeszcze nie mają tej zależności — walidacja poprzedza w nich sprawdzenie roli.
- Komunikaty o rolach używają etykiet z interfejsu (`ROLE_LABEL_PL`), nie wartości wewnętrznych.

## Schematy (Pydantic)

- `XCreate` — wejście tworzenia, z ograniczeniami (`Field(min_length=…, max_length=…, pattern=…)`) zgodnymi z długościami kolumn.
- `XUpdate` — wszystkie pola opcjonalne; handler przekazuje tylko ustawione (`exclude_unset=True`).
- `XOut(ORM)` — wyjście, `from_attributes=True`. Pola wyliczane (np. etykiety, liczniki) dodaje handler lub funkcja `_out(...)`.
- Klucz artefaktu: `ArtifactKey` (przycinany, litery/cyfry/`.`/`_`/`-`, do 40 znaków).
- Słowniki jako enumy z `models/enums.py` — w OpenAPI stają się typami (`Schemas["ArtifactStatus"]`).

## Listy i stronicowanie

- `PageDep` (`limit` domyślnie 50, maks. `AWB_API_PAGE_SIZE_MAX` = 200, `offset`).
- Filtry jako parametry zapytania; wielokrotne wartości jako lista (`?type=rule&type=term`), słowo kluczowe Pythona przez alias (`status_` → `status`).

## Zapis i audyt

- Handler nie modyfikuje encji bezpośrednio, jeśli istnieje funkcja serwisu (wersje, historia, propagacja).
- Każda zmiana stanu zapisuje `audit.record(...)` z `action` w formacie `<encja>.<czasownik_w_czasie_przeszłym>` (np. `artifact.updated`, `question.entry_added`, `relation.deleted`) i `summary` po polsku. Dane „było → jest” w `data`. Skrócony opis (`…`) wymaga pełnej treści w `data.full_text`; starsze wpisy bez niej uzupełnia przy odczycie `audit.to_out` (dziennik się nie zmienia).
- Widoczność zależna od roli: propozycje do biblioteki (`reuse-candidates`) — lider zespołu widzi wszystkie, pozostali tylko te ze swoich storek (`owner_id`); zasada w `api/routes/graph.py::_visible_candidates` (ADR-16, uzupełnienie). Odrzucenia (`reuse-dismissals`) są osobiste: ukrywają sugestię tylko odrzucającemu; lista i przywracanie — własne, lider widzi i przywraca wszystkie.
- Akcje systemowe (np. `freshness.flagged`) mają `actor=None`, `actor_type=Origin.system`.

## Integracje (ADR-21)

Router `integrations` (tag „Integracje”). Endpointy:

| Ścieżka | Rola | Zakres |
|---|---|---|
| `GET /projects/{id}/integrations` | czytelnik | systemy, tryb projektu (`mock` / `live` / `off`), dostępność |
| `GET /projects/{id}/integrations/{system}/items` i `/items/{external_id}` (+ `/file`) | czytelnik | lista, podgląd, plik transkryptu |
| `GET /projects/{id}/integrations/links`, `GET /artifacts/{id}/integrations` | czytelnik | powiązania i stan synchronizacji; pole `history` — ostatnie synchronizacje (do 10, z dziennika audytu: kto, kiedy, kierunek i zakres różnic `diff` z chwili synchronizacji), także dla powiązań zsynchronizowanych |
| `POST /projects/{id}/integrations/{system}/items/{id}/link` | analityk | powiązanie elementu z istniejącym artefaktem (import do AWB — tylko przez propozycje i źródła, ADR-30) |
| `DELETE /integrations/links/{id}` | analityk | odłączenie (element w systemie zostaje) |
| `PUT …/simulation/outage`, `POST …/simulation/reset`, `POST …/simulation/remote-change`, `POST …/simulation/remote-delete` (204) | analityk | sterowanie symulacją; tylko w projekcie na symulacji (inaczej 409) |

Kody specyficzne dla integracji (wyjątki `IntegrationError`, komunikat po polsku): **503** — system niedostępny (awaria, losowa awaria; warto ponowić), **422** — system odrzucił dane (walidacja po jego stronie, np. za długi tytuł), **409** — konflikt synchronizacji (zmiany po drugiej stronie; ponowienie z `force: true` tylko po świadomej decyzji), integracje wyłączone lub operacja nieobsługiwana (np. zapis do Teams), storka niezatwierdzona do przekazania do Jiry; 404 — element nie istnieje w systemie; **502** — inny błąd systemu zewnętrznego (domyślny kod `IntegrationError`). Akcje audytu (zapisuje je też wątek kolejki wysyłki i akceptacja propozycji z integracji): `integration.pushed`, `integration.updated`, `integration.pulled`, `integration.imported`, `integration.linked`, `integration.published`, `integration.unlinked`, `integration.simulation_reset` (przywrócenie danych symulacji); w trybie symulacji `summary` kończy się dopiskiem „(symulacja)”, a `data` ma `system`, `external_id`, `simulated`.

### Integracje przez skrzynkę i kolejkę wysyłki (iteracja 14, ADR-30)

Dawne synchroniczne endpointy push / pull / import / publish zostały usunięte w PR 2 iteracji 14 (wysyłka tylko przez kolejkę, przyjmowanie zmian i import przez propozycje). Endpointy (tagi „Integracje”, „Propozycje”, „Źródła”):

| Ścieżka | Rola | Zakres |
|---|---|---|
| `POST /artifacts/{id}/integrations/jira/send` | analityk | zadanie wysyłki storki do Jiry — **202** z zadaniem outboxu |
| `POST /integrations/links/{id}/send` | analityk | zadanie wysyłki zmian powiązanego elementu (202); `force` tylko po świadomej decyzji |
| `POST /projects/{id}/integrations/confluence/publications` | analityk | publikacja w Confluence (202): `subject` = `question_register` / `process_spec` / `collection`, dla zestawienia `kind` (stories / library), `artifact_ids`, `title`; miejsce: `space`, `parent_id`, `parent_title`; `force` |
| `GET /projects/{id}/integrations/outbox` | czytelnik | kolejka wysyłki projektu (ostatnie zadania ze stanem, próbami i błędem) |
| `POST /integrations/outbox/{id}/retry` | analityk | „Ponów teraz”: zadanie w stanie „ponawianie” albo „błąd — ponów ręcznie” wraca do kolejki natychmiast (nie dotyczy „wysłane”) |
| `POST /projects/{id}/integrations/jira/fetch` `{issue_types}` | analityk | pobranie zgłoszeń z Jiry jako propozycje (domyślnie Story, Z14-3) |
| `POST /projects/{id}/integrations/check` | analityk | „Sprawdź zmiany”: propozycje aktualizacji i konfliktów dla powiązań |
| `GET /projects/{id}/integrations/settings`, `PUT …/settings` | czytelnik lub administrator (pole `can_edit`) / **administrator albo lider zespołu projektu** (`load_project_for_lead`; w interfejsie edytuje administrator) | typy zgłoszeń, mapowanie etykieta/komponent → krok, domyślne miejsce publikacji; wpis `integration.settings_changed` |
| `GET /projects/{id}/integrations/confluence/spaces`, `…/spaces/{space}/pages` | czytelnik | przestrzenie i strony nadrzędne do wyboru miejsca; strony do wyboru źródła |
| `POST /projects/{id}/sources/confluence` | analityk | strona Confluence → źródło „dokument” (Markdown ze strukturą nagłówków, `meta.confluence`); duplikat 409 |
| `POST /proposals/{id}/missing-decision` | analityk | element usunięty w systemie (`payload.missing`, uwaga 140): `decision` = `cancel` (anuluj storkę — z „zatwierdzonej”/„przekazanej” przez „w analizie” — i odłącz), `unlink` albo `recreate` (odłącz i nowe zgłoszenie przez kolejkę; tylko zatwierdzone storki). Zwykła akceptacja i `keep-awb` → 422. Odrzucona propozycja nie wraca przy kolejnym sprawdzeniu |
| `POST /proposals/{id}/keep-awb` | analityk | w konflikcie: „Zostaw wersję AWB i wyślij” (propozycja odrzucona + zadanie outboxu z `force`) |

- **202 + zadanie:** wysyłka nie wykonuje się w żądaniu; odpowiedź niesie zadanie (`OutboxJobOut`), a klient odświeża stan powiązań i kolejki. Powiązanie ma pole `pending_job` (otwarte zadanie). Próba drugiego wysłania tego samego przedmiotu przy otwartym zadaniu zwraca istniejące zadanie.
- **Propozycje z integracji:** `ProposalOut` ma `origin` (`ai` / `integration`), `operation_id` (może być `null`), `external_link_id`, `external_ref`; `GET /projects/{id}/proposals` ma filtry `origin` i `system`. `ProvenanceVersionOut` ma `origin`, `operation` (może być `null`), `external_ref`. Akceptacja (`/accept`) propozycji integracji idzie przez `services/integration_proposals.accept`; zasady (nowsza wersja w systemie → `superseded`, 200) jak przy AI.
- **Kody błędów kolejki:** 503 od systemu = ponawianie według harmonogramu, inne błędy systemu (422, 409) kończą zadanie od razu stanem „błąd — ponów ręcznie”; komunikat po polsku w `last_error`.
- **Audyt:** `integration.queued`, `integration.failed` (autor: system), `integration.proposals_created`, `integration.settings_changed`, `integration.conflict_resolved`, `integration.imported` (przyjęcie propozycji z Jiry), `integration.pulled` (przyjęcie zmian z systemu); sukces wysyłki zapisuje dotychczasowe `integration.pushed` / `integration.updated` / `integration.published`.

### Atlassian Cloud i tryb integracji projektu (iteracja 15, ADR-31)

| Ścieżka | Rola | Zakres |
|---|---|---|
| `PUT /projects/{id}/integrations/mode` `{mode: simulation \| atlassian}` | **administrator systemu** (`require_structure_admin`) | przełączenie projektu; 409 z wyjaśnieniem, gdy serwer nie ma `AWB_INTEGRATIONS_MODE=live`, danych połączenia albo projekt ma powiązania, otwarte zadania kolejki lub czekające propozycje z integracji; wpis `integration.mode_changed` |
| `POST /projects/{id}/integrations/check-connection` | administrator systemu i lider zespołu projektu | „Sprawdź połączenie”: lista kontrolna po polsku (`target`, `ok`, `checks[]` z `ok` = true / false / null dla ostrzeżenia); wpis `integration.connection_checked` tylko przy wyniku negatywnym |

- `GET …/integrations/settings` jest dostępne także dla administratora spoza przestrzeni (`load_project_or_admin`) i zwraca `mode` (zapisany wybór), `server_mode`, `effective_mode`, `can_change_mode`, `atlassian_configured`, `atlassian_site`, `mode_blockers` (tylko administrator) oraz `jira_project_key`. `PUT …/settings` (lider) zachowuje tryb; zmiana klucza projektu Jiry przy istniejących powiązaniach z Jirą → 409.
- Konfiguracja serwera: `AWB_INTEGRATIONS_MODE` = `mock` (domyślnie) / `off` / `live`; nieznana wartość → ostrzeżenie w logu i symulacja (serwer się uruchamia). `AWB_ATLASSIAN_BASE_URL`, `AWB_ATLASSIAN_EMAIL`, `AWB_ATLASSIAN_API_TOKEN` (sekret, nigdy w odpowiedziach API), `AWB_ATLASSIAN_TIMEOUT_S` (10), `AWB_JIRA_AC_FIELD` (własne pole kryteriów; puste = sekcja w opisie), `AWB_JIRA_FETCH_LIMIT` (200).
- **Błędy Atlassian** (komunikat po polsku, bez tokenu): 401/403 → **502** `IntegrationAccessDenied` (wygasły token albo brak uprawnień konta; kolejka nie ponawia), 429 i 5xx → **503** z nagłówkiem `Retry-After`, gdy system go podał (kolejka ponawia nie wcześniej), 400 → **422** z polem i powodem, 404 → **404**; brak danych połączenia → **409**.

## Źródła, operacje AI i propozycje (ADR-19, ADR-20)

Routery `sources` (tag „Źródła”), `ai`, `proposals` (tag „Propozycje”). Wycofanie źródła (`POST /sources/{id}/archive`) sprawdza dodatkowo „autor albo lider zespołu” na podstawie członkostwa zwróconego przez `require_role` — wyjątek od samych progów ról. Operacje „w toku” porzucone przez restart lub wycofaną transakcję wątek roboczy co minutę oznacza jako błąd (`fail_stale`, próg 2 × `AWB_AI_TIMEOUT_S`).

- **Operacja długa = 202 + odpytywanie:** `POST /sources/{id}/extract` zwraca **202** z `AiOperationOut` (`queued`); klient odpytuje `GET /ai-operations/{id}` (front co 2 s) do `succeeded` / `failed`. Błąd operacji jest w polu `error`, po polsku. Body: `confirm_estimate` — świadome potwierdzenie kosztu.
- **Kody:** duplikat źródła (ten sam sha256 w projekcie), ekstrakcja już trwa, źródło wycofane, brak potwierdzenia kosztu powyżej `AWB_AI_CONFIRM_ABOVE_TOKENS` przy prawdziwym dostawcy → **409**; źródło ponad `AWB_AI_MAX_INPUT_TOKENS` i błędne dane propozycji (brak kroku, brak storki dla pytania) → **422**; dostawca AI nieskonfigurowany (np. brak klucza) → **503**; pytanie do proponowanej storki przed jej akceptacją i propozycja z już podjętą decyzją → **409**.
- **Nieaktualna propozycja:** akceptacja aktualizacji AI, której cel zmienił się po ekstrakcji, przenosi zmiany na bieżącą wersję (ADR-37, notatka „przeniesiono z wersji X na wersję Y”). Propozycja z integracji w takiej sytuacji zwraca 200 ze statusem `superseded` — nic nie zostaje nadpisane (front pokazuje komunikat „nieaktualna”).

| Ścieżka | Rola | Zakres |
|---|---|---|
| `GET /projects/{id}/sources`, `/sources/examples` | czytelnik | lista źródeł; przykładowe transkrypty (tylko `AWB_DEMO_MATERIALS=true`) |
| `POST /projects/{id}/sources` (plik, max 2 MB), `/sources/text`, `/sources/examples/{name}` | analityk | dodanie źródła (201) |
| `POST /projects/{id}/sources/analyze` (plik), `/sources/analyze-text` (tekst) | analityk | podgląd przed importem bez zapisu (`SourceAnalysisOut`): format, mówcy, osoby do zamaskowania, liczby zamian, ostrzeżenia, 3 pierwsze fragmenty (ADR-22) |
| `PUT /sources/{id}/mask-people` `{people}` | analityk | osoby dopisane do maskowania (`meta.extra_people`); 409 dla wycofanego źródła; audyt `source.masking_updated`, bez nowej wersji |
| `GET /sources/{id}`, `/sources/{id}/masked-preview` | kontrybutor | fragmenty (mogą zawierać dane osobowe); widok po maskowaniu |
| `GET /sources/{id}/estimate`, `POST /sources/{id}/extract` | analityk | szacunek tokenów i kosztu; uruchomienie (202) |
| `POST /sources/{id}/archive` | analityk — autor źródła lub lider zespołu | wycofanie |
| `GET /ai/status`, `GET /ai-operations/{id}`, `GET /projects/{id}/ai-operations` | czytelnik | tryb AI, stan i rejestr operacji |
| `GET /projects/{id}/proposals` (domyślnie tylko `pending`; filtry `status`, `all_statuses`, `source_id`, `operation_id`, `type`; bez `PageDep` — skrzynka jednego projektu, decyzje zbiorcze do 200) | kontrybutor | skrzynka; cytaty są dosłowne, więc rola jak dla treści źródła (Z8-6) |
| `GET /projects/{id}/proposals/count` | czytelnik | licznik „do decyzji” w nawigacji |
| `POST /proposals/{id}/accept` (opcjonalnie z poprawką), `/reject` (powód), `POST /projects/{id}/proposals/decisions` | analityk | decyzje; zbiorcze w jednej transakcji |
| `GET /artifacts/{id}/provenance` | kontrybutor | pochodzenie: źródło, cytaty, decyzja (czytelnik nie widzi cytatów, Z8-6) |
| `GET /projects/{id}/artifacts/next-key?type=&owner_id=` | czytelnik | podpowiedź klucza nowego artefaktu: dla storek przedrostek projektu (klucze z Jiry pominięte), numer unikalny w przestrzeni; nic nie rezerwuje |
| `GET /artifacts/{id}/change-notice` | czytelnik | komunikat o zmianie (iteracja 18, sam skrypt): temat, treść „Było/Jest” dwóch ostatnich wersji, lista storek i elementów bezpośrednio zależnych (najpierw „Do aktualizacji”), adresaci = ich właściciele; elementy z niedostępnych projektów tylko policzone (`hidden_projects`). Nic nie zapisuje, bez audytu |

Akcje audytu: `source.created`, `source.archived`, `ai_operation.queued`, `ai_operation.finished`, `ai_operation.failed`, `proposal.accepted`, `proposal.edited`, `proposal.rejected`, `proposal.superseded`. Zmiana artefaktu po akceptacji zapisuje też zwykły wpis `artifact.*` z `origin=ai`.

## Szablony storek i asystent (iteracja 9, ADR-23)

Router `story_templates` (tag „Szablony i asystent storki”); uprawnienia szablonu przez `load_story_template` w `api/deps.py` (obcy → 404).

| Ścieżka | Rola | Zakres |
|---|---|---|
| `GET /workspaces/{id}/story-templates` (`include_archived`) | czytelnik | lista; pole `used_by` — liczba storek używających szablonu |
| `POST /workspaces/{id}/story-templates` | lider zespołu (`owner`) | nowy szablon (201); nazwa zajęta w przestrzeni → 409; wymagana sekcja, której nie ma jako nagłówka w niepustym szkielecie → 422 (także przy `PATCH`) |
| `GET /story-templates/{id}` | czytelnik | szczegóły |
| `PATCH /story-templates/{id}` | lider zespołu | zmiana; `archived: true/false` = wycofanie / przywrócenie |
| `POST /projects/{id}/story-check` | czytelnik | sprawdzenie szkicu bez zapisu: lista gotowości (`gate` review / approval), uwagi, powiązania, podobne storki, pytania kroku; storka spoza projektu → 422 |

- **Kody:** przejście storki do „do weryfikacji” lub „zatwierdzona” z brakami względem szablonu → **409** „Nie można przekazać do weryfikacji: uzupełnij storkę: …” (zatwierdzenie analogicznie, dodatkowo DoR); `GET …/status-options` pokazuje przejście jako niedostępne z powodem. Zapis treści szkicu nigdy nie jest blokowany.
- **Audyt:** `story_template.created`, `story_template.updated`, `story_template.archived`, `story_template.restored`.

## Asystent AI w edytorze (iteracja 10, ADR-25)

Wejście `StoryAssistIn` to szkic z edytora (także niezapisany: `title`, `body`, `acceptance_criteria`, `artifact_id`, szablon), a dla „Zredaguj ze szkicu” `sketch`; `force` omija pamięć wyników. Akcje wymagają roli **analityka** (jak edycja w kreatorze).

| Ścieżka | Rola | Zakres |
|---|---|---|
| `POST /projects/{id}/story-assist/{action}` (`action` = quality / criteria / draft) | analityk | akcja AI na szkicu. 200 + `cached: true` — wynik z pamięci (bez zapytania) albo wynik skryptu bez modelu; 202 — operacja w tle (odpytuj `GET /story-assist/{operation_id}`); 422 — bramka (pusta storka, brak szkicu); 429 — dzienny limit |
| `POST /projects/{id}/story-assist/{action}/preview` | analityk | „Jak widzi model”: zamaskowane wejście, bez zapytania |
| `GET /story-assist/{operation_id}` | analityk | stan i wynik (ocena, propozycje) |
| `POST /proposals/{id}/draft-decision` `{decision: accepted / edited / rejected, text, reason}` | analityk | decyzja o propozycji `draft_change`; zmienia status propozycji, nie treść storki; 422 dla propozycji ze skrzynki, 409 dla rozpatrzonej |
| `GET /ai/usage/today` | każdy zalogowany | `used`, `limit`, `remaining`, `blocked`, `resets_at`, `free_plan` |

Zapis storki (`POST …/artifacts`, `PATCH /artifacts/{id}`) przyjmuje opcjonalne `ai_proposal_ids` — wtedy opis zmiany dostaje dopisek „zmiana z pomocą AI (n z m propozycji przyjęte)”, a wersja `ai_operation_id`. Audyt: `ai_operation.queued`, `ai_operation.finished`, `ai_operation.failed`, decyzje o propozycjach. Błąd limitu (429) ma komunikat po polsku z godziną odnowienia; limit konfiguruje `AWB_AI_DAILY_REQUEST_LIMIT` (puste = bez limitu) i `AWB_AI_DAILY_RESET_HOUR` (domyślnie 9). Dostawca liczy swoje zapytania (`requests`), a na darmowym planie (`AWB_AI_FREE_PLAN`) ponawia najwyżej raz.

## Operacje AI w pracy analityka (iteracja 17, ADR-33)

Nowe akcje asystenta w `POST /projects/{id}/story-assist/{action}` (ta sama rola analityka, ta sama pamięć wyników, limit i podgląd „Jak widzi model”):

| `action` | Rodzaj operacji | Bramka (422 przed kolejką) | Wynik |
|---|---|---|---|
| `rule_update` | `story_rule_update` | storka nie ma podejrzanych powiązań (nic się nie zmieniło w elementach, od których zależy) | `draft_change`: poprawki treści i kryteriów albo werdykt „bez wpływu” |
| `questions` | `story_questions` | storka niezapisana albo pusta | propozycje `new_question` w skrzynce (najwyżej 5, bez duplikatów istniejących pytań) |
| `compliance` | `story_questions` (tryb Compliance) | jak wyżej | pytania tylko do Compliance, Prawny, Bezpieczeństwo, Ryzyko; skrypt odrzuca przesądzenia przepisów |
| `scenarios` | `story_test_scenarios` | storka bez kryteriów akceptacji | raport Markdown w `result_summary` (scenariusze z odwołaniami do kryteriów, punkty otwarte); bez propozycji i bez zmiany storki |

Router `ai_actions` (tag „Operacje AI na projekcie”):

| Ścieżka | Rola | Zakres |
|---|---|---|
| `POST /projects/{id}/proposals/suggest-steps` `{use_ai, force, provider_slot}` | analityk | podpowiedź kroku dla propozycji z integracji bez kroku: najpierw skrypt, reszta jedną paczką do modelu (najwyżej 30); 200 gdy skrypt dopasował wszystko albo pamięć wyników, 202 z operacją w tle; podpowiedź w `payload.step_suggestion` (`step_id`, `by`, `confidence`, `rationale`), decyzja przy przyjęciu propozycji |
| `POST /projects/{id}/library-draft` `{fingerprint, artifact_type: rule / term}` | analityk | treść elementu biblioteki z kandydata (`GET /projects/{id}/reuse-candidates`); 404 gdy kandydata już nie ma; wynik (`draft`: tytuł, treść, parametry, konflikty wartości) wypełnia formularz, nie zapisuje elementu |
| `GET /ai-actions/{operation_id}` | analityk projektu operacji | stan i wynik operacji na projekcie |
| `GET /projects/{id}/ai-coach?days=30` | lider zespołu projektu, administrator | AI Coach (ADR-40): porady skryptu (`tips`: `code` C00–C09, `severity` warn / info / ok, `title`, `detail`, `kind`), ostatnie podsumowanie (`summary_operation`) i `summary_current` — czy powstało z tych samych porad; administrator spoza przestrzeni bez kluczy storek |
| `POST /projects/{id}/ai-coach/summary` `{days, force, provider_slot}` | lider zespołu projektu, administrator | „Podsumuj z AI”: operacja `coach_summary` (mały model, jedno zapytanie) z porad i liczb, bez treści; 422 bez operacji w okresie, 200 z pamięci wyników, 202 w tle; wynik w `result_summary.coach` (`summary`, `actions[]` z `based_on`) |

Audyt jak w ADR-25 (`ai_operation.queued`, `ai_operation.finished`, `ai_operation.failed`) oraz `proposal.step_suggested` (encja: projekt) — podpowiedzi kroku ze skryptu albo z zapamiętanego wyniku AI. Propozycje pytań bez źródła mają `payload.origin_label` („Asystent AI — pytania do A-01”) — skrzynka pokazuje go jako źródło.

## Routing modeli, zapasowy dostawca i zużycie (iteracja 11, ADR-26)

| Ścieżka | Rola | Zakres |
|---|---|---|
| `GET /projects/{id}/ai-usage?days=30` (`days=0` — od początku projektu) | lider zespołu projektu albo administrator (`load_project_for_lead` → `require_project_team_lead(…, message)`) | panel „Zużycie AI”; administrator spoza przestrzeni dostaje `subject = null` (liczby bez tytułów źródeł i kluczy storek, ADR-16); członek przestrzeni bez roli lidera zespołu projektu → 403, osoba spoza przestrzeni → 404 |
| `GET /ai/usage/today` | każdy zalogowany | rozszerzone o `by_model` (zapytania i limit per model), `routes` (rodzaj operacji → poziom → model) i `secondary` (zapasowy dostawca: etykieta, dostępność) |
| `GET /ai/usage/today?project_id=…` | czytelnik projektu | ADR-34: trasy i licznik według trybu projektu — projekt w symulacji integracji ma `provider = "simulated"`, bez limitów; zapytania symulacji nie liczą się do limitu prawdziwego dostawcy. `ProjectOut.simulation` mówi, czy projekt jest w symulacji (znacznik w nagłówku) |
| `GET /ai/status` | każdy zalogowany | dodane `tier_of` (rodzaj → poziom) i `secondary_label` |

`POST /sources/{id}/extract` i `POST /projects/{id}/story-assist/{action}` przyjmują `provider_slot` (`primary` domyślnie, `secondary`): zapasowy nieskonfigurowany → **422**; limit modelu wyczerpany → **429** z komunikatem po polsku, który proponuje zapasowego dostawcę (jeśli jest skonfigurowany). Kod: `app/ai/routing.py` (rodzaj → poziom → model), `app/services/ai_usage.py` (licznik dnia — przeniesiony ze `story_ai`, limity per model, agregaty panelu).

Konfiguracja (szczegóły i przykład: `backend/README.md`): `AWB_AI_TIER_OF` (JSON, nadpisanie przypisania), `AWB_AI_MODEL_SMALL/MEDIUM/LARGE` (domyślnie puste; mają pierwszeństwo przed `AWB_AI_MODEL`, a bez obu działają domyślne modele Anthropic), `AWB_AI_DAILY_REQUEST_LIMITS` (JSON: model → limit na dobę), `AWB_AI_SECONDARY_PROVIDER/_BASE_URL/_API_KEY/_MODEL/_FREE_PLAN/_LABEL/_JSON_MODE`, `AWB_AI_EXTRA_PRICES` (ceny modeli spoza tabeli — szacunek „gdyby był płatny”).

## Po każdej zmianie API

```bash
cd backend && AWB_FRONTEND_DIST=/nonexistent uv run python -m app.export_openapi ../frontend/src/api/openapi.json
cd ../frontend && npm run api:types
```

CI odrzuca PR, jeśli `openapi.json` lub `schema.ts` nie są aktualne.

- **Szacunek ekstrakcji** (`GET /sources/{id}/estimate`): `estimated_input_tokens` z zakresem `input_tokens_range`, `estimated_output_tokens` (z rozumowaniem) z `output_tokens_range`, `requests_range` (1–2 zapytania do dostawcy, 0 w symulacji), `calibrated_from` — liczba ostatnich udanych operacji tego modelu (do 20), na których skalibrowano szacunek (mediana rzeczywistość/szacunek). `ai_operations.estimated_input_tokens` przechowuje szacunek bez korekty — podstawę kalibracji.
- **Duplikat źródła** (ta sama treść w projekcie): bez propozycji i niewycofane → ponowny podział aktualnym parserem tego samego źródła (201, audyt `source.reparsed`, zachowane `extra_people`); z propozycjami lub wycofane → 409. `GET /sources/{id}/masked-preview` zwraca też `people` (maskowane osoby) i `suggestions` (pary słów z wielkiej litery spoza listy — podpowiedzi do ręcznego maskowania, skrypt).

## Planowanie i pulpit lidera (iteracja 12, ADR-27)

Router `planning` (tag „Planowanie i pulpit lidera”). Zarządzanie sprintami i ustawieniami — lider zespołu projektu albo administrator (`load_project_for_lead` → `require_project_team_lead` z komunikatem; członek bez roli → 403, obcy → 404). Predykat „czy lider zespołu projektu” — `is_project_team_lead` w `api/deps.py`.

| Ścieżka | Rola | Zakres |
|---|---|---|
| `GET /projects/{id}/sprints` | czytelnik; administrator także spoza przestrzeni (`load_project_or_admin` — sprinty to plan, nie treść) | `PlanningOut`: ustawienia, sprinty ze stanem, terminem gotowości i liczbą storek (gotowe / niegotowe), `can_manage`, `today` |
| `POST /projects/{id}/sprints` (201), `POST /projects/{id}/sprints/generate` (201, `count`, `starts_on`, `length_days`) | lider zespołu | nowy sprint / kolejne sprinty bez przerw; nakładanie się dat → **409** „Sprint 8 nakłada się na Sprint 7 (5–9 stycznia)…”, koniec ≤ początek → 422, zajęty numer → 409 |
| `PATCH /sprints/{id}`, `DELETE /sprints/{id}` (204) | lider zespołu | daty, nazwa, numer, cel; usunięcie tylko bez storek (409 z liczbą) |
| `POST /sprints/{id}/close` `{default_action: move/unassign, decisions: {id: …}}`, `POST /sprints/{id}/reopen` | lider zespołu | zamknięcie z decyzją o niegotowych storkach (brak następnego sprintu przy `move` → 409; zamknięty → 409); odpowiedź: `moved_count`, `unassigned_count` i listy storek — administrator spoza przestrzeni dostaje same liczby (ADR-16); wstrzymane i anulowane zostają w sprincie; ponowne otwarcie |
| `PATCH /projects/{id}/planning-settings` | lider zespołu | `sprint_length_days`, `ready_buffer_days`, `due_soon_days`, `wip_limit` |
| `GET /projects/{id}/dashboard?process_id=&owner_id=&sprint_id=` | lider zespołu (`scope=team`), lider procesu (`process` — tylko jego procesy, cudzy `process_id` → 403), analityk (`mine` — tylko KPI 1, 2, 9 dla swoich storek); niżej → 403, spoza przestrzeni (także administrator) → 404 | wszystkie KPI jednym zapytaniem, każdy z listą storek do rozwinięcia |

- `PATCH /artifacts/{id}` i `POST …/artifacts` przyjmują `sprint_id` i `due_date` (tylko storka; sprint innego projektu → 422, zamknięty → 409); `ArtifactOut` zwraca `sprint` (`SprintRef` ze stanem), `due_date`, `due`, `due_source` (`sprint`/`manual`), `due_state`, `due_days`. Lista artefaktów: filtry `sprint_id` i `due_state` (stan liczony przy odczycie — filtr przed stronicowaniem).
- **Klucz z Jiry (ADR-39):** `ArtifactOut.jira` = `{key, url, simulated}` z powiązania storki z Jirą albo `null` (także gdy klucz storki jest tym samym kluczem); `q` listy artefaktów szuka też po kluczu z Jiry.
- **Audyt:** `sprint.created`, `sprint.updated`, `sprint.deleted`, `sprint.closed`, `sprint.reopened`, `project.planning_settings_changed`, `artifact.planning_changed` (np. „Przeniesiono A-03 ze Sprintu 7 do Sprintu 8”).
