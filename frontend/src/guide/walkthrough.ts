/**
 * Część I przewodnika: instrukcja dla osoby, która chce sama przeklikać system.
 *
 * Zasady (żeby instrukcja działała na każdej instalacji i po każdej osobie, która już klikała):
 * - wszystkie ćwiczenia idą na HIPO, na prawdziwym Gemini, Jirze i Confluence, spójnie z docs/oddanie/scenariusz-demo.md
 *   (decyzje Jakuba 2026-12-22 i 2026-12-26); KRED (symulacja) jest tylko wspomniany jako miejsce do swobodnego klikania;
 * - każde ćwiczenie podaje liczbę zapytań do Gemini (`cost`), a zapis do Jiry lub Confluence ma ostrzeżenie (`warning`);
 *   zmieniasz `cost` — popraw też sumę w `AI_BUDGET`; do Jiry pisze tylko ćwiczenie 3, do Confluence tylko 9;
 * - żadne ćwiczenie nie usuwa trwale danych;
 * - osoby: tylko takie, które mają tę samą rolę w danych startowych i na wersji demonstracyjnej;
 * - żadnych liczników i numerów, które zmieniają się od klikania; gdy ktoś był tu wcześniej, `tip` mówi, co zrobić.
 * Kroki przechodzi test `frontend/e2e/zzz-przewodnik-instrukcja.spec.ts`. Zmieniasz przycisk w aplikacji — popraw krok i test.
 * Tekst w **gwiazdkach** jest pogrubiony (nazwy przycisków i zakładek).
 */

/** Szkic do wklejenia w ćwiczeniu „Od notatki do zatwierdzonej storki” — wystarcza, żeby powstała kompletna storka. */
export const SKETCH = `Przypomnienie o brakujących dokumentach
Klient chce dostać przypomnienie o dokumentach do uzupełnienia
Chodzi o to, żeby zdążyć je dosłać przed terminem
Kontekst: wniosek hipoteczny jest już złożony, a analityk czeka na załączniki
- przypomnienie musi zawierać listę brakujących dokumentów
- jeśli wiadomość nie dojdzie, klient widzi przypomnienie w aplikacji`;

/** Rozmowa do wklejenia w ćwiczeniu „Własna ekstrakcja” — krótka, żeby zużyć mało tokenów. Osoby fikcyjne. */
export const MEETING_NOTE = `Marta Zielińska: Klient powinien widzieć status wniosku hipotecznego w bankowości elektronicznej.
Tomasz Wrona: Zgoda. Status musi się odświeżać po każdej decyzji analityka kredytowego.
Marta Zielińska: Czy przy zmianie statusu wysyłamy e-mail, czy SMS?
Tomasz Wrona: Tego jeszcze nie wiemy, trzeba zapytać Biznes.`;

export const START: string[] = [
  "Otwórz aplikację w drugiej karcie i zostaw tu instrukcję. Przewodnik jest zawsze pod linkiem w stopce.",
  "Gdy przeglądarka poprosi o logowanie, wpisz login i hasło, które dostajesz osobno. Pierwsze wejście może potrwać około minuty, bo darmowy serwer usypia bez ruchu.",
  "Na ekranie „Wybierz użytkownika” kliknij **Mateusz Nowak**. Później osobę zmieniasz w prawym górnym rogu: **Menu użytkownika** → lista „Przełącz użytkownika (tryb deweloperski)”. To zastępuje logowanie i pozwala zobaczyć system oczami każdej roli.",
  "Projekt zmieniasz na liście w nagłówku. Lista pokazuje tylko projekty, do których wybrana osoba ma dostęp.",
];

/** Osoby używane w instrukcji. */
export const PERSONAS: [string, string, string][] = [
  ["Mateusz Nowak", "HIPO, lider zespołu i procesu", "Wszystkie ćwiczenia poza ostatnim."],
  ["Administrator systemu", "struktura, bez dostępu do treści", "Ostatnie ćwiczenie: przestrzenie, zespoły i konta."],
];

