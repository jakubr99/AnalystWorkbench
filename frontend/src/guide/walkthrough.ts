/**
 * Część I przewodnika: instrukcja dla osoby, która chce sama przeklikać system.
 *
 * Zasady (żeby instrukcja działała na każdej instalacji i po każdej osobie, która już klikała):
 * - klikamy na KRED (symulacja), HIPO tylko oglądamy (prawdziwe systemy i dzienne limity modeli);
 * - osoby: tylko takie, które mają tę samą rolę w danych startowych i na wersji demonstracyjnej;
 * - żadnych liczników i numerów, które zmieniają się od klikania; ćwiczenie tworzy własną storkę.
 * Kroki przechodzi test `frontend/e2e/przewodnik-instrukcja.spec.ts`. Zmieniasz przycisk w aplikacji — popraw krok i test.
 * Tekst w **gwiazdkach** jest pogrubiony (nazwy przycisków i zakładek).
 */

/** Szkic do wklejenia w ćwiczeniu 1 — wystarcza, żeby powstała kompletna storka. */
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
  ["Lider zespołu analityków", "KRED, lider zespołu", "Wykonujesz wszystkie ćwiczenia, które coś zmieniają."],
  ["Mateusz Nowak", "HIPO, lider zespołu i procesu", "Oglądasz pełny projekt na prawdziwych systemach."],
  ["Administrator systemu", "struktura, bez dostępu do treści", "Oglądasz przestrzenie, zespoły i konta."],
];

export const PROJECTS: [string, string, string][] = [
  ["KRED — Cyfrowy kredyt gotówkowy", "Klikaj śmiało", "Jira, Confluence, Teams i AI są symulowane. Nic nie wychodzi na zewnątrz i nic nie kosztuje. Pod nagłówkiem widać pasek „Tryb symulacji”."],
  ["HIPO — Kredyt hipoteczny", "Tylko oglądaj", "Działa na prawdziwym Gemini, Jirze i Confluence. Modele mają małe dzienne limity, a wysyłka trafia do prawdziwej Jiry."],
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
  goal: string;
  steps: string[];
  sketch?: boolean;
  result: string;
  tip?: string;
}

export const EXERCISES: Exercise[] = [
  {
    id: "cw-storka",
    title: "Od notatki do zgłoszenia w Jirze",
    who: "Lider zespołu analityków",
    project: "KRED",
    time: "5 min",
    quick: true,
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
    title: "Zmiana reguły i jej skutki",
    who: "Lider zespołu analityków",
    project: "KRED",
    time: "5 min",
    quick: true,
    goal: "Najważniejszy pomysł projektu: zmiana jednej reguły sama wskazuje wszystkie storki, które trzeba sprawdzić.",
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
    title: "Od spotkania do propozycji",
    who: "Lider zespołu analityków",
    project: "KRED",
    time: "5 min",
    quick: true,
    goal: "Z zapisu rozmowy powstają propozycje z cytatami. Nic nie trafia do wymagań bez decyzji.",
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
    id: "cw-hipo",
    title: "Pełny projekt na prawdziwych systemach",
    who: "Mateusz Nowak",
    project: "HIPO",
    time: "5 min",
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
  ["„Limit darmowego AI na dziś wyczerpany”", "Dotyczy tylko HIPO. Limit wraca o godzinie podanej w komunikacie, a KRED działa bez limitu."],
  ["„Dostosuj do zmiany (AI)” mówi, że zmiana nie dotyczy storki", "To poprawny wynik, gdy storka nie powtarza zmienionej wartości. Kliknij „Potwierdzam aktualność”."],
];
