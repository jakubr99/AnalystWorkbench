/**
 * Część I przewodnika: instrukcja dla osoby, która chce sama przeklikać system.
 *
 * Zasady (żeby instrukcja działała na każdej instalacji i po każdej osobie, która już klikała):
 * - krótka ścieżka (15 minut) idzie na HIPO, na prawdziwym Gemini, Jirze i Confluence, spójnie z docs/oddanie/scenariusz-demo.md
 *   (decyzja Jakuba 2026-12-22); KRED (symulacja) to miejsce do swobodnego klikania;
 * - przy ćwiczeniu na HIPO podajemy liczbę zapytań do Gemini (`cost`) i ostrzeżenie przed zapisem do Jiry (`warning`);
 * - osoby: tylko takie, które mają tę samą rolę w danych startowych i na wersji demonstracyjnej;
 * - żadnych liczników i numerów, które zmieniają się od klikania; gdy ktoś był tu wcześniej, `tip` mówi, co zrobić.
 * Kroki przechodzi test `frontend/e2e/zzz-przewodnik-instrukcja.spec.ts`. Zmieniasz przycisk w aplikacji — popraw krok i test.
 * Tekst w **gwiazdkach** jest pogrubiony (nazwy przycisków i zakładek).
 */

/** Szkic do wklejenia w ćwiczeniu „Od notatki do zgłoszenia” — wystarcza, żeby powstała kompletna storka. */
export const SKETCH = `Potwierdzenie SMS po złożeniu wniosku
Klient chce dostać SMS zaraz po wysłaniu wniosku
Dzięki temu ma pewność, że bank przyjął wniosek
- SMS musi zawierać numer wniosku
- jeśli SMS nie dojdzie, klient widzi potwierdzenie w aplikacji`;

export const START: string[] = [
  "Otwórz aplikację w drugiej karcie i zostaw tu instrukcję. Przewodnik jest zawsze pod linkiem w stopce.",
  "Gdy przeglądarka poprosi o logowanie, wpisz dowolną nazwę użytkownika i hasło demo, które dostajesz osobno. Pierwsze wejście może potrwać około minuty, bo darmowy serwer usypia bez ruchu.",
  "Osobę zmieniasz w prawym górnym rogu: **Menu użytkownika** → lista „Przełącz użytkownika (tryb deweloperski)”. To zastępuje logowanie i pozwala zobaczyć system oczami każdej roli.",
  "Projekt zmieniasz na liście w nagłówku. Lista pokazuje tylko projekty, do których wybrana osoba ma dostęp.",
];

/** Osoby używane w instrukcji. */
export const PERSONAS: [string, string, string][] = [
  ["Mateusz Nowak", "HIPO, lider zespołu i procesu", "Krótka ścieżka na prawdziwych systemach."],
  ["Lider zespołu analityków", "KRED, lider zespołu", "Ćwiczenia dodatkowe w symulacji."],
  ["Administrator systemu", "struktura, bez dostępu do treści", "Przestrzenie, zespoły i konta."],
];

export const PROJECTS: [string, string, string][] = [
  ["HIPO — Kredyt hipoteczny", "Krótka ścieżka", "Działa na prawdziwym Gemini, Jirze i Confluence. Rób tylko kroki z instrukcji: modele mają dzienne limity, a wysyłka trafia do prawdziwej Jiry."],
  ["KRED — Cyfrowy kredyt gotówkowy", "Klikaj śmiało", "Jira, Confluence, Teams i AI są symulowane. Nic nie wychodzi na zewnątrz i nic nie kosztuje. Pod nagłówkiem widać pasek „Tryb symulacji”."],
];

/** Budżet krótkiej ścieżki — limity z planu darmowego Gemini ustawione na demo (stan na 2026-12-23). */
export const AI_BUDGET: string[] = [
  "Krótka ścieżka zużywa **2 zapytania do Gemini**: jedno do modelu średniego (limit 20 dziennie) i jedno do małego (limit 500). Gdy model jest przeciążony, aplikacja ponawia próbę i licznik może wzrosnąć o kilka.",
  "Ile zostało, pokazuje **Zużycie AI** oraz znacznik „AI dziś” w panelu „Pomoc AI”. Limit odnawia się o 9:00.",
  "**Gdy limit się skończy**, akcja AI jest wyłączona z podaną godziną powrotu, a reszta aplikacji działa. Popraw storkę ręcznie i idź dalej albo zrób ten sam krok w KRED, gdzie limitu nie ma.",
];

