# Warsztat: weryfikacja danych klienta

**Data:** 15 grudnia 2026\
**Godzina:** 10:00--11:18\
**Typ spotkania:** Warsztat biznesowy / analiza procesu\
**Organizator:** Piotr Nowak\
**Uczestnicy:** Marta Zielińska (Analityk biznesowy), Piotr Nowak (PO
procesu kredytowego), Anna Kaczmarek (Ryzyko kredytowe), Tomasz Wójcik
(Operacje kredytowe), Ewa Lewandowska (Compliance)\
**Temat:** Usprawnienie weryfikacji danych klienta

## Transkrypt spotkania

**\[10:00:04\] Piotr Nowak:** Dzień dobry wszystkim. Poczekamy jeszcze
chwilę? Chyba mamy komplet. Marta, możesz nagrywać... znaczy,
transkrypcja już chyba działa. Dobra. Cel jest taki, żebyśmy przeszli
przez weryfikację danych klienta, bo obecnie mamy trochę ręcznej roboty,
kilka źródeł i generalnie nie zawsze wiadomo, czy dane są sprawdzone,
czy tylko ktoś je przepisał.

**\[10:00:31\] Marta Zielińska (BA):** Tak. Chciałabym przede wszystkim
ustalić, co dokładnie rozumiemy przez weryfikację danych i gdzie kończy
się zakres tego rozwiązania. Czy mówimy o całym procesie kredytowym?

**\[10:00:42\] Piotr Nowak:** Nie, nie. Bez scoringu, bez decyzji.
Silnik decyzyjny zostaje. My mamy przygotować dane, sprawdzić ich jakość
i przekazać dalej.

**\[10:00:55\] Anna Kaczmarek:** Tylko że z punktu widzenia ryzyka samo
przekazanie danych dalej to nie wszystko. Musimy wiedzieć, czy one są
aktualne, skąd pochodzą i czy były potwierdzone. Bo teraz w systemie
widzę kwotę dochodu, ale nie zawsze wiem, czy to oświadczenie klienta,
czy wartość z dokumentu.

**\[10:01:14\] Tomasz Wójcik:** No właśnie. Pracownik ma wniosek, potem
dokumenty, potem sprawdza jeszcze zewnętrzne źródło. Czasami robi sobie
notatkę w komentarzu. Jak ktoś przejmie sprawę, to musi czytać całą
historię, żeby dojść, co było zrobione.

**\[10:01:29\] Ewa Lewandowska:** I od razu zaznaczę, że nie chcemy po
prostu skopiować wszystkich danych z tych źródeł do jednego miejsca.
Musimy ustalić, co jest potrzebne, do jakiego celu i kto ma mieć dostęp.

**\[10:01:42\] Piotr Nowak:** Jasne. Ale docelowo chciałbym jeden ekran,
gdzie pracownik widzi wszystko.

**\[10:01:48\] Ewa Lewandowska:** Jeden ekran nie oznacza jeden poziom
dostępu.

**\[10:01:52\] Piotr Nowak:** Tak, tak, wiadomo.

**\[10:02:03\] Marta Zielińska (BA):** Dobra, czyli na razie zakres:
weryfikacja i prezentacja danych wejściowych. Nie liczymy zdolności i
nie podejmujemy decyzji kredytowej. Zgadza się?

**\[10:02:12\] Anna Kaczmarek:** Tak.

**\[10:02:13\] Tomasz Wójcik:** Tak.

**\[10:02:15\] Ewa Lewandowska:** Tak, pod warunkiem że nie zaczniemy
później dodawać jakichś automatycznych ocen klienta pod inną nazwą.

**\[10:02:24\] Piotr Nowak:** Dobra, zapisane.

**\[10:02:38\] Marta Zielińska (BA):** Jakie dane mamy weryfikować? Mam
na liście dane identyfikacyjne, adres, dochód, zatrudnienie,
zobowiązania i koszty gospodarstwa domowego.

**\[10:02:49\] Anna Kaczmarek:** Dodałabym liczbę osób w gospodarstwie.
I w przyszłości historię wpływów, ale to niekoniecznie teraz.

**\[10:02:58\] Ewa Lewandowska:** Z historią wpływów ostrożnie. To już
może być znacznie szerszy zakres danych. Nie wpisujmy tego jako
wymagania tylko dlatego, że może się kiedyś przydać.

