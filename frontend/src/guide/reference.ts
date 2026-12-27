/** Część II przewodnika — tabele szczegółowe: statusy, powiązania, uprawnienia, skille, integracje, API i konfiguracja.
 * Źródła prawdy w kodzie: `services/workflow.py`, `models/enums.py`, `api/deps.py`, `ai/routing.py`, `config.py`. */

/** Przejścia statusu storki (`STORY_TRANSITIONS`). */
export const STORY_FLOW: [string, string, string, string][] = [
  ["szkic", "Do analizy · Wstrzymaj · Anuluj storkę", "analityk", "—"],
  ["w analizie", "Przekaż do weryfikacji", "analityk", "Zgodność z szablonem"],
  ["w analizie", "Cofnij do szkicu · Wstrzymaj · Anuluj storkę", "analityk", "—"],
  ["do weryfikacji", "Zatwierdź", "kontrybutor", "Zgodność z szablonem i Definition of Ready"],
  ["do weryfikacji", "Odeślij do poprawy", "kontrybutor", "—"],
  ["do weryfikacji", "Do analizy", "analityk", "—"],
  ["do poprawy", "Do analizy · Anuluj storkę", "analityk", "—"],
  ["do poprawy", "Przekaż do weryfikacji", "analityk", "Zgodność z szablonem"],
  ["zatwierdzona", "Przekazana do realizacji · Przekaż do Jiry", "analityk", "—"],
  ["zatwierdzona", "Do analizy · Wstrzymaj", "analityk", "—"],
  ["przekazana do realizacji", "Do analizy", "analityk", "—"],
  ["wstrzymana", "Do analizy · Anuluj storkę", "analityk", "—"],
  ["anulowana", "Cofnij do szkicu", "analityk", "—"],
];

export const FLOW_RULES: string[] = [
  "Zgodność z szablonem: forma „Jako… chcę… aby…”, wymagane sekcje, liczba kryteriów, scenariusz negatywny i minimalna długość. Bez szablonu obowiązuje minimum: forma i co najmniej jedno kryterium.",
  "Definition of Ready: wszystkie pytania do biznesu są zamknięte lub nieaktualne, a storka nie czeka na potwierdzenie aktualności.",
  "Element biblioteki ma prostszy przepływ: szkic → obowiązuje → wycofany, z możliwością przywrócenia.",
  "Zmiana statusu nie tworzy nowej wersji treści, ale zostawia wpis w historii razem z komentarzem.",
  "Zmiana treści zatwierdzonej storki (nowa wersja) cofa ją do weryfikacji — zatwierdzenie dotyczyło poprzedniej treści (ADR-36). Storka przekazana do realizacji zostaje w swoim statusie.",
  "Zapis treści sprawdza wersję, od której zaczęto edycję: gdy ktoś zapisał w międzyczasie nowszą, zapis jest wstrzymany z ostrzeżeniem (ADR-37).",
];

export const OTHER_STATES: [string, string][] = [
  ["Pytanie do biznesu", "otwarte → zadane → odpowiedziane → zamknięte; nieaktualne. Pierwsze trzy blokują zatwierdzenie storki."],
  ["Propozycja", "do decyzji → zaakceptowana, zaakceptowana z poprawką albo odrzucona. Gdy element zmienił się po powstaniu propozycji AI, akceptacja przenosi na nową wersję tylko to, co zmienia propozycja; „nieaktualna” zostaje dla zmian z systemów."],
  ["Status ustalenia", "potwierdzone, propozycja, założenie, otwarte, odrzucone. Mówi, jak pewna była sprawa w rozmowie."],
  ["Synchronizacja z systemem", "zsynchronizowane, zmiany w AWB, zmiany w systemie, konflikt, system niedostępny, usunięte w systemie."],
  ["Wysyłka", "w kolejce → wysłane; ponawianie po błędzie; „błąd — ponów ręcznie” po pięciu próbach."],
  ["Sprint", "bez dat, planowany, trwa, do zamknięcia, przeterminowany, zamknięty. Stan liczy skrypt z dat i gotowości storek."],
  ["Termin storki", "w terminie, zbliża się termin, po terminie, gotowa na czas, gotowa po terminie, bez terminu."],
  ["Operacja AI", "w kolejce → w toku → zakończona albo błąd. Operacja przerwana restartem dostaje błąd i można ją powtórzyć."],
];

