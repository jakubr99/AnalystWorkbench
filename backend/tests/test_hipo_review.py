"""Uwagi z przeglądu HIPO: klucz nowej storki i wycofany proces a zespół projektu."""


def test_next_key_keeps_project_prefix_despite_imported_keys(owner, project, make_artifact):
    url = f"/projects/{project['id']}/artifacts/next-key"
    empty = owner.get(url, 200).json()["key"]
    assert empty == f"{project['key']}-01"  # projekt bez storek: przedrostek z klucza projektu
    make_artifact("H-01")
    make_artifact("H-08")
    make_artifact("S-01")  # domyślny przedrostek nie zmienia numeracji projektu
    assert owner.get(url, 200).json()["key"] == "H-09"


def test_next_key_ignores_keys_taken_from_jira(owner, project, make_artifact):
    from app.db import SessionLocal
    from app.models import Artifact

    make_artifact("H-01")
    imported = make_artifact("HIPO-12")
    with SessionLocal.begin() as s:
        row = s.get(Artifact, imported["id"])
        row.source_system, row.external_id = "jira", "HIPO-12"
    assert owner.get(f"/projects/{project['id']}/artifacts/next-key", 200).json()["key"] == "H-02"


def test_archived_process_does_not_block_team_change_but_restore_needs_lead(owner, project, process, team, add_member):
    anna = add_member("anna@bank.example.com", "analyst").json()["user"]
    owner.put(f"/processes/{process['id']}/lead", 200, json={"user_id": anna["id"]})
    leader = {"email": "wlasciciel@bank.example.com"}
    other = owner.post("/teams", 201, json={"name": "Inny zespół", "leader": leader}).json()
    owner.patch(f"/projects/{project['id']}", 409, json={"team_id": other["id"]})  # aktywny proces blokuje

    owner.patch(f"/processes/{process['id']}", 200, json={"archived": True})
    owner.patch(f"/projects/{project['id']}", 200, json={"team_id": other["id"]})
    r = owner.patch(f"/processes/{process['id']}", 409, json={"archived": False})
    assert "nie należy do zespołu projektu" in r.json()["detail"]

    owner.put(f"/processes/{process['id']}/lead", 200, json={"user_id": None})
    out = owner.patch(f"/processes/{process['id']}", 200, json={"archived": False}).json()
    assert out["archived"] is False and out["lead"] is None
