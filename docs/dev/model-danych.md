# Model danych i migracje — stan kodu

Faktyczny schemat bazy (źródło prawdy: `backend/app/models/entities.py` i `alembic/versions/`). Diagram w sekcji 7.3 dokumentu głównego pokazuje model **docelowy** (m.in. `FINDING`, którego jeszcze nie ma; `SOURCE`, `AI_OPERATION` i skrzynka propozycji powstały w iteracji 8). Zmieniasz schemat → zaktualizuj ten plik w tym samym PR.

## Tabele

```
users ─┬─ team_members (team_id, user_id, role) ─── teams
       │                                              │ (projects.team_id)
       └─ memberships (workspace_id, user_id, role)  ◄─ pochodne od zespołów projektów
workspaces ─┬─ projects ─── processes ─── process_steps
            ├─ artifacts ─┬─ artifact_versions
            │   (project_id NULL = artefakt przestrzeni)
            │             ├─ artifact_notes
            │             ├─ story_questions ─── question_entries
            │             └─ relations (source_id → target_id)
            ├─ files
            └─ audit_events
workspaces ─── story_templates   (szablony storek; storka → attributes.template_id)
projects ─── sprints   (sprinty projektu; artifacts.sprint_id → sprints, ADR-27)
projects ─── reuse_dismissals
projects ─── external_links (→ artifacts / processes)
mock_external_records, mock_system_state   (symulacja systemów zewnętrznych)
projects ─── sources ─── source_fragments
ai_operations.artifact_id → artifacts   (asystent w edytorze); artifact_versions.ai_operation_id → ai_operations
projects ─── ai_operations (source_id → sources) ─── proposals (→ artifacts: cel i wynik)
artifact_versions.proposal_id → proposals   (pochodzenie wersji z propozycji AI)
```

