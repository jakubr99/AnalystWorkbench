# Pomiary modeli AI

Tu trafiają raporty porównania modeli AI na zestawie referencyjnym (ADR-26). Porównanie odpowiada na pytanie, który model dobrać do którego poziomu (mały, średni, duży) — na przykład czy Gemini Flash-Lite wystarcza do szkiców.

## Co mierzy

Skrypt `app/ai/compare.py` uruchamia te same wejścia na każdym wskazanym modelu: ekstrakcję z transkryptów z zestawu testowego (ADR-24; 3 zapytania, transkrypty 07–09) i ocenę storek A-01…C-02 (9 zapytań) — razem ok. 12 zapytań na model. Wyniki ocenia skrypt (trafne decyzje, wymyślone wymagania, zgodność oceny storek z wzorcem), nie model.

## Jak uruchomić

Potrzebny jest prawdziwy klucz dostawcy w konfiguracji (`AWB_AI_PROVIDER`, `AWB_AI_API_KEY`, zob. `backend/README.md`). Uwaga na dzienne limity darmowego planu — 12 zapytań na model zużywa ich część. Używaj tylko danych fikcyjnych.

```bash
cd backend
uv run python -m app.ai.compare <model1> <model2> --md ../docs/pomiary/porownanie-modeli.md
```

Przykład: Gemini Flash i Flash-Lite. Nazwy modeli sprawdź w AI Studio — zmieniają się bez zapowiedzi.

## Czego nie wolno wnioskować

- Raport z **trybu symulacji** (bez klucza) pokazuje tylko, że skrypt działa — **nie mówi nic o jakości modeli**.
- Wynik z jednego przebiegu to próbka; modele odpowiadają niepowtarzalnie.
- Porównanie nigdy nie jest częścią CI (koszt, limity, niestabilność).

Stan: pierwszy raport na prawdziwym Gemini (gemini-3.8-flash i gemini-3.5-flash-lite, 2026-12-26) w `porownanie-modeli.md`; wnioski, test akcji AI i propozycja progów oceny w `akcje-ai-gemini-2026-12-26.md`. Zestaw ma dziś 3 transkrypty (07–09), więc jeden model to 12 zapytań (z ponowieniami po 503 więcej).
