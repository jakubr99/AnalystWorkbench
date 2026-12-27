/** Treść przewodnika (/przewodnik): streszczenie i część II (dokumentacja). Część I to `walkthrough.ts`, tabele szczegółowe
 * `reference.ts`. Zmieniaj razem z funkcją, której dotyczy. Źródła: docs/analyst-workbench.md i docs/dev/. */

export interface SectionGroup {
  title: string;
  items: { id: string; title: string }[];
}

/** Spis treści w trzech grupach; ćwiczenia dopisuje strona z `walkthrough.ts`. */
export const SECTIONS: SectionGroup[] = [
  { title: "Na początek", items: [{ id: "streszczenie", title: "Streszczenie" }] },
  {
    title: "Część I. Instrukcja",
    items: [
      { id: "start", title: "Zanim zaczniesz" },
      { id: "cwiczenia", title: "Ćwiczenia krok po kroku" },
      { id: "problemy", title: "Gdy coś wygląda inaczej" },
    ],
  },
  {
    title: "Część II. Dokumentacja",
    items: [
      { id: "cel", title: "1. Cel i problem" },
      { id: "koncepcja", title: "2. Koncepcja" },
      { id: "moduly", title: "3. Ekrany i funkcje" },
      { id: "przeplywy", title: "4. Statusy i powiązania" },
      { id: "role", title: "5. Role i uprawnienia" },
      { id: "ai", title: "6. AI i bezpieczeństwo" },
      { id: "integracje", title: "7. Integracje" },
      { id: "architektura", title: "8. Architektura" },
      { id: "dane", title: "9. Model danych" },
      { id: "api", title: "10. API i konfiguracja" },
      { id: "adr", title: "11. Decyzje (ADR)" },
      { id: "jakosc", title: "12. Jakość i testy" },
      { id: "iteracje", title: "13. Iteracje i plan" },
      { id: "slownik", title: "14. Słownik" },
    ],
  },
];

/** Streszczenie dla osoby oceniającej projekt: co to jest, co działa, w jakiej skali. */
export const SUMMARY = {
  what: "Analyst Workbench (AWB) to aplikacja webowa dla analityka biznesowo-systemowego. Storki, reguły, pojęcia i pytania są w niej połączone ze sobą i z krokami procesu. Gdy zmieni się reguła, aplikacja sama wskazuje storki, które trzeba sprawdzić. AI czyta transkrypty, pisze i ocenia storki, proponuje pytania i testy, ale niczego nie zapisuje bez decyzji człowieka.",
  highlights: [
    ["Żywy model wymagań", "Każda zmiana reguły lub pojęcia trafia do „Do aktualizacji” we wszystkich zależnych storkach. Liczy to skrypt, nie AI."],
    ["Od spotkania do storki", "Transkrypt zamienia się w propozycje z cytatami. Analityk przyjmuje, poprawia albo odrzuca każdą z nich."],
    ["AI pod kontrolą", "Dane osobowe są maskowane, wynik sprawdza skrypt, a zużycie i limity widać w aplikacji. Dostawcę można wymienić."],
    ["Jira i Confluence", "Zmiany z systemów przechodzą przez skrzynkę, a wysyłka przez kolejkę z ponawianiem. Działa na prawdziwym Atlassian Cloud i w symulacji."],
    ["Praca zespołu", "Role w projekcie, sprinty, terminy, pulpit lidera i pełna historia zmian."],
  ] as [string, string][],
  numbers: [
    ["18", "iteracji, każda od bazy do ekranu, z testami i osobnym pull requestem"],
    ["35", "decyzji architektonicznych (ADR)"],
    ["9", "skilli operacji AI w repozytorium"],
    ["≈330", "testów backendu na prawdziwym PostgreSQL"],
    ["≈120", "scenariuszy testowych w przeglądarce"],
  ] as [string, string][],
  outOfScope: "Poza zakresem oddania: tryb MCP, kontrola spójności całego procesu przez AI, eksport i diagramy, pełny AI Coach (biblioteka promptów, raport tygodniowy), logowanie firmowe (SSO) i wdrożenie u klienta.",
};

