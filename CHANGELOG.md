# Historia zmian

Wersjonowanie: `MAJOR.MINOR.PATCH` — **MINOR** rośnie z każdą iteracją, **PATCH** przy poprawkach między iteracjami, **1.0.0** oznacza pierwszą wersję produkcyjną. Wersja jest widoczna w stopce aplikacji. Szczegóły iteracji i backlog uwag: `docs/iteracje.md`.

## 0.5.0 — iteracja 4 (odpowiedź na przegląd iteracji 3)

- Mapa powiązań: zakładka „Mapa” w każdym artefakcie (zasięg 1–3 kroki) i widok całego projektu z filtrem typów i trybem „tylko do aktualizacji”; podejrzane powiązania i artefakty do aktualizacji wyróżnione.
- Kandydaci do biblioteki (bez AI, ADR-15): ten sam warunek w kryteriach akceptacji kilku storek oraz treść podobna do istniejącej reguły — z ostrzeżeniem o rozbieżnych wartościach; „Utwórz regułę i powiąż ze storkami”.
- Rozdzielone dodawanie: na procesie „Dodaj user story”, w bibliotece „Dodaj element biblioteki” z opcjonalnym powiązaniem ze storkami.
- Pytania do biznesu: adresaci ze stałego słownika, wielowybór (klik / odklik), także przy zmianie istniejącego pytania; widok zbiorczy bez grupowania, z filtrem adresatów; poprawiony filtr „Niezamknięte” / „otwarte”.
- Historia: „rozwiń” dla obciętych wpisów; szczegóły tylko tam, gdzie pokazują coś nowego (np. różnica treści).

## 0.4.0 — iteracja 3 (odpowiedź na przegląd iteracji 2)

- Przepływ statusów storki: szkic → w analizie → do weryfikacji → do poprawy → zatwierdzona → przekazana do realizacji (+ wstrzymana, anulowana); elementy biblioteki: szkic → obowiązuje → wycofany. Przejścia z rolami (zatwierdza kontrybutor, np. PO) i komentarzem.
- Kontrola Definition of Ready: storki z niezamkniętymi pytaniami do biznesu albo oczekującej aktualizacji nie można zatwierdzić.
- Kolorowe etykiety statusów na tablicy (czerwony → zielony wg gotowości), filtr statusu, nowe wskaźniki.
- Pytania do biznesu przypięte do storek: adresat, priorytet, statusy (otwarte → zadane → odpowiedziane → zamknięte, nieaktualne), wątek wpisów (odpowiedź biznesu, doprecyzowanie, notatka); widok zbiorczy projektu z grupowaniem według adresata. Pytania z biblioteki przeniesione do storek (migracja).
- Edytor treści z formatowaniem: pogrubienie, kursywa, podkreślenie, kolor, wyróżnienie, nagłówki, listy, cytaty, tabele i grafiki (wklejanie, przeciąganie, wybór pliku); treść oczyszczana na serwerze.
- Menu użytkownika (rola, przełącznik użytkownika, motyw); „Do aktualizacji” zamiast „Do przeglądu”; „Dodaj user story”.
- Zwarta historia: grupowanie po dniach, filtry kategorii, stronicowanie, szczegóły „było → jest” po kliknięciu.

## 0.3.0 — iteracja 2 (odpowiedź na przegląd iteracji 1)

- Wersja systemu w stopce aplikacji; ten plik.
- Przełącznik motywu (jasny / ciemny / systemowy) i odświeżony wygląd: kolory typów artefaktów i statusów.
- Historia zmian artefaktu (automatyczna, z wartościami „było → jest”) i ręczne notatki.
- Dodawanie i usuwanie powiązań w interfejsie, z wyjaśnieniem.
- Widoki tablicy: kroki procesu (lista), sprinty, linia procesu.
- Biblioteka projektu: reguły, pojęcia i inne artefakty jako lista z kategoriami, filtrami i wyszukiwaniem.
- Tworzenie reguł, pojęć i innych artefaktów w interfejsie; „Wyodrębnij jako regułę” z kryteriów akceptacji.
- Baza wersji demonstracyjnej przeniesiona do Neon (darmowa, bez daty wygaśnięcia, podgląd tabel w przeglądarce).

## 0.2.0 — iteracja 1

- Interfejs React na prawdziwym API: tablica procesu, panel artefaktu (treść, powiązania, wersje, wpływ zmiany), edycja, przegląd aktualności, historia, role.
- Jeden obraz Docker (interfejs + backend), testy end-to-end w przeglądarce.
- Wdrożenie demonstracyjne na Render z hasłem.

## 0.1.0 — iteracja 0

- Backend: model domeny, REST API, role i uprawnienia, wersjonowanie artefaktów, aktualność (podejrzane powiązania), analiza wpływu, dziennik audytu tylko do dopisywania, migracje, dane przykładowe, Docker, CI.