/** Relacje dostępne w „+ Dodaj powiązanie” (`RELATION_OPTIONS`) i ich wpływ na aktualność (`DEPENDENCY_RELATIONS`). */
export const RELATIONS: [string, string, string][] = [
  ["zależy od", "dowolny element", "tak"],
  ["stosuje regułę", "reguła", "tak"],
  ["używa pojęcia", "pojęcie", "tak"],
  ["jest ograniczony przez wymaganie", "wymaganie niefunkcjonalne", "tak"],
  ["dotyka komponentu", "komponent lub system", "tak"],
  ["konsumuje dane", "obiekt danych", "tak"],
  ["produkuje dane", "obiekt danych", "nie"],
];

export const ELEMENT_TYPES: [string, string][] = [
  ["User story", "Wymaganie w kroku procesu, z kryteriami akceptacji, szablonem, sprintem i terminem."],
  ["Reguła", "Zasada biznesowa lub limit, z którego korzysta wiele storek."],
  ["Pojęcie", "Definicja ze słownika, żeby wszyscy rozumieli słowo tak samo."],
  ["Wymaganie niefunkcjonalne", "Wydajność, bezpieczeństwo, audyt."],
  ["Komponent", "System lub moduł, którego dotyczy zmiana."],
  ["Obiekt danych", "Dane przekazywane między krokami."],
  ["Decyzja", "Rozstrzygnięcie ze spotkania, na które można się powołać."],
];

/** Kto co może: kolumny czytelnik, kontrybutor, analityk, lider zespołu, administrator. */
export const PERMISSIONS: [string, ...string[]][] = [
  ["Podgląd procesu, storek, biblioteki, pytań i historii projektu", "✓", "✓", "✓", "✓", "–"],
  ["Podgląd treści źródeł, propozycji i pochodzenia", "–", "✓", "✓", "✓", "–"],
  ["Notatki i wpisy w wątkach pytań", "–", "✓", "✓", "✓", "–"],
  ["Zatwierdzenie storki lub odesłanie do poprawy", "–", "✓", "✓", "✓", "–"],
  ["Tworzenie i edycja storek, biblioteki, powiązań i pytań", "–", "–", "✓", "✓", "–"],
  ["Potwierdzenie aktualności", "–", "–", "✓", "✓", "–"],
  ["Źródła, operacje AI i decyzje w skrzynce", "–", "–", "✓", "✓", "–"],
  ["Wysyłka do Jiry i Confluence, pobieranie zmian", "–", "–", "✓", "✓", "–"],
  ["Sprint i termin storki", "–", "–", "✓", "✓", "–"],
  ["Pełny pulpit i „Zużycie AI”", "–", "–", "–", "✓", "część"],
  ["Sprinty projektu i ich zamykanie", "–", "–", "–", "✓", "✓"],
  ["Szablony storek, zakres elementu biblioteki", "–", "–", "–", "✓", "–"],
  ["Skład i role zespołu, wskazanie lidera procesu", "–", "–", "–", "✓", "✓"],
  ["Sprawdzenie połączenia z Jirą i Confluence", "–", "–", "–", "✓", "✓"],
  ["Przestrzenie, projekty, procesy, zespoły i konta", "–", "–", "–", "–", "✓"],
  ["Tryb symulacji i ustawienia integracji projektu", "–", "–", "–", "–", "✓"],
  ["Wycofanie i trwałe usunięcie struktury", "–", "–", "–", "–", "✓"],
];

/** Skille w katalogu `skills/` i domyślny poziom modelu (`DEFAULT_TIER_OF`). */
export const SKILLS: [string, string, string, string][] = [
  ["ba-transcript-extract", "Wyodrębnij propozycje", "Transkrypt → storki, reguły, pojęcia, zmiany i pytania z cytatami", "duży"],
  ["ba-story-quality", "Oceń storkę (AI)", "Ocena 0–100 według dwunastu sprawdzeń i propozycje poprawek", "średni"],
  ["ba-story-assist", "Uzupełnij kryteria · Zredaguj ze szkicu", "Brakujące kryteria albo cała storka z notatki", "średni · mały"],
  ["ba-story-update", "Dostosuj do zmiany (AI)", "Czy zmiana dotyczy storki i co w niej poprawić", "średni"],
  ["ba-gap-discovery", "Zaproponuj pytania (AI) · Obszary do potwierdzenia (AI)", "Luki w wymaganiu i pytania do Compliance, Prawnego, Bezpieczeństwa, Ryzyka", "średni"],
  ["ba-test-scenarios", "Scenariusze testowe (AI)", "Kryteria → scenariusze Zakładając / Gdy / Wtedy", "mały"],
  ["ba-step-suggest", "Zaproponuj kroki", "Krok procesu dla zgłoszeń z Jiry, których nie dopasował skrypt", "mały"],
  ["ba-library-draft", "Zaproponuj treść (AI)", "Treść reguły z powtórzonego kryterium", "mały"],
  ["ba-ai-coach", "Podsumuj z AI (AI Coach)", "Porady skryptu o korzystaniu z AI → krótkie podsumowanie i 3 kroki dla lidera", "mały"],
  ["ba-consistency-check", "— (poza aplikacją)", "Spójność storek kilku analityków; działa w Claude Code, wynik w examples/", "—"],
];