export const PROBLEMS: [string, string, string][] = [
  ["P1", "Luki w pytaniach do biznesu", "Brakujące scenariusze wyjątków i aspekty regulacyjne wychodzą na jaw dopiero w developmencie lub testach — rework i opóźnienia."],
  ["P2", "Dezaktualizacja storek", "Reguły i procesy się zmieniają, storki nie — zespół implementuje i testuje według nieaktualnej specyfikacji."],
  ["P3", "Zła kolejność realizacji", "Storki planowane bez uwzględnienia procesu i zależności — blokady w sprincie, obejścia, dług techniczny."],
  ["P4", "Obszar rozbity między analityków", "Ten sam obszar (np. limity, zgody) opisany różnym językiem — duplikaty i sprzeczne reguły wychodzące na integracji."],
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
  /** Gdzie to jest w aplikacji. */
  where: string;
  text: string;
  points: string[];
  img?: string;
  /** Czy ekran korzysta z modelu językowego lub systemów zewnętrznych. */
  state: string;
}

/** Stan modułów M0–M10 z dokumentu głównego (sekcja 4) — co faktycznie działa w aplikacji. */
export const MODULE_STATE: [string, string, string, string][] = [
  ["M0", "Projekty i procesy", "działa", "Przestrzenie, projekty, procesy z krokami, zespoły, role, administrator; wycofywanie i trwałe usuwanie struktury."],
  ["M1", "Zasilanie", "działa (część w symulacji)", "Pliki TXT, MD, VTT, SRT i wklejony tekst; Jira i Confluence w symulacji albo — po przełączeniu projektu przez administratora — na Atlassian Cloud (iteracja 15), Teams w symulacji; DOCX, PDF, BPMN, CSV — po oddaniu."],
  ["M2", "Discovery", "działa", "Pytania do biznesu, propozycje pytań z transkryptów i „Zaproponuj pytania (AI)” do storki: luki oraz obszary do potwierdzenia z Compliance i Prawnym (iteracja 17)."],
  ["M3", "Quality", "działa", "Ocena storki (skrypt + AI), podpowiedzi na żywo, bramka gotowości, szablony wymuszane; scenariusze testowe z kryteriów (iteracja 17); ocena skilli skryptem na przykładach."],
  ["M4", "Consistency", "działa częściowo", "Kandydaci do biblioteki ze skryptu i „Zaproponuj treść (AI)” reguły z kandydata (iteracja 17); pełna kontrola spójności procesu — przykład skilla i ocena skryptem."],
  ["M5", "Proces i zależności", "działa", "Graf i mapa powiązań, kolejność realizacji, sprinty i pulpit lidera, podpowiedź kroku dla zgłoszeń z Jiry (iteracja 17)."],
  ["M6", "Aktualność", "działa", "Podejrzane powiązania, „Do aktualizacji” z „Dostosuj do zmiany (AI)”, analiza wpływu zmiany i „Komunikat o zmianie” dla zespołu (iteracja 18)."],
  ["M7", "Diagramy i eksport", "poza zakresem", "Mermaid, Markdown i CSV są w prototypie; w aplikacji jest mapa powiązań i raport scenariuszy testowych do pobrania (.md), eksport — po oddaniu."],
  ["M8", "Historia", "działa", "Oś zdarzeń z filtrem człowiek/AI, wersje i historia zmian storki."],
  ["M9", "Dashboard zużycia AI", "działa", "Tokeny, koszt, akceptacja propozycji, limity i routing modeli."],
  ["M10", "AI Coach", "działa częściowo", "Porady liczone skryptem w panelu „Zużycie AI” i „Podsumuj z AI” na żądanie — jedno zapytanie do mniejszego modelu (ADR-40). Prompt lint, biblioteka promptów i raport tygodniowy — po oddaniu."],
];