export const PROJECTS: [string, string, string][] = [
  ["HIPO — Kredyt hipoteczny", "Ćwiczenia", "Działa na prawdziwym Gemini, Jirze i Confluence. Rób tylko kroki z instrukcji: modele mają dzienne limity, a wysyłka trafia do prawdziwych systemów."],
  ["KRED — Cyfrowy kredyt gotówkowy", "Swobodne klikanie", "Wszystko jest symulowane, także AI, więc nie pokazuje prawdziwego działania. Nic nie wychodzi na zewnątrz. Osoba: Lider zespołu analityków."],
];

/** Budżet zapytań — limity z planu darmowego Gemini ustawione na demo (stan na 2026-12-26). Suma pól `cost` ćwiczeń. */
export const AI_BUDGET: string[] = [
  "Krótka ścieżka zużywa **2 zapytania do Gemini**, a wszystkie ćwiczenia razem **5–6**: 1 do modelu średniego (limit 20 dziennie), 1–2 do dużego (limit 20) i 3 do małego (limit 500). W próbie na prawdziwych systemach 26 grudnia 2026 całość zużyła 6. Gdy model jest przeciążony albo zwróci błędny wynik, aplikacja ponawia próbę i licznik może wzrosnąć o kilka.",
  "Ile zostało, pokazuje **Zużycie AI** oraz znacznik „AI dziś” w panelu „Pomoc AI”. Limit odnawia się o 9:00.",
  "**Gdy limit się skończy**, akcja AI jest wyłączona z podaną godziną powrotu, a reszta aplikacji działa. Popraw storkę ręcznie i idź dalej albo wróć po odnowieniu limitu.",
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
  /** Ile zapytań do prawdziwego modelu zużywa ćwiczenie. */
  cost: string;
  /** Krok zapisuje coś w prawdziwym systemie. */
  warning?: string;
  goal: string;
  steps: string[];
  /** Tekst do wklejenia. */
  sample?: string;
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
      "Pracuj jako **Mateusz Nowak**. W zakładce **Proces** zobaczysz siedem kroków wniosku o kredyt hipoteczny i ich storki.",
      "Otwórz **Źródła i propozycje** i wybierz źródło **Warsztat HIPO: nieruchomość, wycena i LTV**. To rozmowa podzielona na wypowiedzi.",
      "Kliknij **Jak widzi model**. Nazwiska są zastąpione znacznikami, na przykład [OSOBA-1], zanim tekst trafi do AI.",
      "Rozwiń **Przebieg ustaleń**. Każda sprawa ma status (potwierdzone, otwarte, odrzucone), autora i cytat, na przykład próg LTV potwierdzony decyzją komitetu ryzyka.",
      "Niżej, w **Propozycje z tego źródła**, znajdź kartę „możliwa aktualizacja” reguły **R-H01** (maksymalny wskaźnik LTV). Karta pokazuje różnicę, cytat, status ustalenia i pewność odczytu.",
      "Kliknij przy niej **Akceptuj**.",
    ],
    result: "Reguła R-H01 ma nową wersję z progami 80% i 90%, a storka H-01, która z niej korzysta, trafiła do „Do aktualizacji”.",
    tip: "Propozycji R-H01 już nie ma? Ktoś zdecydował o niej wcześniej. Otwórz **Biblioteka** → **R-H01** → **Edytuj**, zmień próg (w tytule albo w treści) na inny, na przykład 80% na 75%, i kliknij **Zapisz**. Skutek jest ten sam.",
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
      "Kliknij **Dostosuj do zmiany (AI)** i poczekaj około minuty. To pierwsze zapytanie. Gdy zamkniesz kreator przed zapisem, kliknij jeszcze raz: wynik wróci z pamięci, bez nowego zapytania.",
      "Kreator pokazuje werdykt i propozycje „było → jest”. Przy każdej kliknij **Przyjmij**, popraw ją albo odrzuć, a potem kliknij **Zapisz**.",
      "Baner nadal czeka na człowieka. Kliknij **Potwierdzam aktualność**.",
      "Kliknij **Edytuj** i w panelu „Pomoc AI” wybierz **Scenariusze testowe (AI)**. To drugie zapytanie. Raport nie zmienia storki; wyjdź przez **Anuluj**.",
      "Otwórz **Biblioteka** → **R-H01** → **Wpływ zmiany** i kliknij **Komunikat o zmianie**. To gotowy tekst dla zespołu; liczy go skrypt i nikomu go nie wysyła.",
    ],
    result: "H-01 ma nową wersję z dopiskiem „zmiana z pomocą AI” i znika z listy „Do aktualizacji”. Zmieniła się treść zatwierdzonej storki, więc wróciła do statusu „do weryfikacji” (ADR-36): zatwierdzenie trzeba powtórzyć. Storka przekazana już do Jiry zostaje w swoim statusie.",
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
      "W zakładce **Proces** otwórz **H-01**. Po zmianie z ćwiczenia 2 storka jest „do weryfikacji”: kliknij **Zatwierdź** i **Potwierdź: zatwierdzona**. Dopiero zatwierdzoną można przekazać do realizacji. Jeśli ktoś przekazał ją wcześniej i ma status „przekazana do realizacji”, pomiń ten krok.",
      "Kliknij **Przekaż do Jiry**. Jeśli storka ma już zgłoszenie, zamiast tego może być widoczne **Wyślij zmiany do Jiry**: zaktualizuje istniejące, zamiast tworzyć nowe.",
      "Po kilku sekundach w panelu widać numer zgłoszenia i stan „zsynchronizowane”. Na tablicy obok klucza H-01 pojawia się ten sam numer z odnośnikiem do Jiry; klucz storki się nie zmienia.",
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
    result: "Widzisz projekt z prawdziwym modelem, Jirą i Confluence. O tym, czy projekt działa naprawdę, czy w symulacji, decyduje jeden przełącznik administratora.",
    tip: "Uruchomiona lokalnie aplikacja ma HIPO w symulacji i z mniejszą liczbą danych.",
  },
  {
    id: "cw-storka",
    title: "Od notatki do zatwierdzonej storki",
    who: "Mateusz Nowak",
    project: "HIPO",
    time: "5 min",
    cost: "1 zapytanie do Gemini (model mały)",
    goal: "Zobaczysz drogę nowej storki: AI pisze ze szkicu, człowiek decyduje, a skrypt pilnuje kompletności.",
    steps: [
      "W zakładce **Proces** kliknij **+ Dodaj user story**. Otworzy się kreator.",
      "W panelu „Pomoc AI” kliknij **Zredaguj ze szkicu**, wklej tekst poniżej i kliknij **Zredaguj storkę**. To jedyne zapytanie w tym ćwiczeniu.",
      "Pojawią się propozycje: tytuł, treść i kryteria akceptacji. Przeczytaj każdą i kliknij **Przyjmij**. Gdy coś nie pasuje, na przykład tytuł odbiega od szkicu, użyj **Popraw** → **Przyjmij poprawione**. Zmienia się tylko szkic po lewej, w bazie nie ma jeszcze nic.",
      "Zajrzyj do listy „Gotowość”: skrypt na bieżąco pokazuje, czego brakuje, żeby storkę oddać do weryfikacji.",
      "Kliknij **Zapisz**. Storka dostaje klucz i otwiera się jej panel.",
      "Kliknij **Do analizy**, a potem **Potwierdź: w analizie**. Każda zmiana statusu ma takie potwierdzenie z miejscem na komentarz.",
      "W ten sam sposób: **Przekaż do weryfikacji**, potem **Zatwierdź**.",
      "Posprzątaj, żeby w projekcie nie zbierały się takie same storki: **Do analizy**, a potem **Więcej** → **Anuluj storkę**.",
    ],
    sample: SKETCH,
    result: "Storka przeszła całą drogę do zatwierdzenia, a po sprzątaniu jest anulowana. Nie przekazuj jej do Jiry: wysyłkę pokazuje ćwiczenie 3. W zakładce **Historia zmian** widać każdy krok.",
    tip: "Jeśli „Przekaż do weryfikacji” jest niedostępne, pod statusem jest powód, na przykład brak kryterium albo pole „{do uzupełnienia}”, o którym szkic milczał. Kliknij **Edytuj**, uzupełnij i zapisz.",
  },
  {
    id: "cw-zmiana",
    title: "Zmiana pojęcia, od którego zależy kilka storek",
    who: "Mateusz Nowak",
    project: "HIPO",
    time: "4 min",
    cost: "0 zapytań do Gemini",
    goal: "To samo co w ćwiczeniu 2, ale jedna zmiana dotyka kilku storek naraz, a decyzję podejmuje sam człowiek.",
    steps: [
      "Otwórz **Biblioteka** i kliknij pojęcie **T-LTV** (wskaźnik LTV).",
      "Kliknij **Edytuj**, dopisz do treści jedno zdanie, na przykład „Wartość nieruchomości pochodzi z operatu.” (jeśli ktoś już je dopisał, zmień je albo usuń), i kliknij **Zapisz**.",
      "Zamknij panel i otwórz **Do aktualizacji**. Są tam wszystkie storki, które korzystają z tego pojęcia, między innymi **H-01** i **H-04**.",
      "Kliknij **H-04** i w żółtym banerze użyj **pokaż zmianę**. Zmiana nic w tej storce nie zmienia, więc kliknij **Potwierdzam aktualność**.",
      "Zrób to samo z **H-01**.",
    ],
    result: "Obie storki zniknęły z listy, a w ich historii jest ślad, kto i kiedy potwierdził aktualność.",
    tip: "Tu AI nie jest potrzebne: zależności liczy skrypt, a ocena należy do człowieka.",
  },
  {
    id: "cw-transkrypt",
    title: "Własna ekstrakcja z rozmowy",
    who: "Mateusz Nowak",
    project: "HIPO",
    time: "5 min",
    cost: "1–2 zapytania do Gemini (model duży)",
    goal: "Sam uruchomisz ekstrakcję na prawdziwym modelu i zobaczysz drogę od rozmowy do propozycji.",
    steps: [
      "Otwórz **Źródła i propozycje** i wybierz **Wklej tekst**.",
      "Wklej tekst poniżej, dopisz na końcu jedną własną wypowiedź, na przykład „Marta Zielińska: Status ma być widoczny także w aplikacji mobilnej.”, i kliknij **Dodaj źródło**. Zobaczysz rozmowę podzieloną na wypowiedzi.",
      "Kliknij **Jak widzi model**. Nazwiska są zastąpione znacznikami, na przykład [OSOBA-1], zanim tekst trafi do AI.",
      "Kliknij **Wyodrębnij propozycje**. Prawdziwy model pracuje zwykle około minuty, a przy przeciążeniu do kilku minut. Możesz w tym czasie przejść do ćwiczenia 8, wynik pojawi się sam.",
      "Otwórz swoje źródło („Transkrypt” z dzisiejszą datą). Pod **Propozycje z tego źródła** każda karta ma cytat, status ustalenia i pewność odczytu.",
      "Przy każdej zdecyduj, najpierw przy storkach, potem przy pytaniach do nich: **Akceptuj**, **Popraw i akceptuj** albo **Odrzuć** z powodem.",
    ],
    sample: MEETING_NOTE,
    result: "Zaakceptowana propozycja jest storką albo pytaniem do biznesu z cytatem z rozmowy. Jeśli podobna storka już jest, model może zaproponować jej aktualizację zamiast nowej. Odrzucona zostaje w historii z powodem.",
    tip: "Aplikacja nie przyjmie drugi raz tego samego tekstu, dlatego dopisujesz własną wypowiedź. Nie chcesz zużywać zapytania? Otwórz z listy źródło, które ktoś wkleił wcześniej.",
  },
  {
    id: "cw-pytania",
    title: "Pytania do biznesu",
    who: "Mateusz Nowak",
    project: "HIPO",
    time: "3 min",
    cost: "0 zapytań do Gemini",
    goal: "Otwarte pytanie blokuje zatwierdzenie storki, więc luki nie przechodzą do realizacji.",
    steps: [
      "Otwórz **Pytania**. To lista ze wszystkich storek; możesz ją zawęzić do adresata, na przykład Prawny.",
      "Otwórz **Proces**, wybierz storkę **H-02** i jej zakładkę **Pytania do biznesu**.",
      "Kliknij **+ Dodaj pytanie**, wpisz treść, zaznacz adresata i kliknij **Dodaj pytanie**.",
      "Pod pytaniem kliknij **+ dopisz odpowiedź / doprecyzowanie / notatkę** i zapisz odpowiedź.",
      "Ustaw status pytania na **zamknięte**.",
    ],
    result: "Pytanie ma wątek z odpowiedzią i nie blokuje już storki. Z odpowiedzi możesz jednym kliknięciem zrobić kryterium albo nową storkę.",
    tip: "W storce przekazanej, wstrzymanej lub anulowanej nie da się dodać pytania. Wybierz inną albo cofnij status.",
  },
  {
    id: "cw-integracje",
    title: "Zmiany z Jiry i publikacja w Confluence",
    who: "Mateusz Nowak",
    project: "HIPO",
    time: "5 min",
    cost: "0 zapytań do Gemini",
    warning: "Krok 5 zapisuje stronę w prawdziwym Confluence projektu HIPO. Zostaw domyślny wybór „Rejestr pytań do biznesu”: kolejna publikacja aktualizuje tę samą stronę, zamiast tworzyć nową.",
    goal: "Zmiany z zewnątrz przechodzą przez skrzynkę, a wysyłka przez kolejkę, która sama ponawia próby.",
    steps: [
      "Otwórz **Integracje** i kliknij **Sprawdź zmiany**. Aplikacja porównuje storki z prawdziwą Jirą; niczego tam nie zmienia.",
      "Kliknij **Pobierz nowe zgłoszenia**. Zgłoszenia, których nie ma w AWB, trafią do skrzynki. Jeśli wszystkie są już powiązane, zobaczysz, ile pominięto.",
      "Otwórz **Źródła i propozycje** → **Propozycje**. Zmiany z Jiry czekają tam obok propozycji AI (filtr pochodzenia: **Jira**). Pusta lista jest poprawna: od ostatniego sprawdzenia nikt nic nie zmienił.",
      "Wróć do **Integracje**, wybierz kartę **Confluence** i kliknij **Opublikuj w Confluence…**.",
      "Sprawdź wybór i kliknij **Opublikuj**.",
      "Zobacz **Kolejka wysyłki**: zadanie przechodzi z „w kolejce” na „wysłane”.",
    ],
    result: "Rejestr pytań jest stroną w Confluence, a na liście elementów ma odnośnik.",
    tip: "Gdy w skrzynce są zgłoszenia bez kroku procesu, widać przycisk **Zaproponuj kroki**. Najpierw dopasowuje je skrypt; reszta idzie do AI jednym dodatkowym zapytaniem (model mały).",
  },
  {
    id: "cw-biblioteka",
    title: "Biblioteka i mapa powiązań",
    who: "Mateusz Nowak",
    project: "HIPO",
    time: "3 min",
    cost: "1 zapytanie do Gemini (model mały)",
    goal: "Skrypt sam znajduje reguły, które ktoś powtórzył w kilku storkach.",
    steps: [
      "Otwórz **Biblioteka** i rozwiń **Kandydaci do biblioteki**. Skrypt pokazuje powtórzone warunki, sprzeczne wartości i brakujące powiązania.",
      "Przy powtórzonym warunku kliknij **Zaproponuj treść (AI)**, a potem **Utwórz regułę z tej treści**. Formularz jest wypełniony. Zamknij go przez **Anuluj**, żeby kandydat został dla następnej osoby.",
      "Przełącz na **Mapa powiązań**. Strzałka prowadzi od elementu zależnego do tego, od czego zależy.",
      "Najedź na węzeł, żeby wyróżnić jego powiązania, i kliknij go, żeby otworzyć szczegóły.",
    ],
    result: "Widzisz, które elementy są wspólne i co ucierpi przy ich zmianie. Elementy z projektów bez dostępu są wyszarzone i nie pokazują tytułu.",
    tip: "Nie ma przycisku „Zaproponuj treść (AI)”? Nikt teraz nie powtarza warunku w dwóch storkach albo ktoś zrobił już z niego regułę. Przejdź do mapy.",
  },
  {
    id: "cw-lider",
    title: "Praca lidera: pulpit, sprinty, koszt AI",
    who: "Mateusz Nowak",
    project: "HIPO",
    time: "4 min",
    cost: "0 zapytań do Gemini",
    goal: "Lider widzi terminy, obciążenie i blokady bez prowadzenia osobnego arkusza.",
    steps: [
      "Otwórz **Pulpit** i kliknij kafel z liczbą większą od zera, na przykład „Po terminie”. Rozwija się lista storek z powodem.",
      "Otwórz **Zespół** → **Skład i role**. Lider dodaje osoby i zmienia role.",
      "Przejdź do **Sprinty**. Każdy ma daty, termin gotowości storek i stan policzony przez skrypt.",
      "Przejdź do **Szablony storek**. Szablon określa, co storka musi mieć, zanim trafi do weryfikacji.",
      "Otwórz **Zużycie AI**: są tam Twoje zapytania z poprzednich ćwiczeń, z podziałem na modele. Niżej sekcja **AI Coach** podpowiada, co zespół może robić lepiej (liczy to skrypt). Przycisk **Podsumuj z AI** jest opcjonalny: to jedno zapytanie do mniejszego modelu.",
      "Otwórz **Historia** i użyj filtra „tylko AI”.",
    ],
    result: "Terminy, obciążenie, zużycie AI i pełny ślad zmian są w aplikacji, policzone z tych samych danych.",
    tip: "Tylko oglądaj: skład zespołu, sprinty i szablony są wspólne dla wszystkich, którzy przyjdą po Tobie.",
  },
  {
    id: "cw-admin",
    title: "Administracja i granice ról",
    who: "Administrator systemu",
    project: "—",
    time: "3 min",
    cost: "0 zapytań do Gemini",
    warning: "Tylko oglądaj. Niczego tu nie wycofuj ani nie usuwaj: trwałego usunięcia nie da się cofnąć.",
    goal: "Administrator zarządza strukturą, ale nie widzi treści wymagań.",
    steps: [
      "Przełącz osobę na **Administrator systemu**. Otworzy się **Administracja**.",
      "W zakładce **Struktura** kliknij przestrzeń, projekt i proces. Po prawej są szczegóły, lider i kroki.",
      "Przejrzyj **Zespoły** i **Użytkownicy**. Konta zakłada tylko administrator.",
      "Przełącz się z powrotem na **Mateusz Nowak**. Na liście projektów nie ma KRED, bo Mateusz nie należy do jego zespołu.",
    ],
    result: "Dostęp do treści wynika tylko z członkostwa w zespole projektu.",
  },
];

