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

## Pojęcia planowane (jeszcze nie w kodzie)

Skrzynka propozycji (ADR-02), pakiet wiedzy (ADR-06), operacja AI, źródło i pochodzenie (M1), uwagi analiz (FINDING) — zob. dokument główny. Gdy powstaną, dopisz je tutaj.
