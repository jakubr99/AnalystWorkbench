/** Treść przewodnika biznesowego (/przewodnik). Stan wg wersji 0.8.x; zmieniaj razem z funkcją, której dotyczy. */

export interface Section {
  id: string;
  title: string;
  presenterOnly?: boolean;
}

export const SECTIONS: Section[] = [
  { id: "po-co", title: "1. Po co AWB" },
  { id: "role", title: "2. Role i uprawnienia" },
  { id: "moduly", title: "3. Moduły krok po kroku" },
  { id: "scenariusze", title: "4. Scenariusze do przeklikania" },
  { id: "prowadzacy", title: "5. Przewodnik prowadzącego", presenterOnly: true },
  { id: "slownik", title: "6. Słownik i status prac" },
];

export const PRINCIPLES = [
  {
    title: "Aktualność",
    text: "Storka nie może po cichu się zdezaktualizować. Gdy zmienia się reguła lub pojęcie, wszystko, co od niego zależy, trafia na listę „Do aktualizacji”.",
  },
  {
    title: "Spójność",
    text: "Analitycy opisują wspólny proces. Reguły i pojęcia żyją w bibliotece projektu i są powiązane ze storkami, zamiast być kopiowane do każdej z nich.",
  },
  {
    title: "Człowiek decyduje",
    text: "Narzędzie wykrywa luki, podpowiada i pilnuje procesu. Zmianę treści i zatwierdzenie zawsze wykonuje człowiek. Najpierw skrypt, model językowy tylko tam, gdzie potrzebny jest język lub ocena.",
  },
];

export interface Role {
  id: string;
  name: string;
  email?: string;
  who: string;
  can: string[];
  cannot: string[];
}

export const ROLES: Role[] = [
  {
    id: "reader",
    name: "Czytelnik",
    who: "Osoba z biznesu, tester, developer — chce zobaczyć aktualny stan.",
    can: ["Przegląda procesy, storki, bibliotekę, pytania i historię"],
    cannot: ["Nie zmienia treści", "Nie zadaje ani nie zamyka pytań"],
  },
  {
    id: "contributor",
    name: "Kontrybutor",
    who: "Ktoś, kto uzupełnia, ale nie odpowiada za treść.",
    can: ["Wszystko, co czytelnik", "Dodaje notatki i wpisy w wątkach pytań"],
    cannot: ["Nie edytuje storek", "Nie zmienia statusów"],
  },
  {
    id: "analyst",
    name: "Analityk",
    email: "analityk.a@bank.example.com",
    who: "Główny użytkownik: pisze storki, reguły, pojęcia i pytania do biznesu.",
    can: [
      "Tworzy i edytuje storki oraz elementy biblioteki",
      "Zmienia statusy (zatwierdzenie wymaga spełnionego Definition of Ready)",
      "Zadaje pytania do biznesu, dodaje powiązania, obsługuje „Do aktualizacji”",
    ],
    cannot: ["Nie zmienia składu zespołu ani struktury procesów (poza własnym procesem lidera)"],
  },
  {
    id: "owner",
    name: "Lider zespołu",
    email: "lider@bank.example.com",
    who: "Odpowiada za zespół analityków w projekcie.",
    can: ["Wszystko, co analityk", "Zarządza składem zespołu i rolami jego członków", "Wskazuje liderów procesów"],
    cannot: ["Nie zakłada przestrzeni, projektów ani zespołów — to robi administrator"],
  },
  {
    id: "process-lead",
    name: "Lider procesu",
    who: "Członek zespołu, który prowadzi konkretny proces (wybierany z zespołu projektu).",
    can: ["Zmienia kroki swojego procesu (dodaje, zmienia kolejność, usuwa puste)"],
    cannot: ["Dopóki prowadzi proces, nie można go usunąć z zespołu ani zdegradować"],
  },
  {
    id: "admin",
    name: "Administrator systemu",
    email: "admin@bank.example.com",
    who: "Osoba techniczna lub organizacyjna odpowiedzialna za strukturę.",
    can: [
      "Zakłada przestrzenie, projekty, procesy i zespoły (panel Ustawienia)",
      "Wskazuje lidera zespołu i przypisuje zespoły do projektów",
    ],
    cannot: ["Celowo nie ma dostępu do treści wymagań (separacja struktury od treści)"],
  },
];

