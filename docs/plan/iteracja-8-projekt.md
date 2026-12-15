# Iteracja 8 — projekt techniczny: źródła, skrzynka propozycji, warstwa dostawcy AI

> Status: **propozycja do przeglądu** (2026-12-14), bez kodu. Założenia oznaczone **Z8-n** zebrane na końcu. Plan całości: [`iteracje-8-plus.md`](iteracje-8-plus.md). Proponowane decyzje architektoniczne: ADR-19 i ADR-20 w dokumencie głównym (status „proponowana”).
>
> Ten dokument opisuje stan **docelowy** iteracji. Po jej zakończeniu fakty przechodzą do `docs/dev/` (architektura, model danych, konwencje API, słownik), a ten plik zostaje jako zapis projektu.

## 1. Cel i scenariusz demo

Analityk wgrywa transkrypt warsztatu (albo wybiera go z bazy transkryptów), wskazuje proces i uruchamia ekstrakcję. Po chwili w **skrzynce propozycji** widzi propozycje storek, pytań do biznesu, reguł i pojęć — każdą z krokiem procesu, pewnością i **cytatem** z transkryptu. Akceptuje, poprawia lub odrzuca każdą. Zaakceptowana storka pojawia się na tablicy z pochodzeniem „AI · transkrypt …”, a historia pokazuje, że powstała z propozycji AI i kto ją zatwierdził.

Odpowiada to M1 (US-1.1, US-1.2, US-1.3) i M8 (US-8.1) oraz scenariuszom Gherkin z sekcji M1 dokumentu głównego.

**Scenariusz demo (tryb symulacji, bez klucza API):**

1. Proces „Wniosek o kredyt gotówkowy online” → zakładka **Źródła** → „Wczytaj przykładowy transkrypt” → wybór `01-…` z bazy transkryptów.
2. Podgląd źródła: fragmenty z mówcą i czasem; dane osobowe w podglądzie dla modelu zamaskowane (`[PESEL-1]`, `[OSOBA-2]`).
3. „Uruchom ekstrakcję” → szacunek tokenów i kosztu → operacja w tle, pasek postępu.
4. **Propozycje** (zakładka w nawigacji z licznikiem): karty pogrupowane wg typu; kliknięcie cytatu podświetla fragment źródła; jedna karta to „możliwa aktualizacja” storki A-01 z widokiem różnic.
5. Akceptacja storki → storka na tablicy pod wskazanym krokiem; odrzucenie pytania z powodem „już zadane”; zbiorcza akceptacja pojęć.
6. Panel storki → sekcja **Pochodzenie** (źródło, cytat, operacja AI: dostawca, model, tokeny, koszt).

## 2. Zakres

| W zakresie | Poza zakresem (iteracja) |
|---|---|
| Źródła: transkrypt VTT/SRT/TXT, dokument TXT/MD/DOCX, wklejony tekst; podział na fragmenty | PDF, BPMN, OpenAPI (backlog) |
| Maskowanie danych osobowych przed modelem (skrypt, odwracalne) | Maskowanie oparte na modelu NER |
| Warstwa `AiProvider`: adapter **symulacja** i **Anthropic API** | Drugi dostawca, routing per poziom, panel zużycia (11) |
| Operacje AI w tle (kolejka w bazie), rejestr operacji z tokenami i kosztem | Budżety, alerty (backlog) |
| Skill `ba-transcript-extract` + schemat JSON | Uruchamianie pozostałych skilli z aplikacji (10, 14) |
| Skrzynka propozycji: akceptuj / popraw i akceptuj / odrzuć, akcje zbiorcze, „możliwa aktualizacja” | Import z Jiry i „zmiany w systemie” jako propozycje (12) |
| Pochodzenie w panelu artefaktu, znacznik AI w historii | Pełny dziennik operacji AI z podglądem wejścia/wyjścia (11) |
| „Wczytaj przykładowy transkrypt” z `examples/kredyt-gotowkowy/transkrypty/` | Pobieranie transkryptów z Teams przez adapter integracji (12) |
| Deduplikacja skryptem (podobieństwo z `services/graph.py`) | Embeddingi pgvector (backlog) |

## 3. Potok ekstrakcji (ADR-15: skrypt → model → skrypt)

```
wgranie ──► [1] parsowanie ──► [2] maskowanie ──► [3] kontekst z grafu ──► [4] model (skill)
                (skrypt)          (skrypt)            (skrypt)               AiProvider
                                                                                 │
skrzynka ◄── [7] zapis propozycji ◄── [6] deduplikacja ◄── [5] walidacja i odmaskowanie
              + operacja AI           (skrypt)              (skrypt)
```