**\[10:03:09\] Tomasz Wójcik:** W samym wniosku mamy PESEL, imię,
nazwisko, datę urodzenia, adres zamieszkania, adres korespondencyjny,
telefon, mail, pracodawcę, dochód netto i koszty. Nie wszystkie pola są
wymagane.

**\[10:03:25\] Piotr Nowak:** To może po prostu weryfikujmy wszystkie.
Będzie najprościej.

**\[10:03:30\] Ewa Lewandowska:** Nie. To nie jest argument za
przetwarzaniem wszystkich pól. Telefon i mail możemy potwierdzić jako
kanał kontaktu, ale to nie jest potwierdzenie tożsamości. A sam PESEL
też nie dowodzi, że osoba składająca wniosek jest jego właścicielem.

**\[10:03:46\] Marta Zielińska (BA):** Czyli potrzebujemy rozdzielić
typy weryfikacji. Identyfikacja, kontakt, dane finansowe?

**\[10:03:53\] Ewa Lewandowska:** Dokładnie.

**\[10:04:02\] Anna Kaczmarek:** W dochodach mamy jeszcze jeden problem.
Klient może mieć etat i na przykład najem. Dzisiaj czasem wpisują sumę,
czasem opisują drugie źródło w komentarzu.

**\[10:04:16\] Tomasz Wójcik:** Tak, a potem nie wiadomo, czy kwota 8
tysięcy to jedna pensja, czy pensja plus najem.

**\[10:04:22\] Piotr Nowak:** Ale czy naprawdę potrzebujemy rozbijać to
na osobne pozycje? Na końcu i tak silnik dostaje łączny dochód.

**\[10:04:30\] Anna Kaczmarek:** Potrzebujemy. Źródła mają różną
stabilność i różne dokumenty. Jeśli zapiszemy tylko sumę, tracimy
informację.

**\[10:04:40\] Piotr Nowak:** No dobrze, ale nie chciałbym, żebyśmy
zrobili z tego wielki moduł księgowy.

**\[10:04:45\] Marta Zielińska (BA):** Może każda pozycja dochodu będzie
osobnym rekordem: rodzaj, kwota, waluta, częstotliwość, okres i źródło
potwierdzenia. Suma może być wyliczana na potrzeby przekazania dalej.

**\[10:05:01\] Anna Kaczmarek:** Tak, o to chodzi.

**\[10:05:04\] Piotr Nowak:** Okej, ale sprawdźmy wpływ na integrację.
Na MVP nie chcę przebudowy silnika.

**\[10:05:14\] Marta Zielińska (BA):** Zapisuję jako kierunek: osobne
źródła dochodu, agregacja na potrzeby obecnego interfejsu do silnika. Do
potwierdzenia technicznego.

**\[10:05:25\] Tomasz Wójcik:** Jeszcze jedna rzecz. Czasem dokument ma
nazwisko bez polskich znaków, a we wniosku jest z polskimi. System
powinien to rozpoznawać.

**\[10:05:34\] Piotr Nowak:** No to normalizujemy tekst i po problemie.

**\[10:05:38\] Ewa Lewandowska:** Nie tak szybko. Możemy normalizować na
potrzeby porównania, ale nie możemy po cichu zmieniać danych źródłowych
i traktować tego jako potwierdzenia zgodności.

**\[10:05:50\] Anna Kaczmarek:** Zgoda. Potrzebujemy wyników: zgodne,
potencjalna rozbieżność, niezgodne.

**\[10:05:58\] Marta Zielińska (BA):** A co z literówką w nazwisku? Czy
blokujemy wniosek?

**\[10:06:04\] Tomasz Wójcik:** Nie. To powinno trafić do pracownika do
wyjaśnienia. Natomiast niezgodny numer identyfikacyjny to już inna
sprawa.

**\[10:06:14\] Piotr Nowak:** Czyli przy literówce ostrzeżenie, przy
niezgodnym PESEL-u blokada?

**\[10:06:20\] Tomasz Wójcik:** Blokada automatycznego przekazania do
oceny, nie całego wniosku. Pracownik musi móc wyjaśnić sytuację.

