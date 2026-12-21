"""Iteracja 14 (ADR-30): integracje przez skrzynkę propozycji, outbox wysyłki z ponawianiem, strona Confluence jako
źródło i publikacja „co i gdzie” (uwaga 122). Symulacja bez opóźnień; kolejkę wysyłki wykonuje test (`run_outbox`)."""

from datetime import timedelta

import pytest
from sqlalchemy import select, update

from app.db import SessionLocal, utcnow
from app.models import AiOperation, IntegrationOutbox, MockExternalRecord
from app.services import outbox

AC = ["Dane osobowe są uzupełniane z danych banku.", "Numer PESEL jest walidowany (11 cyfr, suma kontrolna)."]
ANALYST = "analityk@bank.example.com"


def run_outbox() -> int:
    with SessionLocal.begin() as s:
        return outbox.run_due(s)


def make_due() -> None:
    """Czas mija: zadania czekające na kolejną próbę są już do wykonania."""
    with SessionLocal.begin() as s:
        s.execute(update(IntegrationOutbox).values(next_attempt_at=utcnow() - timedelta(seconds=1)))


@pytest.fixture
def story(make_artifact, process):
    return make_artifact(
        "A-02",
        title="Dane osobowe Wnioskodawcy",
        body="<p>Jako Wnioskodawca chcę mieć dane uzupełnione automatycznie.</p>",
        attributes={"acceptance_criteria": AC},
        status="approved",
        step_id=process["steps"][0]["id"],
    )


@pytest.fixture
def mapping(owner, project, process):
    """Słownik kroków: etykieta „scoring” → krok S3 (lider zespołu)."""
    return owner.put(
        f"/projects/{project['id']}/integrations/settings",
        200,
        json={"step_mapping": [{"match": "Scoring", "step_id": process["steps"][2]["id"]}]},
    ).json()


def _proposals(api, project, **params):
    return api.get(f"/projects/{project['id']}/proposals", 200, params=params).json()


def _links(api, project):
    return api.get(f"/projects/{project['id']}/integrations/links", 200).json()


def _sent_story(owner, project, story):
    job = owner.post(f"/artifacts/{story['id']}/integrations/jira/send", 202, json={}).json()
    assert job["status"] == "queued"
    assert run_outbox() == 1
    [link] = _links(owner, project)
    return link


# ---------------------------------------------------------------- ustawienia integracji projektu


def test_ustawienia_integracji_zmienia_lider(owner, as_user, add_member, project, process, workspace):
    s = owner.get(f"/projects/{project['id']}/integrations/settings", 200).json()
    assert s["jira_issue_types"] == ["Story"] and s["confluence_space"] == "KRED" and s["can_edit"] is True
    assert "Błąd" in s["issue_types_available"]

    add_member(ANALYST, "analyst")
    analyst = as_user(ANALYST)
    assert analyst.get(f"/projects/{project['id']}/integrations/settings", 200).json()["can_edit"] is False
    resp = analyst.put(f"/projects/{project['id']}/integrations/settings", 403, json={})
    assert "lider zespołu" in resp.json()["detail"]

    bad = {"step_mapping": [{"match": "x", "step_id": workspace["id"]}]}
    assert "krok" in owner.put(f"/projects/{project['id']}/integrations/settings", 422, json=bad).json()["detail"]
    owner.put(f"/projects/{project['id']}/integrations/settings", 422, json={"jira_issue_types": ["Inne"]})

    saved = owner.put(
        f"/projects/{project['id']}/integrations/settings",
        200,
        json={
            "jira_issue_types": ["Story", "Błąd"],
            "step_mapping": [{"match": " Scoring ", "step_id": process["steps"][2]["id"]}],
            "confluence_space": "KRED",
            "confluence_parent_id": "98340",
            "confluence_parent_title": "Analiza — Analyst Workbench",
        },
    ).json()
    assert saved["step_mapping"] == [{"match": "scoring", "step_id": process["steps"][2]["id"]}]
    audit = owner.get(f"/workspaces/{workspace['id']}/audit", 200).json()
    assert any(e["action"] == "integration.settings_changed" and "Analiza" in e["summary"] for e in audit)


