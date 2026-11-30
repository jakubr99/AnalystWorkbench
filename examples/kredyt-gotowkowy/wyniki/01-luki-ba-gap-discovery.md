# Luki w wymaganiach — Wniosek kredytowy online

> Wynik działania skilla `ba-gap-discovery` na danych `wejscie/proces-i-storki.md`.
> **Pakiety wiedzy:** ogólny, bankowość

## Podsumowanie

**23 pytania:** 6 krytycznych · 12 wysokich · 5 średnich.

Najważniejsze ryzyka:
1. **Ocena zdolności nie ma danych wejściowych** — żadna storka nie zbiera danych o dochodach i zobowiązaniach, a scoring (B-02) ich potrzebuje.
2. **Brak ścieżek alternatywnych** — nie opisano decyzji manualnej, niedostępności BIK ani trafienia na liście sankcyjnej; proces zna tylko „ścieżkę szczęśliwą”.
3. **Obowiązki informacyjne i prawa klienta** (dokumenty przed umową, odstąpienie od umowy) nie występują w żadnym kroku.

## S1 Identyfikacja klienta — pokrycie: średnie

| ID | Priorytet | Pytanie | Podstawa | Adresat | Obszar |
|---|---|---|---|---|---|
| P-01 | Krytyczny | Czy wniosek online jest dostępny tylko dla obecnych klientów banku, czy także dla nowych? Jeśli także dla nowych — jak przebiega identyfikacja i weryfikacja tożsamości? | A-01 AC1 zakłada zalogowanie; brak ścieżki dla osób bez dostępu do aplikacji | Biznes/Produkt, Compliance | KYC; Aktorzy i zakres |
| P-02 | Wysoki | Jak system ma się zachować, gdy dane klienta w banku są nieaktualne (np. dokument tożsamości po terminie ważności)? | A-02 AC1 — dane uzupełniane z danych banku, bez weryfikacji ich aktualności | Compliance, Operacje | KYC |
| P-03 | Średni | Czy wniosek ma być dostępny wyłącznie w aplikacji mobilnej, czy także w bankowości internetowej? Czy klient może wrócić do przerwanego wniosku i jak długo wniosek jest ważny? | A-01 — tylko aplikacja mobilna; brak opisu przerwania procesu | Biznes/Produkt | Kanały; Stany i cykl życia |

## S2 Zgody i oświadczenia — pokrycie: niskie

| ID | Priorytet | Pytanie | Podstawa | Adresat | Obszar |
|---|---|---|---|---|---|
| P-04 | Krytyczny | Które z wyświetlanych zgód są obowiązkowe, a które dobrowolne, i jaka jest podstawa każdej z nich? Co dzieje się z wnioskiem, gdy klient nie udzieli zgody związanej z BIK? | A-03 AC2 mówi o „zgodach wymaganych”, nie wskazując których | Prawny, Compliance | Zgody i oświadczenia |
| P-05 | Wysoki | Gdzie i jak długo przechowywane są udzielone zgody i w jaki sposób klient może je wycofać? | A-03 — brak informacji o zapisie i wycofaniu zgód | Inspektor ochrony danych, Prawny | Ochrona danych osobowych; Audyt |
| P-06 | Krytyczny | Jakie oświadczenia klient składa we wniosku (np. dochody, zobowiązania, cel kredytu, status PEP, źródło dochodu)? Które z nich są wymagane do oceny zdolności, a które do celów AML? | Brak storki zbierającej oświadczenia; B-02 i B-01 wymagają danych, których nikt nie zbiera | Ryzyko, Compliance | AML i sankcje; Dane wejściowe |

## S3 Weryfikacja zdolności kredytowej — pokrycie: niskie

| ID | Priorytet | Pytanie | Podstawa | Adresat | Obszar |
|---|---|---|---|---|---|
| P-07 | Krytyczny | Skąd pochodzą dane o dochodach i zobowiązaniach klienta do oceny zdolności (deklaracja, dane z rachunku w banku, źródła zewnętrzne) i jak są weryfikowane? | B-02 AC2 „scoring wyliczany według modelu” — nie określono danych wejściowych | Ryzyko | Ocena zdolności i ryzyka kredytowego |
| P-08 | Wysoki | Jak ma się zachować proces, gdy BIK jest niedostępny lub nie odpowie w określonym czasie? Co widzi wtedy klient? | B-02 AC1 — brak obsługi błędu integracji | Ryzyko, IT/Architektura | Wyjątki i błędy; Odporność operacyjna |
| P-09 | Wysoki | Co dzieje się, gdy klient zostanie znaleziony na liście sankcyjnej, także przy trafieniu częściowym? Kto weryfikuje trafienie i co widzi klient w tym czasie? | B-01 AC3 — tylko sprawdzenie, bez obsługi wyniku | Compliance | AML i sankcje |

## S4 Decyzja kredytowa — pokrycie: średnie

