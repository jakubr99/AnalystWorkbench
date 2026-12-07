"""Konfiguracja aplikacji — wartości z zmiennych środowiskowych z prefiksem AWB_ lub z pliku .env."""

from functools import lru_cache
from typing import Literal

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

    # Aktualność: na jaką głębokość propagować flagę „do przeglądu” po zmianie artefaktu.
    freshness_propagation_depth: int = 1
    impact_max_depth: int = 5

    api_page_size_max: int = 200


@lru_cache
def get_settings() -> Settings:
    return Settings()
