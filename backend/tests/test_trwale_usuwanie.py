"""Trwałe usuwanie przestrzeni, projektów i procesów przez administratora (ADR-35)."""

import uuid

import pytest
from sqlalchemy import select, text

from app.db import SessionLocal, engine
from app.models import (
    AiOperation,
    AiOperationKind,
    AiOperationStatus,
    Artifact,
    AuditEvent,
    ExternalLink,
    IntegrationOutbox,
    IntegrationSystem,
    LinkDirection,
    Project,
    Proposal,
    Workspace,
)
from app.seed.kredyt import SLUG, seed

ADMIN = "admin@bank.example.com"
LEAD = "lider@bank.example.com"
ANALYST = "analityk.a@bank.example.com"
HIPO_LEAD = "mateusz.nowak@bank.example.com"


@pytest.fixture
def demo(client, as_user):
    """Dane przykładowe: KRED i HIPO w jednej przestrzeni, z różnymi zespołami."""
    with SessionLocal.begin() as s:
        seed(s, ai_demo=True)
    admin = as_user(ADMIN)
    ws = admin.get("/admin/workspaces", 200).json()[0]
    projects = {p["key"]: p for p in ws["projects"]}
    return admin, ws, projects


def _scalar(sql: str, **params):
    with engine.begin() as c:
        return c.execute(text(sql), params).scalar()


def _delete(api, path: str, name: str, expected=204):
    return api.delete(path, expected, params={"confirm": name})


def _restart():
    with SessionLocal.begin() as s:
        seed(s, ai_demo=True)


def test_delete_project_keeps_shared_and_other_project(demo, as_user):
    admin, ws, projects = demo
    kred, hipo = projects["KRED"], projects["HIPO"]
    shared = _scalar("SELECT count(*) FROM artifacts WHERE project_id IS NULL")
    hipo_count = _scalar("SELECT count(*) FROM artifacts WHERE project_id = :p", p=hipo["id"])
    assert shared and hipo_count

    preview = admin.get(f"/admin/projects/{kred['id']}/deletion", 200).json()
    assert preview["name"] == kred["name"] and preview["blocked"] is None
    counts = preview["counts"]
    assert counts["stories"] == _scalar(
        "SELECT count(*) FROM artifacts WHERE project_id = :p AND type = 'story'", p=kred["id"]
    )
    for key in ("library", "questions", "sources", "sprints", "processes", "external_links", "pending_proposals"):
        assert counts[key] > 0, key

    _delete(admin, f"/projects/{kred['id']}", kred["name"])
    admin.get(f"/projects/{kred['id']}/processes", 404)
    assert _scalar("SELECT count(*) FROM artifacts WHERE project_id IS NULL") == shared
    assert _scalar("SELECT count(*) FROM artifacts WHERE project_id = :p", p=hipo["id"]) == hipo_count
    # Zespół KRED traci dostęp do przestrzeni, zespół HIPO zostaje.
    assert as_user(LEAD).get("/me", 200).json()["workspaces"] == []
    assert len(as_user(HIPO_LEAD).get("/me", 200).json()["workspaces"]) == 1

    entry = admin.get("/admin/deletions", 200).json()[0]
    assert entry["actor_name"] == "Administrator systemu"
    assert "Trwale usunięto projekt KRED" in entry["summary"]
    assert f"storki: {counts['stories']}" in entry["summary"]


def test_history_does_not_leak_deleted_project(demo, as_user):
    """Po usunięciu KRED osoba z HIPO nadal nie widzi w historii wpisów o jego treści (ADR-32)."""
    admin, ws, projects = demo
    url = f"/workspaces/{ws['id']}/audit?limit=200"
    hipo = as_user(HIPO_LEAD)
    before = {e["id"] for e in hipo.get(url, 200).json()}
    story = _scalar("SELECT id FROM artifacts WHERE key = 'A-01'")
    assert as_user(LEAD).get(f"{url}&entity_id={story}", 200).json()
    _delete(admin, f"/projects/{projects['KRED']['id']}", projects["KRED"]["name"])
    after = {e["id"] for e in hipo.get(url, 200).json()}
    assert before and after == before
    assert hipo.get(f"{url}&entity_id={story}", 200).json() == []