export const MODULES: Module[] = [
  {
    id: "tablica", name: "Proces", where: "Proces", state: "bez AI", img: "tablica",
    text: "Główny ekran projektu: storki ułożone według kroków procesu.",
    points: [
      "Trzy widoki: Kroki procesu, Sprinty i Linia procesu.",
      "Kafle prowadzą do storek bez kroku, otwartych pytań, elementów do aktualizacji i biblioteki. Chipy filtrują po statusie, „Moje storki” i wyszukiwarka (klucz storki, klucz z Jiry albo tytuł) zawężają tablicę.",
      "Storka połączona z Jirą zachowuje swój klucz, a obok widać klucz zgłoszenia (np. H-01 · HIPO-19) z odnośnikiem do Jiry (ADR-39).",
      "Karta storki pokazuje klucz, status, właściciela, liczbę kryteriów (AC), wersję, sprint, termin i otwarte pytania.",
      "„+ Dodaj user story” otwiera kreator, także z ustawionym od razu krokiem.",
      "„Edytuj kroki” widzi administrator i lider tego procesu. Kroku z przypiętymi storkami nie da się usunąć.",
    ],
  },
  {
    id: "panel", name: "Panel storki", where: "kliknięcie storki lub elementu biblioteki", state: "bez AI", img: "panel",
    text: "Szczegóły elementu wysuwają się z prawej strony, bez opuszczania ekranu.",
    points: [
      "Góra: status z dostępnymi przejściami, krok, sprint, termin, właściciel i powiązanie z Jirą. Gdy przejście jest zablokowane, widać powód.",
      "Powiązania: lista i mapa, dodawanie i usuwanie relacji; usunięcie można od razu cofnąć („Cofnij”).",
      "Pytania do biznesu, Historia zmian („było → jest”; w Wersjach porównanie z bieżącą i „Przywróć tę wersję”) i Wpływ zmiany (co zależy od tego elementu).",
      "Notatki zespołu nie zmieniają wersji. „Kopiuj link” daje adres otwierający ten element.",
      "Punkt kryteriów można wydzielić jako regułę w bibliotece.",
    ],
  },
  {
    id: "kreator", name: "Kreator storki", where: "+ Dodaj user story albo Edytuj", state: "bez AI", img: "kreator",
    text: "Osobna strona do pisania storki: treść, kryteria, szablon, krok, właściciel, sprint i termin.",
    points: [
      "Edytor ma nagłówki, listy, tabele i grafiki (do 2 MB).",
      "Wpisanie # wstawia odwołanie do reguły, pojęcia lub innej storki i proponuje powiązanie.",
      "Szkic zapisuje się w przeglądarce, więc odświeżenie strony nie kasuje pracy.",
      "Klucz jest podpowiadany według przedrostka używanego w projekcie, na przykład H- w HIPO.",
      "Z odpowiedzi na pytanie do biznesu można dopisać kryterium albo utworzyć nową storkę.",
    ],
  },
  {
    id: "podpowiedzi", name: "Gotowość i podpowiedzi", where: "prawa strona kreatora", state: "bez AI", img: "podpowiedzi",
    text: "Skrypt na bieżąco sprawdza pisaną storkę. Lista „Gotowość” to dokładnie te warunki, które potem blokują przekazanie do weryfikacji.",
    points: [
      "Uwagi: słowa niejednoznaczne („szybko”), brak wartości mierzalnej, brak scenariusza negatywnego, za dużo kryteriów.",
      "Powiązania: „ten warunek wygląda jak R-01”, z ostrzeżeniem, gdy wartości się różnią.",
      "Podobne storki i otwarte pytania z tego samego kroku.",
    ],
  },
  {
    id: "pomoc-ai", name: "Pomoc AI: pisanie i ocena", where: "kreator, panel „Pomoc AI”", state: "AI", img: "pomoc-ai",
    text: "Akcje uruchamiane kliknięciem. Wynik to propozycje „było → jest”, które zmieniają tylko szkic.",
    points: [
      "Zredaguj ze szkicu: notatka lub mail zamienia się w storkę według szablonu. Czego brakuje, zostaje w nawiasach {…}.",
      "Uzupełnij kryteria: scenariusze negatywne, brzegowe i wynikające z reguł. Kryterium bez źródła jest oznaczone jako założenie.",
      "Oceń storkę (AI): punkty liczy skrypt, a model ocenia tylko to, czego skrypt nie potrafi, na przykład testowalność i wartość biznesową.",
      "Dostosuj do zmiany (AI): pojawia się, gdy zmienił się powiązany element.",
      "„Jak widzi model” pokazuje zamaskowane wejście bez wysyłania zapytania. Przy akcji widać model i licznik zapytań.",
    ],
  },
  {
    id: "operacje-ai", name: "Pomoc AI: pytania i testy", where: "kreator, panel „Pomoc AI”", state: "AI", img: "operacje-ai",
    text: "Trzy akcje, które pomagają znaleźć luki i przygotować testy. Działają na zapisanej storce.",
    points: [
      "Zaproponuj pytania (AI): czego storka nie rozstrzyga i kogo zapytać. „Dodaj do pytań” przenosi pytanie do storki.",
      "Obszary do potwierdzenia (AI): pytania do Compliance, Prawnego, Bezpieczeństwa i Ryzyka, bez przesądzania treści przepisów.",
      "Scenariusze testowe (AI): raport Zakładając / Gdy / Wtedy z odwołaniem do kryterium, do skopiowania albo pobrania jako .md.",
    ],
  },
  {
    id: "szablony", name: "Szablony storek", where: "Zespół → Szablony storek", state: "bez AI", img: "szablony",
    text: "Szablon daje szkielet treści i warunki, które storka musi spełnić przed weryfikacją.",
    points: [
      "Warunki: forma „Jako… chcę… aby…”, wymagane sekcje, liczba kryteriów, scenariusz negatywny, minimalna długość.",
      "Szablony są wspólne dla przestrzeni, a zmienia je lider zespołu.",
      "Wycofany szablon znika z listy wyboru, ale storki, które go użyły, zachowują swoje warunki.",
    ],
  },
  {
    id: "pytania", name: "Pytania do biznesu", where: "Pytania oraz zakładka w storce", state: "bez AI", img: "pytania",
    text: "Każde pytanie należy do storki, a ekran zbiera je z całego projektu, na przykład przed warsztatem.",
    points: [
      "Pytanie ma adresatów ze słownika, priorytet, status i wątek: odpowiedź biznesu, doprecyzowanie, notatka.",
      "Niezamknięte pytanie blokuje zatwierdzenie storki.",
      "Filtry: status, adresat i tekst.",
    ],
  },
  {
    id: "aktualnosc", name: "Do aktualizacji", where: "Do aktualizacji oraz baner w storce", state: "bez AI", img: "aktualnosc",
    text: "Lista elementów, które zależą od czegoś, co się zmieniło.",
    points: [
      "Baner w storce pokazuje, co się zmieniło, z widokiem „pokaż zmianę”.",
      "Sprawę zamyka „Potwierdzam aktualność”. Sama edycja storki nie wystarcza, bo człowiek ma świadomie potwierdzić, że sprawdził zmianę.",
      "Można potwierdzić kilka elementów naraz; każdy dostaje osobny wpis w historii.",
      "Dopóki storka czeka, nie da się jej zatwierdzić.",
    ],
  },
  {
    id: "komunikat", name: "Komunikat o zmianie", where: "element → Wpływ zmiany", state: "bez AI", img: "komunikat",
    text: "Gotowy tekst do wysłania zespołowi po zmianie reguły lub pojęcia.",
    points: [
      "Zawiera temat, „Było / Jest”, listę storek do przejrzenia i ich właścicieli.",
      "Aplikacja nie wysyła go sama. „Kopiuj komunikat” i wklej do swojego kanału.",
      "Elementy z projektów, do których nie masz dostępu, są tylko policzone.",
    ],
  },
  {
    id: "biblioteka", name: "Biblioteka", where: "Biblioteka", state: "bez AI, treść reguły opcjonalnie z AI", img: "biblioteka",
    text: "Reguły, pojęcia, wymagania niefunkcjonalne, komponenty, obiekty danych i decyzje, z których korzysta wiele storek.",
    points: [
      "Lista według kategorii, z filtrem typu i liczbą elementów, które z danego korzystają.",
      "Kandydaci do biblioteki: skrypt znajduje powtórzone warunki, sprzeczne wartości i brakujące powiązania.",
      "Z kandydata powstaje reguła powiązana ze storkami. Treść może zaproponować AI.",
      "Zakres elementu to projekt albo cała przestrzeń. Zmienia go lider zespołu.",
      "Odrzucona sugestia znika tylko u osoby, która ją odrzuciła. Lider widzi wszystkie odrzucenia.",
    ],
  },
  {
    id: "mapa", name: "Mapa powiązań", where: "Biblioteka → Mapa powiązań", state: "bez AI", img: "mapa",
    text: "Graf storek i biblioteki. Strzałka prowadzi od elementu zależnego do tego, od czego zależy.",
    points: [
      "Filtry typu, procesu i „tylko do aktualizacji”, wyszukiwanie węzła.",
      "Najechanie wyróżnia powiązania, kliknięcie otwiera panel.",
      "Podejrzane powiązania, czyli takie, których cel się zmienił, mają inny kolor.",
    ],
  },
  {
    id: "zrodla", name: "Źródła", where: "Źródła i propozycje → Źródła", state: "AI", img: "zrodla",
    text: "Transkrypty i dokumenty, z których powstają propozycje.",
    points: [
      "Przed zapisem widać podgląd: format, mówców, osoby do zamaskowania i ostrzeżenia. Pominiętą osobę można dopisać ręcznie.",
      "Ten sam plik można dodać tylko raz. Oryginał nie jest przechowywany, zostają wypowiedzi z mówcą i czasem.",
      "Przed uruchomieniem widać szacunek tokenów i kosztu.",
      "Przebieg ustaleń pokazuje, kto i kiedy zmienił stanowisko w danej sprawie.",
      "Skrypt podpowiada sprawy otwarte, do których nie powstała żadna propozycja. Transkrypty testowe mają dodatkowo ocenę jakości wyniku.",
    ],
  },
  {
    id: "propozycje", name: "Skrzynka propozycji", where: "Źródła i propozycje → Propozycje", state: "AI i systemy zewnętrzne", img: "propozycje",
    text: "Jedno miejsce decyzji o wszystkim, co nie pochodzi od człowieka: wynikach AI i zmianach z Jiry lub Confluence.",
    points: [
      "Rodzaje: nowy element, zmiana istniejącego i pytanie do biznesu.",
      "Każda propozycja AI ma cytat ze źródła, status ustalenia i osobno pewność odczytu.",
      "Decyzje: Akceptuj, Popraw i akceptuj, Odrzuć z powodem. Można decydować o kilku naraz — krok i storka wybrane na kartach idą razem z decyzją, a karta z błędem zostaje zaznaczona z opisem, bez blokowania pozostałych.",
      "Pytanie, którego AI nie przypisało do storki, ma na karcie listę storek do wyboru. Filtr „Typ → Pytanie” pokazuje same pytania, a „Zwiń karty” zostawia nagłówki.",
      "Zmiana storki pokazuje tylko różnice. Jeśli element zmienił się w międzyczasie (np. przyjęto inną propozycję), akceptacja przenosi na aktualną wersję tylko zmiany tej propozycji.",
      "Ta sama storka z dwóch źródeł (np. transkrypt i Jira) ma ostrzeżenie „Podobna propozycja czeka”.",
      "Zaproponuj kroki przypisuje krok procesu zgłoszeniom z Jiry.",
    ],
  },
  {
    id: "pochodzenie", name: "Pochodzenie", where: "panel storki", state: "bez AI", img: "pochodzenie",
    text: "Odpowiedź na pytanie „skąd to wiemy?”.",
    points: [
      "Pokazuje źródło, cytat z rozmowy oraz osobę, która przyjęła propozycję, i datę.",
      "W historii zmiany zrobione z propozycji AI mają osobny znacznik.",
    ],
  },
  {
    id: "integracje", name: "Integracje", where: "Integracje", state: "systemy zewnętrzne", img: "integracje",
    text: "Wymiana danych z Jirą, Confluence i Teams. Zasady są w rozdziale 7.",
    points: [
      "Pobieranie nowych zgłoszeń i sprawdzanie zmian w powiązanych elementach.",
      "Lista powiązań: „Do podjęcia” i zsynchronizowane, z historią synchronizacji.",
      "Kolejka wysyłki ze stanem każdego zadania i „Ponów teraz”.",
      "Podgląd elementów systemu, publikacja w Confluence, a w symulacji także awaria i przywrócenie danych.",
    ],
  },
  {
    id: "planowanie", name: "Pulpit", where: "Pulpit", state: "bez AI", img: "planowanie",
    text: "Odpowiada na cztery pytania: co się spóźnia, kto ma za dużo pracy, gdzie praca stoi i co jest niespójne.",
    points: [
      "Kafel rozwija listę storek z powodem, dla którego się na niej znalazły.",
      "Obciążenie analityków z limitem pracy w toku i liczbą storek na najbliższe sprinty.",
      "Pytania blokujące terminy, zależności w złej kolejności, storki długo czekające na aktualizację.",
      "Lider zespołu widzi cały projekt, lider procesu swój proces, a analityk „Moje terminy”.",
    ],
  },
  {
    id: "sprinty", name: "Sprinty", where: "Zespół → Sprinty", state: "bez AI", img: "sprinty",
    text: "Sprinty projektu z datami i celem oraz termin, na który storki mają być gotowe.",
    points: [
      "Termin gotowości to początek sprintu minus bufor w dniach roboczych. Ręcznie wpisany termin ma pierwszeństwo.",
      "Można dodać jeden sprint albo kilka kolejnych. Daty nie mogą na siebie zachodzić.",
      "Zamyka lider. O każdej niegotowej storce decyduje osobno: następny sprint albo bez sprintu.",
      "Ustawienia: długość sprintu, bufor, próg „zbliża się termin” i limit storek w toku.",
    ],
  },
  {
    id: "zespol", name: "Zespół", where: "Zespół → Skład i role", state: "bez AI", img: "zespol",
    text: "Osoby w projekcie, ich role i liderzy procesów.",
    points: [
      "Lider dodaje osoby z listy kont i zmienia role. Zespół musi mieć co najmniej jednego lidera.",
      "Osoby prowadzącej proces nie można usunąć ani obniżyć jej roli poniżej analityka.",
    ],
  },
  {
    id: "zuzycie-ai", name: "Zużycie AI", where: "Zużycie AI", state: "bez AI", img: "zuzycie-ai",
    text: "Ile zapytań poszło do których modeli, ile to kosztowało i czy propozycje się przydały.",
    points: [
      "Limity na dziś i model dla każdego rodzaju operacji.",
      "Koszt faktyczny oraz szacunek dla darmowego planu, gdyby był płatny.",
      "Odsetek przyjętych propozycji, osobno ze źródeł i z kreatora.",
      "Nieudane próby są liczone osobno. Administrator widzi liczby bez tytułów storek.",
      "AI Coach: porady liczone skryptem z operacji AI projektu (często odrzucane propozycje, ta sama operacja wiele razy, błędy, limit dnia, pełna skrzynka) — bez modelu. „Podsumuj z AI” wysyła jedno zapytanie do mniejszego modelu: 2–4 zdania i najwyżej 3 kroki, każdy z kodem porady. Te same porady → wynik z pamięci.",
    ],
  },
  {
    id: "historia", name: "Historia", where: "Historia", state: "bez AI", img: "historia",
    text: "Pełny dziennik: kto, co i kiedy zmienił, z rozróżnieniem człowieka, AI, importu i systemu.",
    points: [
      "Filtry osoby, rodzaju zmiany, dat i tekstu przeszukują cały dziennik, nie tylko wczytaną stronę. „Tylko ten projekt” (domyślnie włączone) chowa wpisy innych projektów przestrzeni. „rozwiń” pokazuje wartości przed zmianą i po niej.",
      "Wpisów nie można zmienić ani usunąć. Pilnuje tego sama baza danych.",
    ],
  },
  {
    id: "admin", name: "Administracja", where: "menu użytkownika → Administracja", state: "bez AI", img: "admin",
    text: "Struktura, zespoły i konta. Administrator nie widzi treści wymagań.",
    points: [
      "Struktura: drzewo Przestrzeń → Projekt → Proces, zespół projektu, lider i kroki procesu, tryb i ustawienia integracji.",
      "Zespoły: zakładanie, lider i skład. Użytkownicy: konta zakłada tylko administrator. Osobę, która już pracowała, dezaktywuje się zamiast usuwać.",
      "„Wycofaj” ukrywa element i można to cofnąć.",
      "„Usuń przestrzeń / projekt / proces” działa trwale. Okno pokazuje, co zniknie, i wymaga przepisania nazwy.",
      "Zespoły, konta, zgłoszenia w Jirze i strony w Confluence zostają. Usunięcie jest zablokowane w trakcie operacji AI lub wysyłki, a ślad zostaje na liście „Trwale usunięte”.",
    ],
  },
];