| Tabela | Klucz naturalny / ograniczenia | Uwagi |
|---|---|---|
| `users` | `email` unikalny | Tworzony automatycznie przy pierwszym żądaniu w trybie `dev`; `is_admin` — administrator systemu (ADR-16), także z `AWB_ADMIN_EMAILS` |
| `workspaces` | `slug` unikalny | Przestrzeń robocza — granica uprawnień; `archived` — wycofana (ADR-17): znika z list, zostaje w historii (audyt jest tylko do dopisywania, więc bez usuwania) |
| `teams` | `name` unikalna | Zespół (ADR-18): zakłada administrator, skład ustala lider; usunąć można tylko bez projektów |
| `team_members` | PK (`team_id`, `user_id`) | `role`: viewer / contributor / analyst / owner (lider zespołu); zespół musi mieć co najmniej jednego lidera |
| `memberships` | PK (`workspace_id`, `user_id`) | **Pochodna** (ADR-18): członkowie zespołów projektów przestrzeni z najwyższą rolą; zmienia ją tylko `services/team.sync_workspace_access`. Nadal używana przez kontrolę uprawnień |
| `projects` | (`workspace_id`, `key`) | `key` np. `KRED`; `archived` — wycofany; `team_id` → `teams` (`SET NULL`) — zespół projektu (ADR-18); ustawienia planowania (ADR-27): `sprint_length_days` (14), `ready_buffer_days` (2, dni robocze), `due_soon_days` (3, dni robocze), `wip_limit` (5) |
| `sprints` | (`project_id`, `number`) unikalny; CHECK `ck_sprints_dates` (`ends_on > starts_on`) | Sprint projektu (ADR-27): `name` (domyślnie „Sprint {numer}”), `starts_on`, `ends_on` (puste tylko w sprintach z migracji, Z12-3), `goal`, `external_id` (Jira, na później), `closed_at` + `closed_by` — zamknięcie zatwierdzone przez lidera; stan (planowany / trwa / do zamknięcia / przeterminowany / bez dat) liczy `services/planning.sprint_state` |
| `processes`, `process_steps` | krok: (`process_id`, `code`) | Kroki uporządkowane `position`; `processes.lead_id` → `users` (`SET NULL`) — lider procesu (ADR-17, ADR-28), w zespole projektu ma rolę co najmniej `analyst` (wskazanie nie nadaje `owner`); `processes.archived` — proces wycofany (ADR-18) |
| `artifacts` | (`workspace_id`, `key`); (`workspace_id`, `source_system`, `external_id`) unikalny, gdy `external_id` niepusty | Stan bieżący węzła grafu: `type`, `status`, `owner_id`, `step_id`, `category`, `current_version`, `review_required`; pola planowania storki (ADR-27, bez wersji): `sprint_id` → `sprints` (`SET NULL`), `due_date` — ręczny termin gotowości |
| `artifact_versions` | (`artifact_id`, `version`) | Treść: `title`, `body` (HTML), `attributes` (JSONB, np. `acceptance_criteria`, `template_id`; starsze wersje mają też liczbę `sprint` sprzed ADR-27 — tylko historia), `origin`, `change_note`, `proposal_id` → `proposals` (wersja powstała z zaakceptowanej propozycji — pochodzenie) |
| `artifact_notes` | — | Ręczne notatki, niezależne od wersji |
| `story_questions` | `number` kolejny w storce | Pytanie do biznesu: `addressees` (ARRAY ze słownika), `priority` (tekst: krytyczny/wysoki/sredni/niski), `status` |
| `question_entries` | — | Wątek pytania: `kind` answer / clarification / note |
| `files` | — | Grafiki z treści, przechowywane w bazie (`LargeBinary`) — trwałe także na hostingu bez dysku (ADR-14) |
| `relations` | (`source_id`, `target_id`, `type`) | `target_version_at_link`, `status` ok / suspect, `origin` |
| `reuse_dismissals` | unikalne (`project_id`, `fingerprint`, `dismissed_by`) — odrzucenie jest osobiste; po usunięciu użytkownika `dismissed_by` = NULL — takie odrzucenie nikomu nie ukrywa sugestii, widzi je i przywraca tylko lider | Odrzucona sugestia „kandydat do biblioteki”: `kind`, `summary`, `reason`; odcisk zmienia się przy istotnej zmianie treści, więc sugestia może wrócić |
| `external_links` | (`workspace_id`, `system`, `external_id`) unikalny; (`artifact_id`, `system`) unikalny, gdy `artifact_id` niepusty | Powiązanie elementu AWB z elementem systemu zewnętrznego (ADR-21): `system`, `external_id`, `external_url`, `external_kind` (issue / page), `subject_type` (artifact / question_register / process_spec), `artifact_id` albo `process_id`, `direction`, `synced_hash`, `synced_remote_revision`, `last_synced_at`; usunięcie artefaktu lub procesu usuwa powiązanie |
| `mock_external_records` | (`workspace_id`, `system`, `external_id`) unikalny | **Tylko symulacja**, osobna kopia dla każdej przestrzeni (izolacja treści): „zasób systemu zewnętrznego” w kształcie jego API (`data` JSONB, `revision`, `project_key`, `kind`); w bazie, bo hosting demo nie ma trwałego dysku |
| `mock_system_state` | PK (`workspace_id`, `system`) | **Tylko symulacja**, per przestrzeń: `outage` (awaria na żądanie), `next_number` (kolejny numer nowych elementów), `loaded_at` |
| `sources` | unikalne (`project_id`, `content_sha256`) — duplikat → 409 | Źródło wiedzy (iteracja 8): `kind`, `title`, `filename`, `media_type`, `meta` (JSONB: m.in. `roles` — rola mówcy po imieniu, `extra_people` — osoby dopisane ręcznie do maskowania, ADR-22), `fragment_count`, `process_id` (opcjonalnie), `archived`. Oryginał nie jest przechowywany — tylko fragmenty (Z8-2) |
| `source_fragments` | (`source_id`, `seq`) | Fragment źródła: `speaker`, `start_ms`, `end_ms`, `text`; może zawierać dane osobowe — treść widzi kontrybutor i wyżej |
| `ai_operations` | — | Rejestr operacji AI **i kolejka zadań** (ADR-20): `kind`, `status`, `skill`, `skill_version`, `provider`, `model`, tokeny (wejście, wyjście, odczyt i zapis cache, szacunek), `cost`, `latency_ms`, `error`, `result_summary` (JSONB: liczby propozycji, odrzucone przez walidację; od ADR-24 także `decision_log`, `decision_log_dropped`, `by_status`, `criteria_dropped`, `converted`, `evaluation` — zob. „Zachowanie”), `started_at`, `finished_at` |
| `proposals` | — | Propozycja AI: `operation_id`, `source_id`, `ref` (N-01…), `kind`, `artifact_type`, `target_artifact_id` + `target_version` (stan celu w chwili ekstrakcji), `story_ref` (storka, której dotyczy pytanie), `step_id`, `payload` (JSONB: treść; od ADR-24 także `finding_status`, `criteria_evidence`, `criteria_removed`, `criteria_dropped`, `warnings`, `converted_from`), `citations` (JSONB: fragment + dosłowny cytat), `confidence`, `status`, `decided_by`, `decided_at`, `decision_note`, `result_artifact_id` |
| `story_templates` | (`workspace_id`, `name`) unikalne | Szablon storki przestrzeni (iteracja 9, ADR-23): `description`, `body` (szkielet HTML z polami w {nawiasach}), `required_sections`, `criteria` (szkielet kryteriów), `min_criteria`, `require_negative`, `require_story_form`, `min_body_words`, `suggested_links` (klucze elementów biblioteki; JSONB), `archived` (wycofany — storki, które go użyły, zachowują wskazanie), `created_by`. Migracja `szablony_storek` |
| `audit_events` | PK `bigint` rosnący | **Tylko dopisywanie** — wyzwalacz `audit_events_no_change` blokuje UPDATE/DELETE |

