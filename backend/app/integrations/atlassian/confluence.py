"""Adapter Confluence Cloud — REST API v2 `/wiki/api/v2/…` (ADR-31, A-3).

Przestrzenie (klucz → identyfikator), strony przestrzeni i strony nadrzędne (wybór „gdzie”, ADR-30), strona
w formacie `storage`, utworzenie strony pod wskazanym rodzicem i aktualizacja z numerem wersji +1. Rewizja =
`version.number` (jak w symulacji). Treść AWB → XHTML `storage` skryptem (`storage.py`).
"""

import re
from typing import Any
from urllib.parse import parse_qs, urlsplit

from app.config import Settings
from app.integrations.atlassian.http import AtlassianClient
from app.integrations.atlassian.storage import html_to_storage
from app.integrations.base import (
    ConnectionCheck,
    Container,
    ExternalItem,
    IntegrationAdapter,
    IntegrationError,
    IntegrationNotFound,
    IntegrationRejected,
    OutboundItem,
    ParentPage,
    SystemInfo,
)
from app.models import IntegrationSystem

PAGE_SIZE = 100
MAX_PAGES = 5
TITLE_MAX = 255
_PAGE_ID = re.compile(r"^\d{1,20}$")
_SPACE_KEY = re.compile(r"^[A-Za-z0-9_~-]{1,255}$")


