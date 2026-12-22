/** Treść dokumentacji (/przewodnik). Stan wg iteracji 18 (0.19.1); zmieniaj razem z funkcją, której dotyczy. Źródła: docs/analyst-workbench.md i docs/dev/. */

export const SECTIONS = [
  { id: "streszczenie", title: "0. Streszczenie" },
  { id: "cel", title: "1. Cel i problem" },
  { id: "koncepcja", title: "2. Koncepcja" },
  { id: "moduly", title: "3. Moduły" },
  { id: "role", title: "4. Role i uprawnienia" },
  { id: "architektura", title: "5. Architektura" },
  { id: "dane", title: "6. Model danych" },
  { id: "ai", title: "7. AI i bezpieczeństwo" },
  { id: "adr", title: "8. Decyzje (ADR)" },
  { id: "jakosc", title: "9. Jakość i testy" },
  { id: "iteracje", title: "10. Iteracje i plan" },
  { id: "slownik", title: "11. Słownik" },
];

/** Streszczenie dla osoby oceniającej projekt (iteracja 18): co to jest, co działa, jak sprawdzić w 15 minut. */
export const SUMMARY = {
  what: "Analyst Workbench (AWB) to aplikacja webowa dla analityka biznesowo-systemowego. Wymagania są w niej żywym modelem: storki, reguły, pojęcia i pytania są węzłami grafu przypiętymi do kroków procesu, a zmiana jednego elementu automatycznie oznacza do aktualizacji wszystko, co od niego zależy. AI pomaga tam, gdzie potrzebny jest język — wyciąga ustalenia z transkryptów, ocenia i uzupełnia storki, proponuje pytania i scenariusze testowe — ale nigdy nie zapisuje niczego bez decyzji człowieka.",
  highlights: [
    ["Żywy model wymagań", "Wersje treści, skierowane powiązania, „Do aktualizacji” i analiza wpływu liczone skryptem (ADR-15) — bez AI."],
    ["Od warsztatu do storki", "Transkrypt (Teams, plik, wklejony tekst) → maskowanie danych osobowych → ekstrakcja → skrzynka propozycji z cytatami → decyzja analityka."],
    ["Pomoc AI w storce", "Ocena, kryteria, redakcja ze szkicu, pytania do biznesu, obszary do potwierdzenia z Compliance, scenariusze testowe, dostosowanie do zmiany — propozycje do szkicu."],
    ["Kontrola AI", "Bramka skryptowa, pamięć wyników, dzienny limit, model dobrany do zadania, panel „Zużycie AI”; dostawca wymienny (symulacja, Gemini, Anthropic)."],
    ["Jira i Confluence", "Ta sama skrzynka i kolejka wysyłki na symulacji i na prawdziwym Atlassian Cloud. Jeden przełącznik na projekt (ADR-34): projekt w symulacji ma też AI w symulacji i pasek „Tryb symulacji”; Teams zawsze w symulacji."],
    ["Praca zespołu", "Role per projekt, lider zespołu i lider procesu, administrator bez dostępu do treści, sprinty, terminy gotowości i pulpit lidera."],
  ] as [string, string][],
  numbers: [
    ["18", "iteracji (każda: backend + ekran + testy, osobny PR)"],
    ["34", "decyzje architektoniczne (ADR)"],
    ["9", "skilli operacji AI w repozytorium"],
    ["≈300", "testów backendu na prawdziwym PostgreSQL"],
    ["≈110", "scenariuszy e2e w przeglądarce, z nich zrzuty ekranu"],
  ] as [string, string][],
  demo: [
    "Zaloguj się jako Gracjan Dubowski (analityk HIPO). Proces „Wnioskowanie o kredyt hipoteczny” ma 7 kroków i storki H-01…H-07.",
    "Źródła i propozycje → Dodaj źródło → plik transkryptu warsztatu „HIPO: nieruchomość, wycena i LTV” (19 fragmentów z mówcami) → „Wyodrębnij propozycje”: prawdziwy model (Gemini) zwraca propozycje z cytatami.",
    "Skrzynka: przyjmij nową storkę wyceny (krok S4), pytanie, zmianę reguły R-H01 (80% / 90%), pojęcie „Operat szacunkowy”. Storka H-01 trafia do „Do aktualizacji”.",
    "H-01 → „Dostosuj do zmiany (AI)” → przyjmij poprawkę kryterium → Zapisz (nowa wersja „z pomocą AI”) → „Przekaż do Jiry”.",
    "Biblioteka → R-H01 → Wpływ zmiany → „Komunikat o zmianie”. Historia pokazuje każdy krok z rozróżnieniem człowiek / AI.",
    "Jako Mateusz Nowak (lider zespołu): Pulpit, Zespół → Sprinty, Zużycie AI. Jako administrator: Ustawienia → Struktura, Zespoły, Użytkownicy.",
  ],
  outOfScope: "Poza zakresem oddania (backlog „po oddaniu”): tryb MCP, kontrola spójności całego procesu przez AI, eksport i diagramy, AI Coach, logowanie SSO i wdrożenie on-prem. Demo idzie na projekcie HIPO na prawdziwych systemach: Gemini z darmowego planu (dzienny limit zapytań, więc pokaz ma budżet zapytań), Jira i Confluence w Atlassian Cloud. Projekt KRED zostaje w całości symulacją (pasek „Tryb symulacji”, ADR-34) — można na nim klikać bez zużycia limitu.",
};

export const PROBLEMS: [string, string, string][] = [
  ["P1", "Luki w pytaniach do biznesu", "Brakujące scenariusze wyjątków i aspekty regulacyjne wychodzą na jaw dopiero w developmencie lub testach — rework i opóźnienia."],
  ["P2", "Dezaktualizacja storek", "Reguły i procesy się zmieniają, storki nie — zespół implementuje i testuje według nieaktualnej specyfikacji."],
  ["P3", "Zła kolejność realizacji", "Storki planowane bez uwzględnienia procesu i zależności — blokady w sprincie, obejścia, dług techniczny."],
  ["P4", "Obszar rozbity między analitków", "Ten sam obszar (np. limity, zgody) opisany różnym językiem — duplikaty i sprzeczne reguły wychodzące na integracji."],
  ["P5", "Ręczne przepisywanie ustaleń", "Warsztaty i spotkania trzeba ręcznie zamieniać na storki — czasochłonne, tracone są informacje."],
  ["P6", "Nieprzejrzyste użycie AI", "Analitycy używają AI ad hoc — bez wiedzy o kosztach, skuteczności i bez wspólnego kontekstu projektu."],
];

export const KPIS: [string, string, string][] = [
  ["Czas od warsztatu do backlogu", "Mediana czasu od zasilenia materiału do zatwierdzonych storek", "−50%"],
  ["Mniej luk w wymaganiach", "Pytania wykryte przed sprintem vs w trakcie", "≥ 3:1"],
  ["Aktualne wymagania", "% storek „do przeglądu” dłużej niż 5 dni roboczych", "< 5%"],
  ["Poprawna kolejność", "Storki w sprincie z niezrealizowanymi zależnościami", "→ 0"],
  ["Kontrolowane użycie AI", "Koszt AI na zatwierdzony artefakt; akceptacja propozycji AI", "akceptacja ≥ 70%"],
];

