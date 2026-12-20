# Iteracja 12 — zakres: sprinty z datami, termin storki i pulpit lidera

> Status: **zaakceptowany przez Jakuba 2026-12-20**: Z12-2 w wersji Jakuba (zamknięcie sprintu zatwierdza lider, stan „przeterminowany”), pozostałe założenia Z12-1 i Z12-3…Z12-11 według rekomendacji. Propozycja z 2026-12-20, bez kodu. Odpowiada na punkty 2 i 3 z uwag Jakuba do wersji 0.12.0 (pozostałe punkty tej wiadomości realizuje osobny PR poprawek, zapis: `docs/przeglady/2026-12-20-przeglad-0.12.0.md`). Każda decyzja, która zmienia zakres lub sposób działania, jest założeniem **Z12-n** z rekomendacją (sekcja 9). Kod powstaje dopiero po akceptacji.
>
> Proponowany numer decyzji: **ADR-27** (uzgodnione z równoległym PR poprawek, który używa ADR-28).

## 1. Skąd ta iteracja

Uwagi Jakuba (2026-12-20):

- **Pkt 2.** „Mamy sprinty wraz z zakładką »Sprinty«, ale nie mamy ich nigdzie definiowanych. Sprinty powinny być definiowane, przede wszystkim ich daty.”
- **Pkt 3.** „Z poziomu lidera mamy za mało KPI. Brak podglądu obłożenia storkami w zespole, brak jasnego wykazu storek zbliżających się do końca terminu, które powinny być zaraz oddane. Warto znaleźć jeszcze inne przydatne rzeczy.”

Oba punkty to jedna funkcja: **bez dat sprintów nie ma terminów, a bez terminów lider nie ma czego pilnować.** Dlatego proponuję jedną iterację, podzieloną na dwa PR (zasada z `CLAUDE.md`): (1) model, API i testy, (2) ekrany, e2e i zrzuty.

## 2. Co jest dziś

| Element | Stan | Gdzie |
|---|---|---|
| Sprint storki | **Liczba w `attributes.sprint`** wersji storki (np. `4`). Bez nazwy, dat i celu. Wpisuje się ją ręcznie w kreatorze i oknie dodawania | `StoryEditor.tsx`, `CreateArtifactDialog.tsx`, `seed/kredyt.py` |
| Zakładka „Sprinty” na tablicy procesu | Grupuje storki po tej liczbie („Sprint 4”, „Bez sprintu”). Nie wie, który sprint trwa | `pages/Board.tsx` (`SprintsView`) |
| Zmiana sprintu | **Tworzy nową wersję treści** (atrybut jest częścią wersji, niezmiennik 1), więc przesunięcie storki do innego sprintu wygląda w historii jak zmiana treści i oznacza zależne storki jako „Do aktualizacji” | `services/artifacts.update_artifact` |
| Termin storki | Brak | — |
| Sprint z Jiry | Tylko podgląd w integracjach (nazwa i stan sprintu, ADR-13) | `integrations/mock.py` |
| Widoki lidera | „Zespół” (skład, liderzy procesów), „Zużycie AI” (ADR-26), „Do aktualizacji”, „Pytania do biznesu”. **Nie ma** obłożenia, terminów, gotowości sprintu ani przepływu | `pages/Team.tsx`, `AiUsage.tsx`, `Review.tsx`, `Questions.tsx` |
| Dane do miar przepływu | Są: każda zmiana statusu ma wpis audytu z `from`/`to` i czasem, pytania mają statusy i daty | `services/workflow.py`, `audit_events`, `story_questions` |

Wniosek: miary przepływu (czas w weryfikacji, odesłania do poprawy) da się policzyć **skryptem z istniejącego audytu** bez nowych tabel (ADR-15). Brakuje tylko sprintu jako bytu z datami i terminu storki.

## 3. Czym jest sprint i termin w AWB