class ConfluenceCloudAdapter(IntegrationAdapter):
    system = IntegrationSystem.confluence
    label = "Confluence"
    simulated = False
    can_write = True

    def __init__(self, settings: Settings):
        self.settings = settings
        self.api = AtlassianClient(settings, "Confluence", "/wiki/api/v2")
        self._spaces: dict[str, dict[str, Any]] = {}

    # ------------------------------------------------------------ pomocnicze

    def _paged(self, path: str, params: dict[str, Any]) -> list[dict[str, Any]]:
        """Wyniki ze stronicowaniem kursorem (`_links.next`) — najwyżej `MAX_PAGES` stron."""
        results: list[dict[str, Any]] = []
        params = {**params, "limit": PAGE_SIZE}
        for _ in range(MAX_PAGES):
            data = self.api.get(path, params=params) or {}
            results += data.get("results") or []
            nxt = (data.get("_links") or {}).get("next")
            cursor = parse_qs(urlsplit(nxt).query).get("cursor", [None])[0] if nxt else None
            if not cursor:
                break
            params = {**params, "cursor": cursor}
        return results

    def _space(self, key: str) -> dict[str, Any]:
        key = (key or "").strip()
        if not _SPACE_KEY.match(key):
            raise IntegrationRejected(f"Klucz przestrzeni Confluence „{key}” ma nieprawidłową postać.")
        if key not in self._spaces:
            found = (self.api.get("/spaces", params={"keys": key}) or {}).get("results") or []
            if not found:
                raise IntegrationNotFound(
                    f"Confluence: przestrzeń {key} nie istnieje albo konto nie ma do niej dostępu."
                )
            self._spaces[key] = found[0]
        return self._spaces[key]

    def _page_id(self, external_id: str) -> str:
        external_id = (external_id or "").strip()
        if not _PAGE_ID.match(external_id):
            raise IntegrationNotFound(f"Confluence: „{external_id}” nie jest identyfikatorem strony.")
        return external_id

    def _url(self, page: dict[str, Any]) -> str:
        webui = (page.get("_links") or {}).get("webui")
        if webui:
            return f"{self.api.site}/wiki{webui}"
        return f"{self.api.site}/wiki/pages/viewpage.action?pageId={page['id']}"

    def to_item(self, page: dict[str, Any], space: dict[str, Any] | None = None, parent: str | None = None):
        version = page.get("version") or {}
        return ExternalItem(
            system=self.system,
            external_id=str(page["id"]),
            kind="page",
            title=page.get("title") or "",
            url=self._url(page),
            revision=int(version.get("number") or 1),
            updated_at=version.get("createdAt"),
            fields={
                "space": (space or {}).get("name") or (space or {}).get("key"),
                "version": int(version.get("number") or 1),
                "author": None,  # Confluence v2 zwraca tylko identyfikator konta — nazw nie pobieramy
                "parent": parent,
            },
            body_html=((page.get("body") or {}).get("storage") or {}).get("value") or "",
        )

    def _page(self, page_id: str) -> dict[str, Any]:
        return self.api.get(
            f"/pages/{page_id}",
            params={"body-format": "storage"},
            not_found=f"Confluence: strona {page_id} nie istnieje albo została usunięta.",
        )

    def _space_by_id(self, space_id: Any) -> dict[str, Any] | None:
        for space in self._spaces.values():
            if str(space.get("id")) == str(space_id):
                return space
        try:
            space = self.api.get(f"/spaces/{space_id}") or {}
        except IntegrationError:
            return None
        if space.get("key"):
            self._spaces[space["key"]] = space
        return space

    def _full(self, page: dict[str, Any]) -> ExternalItem:
        parent = None
        if page.get("parentId"):
            try:
                parent = (self.api.get(f"/pages/{page['parentId']}") or {}).get("title")
            except IntegrationError:
                parent = None
        return self.to_item(page, self._space_by_id(page.get("spaceId")), parent)

    def _space_pages(self, space_key: str) -> tuple[dict[str, Any], list[dict[str, Any]]]:
        space = self._space(space_key)
        pages = self._paged(f"/spaces/{space['id']}/pages", {"body-format": "storage", "status": "current"})
        return space, pages

    # ------------------------------------------------------------ interfejs

    def info(self) -> SystemInfo:
        return SystemInfo(
            system=self.system, label=self.label, simulated=False, available=True,
            base_url=f"{self.api.site}/wiki", can_write=True,
        )  # fmt: skip

    def list_items(self, project_key: str) -> list[ExternalItem]:
        space, pages = self._space_pages(project_key)
        titles = {str(p["id"]): p.get("title") for p in pages}
        return [self.to_item(p, space, titles.get(str(p.get("parentId")))) for p in pages]

    def get_item(self, project_key: str, external_id: str) -> ExternalItem:
        """Strona tylko z przestrzeni projektu — token widzi całą witrynę, czytelnik projektu nie."""
        page_id = self._page_id(external_id)
        space = self._space(project_key)
        page = self._page(page_id)
        if str(page.get("spaceId")) != str(space["id"]):
            raise IntegrationNotFound(f"Confluence: strona {page_id} nie należy do przestrzeni {project_key}.")
        return self._full(page)

    def get_items(self, project_key: str, external_ids: list[str]) -> dict[str, ExternalItem]:
        ids = sorted({i for i in external_ids if _PAGE_ID.match(i or "")})
        if not ids:
            return {}
        space = self._space(project_key)
        pages = self._paged("/pages", {"id": ",".join(ids), "body-format": "storage"})
        return {str(p["id"]): self.to_item(p, space) for p in pages if str(p.get("spaceId")) == str(space["id"])}

    def list_containers(self) -> list[Container]:
        spaces = self._paged("/spaces", {"status": "current"})
        return sorted(
            (Container(s["key"], s.get("name") or s["key"]) for s in spaces if s.get("type") != "personal"),
            key=lambda c: c.key,
        )

    def list_parents(self, container: str) -> list[ParentPage]:
        _, pages = self._space_pages(container)
        titles = {str(p["id"]): p.get("title") for p in pages}
        return [ParentPage(str(p["id"]), p.get("title") or "", titles.get(str(p.get("parentId")))) for p in pages]

    def create_item(self, project_key: str, item: OutboundItem) -> ExternalItem:
        title = item.title.strip()
        if not title:
            raise IntegrationRejected("Confluence odrzuciła stronę: tytuł jest wymagany.")
        if len(title) > TITLE_MAX:
            raise IntegrationRejected(f"Confluence odrzuciła stronę: tytuł może mieć najwyżej {TITLE_MAX} znaków.")
        space = self._space(project_key)
        body: dict[str, Any] = {
            "spaceId": str(space["id"]),
            "status": "current",
            "title": title,
            "body": {"representation": "storage", "value": html_to_storage(item.body_html)},
        }
        if item.parent_id:
            parent = self._page(self._page_id(item.parent_id))
            if str(parent.get("spaceId")) != str(space["id"]):
                raise IntegrationRejected(
                    f"Confluence odrzuciła stronę: strona nadrzędna {item.parent_id} nie należy do przestrzeni "
                    f"{project_key}."
                )
            body["parentId"] = str(parent["id"])
        try:
            created = self.api.post("/pages", body) or {}
        except IntegrationRejected as e:
            if "title" in e.message.lower() and ("exist" in e.message.lower() or "istnieje" in e.message.lower()):
                raise IntegrationRejected(
                    f"Confluence odrzuciła stronę: w przestrzeni {project_key} jest już strona „{title}”."
                ) from e
            raise
        return self._full(self._page(str(created["id"])))

    def update_item(self, project_key: str, external_id: str, item: OutboundItem) -> ExternalItem:
        page_id = self.get_item(project_key, external_id).external_id
        current = self._page(page_id)
        number = int((current.get("version") or {}).get("number") or 1) + 1
        version: dict[str, Any] = {"number": number}
        if item.comment:
            version["message"] = item.comment[:500]
        body = {
            "id": page_id,
            "status": "current",
            "title": item.title.strip() or current.get("title"),
            "body": {"representation": "storage", "value": html_to_storage(item.body_html)},
            "version": version,
        }
        if current.get("parentId"):
            body["parentId"] = str(current["parentId"])
        try:
            self.api.put(f"/pages/{page_id}", body)
        except IntegrationRejected as e:
            if "409" in e.message:
                raise IntegrationRejected(
                    f"Confluence odrzuciła zmianę: ktoś właśnie zmienił stronę {page_id}. Sprawdź zmiany i wyślij "
                    "ponownie."
                ) from e
            raise
        return self._full(self._page(page_id))

    def check_connection(self, project_key: str) -> list[ConnectionCheck]:
        """Przestrzeń publikacji i uprawnienie do tworzenia stron."""
        checks: list[ConnectionCheck] = []
        try:
            space = self._space(project_key)
        except IntegrationError as e:
            return [ConnectionCheck(f"Przestrzeń Confluence {project_key}", False, e.message)]
        checks.append(ConnectionCheck(f"Przestrzeń Confluence {project_key}", True, space.get("name")))
        try:
            ops = (self.api.get(f"/spaces/{space['id']}/operations") or {}).get("operations") or []
            can_create = any(o.get("operation") == "create" and o.get("targetType") == "page" for o in ops)
            checks.append(
                ConnectionCheck(
                    "Tworzenie stron w przestrzeni",
                    can_create,
                    "Konto może tworzyć strony." if can_create else "Konto nie może tworzyć stron w tej przestrzeni.",
                )
            )
        except IntegrationError:
            checks.append(
                ConnectionCheck(
                    "Tworzenie stron w przestrzeni",
                    None,
                    "Nie udało się sprawdzić uprawnień — pokaże je pierwsza publikacja.",
                )
            )
        return checks