**\[10:06:29\] Ewa Lewandowska:** I musi być powód rozstrzygnięcia. Nie
może być przycisku „zaakceptuj mimo wszystko" bez uzasadnienia.

**\[10:06:38\] Marta Zielińska (BA):** Czyli krytyczna rozbieżność
zatrzymuje automatyczne przekazanie. Ręczne rozstrzygnięcie jest możliwe
dla uprawnionego pracownika, z uzasadnieniem i historią.

**\[10:06:49\] Anna Kaczmarek:** Tak, tylko musimy jeszcze określić,
które rozbieżności są krytyczne.

**\[10:06:56\] Piotr Nowak:** To chyba oczywiste, PESEL i data
urodzenia.

**\[10:07:00\] Ewa Lewandowska:** Nie wpisujmy listy na podstawie
intuicji. Potwierdzimy ją z właścicielami procesu.

**\[10:07:08\] Marta Zielińska (BA):** Dobrze, lista pól krytycznych ---
do ustalenia.

**\[10:07:19\] Tomasz Wójcik:** Przejdźmy do dochodu. Obecnie
porównujemy kwotę z wniosku z dokumentem. Jeśli różnica jest niewielka,
pracownik zwykle uznaje, że jest okej.

**\[10:07:30\] Piotr Nowak:** To ustawmy 5%. Jak różnica nie przekracza
5%, to zgodne. Proste.

**\[10:07:36\] Anna Kaczmarek:** Nie możemy tak tego ustalić bez danych.
Pięć procent przy dochodzie 3 tysiące to co innego niż przy 20
tysiącach. I jeszcze dochodzi rodzaj źródła, okres, premie, niepełny
miesiąc.

**\[10:07:51\] Piotr Nowak:** Ale jakiś próg musi być.

**\[10:07:54\] Anna Kaczmarek:** Może być, ale musi wynikać z analizy. I
być może różny dla różnych źródeł dochodu.

**\[10:08:03\] Marta Zielińska (BA):** Czyli próg 5% traktujemy jako
propozycję, nie decyzję?

**\[10:08:08\] Anna Kaczmarek:** Tak. Potrzebujemy analizy danych
historycznych i zatwierdzenia przez ryzyko.

**\[10:08:16\] Piotr Nowak:** Dobrze. Niech będzie otwarte.

**\[10:08:24\] Tomasz Wójcik:** A jeśli klient deklaruje 6 tysięcy, a
dokument pokazuje 5700? Co pokazujemy pracownikowi?

**\[10:08:31\] Piotr Nowak:** Najniższą wartość. Bezpieczniej.

**\[10:08:36\] Anna Kaczmarek:** Nie zawsze. Dokument może być za
niepełny miesiąc, może mieć jednorazowe potrącenie. Nie chcę, żeby
system sam wybierał kwotę.

**\[10:08:45\] Marta Zielińska (BA):** Czyli pokazujemy obie wartości,
źródła i okresy. Wartość przyjęta do oceny wynika z reguły ryzyka albo
decyzji uprawnionej osoby?

**\[10:08:56\] Anna Kaczmarek:** Tak.

**\[10:08:59\] Ewa Lewandowska:** Przy ręcznej zmianie musi być
uzasadnienie i pełna historia. Nie nadpisujemy poprzedniej wartości.

**\[10:09:07\] Tomasz Wójcik:** I status dokumentu nieczytelny. To
częste.

**\[10:09:12\] Piotr Nowak:** To jest po prostu brak dokumentu, nie?

**\[10:09:15\] Tomasz Wójcik:** Nie do końca. Klient coś wysłał, tylko
nie da się odczytać. Potrzebuje komunikatu, żeby wysłał lepszą kopię, a
nie że nic nie dostarczył.

**\[10:09:27\] Marta Zielińska (BA):** Rozdzielamy „brak dokumentu" i
„dokument nieczytelny".

**\[10:09:32\] Ewa Lewandowska:** I powiadomienie nie powinno ujawniać
kwot ani szczegółów finansowych zwykłym SMS-em. Ogólny komunikat i
bezpieczny kanał.

**\[10:09:44\] Piotr Nowak:** Jasne.

**\[10:09:53\] Marta Zielińska (BA):** Aktualność dokumentów. Mamy jakiś
standard?

