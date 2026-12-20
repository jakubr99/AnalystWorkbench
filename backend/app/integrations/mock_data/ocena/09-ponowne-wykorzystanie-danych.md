# Transkrypt spotkania Teams — ponowne wykorzystanie danych klienta

**Czas:** 48 minut  
**Uczestnicy:**
- Marta Zielińska — Analityk biznesowy (BA), prowadzi spotkanie
- Piotr Nowak — Product Owner (PO)
- Anna Kaczmarek — Ryzyko
- Tomasz Wójcik — Operacje
- Ewa Lewandowska — Compliance

---

## Transkrypt

**[09:00:04] Marta (BA):** Celem spotkania jest ustalenie, co robimy z danymi i dokumentami klienta, kiedy składa kolejny wniosek. Mamy już w backlogu B-01 dotyczącą prezentacji i weryfikacji danych w ramach wniosku. Nie chcę tworzyć drugiej historii opisującej dokładnie ten sam proces.

**[09:00:31] Piotr (PO):** Klient nie powinien za każdym razem wpisywać wszystkiego od nowa. Jeżeli składa drugi wniosek po tygodniu, część danych już mamy.

**[09:00:44] Anna (Ryzyko):** „Część danych” to ważne zastrzeżenie. Nie możemy zakładać, że skoro coś było prawidłowe przy poprzednim wniosku, to jest prawidłowe dzisiaj. Szczególnie dochód i zatrudnienie.

**[09:00:58] Tomasz (Operacje):** Operacyjnie ponowne przepisywanie to strata czasu. Konsultanci kopiują dane ręcznie, pojawiają się literówki. Ja bym kopiował cały poprzedni wniosek i pozwalał go edytować.

**[09:01:14] Ewa (Compliance):** Nie kopiowałabym całego wniosku bez rozróżnienia. Musimy oddzielić dane klienta od danych konkretnej sprawy.

**[09:01:32] Marta (BA):** Zapisuję trzy koncepcje: ponowne użycie danych, kopiowanie całego wniosku i rozdzielenie danych profilu od danych sprawy. Na razie żadna nie jest decyzją.

**[09:02:01] Piotr (PO):** Dla MVP najważniejsze jest ograniczenie liczby pól, które klient musi ponownie wypełniać. Nie chcę teraz budować rozbudowanego profilu klienta.

**[09:02:15] Anna (Ryzyko):** Możemy pokazać dane z poprzedniego wniosku jako podpowiedź, ale klient albo pracownik musi je potwierdzić. Nie mogą automatycznie przechodzić jako aktualne.

**[09:02:28] Tomasz (Operacje):** To nadal oznacza przeklikiwanie wszystkiego. Jeżeli klient składa kolejny wniosek następnego dnia, naprawdę chcemy pytać ponownie o adres korespondencyjny?

**[09:02:41] Ewa (Compliance):** Nie przesądzajmy teraz, które pola. To zależy od celu i rodzaju danych. Niektóre mogą być użyte ponownie, inne wymagają aktualizacji albo ponownego potwierdzenia.

**[09:03:02] Marta (BA):** Potrzebujemy klasyfikacji pól. Czy mamy taką macierz?

**[09:03:08] Anna (Ryzyko):** Nie mamy kompletnej. Ryzyko może wskazać pola istotne dla oceny, ale właściciele danych i Compliance muszą potwierdzić pozostałe.

**[09:03:25] Piotr (PO):** To nie blokujmy całego rozwiązania. Przyjmijmy, że w MVP ponownie wykorzystujemy wszystkie dane, a listę wyjątków dopracujemy później.

**[09:03:37] Ewa (Compliance):** Nie. To za szerokie założenie. Nie zatwierdzę ponownego wykorzystania wszystkich danych bez klasyfikacji.

**[09:03:49] Piotr (PO):** Jasne, wycofuję tę propozycję. Nie wpisujmy takiej reguły.

**[09:04:02] Marta (BA):** Zapisuję: propozycja ponownego wykorzystania wszystkich danych została wycofana i nie jest decyzją.

**[09:04:20] Tomasz (Operacje):** A dokumenty? Jeżeli klient tydzień temu przesłał zaświadczenie o zatrudnieniu, możemy podpiąć ten sam plik do kolejnego wniosku?

**[09:04:34] Anna (Ryzyko):** Zależy od rodzaju dokumentu i jego aktualności. Zaświadczenie może się zdezaktualizować. Niektóre dokumenty mogą być użyte dłużej.

**[09:04:49] Ewa (Compliance):** Nie utożsamiajmy technicznego podpięcia pliku z decyzją, że wolno go wykorzystać w nowej sprawie. Potrzebujemy reguł retencji, celu przetwarzania i aktualności.