# ---------------------------------------------------------------- I-1, I-2: Jira → propozycje storek


def test_pobierz_z_jiry_tworzy_propozycje_storek(owner, project, process, mapping, workspace):
    result = owner.post(f"/projects/{project['id']}/integrations/jira/fetch", 200, json={}).json()
    # Story: KRED-118, 131, 147, 148; epik, zadanie i błąd pominięte filtrem (Z14-3).
    assert result["created"] == 4 and result["other_type"] == 3 and result["without_step"] == 3

    items = _proposals(owner, project, origin="integration")
    assert {p["ref"] for p in items} == {"KRED-118", "KRED-131", "KRED-147", "KRED-148"}
    p131 = next(p for p in items if p["ref"] == "KRED-131")
    assert p131["operation_id"] is None and p131["citations"] == []
    assert p131["source_title"] == "Jira KRED-131"
    assert p131["external_ref"]["url"].endswith("/browse/KRED-131")
    assert p131["step_id"] == process["steps"][2]["id"]  # etykieta „scoring” → S3 (skrypt)
    assert p131["payload"]["step_match"]["match"] == "scoring"
    p118 = next(p for p in items if p["ref"] == "KRED-118")
    assert len(p118["payload"]["acceptance_criteria"]) == 4 and p118["step_id"] is None
    assert _proposals(owner, project, origin="ai") == []
    assert len(_proposals(owner, project, system="jira")) == 4
    assert owner.get(f"/projects/{project['id']}/proposals/count", 200).json() == 4

    # Drugie pobranie nie dubluje propozycji czekających na decyzję.
    again = owner.post(f"/projects/{project['id']}/integrations/jira/fetch", 200, json={}).json()
    assert again["created"] == 0 and again["pending"] == 4

    # Błędy filtrem: jedna propozycja więcej.
    bugs = owner.post(f"/projects/{project['id']}/integrations/jira/fetch", 200, json={"issue_types": ["Błąd"]})
    assert bugs.json()["created"] == 1

    audit = owner.get(f"/workspaces/{workspace['id']}/audit", 200).json()
    assert any(e["action"] == "integration.proposals_created" and "4 propozycji" in e["summary"] for e in audit)
    with SessionLocal() as s:
        assert s.scalar(select(AiOperation.id)) is None  # „Zużycie AI” liczy tylko AI (Z14-6)


def test_przyjecie_propozycji_z_jiry_tworzy_storke_z_powiazaniem(owner, project, process, mapping):
    owner.post(f"/projects/{project['id']}/integrations/jira/fetch", 200, json={})
    items = {p["ref"]: p for p in _proposals(owner, project)}

    # Bez dopasowanego kroku: analityk wybiera krok przy akceptacji.
    resp = owner.post(f"/proposals/{items['KRED-147']['id']}/accept", 422)
    assert "krok procesu" in resp.json()["detail"]
    owner.post(f"/proposals/{items['KRED-147']['id']}/accept", 200, json={"step_id": process["steps"][0]["id"]})

    done = owner.post(f"/proposals/{items['KRED-131']['id']}/accept", 200).json()
    assert done["status"] == "accepted" and done["result_artifact_key"] == "KRED-131"
    art = owner.get(f"/artifacts/{done['result_artifact_id']}", 200).json()
    assert art["step_id"] == process["steps"][2]["id"]
    assert art["title"] == items["KRED-131"]["payload"]["title"]
    versions = owner.get(f"/artifacts/{art['id']}/versions", 200).json()
    assert versions[-1]["origin"] == "import" and "skrzynki propozycji" in versions[-1]["change_note"]

    links = {link["external_id"]: link for link in _links(owner, project)}
    assert links["KRED-131"]["sync_status"] == "synced" and links["KRED-131"]["direction"] == "inbound"
    assert links["KRED-147"]["sync_status"] == "synced"

    prov = owner.get(f"/artifacts/{art['id']}/provenance", 200).json()
    assert prov[0]["origin"] == "integration" and prov[0]["operation"] is None
    assert prov[0]["external_ref"]["external_id"] == "KRED-131"

    # Powiązane zgłoszenia nie wracają przy kolejnym pobraniu.
    again = owner.post(f"/projects/{project['id']}/integrations/jira/fetch", 200, json={}).json()
    assert again["linked"] == 2 and again["created"] == 0