**\[10:09:58\] Piotr Nowak:** Dajmy 30 dni. Dokument starszy niż 30 dni
jest nieważny.

**\[10:10:04\] Tomasz Wójcik:** Ale jaki dokument? Zaświadczenie o
zatrudnieniu? Wyciąg? Dowód osobisty?

**\[10:10:11\] Anna Kaczmarek:** To nie może być jedna reguła. Wyciąg
dotyczy konkretnego okresu. Dokument tożsamości ma datę ważności.
Zaświadczenie ma datę wystawienia, ale ważność danych może być inna.

**\[10:10:25\] Ewa Lewandowska:** Trzeba rozdzielić datę wystawienia,
okres danych, datę pozyskania i datę ważności, jeśli występuje.

**\[10:10:35\] Marta Zielińska (BA):** Czyli system przechowuje te daty,
a reguła aktualności zależy od typu dokumentu i danych?

**\[10:10:42\] Anna Kaczmarek:** Tak. Konkretne limity zatwierdzimy
później.

**\[10:10:47\] Piotr Nowak:** Dobra, 30 dni nie jest globalne. Zapisane.

**\[10:10:55\] Tomasz Wójcik:** Kolejny temat: zobowiązania. Mamy dane
zadeklarowane przez klienta i dane z zewnętrznego źródła. Czasem źródło
zwraca coś, czego klient nie rozpoznaje.

**\[10:11:07\] Anna Kaczmarek:** Chcemy porównywać kwoty rat, rodzaj
zobowiązania, status i datę aktualności.

**\[10:11:15\] Piotr Nowak:** To odpytywanie powinno robić się
automatycznie po wysłaniu wniosku.

**\[10:11:20\] Ewa Lewandowska:** Pod warunkiem że spełnione są warunki
prawne i procesowe. Musimy wiedzieć, jaki jest zakres upoważnienia
klienta i na jakich zasadach robimy zapytanie. Nie każde API, do którego
mamy dostęp, możemy wykorzystywać w dowolnym celu.

**\[10:11:36\] Piotr Nowak:** Tak, oczywiście, to będzie po stronie
integracji.

**\[10:11:41\] Marta Zielińska (BA):** Czy ponawiamy zapytanie przy
każdej zmianie wniosku?

**\[10:11:46\] Anna Kaczmarek:** Nie. Zmiana telefonu nie ma znaczenia
dla zobowiązań. Zmiana danych finansowych albo upływ określonego czasu
może uzasadniać odświeżenie.

**\[10:11:58\] Tomasz Wójcik:** Dajmy przycisk „odśwież dane", bo czasem
pracownik potrzebuje tego ręcznie.

**\[10:12:04\] Ewa Lewandowska:** Tylko dla określonych ról i z limitem.
Nie chcemy przypadkowego odpytywania źródła dziesięć razy.

**\[10:12:12\] Marta Zielińska (BA):** Czyli potrzebujemy reguły, kiedy
system odświeża automatycznie, kto może uruchomić ręcznie i jak często.
Wartości limitów nie mamy.

**\[10:12:25\] Piotr Nowak:** Tak.

**\[10:12:31\] Tomasz Wójcik:** A co robimy, jak źródło nie odpowiada?
Teraz pracownik klika ponów, czeka, znowu klika.

**\[10:12:39\] Piotr Nowak:** Ustawmy trzy próby. Po trzeciej oznaczamy
jako zweryfikowane ręcznie.

**\[10:12:44\] Anna Kaczmarek:** Nie, chwila. Brak odpowiedzi to nie
jest wynik weryfikacji. Nie możemy tego oznaczyć jako zweryfikowane.

**\[10:12:51\] Ewa Lewandowska:** Dokładnie. Brak danych nie jest
potwierdzeniem danych.

**\[10:12:56\] Marta Zielińska (BA):** Rozdzielmy statusy: oczekuje na
odpowiedź, błąd techniczny, brak danych w źródle, wynik niejednoznaczny,
wymaga ponowienia, zweryfikowano.

**\[10:13:09\] Tomasz Wójcik:** I po wyczerpaniu prób do kolejki
operacyjnej.

**\[10:13:14\] Piotr Nowak:** Dobra. Trzy próby jakoś brzmią sensownie.

