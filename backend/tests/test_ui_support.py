"""Elementy API potrzebne interfejsowi: szczegóły relacji, nazwy osób w historii, tryb logowania, serwowanie frontu."""

import base64

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.main import _add_demo_guard, _mount_frontend


def test_relations_include_both_ends(owner, make_artifact):
    rule = make_artifact("R-01", type="rule", title="Limit online")
    story = make_artifact("A-01", title="Rozpoczęcie wniosku")
    owner.post("/relations", 201, json={"type": "applies", "source_id": story["id"], "target_id": rule["id"]})
    (rel,) = owner.get(f"/artifacts/{rule['id']}/relations", 200).json()
    assert rel["source"]["key"] == "A-01" and rel["target"]["title"] == "Limit online"


def test_audit_shows_actor_name(owner, workspace, project):
    events = owner.get(f"/workspaces/{workspace['id']}/audit", 200).json()
    assert events and all(e["actor_name"] for e in events)  # użytkownik dev zakładany przy pierwszym żądaniu ma nazwę


def test_auth_info_in_dev_mode(client):
    info = client.get("/api/v1/auth/info").json()
    assert info["mode"] == "dev" and info["dev_user_email"]


def test_frontend_served_with_spa_fallback(tmp_path):
    (tmp_path / "assets").mkdir()
    (tmp_path / "index.html").write_text("<div id=root></div>")
    (tmp_path / "assets" / "app.js").write_text("console.log(1)")
    (tmp_path / "favicon.svg").write_text("<svg/>")
    app = FastAPI()
    _mount_frontend(app, tmp_path)
    c = TestClient(app)
    assert c.get("/").text == "<div id=root></div>"
    assert c.get("/projekt/123/proces/456").text == "<div id=root></div>"  # ścieżka aplikacji
    assert c.get("/assets/app.js").text == "console.log(1)"
    assert c.get("/favicon.svg").text == "<svg/>"
    assert c.get("/api/v1/nieistniejace").status_code == 404
    assert c.get("/../../etc/passwd").text == "<div id=root></div>"  # bez wyjścia poza katalog frontu


def test_update_reports_flagged_artifacts(owner, make_artifact):
    rule = make_artifact("R-01", type="rule")
    story = make_artifact("A-01")
    owner.post("/relations", 201, json={"type": "applies", "source_id": story["id"], "target_id": rule["id"]})
    out = owner.patch(f"/artifacts/{rule['id']}", 200, json={"body": "nowa treść"}).json()
    assert [a["key"] for a in out["flagged_for_review"]] == ["A-01"]
    assert owner.get(f"/artifacts/{rule['id']}", 200).json()["flagged_for_review"] == []


def test_dev_users_lists_known_users(client, owner, workspace):
    emails = [u["email"] for u in client.get("/api/v1/auth/dev-users").json()]
    assert "wlasciciel@bank.example.com" in emails


def test_database_url_from_hosting_is_normalized():
    from app.config import Settings

    assert Settings(database_url="postgres://u:p@h:5432/db").database_url == "postgresql+psycopg://u:p@h:5432/db"
    assert Settings(database_url="postgresql://u:p@h/db").database_url == "postgresql+psycopg://u:p@h/db"


def test_demo_password_guard():
    app = FastAPI()

    @app.get("/health")
    def health():
        return {"status": "ok"}

    @app.get("/api/v1/me")
    def me():
        return {"ok": True}

    _add_demo_guard(app, "tajne-haslo", None)
    c = TestClient(app)
    basic = lambda pw: {"Authorization": "Basic " + base64.b64encode(f"demo:{pw}".encode()).decode()}  # noqa: E731
    assert c.get("/health").status_code == 200  # hosting sprawdza stan bez hasła
    r = c.get("/api/v1/me")
    assert r.status_code == 401 and "Basic" in r.headers["www-authenticate"]
    assert c.get("/api/v1/me", headers=basic("zle")).status_code == 401
    assert c.get("/api/v1/me", headers={"Authorization": "Basic !!!"}).status_code == 401
    assert c.get("/api/v1/me", headers=basic("tajne-haslo")).status_code == 200


@pytest.mark.parametrize("main_password", ["tajne-haslo", None])
def test_demo_guest_password_only_for_guest_login(main_password):
    app = FastAPI()

    @app.get("/api/v1/me")
    def me():
        return {"ok": True}

    _add_demo_guard(app, main_password, "haslo-goscia")
    c = TestClient(app)

    def status(login, password):
        token = base64.b64encode(f"{login}:{password}".encode()).decode()
        return c.get("/api/v1/me", headers={"Authorization": f"Basic {token}"}).status_code

    assert status("guest", "haslo-goscia") == 200
    assert status("Guest", "haslo-goscia") == 200
    assert status("ktos", "haslo-goscia") == 401
    assert status("guest", "zle") == 401
    assert status("guest", "") == 401
    assert status("ktos", "tajne-haslo") == (200 if main_password else 401)