| ID | Priorytet | Pytanie | Podstawa | Adresat | Obszar |
|---|---|---|---|---|---|
| P-10 | Krytyczny | Czy istnieje ścieżka decyzji manualnej (np. dla wyników bliskich progowi lub nietypowych przypadków)? Kto ją podejmuje, w jakim czasie i jak klient jest informowany o oczekiwaniu? | B-03 przewiduje tylko decyzję pozytywną albo negatywną | Ryzyko, Biznes/Produkt | Decyzja i ścieżka manualna |
| P-11 | Wysoki | Jakie informacje klient otrzymuje przy decyzji negatywnej i jakim kanałem? Czy może poprosić o wyjaśnienie? | B-03 AC2 — brak opisu komunikacji decyzji negatywnej | Prawny, Biznes/Produkt | Decyzja; Obowiązki informacyjne |
| P-12 | Wysoki | Jak długo ważna jest decyzja kredytowa i przedstawiona oferta? Co się dzieje po upływie tego czasu? | B-03, A-04 — brak informacji o ważności | Ryzyko, Biznes/Produkt | Stany i cykl życia |

## S5 Prezentacja oferty — pokrycie: średnie

| ID | Priorytet | Pytanie | Podstawa | Adresat | Obszar |
|---|---|---|---|---|---|
| P-13 | Krytyczny | Jakie dokumenty i informacje muszą zostać przekazane klientowi przed zawarciem umowy, w jakiej formie i w którym momencie procesu? | A-04 prezentuje RRSO i koszty, ale nie obejmuje dokumentów przedumownych | Prawny, Compliance | Obowiązki informacyjne |
| P-14 | Średni | Czy zmiana kwoty lub okresu przez klienta na ekranie oferty wymaga ponownej oceny i decyzji? Do jakiej kwoty zmiana nie wymaga ponownej decyzji? | A-04 AC2 — zmiana kwoty po decyzji | Ryzyko | Reguły biznesowe |
| P-15 | Średni | Czy oferta zawiera produkty dodatkowe (np. ubezpieczenie)? Jeśli tak — czy są dobrowolne i jak wpływają na prezentowane koszty? | A-04 — brak informacji o produktach dodatkowych | Biznes/Produkt, Prawny | Koszty i parametry produktu |

## S6 Zawarcie umowy — pokrycie: niskie

| ID | Priorytet | Pytanie | Podstawa | Adresat | Obszar |
|---|---|---|---|---|---|
| P-16 | Wysoki | Jakim mechanizmem klient zawiera umowę (kod SMS, autoryzacja w aplikacji, inny podpis) i czy spełnia on wymogi silnego uwierzytelnienia oraz polityki banku? | C-01 AC2 przesądza „kod SMS” bez uzasadnienia | Bezpieczeństwo, Prawny | Zawarcie umowy i autoryzacja |
| P-17 | Wysoki | Jak obsługiwane jest odstąpienie klienta od umowy po jej zawarciu (termin, kanał, rozliczenie wypłaconych środków)? | Brak storki dotyczącej praw klienta po zawarciu umowy | Prawny, Operacje | Prawa klienta po zawarciu umowy |

## S7 Wypłata środków — pokrycie: średnie

| ID | Priorytet | Pytanie | Podstawa | Adresat | Obszar |
|---|---|---|---|---|---|
| P-18 | Wysoki | Co się dzieje, gdy po podpisaniu umowy nie uda się utworzyć rachunku kredytowego lub wypłacić środków (np. niedostępność systemu centralnego)? Czy umowa jest wtedy zawarta i kto obsługuje taki przypadek? | C-01 AC3–AC4 — brak obsługi błędów | Operacje, IT/Architektura | Księgowość i core banking; Wyjątki |
| P-19 | Średni | Czy wypłata jest możliwa tylko na rachunek w banku, czy także na rachunek w innym banku? Jeśli tak — jak weryfikowany jest właściciel rachunku? | C-01 AC4 „rachunek Kredytobiorcy” — nie określono jaki | Biznes/Produkt, Compliance | Reguły biznesowe |

## Pytania przekrojowe

| ID | Priorytet | Pytanie | Podstawa | Adresat | Obszar |
|---|---|---|---|---|---|
| P-20 | Wysoki | Jaka jest obowiązująca maksymalna kwota kredytu w kanale online: 50 000 zł czy 80 000 zł? Czy limit może różnić się wg klienta lub segmentu? | R-01, A-01 AC3, A-04 AC2 (50 000 zł) vs B-03 AC3 (80 000 zł) — zob. raport spójności K-01 | Biznes/Produkt, Ryzyko | Limity i progi |
| P-21 | Wysoki | Jakie zdarzenia procesu muszą być zapisywane do celów audytu i obsługi reklamacji i jak długo przechowywane? | Żadna storka nie opisuje audytu | Compliance, IT/Architektura | Audyt i logowanie |
| P-22 | Wysoki | Jaki czas odpowiedzi jest akceptowalny dla całego wniosku i dla poszczególnych kroków (ładowanie formularza, decyzja)? | „szybko” w A-01 AC2 i B-03 AC4 — brak wartości mierzalnych | Biznes/Produkt, IT/Architektura | Wydajność i dostępność |
| P-23 | Średni | Czy konsultant contact center lub oddziału widzi status wniosku online i może pomóc klientowi? Jak zgłaszane są reklamacje dotyczące procesu? | Brak opisu kanałów wsparcia | Operacje | Reklamacje i kontakt z klientem |

## Założenia

- Zastosowano pakiet „bankowość” na podstawie domeny materiału (kredyt konsumencki, BIK, rachunek kredytowy).
- Pytania o wymogi prawne sformułowano jako pytania do Prawnego/Compliance — skill nie przesądza treści przepisów.