AWB jest warsztatem analitycznym, a realizacja dzieje się w Jirze (ADR-13). Dla analityka sprint znaczy więc: **„storka ma być gotowa (zatwierdzona) przed planowaniem tego sprintu”**, a nie „zespół deweloperski zrobi ją w tym sprincie”.

- **Sprint** — okres pracy zespołu projektu z numerem, nazwą, datą początku i końca oraz opcjonalnym celem.
- **Termin gotowości storki** — dzień, do którego storka ma osiągnąć status „Zatwierdzona” (Definition of Ready). Domyślnie wylicza się go ze sprintu: **dzień przed startem sprintu minus bufor gotowości** (np. 2 dni robocze na refinement). Analityk lub lider może wpisać termin ręcznie, wtedy ręczny ma pierwszeństwo.
- **Gotowa** = status „Zatwierdzona” albo „Przekazana do realizacji”. „Wstrzymana” i „Anulowana” nie mają terminu.

Przykład: Sprint 8 zaczyna się w poniedziałek 11 stycznia, bufor = 2 dni robocze → termin gotowości storek ze Sprintu 8 to czwartek 7 stycznia.

## 4. Model danych (szkic)

### 4.1 Nowa tabela `sprints`

| Kolumna | Typ | Uwagi |
|---|---|---|
| `id` | UUID | |
| `project_id` | FK → `projects` | Sprint należy do projektu, bo zespół jest przypisany do projektu (ADR-18). Wszystkie procesy projektu dzielą te same sprinty |
| `number` | int | Unikalny w projekcie; zgodność z dzisiejszą liczbą w `attributes.sprint` |
| `name` | varchar(80) | Domyślnie „Sprint {number}”, można zmienić |
| `starts_on`, `ends_on` | date | Wymagane w API, `ends_on > starts_on`. Puste tylko w sprintach utworzonych przez migrację z dzisiejszych liczb (Z12-3) |
| `goal` | text, opcjonalny | Cel sprintu, jedno zdanie |
| `external_id` | varchar, opcjonalny | Identyfikator sprintu w Jirze — przygotowanie pod integracje, w tej iteracji nieużywany |
| `created_at`, `updated_at` | timestamptz | |

- **Zamknięcie sprintu zatwierdza lider** (decyzja Jakuba 2026-12-20, Z12-2). Kolumny `closed_at` i `closed_by` (FK → `users`). Stany:
  - „bez dat” — sprint z migracji (Z12-3);
  - „planowany” — start w przyszłości (z dat);
  - „trwa” — dziś między datami (z dat);
  - „do zamknięcia” — data końca minęła, wszystkie storki sprintu gotowe, czeka na zamknięcie przez lidera;
  - **„przeterminowany”** — data końca minęła, sprint niezamknięty, a są w nim niegotowe storki;
  - „zamknięty” — lider zatwierdził zamknięcie (zapisane).
- **Zamknięcie sprintu** (lider zespołu projektu): okno z listą niegotowych storek; dla każdej (albo zbiorczo) „przenieś do następnego sprintu” albo „zostaw bez sprintu”. Przeniesienia zapisują się w audycie i liczą do KPI 10. Sprint można zamknąć przed datą końca (z ostrzeżeniem). Ponowne otwarcie zamkniętego sprintu — lider, z wpisem audytu.
- Sprinty „przeterminowane” i „do zamknięcia” są pierwszym kafelkiem pulpitu lidera (sekcja 6, KPI 0), a zamkniętego sprintu nie można wybrać dla nowej storki.
- **Sprinty projektu nie mogą na siebie zachodzić** (jeden zespół na projekt). Walidacja w serwisie, komunikat po polsku: „Sprint 8 nakłada się na Sprint 7 (5–9 stycznia)”.
- Usunięcie sprintu tylko bez przypisanych storek; inaczej komunikat z liczbą storek i propozycją przeniesienia.

### 4.2 Ustawienia projektu (kolumny w `projects`)