export interface Exercise {
  id: string;
  title: string;
  who: string;
  project: string;
  /** Szacowany czas osoby, która klika pierwszy raz. */
  time: string;
  /** Należy do krótkiej ścieżki (ok. 15 minut). */
  quick?: boolean;
  /** Ile zapytań do prawdziwego modelu zużywa ćwiczenie (tylko HIPO). */
  cost?: string;
  /** Krok zapisuje coś w prawdziwym systemie. */
  warning?: string;
  goal: string;
  steps: string[];
  sketch?: boolean;
  result: string;
  tip?: string;
}

export const EXERCISES: Exercise[] = [
  {
    id: "cw-warsztat",
    title: "Od warsztatu do decyzji",
    who: "Mateusz Nowak",
    project: "HIPO",
    time: "5 min",
    quick: true,
    cost: "0 zapytań do Gemini (wynik jest już zapisany)",
    goal: "Z zapisu spotkania prawdziwy model zrobił propozycje z cytatami. Nic nie trafia do wymagań bez decyzji człowieka.",
    steps: [
      "Przełącz osobę na **Mateusz Nowak**. W zakładce **Proces** zobaczysz siedem kroków wniosku o kredyt hipoteczny i ich storki.",
      "Otwórz **Źródła i propozycje** i wybierz źródło **Warsztat HIPO: nieruchomość, wycena i LTV**. To rozmowa podzielona na wypowiedzi.",
      "Kliknij **Jak widzi model**. Nazwiska są zastąpione znacznikami, na przykład [OSOBA-1], zanim tekst trafi do AI.",
      "Rozwiń **Przebieg ustaleń**. Pokazuje, jak decyzja o progu LTV zmieniała się w trakcie rozmowy.",
      "Wejdź w **Źródła i propozycje** → **Propozycje** i znajdź zmianę reguły **R-H01** (maksymalny wskaźnik LTV). Karta ma cytat, status ustalenia i pewność odczytu.",
      "Kliknij przy niej **Akceptuj**.",
    ],
    result: "Reguła R-H01 ma nową wersję z progami 80% i 90%, a storka H-01, która z niej korzysta, trafiła do „Do aktualizacji”.",
    tip: "Propozycji R-H01 już nie ma? Ktoś zdecydował o niej wcześniej. Otwórz **Biblioteka** → **R-H01** → **Edytuj**, zmień próg (w tytule albo w treści) na inny i kliknij **Zapisz**. Skutek jest ten sam.",
  },
  {
    id: "cw-skutki",
    title: "Zmiana reguły i jej skutki",
    who: "Mateusz Nowak",
    project: "HIPO",
    time: "6 min",
    quick: true,
    cost: "2 zapytania do Gemini: 1 do modelu średniego i 1 do małego",
    goal: "Najważniejszy pomysł projektu: zmiana reguły sama wskazuje storki do sprawdzenia, a AI pomaga je poprawić.",
    steps: [
      "Otwórz **Do aktualizacji** i kliknij **H-01**. W żółtym banerze użyj **pokaż zmianę**, żeby zobaczyć, co było i co jest.",
      "Kliknij **Dostosuj do zmiany (AI)** i poczekaj, zwykle do minuty. To pierwsze zapytanie.",
      "Kreator pokazuje werdykt i propozycje „było → jest”. Przy każdej kliknij **Przyjmij**, popraw ją albo odrzuć, a potem kliknij **Zapisz**.",
      "Baner nadal czeka na człowieka. Kliknij **Potwierdzam aktualność**.",
      "Kliknij **Edytuj** i w panelu „Pomoc AI” wybierz **Scenariusze testowe (AI)**. To drugie zapytanie. Raport nie zmienia storki; wyjdź przez **Anuluj**.",
      "Otwórz **Biblioteka** → **R-H01** → **Wpływ zmiany** i kliknij **Komunikat o zmianie**. To gotowy tekst dla zespołu; liczy go skrypt i nikomu go nie wysyła.",
    ],
    result: "H-01 ma nową wersję z dopiskiem „zmiana z pomocą AI” i znika z listy „Do aktualizacji”. Zmieniła się treść zatwierdzonej storki, więc wróciła do statusu „do weryfikacji” (ADR-36): zatwierdzenie trzeba powtórzyć.",
    tip: "Model może też uznać, że zmiana nie dotyczy storki. To poprawny wynik: wróć do storki i kliknij **Potwierdzam aktualność**. Limit się skończył? Popraw kryterium ręcznie (**Edytuj** → **Zapisz**) i idź dalej.",
  },
  {
    id: "cw-jira",
    title: "Przekazanie do prawdziwej Jiry",
    who: "Mateusz Nowak",
    project: "HIPO",
    time: "4 min",
    quick: true,
    cost: "0 zapytań do Gemini",
    warning: "Krok 2 zapisuje do prawdziwej Jiry projektu HIPO. Zrób go raz i nie klikaj go na innych storkach. Jeśli nie chcesz nic tam zapisywać, pomiń go i zacznij od kroku 4.",
    goal: "Zatwierdzona storka trafia do Jiry przez kolejkę, która sama ponawia próby, gdy system nie odpowiada.",
    steps: [
      "W zakładce **Proces** otwórz **H-01**. Po zmianie z ćwiczenia 2 storka jest „do weryfikacji”: kliknij **Zatwierdź** i **Potwierdź: zatwierdzona**. Dopiero zatwierdzoną można przekazać do realizacji.",
      "Kliknij **Przekaż do Jiry**. Jeśli storka ma już zgłoszenie, zamiast tego może być widoczne **Wyślij zmiany do Jiry**: zaktualizuje istniejące, zamiast tworzyć nowe.",
      "Po kilku sekundach w panelu widać numer zgłoszenia i stan „zsynchronizowane”.",
      "Otwórz **Integracje**. Są tam **Kolejka wysyłki** i lista elementów połączonych z Jirą i Confluence.",
      "Otwórz **Zużycie AI**. Widać, które modele pracowały i ile zapytań zostało na dziś.",
      "Otwórz **Historia**. Każdy krok tej ścieżki jest zapisany z rozróżnieniem człowiek / AI.",
    ],
    result: "H-01 ma status „przekazana do realizacji” i zgłoszenie w Jirze.",
    tip: "Gdy Jira nie odpowiada, zadanie zostaje w kolejce i ponawia się samo. Nie klikaj drugi raz.",
  },
  {
    id: "cw-hipo",
    title: "Rozejrzyj się po projekcie HIPO",
    who: "Mateusz Nowak",
    project: "HIPO",
    time: "5 min",
    cost: "0 zapytań do Gemini",
    goal: "Zobaczysz projekt wypełniony tak, jak w normalnej pracy. Tu tylko oglądaj.",
    steps: [
      "Przełącz osobę na **Mateusz Nowak**. W nagłówku nie ma paska symulacji.",
      "W zakładce **Proces** jest siedem kroków wniosku o kredyt hipoteczny. Przełącz widok na **Sprinty** i **Linia procesu**.",
      "Otwórz storkę **H-01** i przejrzyj zakładki: **Powiązania** (lista i mapa), **Pytania do biznesu**, **Historia zmian**, **Wpływ zmiany**.",
      "Otwórz **Źródła i propozycje** i wybierz dowolne źródło. Obejrzyj propozycje, które zwrócił prawdziwy model.",
      "Otwórz **Integracje**. Projekt jest połączony z Jirą i Confluence w chmurze, a elementy mają odnośniki do prawdziwych zgłoszeń i stron.",
      "Otwórz **Zużycie AI**. Widać, które modele pracowały, ile było zapytań i ile propozycji przyjęto.",
    ],
    result: "Te same ekrany co w KRED, ale z prawdziwym modelem, Jirą i Confluence. O trybie decyduje jeden przełącznik na projekt.",
    tip: "Uruchomiona lokalnie aplikacja ma HIPO w symulacji i z mniejszą liczbą danych.",
  },
  {
    id: "cw-storka",
    title: "Od notatki do zgłoszenia w Jirze",
    who: "Lider zespołu analityków",
    project: "KRED",
    time: "5 min",
    goal: "Zobaczysz całą drogę storki: AI pisze ze szkicu, człowiek decyduje, skrypt pilnuje kompletności, a gotowa storka trafia do Jiry.",
    steps: [
      "W zakładce **Proces** kliknij **+ Dodaj user story**. Otworzy się kreator.",
      "W panelu „Pomoc AI” kliknij **Zredaguj ze szkicu**, wklej tekst poniżej i kliknij **Zredaguj storkę**.",
      "Pojawią się propozycje: tytuł, treść i kryteria akceptacji. Przy każdej kliknij **Przyjmij** (możesz też poprawić albo odrzucić). Zmienia się tylko szkic po lewej, w bazie nie ma jeszcze nic.",
      "Zajrzyj do listy „Gotowość”: skrypt na bieżąco pokazuje, czego brakuje, żeby storkę oddać do weryfikacji.",
      "Kliknij **Zapisz**. Storka dostaje klucz i otwiera się jej panel.",
      "Kliknij **Do analizy**, a potem **Potwierdź: w analizie**. Każda zmiana statusu ma takie potwierdzenie z miejscem na komentarz.",
      "W ten sam sposób: **Przekaż do weryfikacji**, potem **Zatwierdź**.",
      "Kliknij **Przekaż do Jiry**. Po kilku sekundach w panelu widać numer zgłoszenia i stan „zsynchronizowane”.",
    ],
    sketch: true,
    result: "Storka ma status „przekazana do realizacji” i zgłoszenie w symulowanej Jirze. W zakładce **Historia zmian** widać każdy krok.",
    tip: "Jeśli „Przekaż do weryfikacji” jest niedostępne, pod statusem jest powód, na przykład brak kryterium. Kliknij **Edytuj**, uzupełnij i zapisz.",
  },
  {
    id: "cw-zmiana",
    title: "Zmiana reguły, od której zależy kilka storek",
    who: "Lider zespołu analityków",
    project: "KRED",
    time: "5 min",
    goal: "To samo co w ćwiczeniu 2, ale jedna zmiana dotyka kilku storek naraz.",
    steps: [
      "Otwórz **Biblioteka** i kliknij regułę **R-01** (maksymalna kwota kredytu online).",
      "Kliknij **Edytuj**, zmień kwotę w tytule na inną, na przykład 55 000 zł, i kliknij **Zapisz**.",
      "Zamknij panel i otwórz **Do aktualizacji**. Są tam wszystkie storki zależne od R-01.",
      "Kliknij **A-04**. W żółtym banerze użyj **pokaż zmianę**, żeby zobaczyć, co było i co jest, a potem kliknij **Dostosuj do zmiany (AI)**.",
      "Kreator pokazuje werdykt i propozycję „było → jest” dla kryterium z kwotą. Kliknij **Przyjmij**, a potem **Zapisz**.",
      "Baner nadal czeka na człowieka. Kliknij **Potwierdzam aktualność**.",
      "Wróć do R-01, otwórz zakładkę **Wpływ zmiany** i kliknij **Komunikat o zmianie**. To gotowy tekst dla zespołu z listą storek i ich właścicieli.",
    ],
    result: "A-04 ma nową wersję z dopiskiem „zmiana z pomocą AI” i znika z listy „Do aktualizacji”. Pozostałe storki dalej na niej czekają.",
    tip: "Listę zależności i komunikat liczy skrypt. AI jest użyte tylko do zmiany zdania w kryterium.",
  },
  {
    id: "cw-transkrypt",
    title: "Nowa ekstrakcja z transkryptu",
    who: "Lider zespołu analityków",
    project: "KRED",
    time: "5 min",
    goal: "Sam uruchomisz ekstrakcję i zobaczysz drogę od pliku do propozycji.",
    steps: [
      "Otwórz **Źródła i propozycje** i wybierz **Z Teams (symulacja)**.",
      "Przy spotkaniu, którego nikt jeszcze nie wczytał, kliknij **Wczytaj**, na przykład „Komitet produktowy — decyzje”. Zobaczysz rozmowę podzieloną na wypowiedzi.",
      "Kliknij **Jak widzi model**. Nazwiska są zastąpione znacznikami, na przykład [OSOBA-1], zanim tekst trafi do AI.",
      "Kliknij **Wyodrębnij propozycje** i poczekaj kilka sekund.",
      "Rozwiń **Przebieg ustaleń**. Pokazuje, jak zmieniały się decyzje w trakcie rozmowy.",
      "Wejdź w **Źródła i propozycje** → **Propozycje**. Każda karta ma cytat, status ustalenia i pewność odczytu.",
      "Zdecyduj o kilku: **Akceptuj**, **Popraw i akceptuj** albo **Odrzuć** z powodem.",
    ],
    result: "Zaakceptowana propozycja jest storką, regułą, pytaniem albo nową wersją istniejącego elementu. Jeśli zmieniła regułę, zależne storki trafiają do „Do aktualizacji”.",
    tip: "Ten sam transkrypt można wczytać tylko raz. Gdy wszystkie są wczytane, otwórz dowolne źródło z listy: propozycje i przebieg ustaleń są w nim zapisane.",
  },
  {
    id: "cw-pytania",
    title: "Pytania do biznesu",
    who: "Lider zespołu analityków",
    project: "KRED",
    time: "3 min",
    goal: "Otwarte pytanie blokuje zatwierdzenie storki, więc luki nie przechodzą do realizacji.",
    steps: [
      "Otwórz **Pytania**. To lista ze wszystkich storek; możesz ją zawęzić do adresata, na przykład Ryzyko.",
      "Otwórz **Proces**, wybierz storkę **B-02** i jej zakładkę **Pytania do biznesu**.",
      "Kliknij **+ Dodaj pytanie**, wpisz treść, zaznacz adresata i kliknij **Dodaj pytanie**.",
      "Pod pytaniem kliknij **+ dopisz odpowiedź / doprecyzowanie / notatkę** i zapisz odpowiedź.",
      "Ustaw status pytania na **zamknięte**.",
    ],
    result: "Pytanie ma wątek z odpowiedzią, a licznik niezamkniętych pytań maleje. Z odpowiedzi możesz jednym kliknięciem zrobić kryterium albo nową storkę.",
    tip: "W storce przekazanej, wstrzymanej lub anulowanej nie da się dodać pytania. Wybierz inną albo cofnij status.",
  },
  {
    id: "cw-integracje",
    title: "Jira i Confluence w obie strony",
    who: "Lider zespołu analityków",
    project: "KRED",
    time: "5 min",
    goal: "Zmiany z zewnątrz przechodzą przez skrzynkę, a wysyłka przez kolejkę, która sama ponawia próby.",
    steps: [
      "Otwórz **Integracje** i kliknij **Pobierz nowe zgłoszenia**.",
      "Otwórz **Źródła i propozycje** → **Propozycje**. Zgłoszenia z Jiry czekają tam obok propozycji AI.",
      "Jeśli zgłoszenia nie mają kroku procesu, kliknij **Zaproponuj kroki**. Najpierw dopasowuje je skrypt, AI dostaje tylko resztę.",
      "Wróć do **Integracje**, wybierz kartę **Confluence** i kliknij **Opublikuj w Confluence…**. Wybierz, co i gdzie opublikować, i kliknij **Opublikuj**.",
      "Zobacz **Kolejka wysyłki**: zadanie przechodzi z „w kolejce” na „wysłane”.",
    ],
    result: "Nowa strona jest na liście elementów w symulowanym Confluence, a zgłoszenia z Jiry czekają na decyzję.",
    tip: "Chcesz zobaczyć obsługę awarii? W karcie systemu użyj **Symuluj awarię**, wyślij coś i sprawdź kolejkę. Potem wyłącz awarię.",
  },
  {
    id: "cw-biblioteka",
    title: "Biblioteka i mapa powiązań",
    who: "Lider zespołu analityków",
    project: "KRED",
    time: "3 min",
    goal: "Skrypt sam znajduje reguły, które ktoś powtórzył w kilku storkach.",
    steps: [
      "Otwórz **Biblioteka** i rozwiń **Kandydaci do biblioteki**. Skrypt pokazuje powtórzone warunki, sprzeczne wartości i brakujące powiązania.",
      "Przy powtórzonym warunku kliknij **Zaproponuj treść (AI)**, a potem **Utwórz regułę z tej treści**. Formularz jest wypełniony; możesz go zapisać albo zamknąć.",
      "Przełącz na **Mapa powiązań**. Strzałka prowadzi od elementu zależnego do tego, od czego zależy.",
      "Najedź na węzeł, żeby wyróżnić jego powiązania, i kliknij go, żeby otworzyć szczegóły.",
    ],
    result: "Widzisz, które elementy są wspólne i co ucierpi przy ich zmianie. Elementy z projektów bez dostępu są wyszarzone i nie pokazują tytułu.",
  },
  {
    id: "cw-lider",
    title: "Praca lidera: pulpit, sprinty, koszt AI",
    who: "Lider zespołu analityków",
    project: "KRED",
    time: "4 min",
    goal: "Lider widzi terminy, obciążenie i blokady bez prowadzenia osobnego arkusza.",
    steps: [
      "Otwórz **Pulpit** i kliknij kafel, na przykład „Zbliża się termin”. Rozwija się lista storek z powodem.",
      "Otwórz **Zespół** → **Skład i role**. Lider dodaje osoby i zmienia role.",
      "Przejdź do **Sprinty**. Każdy ma daty, termin gotowości storek i stan policzony przez skrypt.",
      "Przejdź do **Szablony storek**. Szablon określa, co storka musi mieć, zanim trafi do weryfikacji.",
      "Otwórz **Zużycie AI** i **Historia**. W historii użyj filtra „tylko AI”.",
    ],
    result: "Terminy, obciążenie, zużycie AI i pełny ślad zmian są w aplikacji, policzone z tych samych danych.",
  },
  {
    id: "cw-admin",
    title: "Administracja i granice ról",
    who: "Administrator systemu",
    project: "—",
    time: "3 min",
    goal: "Administrator zarządza strukturą, ale nie widzi treści wymagań.",
    steps: [
      "Przełącz osobę na **Administrator systemu**. Otworzy się **Administracja**.",
      "W zakładce **Struktura** kliknij przestrzeń, projekt i proces. Po prawej są szczegóły, lider i kroki.",
      "Przejrzyj **Zespoły** i **Użytkownicy**. Konta zakłada tylko administrator.",
      "Przełącz się z powrotem na **Lider zespołu analityków**. Na liście projektów nie ma HIPO, bo lider nie należy do jego zespołu.",
    ],
    result: "Dostęp do treści wynika tylko z członkostwa w zespole projektu.",
    tip: "Niczego tu nie wycofuj ani nie usuwaj. Trwałego usunięcia nie da się cofnąć.",
  },
];

