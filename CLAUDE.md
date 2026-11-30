# Analyst Workbench — instrukcje dla Claude

Projekt zaliczeniowy (szkolenie *AI-First Analityk Architekt*, wariant B — Aplikacja), realizowany samodzielnie.
Uniwersalne narzędzie analityka biznesowo-systemowego oparte na „żywym modelu wymagań” (graf: procesy, kroki, storki, reguły, pojęcia, pytania, właściciele) i operacjach AI zapisanych jako skille.

## Zasady pracy

- **Język:** polski — dokumentacja, skille, interfejs prototypu, komunikaty commitów.
- **Domena przykładów:** bankowość detaliczna (proces „Wniosek o kredyt gotówkowy online”). Aplikacja ma pozostać uniwersalna — specyfika domeny tylko w pakietach wiedzy i danych przykładowych.
- **Nie przesądzaj treści przepisów** (prawo bankowe, RODO, DORA itd.) — formułuj jako obszary do potwierdzenia z Compliance/Prawnym.
- **Praca iteracyjna:** najpierw prototyp całości, potem dopracowanie krok po kroku.

## Struktura

| Ścieżka | Zawartość |
|---|---|
| `docs/analyst-workbench.md` | Główny dokument do oddania: kontekst biznesowy, specyfikacja (moduły M0–M10), architektura, ADR |
| `skills/` | Skille operacji AI; każdy zwraca raport Markdown lub JSON (schemat w `SKILL.md`) |
| `examples/kredyt-gotowkowy/` | Dane wejściowe z celowo wprowadzonymi problemami i wyniki skilli |
| `prototype/` | Klikalny prototyp (jeden plik HTML, dane przykładowe wbudowane) |

## Spójność

Gdy zmieniasz skill lub dane przykładowe, sprawdź, czy wyniki w `examples/.../wyniki/`, prototyp i dokument (sekcje 4, 5, 7.5, 10) nadal się zgadzają — liczby i identyfikatory (P-xx, K-xx, Qxx, ID storek) są używane we wszystkich tych miejscach.