export const AI_PIPELINE: [string, string][] = [
  ["1. Bramka", "Skrypt sprawdza, czy operacja ma sens. Pusta storka albo scenariusze bez kryteriów nie wysyłają zapytania."],
  ["2. Pamięć wyników", "Ta sama treść i ta sama wersja skilla zwracają zapisany wynik bez zapytania. „Uruchom ponownie” wymusza nowe."],
  ["3. Limit", "Dzienny licznik osobno dla każdego modelu. Po wyczerpaniu blokują się tylko akcje tego modelu."],
  ["4. Maskowanie", "Nazwiska, PESEL, telefony, e-maile, numery rachunków i dowodów zamieniane na znaczniki. Mapa zamian istnieje tylko w pamięci."],
  ["5. Model", "Skill i jego wiedza trafiają do modelu dobranego do zadania. Wynik musi pasować do schematu JSON."],
  ["6. Walidacja", "Skrypt odrzuca propozycje bez prawdziwego cytatu, duplikaty i odwołania do nieistniejących elementów. Niepotwierdzoną regułę zamienia w pytanie."],
  ["7. Decyzja", "Człowiek przyjmuje, poprawia albo odrzuca. Dopiero to zmienia dane, a wersja pamięta, z czego powstała."],
];

export const INTEGRATIONS: [string, string][] = [
  ["Podział odpowiedzialności", "AWB jest źródłem prawdy dla treści wymagań, Jira dla realizacji. Status, sprint i osoba w Jirze są tylko do odczytu."],
  ["Tryb projektu", "Jeden przełącznik na projekt obejmuje Jirę, Confluence i AI. Zmienia go administrator i tylko wtedy, gdy projekt nie ma powiązań ani zadań w toku. Teams jest zawsze symulacją."],
  ["Z systemu do AWB", "„Pobierz nowe zgłoszenia” i „Sprawdź zmiany” tworzą propozycje w skrzynce, z widokiem różnic."],
  ["Konflikt", "Gdy treść zmieniła się po obu stronach, wybierasz: przyjąć wersję z systemu, zostawić wersję AWB i ją wysłać, poprawić albo odrzucić."],
  ["Usunięte w systemie", "Dostajesz wybór: anulować storkę i odłączyć, tylko odłączyć albo utworzyć zgłoszenie ponownie. AWB samo nie kasuje storek."],
  ["Z AWB do systemu", "Wysyłka idzie przez kolejkę. Po awarii ponawia się po 1, 5, 15 i 60 minutach, a po pięciu próbach czeka na „Ponów teraz”."],
  ["Publikacja w Confluence", "Rejestr pytań, specyfikacja procesu albo zestawienie wybranych storek lub elementów biblioteki, we wskazanej przestrzeni i pod wskazaną stroną."],
  ["Krok dla zgłoszenia", "Najpierw słownik „etykieta lub komponent → krok” z ustawień projektu, potem skrypt, na końcu AI."],
  ["Dane dostępowe", "Adres, konto i token Atlassian są tylko w zmiennych środowiska serwera, nigdy w bazie, logach ani komunikatach."],
];

export const SOURCE_FORMATS: [string, string][] = [
  ["VTT, SRT", "Napisy z nagrań: mówca i czas każdej wypowiedzi."],
  ["TXT", "Na przykład eksport transkryptu z Teams."],
  ["MD", "Dokument lub transkrypt z Worda zapisany w Markdown, z czatem i notatkami."],
  ["Wklejony tekst", "Notatka ze spotkania lub mail."],
  ["Teams, Confluence", "Nagranie z transkryptem (symulacja) i strona Confluence jako dokument."],
];