**\[10:13:19\] Ewa Lewandowska:** Ale to nadal propozycja. Musimy
sprawdzić ograniczenia dostawcy i odstępy między próbami.

**\[10:13:27\] Anna Kaczmarek:** Tak. I po wyczerpaniu prób status
pozostaje nierozstrzygnięty, nie pozytywny.

**\[10:13:36\] Marta Zielińska (BA):** Zapisane.

**\[10:13:44\] Piotr Nowak:** Jeszcze duplikaty. Jeśli klient składa
drugi wniosek, nie chcę, żebyśmy za każdym razem robili wszystko od
nowa.

**\[10:13:52\] Tomasz Wójcik:** To byłoby wygodne. Często mamy dwa
wnioski tego samego klienta w krótkim odstępie.

**\[10:14:00\] Anna Kaczmarek:** Możemy rozważyć ponowne wykorzystanie
danych, jeśli są aktualne.

**\[10:14:05\] Ewa Lewandowska:** Nie automatycznie. Musimy sprawdzić
cel, zakres upoważnienia, aktualność i kontekst. Dane pobrane do jednego
procesu nie muszą być automatycznie wykorzystywane w drugim.

**\[10:14:18\] Piotr Nowak:** Czyli w MVP każdy wniosek ma osobny zestaw
wyników?

**\[10:14:23\] Marta Zielińska (BA):** To wydaje się bezpiecznym
założeniem na start, ale potwierdźmy je formalnie. Mechanizm ponownego
użycia poza MVP.

**\[10:14:33\] Ewa Lewandowska:** Tak, do potwierdzenia.

**\[10:14:40\] Tomasz Wójcik:** Przejdźmy do kolejki ręcznej. Chciałbym
widzieć sprawy, które wymagają wyjaśnienia, powód, źródła i historię.

**\[10:14:48\] Piotr Nowak:** Każdy pracownik operacji powinien móc
zamknąć sprawę. Nie ma sensu robić kolejek akceptacyjnych.

**\[10:14:54\] Ewa Lewandowska:** Nie zgadzam się. Uprawnienia muszą
zależeć od roli. Nie każdy może zatwierdzić każde odstępstwo.

**\[10:15:03\] Anna Kaczmarek:** Dla wybranych wyjątków potrzebujemy
zasady dwóch par oczu. Na przykład ręczne zaakceptowanie danych
finansowych mimo istotnej rozbieżności.

**\[10:15:15\] Tomasz Wójcik:** Czyli pracownik przygotowuje
rozstrzygnięcie, a druga osoba zatwierdza?

**\[10:15:21\] Ewa Lewandowska:** Tak. I system ma sprawdzać, czy to
dwie różne osoby. Samo ostrzeżenie nie wystarczy.

**\[10:15:30\] Piotr Nowak:** Okej, maker-checker dla wybranych
przypadków.

**\[10:15:36\] Marta Zielińska (BA):** Potrzebujemy statusu „oczekuje na
drugą akceptację". Lista przypadków i macierz ról pozostają do
ustalenia.

**\[10:15:48\] Tomasz Wójcik:** Tak, bo dzisiaj czasem nie wiadomo, do
kogo sprawa wróciła.

**\[10:15:56\] Ewa Lewandowska:** I każda ręczna ingerencja musi mieć
ślad. Kto, kiedy, jaka wartość przed i po, uzasadnienie.

**\[10:16:07\] Marta Zielińska (BA):** Czy zapisujemy też samo
wyświetlenie danych?

**\[10:16:11\] Ewa Lewandowska:** To zależy od analizy bezpieczeństwa i
wymagań audytowych. Na pewno działania zmieniające dane i wyniki
kontroli. Dostęp do historii też może wymagać rejestrowania.

**\[10:16:22\] Anna Kaczmarek:** Potrzebujemy też raportu: ile spraw
trafia do ręcznej weryfikacji, z jakich powodów i ile czasu zajmuje
obsługa.

**\[10:16:31\] Piotr Nowak:** Dashboard?

**\[10:16:33\] Tomasz Wójcik:** Na początek wystarczy eksport dla
kierownika. Dashboard możemy zrobić później.

**\[10:16:39\] Piotr Nowak:** Dobra, eksport na MVP.