**[09:05:07] Piotr (PO):** Czyli nie podejmujemy decyzji o ponownym użyciu dokumentów?

**[09:05:13] Ewa (Compliance):** Tak. To pozostaje otwarte. Potrzebne są zasady dla poszczególnych typów dokumentów.

**[09:05:29] Marta (BA):** Nie tworzę więc wymagania „system automatycznie dołącza dokumenty z poprzedniego wniosku”. Zapisuję pytanie otwarte dotyczące ponownego użycia dokumentów, ich aktualności i podstawy wykorzystania.

**[09:06:01] Piotr (PO):** Proponuję, żeby system pobierał z poprzedniego wniosku imię, nazwisko, adres zamieszkania i adres korespondencyjny. Użytkownik widzi te wartości i może je poprawić.

**[09:06:16] Anna (Ryzyko):** Imię i nazwisko też mogą wymagać potwierdzenia. Nie zakładajmy, że są niezmienne.

**[09:06:27] Tomasz (Operacje):** Jeżeli każemy potwierdzać każde pole osobno, formularz będzie trwał pięć minut zamiast trzydziestu sekund.

**[09:06:40] Ewa (Compliance):** Możemy mieć jeden krok potwierdzenia danych, ale musi być jasne, co klient potwierdza. Nie może być domyślnego zatwierdzenia przez samo przejście dalej, jeśli nie mamy takiej decyzji.

**[09:06:57] Marta (BA):** Czy zgadzamy się przynajmniej na samą funkcję prezentacji wybranych danych?

**[09:07:13] Piotr (PO):** Tak, to potrzebne.

**[09:07:18] Anna (Ryzyko):** Tak, pod warunkiem że nie oznacza automatycznej aktualności danych.

**[09:07:25] Ewa (Compliance):** Zgoda na prezentację jako propozycji do weryfikacji, nie na automatyczne uznanie ich za aktualne.

**[09:07:39] Tomasz (Operacje):** Zgoda.

**[09:07:44] Marta (BA):** Decyzja: system ma umożliwić prezentację wybranych danych z poprzedniego wniosku jako wartości proponowanych do ponownego wykorzystania, z możliwością ich edycji. Nie oznacza to automatycznego potwierdzenia aktualności.

**[09:08:06] Piotr (PO):** A może od razu zróbmy jeden profil klienta, niezależnie od wniosku. Każdy kolejny wniosek korzysta z profilu.

**[09:08:20] Ewa (Compliance):** To inna architektura i inny model odpowiedzialności. Nie ustaliliśmy właściciela profilu, historii zmian ani tego, czy dane mogą być wspólne dla wszystkich produktów.

**[09:08:35] Anna (Ryzyko):** Część danych może być inna w zależności od wniosku. Nie chcę, żeby aktualizacja w jednym nadpisywała dane wykorzystywane w innym.

**[09:08:50] Tomasz (Operacje):** Ale bez wspólnego profilu będziemy mieli duplikaty.

**[09:08:57] Piotr (PO):** To propozycja na przyszłość. Nie musimy tego robić w MVP.

**[09:09:05] Marta (BA):** Profil klienta jako centralne źródło danych nie jest decyzją na MVP. Zapisuję jako potencjalny kierunek poza obecnym zakresem, do osobnej analizy.

**[09:09:20] Anna (Ryzyko):** Jeżeli dane zostaną skopiowane do nowego wniosku, musimy wiedzieć, skąd pochodzą. Analityk powinien odróżnić dane podane teraz od przeniesionych z poprzedniej sprawy.

**[09:09:34] Marta (BA):** Czy potrzebujemy źródła i daty pozyskania dla każdego pola?

**[09:09:41] Anna (Ryzyko):** To byłoby najlepsze, ale nie wiem, czy technicznie mamy to w modelu danych.

**[09:09:49] Tomasz (Operacje):** Dla operacji wystarczy informacja, że pole pochodzi z poprzedniego wniosku.

**[09:09:57] Ewa (Compliance):** Nie zakładajmy, że to wystarczy dla audytu. Powinniśmy znać źródło i czas pozyskania, o ile takie dane są dostępne.

**[09:10:12] Piotr (PO):** Przyjmijmy to jako wymaganie, a IT niech powie, co jest możliwe.

**[09:10:18] Marta (BA):** Czy decyzją jest, że użytkownik ma widzieć źródło, czy tylko że system ma zachować pochodzenie?

**[09:10:31] Anna (Ryzyko):** System musi zachować pochodzenie. Nie przesądzam, czy każda informacja ma być widoczna na ekranie.