| Kolumna | Domyślnie | Znaczenie |
|---|---|---|
| `sprint_length_days` | 14 | Długość sprintu podpowiadana przy „Dodaj kolejne sprinty” |
| `ready_buffer_days` | 2 | Ile dni roboczych przed startem sprintu storka ma być gotowa |
| `due_soon_days` | 3 | Od ilu dni roboczych przed terminem storka jest „zbliża się termin” |
| `wip_limit` | 5 | Ile storek w toku na analityka lider uznaje za pełne obłożenie (Z12-6) |

### 4.3 Storka

- `artifacts.sprint_id` (FK → `sprints`, `SET NULL`) — **pole planowania, bez nowej wersji**, tak jak `step_id` i `owner_id`. To zmiana niezmiennika 1 (lista pól bez wersji) i główny powód ADR-27.
- `artifacts.due_date` (date, opcjonalny) — termin ręczny. Też pole planowania, bez wersji.
- Termin efektywny liczy serwis (`services/planning.py`) i zwraca w API jako `due` (data), `due_source` (`sprint` / `manual`) i `due_state` (`ok` / `due_soon` / `overdue` / `done_on_time` / `done_late` / `none`). Nie jest zapisywany w bazie, więc zmiana dat sprintu od razu przelicza terminy.
- Każda zmiana sprintu i terminu (także przy zamknięciu sprintu) = wpis audytu po polsku, np. „Przeniesiono A-03 ze Sprintu 7 do Sprintu 8” (`artifact.planning_changed`, `from`/`to`). Z tych wpisów liczymy przeniesienia między sprintami (KPI 8).
- Dni robocze: poniedziałek–piątek, bez świąt (Z12-4).

### 4.4 Migracja

1. Utworzenie `sprints` i kolumn.
2. Dla każdej storki z liczbą w `attributes.sprint` bieżącej wersji: sprint o tym numerze w projekcie storki (tworzony raz, **bez dat**) i `sprint_id`.
3. Wersje **nie są przepisywane** (historia treści jest niezmienna). Atrybut `sprint` znika z formularzy i z `ATTRIBUTE_LABELS`; nowe wersje go nie dostają.
4. W dół: usunięcie kolumn i tabeli; liczby zostają w starych wersjach, więc nic nie ginie.

Na demo dane przykładowe zakładają sprinty z datami liczonymi **względem dnia uruchomienia seeda**, żeby zawsze był sprint trwający, następny i zakończony (sekcja 7).

## 5. Sprinty w interfejsie

- **Zarządzanie sprintami** (nowa zakładka „Sprinty” w ekranie „Zespół” projektu): lista sprintów ze stanem, datami, celem i liczbą storek; „Dodaj sprint” i **„Dodaj kolejne sprinty”** (np. 4 sprinty po 14 dni od podanej daty, bez nakładania); edycja dat i celu; ustawienia projektu z sekcji 4.2. Zarządza **lider zespołu projektu i administrator** (Z12-1).
- **Storka:** w kreatorze i oknie dodawania pole „Sprint” to lista sprintów projektu („Sprint 8 · 11–22 sty · planowany”) zamiast pola liczbowego, obok „Termin gotowości” z podpowiedzią wyliczonej daty i możliwością wpisania własnej. Zmienia analityk (jak krok i właściciel).
- **Tablica → Sprinty:** nagłówek sprintu z datami, stanem, celem i paskiem gotowości („6 z 9 gotowych”); trwający sprint wyróżniony; zakończone zwinięte. Przeniesienie storki do innego sprintu z menu wiersza.
- **Wiersz storki:** znaczek terminu — szary „do 7 sty”, pomarańczowy „za 2 dni”, czerwony „3 dni po terminie”.

## 6. Pulpit lidera — KPI

Nowa strona **„Pulpit”** projektu (`/w/:ws/p/:proj/pulpit`, pozycja w pasku nawigacji nad „Zespołem”). Wszystkie liczby liczy **skrypt z bazy i audytu** (ADR-15), bez AI i bez nowych tabel poza sprintem. Każdy kafelek jest klikalny i rozwija listę storek, które się na niego składają (tak jak kafelki statystyk z uwagi 102). Filtr: proces, analityk, sprint.

