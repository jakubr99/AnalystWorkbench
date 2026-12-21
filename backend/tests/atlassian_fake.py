"""Atrapa Atlassian Cloud dla testów kontraktu (iteracja 15, A-7): `httpx.MockTransport` ze stanem w pamięci.

Odpowiada kształtami z `tests/fixtures/atlassian/` (dokumentacja Atlassian, dane fikcyjne) na endpointy, których
używają adaptery: Jira REST v3 (`/rest/api/3/…`) i Confluence REST v2 (`/wiki/api/v2/…`). Pamięta zapytania
(`requests`), pozwala wstrzyknąć błąd (`fail`) i zmienić zgłoszenie „po stronie Jiry” (`edit_issue`).
CI nigdy nie łączy się z prawdziwą witryną.
"""

import base64
import copy
import json
import re
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlsplit

import httpx

FIXTURES = Path(__file__).parent / "fixtures" / "atlassian"
SITE = "https://awb-test.atlassian.net"
EMAIL = "demo@example.com"
TOKEN = "atlassian-test-token-123"


def fixture(name: str) -> Any:
    return json.loads((FIXTURES / name).read_text(encoding="utf-8"))


def _json(status: int, body: Any = None, headers: dict[str, str] | None = None) -> httpx.Response:
    if body is None:
        return httpx.Response(status, headers=headers)
    return httpx.Response(status, json=body, headers=headers)


