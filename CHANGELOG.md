# Historia zmian

Wersjonowanie: `MAJOR.MINOR.PATCH` — **MINOR** rośnie z każdą iteracją, **PATCH** przy poprawkach między iteracjami, **1.0.0** oznacza pierwszą wersję produkcyjną. Wersja jest widoczna w stopce aplikacji. Szczegóły iteracji i backlog uwag: `docs/iteracje.md`.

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