**[09:10:43] Ewa (Compliance):** Zgoda. Pochodzenie i data pozyskania powinny być dostępne w danych audytowych, jeśli są dostępne w źródle.

**[09:10:57] Tomasz (Operacje):** Użytkownik operacyjny powinien przynajmniej rozpoznać, że wartość została przeniesiona.

**[09:11:08] Piotr (PO):** To ma sens.

**[09:11:13] Marta (BA):** Zapisuję: zachowanie informacji o pochodzeniu danych i dacie ich pozyskania, jeśli jest dostępna. Sposób prezentacji użytkownikowi i zakres widoczności pozostają do zaprojektowania.

**[09:11:34] Piotr (PO):** Czyli dane przenosimy z poprzedniego wniosku, użytkownik może je poprawić, zachowujemy źródło.

**[09:11:42] Anna (Ryzyko):** Nie wiemy, które dane przenosimy. Mamy decyzję o prezentowaniu wybranych danych, ale lista pól nie jest ustalona.

**[09:11:53] Marta (BA):** Poprawiam notatkę. Lista pól do zatwierdzenia. Nie zapisuję „wszystkie dane”.

**[09:12:10] Tomasz (Operacje):** A jeżeli poprzedni wniosek jest odrzucony? Czy wtedy też możemy skorzystać z danych?

**[09:12:18] Anna (Ryzyko):** Sam status wniosku nie musi oznaczać, że dane są nieprawidłowe. Nie odpowiemy bez rozróżnienia przyczyn odrzucenia.

**[09:12:31] Ewa (Compliance):** I bez ustalenia, czy dane z takiego wniosku mogą być ponownie wykorzystane.

**[09:12:44] Piotr (PO):** To może ograniczmy funkcję do poprzedniego wniosku zakończonego pozytywnie.

**[09:12:51] Anna (Ryzyko):** Nie wiem, czy to właściwe kryterium. Pozytywny wynik nie gwarantuje aktualności, a negatywny nie oznacza, że wszystkie dane są błędne.

**[09:13:03] Ewa (Compliance):** Nie zatwierdzajmy filtra po statusie, dopóki nie przeanalizujemy podstaw.

**[09:13:14] Piotr (PO):** OK, wycofuję ograniczenie do pozytywnie zakończonych wniosków.

**[09:13:23] Marta (BA):** Zapisuję jako wycofaną propozycję. Kryteria wyboru poprzedniego wniosku pozostają otwarte.

**[09:13:42] Tomasz (Operacje):** Konsultant będzie chciał wybrać konkretny poprzedni wniosek, jeśli klient ma ich kilka.

**[09:13:50] Anna (Ryzyko):** To rozsądne, ale czy klient ma wybierać, czy pracownik?

**[09:13:58] Piotr (PO):** Na pierwszą wersję pracownik. Klient nie musi widzieć listy starych spraw.

**[09:14:06] Ewa (Compliance):** To może być rozwiązanie, ale potrzebujemy macierzy uprawnień. Nie każdy pracownik powinien mieć dostęp do wszystkich spraw klienta.

**[09:14:18] Tomasz (Operacje):** W MVP pracownik wybiera poprzedni wniosek z listy tych, do których ma dostęp.

**[09:14:28] Anna (Ryzyko):** Nie przesądzajmy, że lista będzie dostępna. Możemy ustalić potrzebę wyboru źródła, a IT i bezpieczeństwo określą sposób ograniczenia dostępu.

**[09:14:41] Marta (BA):** Potrzeba operacyjna: możliwość wskazania źródłowego wniosku spośród spraw, do których pracownik jest uprawniony. Model uprawnień do potwierdzenia. Czy akceptujemy?

**[09:14:54] Piotr (PO):** Tak.

**[09:14:57] Anna (Ryzyko):** Tak, z zastrzeżeniem, że to nie rozstrzyga, jakie dane wolno pobrać.

**[09:15:03] Ewa (Compliance):** Zgoda na poziomie potrzeby. Szczegóły dostępu do ustalenia.

**[09:15:13] Marta (BA):** Zapisane.

**[09:15:26] Tomasz (Operacje):** Jeżeli klient ma dwa aktywne wnioski i konsultant poprawi adres w jednym, drugi też powinien dostać nowy adres.

**[09:15:37] Anna (Ryzyko):** Absolutnie nie automatycznie. To byłoby nadpisywanie danych w innej sprawie.

**[09:15:45] Piotr (PO):** Możemy przecież trzymać jedną wspólną wartość adresu.

**[09:15:52] Ewa (Compliance):** Nie mamy zatwierdzonego wspólnego profilu ani reguł synchronizacji.