export const PRINCIPLES: [string, string][] = [
  ["AI proponuje, człowiek zatwierdza", "Żaden wynik AI nie trafia do modelu bez akceptacji analityka (skrzynka propozycji)."],
  ["Pochodzenie każdej informacji", "Artefakt wskazuje fragment źródła, z którego powstał — „skąd to wiemy?”."],
  ["Model jest źródłem prawdy", "Diagramy, eksporty i raporty są widokami modelu, więc zawsze aktualne."],
  ["Najpierw skrypt, potem model", "Wszystko, co da się policzyć regułą (aktualność, analiza wpływu, gotowość storki), liczy deterministyczny kod; model tylko tam, gdzie potrzebny jest język lub ocena."],
  ["Domena jako konfiguracja", "Specyfika branżowa (bankowość) to wymienne pakiety wiedzy i dane przykładowe, nie kod aplikacji."],
  ["Operacje AI jako skille", "Procedura każdej operacji analitycznej jest zapisana jako przenośny skill, działający w aplikacji i poza nią."],
];

export interface Module {
  id: string;
  name: string;
  text: string;
  more?: string;
  img?: string;
  state: string;
}

/** Stan modułów M0–M10 z dokumentu głównego (sekcja 4) — co faktycznie działa w aplikacji. */
export const MODULE_STATE: [string, string, string, string][] = [
  ["M0", "Projekty i procesy", "działa", "Przestrzenie, projekty, procesy z krokami, zespoły, role, administrator."],
  ["M1", "Zasilanie", "działa (część w symulacji)", "Pliki TXT, MD, VTT, SRT i wklejony tekst; Jira i Confluence w symulacji albo — po przełączeniu projektu przez administratora — na Atlassian Cloud (iteracja 15), Teams w symulacji; DOCX, PDF, BPMN, CSV — po oddaniu."],
  ["M2", "Discovery", "działa", "Pytania do biznesu, propozycje pytań z transkryptów i „Zaproponuj pytania (AI)” do storki: luki oraz obszary do potwierdzenia z Compliance i Prawnym (iteracja 17)."],
  ["M3", "Quality", "działa", "Ocena storki (skrypt + AI), podpowiedzi na żywo, bramka gotowości, szablony wymuszane; scenariusze testowe z kryteriów (iteracja 17); ocena skilli skryptem na przykładach."],
  ["M4", "Consistency", "działa częściowo", "Kandydaci do biblioteki ze skryptu i „Zaproponuj treść (AI)” reguły z kandydata (iteracja 17); pełna kontrola spójności procesu — przykład skilla i ocena skryptem."],
  ["M5", "Proces i zależności", "działa", "Graf i mapa powiązań, kolejność realizacji, sprinty i pulpit lidera, podpowiedź kroku dla zgłoszeń z Jiry (iteracja 17)."],
  ["M6", "Aktualność", "działa", "Podejrzane powiązania, „Do aktualizacji” z „Dostosuj do zmiany (AI)”, analiza wpływu zmiany i „Komunikat o zmianie” dla zespołu (iteracja 18)."],
  ["M7", "Diagramy i eksport", "poza zakresem", "Mermaid, Markdown i CSV są w prototypie; w aplikacji jest mapa powiązań i raport scenariuszy testowych do pobrania (.md), eksport — po oddaniu."],
  ["M8", "Historia", "działa", "Oś zdarzeń z filtrem człowiek/AI, wersje i historia zmian storki."],
  ["M9", "Dashboard zużycia AI", "działa", "Tokeny, koszt, akceptacja propozycji, limity i routing modeli."],
  ["M10", "AI Coach", "poza zakresem", "Backlog „po oddaniu”."],
];

