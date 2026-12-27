# Słownik: pojęcie ↔ kod ↔ interfejs

Te same rzeczy nazywamy tak samo w rozmowie, kodzie i interfejsie. Definicje biznesowe: `docs/analyst-workbench.md`, sekcja 12. Etykiety w interfejsie pochodzą z `frontend/src/lib/labels.ts` (i ich odpowiedników w `backend/app/models/enums.py`).

## Organizacja

| Pojęcie | W kodzie | W interfejsie |
|---|---|---|
| Przestrzeń robocza | `Workspace`, `workspace_id`, trasa `/w/` | przestrzeń |
| Projekt | `Project` (`key`, np. KRED), trasa `/p/` | projekt |
| Proces / krok procesu | `Process`, `ProcessStep` (`code` S1…) | proces, krok |
| Członkostwo, rola | `Membership`, `Role` | czytelnik, kontrybutor, analityk, lider zespołu (`owner`) |
| Rola w projekcie (ADR-32) | `project_role`, `ProjectOut.my_role` — rola w zespole projektu | twoja rola w projekcie |
| Zakres elementu biblioteki | `artifacts.project_id` (puste = cała przestrzeń), `POST /artifacts/{id}/scope` | „wspólny dla przestrzeni”, „Udostępnij całej przestrzeni”, „Tylko projekt X” |
| Element niedostępnego projektu | `restricted`, `project_key` w `ArtifactSummary` | identyfikator + „brak dostępu do projektu X” (wyszarzone) |
| Katalog użytkowników, dezaktywacja | `/admin/users`, `users.is_active` | Ustawienia → Użytkownicy, „Dezaktywuj” |
| Administrator systemu | `User.is_admin`, `AWB_ADMIN_EMAILS`, trasa `/ustawienia` | administrator, Ustawienia |
| Lider procesu | `Process.lead_id`, `PUT /processes/{id}/lead`, `require_process_editor` | lider procesu, „prowadzisz” (wybierany z zespołu projektu, ma w nim co najmniej rolę analityka; uprawnienia tylko w swoim procesie, ADR-28) |
| Wycofana przestrzeń | `Workspace.archived`, `PATCH /workspaces/{id}` | „Wycofaj przestrzeń”, „pokaż wycofane”, „Przywróć” |
| Zespół (ADR-18) | `Team`, `TeamMember`, `Project.team_id`, `/teams`; dostęp do przestrzeni — pochodne `Membership` | zespół, Administracja → Zespoły; ekran Zespół w przestrzeni (trasa `zespol`) |
| Wycofany projekt / proces | `Project.archived`, `Process.archived` | „Wycofaj projekt/proces”, „Przywróć”, „pokaż wycofane” |
| Trwałe usunięcie (ADR-35) | `services/deletion.py`, `DELETE /workspaces`, `/projects`, `/processes/{id}`, `DeletedObject` | „Usuń przestrzeń/projekt/proces”, „Usuń trwale”, „Trwale usunięte” |
| Dziennik audytu / historia | `AuditEvent`, `services/audit.py` | Historia |

## Model wymagań