Kafelki są ułożone według pytań, które lider zadaje sobie rano. Wyróżnione **M** = must have tej iteracji, **S** = jeśli czas, **P** = później.

### A. Terminy — „co trzeba oddać i co się spóźnia?”

| # | KPI | Definicja | Po co liderowi | |
|---|---|---|---|---|
| 0 | **Sprinty do zamknięcia i przeterminowane** | Sprinty po dacie końca, niezamknięte: „przeterminowany” (są niegotowe storki, ich liczba) albo „do zamknięcia” (wszystko gotowe); przycisk „Zamknij sprint” | Lider zatwierdza zamknięcie i decyduje o niegotowych storkach (decyzja Jakuba, Z12-2) | **M** |
| 1 | **Po terminie** | Storki niegotowe, których termin minął: klucz, tytuł, analityk, termin, dni po terminie, status, przyczyna (pytanie blokujące, braki DoR, „w weryfikacji”) | Lista na dziś: kogo zapytać, co odblokować | **M** |
| 2 | **Zbliża się termin** | Niegotowe z terminem w ciągu `due_soon_days` dni roboczych. Oznaczenie **ryzyka**: status „Szkic”/„W analizie” przy ≤ 2 dniach, otwarte pytanie blokujące albo braki szablonu/DoR | Prośba Jakuba wprost; ryzyko odróżnia „zaraz będzie” od „nie zdąży” | **M** |
| 3 | **Gotowość następnego sprintu** | Odsetek storek następnego sprintu w statusie „Zatwierdzona” lub „Przekazana”, rozkład statusów na pasku, dni robocze do terminu gotowości | Czy refinement/planowanie ma co wziąć | **M** |
| 4 | **Terminy dotrzymane** | W zakończonych sprintach: ile storek było gotowych na termin (z audytu: data przejścia do „Zatwierdzona” vs termin) | Przewidywalność zespołu analityków, trend z kilku sprintów | **S** |

### B. Obłożenie — „kto ma za dużo, kto ma miejsce?”

| # | KPI | Definicja | Po co liderowi | |
|---|---|---|---|---|
| 5 | **Obłożenie analityków** | Macierz analityk × status: **w toku** (szkic, w analizie, do poprawy), **czeka na weryfikację**, **gotowe w bieżącym cyklu**; pasek względem `wip_limit`, kolor przy przekroczeniu | Prośba Jakuba wprost; widać przeciążenie i wolne ręce | **M** |
| 6 | **Obłożenie na sprinty** | Analityk × najbliższe 3 sprinty: liczba przypisanych storek (mapa cieplna) | Czy plan nie spiętrza się u jednej osoby w jednym sprincie | **M** |
| 7 | **Dziury w planie** | Storki aktywne bez analityka, bez sprintu, bez kroku procesu; sprinty bez dat | Rzeczy, których nikt nie pilnuje, nie pojawią się w żadnym innym KPI | **M** |

### C. Przepływ i wąskie gardła — „gdzie praca stoi?”

| # | KPI | Definicja | Po co liderowi | |
|---|---|---|---|---|
| 8 | **Czeka na weryfikację** | Storki „W weryfikacji” z liczbą dni oczekiwania (z audytu), najstarsze u góry; mediana z 30 dni | Weryfikujący (PO, architekt) to częste wąskie gardło, którego analityk sam nie przyspieszy | **M** |
| 9 | **Pytania do biznesu blokujące terminy** | Otwarte i zadane pytania przy storkach z terminem w bieżącym lub następnym sprincie: wiek najstarszego, podział na adresatów | Lider eskaluje do konkretnej osoby po stronie biznesu, zanim termin minie | **M** |
| 10 | **Przeniesienia między sprintami** | Ile storek przesunięto na późniejszy sprint w ostatnim zakończonym sprincie i dlaczego (ostatni status, pytania) | Plan „przelewa się” — sygnał przeszacowania albo blokad | **S** |
| 11 | **Odesłane do poprawy** | Odsetek przejść „W weryfikacji → Do poprawy” w 30 dniach, per analityk (do rozmowy 1:1, nie do rankingu — Z12-7) | Jakość „za pierwszym razem”; wskazuje, komu pomóc | **S** |
| 12 | **Czas cyklu i przepustowość** | Mediana dni roboczych od „W analizie” do „Zatwierdzona”; liczba zatwierdzonych storek na sprint; **prognoza**: czy liczba storek następnego sprintu mieści się w średniej przepustowości z 3 sprintów | Realne planowanie zamiast życzeń | **S** |
| 13 | **Powroty po przekazaniu** | Przejścia „Przekazana → W analizie” w 30 dniach | Każdy powrót to koszt dla zespołu deweloperskiego | **P** |

