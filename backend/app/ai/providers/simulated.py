"""Adapter „symulacja” (domyślny): działa bez klucza API — demo, testy, CI (ADR-19).

(a) **Nagrania** — gdy skrót treści źródła odpowiada transkryptowi z bazy przykładów, zwraca zapisany wynik
    skilla (`recordings/<skill>/*.json`, z prawdziwymi cytatami). Nagrania przygotowano skillem poza aplikacją.
(b) **Heurystyka skryptowa** dla innych źródeł: zdania z „musi / powinien / chcemy / klient może” → storki,
    zdania pytające → pytania, „X to Y” → pojęcia; zawsze z cytatem, niską pewnością i statusem „propozycja”
    (heurystyka nie odróżnia decyzji od propozycji).
Zużycie liczone szacunkiem (znaki / 4), koszt 0, model „symulacja”.
"""

import json
import re
from functools import lru_cache
from pathlib import Path

from app.ai.provider import AiRequest, AiResponse, AiUsage, Tier, estimate_tokens, explicit_tier_model
from app.config import Settings

RECORDINGS = Path(__file__).resolve().parents[1] / "recordings"
MODEL_RECORDING = "symulacja (nagranie)"
MODEL_HEURISTIC = "symulacja (heurystyka)"

_STORY = re.compile(
    r"\b(musi|muszą|powinien|powinna|powinno|chcemy|chcielibyśmy|chcę|klient może|klientka może|ma się|mają się|"
    r"trzeba|wymagamy)\b",
    re.IGNORECASE,
)
_TERM = re.compile(r"^([A-ZĄĆĘŁŃÓŚŹŻ][\wąćęłńóśźż\- ]{2,40}?) to ([a-ząćęłńóśźż].{10,})$")
_STEP = re.compile(r"\bS([1-9])\b")
_ADDRESSEES = (
    ("Compliance", re.compile(r"complian|zgod[ay] marketing|sankcj|PEP", re.IGNORECASE)),
    ("Prawny", re.compile(r"prawn|RODO|ustaw", re.IGNORECASE)),
    ("Ryzyko", re.compile(r"ryzyk|scoring|BIK", re.IGNORECASE)),
    ("IT/Architektura", re.compile(r"\bIT\b|architekt|system|integracj", re.IGNORECASE)),
    ("Operacje", re.compile(r"operacj|oddzia", re.IGNORECASE)),
)
MAX_STORIES, MAX_QUESTIONS, MAX_TERMS = 6, 5, 3
STORY_SKILLS = ("ba-story-quality", "ba-story-assist", "ba-story-update", "ba-gap-discovery", "ba-test-scenarios")
PROJECT_SKILLS = ("ba-step-suggest", "ba-library-draft", "ba-ai-coach")


@lru_cache
def _recordings(skill: str) -> dict[str, dict]:
    folder = RECORDINGS / skill
    found = {}
    if folder.is_dir():
        for path in sorted(folder.glob("*.json")):
            data = json.loads(path.read_text(encoding="utf-8"))
            found[data["content_sha256"]] = data
    return found


def recording_for(skill: str, content_sha256: str | None) -> dict | None:
    return _recordings(skill).get(content_sha256 or "")


def _sentences(text: str) -> list[str]:
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+", text) if len(s.strip()) >= 15]


def _addressee(text: str) -> str:
    for name, pattern in _ADDRESSEES:
        if pattern.search(text):
            return name
    return "Biznes/Produkt"


