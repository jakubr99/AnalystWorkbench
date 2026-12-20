# Zasady ekstrakcji — storka, reguła, kryterium, pytanie

## Storka czy kryterium akceptacji?

- **Nowa storka**, gdy pojawia się nowa potrzeba użytkownika lub nowy przypadek (np. „klient wraca do przerwanego wniosku”), którego nie obejmuje żadna storka z kontekstu.
- **Aktualizacja storki** (nowe lub zmienione kryterium), gdy ustalenie doprecyzowuje istniejącą storkę (np. „rata na ofercie wynika z decyzji” → kryterium storki z ofertą). Podaj tylko dodane i zmienione kryteria (`replaces`); reszty storki nie przepisuj.
- **Podział zamiast rozdęcia.** Jeśli po aktualizacji storka miałaby ponad 7 kryteriów albo kilka odrębnych odpowiedzialności (np. prezentacja danych, wiele źródeł dochodu, ręczne rozstrzygnięcia, statusy weryfikacji), zostaw w niej tylko to, co należy do jej tytułu, a resztę zaproponuj jako osobne storki z tym samym krokiem.

## Reguła czy kryterium? (ADR-12)

- **Reguła** — warunek, który obowiązuje wiele storek albo ma właściciela biznesowego (limit kwoty, próg scoringu, termin ważności decyzji). Zmiana reguły oznacza storki zależne do aktualizacji.
- **Kryterium akceptacji** — warunek sprawdzany w jednej storce.

## Wymaganie niefunkcjonalne

Czas odpowiedzi, dostępność, rejestrowanie zdarzeń (audyt), bezpieczeństwo, okna serwisowe. Wartość liczbowa tylko, gdy padła w rozmowie; inaczej „do ustalenia” + pytanie. Wartość, która padła, ale bez warunków pomiaru (np. „dwie sekundy, obciążenie ustalimy z IT”) → NFR ze statusem `proposed`, kryterium bez wymyślonych warunków („obciążenie referencyjne do ustalenia”) i pytanie do IT/Architektury.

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
- `story_ref`: storka, której dotyczy (klucz z kontekstu albo `ref` nowej storki z tego wyniku).

## Czego nie wyciągać

- Rozmów pobocznych, żartów, spraw organizacyjnych (terminy spotkań, pilotaż), fragmentów „[niezrozumiałe]”.
- Wartości wprost odrzuconych lub skorygowanych w dalszej części rozmowy (zostają tylko w `decision_log` ze statusem `rejected`).
- Kryteriów „z wiedzy ogólnej”, których nikt nie omawiał (np. walidacja formatu numeru, gdy rozmowa dotyczy rozbieżności danych).
- Opinii jednej osoby przedstawionej jako ustalenie, jeśli nikt jej nie potwierdził.
- Danych osobowych klientów (także zamaskowanych) w treści wymagań.