export interface Module {
  id: string;
  name: string;
  purpose: string;
  when: string;
  tip?: string;
}

export const MODULES: Module[] = [
  {
    id: "proces",
    name: "Proces (tablica)",
    purpose: "Storki ułożone wg kroków procesu, sprintów lub osi czasu. Pokazuje status, właściciela i sygnały jakości.",
    when: "Codzienna praca: co jest w analizie, co czeka na weryfikację, które storki nie mają kroku.",
    tip: "Kliknij storkę, by otworzyć szczegóły: treść, wersje, powiązania, pytania i historię.",
  },
  {
    id: "biblioteka",
    name: "Biblioteka",
    purpose: "Reguły, pojęcia i inne elementy współdzielone przez storki, pogrupowane w kategorie.",
    when: "Gdy ta sama zasada pojawia się w kilku storkach — wydziel ją raz i powiąż.",
    tip: "Skrypt sam wskazuje kandydatów do biblioteki (powtarzające się fragmenty).",
  },
  {
    id: "mapa",
    name: "Mapa powiązań",
    purpose: "Graf zależności: co od czego zależy (storka zależy od reguły, nie odwrotnie).",
    when: "Przed zmianą reguły — zobacz, na co wpłynie. Przy omawianiu architektury z zespołem.",
  },
  {
    id: "pytania",
    name: "Pytania",
    purpose: "Pytania do biznesu zadawane przy storce: adresaci, statusy, wątek odpowiedzi, widok zbiorczy.",
    when: "Gdy brakuje informacji, by zatwierdzić storkę. Otwarte pytania blokują Definition of Ready.",
  },
  {
    id: "aktualizacja",
    name: "Do aktualizacji (przegląd)",
    purpose: "Storki, których zależność się zmieniła. Pokazuje, co dokładnie się zmieniło („było → jest”).",
    when: "Po każdej zmianie reguły lub pojęcia. Dla każdej pozycji: potwierdź, że nadal aktualna, albo popraw.",
  },
  {
    id: "integracje",
    name: "Integracje",
    purpose: "Przekazanie storek do Jiry, specyfikacji do Confluence, transkrypty ze spotkań. Na demo są to symulacje.",
    when: "Gdy storka jest zatwierdzona i ma trafić do realizacji, albo gdy chcesz zasilić model ze spotkania.",
    tip: "AWB jest warsztatem analitycznym i źródłem prawdy o treści; Jira to system realizacji.",
  },
  {
    id: "zrodla",
    name: "Źródła i Propozycje",
    purpose: "Transkrypty spotkań jako źródła (z maskowaniem danych osobowych) i skrzynka propozycji do zaakceptowania przez człowieka.",
    when: "Po spotkaniu z biznesem: wczytaj transkrypt, wyodrębnij propozycje, zaakceptuj tylko te, które mają sens.",
    tip: "Zaakceptowana propozycja tworzy storkę lub nową wersję zwykłą drogą, więc aktualność zależnych elementów liczy się jak zawsze.",
  },
  {
    id: "zespol",
    name: "Zespół",
    purpose: "Skład zespołu projektu, role i liderzy procesów.",
    when: "Lider dodaje analityków, zmienia role i wskazuje, kto prowadzi który proces.",
  },
  {
    id: "historia",
    name: "Historia",
    purpose: "Dziennik wszystkich zmian stanu: kto, co i kiedy. Tylko do dopisywania, nie da się go edytować.",
    when: "Audyt, pytanie „kto to zmienił i dlaczego”, przygotowanie do przeglądu.",
  },
];

export interface Scenario {
  id: string;
  title: string;
  goal: string;
  role: string;
  steps: string[];
  result: string;
}

