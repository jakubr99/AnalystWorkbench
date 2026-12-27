# Iteracje i backlog uwag

Model pracy: każda iteracja dostarcza kawałek „od bazy do ekranu” (backend + interfejs + testy) i kończy się pull requestem z instrukcją sprawdzenia. Uwagi z przeglądu trafiają tutaj — jako poprawka w bieżącej iteracji albo wpis do backlogu.

## Przebieg

| Iteracja | Zakres | Pull request | Stan |
|---|---|---|---|
| 0 | Fundamenty backendu: model domeny, API, uprawnienia, wersje, aktualność, analiza wpływu, audyt, Docker, CI | [#1](https://github.com/jakubr99/AnalystWorkbench/pull/1) | ✅ połączona 2026-12-07 |
| 1 | Interfejs React na prawdziwym API: tablica procesu, szczegóły artefaktu, edycja, przegląd aktualności, wpływ zmian, historia, role; jeden obraz Docker; testy end-to-end; wdrożenie demo na Render | [#2](https://github.com/jakubr99/AnalystWorkbench/pull/2) | ✅ połączona 2026-12-07 |
| 2 | Odpowiedź na przegląd iteracji 1: wersja systemu, wygląd i motywy, historia zmian i notatki, powiązania w interfejsie, widoki tablicy, biblioteka projektu, tworzenie artefaktów, wyodrębnianie reguł; baza demo w Neon | [#3](https://github.com/jakubr99/AnalystWorkbench/pull/3) | ✅ połączona 2026-12-08 |
| 3 | Odpowiedź na przegląd iteracji 2: statusy storek z przepływem i kontrolą DoR, pytania do biznesu per storka, edytor z formatowaniem, tabelami i grafikami, menu użytkownika, zwarta historia, „Do aktualizacji” | [PR 4](https://github.com/jakubr99/AnalystWorkbench/pull/4) | ✅ połączona 2026-12-08 |
| 4 | Odpowiedź na przegląd iteracji 3: mapa powiązań (w artefakcie i projektu), kandydaci do biblioteki wykrywani skryptem (ADR-15), rozdzielone dodawanie z powiązaniem ze storkami, adresaci pytań ze słownika (wielowybór), historia z „rozwiń” | [PR 5](https://github.com/jakubr99/AnalystWorkbench/pull/5) | ✅ połączona 2026-12-08 |
| 5 | Odpowiedź na przegląd iteracji 4: administrator systemu i panel zespołu (ADR-16), brakujące powiązania i odrzucanie sugestii, pełna treść w historii, przyciski przepływu po prawej, bezpieczne zamykanie okien | [PR 6](https://github.com/jakubr99/AnalystWorkbench/pull/6) | ✅ połączona 2026-12-14 |
| 6 | Odpowiedź na przegląd iteracji 5: panel administracji jako drzewo Przestrzeń → Projekt → Proces, lider przy procesie (ADR-17), liderzy procesów i edycja kroków w „Zespole”, wycofywanie pustych przestrzeni | [PR 9](https://github.com/jakubr99/AnalystWorkbench/pull/9) | ✅ połączona 2026-12-14 |
| 7 | Odpowiedź na przegląd iteracji 6 (punkty 2, 3, 5 i błąd przełączania użytkownika): zespoły jako osobny byt przypisany do projektów (ADR-18), lider procesu z zespołu projektu, wycofywanie projektów i procesów, usuwanie kroków, okno potwierdzenia | [PR 14](https://github.com/jakubr99/AnalystWorkbench/pull/14) | ✅ połączona 2026-12-15 (wersja 0.8.0) |
| 8 | Storki z transkryptów: źródła (plik, wklejony tekst, przykładowy transkrypt), maskowanie danych osobowych przed modelem, warstwa dostawcy AI z symulacją i Anthropic API (ADR-19), operacje AI w tle (ADR-20), skill `ba-transcript-extract`, skrzynka propozycji (akceptuj / popraw / odrzuć), pochodzenie w artefakcie | [PR 19](https://github.com/jakubr99/AnalystWorkbench/pull/19) | ✅ połączona 2026-12-15 (wersja 0.9.0) |
| 9 | Asystent storki I (bez AI): pełnoekranowy kreator storki jako osobna strona z zapisem szkicu, szablony storek przestrzeni (sześć startowych) z wymuszaniem przed weryfikacją (ADR-23), podpowiedzi na żywo, odwołania „#” w edytorze, storka z odpowiedzi na pytanie, szeroki ekran Zespół | [PR 29](https://github.com/jakubr99/AnalystWorkbench/pull/29) | ✅ połączona 2026-12-20 (wersja 0.10.0) |
| 10 | Asystent storki II (pomoc AI w edytorze): panel „Pomoc AI” w kreatorze — ocena storki (wynik liczy skrypt), uzupełnienie kryteriów ze statusem ustalenia, redakcja ze szkicu; propozycje do szkicu (przyjmij / popraw / odrzuć), wersja „z pomocą AI”, pamięć wyników, dzienny limit zapytań (ADR-25) | [PR 33](https://github.com/jakubr99/AnalystWorkbench/pull/33) | ✅ połączona 2026-12-20 (wersja 0.11.0) |
| 11 | Wymienny dostawca AI i zużycie: routing modeli według rodzaju operacji (ekstrakcja — duży, ocena i kryteria — średni, szkic — mały), dzienne limity per model, zapasowy dostawca (np. Mistral, UE) tylko za zgodą analityka, panel „Zużycie AI” dla lidera, test kontraktu adapterów, skrypt porównania modeli (ADR-26) | [PR 38](https://github.com/jakubr99/AnalystWorkbench/pull/38) | ✅ połączona 2026-12-20 (wersja 0.12.0) |
| 12 | Sprinty, terminy gotowości i pulpit lidera: sprinty projektu z datami i celem, termin gotowości storki (ze sprintu albo ręczny, bez nowej wersji), stany „do zamknięcia” i „przeterminowany”, zamknięcie sprintu przez lidera z decyzją dla niegotowych storek, pulpit lidera z KPI (zakres: zespół, proces, moje terminy) (ADR-27) | [PR 44](https://github.com/jakubr99/AnalystWorkbench/pull/44), [PR 46](https://github.com/jakubr99/AnalystWorkbench/pull/46) | ✅ połączona 2026-12-20 (wersja 0.13.0) |
| 13 | Dopracowanie (bez nowych funkcji): dane przykładowe z rdzeniem AI i realistycznym planem, pasek zakładek w trzech grupach, „Źródła i propozycje”, mapa w Bibliotece, szablony w Zespole, menu „Więcej” przy storce, panel storki w 4 zakładkach, stan modułów M0–M10 (ADR-29) | [PR 51](https://github.com/jakubr99/AnalystWorkbench/pull/51) (dane i dokumenty, ✅ połączona 2026-12-20), [PR 52](https://github.com/jakubr99/AnalystWorkbench/pull/52) (nawigacja i ekrany) | ✅ połączona 2026-12-20 (wersja 0.14.0) |
| 14 | Integracje przez skrzynkę propozycji: import z Jiry, zmiany w systemie i konflikty jako propozycje z integracji (bez operacji AI), strona Confluence jako źródło, kolejka wysyłki z ponawianiem, wybór co i gdzie publikować w Confluence (uwaga 122); na symulacji, prawdziwe adaptery — iteracja 15 (ADR-30). **PR 1:** backend + API + testy + dane demo (22 testy, migracja `integracje_przez_skrzynke_propozycji`); **PR 2:** ekrany, e2e, zrzuty, przewodnik, usunięcie przestarzałych przycisków i endpointów | [PR 55](https://github.com/jakubr99/AnalystWorkbench/pull/55) (backend), [PR 56](https://github.com/jakubr99/AnalystWorkbench/pull/56) (ekrany) | ✅ połączona 2026-12-21 (wersja 0.15.0) |
| 15 | Prawdziwe adaptery Jira Cloud i Confluence Cloud za tym samym interfejsem co symulacja (ADR-31): tryb integracji per projekt (administrator, `AWB_INTEGRATIONS_MODE=live`), połączenie w zmiennych środowiska, opis w ADF i kryteria jako sekcja opisu, „Sprawdź połączenie”, klucz projektu w Jirze, `Retry-After` w kolejce, testy kontraktu bez sieci; Teams zostaje symulacją; bez migracji. **PR 1:** backend + API + testy (36 przypadków); **PR 2:** ekrany (tryb i „Sprawdź połączenie” w Ustawieniach, znaczniki Jira Cloud / Confluence Cloud), e2e, zrzuty, przewodnik, dokumenty, instrukcja danych demo | [PR 59](https://github.com/jakubr99/AnalystWorkbench/pull/59) (backend), [PR 60](https://github.com/jakubr99/AnalystWorkbench/pull/60) (ekrany) | ✅ połączona 2026-12-21 (wersja 0.16.0; poprawki logowania Atlassian — [PR 61](https://github.com/jakubr99/AnalystWorkbench/pull/61)) |
| 16 | Użytkownicy, dostęp per projekt i dane HIPO (ADR-32, uwagi 135–139): dostęp do treści per projekt (zespół projektu), powiązania z niedostępnymi projektami bez klucza i tytułu, usuwanie powiązań przez analityka projektu elementu zależnego, zmiana zakresu elementu biblioteki (lider zespołu, bez nowej wersji), panel administratora „Użytkownicy” (dodaj, zmień, dezaktywuj, usuń konto bez śladów pracy), logowanie tylko na istniejące konta. **PR 1:** backend + API + testy; **PR 2:** ekrany, drobne poprawki (checkboxy, chip „Jira” w pochodzeniu, wycofany proces), projekt HIPO w danych przykładowych, e2e, zrzuty | [PR 64](https://github.com/jakubr99/AnalystWorkbench/pull/64) (backend), [PR 65](https://github.com/jakubr99/AnalystWorkbench/pull/65) (ekrany) | ✅ połączona (0.17.0) |

## Backlog uwag

Uwagi autora i decyzje z przeglądów. Status: **nowa** → **zaplanowana (iteracja N)** → **zrobiona (PR)**.

| # | Data | Uwaga / decyzja | Źródło | Status |
|---|---|---|---|---|
| 1 | 2026-12-07 | Kolejność: interfejs przed importem — każda iteracja ma dawać coś do kliknięcia | rozmowa | zrobiona (zmiana planu) |
| 2 | 2026-12-07 | Integracja „PostgreSQL” = zewnętrzna baza jako źródło danych | rozmowa | po oddaniu (decyzja 2026-12-20, uwaga 130) |
| 3 | 2026-12-07 | Sekcja 10 dokumentu: zaktualizować liczby do wyników skilli i prototypu (5 propozycji, 3 storki do przeglądu, 38%) | przegląd stanu | zrobiona (iteracja 1) |
| 4 | 2026-12-07 | Hosting do klikania aplikacji bez uruchamiania lokalnie → Render (region UE), wdrożenie po każdym merge, hasło do demo; decyzja ADR-11 | rozmowa | zrobiona (iteracja 1) |
| 5 | 2026-12-07 | Wdrożenie na infrastrukturze europejskiej (OVH) — przećwiczenie pod przyszłe usługi dla firm | rozmowa | daleki backlog (po projekcie zaliczeniowym) |
| 6 | 2026-12-08 | Wersjonowanie systemu; nazwa i wersja widoczne w stopce | przegląd iteracji 1 | zrobiona (iteracja 2) |
| 7 | 2026-12-08 | Wygląd zbyt ciemny i jednokolorowy, mało rzeczy się wyróżnia → przełącznik motywu, kolory z funkcją; styl dochodzony metodą prób (autor pracuje głównie w Jirze, ale nie kopiujemy) | przegląd iteracji 1 | zrobiona (iteracja 2) |
| 8 | 2026-12-08 | Zmiany na storkach (np. status, przegląd) nie widać w ich historii → automatyczna historia zmian każdej zmiany + osobne ręczne notatki | przegląd iteracji 1 | zrobiona (iteracja 2) |
| 9 | 2026-12-08 | Niejasne, czym są powiązania i jak je dodać → dodawanie/usuwanie w interfejsie z wyjaśnieniem | przegląd iteracji 1 | zrobiona (iteracja 2) |
| 10 | 2026-12-08 | Pozioma linia odczytana jako sprinty; przy wielu krokach nieczytelna → przełącznik widoku: kroki (pionowo), sprinty, linia procesu; wyraźne oznaczenie kroków | przegląd iteracji 1 | zrobiona (iteracja 2) |
| 11 | 2026-12-08 | Sens osobnych reguł niejasny (warunek zwykle jest punktem AC) → reguła tylko dla rzeczy współdzielonych/parametrów; „Wyodrębnij jako regułę” z AC; wyjaśnienie w interfejsie | przegląd iteracji 1 | zrobiona (iteracja 2) |
| 12 | 2026-12-08 | Tworzenie reguł, pojęć i innych artefaktów z poziomu aplikacji | przegląd iteracji 1 | zrobiona (iteracja 2) |
| 13 | 2026-12-08 | Kafelki reguł/pojęć nie skalują się → osobna biblioteka projektu: lista z kategoriami, filtrami i wyszukiwaniem | przegląd iteracji 1 | zrobiona (iteracja 2) |
| 14 | 2026-12-08 | Import danych (pliki, CSV/XLSX, BPMN, AWB-JSON) przesunięty za iterację 2 — najpierw wygodna praca z modelem | przegląd iteracji 1 | Jira i Confluence — zrobione (iteracja 14); CSV/XLSX, BPMN — po oddaniu (uwaga 130) |
| 15 | 2026-12-08 | Podgląd zawartości tabel bazy + darmowa baza Rendera wygasa 7 stycznia → baza demo w Neon (darmowa, region Frankfurt, edytor tabel w przeglądarce); Render bez zmian poza adresem bazy | rozmowa | zrobiona (iteracja 2) |
| 16 | 2026-12-08 | Etykieta roli za blisko przełącznika motywu → menu użytkownika (rola, przełącznik użytkownika, motyw) | przegląd iteracji 2 | zrobiona (iteracja 3) |
| 17 | 2026-12-08 | Treść artefaktów z formatowaniem: pogrubienie, kursywa, podkreślenie, kolor, grafiki, tabele | przegląd iteracji 2 | zrobiona (iteracja 3) |
| 18 | 2026-12-08 | „Do przeglądu” nic nie pokazuje — mechanizm działa, ale nazwa myli (trafiają tylko artefakty zależne od zmienionych) → „Do aktualizacji” z wyjaśnieniem | przegląd iteracji 2 | zrobiona (iteracja 3) |
| 19 | 2026-12-08 | Statusy storek wg przepływu biznesowego: szkic → w analizie → do weryfikacji → do poprawy → zatwierdzona → przekazana do realizacji (+ wstrzymana, anulowana); bez „w realizacji/zrealizowana” — realizacja żyje w Jirze | przegląd iteracji 2 | zrobiona (iteracja 3) |
| 20 | 2026-12-08 | Status storki widoczny na tablicy jako kolorowa etykieta (czerwony → zielony wg gotowości) | przegląd iteracji 2 | zrobiona (iteracja 3) |
| 21 | 2026-12-08 | Pytania do biznesu per storka (nie w bibliotece): zakładka w storce, statusy (otwarte → zadane → odpowiedziane → zamknięte, nieaktualne), wątek wpisów analityka | przegląd iteracji 2 | zrobiona (iteracja 3) |
| 22 | 2026-12-08 | „+ storka” mało profesjonalne → „Dodaj user story” | przegląd iteracji 2 | zrobiona (iteracja 3) |
| 23 | 2026-12-08 | Historia za długa → zwarte wpisy, grupowanie po dniach, filtry, stronicowanie | przegląd iteracji 2 | zrobiona (iteracja 3) |
| 24 | 2026-12-08 | Wizja: AWB jako wspólny front pracy analitycznej z AI (spójność zespołu zamiast prywatnych Copilotów); storki po zatwierdzeniu trafiają do Jiry/Confluence → ADR-13, teza w kontekście biznesowym | rozmowa | zrobiona (dokument v0.6) |
| 25 | 2026-12-08 | Termin oddania: połowa stycznia → plan iteracji 3–7 (sekcja 11 dokumentu) | rozmowa | zrobiona (plan) |
| 26 | 2026-12-08 | Menu użytkownika (rola, przełącznik, motyw) — przyjęte bez uwag | przegląd iteracji 3 | zrobiona (iteracja 3) |
| 27 | 2026-12-08 | „+ Dodaj user story” otwiera formularz z wyborem dowolnego typu — myli. Rozdzielić: na Procesie tylko user story, w Bibliotece „Dodaj element biblioteki” (reguła, pojęcie, …) | przegląd iteracji 3 | zrobiona (iteracja 4) |
| 28 | 2026-12-08 | Przy tworzeniu elementu biblioteki — opcjonalne powiązanie od razu ze storkami (wielowybór) | przegląd iteracji 3 | zrobiona (iteracja 4) |
| 29 | 2026-12-08 | Historia (zakładka i storka): długich wpisów nie da się rozwinąć; „szczegóły” powtarzają treść wpisu (np. zmiana statusu) → „rozwiń” dla obciętych wpisów, szczegóły tylko gdy wnoszą coś nowego (np. różnica treści) | przegląd iteracji 3 | zrobiona (iteracja 4) |
| 30 | 2026-12-08 | Błąd: w widoku pytań filtry „Niezamknięte” i „otwarte” podświetlają i filtrują się razem | przegląd iteracji 3 | zrobiona (iteracja 4) |
| 31 | 2026-12-08 | Adresat pytania: pole „trochę lista, trochę tekst” działa dziwnie → stała lista adresatów z wielowyborem (klik/odklik) | przegląd iteracji 3 | zrobiona (iteracja 4) |
| 32 | 2026-12-08 | Widok pytań: usunąć „Grupuj według adresata”; przy wielu adresatach grupowanie dublowałoby pytania → decyzja: bez grupowania, filtr adresatów z wielowyborem | przegląd iteracji 3 | zrobiona (iteracja 4) |
| 33 | 2026-12-08 | Graf powiązań — wizualizacja zależności między storkami i elementami biblioteki | pytanie z przeglądu iteracji 3 | zrobiona (iteracja 4) |
| 34 | 2026-12-08 | Podpowiedź „wynieś do biblioteki”: ta sama treść (warunek, parametr) w wielu storkach → propozycja elementu reużywalnego | pytanie z przeglądu iteracji 3 | zrobiona — część skryptowa (iteracja 4); propozycja treści przez AI — iteracja 11 |
| 35 | 2026-12-08 | Zasada: skrypty deterministyczne wszędzie, gdzie się da; model tylko tam, gdzie potrzebny jest język/ocena | sugestia z przeglądu iteracji 3 | zrobiona (ADR-15) |
| 36 | 2026-12-08 | Zużycie tokenów i AI Coach: kto liczy — model czy skrypt?  → liczy kod: w trybie API dokładne zużycie z odpowiedzi modelu, w trybie MCP szacunek; Coach: wskaźniki liczone skryptem, model tylko do rad | pytanie z przeglądu iteracji 3 | zrobiona częściowo (iteracje 8 i 11: tokeny, licznik, panel „Zużycie AI”; 2026-12-27, ADR-40: AI Coach w wersji pośredniej — porady skryptu i „Podsumuj z AI”); prompt lint, biblioteka promptów i raport tygodniowy — po oddaniu |
| 37 | 2026-12-08 | Czy budujemy agentów? Jakie nowe skille?  → skille w potoku; warstwa narzędzi (tryb MCP = agent sterowany przez analityka); agent w trybie API jako „import pogłębiony” (ADR-15). Nowe skille: transkrypcja → propozycje, „wynieś do biblioteki”, pakiet na warsztat, AC → scenariusze testowe, komunikat o zmianie, obszary do potwierdzenia z Compliance | pytanie z przeglądu iteracji 3 | zaplanowana (iteracja 17: scenariusze, Compliance, komunikat o zmianie — jeśli czas; pakiet na warsztat — po oddaniu; transkrypcja → propozycje zrobiona w iteracji 8; decyzja Jakuba 2026-12-21) |
| 38 | 2026-12-08 | Integracja z Obsidianem zamiast własnego grafu? → mapa zostaje w AWB (statusy, „do aktualizacji”, wspólne źródło prawdy); Obsidian jako jednokierunkowy eksport projektu do plików Markdown z linkami `[[R-01]]` | pytanie w trakcie iteracji 4 | po oddaniu |
| 39 | 2026-12-14 | Przegląd iteracji 4: wersja na Render, adresaci pytań (wielowybór) i tworzenie elementów biblioteki z powiązaniem — przyjęte bez uwag | przegląd iteracji 4 | zrobiona (iteracja 4) |
| 40 | 2026-12-14 | Kandydaci do biblioteki nie podpowiadają powiązania z istniejącym elementem: w kryteriach dopisano „Integracja z systemem centralnym”, a komponent C-CORE „System centralny” nie został zasugerowany. Skrypt porównuje dziś tylko z regułami i NFR, a krótkie nazwy elementów nie osiągają progu podobieństwa | przegląd iteracji 4 | zrobiona (iteracja 5) |
| 41 | 2026-12-14 | Kandydatów do biblioteki trzeba móc odrzucić („to celowe, nie sugeruj więcej”) — inaczej będą się gromadzić; aplikacja musi zapamiętać odrzuconą sugestię | przegląd iteracji 4 | zrobiona (iteracja 5) |
| 42 | 2026-12-14 | Edycja storki: przycisk „Anuluj” spada pod status (trzy przyciski po prawej, czwarty na dole po lewej) — przyciski mają być spójnie po prawej | przegląd iteracji 4 | zrobiona (iteracja 5) |
| 43 | 2026-12-14 | Zakładka Historia: wpisy, które się nie mieszczą, nie mają „rozwiń” (w historii storki działa) | przegląd iteracji 4 | zrobiona (iteracja 5) |
| 44 | 2026-12-14 | Okno tworzenia storki / elementu biblioteki zamyka się po kliknięciu obok — łatwo stracić pracę; zamykać tylko przyciskiem „Anuluj” | przegląd iteracji 4 | zrobiona (iteracja 5) |
| 45 | 2026-12-14 | Brak dodawania przestrzeni, projektów i procesów (z krokami) oraz panelu zespołu: członkowie i ich role  → decyzja: administrator systemu zakłada przestrzenie, projekty i procesy; lider zespołu konfiguruje swój zespół (ADR-16) | przegląd iteracji 4 | zrobiona (iteracja 5) |
| 46 | 2026-12-14 | Błąd wykryty w CI (test e2e „przywróć” sugestię): serwer odpowiadał „zapisano”, zanim zmiana trafiła do bazy, więc odświeżona lista mogła pokazać stary stan. Dotyczyło każdej operacji zapisu → zapis do bazy przed wysłaniem odpowiedzi | CI, PR 6 | zrobiona (iteracja 5) |
| 47 | 2026-12-14 | Odrzucenie sugestii „treść podobna do R-03” psuło sąsiednią kartę (znikał przycisk „Powiąż”), a po przywróceniu ponowne odrzucenie tylko wyszarzało przycisk. Przyczyna: dwa podobne kryteria jednej storki dawały dwie karty z tym samym odciskiem → jedna karta na parę storka–element, listy aktualizowane od razu po odrzuceniu; karta storki już powiązanej wyjaśnia brak „Powiąż” | rozmowa (zrzut ekranu) | zrobiona (0.6.1) |
| 48 | 2026-12-14 | Edytor tekstu: kolumny tabeli można dodawać, ale nie usuwać → przycisk „− kolumna” | rozmowa | zrobiona (0.6.1) |
| 49 | 2026-12-14 | Panel /ustawienia nieczytelny (płaska lista kart) → czytelna hierarchia Przestrzeń → Projekt → Proces: drzewo po lewej, szczegóły zaznaczonego elementu po prawej (ścieżka, lider procesu, kroki) | przegląd iteracji 5 | zrobiona (iteracja 6) |
| 50 | 2026-12-14 | Liderzy zespołów mają być przypisywani przy procesach, nie do całej przestrzeni. Decyzja (karta wyboru): lider przy procesie; zespół i dostęp do treści (storki, biblioteka, pytania) zostają na poziomie przestrzeni (ADR-17). Wskazanie lidera dodaje osobę do zespołu z rolą lidera; lidera procesu nie można usunąć z zespołu ani zdegradować (409); lider zmienia kroki swojego procesu; sekcja „Procesy i ich liderzy” w Zespole | przegląd iteracji 5 | zrobiona (iteracja 6) |
| 51 | 2026-12-14 | Pytanie: czym jest przestrzeń „As”? Odpowiedź: próbna przestrzeń założona ręcznie na demo; bez wskazania lidera system czynił liderem zakładającego (użytkownika trybu deweloperskiego). Teraz przestrzeń powstaje bez lidera, a pustą przestrzeń administrator wycofuje (i może przywrócić) zamiast usuwać — dziennik audytu jest tylko do dopisywania | pytanie z przeglądu iteracji 5 | zrobiona (iteracja 6) |
| 52 | 2026-12-14 | Historia (zakładka Historia zmian w artefakcie): wpisy ucięte wielokropkiem dalej bez „rozwiń” — dotyczyło wpisów zapisanych przed iteracją 5 (bez pełnej treści); odczyt historii odtwarza ją teraz z pytań, wpisów wątku i notatek | rozmowa | zrobiona (0.7.1) |
| 53 | 2026-12-14 | Lider zespołu widzi wszystkie propozycje do biblioteki w przestrzeni; analityk tylko te, które dotyczą jego storek (właściciel storki) → uzupełnienie ADR-16; odrzucone sugestie osobiste, lider widzi wszystkie (osoba + data) | rozmowa | zrobiona (0.7.1) |
| 54 | 2026-12-14 | Klucz projektu: komunikat walidacji był wyrażeniem regularnym, a znak „_” był blokowany (w procesie przechodzi) → klucz może zawierać „_”; błędy walidacji (422) mają polskie, biznesowe komunikaty w całym API | rozmowa (zrzut ekranu) | zrobiona (0.7.2) |
| 55 | 2026-12-14 | „Rozwiń” w historii otwierało osobne pole z tekstem; ma rozszerzać wpis w miejscu, do kolejnych linii | rozmowa (zrzut ekranu) | zrobiona (0.7.2) |
| 56 | 2026-12-14 | Okna przeglądarkowe (confirm/alert) przy usuwaniu i zamykaniu z niezapisanymi zmianami → wspólne okno potwierdzenia w aplikacji (`ConfirmDialog`); zasada: żadnych komunikatów przeglądarkowych | rozmowa (zrzut ekranu) | zrobiona (0.7.2) |
| 57 | 2026-12-14 | Karta „Treść podobna do R-xx” z istniejącym powiązaniem i różnymi wartościami: przycisk „Popraw wartość w storce” otwiera storkę z podświetlonym kryterium (bez automatycznej zmiany) | rozmowa | zrobiona (0.7.2) |
| 58 | 2026-12-14 | Administrator ma widzieć i tworzyć zespoły i wybierać je w projekcie; lider procesu wybierany z istniejących użytkowników (zespołu projektu), w osobnym miejscu, nie w formularzu tworzenia procesu i bez ręcznego e-maila. Zespół jest osobnym bytem, dostęp do przestrzeni wynika z zespołów jej projektów (ADR-18, zmienia pkt 4 ADR-17) | przegląd iteracji 6 (punkt 2) | zrobiona (iteracja 7) |
| 59 | 2026-12-14 | Przestrzeni nie dało się wycofać, bo nie było jak usunąć projektów i procesów — dodane wycofywanie i przywracanie projektów (tylko bez aktywnych procesów) i procesów; bez fizycznego usuwania, bo dziennik audytu jest tylko do dopisywania | przegląd iteracji 6 (punkt 3) | zrobiona (iteracja 7) |
| 60 | 2026-12-14 | Lider procesu dodawał kroki, ale nie mógł ich usuwać — usuwanie kroków przez lidera procesu i administratora (409, gdy są do kroku przypięte storki), z oknem potwierdzenia | przegląd iteracji 6 (punkt 5) | zrobiona (iteracja 7) |
| 61 | 2026-12-14 | Błąd: osoba usunięta z zespołu zostawała na liście przełącznika; po wejściu na nią ekran „Witaj… nie należysz”, a przełączenie na innego użytkownika nie pomagało (strona startowa się nie odświeżała). Teraz pełne przeładowanie strony, a przełącznik oznacza osoby „(bez dostępu)”. Osoba zostaje w katalogu użytkowników — może należeć do innego zespołu | zgłoszenie Jakuba w przeglądzie iteracji 6 | zrobiona (iteracja 7) |
| 62 | 2026-12-14 | Plan iteracji 8+ (`docs/plan/iteracje-8-plus.md`) i projekt techniczny iteracji 8 (`docs/plan/iteracja-8-projekt.md`) z proponowanymi ADR-19 i ADR-20; przygotowane przez koordynatora w nocy, propozycja do przeglądu | koordynator | zrobiona (ADR-19 i ADR-20 przyjęte 2026-12-15; iteracja 8) |
| 63 | 2026-12-14 | Kierunek: narzędzie ma jak najmocniej wspierać analityka w tworzeniu storek — szablony storek, storki z transkryptów, podpowiedzi (obecna forma to „zwykły panel do pisania storki”) | rozmowa | zrobiona (iteracje 8–10) |
| 64 | 2026-12-14 | Kreator storki za mały („na tym małym okienku tworzenie storki to będzie udręka”) → pełnoekranowy kreator jako osobna strona | rozmowa | zrobiona (iteracja 9, uwaga 77) |
| 65 | 2026-12-14 | Baza transkryptów i materiały imitujące integracje z Jirą i Confluence, żeby w środowisku testowym pokazać integrację w obie strony (pobieranie i przesyłanie) → symulowane integracje (ADR-21) i sześć fikcyjnych transkryptów z oczekiwanymi wynikami; materiały demo bez numeru iteracji (0.8.1), prawdziwe integracje w planie jako iteracje 12–13 | rozmowa | zrobiona (0.8.1, PR 15) |
| 66 | 2026-12-15 | Zakres iteracji 8 zaakceptowany: transkrypt → propozycje w skrzynce, bez DOCX/PDF, okien dla długich transkryptów, filtra historii człowiek/AI, skryptu oceny jakości i odpowiedzi na istniejące pytania (pozycje 67–71 niżej) | Jakub (akceptacja planu) | zrobiona (iteracja 8) |
| 67 | 2026-12-15 | Odstępstwo od projektu: gdy propozycja nowego elementu jest podobna do istniejącego, karta pokazuje podpowiedź „podobny element” (`similar_to`) zamiast automatycznej zamiany na aktualizację — decyzja zostaje przy analityku, a skrypt podobieństwa nie przesądza o rodzaju propozycji | realizacja iteracji 8 | zrobiona (iteracja 8) |
| 68 | 2026-12-15 | Obraz Docker zawiera `skills/` i ustawia `AWB_SKILLS_DIR` (Z8-8), żeby wdrożona aplikacja miała skille u siebie; demo na Renderze zostaje w trybie symulacji (Z8-1) | Jakub, Z8-8 | zrobiona (iteracja 8) |
| 69 | 2026-12-15 | Długi transkrypt: dziś źródło ponad limit tokenów jest odrzucane (422) z komunikatem; dzielenie na okna z zakładką i scalanie wyników (Z8-5) | plan iteracji 8 | po oddaniu (Z14-11) |
| 70 | 2026-12-15 | Źródła w formatach DOCX i PDF (dziś VTT, SRT, TXT, MD i wklejony tekst; max 2 MB) | plan iteracji 8 | po oddaniu |
| 71 | 2026-12-15 | Filtr historii „człowiek / AI” (znacznik AI przy wpisach już jest) | plan iteracji 8 | zrobiona (uwaga 112) |
| 72 | 2026-12-15 | Skrypt oceny jakości ekstrakcji względem `examples/…/transkrypty/oczekiwane-wyniki.md`; nagrania dostawcy symulowanego pokrywają dziś 2 z 6 transkryptów (01 i 05), pozostałe obsługuje heurystyka | plan iteracji 8 | częściowo zrobiona (ADR-24, zestawy 07–09, PR 49); pozostałe nagrania — sprawdzić przy oddaniu |
| 73 | 2026-12-15 | Odpowiedzi na istniejące pytania do biznesu jako czwarty rodzaj propozycji (dziś są trzy: nowy element, możliwa aktualizacja, pytanie do biznesu) | plan iteracji 8 | po oddaniu (razem z pakietem B, uwaga 126) |
| 74 | 2026-12-15 | Prośba Jakuba: uruchomić prawdziwe AI bez opłat — adapter API zgodnego z OpenAI przesunięty z iteracji 11 przed iterację 9; wybór: Google Gemini (Flash, darmowy plan AI Studio); w dokumentacji dla prowadzących mają być powody wyboru (ADR-19, przewodnik); w iteracji 11 zostają routing modeli, zestaw referencyjny i panel zużycia | Jakub | zrobiona (zmiana między iteracjami 8 i 9, niewydane) |
| 75 | 2026-12-15 | Prawdziwy transkrypt Jakuba (MD wyeksportowany z Worda przez pandoc) został źle sparsowany (jeden blok), maskowanie nic nie znalazło, a treść fragmentów była wąska. Poprawione: format „[czas] Osoba (rola): tekst” w Markdown, czat i notatki, maskowanie uczestników, treść na pełną szerokość; **podgląd przed importem** z ostrzeżeniami (bez twardej blokady) i dopisywanie osób do maskowania → ADR-22 (przyjęty 2026-12-15) | Jakub (prawdziwy transkrypt) | zrobiona (ten PR) |
| 76 | 2026-12-15 | Zakres iteracji 9 zaakceptowany w pełnym wymiarze z planu (`docs/plan/iteracje-8-plus.md`): kreator, szablony, podpowiedzi na żywo, odwołania „#”, storka z odpowiedzi na pytanie (bez AI); założenia Z-7 (szablony na poziomie przestrzeni, zarządza lider) i Z-10 (kreator jako osobna strona z adresem) zrealizowane | Jakub | zrobiona (iteracja 9) |
| 77 | 2026-12-15 | Tworzenie i edycja storki w małym oknie to udręka (powtórzenie uwagi 64) → pełnoekranowa strona `/storka/nowa` i `/storka/:id/edycja`, szkic w przeglądarce, ostrzeżenie przy wyjściu | Jakub | zrobiona (iteracja 9) |
| 78 | 2026-12-15 | Decyzja: szablony mają być wymuszane — braki względem szablonu (a bez szablonu minimum: forma „Jako… chcę… aby…” i kryterium) blokują „do weryfikacji” i zatwierdzenie; szkic zapisuje się zawsze → ADR-23 | Jakub (20:24) | zrobiona (iteracja 9) |
| 79 | 2026-12-15 | „Zespół wygląda źle na tym zwężeniu” (ekran ograniczony do 1100 px) → Zespół na pełną szerokość, dwie kolumny (składy zespołów, role i liderzy procesów), poniżej 1200 px jedna kolumna; cofa część uwagi 8 do 0.8.3 | Jakub (21:25) | zrobiona (iteracja 9) |
| 80 | 2026-12-15 | Pomoc AI w edytorze (uzupełnij kryteria, oceń storkę, zredaguj ze szkicu) — przycisk w kreatorze i panel podpowiedzi są na to przygotowane | plan iteracji 9 | zrobiona (iteracja 10) |
| 81 | 2026-12-16 | Ekspercka analiza (ChatGPT) wyniku Gemini na transkrypcie Jakuba: ekstrakcja 8/10, gotowość backlogu 6,5/10 (za duża aktualizacja B-01, „do potwierdzenia” zapisane jako reguły, NFR 2 s bez obciążenia, maker-checker dla „każdego”, „pełen ślad audytowy wszystkich zmian”). Zalecenie: optymalizować trafne decyzje, zachowane ograniczenia i brak wymyślonych wymagań, nie liczbę storek. Wdrożone jako poprawka jakości (ADR-24) — zob. sekcja „Poprawka jakości ekstrakcji” niżej | Jakub (analiza ekspercka) | zrobiona (0.10.1) |
| 82 | 2026-12-16 | Progi oceny: od jakiego wyniku (np. % trafnych decyzji, liczba wymyślonych wymagań) uznajemy ekstrakcję za akceptowalną i blokujemy zmianę modelu lub skilla — dziś ocena tylko pokazuje wynik, bez progu | poprawka jakości (ADR-24) | zrobione 2026-12-26: progi przyjęte przez Jakuba (średnia ≥ 85%, każdy transkrypt ≥ 80%, decyzje ≥ 85%, wymyślone ≤ 1 przejrzane ręcznie) — kryterium w dokumentacji, bez blokady w kodzie (`docs/pomiary/akcje-ai-gemini-2026-12-26.md`, sekcja 3) |
| 83 | 2026-12-16 | Porównanie wielu uruchomień Gemini na tym samym transkrypcie (zmienność wyniku, ocena średnia i rozrzut) oraz porównanie modeli | poprawka jakości (ADR-24) | zrobiona częściowo (skrypt porównania, iteracja 11); reszta — po oddaniu |
| 84 | 2026-12-16 | Eksport ocen (Markdown/JSON z aplikacji, historia ocen w czasie); dziś raport tylko w CLI (`--md`, `--json`) i skrót przy źródle | poprawka jakości (ADR-24) | po oddaniu |
| 85 | 2026-12-16 | Zakres iteracji 10 zaakceptowany według rekomendacji Z10-1…Z10-10 z `docs/plan/iteracja-10-zakres.md` (PR 30) pod nieobecność Jakuba: trzy akcje (oceń, uzupełnij kryteria, zredaguj ze szkicu), propozycje w tej samej tabeli co ze źródeł, ale zmieniające szkic; limit dzienny w aplikacji; ocenę liczy skrypt; na darmowym planie max 1 ponowienie; jeden model bez routingu. **Jakub potwierdził wszystkie założenia 2026-12-20** | rozmowa (sesja bez Jakuba), potwierdzenie 2026-12-20 | zrobiona (iteracja 10), potwierdzona |
| 86 | 2026-12-16 | Numer decyzji: plan nazywał decyzję ADR-24, ale ADR-24 zajął PR 31 (jakość ekstrakcji) → asystent w edytorze to ADR-25; słownik statusu ustalenia skopiowany identycznie z PR 31 | iteracja 10 | zrobiona (iteracja 10) |
| 87 | 2026-12-16 | Pytania do biznesu dla storki (z kryterium-założenia jednym kliknięciem, Z10-9 jako „jeśli czas”) — poza zakresem iteracji 10 | iteracja 10 | w większości zrobione w iteracji 17 („Zaproponuj pytania (AI)”, ADR-33); „jednym kliknięciem z kryterium” — po oddaniu |
| 88 | 2026-12-16 | Poprawka storki po zmianie reguły („Do aktualizacji”: propozycja zmiany kryteriów albo „bez wpływu”) | iteracja 10 | zrobione (iteracja 17, „Dostosuj do zmiany (AI)”, ADR-33) |
| 89 | 2026-12-16 | Podział storki, scenariusze testowe z kryteriów, reguły jakości zespołu, storka z odpowiedzi na pytanie w wersji AI, jedno zapytanie „oceń i uzupełnij” | iteracja 10 | scenariusze testowe z AC — zrobione w iteracji 17 (ADR-33); reszta — po oddaniu |
| 90 | 2026-12-16 | Ręczny test na prawdziwym Gemini (po jednej akcji każdego rodzaju) i sprawdzenie faktycznego dziennego limitu klucza w AI Studio; do czasu testu limit w aplikacji jest przybliżeniem | iteracja 10 | zrobione 2026-12-26 (Claude): 10 rodzajów akcji działa na prawdziwym Gemini (5 na Renderze, 5 na lokalnej kopii HIPO) — `docs/pomiary/akcje-ai-gemini-2026-12-26.md`; faktyczne limity klucza w AI Studio sprawdza Jakub |
| 91 | 2026-12-20 | Przegląd współpracy i harnessu (`docs/przeglady/2026-12-16-wspolpraca-i-harness.md`, PR 32): Jakub przyjął wszystkie propozycje H1–H8. Zrobione: skrypt startu środowiska i hook `SessionStart`, zezwolenia w `.claude/settings.json`, formatowanie po edycji, tryb szybki `weryfikatora`, nowe punkty `recenzenta` (numer ADR, przewodnik, wersja), krok „po scaleniu” `dokumentalisty`, zasady w `CLAUDE.md` (rezerwacja ADR, jedna iteracja z kodem naraz, podział dużych PR, Docker w CI) | Jakub (akceptacja PR 32) | zrobiona (ten PR) |
| 92 | 2026-12-20 | H7: ewaluacje dla skilli `ba-gap-discovery`, `ba-story-quality`, `ba-consistency-check` wzorem zestawu z ADR-24 — `schema.json` wyniku, oczekiwane wyniki dla `examples/kredyt-gotowkowy/` i skrypt oceny; zgodnie z propozycją razem z iteracją, która podłącza te skille do aplikacji | Jakub (akceptacja PR 32) | zrobione (iteracja 17, `app/ai/evaluate_skills.py`, ADR-33); progi po teście na prawdziwym modelu (uwaga 82) |
| 93 | 2026-12-20 | Jakub zaakceptował plan i założenia Z11-1…Z11-7 iteracji 11 (PR 34) | Jakub (akceptacja PR 34) | zrobiona (iteracja 11) |
| 94 | 2026-12-20 | Z11-6: „Zaproponuj regułę (AI)” (propozycja treści reguły przez AI) — poza zakresem iteracji 11 | iteracja 11 | zrobione (iteracja 17, „Zaproponuj treść (AI)”, ADR-33) |
| 95 | 2026-12-20 | Opis konfiguracji adapterów Bedrock i Vertex (Z11-6) — poza zakresem iteracji 11 | iteracja 11 | zaplanowana (iteracja 18 — akapit w dokumencie, decyzja Jakuba 2026-12-20) |
| 96 | 2026-12-20 | Ręczne porównanie Gemini Flash i Flash-Lite na zestawie referencyjnym: `uv run python -m app.ai.compare <modele> --md ../docs/pomiary/porownanie-modeli.md` (`backend/`) — do uruchomienia przez Jakuba z kluczem; raport zostanie dopisany do `docs/pomiary/` i przewodnika | iteracja 11 | zrobione 2026-12-26 (Claude): gemini-3.8-flash 88% vs gemini-3.5-flash-lite 75% trafności ekstrakcji, routing bez zmian — `docs/pomiary/porownanie-modeli.md`, wniosek w przewodniku |
| 97 | 2026-12-20 | Ustawienia Rendera dla routingu (`AWB_AI_MODEL_LARGE=gemini-3.8-flash`, `_MEDIUM=gemini-3.6-flash`, `_SMALL=gemini-3.5-flash-lite`, `AWB_AI_DAILY_REQUEST_LIMITS` 20/20/500, `AWB_AI_DAILY_REQUEST_LIMIT=540`, `AWB_AI_EXTRA_PRICES`) — do dodania przez Jakuba w panelu; `render.yaml` bez zmian | iteracja 11 | nowa (Jakub) — przed oddaniem, warunek demo z prawdziwym AI |
| 99 | 2026-12-20 | Konfiguracja zapasowego dostawcy (Mistral, UE: `AWB_AI_SECONDARY_*`, klucz z darmowego planu) odłożona przez Jakuba. Kod z iteracji 11 zostaje; bez tych zmiennych demo nie pokazuje oferty zapasowego dostawcy, a po wyczerpaniu limitu modelu jego akcje czekają do 9:00 | Jakub (po scaleniu PR 38) | backlog |
| 122 | 2026-12-20 | Publikacja w Confluence jest ustawiona na sztywno: tylko „Opublikuj rejestr pytań” i „Opublikuj specyfikację procesu” bieżącego procesu (uwaga 8 z przeglądu 0.12.0). Docelowo analityk wybiera, co publikuje (np. storki, wybrane elementy biblioteki, rejestr pytań, specyfikacja) i gdzie (przestrzeń i strona nadrzędna w Confluence) | przegląd 0.12.0 | zrobiona (iteracja 14, I-7, PR 56) |
| 125 | 2026-12-20 | Druga ocena ekspercka (ChatGPT) ekstrakcji na transkrypcie „Ponowne wykorzystanie danych klienta”: całość 8,5/10, fałszywa notatka końcowa zignorowana; słabsze modelowanie backlogu (audyt jako nowy element i NFR, pytania przypięte do B-01, połączone parametry, brakujące pytania, podział po liczbie kryteriów). Jakub wybrał pakiet A: `docs/plan/jakosc-zrodel-pakiet-a.md` | Jakub (ocena ChatGPT) | zrobiona (plan: PR 47, kod: PR 49) |
| 126 | 2026-12-20 | Pakiet B jakości ekstrakcji: propozycja „powiąż z istniejącym elementem” w skrzynce propozycji i pytania do biznesu na poziomie procesu (bez storki) — zmiana modelu danych, nowy ADR | ocena ekstrakcji 2026-12-20 | po oddaniu (decyzja przy planie iteracji 14) |
| 127 | 2026-12-20 | Pakiet C jakości ekstrakcji: ekstrakcja → walidacja → decyzja backlogowa jako trzy wywołania modelu; dziś za drogie przy limicie darmowego Gemini | ocena ekstrakcji 2026-12-20 | po oddaniu |
| 130 | 2026-12-20 | Decyzja Jakuba: „nie dokładać kolejnych funkcjonalności, bo mamy powoli kombajn, trzeba dopracować mocno to, co już mamy”, z doprecyzowaniem „nie chcę obcinać rozwoju, który mieliśmy już zaplanowany”. Zaplanowane iteracje zostają (przesunięte o jeden numer), nowe pomysły spoza planu — backlog „po oddaniu”; iteracja 13 = dopracowanie. Przegląd aplikacji (21 ustaleń D-01…D-21) i propozycja zakresu: `docs/plan/iteracja-13-dopracowanie.md` | Jakub (rozmowa) | zrobiona (iteracja 13, PR 51–53, 0.14.0) |
| 131 | 2026-12-20 | Plan iteracji 14 „Integracje przez skrzynkę propozycji”: import z Jiry, zmiany w systemie i konflikty jako propozycje, strona Confluence jako źródło, outbox z ponawianiem, wybór co i gdzie publikować (uwaga 122); iteracja 14 na symulacji, prawdziwe adaptery = iteracja 15, kroki Jakuba po stronie Atlassian. Założenia Z14-1…Z14-13 i przegląd otwartego backlogu: `docs/plan/iteracja-14-integracje.md` | plan iteracji 14 | zrobiona (iteracja 14, PR 55–57, 0.15.0) |
| 132 | 2026-12-21 | I-8 z planu iteracji 14 (should have): „Zaproponuj kroki (AI)” — podpowiedź kroku przez AI dla propozycji z integracji bez dopasowanego kroku (dziś analityk wybiera krok ręcznie) | plan iteracji 14 (I-8) | zrobione (iteracja 17, „Zaproponuj kroki”, ADR-33) |
| 133 | 2026-12-21 | Plan iteracji 15 „Prawdziwe adaptery Jira Cloud i Confluence Cloud”: adaptery REST za interfejsem z ADR-21, tryb symulacja / Atlassian per projekt, połączenie w zmiennych środowiska, opis w ADF, „Sprawdź połączenie”, testy kontraktu bez sieci; Teams zostaje symulacją; bez migracji; proponowany ADR-31. Założenia Z15-1…Z15-11, kroki Jakuba po stronie Atlassian i Render oraz przegląd otwartego backlogu: `docs/plan/iteracja-15-atlassian.md` | plan iteracji 15 | przyjęta 2026-12-21 (Z15-1…Z15-11 wg rekomendacji); zaplanowana (iteracja 15, PR 59 i PR 2) |
| 134 | 2026-12-21 | Jakub próbował dodać zmienne Atlassian na Renderze i ustawić `AWB_INTEGRATIONS_MODE=live` przed scaleniem iteracji — start aplikacji kończył się błędem walidacji („Input should be 'mock' or 'off'”). Poprawka w iteracji 15: `live` jest znaną wartością, a nieznana wartość nie wywraca startu (ostrzeżenie w logu i symulacja). Zmienne `AWB_ATLASSIAN_*` można dodać wcześniej; `live` ustaw po scaleniu iteracji | Jakub (rozmowa) | zrobiona (iteracja 15, PR 59) |
| 135 | 2026-12-21 | Użytkownicy zakładani „przez listę” zespołu i przy logowaniu, nie da się ich usunąć → panel administratora „Użytkownicy” (dodaj, edytuj, dezaktywuj, usuń konto bez śladów pracy), zespół wybiera tylko z listy | test HIPO na Renderze (Jakub) | zrobiona (iteracja 16, PR 64–65, 0.17.0) |
| 136 | 2026-12-21 | Członek zespołu HIPO widzi projekt KRED i jego procesy (dostęp per przestrzeń z ADR-18) → dostęp do treści per projekt, przestrzeń wspólna tylko dla elementów wspólnych | test HIPO na Renderze (Jakub) | zrobiona (iteracja 16, PR 64–65, 0.17.0) |
| 137 | 2026-12-21 | Pojęcie wspólne: w HIPO można usunąć powiązanie ze storką KRED, nie da się zmienić zakresu elementu, powiązania do niedostępnych projektów są klikalne | test HIPO na Renderze (Jakub) | zrobiona (iteracja 16, PR 64–65, 0.17.0) |
| 138 | 2026-12-21 | Drobne: checkboxy typów zgłoszeń w Integracjach do wystylizowania; chip „AI” w „Pochodzeniu” storki z Jiry; wycofany proces widoczny w drzewie Ustawień bez „pokaż wycofane” | test HIPO na Renderze (Jakub) | zrobiona (iteracja 16, PR 64–65, 0.17.0) |
| 139 | 2026-12-21 | Projekt HIPO (7 kroków, zespół, Jira i Confluence HIPO) jako docelowa przestrzeń na oddanie; dalsze storki, strony i dane demo spójne z tym kontekstem | Jakub (rozmowa) | zrobiona (iteracja 16, PR 64–65, 0.17.0) |
| 140 | 2026-12-21 | Zgłoszenie usunięte w Jirze: martwy link przy storce, „Sprawdź zmiany” milczy, storki nie da się „usunąć” → propozycja w skrzynce „usunięte w Jirze” z decyzją: anuluj storkę i odłącz / tylko odłącz / utwórz ponownie; bez kasowania storki (historia zostaje) | test HIPO na Renderze (Jakub) | zrobiona (poprawka 0.17.1, PR 67) |
| 141 | 2026-12-21 | Plan iteracji 17 „Operacje AI w pracy analityka”: dostosuj storkę do zmiany reguły (88), podpowiedź kroku dla propozycji z Jiry (132), treść reguły z kandydata (94), pytania z luk i obszarów Compliance do storki, scenariusze testowe z kryteriów (37, 89), ewaluacje skilli (92); komunikat o zmianie i spójność procesu — jeśli czas; ADR-33 zarezerwowany. Założenia Z17-1…Z17-11 i przegląd otwartego backlogu: `docs/plan/iteracja-17-skille-ai.md` | koordynator (plan) | przyjęta 2026-12-21 (Z17-1…Z17-11 wg rekomendacji); zaplanowana (iteracja 17) |
| 142 | 2026-12-21 | Tryb MCP (wiersz 17b planu): serwer MCP nad serwisami AWB, dodawanie propozycji z Claude Code | plan iteracji 17 (Z17-6) | po oddaniu (Z17-6, decyzja Jakuba 2026-12-21) |
| 143 | 2026-12-22 | Plan iteracji 18 „Szlif i oddanie”: komunikat o zmianie (sam skrypt), transkrypt warsztatu HIPO z nagraniem, scenariusz demo jako e2e, dokument do oddania, scenariusz demo i konspekt prezentacji, lista kontrolna przed oddaniem; spójność procesu po oddaniu | prośba Jakuba 2026-12-21 23:23 (plan i kod na rano) | zrobione (0.19.0, PR 75 i 77); Z18 przyjęte przez Jakuba 2026-12-22, Z18-3 zmienione (HIPO na prawdziwych systemach) |
| 144 | 2026-12-22 | „Czy symulacja nie powinna obejmować również wywołań AI?” — jeden przełącznik na projekt: projekt w symulacji ma też AI w symulacji, znacznik „Tryb symulacji” w nagłówku, żeby osoba klikająca wiedziała, że nie wywołuje prawdziwych systemów | Jakub 2026-12-22 (karta decyzji: „Tak, jeden przełącznik na projekt”; znacznik — prośba 20:11) | zrobione (0.19.1, ADR-34) |
| 145 | 2026-12-22 | „Słabo nam się szacują zużyte tokeny”: Google pokazuje dużo więcej niż „Zużycie AI”. Przyczyny: próby z błędem 503 bez tokenów, operacje przerwane restartem z zerem zapytań, próby na modelu zapasowym liczone na główny | przegląd po 0.19.1 | poprawka (próby per model, szacunek tokenów nieudanych prób) |
| 146 | 2026-12-26 | Przeklikanie 0.19.1 (raport z 23.12): 19 błędów i drobne — m.in. tytuł źródła z PESEL bez maskowania, równoległa edycja kasuje zmiany, pytanie bez storki nie do przyjęcia z karty, zbiorcza akceptacja gubi krok, zatwierdzona storka po zmianie treści zostaje zatwierdzona, wejście na Render bez użytkownika, Historia szuka tylko we wczytanych wpisach | Jakub 2026-12-26: „Wszystkie naprawy błędów wdrażamy”; punkt 5: „Cofać do weryfikacji” | w toku (PR 1: błędy, ADR-36, ADR-37) |
| 147 | 2026-12-26 | Przeklikanie 0.19.1: 11 usprawnień wygody (powód „Do aktualizacji”, wynik AI pod przyciskiem, „Cofnij” powiązania, zwijany pasek symulacji, „Moje storki” i wyszukiwarka, filtr „Pytanie” i zwijane karty, `#R-01` proponuje powiązanie, porównanie i przywracanie wersji, opis terminu, święta w terminach, Historia z bieżącego projektu) | Jakub 2026-12-26: „wszystkie [usprawnienia] również — zgodnie z Twoimi sugestiami” | w toku (Historia z projektu w PR 1, reszta w PR 2) |
| 148 | 2026-12-26 | Kreator storki: „Zapisz” kliknięte tuż po „Przyjmij” zapisywało storkę bez przyjętej propozycji AI (serwer potwierdzał decyzję, zanim zmiana trafiła do szkicu) | losowa porażka e2e w CI PR 87 | poprawka: „Zapisz” czeka na przyjęcie propozycji |

## Iteracja 9 — jak sprawdzić

Zrzuty ekranu: `docs/zrzuty/iteracja-9/` (`01-kreator-podpowiedzi`, `02-kreator-szablon`, `03-blokada-weryfikacji`, `04-odwolanie-hash`, `05-storka-z-odpowiedzi`, `06-zespol-szeroki`, `07-zespol-1100`, `08-szablony`). Scenariusz e2e: `frontend/e2e/iteracja-9.spec.ts`, testy backendu: `backend/tests/test_iteration9.py`. Wersja nie jest jeszcze podbita (podbijamy przy zamknięciu iteracji). Bez AI — wszystko liczy skrypt (ADR-15).

1. Jako analityk (`analityk.a@bank.example.com`) na tablicy kliknij „Dodaj user story” → otwiera się pełnoekranowy kreator. Wybierz szablon (np. „Formularz / ekran”): treść i kryteria dostają szkielet z polami w {nawiasach}. Po prawej panel podpowiedzi: lista „Gotowość”, uwagi (np. „szybko” w kryterium), powiązania z biblioteką.
2. Wpisz „#” w treści → lista elementów projektu i przestrzeni (strzałki, Enter); wstawiony odnośnik ma klucz, a panel proponuje „Powiąż: …”.
3. Odśwież stronę w trakcie pisania → baner „Przywrócono niezapisany szkic” z „Odrzuć szkic”. Kliknij link nawigacji przy niezapisanych zmianach → pytanie o potwierdzenie (szkic zostaje).
4. „Zapisz” → powrót na tablicę z komunikatem „Utworzono storkę …”. Przekaż storkę do weryfikacji z brakami (bez kryterium albo z nieuzupełnionym polem {…}) → 409 z komunikatem „Nie można przekazać do weryfikacji: uzupełnij storkę: …”; po uzupełnieniu przejście działa. „Edytuj” w panelu istniejącej storki prowadzi do tego samego kreatora.
5. Pytania → pytanie z odpowiedzią → „Dopisz kryterium z odpowiedzi” (kreator edycji z dopisanym kryterium) oraz „Utwórz storkę z odpowiedzi” (kreator nowej storki z powiązaniem „wywodzi się z” po zapisie).
6. Jako lider (`lider@bank.example.com`): „Szablony storek” (ekran Zespół lub panel podpowiedzi) → lista z liczbą użyć; nowy szablon, zmiana, wycofanie i przywrócenie; w kreatorze „Zapisz jako szablon”. Analityk widzi szablony, ale ich nie zmienia.
7. Zespół: ekran na pełną szerokość w dwóch kolumnach; zawężenie okna poniżej 1200 px daje jedną kolumnę.
8. Poza zakresem (backlog): pomoc AI w edytorze (iteracja 10).

## Iteracja 10 — jak sprawdzić

Zrzuty ekranu: `docs/zrzuty/iteracja-10/` (`01-ocena-storki`, `02-propozycje-kryteriow`, `03-decyzje-w-szkicu`, `04-jak-widzi-model`, `05-storka-ze-szkicu`, `06-limit-dzienny`). Scenariusz e2e: `frontend/e2e/iteracja-10.spec.ts`, testy backendu: `backend/tests/test_iteration10.py`. Wersja nie jest jeszcze podbita. Domyślnie AI działa w trybie symulacji (bez klucza i bez zużycia limitu); ten sam przebieg działa na Gemini. Decyzje Z10-1…Z10-10 są przyjęte według rekomendacji i czekają na potwierdzenie (uwaga 81).

1. Jako analityk (`analityk.a@bank.example.com`) otwórz A-01 → „Edytuj”. Po prawej panel „Pomoc AI” z licznikiem „AI dziś: x zapytań”.
2. „Oceń storkę (AI)” → 62/100 (jak w `examples/kredyt-gotowkowy/wyniki/02-jakosc-ba-story-quality.md`); uwagi Q02 i Q05 z oznaczeniem „skrypt”, Q09 „AI”; podana jest też ocena samego skryptu. Kliknij ponownie → „treść się nie zmieniła, bez nowego zapytania”, licznik bez zmian; „Uruchom ponownie” wysyła nowe zapytanie.
3. „Uzupełnij kryteria” → 3 propozycje „było → jest”, przy każdej status ustalenia (potwierdzone z R-01 / założenie / otwarte) i osobno pewność. Przyjmij dwie (jedną możesz poprawić), jedną odrzuć z powodem → szkic w kryteriach się zmienia, baza jeszcze nie.
4. „Zapisz” → nowa wersja; w historii „zmiana z pomocą AI (2 z 3 propozycji przyjęte)”.
5. „Dodaj user story” → wybierz szablon „Formularz / ekran” → w panelu „Zredaguj ze szkicu” i wklej notatkę w punktach (z adresem e-mail) → „Jak widzi model” pokazuje zamaskowane wejście (`[EMAIL-1]`) bez zapytania → „Zredaguj storkę” → „Przyjmij wszystkie”: tytuł, treść z polami `{do uzupełnienia}` tam, gdzie notatka milczy, kryteria ze szkicu i lista „Czego szkic nie mówi”.
6. Pusta storka → akcje AI odmawiają od razu (bramka skryptowa, bez zapytania). Ocena storki bez kryteriów daje wynik skryptu bez modelu.
7. Limit: uruchom aplikację z `AWB_AI_DAILY_REQUEST_LIMIT=2` — po wyczerpaniu przyciski są wyłączone z komunikatem „Limit darmowego AI na dziś wyczerpany, wróci o 09:00”, a API odpowiada 429 po polsku. Licznik: `GET /api/v1/ai/usage/today`.
8. Propozycji z edytora nie ma w skrzynce „Propozycje” (są poza nią, `draft_change`).
9. Poza zakresem (backlog 83–85): pytania do biznesu dla storki, poprawka po zmianie reguły, podział storki, scenariusze testowe.

## Iteracja 11 — jak sprawdzić

Zrzuty ekranu: `docs/zrzuty/iteracja-11/` (`01-model-przy-akcji`, `02-zgoda-na-zapasowego-dostawce`, `03-wynik-u-zapasowego-dostawcy`, `04-ekstrakcja-po-limicie`, `05-panel-zuzycie-ai`). Scenariusz e2e: `frontend/e2e/iteracja-11.spec.ts` (zapasowy dostawca w symulacji ustawia `playwright.config.ts`), testy backendu: `backend/tests/test_iteration11.py`. Wersja nie jest jeszcze podbita. Domyślnie AI działa w trybie symulacji; decyzje Z11-1…Z11-7 zaakceptował Jakub (uwaga 93).

1. Jako analityk (`analityk.a@bank.example.com`) otwórz A-01 → „Edytuj”. Przy przyciskach „Pomocy AI” widać model i poziom: kryteria — średni, szkic — mały.
2. Uruchom akcję → wynik ma znacznik modelu i poziomu (np. „średni”).
3. Limit per model: uruchom aplikację z `AWB_AI_DAILY_REQUEST_LIMITS={"gemini-2.5-flash": 20}` (albo niskim limitem w symulacji). Po wyczerpaniu limitu blokują się tylko akcje tego modelu — akcje innych modeli działają. Obok zablokowanej akcji jest „Użyj zapasowego dostawcy (…)” (np. „Mistral, UE”).
4. Kliknięcie otwiera okno zgody (dane trafią do innej firmy; tylko dane fikcyjne) — bez zgody nic nie jest wysyłane. Po zgodzie wynik ma znacznik „zapasowy”.
5. To samo na stronie źródła dla ekstrakcji: po limicie przycisk „Użyj zapasowego dostawcy (…)” z oknem zgody.
6. Jako lider (`lider@bank.example.com`) w menu projektu jest zakładka „Zużycie AI”: zapytania dziś per model, routing, okres 7/30/90 dni, akceptacja propozycji (ze źródeł i z edytora osobno), koszt faktyczny i szacunek „gdyby był płatny”, 10 najdroższych operacji. Analityk zakładki nie ma (403 z komunikatem po polsku); administrator spoza przestrzeni widzi liczby bez tytułów źródeł i kluczy storek.
7. Poza zakresem (backlog 94–95): „Zaproponuj regułę (AI)”, Bedrock/Vertex. Do wykonania przez Jakuba: porównanie modeli i ustawienia Rendera (96–97).

## Iteracja 1 — jak sprawdzić

Pełna instrukcja w opisie pull requesta. W skrócie: otwórz aplikację, jako „Lider zespołu analityków” zmień regułę R-01 (kwota 60 000 zł) i zobacz, które storki trafiają do przeglądu; potwierdź aktualność jednej z nich; zajrzyj do historii; przełącz się na innego użytkownika i porównaj uprawnienia.

Zrzuty ekranu: `docs/zrzuty/iteracja-1/`.

## Iteracja 2 — jak sprawdzić

Pełna instrukcja w opisie pull requesta: każda uwaga z przeglądu (6–13) ma swój krok do przeklikania. Zrzuty ekranu: `docs/zrzuty/iteracja-2/`.

## Iteracja 3 — jak sprawdzić

Pełna instrukcja w opisie pull requesta: każda uwaga z przeglądu (16–23) ma swój krok. Zrzuty ekranu: `docs/zrzuty/iteracja-3/`.

## Iteracja 4 — jak sprawdzić

Pełna instrukcja w opisie pull requesta: każda uwaga z przeglądu (27–34) ma swój krok. Zrzuty ekranu: `docs/zrzuty/iteracja-4/`.

## Iteracja 5 — jak sprawdzić

Pełna instrukcja w opisie pull requesta: każda uwaga z przeglądu (40–45) ma swój krok. Zrzuty ekranu: `docs/zrzuty/iteracja-5/`.

## Iteracja 6 — jak sprawdzić

Pełna instrukcja w opisie pull requesta: każda uwaga z przeglądu (49–51) ma swój krok. Zrzuty ekranu: `docs/zrzuty/iteracja-6/`. W skrócie:

1. Zaloguj się jako administrator (`admin@bank.example.com`) i otwórz Ustawienia → Administracja. Po lewej drzewo Przestrzeń → Projekt → Proces (przy procesie widać lidera), po prawej szczegóły zaznaczonego elementu: ścieżka, lider procesu, kroki.
2. „+ Nowa przestrzeń” bez wskazania lidera → przestrzeń ma napis „brak — wskaż liderów przy procesach” (nie pojawia się już jako przestrzeń „As” z przypadkowym liderem). Dodaj projekt i proces z krokami, zmień kolejność kroków.
3. „Wskaż lidera” przy procesie (wybierz osobę albo wpisz nowy e-mail) → osoba trafia do zespołu przestrzeni jako lider zespołu; w drzewie proces pokazuje „lider: …”.
4. Zaloguj się jako ten lider → w „Zespole” sekcja „Procesy i ich liderzy”: przy swoim procesie znacznik „prowadzisz” i „Kroki procesu” (dodaj krok). Przy cudzym procesie kroków zmienić nie można.
5. Jako lider zespołu spróbuj usunąć lidera procesu z zespołu albo zmienić mu rolę → komunikat, że najpierw trzeba wskazać procesowi innego lidera.
6. Administrator: pustą przestrzeń „Wycofaj przestrzeń”, „pokaż wycofane” → „Przywróć”; przestrzeń z aktywnymi projektami nie da się wycofać (przycisk nieaktywny).

## Iteracja 7 — jak sprawdzić

Zrzuty ekranu: `docs/zrzuty/iteracja-7/` (`01-administracja-zespoly`, `02-projekt-z-zespolem`, `03-potwierdzenie-usuniecia-kroku`, `04-wycofany-projekt-i-proces`, `05-uzytkownik-bez-dostepu`). W skrócie (uwagi 58–61):

1. Zaloguj się jako „Administrator systemu” → Administracja → zakładka **Zespoły** → „+ Nowy zespół”: nazwa i lider wybrany z katalogu (np. „Lider zespołu analityków”).
2. Zakładka **Struktura** → wybierz projekt → **Zespół projektu** → wskaż utworzony zespół (zespół można też wybrać przy tworzeniu nowego projektu).
3. Wybierz proces → **Wskaż lidera**: na liście są tylko osoby z zespołu projektu. Spróbuj zmienić zespół projektu na taki, w którym lidera procesu nie ma → komunikat o blokadzie.
4. Wycofanie: „Wycofaj proces”, potem „Wycofaj projekt” (możliwe dopiero bez aktywnych procesów); „pokaż wycofane” → „Przywróć”.
5. Zaloguj się jako „Lider zespołu analityków” → Zespół → przy swoim procesie „Kroki procesu” → „Usuń” przy kroku → okno potwierdzenia. Krok z przypiętymi artefaktami nie da się usunąć (komunikat).
6. Test błędu przełączania: jako lider usuń osobę z zespołu, potem w menu użytkownika przełącz się na nią — jest oznaczona „(bez dostępu)”, widać komunikat o braku dostępu, a przełączenie na innego użytkownika działa.

## Iteracja 8 — jak sprawdzić

Zrzuty ekranu: `docs/zrzuty/iteracja-8/` (7 plików). Scenariusz e2e: `frontend/e2e/iteracja-8.spec.ts`. Wersja 0.9.0. Aplikacja działa w trybie symulacji AI (bez klucza): dla transkryptów 01 i 05 zwraca zapisane nagrania wyników, dla pozostałych prostą heurystykę.

1. Zaloguj się jako analityk (`analityk.a@bank.example.com`), projekt KRED → **Źródła** → zakładka „Przykładowe transkrypty” → „Wczytaj” przy transkrypcie 01. Ponowne wczytanie tego samego pliku → komunikat o duplikacie.
2. Otwórz źródło: fragmenty z mówcą i czasem. „Jak widzi model” pokazuje tekst po zamaskowaniu danych osobowych (`[OSOBA-1]`, `[PESEL-1]`…), „Oryginał” wraca do pełnego tekstu.
3. „Wyodrębnij propozycje”: operacja idzie w tle (stan odświeża się co 2 s); po zakończeniu widać wynik (liczba propozycji, tokeny, koszt) i „Odrzucone przez walidację” — jedna propozycja ma celowo zmyślony cytat.
4. **Propozycje** (licznik w nawigacji): „Akceptuj” nową storkę (wybierz krok procesu; klucz powstaje z inicjału właściciela, np. A-05), „Popraw i akceptuj” (okno z edycją), „Odrzuć” z powodem, zaznaczenie kilku kart i „Akceptuj zaznaczone”, widok „Wszystkie” z decyzjami. „Możliwa aktualizacja” pokazuje różnice względem bieżącej wersji. Pytanie do proponowanej storki wymaga jej wcześniejszej akceptacji.
5. Otwórz zaakceptowaną storkę: sekcja **Pochodzenie** (źródło, cytaty, kto zdecydował) i znacznik AI w historii.
6. Wczytaj i przetwórz transkrypt 05 (komitet): propozycja zmiany R-01 do 60 000 zł; po akceptacji zależne storki trafiają do „Do aktualizacji”.
7. Stopka: „AI: tryb symulacji”. Czytelnik widzi listę propozycji, ale nie treść fragmentów źródeł i nie podejmuje decyzji.

## Adapter zgodny z OpenAI (Gemini) — jak sprawdzić

Zmiana między iteracjami 8 i 9, bez podbicia wersji (uwaga 74). Domyślnie nadal działa symulacja AI.

1. Uzyskaj klucz w Google AI Studio i ustaw zmienne z przepisu „Darmowe AI: Gemini” w `backend/README.md` (`AWB_AI_PROVIDER=openai`, `AWB_AI_BASE_URL`, `AWB_AI_API_KEY`, `AWB_AI_MODEL`, `AWB_AI_FREE_PLAN=true`).
2. Uruchom aplikację, wczytaj przykładowy transkrypt i „Wyodrębnij propozycje” — stopka pokazuje „AI: API zgodne z OpenAI · <model> (darmowy plan)”, koszt operacji to 0, a okno potwierdzenia kosztu się nie pojawia.
3. Przy przekroczeniu limitu minutowego operacja czeka i ponawia; przy limicie dziennym kończy się czytelnym komunikatem po polsku.
4. Używaj wyłącznie danych fikcyjnych (darmowy plan — treści mogą służyć do ulepszania produktów dostawcy).

## Integracje (symulacja) — jak sprawdzić

Wersja 0.8.1: materiały demo bez numeru iteracji (ADR-21); prawdziwe integracje w planie jako iteracja 12. Zrzuty: `docs/zrzuty/integracje/`.

1. Zaloguj się jako analityk (`analityk.a@bank.example.com`), wejdź w projekt KRED → **Integracje**. Na górze znacznik „symulacja”.
2. Otwórz zatwierdzoną storkę → sekcja „Powiązania i synchronizacja” → „Przekaż do Jiry”. Storka dostaje numer zgłoszenia, a w zakładce Jira widać je w liście; w historii wpis z dopiskiem „(symulacja)”.
3. W zakładce Jira użyj „Symuluj zmianę w Jirze” → powiązanie pokazuje „zmiany w Jirze”; „Przyjmij zmiany z Jiry” tworzy nową wersję storki. Zmień też storkę w AWB, by wywołać konflikt — wysłanie wymaga świadomej zgody.
4. Zakładka Jira: zaimportuj zgłoszenie jako storkę albo powiąż je z istniejącą (widać różnice). Zakładka Confluence: opublikuj rejestr pytań lub specyfikację procesu, zaimportuj stronę do biblioteki.
5. Zakładka Teams: sześć fikcyjnych spotkań, podgląd wypowiedzi i pobranie transkryptu.
6. Włącz „Symuluj awarię” (wyłączenie: „Zakończ awarię”) → operacje kończą się komunikatem o niedostępności, powiązania pokazują „system niedostępny”; po wyłączeniu wszystko wraca. „Przywróć dane symulacji” ładuje dane startowe.

## Poprawki po teście eksploracyjnym dema (2026-12-15)

Źródło: raport `przeglady/2026-12-15-test-demo` (PR 13) — wszystkie 10 błędów (B1–B10) i 13 usprawnień (QoL 1–13) wdrożone w jednym PR; komunikaty walidacji 422 po polsku obsługuje PR z poprawkami 0.7.2. Wersja 0.8.2. Zrzuty: `docs/zrzuty/poprawki-testu-dema/`. Scenariusze: `frontend/e2e/poprawki-testu-dema.spec.ts`, `backend/tests/test_demo_review.py`.

Przyczyna „marginesów na Renderze”: `.wrap` miał `max-width: 1480px` i `margin: 0 auto`; zrzuty robiono w oknie 1360–1440 px (poniżej limitu), więc były pełnej szerokości, a na szerszym monitorze powstawały pasy po bokach. Limit usunięty.

## Poprawki 0.8.3 po uwagach do 0.8.2 (2026-12-15)

Uwagi 2–10 z przeglądu 0.8.2 (zakres: nawigacja, Integracje, układ) w jednym PR, wersja 0.8.3. Zrzuty: `docs/zrzuty/poprawki-0.8.3/`, scenariusze: `frontend/e2e/poprawki-0-8-3.spec.ts`.

- 2 — mapa powiązań: filtr procesu to pole wyboru bieżącego procesu (z menu u góry).
- 3 — Integracje → Confluence: publikacja specyfikacji dotyczy bieżącego procesu.
- 4 — Teams: opis na ekranie; w symulacji transkrypty to 6 spotkań z bazy transkryptów, nie są dodawane ręcznie; docelowo pobieranie przez API (iteracja 12), ekstrakcja storek w iteracji 8.
- 5 — „Odłącz” i pozostałe potwierdzenia przez `confirmDialog`.
- 6 — „Wymagają uwagi” = powiązania w stanie innym niż „zsynchronizowane”; dodano objaśnienie.
- 7 — wstęp w Integracjach na całą szerokość.
- 8 — Zespół i Administracja: max 1100 px; tablice, listy i mapa na pełną szerokość.
- 9, 10 — kolejność zakładek; „Edytuj kroki” zaznacza zakładkę Zespół.

Poza zakresem (backlog): 1 — pełnoekranowy kreator storki (iteracja 9), 11 — interaktywna dokumentacja biznesowa.
- 12 — porównanie w „Wymagają uwagi”: formatowanie zachowane, różnice podświetlone kolorem (diff słów, `frontend/src/lib/wordDiff.ts`).
- 13 — porównanie stron z Confluence: tabele i inne elementy renderowane, nie spłaszczane do tekstu (niewydane); kolorowanie różnic wewnątrz struktury (`htmlDiff` w `wordDiff.ts`). Test: `e2e/zz-porownanie.spec.ts`. Wersja bez podbicia (niewydane).

## Przewodnik — dokumentacja rozwiązania (uwaga 11 do 0.8.2)

Jak sprawdzić: w stopce kliknij „Przewodnik” i przejrzyj 11 rozdziałów (spis po lewej): od celu i problemu, przez moduły ze zrzutami, role, architekturę, model danych, AI i bezpieczeństwo, ADR, testy, po iteracje i słownik. Pierwsza wersja (z trybem prowadzącego i scenariuszami do odhaczania) została zastąpiona po uwadze, że „prowadzący” to osoba oceniająca projekt. Treść w `frontend/src/guide/content.ts`, zrzuty w `docs/zrzuty/przewodnik/`, test `frontend/e2e/przewodnik.spec.ts`. Aktualizuje ją `dokumentalista` razem ze zmianą funkcji, ADR lub iteracji.

## Poprawka jakości ekstrakcji (0.10.1, połączona 2026-12-20) — jak sprawdzić

Poprawka do iteracji 8, poza numeracją iteracji (wersja 0.10.1), bez migracji bazy (uwaga 81, ADR-24). Zrzuty: `docs/zrzuty/jakosc-ekstrakcji/`, scenariusz e2e: `frontend/e2e/zrodla-ocena-ekstrakcji.spec.ts`, testy: `backend/tests/test_ocena_ekstrakcji.py`.

**Zakres:** status ustalenia osobno od pewności odczytu; przebieg ustaleń (decyzja zmieniona w trakcie spotkania); kryteria akceptacji z cytatem; aktualizacja storki jako zmiany; walidacja skryptowa; ocena na zestawie testowym (CLI i automatycznie po ekstrakcji); dwa nowe transkrypty testowe (07, 08).

**Założenia przyjęte pod nieobecność Jakuba (do potwierdzenia):**
1. Limit kryteriów w storce z ekstrakcji = 7 (`AWB_AI_MAX_STORY_CRITERIA`) — tymczasowo, do powiązania z szablonami storek z iteracji 9 (scalone; do decyzji, czy limit ma wynikać z szablonu); to ostrzeżenie, nie blokada.
2. Ocena liczona na surowym wyniku modelu (przed walidacją aplikacji).
3. Fixture transkryptu 07 to wynik odtworzony z tekstu analizy ChatGPT (nie surowy wynik Gemini) — ocena 56%; transkrypt 08 (warsztat podpisu umowy ze zmienianą decyzją) jest fikcyjny.
4. Niepotwierdzona reguła lub decyzja zamienia się na pytanie do biznesu „Czy potwierdzić: …?” zamiast cichego odrzucenia.
5. Numer ADR-23 należy do iteracji 9 (szablony storek), stąd ADR-24.

**Jak sprawdzić:**
1. Źródła → „Przykładowe transkrypty” → wczytaj „Zestaw testowy: warsztat weryfikacji danych klienta” i „…podpis umowy, decyzja zmieniana w trakcie” → „Wyodrębnij propozycje”.
2. Na stronie źródła: sekcja „Przebieg ustaleń” (decyzja o podpisie: SMS → autoryzacja w aplikacji → powrót do SMS z warunkami) i „Ocena na zestawie testowym” (wynik, trafne decyzje, ograniczenia, wymyślone wymagania).
3. Propozycje: chip statusu ustalenia (potwierdzone / propozycja / założenie / otwarte) i „pewność odczytu N%”; aktualizacja storki jako „Zmiany z tej rozmowy” (zmienione, dodane, usuwane z cytatem) i zwinięte „Bez zmian — obecna treść …”; ostrzeżenie przy storce ponad limit kryteriów.
4. CLI (katalog `backend/`): `uv run python -m app.ai.evaluate WYNIK.json OCZEKIWANE.json --md` — opis w `examples/kredyt-gotowkowy/ocena-ekstrakcji/README.md`.

**Do backlogu:** 82 (progi oceny), 83 (porównanie wielu uruchomień Gemini), 84 (eksport ocen).

## Poprawki po przeglądzie 0.11.0 (2026-12-20) — jak sprawdzić

Uwagi Jakuba 100–113 (bez podbicia wersji, bez zmian w bazie i API); pełny zapis i decyzje: `docs/przeglady/2026-12-20-przeglad-0.11.0.md`. Zrzuty: `docs/zrzuty/poprawki-przegladu-0-11/`, scenariusz: `frontend/e2e/poprawki-przegladu-0-11.spec.ts`.

100. Integracje: różnice w powiązaniach zwinięte domyślnie. 101. Karty zespołów: marginesy. 102. Kafelki statystyk: hover i podświetlenie wybranego. 103. Usunięty opis widoku „Kroki procesu”. 104. Panel storki szerszy i z regulowaną szerokością. 105. Mapa: uporządkowane filtry. 106. Mapa: słowna legenda. 107. Źródła: domyślnie „Plik”. 108. Propozycje: odrzucenie z powodem w osobnej ramce. 109. „Popraw i akceptuj”: rodzaj zmiany i typ elementu. 110. Zakładka Teams — wyjaśnienie w przeglądzie (bez zmiany kodu). 111. Szablony storek: „Powrót” i zaznaczona zakładka źródłowa. 112. Historia: filtr człowiek/AI. 113. Jasny motyw przyciemniony (WCAG AA).

**Jak sprawdzić:** Proces → kliknij kafelek „Do weryfikacji” (podświetlony, drugi klik zdejmuje); otwórz storkę (panel ~połowa ekranu, przeciągnij lewą krawędź); Integracje → belka „Różnice…” rozwija się po kliknięciu; Mapa powiązań (filtry, „Jak czytać mapę”); Źródła (zakładka „Plik”); Historia → „Kto zmienił”; Zespół → „Szablony storek” → „← Powrót”; menu użytkownika → motyw „Jasny”.

## Poprawki po przeglądzie 0.12.0 (2026-12-20) — jak sprawdzić

Uwagi Jakuba 114–122 (bez podbicia wersji, bez migracji bazy; ADR-28); pełny zapis i decyzje: `docs/przeglady/2026-12-20-przeglad-0.12.0.md`. Zrzuty: `docs/zrzuty/poprawki-przegladu-0-12/`, scenariusze: `frontend/e2e/poprawki-przegladu-0-12.spec.ts`, `zz-integracje.spec.ts`, `backend/tests/test_przeglad_0_12.py`. Uwagi 2 i 3 (sprinty, KPI lidera) — plan: `docs/plan/iteracja-12-sprinty-kpi.md`.

114. Szablon: wymagane sekcje to nagłówki szkieletu, podgląd „Co sprawdzi Gotowość”, ostrożniejsze domyślne wymagania nowego szablonu; serwer odrzuca wymaganą sekcję spoza szkieletu. 115. Pasek: Biblioteka bez licznika, licznik Pytań w kolorze. 116. Źródła: własny przycisk „Wybierz plik…” z nazwą pliku. 117. Integracje: filtry „Do podjęcia” (domyślny) i „Zsynchronizowane (historia)”. 118. Historia synchronizacji z zakresem różnic także po synchronizacji. 119. „Zużycie AI”: okres „od początku”. 120. Kandydaci do biblioteki domyślnie zwinięci. 121. Lider procesu bez roli lidera zespołu, uprawnienia tylko w swoim procesie (ADR-28). 122. Wybór, co i gdzie publikować w Confluence — backlog.

**Jak sprawdzić:** jako lider (`lider@bank.example.com`) Zespół → „Szablony storek” → „+ Nowy szablon”: zamień szkielet na własny tekst z polami w klamrach — znika wymaganie sekcji, podgląd pokazuje dokładnie to, co sprawdzi Gotowość; potem „Dodaj user story” z tym szablonem. Zespół → „Procesy i ich liderzy” → zmień lidera procesu na analityka: w składzie zespołu zostaje „analityk”. Integracje → domyślnie „Do podjęcia”; „Zsynchronizowane (historia)” → „Historia synchronizacji” przy powiązaniu. Zużycie AI → „od początku”. Biblioteka → kandydaci zwinięci. Źródła → „Wybierz plik…”.

## Poprawki po scaleniu PR 43 (2026-12-20) — jak sprawdzić

Uwagi Jakuba 123–124 (bez migracji bazy; nowe pole `terms` w `PUT /sources/{id}/mask-people`, `terms` w podglądzie maskowania).

123. „Zużycie AI”: okres 7/30/90 dni nie sięga przed założenie projektu (data „od” = data założenia, gdy projekt jest młodszy). 124. Maskowanie: lista uczestników z rolami (`- Imię Nazwisko — rola`) daje same nazwiska, bez ról i nagłówka „Transkrypt”; podgląd przed importem mówi „pierwszych 5 z N fragmentów”; analityk może zamaskować dowolną wartość (znacznik `[DANE-n]`).

**Jak sprawdzić:** Zespół/projekt → „Zużycie AI”: przy 7/30/90 dni „od” nie wcześniejsze niż założenie projektu. Źródła → wklej transkrypt z listą „Uczestnicy:” w punktach → „Do zamaskowania” zawiera same nazwiska; otwórz źródło → „Jak widzi model” → „Inne zamaskowane wartości” → dopisz np. nazwę firmy (Enter).

## Iteracja 12 — sprinty, terminy gotowości i pulpit lidera (2026-12-20, ADR-27) — jak sprawdzić

Zakres i założenia Z12-1…Z12-11: `docs/plan/iteracja-12-sprinty-kpi.md` (Z12-2 w wersji Jakuba: zamknięcie sprintu zatwierdza lider, stan „przeterminowany”). Dwa PR: (1) model, API, testy backendu i przełączenie pól „Sprint” na listę sprintów; (2) zarządzanie sprintami, pulpit lidera, e2e `iteracja-12.spec.ts`, zrzuty `docs/zrzuty/iteracja-12/`, przewodnik.

**PR 1 — jak sprawdzić:** jako analityk otwórz storkę → „Edytuj”: pole „Sprint” to lista („Sprint 7 · … · planowany”), obok „Termin gotowości” z podpowiedzią terminu ze sprintu. Zmień sprint i zapisz — komunikat „Zapisano zmiany.” (bez nowej wersji), w historii „Przeniesiono … ze Sprintu 6 do Sprintu 7” (filtr „Sprint i termin”). Tablica → „Sprinty”: nagłówki z datami i stanem, na wierszach znaczki „do 7 sty” / „za 2 dni” / „3 dni robocze po terminie”. Pulpit i zarządzanie sprintami — dostępne przez API (`/docs`), ekrany w PR 2.

**PR 2 — jak sprawdzić:** jako lider (`lider@bank.example.com`) kliknij „Pulpit”: kafle „Sprinty do zamknięcia”, „Po terminie”, „Zbliża się termin”, „Gotowość: Sprint 7”, „Terminy dotrzymane”, „Pytania blokujące terminy” — kliknięcie kafla rozwija listę storek (klucz otwiera panel storki); niżej obłożenie analityków (Analityk B „ponad limit” przy limicie 2) i storki na najbliższe sprinty, potem „Przepływ — gdzie praca stoi?” i „Spójność — czego nie pokaże Jira” (zależności w złej kolejności, „Do aktualizacji” > 5 dni). „Sprinty projektu” → Zespół, zakładka „Sprinty — KRED”: Sprinty 4 i 5 „przeterminowane”, Sprint 6 „trwa”. „Dodaj kolejne sprinty” dodaje sprinty bez przerw; „Zmień” pozwala wpisać cel; „Zamknij sprint” przy Sprincie 4 pokazuje niegotowe storki z wyborem „przenieś do następnego (Sprint 5)” / „zostaw bez sprintu” i „Zatwierdź zamknięcie”. Jako Analityk B pulpit pokazuje „Moje terminy”. Widok lidera procesu (tylko jego proces): Zespół → „Procesy i ich liderzy” → wskaż analityka jako lidera, potem zaloguj się jako on. Czytelnik nie widzi zakładki „Pulpit”. Przewodnik → moduł „Sprinty i pulpit lidera”, ADR-27 w tabeli decyzji.

## Iteracja 13, PR 1 — dane demo i stan modułów (2026-12-20) — jak sprawdzić

Bez zmian w modelu danych i API; zmienione: dane przykładowe (`backend/app/seed/kredyt.py`), przewodnik i dokument główny. Ustalenia D-01, D-02 (dane), D-14 i D-19 z `docs/plan/iteracja-13-dopracowanie.md`. Zrzuty: `docs/zrzuty/iteracja-13/`.

1. Uruchom demo na świeżej bazie (`AWB_SEED_ON_START=true`). **Źródła** zawierają dwa przetworzone transkrypty (warsztat z Produktem i komitet produktowy, z nagrań symulacji — bez zapytań do modelu), **Propozycje** — 9 do decyzji (dwie z warsztatu są już przyjęte, ich pochodzenie widać w storce), **Zużycie AI** — dwie operacje.
2. **Pulpit**: Sprinty 4–5 są zamknięte (w **Historii** wpisy „Zamknięto Sprint…” z przeniesionymi storkami), trwa Sprint 6, po terminie są tylko B-01 i A-04, a A-01 i A-03 czekają w Sprincie 7 (termin za 2 dni robocze). „Pytania blokujące — najstarsze” pokazuje 15 dni zamiast 0.
3. **Przewodnik → Moduły**: tabela M0–M10 ze stanem w aplikacji (działa / przykład skilla / poza zakresem).

Zmienna `AWB_SEED_AI_DEMO` (domyślnie `true`) wyłącza przetworzone transkrypty; testy backendu i e2e ustawiają `false` (zaczynają od pustych źródeł), dane demo sprawdza `test_demo_ai_i_plan_od_startu`. Scenariusze `iteracja-2` i `iteracja-12` dostosowano do nowego planu (Sprinty 4–5 zamknięte). Na istniejącej bazie (np. Render) seed dołoży źródła tylko wtedy, gdy projekt nie ma żadnego, i zamknie Sprinty 4–5 tylko gdy skończyły się i nikt ich nie zamknął.

## Iteracja 13, PR 2 — nawigacja i ekrany (2026-12-20, ADR-29) — jak sprawdzić

Bez zmian w modelu danych i API. Układ paska zaakceptował Jakub na makiecie v3 (10 pozycji; Integracje na pasku, Zużycie AI w grupie AI, Biblioteka w grupie Projekt). Zrzuty: `docs/zrzuty/iteracja-13/`.

1. **Pasek:** grupy Praca (Proces, Pytania, Do aktualizacji, Integracje), AI (Źródła i propozycje, Zużycie AI — tylko lider), Projekt (Biblioteka, Pulpit, Zespół, Historia). „Źródła i propozycje” ma licznik propozycji do decyzji i przełącznik Źródła | Propozycje (D-03).
2. **Biblioteka → Mapa powiązań:** mapa projektu to widok Biblioteki (przełącznik Lista | Mapa powiązań).
3. **Zespół → Szablony storek:** szablony są zakładką w Zespole jak Sprinty, bez „Powrotu”; dawny adres `/szablony` przekierowuje (D-05), `/przeglad` → `/aktualizacja` (D-06).
4. **Źródła → „Z Teams (symulacja)”:** jedyna droga do transkryptów; w Integracjach → Teams jest odnośnik do Źródeł (D-04, Z13-3).
5. **Panel storki:** 4 zakładki (Powiązania z przełącznikiem Lista | Mapa, Pytania do biznesu, Historia zmian z przełącznikiem Zmiany | Wersje | Notatki, Wpływ zmiany); „Wstrzymaj” i „Anuluj storkę” w menu „Więcej” (D-08, D-09).
6. **Kreator storki:** pola nagłówka w siatce 3×2, bez ucinania (D-10).
7. **Przewodnik:** opisy modułów skrócone do 2–3 zdań z rozwinięciem „Więcej” (D-20), ADR-29 i iteracja 13.

Nie zrobione celowo: D-07 (kafle kontra chipy na tablicy) — kafle z podświetleniem to świadoma uwaga 102 Jakuba z przeglądu 0.11.0, więc zostają; D-11…D-13, D-15…D-17, D-21 — „przy okazji” / backlog zgodnie z planem.

## Iteracja 14, PR 1 — integracje przez skrzynkę propozycji (backend + API, ADR-30) — jak sprawdzić

Zakres i założenia Z14-1…Z14-13: `docs/plan/iteracja-14-integracje.md`. PR 1 to backend, API, testy i dane demo; ekrany, e2e, zrzuty i przewodnik — PR 2. Dotychczasowe synchroniczne endpointy (push / pull / import / publish) są oznaczone jako przestarzałe i znikną w PR 2 razem z przyciskami „Importuj do AWB” i „Przyjmij zmiany z Jiry” (Z14-2) oraz importem strony Confluence do biblioteki (Z14-8). Testy: `backend/tests/test_iteration14.py` (22).

Bez ekranów sprawdzasz przez dokumentację API (`/docs`) albo testy:

1. **Dane demo** (`AWB_SEED_AI_DEMO=true`): w skrzynce projektu są propozycje z integracji KRED-131, KRED-147 i KRED-148 (`GET /projects/{id}/proposals?origin=integration`), a A-02 jest powiązana z KRED-118, w której zmieniono treść po stronie Jiry (po „Sprawdź zmiany” pojawi się propozycja aktualizacji). Ustawienia integracji (zawsze): etykieta/komponent „scoring” → krok S4, publikacja pod stroną „Analiza — Analyst Workbench”.
2. **Pobranie i sprawdzenie:** `POST /projects/{id}/integrations/jira/fetch` i `POST …/integrations/check` tworzą propozycje (bez operacji AI — `operation_id` puste); konflikt (zmiany po obu stronach) rozstrzygasz przez `/proposals/{id}/accept` (przyjmij wersję z systemu lub z poprawką) albo `/proposals/{id}/keep-awb`.
3. **Kolejka wysyłki:** `POST /artifacts/{id}/integrations/jira/send` zwraca 202 z zadaniem; `GET /projects/{id}/integrations/outbox` pokazuje stan „w kolejce” → „wysłane”. Po „symulowanej awarii” zadanie przechodzi w „ponawianie” (1, 5, 15, 60 min), po 5 próbach w „błąd — ponów ręcznie” (`POST /integrations/outbox/{id}/retry`).
4. **Publikacja:** `POST …/integrations/confluence/publications` z `subject = collection` publikuje zestawienie storek albo biblioteki pod wybraną stroną nadrzędną; miejsca: `GET …/confluence/spaces` i `…/spaces/{space}/pages`.
5. **Strona jako źródło:** `POST …/sources/confluence` tworzy źródło „dokument” ze strony, dalej zwykła ekstrakcja.
6. **Uprawnienia:** zapis — analityk, `PUT …/integrations/settings` — lider zespołu projektu, podgląd — czytelnik.

**Otwarte:** I-8 — „Zaproponuj kroki (AI)” dla propozycji bez dopasowanego kroku (should have) — nie zrobione ani w PR 1, ani w PR 2; zob. uwaga 132 w backlogu.

## Iteracja 14, PR 2 — integracje przez skrzynkę propozycji (ekrany) — jak sprawdzić

PR 2 jest oparty na gałęzi PR 1 (#55): **najpierw scal #55, potem PR 2**. Zakres: ekrany, e2e (`frontend/e2e/iteracja-14.spec.ts`, przepisany `zz-integracje.spec.ts`), zrzuty w `docs/zrzuty/iteracja-14/`, przewodnik i usunięcie przestarzałych endpointów oraz przycisków. Zrzuty w `docs/zrzuty/integracje/` odświeżone (04–05, nowy 06-awaria-confluence-kolejka); zrzuty usuniętego przepływu (01–03, 06-awaria-jiry) usunięte. Recenzja: poprawione też `zz-porownanie.spec.ts` (powiązanie strony przez API zamiast importu) i `poprawki-0-8-3.spec.ts` (okno „Opublikuj w Confluence…”). Dane demo: `AWB_SEED_AI_DEMO=true`.

1. **Integracje → „Z systemów do skrzynki propozycji”:** „Pobierz z Jiry” (wybór typów zgłoszeń) i „Sprawdź zmiany w Jirze i Confluence” tworzą propozycje; obok odnośnik do skrzynki z filtrem pochodzenia. Zrzut 01.
2. **Ustawienia integracji projektu** (edytuje lider zespołu, inni tylko czytają): typy zgłoszeń, słownik „etykieta → krok”, domyślna przestrzeń i strona nadrzędna Confluence.
3. **Skrzynka propozycji** (filtr „Pochodzenie”: AI / Jira / Confluence, adres `?pochodzenie=`): karta z chipem systemu zamiast AI, linkiem do zgłoszenia, typem, statusem, sprintem lub wersją; bez cytatów. Nowa storka z Jiry wymaga wskazania kroku. Zrzut 02.
4. **Konflikt:** po „Sprawdź zmiany” karta aktualizacji pokazuje różnice AWB ↔ system; przyciski „Przyjmij wersję z Jiry/Confluence”, „Zostaw wersję AWB i wyślij” (potwierdzenie, wysyłka z nadpisaniem przez kolejkę), „Popraw i akceptuj”, „Odrzuć”. Zrzut 03.
5. **Kolejka wysyłki:** w panelu storki „Przekaż do Jiry” zleca wysyłkę; w sekcji „Kolejka wysyłki” stany: w kolejce, ponawianie, wysłane, błąd; „Ponów teraz” przy błędzie (np. po włączeniu symulowanej awarii). Zrzut 04.
6. **Powiązania:** „Wyślij zmiany do …” przez kolejkę; przy zmianach w systemie lub konflikcie „Sprawdź zmiany” i link do skrzynki; strony generowane (rejestr, specyfikacja) — „Nadpisz wersją z AWB”.
7. **Źródła → „Z Confluence (symulacja)”:** strona z domyślnej przestrzeni projektu jako źródło typu dokument (Z14-8: tylko źródło, bez importu do biblioteki). Zrzut 05.
8. **„Opublikuj w Confluence…”:** wybór, co (rejestr pytań, specyfikacja procesu, zestawienie wybranych storek, zestawienie elementów biblioteki) i gdzie (przestrzeń + strona nadrzędna) — uwaga 122. Zrzut 06.
9. **Usunięte:** przyciski „Importuj do AWB” i „Przyjmij zmiany z Jiry” oraz synchroniczne endpointy push / pull / import / publish.

Nie zrobione: I-8 (uwaga 132). Testy backendu przepisane na kolejkę i skrzynkę (`backend/tests/integration_helpers.py`).

## Iteracja 15 — prawdziwe adaptery Jira Cloud i Confluence Cloud (ADR-31) — jak sprawdzić

Zakres i założenia Z15-1…Z15-11: `docs/plan/iteracja-15-atlassian.md`. PR 1 ([#59](https://github.com/jakubr99/AnalystWorkbench/pull/59)) to backend, API i testy; PR 2 — ekrany, e2e (`frontend/e2e/iteracja-15.spec.ts`), zrzuty w `docs/zrzuty/iteracja-15/`, przewodnik i dokumenty. **Najpierw scal #59, potem PR 2.** Bez migracji. Testy: `backend/tests/test_iteration15.py` (36 przypadków, bez sieci — atrapa `tests/atlassian_fake.py`, odpowiedzi w `tests/fixtures/atlassian/`).

**Na demo (symulacja), bez zmian w zachowaniu:**

1. **Ustawienia → projekt → „Integracje: Atlassian Cloud”** (administrator): „Tryb integracji: symulacja” i „Sprawdź połączenie” (na symulacji lista pokazuje, że symulacja jest dostępna). Przełączenie jest nieaktywne z wyjaśnieniem, dopóki serwer nie ma `AWB_INTEGRATIONS_MODE=live` i danych połączenia. Zrzut 01.
2. **Integracje → ustawienia integracji** (lider zespołu): pole „klucz projektu w Jirze” (domyślnie klucz projektu AWB) i „Sprawdź połączenie”. Zrzut 02.
3. **Zrzut 03** pokazuje wygląd projektu na Atlassian Cloud (znaczniki „Jira Cloud” / „Confluence Cloud”, prawdziwe adresy, brak „Symuluj awarię / zmianę”). Powstał z podstawionymi odpowiedziami serwera — e2e nie łączy się z Atlassian.

**Na Renderze z prawdziwą witryną Atlassian (robi Jakub, po scaleniu):** pełna lista kroków i dane do skopiowania — `docs/demo/atlassian-dane-demo.md`. W skrócie: zmienne `AWB_ATLASSIAN_*` i `AWB_INTEGRATIONS_MODE=live` w panelu Render → „Sprawdź połączenie” → przełączenie **nowego projektu bez powiązań** (KRED ma powiązania z symulacji, więc przełączenie jest zablokowane) → „Pobierz z Jiry” → przyjęcie propozycji → „Wyślij do Jiry” → zmiana w Jirze + „Sprawdź zmiany” → publikacja zestawienia → strona Confluence jako źródło.

**Uprawnienia:** tryb integracji projektu — administrator systemu; „Sprawdź połączenie” — administrator i lider zespołu; klucz projektu w Jirze, typy zgłoszeń i miejsce publikacji — lider zespołu. Audyt: `integration.mode_changed`, `integration.connection_checked` (tylko wynik negatywny).

**Nie zrobione celowo (poza zakresem):** prawdziwy Teams, OAuth i webhooki, tokeny w bazie, mapowanie osób AWB ↔ konta Jiry, ładowanie danych demo do Jiry przyciskiem. Podpowiedź kroku przez AI (uwaga 132) — iteracja 16.


## Poprawki z testu HIPO po 0.17.1 (2026-12-21) — jak sprawdzić

Zrzuty: `docs/zrzuty/poprawki-0-17-2/`, e2e: `frontend/e2e/poprawki-0-17-2.spec.ts`, backend: `backend/tests/test_usuniete_w_systemie.py`.

1. **Zgłoszenie usunięte w Jirze → propozycja znika.** Integracje → „Pobierz nowe zgłoszenia”, usuń zgłoszenie w Jirze (w symulacji „Symuluj usunięcie”), „Sprawdź zmiany” — propozycja ze zgłoszenia znika ze skrzynki, a komunikat mówi, ile wycofano.
2. **Storka z odłączonym zgłoszeniem:** w „Pochodzeniu” identyfikator (np. HIPO-1) nie jest już linkiem i ma dopisek, że to zapis historii. Z „anulowanej” wracasz przyciskiem „Cofnij do szkicu”.
3. **Pytania do biznesu:** w storce wstrzymanej, anulowanej lub przekazanej przycisk „+ Dodaj pytanie” jest wyszarzony. W zatwierdzonej nadal działa.
4. **Ustawienia planowania:** wiersz z polami ma odstęp od listy sprintów.
5. **Powiązania z projektu bez dostępu:** widać identyfikator (wyszarzony), tytuł jest ukryty.
6. **Administracja → Użytkownicy:** „Pokaż nieaktywne” jako przełącznik.
7. **Ustawienia integracji:** Administracja → Struktura → projekt → „Ustawienia integracji” (karty). Na ekranie Integracje lider widzi podsumowanie.
8. **Integracje:** dwie karty „Nowe zgłoszenia z Jiry” i „Zmiany w powiązanych elementach”.

## Iteracja 17 — operacje AI w pracy analityka (ADR-33) — jak sprawdzić

PR 71 (backend) i PR z ekranami. Zrzuty: `docs/zrzuty/iteracja-17/`, e2e: `frontend/e2e/iteracja-17.spec.ts`, backend: `backend/tests/test_iteration17.py`. Dane: projekt HIPO, tryb symulacji AI.

1. **Dostosuj do zmiany (AI)** (uwaga 88): zmień tytuł reguły R-H01 (np. „…80%…”), otwórz storkę H-01 — w banerze „Do aktualizacji” kliknij „Dostosuj do zmiany (AI)”. Kreator pokazuje werdykt „Zmiana dotyczy storki” i propozycję poprawki kryterium 3 („wynika z R-H01”). „Przyjmij” zmienia szkic, zapis tworzy nową wersję.
2. **Pytania do storki** (uwagi 37, 87): w kreatorze H-02 „Zaproponuj pytania (AI)” — karty pytań z adresatami i priorytetem; „Dodaj do pytań” dodaje pytanie do zakładki „Pytania”. „Obszary do potwierdzenia (AI)” — pytania tylko do Compliance, Prawnego, Bezpieczeństwa i Ryzyka, bez przesądzania przepisów.
3. **Scenariusze testowe** (uwaga 89): „Scenariusze testowe (AI)” — raport Zakładając / Gdy / Wtedy z odwołaniami do kryteriów, „Kopiuj raport”. Storka nie dostaje nowej wersji.
4. **Zaproponuj kroki** (uwaga 132): Źródła i propozycje → Propozycje, filtr „Jira” — HIPO-4 i HIPO-5 bez kroku. „Zaproponuj kroki”: HIPO-4 dostaje podpowiedź S7 ze skryptu, HIPO-5 idzie do AI (jedno zapytanie). „Użyj podpowiedzi” ustawia krok, akceptujesz sam.
5. **Zaproponuj treść (AI)** (uwaga 94): jako lider dodaj to samo kryterium do H-03 i H-04 (np. „Okres kredytowania wynosi od 5 do 35 lat.”), Biblioteka → Kandydaci → „Zaproponuj treść (AI)” → „Utwórz regułę z tej treści” otwiera formularz z tytułem i treścią.
6. **Ocena skilli** (uwaga 92): `cd backend && uv run python -m app.ai.evaluate_skills ba-gap-discovery` — wynik wzorcowy 100%.

## Iteracja 18, PR B — scenariusz oddania na HIPO (bez nowego ADR) — jak sprawdzić

1. Zaloguj się jako Gracjan Dubowski (HIPO), **Źródła i propozycje → Dodaj źródło → Teams**, wybierz „HIPO: nieruchomość, wycena i LTV (2026-12-18)”. Wynik: 19 fragmentów i 5 propozycji (nowa storka S4 „Zamówienie wyceny nieruchomości online”, pytanie, zmiana R-H01 80%/90%, pojęcie „Operat szacunkowy”, zmiana kryterium H-04).
2. Przyjmij propozycje w skrzynce. Nowa storka dostaje przedrostek projektu (**H-xx**, nie S-xx), R-H01 ma wersję 2, a H-01 trafia do „Do aktualizacji”.
3. W H-01 kliknij „Dostosuj do zmiany (AI)”, przyjmij propozycję kryterium i zapisz. Potem „Przekaż do Jiry”.
4. W bibliotece otwórz R-H01 → **Wpływ zmiany → Komunikat o zmianie**: temat, „Było/Jest”, lista storek do przejrzenia i adresaci (właściciele). „Kopiuj komunikat”.
5. W storce przy „Scenariusze testowe (AI)” jest teraz „Pobierz .md”.

Zrzuty: `docs/zrzuty/oddanie/01–07`. Test e2e: `scenariusz-oddania.spec.ts`.

## Poprawka 0.19.1 — jeden przełącznik symulacji na projekt (ADR-34) — jak sprawdzić

1. Zaloguj się i otwórz projekt KRED: pod paskiem wyboru jest pomarańczowy pasek **„Tryb symulacji”**, a na liście projektów KRED ma dopisek „(symulacja)”.
2. W storce KRED otwórz „Pomoc AI”: obok licznika jest „symulacja”, a zapytania nie zmniejszają limitu Gemini.
3. Otwórz HIPO (Atlassian Cloud): paska nie ma, licznik pokazuje prawdziwy limit Gemini.
4. Administracja → integracje projektu → „Wróć do symulacji” / „Przełącz na Atlassian Cloud”: okno mówi, że razem z Jirą i Confluence zmienia się AI.

Zrzut: `docs/zrzuty/poprawki-0-19-1/01-znacznik-symulacji.png`. Test e2e: `poprawki-0-19-1.spec.ts`, backend: `test_tryb_projektu_ai.py`.

## Uwagi z przeglądu HIPO (2026-12-23) — jak sprawdzić

1. HIPO → „+ Dodaj user story”: pole „Klucz” ma `H-…` z pierwszym numerem po najwyższym zajętym.
2. W tej samej storce wybierz krok z otwartym pytaniem: klucz pytania i etykieta uwagi są przy lewej krawędzi.
3. Tablica procesu: nad chipami są tylko kafle prowadzące dalej; kliknięty chip „zatwierdzona” jest czytelny.
4. Integracje i Administracja → projekt: nagłówek bez pustego miejsca, pola i pola wyboru w stylu aplikacji.
5. Administracja: wycofaj proces, zmień zespół projektu — zmiana przechodzi; „Przywróć” wymaga lidera z nowego zespołu.

Uwaga o przewodniku (punkt 3 przeglądu) — osobny wątek i PR. Zrzuty: `docs/zrzuty/przeglad-hipo/`, e2e: `przeglad-hipo.spec.ts`, backend: `test_hipo_review.py`.

## Trwałe usuwanie przestrzeni, projektów i procesów (ADR-35) — jak sprawdzić

Prośba Jakuba z 2026-12-23. Sprawdzaj na próbnej przestrzeni, nie na HIPO — usunięcia nie da się cofnąć.

1. Jako administrator: **Administracja → Struktura → + Nowa przestrzeń** („Próba”), w niej projekt z zespołem i proces z krokiem. Jako analityk dodaj storkę.
2. Zaznacz proces → **„Usuń proces”**. Okno pokazuje liczbę storek i pytań. „Usuń trwale” jest nieaktywne, dopóki nie przepiszesz nazwy.
3. Zaznacz projekt → **„Usuń projekt”**, potem przestrzeń → **„Usuń przestrzeń”**.
4. Pod drzewem rozwiń **„Trwale usunięte”**: co, kto i kiedy.
5. Lider i analityk nie mają tych przycisków. W trakcie operacji AI albo wysyłki do Jiry usunięcie projektu jest zablokowane z wyjaśnieniem.

Zrzuty: `docs/zrzuty/trwale-usuwanie/`. Test e2e: `trwale-usuwanie.spec.ts`, backend: `test_trwale_usuwanie.py`.

## Przewodnik: instrukcja i pełna dokumentacja (2026-12-23) — jak sprawdzić

Uwaga Jakuba z przeglądu: „W przewodniku błąd już na samym starcie (w poradniku 15-minutowym Gracjan wskazany jako analityk)” oraz prośba, żeby przewodnik zawierał instrukcję dla osoby klikającej i całą szczegółową dokumentację. Przyczyna błędu: instrukcja opierała się na danych startowych, a na demo zespół HIPO ma inny skład.

1. Stopka → **Przewodnik**. Spis treści ma część I (instrukcja) i część II (dokumentacja).
2. **Część I:** dwanaście ćwiczeń z krokami i oczekiwanym efektem, wszystkie na prawdziwym projekcie HIPO (decyzja Jakuba 2026-12-26: „przejście po symulacji nie daje nawet widoku rzeczywistego działania aplikacji”). Krótka ścieżka (1–3, ok. 15 minut) to 2 zapytania do Gemini i jeden zapis do Jiry. Całość to 5–6 zapytań, jeden zapis do Jiry (ćwiczenie 3) i jeden do Confluence (ćwiczenie 9), oba z ostrzeżeniem. KRED jest tylko wspomniany jako miejsce do swobodnego klikania.
3. **Część II:** 22 ekrany z obrazami, statusy i przejścia, powiązania, tabela uprawnień, skille i droga zapytania AI, integracje, API, konfiguracja, 35 ADR.
4. Przy okazji: symulacja „Dostosuj do zmiany (AI)” czyta kwotę „60 000 zł” jako jedną wartość i podmienia ją w kryterium (wcześniej dopisywała „60, 000”). Dotyczy tylko projektów w symulacji.

Zrzuty: `docs/zrzuty/przewodnik/`. Testy e2e: `przewodnik.spec.ts`, `zzz-przewodnik-instrukcja.spec.ts` (przechodzi ćwiczenia).

**Próba na prawdziwych systemach (2026-12-26, Render, Claude na prośbę Jakuba).** Wszystkie 12 ćwiczeń przeszło na prawdziwym Gemini, Jirze i Confluence.

- Zużycie: 6 zapytań — 1 do modelu średniego (dostosowanie H-01, 53 s), 1 do dużego (ekstrakcja, 39 s), 4 do małego (scenariusze 2, bo aplikacja ponowiła próbę; szkic 1; treść reguły 1).
- Jakość: dostosowanie, scenariusze i ekstrakcja wierne źródłu. Szkic dostał nietrafiony tytuł („Przeglądanie…” zamiast „Przypomnienie…”), więc ćwiczenie 5 każe czytać propozycje i pokazuje „Popraw”.
- Poprawione w opisie: ekran wyboru osoby na starcie, „Przebieg ustaleń”, szukanie propozycji na stronie źródła zamiast wśród 25 kart, brak zmian z Jiry jako poprawny wynik, kafel „Po terminie”, własna wypowiedź w ćwiczeniu 7 (ten sam tekst jest odrzucany), sprzątanie storki w ćwiczeniu 5, H-01 już przekazana.
- Sprzątanie (decyzja Jakuba 2026-12-26: wyczyścić wszystkie efekty próby): R-H01, T-LTV i H-01 mają znów treść sprzed próby (jako wersja 3), H-01 jest zatwierdzona i odłączona od Jiry, a nowa ekstrakcja (1 zapytanie) przywróciła propozycję R-H01. Aplikacja nie usuwa trwale storek, pytań i źródeł, więc H-09 i H-10 są anulowane, dwa pytania „nieaktualne”, a źródło „Transkrypt 26.12.2026” wycofane. Wpisy w historii zostają. HIPO-19 i strona rejestru pytań w Confluence: usunięte przez Jakuba 2026-12-26.

## Poprawki z przeklikania 0.19.1, PR 1 — błędy (2026-12-26, ADR-36, ADR-37) — jak sprawdzić

Raport: „Przeklikanie aplikacji: błędy i usprawnienia” (23.12), zrzuty błędów w plikach projektu. Wpisy backlogu 146 i 147.

1. **Źródła → Wklej tekst** z numerem PESEL w pierwszym wierszu, bez tytułu: tytuł to „Notatka DD.MM.RRRR”. „Jak widzi model” i prompt maskują też tytuł.
2. **Równoległa edycja:** otwórz tę samą storkę w kreatorze w dwóch kartach, zapisz w pierwszej, potem w drugiej — druga dostaje komunikat o nowszej wersji, szkic zostaje, przycisk „Nadpisz nowszą wersję” pyta o potwierdzenie (ADR-37).
3. **Propozycje:** pytanie bez storki ma na karcie listę „Storka, do której dodać pytanie”; bez wyboru „Akceptuj” jest nieaktywne.
4. **Akceptacja zbiorcza:** wybierz krok na karcie, zaznacz ją i kliknij „Akceptuj zaznaczone” — storka trafia do wybranego kroku. Gdy jedna karta ma błąd, pozostałe się zapisują, a błędna zostaje zaznaczona z opisem.
5. **Zatwierdzona storka** (KRED, A-02): zmień kryteria i zapisz — status „do weryfikacji”, w historii wpis z powodem (ADR-36). Storka przekazana do realizacji zostaje w swoim statusie.
6. **Okno prywatne na Renderze:** zamiast „Konto jest nieaktywne” ekran „Wybierz użytkownika” z opisem ról.
7. **Zapis bez sieci:** błąd przy przycisku „Zapisz”, po polsku, z informacją, że szkic jest zachowany.
8. **Biblioteka w oknie 768 px:** nazwy widoczne, kolumna „Zakres” ukryta; aktywna zakładka menu przewija się do widoku.
9. Po akceptacji karty z końca skrzynki komunikat na dole ekranu z linkiem „otwórz”.
10. `#R-0` w treści storki: pierwszy jest R-01; lista otwiera się nad kursorem, gdy pod nim nie ma miejsca.
11. Kontrybutor nie widzi „+ Dodaj pytanie” na stronie Pytania.
12. **Historia → C-02:** wpisy znajdują się w całym dzienniku (szuka serwer); osoba, daty i nowy przełącznik „Tylko ten projekt” też działają po stronie serwera.
13. Poprzednia wersja storki pokazuje sformatowaną treść, nie znaczniki HTML.
14. Storka z odpowiedzi na pytanie („Jako {rola} chcę {cel}”) bez szablonu: „Gotowość” wskazuje nieuzupełnione pola w klamrach.
15. Dwie propozycje zmiany tej samej storki: po przyjęciu pierwszej druga przenosi swoje zmiany na nową wersję (zamiast „nieaktualna”).
16. Ta sama storka z transkryptu i z Jiry: karta ostrzega „Podobna propozycja czeka”.
17. Kreator: „Wróć bez zapisywania” pyta jak wyjście przez menu; szkic nowej storki jest osobny dla kroku i osoby.
18. Link do Pytań cudzego projektu: komunikat „Nie masz dostępu do tego projektu”, bez nazwy własnego projektu w nagłówku.
19. HIPO (prawdziwy Confluence): zakładka „Z Confluence” bez „(symulacja)”.

Drobne: kolumny w Użytkownikach, „Dziś” w Zużyciu AI liczy rodzaj operacji (osobna kolumna licznika modelu), „projekt” zamiast „nowa storka” przy operacjach bez storki, brak „Zamknij sprint” dla sprintu, który się nie zaczął (serwer też odmawia), komunikat po odświeżeniu nie wraca, tytuły kart Integracje i kreatora, odmiana liczebników, „Utworzono storkę/regułę” w historii, teksty o dostępie per projekt i liczbie spotkań.

Testy backendu: `test_przeklikanie_0_19.py`, `test_iteration8.py` (zbiorcze decyzje, przeniesienie zmiany). E2E: `przeklikanie-0-19.spec.ts`, zrzuty: `docs/zrzuty/przeklikanie-0-19/`.


## Poprawki z przeklikania 0.19.1, PR 2 — usprawnienia wygody (2026-12-26, ADR-38) — jak sprawdzić

1. **Do aktualizacji:** pod każdą storką wiersz z powodem, np. „R-03: 60 → 72 miesięcy.” — bez otwierania storki.
2. **Kreator → Pomoc AI:** wynik pojawia się tuż pod klikniętym przyciskiem (a w trakcie „Pracuję nad …”); szkic do „Zredaguj ze szkicu” też otwiera się pod swoim przyciskiem.
3. **Powiązania:** po ✕ komunikat „Usunięto powiązanie z …” z przyciskiem „Cofnij”.
4. **Pasek „Tryb symulacji”** zajmuje jeden wiersz; szczegóły po kliknięciu.
5. **Tablica procesu:** „Moje storki” i pole „Szukaj: klucz albo tytuł” (zapamiętane w adresie, jak filtr statusu).
6. **Skrzynka:** w filtrze „Typ” pozycja „Pytanie”; przycisk „Zwiń karty” zostawia same nagłówki, pojedynczą kartę rozwija „rozwiń”.
7. **„#R-01” w treści storki:** wybranie odwołania z podpowiedzi od razu dopisuje „Po zapisaniu powiążemy: stosuje regułę R-01” (z ✕).
8. **Historia zmian → Wersje:** „porównaj z bieżącą” (różnica słów) i „Przywróć tę wersję” (z potwierdzeniem; zapisuje nową wersję, zatwierdzona storka wraca do weryfikacji).
9. **Termin storki:** „gotowa za 2 dni”, „gotowa do 7 sty”.
10. **Terminy z polskimi świętami (ADR-38):** dni robocze pomijają święta ustawowe (np. 24–26.12, poniedziałek wielkanocny, Boże Ciało); `AWB_WORKDAY_CALENDAR=none` wraca do samych weekendów.
11. Historia domyślnie z bieżącego projektu — zrobione w PR 1 („Tylko ten projekt”).

Testy backendu: `test_usprawnienia_0_19.py`, `test_iteration12.py` (święta). E2E: `usprawnienia-0-19.spec.ts`, zrzuty: `docs/zrzuty/usprawnienia-0-19/`.

## Klucz z Jiry przy storkach (2026-12-26, ADR-39) — jak sprawdzić

Uwaga Jakuba: w Jirze klucz HIPO-, w AWB H- i numeru z Jiry nie widać.

1. Na tablicy HIPO po przekazaniu storki do Jiry obok „H-01” widać klucz zgłoszenia z odnośnikiem (bez przekazania nic się nie zmienia).
2. W wyszukiwarce na tablicy wpisz klucz z Jiry — zostaje ta storka.
3. Storki pobrane z Jiry (klucz HIPO-…) mają klucz tylko raz.

Testy: `test_klucz_z_jiry.py`, `zz-klucz-z-jiry.spec.ts`; zrzuty: `docs/zrzuty/klucz-z-jiry/`.

## Uwagi z testów przed oddaniem (2026-12-27) — jak sprawdzić

1. **Przekazanie do Jiry nie odświeżało widoku** (klucz HIPO-20 widać było dopiero po przeładowaniu). Kolejkę wysyłki śledził tylko panel storki i ekran Integracje; po zamknięciu panelu nikt jej nie odpytywał. Teraz pilnuje jej układ strony, także między próbami ponowienia. Sprawdzenie: przekaż zatwierdzoną storkę do Jiry, od razu zamknij panel — po kilku sekundach klucz z Jiry pojawi się na tablicy sam.

Test: `zz-klucz-z-jiry.spec.ts` (drugi scenariusz; bez poprawki nie przechodzi).

2. **AI Coach w wersji pośredniej** (pytanie Jakuba „dlaczego AI Coach w backlogu?”, decyzja 2026-12-27, ADR-40; uwaga 36). Jako lider zespołu otwórz Projekt → **Zużycie AI**: pod licznikami dnia jest sekcja **AI Coach** z poradami liczonymi skryptem (etykiety „do poprawy”, „warto wiedzieć”, „działa dobrze”) — bez zapytań do modelu. Zmiana okresu (7/30/90 dni, od początku) zmienia porady. **Podsumuj z AI** wysyła jedno zapytanie do mniejszego modelu (na HIPO: Gemini, mniejszy model, nie duży z limitem 20) i pokazuje 2–4 zdania oraz najwyżej 3 kroki z kodem porady. Ponowne kliknięcie przy tych samych poradach bierze wynik z pamięci; gdy porady się zmienią, przy podsumowaniu widać „porady zmieniły się od tego podsumowania”. Analityk sekcji nie widzi (jak całego panelu).

Testy: `test_ai_coach.py`, `zz-ai-coach.spec.ts`; zrzut: `docs/zrzuty/ai-coach/01-ai-coach.png`.
