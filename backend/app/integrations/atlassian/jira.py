"""Adapter Jira Cloud — REST API v3 (ADR-31, A-1, A-2).

- odczyt: wyszukiwanie JQL przez `POST /rest/api/3/search/jql` (stary `/search` Atlassian usunął) ze stronicowaniem
  `nextPageToken` i twardym limitem stron, pobranie zgłoszenia, typy zgłoszeń projektu,
- zapis: utworzenie Story, zmiana tytułu i opisu, etykiety AWB, komentarz „Zaktualizowano z AWB…”,
- status, sprint i osoba w Jirze — tylko do odczytu (ADR-13),
- opis w ADF; kryteria akceptacji jako sekcja „Kryteria akceptacji” opisu albo własne pole (`AWB_JIRA_AC_FIELD`),
- rewizja zgłoszenia = liczba wpisów historii zmian + 1 (Z15-4) — Jira nie ma numeru wersji.
"""

import re
from typing import Any

from app.config import Settings
from app.integrations.atlassian import adf
from app.integrations.atlassian.http import AtlassianClient
from app.integrations.base import (
    ConnectionCheck,
    ExternalItem,
    IntegrationAdapter,
    IntegrationError,
    IntegrationNotFound,
    IntegrationRejected,
    OutboundItem,
    SystemInfo,
)
from app.models import IntegrationSystem

SUMMARY_MAX = 255
PAGE_SIZE = 100
MAX_PAGES = 10  # zgłoszone przypadki niekończącego się `nextPageToken` — twardy limit
SPRINT_FIELD = "customfield_10020"
POINTS_FIELD = "customfield_10016"
BASE_FIELDS = [
    "summary", "description", "status", "issuetype", "labels", "components", "assignee", "reporter", "priority",
    "updated", "created", "parent", "project", SPRINT_FIELD, POINTS_FIELD,
]  # fmt: skip
_KEY = re.compile(r"^[A-Z][A-Z0-9_]{1,49}-\d{1,12}$")
# Klucz projektu Jiry: wielka litera, potem 1–49 wielkich liter, cyfr lub „_” (wspólny z ustawieniami integracji).
PROJECT_KEY = re.compile(r"^[A-Z][A-Z0-9_]{1,49}$")

# Nazwy typów zgłoszeń w witrynie po angielsku i po polsku → nazwa w AWB (Z15-6).
ISSUE_TYPE_NAMES = {
    "story": "Story", "historyjka": "Story", "user story": "Story", "historia": "Story",
    "epic": "Epic", "epik": "Epic",
    "task": "Zadanie techniczne", "zadanie": "Zadanie techniczne", "sub-task": "Zadanie techniczne",
    "subtask": "Zadanie techniczne", "podzadanie": "Zadanie techniczne",
    "bug": "Błąd", "błąd": "Błąd",
}  # fmt: skip


def awb_issue_type(name: str | None) -> str | None:
    if name is None:
        return None
    return ISSUE_TYPE_NAMES.get(name.strip().lower(), name)