export const TROUBLE: [string, string][] = [
  ["Strona długo się ładuje", "Serwer się budzi. Poczekaj około minuty i odśwież."],
  ["Nie ma projektu na liście", "Wybrana osoba nie należy do jego zespołu. Przełącz osobę według tabeli powyżej."],
  ["Storka, reguła lub transkrypt wygląda inaczej niż w opisie", "Ktoś klikał wcześniej. Kroki działają tak samo na innej storce, innej wartości i innym źródle."],
  ["Przycisk zmiany statusu jest niedostępny", "Powód jest pod paskiem statusu: otwarte pytanie, niepotwierdzona zmiana albo brak względem szablonu."],
  ["„Limit darmowego AI na dziś wyczerpany”", "Popraw storkę ręcznie („Edytuj”) i idź dalej. Limit wraca o godzinie podanej w komunikacie, osobno dla każdego modelu."],
  ["Akcja AI trwa długo albo kończy się błędem przeciążenia", "Darmowy model bywa zajęty. Odczekaj kilka minut i spróbuj raz jeszcze; każda próba liczy się do limitu."],
  ["„Dostosuj do zmiany (AI)” mówi, że zmiana nie dotyczy storki", "To poprawny wynik, gdy storka nie powtarza zmienionej wartości. Kliknij „Potwierdzam aktualność”."],
];
