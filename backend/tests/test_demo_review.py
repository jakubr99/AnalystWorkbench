"""Poprawki po teście eksploracyjnym dema (2026-12-15): klucze, uprawnienia przed walidacją, graf, przełącznik."""


def test_artifact_key_is_trimmed_and_validated(owner, project):
    ok = owner.post(
        f"/projects/{project['id']}/artifacts", 201, json={"type": "rule", "key": "  R-99  ", "title": "x", "body": "x"}
    ).json()
    assert ok["key"] == "R-99"
    for bad in ("r 99 / ?", "R/99", "-R", "R 1"):
        owner.post(f"/projects/{project['id']}/artifacts", 422, json={"type": "rule", "key": bad, "title": "x"})


def test_forbidden_message_uses_ui_role_labels(owner, as_user, workspace, project, make_artifact):
    story = make_artifact("A-01")
    owner.put(f"/workspaces/{workspace['id']}/members", 200, json={"email": "czyt@bank.example.com", "role": "viewer"})
    resp = as_user("czyt@bank.example.com").patch(f"/artifacts/{story['id']}", 403, json={"title": "Inny"})
    assert "„analityk”" in resp.json()["detail"] and "„czytelnik”" in resp.json()["detail"]


def test_permissions_are_checked_before_validation(owner, as_user, workspace, project):
    owner.put(f"/workspaces/{workspace['id']}/members", 200, json={"email": "an@bank.example.com", "role": "analyst"})
    analyst = as_user("an@bank.example.com")
    analyst.post("/workspaces", 403, json={})
    analyst.post(f"/workspaces/{workspace['id']}/projects", 403, json={})
    analyst.post(f"/projects/{project['id']}/processes", 403, json={})
    analyst.put(f"/workspaces/{workspace['id']}/members", 403, json={})


def test_project_graph_includes_isolated_workspace_terms(owner, workspace, project, make_artifact):
    isolated = owner.post(
        f"/workspaces/{workspace['id']}/artifacts", 201, json={"type": "term", "key": "T-X", "title": "Pojęcie"}
    ).json()
    make_artifact("A-01")
    graph = owner.get(f"/projects/{project['id']}/graph", 200).json()
    assert {n["id"] for n in graph["nodes"]} >= {isolated["id"]}


def test_dev_users_skip_accounts_without_membership(client, owner, workspace):
    client.get("/api/v1/me", headers={"X-User-Email": "nikt@bank.example.com"})
    emails = {u["email"] for u in client.get("/api/v1/auth/dev-users").json()}
    assert "wlasciciel@bank.example.com" in emails and "nikt@bank.example.com" not in emails
