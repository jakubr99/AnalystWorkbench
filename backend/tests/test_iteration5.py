"""Iteracja 5: administrator systemu (struktura), lider zespołu (zespół), brakujące powiązania, odrzucanie sugestii."""

import pytest

LEAD = "lider@bank.example.com"


@pytest.fixture
def admin(owner):
    """W testach „właściciel” jest administratorem systemu (AWB_ADMIN_EMAILS w conftest)."""
    assert owner.get("/me", 200).json()["user"]["is_admin"] is True
    return owner


@pytest.fixture
def led_workspace(admin):
    """Przestrzeń założona przez administratora z innym liderem zespołu."""
    return admin.post(
        "/workspaces", 201, json={"name": "Karty", "slug": "karty", "owner_email": LEAD, "owner_name": "Lider kart"}
    ).json()


def test_admin_creates_workspace_with_leader(admin, as_user, led_workspace):
    assert led_workspace["role"] is None  # administrator nie należy do zespołu
    lead = as_user(LEAD)
    me = lead.get("/me", 200).json()
    assert me["user"]["is_admin"] is False
    assert [(w["slug"], w["role"]) for w in me["workspaces"]] == [("karty", "owner")]

    structure = admin.get("/admin/workspaces", 200).json()
    karty = next(w for w in structure if w["slug"] == "karty")
    assert [o["display_name"] for o in karty["owners"]] == ["Lider kart"] and karty["member_count"] == 1

    lead.post("/workspaces", 403, json={"name": "X", "slug": "xx"})  # tylko administrator
    lead.get("/admin/workspaces", 403)


def test_structure_only_by_admin(admin, as_user, led_workspace):
    lead = as_user(LEAD)
    ws = led_workspace["id"]
    lead.post(f"/workspaces/{ws}/projects", 403, json={"key": "KART", "name": "Karty kredytowe"})
    as_user("obcy@bank.example.com").post(f"/workspaces/{ws}/projects", 404, json={"key": "KART", "name": "K"})

    project = admin.post(f"/workspaces/{ws}/projects", 201, json={"key": "KART", "name": "Karty kredytowe"}).json()
    process = admin.post(
        f"/projects/{project['id']}/processes", 201,
        json={"name": "Wniosek o kartę", "steps": [{"code": "S1", "name": "Dane"}, {"code": "S2", "name": "Limit"}]},
    ).json()  # fmt: skip
    admin.post(f"/processes/{process['id']}/steps", 201, json={"code": "S3", "name": "Wydanie karty"})
    renamed = admin.patch(f"/processes/{process['id']}", 200, json={"name": "Wniosek o kartę kredytową"}).json()
    assert renamed["name"] == "Wniosek o kartę kredytową"
    step = renamed["steps"][0]
    admin.patch(f"/steps/{step['id']}", 200, json={"position": 2})
    assert [s["code"] for s in lead.get(f"/processes/{process['id']}", 200).json()["steps"]] == ["S2", "S3", "S1"]

    lead.post(f"/processes/{process['id']}/steps", 403, json={"code": "S9", "name": "X"})
    lead.patch(f"/processes/{process['id']}", 403, json={"name": "X"})
    lead.patch(f"/projects/{project['id']}", 403, json={"name": "X"})
    # lider widzi strukturę i pracuje w niej (storki), choć jej nie zmienia
    assert [p["key"] for p in lead.get(f"/workspaces/{ws}/projects", 200).json()] == ["KART"]


