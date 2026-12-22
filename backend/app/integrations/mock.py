"""Symulacja Jiry, Confluence i Teams — dane lokalne (tabela `mock_external_records`), opóźnienia i awarie.

Zachowuje się jak zewnętrzne API: każde wywołanie trwa (opóźnienie z konfiguracji), może się nie udać (losowa
awaria albo awaria włączona na żądanie), a zapis może zostać odrzucony walidacją systemu. Dane startowe
(`mock_data/*.json`) ładują się przy pierwszym użyciu i można je przywrócić („Przywróć dane symulacji”).

Uwaga: symulacja działa w transakcji żądania AWB — w przeciwieństwie do prawdziwego systemu wycofanie zmian w AWB
wycofuje też zapis w symulacji.
"""

import json
import random
import time
import uuid
from functools import cache
from pathlib import Path
from typing import Any

from sqlalchemy import delete, select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.orm import Session

from app.config import Settings
from app.db import utcnow
from app.integrations.base import (
    Container,
    ExternalItem,
    IntegrationAdapter,
    IntegrationNotFound,
    IntegrationNotSupported,
    IntegrationRejected,
    IntegrationUnavailable,
    OutboundItem,
    ParentPage,
    SystemInfo,
)
from app.integrations.transcripts import detect_format, parse
from app.models import IntegrationSystem, MockExternalRecord, MockSystemState
from app.models.enums import INTEGRATION_SYSTEM_LABEL_PL

DATA_DIR = Path(__file__).parent / "mock_data"


@cache
def _fixture(name: str) -> dict[str, Any]:
    return json.loads((DATA_DIR / name).read_text(encoding="utf-8"))


def _now() -> str:
    return utcnow().isoformat(timespec="seconds")


