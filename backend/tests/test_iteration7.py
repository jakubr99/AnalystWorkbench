"""Iteracja 7: zespoły przypisywane do projektów (ADR-18), wycofywanie projektów i procesów, usuwanie kroków."""

from tests.conftest import ensure_user

ANNA, JAN = "anna@bank.example.com", "jan@bank.example.com"


def _team(owner, name, leader):
    ensure_user(leader)
    return owner.post("/teams", 201, json={"name": name, "leader": {"email": leader}}).json()


def test_admin_sees_and_creates_teams(owner, as_user, workspace, project, team):
    """Administrator widzi wszystkie zespoły z projektami; członek tylko swoje; lider z katalogu użytkowników."""
    anna_id = as_user(ANNA).get("/me", 200).json()["user"]["id"]
    assert any(u["email"] == ANNA for u in owner.get("/users", 200).json())
    other = owner.post("/teams", 201, json={"name": "Zespół kart", "leader": {"user_id": anna_id}}).json()
    assert [(m["user"]["email"], m["role"]) for m in other["members"]] == [(ANNA, "owner")]
    owner.post("/teams", 409, json={"name": "Zespół kart", "leader": {"user_id": anna_id}})
    owner.post("/teams", 422, json={"name": "Bez lidera", "leader": {}})

    listed = {t["name"]: t for t in owner.get("/teams", 200).json()}
    assert set(listed) == {"Zespół kredytów", "Zespół kart"}
    assert [p["key"] for p in listed["Zespół kredytów"]["projects"]] == ["KRED"]
    assert listed["Zespół kredytów"]["projects"][0]["workspace_name"] == "Kredyty detaliczne"
    assert [t["name"] for t in as_user(ANNA).get("/teams", 200).json()] == ["Zespół kart"]
    assert as_user(ANNA).get("/teams", 200).json()[0]["role"] == "owner"
    as_user(ANNA).get(f"/teams/{team['id']}", 404)

    owner.patch(f"/teams/{other['id']}", 200, json={"name": "Zespół kart kredytowych"})
    as_user(ANNA).patch(f"/teams/{other['id']}", 403, json={"name": "X"})
    owner.delete(f"/teams/{team['id']}", 409)  # pracuje przy projekcie
    owner.delete(f"/teams/{other['id']}", 204)


def test_access_follows_project_teams(owner, as_user, workspace, project, team, add_member):
    """Dostęp do przestrzeni = członkowie zespołów jej projektów, z najwyższą rolą (ADR-18)."""
    ws = workspace["id"]
    add_member(ANNA, "viewer")
    cards = _team(owner, "Zespół kart", JAN)
    owner.put(f"/teams/{cards['id']}/members", 200, json={"email": ANNA, "role": "analyst"})
    assert as_user(ANNA).get(f"/workspaces/{ws}", 200).json()["role"] == "viewer"
    as_user(JAN).get(f"/workspaces/{ws}", 404)

    second = owner.post(
        f"/workspaces/{ws}/projects", 201, json={"key": "KART", "name": "Karty", "team_id": cards["id"]}
    ).json()
    assert second["team"]["name"] == "Zespół kart"
    roles = {m["user"]["email"]: m["role"] for m in owner.get(f"/workspaces/{ws}/members", 200).json()}
    assert roles == {"wlasciciel@bank.example.com": "owner", ANNA: "analyst", JAN: "owner"}

    # zmiana zespołu projektu zabiera dostęp osobom spoza pozostałych zespołów
    owner.patch(f"/projects/{second['id']}", 200, json={"team_id": None})
    as_user(JAN).get(f"/workspaces/{ws}", 404)
    assert as_user(ANNA).get(f"/workspaces/{ws}", 200).json()["role"] == "viewer"
    # Historia projektu bez zespołu nie jest widoczna dla osób spoza niego (ADR-32) — także dla lidera innego projektu.
    history = owner.get(f"/workspaces/{ws}/audit?action=project", 200).json()
    assert all("KART" not in h["summary"] for h in history)


def test_project_team_change_keeps_process_leads(owner, as_user, workspace, project, process, team):
    me = owner.get("/me", 200).json()["user"]["id"]
    owner.put(f"/processes/{process['id']}/lead", 200, json={"user_id": me})
    cards = _team(owner, "Zespół kart", JAN)
    r = owner.patch(f"/projects/{project['id']}", 409, json={"team_id": cards["id"]})
    assert "Wniosek kredytowy online" in r.json()["detail"]
    owner.put(f"/processes/{process['id']}/lead", 200, json={"user_id": None})
    owner.patch(f"/projects/{project['id']}", 200, json={"team_id": cards["id"]})
    owner.put(f"/processes/{process['id']}/lead", 409, json={"user_id": me})  # już nie w zespole projektu