### D. Spójność i aktualność — wyróżnik AWB

| # | KPI | Definicja | Po co liderowi | |
|---|---|---|---|---|
| 14 | **Zależności w złej kolejności** | Storki sprintu zależne (`DEPENDENCY_RELATIONS`) od storki z późniejszego sprintu, bez sprintu albo niegotowej | Miernik z sekcji 2.4 dokumentu („→ 0”); tego nie policzy Jira bez naszego grafu | **M** |
| 15 | **Do aktualizacji dłużej niż 5 dni** | Storki z `review_required` dłużej niż 5 dni roboczych, odsetek wszystkich | Miernik z sekcji 2.4 (< 5%) | **M** |
| 16 | **Zużycie AI** | Odnośnik do istniejącego panelu (ADR-26), bez powielania | Jedno miejsce startu dla lidera | **M** (tylko link) |

**Odrzucone świadomie:** ranking analityków i liczba storek jako miara wydajności (zachęca do dzielenia storek na drobne); story points zespołu deweloperskiego (to dane Jiry, ADR-13).

**Analityk** widzi na tej samej stronie sekcję **„Moje terminy”** (KPI 1, 2 i 9 zawężone do swoich storek), bez obłożenia innych osób (Z12-5).

## 7. Scenariusz demo

Dane przykładowe: projekt „Kredyt gotówkowy online”, sprinty 4–9 po 14 dni, daty względem dnia seeda: Sprint 6 trwa, Sprint 7 jest następny.

1. Lider zespołu → **Pulpit**. Kafelek „Po terminie” → np. A-03 „Zgody i oświadczenia” (Sprint 4, zakończony), przyczyna: otwarte pytanie do Compliance.
2. „Zbliża się termin: 3” → B-02 „Scoring klienta” oznaczony ryzykiem, bo jest „W analizie”, a do terminu zostały 2 dni.
3. „Gotowość Sprintu 7: 40%” → pasek statusów; „Zależności w złej kolejności” → A-04 (Sprint 5) zależy od B-03 ze Sprintu 7, a B-03 od B-02, która nie jest gotowa (te zależności są już w danych przykładowych).
4. „Obłożenie”: Analityk B ma więcej storek w toku niż limit, Analityk C ma miejsce. Lider przenosi jedną storkę do C (zmiana właściciela, bez nowej wersji).
5. Zespół → Sprinty → „Dodaj kolejne sprinty” (2 × 14 dni). Sprint 8 przesunięty o tydzień → terminy storek Sprintu 8 przeliczają się od razu.
6. Analityk B → Pulpit → „Moje terminy”: widzi tylko swoje storki.

Klucze i liczby zostaną dopasowane do `seed/kredyt.py` przy kodzie (sekcja „Spójność treści przykładowych” w `CLAUDE.md`).

## 8. API, uprawnienia, testy (szkic)