class MockAdapter(IntegrationAdapter):
    simulated = True
    base_url = ""
    first_number = 1

    def __init__(self, session: Session, settings: Settings, workspace_id: uuid.UUID):
        # Każda przestrzeń ma własną kopię symulowanych systemów (izolacja treści, niezmiennik 4).
        self.session, self.settings, self.workspace_id = session, settings, workspace_id
        self.label = INTEGRATION_SYSTEM_LABEL_PL[self.system.value]

    # ------------------------------------------------------------ stan symulacji

    def state(self) -> MockSystemState:
        """Stan symulacji; przy pierwszym użyciu ładuje dane startowe. `ON CONFLICT` — bezpieczne przy
        równoległych żądaniach (drugie czeka na pierwsze i nie ładuje danych ponownie)."""
        key = (self.workspace_id, self.system)
        state = self.session.get(MockSystemState, key)
        if state is None:
            inserted = self.session.scalar(
                pg_insert(MockSystemState)
                .values(
                    workspace_id=self.workspace_id,
                    system=self.system,
                    outage=False,
                    next_number=self.first_number,
                    loaded_at=utcnow(),
                )
                .on_conflict_do_nothing()
                .returning(MockSystemState.system)
            )
            if inserted is not None:
                for external_id, project_key, kind, data in self.fixtures():
                    self.session.add(
                        MockExternalRecord(
                            workspace_id=self.workspace_id,
                            system=self.system,
                            external_id=external_id,
                            project_key=project_key,
                            kind=kind,
                            data=data,
                        )
                    )
                self.session.flush()
            state = self.session.get(MockSystemState, key)
        return state

    def fixtures(self) -> list[tuple[str, str, str, dict[str, Any]]]:
        return []

    def reset(self) -> None:
        """Przywraca dane startowe symulacji (usuwa elementy utworzone z AWB i zmiany)."""
        self.session.execute(
            delete(MockExternalRecord).where(
                MockExternalRecord.workspace_id == self.workspace_id, MockExternalRecord.system == self.system
            )
        )
        state = self.session.get(MockSystemState, (self.workspace_id, self.system))
        if state is not None:
            self.session.delete(state)
        self.session.flush()
        self.state()

    def set_outage(self, enabled: bool) -> None:
        self.state().outage = enabled

    def info(self) -> SystemInfo:
        state = self.state()
        return SystemInfo(
            system=self.system,
            label=self.label,
            simulated=True,
            available=not state.outage,
            base_url=self.base_url,
            can_write=self.can_write,
            latency_ms=self.settings.integrations_mock_latency_ms,
        )

    def _call(self) -> None:
        """Jedno „wywołanie API”: opóźnienie, awaria na żądanie, losowa awaria."""
        latency = self.settings.integrations_mock_latency_ms
        if latency > 0:
            time.sleep(random.uniform(0.5, 1.5) * latency / 1000)
        if self.state().outage:
            raise IntegrationUnavailable(
                f"{self.label} nie odpowiada (symulowana awaria — wyłącz ją w zakładce Integracje)."
            )
        if random.random() < self.settings.integrations_mock_failure_rate:
            raise IntegrationUnavailable(
                f"{self.label} zwróciła błąd 503 — usługa chwilowo niedostępna (symulacja losowej awarii). "
                "Spróbuj ponownie."
            )

    def _records(self, project_key: str) -> list[MockExternalRecord]:
        return list(
            self.session.scalars(
                select(MockExternalRecord)
                .where(
                    MockExternalRecord.workspace_id == self.workspace_id,
                    MockExternalRecord.system == self.system,
                    MockExternalRecord.project_key == project_key,
                )
                .order_by(MockExternalRecord.created_at, MockExternalRecord.external_id)
            )
        )

    def _record(self, project_key: str, external_id: str) -> MockExternalRecord:
        rec = self.session.scalar(
            select(MockExternalRecord).where(
                MockExternalRecord.workspace_id == self.workspace_id,
                MockExternalRecord.system == self.system,
                MockExternalRecord.external_id == external_id,
                MockExternalRecord.project_key == project_key,
            )
        )
        if rec is None:
            raise IntegrationNotFound(f"{self.label}: nie znaleziono elementu {external_id}.")
        return rec

    def _save(self, rec: MockExternalRecord, data: dict[str, Any]) -> None:
        rec.data = data  # nowy obiekt — SQLAlchemy zapisze zmianę JSONB
        rec.revision += 1
        rec.updated_at = utcnow()
        self.session.flush()

    def _next_number(self) -> int:
        state = self.state()
        number = state.next_number
        state.next_number += 1
        return number

    # ------------------------------------------------------------ interfejs

    def list_items(self, project_key: str) -> list[ExternalItem]:
        self._call()
        return [self.to_item(r) for r in self._records(project_key)]

    def get_item(self, project_key: str, external_id: str) -> ExternalItem:
        self._call()
        return self.to_item(self._record(project_key, external_id), full=True)

    def to_item(self, rec: MockExternalRecord, full: bool = False) -> ExternalItem:
        raise NotImplementedError

    def simulate_remote_change(self, project_key: str, external_id: str) -> ExternalItem:
        raise IntegrationNotSupported(f"{self.label}: symulacja zmian nie jest dostępna.")

    def simulate_remote_delete(self, project_key: str, external_id: str) -> None:
        """Ktoś usunął element w systemie (uwaga 140) — „Sprawdź zmiany” pokaże propozycję z decyzją."""
        self._call()
        self.session.delete(self._record(project_key, external_id))
        self.session.flush()


# ---------------------------------------------------------------- Jira


JIRA_WORKFLOW = ["Do zrobienia", "W toku", "Do testów", "Gotowe"]
JIRA_CATEGORY = {"Do zrobienia": "new", "W toku": "indeterminate", "Do testów": "indeterminate", "Gotowe": "done"}
JIRA_SUMMARY_MAX = 255
# Zmiana „po stronie Jiry” w symulacji — jak w transkrypcie 06 (PO dopisuje kryterium po rozmowie z Operacjami).
JIRA_REMOTE_CRITERION = "Dokument tożsamości klienta musi być ważny."