def test_history_after_process_deletion(demo, as_user):
    """Zespół projektu widzi ślad usunięcia procesu i dawne wpisy, osoba spoza projektu — nie."""
    admin, ws, projects = demo
    process = projects["KRED"]["processes"][0]
    url = f"/workspaces/{ws['id']}/audit?limit=200"
    hipo = as_user(HIPO_LEAD)
    before = {e["id"] for e in hipo.get(url, 200).json()}
    _delete(admin, f"/processes/{process['id']}", process["name"])
    assert {e["id"] for e in hipo.get(url, 200).json()} == before
    seen = as_user(LEAD).get(url, 200).json()
    assert seen[0]["action"] == "process.deleted" and "A-01" in seen[0]["data"]["keys"]


def test_delete_process_removes_stories_keeps_library_and_sources(demo):
    admin, ws, projects = demo
    kred = projects["KRED"]
    process = kred["processes"][0]
    library = _scalar("SELECT count(*) FROM artifacts WHERE project_id = :p AND type <> 'story'", p=kred["id"])
    sources = _scalar("SELECT count(*) FROM sources WHERE project_id = :p", p=kred["id"])
    counts = admin.get(f"/admin/processes/{process['id']}/deletion", 200).json()["counts"]
    assert counts["stories"] > 0 and counts["library"] == 0 and counts["sources"] == 0

    _delete(admin, f"/processes/{process['id']}", process["name"])
    left = "SELECT count(*) FROM artifacts WHERE project_id = :p AND type "
    assert _scalar(left + "= 'story'", p=kred["id"]) == 0
    assert _scalar(left + "<> 'story'", p=kred["id"]) == library
    assert _scalar("SELECT count(*) FROM sources WHERE project_id = :p", p=kred["id"]) == sources
    assert _scalar("SELECT count(*) FROM process_steps WHERE process_id = :p", p=process["id"]) == 0


def test_delete_workspace_keeps_audit(demo):
    admin, ws, _ = demo
    events = _scalar("SELECT count(*) FROM audit_events WHERE workspace_id = :w", w=ws["id"])
    _delete(admin, f"/workspaces/{ws['id']}", ws["name"])
    assert admin.get("/admin/workspaces?include_archived=true", 200).json() == []
    assert _scalar("SELECT count(*) FROM artifacts") == 0
    # Wpisy bez zmian (razem z identyfikatorem przestrzeni) i jeden nowy o usunięciu.
    assert _scalar("SELECT count(*) FROM audit_events WHERE workspace_id = :w", w=ws["id"]) == events + 1


def test_restart_does_not_restore_deleted(demo):
    """AWB_SEED_ON_START=true (Render): restart nie przywraca tego, co usunął administrator."""
    admin, ws, projects = demo
    process = projects["KRED"]["processes"][0]
    _delete(admin, f"/projects/{projects['HIPO']['id']}", projects["HIPO"]["name"])
    _delete(admin, f"/processes/{process['id']}", process["name"])
    snapshot = (
        "SELECT (SELECT count(*) FROM artifacts), (SELECT count(*) FROM proposals), (SELECT count(*) FROM projects)"
    )
    with engine.begin() as c:
        before = tuple(c.execute(text(snapshot)).one())
    _restart()
    with engine.begin() as c:
        assert tuple(c.execute(text(snapshot)).one()) == before

    _delete(admin, f"/projects/{projects['KRED']['id']}", projects["KRED"]["name"])
    _restart()
    with SessionLocal() as s:
        assert s.scalar(select(Project.id)) is None

    _delete(admin, f"/workspaces/{ws['id']}", ws["name"])
    _restart()
    with SessionLocal() as s:
        assert s.scalar(select(Workspace.id)) is None
    # Świadome przywrócenie danych przykładowych poleceniem.
    with SessionLocal.begin() as s:
        assert seed(s, ai_demo=False, restore=True).slug == SLUG
        assert {p.key for p in s.scalars(select(Project))} == {"KRED", "HIPO"}


