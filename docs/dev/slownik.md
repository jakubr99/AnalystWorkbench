# Słownik: pojęcie ↔ kod ↔ interfejs

Te same rzeczy nazywamy tak samo w rozmowie, kodzie i interfejsie. Definicje biznesowe: `docs/analyst-workbench.md`, sekcja 12. Etykiety w interfejsie pochodzą z `frontend/src/lib/labels.ts` (i ich odpowiedników w `backend/app/models/enums.py`).

## Organizacja

| Pojęcie | W kodzie | W interfejsie |
|---|---|---|
| Przestrzeń robocza | `Workspace`, `workspace_id`, trasa `/w/` | przestrzeń |
| Projekt | `Project` (`key`, np. KRED), trasa `/p/` | projekt |
| Proces / krok procesu | `Process`, `ProcessStep` (`code` S1…) | proces, krok |
| Członkostwo, rola | `Membership`, `Role` | czytelnik, kontrybutor, analityk, lider zespołu (`owner`) |
| Administrator systemu | `User.is_admin`, `AWB_ADMIN_EMAILS`, trasa `/ustawienia` | administrator, Ustawienia |
| Lider procesu | `Process.lead_id`, `PUT /processes/{id}/lead`, `require_process_editor` | lider procesu, „prowadzisz” (wybierany z zespołu projektu, w nim ma rolę lidera zespołu) |
| Wycofana przestrzeń | `Workspace.archived`, `PATCH /workspaces/{id}` | „Wycofaj przestrzeń”, „pokaż wycofane”, „Przywróć” |
| Zespół (ADR-18) | `Team`, `TeamMember`, `Project.team_id`, `/teams`; dostęp do przestrzeni — pochodne `Membership` | zespół, Administracja → Zespoły; ekran Zespół w przestrzeni (trasa `zespol`) |
| Wycofany projekt / proces | `Project.archived`, `Process.archived` | „Wycofaj projekt/proces”, „Przywróć”, „pokaż wycofane” |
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
| Symulacja | `AWB_INTEGRATIONS_MODE=mock`, `MockAdapter`, tabele `mock_*` | znacznik „symulacja”, dopisek „(symulacja)” w historii, „Symuluj awarię”, „Zakończ awarię”, „Przywróć dane symulacji” |
| Powiązanie z systemem | `ExternalLink`, `LinkDirection` | powiązania i synchronizacja; „wysłane z AWB” / „pobrane do AWB” |
| Stan synchronizacji | `SyncStatus` (liczony, nie w bazie), `synced_hash` | zsynchronizowane, zmiany w AWB, zmiany w systemie, konflikt, system niedostępny, usunięte w systemie |
| Przekazanie do Jiry | `POST /artifacts/{id}/integrations/jira/push`, `integration.pushed` | „Przekaż do Jiry” (storka zatwierdzona) |
| Rejestr pytań | `subject_type = question_register` | strona „rejestr pytań do biznesu” publikowana w Confluence |
| Transkrypt | `integrations/transcripts.py` (`Segment`), `mock_data/teams/`, `examples/…/transkrypty/` | nagranie w zakładce Teams, wypowiedzi z mówcą i czasem |

## Asystent storki (iteracja 9, ADR-23)

| Pojęcie | W kodzie | W interfejsie |
|---|---|---|
| Szablon storki | `StoryTemplate`, `story_templates`, `attributes.template_id`, `services/story_templates.py`, trasa `szablony` | szablon, „Szablony storek”, „Zapisz jako szablon” |
| Kreator storki | `pages/StoryEditor.tsx`, trasy `storka/nowa`, `storka/:id/edycja` | „Dodaj user story”, „Edytuj” (pełnoekranowo); baner „Przywrócono niezapisany szkic” |
| Szkic storki | `localStorage` `awb.draft.story.*` | szkic, „Odrzuć szkic” |
| Gotowość storki | `story_assist.checklist()`, `workflow.gate_reason()`, `GATED` | lista „Gotowość”; „Nie można przekazać do weryfikacji: uzupełnij storkę: …” |
| Podpowiedzi | `story_assist.assess()`, `POST /projects/{id}/story-check` | panel podpowiedzi obok kreatora; „Powiąż: <relacja> <klucz>” |
| Odwołanie „#” | `components/RichText.tsx` (odnośnik `?a=<id>`) | wpisanie „#” w treści |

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
| Wymyślone wymaganie | sekcja `zakazane` w `*-oczekiwane.json`, miara `wymyslone_wymagania` | „wymyślone wymagania” w ocenie — treść, której rozmowa nie uzasadnia |

## Pojęcia planowane (jeszcze nie w kodzie)

Pakiet wiedzy w aplikacji (ADR-06), uwagi analiz (FINDING), panel „Zużycie AI” — zob. dokument główny. Gdy powstaną, dopisz je tutaj.
