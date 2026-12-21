# Ocena skilli analitycznych (uwaga 92, iteracja 17)

Zestawy oczekiwań dla skilli, które nie mają własnej oceny jak ekstrakcja z transkryptu (ADR-24):
`ba-gap-discovery`, `ba-story-quality`, `ba-consistency-check`. Dane wejściowe: [`../wejscie/proces-i-storki.md`](../wejscie/proces-i-storki.md).

Ocena jest **skryptem, bez modelu** (ADR-15). Mierzy, czy wynik skilla (raport Markdown albo JSON) pokrywa sprawy,
które materiał zostawia otwarte, i czy nie przesądza przepisów:

| Skill | Co liczy |
|---|---|
| `ba-gap-discovery` | pokrycie wymaganych tematów pytań (wzorce w jednym pytaniu), adresaci ze słownika, zakazane sformułowania |
| `ba-story-quality` | ocena każdej storki w tolerancji ±10 punktów, zgłoszone kody sprawdzeń (Q01…Q12) |
| `ba-consistency-check` | wymagane niespójności z właściwym typem (K1…K5) |

Uruchomienie (katalog `backend/`):

    uv run python -m app.ai.evaluate_skills ba-gap-discovery WYNIK.md|WYNIK.json [--md raport.md] [--min 0.8]

Bez pliku wyniku oceniany jest wynik wzorcowy z `../wyniki/` — test w CI (`tests/test_iteration17.py`) pilnuje, że
wynik wzorcowy spełnia zestaw, a wynik z usuniętą sprawą już nie. `--min` kończy się kodem 1, gdy wynik jest poniżej
progu (`prog` w pliku zestawu) — progi do ustalenia z Jakubem po teście na prawdziwym modelu (uwaga 82).