class MockJira(MockAdapter):
    system = IntegrationSystem.jira
    base_url = "https://jira.bank.example.com"
    first_number = 150  # klucze nowych zgłoszeń: KRED-150, KRED-151…

    def fixtures(self):
        return [(i["key"], i["key"].split("-")[0], "issue", i) for i in _fixture("jira.json")["issues"]]

    def to_item(self, rec: MockExternalRecord, full: bool = False) -> ExternalItem:
        f = rec.data["fields"]
        sprints = f.get("customfield_10020") or []
        comments = f.get("comment", {}).get("comments", [])
        return ExternalItem(
            system=self.system,
            external_id=rec.external_id,
            kind="issue",
            title=f["summary"],
            url=f"{self.base_url}/browse/{rec.external_id}",
            revision=rec.revision,
            updated_at=f.get("updated"),
            status=f["status"]["name"],
            fields={
                "issue_type": f["issuetype"]["name"],
                "sprint": sprints[-1]["name"] if sprints else None,
                "assignee": (f.get("assignee") or {}).get("displayName"),
                "reporter": (f.get("reporter") or {}).get("displayName"),
                "priority": (f.get("priority") or {}).get("name"),
                "story_points": f.get("customfield_10016"),
                "labels": f.get("labels", []),
                "components": [c.get("name") for c in f.get("components") or []],
                "epic": f.get("customfield_10014"),
                "comments": len(comments),
            },
            description=f.get("description"),
            acceptance_criteria=list(f.get("customfield_10100") or []),
            detail={"comments": comments, "created": f.get("created")} if full else {},
        )

    def _validate(self, item: OutboundItem) -> None:
        if not item.title.strip():
            raise IntegrationRejected("Jira odrzuciła zgłoszenie: pole „Podsumowanie” (summary) jest wymagane.")
        if len(item.title) > JIRA_SUMMARY_MAX:
            raise IntegrationRejected(
                f"Jira odrzuciła zgłoszenie: pole „Podsumowanie” (summary) może mieć najwyżej {JIRA_SUMMARY_MAX} "
                f"znaków, a ma {len(item.title)}."
            )

    def create_item(self, project_key: str, item: OutboundItem) -> ExternalItem:
        self._call()
        self._validate(item)
        key = f"{project_key}-{self._next_number()}"
        now = _now()
        data = {
            "key": key,
            "fields": {
                "summary": item.title,
                "issuetype": {"name": "Story"},
                "status": {"name": JIRA_WORKFLOW[0], "statusCategory": {"key": "new"}},
                "priority": {"name": "Średni"},
                "labels": item.labels,
                "reporter": {"displayName": item.author or "Analyst Workbench"},
                "assignee": None,
                "description": item.description,
                "customfield_10100": item.acceptance_criteria,
                "customfield_10020": None,
                "customfield_10016": None,
                "customfield_10014": f"{project_key}-100",
                "created": now,
                "updated": now,
                "comment": {"comments": []},
            },
        }
        rec = MockExternalRecord(
            workspace_id=self.workspace_id,
            system=self.system,
            external_id=key,
            project_key=project_key,
            kind="issue",
            data=data,
        )
        self.session.add(rec)
        self.session.flush()
        return self.to_item(rec, full=True)

    def update_item(self, project_key: str, external_id: str, item: OutboundItem) -> ExternalItem:
        self._call()
        self._validate(item)
        rec = self._record(project_key, external_id)
        data = json.loads(json.dumps(rec.data))
        f = data["fields"]
        f.update(summary=item.title, description=item.description, customfield_10100=item.acceptance_criteria)
        f["labels"] = sorted(set(f.get("labels", [])) | set(item.labels))
        f["updated"] = _now()
        if item.comment:
            f["comment"]["comments"].append(
                {
                    "author": {"displayName": item.author or "Analyst Workbench"},
                    "created": f["updated"],
                    "body": item.comment,
                }
            )
        self._save(rec, data)
        return self.to_item(rec, full=True)

    def simulate_remote_change(self, project_key: str, external_id: str) -> ExternalItem:
        """Ktoś pracuje w Jirze: zespół przesuwa status i sprint, a PO za pierwszym razem dopisuje kryterium."""
        self._call()
        rec = self._record(project_key, external_id)
        data = json.loads(json.dumps(rec.data))
        f = data["fields"]
        now = _now()
        current = f["status"]["name"]
        position = JIRA_WORKFLOW.index(current) + 1 if current in JIRA_WORKFLOW else 1
        nxt = JIRA_WORKFLOW[min(position, len(JIRA_WORKFLOW) - 1)]
        f["status"] = {"name": nxt, "statusCategory": {"key": JIRA_CATEGORY[nxt]}}
        if not f.get("customfield_10020"):
            f["customfield_10020"] = [{"name": "Sprint 8", "state": "future"}]
            f["assignee"] = {"displayName": "Łukasz Bąk"}
        criteria = f.get("customfield_10100") or []
        if f["issuetype"]["name"] == "Story" and JIRA_REMOTE_CRITERION not in criteria:
            f["customfield_10100"] = [*criteria, JIRA_REMOTE_CRITERION]
            f["comment"]["comments"].append(
                {
                    "author": {"displayName": "Katarzyna Lis"},
                    "created": now,
                    "body": "Dopisałam kryterium o ważności dokumentu po rozmowie z Operacjami.",
                }
            )
        f["updated"] = now
        self._save(rec, data)
        return self.to_item(rec, full=True)


