"""Iteracja 16 (ADR-32): dostęp do treści per projekt, powiązania z niedostępnymi projektami, zakres elementu
biblioteki, panel administratora „Użytkownicy”."""

import pytest

from tests.conftest import ensure_user

GRACJAN, KRED_ANALYST, HIPO_LEAD = "gracjan@bank.example.com", "ala@bank.example.com", "mariusz@bank.example.com"


@pytest.fixture
def two_projects(owner, workspace, project, team, add_member):
    """KRED (zespół z fixture'a, lider = właściciel) i HIPO w tej samej przestrzeni, z osobnym zespołem."""
    add_member(KRED_ANALYST, "analyst")
    ensure_user(HIPO_LEAD, "Mariusz Kowalski")
    ensure_user(GRACJAN, "Gracjan Dubowski")
    hipo_team = owner.post("/teams", 201, json={"name": "Zespół Hipoteka", "leader": {"email": HIPO_LEAD}}).json()
    owner.put(f"/teams/{hipo_team['id']}/members", 200, json={"email": GRACJAN, "role": "analyst"})
    hipo = owner.post(
        f"/workspaces/{workspace['id']}/projects",
        201,
        json={"key": "HIPO", "name": "Kredyt hipoteczny", "team_id": hipo_team["id"]},
    ).json()
    return {"kred": project, "hipo": hipo, "ws": workspace["id"]}


@pytest.fixture
def shared_term(owner, two_projects, make_artifact):
    """Pojęcie wspólne przestrzeni, z którego korzysta storka KRED."""
    term = owner.post(
        f"/workspaces/{two_projects['ws']}/artifacts", 201, json={"type": "term", "key": "T-KLIENT", "title": "Klient"}
    ).json()
    story = make_artifact("A-01", title="Wybór kwoty kredytu")
    rel = owner.post(
        "/relations", 201, json={"type": "uses_term", "source_id": story["id"], "target_id": term["id"]}
    ).json()
    return {"term": term, "story": story, "relation": rel}


def test_member_of_one_project_does_not_see_the_other(as_user, two_projects, shared_term, owner):
    g = as_user(GRACJAN)
    kred, hipo = two_projects["kred"], two_projects["hipo"]
    projects = g.get(f"/workspaces/{two_projects['ws']}/projects", 200).json()
    assert [p["key"] for p in projects] == ["HIPO"]
    assert projects[0]["my_role"] == "analyst"
    g.get(f"/projects/{kred['id']}", 404)
    g.get(f"/projects/{kred['id']}/artifacts", 404)
    g.get(f"/projects/{kred['id']}/processes", 404)
    g.get(f"/artifacts/{shared_term['story']['id']}", 404)
    g.post(f"/projects/{kred['id']}/artifacts", 404, json={"type": "rule", "key": "R-9", "title": "x"})
    # element wspólny przestrzeni widać z każdego projektu
    g.get(f"/artifacts/{shared_term['term']['id']}", 200)
    library = g.get(f"/projects/{hipo['id']}/artifacts?include_workspace=true", 200).json()
    assert {a["key"] for a in library} == {"T-KLIENT"}
    # historia przestrzeni bez wpisów o KRED
    summaries = [h["summary"] for h in g.get(f"/workspaces/{two_projects['ws']}/audit?limit=200", 200).json()]
    assert summaries and not any("A-01" in s or "KRED" in s for s in summaries)
    assert any("A-01" in h["summary"] for h in owner.get(f"/workspaces/{two_projects['ws']}/audit", 200).json())


def test_role_is_per_project(owner, as_user, two_projects):
    """Ta sama osoba: analityk w KRED, czytelnik w HIPO — rola liczona w zespole projektu."""
    hipo_team = two_projects["hipo"]["team"]["id"]
    owner.put(f"/teams/{hipo_team}/members", 200, json={"email": KRED_ANALYST, "role": "viewer"})
    ala = as_user(KRED_ANALYST)
    ala.post(
        f"/projects/{two_projects['kred']['id']}/artifacts", 201, json={"type": "rule", "key": "R-1", "title": "x"}
    )
    r = ala.post(
        f"/projects/{two_projects['hipo']['id']}/artifacts", 403, json={"type": "rule", "key": "R-2", "title": "y"}
    )
    assert "czytelnik" in r.json()["detail"]
    members = ala.get(f"/workspaces/{two_projects['ws']}/members?project_id={two_projects['hipo']['id']}", 200).json()
    assert {m["user"]["email"]: m["role"] for m in members}[KRED_ANALYST] == "viewer"


