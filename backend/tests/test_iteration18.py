"""Iteracja 18 — komunikat o zmianie (sam skrypt) i transkrypt warsztatu HIPO."""

import pytest

from app.db import SessionLocal
from app.seed.kredyt import seed

GRACJAN = "gracjan.dubowski@bank.example.com"
MARIUSZ = "mariusz.kowalski@bank.example.com"


@pytest.fixture
def hipo(as_user):
    with SessionLocal.begin() as s:
        seed(s)
    g = as_user(GRACJAN)
    ws = g.get("/me", 200).json()["workspaces"][0]
    project = next(p for p in g.get(f"/workspaces/{ws['id']}/projects", 200).json() if p["key"] == "HIPO")
    keys = {a["key"]: a for a in g.get(f"/projects/{project['id']}/artifacts?include_workspace=true", 200).json()}
    return g, project, keys


def test_change_notice_lists_flagged_stories_with_owner_and_step(hipo, as_user):
    g, project, keys = hipo
    rule = keys["R-H01"]
    new_title = "Maksymalny wskaźnik LTV wynosi 80% (90% z ubezpieczeniem niskiego wkładu)"
    as_user(MARIUSZ).patch(f"/artifacts/{rule['id']}", 200, json={"title": new_title, "change_note": "decyzja Ryzyka"})
    notice = g.get(f"/artifacts/{rule['id']}/change-notice", 200).json()
    assert notice["subject"].startswith("Zmiana: R-H01")
    text = notice["text"]
    assert f"Było: {rule['title']}" in text and f"Jest: {new_title}" in text
    assert "Opis zmiany: decyzja Ryzyka" in text
    assert "H-01" in notice["stories"] and "- H-01 „" in text
    assert "krok S1 Nowy wniosek" in text and "właściciel:" in text
    assert notice["recipients"]
    assert "Dostosuj do zmiany (AI)" in text


def test_change_notice_without_dependents_is_information_only(hipo):
    g, project, keys = hipo
    story = keys["H-07"]
    notice = g.get(f"/artifacts/{story['id']}/change-notice", 200).json()
    assert notice["stories"] == [] and "komunikat jest tylko informacją" in notice["text"]


def test_change_notice_hides_other_project_keys(hipo, as_user):
    """Pojęcie wspólne przestrzeni używane też w KRED: analityk HIPO widzi tylko liczbę elementów KRED (ADR-32)."""
    g, project, keys = hipo
    term = keys["T-KREDYTOBIORCA"]
    as_user(MARIUSZ).patch(f"/artifacts/{term['id']}", 200, json={"body": "<p>Osoba, która zawarła umowę kredytu.</p>"})
    notice = g.get(f"/artifacts/{term['id']}/change-notice", 200).json()
    assert all(not k.startswith(("A-", "B-", "C-")) for k in notice["stories"])
    if notice["hidden_projects"]:
        assert "KRED" in notice["hidden_projects"] and "KRED (" in notice["text"]


def test_hipo_workshop_transcript_gives_recorded_proposals(hipo):
    """Scenariusz demo: warsztat HIPO → nagranie wyniku skilla → pięć propozycji z cytatami, nic odrzuconego."""
    from .test_iteration8 import run_queue

    g, project, keys = hipo
    source = g.post(f"/projects/{project['id']}/sources/examples/10-warsztat-hipo-wycena-ltv.vtt", 201).json()
    op = g.post(f"/sources/{source['id']}/extract", 202, json={}).json()
    run_queue()
    op = g.get(f"/ai-operations/{op['id']}", 200).json()
    assert op["status"] == "succeeded" and op["model"] == "symulacja (nagranie)", op
    proposals = g.get(f"/projects/{project['id']}/proposals?source_id={source['id']}", 200).json()
    by_ref = {p["ref"]: p for p in proposals}
    assert set(by_ref) == {"N-01", "N-02", "N-03", "N-04", "N-05"}, op["result_summary"]
    assert by_ref["N-03"]["kind"] == "update_artifact" and by_ref["N-03"]["target"]["key"] == "R-H01"
    assert len(by_ref["N-01"]["payload"]["acceptance_criteria"]) == 4
    assert by_ref["N-02"]["kind"] == "new_question"
    # Przyjęcie zmiany reguły oznacza H-01 jako „Do aktualizacji”.
    g.post(f"/proposals/{by_ref['N-03']['id']}/accept", 200, json={})
    assert g.get(f"/artifacts/{keys['H-01']['id']}", 200).json()["review_required"] is True


def test_story_prefix_follows_project_numbering():
    from app.services.artifacts import story_prefix

    assert story_prefix(["H-01", "H-02"], "G") == "H-"  # HIPO: wspólny przedrostek projektu
    assert story_prefix(["A-01", "B-01"], "A") == "A-"  # KRED: inicjał właściciela używany w projekcie
    assert story_prefix(["A-01", "B-01"], "G") is None  # zasada przestrzeni
    assert story_prefix([], "G") is None