- `GET/POST /projects/{id}/sprints`, `PATCH/DELETE /sprints/{id}`, `POST /projects/{id}/sprints/generate` (kolejne N sprintów), `PATCH /projects/{id}/planning-settings`.
- `PATCH /artifacts/{id}` przyjmuje `sprint_id` i `due_date` (bez nowej wersji); `ArtifactOut` zwraca `sprint`, `due`, `due_source`, `due_state`. Filtr listy: `sprint_id`, `due_state`.
- `GET /projects/{id}/dashboard?process_id=&owner_id=&sprint_id=` — wszystkie KPI jednym zapytaniem, każdy z listą identyfikatorów storek do rozwinięcia.
- Uprawnienia: sprinty i ustawienia — `require_project_team_lead` (lider zespołu projektu, administrator). Pulpit pełny — lider zespołu projektu; lider procesu widzi pulpit **tylko dla storek swojego procesu** (zgodnie z ADR-28: uprawnienia lidera procesu tylko w jego procesie, filtr procesu zablokowany); „Moje terminy” — od analityka; administrator bez dostępu do treści (ADR-16) nie widzi pulpitu.
- `POST /sprints/{id}/close` (z decyzją dla niegotowych storek) i `POST /sprints/{id}/reopen`.
- Audyt: `sprint.created/updated/deleted/closed/reopened`, `project.planning_settings_changed`, `artifact.planning_changed`.
- Testy backendu: nakładanie sprintów, wyliczanie terminu (bufor w dniach roboczych, weekend), stany terminu, brak nowej wersji przy zmianie sprintu, migracja w górę i w dół z istniejącymi liczbami, każdy KPI na małym zbiorze z kontrolowanymi datami audytu, uprawnienia (404/403).
- E2E `iteracja-12.spec.ts` i zrzuty `docs/zrzuty/iteracja-12/`: zarządzanie sprintami, wybór sprintu w kreatorze, znaczki terminów, pulpit z rozwinięciem kafelka, „Moje terminy”. Scenariusze nie mogą zależeć od globalnego stanu projektu (CI dzieli e2e na 3 części) ani od dzisiejszej daty — daty w testach względem „dziś”.
- Przewodnik (`frontend/src/guide/content.ts`): moduł „Planowanie i pulpit lidera”, rola lidera, ADR-27, iteracja 12.

**Gotowe, gdy:** lider definiuje sprinty z datami; storka ma sprint z listy i wyliczony termin; zmiana sprintu nie tworzy wersji; pulpit pokazuje KPI oznaczone **M** z rozwinięciem list; analityk widzi „Moje terminy”; przechodzą backend, front, e2e i obraz Docker.

## 9. Założenia (przyjęte 2026-12-20)

Jakub przyjął wszystkie założenia według rekomendacji, z wyjątkiem Z12-2, które rozstrzygnął inaczej (wiersz niżej).

