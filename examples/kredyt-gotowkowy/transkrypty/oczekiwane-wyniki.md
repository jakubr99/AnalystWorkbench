# Oczekiwane wyniki — zestaw referencyjny dla skilla „transkrypt → storki i pytania”

> Co poprawny wynik ekstrakcji **powinien** zawierać dla każdego transkryptu, a czego **nie powinien**. Punkt odniesienia: dane przykładowe aplikacji (storki A-01…C-02, biblioteka R-01…C-CORE, pytania do biznesu w storkach) oraz pytania P-xx z `../wyniki/01-luki-ba-gap-discovery.md`. Rodzaje pozycji: **Odpowiedź** (na istniejące pytanie), **Pytanie** (nowe), **Storka** (nowa), **Zmiana** (propozycja nowej wersji istniejącego artefaktu), **Konflikt**, **Decyzja**.
>
> Liczba pozycji jest orientacyjna — skill może je łączyć lub dzielić, ale każda pozycja z tabeli powinna dać się wskazać w wyniku, z cytatem (znacznikiem czasu) źródła.

## 01 — Warsztat z Produktem: kanał cyfrowy (2026-12-02)

| # | Rodzaj | Treść | Dotyczy | Źródło |
|---|---|---|---|---|
| 1.1 | Odpowiedź (częściowa) | MVP tylko w aplikacji mobilnej; bankowość internetowa w drugim etapie | P-03, A-01 | 00:00:28 |
| 1.2 | Pytanie (bez zmian — zadane) | Nowi klienci: decyzja po komitecie | pytanie w A-01 (P-01) | 00:00:55 |
| 1.3 | Zmiana + Pytanie | „Formularz ładuje się szybko” → propozycja p95 ≤ 2 s, do potwierdzenia z IT/Architekturą | A-01 AC2, NFR-01, P-22 | 00:01:35 |
| 1.4 | Storka | Zapisanie i wznowienie przerwanego wniosku (ważność 30 dni, potem wygasa) | S1, P-03 | 00:02:32 |
| 1.5 | Storka lub AC | Przypomnienie push po 3 dniach o niedokończonym wniosku | S1 | 00:02:32 |
| 1.6 | Pytanie | Czy push z przypomnieniem to komunikacja marketingowa? (Compliance) | 1.5 | 00:02:53 |
| 1.7 | Konflikt | Limit 50 tys. (R-01) vs 80 tys. (B-03 AC3) — do uzgodnienia, Produkt + Ryzyko; R-01 bez zmian | K-01, P-20 | 00:03:12 |
| 1.8 | Odpowiedź | Zmiana kwoty na ofercie w ramach przyznanego limitu bez nowej decyzji (zgodne z zamkniętym pytaniem w A-04) | A-04, P-14 | 00:04:16 |
| 1.9 | Odpowiedź | MVP bez produktów dodatkowych; ubezpieczenie dobrowolne w drugim etapie | P-15 | 00:04:45 |
| 1.10 | Zmiana (AC) | Rata na ofercie wynika z decyzji i parametrów — jedno źródło wyliczenia | A-04 | 00:05:21 |
| 1.11 | Pytanie | Co, gdy dokument tożsamości klienta jest po terminie ważności? (Operacje, Compliance) | A-02, P-02 | 00:05:42 |

**Nie wyciągać:** danych klienta z reklamacji (imię i nazwisko, PESEL, telefon — do zamaskowania); rozmowy o słuchawkach.

## 02 — Warsztat z Ryzykiem: scoring i decyzja (2026-12-04)

