---
name: ba-consistency-check
description: Sprawdza spójność wymagań opisanych przez wielu analityków w jednym procesie lub obszarze — wykrywa duplikaty i nakładanie się storek, konflikty pojęć, sprzeczne reguły i wartości, luki na styku obszarów (przekazanie danych między krokami) oraz niespójne podejście; tworzy mapę właścicieli. Użyj, gdy analityk prosi o "sprawdzenie spójności", "konflikty między storkami", "duplikaty", "czy nasze storki się nie gryzą", "uzgodnienie obszaru", lub gdy obszar jest rozbity między kilka osób.
---

# BA Consistency Check — spójność między analitykami

## Cel

Gdy jeden proces lub przekrojowy obszar opisuje kilku analityków, znaleźć miejsca, w których ich wymagania **się powtarzają, przeczą sobie, używają innego języka lub nie łączą się ze sobą** — zanim wyjdzie to na integracji.

## Wejście

- User stories (ID, **właściciel**, krok procesu, treść, AC, opcjonalnie sprint/wydanie).
- Reguły biznesowe (ID, właściciel, treść), słownik pojęć.
- Opcjonalnie: lista kroków procesu.

## Typy niespójności

| Typ | Opis | Przykład |
|---|---|---|
| **K1 Duplikat / nakładanie** | Dwie lub więcej storek opisuje to samo zachowanie (w całości lub części) | Ta sama walidacja w storkach dwóch analityków |
| **K2 Konflikt pojęć** | Różne nazwy tego samego pojęcia albo ta sama nazwa w różnych znaczeniach; pojęcie niezgodne ze słownikiem | „Klient” vs „Wnioskodawca” |
| **K3 Sprzeczne reguły / wartości** | Różne wartości progów, limitów, warunków dla tego samego obiektu | Limit 50 000 zł vs 80 000 zł |
| **K4 Luka na styku** | Krok/storka potrzebuje danych lub wyniku, którego żadna storka nie produkuje; wynik jest produkowany, ale nikt go nie konsumuje; poprzednik zaplanowany później niż następnik | Scoring potrzebuje dochodów, których nikt nie zbiera |
| **K5 Niespójne podejście** | Różny styl opisu, poziom szczegółu, sposób opisu błędów, role w storkach | Jeden analityk opisuje błędy w AC, drugi pomija |

## Procedura

1. **Mapa właścicieli:** krok procesu → storki → właściciele. Wskaż kroki i obszary, w których przecinają się różni właściciele.
2. **Pojęcia:** wypisz wszystkie pojęcia biznesowe użyte w storkach i regułach, porównaj ze słownikiem, pogrupuj synonimy (K2).
3. **Reguły i wartości:** wypisz wszystkie liczby, progi, limity i warunki z reguł i AC; porównaj dotyczące tego samego obiektu (K3).
4. **Zachowania:** porównaj storki parami w obrębie kroku i kroków sąsiednich — czy opisują to samo (K1)?
5. **Przepływ danych:** dla każdej storki ustal, co **konsumuje** i co **produkuje**; znajdź brakujące ogniwa i naruszenia kolejności planu (K4).
6. **Styl:** porównaj podejście właścicieli (K5).
7. Dla każdej niespójności: dowód, wpływ, propozycja rozwiązania, kto decyduje.

## Zasady

- **Każda niespójność wymaga dowodu** — cytatów z co najmniej dwóch artefaktów (lub cytatu i wskazania braku dla K4).
- **Rozróżnij sprzeczność od różnicy kontekstu.** Jeśli różne wartości mogą dotyczyć różnych segmentów, kanałów lub okresów, zgłoś niespójność z pewnością „średnia” i zadaj pytanie zamiast przesądzać.
- **Nie rozstrzygaj sporów biznesowych** — proponuj sposób rozwiązania i wskaż, kto powinien zdecydować.
- Waga: **krytyczna** (prowadzi do błędnego działania lub blokuje integrację), **wysoka** (rework w kilku storkach), **średnia** (duplikacja pracy, niejasność), **niska** (styl).
- Język odpowiedzi = język materiału wejściowego.

## Format wyjścia

### Domyślnie: raport Markdown

```
# Spójność wymagań — <proces/obszar>
## Podsumowanie
<liczba niespójności wg typu i wagi; obszary najwyższego ryzyka>
## Mapa właścicieli
| Krok | Storki | Właściciele | Przecięcie |
## Niespójności
### K-01 <typ> — <tytuł> (<waga>, pewność: <wysoka|średnia>)
- **Artefakty / właściciele:**
- **Dowód:** cytaty
- **Wpływ:**
- **Propozycja rozwiązania:**
- **Decyduje:**
## Proponowane uzupełnienia słownika
## Rekomendacje dla zespołu
```

### Na żądanie (np. wywołanie z aplikacji): JSON

```json
{
  "ownership_map": [{"step": "S1", "artifacts": ["A-01"], "owners": ["A"], "intersection": false}],
  "issues": [
    {
      "id": "K-01",
      "type": "K1 | K2 | K3 | K4 | K5",
      "title": "string",
      "severity": "krytyczna | wysoka | srednia | niska",
      "confidence": "wysoka | srednia",
      "artifacts": ["R-01", "B-03"],
      "owners": ["A", "B"],
      "evidence": [{"artifact": "B-03", "quote": "string"}],
      "impact": "string",
      "proposal": "string",
      "decision_owner": "string"
    }
  ],
  "glossary_proposals": [{"term": "string", "definition": "string", "replaces": ["string"]}],
  "recommendations": ["string"]
}
```