export const MODULES: Module[] = [
  { id: "tablica", name: "Proces (tablica)", state: "działa", img: "tablica", text: "Storki ułożone wg kroków procesu, sprintów lub osi czasu, ze statusem, właścicielem i sygnałami jakości. Przepływ statusów storki ma kontrolę Definition of Ready — zatwierdzenie jest zablokowane, dopóki storka nie spełnia warunków, a przekazanie do weryfikacji wymaga zgodności z szablonem (ADR-23). „Dodaj user story” i „Edytuj” prowadzą do kreatora." },
  { id: "kreator", name: "Kreator storki", state: "działa", img: "kreator", text: "Osobna strona do tworzenia i edycji storki: duży edytor treści i kryteriów akceptacji, wybór szablonu, kroku i właściciela. Szkic zapisuje się w przeglądarce, więc odświeżenie strony nie gubi pracy. Wpisanie „#” wstawia odwołanie do reguły, pojęcia lub storki. Z odpowiedzi na pytanie do biznesu można utworzyć storkę albo dopisać kryterium." },
  { id: "szablony", name: "Szablony storek", state: "działa", img: "szablony", text: "Szablony przestrzeni (np. formularz, integracja, raport): szkielet treści z polami do uzupełnienia, wymagane sekcje (wybierane spośród nagłówków szkieletu), minimalna liczba kryteriów, scenariusz negatywny, minimalna długość treści. Zarządza nimi lider zespołu; formularz szablonu pokazuje na żywo, co sprawdzi panel „Gotowość”. Storki z brakami nie da się przekazać do weryfikacji ani zatwierdzić." },
  { id: "podpowiedzi", name: "Podpowiedzi i gotowość storki", state: "działa (bez AI)", img: "podpowiedzi", text: "Panel obok edytora liczony skryptem na bieżąco: lista gotowości (ta sama, która blokuje przepływ), słowa niejednoznaczne, brak scenariusza negatywnego, „ten warunek wygląda jak R-01 — powiąż” z ostrzeżeniem o różnych wartościach, pojęcia ze słownika, podobne storki i otwarte pytania z kroku." },
  { id: "pomoc-ai", name: "Pomoc AI w kreatorze", state: "działa (Gemini na HIPO, symulacja na KRED)", img: "pomoc-ai", text: "Panel w kreatorze storki z trzema akcjami, każda to świadome kliknięcie i najwyżej jedno zapytanie do modelu. „Oceń storkę (AI)”: ocenę 0–100 liczy skrypt z kodów Q (skrypt sprawdza Q01, Q02, Q03, Q05, Q06 i Q10, model tylko Q04, Q07, Q08, Q09, Q11 i Q12), więc A-01 zawsze dostaje 62 jak w przykładowym wyniku skilla.", more: "„Uzupełnij kryteria”: brakujące scenariusze negatywne i brzegowe, każde ze statusem ustalenia (potwierdzone, założenie, otwarte) i odwołaniem do reguły; kryterium bez źródła jest tylko założeniem, nawet jeśli brzmi wiarygodnie, a pewność modelu pokazana jest osobno. „Zredaguj ze szkicu”: notatka lub wklejony mail zamienia się w storkę według szablonu, a to, o czym szkic milczy, zostaje jako {do uzupełnienia}. Wyniki to propozycje „było → jest”: analityk przyjmuje, poprawia lub odrzuca każdą z osobna, a przyjęcie zmienia tylko szkic w przeglądarce. Nowa wersja powstaje dopiero przy „Zapisz”, z opisem np. „zmiana z pomocą AI (2 z 3 propozycji przyjęte)” i odnośnikiem do operacji AI. „Jak widzi model” pokazuje zamaskowane wejście bez zapytania. Nad przyciskami widać licznik „AI dziś: x z y zapytań”. Akcje wymagają roli analityka." },
  { id: "zuzycie-ai", name: "Zużycie AI i routing modeli", state: "działa (Gemini na HIPO, symulacja na KRED)", img: "zuzycie-ai", text: "Każda operacja AI trafia do modelu dobranego do rodzaju zadania: ekstrakcja — duży, ocena storki i kryteria — średni, szkic — mały (konfiguracja, ADR-26). Przy przyciskach Pomocy AI widać model i poziom, a limit liczy się osobno dla każdego modelu — wyczerpanie jednego blokuje tylko jego akcje.", more: "Po limicie interfejs proponuje „Użyj zapasowego dostawcy (…)” z oknem zgody, bo dane trafią do innej firmy; nic nie przełącza się po cichu. Zakładka „Zużycie AI” lidera zespołu: zapytania per model, routing, okres 7/30/90 dni lub od początku projektu, akceptacja propozycji osobno ze źródeł i z edytora, koszt faktyczny i szacunek „gdyby był płatny”, próby bez odpowiedzi (503, brak odpowiedzi, restart) z szacunkiem tokenów wejścia, 10 najdroższych operacji. Administrator widzi liczby bez tytułów i kluczy." },
  { id: "planowanie", name: "Sprinty i pulpit lidera", state: "działa", img: "planowanie", text: "Sprinty projektu z datami i celem (zakładka „Sprinty” w Zespole): lider zespołu dodaje sprint albo kilka kolejnych naraz, a aplikacja pilnuje, żeby się nie nakładały. Storka dostaje sprint i termin gotowości — domyślnie początek sprintu minus bufor w dniach roboczych, chyba że analityk wpisze termin ręcznie (ma pierwszeństwo, ADR-27).", more: "Zmiana sprintu lub terminu nie tworzy nowej wersji, ale trafia do historii. Stan sprintu liczy kod: planowany, trwa, do zamknięcia (minął koniec, wszystkie storki gotowe), przeterminowany (minął koniec, a są niegotowe storki), zamknięty. Zamyka lider zespołu i dla każdej niegotowej storki decyduje: do następnego sprintu albo bez sprintu. Pulpit lidera pokazuje kafle KPI z listami: sprinty wymagające uwagi, storki po terminie i z bliskim terminem (z powodem ryzyka), pytania blokujące, następny sprint, dotrzymane terminy, obciążenie analityków (z limitem pracy w toku) i obciążenie per sprint, luki, czekające na weryfikację, przeniesione z poprzedniego sprintu, zależności w złej kolejności i storki długo „Do aktualizacji”. Lider procesu widzi pulpit swojego procesu (ADR-28), analityk — „Moje terminy”." },
  { id: "biblioteka", name: "Biblioteka", state: "działa", img: "biblioteka", text: "Reguły, pojęcia i inne elementy współdzielone przez storki, w kategoriach. Skrypt wskazuje kandydatów do biblioteki (powtarzające się fragmenty kryteriów w kilku storkach) i brakujące powiązania; „Zaproponuj treść (AI)” przy kandydacie pisze treść reguły, a „Utwórz regułę z tej treści” otwiera formularz (iteracja 17). Zakres elementu (proces, projekt, cała przestrzeń) zmienia lider zespołu („Zmień zakres…”)." },
  { id: "mapa", name: "Mapa powiązań", state: "działa", img: "mapa", text: "Graf zależności w storce i w projekcie. Relacja jest skierowana: źródło zależy od celu. Służy do analizy wpływu zmiany." },
  { id: "aktualnosc", name: "Do aktualizacji", state: "działa", img: "aktualnosc", text: "Gdy zmienia się treść celu relacji, relacja staje się podejrzana, a storka-źródło trafia na listę „Do aktualizacji”, z widokiem „było → jest”. Człowiek potwierdza aktualność albo poprawia storkę. Baner w storce ma przycisk „Dostosuj do zmiany (AI)”: model porównuje zmianę z treścią i kryteriami storki i proponuje poprawki do szkicu albo werdykt „bez zmian” (iteracja 17)." },
  { id: "pytania", name: "Pytania do biznesu", state: "działa", img: "pytania", text: "Pytania przy storce: adresaci ze słownika, statusy, wątek odpowiedzi, widok zbiorczy. Otwarte pytania blokują gotowość storki." },
  { id: "zrodla", name: "Źródła", state: "działa (Gemini na HIPO, symulacja na KRED)", img: "zrodla", text: "Transkrypty spotkań (VTT, SRT, TXT, MD) jako źródła: fragmenty z mówcą i czasem, wykrywanie duplikatów, maskowanie danych osobowych przed modelem z podglądem „Jak widzi model”. Przed importem (plik i wklejony tekst) aplikacja pokazuje podgląd: rozpoznany format, mówców, osoby do zamaskowania i ostrzeżenia — import jest możliwy mimo ostrzeżeń.", more: "Rozpoznaje też transkrypty z Worda w Markdown („[10:00:04] Imię Nazwisko (rola): tekst”, czat, notatki), a osoby, których skrypt nie wykrył, analityk dopisuje do maskowania ręcznie (ADR-22). Po ekstrakcji strona źródła pokazuje „Przebieg ustaleń” (temat, stanowisko, status, cytat — także decyzje zmieniane w trakcie spotkania) oraz, dla transkryptów z zestawu testowego („Zestaw testowy: …” przy imporcie), wynik „Oceny na zestawie testowym”: trafne decyzje, zachowane ograniczenia, wymyślone wymagania, duplikaty (ADR-24). Skrypt wskazuje też „Możliwe pominięte sprawy otwarte” (wypowiedzi typu „zapisuję jako otwarte”, do których nie odnosi się żadna propozycja), a propozycja nowego elementu, przy której rozmowa mówi o istniejącym wymaganiu, ma ostrzeżenie „sprawdź, czy nie zaktualizować istniejącego”." },
  { id: "propozycje", name: "Propozycje", state: "działa (Gemini na HIPO, symulacja na KRED)", img: "propozycje", text: "Skrzynka propozycji z ekstrakcji: nowe elementy, możliwe aktualizacje (z różnicami) i pytania do biznesu. Akceptacja, poprawa lub odrzucenie z powodem; decyzje zbiorcze.", more: "Akceptacja tworzy storkę lub nową wersję zwykłym modelem, więc aktualność liczy się jak zawsze. Każda propozycja ma status ustalenia (potwierdzone, propozycja, założenie, otwarte) osobno od „pewności odczytu” modelu; kryteria akceptacji mają cytat ze źródła, a aktualizacja storki pokazuje tylko „Zmiany z tej rozmowy” (zmienione, dodane, usuwane z cytatem) i zwija niezmienioną treść. Wartość „do potwierdzenia” nie staje się regułą — trafia jako pytanie „Czy potwierdzić: …?” (ADR-24)." },
  { id: "pochodzenie", name: "Pochodzenie w storce", state: "działa", img: "pochodzenie", text: "W panelu storki: źródło, cytaty, kto i kiedy zdecydował. W historii znacznik zmian zrobionych z propozycji AI." },
  { id: "integracje", name: "Integracje", state: "symulacja albo Atlassian Cloud", img: "integracje", text: "Zmiany z systemów trafiają do skrzynki propozycji, a nie prosto do modelu: „Pobierz nowe zgłoszenia” (wybór typów zgłoszeń; zgłoszenia usunięte w Jirze wycofują czekające propozycje) i „Sprawdź zmiany” tworzą propozycje z chipem systemu i różnicami AWB ↔ system; konflikt rozstrzygasz przyciskami „Przyjmij wersję z Jiry/Confluence”, „Zostaw wersję AWB i wyślij”, „Popraw i akceptuj” albo „Odrzuć”. Wysyłka do Jiry i Confluence idzie przez kolejkę z ponawianiem (w kolejce, ponawianie, wysłane, błąd — „Ponów teraz”). „Opublikuj w Confluence…” pozwala wybrać, co (rejestr pytań, specyfikacja procesu, zestawienie storek lub elementów biblioteki) i gdzie (przestrzeń i strona nadrzędna); ustawienia integracji projektu (typy zgłoszeń, słownik etykieta → krok, domyślne miejsce publikacji) edytuje administrator systemu w Administracji (lider zespołu widzi podsumowanie i może sprawdzić połączenie). Strona Confluence może być źródłem (zakładka „Z Confluence (symulacja)”); w Teams — transkrypty spotkań udostępniane przez system. Zgłoszenie lub strona usunięte w systemie trafiają do skrzynki jako propozycja „usunięte w Jirze/Confluence” z decyzją: anuluj storkę i odłącz, tylko odłącz albo utwórz ponownie — AWB nie kasuje storek, historia zostaje (0.17.1). Ta sama skrzynka działa na symulacji i na prawdziwej Jirze i Confluence Cloud (ADR-31): tryb wybiera się per projekt — administrator systemu przełącza projekt w Ustawieniach, gdy serwer ma tryb „live” i dane połączenia (token tylko w ustawieniach serwera, nie w bazie); „Sprawdź połączenie” (administrator i lider zespołu) pokazuje po polsku, czy konto, projekt Jiry i przestrzeń Confluence działają; projekt na Atlassian Cloud ma znaczniki „Jira Cloud” / „Confluence Cloud” zamiast przycisków symulacji, a przełączenie jest możliwe tylko w projekcie bez powiązań i otwartych zadań. Opis zgłoszenia idzie do Jiry w formacie ADF, kryteria akceptacji jako sekcja opisu; status, sprint i osoba w Jirze zostają tylko do odczytu (ADR-13). Teams zawsze w symulacji. Demo KRED zostaje na symulacji, obok można pokazać krok „ta sama skrzynka, prawdziwa Jira” na osobnym projekcie. Lista powiązań pokazuje domyślnie to, co jest „Do podjęcia”; zsynchronizowane są osobno, z historią synchronizacji (kto, kiedy i jaki zakres różnic przeniesiono)." },
  { id: "operacje-ai", name: "Operacje AI w pracy analityka", state: "działa (Gemini na HIPO, symulacja na KRED)", img: "operacje-ai", text: "Iteracja 17 (ADR-33): kolejne akcje w panelu „Pomoc AI” — „Zaproponuj pytania (AI)” (luki w storce, adresaci ze słownika), „Obszary do potwierdzenia (AI)” (Compliance, Prawny, Bezpieczeństwo — bez przesądzania treści przepisów), „Scenariusze testowe (AI)” (Zakładając / Gdy / Wtedy z odwołaniem do kryterium, raport bez nowej wersji, „Kopiuj raport” i „Pobierz .md”). Wynik zawsze trafia do istniejącego miejsca decyzji: pytania do zakładki pytań po „Dodaj do pytań”, poprawki do szkicu.", more: "Każda akcja ma bramkę skryptową (np. scenariusze bez kryteriów — odmowa bez zapytania), pamięć wyników i model dobrany do zadania (mały, średni). W skrzynce propozycji zgłoszenia z Jiry bez kroku dostają „Zaproponuj kroki”: najpierw skrypt dopasowuje słowa do kroków, a dla reszty idzie jedno zapytanie do modelu dla całej paczki. Jakość skilli sprawdza skrypt (`python -m app.ai.evaluate_skills`) na wynikach wzorcowych, bez modelu." },
  { id: "komunikat", name: "Komunikat o zmianie", state: "działa (bez AI)", img: "komunikat", text: "Iteracja 18: w zakładce „Wpływ zmiany” elementu przycisk „Komunikat o zmianie” składa gotowy tekst dla zespołu — temat, co było i co jest, opis zmiany, lista storek do przejrzenia (najpierw „Do aktualizacji”) i ich właściciele jako adresaci. Liczy go skrypt z wersji i grafu powiązań; „Kopiuj komunikat” — wysyłkę robi analityk swoim kanałem. Elementy z projektów, do których czytający nie ma dostępu, są tylko policzone." },
  { id: "zespol", name: "Zespół", state: "działa", img: "zespol", text: "Skład zespołu projektu, role i liderzy procesów. Zespół zakłada administrator, skład ustala jego lider. Obok: „Sprinty” projektu i „Szablony storek” przestrzeni." },
  { id: "admin", name: "Administracja", state: "działa", img: "admin", text: "Drzewo Przestrzeń → Projekt → Proces z liderem procesu i krokami. Administrator zarządza strukturą, ale nie widzi treści wymagań. Zakładka „Użytkownicy”: konta zakłada tylko administrator (dodanie, dezaktywacja, usunięcie bez śladów), „Zespoły”: zespoły i ich liderzy; ustawienia integracji i tryb Atlassian projektu." },
  { id: "historia", name: "Historia", state: "działa", img: "historia", text: "Dziennik wszystkich zmian stanu (kto, co, kiedy) z podsumowaniem po polsku; zmiany treści pokazują „było → jest”. Dziennik jest tylko do dopisywania — blokuje to wyzwalacz w bazie." },
];