**\[10:16:43\] Ewa Lewandowska:** Ale z ograniczonym zakresem danych.
Nie chcę pełnych numerów identyfikacyjnych w pliku, który ktoś pobierze
na pulpit.

**\[10:16:53\] Marta Zielińska (BA):** Zapisuję eksport raportowy z
kontrolą uprawnień i minimalizacją danych.

**\[10:17:02\] Piotr Nowak:** Powiadomienia. Chciałbym, żeby system
automatycznie wysyłał SMS albo mail, jeśli brakuje dokumentu.

**\[10:17:09\] Tomasz Wójcik:** I przypomnienie, jeśli klient nie
zareaguje.

**\[10:17:14\] Piotr Nowak:** Po trzech dniach.

**\[10:17:17\] Tomasz Wójcik:** Roboczych czy kalendarzowych?

**\[10:17:20\] Piotr Nowak:** No właśnie. Nie wiem, trzeba ustalić.

**\[10:17:25\] Ewa Lewandowska:** Do tego maksymalna liczba przypomnień,
preferowany kanał, treść i moment zakończenia komunikacji. I nie
wysyłamy szczegółów finansowych zwykłym SMS-em.

**\[10:17:37\] Anna Kaczmarek:** Zdecydowanie. Nie piszmy „Twój dochód
jest niezgodny". To może być dopiero wstępna rozbieżność. Komunikat
raczej o potrzebie uzupełnienia informacji.

**\[10:17:49\] Marta Zielińska (BA):** Czyli automatyczne powiadomienia
są potrzebą, ale harmonogram i kanały do ustalenia.

**\[10:17:57\] Piotr Nowak:** Tak.

**\[10:18:03\] Tomasz Wójcik:** Jeszcze wydajność. Teraz otwarcie sprawy
trwa czasem kilka sekund. Chciałbym, żeby było szybciej.

**\[10:18:11\] Piotr Nowak:** Dwie sekundy maksymalnie.

**\[10:18:14\] Marta Zielińska (BA):** Dla samego podsumowania? Przy
jakim obciążeniu?

**\[10:18:18\] Piotr Nowak:** Dla podsumowania sprawy. Obciążenie
ustalimy z IT.

**\[10:18:24\] Ewa Lewandowska:** Dane szyfrowane w transmisji i
przechowywaniu zgodnie ze standardami organizacji. Dostęp oparty o role,
retencja, separacja środowisk.

**\[10:18:35\] Tomasz Wójcik:** I możliwość zapisania pracy. Jak
pracownik wpisze komentarz i przeglądarka mu się zamknie, nie może tego
stracić.

**\[10:18:43\] Marta Zielińska (BA):** Czyli automatyczny zapis roboczy?

**\[10:18:46\] Tomasz Wójcik:** Tak, przynajmniej komentarzy i danych
uzupełnianych ręcznie.

**\[10:18:51\] Ewa Lewandowska:** Ale trzeba rozróżnić zapis roboczy od
zatwierdzenia. Nie każda zmiana ma od razu stawać się oficjalnym
wynikiem.

**\[10:19:00\] Marta Zielińska (BA):** Jasne.

**\[10:19:07\] Piotr Nowak:** Dobra, chyba mamy większość. Marta, możesz
podsumować?

**\[10:19:11\] Marta Zielińska (BA):** Spróbuję. System ma zebrać dane z
wniosku i zatwierdzonych źródeł, pokazać ich pochodzenie, daty i wyniki
porównania. Dane dochodowe przechowujemy jako osobne źródła, nie tylko
jedną sumę. Rozbieżności mają różne poziomy, a krytyczne zatrzymują
automatyczne przekazanie do oceny. Nie liczymy zdolności i nie
podejmujemy decyzji.

**\[10:19:38\] Anna Kaczmarek:** Dodałabym, że wynik niejednoznaczny i
brak odpowiedzi nie mogą być traktowane jako sukces.

**\[10:19:45\] Tomasz Wójcik:** Kolejka ręczna, powody skierowania,
historia i status drugiej akceptacji dla wybranych przypadków.

**\[10:19:54\] Ewa Lewandowska:** Role, minimalizacja danych, ślad
audytowy, zasady ponownych zapytań i bezpieczne powiadomienia.

**\[10:20:04\] Piotr Nowak:** I raport eksportowany dla kierownika, bez
dashboardu na start.

