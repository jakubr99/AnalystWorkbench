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
    library = lead.get(f"/projects/{project['id']}/artifacts?include_workspace=true", 200).json()
    assert len(library) == 9 + 11
    assert lead.get(f"/projects/{project['id']}/categories", 200).json() == [
        "Audyt i zgodność",
        "Decyzja kredytowa",
        "Integracje",
        "Limity i progi",
        "Słownik",
        "Wydajność",
    ]

    rule = next(a for a in lead.get(f"/projects/{project['id']}/artifacts?type=rule", 200).json() if a["key"] == "R-01")
    lead.patch(f"/artifacts/{rule['id']}", 200, json={"attributes": {"limit_pln": 60000}})
    flagged = lead.get(f"/projects/{project['id']}/artifacts?review_required=true", 200).json()
    assert sorted(a["key"] for a in flagged) == ["A-01", "A-04", "B-03"]

    questions = lead.get(f"/projects/{project['id']}/questions", 200).json()
    assert len(questions) == 8 and sum(q["status"] in ("open", "asked", "answered") for q in questions) == 7
    statuses = {a["key"]: a["status"] for a in stories}
    assert statuses["A-02"] == "approved" and statuses["C-01"] == "changes_requested"

    impact = lead.get(f"/artifacts/{rule['id']}/impact?depth=3", 200).json()["impacted"]
    assert [(i["artifact"]["key"], i["depth"]) for i in impact] == [("A-01", 1), ("A-04", 1), ("B-03", 1), ("C-01", 2)]


def test_seed_fills_library_in_existing_workspace(as_user):
    """Na istniejącej bazie (np. demo na Render) seed dodaje tylko brakujące elementy biblioteki."""
    from sqlalchemy import delete, select

    from app.models import Artifact

    with SessionLocal.begin() as s:
        seed(s)
    with SessionLocal.begin() as s:
        s.execute(delete(Artifact).where(Artifact.key.in_(["R-03", "NFR-01"])))
        r01 = s.scalar(select(Artifact).where(Artifact.key == "R-01"))
        r01.category = None
    with SessionLocal.begin() as s:
        assert seed(s) is None
    with SessionLocal() as s:
        keys = set(s.scalars(select(Artifact.key)))
        assert {"R-03", "NFR-01"} <= keys
        assert s.scalar(select(Artifact.category).where(Artifact.key == "R-01")) == "Limity i progi"