export const ROLES: [string, string, string][] = [
  ["Czytelnik", "Przegląda procesy, storki, bibliotekę, pytania i historię.", "Nie zmienia treści."],
  ["Kontrybutor", "Dodaje notatki i wpisy w wątkach pytań.", "Nie edytuje storek ani statusów."],
  ["Analityk", "Tworzy i edytuje storki w kreatorze (z szablonem) i bibliotekę, zmienia statusy, zadaje pytania, obsługuje „Do aktualizacji”, przypisuje storce sprint i termin gotowości; na pulpicie widzi „Moje terminy”.", "Nie zmienia składu zespołu."],
  ["Lider zespołu", "Wszystko co analityk, plus skład zespołu (osoby z listy kont), role jego członków, zakres elementów biblioteki (proces → projekt → przestrzeń), szablony storek przestrzeni, sprinty projektu (w tym zamknięcie sprintu) i pełny pulpit lidera.", "Nie zakłada przestrzeni, projektów ani zespołów."],
  ["Lider procesu", "Członek zespołu projektu prowadzący proces; zmienia kroki tylko swojego procesu i widzi propozycje do biblioteki ze storek tego procesu, a pulpit lidera tylko dla storek swojego procesu. Dopóki prowadzi proces, nie można go usunąć z zespołu ani obniżyć mu roli poniżej analityka.", "Nie jest osobnym kontem ani rolą w zespole — to analityk (lub lider zespołu) przypisany do procesu; wskazanie nie daje uprawnień lidera zespołu (ADR-28)."],
  ["Administrator systemu", "Zakłada konta użytkowników (panel „Użytkownicy”: dodanie, dezaktywacja, usunięcie konta bez śladów), przestrzenie, projekty, procesy i zespoły, wskazuje liderów.", "Celowo nie ma dostępu do treści wymagań."],
];

export const DATA_GROUPS: [string, string][] = [
  ["Struktura", "workspaces → projects → processes → process_steps; użytkownicy, teams, team_members, memberships (pochodne od zespołów projektów)."],
  ["Treść", "artifacts (stan bieżący węzła) i artifact_versions (treść w wersjach), artifact_notes, files (grafiki w bazie)."],
  ["Graf", "relations (source → target, typ, status ok/suspect, wersja celu w chwili powiązania)."],
  ["Pytania", "story_questions i question_entries (wątek)."],
  ["Szablony", "story_templates (szablony storek przestrzeni); storka wskazuje szablon w attributes.template_id swojej wersji."],
  ["Źródła i AI", "sources, source_fragments, ai_operations (rejestr i kolejka zadań), proposals; artifact_versions.proposal_id wskazuje pochodzenie wersji. Status ustalenia, cytaty przy kryteriach, przebieg ustaleń i ocena są zapisane w polach JSON (payload propozycji, result_summary operacji) — bez nowych tabel."],
  ["Integracje", "external_links, integration_outbox (kolejka wysyłki), ustawienia integracji projektu, mock_external_records, mock_system_state (symulacja); tryb integracji i klucz projektu w Jirze w ustawieniach projektu (bez nowej tabeli)."],
  ["Audyt", "audit_events — tylko do dopisywania (wyzwalacz blokuje UPDATE/DELETE)."],
];