Wspólne: klucze `UUID` (`uuid4`), znaczniki czasu `timestamptz` w UTC (`db.utcnow`), usunięcie przestrzeni/projektu kaskadowo usuwa zawartość, usunięcie użytkownika ustawia `NULL` w polach autora.

## Słowniki (enumy)

Zdefiniowane w `models/enums.py` jako `StrEnum`; w bazie to **natywne typy enum PostgreSQL** (`role`, `artifact_type`, `artifact_status`, `question_status`, `question_entry_kind`, `relation_type`, `relation_status`, `origin`, `integration_system`, `link_direction`, `source_kind`, `ai_operation_kind`, `ai_operation_status`, `ai_tier`, `ai_provider_slot`, `proposal_kind`, `proposal_status`), zapisywane wartościami (`values_callable`).

| Słownik | Wartości | Gdzie jeszcze |
|---|---|---|
| `ArtifactType` | story, rule, term, data_object, component, nfr, question, decision | `labels.ts` `TYPE_LABEL`, kolory w `styles.css` |
| `ArtifactStatus` | storka: draft → in_analysis → in_review → changes_requested / approved → handed_over (+ on_hold, cancelled); biblioteka: draft, active, archived | `STATUS_LABEL_PL`, `labels.ts` `STATUS_LABEL`, `services/workflow.py` |
| `QuestionStatus` | open → asked → answered → closed; obsolete | `QUESTION_STATUS_LABEL_PL`, `labels.ts` |
| `RelationType` | realizes, depends_on, applies, uses_term, touches, consumes, produces, blocks, constrained_by, derived_from | `DEPENDENCY_RELATIONS` (bez `produces`, `blocks`), `RELATION_LABEL_PL`, `labels.ts` `RELATION_LABEL` (etykiety w obu kierunkach) |
| `Role` | viewer < contributor < analyst < owner (kolejność = poziom) | `ROLE_LABEL_PL`, `labels.ts` `ROLE_LABEL` (owner = „lider zespołu”) |
| `Origin` | human, ai, import, system | `labels.ts` `ORIGIN_LABEL` |
| `IntegrationSystem` | jira, confluence, teams | `INTEGRATION_SYSTEM_LABEL_PL`, `labels.ts` `SYSTEM_LABEL` |
| `LinkDirection` | outbound (wysłane z AWB), inbound (pobrane do AWB) | `labels.ts` |
| `SourceKind` | transcript, document, note | `SOURCE_KIND_LABEL_PL`, `labels.ts` |
| `AiOperationKind` | extract_from_source, story_quality (oceń storkę), story_criteria (uzupełnij kryteria), story_draft (storka ze szkicu) — trzy ostatnie to „rodzaje asystenta” (`STORY_AI_KINDS`, ADR-25) | `AI_OPERATION_KIND_LABEL_PL`, `labels.ts` |
| `AiOperationStatus` | queued → running → succeeded / failed | `AI_OPERATION_STATUS_LABEL_PL`, `labels.ts` |
| `ProposalKind` | new_artifact, update_artifact („możliwa aktualizacja”), new_question, draft_change („zmiana w szkicu storki” — z asystenta w edytorze, nie trafia do skrzynki; ADR-25) | `PROPOSAL_KIND_LABEL_PL`, `labels.ts` |
| `ProposalStatus` | pending → accepted / edited (z poprawką) / rejected / superseded (nieaktualna) | `PROPOSAL_STATUS_LABEL_PL`, `labels.ts`; powody odrzucenia: `PROPOSAL_REJECT_REASONS` (lista w kodzie, nie enum) |
| `FINDING_STATUSES` (**nie w bazie**, ADR-24) | confirmed, proposed, assumption, open, rejected | `FINDING_STATUS_LABEL_PL` („potwierdzone”, „propozycja”, „założenie”, „otwarte”, „odrzucone”), `labels.ts` `FINDING_STATUS_LABEL`; zapis w `proposals.payload.finding_status` i w przebiegu ustaleń — bez migracji |
| `SyncStatus` (**nie w bazie** — wyliczany przy odczycie) | synced, local_changes, remote_changes, conflict, unavailable, missing | `SYNC_STATUS_LABEL_PL`, `labels.ts` `SYNC_STATUS_LABEL`, `SYNC_TONE` |