def test_poprawiona_propozycja_z_jiry_pokazuje_zmiany_w_awb(owner, project, process):
    owner.post(f"/projects/{project['id']}/integrations/jira/fetch", 200, json={})
    p = next(p for p in _proposals(owner, project) if p["ref"] == "KRED-148")
    owner.post(
        f"/proposals/{p['id']}/accept",
        200,
        json={
            "step_id": process["steps"][0]["id"],
            "key": "A-20",
            "payload": {"title": "Status wniosku dla infolinii"},
        },
    )
    [link] = _links(owner, project)
    assert link["artifact"]["key"] == "A-20"
    assert link["sync_status"] == "local_changes"  # poprawka w AWB — do wysłania do Jiry


def test_odrzucona_propozycja_nie_wraca_dopoki_zgloszenie_sie_nie_zmieni(owner, project):
    owner.post(f"/projects/{project['id']}/integrations/jira/fetch", 200, json={})
    p = next(p for p in _proposals(owner, project) if p["ref"] == "KRED-147")
    owner.post(f"/proposals/{p['id']}/reject", 200, json={"reason": "poza zakresem"})
    assert owner.post(f"/projects/{project['id']}/integrations/jira/fetch", 200, json={}).json()["rejected"] == 1
    owner.post(
        f"/projects/{project['id']}/integrations/jira/simulation/remote-change", 200, json={"external_id": "KRED-147"}
    )
    assert owner.post(f"/projects/{project['id']}/integrations/jira/fetch", 200, json={}).json()["created"] == 1


# ---------------------------------------------------------------- I-3, I-4: zmiany i konflikty


def test_zmiana_w_jirze_jako_propozycja_aktualizacji(owner, project, story):
    _sent_story(owner, project, story)
    owner.post(
        f"/projects/{project['id']}/integrations/jira/simulation/remote-change", 200, json={"external_id": "KRED-150"}
    )
    result = owner.post(f"/projects/{project['id']}/integrations/check", 200).json()
    assert result["created"] == 1 and result["conflicts"] == 0
    # Jedna propozycja na powiązanie i wersję — drugie sprawdzenie nic nie dokłada.
    assert owner.post(f"/projects/{project['id']}/integrations/check", 200).json()["pending"] == 1

    [p] = _proposals(owner, project)
    assert p["kind"] == "update_artifact" and p["target"]["key"] == "A-02"
    assert p["payload"]["conflict"] is False
    assert p["payload"]["acceptance_criteria"][-1] == "Dokument tożsamości klienta musi być ważny."
    assert {d["field"] for d in p["payload"]["diff"]} == {"acceptance_criteria"}

    owner.post(f"/proposals/{p['id']}/accept", 200)
    art = owner.get(f"/artifacts/{story['id']}", 200).json()
    assert art["current_version"] == 2
    assert art["attributes"]["acceptance_criteria"][-1] == "Dokument tożsamości klienta musi być ważny."
    assert art["body"] == story["body"]
    [link] = _links(owner, project)
    assert link["sync_status"] == "synced"
    assert link["history"][0]["label"] == "przyjęto zmiany do AWB"
    assert owner.post(f"/projects/{project['id']}/integrations/check", 200).json()["created"] == 0


def test_nowsza_zmiana_zastepuje_czekajaca_propozycje(owner, project, story, process):
    _sent_story(owner, project, story)
    change = f"/projects/{project['id']}/integrations/jira/simulation/remote-change"
    owner.post(change, 200, json={"external_id": "KRED-150"})
    owner.post(f"/projects/{project['id']}/integrations/check", 200)
    # Zmiana treści po stronie Jiry (nowy tytuł) — nowa wersja w systemie.
    with SessionLocal.begin() as s:
        rec = s.scalar(select(MockExternalRecord).where(MockExternalRecord.external_id == "KRED-150"))
        data = {**rec.data, "fields": {**rec.data["fields"], "summary": "Dane osobowe — nowy tytuł z Jiry"}}
        rec.data, rec.revision = data, rec.revision + 1
    owner.post(f"/projects/{project['id']}/integrations/check", 200)
    old, new = _proposals(owner, project, all_statuses=True)
    assert old["status"] == "superseded" and "nowsza wersja" in old["decision_note"]
    assert new["status"] == "pending" and new["payload"]["title"] == "Dane osobowe — nowy tytuł z Jiry"


