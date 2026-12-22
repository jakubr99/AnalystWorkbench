# Konspekt prezentacji (Markdown, 10 slajdów)

Slajdy możesz złożyć sam w dowolnym narzędziu. Zrzuty są w repozytorium; ścieżki obok każdego slajdu.

| # | Tytuł | Treść (2–4 punkty) | Obraz |
|---|---|---|---|
| 1 | Analyst Workbench | Żywy model wymagań wspierany przez AI · projekt zaliczeniowy „AI-First Analityk Architekt”, wariant B · Jakub | — |
| 2 | Problem | Luki w pytaniach do biznesu · storki się dezaktualizują · zła kolejność realizacji · ręczne przepisywanie warsztatów · AI używane ad hoc | — |
| 3 | Koncepcja | Graf: proces → krok ← storka → reguła / pojęcie · zmiana reguły → storka „Do aktualizacji” · AI proponuje, człowiek zatwierdza · najpierw skrypt, potem model | `frontend/src/guide/img/mapa.jpg` |
| 4 | Od warsztatu do storki | Transkrypt → maskowanie → skill ekstrakcji → walidacja skryptem → skrzynka z cytatami | `docs/zrzuty/oddanie/02-wynik-ekstrakcji.png`, `03-skrzynka-propozycji.png` |
| 5 | Aktualność | Zmiana R-H01 → H-01 „Do aktualizacji” → „Dostosuj do zmiany (AI)” → nowa wersja „z pomocą AI” | `docs/zrzuty/oddanie/04-h01-do-aktualizacji.png`, `05-dostosuj-do-zmiany.png` |
| 6 | AI w pracy analityka | Ocena storki, kryteria, pytania, obszary Compliance, scenariusze testowe, podpowiedź kroków, treść reguły z kandydata | `frontend/src/guide/img/operacje-ai.jpg` |
| 7 | Integracje i komunikat | Jira i Confluence przez skrzynkę i kolejkę wysyłki (na demo prawdziwy Atlassian Cloud; symulacja w projekcie KRED, jeden przełącznik na projekt — ADR-34) · komunikat o zmianie dla zespołu | `docs/zrzuty/oddanie/06-przekazanie-do-jiry.png`, `07-komunikat-o-zmianie.png` |
| 8 | Kontrola AI i bezpieczeństwo | Maskowanie danych osobowych · bramka skryptowa, pamięć wyników, dzienne limity · routing modeli · panel „Zużycie AI” · wymienny dostawca | `frontend/src/guide/img/zuzycie-ai.jpg` |
| 9 | Architektura i jakość | Jeden obraz Docker (FastAPI + React), PostgreSQL 16 · 34 ADR · ~300 testów backendu, ~110 scenariuszy e2e, CI · 18 iteracji z PR i zrzutami · agenci pomocniczy | Przewodnik, rozdział 5 (`docs/zrzuty/przewodnik/02-architektura.png`) |
| 10 | Wnioski i dalej | Co zadziałało (praca iteracyjna, skille, „najpierw skrypt”) · ograniczenia (darmowy model z dziennym limitem, Teams tylko w symulacji) · po oddaniu: MCP, spójność procesu, SSO | — |

**Demo na żywo** wstaw po slajdzie 3 albo zamiast slajdów 4–7 — przebieg w `scenariusz-demo.md`.