/** Grupy tras API (`openapi.json`); pełna, klikalna lista jest pod /docs. */
export const API_GROUPS: [string, string][] = [
  ["Struktura", "/workspaces, /projects, /processes, /steps, /teams, /admin/users, /admin/workspaces"],
  ["Treść i graf", "/artifacts (wersje, historia, notatki, wpływ, komunikat o zmianie), /relations, /projects/{id}/graph, /reuse-candidates"],
  ["Przepływ i pytania", "/artifacts/{id}/status, /artifacts/{id}/status-options, /questions"],
  ["Źródła i skrzynka", "/projects/{id}/sources, /sources/{id}/extract, /projects/{id}/proposals, /proposals/{id}/accept"],
  ["Pomoc AI", "/projects/{id}/story-assist/{action}, /projects/{id}/story-check, /ai/usage/today, /projects/{id}/ai-usage"],
  ["Planowanie", "/projects/{id}/sprints, /sprints/{id}/close, /projects/{id}/dashboard, /projects/{id}/story-templates"],
  ["Integracje", "/projects/{id}/integrations/… (elementy, powiązania, kolejka, publikacje, ustawienia, tryb)"],
  ["System", "/health, /system, /me, /workspaces/{id}/audit"],
];

export const API_RULES: string[] = [
  "Prefiks /api/v1. Typy frontu powstają z OpenAPI, a CI zatrzymuje zmianę, gdy kontrakt i kod się rozjadą.",
  "404 oznacza brak elementu albo brak dostępu do niego, 403 za niską rolę, 409 konflikt lub niespełnioną regułę, 422 błędne dane.",
  "Komunikaty błędów są po polsku i mówią użytkownikowi, co zrobić.",
];

/** Najważniejsze zmienne środowiskowe (`backend/app/config.py`). Wartości sekretów są tylko w panelu serwera. */
export const CONFIG: [string, string][] = [
  ["AWB_DATABASE_URL", "Adres bazy PostgreSQL."],
  ["AWB_SEED_ON_START", "Czy przy pierwszym starcie załadować dane przykładowe."],
  ["AWB_DEMO_PASSWORD", "Hasło do wersji demonstracyjnej. Puste oznacza brak blokady."],
  ["AWB_GUEST_PASSWORD", "Osobne hasło dla loginu guest (np. dla prowadzącego), ten sam dostęp. Można je zmienić lub usunąć bez ruszania hasła demo."],
  ["AWB_ADMIN_EMAILS", "Kto jest administratorem w nowej instalacji."],
  ["AWB_AI_PROVIDER", "simulated (domyślnie), anthropic albo openai, czyli dowolne API zgodne z OpenAI, także Gemini."],
  ["AWB_AI_BASE_URL, AWB_AI_API_KEY", "Adres i klucz dostawcy."],
  ["AWB_AI_MODEL_LARGE / MEDIUM / SMALL", "Model dla każdego poziomu zadań. AWB_AI_TIER_OF zmienia przypisanie zadań do poziomów."],
  ["AWB_AI_DAILY_REQUEST_LIMITS", "Dzienny limit zapytań osobno dla każdego modelu."],
  ["AWB_AI_FALLBACK_MODEL", "Model użyty, gdy główny jest przeciążony."],
  ["AWB_AI_SECONDARY_…", "Zapasowy dostawca, używany tylko za zgodą analityka."],
  ["AWB_AI_MAX_INPUT_TOKENS, AWB_AI_CONFIRM_ABOVE_TOKENS", "Największe wejście (60 000 tokenów) i próg potwierdzenia kosztu (20 000)."],
  ["AWB_INTEGRATIONS_MODE", "mock (symulacja), live (pozwala przełączyć projekt na Atlassian Cloud) albo off."],
  ["AWB_ATLASSIAN_BASE_URL / EMAIL / API_TOKEN", "Połączenie z Jirą i Confluence Cloud."],
  ["AWB_FRESHNESS_PROPAGATION_DEPTH", "Jak daleko w grafie sięga „Do aktualizacji” (domyślnie 1)."],
];

export const RUN_LOCAL: string[] = [
  "Pobierz repozytorium i w katalogu głównym uruchom „docker compose up --build”.",
  "Otwórz http://localhost:8000. Dane przykładowe KRED i HIPO załadują się przy pierwszym starcie, wszystko w symulacji.",
  "Dokumentacja API jest pod /docs, a stan aplikacji i bazy pod /health.",
];