class JiraCloudAdapter(IntegrationAdapter):
    system = IntegrationSystem.jira
    label = "Jira"
    simulated = False
    can_write = True

    def __init__(self, settings: Settings):
        self.settings = settings
        self.api = AtlassianClient(settings, "Jira", "/rest/api/3")
        self.ac_field = settings.jira_ac_field
        self.limit = settings.jira_fetch_limit
        self.truncated = False  # ostatnie list_items nie pobrało wszystkich zgłoszeń (Z15-5)
        self._story_type: dict[str, str] = {}

    # ------------------------------------------------------------ pomocnicze

    @property
    def fields(self) -> list[str]:
        return [*BASE_FIELDS, *([self.ac_field] if self.ac_field else [])]

    def _project_key(self, project_key: str) -> str:
        key = (project_key or "").strip().upper()
        if not PROJECT_KEY.match(key):
            raise IntegrationRejected(f"Klucz projektu Jiry „{project_key}” ma nieprawidłową postać.")
        return key

    def _url(self, key: str) -> str:
        return f"{self.api.site}/browse/{key}"

    def to_item(self, issue: dict[str, Any], full: bool = False) -> ExternalItem:
        f = issue.get("fields") or {}
        if self.ac_field:
            description, criteria = adf.adf_to_text(f.get("description")), adf.adf_list_items(f.get(self.ac_field))
        else:
            description, criteria = adf.split_criteria(f.get("description"))
        sprints = f.get(SPRINT_FIELD) or []
        changelog = issue.get("changelog") or {}
        revision = int(changelog.get("total") or len(changelog.get("histories") or [])) + 1
        comments = (f.get("comment") or {}).get("comments") or []
        return ExternalItem(
            system=self.system,
            external_id=issue["key"],
            kind="issue",
            title=f.get("summary") or "",
            url=self._url(issue["key"]),
            revision=revision,
            updated_at=f.get("updated"),
            status=(f.get("status") or {}).get("name"),
            fields={
                "issue_type": awb_issue_type((f.get("issuetype") or {}).get("name")),
                "sprint": sprints[-1].get("name") if sprints and isinstance(sprints[-1], dict) else None,
                "assignee": (f.get("assignee") or {}).get("displayName"),
                "reporter": (f.get("reporter") or {}).get("displayName"),
                "priority": (f.get("priority") or {}).get("name"),
                "story_points": f.get(POINTS_FIELD),
                "labels": list(f.get("labels") or []),
                "components": [c.get("name") for c in f.get("components") or []],
                "epic": (f.get("parent") or {}).get("key"),
                "comments": len(comments),
            },
            description=description or None,
            acceptance_criteria=criteria,
            detail={
                "comments": [
                    {
                        "author": {"displayName": (c.get("author") or {}).get("displayName")},
                        "created": c.get("created"),
                        "body": adf.adf_to_text(c.get("body")),
                    }
                    for c in comments
                ],
                "created": f.get("created"),
            }
            if full
            else {},
        )

    def _search(self, jql: str, limit: int) -> tuple[list[dict[str, Any]], bool]:
        """Zgłoszenia z JQL (najwyżej `limit`) i znacznik, czy zostały kolejne."""
        issues: list[dict[str, Any]] = []
        token = None
        for _ in range(MAX_PAGES):
            body: dict[str, Any] = {
                "jql": jql,
                "maxResults": min(PAGE_SIZE, limit - len(issues)),
                "fields": self.fields,
                "expand": "changelog",
            }
            if token:
                body["nextPageToken"] = token
            page = self.api.post("/search/jql", body) or {}
            issues += page.get("issues") or []
            token = page.get("nextPageToken")
            if page.get("isLast") or not token or not page.get("issues"):
                return issues[:limit], False
            if len(issues) >= limit:
                return issues[:limit], True
        return issues[:limit], True

    def _issue(self, key: str, *, missing: str | None = None) -> dict[str, Any]:
        if not _KEY.match(key or ""):
            raise IntegrationNotFound(f"Jira: „{key}” nie jest kluczem zgłoszenia.")
        return self.api.get(
            f"/issue/{key}",
            params={"fields": ",".join([*self.fields, "comment"]), "expand": "changelog"},
            not_found=missing or f"Jira: zgłoszenie {key} nie istnieje albo zostało usunięte.",
        )

    def _story_type_id(self, project_key: str) -> str:
        if project_key not in self._story_type:
            types = self.issue_types(project_key)
            found = next((t for t in types if awb_issue_type(t.get("name")) == "Story"), None)
            if found is None:
                raise IntegrationRejected(
                    f"Jira odrzuciła zgłoszenie: projekt {project_key} nie ma typu zgłoszenia „Story” "
                    "(ani „Historyjka”) — dodaj go w schemacie typów zgłoszeń projektu."
                )
            self._story_type[project_key] = str(found["id"])
        return self._story_type[project_key]

    def issue_types(self, project_key: str) -> list[dict[str, Any]]:
        data = (
            self.api.get(
                f"/issue/createmeta/{project_key}/issuetypes",
                not_found=f"Jira: projekt {project_key} nie istnieje albo konto nie ma do niego dostępu.",
            )
            or {}
        )
        return list(data.get("issueTypes") or data.get("values") or [])

    def _validate(self, item: OutboundItem) -> None:
        if not item.title.strip():
            raise IntegrationRejected("Jira odrzuciła zgłoszenie: pole „Podsumowanie” (summary) jest wymagane.")
        if len(item.title) > SUMMARY_MAX:
            raise IntegrationRejected(
                f"Jira odrzuciła zgłoszenie: pole „Podsumowanie” (summary) może mieć najwyżej {SUMMARY_MAX} "
                f"znaków, a ma {len(item.title)}."
            )

    def _content_fields(self, item: OutboundItem) -> dict[str, Any]:
        fields: dict[str, Any] = {"summary": item.title.strip()}
        if self.ac_field:
            fields["description"] = adf.text_to_adf(item.description)
            fields[self.ac_field] = adf.list_to_adf(item.acceptance_criteria)
        else:
            fields["description"] = adf.text_to_adf(item.description, item.acceptance_criteria)
        return fields

    @staticmethod
    def _labels(labels: list[str]) -> list[str]:
        # Etykiety w Jirze nie mogą zawierać spacji.
        return [re.sub(r"\s+", "-", label.strip()) for label in labels if label.strip()]

    # ------------------------------------------------------------ interfejs

    def info(self) -> SystemInfo:
        # Bez zapytania do Atlassian (przegląd ładuje się przy każdym wejściu) — stan sprawdza „Sprawdź połączenie”.
        return SystemInfo(
            system=self.system, label=self.label, simulated=False, available=True,
            base_url=self.api.site, can_write=True,
        )  # fmt: skip

    def list_items(self, project_key: str) -> list[ExternalItem]:
        key = self._project_key(project_key)
        issues, self.truncated = self._search(f'project = "{key}" ORDER BY updated DESC', self.limit)
        return [self.to_item(i) for i in issues]

    def get_item(self, project_key: str, external_id: str) -> ExternalItem:
        key = self._project_key(project_key)
        external_id = (external_id or "").strip().upper()
        if not external_id.startswith(f"{key}-"):
            raise IntegrationNotFound(f"Jira: zgłoszenie {external_id} nie należy do projektu {key}.")
        return self.to_item(self._issue(external_id), full=True)

    def get_items(self, project_key: str, external_ids: list[str]) -> dict[str, ExternalItem]:
        """Jedno zapytanie JQL `key in (…)`; gdy któregoś zgłoszenia już nie ma (JQL zwraca wtedy 400) — po jednym."""
        keys = sorted({k for k in external_ids if _KEY.match(k or "")})
        if not keys:
            return {}
        try:
            issues, _ = self._search(f"key in ({', '.join(keys)})", len(keys))
            # Rewizja wymaga historii zmian; gdy wyszukiwanie jej nie zwróciło — pobieramy zgłoszenie osobno.
            issues = [i if "changelog" in i else self._issue(i["key"]) for i in issues]
        except IntegrationRejected:
            issues = []
            for key in keys:
                try:
                    issues.append(self._issue(key))
                except IntegrationNotFound:
                    continue
        return {i.external_id: i for i in (self.to_item(x) for x in issues)}

    def create_item(self, project_key: str, item: OutboundItem) -> ExternalItem:
        self._validate(item)
        key = self._project_key(project_key)
        fields = {
            "project": {"key": key},
            "issuetype": {"id": self._story_type_id(key)},
            **self._content_fields(item),
            "labels": self._labels(item.labels),
        }
        created = self.api.post("/issue", {"fields": fields}) or {}
        if not created.get("key"):
            raise IntegrationRejected("Jira nie zwróciła klucza utworzonego zgłoszenia.")
        return self.to_item(self._issue(created["key"]), full=True)

    def update_item(self, project_key: str, external_id: str, item: OutboundItem) -> ExternalItem:
        self._validate(item)
        current = self.get_item(project_key, external_id)
        body: dict[str, Any] = {"fields": self._content_fields(item)}
        labels = [label for label in self._labels(item.labels) if label not in current.fields.get("labels", [])]
        if labels:
            body["update"] = {"labels": [{"add": label} for label in labels]}
        self.api.put(f"/issue/{current.external_id}", body)
        if item.comment:
            self.api.post(
                f"/issue/{current.external_id}/comment",
                {"body": {"type": "doc", "version": 1, "content": [adf.paragraph(item.comment)]}},
            )
        return self.to_item(self._issue(current.external_id), full=True)

    def check_connection(self, project_key: str) -> list[ConnectionCheck]:
        """Konto (`/myself`), projekt Jiry, typ „Story” i uprawnienia do tworzenia i edycji zgłoszeń."""
        checks: list[ConnectionCheck] = []
        try:
            me = self.api.get("/myself") or {}
        except IntegrationError as e:
            return [ConnectionCheck(f"Logowanie do Jiry ({self.api.host})", False, e.message)]
        checks.append(
            ConnectionCheck(
                f"Logowanie do Jiry ({self.api.host})", True, f"Zalogowano jako {me.get('displayName') or 'konto API'}."
            )
        )
        try:
            key = self._project_key(project_key)
            project = self.api.get(
                f"/project/{key}",
                not_found=f"Projekt {key} nie istnieje w Jirze albo konto nie ma do niego dostępu.",
            )
            checks.append(ConnectionCheck(f"Projekt Jiry {key}", True, project.get("name")))
        except IntegrationError as e:
            checks.append(ConnectionCheck(f"Projekt Jiry {project_key}", False, e.message))
            return checks
        try:
            names = [t.get("name") for t in self.issue_types(key)]
            story = next((n for n in names if awb_issue_type(n) == "Story"), None)
            checks.append(
                ConnectionCheck(
                    "Typ zgłoszenia „Story”",
                    True if story else None,
                    f"Dostępny jako „{story}”."
                    if story
                    else "Nie znaleziono typu Story/Historyjka — AWB nie "
                    f"utworzy zgłoszeń. Dostępne typy: {', '.join(n for n in names if n) or 'brak'}.",
                )
            )
        except IntegrationError as e:
            checks.append(ConnectionCheck("Typ zgłoszenia „Story”", False, e.message))
        try:
            perms = (
                self.api.get(
                    "/mypermissions",
                    params={"projectKey": key, "permissions": "BROWSE_PROJECTS,CREATE_ISSUES,EDIT_ISSUES,ADD_COMMENTS"},
                )
                or {}
            ).get("permissions") or {}
            missing = [
                label
                for code, label in (
                    ("BROWSE_PROJECTS", "przeglądanie"),
                    ("CREATE_ISSUES", "tworzenie zgłoszeń"),
                    ("EDIT_ISSUES", "edycja zgłoszeń"),
                    ("ADD_COMMENTS", "komentarze"),
                )
                if not (perms.get(code) or {}).get("havePermission")
            ]
            checks.append(
                ConnectionCheck(
                    "Uprawnienia konta w projekcie",
                    not missing,
                    "Przeglądanie, tworzenie i edycja zgłoszeń, komentarze."
                    if not missing
                    else f"Brak uprawnień: {', '.join(missing)}.",
                )
            )
        except IntegrationError as e:
            checks.append(ConnectionCheck("Uprawnienia konta w projekcie", False, e.message))
        return checks
