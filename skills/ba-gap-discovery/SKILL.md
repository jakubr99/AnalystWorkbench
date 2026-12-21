---
name: ba-gap-discovery
description: Wykrywa luki w wymaganiach procesu biznesowego i generuje brakujące pytania do biznesu, przypięte do kroków procesu, z priorytetem, uzasadnieniem i adresatem. Użyj, gdy analityk przygotowuje się do warsztatu, sprawdza kompletność wymagań lub prosi o "pytania do biznesu", "luki w wymaganiach", "czego brakuje", "gap analysis", "agendę warsztatu". Obsługuje pakiety wiedzy domenowej (ogólny, bankowość).
---

# BA Gap Discovery — luki w pytaniach do biznesu

## Cel

Zanim zacznie się development, ustalić, **o co jeszcze trzeba zapytać biznes**. Skill porównuje to, co już wiadomo o procesie (kroki, user stories, reguły, słownik), z checklistami obszarów, o które warto zapytać, i zwraca listę konkretnych pytań.

## Wejście

Oczekiwane (im więcej, tym lepiej):
1. **Proces** — nazwa i lista kroków (np. S1…Sn), opcjonalnie opis.
2. **User stories** — ID, właściciel, krok procesu, treść, kryteria akceptacji.
3. **Reguły biznesowe** i **słownik pojęć**, jeśli istnieją.
4. **Pakiet wiedzy** — `ogólny` (zawsze) + domenowy, np. `bankowość`. Jeśli użytkownik nie wskaże domeny, wywnioskuj ją z materiału i powiedz, który pakiet zastosowano.
5. Opcjonalnie: **pytania już zadane / odpowiedzi** — nie powtarzaj ich.

Jeśli brakuje listy kroków, zaproponuj ją na podstawie materiału i oznacz jako założenie.

## Procedura

1. **Mapa procesu.** Przypisz każdą storkę i regułę do kroku. Elementy bez kroku zbierz osobno.
2. **Przegląd wg checklist.** Dla każdego kroku przejdź obszary z `references/checklist-ogolny.md` oraz z pakietu domenowego (np. `references/checklist-bankowosc.md`). Dla każdego obszaru, który ma sens w danym kroku, oceń pokrycie: **pokryty / częściowo / brak**.
3. **Formułowanie pytań** — tylko dla obszarów „częściowo” lub „brak”, na które materiał nie odpowiada.
4. **Priorytet** wg tabeli poniżej.
5. **Adresat** — kto w organizacji powinien odpowiedzieć (Biznes/Produkt, Ryzyko, Compliance, Prawny, IT/Architektura, Bezpieczeństwo, Operacje).
6. **Pytania przekrojowe** — dotyczące całego procesu (audyt, wydajność, sprzeczności między storkami) wypisz w osobnej sekcji.
7. **Deduplikacja** — połącz pytania o tę samą kwestię.

### Priorytety

| Priorytet | Kiedy |
|---|---|
| **Krytyczny** | Bez odpowiedzi nie da się zaimplementować kroku albo istnieje ryzyko regulacyjne/prawne |
| **Wysoki** | Odpowiedź zmienia zakres lub kryteria akceptacji storek |
| **Średni** | Doprecyzowanie, które wpływa na jakość rozwiązania |
| **Niski** | Warto wiedzieć, nie blokuje |

## Zasady

- **Nie wymyślaj faktów ani przepisów.** Jeśli obszar może mieć wymogi regulacyjne, zapytaj o nie — nie przesądzaj, jakie są.
- **Każde pytanie ma podstawę**: wskaż, co w materiale (ID storki, reguły, cytat) albo czego brak w materiale uzasadnia pytanie.
- **Pytania otwarte i neutralne** — nie sugeruj odpowiedzi („Czy na pewno nie trzeba…?” ✗; „Jak ma się zachować system, gdy…?” ✓).
- **Jedno pytanie = jedna kwestia.** Dopuszczalne krótkie dopytanie w tym samym wierszu („Jeśli tak — …”).
- **Nie pytaj o rzeczy, na które materiał już odpowiada.**
- Maksymalnie ~5 pytań na krok; jeśli jest ich więcej, zostaw najważniejsze i wspomnij o pozostałych w podsumowaniu.
- Język odpowiedzi = język materiału wejściowego.

## Format wyjścia

### Domyślnie: raport Markdown

```
# Luki w wymaganiach — <proces>
Pakiety wiedzy: ogólny, <domenowy>
## Podsumowanie
<liczba pytań wg priorytetu; 3 najważniejsze ryzyka w 1–2 zdaniach>
## <Sn> <nazwa kroku> — pokrycie: niskie | średnie | wysokie
| ID | Priorytet | Pytanie | Podstawa | Adresat | Obszar |
...
## Pytania przekrojowe
...
## Założenia
```

ID pytań: `P-01`, `P-02`, … w kolejności kroków.

### Na żądanie (np. wywołanie z aplikacji): JSON

```json
{
  "process": "string",
  "knowledge_packs": ["ogolny", "bankowosc"],
  "questions": [
    {
      "id": "P-01",
      "step": "S1 | null (przekrojowe)",
      "priority": "krytyczny | wysoki | sredni | niski",
      "question": "string",
      "rationale": "string",
      "evidence_refs": ["A-01"],
      "addressee": "string",
      "checklist_area": "string"
    }
  ],
  "step_coverage": [{"step": "S1", "coverage": "niskie | srednie | wysokie"}],
  "assumptions": ["string"]
}
```

### W aplikacji: pytania do jednej storki (`schema.json`)

Aplikacja (akcja „Zaproponuj pytania (AI)” w storce, iteracja 17) wywołuje skill dla **jednej storki** i jej kroku. Wiadomość podaje tryb:

| Tryb | Co szukać | Adresaci |
|---|---|---|
| `Tryb: gaps` | Luki wg checklist z `references/` dla kroku storki: brakujące scenariusze, dane, wyjątki, role, terminy | dowolni ze słownika |
| `Tryb: compliance` | **Obszary do potwierdzenia z Compliance / Prawnym** (zgody, dane osobowe, obowiązki informacyjne, przechowywanie, wymogi nadzorcze). Pytaj, czy i jakie wymogi dotyczą storki — **nie podawaj treści przepisów, artykułów ani numerów rekomendacji** | Compliance, Prawny (wyjątkowo Bezpieczeństwo, Ryzyko) |

Zasady jak wyżej, a ponadto: najwyżej 5 pytań; nie powtarzaj pytań, które storka już ma (lista w wiadomości); `criterion` — numer kryterium (1…n), którego dotyczy pytanie, albo `null`; adresaci tylko ze słownika podanego w wiadomości. Wynik w JSON:

```json
{
  "questions": [
    {"text": "Czy wycena nieruchomości może być zamówiona online i kto ponosi jej koszt?",
     "addressees": ["Biznes/Produkt"], "priority": "wysoki", "criterion": 3,
     "rationale": "Kryterium 3 dopuszcza zamówienie wyceny, ale nie mówi, kto za nią płaci.",
     "checklist_area": "koszty i opłaty"}
  ],
  "assumptions": []
}
```

## Pakiety wiedzy

- `references/checklist-ogolny.md` — obszary uniwersalne, stosowane zawsze.
- `references/checklist-bankowosc.md` — obszary specyficzne dla bankowości detalicznej.

Nowy pakiet domenowy = nowy plik `references/checklist-<domena>.md` w tym samym formacie.
