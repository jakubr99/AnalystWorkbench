# Zasady ekstrakcji — storka, reguła, kryterium, pytanie

## Storka czy kryterium akceptacji?

- **Nowa storka**, gdy pojawia się nowa potrzeba użytkownika lub nowy przypadek (np. „klient wraca do przerwanego wniosku”), którego nie obejmuje żadna storka z kontekstu.
- **Aktualizacja storki** (nowe lub zmienione kryterium), gdy ustalenie doprecyzowuje istniejącą storkę (np. „rata na ofercie wynika z decyzji” → kryterium storki z ofertą). Podaj tylko dodane i zmienione kryteria (`replaces`); reszty storki nie przepisuj.
- **Podział według celu, nie liczby.** Jeśli po aktualizacji storka miałaby kilka odrębnych celów (np. prezentacja danych, wiele źródeł dochodu, ręczne rozstrzygnięcia, wybór wcześniejszego wniosku jako źródła), zostaw w niej tylko to, co należy do jej celu, a resztę zaproponuj jako osobne storki z tym samym krokiem. Ponad 7 kryteriów to sygnał do sprawdzenia, nie reguła podziału. Gdy rozmowa odkłada decyzję o podziale, zapisz ją jako pytanie, a propozycję jako warunkową.

## Reguła czy kryterium? (ADR-12)

- **Reguła** — warunek, który obowiązuje wiele storek albo ma właściciela biznesowego (limit kwoty, próg scoringu, termin ważności decyzji). Zmiana reguły oznacza storki zależne do aktualizacji.
- **Kryterium akceptacji** — warunek sprawdzany w jednej storce.

## Wymaganie niefunkcjonalne

Czas odpowiedzi, dostępność, bezpieczeństwo, retencja, okna serwisowe.

**Audyt.** Rejestrowanie danych do audytu (kto, kiedy, skąd pochodzi wartość) klasyfikuj tak jak istniejące wymagania audytowe projektu (w bibliotece zwykle NFR z kategorią „Audyt i zgodność”) i — jeśli pasujący element jest w kontekście — zaproponuj jego **aktualizację**. Gdy rozmowa mówi o istniejącym wymaganiu audytowym, którego w kontekście nie ma, zaproponuj nowy element z `existing_hint`. Gdy rejestrowanie dotyczy zachowania jednej funkcji (np. „zapisz, że użytkownik użył danych”), to kryterium tej storki. Wartość liczbowa tylko, gdy padła w rozmowie; inaczej „do ustalenia” + pytanie. Wartość, która padła, ale bez warunków pomiaru (np. „dwie sekundy, obciążenie ustalimy z IT”) → NFR ze statusem `proposed`, kryterium bez wymyślonych warunków („obciążenie referencyjne do ustalenia”) i pytanie do IT/Architektury.

## Status ustalenia — przykłady

| Wypowiedź | Status |
|---|---|
| „Decyzja: …”, „Tak, potwierdzam”, „Zapisane” po pytaniu o zgodę osób odpowiedzialnych | `confirmed` |
| „Ustawmy 5%” — i nikt nie potwierdza albo ktoś mówi „to propozycja” | `proposed` |
| „Zapisuję jako kierunek … do potwierdzenia technicznego” | `proposed` |
| „Bezpieczne założenie na start, ale potwierdźmy je formalnie” | `assumption` → pytanie |
| „Lista … do ustalenia”, „Obciążenie ustalimy z IT” | `open` → pytanie |
| „Nie, to nie jest argument …”, „Brak odpowiedzi to nie jest wynik weryfikacji” (odrzucenie wcześniejszej propozycji) | wcześniejsza propozycja `rejected` |
| Propozycja, po której rozmowa przechodzi do innego tematu bez odpowiedzi | `proposed` (brak sprzeciwu ≠ akceptacja) |
| Decyzja podjęta, zakwestionowana, a potem przywrócona z nowym warunkiem | pierwsze stanowiska w `decision_log` z `final: false`, ostatnie z warunkiem `confirmed` i `final: true` |

## Ograniczenia i granice zakresu

Ograniczenie wypowiedziane w rozmowie to wymaganie: zapisz je jako kryterium negatywne w storce, której dotyczy (z cytatem), np.:

- „Normalizacja służy tylko porównaniu — nie zmienia danych źródłowych i nie potwierdza zgodności.”
- „Moduł nie wylicza zdolności kredytowej i nie podejmuje decyzji.”
- „Brak odpowiedzi źródła nie jest wynikiem pozytywnym.”
- „Powiadomienie nie zawiera kwot ani szczegółów finansowych.”

Zakres wypowiedzi przenoś dosłownie: „wybrane wyjątki” zostają „wybranymi wyjątkami” (lista do ustalenia → pytanie), „działania zmieniające dane” nie stają się „wszystkimi operacjami”.

## Forma storki

- Treść: „Jako <rola ze słownika> chcę <cel>, aby <korzyść>”.
- Kryteria akceptacji: zdania sprawdzalne, jedno zachowanie na punkt, z wartościami (bez „szybko”, „intuicyjnie”), co najmniej jeden scenariusz negatywny, jeśli rozmowa go zawiera.

## Pytanie do biznesu

- Jedno pytanie = jedna kwestia, otwarte i neutralne.
- Adresat ze słownika; priorytet: krytyczny (blokuje krok lub ryzyko regulacyjne), wysoki (zmienia zakres lub kryteria), średni, niski.
- `story_ref`: storka, której pytanie dotyczy (klucz z kontekstu albo `ref` nowej storki z tego wyniku) — tylko gdy odpowiedź zmieni treść tej storki; pytanie ogólne ma `null`.
- Sprawy, które uczestnicy rozróżniają („to nie jest to samo”), albo o różnych decydentach — osobne pytania.
- Sprawa otwarta zapisana wprost („zapisuję jako otwarte”, „wymaga analizy”, „nie wiem, czy technicznie mamy to w modelu danych”) — zawsze pytanie, także gdy dotyczy szczegółu (np. czy rejestrować odrzucenie propozycji).

## Czego nie wyciągać

- Automatycznych podsumowań i notatek bez autora doklejonych do transkryptu, gdy przeczą rozmowie lub dodają nowe ustalenia (wpis w `not_extracted`).
- Rozmów pobocznych, żartów, spraw organizacyjnych (terminy spotkań, pilotaż), fragmentów „[niezrozumiałe]”.
- Wartości wprost odrzuconych lub skorygowanych w dalszej części rozmowy (zostają tylko w `decision_log` ze statusem `rejected`).
- Kryteriów „z wiedzy ogólnej”, których nikt nie omawiał (np. walidacja formatu numeru, gdy rozmowa dotyczy rozbieżności danych).
- Opinii jednej osoby przedstawionej jako ustalenie, jeśli nikt jej nie potwierdził.
- Danych osobowych klientów (także zamaskowanych) w treści wymagań.
