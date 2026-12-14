"""Wybór implementacji adaptera według konfiguracji (`AWB_INTEGRATIONS_MODE`).

- `mock` (domyślnie) — symulacja z danymi lokalnymi (`mock.py`),
- `off` — integracje wyłączone (zakładka pokazuje komunikat, operacje zwracają 409).

Prawdziwe API (planowane): tryb `live` i klasy np. `JiraCloudAdapter(IntegrationAdapter)` z adresem i tokenem
z konfiguracji (`AWB_JIRA_URL`, `AWB_JIRA_TOKEN`…). Serwis i API pozostają bez zmian.
"""

from sqlalchemy.orm import Session

from app.config import get_settings
from app.integrations.base import IntegrationAdapter, IntegrationNotSupported
from app.integrations.mock import MOCK_ADAPTERS, MockAdapter
from app.models import IntegrationSystem


class IntegrationsDisabled(IntegrationNotSupported):
    pass


def mode() -> str:
    return get_settings().integrations_mode


def get_adapter(session: Session, system: IntegrationSystem) -> IntegrationAdapter:
    settings = get_settings()
    if settings.integrations_mode == "mock":
        return MOCK_ADAPTERS[system](session, settings)
    raise IntegrationsDisabled("Integracje są wyłączone w konfiguracji (AWB_INTEGRATIONS_MODE=off).")


def get_simulator(session: Session, system: IntegrationSystem) -> MockAdapter:
    """Sterowanie symulacją (awaria, przywrócenie danych, zmiana „po stronie systemu”) — tylko w trybie `mock`."""
    adapter = get_adapter(session, system)
    if not isinstance(adapter, MockAdapter):
        raise IntegrationNotSupported("Sterowanie symulacją jest dostępne tylko w trybie symulacji.")
    return adapter