| Krok | Co robi | Gdzie (proponowany plik) | Deterministyczny |
|---|---|---|---|
| 1. Parsowanie | VTT/SRT: bloki z czasem i mówcą (`<v Imię>` / „Imię:”); TXT/MD: akapity, wiersze „Mówca: tekst”; DOCX: akapity (python-docx). Wynik: lista fragmentów `seq, speaker, start_ms, end_ms, text`. Limit rozmiaru pliku (Z8-3) | `services/sources.py`, `services/parsing.py` | tak |
| 2. Maskowanie | Wyrażenia regularne: PESEL (z sumą kontrolną), NRB/IBAN, numer dowodu, e-mail, telefon, kwoty przy nazwisku; imiona i nazwiska z listy uczestników i nagłówków mówców → `[OSOBA-n]`. Mapa zamian w pamięci operacji, nie w bazie (Z8-4) | `services/masking.py` | tak |
| 3. Kontekst | Kroki procesu (kod, nazwa), storki procesu (klucz, tytuł, krok — bez pełnej treści), elementy biblioteki: pojęcia i reguły (klucz, tytuł), otwarte pytania storek procesu. Szacunek tokenów (znaki / 4 — wystarczy do decyzji o potwierdzeniu) | `ai/context.py` | tak |
| 4. Model | Prompt systemowy = treść `SKILL.md` + pliki `references/` (część stała, oznaczona do cache), wiadomość = kontekst + zamaskowane fragmenty z identyfikatorami `F-001…`. Wyjście JSON wg `schema.json` skilla | `ai/provider.py`, `ai/providers/*.py`, `ai/skills.py` | nie (poza symulacją) |
| 5. Walidacja | Zgodność ze schematem (Pydantic); każdy cytat musi istnieć w fragmencie o podanym `F-xxx` (porównanie po normalizacji białych znaków i wielkości liter); kod kroku musi istnieć, inaczej „do przypisania”; propozycja bez poprawnego cytatu jest **odrzucana przez skrypt** i liczona w operacji jako `dropped`. Jedno ponowienie z opisem błędów, gdy JSON niepoprawny | `ai/validate.py` | tak |
| 6. Deduplikacja | Dla propozycji storki/reguły/pojęcia: podobieństwo tytułu i treści do istniejących artefaktów (funkcje `_analyze` / `_similar` z `services/graph.py`, wydzielone do wspólnego modułu) → `kind = update_artifact` z `target_artifact_id`; duplikaty w obrębie jednej operacji scalane | `services/proposals.py` | tak |
| 7. Zapis | Propozycje (odmaskowane), operacja AI (tokeny, koszt, czas, wynik), wpis audytu | `services/proposals.py`, `services/ai_operations.py` | tak |

**Długie transkrypty:** w iteracji 8 jedno wywołanie, o ile zamaskowane fragmenty + kontekst mieszczą się w limicie z konfiguracji (domyślnie ok. 60 000 tokenów — godzinny warsztat to zwykle 10–15 tys.). Powyżej limitu: podział na okna fragmentów z zakładką, wyniki scalane deduplikacją z kroku 6 (Z8-5). Agent („import pogłębiony”) — backlog (ADR-15).

**Wstrzyknięcie poleceń w transkrypcie:** treść źródła jest zawsze danymi — w prompcie w wyraźnie oznaczonym bloku, model nie ma narzędzi, wynik przechodzi przez schemat i walidację cytatów, a nic nie trafia do modelu wymagań bez akceptacji.

## 4. Warstwa dostawcy AI (proponowany ADR-19)

```python
# backend/app/ai/provider.py — kształt interfejsu (szkic, nie kod do skopiowania)
class AiRequest:      skill: str; skill_version: str; tier: Literal["small", "medium", "large"]
                      system: str; messages: list[...]; output_schema: dict; max_tokens: int
class AiUsage:        input_tokens; output_tokens; cache_read_tokens; cache_write_tokens
class AiResponse:     content: dict (JSON); raw_text: str; usage: AiUsage; model: str; latency_ms: int
class AiProvider(Protocol):
    name: str
    def complete(self, request: AiRequest) -> AiResponse: ...
```