def test_relations_to_inaccessible_project_are_masked(as_user, two_projects, shared_term):
    g = as_user(GRACJAN)
    term_id = shared_term["term"]["id"]
    rels = g.get(f"/artifacts/{term_id}/relations", 200).json()
    assert len(rels) == 1
    src = rels[0]["source"]
    assert src["restricted"] is True and src["key"] == "A-01" and src["title"] == "" and src["project_key"] == "KRED"
    assert src["type"] == "story"
    graph = g.get(f"/artifacts/{term_id}/graph", 200).json()
    hidden = next(n for n in graph["nodes"] if n["id"] == shared_term["story"]["id"])
    assert hidden["restricted"] is True and hidden["title"] == ""
    impact = g.get(f"/artifacts/{term_id}/impact", 200).json()
    assert impact["impacted"][0]["artifact"]["restricted"] is True
    hipo_graph = g.get(f"/projects/{two_projects['hipo']['id']}/graph", 200).json()
    assert all(n["title"] != "Wybór kwoty kredytu" for n in hipo_graph["nodes"])
    # członek KRED widzi wszystko
    full = as_user(KRED_ANALYST).get(f"/artifacts/{term_id}/relations", 200).json()
    assert full[0]["source"]["key"] == "A-01" and full[0]["source"]["restricted"] is False


def test_relation_is_removed_by_analyst_of_dependent_project(as_user, two_projects, shared_term):
    rel_id = shared_term["relation"]["id"]
    r = as_user(GRACJAN).delete(f"/relations/{rel_id}", 403)
    assert "innego projektu" in r.json()["detail"]
    as_user(KRED_ANALYST).delete(f"/relations/{rel_id}", 204)


def test_scope_change_rules(owner, as_user, two_projects, shared_term):
    kred, hipo = two_projects["kred"], two_projects["hipo"]
    term_id = shared_term["term"]["id"]
    mariusz = as_user(HIPO_LEAD)
    opts = mariusz.get(f"/artifacts/{term_id}/scope-options", 200).json()
    assert opts == [
        {
            "project_id": hipo["id"],
            "label": "Tylko projekt HIPO",
            "allowed": False,
            "reason": "Korzystają z niego elementy projektów: KRED.",
        }
    ]
    r = mariusz.post(f"/artifacts/{term_id}/scope", 409, json={"project_id": hipo["id"]})
    assert "KRED" in r.json()["detail"]
    as_user(GRACJAN).post(f"/artifacts/{term_id}/scope", 403, json={"project_id": hipo["id"]})

    # lider KRED zawęża do KRED (storka KRED korzysta — to ten sam projekt), potem udostępnia z powrotem
    owner.post(f"/artifacts/{term_id}/scope", 200, json={"project_id": kred["id"]})
    as_user(GRACJAN).get(f"/artifacts/{term_id}", 404)
    assert owner.get(f"/artifacts/{term_id}/scope-options", 200).json()[0]["label"] == "Udostępnij całej przestrzeni"
    mariusz.get(f"/artifacts/{term_id}/scope-options", 404)
    out = owner.post(f"/artifacts/{term_id}/scope", 200, json={"project_id": None}).json()
    assert out["project_id"] is None and out["current_version"] == 1  # bez nowej wersji
    history = owner.get(f"/workspaces/{two_projects['ws']}/audit?action=artifact.scope_changed", 200).json()
    assert [h["summary"] for h in history] == [
        "T-KLIENT: zakres projekt KRED → cała przestrzeń",
        "T-KLIENT: zakres cała przestrzeń → projekt KRED",
    ]
    owner.post(f"/artifacts/{shared_term['story']['id']}/scope", 422, json={"project_id": None})


def test_unknown_email_cannot_log_in(client):
    r = client.get("/api/v1/me", headers={"X-User-Email": "ktos.nowy@bank.example.com"})
    assert r.status_code == 403 and "administratora" in r.json()["detail"]


def test_admin_manages_users(owner, as_user, team):
    ola = owner.post("/admin/users", 201, json={"email": "Ola@Bank.example.com", "display_name": "Ola Nowak"}).json()
    assert ola["email"] == "ola@bank.example.com" and ola["is_active"] and ola["can_delete"] and ola["teams"] == []
    owner.post("/admin/users", 409, json={"email": "ola@bank.example.com", "display_name": "Duplikat"})
    as_user("ola@bank.example.com").get("/admin/users", 403)
    as_user("ola@bank.example.com").get("/me", 200)

    owner.patch(f"/admin/users/{ola['id']}", 200, json={"display_name": "Aleksandra Nowak"})
    owner.put(f"/teams/{team['id']}/members", 200, json={"user_id": ola["id"], "role": "analyst"})
    listed = {u["email"]: u for u in owner.get("/admin/users", 200).json()}
    assert listed["ola@bank.example.com"]["teams"][0]["name"] == "Zespół kredytów"

    # zespół nie zakłada kont
    r = owner.put(f"/teams/{team['id']}/members", 404, json={"email": "brak@bank.example.com", "role": "viewer"})
    assert "Użytkownicy" in r.json()["detail"]

    # dezaktywacja zabiera z zespołów i blokuje logowanie; aktywacja — bez zespołów
    out = owner.post(f"/admin/users/{ola['id']}/deactivate", 200).json()
    assert out["is_active"] is False and out["teams"] == []
    as_user("ola@bank.example.com").get("/me", 403)
    owner.put(f"/teams/{team['id']}/members", 404, json={"user_id": ola["id"], "role": "viewer"})
    assert owner.post(f"/admin/users/{ola['id']}/activate", 200).json()["is_active"] is True

    # konto bez śladów pracy można usunąć; ze śladami — tylko dezaktywować
    owner.delete(f"/admin/users/{ola['id']}", 204)
    me = owner.get("/me", 200).json()["user"]
    owner.delete(f"/admin/users/{me['id']}", 409)
    owner.post(f"/admin/users/{me['id']}/deactivate", 409)
    owner.patch(f"/admin/users/{me['id']}", 409, json={"is_admin": False})  # ostatni administrator