`FINDING_STATUSES` (confirmed, proposed, assumption, open, rejected; `FINDING_STATUS_LABEL_PL`) to wspólny słownik statusu ustalenia (ADR-24, PR 31; w kodzie identyczny): **nie jest kolumną ani enumem w bazie**, zapisuje się w `proposals.payload.finding_status`. Asystent w edytorze używa confirmed / assumption / open.

Słownik adresatów pytań (`QUESTION_ADDRESSEES`) to lista w kodzie, nie enum w bazie — zmiana nie wymaga migracji, ale stare wartości w bazie trzeba przemapować (zob. migracja `adresaci_pytan`).

## Zachowanie, którego nie widać w schemacie

- **Wersjonowanie:** `CONTENT_FIELDS = title, body, attributes` tworzą nową wersję; `META_FIELDS = status, step_id, owner_id, category` — nie. `artifacts.title` to kopia tytułu bieżącej wersji. Pola planowania `sprint_id` i `due_date` (ADR-27) też nie tworzą wersji — zmienia je `services/planning.set_planning` (wpis `artifact.planning_changed` z `from_sprint_id`/`to_sprint_id`, `from_number`/`to_number`, `reason`; zamknięcie sprintu → `reason = sprint_closed`).
- **Termin gotowości (ADR-27, nie w bazie):** termin ręczny (`due_date`) ma pierwszeństwo; inaczej start sprintu minus `ready_buffer_days` dni roboczych (pon–pt, bez świąt). Stan terminu (`ok`, `due_soon` — w ciągu `due_soon_days` dni roboczych, `overdue`, `done_on_time` / `done_late` — wg ostatniego zatwierdzenia w audycie, `none` — bez terminu, wstrzymana, anulowana) liczy `services/planning.planning_for` przy odczycie. Gotowa = `approved` lub `handed_over`. Migracja `sprinty_i_terminy`: liczby z `attributes.sprint` bieżących wersji → sprinty bez dat i `sprint_id`; wersje nie są przepisywane.
- **Aktualność:** po nowej wersji celu relacje zależności z `target_version_at_link < current_version` → `suspect`; artefakty zależne (do głębokości `AWB_FRESHNESS_PROPAGATION_DEPTH`) → `review_required = true`, zarchiwizowane pomijane. „Potwierdź aktualność” (`/review`) zeruje flagę i odświeża `target_version_at_link`.
- **Zespoły i dostęp (ADR-18):** każda zmiana składu zespołu lub przypisania zespołu do projektu wywołuje `sync_workspace_access` — `memberships` odzwierciedla członków zespołów projektów przestrzeni (najwyższa rola). Migracja `zespoly_i_wycofywanie_procesow`: dotychczasowy zespół przestrzeni → zespół „Zespół: <nazwa przestrzeni>” przypisany do wszystkich jej projektów. Zmiana zespołu projektu jest blokowana (409), gdy lider któregoś procesu nie należy do nowego zespołu (`leads_outside`).
- **Lider procesu (ADR-17/18, zmienione przez ADR-28):** `PUT /processes/{id}/lead` przyjmuje `user_id` osoby z zespołu projektu (spoza zespołu — 409) i podnosi jej rolę w zespole do co najmniej `analyst` (kontrybutor/czytelnik → analityk; roli `owner` nie nadaje). Dopóki osoba prowadzi proces w projektach zespołu, nie można jej usunąć z zespołu ani obniżyć roli poniżej analityka (409, `services/team.keep_process_leads`). Migracja `lider_procesu_i_archiwum_przestrzeni` uzupełniła istniejące procesy liderem zespołu przestrzeni (pierwszy alfabetycznie).
- **Wycofanie projektu i procesu (ADR-18):** projekt tylko bez aktywnych procesów (409), proces — `archived` (lider wycofanego procesu nie blokuje zmian w zespole); wycofane znikają z list (`include_archived` je pokazuje) i można je przywrócić. **Usunięcie kroku:** 409, gdy są do niego przypięte artefakty.
- **Wycofanie przestrzeni:** `archived = true` tylko gdy wszystkie projekty są zarchiwizowane (409 w przeciwnym razie); wycofana przestrzeń nie występuje w `/me`, w `/admin/workspaces` — tylko z `include_archived`. Nowa przestrzeń zawsze powstaje bez członkostw — dostęp dają dopiero zespoły jej projektów (ADR-18).
- **`external_links.subject_type`:** `artifact` (wymaga `artifact_id`), `question_register`, `process_spec` (wymaga `process_id`) — ograniczenie CHECK `ck_external_links_subject`; częściowy indeks unikalny `uq_external_links_artifact_system` (jedno powiązanie artefaktu z danym systemem).
- **Stan synchronizacji (ADR-21):** nie jest kolumną. Przy odczycie `services/integrations` liczy odcisk wspólnej treści (sha256 znormalizowanych pól: tytuł, opis, kryteria akceptacji, treść strony) w AWB i w systemie i porównuje z `synced_hash` z ostatniej synchronizacji: różny tylko AWB → `local_changes`, tylko system → `remote_changes`, oba → `conflict`; system nie odpowiada → `unavailable`; element usunięty → `missing`. Wysłanie i przyjęcie zmian odświeżają `synced_hash`; nadpisanie zmian drugiej strony tylko z jawnym `force` (inaczej 409). Przyjęcie zmian z systemu = nowa wersja artefaktu (niezmiennik 1). Status realizacji z Jiry jest tylko do podglądu i nie zmienia statusu storki.
- **Symulacja:** tabele `mock_*` są używane tylko w trybie `AWB_INTEGRATIONS_MODE=mock`; dane startowe ładują się przy pierwszym użyciu systemu, „przywróć dane” kasuje je i ładuje od nowa. Symulacja działa w transakcji żądania AWB (wycofanie zmian wycofuje też „zapis w systemie”).
- **Propozycje AI (iteracja 8):** akceptacja tworzy lub zmienia artefakt wyłącznie przez `services/artifacts` (`origin=ai`, nowa wersja ma `proposal_id`), więc niezmienniki 1–3 działają jak przy edycji ręcznej. Klucz nowej storki: inicjał właściciela + kolejny numer (A-05), jak w formularzu. Aktualizacja, której cel zmienił się po ekstrakcji (`target_version` ≠ bieżąca wersja) → `superseded`, nic nie jest nadpisywane. Pytanie do proponowanej storki (`story_ref`) wymaga wcześniejszej akceptacji tej storki (409). Decyzje zbiorcze — jedna transakcja. Podobny istniejący element to tylko podpowiedź `similar_to` w `payload`.
- **Operacje AI:** operacje `running` porzucone (np. po restarcie; starsze niż 2 × `AWB_AI_TIMEOUT_S`) przechodzą w `failed` z komunikatem po polsku, a `queued` czekają dalej; koszt liczy kod z `AWB_AI_PRICES`, nie model. Mapa maskowania danych osobowych nie jest zapisywana — w propozycjach i artefaktach są wartości już odmaskowane, a model nie widzi oryginału.
- **Szablon storki (ADR-23):** storka wskazuje szablon w `attributes.template_id` bieżącej wersji (JSONB, bez klucza obcego); zmiana szablonu to zmiana treści, więc nowa wersja. `story_templates.used_by` w odpowiedzi API liczy storki z bieżącą wersją wskazującą szablon. Wymagania szablonu (albo minimum bez szablonu: forma „Jako… chcę… aby…” i co najmniej jedno kryterium) liczy `services/story_assist.checklist()`; braki blokują przejście do `in_review` i `approved`, ale nie zapis treści.
- **Jakość ekstrakcji (ADR-24, bez migracji — wszystko w JSONB):** `proposals.payload.finding_status` (status ustalenia, niezależny od `confidence` = „pewność odczytu”); `criteria_evidence` (cytat i fragment przy kryterium), `criteria_removed` (usuwane kryteria, tylko z cytatem), `criteria_dropped` (kryteria odrzucone przez walidator, np. bez cytatu), `warnings` (np. limit kryteriów, storka/NFR niepotwierdzone), `converted_from` (reguła/decyzja zamieniona na pytanie). Aktualizacja storki w payloadzie to same zmiany; scalenie z obecnymi kryteriami robi walidator (zastąpienie w miejscu przez `replaces`). `ai_operations.result_summary`: `decision_log` (przebieg ustaleń: temat, stanowisko, status, `final`, fragment, cytat), `decision_log_dropped`, `by_status`, `criteria_dropped`, `converted`, `evaluation` (skrót oceny, tylko dla źródeł z zestawu testowego). Propozycje o statusie „odrzucone” nie tworzą propozycji — zostają tylko w przebiegu.
- **Asystent w edytorze (ADR-25, migracja `asystent_ai_w_edytorze`):** `ai_operations` zyskuje `artifact_id` (storka; puste przy nowej), `input` (JSONB: szkic i parametry akcji), `input_hash` (sha256 — odcisk do pamięci wyników: treść + kontekst + akcja + wersja skilla) i `requests` (liczba zapytań do dostawcy z ponowieniami i modelem zapasowym; podstawa dziennego limitu). `artifact_versions.ai_operation_id` (`SET NULL`) wskazuje ostatnią operację użytą przy zapisie. Propozycje `draft_change` zapisują się w `proposals` (wspólny współczynnik akceptacji), ale rozpatruje je edytor (`draft-decision`), a skrzynka i jej licznik je pomijają. Ocena 0–100 jest w `result_summary` operacji, liczona skryptem. Doba limitu: od ostatniej godziny `AWB_AI_DAILY_RESET_HOUR` czasu `Europe/Warsaw` (zależność `tzdata`).
- **Routing modeli (ADR-26, migracja `cfe2120c7783`):** `ai_operations.tier` (enum `ai_tier`: small / medium / large — mały / średni / duży) to poziom modelu wybrany dla rodzaju operacji; `ai_operations.provider_slot` (enum `ai_provider_slot`: primary / secondary — główny / zapasowy) mówi, u którego dostawcy operacja poszła (zapasowy tylko po zgodzie analityka). Etykiety: `AI_TIER_LABEL_PL`, `AI_PROVIDER_SLOT_LABEL_PL` w `models/enums.py` i `labels.ts`. Panel „Zużycie AI” liczy skrypt z `ai_operations` i `proposals` — bez nowych tabel.
- **Status domyślny:** storka `draft`, pozostałe typy `active`.
- **Definition of Ready:** storki z niezamkniętymi pytaniami (`OPEN_QUESTION_STATUSES`) lub `review_required` nie można zatwierdzić; dodatkowo przekazanie do weryfikacji i zatwierdzenie wymagają spełnienia wymagań szablonu (zob. wyżej).

