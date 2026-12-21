"""Iteracja 6: hierarchia przestrzeń → projekt → proces, lider procesu, wycofywanie przestrzeni (ADR-17)."""

import pytest

from tests.conftest import ensure_user

LEAD = "lider.procesu@bank.example.com"


@pytest.fixture
def structure(owner):
    """Przestrzeń, projekt bez zespołu i proces z dwoma krokami."""
    ws = owner.post("/workspaces", 201, json={"name": "Karty", "slug": "karty"}).json()
    project = owner.post(f"/workspaces/{ws['id']}/projects", 201, json={"key": "KART", "name": "Karty"}).json()
    process = owner.post(
        f"/projects/{project['id']}/processes", 201,
        json={"name": "Wniosek o kartę", "steps": [{"code": "S1", "name": "Dane"}, {"code": "S2", "name": "Limit"}]},
    ).json()  # fmt: skip
    return ws, project, process


@pytest.fixture
def lead_team(owner, structure):
    """Zespół z liderem LEAD przypisany do projektu (ADR-18) i LEAD jako lider procesu."""
    _, project, process = structure
    ensure_user(LEAD, "Ewa Lider")
    ensure_user("anna@bank.example.com")
    ensure_user("jan@bank.example.com")
    team = owner.post(
        "/teams", 201, json={"name": "Zespół kart", "leader": {"email": LEAD, "display_name": "Ewa Lider"}}
    )
    team = team.json()
    owner.patch(f"/projects/{project['id']}", 200, json={"team_id": team["id"]})
    lead_id = team["members"][0]["user"]["id"]
    out = owner.put(f"/processes/{process['id']}/lead", 200, json={"user_id": lead_id}).json()
    assert out["lead"]["display_name"] == "Ewa Lider"
    return team


def test_workspace_without_leader_has_no_team(owner, structure):
    ws, _, process = structure
    assert ws["role"] is None  # administrator nie staje się już automatycznie liderem
    assert owner.get(f"/workspaces/{ws['id']}/members", 200).json() == []
    assert process["lead"] is None
    karty = next(w for w in owner.get("/admin/workspaces", 200).json() if w["slug"] == "karty")
    assert karty["owners"] == [] and karty["member_count"] == 0 and karty["archived"] is False


def test_process_lead_edits_steps(owner, as_user, structure, lead_team):
    ws, project, process = structure
    pid = process["id"]

    members = owner.get(f"/workspaces/{ws['id']}/members", 200).json()
    assert [(m["user"]["email"], m["role"]) for m in members] == [(LEAD, "owner")]
    lead = as_user(LEAD)
    assert [(w["slug"], w["role"]) for w in lead.get("/me", 200).json()["workspaces"]] == [("karty", "owner")]

    # lider procesu zmienia kroki swojego procesu, ale nie nazwę procesu ani projekt
    step = lead.post(f"/processes/{pid}/steps", 201, json={"code": "S3", "name": "Wydanie karty"}).json()
    lead.patch(f"/steps/{step['id']}", 200, json={"position": 0})
    assert [s["code"] for s in lead.get(f"/processes/{pid}", 200).json()["steps"]] == ["S3", "S1", "S2"]
    lead.patch(f"/processes/{pid}", 403, json={"name": "X"})
    lead.patch(f"/projects/{project['id']}", 403, json={"name": "X"})

    # inny proces w tej samej przestrzeni — kroków nie zmienia
    other = owner.post(f"/projects/{project['id']}/processes", 201, json={"name": "Zastrzeżenie karty"}).json()
    lead.post(f"/processes/{other['id']}/steps", 403, json={"code": "S1", "name": "X"})

    # analityk z zespołu nie zmienia kroków; obcy nie widzi procesu
    lead.put(f"/teams/{lead_team['id']}/members", 200, json={"email": "anna@bank.example.com", "role": "analyst"})
    as_user("anna@bank.example.com").post(f"/processes/{pid}/steps", 403, json={"code": "S9", "name": "X"})
    as_user("obcy@bank.example.com").post(f"/processes/{pid}/steps", 404, json={"code": "S9", "name": "X"})

    actions = [e["action"] for e in lead.get(f"/workspaces/{ws['id']}/audit?action=process", 200).json()]
    assert "process.lead_set" in actions


