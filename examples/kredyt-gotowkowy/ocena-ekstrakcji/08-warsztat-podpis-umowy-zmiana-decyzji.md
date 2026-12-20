# Warsztat: podpis umowy w kanale online

**Data:** 16 grudnia 2026\
**Godzina:** 09:00--09:30\
**Typ spotkania:** Warsztat biznesowy / doprecyzowanie storki C-01\
**Organizator:** Krzysztof Wieczorek\
**Uczestnicy:** Krzysztof Wieczorek (Analityk biznesowy), Katarzyna Lis
(Product Owner), Michał Zając (Bezpieczeństwo), Joanna Pawlak (IT),
Adam Mazur (Ryzyko), Agnieszka Dąbrowska (Compliance), Robert Kowalczyk
(Operacje)\
**Temat:** Sposób podpisu umowy kredytu gotówkowego online

## Transkrypt spotkania

**\[09:00:05\] Krzysztof Wieczorek (BA):** Dzień dobry. Dziś tylko jeden
temat: podpis umowy w kanale online, czyli storka C-01. Chcę wyjść ze
spotkania z jasnym ustaleniem, jak klient podpisuje umowę.

**\[09:00:30\] Katarzyna Lis:** Proponuję zostać przy tym, co mamy w
C-01. Umowę podpisujemy kodem SMS. Decyzja, nie ma co tego komplikować.

**\[09:00:41\] Joanna Pawlak:** Tak, bramkę SMS mamy gotową, to jest
najprostsze.

**\[09:00:48\] Krzysztof Wieczorek (BA):** Zapisuję: podpis umowy kodem
SMS.

**\[09:01:10\] Michał Zając:** Chwila. Dla umowy kredytowej sam kod SMS
uważamy za słabe zabezpieczenie. Proponuję autoryzację w aplikacji
mobilnej, tak jak przy przelewach.

**\[09:01:32\] Katarzyna Lis:** To ma sens. Dobrze, zmieniamy: podpis
przez autoryzację w aplikacji zamiast kodu SMS.

**\[09:01:40\] Krzysztof Wieczorek (BA):** Czyli odwołujemy kod SMS?

**\[09:01:43\] Katarzyna Lis:** Tak, na ten moment tak.

**\[09:02:05\] Robert Kowalczyk:** Przy okazji, może w ogóle przestańmy
wysyłać umowę mailem? Klient i tak będzie ją miał w aplikacji.

**\[09:02:20\] Joanna Pawlak:** Wracając do autoryzacji. Autoryzacja w
aplikacji dla umów to nowy typ dyspozycji. Dostawca da ją najwcześniej w
trzecim kwartale, więc na MVP nie zdążymy.

**\[09:02:41\] Adam Mazur:** Skoro kod SMS jest za słaby, to może podpis
kwalifikowany?

**\[09:02:48\] Agnieszka Dąbrowska:** Podpis kwalifikowany dla kredytu
gotówkowego online to przesada. Drogo, a klient musi mieć certyfikat.
Odrzucam ten pomysł.

**\[09:02:57\] Katarzyna Lis:** Zgoda, podpis kwalifikowany odpada.

**\[09:03:15\] Michał Zając:** Mogę zaakceptować kod SMS na MVP, ale pod
warunkami. Kod ważny pięć minut, najwyżej trzy próby wpisania. Do tego w
treści SMS-a kwota kredytu i końcówka numeru umowy, żeby klient wiedział,
co podpisuje.

**\[09:03:38\] Katarzyna Lis:** Wracamy więc do kodu SMS, z tymi
warunkami. Autoryzacja w aplikacji w drugim etapie.

**\[09:03:45\] Krzysztof Wieczorek (BA):** Potwierdźmy: kod ważny pięć
minut, trzy próby, w SMS-ie kwota i końcówka numeru umowy. Wszyscy się
zgadzają?

**\[09:03:52\] Michał Zając:** Tak.

**\[09:03:53\] Agnieszka Dąbrowska:** Tak, ale treść SMS-a z kwotą muszę
jeszcze sprawdzić pod kątem tajemnicy bankowej. Kwotę w SMS-ie zapiszcie
na razie jako do potwierdzenia.

**\[09:04:05\] Katarzyna Lis:** Dobrze. Decyzja: kod SMS ważny pięć
minut, trzy próby wpisania. Treść SMS-a do potwierdzenia przez
Compliance.

**\[09:04:20\] Krzysztof Wieczorek (BA):** A co po trzech błędnych
próbach?

**\[09:04:25\] Michał Zając:** Podpis jest blokowany, a klient może
poprosić o nowy kod po piętnastu minutach.

**\[09:04:33\] Katarzyna Lis:** Tak, tak zostaje.

**\[09:04:50\] Krzysztof Wieczorek (BA):** Jeszcze prowizja. W C-01 mamy
zapis, że księgowana jest prowizja. Kiedy dokładnie?

**\[09:04:58\] Joanna Pawlak:** Zakładam, że w dniu wypłaty środków, tak
jak w oddziale. Ale to trzeba potwierdzić z Finansami.

**\[09:05:05\] Katarzyna Lis:** Przyjmijmy to roboczo, potwierdzimy
później.

**\[09:05:20\] Krzysztof Wieczorek (BA):** I czy podpisana umowa ma być
dostępna w aplikacji, w dokumentach klienta?

**\[09:05:26\] Katarzyna Lis:** Tak, podpisana umowa ma być dostępna w
aplikacji w dokumentach klienta.

**\[09:05:31\] Joanna Pawlak:** Mamy repozytorium dokumentów, da się to
zrobić.

**\[09:05:45\] Krzysztof Wieczorek (BA):** Podsumuję. Podpis kodem SMS z
warunkami, autoryzacja w aplikacji w drugim etapie, podpis kwalifikowany
odrzucony. Treść SMS-a i moment księgowania prowizji do potwierdzenia.
Podpisana umowa dostępna w aplikacji.

**\[09:06:02\] Katarzyna Lis:** Zgadza się. Dziękuję wszystkim.

**\[09:06:05\] System:** Spotkanie zakończone.