export const ROLES: [string, string, string][] = [
  ["Czytelnik", "Przegląda procesy, storki, bibliotekę, pytania i historię.", "Nie zmienia treści."],
  ["Kontrybutor", "Dodaje notatki i wpisy w wątkach pytań. Zatwierdza storki czekające na weryfikację albo odsyła je do poprawy (np. właściciel produktu, architekt).", "Nie edytuje storek i nie zmienia pozostałych statusów."],
  ["Analityk", "Tworzy i edytuje storki w kreatorze (z szablonem) i bibliotekę, zmienia statusy, zadaje pytania, obsługuje „Do aktualizacji”, przypisuje storce sprint i termin gotowości; na pulpicie widzi „Moje terminy”.", "Nie zmienia składu zespołu."],
  ["Lider zespołu", "Wszystko co analityk, plus skład zespołu (osoby z listy kont), role jego członków, zakres elementów biblioteki (proces → projekt → przestrzeń), szablony storek przestrzeni, sprinty projektu (w tym zamknięcie sprintu) i pełny pulpit lidera.", "Nie zakłada przestrzeni, projektów ani zespołów."],
  ["Lider procesu", "Członek zespołu projektu prowadzący proces; zmienia kroki tylko swojego procesu i widzi propozycje do biblioteki ze storek tego procesu, a pulpit lidera tylko dla storek swojego procesu. Dopóki prowadzi proces, nie można go usunąć z zespołu ani obniżyć mu roli poniżej analityka.", "Nie jest osobnym kontem ani rolą w zespole — to analityk (lub lider zespołu) przypisany do procesu; wskazanie nie daje uprawnień lidera zespołu (ADR-28)."],
  ["Administrator systemu", "Zakłada konta użytkowników (panel „Użytkownicy”: dodanie, dezaktywacja, usunięcie konta bez śladów), przestrzenie, projekty, procesy i zespoły, wskazuje liderów. Może je wycofać albo trwale usunąć (ADR-35).", "Celowo nie ma dostępu do treści wymagań."],
];