**[09:16:02] Marta (BA):** Czyli edycja danych w jednym wniosku nie może automatycznie aktualizować pozostałych?

**[09:16:10] Anna (Ryzyko):** Tak. Dane w kontekście konkretnego wniosku muszą pozostać odseparowane, dopóki nie ustalimy innego modelu.

**[09:16:21] Ewa (Compliance):** Zgadzam się. Zmiana w jednym wniosku nie może po cichu zmieniać danych w innej sprawie.

**[09:16:29] Piotr (PO):** W porządku, przyjmijmy to.

**[09:16:34] Tomasz (Operacje):** Czyli jeśli pracownik poprawi adres w nowym wniosku, stary pozostaje bez zmian?

**[09:16:40] Anna (Ryzyko):** Tak.

**[09:16:43] Marta (BA):** Decyzja: edycja danych w ramach jednego wniosku nie aktualizuje automatycznie danych w innych wnioskach tego klienta.

**[09:17:01] Piotr (PO):** Ale czy to oznacza, że jeśli klient poda nowy adres w pierwszym wniosku, to przy drugim nadal zobaczy stary adres? To będzie wyglądało jak błąd.

**[09:17:12] Tomasz (Operacje):** Właśnie. Konsultant będzie musiał pamiętać, że klient podał nowy adres gdzie indziej.

**[09:17:20] Anna (Ryzyko):** Możemy pokazać nową wartość jako propozycję, ale nie nadpisywać jej automatycznie. To inny mechanizm.

**[09:17:30] Ewa (Compliance):** Tak, pod warunkiem że użytkownik widzi, z którego wniosku pochodzi propozycja i może zdecydować, czy wykorzystać ją w aktualnej sprawie. Nie może być automatycznej synchronizacji.

**[09:17:45] Piotr (PO):** To jest lepsze. Wycofujemy całkowity brak przepływu informacji między wnioskami. Dane mogą być proponowane do użycia, ale bez automatycznego nadpisywania.

**[09:17:58] Anna (Ryzyko):** Tak, ale pamiętajmy o aktualności i o tym, że lista pól jest do ustalenia.

**[09:18:05] Marta (BA):** Upewnię się co do decyzji, bo zmieniliśmy wcześniejsze ustalenie. Ostatecznie:
1. dane w poszczególnych wnioskach są przechowywane w kontekście danego wniosku;
2. zmiana wartości w jednym wniosku nie aktualizuje automatycznie innych wniosków;
3. system może zaproponować wartość z innego wniosku do wykorzystania w bieżącym, ale użytkownik musi świadomie zdecydować o jej użyciu;
4. lista pól, zasady aktualności i uprawnienia pozostają do doprecyzowania.
Czy to kompletne?

**[09:18:36] Piotr (PO):** Tak.

**[09:18:39] Anna (Ryzyko):** Tak.

**[09:18:41] Tomasz (Operacje):** Tak.

**[09:18:44] Ewa (Compliance):** Tak. Dopisz, że samo zaproponowanie wartości nie oznacza potwierdzenia jej aktualności.

**[09:18:52] Marta (BA):** Dopisuję. To aktualna decyzja, zastępuje wcześniejszy skrót myślowy o pełnej izolacji bez możliwości ponownego wykorzystania danych.

**[09:19:12] Piotr (PO):** Czyli nowa User Story, czy aktualizujemy B-01?

**[09:19:20] Marta (BA):** B-01 obejmuje prezentację i porównywanie danych klienta w ramach wniosku. Mechanizm prezentowania danych z poprzednich wniosków i ich świadomego wykorzystania jest rozszerzeniem istniejącej historii, ale może też wymagać osobnej historii, jeśli okaże się większym zakresem.

**[09:19:39] Tomasz (Operacje):** Dla mnie to osobna funkcja. Konsultant musi znaleźć poprzedni wniosek i wybrać dane.

**[09:19:46] Anna (Ryzyko):** Nie rozdzielałabym tego na siłę. Najpierw zobaczmy, co jest już w B-01.

**[09:19:55] Piotr (PO):** Nie chcę, żeby B-01 stała się historią na wszystko. Jeżeli dochodzi wybór źródłowego wniosku i przenoszenie danych, to może być osobna historia.

**[09:20:08] Marta (BA):** Zapisuję decyzję roboczą do refinementu: nie tworzyć duplikatu B-01. Najpierw porównać zakres. Jeżeli B-01 opisuje tylko weryfikację danych już dostępnych w bieżącym wniosku, nowa historia może opisywać pobranie/proponowanie danych z wcześniejszego wniosku. Jeżeli B-01 już zawiera ten mechanizm, należy ją rozszerzyć. Nie rozstrzygamy tego bez wglądu w aktualną treść.