| Adapter | Kiedy | Zachowanie |
|---|---|---|
| `simulated` (domyślny) | Demo, testy, CI, brak klucza | (a) **nagrania**: jeśli skrót treści źródła odpowiada transkryptowi z bazy, zwraca zapisaną odpowiedź z `backend/app/ai/recordings/<skill>/<skrót>.json` (z prawdziwymi cytatami); (b) dla innych źródeł **heurystyka skryptowa**: zdania z „musi / powinien / chcemy / klient może” → storki, zdania pytające → pytania, „X to Y” → pojęcia; zawsze z cytatem i niską pewnością. Zużycie liczone szacunkiem, koszt 0, model „symulacja”. Interfejs pokazuje wyraźnie „AI: tryb symulacji” |
| `anthropic` | `AWB_AI_PROVIDER=anthropic` + `AWB_AI_API_KEY` | Messages API przez `httpx` (bez SDK, żeby adapter był wzorem dla kolejnych); wymuszenie JSON wg schematu (structured output / narzędzie z `input_schema`, zależnie od możliwości modelu — do sprawdzenia przy implementacji z aktualną dokumentacją); tokeny z pola `usage` odpowiedzi; model z konfiguracji per poziom (`AWB_AI_MODEL_SMALL/MEDIUM/LARGE`, domyślnie rodzina Claude 5.5: Haiku / Sonnet / Opus) |

- **Skille jako prompt systemowy (ADR-19):** aplikacja czyta `skills/<nazwa>/SKILL.md`, `references/*` i `schema.json` z repozytorium (kopiowane do obrazu Docker) i składa z nich prompt systemowy. Wersja skilla = skrót SHA zawartości katalogu, zapisywany w operacji (ADR-05). Skills API dostawcy nie jest wymagane — to zamyka ryzyko „niedostępność skilli na platformie banku” z sekcji 9 i jest warunkiem wymienności dostawcy.
- **Koszt:** tabela cen w konfiguracji (`AWB_AI_PRICES` — JSON: model → cena za 1 mln tokenów wejścia, wyjścia, odczytu i zapisu cache). Koszt liczy kod, nie model (uwaga 36). Brak ceny dla modelu → koszt pusty i ostrzeżenie w logu.
- **Konfiguracja (nowe zmienne):** `AWB_AI_PROVIDER` (`simulated` | `anthropic`), `AWB_AI_API_KEY`, `AWB_AI_BASE_URL` (opcjonalnie, np. brama korporacyjna), `AWB_AI_MODEL_*`, `AWB_AI_PRICES`, `AWB_AI_MAX_INPUT_TOKENS`, `AWB_AI_TIMEOUT_S`. Zmiana `render.yaml` (zmienne na demo) tylko po zgodzie Jakuba — w iteracji 8 demo zostaje w trybie symulacji, więc zmiana nie jest potrzebna (Z8-1).

## 5. Operacje AI w tle (proponowany ADR-20)

Ekstrakcja trwa od kilku do kilkudziesięciu sekund — nie może blokować żądania HTTP (wymaganie niefunkcjonalne „operacje AI asynchroniczne z postępem”).

- Tabela `ai_operations` jest jednocześnie **kolejką zadań**: `POST …/extract` zapisuje operację `queued` i zwraca **202** z jej identyfikatorem.
- **Wątek roboczy w procesie aplikacji** (start w `lifespan` FastAPI) co sekundę pobiera zadanie zapytaniem `SELECT … FOR UPDATE SKIP LOCKED`, ustawia `running`, wykonuje potok we **własnej sesji i transakcji** (wyjątek od „jedna transakcja na żądanie” — to nie jest żądanie; niezmiennik 7 dotyczy żądań HTTP), na końcu `succeeded` / `failed` z komunikatem po polsku.
- **Po restarcie** (Render usypia darmową usługę) operacje `running` starsze niż `AWB_AI_TIMEOUT_S` × 2 przechodzą w `failed` z komunikatem „przerwana — uruchom ponownie”.
- Front odpytuje `GET /ai-operations/{id}` co 2 s (TanStack Query `refetchInterval`) do stanu końcowego, potem unieważnia listę propozycji.
- W testach wątek jest wyłączony (`AWB_AI_WORKER=false`), a test wywołuje funkcję `run_next_operation(session)` bezpośrednio — bez mockowania bazy.
- Alternatywy odrzucone: `BackgroundTasks` FastAPI (zadanie ginie przy restarcie, brak stanu), Celery/Redis (drugi kontener, sprzeczne z ADR-10 na tym etapie). Docelowy outbox z ADR-04 może użyć tej samej tabeli-kolejki.

## 6. Model danych

Nowe tabele (szczegóły typów i kaskad ustalane w migracji; konwencje z `docs/dev/model-danych.md`):