export const INVARIANTS: string[] = [
  "Treść żyje w wersjach: zmiana tytułu, treści lub atrybutów tworzy nową wersję i propaguje aktualność. Zmiana statusu, kroku, właściciela, kategorii — nie.",
  "Relacja jest skierowana: źródło zależy od celu. Zmiana celu oznacza relację jako podejrzaną, a źródło trafia do „Do aktualizacji”.",
  "Każda zmiana stanu zostawia wpis w dzienniku audytu z podsumowaniem po polsku.",
  "Statusy i przejścia są zdefiniowane w jednym miejscu; zatwierdzenie storki wymaga Definition of Ready, a przekazanie do weryfikacji i zatwierdzenie — zgodności z szablonem (ADR-23).",
  "Jedna transakcja na żądanie: serwisy robią flush, commit wykonuje warstwa sesji.",
];

export const SECURITY: [string, string][] = [
  ["Dane osobowe przed modelem", "Imiona i nazwiska, PESEL, telefon, e-mail, numer rachunku i dowodu są maskowane, zanim tekst trafi do dostawcy AI. Mapa zamian żyje tylko w pamięci operacji; analityk widzi dokładnie to, co zobaczy model. Osoby pominięte przez skrypt (np. odmienione imiona) można dopisać ręcznie przed ekstrakcją (ADR-22)."],
  ["Oszczędzanie zapytań (ADR-25)", "Darmowy plan ma niski dzienny limit, więc zapytanie to zawsze świadomy wybór. Najpierw bramka skryptowa: pusta storka dostaje odmowę, a ocena storki bez kryteriów kończy się wynikiem skryptu bez modelu. Pamięć wyników: ta sama treść, akcja i wersja skilla zwracają zapisany wynik bez zapytania, a „Uruchom ponownie” robi nowe. Dzienny limit zapytań liczy aplikacja (wszystkie zapytania do dostawcy, także ponowienia i model zapasowy, od 9:00 czasu polskiego), a po jego wyczerpaniu przyciski są wyłączone z komunikatem po polsku. Na darmowym planie najwyżej jedno ponowienie."],
  ["Człowiek w pętli", "AI nie zapisuje do modelu. Wszystko przechodzi przez skrzynkę propozycji z wymaganym cytatem; skrypt odrzuca propozycje bez prawdziwego cytatu, duplikaty i odwołania do nieistniejących elementów, a także kryteria akceptacji bez cytatu; niepotwierdzona reguła lub decyzja nie zostaje regułą, tylko pytaniem do biznesu (ADR-24)."],
  ["Kontrola kosztu", "Szacunek tokenów i kosztu przed uruchomieniem, potwierdzenie powyżej progu, koszt liczy kod z cennika, nie model."],
  ["Wymienny dostawca", "Interfejs AiProvider z adapterami: symulacja (domyślna, bez klucza), Anthropic API i adapter zgodny z OpenAI (np. darmowy plan Google Gemini — tylko dane fikcyjne). Demo i CI nie zależą od zewnętrznej usługi."],
  ["Połączenie z Atlassian (ADR-31)", "Adres witryny, e-mail i token API są tylko w zmiennych środowiska serwera — nie w bazie, repozytorium, logach ani komunikatach. Adres musi należeć do atlassian.net, token ma osobne konto demo, a tryb integracji projektu zmienia wyłącznie administrator systemu. Zakres treści wysyłanej do zewnętrznych systemów to obszar do potwierdzenia z Compliance i Prawnym."],
  ["Uprawnienia", "Role w przestrzeni, osobna rola administratora, kontrola wyłącznie przez wspólne funkcje: brak członkostwa → 404, zbyt niska rola → 403."],
  ["Audyt", "Niezmienny dziennik zmian stanu, blokowany wyzwalaczem bazy."],
  ["Treść HTML", "Oczyszczana na serwerze do bezpiecznego podzbioru (ochrona przed wstrzyknięciem kodu); grafiki w bazie pod nieodgadywalnym adresem."],
  ["Ograniczenia obecnego stanu", "Logowanie w trybie deweloperskim (użytkownik z nagłówka) i hasło HTTP Basic na demo — to zabezpieczenia demonstracyjne. Logowanie SSO (OIDC), wdrożenie on-prem i wymogi regulacyjne (RODO, DORA, KNF) to obszary do potwierdzenia z Compliance i Prawnym przy wdrożeniu produkcyjnym."],
];

