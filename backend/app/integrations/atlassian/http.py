"""Wspólny klient HTTP Atlassian Cloud (ADR-31): adres i token z konfiguracji serwera, Basic auth, limit czasu,
zamiana kodów HTTP na wyjątki z `integrations/base.py` z komunikatem po polsku.

Token nigdy nie trafia do komunikatów ani logów: w wyjątkach jest tylko kod odpowiedzi i krótki opis błędu
zwrócony przez Atlassian (bez nagłówków żądania).
"""

import hashlib
import json
import logging
import threading
from typing import Any
from urllib.parse import urlsplit

import httpx

from app.config import Settings
from app.integrations.base import (
    IntegrationAccessDenied,
    IntegrationError,
    IntegrationNotFound,
    IntegrationRejected,
    IntegrationUnavailable,
)

log = logging.getLogger(__name__)

# Testy podstawiają tu `httpx.MockTransport` z nagranymi odpowiedziami — CI nigdy nie łączy się z Atlassian.
TRANSPORT: httpx.BaseTransport | None = None

TOKEN_HINT = (
    "Token Atlassian wygasł albo jest nieprawidłowy — administrator musi wkleić nowy w ustawieniach serwera "
    "(AWB_ATLASSIAN_API_TOKEN)."
)


class AtlassianNotConfigured(IntegrationError):
    http_status = 409


def site_url(settings: Settings) -> str:
    """Adres witryny z konfiguracji — tylko https://<nazwa>.atlassian.net (ochrona przed podstawieniem adresu)."""
    raw = (settings.atlassian_base_url or "").strip().rstrip("/")
    if not raw or not settings.atlassian_email or settings.atlassian_api_token is None:
        raise AtlassianNotConfigured(
            "Serwer nie ma danych połączenia z Atlassian Cloud (AWB_ATLASSIAN_BASE_URL, AWB_ATLASSIAN_EMAIL, "
            "AWB_ATLASSIAN_API_TOKEN) — ustawia je administrator serwera."
        )
    parts = urlsplit(raw)
    host = (parts.hostname or "").lower()
    if parts.scheme != "https" or not host.endswith(".atlassian.net") or parts.username or parts.port:
        raise AtlassianNotConfigured(
            "Adres Atlassian (AWB_ATLASSIAN_BASE_URL) musi mieć postać https://<nazwa>.atlassian.net."
        )
    return f"https://{host}"


def configured(settings: Settings) -> bool:
    try:
        site_url(settings)
    except AtlassianNotConfigured:
        return False
    return True


def _retry_after(response: httpx.Response) -> int | None:
    value = response.headers.get("Retry-After")
    if value and value.strip().isdigit():
        return int(value.strip())
    return None


def _reason(response: httpx.Response) -> str:
    """Krótki opis błędu z odpowiedzi Atlassian (Jira: errorMessages/errors, Confluence: errors[].title/message)."""
    try:
        data = response.json()
    except (json.JSONDecodeError, ValueError):
        return ""
    parts: list[str] = []
    if isinstance(data, dict):
        parts += [str(m) for m in data.get("errorMessages") or []]
        errors = data.get("errors")
        if isinstance(errors, dict):
            parts += [f"{k}: {v}" for k, v in errors.items()]
        elif isinstance(errors, list):
            parts += [str(e.get("title") or e.get("message") or e.get("detail") or "") for e in errors if e]
        if data.get("message") and not parts:
            parts.append(str(data["message"]))
    return "; ".join(p for p in parts if p)[:300]


_CLIENTS: dict[tuple, httpx.Client] = {}
_LOCK = threading.Lock()


def _shared_client(site: str, settings: Settings) -> httpx.Client:
    """Jeden klient (pula połączeń) na witrynę, konto i token w procesie — adaptery powstają przy każdym żądaniu."""
    token = settings.atlassian_api_token.get_secret_value()
    key = (site, settings.atlassian_email, hashlib.sha256(token.encode()).hexdigest(), settings.atlassian_timeout_s,
           id(TRANSPORT))  # fmt: skip
    with _LOCK:
        client = _CLIENTS.get(key)
        if client is None or client.is_closed:
            client = httpx.Client(
                auth=(settings.atlassian_email, token),
                timeout=settings.atlassian_timeout_s,
                headers={"Accept": "application/json"},
                transport=TRANSPORT,
                follow_redirects=False,
            )
            _CLIENTS[key] = client
        return client


class AtlassianClient:
    def __init__(self, settings: Settings, label: str, prefix: str = ""):
        self.site = site_url(settings)
        self.label = label
        self.prefix = prefix
        self.client = _shared_client(self.site, settings)

    @property
    def host(self) -> str:
        return urlsplit(self.site).hostname or self.site

    def request(
        self,
        method: str,
        path: str,
        *,
        params: dict[str, Any] | None = None,
        json_body: Any = None,
        not_found: str | None = None,
    ) -> Any:
        try:
            response = self.client.request(method, self.site + self.prefix + path, params=params, json=json_body)
        except httpx.TimeoutException as e:
            raise IntegrationUnavailable(
                f"{self.label} nie odpowiedziała w wymaganym czasie — spróbuj ponownie za chwilę."
            ) from e
        except httpx.HTTPError as e:
            raise IntegrationUnavailable(
                f"Brak połączenia z {self.label} ({self.host}) — spróbuj ponownie za chwilę."
            ) from e
        code = response.status_code
        if code < 300:
            if code == 204 or not response.content:
                return None
            return response.json()
        reason = _reason(response)
        log.info("%s %s %s → %s %s", self.label, method, path, code, reason)
        if code == 401:
            raise IntegrationAccessDenied(TOKEN_HINT)
        if code == 403:
            raise IntegrationAccessDenied(
                f"Konto Atlassian nie ma uprawnień do tej operacji w {self.label}"
                + (f" ({reason})" if reason else "")
                + " — sprawdź uprawnienia konta do projektu lub przestrzeni."
            )
        if code == 404:
            raise IntegrationNotFound(not_found or f"{self.label}: element nie istnieje albo został usunięty.")
        if code == 429:
            wait = _retry_after(response)
            raise IntegrationUnavailable(
                f"{self.label} ogranicza liczbę zapytań (limit Atlassian) — "
                + (f"ponowimy za {wait} s." if wait else "spróbuj ponownie za chwilę."),
                retry_after=wait,
            )
        if code >= 500:
            raise IntegrationUnavailable(
                f"{self.label} zwróciła błąd {code} — usługa chwilowo niedostępna. Spróbuj ponownie.",
                retry_after=_retry_after(response),
            )
        raise IntegrationRejected(f"{self.label} odrzuciła zapytanie (kod {code})" + (f": {reason}" if reason else "."))

    def get(self, path: str, **kw) -> Any:
        return self.request("GET", path, **kw)

    def post(self, path: str, json_body: Any, **kw) -> Any:
        return self.request("POST", path, json_body=json_body, **kw)

    def put(self, path: str, json_body: Any, **kw) -> Any:
        return self.request("PUT", path, json_body=json_body, **kw)
