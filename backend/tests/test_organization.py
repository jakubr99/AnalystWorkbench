"""Przestrzenie, role i uprawnienia."""


def test_health(client):
    assert client.get("/health").json() == {"status": "ok", "database": "ok"}


def test_creator_becomes_owner(owner, workspace):
    me = owner.get("/me", 200).json()
    assert me["user"]["email"] == "wlasciciel@bank.example.com"
    assert [(w["slug"], w["role"]) for w in me["workspaces"]] == [("kredyty", "owner")]


def test_duplicate_slug_rejected(owner, workspace):
    owner.post("/workspaces", 409, json={"name": "Inna", "slug": "kredyty"})


def test_non_member_gets_404_not_403(as_user, workspace):
    """Osoba spoza przestrzeni nie dowiaduje się nawet, że przestrzeń istnieje."""
    as_user("obcy@bank.example.com").get(f"/workspaces/{workspace['id']}", 404)


def test_roles_limit_writes(owner, as_user, workspace, project):
    ws = workspace["id"]
    owner.put(f"/workspaces/{ws}/members", 200, json={"email": "po@bank.example.com", "role": "contributor"})
    owner.put(f"/workspaces/{ws}/members", 200, json={"email": "analityk@bank.example.com", "role": "analyst"})
    po, analyst = as_user("po@bank.example.com"), as_user("analityk@bank.example.com")

    po.get(f"/projects/{project['id']}", 200)
    po.post(f"/projects/{project['id']}/artifacts", 403, json={"type": "story", "key": "A-01", "title": "x"})
    analyst.post(f"/projects/{project['id']}/artifacts", 201, json={"type": "story", "key": "A-01", "title": "x"})
    analyst.put(f"/workspaces/{ws}/members", 403, json={"email": "x@bank.example.com", "role": "viewer"})


def test_last_owner_cannot_be_demoted(owner, workspace):
    owner.put(
        f"/workspaces/{workspace['id']}/members", 409, json={"email": "wlasciciel@bank.example.com", "role": "analyst"}
    )


def test_process_steps_ordering(owner, process):
    assert [s["code"] for s in process["steps"]] == ["S1", "S2", "S3"]
    owner.post(f"/processes/{process['id']}/steps", 201, json={"code": "S1b", "name": "Oświadczenia", "position": 1})
    steps = owner.get(f"/processes/{process['id']}", 200).json()["steps"]
    assert [s["code"] for s in steps] == ["S1", "S1b", "S2", "S3"]
    owner.patch(f"/steps/{steps[3]['id']}", 200, json={"position": 0})
    steps = owner.get(f"/processes/{process['id']}", 200).json()["steps"]
    assert [s["code"] for s in steps] == ["S3", "S1", "S1b", "S2"]
    assert [s["position"] for s in steps] == [0, 1, 2, 3]