# ---------------------------------------------------------------- Confluence


class MockConfluence(MockAdapter):
    system = IntegrationSystem.confluence
    base_url = "https://confluence.bank.example.com"
    first_number = 98400

    def fixtures(self):
        return [(p["id"], p["space"]["key"], "page", p) for p in _fixture("confluence.json")["pages"]]

    def to_item(self, rec: MockExternalRecord, full: bool = False) -> ExternalItem:
        p = rec.data
        return ExternalItem(
            system=self.system,
            external_id=rec.external_id,
            kind="page",
            title=p["title"],
            url=f"{self.base_url}/spaces/{p['space']['key']}/pages/{rec.external_id}",
            revision=p["version"]["number"],
            updated_at=p["version"].get("when"),
            fields={
                "space": p["space"]["name"],
                "version": p["version"]["number"],
                "author": p["version"].get("by", {}).get("displayName"),
                "parent": p["ancestors"][-1]["title"] if p.get("ancestors") else None,
            },
            body_html=p["body"]["storage"]["value"],
        )

    def _spaces(self) -> dict[str, str]:
        self.state()
        rows = self.session.scalars(
            select(MockExternalRecord).where(
                MockExternalRecord.workspace_id == self.workspace_id, MockExternalRecord.system == self.system
            )
        )
        return {r.project_key: r.data["space"].get("name") or r.project_key for r in rows}

    def list_containers(self) -> list[Container]:
        self._call()
        return [Container(key, name) for key, name in sorted(self._spaces().items())]

    def list_parents(self, container: str) -> list[ParentPage]:
        self._call()
        return [
            ParentPage(
                r.external_id,
                r.data["title"],
                r.data["ancestors"][-1]["title"] if r.data.get("ancestors") else None,
            )
            for r in self._records(container)
        ]

    def create_item(self, project_key: str, item: OutboundItem) -> ExternalItem:
        self._call()
        if not item.title.strip():
            raise IntegrationRejected("Confluence odrzuciła stronę: tytuł jest wymagany.")
        records = self._records(project_key)
        for rec in records:
            if rec.data["title"] == item.title:
                raise IntegrationRejected(
                    f"Confluence odrzuciła stronę: w przestrzeni {project_key} jest już strona „{item.title}”."
                )
        if item.parent_id:
            parent = next((r for r in records if r.external_id == item.parent_id), None)
            if parent is None:
                raise IntegrationRejected(
                    f"Confluence odrzuciła stronę: w przestrzeni {project_key} nie ma strony nadrzędnej "
                    f"{item.parent_id}."
                )
            ancestors = [*parent.data.get("ancestors", []), {"id": parent.external_id, "title": parent.data["title"]}]
        elif project_key == "KRED":
            ancestors = [{"id": "98301", "title": "Kredyt gotówkowy online — strona projektu"}]
        else:
            ancestors = []
        page_id = str(self._next_number())
        data = {
            "id": page_id,
            "type": "page",
            "title": item.title,
            "space": {"key": project_key, "name": self._spaces().get(project_key, project_key)},
            "version": {"number": 1, "by": {"displayName": item.author or "Analyst Workbench"}, "when": _now()},
            "ancestors": ancestors,
            "body": {"storage": {"value": item.body_html or ""}},
        }
        rec = MockExternalRecord(
            workspace_id=self.workspace_id,
            system=self.system,
            external_id=page_id,
            project_key=project_key,
            kind="page",
            data=data,
        )
        self.session.add(rec)
        self.session.flush()
        return self.to_item(rec, full=True)

    def update_item(self, project_key: str, external_id: str, item: OutboundItem) -> ExternalItem:
        self._call()
        rec = self._record(project_key, external_id)
        data = json.loads(json.dumps(rec.data))
        data["title"] = item.title
        data["body"]["storage"]["value"] = item.body_html or ""
        data["version"] = {
            "number": data["version"]["number"] + 1,
            "by": {"displayName": item.author or "Analyst Workbench"},
            "when": _now(),
            "message": item.comment,
        }
        self._save(rec, data)
        return self.to_item(rec, full=True)

    def simulate_remote_change(self, project_key: str, external_id: str) -> ExternalItem:
        """Ktoś edytuje stronę w Confluence: dopisuje akapit z uzupełnieniem."""
        self._call()
        rec = self._record(project_key, external_id)
        data = json.loads(json.dumps(rec.data))
        number = data["version"]["number"] + 1
        data["body"]["storage"]["value"] += (
            f"<p><em>Uzupełnienie (wersja {number}): Operacje proszą o dopisanie czasu obsługi decyzji manualnej "
            "— do uzgodnienia.</em></p>"
        )
        data["version"] = {"number": number, "by": {"displayName": "Tomasz Wrona"}, "when": _now()}
        self._save(rec, data)
        return self.to_item(rec, full=True)


