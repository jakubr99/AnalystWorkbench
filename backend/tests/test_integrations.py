"""Integracje (ADR-21): symulacja Jiry, Confluence i Teams, przekazywanie, import i stan synchronizacji."""

from pathlib import Path

import pytest

from app.config import get_settings
from app.integrations.transcripts import parse

REPO = Path(__file__).resolve().parents[2]
EXAMPLES = REPO / "examples" / "kredyt-gotowkowy" / "transkrypty"
MOCK_TEAMS = REPO / "backend" / "app" / "integrations" / "mock_data" / "teams"

AC = ["Dane osobowe są uzupełniane z danych banku.", "Numer PESEL jest walidowany (11 cyfr, suma kontrolna)."]


@pytest.fixture
def story(make_artifact, process):
    """Zatwierdzona storka w kroku S1 — gotowa do przekazania do Jiry."""
    return make_artifact(
        "A-02",
        title="Dane osobowe Wnioskodawcy",
        body="<p>Jako Wnioskodawca chcę mieć dane uzupełnione automatycznie.</p>",
        attributes={"acceptance_criteria": AC},
        status="approved",
        step_id=process["steps"][0]["id"],
    )


@pytest.fixture
def settings():
    s = get_settings()
    before = (s.integrations_mode, s.integrations_mock_failure_rate)
    yield s
    s.integrations_mode, s.integrations_mock_failure_rate = before


def _links(api, project):
    return api.get(f"/projects/{project['id']}/integrations/links", 200).json()


# ---------------------------------------------------------------- transkrypty


def test_transkrypty_zgodne_z_przykladami():
    """Symulacja Teams korzysta z kopii transkryptów — musi być identyczna z examples/."""
    names = sorted(p.name for p in EXAMPLES.iterdir() if p.name[0].isdigit())
    assert len(names) == 6
    assert names == sorted(p.name for p in MOCK_TEAMS.iterdir())
    for name in names:
        assert (EXAMPLES / name).read_bytes() == (MOCK_TEAMS / name).read_bytes(), name


@pytest.mark.parametrize("name", sorted(p.name for p in MOCK_TEAMS.iterdir()))
def test_transkrypt_dzieli_sie_na_wypowiedzi(name):
    segments = parse(name, (MOCK_TEAMS / name).read_text(encoding="utf-8"))
    assert len(segments) >= 15
    assert all(s.speaker and s.text and len(s.start) == 8 for s in segments)
    assert not any("<v" in s.text or "-->" in s.text for s in segments)


# ---------------------------------------------------------------- przegląd i podgląd


def test_przeglad_systemow_i_lista_zgloszen(owner, project):
    data = owner.get(f"/projects/{project['id']}/integrations", 200).json()
    assert data["mode"] == "mock"
    assert {s["system"]: (s["simulated"], s["available"]) for s in data["systems"]} == {
        "jira": (True, True),
        "confluence": (True, True),
        "teams": (True, True),
    }
    issues = owner.get(f"/projects/{project['id']}/integrations/jira/items", 200).json()
    keys = [i["external_id"] for i in issues]
    assert {"KRED-100", "KRED-118", "KRED-142", "KRED-147"} <= set(keys)
    kred118 = next(i for i in issues if i["external_id"] == "KRED-118")
    assert kred118["status"] == "Do zrobienia" and kred118["fields"]["sprint"] == "Sprint 7"
    assert len(kred118["acceptance_criteria"]) == 4

    pages = owner.get(f"/projects/{project['id']}/integrations/confluence/items", 200).json()
    assert any(p["title"].startswith("Notatka z komitetu") for p in pages)


def test_podglad_nagrania_teams_i_pobranie_pliku(owner, project):
    meetings = owner.get(f"/projects/{project['id']}/integrations/teams/items", 200).json()
    assert len(meetings) == 6
    detail = owner.get(f"/projects/{project['id']}/integrations/teams/items/mtg-20261204-ryzyko", 200).json()
    assert detail["detail"]["format"] == "srt"
    assert detail["detail"]["segments"][0]["speaker"] == "Paweł Krawczyk"
    resp = owner.get(f"/projects/{project['id']}/integrations/teams/items/mtg-20261202-kanal/file", 200)
    assert resp.text.startswith("WEBVTT") and "attachment" in resp.headers["content-disposition"]
    owner.post(f"/projects/{project['id']}/integrations/teams/items/mtg-20261202-kanal/import", 409, json={})


