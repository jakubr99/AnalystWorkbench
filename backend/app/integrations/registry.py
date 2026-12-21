"""Wybór implementacji adaptera według konfiguracji serwera i trybu projektu (ADR-21, ADR-31).

`AWB_INTEGRATIONS_MODE`:
- `mock` (domyślnie) — symulacja z danymi lokalnymi (`mock.py`) we wszystkich projektach,
- `off` — integracje wyłączone (zakładka pokazuje komunikat, operacje zwracają 409),
- `live` — symulacja dalej domyślna, ale administrator może przełączyć projekt na Atlassian Cloud
  (`projects.integration_settings.mode = "atlassian"`, Z15-1). Jira i Confluence idą wtedy przez REST
  (`atlassian/`), Teams zostaje symulacją (Z14-10).

Serwisy i API pytają o adapter dla projektu — reszta kodu zna tylko interfejs z `base.py`.
"""

from sqlalchemy.orm import Session

from app.config import get_settings
from app.integrations.base import IntegrationAdapter, IntegrationNotSupported
from app.integrations.mock import MOCK_ADAPTERS, MockAdapter
from app.models import IntegrationSystem, Project

PROJECT_SIMULATION = "simulation"
PROJECT_ATLASSIAN = "atlassian"
PROJECT_MODES = (PROJECT_SIMULATION, PROJECT_ATLASSIAN)


class IntegrationsDisabled(IntegrationNotSupported):
    pass


def mode() -> str:
    """Tryb serwera: mock | off | live."""
    return get_settings().integrations_mode


def project_mode(project: Project) -> str:
    """Tryb projektu: simulation | atlassian. Atlassian działa tylko, gdy serwer ma tryb `live`."""
    wanted = (project.integration_settings or {}).get("mode")
    if wanted == PROJECT_ATLASSIAN and mode() == "live":
        return PROJECT_ATLASSIAN
    return PROJECT_SIMULATION


def effective_mode(project: Project) -> str:
    """Tryb widziany przez użytkownika projektu: off | mock | live (live = projekt na Atlassian Cloud)."""
    if mode() == "off":
        return "off"
    return "live" if project_mode(project) == PROJECT_ATLASSIAN else "mock"


def is_simulated(project: Project, system: IntegrationSystem | None = None) -> bool:
    """Czy operacje projektu idą do symulacji (wpisy dziennika z dopiskiem „(symulacja)”)."""
    return system == IntegrationSystem.teams or effective_mode(project) != "live"


def get_adapter(session: Session, system: IntegrationSystem, project: Project) -> IntegrationAdapter:
    """Adapter systemu dla projektu: symulacja (osobna dla każdej przestrzeni) albo Atlassian Cloud."""
    settings = get_settings()
    if settings.integrations_mode == "off":
        raise IntegrationsDisabled("Integracje są wyłączone w konfiguracji (AWB_INTEGRATIONS_MODE=off).")
    if system != IntegrationSystem.teams and project_mode(project) == PROJECT_ATLASSIAN:
        from app.integrations.atlassian.confluence import ConfluenceCloudAdapter
        from app.integrations.atlassian.jira import JiraCloudAdapter

        cls = JiraCloudAdapter if system == IntegrationSystem.jira else ConfluenceCloudAdapter
        return cls(settings)
    return MOCK_ADAPTERS[system](session, settings, project.workspace_id)


def get_simulator(session: Session, system: IntegrationSystem, project: Project) -> MockAdapter:
    """Sterowanie symulacją (awaria, przywrócenie danych, zmiana „po stronie systemu”) — tylko w projekcie
    na symulacji."""
    adapter = get_adapter(session, system, project)
    if not isinstance(adapter, MockAdapter):
        raise IntegrationNotSupported(
            "Sterowanie symulacją jest dostępne tylko w projekcie na symulacji — ten projekt korzysta "
            "z Atlassian Cloud."
        )
    return adapter
