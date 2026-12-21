"""Poprawka 0.17.1 (uwaga 140): zgłoszenie usunięte w Jirze → propozycja z decyzją analityka, bez kasowania storki."""

import pytest

from tests.test_iteration14 import _links, _proposals, _sent_story, run_outbox, story  # noqa: F401


@pytest.fixture
def missing(owner, project, story):  # noqa: F811
    link = _sent_story(owner, project, story)
    owner.post(
        f"/projects/{project['id']}/integrations/jira/simulation/remote-delete",
        204,
        json={"external_id": link["external_id"]},
    )
    result = owner.post(f"/projects/{project['id']}/integrations/check", 200).json()
    assert result["created"] == 1 and result["missing"] == 1
    [p] = _proposals(owner, project)
    assert p["payload"]["missing"] is True and p["target"]["key"] == "A-02"
    return {"link": link, "proposal": p}


def test_drugie_sprawdzenie_nie_dubluje_propozycji(owner, project, missing):
    assert owner.post(f"/projects/{project['id']}/integrations/check", 200).json()["pending"] == 1
    # Zwykła akceptacja i „zostaw wersję AWB” nie dotyczą usuniętego elementu.
    owner.post(f"/proposals/{missing['proposal']['id']}/accept", 422)
    owner.post(f"/proposals/{missing['proposal']['id']}/keep-awb", 422)


def test_anuluj_storke_i_odlacz(owner, project, story, missing):  # noqa: F811
    # storka „przekazana” → przez „w analizie” do „anulowanej”
    assert owner.get(f"/artifacts/{story['id']}", 200).json()["status"] == "handed_over"
    out = owner.post(
        f"/proposals/{missing['proposal']['id']}/missing-decision", 200, json={"decision": "cancel"}
    ).json()
    assert out["status"] == "accepted"
    art = owner.get(f"/artifacts/{story['id']}", 200).json()
    assert art["status"] == "cancelled" and art["current_version"] == 1
    assert _links(owner, project) == []
    history = owner.get(f"/artifacts/{story['id']}/history", 200).json()
    assert any("Odłączono" in h["summary"] for h in history)


def test_tylko_odlacz_zostawia_status(owner, project, story, missing):  # noqa: F811
    owner.post(f"/proposals/{missing['proposal']['id']}/missing-decision", 200, json={"decision": "unlink"})
    assert owner.get(f"/artifacts/{story['id']}", 200).json()["status"] == "handed_over"
    assert _links(owner, project) == []
    assert owner.post(f"/projects/{project['id']}/integrations/check", 200).json()["created"] == 0


def test_utworz_ponownie_w_jirze(owner, project, story, missing):  # noqa: F811
    owner.post(f"/proposals/{missing['proposal']['id']}/missing-decision", 200, json={"decision": "recreate"})
    assert run_outbox() == 1
    [link] = _links(owner, project)
    assert link["external_id"] != missing["link"]["external_id"] and link["sync_status"] == "synced"


def test_odrzucona_propozycja_nie_wraca(owner, project, missing):
    owner.post(f"/proposals/{missing['proposal']['id']}/reject", 200, json={"reason": "zostawiam"})
    result = owner.post(f"/projects/{project['id']}/integrations/check", 200).json()
    assert result["created"] == 0 and result["rejected"] == 1
    [link] = _links(owner, project)
    assert link["sync_status"] == "missing"


def test_usuniecie_zgloszenia_wycofuje_czekajaca_propozycje(owner, project):
    """Uwaga z testu HIPO: propozycja z zaimportowanego zgłoszenia znika, gdy zgłoszenie usunięto w Jirze."""
    owner.post(f"/projects/{project['id']}/integrations/jira/fetch", 200, json={})
    before = _proposals(owner, project, status="pending")
    assert before
    gone = before[0]["external_ref"]["external_id"]
    owner.post(f"/projects/{project['id']}/integrations/jira/simulation/remote-delete", 204, json={"external_id": gone})
    result = owner.post(f"/projects/{project['id']}/integrations/check", 200).json()
    assert result["withdrawn"] == 1
    pending = _proposals(owner, project, status="pending")
    assert [p["external_ref"]["external_id"] for p in pending] == [p["external_ref"]["external_id"] for p in before[1:]]
    # Ponowne pobranie nie przywraca usuniętego zgłoszenia i nic więcej nie wycofuje.
    again = owner.post(f"/projects/{project['id']}/integrations/jira/fetch", 200, json={}).json()
    assert again["withdrawn"] == 0 and again["created"] == 0


def test_pytania_do_storki_o_statusie_koncowym_zablokowane(owner, story):  # noqa: F811
    """Uwaga z testu HIPO: w storkach anulowanych, przekazanych i wstrzymanych nie dodajemy pytań do biznesu."""
    assert owner.get(f"/artifacts/{story['id']}", 200).json()["status"] == "approved"
    body = {"text": "Czy to nadal aktualne?", "addressees": [], "priority": "sredni"}
    owner.post(f"/artifacts/{story['id']}/questions", 201, json=body)  # zatwierdzona: wolno
    owner.post(f"/artifacts/{story['id']}/status", 200, json={"status": "on_hold"})
    r = owner.post(f"/artifacts/{story['id']}/questions", 409, json=body)
    assert "nowych pytań" in r.json()["detail"]
    owner.post(f"/artifacts/{story['id']}/status", 200, json={"status": "in_analysis"})
    owner.post(f"/artifacts/{story['id']}/questions", 201, json=body)