# ---------------------------------------------------------------- AWB → Jira


def test_przekazanie_storki_do_jiry(owner, project, workspace, story):
    link = owner.post(f"/artifacts/{story['id']}/integrations/jira/push", 200, json={}).json()
    assert link["external_id"] == "KRED-150"
    assert link["sync_status"] == "synced" and link["simulated"] is True
    assert link["remote_status"] == "Do zrobienia"
    assert owner.get(f"/artifacts/{story['id']}", 200).json()["status"] == "handed_over"

    issue = owner.get(f"/projects/{project['id']}/integrations/jira/items/KRED-150", 200).json()
    assert issue["title"] == "Dane osobowe Wnioskodawcy"
    assert issue["acceptance_criteria"] == AC
    assert "awb-A-02" in issue["fields"]["labels"]
    assert issue["linked"]["artifact"]["key"] == "A-02"

    history = owner.get(f"/workspaces/{workspace['id']}/audit", 200).json()
    summaries = [e["summary"] for e in history]
    assert "Przekazano A-02 do Jiry jako KRED-150 (symulacja)" in summaries
    assert any("przekazana do realizacji" in s for s in summaries)


def test_do_jiry_tylko_zatwierdzone_storki(owner, make_artifact):
    draft = make_artifact("A-09", title="Szkic")
    resp = owner.post(f"/artifacts/{draft['id']}/integrations/jira/push", 409, json={})
    assert "zatwierdzone" in resp.json()["detail"]
    rule = make_artifact("R-09", type="rule", title="Reguła")
    owner.post(f"/artifacts/{rule['id']}/integrations/jira/push", 422, json={})


def test_jira_odrzuca_za_dlugi_tytul(owner, make_artifact):
    long = make_artifact("A-10", title="T" * 300, status="approved")
    resp = owner.post(f"/artifacts/{long['id']}/integrations/jira/push", 422, json={})
    assert "255" in resp.json()["detail"]
    assert owner.get(f"/artifacts/{long['id']}", 200).json()["status"] == "approved"


def test_zmiany_w_awb_wysylane_do_jiry(owner, project, story):
    owner.post(f"/artifacts/{story['id']}/integrations/jira/push", 200, json={})
    owner.patch(
        f"/artifacts/{story['id']}", 200, json={"attributes": {"acceptance_criteria": [*AC, "Adres jest edytowalny."]}}
    )
    [link] = _links(owner, project)
    assert link["sync_status"] == "local_changes"
    assert link["diff"][0]["field"] == "acceptance_criteria"

    pushed = owner.post(f"/integrations/links/{link['id']}/push", 200, json={}).json()
    assert pushed["sync_status"] == "synced"
    issue = owner.get(f"/projects/{project['id']}/integrations/jira/items/KRED-150", 200).json()
    assert issue["acceptance_criteria"][-1] == "Adres jest edytowalny."
    assert "wersja 2" in issue["detail"]["comments"][-1]["body"]


def test_zmiany_w_jirze_przyjmowane_do_awb(owner, project, story):
    owner.post(f"/artifacts/{story['id']}/integrations/jira/push", 200, json={})
    changed = owner.post(
        f"/projects/{project['id']}/integrations/jira/simulation/remote-change", 200, json={"external_id": "KRED-150"}
    ).json()
    assert changed["status"] == "W toku" and changed["fields"]["sprint"] == "Sprint 8"

    [link] = _links(owner, project)
    assert link["sync_status"] == "remote_changes"
    assert link["remote_status"] == "W toku"
    assert "Dokument tożsamości" in link["diff"][0]["remote"]

    pulled = owner.post(f"/integrations/links/{link['id']}/pull", 200, json={}).json()
    assert pulled["sync_status"] == "synced"
    art = owner.get(f"/artifacts/{story['id']}", 200).json()
    assert art["current_version"] == 2
    assert art["attributes"]["acceptance_criteria"][-1] == "Dokument tożsamości klienta musi być ważny."
    assert art["body"] == story["body"]  # opis bez zmian — nie przepisujemy formatowania
    versions = owner.get(f"/artifacts/{story['id']}/versions", 200).json()
    assert versions[-1]["origin"] == "import"
    assert "KRED-150" in versions[-1]["change_note"]

    # Kolejna zmiana w Jirze to tylko status (realizacja) — nie wymaga synchronizacji.
    owner.post(
        f"/projects/{project['id']}/integrations/jira/simulation/remote-change", 200, json={"external_id": "KRED-150"}
    )
    [link] = _links(owner, project)
    assert link["sync_status"] == "synced" and link["remote_status"] == "Do testów"