def heuristic(fragments: dict[int, str]) -> dict:
    """Propozycje z prostych wzorców językowych — każda z dosłownym cytatem z fragmentu."""
    proposals: list[dict] = []
    counts = {"story": 0, "question": 0, "term": 0}

    def add(kind: str, artifact_type: str | None, seq: int, sentence: str, step: str | None, **extra) -> None:
        title = sentence if len(sentence) <= 90 else sentence[:87].rstrip() + "…"
        proposals.append(
            {
                "ref": f"N-{len(proposals) + 1:02d}",
                "kind": kind,
                "artifact_type": artifact_type,
                "target_key": None,
                "story_ref": None,
                "step": step,
                "status": extra.get("status", "proposed"),
                "title": title,
                "body": extra.get("body"),
                "acceptance_criteria": [
                    {"text": c, "fragment": f"F-{seq:03d}", "quote": sentence, "replaces": None}
                    for c in extra.get("acceptance_criteria", [])
                ],
                "removed_criteria": [],
                "question": extra.get("question"),
                "rationale": extra.get("rationale", "Tryb symulacji: propozycja z wzorca językowego, bez modelu."),
                "citations": [{"fragment": f"F-{seq:03d}", "quote": sentence}],
                "confidence": 0.3,
            }
        )

    for seq, text in sorted(fragments.items()):
        step_match = _STEP.search(text)
        step = f"S{step_match.group(1)}" if step_match else None
        for sentence in _sentences(text):
            personal = re.search(r"\[(OSOBA|PESEL|TELEFON|EMAIL|NRB|DOWOD|DANE)-", sentence)
            if personal and not _STORY.search(sentence) and "?" not in sentence:
                continue
            if sentence.endswith("?") and counts["question"] < MAX_QUESTIONS:
                counts["question"] += 1
                add(
                    "new_question",
                    None,
                    seq,
                    sentence,
                    step,
                    status="open",
                    question={"text": sentence, "addressees": [_addressee(sentence)], "priority": "sredni"},
                    rationale="Tryb symulacji: zdanie pytające w źródle, bez odpowiedzi w tym fragmencie.",
                )
            elif _STORY.search(sentence) and counts["story"] < MAX_STORIES:
                counts["story"] += 1
                add(
                    "new_artifact",
                    "story",
                    seq,
                    sentence,
                    step,
                    body=f"Jako użytkownik chcę, aby: {sentence[0].lower() + sentence[1:]}",
                    acceptance_criteria=[sentence],
                )
            elif (m := _TERM.match(sentence)) and counts["term"] < MAX_TERMS:
                counts["term"] += 1
                add("new_artifact", "term", seq, sentence, None, body=m.group(2))
    return {
        "decision_log": [],
        "proposals": proposals,
        "not_extracted": [
            "Tryb symulacji: heurystyka nie rozpoznaje decyzji, ich statusu, sprzeczności ani aktualizacji — "
            "wszystkie propozycje mają status „propozycja”."
        ],
        "assumptions": ["Wynik symulowany — do sprawdzenia przez analityka albo ponownej ekstrakcji modelem."],
    }


class SimulatedProvider:
    name = "simulated"

    def __init__(self, settings: Settings):
        self.settings = settings

    def model_for(self, tier: Tier) -> str:
        """Model z konfiguracji poziomu (routing w testach, ADR-26), a bez niej — „symulacja”."""
        return explicit_tier_model(self.settings, tier) or "symulacja"

    def complete(self, request: AiRequest) -> AiResponse:
        self.requests_made = getattr(self, "requests_made", 0) + 1
        if request.skill in STORY_SKILLS or request.skill in PROJECT_SKILLS:
            # asystent w edytorze storki (ADR-25) i operacje AI w pracy analityka (ADR-33)
            if request.skill in STORY_SKILLS:
                from app.ai.providers.simulated_story import simulate
            else:
                from app.ai.providers.simulated_actions import simulate

            content = simulate(request.meta)
            raw = json.dumps(content, ensure_ascii=False)
            usage = AiUsage(
                input_tokens=estimate_tokens(request.system + request.user), output_tokens=estimate_tokens(raw)
            )
            model = explicit_tier_model(self.settings, request.tier) or MODEL_HEURISTIC
            return AiResponse(content=content, raw_text=raw, usage=usage, model=model, latency_ms=0)
        recorded = recording_for(request.skill, request.meta.get("content_sha256"))
        if recorded is not None:
            content, model = recorded["output"], MODEL_RECORDING
        else:
            content, model = heuristic(request.meta.get("fragments", {})), MODEL_HEURISTIC
        model = explicit_tier_model(self.settings, request.tier) or model
        raw = json.dumps(content, ensure_ascii=False)
        usage = AiUsage(input_tokens=estimate_tokens(request.system + request.user), output_tokens=estimate_tokens(raw))
        return AiResponse(content=content, raw_text=raw, usage=usage, model=model, latency_ms=0)