def test_deactivation_blocked_for_process_lead_and_only_team_lead(owner, process, team, add_member):
    anna = add_member("anna@bank.example.com", "analyst").json()["user"]
    owner.put(f"/processes/{process['id']}/lead", 200, json={"user_id": anna["id"]})
    r = owner.post(f"/admin/users/{anna['id']}/deactivate", 409)
    assert "prowadzi proces" in r.json()["detail"]
    owner.put(f"/processes/{process['id']}/lead", 200, json={"user_id": None})
    me = owner.get("/me", 200).json()["user"]
    owner.patch(f"/admin/users/{anna['id']}", 200, json={"is_admin": True})
    owner.post(f"/admin/users/{me['id']}/deactivate", 409)  # własne konto
    # jedyny lider zespołu
    lead = add_member("lider2@bank.example.com", "owner").json()["user"]
    owner.put(f"/teams/{team['id']}/members", 200, json={"user_id": me["id"], "role": "analyst"})
    r = owner.post(f"/admin/users/{lead['id']}/deactivate", 409)
    assert "jedynym liderem" in r.json()["detail"]


@pytest.mark.parametrize(
    "path",
    [
        "ai-operations",
        "ai-usage",
        "categories",
        "dashboard",
        "graph",
        "integrations/settings",
        "integrations/outbox",
        "integrations/links",
        "processes",
        "proposals",
        "proposals/count",
        "questions",
        "reuse-candidates",
        "sources",
        "sprints",
    ],
)
def test_project_endpoints_hidden_from_other_team(as_user, two_projects, path):
    """Każda grupa endpointów projektu: osoba spoza zespołu projektu dostaje 404 (ADR-32)."""
    as_user(GRACJAN).get(f"/projects/{two_projects['kred']['id']}/{path}", 404)


def test_planning_settings_hidden_from_other_team(as_user, two_projects):
    as_user(GRACJAN).patch(f"/projects/{two_projects['kred']['id']}/planning-settings", 404, json={})


def test_process_and_step_hidden_from_other_team(as_user, two_projects, process):
    g = as_user(GRACJAN)
    g.get(f"/processes/{process['id']}", 404)
    g.patch(f"/steps/{process['steps'][0]['id']}", 404, json={"name": "x"})


def test_shared_term_edit_and_history_mask_other_projects(as_user, owner, two_projects, shared_term):
    """Zmiana pojęcia wspólnego przez analityka HIPO: storki KRED „Do aktualizacji” bez kluczy (K2, K3)."""
    g = as_user(GRACJAN)
    term_id = shared_term["term"]["id"]
    out = g.patch(f"/artifacts/{term_id}", 200, json={"title": "Klient banku"}).json()
    assert [(f["restricted"], f["key"], f["project_key"]) for f in out["flagged_for_review"]] == [
        (True, "A-01", "KRED")
    ]
    history = g.get(f"/artifacts/{term_id}/history", 200).json()
    flagged = next(h for h in history if h["action"] == "freshness.flagged")
    assert "A-01" not in flagged["summary"] and "1 w projektach bez dostępu" in flagged["summary"]
    assert all("A-01" not in h["summary"] for h in history)  # także „Powiązano: A-01 …”
    ws_history = g.get(f"/workspaces/{two_projects['ws']}/audit?limit=200", 200).json()
    assert all("A-01" not in h["summary"] for h in ws_history)
    # po usunięciu powiązania wpis „Usunięto powiązanie: A-01 …” też jest ukryty
    as_user(KRED_ANALYST).delete(f"/relations/{shared_term['relation']['id']}", 204)
    assert all("A-01" not in h["summary"] for h in g.get(f"/artifacts/{term_id}/history", 200).json())
    # członek KRED widzi pełny wpis
    full = owner.get(f"/artifacts/{term_id}/history", 200).json()
    assert any(h["action"] == "freshness.flagged" and "A-01" in h["summary"] for h in full)


def test_cannot_link_stories_of_other_project(as_user, two_projects, shared_term):
    """Nowy element wspólny nie może dostać powiązania ze storką projektu, do którego osoba nie należy (K1)."""
    body = {"type": "rule", "key": "R-HIPO", "title": "Reguła", "link_story_ids": [shared_term["story"]["id"]]}
    as_user(GRACJAN).post(f"/workspaces/{two_projects['ws']}/artifacts", 404, json=body)


def test_sharing_drops_step(owner, two_projects, process, make_artifact):
    rule = make_artifact("R-5", type="rule", step_id=process["steps"][0]["id"])
    out = owner.post(f"/artifacts/{rule['id']}/scope", 200, json={"project_id": None}).json()
    assert out["project_id"] is None and out["step_id"] is None