| Tabela | Najważniejsze pola | Uwagi |
|---|---|---|
| `sources` | `id`, `workspace_id`, `project_id`, `process_id` (NULL = cały projekt), `kind`, `title`, `filename`, `media_type`, `content_sha256`, `meta` JSONB (data spotkania, uczestnicy, `origin_ref` — np. plik z bazy transkryptów lub w iteracji 12 rekord Teams/Confluence), `fragment_count`, `created_by`, `created_at`, `archived` | Unikalne (`project_id`, `content_sha256`) — ponowne wgranie tego samego pliku zwraca istniejące źródło (409 z odnośnikiem). Treść oryginału nie jest przechowywana osobno — składa się z fragmentów (Z8-2) |
| `source_fragments` | `id`, `source_id`, `seq`, `speaker`, `start_ms`, `end_ms`, `text` | Unikalne (`source_id`, `seq`). Kolumna `embedding vector` — dopiero z embeddingami (backlog) |
| `ai_operations` | `id`, `workspace_id`, `project_id`, `kind`, `status`, `requested_by`, `source_id` (opcjonalnie), `skill`, `skill_version`, `provider`, `model`, `input_tokens`, `output_tokens`, `cache_read_tokens`, `cache_write_tokens`, `estimated_input_tokens`, `cost` NUMERIC(12,6), `latency_ms`, `error`, `result_summary` JSONB (`proposed`, `dropped`, `retries`), `created_at`, `started_at`, `finished_at` | Odpowiada `AI_OPERATION` z sekcji 7.3. Liczniki akceptacji/odrzuceń **wyliczane** z `proposals` (jedno źródło prawdy), nie przechowywane |
| `proposals` | `id`, `operation_id`, `workspace_id`, `project_id`, `source_id`, `kind`, `artifact_type`, `target_artifact_id` (dla `update_artifact`), `story_ref` (dla pytania: istniejąca storka albo propozycja storki z tej samej operacji), `step_id` (propozycja kroku), `payload` JSONB (`title`, `body`, `attributes.acceptance_criteria`, `rationale`; dla pytania: `question`, `addressees`, `priority`), `citations` JSONB (`[{fragment_id, quote}]`), `confidence` (0–1), `status`, `decided_by`, `decided_at`, `decision_note`, `result_artifact_id`, `created_at` | Propozycja jest niezmienna poza decyzją; „popraw i akceptuj” zapisuje poprawioną treść w nowej wersji artefaktu, a w propozycji tylko status `edited` |
| `artifact_versions` | + `proposal_id` (FK → `proposals`, `SET NULL`) | **Pochodzenie** wersji: dla `origin = ai` wskazuje propozycję → źródło, cytat, operację |

**Nowe słowniki** (natywne enumy PostgreSQL — każdy wymaga migracji, etykiety w `enums.py` `*_LABEL_PL` i `frontend/src/lib/labels.ts`):

| Enum | Wartości | Etykiety (propozycja) |
|---|---|---|
| `SourceKind` | `transcript`, `document`, `note` | transkrypt, dokument, notatka |
| `AiOperationKind` | `extract_from_source` | ekstrakcja ze źródła (kolejne rodzaje w iteracjach 10, 11, 12 i 14) |
| `AiOperationStatus` | `queued`, `running`, `succeeded`, `failed` | w kolejce, w toku, zakończona, błąd |
| `ProposalKind` | `new_artifact`, `update_artifact`, `new_question` | nowy element, możliwa aktualizacja, pytanie do biznesu |
| `ProposalStatus` | `pending`, `accepted`, `edited`, `rejected`, `superseded` | do decyzji, zaakceptowana, zaakceptowana z poprawką, odrzucona, nieaktualna |

`superseded` — gdy cel propozycji aktualizacji zmienił się po jej powstaniu (wersja celu ≠ wersja z chwili propozycji); propozycję można wtedy tylko odrzucić albo otworzyć jako nową storkę. Etykiety pojęć w `docs/dev/slownik.md`: **źródło**, **fragment**, **propozycja**, **skrzynka propozycji** (interfejs: „Propozycje”), **operacja AI**, **pochodzenie**.

**Migracje:** jedna migracja `zrodla_propozycje_operacje_ai` (tabele + enumy + kolumna `proposal_id`), sprawdzona w górę i w dół; `downgrade` usuwa enumy po tabelach.

## 7. Zachowanie przy decyzji (niezmienniki)

| Decyzja | Skutek | Niezmiennik |
|---|---|---|
| Akceptuj `new_artifact` | `services/artifacts.create_artifact(...)` z `origin = ai`, `step_id` z propozycji (albo wskazanym przy akceptacji), właściciel = akceptujący, `change_note` „Z propozycji AI: <tytuł źródła>”, `proposal_id` w wersji 1; propozycja `accepted`, `result_artifact_id` | 1 (wersje), 3 (audyt), 6 (`sanitize_html` dla `body`) |
| Popraw i akceptuj | Jak wyżej z treścią z formularza; status `edited` (licznik „poprawione” dla M9) | 1, 3, 6 |
| Akceptuj `update_artifact` | `services/artifacts.update_artifact(...)` na celu → nowa wersja z `origin = ai` i `proposal_id`; **propagacja aktualności** jak przy każdej zmianie treści (relacje `suspect`, zależne „Do aktualizacji”) | 1, 2, 3 |
| Akceptuj `new_question` | `services/questions` tworzy pytanie w storce `story_ref`; gdy wskazana storka pochodzi z niezaakceptowanej propozycji → 409 „najpierw zaakceptuj storkę albo wskaż inną” | 3 |
| Odrzuć | Status `rejected`, `decision_note` (powód, opcjonalnie z listy: „poza zakresem”, „duplikat”, „błędna interpretacja”, „już zadane”) | 3 |
| Akcje zbiorcze | Ta sama logika dla listy identyfikatorów w jednej transakcji; jeden wpis audytu na propozycję | 3, 7 |