export const ADRS: [string, string, string][] = [
  ["01", "PostgreSQL z tabelą relacji zamiast bazy grafowej", "Skala jest umiarkowana, a potrzebne są transakcje, wersjonowanie i raporty: PostgreSQL + rekurencyjne CTE + pgvector."],
  ["02", "Skrzynka propozycji (human-in-the-loop)", "AI nigdy nie zapisuje bezpośrednio do modelu; wyniki trafiają do skrzynki z cytatem źródła."],
  ["03", "Routing modeli per operacja", "Konfigurowalne przypisanie modelu do typu operacji, by nie płacić za duży model przy prostych zadaniach."],
  ["04", "Propagacja zmian zdarzeniami (outbox)", "Docelowo outbox i workery; obecnie propagacja synchronicznie w tej samej transakcji."],
  ["05", "Prompty jako wersjonowane, mierzone artefakty", "Każda operacja AI zapisuje wersję promptu i wynik, co umożliwia porównania i ewaluację."],
  ["06", "Domena jako pakiety wiedzy", "Wiedza branżowa jako wymienne pakiety, dzięki czemu aplikacja jest uniwersalna."],
  ["07", "Operacje AI jako przenośne skille", "SKILL.md + pakiety wiedzy + schemat wyjścia w repozytorium; ten sam skill w aplikacji i w Claude Code."],
  ["08", "Python, FastAPI, PostgreSQL, React", "Najszybszy rozwój i najlepsze biblioteki AI i dokumentów; kontrakt API generowany automatycznie."],
  ["09", "Trzy tryby warstwy AI", "MCP, API i symulacja za jednym interfejsem; doprecyzowane w ADR-19."],
  ["10", "Jedna aplikacja i kontrakt API z kodu", "Backend serwuje front (jeden obraz); typy TypeScript z OpenAPI, CI blokuje rozjazd."],
  ["11", "Przenośność wdrożenia", "Demo na Render, produkcja u klienta: jeden obraz Docker, standardowy PostgreSQL, konfiguracja zmiennymi środowiskowymi."],
  ["12", "Reguły i pojęcia jako opcjonalna biblioteka", "Storki są samowystarczalne; biblioteka powstaje tam, gdzie element jest współdzielony."],
  ["13", "AWB jako warsztat, Jira/Confluence jako realizacja", "AWB jest źródłem prawdy do zatwierdzenia storki, potem przekazuje ją do Jiry; nie jest „drugą Jirą”."],
  ["14", "Treść z formatowaniem — HTML oczyszczany na serwerze", "Edytor WYSIWYG, oczyszczanie po stronie serwera, grafiki w bazie."],
  ["15", "Najpierw skrypt, potem model", "Aktualność, analiza wpływu, gotowość i kandydaci do biblioteki liczy kod; model dostaje tylko to, co wymaga języka."],
  ["16", "Administrator systemu i lider zespołu", "Struktura (administrator) oddzielona od treści i składu zespołu (lider)."],
  ["17", "Przestrzeń → projekt → proces i lider procesu", "Drzewo w panelu administracji; lider procesu wskazywany z zespołu."],
  ["18", "Zespoły przypisywane do projektów", "Zespół jako osobny byt, dostęp do przestrzeni pochodny od zespołów projektów. Dostęp do treści zawężony do projektu w ADR-32."],
  ["19", "Wymienny dostawca AI", "Interfejs AiProvider z adapterami (symulacja, Anthropic, zgodny z OpenAI); skille czytane z repozytorium; koszt liczy kod. Na demo Gemini Flash z darmowego planu."],
  ["20", "Operacje AI w tle", "Tabela ai_operations jako kolejka, wątek roboczy z SKIP LOCKED, bez nowej infrastruktury."],
  ["21", "Integracje przez adaptery, symulacja na demo", "Reszta aplikacji zna tylko interfejs adaptera; symulacja Jiry, Confluence i Teams pokazuje przepływ w obie strony."],
  ["22", "Mówcy i maskowanie skryptem, podgląd przed importem", "Skrypt rozpoznaje typowe formaty transkryptów i maskuje dane osobowe przed modelem; analityk widzi podgląd i może dopisać osoby; brak twardej blokady."],
  ["23", "Szablony storek wymuszane przed weryfikacją", "Ta sama funkcja skryptu liczy braki względem szablonu w kreatorze i blokuje przekazanie do weryfikacji oraz zatwierdzenie; szkic zapisać można zawsze."],
  ["24", "Jakość ekstrakcji: status ustalenia, cytat przy kryterium, ocena na zestawie testowym", "Status ustalenia (potwierdzone, propozycja, założenie, otwarte, odrzucone) osobno od pewności odczytu; przebieg ustaleń; kryteria z cytatem, aktualizacja jako same zmiany; walidacja skryptem i ocena skryptem na zestawie testowym — mierzymy trafne decyzje i brak wymyślonych wymagań, nie liczbę storek. Pakiet A (2026-12-20): skrót treści biblioteki w kontekście, wskazanie istniejącego wymagania spoza kontekstu, podział storki według celu, podpowiedź o pominiętych sprawach otwartych, transkrypt 09 w zestawie."],
  ["25", "Asystent AI w edytorze: propozycje do szkicu, pamięć wyników i dzienny limit zapytań", "Przyjęta w iteracji 10 (założenia potwierdzone 2026-12-20). Propozycje trafiają do szkicu, nie do skrzynki; ocenę liczy skrypt; ten sam wynik z pamięci bez zapytania; limit dzienny liczony w aplikacji. Korzysta ze wspólnego słownika statusu ustalenia z ADR-24."],
  ["26", "Routing modeli, limity per model i zapasowy dostawca za zgodą analityka", "Przyjęta w iteracji 11 (założenia Z11-1…Z11-7 zaakceptował Jakub 2026-12-20). Rodzaj operacji → poziom (mały, średni, duży) → model z konfiguracji; dzienny limit osobno dla każdego modelu; zapasowy dostawca (np. Mistral, UE) tylko po zgodzie analityka; panel „Zużycie AI” dla lidera liczony skryptem; test kontraktu adapterów i ręczne porównanie modeli poza CI."],
  ["27", "Sprinty jako byt projektu i termin gotowości storki", "Przyjęta w iteracji 12 (założenia Z12-1…Z12-11, Z12-2 w wersji Jakuba). Sprint ma daty i cel; sprint i termin storki to pola planowania bez nowej wersji. Termin = początek sprintu minus bufor w dniach roboczych, ręczny ma pierwszeństwo; liczony przy odczycie. Stany sprintu liczy kod, zapisane jest tylko zamknięcie — zatwierdza je lider zespołu z decyzją dla każdej niegotowej storki."],
  ["28", "Uprawnienia lidera procesu tylko w jego procesie", "Zmienia ADR-17/18 (uwaga 11 z przeglądu 0.12.0, wybór Jakuba 2026-12-20): wskazanie lidera procesu nie podnosi roli w zespole do lidera zespołu — wymaga co najmniej analityka. Lider procesu zmienia kroki i widzi propozycje do biblioteki tylko w swoim procesie; skład zespołu, szablony i panel „Zużycie AI” zostają przy liderze zespołu."],
  ["29", "Zamrożenie zakresu przed oddaniem i nawigacja w trzech grupach", "Przyjęta w iteracji 13: nowe pomysły spoza planu idą do backlogu „po oddaniu”, a pasek zakładek ma trzy grupy (Praca, AI, Projekt) i jedną zakładkę „Źródła i propozycje”."],
  ["30", "Integracje przez skrzynkę propozycji i kolejkę wysyłki", "Przyjęta w iteracji 14 (założenia Z14-1…Z14-13). Dane z Jiry i Confluence nie wchodzą do modelu bezpośrednio: trafiają do skrzynki jako propozycje (bez operacji AI), a analityk przyjmuje, poprawia lub odrzuca; konflikt (zmiany po obu stronach) rozstrzyga człowiek. Wysyłka do systemu idzie przez kolejkę z ponawianiem (1, 5, 15, 60 min, po 5 próbach błąd do ręcznego ponowienia). Strona Confluence jest tylko źródłem (Z14-8). Na symulacji; prawdziwe adaptery — iteracja 15 (ADR-31)."],
  ["31", "Prawdziwe adaptery Atlassian Cloud — tryb per projekt, sekrety w środowisku", "Przyjęta w iteracji 15 (założenia Z15-1…Z15-11). Jira i Confluence Cloud przez REST z tokenem API konta technicznego; jedno połączenie na instalację, dane w zmiennych środowiska serwera (nie w bazie, logach ani komunikatach). Tryb integracji wybiera się per projekt: tryb serwera „live” tylko pozwala administratorowi przełączyć projekt (tylko bez powiązań, otwartych zadań kolejki i czekających propozycji), nieznana wartość konfiguracji oznacza symulację. Opis w ADF, kryteria jako sekcja opisu, rewizja zgłoszenia liczona skryptem, strony Confluence tylko z przestrzeni projektu, „Sprawdź połączenie” i błędy po polsku z ponawianiem według Retry-After. CI nigdy nie łączy się z Atlassian — testy kontraktu na nagranych odpowiedziach. Teams zostaje symulacją."],
  ["32", "Dostęp do treści per projekt i konta zakładane przez administratora", "Przyjęta w iteracji 16 (założenia Z16-1…Z16-11, Jakub 2026-12-21; zastępuje część ADR-18). Rolę w projekcie wyznacza zespół tego projektu — osoba spoza zespołu nie widzi projektu, jego procesów ani storek. Elementy wspólne przestrzeni widzą wszyscy z przestrzeni, ale powiązania do projektów bez dostępu są wyszarzone („brak dostępu do projektu”), z identyfikatorem, ale bez tytułu, nieklikalne i bez usuwania. Zakres elementu biblioteki (proces → projekt → przestrzeń) zmienia lider zespołu; zawężenie blokują powiązania z innych projektów. Konta zakłada i dezaktywuje tylko administrator w panelu „Użytkownicy”; zespół wybiera osoby z tej listy, a logowanie nieznanym adresem nie tworzy konta."],
  ["33", "Operacje AI w przepływie pracy analityka", "Przyjęta w iteracji 17 (założenia Z17-1…Z17-11, Jakub 2026-12-21; uzupełnia ADR-25 i ADR-26). Wynik AI trafia zawsze do istniejącego miejsca decyzji: „Dostosuj do zmiany” — propozycje do szkicu storki, pytania — skrzynka i zakładka „Pytania”, podpowiedź kroku — karta propozycji z Jiry, treść reguły — formularz nowego elementu. Najpierw skrypt (bramki, dopasowanie kroków), model tylko dla reszty, jednym zapytaniem; wynik modelu sprawdza skrypt (np. odrzuca pytania przesądzające przepisy). Scenariusze testowe są raportem, nie wersją storki. Jakość skilli mierzy skrypt bez modelu na przykładach."],
  ["34", "Jeden przełącznik symulacji na projekt", "Przyjęta 2026-12-22 (poprawka 0.19.1, decyzja Jakuba; zmienia ADR-19 i ADR-31). Projekt, którego integracje działają w symulacji, ma też AI w symulacji: KRED w całości symulowany (bez zużycia limitu Gemini), HIPO na prawdziwych systemach — Gemini, Jira i Confluence. Nagłówek projektu w symulacji pokazuje pasek „Tryb symulacji”, a lista projektów dopisek „(symulacja)”, żeby osoba klikająca wiedziała, że nie wywołuje prawdziwych systemów ani modelu."],
];