def test_lead_assignment_rules(owner, as_user, structure, lead_team):
    ws, _, process = structure
    pid, wid, tid = process["id"], ws["id"], lead_team["id"]
    lead = as_user(LEAD)

    # ADR-28: lider procesu NIE dostaje roli lidera zespołu — kontrybutor awansuje tylko na analityka
    anna = lead.put(f"/teams/{tid}/members", 200, json={"email": "anna@bank.example.com", "role": "contributor"}).json()
    anna_id = anna["user"]["id"]
    lead.put(f"/processes/{pid}/lead", 200, json={"user_id": anna_id})
    last = lead.get(f"/workspaces/{wid}/audit?action=process", 200).json()[0]
    assert "kontrybutor → analityk" in last["summary"] and last["data"]["lead_id"][0] is not None
    roles = {m["user"]["email"]: m["role"] for m in owner.get(f"/workspaces/{wid}/members", 200).json()}
    assert roles == {LEAD: "owner", "anna@bank.example.com": "analyst"}

    # lidera procesu nie da się usunąć z zespołu ani zdegradować poniżej analityka — najpierw zmiana lidera procesu
    r = lead.delete(f"/teams/{tid}/members/{anna_id}", 409)
    assert "Wniosek o kartę" in r.json()["detail"]
    lead.put(f"/teams/{tid}/members", 409, json={"user_id": anna_id, "role": "contributor"})
    lead.put(f"/teams/{tid}/members", 200, json={"user_id": anna_id, "role": "owner"})
    lead.put(f"/teams/{tid}/members", 200, json={"user_id": anna_id, "role": "analyst"})

    # lider procesu tylko z zespołu projektu; zwykły analityk nie wskazuje liderów; proces bez lidera
    stranger = as_user("obcy@bank.example.com").get("/me", 200).json()["user"]["id"]
    r = owner.put(f"/processes/{pid}/lead", 409, json={"user_id": stranger})
    assert "nie należy do zespołu" in r.json()["detail"]
    jan = lead.put(f"/teams/{tid}/members", 200, json={"email": "jan@bank.example.com", "role": "analyst"}).json()
    as_user("jan@bank.example.com").put(f"/processes/{pid}/lead", 403, json={"user_id": jan["user"]["id"]})
    assert owner.put(f"/processes/{pid}/lead", 200, json={"user_id": None}).json()["lead"] is None
    lead.put(f"/teams/{tid}/members", 200, json={"user_id": anna_id, "role": "analyst"})


def test_archive_workspace(owner, as_user, structure, lead_team):
    ws, project, process = structure
    wid = ws["id"]
    assert [w["slug"] for w in as_user(LEAD).get("/me", 200).json()["workspaces"]] == ["karty"]
    r = owner.patch(f"/workspaces/{wid}", 409, json={"archived": True})
    assert "bez aktywnych projektów" in r.json()["detail"]
    owner.patch(f"/processes/{process['id']}", 200, json={"archived": True})
    owner.patch(f"/projects/{project['id']}", 200, json={"archived": True})
    renamed = owner.patch(f"/workspaces/{wid}", 200, json={"name": "Karty (stare)", "archived": True}).json()
    assert renamed["name"] == "Karty (stare)"

    assert all(w["id"] != wid for w in owner.get("/admin/workspaces", 200).json())
    archived = [w for w in owner.get("/admin/workspaces?include_archived=true", 200).json() if w["id"] == wid]
    assert archived[0]["archived"] is True

    owner.post(f"/workspaces/{wid}/projects", 409, json={"key": "NOWY", "name": "Nowy"})  # wycofana: bez zmian
    assert as_user(LEAD).get("/me", 200).json()["workspaces"] == []  # wycofana znika z menu członków
    owner.patch(f"/workspaces/{wid}", 200, json={"archived": None})  # jawny null — pomijany, nie błąd
    owner.patch(f"/workspaces/{wid}", 200, json={"archived": False})
    events = as_user(LEAD).get(f"/workspaces/{wid}/audit?action=workspace", 200).json()
    assert events[0]["summary"].endswith("przywrócona") and events[0]["data"]["archived"] == [True, False]
    as_user(LEAD).patch(f"/workspaces/{wid}", 403, json={"archived": True})
    history = owner.get("/admin/workspaces", 200).json()
    assert any(w["id"] == wid for w in history)


def test_seed_process_has_lead(client):
    from app.db import SessionLocal
    from app.seed.kredyt import seed

    with SessionLocal.begin() as session:
        seed(session)
    me = client.get("/api/v1/me", headers={"X-User-Email": "lider@bank.example.com"}).json()
    ws = me["workspaces"][0]["id"]
    projects = client.get(
        f"/api/v1/workspaces/{ws}/projects", headers={"X-User-Email": "lider@bank.example.com"}
    ).json()
    processes = client.get(
        f"/api/v1/projects/{projects[0]['id']}/processes", headers={"X-User-Email": "lider@bank.example.com"}
    ).json()
    assert processes[0]["lead"]["display_name"] == "Lider zespołu analityków"
