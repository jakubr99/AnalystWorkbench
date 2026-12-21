"""Interfejs adaptera systemu zewnętrznego — wspólny dla symulacji i prawdziwego API (ADR-21, ADR-31).

Reszta aplikacji (serwis `services/integrations.py`, API) zna tylko ten interfejs. Podmiana symulacji na prawdziwą
Jirę czy Confluence = nowa klasa z tymi samymi metodami i wpis w `registry.py`; serwis, API i ekran się nie zmieniają.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any

from app.models import IntegrationSystem


class IntegrationError(Exception):
    """Błąd systemu zewnętrznego — komunikat po polsku, dla użytkownika. `http_status` — kod odpowiedzi AWB."""

    http_status = 502

    def __init__(self, message: str):
        super().__init__(message)
        self.message = message


class IntegrationUnavailable(IntegrationError):
    """System nie odpowiada (awaria, przekroczony czas, limit zapytań) — warto ponowić później.

    `retry_after` — po ilu sekundach system pozwala ponowić (nagłówek `Retry-After` przy 429/503)."""

    http_status = 503

    def __init__(self, message: str, retry_after: int | None = None):
        super().__init__(message)
        self.retry_after = retry_after


class IntegrationAccessDenied(IntegrationError):
    """Nieprawidłowy token albo brak uprawnień konta (401/403) — ponawianie nic nie da, potrzebny administrator."""

    http_status = 502


class IntegrationRejected(IntegrationError):
    """System odrzucił dane (walidacja po jego stronie)."""

    http_status = 422


class IntegrationNotFound(IntegrationError):
    http_status = 404


class IntegrationNotSupported(IntegrationError):
    """Operacja nie jest dostępna dla tego systemu (np. zapis do Teams)."""

    http_status = 409


@dataclass
class ExternalItem:
    """Element systemu zewnętrznego w postaci wspólnej dla wszystkich adapterów."""

    system: IntegrationSystem
    external_id: str
    kind: str  # issue | page | meeting
    title: str
    url: str | None
    revision: int
    updated_at: str | None = None
    # Stan realizacji po stronie systemu (np. status w Jirze) — w AWB tylko do podglądu (ADR-13).
    status: str | None = None
    # Krótkie pola do listy: typ zgłoszenia, sprint, osoba, przestrzeń, data spotkania…
    fields: dict[str, Any] = field(default_factory=dict)
    # Treść porównywana z AWB: opis jako tekst, kryteria akceptacji, treść strony w HTML.
    description: str | None = None
    acceptance_criteria: list[str] = field(default_factory=list)
    body_html: str | None = None
    # Szczegóły do podglądu: komentarze, wypowiedzi transkryptu, surowe dane.
    detail: dict[str, Any] = field(default_factory=dict)


@dataclass
class OutboundItem:
    """Dane wysyłane z AWB do systemu: storka → zgłoszenie, dokument → strona."""

    kind: str  # issue | page
    title: str
    description: str | None = None
    acceptance_criteria: list[str] = field(default_factory=list)
    body_html: str | None = None
    labels: list[str] = field(default_factory=list)
    author: str | None = None
    comment: str | None = None  # komentarz dopisywany przy aktualizacji (np. „Zaktualizowano z AWB…”)
    # Miejsce utworzenia strony (ADR-30): strona nadrzędna w przestrzeni przekazanej jako `project_key`.
    parent_id: str | None = None


@dataclass
class Container:
    """Miejsce w systemie, w którym można publikować (przestrzeń Confluence)."""

    key: str
    name: str


@dataclass
class ParentPage:
    """Strona, pod którą można opublikować nową stronę."""

    id: str
    title: str
    parent_title: str | None = None


@dataclass
class ConnectionCheck:
    """Jeden punkt listy „Sprawdź połączenie” (A-6): `ok` — True (spełnione), False (błąd), None (ostrzeżenie)."""

    label: str
    ok: bool | None
    detail: str | None = None


@dataclass
class SystemInfo:
    system: IntegrationSystem
    label: str
    simulated: bool
    available: bool
    base_url: str | None
    can_write: bool
    latency_ms: int | None = None


class IntegrationAdapter(ABC):
    system: IntegrationSystem
    label: str
    simulated: bool = False
    can_write: bool = True

    @abstractmethod
    def info(self) -> SystemInfo: ...

    @abstractmethod
    def list_items(self, project_key: str) -> list[ExternalItem]: ...

    @abstractmethod
    def get_item(self, project_key: str, external_id: str) -> ExternalItem: ...

    def get_items(self, project_key: str, external_ids: list[str]) -> dict[str, ExternalItem]:
        """Wiele elementów jednym wywołaniem (np. JQL `key in (…)`); brakujących nie ma w wyniku."""
        wanted = set(external_ids)
        return {i.external_id: i for i in self.list_items(project_key) if i.external_id in wanted}

    @abstractmethod
    def create_item(self, project_key: str, item: OutboundItem) -> ExternalItem: ...

    @abstractmethod
    def update_item(self, project_key: str, external_id: str, item: OutboundItem) -> ExternalItem: ...

    def list_containers(self) -> list[Container]:
        """Przestrzenie, w których można publikować (wybór „gdzie”, uwaga 122)."""
        raise IntegrationNotSupported(f"{self.label} nie ma przestrzeni do publikacji.")

    def list_parents(self, container: str) -> list[ParentPage]:
        """Strony przestrzeni, pod którymi można opublikować nową stronę."""
        raise IntegrationNotSupported(f"{self.label} nie ma stron nadrzędnych.")

    def check_connection(self, project_key: str) -> list[ConnectionCheck]:
        """Lista kontrolna połączenia dla projektu (konto, projekt lub przestrzeń, uprawnienia)."""
        info = self.info()
        return [
            ConnectionCheck(
                f"{self.label}: symulacja",
                info.available,
                "Dane lokalne AWB — połączenie zawsze dostępne." if info.available else "Włączona symulowana awaria.",
            )
        ]

    def file(self, project_key: str, external_id: str) -> tuple[str, str, bytes]:
        raise IntegrationNotSupported(f"{self.label} nie udostępnia plików do pobrania.")