Uprawnienia (przez `api/deps.py`, nigdy ręcznie — niezmiennik 4):

| Operacja | Rola w przestrzeni |
|---|---|
| Lista i podgląd propozycji, pochodzenie w artefakcie | czytelnik |
| Podgląd treści źródła (fragmenty) | kontrybutor (Z8-6: treść transkryptu może zawierać dane osobowe) |
| Wgranie źródła, uruchomienie ekstrakcji, decyzje o propozycjach | analityk |
| Archiwizacja źródła | analityk (autor) lub lider zespołu |

Administrator systemu nie widzi źródeł ani propozycji (ADR-16) — tak jak treści artefaktów.

## 8. API

Konwencje z `docs/dev/konwencje-api.md` (prefiks `/api/v1`, błędy po polsku, 404/403). Nowe routery: `sources` (tag „Źródła”), `proposals` (tag „Propozycje”), `ai` (tag „AI”).

| Metoda i ścieżka | Wejście → wyjście | Uwagi |
|---|---|---|
| `GET /ai/status` | → `{provider, mode_label, models, worker}` | Dla znacznika „AI: tryb symulacji / Anthropic (model)” w interfejsie |
| `POST /projects/{id}/sources` | multipart: `file` **albo** `text`, `title`, `process_id`, `kind` → `SourceOut` (201) | Parsowanie synchroniczne (szybkie); 409 dla tego samego pliku; 422 dla nieobsługiwanego formatu z listą obsługiwanych |
| `GET /projects/{id}/sources/examples` | → lista transkryptów z bazy (plik, tytuł, opis z `README.md`) | Tylko gdy `AWB_DEMO_MATERIALS=true` (domyślnie w `dev` i na demo, Z8-7) |
| `POST /projects/{id}/sources/examples/{name}` | → `SourceOut` | Wczytuje plik z bazy transkryptów jak zwykłe wgranie |
| `GET /projects/{id}/sources` | → `SourceOut[]` (z liczbą propozycji do decyzji) | |
| `GET /sources/{id}` | → `SourceDetailOut` (fragmenty) | Kontrybutor+ |
| `GET /sources/{id}/masked-preview` | → fragmenty po maskowaniu | Pokazuje, co dokładnie zobaczy model |
| `POST /sources/{id}/archive` | → `SourceOut` | |
| `POST /sources/{id}/extract` | `{confirm_estimate?: bool}` → `AiOperationOut` (**202**) | Gdy szacunek > progu i brak potwierdzenia → 409 z szacunkiem tokenów i kosztu |
| `GET /ai-operations/{id}` | → `AiOperationOut` | Stan, tokeny, koszt, liczniki propozycji |
| `GET /projects/{id}/ai-operations` | → lista (stronicowana) | |
| `GET /projects/{id}/proposals` | filtry `status`, `source_id`, `operation_id`, `type` → `ProposalOut[]` | Domyślnie `pending` |
| `POST /proposals/{id}/accept` | `{payload?, step_id?, story_id?}` → `ProposalOut` (+ `result_artifact_id`) | `payload` obecny = „popraw i akceptuj” |
| `POST /proposals/{id}/reject` | `{reason}` → `ProposalOut` | |
| `POST /projects/{id}/proposals/decisions` | `{items: [{id, action, reason?}]}` → `ProposalOut[]` | Akcje zbiorcze |
| `GET /artifacts/{id}/provenance` | → pochodzenie wersji (`proposal`, `source`, `citations`, `operation`) | Albo pole w `ArtifactOut` — do decyzji przy implementacji |

Audyt (`services/audit.record`, podsumowania po polsku): `source.created` „Dodano źródło „…” (transkrypt, 42 fragmenty)”, `source.archived`, `ai_operation.finished` „Ekstrakcja ze źródła „…”: 9 propozycji, 1 odrzucona przez walidację (model …, 12 430 tokenów)”, `ai_operation.failed`, `proposal.accepted` / `proposal.edited` / `proposal.rejected` (z powodem). Artefakt utworzony z propozycji ma dodatkowo zwykły wpis `artifact.created` z pochodzeniem „AI”.