def test_konflikt_zostaw_wersje_awb_i_wyslij(owner, project, story, workspace):
    _sent_story(owner, project, story)
    owner.post(
        f"/projects/{project['id']}/integrations/jira/simulation/remote-change", 200, json={"external_id": "KRED-150"}
    )
    owner.patch(f"/artifacts/{story['id']}", 200, json={"title": "Dane osobowe Wnioskodawcy z banku"})
    assert owner.post(f"/projects/{project['id']}/integrations/check", 200).json()["conflicts"] == 1
    [p] = _proposals(owner, project)
    assert p["payload"]["conflict"] is True
    assert p["target"]["title"] == "Dane osobowe Wnioskodawcy z banku"  # wersja AWB obok wersji z Jiry

    decided = owner.post(f"/proposals/{p['id']}/keep-awb", 200).json()
    assert decided["status"] == "rejected" and "wersję AWB" in decided["decision_note"]
    [link] = _links(owner, project)
    assert link["pending_job"]["status"] == "queued" and link["pending_job"]["force"] is True

    assert run_outbox() == 1
    [link] = _links(owner, project)
    assert link["sync_status"] == "synced" and link["pending_job"] is None
    issue = owner.get(f"/projects/{project['id']}/integrations/jira/items/KRED-150", 200).json()
    assert issue["title"] == "Dane osobowe Wnioskodawcy z banku" and issue["acceptance_criteria"] == AC
    audit = owner.get(f"/workspaces/{workspace['id']}/audit", 200).json()
    assert any(
        e["action"] == "integration.conflict_resolved" and "zostawiono wersję AWB" in e["summary"] for e in audit
    )


def test_konflikt_popraw_i_akceptuj_trafia_do_awb_i_do_jiry(owner, project, story):
    _sent_story(owner, project, story)
    owner.post(
        f"/projects/{project['id']}/integrations/jira/simulation/remote-change", 200, json={"external_id": "KRED-150"}
    )
    owner.patch(f"/artifacts/{story['id']}", 200, json={"title": "Dane osobowe Wnioskodawcy z banku"})
    owner.post(f"/projects/{project['id']}/integrations/check", 200)
    [p] = _proposals(owner, project)
    merged = [*AC, "Dokument tożsamości klienta musi być ważny."]
    owner.post(
        f"/proposals/{p['id']}/accept",
        200,
        json={"payload": {"title": "Dane osobowe Wnioskodawcy z banku", "acceptance_criteria": merged}},
    )
    art = owner.get(f"/artifacts/{story['id']}", 200).json()
    assert art["title"] == "Dane osobowe Wnioskodawcy z banku"
    assert art["attributes"]["acceptance_criteria"] == merged
    [link] = _links(owner, project)
    assert link["sync_status"] == "local_changes" and link["pending_job"]["status"] == "queued"
    run_outbox()
    [link] = _links(owner, project)
    assert link["sync_status"] == "synced"


def test_propozycja_nieaktualna_gdy_awb_zmienione_po_jej_powstaniu(owner, project, story):
    _sent_story(owner, project, story)
    owner.post(
        f"/projects/{project['id']}/integrations/jira/simulation/remote-change", 200, json={"external_id": "KRED-150"}
    )
    owner.post(f"/projects/{project['id']}/integrations/check", 200)
    [p] = _proposals(owner, project)
    owner.patch(f"/artifacts/{story['id']}", 200, json={"title": "Nowy tytuł w AWB"})
    assert owner.post(f"/proposals/{p['id']}/accept", 200).json()["status"] == "superseded"


# ---------------------------------------------------------------- I-6: outbox z ponawianiem