def test_konflikt_wymaga_swiadomej_decyzji(owner, project, story):
    owner.post(f"/artifacts/{story['id']}/integrations/jira/push", 200, json={})
    owner.post(
        f"/projects/{project['id']}/integrations/jira/simulation/remote-change", 200, json={"external_id": "KRED-150"}
    )
    owner.patch(f"/artifacts/{story['id']}", 200, json={"title": "Dane osobowe Wnioskodawcy z banku"})
    [link] = _links(owner, project)
    assert link["sync_status"] == "conflict"
    assert {d["field"] for d in link["diff"]} == {"title", "acceptance_criteria"}

    owner.post(f"/integrations/links/{link['id']}/push", 409, json={})
    owner.post(f"/integrations/links/{link['id']}/pull", 409, json={})
    assert owner.post(f"/integrations/links/{link['id']}/push", 200, json={"force": True}).json()["sync_status"] == (
        "synced"
    )
    issue = owner.get(f"/projects/{project['id']}/integrations/jira/items/KRED-150", 200).json()
    assert issue["title"] == "Dane osobowe Wnioskodawcy z banku"
    assert issue["acceptance_criteria"] == AC


# ---------------------------------------------------------------- Jira / Confluence → AWB


def test_import_zgloszenia_z_jiry_jako_storki(owner, project, workspace, process):
    step = process["steps"][0]["id"]
    link = owner.post(
        f"/projects/{project['id']}/integrations/jira/items/KRED-147/import", 201, json={"step_id": step}
    ).json()
    assert link["direction"] == "inbound" and link["sync_status"] == "synced"
    art = owner.get(f"/artifacts/{link['artifact']['id']}", 200).json()
    assert art["key"] == "KRED-147" and art["type"] == "story" and art["status"] == "draft"
    assert art["step_id"] == step and art["source_system"] == "jira" and art["external_id"] == "KRED-147"
    assert len(art["attributes"]["acceptance_criteria"]) == 4
    assert "<p>" in art["body"]
    owner.post(f"/projects/{project['id']}/integrations/jira/items/KRED-147/import", 409, json={})
    history = [e["summary"] for e in owner.get(f"/workspaces/{workspace['id']}/audit", 200).json()]
    assert "Zaimportowano KRED-147 z Jiry jako KRED-147 (symulacja)" in history


def test_powiazanie_istniejacej_storki_pokazuje_roznice(owner, project, story):
    link = owner.post(
        f"/projects/{project['id']}/integrations/jira/items/KRED-118/link", 201, json={"artifact_id": story["id"]}
    ).json()
    assert link["sync_status"] == "remote_changes"
    assert {d["field"] for d in link["diff"]} >= {"acceptance_criteria"}
    owner.post(
        f"/projects/{project['id']}/integrations/jira/items/KRED-142/link", 409, json={"artifact_id": story["id"]}
    )
    owner.delete(f"/integrations/links/{link['id']}", 204)
    assert _links(owner, project) == []


def test_import_strony_confluence_i_zmiana_po_stronie_systemu(owner, project):
    link = owner.post(
        f"/projects/{project['id']}/integrations/confluence/items/98315/import", 201, json={"type": "decision"}
    ).json()
    art = owner.get(f"/artifacts/{link['artifact']['id']}", 200).json()
    assert art["key"] == "CONF-98315" and art["type"] == "decision" and "60 000 zł" in art["body"]
    owner.post(f"/projects/{project['id']}/integrations/confluence/items/98322/import", 422, json={"type": "story"})

    owner.post(
        f"/projects/{project['id']}/integrations/confluence/simulation/remote-change",
        200,
        json={"external_id": "98315"},
    )
    [state] = _links(owner, project)
    assert state["sync_status"] == "remote_changes"
    owner.post(f"/integrations/links/{state['id']}/pull", 200, json={})
    assert "Uzupełnienie" in owner.get(f"/artifacts/{art['id']}", 200).json()["body"]


# ---------------------------------------------------------------- AWB → Confluence


