# Współpraca z Claude i harness agentów — przegląd 2026-12-16

**Zakres:** historia projektu od PR 1 do PR 31 (7–16 grudnia), pamięć projektu, `docs/iteracje.md`, opisy PR, `CLAUDE.md`, `.claude/agents/`, `skills/`, CI.
**Wykonał:** Claude, model Opus 5.5. **Agenci pomocniczy:** nie używano — to przegląd tylko do czytania, bez zmian w kodzie.
**Nic nie zostało zmienione** w agentach, skillach, CI ani ustawieniach. Wszystkie zmiany są propozycjami do Twojej decyzji (sekcja 4).

---

## 1. W skrócie

1. **Tempo jest bardzo wysokie i model pracy działa.** 31 PR w czterech dniach pracy, z czego 27 scalonych; każda uwaga z przeglądu ląduje w backlogu (75 pozycji na `main`, 80 z otwartymi PR) i ma swój status. To rzadko spotykana dyscyplina.
2. **Największy koszt to praca równoległa bez kolejki scalania.** 13 razy trzeba było scalać `main` do gałęzi z PR, a teraz czekają 4 otwarte PR (28–31), z których 29 i 31 na pewno się zderzą (numer ADR, przewodnik, style).
3. **Około 1/3 PR to poprawki po poprzednim PR** (11 z 31). To normalne przy szybkim tempie, ale część wynika z braku zrzutów „przed przeglądem” w danym obszarze i z niestabilnych testów e2e (3 PR tylko na to).
4. **Harness kodu jest dobry** (CLAUDE.md, docs/dev, 3 agenci, CI z PostgreSQL, e2e, Dockerem). **Brakuje warstwy automatycznej:** nie ma `.claude/settings.json` (uprawnień, hooków), skryptu startu sesji, ani ewaluacji dla 3 z 4 skilli.
5. **Agenci są wywoływani nierówno:** `weryfikator` i `recenzent-spojnosci` pojawiają się w 11 z 25 PR od chwili ich powstania; w dużym PR 29 (iteracja 9, +7 tys. linii) nie było żadnego z nich.

## 2. Liczby, na których opiera się ocena

