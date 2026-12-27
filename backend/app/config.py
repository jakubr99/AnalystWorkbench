"""Konfiguracja aplikacji — wartości z zmiennych środowiskowych z prefiksem AWB_ lub z pliku .env."""

import logging
from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import AliasChoices, Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="AWB_", env_file=".env", extra="ignore")

    environment: Literal["dev", "test", "prod"] = "dev"
    database_url: str = "postgresql+psycopg://awb:awb@localhost:5432/awb"

    # Uwierzytelnianie: "dev" przyjmuje nagłówek X-User-Email (tylko do rozwoju i testów),
    # "oidc" — tokeny Bearer od dostawcy tożsamości (np. Entra ID); wdrażane w kolejnym etapie.
    auth_mode: Literal["dev", "oidc"] = "dev"
    dev_user_email: str = "analityk@example.com"
    dev_user_name: str = "Analityk (tryb deweloperski)"
    # Adresy e-mail administratorów systemu — nadawane przy pierwszym zapytaniu (start nowej instalacji).
    admin_emails: list[str] = []

    # Aktualność: na jaką głębokość propagować flagę „do przeglądu” po zmianie artefaktu.
    freshness_propagation_depth: int = 1
    # Kalendarz dni roboczych dla terminów gotowości (ADR-38): „pl” — bez polskich świąt ustawowych, „none” — pon–pt.
    workday_calendar: Literal["pl", "none"] = "pl"
    impact_max_depth: int = 5

    api_page_size_max: int = 200

    # Integracje z Jirą, Confluence i Teams (ADR-21, ADR-31): "mock" — symulacja z danymi lokalnymi, "off" —
    # wyłączone, "live" — symulacja dalej domyślna, ale administrator może przełączyć wybrany projekt na prawdziwą
    # Jirę i Confluence Cloud (dane połączenia niżej). Teams zawsze w symulacji.
    integrations_mode: Literal["mock", "off", "live"] = "mock"
    # Atlassian Cloud (ADR-31): jedno połączenie na instalację — adres witryny (https://<nazwa>.atlassian.net, ten sam
    # dla Jiry i Confluence; Confluence to …/wiki), e-mail konta technicznego i jego token API. Token tylko
    # w zmiennych środowiska serwera — nigdy w bazie, logach ani komunikatach.
    atlassian_base_url: str | None = None
    atlassian_email: str | None = None
    atlassian_api_token: SecretStr | None = None
    # Limit czasu jednego zapytania do Atlassian (sekundy).
    atlassian_timeout_s: float = 10.0
    # Identyfikator własnego pola Jiry na kryteria akceptacji (np. "customfield_10050"). Puste = kryteria jako
    # sekcja „Kryteria akceptacji” w opisie zgłoszenia (Z14-12).
    jira_ac_field: str | None = None
    # Najwięcej zgłoszeń pobieranych jednym „Pobierz z Jiry” (Z15-5).
    jira_fetch_limit: int = 200
    # Symulacja: średnie opóźnienie odpowiedzi (ms, losowo ±50%) i odsetek losowych awarii (0.0–1.0).
    integrations_mock_latency_ms: int = 300
    integrations_mock_failure_rate: float = 0.0

    # Warstwa dostawcy AI (ADR-19): "simulated" — bez klucza, nagrania i heurystyka (demo, testy, CI);
    # "anthropic" — Messages API (wymaga AWB_AI_API_KEY); "openai" — dowolne API zgodne z OpenAI
    # (Chat Completions: Google Gemini, Groq, OpenRouter, Azure OpenAI, lokalne serwery modeli).
    ai_provider: Literal["simulated", "anthropic", "openai"] = "simulated"
    ai_api_key: str | None = None
    # Adres API (np. brama korporacyjna). Puste = domyślny adres dostawcy: Anthropic — https://api.anthropic.com,
    # zgodny z OpenAI — https://api.openai.com/v1 (dla Gemini: https://generativelanguage.googleapis.com/v1beta/openai/).
    ai_base_url: str | None = None
    ai_api_version: str = "2026-10-21"
    # Routing modeli (ADR-26): rodzaj operacji → poziom (small / medium / large) → model. Domyślne przypisanie
    # rodzajów do poziomów jest w kodzie (`app/ai/routing.py`); `AWB_AI_TIER_OF` nadpisuje je, np.
    # {"story_draft": "medium"}. Model poziomu: `AWB_AI_MODEL_SMALL/MEDIUM/LARGE`, a gdy pusty — `AWB_AI_MODEL`
    # (jeden model dla wszystkich poziomów), a gdy i ten pusty — domyślny model Anthropic poziomu.
    ai_tier_of: dict[str, Literal["small", "medium", "large"]] = {}
    ai_model_small: str | None = None
    ai_model_medium: str | None = None
    ai_model_large: str | None = None
    ai_model: str | None = None
    # Adapter zgodny z OpenAI: sposób wymuszenia JSON — "json_schema" (schemat skilla, structured outputs)
    # albo "json_object" (sam JSON, schemat w prompcie — dla dostawców bez obsługi schematu).
    ai_json_mode: Literal["json_schema", "json_object"] = "json_schema"
    # Adapter zgodny z OpenAI: głębokość rozumowania modelu (`reasoning_effort`). Puste = domyślna dostawcy.
    # Dla Gemini z rodziny Flash zalecane "low" — krótszy czas odpowiedzi i mniej tokenów „myślenia”.
    ai_reasoning_effort: Literal["none", "minimal", "low", "medium", "high"] | None = None
    # Adapter zgodny z OpenAI: model zapasowy, gdy główny jest przeciążony (503/500) albo ma wyczerpany limit
    # minutowy (429) także po ponowieniach — np. lżejszy model z tej samej rodziny. Puste = bez zapasowego.
    ai_fallback_model: str | None = None
    # Darmowy plan dostawcy: koszt operacji 0 i bez potwierdzania kosztu przed uruchomieniem.
    ai_free_plan: bool = False
    # Limit zapytań (429) i chwilowa niedostępność (5xx): ile ponowień i najdłuższe czekanie na jedno (sekundy).
    ai_retries: int = 2
    ai_retry_max_wait_s: int = 60
    # Dzienny limit zapytań do dostawcy liczony w aplikacji (ADR-25): wszystkie zapytania, także ponowienia i model
    # zapasowy. Puste = bez limitu; na demo z darmowym Gemini np. 20. Doba liczy się od `ai_daily_reset_hour`
    # czasu polskiego (darmowy plan Google resetuje się o północy czasu pacyficznego, czyli ok. 9:00 w Polsce).
    ai_daily_request_limit: int | None = None
    ai_daily_reset_hour: int = 9
    # Dzienny limit zapytań dla każdego modelu osobno (ADR-26) — darmowe plany liczą limit per model, np.
    # {"gemini-2.5-flash": 20, "gemini-2.5-flash-lite": 500}. Wyczerpany limit blokuje tylko ten model.
    # `AWB_AI_DAILY_REQUEST_LIMIT` zostaje górną granicą dla wszystkich zapytań do głównego dostawcy.
    ai_daily_request_limits: dict[str, int] = {}
    # Zapasowy dostawca (ADR-26, Z11-1): drugi zestaw ustawień w tym samym adapterze. Używany tylko po zgodzie
    # analityka, gdy limit głównego modelu się wyczerpie — nic nie trafia do nowego dostawcy po cichu.
    # Puste `AWB_AI_SECONDARY_PROVIDER` = bez zapasowego. "simulated" — do testów i demo bez klucza.
    ai_secondary_provider: Literal["simulated", "anthropic", "openai"] | None = None
    ai_secondary_base_url: str | None = None
    ai_secondary_api_key: str | None = None
    # Jeden model zapasowego dostawcy dla wszystkich poziomów (np. "mistral-small-latest").
    ai_secondary_model: str | None = None
    ai_secondary_free_plan: bool = False
    # Nazwa pokazywana analitykowi, np. "Mistral, UE". Puste = nazwa z adresu albo dostawcy.
    ai_secondary_label: str | None = None
    # Sposób wymuszenia JSON u zapasowego dostawcy; puste = jak `AWB_AI_JSON_MODE`.
    ai_secondary_json_mode: Literal["json_schema", "json_object"] | None = None
    # Głębokość rozumowania modelu (output_config.effort) i serwerowy model zapasowy przy odmowie.
    ai_effort: Literal["low", "medium", "high", "xhigh", "max"] = "medium"
    ai_refusal_fallback: bool = True
    # Ceny za 1 mln tokenów (USD): wejście, wyjście, odczyt i zapis cache. Koszt liczy kod, nie model.
    ai_prices: dict[str, dict[str, float]] = {
        "claude-opus-5-5": {"input": 4.0, "output": 20.0, "cache_read": 0.20, "cache_write": 5.0},
        "claude-sonnet-5-5": {"input": 2.0, "output": 10.0, "cache_read": 0.10, "cache_write": 2.5},
        "claude-haiku-5-5": {"input": 0.10, "output": 0.50, "cache_read": 0.01, "cache_write": 0.125},
    }
    # Ceny modeli spoza tabeli wyżej, dopisywane do niej (np. Gemini, Mistral) — podstawa szacunku „gdyby był płatny”
    # w panelu „Zużycie AI” przy darmowym planie (ADR-26). Ceny zmieniają się: sprawdź je u dostawcy.
    ai_extra_prices: dict[str, dict[str, float]] = {}
    # Limit tokenów wejścia jednego wywołania i próg, powyżej którego uruchomienie wymaga potwierdzenia kosztu.
    ai_max_input_tokens: int = 60000
    ai_confirm_above_tokens: int = 20000
    ai_max_output_tokens: int = 16000
    ai_timeout_s: int = 180
    # Najwięcej kryteriów akceptacji w storce z ekstrakcji — powyżej ostrzeżenie „rozważ podział” (ADR-24).
    ai_max_story_criteria: int = 7
    # Wątek roboczy wykonujący operacje AI w tle (ADR-20). W testach wyłączony — test woła run_next_operation.
    ai_worker: bool = True
    ai_worker_interval_s: float = 1.0
    # Katalog skilli (SKILL.md, references/, schema.json) — w obrazie Docker /app/skills.
    skills_dir: str = str(Path(__file__).resolve().parents[2] / "skills")
    # Baza przykładowych transkryptów do „Wczytaj przykładowy transkrypt” (Z8-7). W produkcji wyłączona.
    demo_materials: bool = True

    @field_validator(
        "ai_daily_request_limit",
        "ai_model_small",
        "ai_model_medium",
        "ai_model_large",
        "ai_model",
        "ai_secondary_provider",
        "ai_secondary_base_url",
        "ai_secondary_api_key",
        "ai_secondary_model",
        "ai_secondary_label",
        "ai_secondary_json_mode",
        "atlassian_base_url",
        "atlassian_email",
        "atlassian_api_token",
        "jira_ac_field",
        mode="before",
    )
    @classmethod
    def _empty_none(cls, v):
        """Pusta zmienna środowiskowa (np. w panelu Rendera) = brak wartości."""
        return None if v in ("", None) else v

    @field_validator("atlassian_base_url", "atlassian_email", "atlassian_api_token", mode="before")
    @classmethod
    def _strip_atlassian(cls, v):
        """Wartość wklejona w panelu (Render) bywa ze spacją, końcem linii albo w cudzysłowie — Atlassian odrzuciłby
        wtedy logowanie (401), choć token jest dobry."""
        if isinstance(v, str):
            v = v.strip().strip('"').strip("'").strip()
            return v or None
        return v

    @field_validator("integrations_mode", mode="before")
    @classmethod
    def _known_integrations_mode(cls, v):
        """Nieznany tryb integracji (literówka, wartość z nowszej wersji) nie wywraca startu — działa symulacja."""
        value = str(v or "").strip().lower()
        if value in ("mock", "off", "live"):
            return value
        logging.getLogger(__name__).warning(
            "Nieznana wartość AWB_INTEGRATIONS_MODE=%r — używam symulacji (mock). Dozwolone: mock, off, live.", v
        )
        return "mock"

    @field_validator("database_url")
    @classmethod
    def _psycopg_driver(cls, url: str) -> str:
        """Hostingi podają adres jako postgres://… — SQLAlchemy potrzebuje wskazania sterownika psycopg."""
        for prefix in ("postgres://", "postgresql://"):
            if url.startswith(prefix):
                return "postgresql+psycopg://" + url.removeprefix(prefix)
        return url

    # Katalog ze zbudowanym frontendem (npm run build). Jeśli istnieje, backend serwuje interfejs pod „/”.
    frontend_dist: str = "../frontend/dist"
    # Załaduj dane przykładowe przy starcie, jeśli ich nie ma (np. na serwerze demonstracyjnym).
    seed_on_start: bool = False
    # Dane przykładowe z przetworzonymi transkryptami (nagrania symulacji): źródła, propozycje, zużycie AI.
    seed_ai_demo: bool = True
    # Hasło do publicznej wersji demonstracyjnej (HTTP Basic, dowolna nazwa użytkownika).
    # Chroni demo, dopóki logowanie jest deweloperskie. Puste = brak blokady.
    demo_password: str | None = None
    # Drugie, osobne hasło demo dla loginu „guest” (np. dla prowadzącego) — można je zmienić lub usunąć bez ruszania
    # `demo_password`. Daje ten sam dostęp do aplikacji. Puste = brak konta gościa.
    guest_password: str | None = None
    # Identyfikator wdrożonego kodu (commit) — Render ustawia RENDER_GIT_COMMIT automatycznie.
    build_commit: str | None = Field(
        default=None, validation_alias=AliasChoices("AWB_BUILD_COMMIT", "RENDER_GIT_COMMIT")
    )


@lru_cache
def get_settings() -> Settings:
    return Settings()