export const ITERATIONS: [string, string, string][] = [
  ["0", "Fundamenty", "Model domeny, REST API, role, wersjonowanie, aktualność, analiza wpływu, audyt, migracje, dane przykładowe, testy na PostgreSQL, Docker, CI."],
  ["1", "Interfejs na prawdziwym API", "Aplikacja React: tablica procesu, szczegóły artefaktu, edycja, przegląd aktualności, historia, role; testy e2e."],
  ["2", "Odpowiedź na przegląd 1", "Biblioteka projektu, historia „było → jest”, notatki, widoki tablicy, motyw, baza demo."],
  ["3", "Odpowiedź na przegląd 2", "Przepływ statusów z Definition of Ready, pytania do biznesu, edytor treści."],
  ["4", "Porządki i mapa powiązań", "Mapa powiązań, kandydaci do biblioteki wykrywani skryptem, adresaci pytań."],
  ["5", "Administracja i zespół", "Administrator systemu, panel zespołu lidera, odrzucanie sugestii."],
  ["6", "Struktura i liderzy procesów", "Drzewo Przestrzeń → Projekt → Proces, lider procesu."],
  ["7", "Zespoły i porządki struktury", "Zespoły przypisywane do projektów, wycofywanie projektów i procesów."],
  ["—", "Symulowane integracje (0.8.x)", "Jira, Confluence i Teams za adapterami, baza transkryptów, poprawki po teście dema."],
  ["8", "Źródła i skrzynka propozycji (0.9.0)", "Storki z transkryptów, maskowanie danych osobowych, skrzynka propozycji, dostawca AI, operacje w tle."],
  ["9", "Asystent storki I (0.10.0)", "Kreator storki jako osobna strona, szablony wymuszane przed weryfikacją, podpowiedzi na żywo bez AI, odwołania „#”, storka z odpowiedzi na pytanie."],
  ["—", "Jakość ekstrakcji (0.10.1, ADR-24)", "Poprawka do iteracji 8: status ustalenia, przebieg ustaleń, kryteria z cytatem, walidacja skryptem, ocena na zestawie testowym (transkrypty 07 i 08)."],
  ["—", "Jakość ekstrakcji — pakiet A (ADR-24)", "Po drugiej ocenie eksperckiej: skrót treści biblioteki w kontekście, ostrzeżenie o istniejącym wymaganiu spoza kontekstu, podział storki według celu, podpowiedź o pominiętych sprawach otwartych, transkrypt 09 z fałszywą notatką w zestawie testowym."],
  ["10", "Asystent storki II (0.11.0)", "Pomoc AI w kreatorze: ocena storki (wynik liczy skrypt), uzupełnienie kryteriów ze statusem ustalenia, redakcja ze szkicu, propozycje do szkicu z wersją „z pomocą AI”, pamięć wyników, dzienny limit zapytań, „Jak widzi model”."],
  ["11", "Routing modeli i zużycie AI (0.12.0)", "Model dobrany do rodzaju operacji (duży, średni, mały), limity per model, zapasowy dostawca za zgodą analityka, panel „Zużycie AI” lidera, test kontraktu adapterów (Gemini, Mistral, OpenAI), skrypt porównania modeli (ADR-26)."],
  ["12", "Sprinty, terminy i pulpit lidera (0.13.0)", "Sprinty z datami i celem, termin gotowości storki (ze sprintu albo ręczny), stany „do zamknięcia” i „przeterminowany”, zamknięcie sprintu przez lidera z decyzją dla niegotowych storek, pulpit lidera z KPI (terminy, obciążenie, pytania blokujące, kolejność zależności), widok lidera procesu i „Moje terminy” analityka (ADR-27)."],
  ["13", "Dopracowanie (0.14.0)", "Bez nowych funkcji: dane przykładowe z przetworzonymi transkryptami i realistycznym planem, pasek zakładek w trzech grupach (10 pozycji zamiast 12), „Źródła i propozycje” jako jedna zakładka, mapa w Bibliotece, szablony w Zespole, rzadkie akcje storki w menu „Więcej”, tabela stanu modułów M0–M10 (ADR-29)."],
  ["14", "Integracje przez skrzynkę propozycji (0.15.0)", "Pobieranie z Jiry i sprawdzanie zmian w Jirze i Confluence jako propozycje w skrzynce (z różnicami i rozstrzyganiem konfliktów), kolejka wysyłki z ponawianiem, wybór co i gdzie publikować w Confluence, strona Confluence jako źródło, ustawienia integracji projektu (ADR-30). Usunięto dawne przyciski „Importuj do AWB” i „Przyjmij zmiany z Jiry”. Na symulacji."],
  ["15", "Prawdziwe adaptery Jira Cloud i Confluence Cloud (0.16.0)", "Adaptery REST za tym samym interfejsem co symulacja, tryb integracji per projekt (administrator), „Sprawdź połączenie”, opis w ADF, klucz projektu w Jirze, ponawianie z Retry-After, testy kontraktu bez sieci; Teams zostaje symulacją; bez migracji (ADR-31)."],
  ["16", "Uprawnienia per projekt i uwagi z testu HIPO (0.17.0)", "Panel „Użytkownicy” administratora (zakładanie, dezaktywacja, usuwanie kont bez śladów), dostęp do treści wg zespołu projektu, wyszarzone powiązania z projektów bez dostępu, zmiana zakresu elementu biblioteki, ładniejszy wybór typów zgłoszeń, chip pochodzenia Jira/Confluence zamiast „AI”, wycofane procesy ukryte w drzewie ustawień, projekt HIPO w danych przykładowych (ADR-32)."],
  ["17", "Operacje AI w pracy analityka (0.18.0)", "„Dostosuj do zmiany (AI)” w banerze „Do aktualizacji”, „Zaproponuj pytania (AI)” i „Obszary do potwierdzenia (AI)” w kreatorze storki, scenariusze testowe jako raport, „Zaproponuj kroki” dla zgłoszeń z Jiry bez kroku (skrypt, potem AI), „Zaproponuj treść (AI)” dla kandydata do biblioteki, ocena skilli skryptem (ADR-33)."],
  ["18", "Szlif i oddanie (0.19.0)", "Scenariusz demo na projekcie HIPO od transkryptu warsztatu do Jiry (nagranie symulacji, e2e i zrzuty), „Komunikat o zmianie” w analizie wpływu, „Pobierz .md” przy scenariuszach testowych, numeracja storek projektu (H-xx), przewodnik jako streszczenie i pełny opis systemu z obrazami z aktualnej aplikacji, dokumenty do oddania."],
  ["18+", "Jeden przełącznik symulacji na projekt (0.19.1)", "Projekt w symulacji ma też AI w symulacji i pasek „Tryb symulacji” w nagłówku; HIPO działa na prawdziwym Gemini, Jirze i Confluence, KRED w całości na symulacji (ADR-34)."],
];