# ---------------------------------------------------------------- Teams (nagrania i transkrypty)


class MockTeams(MockAdapter):
    system = IntegrationSystem.teams
    base_url = "https://teams.bank.example.com"
    can_write = False

    def fixtures(self):
        return [(m["id"], m.get("project", "KRED"), "meeting", m) for m in _fixture("teams.json")["meetings"]]

    def state(self) -> MockSystemState:
        """Teams jest tylko do odczytu: nagrania dodane do danych startowych później (np. warsztat HIPO, iteracja 18)
        dochodzą też do przestrzeni, w których symulację załadowano wcześniej."""
        state = super().state()
        known = set(
            self.session.scalars(
                select(MockExternalRecord.external_id).where(
                    MockExternalRecord.workspace_id == self.workspace_id, MockExternalRecord.system == self.system
                )
            )
        )
        missing = [f for f in self.fixtures() if f[0] not in known]
        for external_id, project_key, kind, data in missing:
            self.session.add(
                MockExternalRecord(
                    workspace_id=self.workspace_id, system=self.system, external_id=external_id,
                    project_key=project_key, kind=kind, data=data,
                )
            )  # fmt: skip
        if missing:
            self.session.flush()
        return state

    def _content(self, filename: str) -> str:
        path = (DATA_DIR / "teams" / filename).resolve()
        if (DATA_DIR / "teams").resolve() not in path.parents or not path.is_file():
            raise IntegrationNotFound("Teams: nie znaleziono pliku transkryptu.")
        return path.read_text(encoding="utf-8")

    def to_item(self, rec: MockExternalRecord, full: bool = False) -> ExternalItem:
        m = rec.data
        detail: dict[str, Any] = {}
        if full:
            content = self._content(m["file"])
            detail = {
                "format": detect_format(m["file"], content),
                "segments": [s.__dict__ for s in parse(m["file"], content)],
            }
        return ExternalItem(
            system=self.system,
            external_id=rec.external_id,
            kind="meeting",
            title=m["subject"],
            url=f"{self.base_url}/nagrania/{rec.external_id}",
            revision=rec.revision,
            updated_at=m["start"],
            fields={
                "start": m["start"],
                "duration_min": m["duration_min"],
                "organizer": m["organizer"],
                "participants": m["participants"],
                "file": m["file"],
            },
            detail=detail,
        )

    def create_item(self, project_key: str, item: OutboundItem) -> ExternalItem:
        raise IntegrationNotSupported("Teams w tej symulacji udostępnia tylko odczyt nagrań i transkryptów.")

    def update_item(self, project_key: str, external_id: str, item: OutboundItem) -> ExternalItem:
        raise IntegrationNotSupported("Teams w tej symulacji udostępnia tylko odczyt nagrań i transkryptów.")

    def file(self, project_key: str, external_id: str) -> tuple[str, str, bytes]:
        self._call()
        rec = self._record(project_key, external_id)
        filename = rec.data["file"]
        media = {"vtt": "text/vtt", "srt": "application/x-subrip"}.get(filename.rsplit(".", 1)[-1], "text/plain")
        return filename, f"{media}; charset=utf-8", self._content(filename).encode("utf-8")


MOCK_ADAPTERS: dict[IntegrationSystem, type[MockAdapter]] = {
    IntegrationSystem.jira: MockJira,
    IntegrationSystem.confluence: MockConfluence,
    IntegrationSystem.teams: MockTeams,
}