| Miara | Wartość | Skąd |
|---|---|---|
| Pull requesty | 31 (27 scalonych, 4 otwarte) | GitHub |
| Dni z pracą | 7, 14, 15, 16 grudnia | historia `main` |
| PR-y poprawkowe (po poprzednim PR) | 11: #8, 10, 11, 16, 18, 21, 22, 24, 26, 27, 28 | tytuły PR |
| PR-y tylko o stabilność e2e | 2 (#22, #24) + poprawki e2e w kilku innych | tytuły, `e2e-stabilnosc` |
| Scalenia `main` do gałęzi PR | 13 | `git log` |
| Największe PR | #19 (+12,5 tys.), #2 (+11,7 tys.), #15 (+8,8 tys.), #29 (+7,2 tys. / −3 tys.) | GitHub |
| Agenci w opisie PR (od PR 7) | weryfikator 11/25, recenzent 11/25, dokumentalista 14/25 | treść opisów PR |
| Backlog uwag | 75 pozycji na `main` (80 z otwartymi PR), w tym kilka „nowa” | `docs/iteracje.md` |
| Zrzuty ekranu w repozytorium | ~56 MB, 106 plików | `docs/zrzuty/` |

## 3. Ocena współpracy

### Co działa dobrze (nie zmieniać)

- **Iteracje „od bazy do ekranu” z sekcją „Jak sprawdzić”.** Każdy PR ma instrukcję przeklikania (31/31). Dzięki temu Twoje przeglądy są konkretne i szybko wracają jako numerowane uwagi.
- **Uwagi jako backlog z numerami.** Żadna uwaga nie ginie; widać, kiedy została zrobiona i w którym PR.
- **Decyzje jako ADR.** Ponad 20 ADR-ów to dobra podstawa do obrony projektu — prowadzący zobaczą, *dlaczego*, a nie tylko *co*.
- **Zasady, które same powstały z problemów:** wersja raz na iterację (konflikty), tylko dotknięte e2e lokalnie (czas), CI pomija testy dla samej dokumentacji (limit), `settle` w e2e (losowe porażki). To dokładnie ten mechanizm, który chcemy — problem → zasada w `CLAUDE.md`.
- **Test eksploracyjny dema (PR 13)** dał 10 błędów i 13 usprawnień w jednym podejściu. To było tańsze niż wyłapywanie ich pojedynczo.
- **Dobór modeli** (Sonnet do poprawek, Opus do funkcji, Haiku do weryfikacji) jest rozsądny.

### Co kosztuje czas lub limit — i co z tym zrobić

**A. Za dużo pracy równoległej naraz.** Wieczorem 15 grudnia w kilka godzin scalono 17 PR, a część gałęzi trzeba było kilkukrotnie aktualizować z `main`. Każde takie scalenie to kilka–kilkanaście minut pracy modelu (konflikty w `CHANGELOG.md`, `content.ts`, `styles.css`, kontrakcie API) i ryzyko pomyłki. Teraz mamy 4 otwarte PR i dwa z nich zajmują ten sam numer ADR.
- *Sugestia dla Ciebie:* przeglądaj i scalaj PR w kolejności, w jakiej powstały, i najlepiej zanim ruszy kolejna duża funkcja. Jedna duża funkcja „w locie” naraz + drobne poprawki obok.
- *Sugestia dla Claude (koordynatora):* nie startować nowej iteracji z kodem, gdy poprzednia czeka na przegląd — w tym czasie robić plan i dokumenty (to się nie zderza). Numer ADR rezerwować w pamięci projektu w chwili startu wątku.

**B. Za duże PR iteracji.** PR 19 i 29 mają po kilka–kilkanaście tysięcy linii. Trudno je przejrzeć, a każda uwaga po przeglądzie oznacza kolejny PR poprawkowy.
- *Sugestia:* dzielić iterację na 2 PR: (1) backend + API + testy, (2) ekran + e2e + zrzuty. Pierwszy możesz scalić „w ciemno” po zielonym CI, drugi oglądasz w przeglądarce.

**C. Poprawki po przeglądzie (1/3 PR).** Większość dotyczy wyglądu i zachowania interfejsu (rozwijanie historii, przyciski, okna, szerokość), które widać dopiero po kliknięciu.
- *Sugestia dla Ciebie:* zbieraj uwagi z jednego przeglądu w **jednej** wiadomości (tak jak przy teście dema) — jedna poprawka zamiast trzech.
- *Sugestia dla Claude:* przed zgłoszeniem PR zrobić krótki „przegląd jak Jakub”: przejść scenariusz „Jak sprawdzić” w przeglądarce i obejrzeć zrzuty pod kątem znanych uwag z backlogu (szerokość, przyciski po prawej, `ConfirmDialog`, polskie komunikaty).

**D. Niestabilne e2e kosztowały 2 PR i kilka ponownych przebiegów CI.** Zostało to dobrze rozwiązane (`settle`, 3 części w CI), ale testy nadal zależą od wspólnych danych demo i nie są niezależne.
- *Sugestia (backlog, nie pilne):* każdy plik e2e na świeżej bazie albo własnym projekcie.

**E. Dokumentacja rozjeżdża się po scaleniu.** W `docs/iteracje.md` iteracje 7 i 8 mają „PR do uzupełnienia” i stan „do przeglądu”, choć są scalone. Przyczyna: `dokumentalista` pracuje *w* PR, a po merge nikt nie wraca do tabeli.
- *Sugestia:* przy zamknięciu iteracji (podbicie wersji) jeden krok „po scaleniu”: numery PR i stan w tabeli, sekcja 11, przewodnik.

**F. Wiadomości i raporty.** Raporty są rzeczowe, ale bywają długie, a część informacji powtarza opis PR.
- *Sugestia:* w czacie 3–5 zdań + link do PR; szczegóły tylko w PR. Gdy jesteś nieobecny — jak teraz — jeden raport zbiorczy (już tak ustaliłeś, to dobra praktyka).

**G. Dobre praktyki na start (dla pierwszego projektu z Claude).**
- Pisz *cel i kryterium sukcesu*, nie tylko zadanie („chcę, żeby prowadzący w 2 minuty zobaczył X” zamiast „dodaj ekran X”). Claude lepiej wtedy tnie zakres.
- Decyzje podejmowane w czacie od razu proś zapisać (ADR lub backlog) — koordynator już to robi, warto to utrzymać.
- Gdy coś się powtarza drugi raz, zamień to w zasadę w `CLAUDE.md` albo w skrypt — tak jak było z wersją i e2e.

## 4. Harness: skille, agenci, CLAUDE.md, hooki

„Harness” to wszystko wokół modelu, co pozwala mu pracować samodzielnie i sprawdzalnie: instrukcje, narzędzia, uprawnienia, polecenia uruchomienia, testy i ewaluacje.

### Stan obecny

| Element | Ocena | Uwagi |
|---|---|---|
| `CLAUDE.md` + `docs/dev/` | ✅ dobry | Krótki, z niezmiennikami, listą kontrolną i poleceniami. Brakuje: „Docker lokalnie nie zbuduje się przez proxy sesji — sprawdza CI” (PR 29 stracił na tym czas) |
| `weryfikator` (haiku) | ⚠️ | Dobry zakres i format raportu. Ale uruchamia **pełne** e2e, a nowa zasada mówi: lokalnie tylko dotknięte. Brak trybu „szybki” (lint + testy backendu + dotknięte e2e) |
| `recenzent-spojnosci` (opus) | ⚠️ | Dobra lista kontrolna. Nie sprawdza: numeracji ADR względem otwartych PR, aktualizacji przewodnika (`content.ts`), wersji/CHANGELOG wg nowej zasady („Niewydane”) |
| `dokumentalista` (sonnet) | ⚠️ | W PR 29 **edycja przewodnika przez agenta została zablokowana** — prawdopodobnie brak uprawnień w sesji. Opis wersji w CHANGELOG nie mówi o sekcji „Niewydane” |
| Ustawienia `.claude/settings.json` | ❌ brak | Brak zezwoleń na typowe polecenia (`uv run pytest`, `npx playwright`, `git`) i brak hooków. Każda sesja i każdy agent pyta lub trafia na blokady |
| Start sesji | ❌ ręczny | Każdy wątek sam uruchamia PostgreSQL, tworzy role i bazy, `uv sync`, `npm ci` — kilka minut i tokenów na wątek |
| Skill `ba-transcript-extract` | ✅ dobry | Schemat JSON, walidacja cytatów w aplikacji, nagrania symulacji, a w PR 31 zestaw testowy z oceną (`app.ai.evaluate`) |
| Skille `ba-gap-discovery`, `ba-story-quality`, `ba-consistency-check` | ⚠️ | Mają procedurę i przykładowe wyniki w `examples/`, ale **brak schematu wyniku, brak ewaluacji i nie są podłączone do aplikacji**. Nie wiadomo, czy zmiana skilla poprawia czy psuje wynik |
| CI | ✅ dobry | PostgreSQL, kontrakt API, e2e w 3 częściach, Docker, pomijanie dla samej dokumentacji |
| Repozytorium | ⚠️ | 56 MB zrzutów PNG w git — każde klonowanie w nowej sesji jest wolniejsze. Do rozważenia razem z odłożonymi porządkami repo |

### Propozycje (do Twojej akceptacji — nic nie zostało zmienione)

Kolejność według stosunku zysku do wysiłku.

| # | Propozycja | Dlaczego | Wysiłek | Wymaga Twojej zgody, bo |
|---|---|---|---|---|
| H1 | **Skrypt `scripts/dev-setup.sh` + hook `SessionStart`** w `.claude/settings.json`: start PostgreSQL, role i bazy, `uv sync`, `npm ci` | Oszczędza kilka minut i tokenów w każdym wątku; mniej błędów „baza nie działa” | mały | to ustawienia środowiska |
| H2 | **`.claude/settings.json` z zezwoleniami** na polecenia z tabeli w `CLAUDE.md` (pytest, ruff, alembic, npm, playwright, git bez `push --force`) | Agenci (np. `dokumentalista` w PR 29) nie będą blokowani; mniej przerw | mały | zmienia uprawnienia Claude |
| H3 | **Tryb „szybki” w `weryfikatorze`**: domyślnie lint + backend + dotknięte e2e; pełne e2e i Docker tylko na prośbę („przed PR iteracji”) | Zgodność z zasadą „lokalnie tylko dotknięte e2e”; Docker lokalnie i tak nie działa | mały | zmiana agenta |
| H4 | **Rozszerzenie `recenzenta`** o: numer ADR vs otwarte PR, przewodnik (`content.ts`), wersja/CHANGELOG wg zasady „raz na iterację” | To są dokładnie miejsca, w których dziś powstają konflikty i rozjazdy | mały | zmiana agenta |
| H5 | **`dokumentalista`: krok „po scaleniu”** (numery PR i stan w `iteracje.md`, sekcja 11) i sekcja „Niewydane” w CHANGELOG | Usuwa rozjazd opisany w 3E | mały | zmiana agenta |
| H6 | **Zdanie w `CLAUDE.md`:** Docker sprawdza CI, lokalnie tylko gdy jest sieć; jeden wątek z kodem iteracji naraz; rezerwacja numeru ADR | Mniej straconych prób i konfliktów | bardzo mały | zasady pracy |
| H7 | **Ewaluacje dla pozostałych 3 skilli** wzorem PR 31: `schema.json` + oczekiwane wyniki dla `examples/` + skrypt oceny | Bez tego zmiany skilli to zgadywanie; przyda się, gdy będą podłączane do aplikacji (iteracje 10–11) | średni | robić razem z iteracją, która je podłącza |
| H8 | **Hook po edycji** (`PostToolUse`): `ruff format` dla `.py`, `eslint --fix` dla `.ts/.tsx` | Mniej poprawek „lint nie przechodzi” w CI | mały | zmienia ustawienia |

**Nowych agentów nie proponuję.** Trzech obecnych pokrywa potrzeby; większy zysk da poprawa ich instrukcji i uprawnień (H2–H5) niż dokładanie kolejnych. Jeśli kiedyś — to „tester-przeglądarki” (Sonnet), który przechodzi scenariusz „Jak sprawdzić” jak Ty i robi zrzuty (sekcja 3C), ale dopiero gdy poprawki UI dalej będą stanowić 1/3 PR.

### Rekomendowany pierwszy krok

Jeden mały PR z **H1, H2, H3, H6** (ustawienia, skrypt startowy, tryb szybki weryfikatora, 3 zdania w `CLAUDE.md`). Zysk widać od razu w każdym kolejnym wątku. H4–H5 można dołączyć w tym samym PR; H7 razem z iteracją, która podłącza skille.

Do decyzji po powrocie:
1. Czy robimy pakiet H1–H6 (rekomendacja: tak, jeden PR)?
2. Czy porządkujemy kolejkę: najpierw przegląd i scalenie PR 28 → 29 → 31, potem nowa praca z kodem (rekomendacja: tak)?
3. Czy dzielimy kolejne iteracje na PR „backend” i „ekran” (rekomendacja: tak, od iteracji 10)?