export const MODEL_CHOICE: { chosen: string; why: string[]; rejected: [string, string][]; risks: string[] } = {
  chosen: "Google Gemini (rodzina Flash) z darmowego planu Google AI Studio, przez endpoint zgodny z OpenAI.",
  why: [
    "Klucz bez karty płatniczej — można uruchomić prawdziwe AI bez kosztów.",
    "Duży limit tokenów na minutę i długi kontekst: cały transkrypt (ok. 5–15 tys. tokenów z promptem skilla) idzie w jednym zapytaniu.",
    "Dzienny limit zapytań wystarcza na demo: jedna ekstrakcja to 1–2 zapytania. Routing (ADR-26): Flash jako model duży i średni, Flash-Lite (większy limit) jako mały — limit liczy się osobno dla każdego modelu.",
    "Zapasowy dostawca (np. Mistral, UE) jest używany wyłącznie po wyczerpaniu limitu i za zgodą analityka — dane trafiają wtedy do innej firmy. Na demo nie jest jeszcze skonfigurowany (backlog): po wyczerpaniu limitu akcje danego modelu czekają do 9:00.",
    "Wymuszanie schematu wyniku (structured outputs) przez warstwę zgodną z OpenAI, a w razie problemów tryb json_object; walidacja i jedno ponowienie w potoku (ADR-15) chronią przed słabszym JSON-em.",
  ],
  rejected: [
    ["Anthropic API", "Najlepsza jakość i już zaimplementowane, ale płatne — subskrypcja Pro nie obejmuje API. Zostaje opcją jednego przełącznika."],
    ["Groq", "Nie trenuje na danych i jest szybki, ale darmowy limit ok. 6–12 tys. tokenów na minutę nie wystarcza na jedną ekstrakcję."],
    ["OpenRouter (modele :free)", "Ok. 50 zapytań dziennie bez doładowania, darmowe modele często znikają, a podwykonawcy się zmieniają."],
  ],
  risks: [
    "W darmowym planie Google może wykorzystywać treści do ulepszania produktów (możliwy przegląd przez ludzi) — dopuszczalne tylko dla danych fikcyjnych. W banku: wyłącznie płatny endpoint w UE z umową wykluczającą trenowanie.",
    "Warunki Google dla EOG i Wielkiej Brytanii mogą ograniczać darmowy plan w aplikacjach udostępnianych użytkownikom z EOG — obszar do potwierdzenia, nie przesądzamy.",
    "Limity i nazwy modeli zmieniają się bez zapowiedzi (starsze modele są wycofywane), dlatego model jest w konfiguracji (AWB_AI_MODEL), nie w kodzie.",
    "Jakość jest słabsza niż modeli Claude — różnicę ma zmierzyć porównanie modeli (`python -m app.ai.compare`); wynik dopiszemy po uruchomieniu przez Jakuba (`docs/pomiary/`). Raport z symulacji nic nie mówi o jakości.",
  ],
};

export const PLAN: [string, string][] = [
  ["11", "Dopisanie wyniku porównania modeli (Flash i Flash-Lite), uruchomionego przez Jakuba po iteracji."],
  ["15", "Prawdziwe adaptery Jira Cloud i Confluence Cloud (ADR-31) — gotowe (0.16.0); dane demo i kroki sprawdzenia na Renderze w docs/demo/atlassian-dane-demo.md."],
  ["16", "Uprawnienia per projekt, panel „Użytkownicy”, projekt HIPO jako przestrzeń na oddanie (ADR-32) — gotowe (0.17.0); treści do Jiry i Confluence HIPO w docs/demo/hipo-dane-demo.md."],
  ["17", "Operacje AI w pracy analityka (ADR-33) — gotowe (0.18.0); tryb MCP po oddaniu."],
  ["18", "Szlif i oddanie — gotowe (0.19.0): scenariusz demo na HIPO, komunikat o zmianie, dokumenty do oddania (docs/oddanie/)."],
  ["po oddaniu", "Tryb MCP, kontrola spójności całego procesu przez AI (M4), eksport i diagramy (M7), AI Coach (M10), logowanie SSO — backlog „po oddaniu” w docs/iteracje.md."],
];

export const GLOSSARY: [string, string][] = [
  ["Przestrzeń, projekt, proces, krok", "Hierarchia organizacyjna; proces dzieli się na kroki, w których leżą storki."],
  ["Storka (user story)", "Wymaganie z perspektywy użytkownika, z kryteriami akceptacji."],
  ["Reguła, pojęcie", "Elementy biblioteki: zasady biznesowe i definicje używane przez wiele storek."],
  ["Powiązanie", "Skierowana relacja: źródło zależy od celu."],
  ["Wersja", "Zapis treści (tytuł, treść, atrybuty); zmiana statusu czy właściciela nie tworzy wersji."],
  ["Do aktualizacji", "Storka, której zależność zmieniła się po jej ostatniej wersji."],
  ["Definition of Ready", "Warunki, które storka musi spełniać, by ją zatwierdzić."],
  ["Źródło", "Materiał wejściowy (np. transkrypt spotkania) podzielony na fragmenty."],
  ["Propozycja", "Wynik ekstrakcji AI czekający na decyzję człowieka."],
  ["Propozycja do szkicu", "Wynik akcji pomocy AI w kreatorze: zmiana „było → jest”, która po przyjęciu zmienia szkic w przeglądarce, a nie bazę."],
  ["Status ustalenia", "Czy sprawa jest potwierdzona, jest propozycją, założeniem, pytaniem otwartym czy została odrzucona — osobno od pewności odczytu modelu. W kreatorze kryterium bez źródła to zawsze założenie."],
  ["Poziom modelu", "Mały, średni lub duży — przypisany rodzajowi operacji; konkretny model dla poziomu wskazuje konfiguracja (ADR-26)."],
  ["Zapasowy dostawca", "Drugi dostawca AI używany po wyczerpaniu limitu, wyłącznie po zgodzie analityka; dane trafiają do innej firmy."],
  ["Zużycie AI", "Panel lidera zespołu: zapytania per model, koszt, akceptacja propozycji; liczy go skrypt."],
  ["Pamięć wyników", "Zapisany wynik akcji AI dla tej samej treści: ponowne kliknięcie nie wysyła zapytania."],
  ["Dzienny limit zapytań", "Liczony w aplikacji limit zapytań do dostawcy AI od 9:00 czasu polskiego; po wyczerpaniu akcje AI są wyłączone."],
  ["Przebieg ustaleń", "Chronologia stanowisk w danej sprawie, z cytatami; pokazuje decyzje zmienione w trakcie spotkania."],
  ["Zestaw testowy", "Transkrypty z plikami oczekiwań, na których skrypt ocenia jakość ekstrakcji (trafne decyzje, ograniczenia, wymyślone wymagania)."],
  ["Sprint", "Okres pracy projektu z datami i celem; storka może mieć jeden sprint."],
  ["Termin gotowości", "Data, do której storka ma być zatwierdzona: początek sprintu minus bufor w dniach roboczych albo termin wpisany ręcznie."],
  ["Sprint przeterminowany", "Minął koniec sprintu, a są w nim niegotowe storki; czeka na zamknięcie przez lidera."],
  ["Pulpit lidera", "Ekran z kaflami KPI i listami storek: terminy, obciążenie, pytania blokujące, zależności."],
  ["Skill", "Przenośny opis operacji analitycznej (SKILL.md + wiedza + schemat wyjścia)."],
  ["Dziennik audytu", "Niezmienny zapis zmian stanu: kto, co i kiedy."],
];