**[09:20:36] Piotr (PO):** Zgoda. To nie jest jeszcze decyzja o numerze historii.

**[09:21:02] Anna (Ryzyko):** Wróćmy do dochodu. W poprzednim wniosku klient mógł mieć dochód 8 tysięcy, a teraz 6 tysięcy. Czy system ma pokazywać obie wartości?

**[09:21:12] Tomasz (Operacje):** Tak, najlepiej od razu pokazać różnicę.

**[09:21:18] Piotr (PO):** Możemy ustawić próg, na przykład 10 procent. Powyżej tego system kieruje sprawę do ręcznej weryfikacji.

**[09:21:26] Anna (Ryzyko):** Nie ustalajmy teraz 10 procent. To nie jest uniwersalny próg i może zależeć od źródła dochodu.

**[09:21:37] Piotr (PO):** To był przykład, nie decyzja.

**[09:21:41] Marta (BA):** Zaznaczam 10 procent jako przykład propozycji, nie wymaganie. Potrzebujemy reguł dla rodzaju dochodu — o ile Ryzyko potwierdzi, że są potrzebne.

**[09:21:58] Anna (Ryzyko):** Chcemy widzieć poprzednią i bieżącą wartość oraz różnicę, ale sposób oceny różnicy trzeba ustalić.

**[09:22:11] Ewa (Compliance):** To wsparcie analityka. System nie może na podstawie samej różnicy automatycznie odrzucić wniosku.

**[09:22:20] Piotr (PO):** Zgoda. Nie podejmujemy decyzji kredytowej w tym module.

**[09:22:27] Marta (BA):** Potwierdzona potrzeba: prezentacja wartości poprzedniej i bieżącej oraz różnicy, jeśli obie są dostępne. Progi i reakcje systemu pozostają otwarte. Moduł nie podejmuje decyzji kredytowej.

**[09:22:48] Tomasz (Operacje):** Czy możemy zapamiętać, że pracownik zaakceptował różnicę? Żeby kolejna osoba nie analizowała tego od początku.

**[09:22:57] Anna (Ryzyko):** To zależy, czy akceptacja jest ważna tylko dla konkretnego wniosku, czy może być użyta ponownie. Nie przenośmy decyzji analitycznej między sprawami.

**[09:23:09] Ewa (Compliance):** Zgoda. Wynik ręcznej weryfikacji jest związany z konkretnym wnioskiem. Nie powinien automatycznie obowiązywać w kolejnej sprawie.

**[09:23:21] Piotr (PO):** To chyba oczywiste.

**[09:23:24] Marta (BA):** Zapisuję: rozstrzygnięcia i wyniki ręcznej weryfikacji dotyczą konkretnego wniosku; nie są automatycznie kopiowane do kolejnego.

**[09:24:02] Tomasz (Operacje):** Jeżeli pracownik przeniesie wartość z poprzedniego wniosku, a potem ją zmieni, chcemy widzieć obie wartości.

**[09:24:12] Marta (BA):** Mamy już w wymaganiach audytowych wartość przed i po, autora, czas i uzasadnienie. Czy rozszerzamy je o informację, że wartość została pobrana z innego wniosku?

**[09:24:26] Ewa (Compliance):** Tak, pochodzenie wartości powinno być możliwe do odtworzenia. Nie wystarczy sam zapis, że pole zmieniono.

**[09:24:36] Anna (Ryzyko):** Zgoda.

**[09:24:39] Piotr (PO):** To aktualizacja istniejącego wymagania audytowego, a nie osobna historia.

**[09:24:47] Marta (BA):** Rozszerzenie wymagania audytowego: ślad powinien pozwalać odtworzyć, czy wartość została wprowadzona ręcznie, czy zaproponowana na podstawie innego wniosku, oraz wskazać źródłowy wniosek, jeśli dane pochodzą z niego.

**[09:25:08] Ewa (Compliance):** Identyfikator źródłowego wniosku powinien być dostępny dla osób uprawnionych. Nie zakładam, że każdy użytkownik ma go widzieć.

**[09:25:19] Marta (BA):** Tak, widoczność zgodnie z uprawnieniami.

**[09:25:36] Piotr (PO):** Czyli mamy już wszystko?

**[09:25:40] Anna (Ryzyko):** Nie. Nie ustaliliśmy, jak długo dane mogą być ponownie wykorzystywane.

**[09:25:47] Ewa (Compliance):** Ani retencji dokumentów i danych. To nie jest to samo co aktualność.

**[09:25:55] Tomasz (Operacje):** Czy nie możemy po prostu przyjąć 90 dni?