## 9. Ekrany

| Ekran / element | Trasa / plik | Zawartość |
|---|---|---|
| **Źródła** (nowa zakładka projektu) | `/w/:ws/p/:p/zrodla`, `pages/Sources.tsx` | Lista źródeł (tytuł, rodzaj, proces, data, autor, propozycje do decyzji); „Dodaj źródło” (plik lub wklejony tekst, proces); „Wczytaj przykładowy transkrypt” |
| Szczegóły źródła | `/w/:ws/p/:p/zrodla/:sourceId`, `pages/SourceDetail.tsx` | Fragmenty z mówcą i czasem; przełącznik „jak widzi model” (zamaskowane); „Uruchom ekstrakcję” z szacunkiem; stan operacji (w kolejce / w toku / zakończona / błąd) i lista operacji; po prawej propozycje z tego źródła |
| **Propozycje** (zakładka z licznikiem) | `/w/:ws/p/:p/propozycje`, `pages/Proposals.tsx` | Filtry: typ, źródło, status; karta: typ, tytuł, krok (wybór), pewność, cytaty (klik → fragment w źródle), uzasadnienie; „możliwa aktualizacja” z różnicami (komponent różnic z historii); przyciski po prawej: Akceptuj / Popraw / Odrzuć (uwaga 42); zaznaczanie wielu → akcje zbiorcze; okno edycji zamyka się tylko „Anuluj” (uwaga 44); „Popraw” dla storki otwiera w iteracji 8 obecny formularz w szerokim oknie, a od iteracji 9 pełnoekranowy kreator storki (uwaga Jakuba o za małym oknie) |
| Pochodzenie w artefakcie | `components/ArtifactDrawer` → sekcja `Provenance` | Źródło (link), cytaty, operacja: dostawca, model, tokeny, koszt, kto zaakceptował |
| Historia | `components/HistoryList` | Znacznik „AI” przy wpisach z `origin = ai`; filtr „źródło: człowiek / AI” (M8) |
| Znacznik trybu AI | `components/Layout` (stopka obok wersji) | „AI: tryb symulacji” albo „AI: Anthropic · <model>” |

Hooki w `api/hooks.ts`: `useSources`, `useSource`, `useCreateSource`, `useExampleSources`, `useStartExtraction`, `useAiOperation` (z `refetchInterval` do stanu końcowego), `useProposals`, `useDecideProposal`, `useDecideProposals`; `useRefresh()` unieważnia po decyzji: propozycje, tablicę procesu, artefakt, historię, „Do aktualizacji”, licznik w nawigacji.

## 10. Skill `ba-transcript-extract`

Nowy katalog `skills/ba-transcript-extract/` w formacie istniejących skilli (ADR-07): `SKILL.md` (cel, wejście, procedura, zasady, format Markdown i JSON), `schema.json` (JSON Schema wyjścia, czytany też przez walidator w aplikacji) i `references/` (zasady formułowania storek „Jako … chcę … aby …”, jak rozpoznać regułę vs punkt AC — ADR-12, lista adresatów zgodna z `QUESTION_ADDRESSEES`).

Szkic wyjścia JSON:

```json
{
  "proposals": [
    {
      "ref": "N-01",
      "kind": "new_artifact | update_artifact | new_question",
      "artifact_type": "story | rule | term | nfr | decision",
      "target_key": "A-01 | null",
      "story_ref": "A-03 | N-01 | null",
      "step": "S2 | null",
      "title": "string",
      "body": "string (zwykły tekst lub prosty HTML)",
      "acceptance_criteria": ["string"],
      "question": {"text": "string", "addressees": ["Compliance"], "priority": "krytyczny | wysoki | sredni | niski"},
      "rationale": "string",
      "citations": [{"fragment": "F-012", "quote": "dosłowny cytat"}],
      "confidence": 0.0
    }
  ],
  "not_extracted": ["string — wątki pominięte i dlaczego"],
  "assumptions": ["string"]
}
```

Zasady skilla: tylko to, co wynika z cytatu (bez dopowiadania); pytania tam, gdzie uczestnicy nie doszli do ustaleń albo sobie przeczą; przepisy prawa jako obszar do potwierdzenia z Compliance/Prawnym, bez przesądzania treści; nie powielaj pytań już otwartych (są w kontekście); dane zamaskowane (`[OSOBA-1]`) zostawiaj bez zmian.

