"""Dane przykładowe ładują się poprawnie i odtwarzają scenariusz z dokumentu (zmiana reguły R-01)."""

from app.db import SessionLocal
from app.seed.kredyt import seed


def test_seed_is_idempotent_and_reproduces_freshness_scenario(as_user):
    with SessionLocal.begin() as s:
        assert seed(s) is not None
    with SessionLocal.begin() as s:
        assert seed(s) is None

    lead = as_user("lider@bank.example.com")
    ws = lead.get("/me", 200).json()["workspaces"][0]
    project = lead.get(f"/workspaces/{ws['id']}/projects", 200).json()[0]
    stories = lead.get(f"/projects/{project['id']}/artifacts?type=story", 200).json()
    assert len(stories) == 9

    rule = next(a for a in lead.get(f"/projects/{project['id']}/artifacts?type=rule", 200).json() if a["key"] == "R-01")
    lead.patch(f"/artifacts/{rule['id']}", 200, json={"attributes": {"limit_pln": 60000}})
    flagged = lead.get(f"/projects/{project['id']}/artifacts?review_required=true", 200).json()
    assert sorted(a["key"] for a in flagged) == ["A-01", "A-04", "B-03"]

    impact = lead.get(f"/artifacts/{rule['id']}/impact?depth=3", 200).json()["impacted"]
    assert [(i["artifact"]["key"], i["depth"]) for i in impact] == [("A-01", 1), ("A-04", 1), ("B-03", 1), ("C-01", 2)]