def test_wysylka_przez_kolejke_przekazuje_storke(owner, project, story, workspace):
    job = owner.post(f"/artifacts/{story['id']}/integrations/jira/send", 202, json={}).json()
    assert job["subject_label"].startswith("A-02") and job["max_attempts"] == 5
    # Drugie zlecenie tej samej storki nie dubluje zadania.
    assert owner.post(f"/artifacts/{story['id']}/integrations/jira/send", 202, json={}).json()["id"] == job["id"]
    assert owner.get(f"/artifacts/{story['id']}", 200).json()["status"] == "approved"  # jeszcze nie wysłane

    run_outbox()
    [sent] = owner.get(f"/projects/{project['id']}/integrations/outbox", 200).json()
    assert sent["status"] == "sent" and sent["result_external_id"] == "KRED-150" and sent["attempts"] == 1
    assert owner.get(f"/artifacts/{story['id']}", 200).json()["status"] == "handed_over"
    audit = [e["action"] for e in owner.get(f"/workspaces/{workspace['id']}/audit", 200).json()]
    assert "integration.queued" in audit and "integration.pushed" in audit


def test_awaria_ponawianie_i_reczne_ponowienie(owner, project, story, workspace):
    outage = f"/projects/{project['id']}/integrations/jira/simulation/outage"
    owner.put(outage, 200, json={"enabled": True})
    owner.post(f"/artifacts/{story['id']}/integrations/jira/send", 202, json={})
    run_outbox()
    [job] = owner.get(f"/projects/{project['id']}/integrations/outbox", 200).json()
    assert job["status"] == "retrying" and job["attempts"] == 1
    assert "nie odpowiada" in job["last_error"]
    assert run_outbox() == 0  # kolejna próba dopiero za minutę

    for attempt in (2, 3, 4):
        make_due()
        run_outbox()
        [job] = owner.get(f"/projects/{project['id']}/integrations/outbox", 200).json()
        assert job["status"] == "retrying" and job["attempts"] == attempt
    make_due()
    run_outbox()
    [job] = owner.get(f"/projects/{project['id']}/integrations/outbox", 200).json()
    assert job["status"] == "failed" and job["attempts"] == 5 and job["next_attempt_at"] is None
    audit = owner.get(f"/workspaces/{workspace['id']}/audit", 200).json()
    failed = [e for e in audit if e["action"] == "integration.failed"]
    assert len(failed) == 5 and "próba 5 z 5" in failed[0]["summary"] and failed[0]["actor_type"] == "system"

    owner.put(outage, 200, json={"enabled": False})
    owner.post(f"/integrations/outbox/{job['id']}/retry", 200)
    run_outbox()
    [job] = owner.get(f"/projects/{project['id']}/integrations/outbox", 200).json()
    assert job["status"] == "sent"
    assert owner.get(f"/artifacts/{story['id']}", 200).json()["status"] == "handed_over"


def test_odrzucenie_przez_system_bez_ponawiania(owner, project, make_artifact):
    long = make_artifact("A-10", title="T" * 300, status="approved")
    owner.post(f"/artifacts/{long['id']}/integrations/jira/send", 202, json={})
    run_outbox()
    [job] = owner.get(f"/projects/{project['id']}/integrations/outbox", 200).json()
    assert job["status"] == "failed" and job["attempts"] == 1 and "255" in job["last_error"]
    assert owner.get(f"/artifacts/{long['id']}", 200).json()["status"] == "approved"


def test_wysylka_tylko_zatwierdzonych_storek(owner, make_artifact):
    draft = make_artifact("A-09", title="Szkic")
    assert (
        "zatwierdzone" in owner.post(f"/artifacts/{draft['id']}/integrations/jira/send", 409, json={}).json()["detail"]
    )
    rule = make_artifact("R-09", type="rule", title="Reguła")
    owner.post(f"/artifacts/{rule['id']}/integrations/jira/send", 422, json={})


def test_zmiany_w_jirze_zatrzymuja_zwykla_wysylke(owner, project, story):
    link = _sent_story(owner, project, story)
    owner.post(
        f"/projects/{project['id']}/integrations/jira/simulation/remote-change", 200, json={"external_id": "KRED-150"}
    )
    owner.patch(f"/artifacts/{story['id']}", 200, json={"title": "Nowy tytuł"})
    owner.post(f"/integrations/links/{link['id']}/send", 202, json={})
    run_outbox()
    job = owner.get(f"/projects/{project['id']}/integrations/outbox", 200).json()[0]
    assert job["status"] == "failed" and "skrzynce propozycji" in job["last_error"]


