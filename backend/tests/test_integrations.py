"""Integracje (ADR-21): symulacja Jiry, Confluence i Teams, przekazywanie, import i stan synchronizacji."""

from pathlib import Path

import pytest

from app.config import get_settings
from app.integrations.transcripts import parse

from .integration_helpers import publish, pull, push, push_story

REPO = Path(__file__).resolve().parents[2]
EXAMPLES = REPO / "examples" / "kredyt-gotowkowy" / "transkrypty"
EXAMPLES_HIPO = REPO / "examples" / "kredyt-hipoteczny" / "transkrypty"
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
    files = {p.name: p for d in (EXAMPLES, EXAMPLES_HIPO) for p in d.iterdir() if p.name[0].isdigit()}
    assert len(files) == 7  # 6 × KRED + warsztat HIPO (iteracja 18)
    assert sorted(files) == sorted(p.name for p in MOCK_TEAMS.iterdir())
    for name, path in files.items():
        assert path.read_bytes() == (MOCK_TEAMS / name).read_bytes(), name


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


# ---------------------------------------------------------------- AWB → Jira


def test_przekazanie_storki_do_jiry(owner, project, workspace, story):
    link = push_story(owner, project, story)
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


def test_zmiany_w_awb_wysylane_do_jiry(owner, project, story):
    push_story(owner, project, story)
    owner.patch(
        f"/artifacts/{story['id']}", 200, json={"attributes": {"acceptance_criteria": [*AC, "Adres jest edytowalny."]}}
    )
    [link] = _links(owner, project)
    assert link["sync_status"] == "local_changes"
    assert link["diff"][0]["field"] == "acceptance_criteria"

    assert push(owner, project, link)["status"] == "sent"
    assert _links(owner, project)[0]["sync_status"] == "synced"
    issue = owner.get(f"/projects/{project['id']}/integrations/jira/items/KRED-150", 200).json()
    assert issue["acceptance_criteria"][-1] == "Adres jest edytowalny."
    assert "wersja 2" in issue["detail"]["comments"][-1]["body"]


def test_zmiany_w_jirze_przyjmowane_do_awb(owner, project, story):
    push_story(owner, project, story)
    changed = owner.post(
        f"/projects/{project['id']}/integrations/jira/simulation/remote-change", 200, json={"external_id": "KRED-150"}
    ).json()
    assert changed["status"] == "W toku" and changed["fields"]["sprint"] == "Sprint 8"

    [link] = _links(owner, project)
    assert link["sync_status"] == "remote_changes"
    assert link["remote_status"] == "W toku"
    assert "Dokument tożsamości" in link["diff"][0]["remote"]

    pulled = pull(owner, project, link)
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
    push_story(owner, project, story)
    owner.post(
        f"/projects/{project['id']}/integrations/jira/simulation/remote-change", 200, json={"external_id": "KRED-150"}
    )
    owner.patch(f"/artifacts/{story['id']}", 200, json={"title": "Dane osobowe Wnioskodawcy z banku"})
    [link] = _links(owner, project)
    assert link["sync_status"] == "conflict"
    assert {d["field"] for d in link["diff"]} == {"title", "acceptance_criteria"}

    # Zwykła wysyłka nie nadpisuje zmian w Jirze; nadpisanie tylko na wyraźne żądanie.
    assert push(owner, project, link)["status"] == "failed"
    assert push(owner, project, link, force=True)["status"] == "sent"
    assert _links(owner, project)[0]["sync_status"] == "synced"
    issue = owner.get(f"/projects/{project['id']}/integrations/jira/items/KRED-150", 200).json()
    assert issue["title"] == "Dane osobowe Wnioskodawcy z banku"
    assert issue["acceptance_criteria"] == AC


# ---------------------------------------------------------------- Jira / Confluence → AWB


def test_import_zgloszenia_z_jiry_jako_storki(owner, project, workspace, process):
    """Import przez skrzynkę propozycji (ADR-30) — dawny przycisk „Importuj do AWB” zniknął (Z14-2)."""
    step = process["steps"][0]["id"]
    owner.post(f"/projects/{project['id']}/integrations/jira/fetch", 200, json={})
    proposal = next(p for p in owner.get(f"/projects/{project['id']}/proposals", 200).json() if p["ref"] == "KRED-147")
    owner.post(f"/proposals/{proposal['id']}/accept", 200, json={"step_id": step})
    [link] = _links(owner, project)
    assert link["direction"] == "inbound" and link["sync_status"] == "synced"
    art = owner.get(f"/artifacts/{link['artifact']['id']}", 200).json()
    assert art["key"] == "KRED-147" and art["type"] == "story" and art["status"] == "draft"
    assert art["step_id"] == step and art["source_system"] == "jira" and art["external_id"] == "KRED-147"
    assert len(art["attributes"]["acceptance_criteria"]) == 4
    assert "<p>" in art["body"]
    history = [e["summary"] for e in owner.get(f"/workspaces/{workspace['id']}/audit", 200).json()]
    assert "Zaimportowano KRED-147 z Jiry jako KRED-147 (skrzynka propozycji) (symulacja)" in history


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


def test_strona_confluence_powiazana_z_elementem_biblioteki(owner, project, make_artifact):
    """Strona powiązana z elementem biblioteki: zmiana w Confluence → propozycja aktualizacji w skrzynce."""
    decision = make_artifact("D-01", type="decision", title="Notatka z komitetu produktowego 11.12.2026")
    link = owner.post(
        f"/projects/{project['id']}/integrations/confluence/items/98315/link", 201, json={"artifact_id": decision["id"]}
    ).json()
    owner.post(
        f"/projects/{project['id']}/integrations/confluence/simulation/remote-change",
        200,
        json={"external_id": "98315"},
    )
    assert pull(owner, project, link)["sync_status"] == "synced"
    assert "Uzupełnienie" in owner.get(f"/artifacts/{decision['id']}", 200).json()["body"]


