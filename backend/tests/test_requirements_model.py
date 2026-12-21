"""Artefakty, wersje, relacje, aktualność (podejrzane powiązania), analiza wpływu i audyt."""

import pytest
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError

from app.db import engine


def test_artifact_versioning(owner, make_artifact):
    a = make_artifact("A-01", title="Rozpoczęcie wniosku", attributes={"ac": ["Formularz ładuje się szybko"]})
    assert a["current_version"] == 1

    # Zmiana metadanych nie tworzy wersji.
    a = owner.patch(f"/artifacts/{a['id']}", 200, json={"category": "Kanał cyfrowy"}).json()
    assert a["current_version"] == 1 and a["category"] == "Kanał cyfrowy"

    # Zmiana treści tworzy wersję; niezmienione pola przechodzą z poprzedniej.
    a = owner.patch(
        f"/artifacts/{a['id']}",
        200,
        json={"attributes": {"ac": ["Formularz ładuje się w ≤ 2 s (p95)"]}, "change_note": "mierzalne AC"},
    ).json()
    assert a["current_version"] == 2
    assert a["title"] == "Rozpoczęcie wniosku"
    versions = owner.get(f"/artifacts/{a['id']}/versions", 200).json()
    assert [v["version"] for v in versions] == [1, 2]
    assert versions[0]["attributes"]["ac"] == ["Formularz ładuje się szybko"]
    assert versions[1]["change_note"] == "mierzalne AC"


def test_same_content_does_not_create_version(owner, make_artifact):
    a = make_artifact("A-01", title="Tytuł")
    a = owner.patch(f"/artifacts/{a['id']}", 200, json={"title": "Tytuł"}).json()
    assert a["current_version"] == 1


def test_duplicate_key_rejected(owner, project, make_artifact):
    make_artifact("A-01")
    owner.post(f"/projects/{project['id']}/artifacts", 409, json={"type": "story", "key": "A-01", "title": "x"})


def test_step_must_belong_to_project(owner, workspace, team, process, make_artifact):
    other = owner.post(
        f"/workspaces/{workspace['id']}/projects", 201, json={"key": "INNY", "name": "Inny", "team_id": team["id"]}
    ).json()
    step_id = process["steps"][0]["id"]
    owner.post(
        f"/projects/{other['id']}/artifacts",
        422,
        json={"type": "story", "key": "X-1", "title": "x", "step_id": step_id},
    )
    assert make_artifact("A-01", step_id=step_id)["step_id"] == step_id


def test_change_flags_dependents_for_review(owner, make_artifact):
    """Scenariusz z dokumentu: zmiana reguły R-01 → storki stosujące regułę „do przeglądu”."""
    rule = make_artifact("R-01", type="rule", title="Limit online 50 000 zł", attributes={"limit": 50000})
    a01, a04, c02 = make_artifact("A-01"), make_artifact("A-04"), make_artifact("C-02")
    for s in (a01, a04):
        owner.post("/relations", 201, json={"type": "applies", "source_id": s["id"], "target_id": rule["id"]})

    owner.patch(
        f"/artifacts/{rule['id']}", 200, json={"attributes": {"limit": 60000}, "title": "Limit online 60 000 zł"}
    )

    flagged = owner.get(f"/projects/{rule['project_id']}/artifacts?review_required=true", 200).json()
    assert {a["key"] for a in flagged} == {"A-01", "A-04"}
    assert owner.get(f"/artifacts/{c02['id']}", 200).json()["review_required"] is False
    rels = owner.get(f"/artifacts/{rule['id']}/relations", 200).json()
    assert {r["status"] for r in rels} == {"suspect"}

    # Przegląd: analityk potwierdza aktualność → flaga zdjęta, relacja wraca do „ok” na bieżącej wersji.
    a01 = owner.post(f"/artifacts/{a01['id']}/review", 200, json={"note": "AC3 poprawione"}).json()
    assert a01["review_required"] is False
    rel = next(r for r in owner.get(f"/artifacts/{a01['id']}/relations", 200).json())
    assert rel["status"] == "ok" and rel["target_version_at_link"] == 2