class FakeAtlassian:
    def __init__(self):
        self.issues: dict[str, dict[str, Any]] = {
            i["key"]: i for i in copy.deepcopy(fixture("jira_issues.json"))["issues"]
        }
        self.createmeta = fixture("jira_createmeta.json")
        self.myself = fixture("jira_myself.json")
        self.spaces = fixture("confluence_spaces.json")["results"]
        self.pages: dict[str, dict[str, Any]] = {
            p["id"]: p for p in copy.deepcopy(fixture("confluence_pages.json"))["results"]
        }
        self.next_issue = 10
        self.next_page = 5000
        self.page_size = 50  # Jira: najwyżej tyle zgłoszeń na stronę wyników (mniej niż maxResults — jak w chmurze)
        self.pages_size = 100
        self.endless_token = False  # błąd Atlassian: `nextPageToken` bez końca, zawsze pierwsza strona
        self.requests: list[httpx.Request] = []
        self.failures: list[tuple[re.Pattern, httpx.Response, int]] = []
        self.permissions = {"BROWSE_PROJECTS": True, "CREATE_ISSUES": True, "EDIT_ISSUES": True, "ADD_COMMENTS": True}
        self.transport = httpx.MockTransport(self.handle)

    # ------------------------------------------------------------ sterowanie w testach

    def fail(self, pattern: str, status: int, body: Any = None, headers: dict[str, str] | None = None, times=1):
        """Kolejne `times` zapytań o ścieżkę pasującą do `pattern` (np. "POST /rest/api/3/issue$") kończy się błędem."""
        self.failures.append((re.compile(pattern), _json(status, body, headers), times))

    def edit_issue(self, key: str, **fields) -> None:
        """Zmiana „po stronie Jiry” (np. Product Owner poprawia opis) — nowy wpis historii zmian."""
        issue = self.issues[key]
        issue["fields"].update(fields)
        issue["changelog"]["total"] += 1

    def edit_page(self, page_id: str, body: str) -> None:
        page = self.pages[page_id]
        page["body"]["storage"]["value"] = body
        page["version"]["number"] += 1

    def calls(self, method: str, path_re: str) -> list[httpx.Request]:
        return [r for r in self.requests if r.method == method and re.search(path_re, r.url.path)]

    # ------------------------------------------------------------ obsługa zapytań

    def handle(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        assert str(request.url).startswith(SITE + "/"), request.url
        line = f"{request.method} {request.url.path}"
        for i, (pattern, response, times) in enumerate(self.failures):
            if pattern.search(line):
                if times <= 1:
                    self.failures.pop(i)
                else:
                    self.failures[i] = (pattern, response, times - 1)
                return response
        expected = "Basic " + base64.b64encode(f"{EMAIL}:{TOKEN}".encode()).decode()
        if request.headers.get("Authorization") != expected:
            return _json(401, {"errorMessages": ["Client must be authenticated to access this resource."]})
        path = request.url.path
        query = {k: v[0] for k, v in parse_qs(urlsplit(str(request.url)).query).items()}
        body = json.loads(request.content) if request.content else None
        if path.startswith("/rest/api/3/"):
            return self.jira(request.method, path.removeprefix("/rest/api/3"), query, body)
        if path.startswith("/wiki/api/v2/"):
            return self.confluence(request.method, path.removeprefix("/wiki/api/v2"), query, body)
        return _json(404, {"message": "Not found"})

    # ------------------------------------------------------------ Jira

    def _issue_out(self, issue: dict[str, Any], fields: list[str] | None) -> dict[str, Any]:
        out = copy.deepcopy(issue)
        if fields:
            out["fields"] = {k: v for k, v in out["fields"].items() if k in fields}
        return out

    def jira(self, method: str, path: str, query: dict[str, str], body: Any) -> httpx.Response:
        if method == "GET" and path == "/myself":
            return _json(200, self.myself)
        if method == "GET" and (m := re.fullmatch(r"/project/([A-Z0-9_]+)", path)):
            if m.group(1) != "KRED":
                return _json(404, {"errorMessages": [f"No project could be found with key '{m.group(1)}'."]})
            return _json(200, {"id": "10000", "key": "KRED", "name": "Kredyt gotówkowy"})
        if method == "GET" and (m := re.fullmatch(r"/issue/createmeta/([A-Z0-9_]+)/issuetypes", path)):
            if m.group(1) != "KRED":
                return _json(404, {"errorMessages": ["Project not found"]})
            return _json(200, self.createmeta)
        if method == "GET" and path == "/mypermissions":
            wanted = query.get("permissions", "").split(",")
            return _json(
                200, {"permissions": {p: {"key": p, "havePermission": self.permissions.get(p, False)} for p in wanted}}
            )
        if method == "POST" and path == "/search/jql":
            return self.search(body)
        if m := re.fullmatch(r"/issue/([A-Z0-9_]+-\d+)", path):
            key = m.group(1)
            if key not in self.issues:
                return _json(404, {"errorMessages": ["Issue does not exist or you do not have permission to see it."]})
            if method == "GET":
                fields = query.get("fields", "").split(",") if query.get("fields") else None
                return _json(200, self._issue_out(self.issues[key], fields))
            if method == "PUT":
                issue = self.issues[key]
                for name, value in (body.get("fields") or {}).items():
                    if issue["fields"].get(name) != value:
                        issue["fields"][name] = value
                        issue["changelog"]["total"] += 1
                for op in (body.get("update") or {}).get("labels") or []:
                    issue["fields"].setdefault("labels", []).append(op["add"])
                    issue["changelog"]["total"] += 1
                return _json(204)
        if method == "POST" and (m := re.fullmatch(r"/issue/([A-Z0-9_]+-\d+)/comment", path)):
            issue = self.issues[m.group(1)]
            comment = {
                "author": {"displayName": self.myself["displayName"]},
                "created": "2026-12-21T10:00:00.000+0100",
                "body": body["body"],
            }
            issue["fields"].setdefault("comment", {"comments": []})["comments"].append(comment)
            return _json(201, {"id": "1", **comment})
        if method == "POST" and path == "/issue":
            return self.create_issue(body)
        return _json(404, {"errorMessages": [f"Atrapa nie obsługuje {method} {path}"]})

    def search(self, body: dict[str, Any]) -> httpx.Response:
        jql = body["jql"]
        if m := re.fullmatch(r'project = "([A-Z0-9_]+)" ORDER BY updated DESC', jql):
            found = [i for i in self.issues.values() if i["fields"]["project"]["key"] == m.group(1)]
            found.sort(key=lambda i: i["fields"]["updated"], reverse=True)
        elif m := re.fullmatch(r"key in \(([A-Z0-9_\-, ]+)\)", jql):
            keys = [k.strip() for k in m.group(1).split(",")]
            missing = [k for k in keys if k not in self.issues]
            if missing:
                return _json(
                    400, {"errorMessages": [f"An issue with key '{missing[0]}' does not exist for field 'key'."]}
                )
            found = [self.issues[k] for k in keys]
        else:
            return _json(400, {"errorMessages": [f"Atrapa nie rozumie JQL: {jql}"]})
        start = 0 if self.endless_token else int(body.get("nextPageToken") or 0)
        size = min(int(body.get("maxResults") or 50), self.page_size)
        chunk = found[start : start + size]
        out: dict[str, Any] = {"issues": [self._issue_out(i, body.get("fields")) for i in chunk]}
        if self.endless_token or start + size < len(found):
            out["nextPageToken"] = str(start + size)
            out["isLast"] = False
        else:
            out["isLast"] = True
        return _json(200, out)

    def create_issue(self, body: dict[str, Any]) -> httpx.Response:
        f = body["fields"]
        if len(f.get("summary") or "") > 255:
            return _json(400, {"errorMessages": [], "errors": {"summary": "Summary must be less than 255 characters."}})
        types = {t["id"]: t for t in self.createmeta["issueTypes"]}
        if f["issuetype"].get("id") not in types:
            return _json(400, {"errors": {"issuetype": "Specify a valid issue type"}})
        key = f"{f['project']['key']}-{self.next_issue}"
        self.next_issue += 1
        self.issues[key] = {
            "id": str(20000 + self.next_issue),
            "key": key,
            "fields": {
                "summary": f["summary"],
                "issuetype": {"id": f["issuetype"]["id"], "name": types[f["issuetype"]["id"]]["name"]},
                "project": {"key": f["project"]["key"]},
                "status": {"name": "Do zrobienia", "statusCategory": {"key": "new"}},
                "labels": list(f.get("labels") or []),
                "components": [],
                "assignee": None,
                "reporter": {"displayName": self.myself["displayName"]},
                "created": "2026-12-21T10:00:00.000+0100",
                "updated": "2026-12-21T10:00:00.000+0100",
                "description": f.get("description"),
                "comment": {"comments": []},
                **{k: v for k, v in f.items() if k.startswith("customfield_")},
            },
            "changelog": {"startAt": 0, "maxResults": 0, "total": 0, "histories": []},
        }
        return _json(201, {"id": self.issues[key]["id"], "key": key, "self": f"{SITE}/rest/api/3/issue/{key}"})

    # ------------------------------------------------------------ Confluence

    def _space(self, space_id: str) -> dict[str, Any] | None:
        return next((s for s in self.spaces if s["id"] == space_id), None)

    def _page_out(self, page: dict[str, Any], body_format: str | None) -> dict[str, Any]:
        out = copy.deepcopy(page)
        if body_format != "storage":
            out["body"] = {}
        return out

    def _cursor_page(self, items: list[dict[str, Any]], query: dict[str, str], path: str) -> httpx.Response:
        start = int(query.get("cursor") or 0)
        size = min(int(query.get("limit") or 25), self.pages_size)
        chunk = items[start : start + size]
        out: dict[str, Any] = {"results": chunk, "_links": {"base": f"{SITE}/wiki"}}
        if start + size < len(items):
            out["_links"]["next"] = f"/wiki/api/v2{path}?cursor={start + size}&limit={size}"
        return _json(200, out)

    def confluence(self, method: str, path: str, query: dict[str, str], body: Any) -> httpx.Response:
        if method == "GET" and path == "/spaces":
            spaces = self.spaces
            if query.get("keys"):
                spaces = [s for s in spaces if s["key"] in query["keys"].split(",")]
            return self._cursor_page(spaces, query, path)
        if method == "GET" and (m := re.fullmatch(r"/spaces/(\d+)", path)):
            space = self._space(m.group(1))
            return _json(200, space) if space else _json(404, {"errors": [{"status": 404, "title": "Not Found"}]})
        if method == "GET" and (m := re.fullmatch(r"/spaces/(\d+)/pages", path)):
            pages = [
                self._page_out(p, query.get("body-format")) for p in self.pages.values() if p["spaceId"] == m.group(1)
            ]
            return self._cursor_page(pages, query, path)
        if method == "GET" and (m := re.fullmatch(r"/spaces/(\d+)/operations", path)):
            return _json(
                200,
                {
                    "operations": [
                        {"operation": "read", "targetType": "space"},
                        {"operation": "create", "targetType": "page"},
                    ]
                },
            )
        if method == "GET" and path == "/pages":
            ids = (query.get("id") or "").split(",")
            pages = [self._page_out(self.pages[i], query.get("body-format")) for i in ids if i in self.pages]
            return self._cursor_page(pages, query, path)
        if m := re.fullmatch(r"/pages/(\d+)", path):
            page = self.pages.get(m.group(1))
            if page is None:
                return _json(404, {"errors": [{"status": 404, "code": "NOT_FOUND", "title": "Not Found"}]})
            if method == "GET":
                return _json(200, self._page_out(page, query.get("body-format")))
            if method == "PUT":
                if body["version"]["number"] != page["version"]["number"] + 1:
                    return _json(409, {"errors": [{"status": 409, "title": "Version must be incremented on update."}]})
                page["title"] = body["title"]
                page["body"]["storage"]["value"] = body["body"]["value"]
                page["version"] = {
                    "number": body["version"]["number"],
                    "createdAt": "2026-12-21T09:00:00.000Z",
                    "message": body["version"].get("message", ""),
                }
                return _json(200, self._page_out(page, None))
        if method == "POST" and path == "/pages":
            if any(p["title"] == body["title"] and p["spaceId"] == body["spaceId"] for p in self.pages.values()):
                return _json(
                    400,
                    {
                        "errors": [
                            {
                                "status": 400,
                                "code": "BAD_REQUEST",
                                "title": "A page with this title already exists: "
                                "A page already exists with the same TITLE in this space",
                            }
                        ]
                    },
                )
            if not body["body"]["value"].startswith("<") and body["body"]["value"]:
                return _json(400, {"errors": [{"status": 400, "title": "Invalid storage format"}]})
            page_id = str(self.next_page)
            self.next_page += 1
            self.pages[page_id] = {
                "id": page_id,
                "status": "current",
                "title": body["title"],
                "spaceId": body["spaceId"],
                "parentId": body.get("parentId"),
                "version": {"number": 1, "createdAt": "2026-12-21T09:00:00.000Z", "message": ""},
                "body": {"storage": {"value": body["body"]["value"], "representation": "storage"}},
                "_links": {"webui": f"/spaces/KRED/pages/{page_id}"},
            }
            return _json(200, self._page_out(self.pages[page_id], None))
        return _json(404, {"errors": [{"status": 404, "title": f"Atrapa nie obsługuje {method} {path}"}]})