export const DATA_GROUPS: [string, string][] = [
  ["Struktura", "workspaces → projects → processes → process_steps; sprints; users, teams, team_members, memberships (pochodne od zespołów projektów)."],
  ["Treść", "artifacts (stan bieżący węzła) i artifact_versions (treść w wersjach), artifact_notes, files (grafiki w bazie)."],
  ["Graf", "relations (source → target, typ, status ok/suspect, wersja celu w chwili powiązania)."],
  ["Pytania", "story_questions i question_entries (wątek)."],
  ["Szablony", "story_templates (szablony storek przestrzeni); storka wskazuje szablon w attributes.template_id swojej wersji."],
  ["Źródła i AI", "sources, source_fragments, ai_operations (rejestr i kolejka zadań), proposals; artifact_versions.proposal_id wskazuje pochodzenie wersji. Status ustalenia, cytaty przy kryteriach, przebieg ustaleń i ocena są zapisane w polach JSON (payload propozycji, result_summary operacji) — bez nowych tabel."],
  ["Integracje", "external_links, integration_outbox (kolejka wysyłki), ustawienia integracji projektu, mock_external_records, mock_system_state (symulacja); tryb integracji i klucz projektu w Jirze w ustawieniach projektu (bez nowej tabeli)."],
  ["Audyt", "audit_events — tylko do dopisywania (wyzwalacz blokuje UPDATE/DELETE); deleted_objects pamięta, do którego projektu należały trwale usunięte elementy."],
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
  ["Pomiar na prawdziwym Gemini (2026-12-26)", "Każdy z 10 rodzajów akcji AI działa na prawdziwym Gemini. Na zestawie testowym (transkrypty 07–09) duży model gemini-3.8-flash ma 88% trafności ekstrakcji, a mały gemini-3.5-flash-lite 75%, więc ekstrakcja zostaje na dużym modelu, a mały robi szkice, scenariusze i kroki. Ryzyka: jeden przebieg to próbka, modele odpowiadają niepowtarzalnie, darmowy plan ma 20 zapytań dziennie dla dużego modelu i zdarzają się odpowiedzi 503. Raport: docs/pomiary/."],
  ["Połączenie z Atlassian (ADR-31)", "Adres witryny, e-mail i token API są tylko w zmiennych środowiska serwera — nie w bazie, repozytorium, logach ani komunikatach. Adres musi należeć do atlassian.net, token ma osobne konto demo, a tryb integracji projektu zmienia wyłącznie administrator systemu. Zakres treści wysyłanej do zewnętrznych systemów to obszar do potwierdzenia z Compliance i Prawnym."],
  ["Uprawnienia", "Role w zespole projektu, osobna rola administratora, kontrola wyłącznie przez wspólne funkcje: brak członkostwa → 404, zbyt niska rola → 403."],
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
  ["35", "Trwałe usuwanie przestrzeni, projektów i procesów", "Przyjęta 2026-12-23 (decyzja Jakuba; zmienia ADR-17 i ADR-18). Administrator może trwale usunąć strukturę razem z treścią po przepisaniu nazwy. Wycofanie zostaje odwracalną opcją. Elementy wspólne przestrzeni, zespoły, konta oraz zgłoszenia w Jirze i strony w Confluence zostają, a w dzienniku zostaje ślad usunięcia."],
  ["36", "Zmiana treści zatwierdzonej storki cofa ją do weryfikacji", "Przyjęta 2026-12-26 (decyzja Jakuba w raporcie z przeklikania 0.19.1). Nowa wersja zatwierdzonej storki — także z propozycji AI albo z integracji — przenosi ją do statusu „do weryfikacji” z wpisem w historii; metadane (krok, właściciel, sprint) statusu nie zmieniają. Storka przekazana do realizacji zostaje w swoim statusie, a zmiana trafia do Jiry przez kolejkę."],
  ["37", "Zapis treści od wersji, od której zaczęto edycję", "Przyjęta 2026-12-26 (raport z przeklikania 0.19.1). Edycja wysyła numer wersji, od której się zaczęła; gdy ktoś zapisał w międzyczasie nowszą, serwer odmawia (409), a kreator zostawia szkic i proponuje świadome „Nadpisz nowszą wersję”. Nic nie ginie po cichu."],
  ["38", "Dni robocze z kalendarzem polskich świąt", "Przyjęta 2026-12-26 (usprawnienie z przeklikania 0.19.1, zmienia konsekwencję ADR-27). Termin gotowości storki i stany „zbliża się / po terminie” pomijają weekendy i polskie święta ustawowe (także ruchome i Wigilię od 2025). Kalendarz liczy skrypt; ustawienie AWB_WORKDAY_CALENDAR=none wraca do samych weekendów."],
  ["40", "AI Coach w wersji pośredniej", "Przyjęta 2026-12-27 (decyzja Jakuba; zmienia status M10 z „po oddaniu”). Porady w panelu „Zużycie AI” liczy skrypt z dziennika operacji AI (reguły C01–C09), bez modelu i limitu. „Podsumuj z AI” to jedno zapytanie do mniejszego modelu, który dostaje tylko porady i liczby, bez treści storek; skrypt odrzuca kroki bez oparcia w poradzie. Biblioteka promptów i raport tygodniowy — po oddaniu."],
  ["39", "Klucz storki się nie zmienia, klucz z Jiry widać obok", "Przyjęta 2026-12-26 (decyzja Jakuba). Storka wysłana do Jiry zachowuje swój klucz (H-01), a na tablicy widać obok klucz zgłoszenia (HIPO-19) z odnośnikiem; wyszukiwarka znajduje ją po obu. Podmianę klucza odrzucono: stare wzmianki przestałyby pasować."],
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
  ["18+", "Uwagi z przeglądu, trwałe usuwanie i nowy przewodnik (0.19.2)", "Podpowiedź klucza storki według projektu, uporządkowana tablica i formularze, trwałe usuwanie struktury przez administratora (ADR-35), przewodnik podzielony na instrukcję krok po kroku i pełną dokumentację."],
  ["18+", "Poprawki z przeklikania aplikacji (0.19.2)", "Raport z 23.12 przyjęty w całości: tytuł źródła maskowany przed wysłaniem do modelu, ostrzeżenie przy równoległej edycji (ADR-37), zatwierdzona storka po zmianie treści wraca do weryfikacji (ADR-36), wybór storki dla pytania i kroku przy akceptacji zbiorczej, ekran wyboru użytkownika, Historia szukająca w całym dzienniku i tylko w bieżącym projekcie, poprawki widoków i odmiany. Usprawnienia: „Do aktualizacji” mówi, co się zmieniło (np. „R-03: 60 → 72”), wynik AI pod klikniętym przyciskiem, „Cofnij” po usunięciu powiązania, „Moje storki” i wyszukiwarka na tablicy, filtr „Pytanie” i zwijane karty w skrzynce, „#R-01” proponuje powiązanie, porównanie i przywracanie wersji, terminy z polskimi świętami (ADR-38)."],
  ["18+", "Przed oddaniem (niewydane)", "Klucz z Jiry obok klucza storki (ADR-39), odświeżanie po wysyłce do Jiry, hasło dla gościa, AI Coach w panelu „Zużycie AI”: porady skryptu i „Podsumuj z AI” na mniejszym modelu (ADR-40)."],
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
  ["przed oddaniem", "Doszlifowanie obecnego zakresu po przeglądzie, bez nowych modułów."],
  ["po oddaniu", "Tryb MCP, kontrola spójności całego procesu przez AI (M4), eksport i diagramy (M7), reszta AI Coacha (M10: prompt lint, biblioteka promptów, raport tygodniowy), logowanie SSO, prawdziwe Teams. Pełna lista w docs/iteracje.md."],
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
  ["Zużycie AI", "Panel lidera zespołu: zapytania per model, koszt, akceptacja propozycji i porady AI Coacha; liczy go skrypt."],
  ["AI Coach", "Sekcja panelu „Zużycie AI”: porady skryptu o korzystaniu z AI w projekcie i podsumowanie z AI na żądanie (ADR-40)."],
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