def test_publikacja_rejestru_pytan_i_specyfikacji(owner, project, process, story):
    owner.post(f"/artifacts/{story['id']}/questions", 201, json={"text": "Czy dokument musi być ważny?"})
    pub = {"subject": "question_register"}
    link = owner.post(f"/projects/{project['id']}/integrations/confluence/publish", 200, json=pub).json()
    assert link["subject_type"] == "question_register" and link["sync_status"] == "synced"
    page = owner.get(f"/projects/{project['id']}/integrations/confluence/items/{link['external_id']}", 200).json()
    assert page["title"] == "Pytania do biznesu — Cyfrowy kredyt gotówkowy"
    assert "Czy dokument musi być ważny?" in page["body_html"]

    owner.post(f"/artifacts/{story['id']}/questions", 201, json={"text": "Kto weryfikuje adres?"})
    [state] = _links(owner, project)
    assert state["sync_status"] == "local_changes"
    again = owner.post(f"/projects/{project['id']}/integrations/confluence/publish", 200, json=pub).json()
    assert again["id"] == link["id"] and again["sync_status"] == "synced"
    page = owner.get(f"/projects/{project['id']}/integrations/confluence/items/{link['external_id']}", 200).json()
    assert page["revision"] == 2 and "Kto weryfikuje adres?" in page["body_html"]
    owner.post(f"/integrations/links/{link['id']}/pull", 409, json={})

    spec = {"subject": "process_spec", "process_id": process["id"]}
    link = owner.post(f"/projects/{project['id']}/integrations/confluence/publish", 200, json=spec).json()
    page = owner.get(f"/projects/{project['id']}/integrations/confluence/items/{link['external_id']}", 200).json()
    assert "A-02 Dane osobowe Wnioskodawcy" in page["body_html"] and "Kryteria akceptacji" in page["body_html"]
    owner.post(f"/projects/{project['id']}/integrations/confluence/publish", 422, json={"subject": "process_spec"})


# ---------------------------------------------------------------- awarie, uprawnienia, konfiguracja


def test_awaria_systemu_na_zadanie(owner, project, story):
    owner.post(f"/artifacts/{story['id']}/integrations/jira/push", 200, json={})
    system = owner.put(f"/projects/{project['id']}/integrations/jira/simulation/outage", 200, json={"enabled": True})
    assert system.json()["available"] is False
    resp = owner.get(f"/projects/{project['id']}/integrations/jira/items", 503)
    assert "nie odpowiada" in resp.json()["detail"]
    [link] = _links(owner, project)
    assert link["sync_status"] == "unavailable" and "nie odpowiada" in link["message"]
    owner.post(f"/integrations/links/{link['id']}/push", 503, json={})
    owner.put(f"/projects/{project['id']}/integrations/jira/simulation/outage", 200, json={"enabled": False})
    assert _links(owner, project)[0]["sync_status"] == "synced"


def test_losowe_awarie_z_konfiguracji(owner, project, settings):
    settings.integrations_mock_failure_rate = 1.0
    resp = owner.get(f"/projects/{project['id']}/integrations/confluence/items", 503)
    assert "503" in resp.json()["detail"]


def test_przywrocenie_danych_symulacji(owner, project, story):
    owner.post(f"/artifacts/{story['id']}/integrations/jira/push", 200, json={})
    owner.post(f"/projects/{project['id']}/integrations/jira/simulation/reset", 200)
    keys = {i["external_id"] for i in owner.get(f"/projects/{project['id']}/integrations/jira/items", 200).json()}
    assert "KRED-150" not in keys and "KRED-118" in keys
    assert _links(owner, project)[0]["sync_status"] == "missing"


def test_integracje_wylaczone(owner, project, settings):
    settings.integrations_mode = "off"
    assert owner.get(f"/projects/{project['id']}/integrations", 200).json() == {"mode": "off", "systems": []}
    resp = owner.get(f"/projects/{project['id']}/integrations/jira/items", 409)
    assert "wyłączone" in resp.json()["detail"]


def test_uprawnienia(owner, as_user, project, add_member, story):
    add_member("czytelnik@bank.example.com", "viewer")
    viewer, stranger = as_user("czytelnik@bank.example.com"), as_user("obcy@bank.example.com")
    viewer.get(f"/projects/{project['id']}/integrations/jira/items", 200)
    viewer.post(f"/artifacts/{story['id']}/integrations/jira/push", 403, json={})
    viewer.put(f"/projects/{project['id']}/integrations/jira/simulation/outage", 403, json={"enabled": True})
    viewer.post(f"/projects/{project['id']}/integrations/jira/items/KRED-147/import", 403, json={})
    stranger.get(f"/projects/{project['id']}/integrations/links", 404)
    stranger.post(f"/artifacts/{story['id']}/integrations/jira/push", 404, json={})