export const SCENARIOS: Scenario[] = [
  {
    id: "zmiana-reguly",
    title: "Zmiana reguły i „Do aktualizacji”",
    goal: "Pokazać, że zmiana w jednym miejscu nie zostawia po cichu nieaktualnych storek.",
    role: "analityk.a@bank.example.com",
    steps: [
      "Otwórz Bibliotekę i regułę R-01 („Maksymalna kwota kredytu w kanale online wynosi 50 000 zł”).",
      "Zmień kwotę, np. na 80 000 zł, i zapisz — powstaje nowa wersja.",
      "Wejdź w zakładkę „Do aktualizacji”: pojawiają się storki A-01, A-04 i B-03 (zależą od R-01).",
      "Otwórz jedną z nich: widać, co się zmieniło w regule („było → jest”). Potwierdź albo popraw storkę.",
      "Sprawdź Historię: każdy krok ma wpis w dzienniku.",
    ],
    result: "Zależności są pilnowane przez system, a nie przez pamięć analityka.",
  },
  {
    id: "zatwierdzenie",
    title: "Zatwierdzenie storki z Definition of Ready",
    goal: "Pokazać bramkę jakości przed przekazaniem do realizacji.",
    role: "analityk.a@bank.example.com",
    steps: [
      "Otwórz storkę w statusie „w analizie” (np. A-01) i spróbuj zmienić status na „zatwierdzona”.",
      "System wskazuje, czego brakuje (np. otwarte pytania do biznesu).",
      "Odpowiedz na pytanie w zakładce Pytania i zamknij je.",
      "Ponów zatwierdzenie — tym razem przechodzi.",
    ],
    result: "Zatwierdzenie jest decyzją opartą o jasne kryteria, nie o nastrój.",
  },
  {
    id: "luka-w-pytaniach",
    title: "Luka w wiedzy → pytanie do biznesu",
    goal: "Pokazać, jak niewiadome stają się widocznymi, adresowanymi pytaniami.",
    role: "analityk.a@bank.example.com",
    steps: [
      "W szczegółach storki dodaj pytanie i wskaż adresatów (osoby ze słownika).",
      "Przejdź do widoku zbiorczego „Pytania” — pytanie jest tam z adresatem i statusem.",
      "Dodaj odpowiedź w wątku i zmień status na „zamknięte”.",
    ],
    result: "Nic nie ginie w mailach i na spotkaniach.",
  },
  {
    id: "transkrypt",
    title: "Od transkryptu do propozycji i storki",
    goal: "Pokazać zasilanie modelu wymagań ze spotkania z człowiekiem decydującym o każdej zmianie.",
    role: "analityk.a@bank.example.com",
    steps: [
      "Wejdź w Źródła → „Przykładowe transkrypty” i wczytaj transkrypt 01. Ponowne wczytanie tego samego pliku daje komunikat o duplikacie.",
      "Otwórz źródło: fragmenty z mówcą i czasem. „Jak widzi model” pokazuje tekst po zamaskowaniu danych osobowych, „Oryginał” wraca do pełnego tekstu.",
      "Uruchom wyodrębnianie (widać szacunek kosztu) i poczekaj, aż operacja w tle się skończy.",
      "Przejdź do Propozycji: nowe elementy, możliwe aktualizacje (z różnicami) i pytania do biznesu. Zaakceptuj, popraw albo odrzuć z powodem.",
      "Otwórz zaakceptowaną storkę: sekcja Pochodzenie pokazuje źródło, cytaty i kto zdecydował.",
      "Wczytaj transkrypt 05 (komitet): propozycja zmiany R-01 do 60 000 zł; po akceptacji zależne storki trafiają do „Do aktualizacji”.",
    ],
    result: "AI proponuje, człowiek decyduje, a wszystko ma ślad pochodzenia. Na demo działa tryb symulacji AI (bez klucza).",
  },
  {
    id: "zespol-i-lider",
    title: "Zespół, lider procesu i separacja uprawnień",
    goal: "Pokazać, kto za co odpowiada i że administrator nie widzi treści.",
    role: "admin@bank.example.com",
    steps: [
      "Jako administrator otwórz Ustawienia: struktura Przestrzeń → Projekt → Proces oraz zespoły.",
      "Zwróć uwagę, że treści storek nie widać.",
      "Przełącz się na lidera zespołu i wskaż lidera procesu w zakładce Zespół.",
    ],
    result: "Struktura i treść mają osobnych właścicieli.",
  },
];

export interface DemoPlan {
  title: string;
  minutes: string;
  agenda: string[];
}