## Zasady migracji

1. **Każda zmiana schematu = nowa migracja.** Nigdy nie edytuj migracji, która jest już na `main`.
2. Generowanie: `uv run alembic revision --autogenerate -m "opis_po_polsku"` (w `backend/`). Nazwa pliku: `RRRRMMDD_<rev>_<opis>.py` (ustawione w `alembic.ini`).
3. **Przejrzyj wynik ręcznie** — autogenerate nie wykrywa: nowych wartości enum, zmian w wyzwalaczach i funkcjach, zmian nazw kolumn (widzi je jako usuń + dodaj).
4. **Nowa wartość enum:** `op.execute("ALTER TYPE <typ> ADD VALUE IF NOT EXISTS '<wartość>'")`. W `downgrade` usunięcie wartości wymaga odtworzenia typu — opisz to albo przemapuj dane na istniejącą wartość.
5. **Migracja danych** (np. zmiana formatu pola) w tej samej migracji co zmiana schematu, z mapowaniem odwracalnym w `downgrade`, jeśli to możliwe.
6. Nowa kolumna `NOT NULL` w istniejącej tabeli → `server_default` albo uzupełnienie danych przed nałożeniem ograniczenia (baza demo ma dane).
7. Nazwy ograniczeń i indeksów nadaje konwencja z `db.NAMING_CONVENTION` — nie wpisuj ich ręcznie.
8. Sprawdzenie: testy uruchamiają `downgrade base` → `upgrade head` na starcie, więc `uv run pytest` weryfikuje obie strony. Dodatkowo `uv run alembic downgrade -1 && uv run alembic upgrade head` na bazie z danymi przykładowymi.
9. Baza demo (Neon) migruje się sama przy starcie obrazu — migracja nie może wymagać ręcznych kroków.
