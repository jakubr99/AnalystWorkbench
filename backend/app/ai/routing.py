"""Routing modeli i zapasowy dostawca (iteracja 11, ADR-26) — skrypt, bez modelu (ADR-15).

- **Rodzaj operacji → poziom → model.** Przypisanie rodzajów do poziomów ma wartości domyślne w kodzie
  (`DEFAULT_TIER_OF`), które nadpisuje `AWB_AI_TIER_OF`. Model poziomu wybiera adapter (`tier_model`).
- **Zapasowy dostawca** to drugi zestaw ustawień (`AWB_AI_SECONDARY_*`) dla tego samego adaptera: kopia konfiguracji
  z podmienionym adresem, kluczem i modelem. Używa się go tylko po zgodzie analityka (Z11-1).
"""

from typing import Literal
from urllib.parse import urlparse

from app.ai.provider import AiError, AiProvider, Tier, get_provider
from app.config import Settings, get_settings
from app.models import AiOperationKind

Slot = Literal["primary", "secondary"]

# Ekstrakcja czyta długie źródło i ocenia status decyzji → duży; ocena i kryteria → średni; szkic to redakcja → mały.
DEFAULT_TIER_OF: dict[str, Tier] = {
    AiOperationKind.extract_from_source.value: "large",
    AiOperationKind.story_quality.value: "medium",
    AiOperationKind.story_criteria.value: "medium",
    AiOperationKind.story_draft.value: "small",
    # Iteracja 17 (Z17-4): mały, gdzie wystarcza redakcja lub przypisanie; średni, gdzie trzeba ocenić wpływ i luki.
    AiOperationKind.story_rule_update.value: "medium",
    AiOperationKind.story_questions.value: "medium",
    AiOperationKind.story_test_scenarios.value: "small",
    AiOperationKind.step_suggest.value: "small",
    AiOperationKind.library_draft.value: "small",
    AiOperationKind.coach_summary.value: "small",  # ADR-40: redakcja porad policzonych skryptem
}

_HOST_LABELS = (
    ("mistral", "Mistral"),
    ("googleapis", "Google Gemini"),
    ("openai.azure", "Azure OpenAI"),
    ("openai", "OpenAI"),
    ("groq", "Groq"),
    ("openrouter", "OpenRouter"),
    ("anthropic", "Anthropic"),
)


def tier_for(kind: AiOperationKind | str, settings: Settings | None = None) -> Tier:
    settings = settings or get_settings()
    key = kind.value if isinstance(kind, AiOperationKind) else kind
    return settings.ai_tier_of.get(key) or DEFAULT_TIER_OF[key]


def secondary_configured(settings: Settings | None = None) -> bool:
    return (settings or get_settings()).ai_secondary_provider is not None


def secondary_settings(settings: Settings | None = None) -> Settings:
    """Konfiguracja zapasowego dostawcy: kopia głównej z adresem, kluczem i jednym modelem zapasowego."""
    s = settings or get_settings()
    if s.ai_secondary_provider is None:
        raise AiError("Zapasowy dostawca AI nie jest skonfigurowany (AWB_AI_SECONDARY_PROVIDER).")
    return s.model_copy(
        update={
            "ai_provider": s.ai_secondary_provider,
            "ai_base_url": s.ai_secondary_base_url,
            "ai_api_key": s.ai_secondary_api_key,
            "ai_model": s.ai_secondary_model,
            "ai_model_small": None,
            "ai_model_medium": None,
            "ai_model_large": None,
            "ai_free_plan": s.ai_secondary_free_plan,
            "ai_json_mode": s.ai_secondary_json_mode or s.ai_json_mode,
            # Ustawienia dobrane pod głównego dostawcę nie przechodzą na zapasowego.
            "ai_fallback_model": None,
            "ai_reasoning_effort": None,
        }
    )


def for_project(project, settings: Settings | None = None) -> Settings:
    """Ustawienia AI dla projektu (ADR-34): projekt w symulacji integracji używa też symulacji AI.

    Jeden przełącznik na projekt — tryb integracji (Ustawienia → projekt) decyduje o Jirze, Confluence i AI. Projekt
    na prawdziwych systemach (Atlassian Cloud) korzysta z dostawcy z konfiguracji serwera (`AWB_AI_PROVIDER`), projekt
    w symulacji — z symulacji AI, bez limitów i bez zapasowego dostawcy. Przy wyłączonych integracjach
    (`AWB_INTEGRATIONS_MODE=off`) i przy dostawcy „simulated” nic się nie zmienia.
    """
    s = settings or get_settings()
    if project is None or s.ai_provider == "simulated":
        return s
    from app.integrations import registry  # import lokalny: rejestr integracji zależy od modeli i konfiguracji

    if registry.effective_mode(project) != "mock":
        return s
    return s.model_copy(
        update={
            "ai_provider": "simulated",
            "ai_daily_request_limit": None,
            "ai_daily_request_limits": {},
            "ai_secondary_provider": None,
        }
    )


def project_simulated(project, settings: Settings | None = None) -> bool:
    """Czy AI projektu działa w symulacji, choć serwer ma prawdziwego dostawcę (ADR-34)."""
    s = settings or get_settings()
    return s.ai_provider != "simulated" and for_project(project, s).ai_provider == "simulated"


def settings_for(slot: Slot | str, settings: Settings | None = None) -> Settings:
    settings = settings or get_settings()
    return secondary_settings(settings) if slot == "secondary" else settings


def provider_for(slot: Slot | str = "primary", settings: Settings | None = None) -> AiProvider:
    return get_provider(settings_for(slot, settings))


def model_for(
    kind: AiOperationKind | str, slot: Slot | str = "primary", settings: Settings | None = None
) -> str | None:
    """Model, do którego trafi operacja danego rodzaju; None, gdy dostawcy nie da się utworzyć (np. brak klucza)."""
    settings = settings or get_settings()
    try:
        return provider_for(slot, settings).model_for(tier_for(kind, settings))
    except AiError:
        return None


def secondary_label(settings: Settings | None = None) -> str | None:
    """Nazwa zapasowego dostawcy dla analityka: z konfiguracji albo z adresu API."""
    s = settings or get_settings()
    if s.ai_secondary_provider is None:
        return None
    if s.ai_secondary_label:
        return s.ai_secondary_label
    if s.ai_secondary_provider == "simulated":
        return "symulacja"
    host = urlparse(s.ai_secondary_base_url or "").hostname or s.ai_secondary_provider
    return next((label for key, label in _HOST_LABELS if key in host), host)


def normalize_model(model: str | None) -> str | None:
    """Nazwa modelu do porównań z limitami: bez przedrostka „models/”, który dodaje część dostawców; warianty
    symulacji („symulacja (nagranie)”, „symulacja (heurystyka)”) liczą się jako jeden model „symulacja”."""
    if not model:
        return model
    if model.startswith("symulacja"):
        return "symulacja"
    return model.removeprefix("models/")


def project_in_simulation(project) -> bool:
    """Czy projekt działa w symulacji (ADR-34): integracje i AI w symulacji; interfejs pokazuje znacznik."""
    from app.integrations import registry

    return project is not None and registry.effective_mode(project) == "mock"