def test_uprawnienia_kolejki(owner, as_user, add_member, project, story):
    add_member("czytelnik@bank.example.com", "viewer")
    viewer = as_user("czytelnik@bank.example.com")
    viewer.post(f"/artifacts/{story['id']}/integrations/jira/send", 403, json={})
    viewer.post(f"/projects/{project['id']}/integrations/jira/fetch", 403, json={})
    viewer.post(f"/projects/{project['id']}/integrations/check", 403)
    viewer.get(f"/projects/{project['id']}/integrations/outbox", 200)
    as_user("obcy@bank.example.com").get(f"/projects/{project['id']}/integrations/outbox", 404)


# ---------------------------------------------------------------- I-7: publikacja „co i gdzie” (uwaga 122)


def test_miejsca_publikacji(owner, project):
    spaces = owner.get(f"/projects/{project['id']}/integrations/confluence/spaces", 200).json()
    assert {s["key"] for s in spaces} >= {"KRED", "ARCH"}
    pages = owner.get(f"/projects/{project['id']}/integrations/confluence/spaces/ARCH/pages", 200).json()
    assert {p["title"] for p in pages} == {"Architektura IT — strona główna", "Wymagania od zespołów analitycznych"}


def test_zestawienie_storek_pod_wybrana_strona(owner, project, story, make_artifact, process):
    other = make_artifact("A-03", title="Zgoda marketingowa", step_id=process["steps"][1]["id"])
    body = {
        "subject": "collection",
        "kind": "stories",
        "artifact_ids": [other["id"], story["id"]],
        "space": "ARCH",
        "parent_id": "98510",
        "parent_title": "Wymagania od zespołów analitycznych",
    }
    job = owner.post(f"/projects/{project['id']}/integrations/confluence/publications", 202, json=body).json()
    assert job["space"] == "ARCH" and "Wymagania od zespołów" in job["subject_label"]
    run_outbox()
    [link] = _links(owner, project)
    assert link["subject_type"] == "collection" and link["container"] == "ARCH"
    assert link["sync_status"] == "synced"
    assert link["subject_label"] == "Zestawienie storek — Cyfrowy kredyt gotówkowy (2)"
    with SessionLocal() as s:
        rec = s.scalar(select(MockExternalRecord).where(MockExternalRecord.external_id == link["external_id"]))
        assert rec.project_key == "ARCH"
        assert rec.data["ancestors"][-1]["title"] == "Wymagania od zespołów analitycznych"
        html = rec.data["body"]["storage"]["value"]
        assert html.index("A-02") < html.index("A-03") and "Numer PESEL" in html

    # Ten sam zestaw (inna kolejność) aktualizuje tę samą stronę.
    owner.patch(f"/artifacts/{other['id']}", 200, json={"title": "Zgoda marketingowa (opcjonalna)"})
    body["artifact_ids"] = [story["id"], other["id"]]
    owner.post(f"/projects/{project['id']}/integrations/confluence/publications", 202, json=body)
    run_outbox()
    [link2] = _links(owner, project)
    assert link2["external_id"] == link["external_id"] and link2["sync_status"] == "synced"


def test_publikacja_w_domyslnym_miejscu_z_ustawien(owner, project, process):
    owner.put(
        f"/projects/{project['id']}/integrations/settings",
        200,
        json={"confluence_parent_id": "98340", "confluence_parent_title": "Analiza — Analyst Workbench"},
    )
    owner.post(
        f"/projects/{project['id']}/integrations/confluence/publications", 202, json={"subject": "question_register"}
    )
    owner.post(
        f"/projects/{project['id']}/integrations/confluence/publications",
        202,
        json={"subject": "process_spec", "process_id": process["id"]},
    )
    assert run_outbox() == 2
    links = _links(owner, project)
    assert {link["subject_type"] for link in links} == {"question_register", "process_spec"}
    with SessionLocal() as s:
        for link in links:
            rec = s.scalar(select(MockExternalRecord).where(MockExternalRecord.external_id == link["external_id"]))
            assert rec.data["ancestors"][-1]["title"] == "Analiza — Analyst Workbench"