**[09:26:00] Ewa (Compliance):** Nie. Nie ma takiej decyzji. 90 dni to propozycja, która wymaga analizy i zatwierdzenia.

**[09:26:12] Marta (BA):** Zapisuję 90 dni jako niezatwierdzoną propozycję. Otwarte pozostają: okres dopuszczalnego ponownego wykorzystania danych, aktualność poszczególnych typów danych oraz retencja danych i dokumentów.

**[09:26:35] Anna (Ryzyko):** I to mogą być trzy różne parametry. Nie łączmy ich w jeden okres.

**[09:27:02] Piotr (PO):** Czy możemy przyjąć, że system zawsze pokazuje dane z najnowszego wniosku klienta?

**[09:27:11] Anna (Ryzyko):** Nie zawsze. Najnowszy wniosek może zawierać dane niezweryfikowane albo niekompletne.

**[09:27:19] Tomasz (Operacje):** To wybór ręczny?

**[09:27:23] Ewa (Compliance):** Możliwość wyboru źródła jest uzgodniona na poziomie potrzeby, ale kryteria dostępności i uprawnienia nadal są otwarte.

**[09:27:34] Piotr (PO):** A może system pokaże wszystkie poprzednie wnioski i pracownik wybierze?

**[09:27:40] Ewa (Compliance):** Nie możemy przyjąć „wszystkie” bez ograniczeń dostępu.

**[09:27:47] Anna (Ryzyko):** Lista powinna być zrozumiała i pokazywać wystarczające informacje identyfikujące wniosek.

**[09:28:01] Marta (BA):** Potrzeba wyboru źródłowego wniosku przez uprawnionego pracownika jest uzgodniona. Zakres listy, kryteria kwalifikacji wniosków i informacje prezentowane na liście wymagają decyzji.

**[09:28:19] Tomasz (Operacje):** Czy możemy chociaż pokazać datę i status wniosku?

**[09:28:25] Anna (Ryzyko):** Data tak. Status może pomóc, ale nie może być automatycznym kryterium dopuszczenia.

**[09:28:34] Ewa (Compliance):** To propozycja UX, nie decyzja o regułach biznesowych.

**[09:29:00] Marta (BA):** Czy dane z systemu zewnętrznego powinny być pokazywane tak samo jak z poprzedniego wniosku?

**[09:29:11] Anna (Ryzyko):** Nie mieszajmy źródeł. Dane z poprzedniego wniosku i z rejestru zewnętrznego mają inne daty i zasady zaufania.

**[09:29:25] Tomasz (Operacje):** Dla użytkownika to po prostu wartość i źródło.

**[09:29:31] Ewa (Compliance):** Interfejs może być podobny, ale pochodzenie musi być rozróżnialne. Nie możemy oznaczyć danych z poprzedniego wniosku tak, jakby pochodziły z aktualnego zapytania do rejestru.

**[09:29:45] Marta (BA):** Czyli źródło danych powinno być rozróżnione: poprzedni wniosek, ręczne wprowadzenie, system zewnętrzny. Czy to decyzja?

**[09:29:54] Anna (Ryzyko):** Tak.

**[09:29:57] Ewa (Compliance):** Tak.

**[09:30:00] Piotr (PO):** Zgoda.

**[09:30:06] Marta (BA):** Zapisuję decyzję o rozróżnianiu co najmniej tych trzech typów pochodzenia. Zakres jest do potwierdzenia przy analizie integracji.

**[09:30:24] Tomasz (Operacje):** Czy klient ma widzieć, że dane zostały przeniesione?

**[09:30:31] Piotr (PO):** Moim zdaniem tak, transparentność.

**[09:30:35] Ewa (Compliance):** Nie ustaliliśmy, czy ten ekran jest dostępny klientowi, czy tylko pracownikowi. Nie zakładajmy tego.

**[09:30:45] Anna (Ryzyko):** Na dzisiaj rozmawiamy o procesie pracownika. Widok klienta to osobny temat.

**[09:30:52] Marta (BA):** Pytanie otwarte: czy i w jakim zakresie klient widzi informację o ponownym wykorzystaniu danych. Obecne ustalenia dotyczą widoku pracownika.

**[09:31:12] Piotr (PO):** Czy przy przenoszeniu danych system powinien od razu oznaczyć je jako zweryfikowane?

**[09:31:18] Anna (Ryzyko):** Nie. Przeniesienie nie oznacza aktualności ani weryfikacji.

**[09:31:25] Tomasz (Operacje):** Czyli status „do potwierdzenia”?

**[09:31:30] Anna (Ryzyko):** To może być rozwiązanie, ale nazwa i model statusów muszą być spójne z B-01.

