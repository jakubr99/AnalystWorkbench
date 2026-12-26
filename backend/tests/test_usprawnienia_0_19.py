"""Usprawnienia z przeklikania aplikacji 0.19.1: powód „Do aktualizacji”, filtr pytań w skrzynce."""

from app.services.review_reasons import change_summary


def test_powod_do_aktualizacji_mowi_co_sie_zmienilo(owner, as_user, project, make_artifact):
    rule = make_artifact("R-03", type="rule", title="Okres kredytu", body="<p>Maksymalny okres to 60 miesięcy.</p>")
    story = make_artifact("A-05")
    owner.post("/relations", 201, json={"type": "applies", "source_id": story["id"], "target_id": rule["id"]})
    assert owner.get(f"/projects/{project['id']}/review-reasons", 200).json() == []

    owner.patch(f"/artifacts/{rule['id']}", 200, json={"body": "<p>Maksymalny okres to 72 miesięcy.</p>"})
    reasons = owner.get(f"/projects/{project['id']}/review-reasons", 200).json()
    assert len(reasons) == 1
    r = reasons[0]
    assert (r["artifact_id"], r["target_key"], r["from_version"], r["to_version"]) == (story["id"], "R-03", 1, 2)
    assert r["change"] == "60 → 72 miesięcy."
    # Osoba spoza zespołu projektu nie widzi powodów (ADR-32: brak członkostwa → 404).
    as_user("obcy@bank.example.com").get(f"/projects/{project['id']}/review-reasons", 404)


def test_streszczenie_zmiany():
    assert change_summary(["a", "b", "c"], ["a", "b", "c"]) is None
    assert change_summary(["a", "b"], ["a", "x", "b"]) == "dodano „x b”"
    assert change_summary(["a", "b", "c"], ["a", "c"]) == "usunięto „b”"
    assert change_summary(["a", "b", "c", "d"], ["x", "b", "y", "d"]) == "a → x b (i 1 inna zmiana)"


def test_skrzynka_filtruje_pytania(owner, project):
    url = f"/projects/{project['id']}/proposals"
    assert owner.get(url, 200, params={"kind": "new_question"}).json() == []
    owner.get(url, 422, params={"kind": "nie-ma-takiego"})