def test_symulacja_osobna_dla_kazdej_przestrzeni(owner, project, team, story):
    """Projekt o tym samym kluczu w innej przestrzeni nie widzi zgłoszeń, awarii ani resetu z pierwszej."""
    owner.post(f"/artifacts/{story['id']}/integrations/jira/push", 200, json={})
    owner.put(f"/projects/{project['id']}/integrations/confluence/simulation/outage", 200, json={"enabled": True})
    other_ws = owner.post(
        "/workspaces", 201,
        json={"name": "Inna przestrzeń", "slug": "inna", "owner_email": "wlasciciel@bank.example.com"},
    ).json()  # fmt: skip
    other = owner.post(
        f"/workspaces/{other_ws['id']}/projects", 201, json={"key": "KRED", "name": "Inny", "team_id": team["id"]}
    ).json()
    keys = {i["external_id"] for i in owner.get(f"/projects/{other['id']}/integrations/jira/items", 200).json()}
    assert "KRED-150" not in keys and "KRED-118" in keys
    owner.get(f"/projects/{other['id']}/integrations/confluence/items", 200)
    owner.post(f"/projects/{other['id']}/integrations/jira/simulation/reset", 200)
    assert _links(owner, project)[0]["sync_status"] == "synced"


def test_uprawnienia_operacji_zapisu(owner, as_user, project, add_member, story):
    link = owner.post(f"/artifacts/{story['id']}/integrations/jira/push", 200, json={}).json()
    add_member("po@bank.example.com", "contributor")
    po = as_user("po@bank.example.com")
    po.get(f"/projects/{project['id']}/integrations/links", 200)
    po.post(f"/integrations/links/{link['id']}/push", 403, json={})
    po.post(f"/integrations/links/{link['id']}/pull", 403, json={})
    po.delete(f"/integrations/links/{link['id']}", 403)
    po.post(f"/projects/{project['id']}/integrations/confluence/publish", 403, json={"subject": "question_register"})
    po.post(f"/projects/{project['id']}/integrations/jira/simulation/reset", 403)
    po.post(f"/projects/{project['id']}/integrations/jira/items/KRED-118/link", 403, json={"artifact_id": story["id"]})


def test_tresc_z_confluence_jest_oczyszczana(owner, project, workspace):
    from sqlalchemy import select

    from app.db import SessionLocal
    from app.models import MockExternalRecord

    owner.get(f"/projects/{project['id']}/integrations/confluence/items", 200)  # ładuje dane symulacji
    with SessionLocal.begin() as s:
        rec = s.scalar(select(MockExternalRecord).where(MockExternalRecord.external_id == "98330"))
        data = dict(rec.data)
        data["body"] = {"storage": {"value": '<p>Słownik</p><script>alert(1)</script><img src=x onerror="alert(2)">'}}
        rec.data = data
    preview = owner.get(f"/projects/{project['id']}/integrations/confluence/items/98330", 200).json()
    assert "<script" not in preview["body_html"] and "onerror" not in preview["body_html"]
    link = owner.post(
        f"/projects/{project['id']}/integrations/confluence/items/98330/import", 201, json={"type": "term"}
    ).json()
    body = owner.get(f"/artifacts/{link['artifact']['id']}", 200).json()["body"]
    assert "<script" not in body and "onerror" not in body and "Słownik" in body


def test_odlaczenie_przy_wylaczonych_integracjach(owner, project, story, settings):
    link = owner.post(f"/artifacts/{story['id']}/integrations/jira/push", 200, json={}).json()
    settings.integrations_mode = "off"
    owner.delete(f"/integrations/links/{link['id']}", 204)


def test_porownanie_zachowuje_naglowki_i_listy():
    from app.services.integrations import html_to_structured_text

    out = html_to_structured_text("<h3>A-01 Tytuł</h3><p>Akapit</p><ol><li>Pierwszy</li><li>Drugi</li></ol>")
    assert out.splitlines() == ["## A-01 Tytuł", "Akapit", "• Pierwszy", "• Drugi"]