def test_team_change_promotes_process_lead(owner, as_user, workspace, project, process, team, add_member):
    """Lider procesu, który w nowym zespole jest kontrybutorem, dostaje w nim rolę analityka (ADR-28)."""
    anna_id = add_member(ANNA, "owner").json()["user"]["id"]
    owner.put(f"/processes/{process['id']}/lead", 200, json={"user_id": anna_id})
    cards = _team(owner, "Zespół kart", JAN)
    owner.put(f"/teams/{cards['id']}/members", 200, json={"user_id": anna_id, "role": "contributor"})
    me = owner.get("/me", 200).json()["user"]["id"]
    owner.put(f"/processes/{process['id']}/lead", 200, json={"user_id": me})
    owner.put(f"/processes/{process['id']}/lead", 200, json={"user_id": anna_id})
    r = owner.patch(f"/projects/{project['id']}", 200, json={"team_id": cards["id"]})
    assert r.json()["team"]["name"] == "Zespół kart"
    roles = {m["user"]["email"]: m["role"] for m in owner.get(f"/teams/{cards['id']}", 200).json()["members"]}
    assert roles[ANNA] == "analyst"
    last = as_user(ANNA).get(f"/workspaces/{workspace['id']}/audit?action=project", 200).json()[0]
    assert "kontrybutor → analityk" in last["summary"]


def test_user_directory_for_admin_and_leads(owner, as_user, project, add_member):
    add_member(ANNA, "analyst")
    as_user(ANNA).get("/users", 403)
    as_user("obcy@bank.example.com").get("/users", 403)
    add_member(JAN, "owner")
    assert as_user(JAN).get("/users", 200).json()


def test_archive_process_and_project(owner, as_user, workspace, project, process, add_member):
    add_member(ANNA, "analyst")
    anna = as_user(ANNA)
    r = owner.patch(f"/projects/{project['id']}", 409, json={"archived": True})
    assert "bez aktywnych procesów" in r.json()["detail"]
    anna.patch(f"/processes/{process['id']}", 403, json={"archived": True})
    out = owner.patch(f"/processes/{process['id']}", 200, json={"archived": True}).json()
    assert out["archived"] is True
    assert anna.get(f"/projects/{project['id']}/processes", 200).json() == []
    assert len(anna.get(f"/projects/{project['id']}/processes?include_archived=true", 200).json()) == 1

    owner.patch(f"/projects/{project['id']}", 200, json={"archived": True})
    owner.patch(f"/processes/{process['id']}", 409, json={"archived": False})  # najpierw projekt
    owner.patch(f"/projects/{project['id']}", 200, json={"archived": False})
    owner.patch(f"/processes/{process['id']}", 200, json={"archived": False})
    summaries = [e["summary"] for e in owner.get(f"/workspaces/{workspace['id']}/audit", 200).json()][:4]
    assert summaries == [
        "Proces „Wniosek kredytowy online”: przywrócony",
        "Projekt KRED: przywrócony",
        "Projekt KRED: wycofany",
        "Proces „Wniosek kredytowy online”: wycofany",
    ]
    # w drzewie administratora wycofane są widoczne z oznaczeniem
    tree = owner.get("/admin/workspaces", 200).json()[0]
    assert tree["projects"][0]["processes"][0]["archived"] is False


def test_process_lead_deletes_steps(owner, as_user, workspace, project, process, team, add_member, make_artifact):
    add_member(ANNA, "analyst")
    anna_id = as_user(ANNA).get("/me", 200).json()["user"]["id"]
    owner.put(f"/processes/{process['id']}/lead", 200, json={"user_id": anna_id})
    anna = as_user(ANNA)
    s1, s2, s3 = process["steps"]
    make_artifact("A-01", step_id=s1["id"])

    r = anna.delete(f"/steps/{s1['id']}", 409)
    assert "S1" in r.json()["detail"] and "(1)" in r.json()["detail"]
    anna.delete(f"/steps/{s2['id']}", 204)
    steps = anna.get(f"/processes/{process['id']}", 200).json()["steps"]
    assert [(s["code"], s["position"]) for s in steps] == [("S1", 0), ("S3", 1)]

    add_member(JAN, "analyst")
    as_user(JAN).delete(f"/steps/{s3['id']}", 403)
    as_user("obcy@bank.example.com").delete(f"/steps/{s3['id']}", 404)
    owner.delete(f"/steps/{s3['id']}", 204)  # administrator
    last = owner.get(f"/workspaces/{workspace['id']}/audit?action=process.step", 200).json()
    assert [e["summary"] for e in last] == [
        "Usunięto krok S3 „Scoring” z procesu „Wniosek kredytowy online”",
        "Usunięto krok S2 „Zgody” z procesu „Wniosek kredytowy online”",
    ]


def test_dev_users_marks_people_without_access(client, owner, workspace, project, add_member):
    """Przełącznik użytkownika (tryb dev) pokazuje, kto nie ma dostępu do żadnej przestrzeni."""
    add_member(ANNA, "analyst")
    team_id = owner.get("/teams", 200).json()[0]["id"]
    anna_id = next(
        m["user"]["id"] for m in owner.get(f"/teams/{team_id}", 200).json()["members"] if "anna" in m["user"]["email"]
    )
    owner.delete(f"/teams/{team_id}/members/{anna_id}", 204)
    users = {u["email"]: u for u in client.get("/api/v1/auth/dev-users").json()}
    assert users[ANNA]["has_access"] is False
    assert users["wlasciciel@bank.example.com"]["has_access"] is True