| Pojęcie | W kodzie | W interfejsie |
|---|---|---|
| Artefakt | `Artifact`, `type` | artefakt / element |
| Storka (user story) | `ArtifactType.story` | User story |
| Reguła biznesowa | `rule` | Reguła |
| Pojęcie (słownik) | `term` | Pojęcie |
| Obiekt danych | `data_object` | Obiekt danych |
| Komponent | `component` | Komponent |
| Wymaganie niefunkcjonalne | `nfr` | Wymaganie niefunkcjonalne |
| Decyzja | `decision` | Decyzja |
| Biblioteka projektu | artefakty inne niż storki, `category` (ADR-12), trasa `biblioteka` | Biblioteka, element biblioteki |
| Artefakt przestrzeni | `project_id IS NULL` | (wspólny dla projektów) |
| Wersja treści | `ArtifactVersion`, `current_version` | wersja |
| Kryteria akceptacji | `attributes["acceptance_criteria"]` | kryteria akceptacji |
| Notatka | `ArtifactNote` | notatka |
| Pytanie do biznesu | `StoryQuestion` (`number` #1…), `QuestionEntry` | pytanie, wpis: odpowiedź biznesu / doprecyzowanie / notatka |
| Adresat pytania | `addressees`, `QUESTION_ADDRESSEES` | adresat |

## Powiązania i aktualność

| Pojęcie | W kodzie | W interfejsie |
|---|---|---|
| Powiązanie (relacja) | `Relation`, źródło → cel, `RelationType` | powiązanie, np. „stosuje regułę” / „stosowana przez” |
| Relacja zależności | `DEPENDENCY_RELATIONS` | — |
| Podejrzane powiązanie | `RelationStatus.suspect` | podejrzane powiązanie |
| Do aktualizacji (dawniej „do przeglądu”) | `review_required`, trasa `aktualizacja`, `POST /artifacts/{id}/review` | Do aktualizacji, „Potwierdź aktualność” |
| Analiza wpływu | `services/artifacts.impact`, `/impact` | wpływ zmiany |
| Mapa powiązań | `services/graph.py`, trasa `mapa` | Mapa |
| Kandydat do biblioteki | `reuse_candidates` (skrypt, ADR-15) | kandydaci do biblioteki |
| Odrzucona sugestia | `ReuseDismissal`, `fingerprint` | odrzucone sugestie, „Przywróć” |
| Wyodrębnienie reguły | `extract_rule`, `/extract-rule` | „Wyodrębnij jako regułę” |

## Przepływ pracy

| Pojęcie | W kodzie | W interfejsie |
|---|---|---|
| Status storki | `STORY_STATUSES` | szkic → w analizie → do weryfikacji → do poprawy / zatwierdzona → przekazana do realizacji; wstrzymana, anulowana |
| Status elementu biblioteki | `LIBRARY_STATUSES` | szkic, obowiązuje, wycofany |
| Definition of Ready | `workflow.readiness_problems` | warunki zatwierdzenia |
| Pochodzenie zmiany | `Origin` | człowiek, AI, import, system |

## Integracje i transkrypty (ADR-21)

| Pojęcie | W kodzie | W interfejsie |
|---|---|---|
| Integracja | `IntegrationAdapter`, `IntegrationSystem` (jira, confluence, teams), `services/integrations.py`, trasa `integracje` | zakładka Integracje; Jira, Confluence, Microsoft Teams |
| Symulacja | `AWB_INTEGRATIONS_MODE=mock` (albo projekt na symulacji przy `live`), `MockAdapter`, tabele `mock_*` | znacznik „symulacja”, dopisek „(symulacja)” w historii, „Symuluj awarię”, „Zakończ awarię”, „Przywróć dane symulacji” |
| Powiązanie z systemem | `ExternalLink`, `LinkDirection` | powiązania i synchronizacja; „wysłane z AWB” / „pobrane do AWB” |
| Stan synchronizacji | `SyncStatus` (liczony, nie w bazie), `synced_hash` | zsynchronizowane, zmiany w AWB, zmiany w systemie, konflikt, system niedostępny, usunięte w systemie |
| Przekazanie do Jiry | `POST /artifacts/{id}/integrations/jira/send` (kolejka wysyłki), `integration.queued` | „Przekaż do Jiry” (storka zatwierdzona) |
| Rejestr pytań | `subject_type = question_register` | strona „rejestr pytań do biznesu” publikowana w Confluence |
| Transkrypt | `integrations/transcripts.py` (`Segment`), `mock_data/teams/`, `examples/…/transkrypty/` | nagranie w zakładce Teams, wypowiedzi z mówcą i czasem |

## Atlassian Cloud i tryb integracji (iteracja 15, ADR-31)

| Pojęcie | W kodzie | W interfejsie |
|---|---|---|
| Tryb integracji (serwera) | `AWB_INTEGRATIONS_MODE` = mock / off / live, `registry.mode()` | w `live` administrator może przełączyć projekt; w `mock` wszystko jest symulacją |
| Tryb integracji projektu | `integration_settings.mode` (`simulation` / `atlassian`), `registry.project_mode`, `effective_mode`, `PUT …/integrations/mode` | „Tryb integracji: symulacja / Atlassian Cloud (witryna)”, przyciski „Przełącz na Atlassian Cloud” / „Wróć do symulacji” (administrator, Ustawienia → projekt → „Integracje: Atlassian Cloud”) |
| Atlassian Cloud | `integrations/atlassian/`, `JiraCloudAdapter`, `ConfluenceCloudAdapter`, `AWB_ATLASSIAN_*` | znacznik „Jira Cloud” / „Confluence Cloud” zamiast „symulacja” |
| Klucz projektu w Jirze | `integration_settings.jira_project_key`, `services/integrations.jira_key` | pole w ustawieniach integracji projektu (domyślnie klucz projektu AWB) |
| Klucz z Jiry przy storce (ADR-39) | `ArtifactOut.jira` (`JiraRef`), z `external_links` | drugi klucz obok klucza storki, np. „H-01 HIPO-19” |
| Sprawdź połączenie | `check_connection`, `POST …/integrations/check-connection`, `ConnectionCheckOut` | przycisk i lista kontrolna ze znacznikami ✓ / ✗ / ! (administrator, lider zespołu) |

## Integracje przez skrzynkę i kolejkę wysyłki (iteracja 14, ADR-30)

| Pojęcie | W kodzie | W interfejsie |
|---|---|---|
| Propozycja z integracji | `Proposal.origin = integration` (`ProposalOrigin`), `external_ref`, `external_link_id`, `operation_id` puste | propozycja ze znacznikiem „integracja” (Jira) zamiast „AI”; bez wpływu na „Zużycie AI” |
| Konflikt | propozycja `update_artifact` z `payload.conflict = true` | „konflikt”: trzy decyzje — przyjmij wersję z systemu, „Zostaw wersję AWB i wyślij”, „Popraw i akceptuj” |
| Kolejka wysyłki (outbox) | `IntegrationOutbox`, `OutboxStatus`, `services/outbox.py`, `GET …/integrations/outbox` | „w kolejce”, „ponawianie”, „wysłane”, „błąd — ponów ręcznie” |
| Ustawienia integracji projektu | `projects.integration_settings`, `GET/PUT …/integrations/settings` | typy zgłoszeń z Jiry, mapowanie etykiet i komponentów na kroki, domyślne miejsce publikacji (zmienia lider zespołu) |
| Zestawienie | `ExternalLink.subject_type = collection`, `subject_meta.kind` (stories / library) | publikowane w Confluence zestawienie storek albo elementów biblioteki (jedna strona) |
| Miejsce publikacji | `container` (przestrzeń), `parent_id`, `parent_title` | „przestrzeń” i „strona nadrzędna” w Confluence |
| Strona Confluence jako źródło | `POST …/sources/confluence`, `meta.confluence` | Źródła → „Z Confluence”: źródło typu „dokument” z odnośnikiem do strony |

## Asystent storki (iteracja 9, ADR-23)

| Pojęcie | W kodzie | W interfejsie |
|---|---|---|
| Szablon storki | `StoryTemplate`, `story_templates`, `attributes.template_id`, `services/story_templates.py`, trasa `szablony` | szablon, „Szablony storek”, „Zapisz jako szablon” |
| Kreator storki | `pages/StoryEditor.tsx`, trasy `storka/nowa`, `storka/:id/edycja` | „Dodaj user story”, „Edytuj” (pełnoekranowo); baner „Przywrócono niezapisany szkic” |
| Szkic storki | `localStorage` `awb.draft.story.*` | szkic, „Odrzuć szkic” |
| Gotowość storki | `story_assist.checklist()`, `workflow.gate_reason()`, `GATED` | lista „Gotowość”; „Nie można przekazać do weryfikacji: uzupełnij storkę: …” |
| Podpowiedzi | `story_assist.assess()`, `POST /projects/{id}/story-check` | panel podpowiedzi obok kreatora; „Powiąż: <relacja> <klucz>” |
| Odwołanie „#” | `components/RichText.tsx` (odnośnik `?a=<id>`) | wpisanie „#” w treści |

## Asystent AI w edytorze (iteracja 10, ADR-25)

| Pojęcie | W kodzie | W interfejsie |
|---|---|---|
| Pomoc AI w kreatorze | `components/StoryAi.tsx`, `services/story_ai.py`, `POST /projects/{id}/story-assist/{action}`, skill `ba-story-assist` | panel „Pomoc AI”: „Oceń storkę (AI)”, „Uzupełnij kryteria”, „Zredaguj ze szkicu” |
| Ocena storki | `story_ai.score()`, `AiOperationKind.story_quality`, kody Q01–Q12 | „62/100”, uwagi z dopiskiem „skrypt” albo „AI”, „sam skrypt: 70” |
| Propozycja do szkicu | `ProposalKind.draft_change`, `POST /proposals/{id}/draft-decision` | „zmiana w szkicu storki”: Przyjmij / Popraw / Odrzuć („przyjęta do szkicu”) |
| Status ustalenia | `FINDING_STATUSES` (`payload.finding_status`), osobno od pewności | potwierdzone (wynika z R-01) / założenie (do potwierdzenia z biznesem) / otwarte; zob. ADR-24 w PR 31 |
| Wersja z pomocą AI | `artifact_versions.ai_operation_id`, `ai_proposal_ids` przy zapisie | „zmiana z pomocą AI (2 z 3 propozycji przyjęte)” |
| Pamięć wyników | `ai_operations.input_hash`, `cached`, pole `force` | „treść się nie zmieniła, bez nowego zapytania”, „Uruchom ponownie” |
| Dzienny limit zapytań | `AWB_AI_DAILY_REQUEST_LIMIT`, `AWB_AI_DAILY_RESET_HOUR`, `ai_operations.requests`, `GET /ai/usage/today`, 429 | „AI dziś: x z y zapytań”, „Limit darmowego AI na dziś wyczerpany, wróci o 09:00” |
| Bramka skryptowa | `story_ai.gate()` | odmowa przy pustej storce; ocena bez kryteriów bez modelu |
| Pole do uzupełnienia | stała `TODO` = `{do uzupełnienia}` | miejsce, o którym szkic milczy |

## Źródła, propozycje i AI (iteracja 8, ADR-19, ADR-20)

| Pojęcie | W kodzie | W interfejsie |
|---|---|---|
| Źródło | `Source`, `SourceKind` (transcript, document, note), trasa `zrodla` | Źródła; transkrypt, dokument, notatka |
| Fragment źródła | `SourceFragment` (`speaker`, `start_ms`, `text`) | fragment, wypowiedź z mówcą i czasem |
| Maskowanie danych osobowych | `services/masking.py`, znaczniki `[OSOBA-n]`, `[PESEL-n]`, `[TELEFON-n]`, `[EMAIL-n]`, `[NRB-n]`, `[DOWOD-n]` | „Jak widzi model” (podgląd), „Oryginał” |
| Podgląd przed importem | `services/sources.analyze`, `POST …/sources/analyze` (ADR-22) | w „Dodaj źródło”: rozpoznany format, mówcy, osoby do zamaskowania, ostrzeżenia |
| Dodatkowe osoby do zamaskowania | `Source.meta.extra_people`, `PUT /sources/{id}/mask-people` | pole w „Jak widzi model” |
| Operacja AI | `AiOperation`, `AiOperationStatus`, `/ai-operations` | ekstrakcja ze źródła: w kolejce / w toku / zakończona / błąd; tokeny i koszt |
| Dostawca AI | `AiProvider`, `AWB_AI_PROVIDER` (simulated, anthropic, openai) | stopka „AI: tryb symulacji”, „AI: API zgodne z OpenAI · <model> (darmowy plan)” |
| Tryb symulacji AI | `providers/simulated.py`, `ai/recordings/` | „AI: tryb symulacji” (nagrania i heurystyka, bez klucza) |
| Skill w aplikacji | `ai/skills.py`, `skills/ba-transcript-extract/` | — (wersja skilla zapisana w operacji: `ai_operations.skill_version`) |
| Propozycja | `Proposal`, `ProposalKind` (new_artifact, update_artifact, new_question), `ref` N-01… | nowy element, możliwa aktualizacja, pytanie do biznesu |
| Skrzynka propozycji | `/projects/{id}/proposals`, trasa `propozycje` | Propozycje (z licznikiem „do decyzji”) |
| Decyzja o propozycji | `ProposalStatus`, `proposal.accepted/edited/rejected/superseded` | zaakceptowana, zaakceptowana z poprawką („Popraw i akceptuj”), odrzucona (z powodem), nieaktualna |
| Pochodzenie | `artifact_versions.proposal_id`, `GET /artifacts/{id}/provenance`, `Origin.ai` | sekcja „Pochodzenie” w panelu artefaktu, znacznik AI w historii |
| Podobny element | `payload.similar_to` | podpowiedź „podobny element” na karcie propozycji |
| Status ustalenia (ADR-24) | `FINDING_STATUSES`, `payload.finding_status`, `FINDING_STATUS_LABEL_PL` | potwierdzone, propozycja, założenie, otwarte, odrzucone (chip na karcie propozycji) |
| Pewność odczytu | `Proposal.confidence`, „confidence” w wyniku skilla | „pewność odczytu N%” — jak pewnie model odczytał wypowiedź; to nie to samo co status ustalenia |
| Przebieg ustaleń | `decision_log` w wyniku skilla i `result_summary` | „Przebieg ustaleń” przy źródle: temat, stanowisko, status, cytat; pokazuje też decyzje zmienione w trakcie spotkania |
| Zestaw testowy | `examples/…/ocena-ekstrakcji/`, `ai/evaluate.py`, `result_summary.evaluation` | „Zestaw testowy: …” przy imporcie, „Ocena na zestawie testowym” przy źródle |
| Poziom modelu (ADR-26) | `AiTier`, `ai_operations.tier`, `AI_TIER_LABEL_PL` | mały, średni, duży (przy akcji AI i w panelu) |
| Routing modeli (ADR-26) | `ai/routing.py`, `AWB_AI_TIER_OF`, `AWB_AI_MODEL_*` | „model: … · poziom: …” przy przyciskach Pomocy AI; sekcja routingu w „Zużyciu AI” |
| Zapasowy dostawca (ADR-26) | `AiProviderSlot.secondary`, `ai_operations.provider_slot`, `AWB_AI_SECONDARY_*` | „Użyj zapasowego dostawcy (…)”, znacznik „zapasowy”; tylko za zgodą analityka |
| Zużycie AI (ADR-26) | `services/ai_usage.py`, `GET /projects/{id}/ai-usage`, `pages/AiUsage.tsx` | zakładka „Zużycie AI” lidera zespołu |
| Wymyślone wymaganie | sekcja `zakazane` w `*-oczekiwane.json`, miara `wymyslone_wymagania` | „wymyślone wymagania” w ocenie — treść, której rozmowa nie uzasadnia |

## Planowanie i pulpit lidera (iteracja 12, ADR-27)

| Pojęcie | W kodzie | W interfejsie |
|---|---|---|
| Sprint | `Sprint` (`number`, `name`, `starts_on`, `ends_on`, `goal`), `artifacts.sprint_id`, `/projects/{id}/sprints` | sprint, „Sprint 8 · 11–22 sty · planowany” |
| Stan sprintu | `services/planning.sprint_state`: `undated`, `planned`, `active`, `to_close`, `overdue`, `closed` (`SPRINT_STATE_LABEL_PL`) | bez dat, planowany, trwa, do zamknięcia, przeterminowany, zamknięty |
| Zamknięcie sprintu | `POST /sprints/{id}/close` (`move` / `unassign`), `sprints.closed_at` | „Zamknij sprint”, „przenieś do następnego sprintu”, „zostaw bez sprintu” |
| Termin gotowości | `artifacts.due_date` (ręczny), `ArtifactOut.due`, `due_source` (`sprint` / `manual`) | termin gotowości, „do 7 sty” |
| Stan terminu | `due_state`: `ok`, `due_soon`, `overdue`, `done_on_time`, `done_late`, `none` (`DUE_STATE_LABEL_PL`) | w terminie, zbliża się termin („za 2 dni”), po terminie, gotowa na czas, gotowa po terminie, bez terminu |
| Bufor gotowości | `projects.ready_buffer_days` | „bufor gotowości (dni robocze)” |
| Limit w toku | `projects.wip_limit` | limit storek w toku na analityka |
| Pulpit lidera | `GET /projects/{id}/dashboard`, `services/dashboard.py`, `scope` team / process / mine | Pulpit, „Moje terminy” |

## Operacje AI w pracy analityka (iteracja 17, ADR-33)

| Pojęcie | W kodzie | W interfejsie |
|---|---|---|
| Dostosowanie do zmiany | `story_rule_update`, akcja `rule_update`, `story_ai_extra.changes_for` | „Dostosuj do zmiany (AI)” (baner „Do aktualizacji”, kreator), werdykt „Zmiana dotyczy storki” / „Bez wpływu na storkę” |
| Pytania do storki | `story_questions`, akcje `questions` (tryb `gaps`) i `compliance`; propozycje `new_question` z `payload.origin_label` | „Zaproponuj pytania (AI)”, „Obszary do potwierdzenia (AI)”, „Dodaj do pytań” |
| Scenariusze testowe | `story_test_scenarios`, akcja `scenarios`, `result_summary.markdown` | „Scenariusze testowe (AI)”, „Kopiuj raport” |
| Podpowiedź kroku | `step_suggest`, `payload.step_suggestion` (`by` skrypt / AI), `services/ai_actions.py` | „Zaproponuj kroki”, „Podpowiedź: S7 …”, „Użyj podpowiedzi” |
| Treść elementu biblioteki z kandydata | `library_draft`, `POST /projects/{id}/library-draft` | „Zaproponuj treść (AI)”, „Utwórz regułę z tej treści” |
| AI Coach (ADR-40) — porady i podsumowanie | `services/ai_coach.py`, `coach_summary`, `GET /projects/{id}/ai-coach`, `POST …/ai-coach/summary` | sekcja „AI Coach” w „Zużycie AI”, „Podsumuj z AI”, etykiety „do poprawy”, „warto wiedzieć”, „działa dobrze” |
| Ocena skilli | `app/ai/evaluate_skills.py`, zestawy `examples/kredyt-gotowkowy/ocena-skilli/` | — (narzędzie dla autora skilli) |

## Pojęcia planowane (jeszcze nie w kodzie)

Pakiet wiedzy w aplikacji (ADR-06), uwagi analiz (FINDING) — zob. dokument główny. Gdy powstaną, dopisz je tutaj.