export const DEMO_PLANS: DemoPlan[] = [
  {
    title: "Wersja 15 minut",
    minutes: "15",
    agenda: [
      "2 min — problem: backlog się starzeje, analitycy rozjeżdżają się w interpretacji (sekcja 1).",
      "4 min — tablica procesu i szczegóły storki (moduł Proces).",
      "5 min — scenariusz „Zmiana reguły i Do aktualizacji”.",
      "2 min — mapa powiązań jako obraz zależności.",
      "2 min — pytania i odpowiedzi.",
    ],
  },
  {
    title: "Wersja 45 minut",
    minutes: "45",
    agenda: [
      "5 min — kontekst biznesowy i trzy zasady.",
      "10 min — tablica, szczegóły storki, wersje, powiązania.",
      "10 min — scenariusz „Zmiana reguły”.",
      "5 min — scenariusz „Zatwierdzenie z DoR”.",
      "5 min — pytania do biznesu i widok zbiorczy.",
      "5 min — role: przełączenie na administratora i lidera.",
      "5 min — integracje (symulacja) i plan dalszych iteracji.",
    ],
  },
];

export const PRESENTER_MESSAGES = [
  "Wartość to aktualność i spójność, nie samo „generowanie storek”.",
  "Człowiek decyduje: system wykrywa, proponuje i pilnuje, ale niczego nie zatwierdza sam.",
  "Najpierw deterministyczny kod, model językowy tylko tam, gdzie potrzebny jest język.",
  "Przepisy (prawo bankowe, RODO, DORA) formułujemy jako obszary do potwierdzenia z Compliance/Prawnym, nie jako rozstrzygnięcia.",
];

export const PRESENTER_QUESTIONS = [
  "Ile czasu w Waszym zespole schodzi na ręczne sprawdzanie, czy storki nadal są aktualne?",
  "Jak dziś dowiadujecie się, że zmieniła się reguła, od której zależy kilka storek?",
  "Co powinno blokować przekazanie storki do realizacji (Wasze Definition of Ready)?",
  "Którym informacjom ze spotkań najczęściej brakuje „domu” w dokumentacji?",
];

export const PRESENTER_PITFALLS = [
  "Dane w demo są przykładowe (kredyt gotówkowy online); integracje Jira/Confluence/Teams to symulacja.",
  "Po zmianie reguły w scenariuszu dane zostają zmienione — przed kolejnym pokazem warto zresetować demo.",
  "Administrator celowo nie widzi treści; to funkcja, nie błąd.",
  "Rola „lider procesu” nie ma osobnego konta: to lider zespołu przypisany do procesu.",
];

export const GLOSSARY: [string, string][] = [
  ["Przestrzeń, projekt, proces, krok", "Hierarchia organizacyjna. Proces dzieli się na kroki, w których leżą storki."],
  ["Storka (user story)", "Wymaganie opisane z perspektywy użytkownika, z kryteriami akceptacji."],
  ["Reguła, pojęcie", "Elementy biblioteki: zasady biznesowe i definicje używane przez wiele storek."],
  ["Powiązanie", "Skierowana relacja: źródło zależy od celu."],
  ["Wersja", "Zmiana treści (tytuł, treść, atrybuty) tworzy nową wersję; zmiana statusu czy właściciela — nie."],
  ["Do aktualizacji", "Storka, której zależność zmieniła się po jej ostatniej wersji; wymaga decyzji człowieka."],
  ["Definition of Ready (DoR)", "Warunki, które storka musi spełniać, by ją zatwierdzić."],
  ["Dziennik audytu", "Niezmienny zapis zmian stanu: kto, co i kiedy."],
  ["Skrzynka propozycji", "Miejsce, gdzie trafiają propozycje (np. z transkryptów) do akceptacji człowieka. Planowane."],
];

export const STATUS_ROWS: [string, string][] = [
  ["Tablica procesu, storki, wersje, powiązania, historia", "działa"],
  ["Biblioteka, mapa powiązań, pytania do biznesu, Do aktualizacji", "działa"],
  ["Role, administrator, zespoły, liderzy procesów", "działa"],
  ["Integracje Jira / Confluence / Teams", "symulacja na demo"],
  ["Źródła, maskowanie danych osobowych, skrzynka propozycji, storki z transkryptów (iteracja 8)", "działa (AI w trybie symulacji na demo)"],
  ["Asystent tworzenia storki, pomoc AI w edytorze (iteracje 9–10)", "planowane"],
  ["Prawdziwe adaptery Jira/Confluence, tryb MCP", "planowane (jeśli czas)"],
];