def test_only_admin_with_confirmed_name(demo, as_user):
    admin, ws, projects = demo
    hipo = projects["HIPO"]
    path = f"/projects/{hipo['id']}"
    _delete(as_user(HIPO_LEAD), path, hipo["name"], 403)
    _delete(as_user("obcy@bank.example.com"), path, hipo["name"], 404)
    as_user(HIPO_LEAD).get(f"/admin{path}/deletion", 403)
    as_user(HIPO_LEAD).get("/admin/deletions", 403)
    as_user(LEAD).delete(f"/workspaces/{ws['id']}", 403, params={"confirm": ws["name"]})
    _delete(admin, path, "hipo", 422)
    admin.delete(path, 422)
    _delete(admin, f"/projects/{uuid.uuid4()}", "x", 404)
    assert _scalar("SELECT count(*) FROM projects WHERE id = :p", p=hipo["id"]) == 1


def _operation(project: dict, ws: dict, status: AiOperationStatus) -> uuid.UUID:
    with SessionLocal.begin() as s:
        op = AiOperation(
            workspace_id=ws["id"], project_id=project["id"], kind=AiOperationKind.story_quality,
            status=status, skill="ba-story-quality",
        )  # fmt: skip
        s.add(op)
        s.flush()
        return op.id


def test_running_ai_operation_blocks(demo):
    admin, ws, projects = demo
    hipo = projects["HIPO"]
    op_id = _operation(hipo, ws, AiOperationStatus.running)
    assert "operacja AI" in admin.get(f"/admin/projects/{hipo['id']}/deletion", 200).json()["blocked"]
    _delete(admin, f"/projects/{hipo['id']}", hipo["name"], 409)
    _delete(admin, f"/workspaces/{ws['id']}", ws["name"], 409)
    # Zakończona nie blokuje, a czekająca w kolejce znika razem z projektem.
    with SessionLocal.begin() as s:
        s.get(AiOperation, op_id).status = AiOperationStatus.failed
    _operation(hipo, ws, AiOperationStatus.queued)
    _delete(admin, f"/projects/{hipo['id']}", hipo["name"])
    assert _scalar("SELECT count(*) FROM ai_operations WHERE project_id = :p", p=hipo["id"]) == 0


def test_sending_to_jira_blocks(demo):
    admin, ws, projects = demo
    hipo = projects["HIPO"]
    with SessionLocal.begin() as s:
        job = IntegrationOutbox(
            workspace_id=ws["id"], project_id=hipo["id"], system=IntegrationSystem.jira, action="push_story",
            subject_key="artifact:x:jira", subject_label="H-01",
        )  # fmt: skip
        s.add(job)
        s.flush()
        job_id = job.id
    with SessionLocal.begin() as worker:  # wątek roboczy trzyma blokadę wiersza przez czas wysyłki
        worker.scalar(select(IntegrationOutbox.id).where(IntegrationOutbox.id == job_id).with_for_update())
        assert "wysyłka" in admin.get(f"/admin/projects/{hipo['id']}/deletion", 200).json()["blocked"]
        _delete(admin, f"/projects/{hipo['id']}", hipo["name"], 409)
    preview = admin.get(f"/admin/projects/{hipo['id']}/deletion", 200).json()
    assert preview["blocked"] is None and preview["counts"]["unsent_jobs"] == 1
    _delete(admin, f"/projects/{hipo['id']}", hipo["name"])