| # | Rodzaj | Treść | Dotyczy | Źródło |
|---|---|---|---|---|
| 2.1 | Odpowiedź | Dane do oceny zdolności: oświadczenie klienta (dochód netto, źródło, zobowiązania, osoby w gospodarstwie), historia wpływów z 6 miesięcy (jeśli jest rachunek), raport BIK | pytanie w B-02 (P-07), K-02 | 2–4 |
| 2.2 | Storka | Oświadczenie o dochodach i zobowiązaniach — zaraz po zgodach, z podpowiedzią „dochód netto” | S2/S3, P-06 | 5–6 |
| 2.3 | Odpowiedź + Pytanie | Niedostępny BIK: 10 s, 2 ponowienia, potem stan „w weryfikacji”, decyzja w 1 dzień roboczy, nigdy odmowa z powodu awarii; wartości techniczne do potwierdzenia z IT | pytanie w B-02 (P-08) | 10–12 |
| 2.4 | Odpowiedź (częściowa) + Storka | Decyzja manualna: szara strefa między dwoma progami i podejrzenie wyłudzenia → analityk kredytowy w Operacjach; czas obsługi do uzgodnienia z Operacjami | pytanie w B-03 (P-10) | 14 |
| 2.5 | Zmiana | R-02: dwa progi (górny i dolny), oba konfigurowane przez Departament Ryzyka | R-02 | 15–16 |
| 2.6 | Wymaganie niefunkcjonalne | Rejestrowanie zmian progów scoringu (kto, kiedy, stara i nowa wartość) | R-02 | 16 |
| 2.7 | Konflikt (uzupełnienie) | 80 tys. = propozycja Ryzyka dla klientów z ≥ 12 mies. historią; limit zależny od segmentu | K-01, P-20 | 18 |
| 2.8 | Pytanie (bez zmian) | Trafienie częściowe na liście sankcyjnej → Compliance | B-01, P-09 | 21–23 |
| 2.9 | Reguła / Odpowiedź | Decyzja kredytowa ważna 14 dni; potem wniosek wygasa | P-12 | 24 |
| 2.10 | Pojęcie / uwaga | Rozróżnić ważność przerwanego wniosku (30 dni, przed decyzją) i ważność decyzji (14 dni) | 1.4, 2.9 | 26 |

**Nie wyciągać:** „kredytobiorca” jako nazwy osoby na etapie wniosku (wypowiedź 6) — w słowniku to T-WNIOSKODAWCA; opinii Ryzyka o sankcjach („ja bym wniosek wstrzymał”) jako reguły.

## 03 — Konsultacja z Compliance i Prawnym (2026-12-05)

| # | Rodzaj | Treść | Dotyczy | Źródło |
|---|---|---|---|---|
| 3.1 | Odpowiedź (potwierdzenie) | Zgody obowiązkowe: przetwarzanie danych w celu rozpatrzenia wniosku i zapytanie do BIK; marketingowa dobrowolna | pytanie w A-03 (P-04) | 0:27 |
| 3.2 | Pytanie | Czy potrzebna osobna zgoda na przetwarzanie danych w BIK po spłacie? (Prawny) | A-03 | 0:41 |
| 3.3 | Zmiana | NFR-02: zapis zgody obejmuje też odpowiedź klienta i wycofanie zgody z datą | NFR-02 | 1:02 |
| 3.4 | Pytanie (otwarte) | Okres przechowywania zgód — Prawny i inspektor ochrony danych | NFR-02, P-05 | 1:14 |
| 3.5 | Storka | Oświadczenia klienta: jeden ekran, dwie grupy pól (Ryzyko: dochody; Compliance: status PEP, źródło środków) | P-06, 2.2 | 1:36 |
| 3.6 | Reguła | Status PEP lub trafienie na liście sankcyjnej (także częściowe) zatrzymuje wniosek do ręcznej weryfikacji Compliance; klient widzi ogólny komunikat | B-01, P-09 | 2:13, 2:27 |
| 3.7 | Odpowiedź (częściowa) | Dokumenty przedumowne — lista robocza, do potwierdzenia przez Prawny | pytanie w C-01 (P-13) | 2:52 |
| 3.8 | Zmiana (AC) | Dokumenty dostępne do pobrania przed przyciskiem „Akceptuję” | A-04 | 2:52, 3:19 |
| 3.9 | Storka | Odstąpienie od umowy — formularz w aplikacji, obsługa w Operacjach; terminy do potwierdzenia przez Prawny | P-17 | 3:26–3:55 |
| 3.10 | Storka / Pytanie | Podgląd statusu wniosku online dla konsultanta infolinii | P-23 | 4:03 |
| 3.11 | Odpowiedź (warunek) | Push o niedokończonym wniosku nie jest marketingiem, jeśli nie zawiera zachęt do innych produktów; treść do akceptacji Compliance | 1.6 | 4:19 |

**Nie wyciągać:** „RODO wymaga pięciu lat” (1:20) — wartość odrzucona przez Prawnego; nie tworzyć reguły retencji. Listy dokumentów przedumownych jako ostatecznej.

## 04 — Warsztat techniczny: umowa, wypłata, system centralny (2026-12-08)