| # | Założenie | Rekomendacja | Alternatywa |
|---|---|---|---|
| Z12-1 | Sprinty należą do **projektu** i definiuje je **lider zespołu projektu** (i administrator) | Tak: jeden zespół na projekt (ADR-18), wszystkie procesy w tym samym rytmie | Sprinty per proces (liderzy procesów): elastyczniej, ale dwa kalendarze w jednym zespole |
| Z12-2 | **Rozstrzygnięte przez Jakuba 2026-12-20:** zamknięcie sprintu zatwierdza lider; po dacie końca sprint z niegotowymi storkami ma stan „przeterminowany” (sekcja 4.1) | — | (pierwotna rekomendacja: stan wyłącznie z dat, bez zamykania — odrzucona) |
| Z12-3 | Migracja zamienia dzisiejsze liczby na sprinty **bez dat**; lider uzupełnia daty (pulpit pokazuje „sprinty bez dat”) | Tak: nie zgadujemy dat | Migracja zgaduje daty (np. 14 dni wstecz od dziś) — ryzyko fałszywych terminów |
| Z12-4 | Dni robocze = pon–pt, bez kalendarza świąt | Tak w tej iteracji | Kalendarz świąt polskich w konfiguracji — później |
| Z12-5 | Pulpit pełny widzi lider zespołu, lider procesu — tylko dla swojego procesu (doprecyzowane po ADR-28); analityk tylko „Moje terminy” | Tak: obłożenie osób to informacja dla lidera | Cały zespół widzi wszystko (pełna przejrzystość jak tablica Scrum) |
| Z12-6 | Obłożenie liczymy w **liczbie storek** z limitem `wip_limit`, bez wyceny pracochłonności | Tak w tej iteracji | Pole „rozmiar analizy” S/M/L (wagi 1/2/3) jako pole planowania — dokładniejsze, ale kolejna rzecz do wypełniania; propozycja do backlogu |
| Z12-7 | Miary per analityk (KPI 11) pokazujemy bez rankingu i sortowania „najgorszy pierwszy” | Tak | Ranking — odradzam |
| Z12-8 | Termin ręczny ma pierwszeństwo przed wyliczonym ze sprintu | Tak | Tylko termin ze sprintu — prościej, ale bez wyjątków (np. storka potrzebna wcześniej do wyceny) |
| Z12-9 | Bez powiadomień (e-mail, Teams) o terminach — tylko pulpit i znaczki | Tak w tej iteracji | Codzienne podsumowanie dla lidera — później, razem z integracjami |
| Z12-10 | Sprint z Jiry (ADR-13) zostaje tylko do podglądu; mapowanie na sprint AWB przez `external_id` dopiero w iteracji integracji | Tak | Import sprintów z Jiry od razu — zależy od iteracji integracji |
| Z12-11 | **Miejsce w planie:** ta praca jest **iteracją 12**, a „Integracje przez skrzynkę propozycji” przesuwają się na 13 (dalsze o jeden, oddanie = 17) | Tak: to bezpośrednia prośba z przeglądu, a integracje skorzystają ze sprintów (mapowanie sprintów z Jiry) | Sprinty jako iteracja 13 po integracjach — integracje bez zmian, ale sprinty z Jiry trzeba by potem przerabiać |

## 10. Ryzyka

- **Zmiana niezmiennika 1** (sprint przestaje być treścią) wymaga ADR-27 i zmiany w `CLAUDE.md` oraz `docs/dev/model-danych.md`; przegląd `recenzent-spojnosci` po PR 1.
- **Testy zależne od daty:** terminy i stany sprintów liczone względem „dziś”; w testach data wstrzykiwana (parametr serwisu), nie systemowa.
- **Wydajność pulpitu:** kilkanaście zapytań agregujących na projekt; przy danych demo bez znaczenia, indeksy na `audit_events(entity_id, action)` do sprawdzenia przy kodzie.
- **Zakres:** 17 KPI to dużo. Twardy zakres to KPI **M** (12 kafelków, z czego jeden to link); **S** wchodzi tylko, jeśli zostanie czas w PR 2.

## 11. Proponowany ADR-27 (szkic do dokumentu głównego)

**ADR-27: Sprinty jako byt projektu, termin gotowości storki i pulpit lidera liczony skryptem** — status: proponowana.
- **Kontekst:** sprint był liczbą w treści storki (nowa wersja przy przesunięciu, brak dat), więc nie było terminów ani widoku obłożenia dla lidera.
- **Decyzja:** (1) tabela `sprints` per projekt z datami, bez nakładania; stany planowany/trwa wynikają z dat, zamknięcie zatwierdza lider, a niezamknięty sprint z niegotowymi storkami po dacie końca jest „przeterminowany”; (2) `artifacts.sprint_id` i `artifacts.due_date` to pola planowania bez nowej wersji (rozszerzenie listy w niezmienniku 1); (3) termin gotowości = start sprintu minus bufor w dniach roboczych, chyba że wpisano termin ręczny; nie jest zapisywany; (4) pulpit lidera liczy skrypt z bazy i audytu, bez AI i bez migawek; (5) sprint w Jirze pozostaje podglądem do czasu iteracji integracji.
- **Konsekwencje:** ➕ przesunięcie storki nie zaśmieca historii treści i nie wywołuje „Do aktualizacji”; terminy przeliczają się po zmianie dat; ➖ stare wersje zachowują liczbę sprintu w atrybutach (historia), dni robocze bez świąt.