**Spójność przykładów:** wynik skilla na pierwszym transkrypcie z bazy zapisany w `examples/kredyt-gotowkowy/wyniki/04-ekstrakcja-ba-transcript-extract.md` i jako nagranie symulacji; liczby i identyfikatory zgodne z `oczekiwane-wyniki.md` z bazy transkryptów oraz z sekcją 10 dokumentu głównego (krok 2 „Zasilanie”: dziś „5 propozycji: 2 storki, 1 reguła, 1 pytanie, 1 pojęcie” — do zaktualizowania, jeśli transkrypt da inny wynik).

## 11. Testy

| Poziom | Co | Gdzie |
|---|---|---|
| Jednostkowe (bez bazy, czyste funkcje) | Parsery VTT/SRT/TXT/DOCX na plikach z bazy transkryptów; maskowanie (PESEL z sumą kontrolną, NRB, e-mail, telefon, imiona z listy uczestników) i odmaskowanie; walidacja cytatów (cytat dosłowny, po normalizacji, zmyślony → odrzucony); szacunek tokenów; koszt z tabeli cen | `backend/tests/test_parsing.py`, `test_masking.py`, `test_ai_validate.py` |
| Adapter Anthropic | Budowa żądania i odczyt `usage` na **nagranej odpowiedzi** przez `httpx.MockTransport` (sieć, nie baza — bez łamania zasady „bez mockowania bazy”); błąd 429/5xx → `failed` z komunikatem | `test_ai_anthropic.py` |
| Kontrakt adapterów | Ten sam zestaw testów dla każdego `AiProvider` (dziś `simulated` i `anthropic` z nagraniem) — fundament wymienności z iteracji 11 | `test_ai_contract.py` |
| Integracyjne na PostgreSQL | Wgranie źródła (201, 409 dla duplikatu, 422 dla formatu); ekstrakcja w trybie symulacji przez `run_next_operation`; akceptacja → artefakt z `origin = ai`, `proposal_id`, wpis audytu; „popraw i akceptuj” → status `edited`; aktualizacja → propagacja („Do aktualizacji” dla zależnych); pytanie do niezaakceptowanej storki → 409; odrzucenie z powodem; zbiorcze decyzje; `superseded`; uprawnienia: brak członkostwa 404, czytelnik nie wgrywa (403), czytelnik nie widzi fragmentów (403), administrator bez członkostwa 404; przerwana operacja po restarcie → `failed`; migracja w górę i w dół | `test_sources.py`, `test_proposals.py`, `test_ai_operations.py`, `test_migrations.py` |
| E2E (Playwright, tryb symulacji) | Scenariusz demo z sekcji 1: wczytanie przykładowego transkryptu → ekstrakcja → propozycje z cytatem → akceptacja storki (widoczna na tablicy z pochodzeniem) → odrzucenie pytania z powodem → akcja zbiorcza; czytelnik widzi propozycje bez przycisków | `frontend/e2e/iteracja-8.spec.ts` |
| Zrzuty ekranu | Źródła, szczegóły źródła (z maskowaniem), skrzynka propozycji, różnice „możliwej aktualizacji”, pochodzenie w panelu storki, znacznik trybu AI | `docs/zrzuty/iteracja-8/` |
| Ewaluacja jakości (ręcznie, nie w CI) | Skrypt porównujący wynik ekstrakcji z `oczekiwane-wyniki.md` (precyzja / kompletność) — pełna wersja w iteracji 11; w 8 tylko na nagraniu symulacji | `backend/scripts/` (do ustalenia) |

## 12. Lista kontrolna „od bazy do ekranu” (z CLAUDE.md) — co zmienia się razem

- Model: `entities.py`, `enums.py` (5 nowych enumów) → migracja w górę i w dół.
- Serwisy: `sources.py`, `parsing.py`, `masking.py`, `proposals.py`, `ai_operations.py`; pakiet `ai/` (provider, providers, skills, context, validate, worker).
- Routery: `sources.py`, `proposals.py`, `ai.py`; schematy; wpisy audytu.
- Etykiety: `*_LABEL_PL` i `labels.ts`; kolory statusów propozycji w `styles.css`.
- Kontrakt: `openapi.json` + `schema.ts`; hooki z unieważnieniem.
- Ekrany: `Sources.tsx`, `SourceDetail.tsx`, `Proposals.tsx`, `Provenance`, trasy w `App.tsx`, nawigacja w `Layout.tsx`.
- Zależności backendu: `python-docx` (DOCX), `httpx` (adapter; jeśli nie ma). Obraz Docker kopiuje `skills/` i bazę transkryptów (zmiana `Dockerfile` — **zgoda Jakuba 2026-12-15**, Z8-8).
- Dane przykładowe: bez zmian w `seed/kredyt.py` (źródła wczytuje się z bazy transkryptów przyciskiem) — klucze A-01, R-01… nietknięte.
- Dokumenty: `docs/dev/*` (architektura: pakiet `ai/` i wątek roboczy; model danych; konwencje API: 202 i odpytywanie; słownik), `CHANGELOG.md`, `docs/iteracje.md`, sekcja 11, ADR-19 i ADR-20 z „proponowana” na „przyjęta”.
- Wersja w 3 miejscach (+ `uv lock`, `npm install --package-lock-only`).