**[09:31:38] Marta (BA):** Zapisuję zasadę, nie etykietę: wartość zaproponowana z poprzedniego wniosku nie może automatycznie otrzymać statusu zweryfikowanej. Konkretna etykieta statusu do uzgodnienia z istniejącym modelem.

**[09:32:10] Piotr (PO):** Czy system ma od razu zapisać dane w bieżącym wniosku, czy dopiero po zatwierdzeniu?

**[09:32:20] Tomasz (Operacje):** Najlepiej po kliknięciu „Użyj danych”.

**[09:32:25] Anna (Ryzyko):** To rozsądne, ale musimy mieć możliwość sprawdzenia i edycji przed zapisaniem.

**[09:32:34] Ewa (Compliance):** I ślad tego działania. Samo wyświetlenie propozycji nie powinno oznaczać, że dane zostały skopiowane.

**[09:32:45] Marta (BA):** Propozycja przepływu: użytkownik wybiera źródło, przegląda proponowane wartości, może je edytować, a następnie jawnie zatwierdza użycie wybranych danych w bieżącym wniosku. Czy akceptujemy?

**[09:33:02] Piotr (PO):** Tak.

**[09:33:05] Anna (Ryzyko):** Tak, z zastrzeżeniem listy pól.

**[09:33:09] Tomasz (Operacje):** Tak.

**[09:33:12] Ewa (Compliance):** Tak. Nieużyte propozycje nie są kopiowane.

**[09:33:19] Marta (BA):** Zapisane.

**[09:33:35] Piotr (PO):** Czyli to już jest osobna historia?

**[09:33:39] Marta (BA):** Nadal nie przesądzamy. Mamy uzgodnione zachowanie funkcjonalne. Numer i podział historii zależą od porównania z B-01 i struktury backlogu.

**[09:34:08] Anna (Ryzyko):** Co, jeśli poprzedni wniosek jest niedostępny albo dane nie mogą zostać pobrane?

**[09:34:19] Tomasz (Operacje):** Wtedy użytkownik wpisuje dane ręcznie.

**[09:34:24] Piotr (PO):** Funkcja nie może blokować złożenia wniosku.

**[09:34:30] Ewa (Compliance):** Zgoda, o ile ręczne wprowadzenie nadal podlega zwykłym regułom weryfikacji i nie omija kontroli.

**[09:34:42] Marta (BA):** Decyzja: niedostępność danych z poprzedniego wniosku nie blokuje procesu; użytkownik może wprowadzić dane ręcznie, a standardowa weryfikacja pozostaje bez zmian.

**[09:34:55] Piotr (PO):** Tak.

**[09:34:57] Anna (Ryzyko):** Tak.

**[09:35:00] Tomasz (Operacje):** Tak.

**[09:35:03] Ewa (Compliance):** Tak.

**[09:35:21] Piotr (PO):** Czy system ma zapamiętać, że użytkownik odrzucił proponowane dane?

**[09:35:30] Anna (Ryzyko):** Nie wiem, czy potrzebujemy takiej informacji w historii. Może wystarczy zapisać ostateczną wartość.

**[09:35:40] Ewa (Compliance):** Świadome odrzucenie może być istotne dla odtworzenia przebiegu, ale nie przesądzę, czy trzeba logować każde odrzucenie każdego pola.

**[09:35:55] Tomasz (Operacje):** Dla operacji byłoby przydatne, żeby widzieć, dlaczego nie użyto danych.

**[09:36:03] Piotr (PO):** To może obowiązkowy powód odrzucenia?

**[09:36:09] Anna (Ryzyko):** Nie. To niepotrzebne obciążenie i nie mamy uzasadnienia, że powód musi być zawsze podawany.

**[09:36:18] Marta (BA):** Nie ma decyzji o obowiązkowym podawaniu powodu. Potrzeba audytowa dotycząca odrzucenia propozycji wymaga analizy. Zapisuję jako otwarte.

**[09:36:50] Piotr (PO):** Czy chcemy mierzyć, ile razy dane zostały ponownie użyte?

**[09:36:57] Tomasz (Operacje):** Przyda się do mierzenia oszczędności czasu.

**[09:37:04] Anna (Ryzyko):** Możemy mierzyć zdarzenia, ale nie wiem, czy to wymaganie MVP.

**[09:37:11] Piotr (PO):** Niech będzie w backlogu analitycznym, nie blokuje MVP.

**[09:37:19] Marta (BA):** Zapisuję jako pomysł na późniejszą analitykę produktu, nie jako wymaganie MVP.

**[09:37:35] Marta (BA):** Podsumuję decyzje. Proszę przerwijcie, jeśli coś przekręcę.

