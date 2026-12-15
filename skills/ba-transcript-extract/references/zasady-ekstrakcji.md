# Zasady ekstrakcji — storka, reguła, kryterium, pytanie

## Storka czy kryterium akceptacji?

- **Nowa storka**, gdy pojawia się nowa potrzeba użytkownika lub nowy przypadek (np. „klient wraca do przerwanego wniosku”), którego nie obejmuje żadna storka z kontekstu.
- **Aktualizacja storki** (nowe lub zmienione kryterium), gdy ustalenie doprecyzowuje istniejącą storkę (np. „rata na ofercie wynika z decyzji” → kryterium storki z ofertą).

## Reguła czy kryterium? (ADR-12)

- **Reguła** — warunek, który obowiązuje wiele storek albo ma właściciela biznesowego (limit kwoty, próg scoringu, termin ważności decyzji). Zmiana reguły oznacza storki zależne do aktualizacji.
- **Kryterium akceptacji** — warunek sprawdzany w jednej storce.

## Wymaganie niefunkcjonalne

Czas odpowiedzi, dostępność, rejestrowanie zdarzeń (audyt), bezpieczeństwo, okna serwisowe. Wartość liczbowa tylko, gdy padła w rozmowie; inaczej „do ustalenia” + pytanie.

## Forma storki

- Treść: „Jako <rola ze słownika> chcę <cel>, aby <korzyść>”.
- Kryteria akceptacji: zdania sprawdzalne, jedno zachowanie na punkt, z wartościami (bez „szybko”, „intuicyjnie”), co najmniej jeden scenariusz negatywny, jeśli rozmowa go zawiera.

## Pytanie do biznesu

- Jedno pytanie = jedna kwestia, otwarte i neutralne.
- Adresat ze słownika; priorytet: krytyczny (blokuje krok lub ryzyko regulacyjne), wysoki (zmienia zakres lub kryteria), średni, niski.
- `story_ref`: storka, której dotyczy (klucz z kontekstu albo `ref` nowej storki z tego wyniku).

## Czego nie wyciągać

- Rozmów pobocznych, żartów, spraw organizacyjnych (terminy spotkań, pilotaż), fragmentów „[niezrozumiałe]”.
- Wartości wprost odrzuconych lub skorygowanych w dalszej części rozmowy.
- Opinii jednej osoby przedstawionej jako ustalenie, jeśli nikt jej nie potwierdził.
- Danych osobowych klientów (także zamaskowanych) w treści wymagań.