def test_produces_relation_does_not_propagate(owner, make_artifact):
    data = make_artifact("D-01", type="data_object", title="Zaakceptowana oferta")
    a04 = make_artifact("A-04")
    owner.post("/relations", 201, json={"type": "produces", "source_id": a04["id"], "target_id": data["id"]})
    owner.patch(f"/artifacts/{data['id']}", 200, json={"body": "kwota, okres, rata"})
    assert owner.get(f"/artifacts/{a04['id']}", 200).json()["review_required"] is False


def test_impact_analysis_follows_chain_and_survives_cycles(owner, make_artifact):
    a03, b02, b03, a04 = (make_artifact(k) for k in ("A-03", "B-02", "B-03", "A-04"))
    for src, tgt in ((b02, a03), (b03, b02), (a04, b03), (a03, a04)):  # ostatnia krawędź tworzy cykl
        owner.post("/relations", 201, json={"type": "depends_on", "source_id": src["id"], "target_id": tgt["id"]})

    imp = owner.get(f"/artifacts/{a03['id']}/impact?depth=5", 200).json()
    assert [(i["artifact"]["key"], i["depth"]) for i in imp["impacted"]] == [("B-02", 1), ("B-03", 2), ("A-04", 3)]
    imp = owner.get(f"/artifacts/{a03['id']}/impact?depth=1", 200).json()
    assert [i["artifact"]["key"] for i in imp["impacted"]] == ["B-02"]


def test_relation_validation(owner, make_artifact):
    a = make_artifact("A-01")
    owner.post("/relations", 422, json={"type": "depends_on", "source_id": a["id"], "target_id": a["id"]})
    b = make_artifact("A-02")
    owner.post("/relations", 201, json={"type": "depends_on", "source_id": a["id"], "target_id": b["id"]})
    owner.post("/relations", 409, json={"type": "depends_on", "source_id": a["id"], "target_id": b["id"]})


def test_workspace_glossary_term_visible_in_project(owner, workspace, project):
    owner.post(
        f"/workspaces/{workspace['id']}/artifacts",
        201,
        json={"type": "term", "key": "T-WNIOSKODAWCA", "title": "Wnioskodawca"},
    )
    own = owner.get(f"/projects/{project['id']}/artifacts", 200).json()
    both = owner.get(f"/projects/{project['id']}/artifacts?include_workspace=true", 200).json()
    assert own == [] and [a["key"] for a in both] == ["T-WNIOSKODAWCA"]


def test_audit_trail_records_changes(owner, workspace, make_artifact):
    rule = make_artifact("R-01", type="rule")
    story = make_artifact("A-01")
    owner.post("/relations", 201, json={"type": "applies", "source_id": story["id"], "target_id": rule["id"]})
    owner.patch(f"/artifacts/{rule['id']}", 200, json={"body": "nowa treść"})

    events = owner.get(f"/workspaces/{workspace['id']}/audit", 200).json()
    actions = [e["action"] for e in events]
    assert actions[:3] == ["freshness.flagged", "artifact.updated", "relation.created"]
    assert events[0]["actor_type"] == "system"
    assert "A-01" in events[0]["summary"]
    system_only = owner.get(f"/workspaces/{workspace['id']}/audit?actor_type=system", 200).json()
    assert [e["action"] for e in system_only] == ["freshness.flagged"]


def test_audit_log_is_append_only(owner, workspace):
    with pytest.raises(DBAPIError, match="tylko do dopisywania"), engine.begin() as conn:
        conn.execute(text("UPDATE audit_events SET summary = 'zmieniono'"))
    with pytest.raises(DBAPIError, match="tylko do dopisywania"), engine.begin() as conn:
        conn.execute(text("DELETE FROM audit_events"))