export const TROUBLE: [string, string][] = [
  ["Strona długo się ładuje", "Serwer się budzi. Poczekaj około minuty i odśwież."],
  ["Nie ma projektu na liście", "Wybrana osoba nie należy do jego zespołu. Przełącz osobę według tabeli powyżej."],
  ["Storka, reguła lub transkrypt wygląda inaczej niż w opisie", "Ktoś klikał wcześniej. Kroki działają tak samo na innej storce, innej kwocie i innym transkrypcie."],
  ["Przycisk zmiany statusu jest niedostępny", "Powód jest pod paskiem statusu: otwarte pytanie, niepotwierdzona zmiana albo brak względem szablonu."],
  ["„Limit darmowego AI na dziś wyczerpany”", "Dotyczy tylko HIPO. Popraw storkę ręcznie („Edytuj”) albo zrób krok w KRED. Limit wraca o godzinie podanej w komunikacie."],
  ["Akcja AI trwa długo albo kończy się błędem przeciążenia", "Darmowy model bywa zajęty. Odczekaj kilka minut i spróbuj raz jeszcze; każda próba liczy się do limitu."],
  ["„Dostosuj do zmiany (AI)” mówi, że zmiana nie dotyczy storki", "To poprawny wynik, gdy storka nie powtarza zmienionej wartości. Kliknij „Potwierdzam aktualność”."],
];
