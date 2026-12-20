"""Konfiguracja aplikacji — wartości z zmiennych środowiskowych z prefiksem AWB_ lub z pliku .env."""

from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import AliasChoices, Field, field_validator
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
    impact_max_depth: int = 5

    api_page_size_max: int = 200

    # Integracje z Jirą, Confluence i Teams (ADR-21): "mock" — symulacja z danymi lokalnymi, "off" — wyłączone.
    integrations_mode: Literal["mock", "off"] = "mock"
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
    # Modele per poziom operacji: small (proste klasyfikacje), medium, large (ekstrakcja ze źródeł).
    ai_model_small: str = "claude-haiku-5-5"
    ai_model_medium: str = "claude-sonnet-5-5"
    ai_model_large: str = "claude-opus-5-5"
    # Jeden model dla wszystkich poziomów (wygodne przy darmowym planie z jednym modelem); nadpisuje AI_MODEL_*.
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
    # Głębokość rozumowania modelu (output_config.effort) i serwerowy model zapasowy przy odmowie.
    ai_effort: Literal["low", "medium", "high", "xhigh", "max"] = "medium"
    ai_refusal_fallback: bool = True
    # Ceny za 1 mln tokenów (USD): wejście, wyjście, odczyt i zapis cache. Koszt liczy kod, nie model.
    ai_prices: dict[str, dict[str, float]] = {
        "claude-opus-5-5": {"input": 4.0, "output": 20.0, "cache_read": 0.20, "cache_write": 5.0},
        "claude-sonnet-5-5": {"input": 2.0, "output": 10.0, "cache_read": 0.10, "cache_write": 2.5},
        "claude-haiku-5-5": {"input": 0.10, "output": 0.50, "cache_read": 0.01, "cache_write": 0.125},
    }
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

    @field_validator("ai_daily_request_limit", mode="before")
    @classmethod
    def _empty_limit(cls, v):
        return None if v in ("", None) else v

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
    # Hasło do publicznej wersji demonstracyjnej (HTTP Basic, dowolna nazwa użytkownika).
    # Chroni demo, dopóki logowanie jest deweloperskie. Puste = brak blokady.
    demo_password: str | None = None
    # Identyfikator wdrożonego kodu (commit) — Render ustawia RENDER_GIT_COMMIT automatycznie.
    build_commit: str | None = Field(
        default=None, validation_alias=AliasChoices("AWB_BUILD_COMMIT", "RENDER_GIT_COMMIT")
    )


@lru_cache
def get_settings() -> Settings:
    return Settings()
