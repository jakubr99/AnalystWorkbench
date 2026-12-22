"""Interfejs dostawcy modelu językowego (ADR-19). Serwisy znają tylko `AiProvider` — adapter wybiera konfiguracja.

Nowy dostawca = nowa klasa z metodą `complete` i gałąź w `get_provider`; reszta aplikacji bez zmian.
"""

from dataclasses import dataclass, field
from typing import Any, Literal, Protocol

from app.config import Settings, get_settings

Tier = Literal["small", "medium", "large"]


@dataclass
class AiRequest:
    skill: str
    skill_version: str
    tier: Tier
    system: str  # część stała: treść skilla (do cache)
    user: str  # kontekst + źródło
    output_schema: dict[str, Any]
    max_tokens: int
    # Dane pomocnicze dla adaptera symulacji (np. skrót treści źródła do odnalezienia nagrania).
    meta: dict[str, Any] = field(default_factory=dict)


@dataclass
class AiUsage:
    input_tokens: int = 0
    output_tokens: int = 0
    cache_read_tokens: int = 0
    cache_write_tokens: int = 0


@dataclass
class ModelCall:
    """Jedna próba wywołania modelu (także nieudana i na modelu zapasowym) — do limitów i panelu zużycia."""

    model: str
    usage: AiUsage | None = None  # None — dostawca nie odesłał zużycia (błąd, brak odpowiedzi)
    # Szacunek tokenów wejścia próby bez zużycia; 0, gdy zapytanie zostało odrzucone przed przetworzeniem (4xx).
    estimated_input_tokens: int = 0


@dataclass
class AiResponse:
    content: dict[str, Any] | None  # JSON wyniku (None, gdy model zwrócił niepoprawny JSON)
    raw_text: str
    usage: AiUsage
    model: str
    latency_ms: int


class AiError(Exception):
    """Błąd wywołania modelu — komunikat po polsku, pokazywany przy operacji."""


class AiProvider(Protocol):
    name: str

    def model_for(self, tier: Tier) -> str: ...

    def complete(self, request: AiRequest) -> AiResponse: ...


def get_provider(settings: Settings | None = None) -> AiProvider:
    settings = settings or get_settings()
    if settings.ai_provider == "anthropic":
        from app.ai.providers.anthropic import AnthropicProvider

        return AnthropicProvider(settings)
    if settings.ai_provider == "openai":
        from app.ai.providers.openai_compat import OpenAiCompatProvider

        return OpenAiCompatProvider(settings)
    from app.ai.providers.simulated import SimulatedProvider

    return SimulatedProvider(settings)


DEFAULT_TIER_MODELS = {"small": "claude-haiku-5-5", "medium": "claude-sonnet-5-5", "large": "claude-opus-5-5"}


def explicit_tier_model(settings: Settings, tier: Tier) -> str | None:
    """Model poziomu ustawiony w konfiguracji: `AWB_AI_MODEL_<POZIOM>`, a gdy pusty — `AWB_AI_MODEL`."""
    own = {"small": settings.ai_model_small, "medium": settings.ai_model_medium, "large": settings.ai_model_large}
    return own[tier] or settings.ai_model


def tier_model(settings: Settings, tier: Tier) -> str:
    """Model dla poziomu operacji (ADR-26): model poziomu → `AWB_AI_MODEL` → domyślny model Anthropic poziomu."""
    return explicit_tier_model(settings, tier) or DEFAULT_TIER_MODELS[tier]


def estimate_tokens(text: str) -> int:
    """Szacunek liczby tokenów (znaki / 4) — wystarcza do decyzji o potwierdzeniu kosztu."""
    return max(1, len(text) // 4)


def price_of(model: str, settings: Settings | None = None) -> dict[str, float] | None:
    settings = settings or get_settings()
    return settings.ai_extra_prices.get(model) or settings.ai_prices.get(model)


def cost_of(model: str, usage: AiUsage, settings: Settings | None = None, *, list_price: bool = False) -> float | None:
    """Koszt w USD z tabeli cen w konfiguracji (koszt liczy kod, nie model). Brak ceny → None.

    Darmowy plan → 0, chyba że `list_price` (szacunek „gdyby był płatny” w panelu „Zużycie AI”, ADR-26)."""
    settings = settings or get_settings()
    if settings.ai_free_plan and not list_price:
        return 0.0
    prices = price_of(model, settings)
    if prices is None:
        return None
    total = (
        usage.input_tokens * prices.get("input", 0)
        + usage.output_tokens * prices.get("output", 0)
        + usage.cache_read_tokens * prices.get("cache_read", 0)
        + usage.cache_write_tokens * prices.get("cache_write", 0)
    )
    return round(total / 1_000_000, 6)
