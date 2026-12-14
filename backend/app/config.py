"""Konfiguracja aplikacji — wartości z zmiennych środowiskowych z prefiksem AWB_ lub z pliku .env."""

from functools import lru_cache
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

    # Integracje z Jirą, Confluence i Teams (ADR-18): "mock" — symulacja z danymi lokalnymi, "off" — wyłączone.
    integrations_mode: Literal["mock", "off"] = "mock"
    # Symulacja: średnie opóźnienie odpowiedzi (ms, losowo ±50%) i odsetek losowych awarii (0.0–1.0).
    integrations_mock_latency_ms: int = 300
    integrations_mock_failure_rate: float = 0.0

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