def test_zestawienie_biblioteki_i_walidacja(owner, project, story, make_artifact):
    rule = make_artifact("R-01", type="rule", title="Minimalny wiek 18 lat")
    url = f"/projects/{project['id']}/integrations/confluence/publications"
    owner.post(url, 422, json={"subject": "collection", "kind": "stories", "artifact_ids": []})
    owner.post(url, 422, json={"subject": "collection", "kind": "stories", "artifact_ids": [rule["id"]]})
    owner.post(url, 422, json={"subject": "collection", "kind": "library", "artifact_ids": [story["id"]]})
    owner.post(url, 422, json={"subject": "process_spec"})
    job = owner.post(
        url, 202, json={"subject": "collection", "kind": "library", "artifact_ids": [rule["id"]], "title": "Reguły"}
    ).json()
    run_outbox()
    [link] = _links(owner, project)
    assert link["subject_label"] == "Reguły (1)" and job["parent_title"] is None


# ---------------------------------------------------------------- I-5: strona Confluence jako źródło


def test_strona_confluence_jako_zrodlo(owner, project, process):
    src = owner.post(
        f"/projects/{project['id']}/sources/confluence", 201, json={"page_id": "98315", "process_id": process["id"]}
    ).json()
    assert src["kind"] == "document" and src["title"] == "Notatka z komitetu produktowego 11.12.2026"
    assert src["meta"]["confluence"]["page_id"] == "98315" and src["meta"]["confluence"]["revision"] == 2
    assert src["meta"]["origin_ref"] == "confluence:98315"
    detail = owner.get(f"/sources/{src['id']}", 200).json()
    texts = " ".join(f["text"] for f in detail["fragments"])
    assert "60 000 zł" in texts and "<" not in texts
    # Ta sama wersja strony drugi raz — jak każdy duplikat źródła (bez propozycji: to samo źródło).
    again = owner.post(f"/projects/{project['id']}/sources/confluence", 201, json={"page_id": "98315"}).json()
    assert again["id"] == src["id"] and again["meta"]["confluence"]["page_id"] == "98315"
    owner.post(f"/projects/{project['id']}/sources/confluence", 404, json={"page_id": "11111"})

    # Ekstrakcja działa jak dla wgranego dokumentu.
    op = owner.post(f"/sources/{src['id']}/extract", 202, json={}).json()
    assert op["status"] == "queued"


# ---------------------------------------------------------------- dane przykładowe


def test_demo_integracji_od_startu(as_user):
    """Dane demo (ADR-30): ustawienia integracji, storki z Jiry w skrzynce i powiązanie A-02 ze zmianami w Jirze."""
    from app.seed.kredyt import seed

    with SessionLocal.begin() as s:
        seed(s, ai_demo=True)
    with SessionLocal.begin() as s:
        seed(s, ai_demo=True)  # idempotentnie
    lead = as_user("lider@bank.example.com")
    ws = lead.get("/me", 200).json()["workspaces"][0]
    pid = lead.get(f"/workspaces/{ws['id']}/projects", 200).json()[0]["id"]

    settings = lead.get(f"/projects/{pid}/integrations/settings", 200).json()
    assert settings["step_mapping"][0]["match"] == "scoring"
    assert settings["confluence_parent_title"] == "Analiza — Analyst Workbench"

    from_jira = lead.get(f"/projects/{pid}/proposals", 200, params={"origin": "integration"}).json()
    assert {p["ref"] for p in from_jira} == {"KRED-131", "KRED-147", "KRED-148"}
    assert next(p for p in from_jira if p["ref"] == "KRED-131")["step_id"] is not None
    [link] = lead.get(f"/projects/{pid}/integrations/links", 200).json()
    assert link["artifact"]["key"] == "A-02" and link["sync_status"] == "remote_changes"
    # Zużycie AI bez zmian — propozycje z integracji nie są operacjami AI.
    assert lead.get(f"/projects/{pid}/ai-usage", 200).json()["totals"]["operations"] == 2