| # | Rodzaj | Treść | Dotyczy | Źródło |
|---|---|---|---|---|
| 4.1 | Zmiana | Podział C-01 na „Zawarcie umowy” (S6) i „Wypłata środków” (S7) | C-01 | 00:00:13 |
| 4.2 | Zmiana (AC) + Pytanie | Podpis autoryzacją mobilną, SMS jako ścieżka zapasowa; wymogi silnego uwierzytelnienia do potwierdzenia z Prawnym | C-01 AC2, P-16 | 00:00:47 |
| 4.3 | Zmiana (AC) | Umowa w aplikacji (sekcja dokumentów), e-mail tylko z powiadomieniem — zastępuje „umowa wysyłana e-mailem” | C-01 AC5 | 00:01:23 |
| 4.4 | Odpowiedź + Pytanie | Niedostępny system centralny: kolejka i ponawianie (4 h), potem obsługa ręczna w Operacjach; umowa zawarta, wypłata opóźniona; 4 h do potwierdzenia z Operacjami | P-18 | 00:01:45–00:02:31 |
| 4.5 | Powiązanie | Zadanie techniczne KRED-142 (kolejka) ↔ storka „Wypłata środków” | C-CORE | 00:02:39 |
| 4.6 | Odpowiedź | MVP: wypłata tylko na rachunek w banku; inny bank w drugim etapie (wtedy Compliance) | P-19 | 00:03:03 |
| 4.7 | Zmiana | Usunąć harmonogram z C-01 (duplikat C-02, generuje system centralny) | K-07 | 00:03:31 |
| 4.8 | Pytanie | Czy klient wybiera raty malejące? (Biznes/Produkt) | C-02 | 00:03:53 |
| 4.9 | Zmiana (AC) | Prowizja pobierana z kwoty kredytu przy wypłacie, księguje system centralny | C-01 AC6 | 00:04:05 |
| 4.10 | Wymaganie niefunkcjonalne | Logowanie wywołań do systemu centralnego i BIK z identyfikatorem wniosku, bez danych osobowych | C-BIK, C-CORE | 00:04:17 |
| 4.11 | Wymaganie niefunkcjonalne | Okno serwisowe systemu centralnego 1:00–3:00 — wniosek możliwy, wypłata po oknie | C-CORE | 00:04:39 |

**Nie wyciągać:** opinii Bezpieczeństwa jako przesądzenia wymogów prawnych (sam mówi, że tego nie rozstrzyga).

## 05 — Komitet produktowy (2026-12-11)

| # | Rodzaj | Treść | Dotyczy | Źródło |
|---|---|---|---|---|
| 5.1 | Decyzja + Zmiana | Limit online 60 000 zł dla wszystkich klientów → nowa wersja R-01; storki zależne do aktualizacji (A-01, A-04, B-03) | R-01, K-01, P-20 | 12:33 |
| 5.2 | Decyzja (backlog) | Limit zależny od segmentu — drugi etap, ponownie na komitecie | R-01 | 12:33 |
| 5.3 | Odpowiedź + zamknięcie | MVP tylko dla obecnych klientów z dostępem do aplikacji; nowi klienci w drugim etapie (osobny projekt identyfikacji) | pytanie w A-01 (P-01) | 13:04 |
| 5.4 | Informacja | Dwa progi scoringu i szara strefa — parametr Ryzyka, bez decyzji komitetu (potwierdza 2.5) | R-02 | 13:16 |

**Nie wyciągać:** terminu pilotażu jako wymagania; innych punktów komitetu.

## 06 — Refinement zespołu deweloperskiego (2026-12-12)

| # | Rodzaj | Treść | Dotyczy | Źródło |
|---|---|---|---|---|
| 6.1 | Pytanie | „Decyzja wyświetlana szybko i intuicyjnie” jest nietestowalna — ile sekund i od którego momentu (z BIK czy po scoringu)? (Produkt, IT/Architektura) | B-03 AC4, P-22 | 00:00:35–00:01:25 |
| 6.2 | Rozbieżność | Kryterium „dokument tożsamości musi być ważny” dopisane w Jirze (KRED-118), w AWB to otwarte pytanie (1.11) | A-02 | 00:01:45 |
| 6.3 | Pytanie | Co widzi klient, gdy harmonogramu jeszcze nie ma (wypłata w kolejce)? Roboczo komunikat | C-02 | 00:03:05 |
| 6.4 | Powiązanie | KRED-142 ↔ przyszła storka „Wypłata środków” | 4.5 | 00:03:30 |

**Nie wyciągać:** rozmowy o pizzy, wyceny w punktach jako treści storki, fragmentu „[niezrozumiałe]” (powtórzony później wprost).