def test_leader_configures_team(admin, as_user, led_workspace):
    lead = as_user(LEAD)
    ws = led_workspace["id"]
    m = lead.put(f"/workspaces/{ws}/members", 200, json={"email": "anna@bank.example.com", "role": "analyst"}).json()
    lead.put(f"/workspaces/{ws}/members", 200, json={"email": "po@bank.example.com", "role": "contributor"})
    lead.put(f"/workspaces/{ws}/members", 200, json={"email": "anna@bank.example.com", "role": "owner"})
    roles = {x["user"]["email"]: x["role"] for x in lead.get(f"/workspaces/{ws}/members", 200).json()}
    assert roles == {LEAD: "owner", "anna@bank.example.com": "owner", "po@bank.example.com": "contributor"}

    analyst = as_user("po@bank.example.com")
    analyst.put(f"/workspaces/{ws}/members", 403, json={"email": "x@bank.example.com", "role": "viewer"})

    lead.delete(f"/workspaces/{ws}/members/{m['user']['id']}", 204)
    lead_id = next(x["user"]["id"] for x in lead.get(f"/workspaces/{ws}/members", 200).json() if x["role"] == "owner")
    lead.delete(f"/workspaces/{ws}/members/{lead_id}", 409)  # ostatni lider zostaje
    admin.delete(f"/workspaces/{ws}/members/{m['user']['id']}", 404)  # już usunięta

    history = lead.get(f"/workspaces/{ws}/audit?action=membership", 200).json()
    assert history[0]["summary"].startswith("Zespół: usunięto")


def _ac(*items):
    return {"attributes": {"acceptance_criteria": list(items)}}


def test_missing_link_and_dismissal(owner, project, make_artifact):
    core = make_artifact("C-CORE", type="component", title="System centralny (core banking)")
    make_artifact("T-KB", type="term", title="Kredytobiorca")
    b2 = make_artifact("B-02", **_ac("Integracja z systemem centralnym.", "Wynik kredytu jest zapisany."))
    c1 = make_artifact("C-01", **_ac("W systemie centralnym tworzony jest rachunek."))
    owner.post("/relations", 201, json={"type": "touches", "source_id": c1["id"], "target_id": core["id"]})

    found = owner.get(f"/projects/{project['id']}/reuse-candidates", 200).json()
    assert [(c["kind"], c["occurrences"][0]["story"]["key"], c["library"]["key"]) for c in found] == [
        ("missing_link", "B-02", "C-CORE")  # C-01 już powiązana; „kredytu” to nie „Kredytobiorca”
    ]
    candidate = found[0]
    assert candidate["suggested_relation"] == "touches"

    d = owner.post(
        f"/projects/{project['id']}/reuse-candidates/dismiss", 201,
        json={"fingerprint": candidate["fingerprint"], "reason": "integracja pośrednia, przez szynę"},
    ).json()  # fmt: skip
    assert owner.get(f"/projects/{project['id']}/reuse-candidates", 200).json() == []
    listed = owner.get(f"/projects/{project['id']}/reuse-dismissals", 200).json()
    assert listed[0]["reason"] == "integracja pośrednia, przez szynę" and "B-02 → C-CORE" in listed[0]["summary"]
    owner.post(f"/projects/{project['id']}/reuse-candidates/dismiss", 404, json={"fingerprint": "0" * 64})

    # drobna zmiana zdania (kropka, odmiana) — sugestia nadal odrzucona; istotna zmiana treści — wraca
    owner.patch(
        f"/artifacts/{b2['id']}", 200, json=_ac("Integracja z systemem centralnym", "Wynik kredytu jest zapisany.")
    )
    assert owner.get(f"/projects/{project['id']}/reuse-candidates", 200).json() == []
    owner.patch(
        f"/artifacts/{b2['id']}", 200, json=_ac("Integracja online z systemem centralnym i księgowaniem.", "Wynik.")
    )
    assert len(owner.get(f"/projects/{project['id']}/reuse-candidates", 200).json()) == 1

    # przywrócenie odrzuconej sugestii
    owner.delete(f"/reuse-dismissals/{d['id']}", 204)
    assert owner.get(f"/projects/{project['id']}/reuse-dismissals", 200).json() == []
    actions = [e["action"] for e in owner.get(f"/workspaces/{project['workspace_id']}/audit?action=reuse", 200).json()]
    assert actions == ["reuse.restored", "reuse.dismissed"]