**\[10:20:10\] Marta Zielińska (BA):** Dobrze. Chciałabym jeszcze
potwierdzić liczby, które padły: 5% różnicy dochodu, 30 dni, trzy próby
i przypomnienie po trzech dniach. Żadna z tych wartości nie jest
zatwierdzona jako reguła, prawda?

**\[10:20:25\] Anna Kaczmarek:** 5% --- nie. Potrzebujemy analizy.

**\[10:20:29\] Tomasz Wójcik:** Trzy próby --- propozycja do sprawdzenia
z dostawcą.

**\[10:20:34\] Ewa Lewandowska:** 30 dni nie jest globalne.
Przypomnienia wymagają ustalenia kalendarza i limitów.

**\[10:20:42\] Piotr Nowak:** Tak, potwierdzam. Nie wpisujmy tych
wartości jako zatwierdzonych wymagań.

**\[10:20:50\] Marta Zielińska (BA):** Super. Przygotuję backlog,
statusy i listę pytań. Jeszcze jedna rzecz: czy mamy właścicieli dla
otwartych tematów?

**\[10:21:00\] Anna Kaczmarek:** Progi i aktualność danych po stronie
ryzyka. Mogę przygotować propozycję.

**\[10:21:07\] Ewa Lewandowska:** Zakres danych, podstawy i retencja po
mojej stronie, ale będę potrzebować opisu integracji.

**\[10:21:15\] Tomasz Wójcik:** Statusy operacyjne i kolejka ---
przygotuję przykłady spraw.

**\[10:21:21\] Piotr Nowak:** Ja potwierdzę priorytety i MVP.

**\[10:21:26\] Marta Zielińska (BA):** Dobrze. To jeszcze pytanie o
termin. Chcielibyśmy mieć backlog na piątek, ale nie wiem, czy wszystkie
odpowiedzi zdążymy zebrać.

**\[10:21:35\] Piotr Nowak:** Przygotuj wersję roboczą na piątek.
Otwarte tematy oznacz. Nie blokuj całego backlogu.

**\[10:21:43\] Anna Kaczmarek:** Tak, tylko nie wpisujmy założeń jako
reguł.

**\[10:21:49\] Marta Zielińska (BA):** Jasne. Dzięki wszystkim.

**\[10:21:53\] Tomasz Wójcik:** Dzięki.

**\[10:21:54\] Ewa Lewandowska:** Dziękuję.

**\[10:21:56\] Piotr Nowak:** Dzięki, do usłyszenia.

**\[10:21:59\] System:** Spotkanie zakończone.

------------------------------------------------------------------------

## Fragmenty czatu spotkania

**\[10:08:12\] Piotr Nowak:** Wrzucam na czat: „5% różnicy dochodu =
zgodność".\
**\[10:08:29\] Anna Kaczmarek:** Proszę nie traktować tego jako
ustalenia --- wymaga analizy i akceptacji ryzyka.\
**\[10:08:42\] Marta Zielińska:** Oznaczam jako propozycję otwartą, nie
regułę.

**\[10:12:58\] Tomasz Wójcik:** Czy możemy mieć osobny status dla braku
odpowiedzi z API?\
**\[10:13:04\] Ewa Lewandowska:** Tak. Brak odpowiedzi nie może być
mapowany na wynik pozytywny.

**\[10:16:27\] Tomasz Wójcik:** Raport na start jako eksport, bez
dashboardu.\
**\[10:16:46\] Piotr Nowak:** Potwierdzam.

------------------------------------------------------------------------

# Notatki po spotkaniu --- automatycznie wygenerowane

-   Usprawnienie dotyczy weryfikacji danych wejściowych, nie obliczania
    zdolności kredytowej.
-   Należy przygotować model danych dla wielu źródeł dochodu.
-   Należy rozdzielić statusy rozbieżności, braków danych i błędów
    technicznych.
-   Należy zaprojektować kolejkę spraw wymagających ręcznej obsługi.
-   Należy uwzględnić historię zmian i uprawnienia.
-   Należy przygotować propozycję raportu operacyjnego.
-   Otwarte: progi tolerancji, aktualność danych, retry integracji, role
    i maker-checker, powiadomienia, retencja, szczegóły NFR.
