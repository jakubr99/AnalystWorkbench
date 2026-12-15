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
transkrypcja już chyba działa.

**\[10:00:31\] Marta Zielińska (BA):** Tak. Chciałabym przede wszystkim
ustalić, co dokładnie rozumiemy przez weryfikację danych i gdzie kończy
się zakres tego rozwiązania. Czy mówimy o całym procesie kredytowym?

**\[10:00:42\] Piotr Nowak:** Nie, nie. Bez scoringu, bez decyzji.
Silnik decyzyjny zostaje.

**\[10:06:29\] Ewa Lewandowska:** I musi być powód rozstrzygnięcia. Nie
może być przycisku „zaakceptuj mimo wszystko" bez uzasadnienia.

**\[10:07:08\] Marta Zielińska (BA):** Dobrze, lista pól krytycznych ---
do ustalenia.

**\[10:07:30\] Piotr Nowak:** To ustawmy 5%. Jak różnica nie przekracza
5%, to zgodne. Proste.

**\[10:07:36\] Anna Kaczmarek:** Nie możemy tak tego ustalić bez danych.

**\[10:21:59\] System:** Spotkanie zakończone.

------------------------------------------------------------------------

## Fragmenty czatu spotkania

**\[10:08:12\] Piotr Nowak:** Wrzucam na czat: „5% różnicy dochodu =
zgodność".\
**\[10:08:29\] Anna Kaczmarek:** Proszę nie traktować tego jako
ustalenia --- wymaga analizy i akceptacji ryzyka.\
**\[10:08:42\] Marta Zielińska:** Oznaczam jako propozycję otwartą, nie
regułę.

------------------------------------------------------------------------

# Notatki po spotkaniu --- automatycznie wygenerowane

-   Usprawnienie dotyczy weryfikacji danych wejściowych, nie obliczania
    zdolności kredytowej.
-   Otwarte: progi tolerancji, aktualność danych, retry integracji, role
    i maker-checker, powiadomienia, retencja, szczegóły NFR.