def test_orphan_images_removed(demo, as_user):
    """Grafika użyta tylko w usuwanym projekcie znika; użyta także gdzie indziej — zostaje."""
    admin, ws, projects = demo
    analyst = as_user(ANALYST)
    png = b"\x89PNG\r\n\x1a\n" + b"0" * 32
    urls = [
        analyst.post(f"/workspaces/{ws['id']}/files", 201, files={"file": (f"{n}.png", png, "image/png")}).json()["url"]
        for n in ("a", "b")
    ]
    with SessionLocal() as s:
        story = s.scalar(select(Artifact.id).where(Artifact.key == "A-01"))
        term = s.scalar(select(Artifact.id).where(Artifact.project_id.is_(None)))
    body = "".join(f'<p><img src="{u}"></p>' for u in urls)
    analyst.patch(f"/artifacts/{story}", 200, json={"body": body})
    analyst.patch(f"/artifacts/{term}", 200, json={"body": f'<p><img src="{urls[1]}"></p>'})
    _delete(admin, f"/projects/{projects['KRED']['id']}", projects["KRED"]["name"])
    with engine.begin() as c:
        assert c.execute(text("SELECT filename FROM files")).scalars().all() == ["b.png"]


def test_process_deletion_clears_waiting_jobs_and_suggestions(demo):
    """Wysyłki dotyczące znikającego procesu i podpowiedzi jego kroków nie zostają w projekcie."""
    admin, ws, projects = demo
    kred = projects["KRED"]
    process = kred["processes"][0]
    base = {"workspace_id": ws["id"], "project_id": kred["id"], "system": IntegrationSystem.confluence}
    with SessionLocal.begin() as s:
        stories = [str(i) for i in s.scalars(select(Artifact.id).where(Artifact.key.in_(["A-01", "A-02"])))]
        rule = str(s.scalar(select(Artifact.id).where(Artifact.key == "R-01")))
        link = ExternalLink(
            **base, external_id="p-1", external_kind="page", subject_type="process_spec", process_id=process["id"],
            direction=LinkDirection.outbound, synced_hash="x",
        )  # fmt: skip
        s.add(link)
        s.flush()
        s.add(IntegrationOutbox(**base, action="push_link", subject_key="link", subject_label="x", link_id=link.id))
        for key, ids in (("gone", stories), ("stays", [*stories, rule])):
            payload = {"collection": {"kind": "stories", "artifact_ids": ids, "title": ""}}
            s.add(IntegrationOutbox(**base, action="publish", subject_key=key, subject_label="x", payload=payload))
        proposal = s.scalar(select(Proposal).where(Proposal.project_id == kred["id"], Proposal.step_id.is_(None)))
        proposal.payload = {**proposal.payload, "step_suggestion": {"step_id": process["steps"][0]["id"]}}
        proposal.target_artifact_id = None
        proposal_id = proposal.id
    assert admin.get(f"/admin/processes/{process['id']}/deletion", 200).json()["counts"]["unsent_jobs"] == 2
    _delete(admin, f"/processes/{process['id']}", process["name"])
    with SessionLocal() as s:
        assert s.scalars(select(IntegrationOutbox.subject_key)).all() == ["stays"]
        assert "step_suggestion" not in s.get(Proposal, proposal_id).payload


def test_concurrent_write_gets_readable_conflict(client):
    """Zapis do właśnie usuniętego elementu kończy się komunikatem po polsku, nie błędem 500."""
    from sqlalchemy.exc import IntegrityError

    from app.main import app

    class Gone(Exception):
        sqlstate = "23503"

    @app.get("/test-usuniety")
    def _gone():
        raise IntegrityError("INSERT", {}, Gone())

    route = app.router.routes.pop()
    app.router.routes.insert(0, route)  # przed trasą serwującą interfejs
    try:
        response = client.get("/test-usuniety")
    finally:
        app.router.routes.remove(route)
    assert response.status_code == 409 and "usunięty" in response.json()["detail"]


def test_audit_entry_has_counts(demo):
    admin, ws, projects = demo
    _delete(admin, f"/projects/{projects['HIPO']['id']}", projects["HIPO"]["name"])
    with SessionLocal() as s:
        event = s.scalar(select(AuditEvent).where(AuditEvent.action == "project.deleted"))
        assert event.entity_id == projects["HIPO"]["id"] and event.data["key"] == "HIPO"
        assert "H-01" in event.data["keys"] and event.data["counts"]["stories"] > 0