# ---------------------------------------------------------------- AWB → Confluence


def test_publikacja_rejestru_pytan_i_specyfikacji(owner, project, process, story):
    owner.post(f"/artifacts/{story['id']}/questions", 201, json={"text": "Czy dokument musi być ważny?"})
    pub = {"subject": "question_register"}
    link = publish(owner, project, pub)
    assert link["subject_type"] == "question_register" and link["sync_status"] == "synced"
    page = owner.get(f"/projects/{project['id']}/integrations/confluence/items/{link['external_id']}", 200).json()
    assert page["title"] == "Pytania do biznesu — Cyfrowy kredyt gotówkowy"
    assert "Czy dokument musi być ważny?" in page["body_html"]

    owner.post(f"/artifacts/{story['id']}/questions", 201, json={"text": "Kto weryfikuje adres?"})
    [state] = _links(owner, project)
    assert state["sync_status"] == "local_changes"
    again = publish(owner, project, pub)
    assert again["id"] == link["id"] and again["sync_status"] == "synced"
    page = owner.get(f"/projects/{project['id']}/integrations/confluence/items/{link['external_id']}", 200).json()
    assert page["revision"] == 2 and "Kto weryfikuje adres?" in page["body_html"]
    # Strona generowana z AWB: zmian z Confluence nie przyjmujemy — „Sprawdź zmiany” jej nie rusza.
    owner.post(
        f"/projects/{project['id']}/integrations/confluence/simulation/remote-change",
        200,
        json={"external_id": link["external_id"]},
    )
    assert owner.post(f"/projects/{project['id']}/integrations/check", 200).json()["created"] == 0

    spec = {"subject": "process_spec", "process_id": process["id"]}
    link = publish(owner, project, spec)
    page = owner.get(f"/projects/{project['id']}/integrations/confluence/items/{link['external_id']}", 200).json()
    assert "A-02 Dane osobowe Wnioskodawcy" in page["body_html"] and "Kryteria akceptacji" in page["body_html"]


# ---------------------------------------------------------------- awarie, uprawnienia, konfiguracja


def test_awaria_systemu_na_zadanie(owner, project, story):
    push_story(owner, project, story)
    system = owner.put(f"/projects/{project['id']}/integrations/jira/simulation/outage", 200, json={"enabled": True})
    assert system.json()["available"] is False
    resp = owner.get(f"/projects/{project['id']}/integrations/jira/items", 503)
    assert "nie odpowiada" in resp.json()["detail"]
    [link] = _links(owner, project)
    assert link["sync_status"] == "unavailable" and "nie odpowiada" in link["message"]
    assert push(owner, project, link)["status"] == "retrying"
    owner.put(f"/projects/{project['id']}/integrations/jira/simulation/outage", 200, json={"enabled": False})
    assert _links(owner, project)[0]["sync_status"] == "synced"


def test_losowe_awarie_z_konfiguracji(owner, project, settings):
    settings.integrations_mock_failure_rate = 1.0
    resp = owner.get(f"/projects/{project['id']}/integrations/confluence/items", 503)
    assert "503" in resp.json()["detail"]


def test_przywrocenie_danych_symulacji(owner, project, story):
    push_story(owner, project, story)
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
    viewer.post(f"/artifacts/{story['id']}/integrations/jira/send", 403, json={})
    viewer.put(f"/projects/{project['id']}/integrations/jira/simulation/outage", 403, json={"enabled": True})
    viewer.post(f"/projects/{project['id']}/integrations/jira/fetch", 403, json={})
    stranger.get(f"/projects/{project['id']}/integrations/links", 404)
    stranger.post(f"/artifacts/{story['id']}/integrations/jira/send", 404, json={})


def test_symulacja_osobna_dla_kazdej_przestrzeni(owner, project, team, story):
    """Projekt o tym samym kluczu w innej przestrzeni nie widzi zgłoszeń, awarii ani resetu z pierwszej."""
    push_story(owner, project, story)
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
    link = push_story(owner, project, story)
    add_member("po@bank.example.com", "contributor")
    po = as_user("po@bank.example.com")
    po.get(f"/projects/{project['id']}/integrations/links", 200)
    po.post(f"/integrations/links/{link['id']}/send", 403, json={})
    po.post(f"/projects/{project['id']}/integrations/check", 403)
    po.delete(f"/integrations/links/{link['id']}", 403)
    pub = {"subject": "question_register"}
    po.post(f"/projects/{project['id']}/integrations/confluence/publications", 403, json=pub)
    po.post(f"/projects/{project['id']}/sources/confluence", 403, json={"page_id": "98315"})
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
    src = owner.post(f"/projects/{project['id']}/sources/confluence", 201, json={"page_id": "98330"}).json()
    text = " ".join(f["text"] for f in owner.get(f"/sources/{src['id']}", 200).json()["fragments"])
    assert "<script" not in text and "alert" not in text and "Słownik" in text


def test_odlaczenie_przy_wylaczonych_integracjach(owner, project, story, settings):
    link = push_story(owner, project, story)
    settings.integrations_mode = "off"
    owner.delete(f"/integrations/links/{link['id']}", 204)


def test_porownanie_zachowuje_naglowki_i_listy():
    from app.services.integrations import html_to_structured_text

    out = html_to_structured_text("<h3>A-01 Tytuł</h3><p>Akapit</p><ol><li>Pierwszy</li><li>Drugi</li></ol>")
    assert out.splitlines() == ["## A-01 Tytuł", "Akapit", "• Pierwszy", "• Drugi"]