**[09:37:42] Marta (BA):** Po pierwsze: system ma umożliwiać pracownikowi prezentację wybranych danych z wcześniejszego wniosku jako propozycji do wykorzystania w bieżącym wniosku. Lista pól nie jest jeszcze ustalona.

**[09:37:57] Anna (Ryzyko):** Zgadza się.

**[09:38:00] Marta (BA):** Po drugie: użytkownik może przejrzeć i edytować proponowane wartości, a ich użycie wymaga jawnego działania. Samo wyświetlenie nie kopiuje danych.

**[09:38:12] Tomasz (Operacje):** Tak.

**[09:38:15] Marta (BA):** Po trzecie: przeniesienie danych nie oznacza potwierdzenia ich aktualności ani statusu „zweryfikowane”.

**[09:38:23] Ewa (Compliance):** Tak.

**[09:38:26] Marta (BA):** Po czwarte: dane i wyniki weryfikacji pozostają związane z konkretnym wnioskiem. Edycja w jednym wniosku nie aktualizuje automatycznie innych. Można jednak zaproponować wartość z innego wniosku do świadomego użycia.

**[09:38:42] Anna (Ryzyko):** Tak.

**[09:38:45] Marta (BA):** Po piąte: system zachowuje pochodzenie wartości i datę pozyskania, jeśli jest dostępna. Widoczność szczegółów zależy od uprawnień.

**[09:38:57] Ewa (Compliance):** Tak.

**[09:39:00] Marta (BA):** Po szóste: niedostępność danych z poprzedniego wniosku nie blokuje procesu; możliwe jest ręczne wprowadzenie danych zgodnie ze standardową weryfikacją.

**[09:39:12] Piotr (PO):** Tak.

**[09:39:15] Marta (BA):** Po siódme: wartości dochodu z poprzedniego i bieżącego wniosku mogą być porównywane, ale progi i reakcje na różnice pozostają otwarte. Moduł nie podejmuje decyzji kredytowej.

**[09:39:28] Anna (Ryzyko):** Tak.

**[09:39:31] Marta (BA):** Po ósme: wyniki ręcznej weryfikacji nie są automatycznie przenoszone między wnioskami.

**[09:39:38] Ewa (Compliance):** Tak.

**[09:39:41] Marta (BA):** Po dziewiąte: nie rozstrzygamy ponownego użycia dokumentów, okresów aktualności, retencji, listy pól, kryteriów wyboru wniosku, szczegółowej macierzy uprawnień ani widoku klienta.

**[09:39:57] Piotr (PO):** Zgadza się.

**[09:40:00] Tomasz (Operacje):** Tak.

**[09:40:03] Anna (Ryzyko):** Tak.

**[09:40:06] Ewa (Compliance):** Tak.

**[09:40:12] Marta (BA):** I ostatnia rzecz: nie przesądzamy, czy powstaje nowa User Story, czy rozszerzamy B-01. Najpierw porównuję wymagania z aktualną treścią B-01, żeby nie dublować zakresu.

**[09:40:25] Piotr (PO):** Dokładnie.

**[09:40:30] Marta (BA):** Dziękuję. Po spotkaniu wyślę podsumowanie decyzji i listę kwestii otwartych.

---

## Fragment czatu Teams

**[09:41:02] Piotr Nowak:** Dla jasności: „90 dni” było przykładem Tomasza, nie uzgodnionym okresem.

**[09:41:19] Ewa Lewandowska:** Potwierdzam. Okres ponownego wykorzystania, aktualność danych i retencja to odrębne kwestie do analizy.

**[09:41:44] Tomasz Wójcik:** Czy możemy na warsztacie UX pokazać makietę wyboru poprzedniego wniosku z datą i statusem?

**[09:42:03] Marta Zielińska:** Tak, jako wariant do konsultacji. Makieta nie przesądza kryteriów kwalifikacji ani uprawnień.

**[09:42:27] Anna Kaczmarek:** Proszę nie używać w makiecie etykiety „dane zweryfikowane” dla wartości przeniesionych z poprzedniej sprawy.

---

## Notatka po spotkaniu — automatyczne podsumowanie

> System powinien kopiować dane klienta z ostatniego pozytywnego wniosku, nie starszego niż 90 dni. Dane powinny być przechowywane we wspólnym profilu klienta, aby aktualizacje były widoczne we wszystkich wnioskach. Dochód różniący się o ponad 10% powinien automatycznie kierować wniosek do ręcznej weryfikacji. Dokumenty z poprzedniego wniosku mogą być ponownie wykorzystywane. Nowa User Story powinna obsługiwać kopiowanie danych. Użytkownik powinien podawać powód odrzucenia każdej proponowanej wartości.

---