## 13. Ryzyka

| Ryzyko | Wpływ | Mitygacja |
|---|---|---|
| Zmyślone cytaty / halucynacje | Propozycje bez pokrycia w źródle | Walidacja cytatu skryptem (krok 5), pewność na karcie, human-in-the-loop |
| Dane osobowe w transkrypcie trafiają do modelu | Wysoki (RODO, tajemnica bankowa) | Maskowanie skryptem przed wywołaniem, podgląd „jak widzi model”, domyślny tryb symulacji na demo; maskowanie regułami jest **uproszczone** (nie wykryje np. nazwiska spoza listy uczestników) — opisane w ograniczeniach |
| Wstrzyknięcie poleceń w treści transkryptu | Nieoczekiwany wynik | Treść jako dane w oznaczonym bloku, brak narzędzi, schemat + walidacja, brak automatycznych zmian |
| Symulacja dla dowolnego pliku daje słabe wyniki | Mylące demo | Nagrania dla transkryptów z bazy; heurystyka dla reszty z wyraźnym oznaczeniem „tryb symulacji” i niską pewnością |
| Wątek roboczy w procesie na darmowym Renderze (uśpienie, restart) | Operacja zawieszona w „w toku” | Przejście w `failed` po restarcie, przycisk „uruchom ponownie”; w trybie symulacji operacja trwa < 1 s |
| Wiele instancji aplikacji | Podwójne wykonanie zadania | `FOR UPDATE SKIP LOCKED` |
| Rozmiar iteracji | PR za duży do przeglądu przez Jakuba | Plan B: podział na 8a (źródła + parsowanie + maskowanie + ekran Źródła) i 8b (AI + skrzynka) — decyzja przy starcie iteracji |
| Zależność od materiałów i warstwy integracji z wątku równoległego | Rozjazd ścieżek i formatów | Ustalone ścieżki (`examples/kredyt-gotowkowy/transkrypty/`, `backend/app/integrations/`); iteracja 8 używa tylko plików transkryptów, adaptery integracji dopiero w 11 |
| Zmiany API dostawcy (format structured output, nazwy modeli) | Błąd adaptera | Modele i ceny w konfiguracji, adapter przy implementacji sprawdzany z aktualną dokumentacją, testy kontraktu |
| Koszt prawdziwych wywołań | Niekontrolowany koszt | Szacunek i potwierdzenie przed uruchomieniem, limit tokenów wejścia, demo w symulacji |

## 14. Założenia do potwierdzenia

| # | Założenie |
|---|---|
| Z8-1 | Demo na Renderze zostaje w trybie symulacji; klucz API Jakub ustawia tylko lokalnie lub na życzenie (zmiana `render.yaml` po zgodzie) |
| Z8-2 | Oryginalny plik nie jest przechowywany — tylko fragmenty tekstu (mniej danych wrażliwych w bazie; wystarczy do cytatów) |
| Z8-3 | Limit wgrywanego pliku 2 MB (jak grafiki, ADR-14) — wystarcza na kilkugodzinny transkrypt tekstowy |
| Z8-4 | Mapa maskowania żyje tylko w pamięci operacji; w bazie zapisujemy wynik już odmaskowany, a model nigdy nie widzi oryginału |
| Z8-5 | Podział na okna dla długich źródeł wchodzi do 8 tylko, jeśli transkrypty z bazy przekraczają limit; inaczej backlog |
| Z8-6 | Treść źródeł widzi kontrybutor i wyżej, czytelnik tylko propozycje i cytaty w pochodzeniu |
| Z8-7 | Bazę transkryptów udostępnia przełącznik `AWB_DEMO_MATERIALS` (w produkcji wyłączony) |
| Z8-8 | ✅ **Potwierdzone (Jakub, 2026-12-15):** obraz Docker zawiera `skills/` i bazę transkryptów, żeby wdrożona aplikacja (Render) miała je u siebie — bez tego transkrypty i AI działałyby tylko lokalnie. Zmiana `Dockerfile` zaakceptowana; nie wpływa na kod ani bezpieczeństwo, obraz jest nieco większy |
| Z8-9 | Iteracja 8 startuje po scaleniu iteracji zespołów (ADR-18); uprawnienia liczone jak dziś przez członkostwo w przestrzeni, więc zmiana modelu zespołów ich nie dotyczy |
