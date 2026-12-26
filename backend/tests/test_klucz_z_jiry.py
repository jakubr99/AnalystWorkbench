"""Klucz zgłoszenia z Jiry przy storce (ADR-39)."""

from .integration_helpers import push_story


def _get(owner, project, **params):
    return owner.get(f"/projects/{project['id']}/artifacts", 200, params=params).json()


def test_storka_po_wysylce_ma_wlasny_klucz_i_klucz_z_jiry(owner, project, process, make_artifact):
    story = make_artifact("A-02", status="approved", step_id=process["steps"][0]["id"])
    assert owner.get(f"/artifacts/{story['id']}", 200).json()["jira"] is None

    link = push_story(owner, project, story)

    out = owner.get(f"/artifacts/{story['id']}", 200).json()
    assert out["key"] == "A-02"
    assert out["jira"] == {"key": link["external_id"], "url": link["external_url"], "simulated": True}
    # Wyszukiwanie po kluczu z Jiry znajduje storkę.
    assert [a["key"] for a in _get(owner, project, q=link["external_id"].lower())] == ["A-02"]

    owner.delete(f"/integrations/links/{link['id']}", 204)
    assert owner.get(f"/artifacts/{story['id']}", 200).json()["jira"] is None
    assert _get(owner, project, q=link["external_id"]) == []


def test_storka_z_kluczem_z_jiry_nie_pokazuje_go_drugi_raz(owner, project, process):
    owner.post(f"/projects/{project['id']}/integrations/jira/fetch", 200, json={})
    proposal = next(p for p in owner.get(f"/projects/{project['id']}/proposals", 200).json() if p["ref"] == "KRED-131")
    owner.post(f"/proposals/{proposal['id']}/accept", 200, json={"step_id": process["steps"][0]["id"]})

    (story,) = _get(owner, project, q="KRED-131")

    assert story["key"] == "KRED-131"
    assert story["jira"] is None
