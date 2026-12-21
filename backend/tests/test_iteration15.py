"""Iteracja 15 (ADR-31): prawdziwe adaptery Jira Cloud i Confluence Cloud — testy kontraktu bez sieci.

Atlassian zastępuje atrapa `tests/atlassian_fake.py` (`httpx.MockTransport` z nagranymi kształtami odpowiedzi z
`tests/fixtures/atlassian/`). Ten sam przebieg (przekazanie storki, zmiana w Jirze → propozycja, pobranie zgłoszeń,
publikacja w Confluence, strona jako źródło) sprawdzamy dla symulacji i dla REST — wzorem testu kontraktu
dostawców AI z iteracji 11. CI nigdy nie łączy się z Atlassian.
"""

from datetime import timedelta

import httpx
import pytest
from sqlalchemy import select

from app.config import get_settings
from app.db import SessionLocal, utcnow
from app.integrations.atlassian import adf, http
from app.integrations.atlassian.confluence import ConfluenceCloudAdapter
from app.integrations.atlassian.jira import JiraCloudAdapter
from app.integrations.atlassian.storage import html_to_storage
from app.integrations.base import (
    IntegrationAccessDenied,
    IntegrationNotFound,
    IntegrationRejected,
    IntegrationUnavailable,
    OutboundItem,
)
from app.models import IntegrationOutbox
from tests.atlassian_fake import EMAIL, SITE, TOKEN, FakeAtlassian
from tests.integration_helpers import links, publish, push_story, run_outbox

AC = ["Dane osobowe są uzupełniane z danych banku.", "Numer PESEL jest walidowany (11 cyfr, suma kontrolna)."]
ANALYST = "analityk@bank.example.com"


def _configure(monkeypatch, **env) -> None:
    for key, value in env.items():
        if value is None:
            monkeypatch.delenv(f"AWB_{key.upper()}", raising=False)
        else:
            monkeypatch.setenv(f"AWB_{key.upper()}", value)
    get_settings.cache_clear()


@pytest.fixture
def fake(monkeypatch):
    """Serwer w trybie `live` z danymi połączenia i atrapą Atlassian zamiast sieci."""
    atlassian = FakeAtlassian()
    monkeypatch.setattr(http, "TRANSPORT", atlassian.transport)
    _configure(
        monkeypatch, integrations_mode="live", atlassian_base_url=SITE + "/", atlassian_email=EMAIL,
        atlassian_api_token=TOKEN,
    )  # fmt: skip
    yield atlassian
    monkeypatch.undo()
    get_settings.cache_clear()


@pytest.fixture
def live_project(owner, project, fake):
    """Projekt przełączony przez administratora na Atlassian Cloud."""
    owner.put(f"/projects/{project['id']}/integrations/mode", 200, json={"mode": "atlassian"})
    return project


@pytest.fixture(params=["mock", "live"])
def contract(request, owner, project, monkeypatch):
    """Ten sam scenariusz dla symulacji i dla Atlassian Cloud (A-7). Zwraca (projekt, atrapa albo None)."""
    if request.param == "mock":
        return project, None
    atlassian = request.getfixturevalue("fake")
    owner.put(f"/projects/{project['id']}/integrations/mode", 200, json={"mode": "atlassian"})
    return project, atlassian


@pytest.fixture
def story(make_artifact, process):
    return make_artifact(
        "A-02",
        title="Dane osobowe Wnioskodawcy",
        body="<p>Jako Wnioskodawca chcę mieć dane uzupełnione automatycznie.</p><p>Bez ręcznego przepisywania.</p>",
        attributes={"acceptance_criteria": AC},
        status="approved",
        step_id=process["steps"][0]["id"],
    )


@pytest.fixture
def adapters(fake):
    return JiraCloudAdapter(get_settings()), ConfluenceCloudAdapter(get_settings())


def _audit(owner, workspace):
    return owner.get(f"/workspaces/{workspace['id']}/audit", 200).json()


# ---------------------------------------------------------------- ADF i format storage (A-2, A-3)


def test_adf_tekst_i_kryteria_w_obie_strony():
    doc = adf.text_to_adf("Jako analityk chcę X,\naby Y.", AC)
    assert doc["content"][2] == {
        "type": "heading",
        "attrs": {"level": 3},
        "content": [{"type": "text", "text": "Kryteria akceptacji"}],
    }
    description, criteria = adf.split_criteria(doc)
    assert description == "Jako analityk chcę X,\naby Y." and criteria == AC
    assert adf.split_criteria(adf.text_to_adf(None, [])) == ("", [])
    assert adf.adf_list_items(adf.list_to_adf(AC)) == AC


def test_adf_z_prawdziwej_jiry_wydziela_kryteria(fake):
    issue = fake.issues["KRED-1"]["fields"]["description"]
    description, criteria = adf.split_criteria(issue)
    # Pogrubienie, łamanie linii, odnośnik i wzmianka — jako tekst; sekcja „Kryteria akceptacji:” jako akapit.
    assert description.splitlines() == [
        "Jako Wnioskodawca chcę poznać decyzję kredytową od razu,",
        "aby nie czekać na telefon z banku.",
        "Uzgodnione z @Tomasz Wrona",
    ]
    assert criteria == ["Decyzja w ciągu 60 sekund.", "Wynik zapisany w rejestrze decyzji."]
    # Lista bez nagłówka kryteriów zostaje w opisie.
    item = {"type": "listItem", "content": [adf.paragraph("punkt")]}
    plain = {"type": "doc", "content": [{"type": "bulletList", "content": [item]}]}
    assert adf.split_criteria(plain) == ("punkt", [])


def test_html_do_formatu_storage():
    out = html_to_storage(
        '<p>A&nbsp;&amp; B<br>C</p><img src="x"><script>alert(1)</script><a href="javascript:x">L</a>'
    )
    assert out == "<p>A\xa0&amp; B<br />C</p>alert(1)<a>L</a>"
    assert html_to_storage("<ul><li>raz<li>dwa</ul>") == "<ul><li>raz</li><li>dwa</li></ul>"
    assert html_to_storage("tekst") == "<p>tekst</p>"
    assert html_to_storage('<table><tr><td colspan="2" style="x">1</td></tr></table>') == (
        '<table><tr><td colspan="2">1</td></tr></table>'
    )
    assert html_to_storage("") == ""


# ---------------------------------------------------------------- klient HTTP (A-5)


@pytest.mark.parametrize("url", ["http://awb.atlassian.net", "https://atlassian.net.evil.com", "https://x.example.com"])
def test_adres_tylko_atlassian_net(monkeypatch, url):
    _configure(monkeypatch, atlassian_base_url=url, atlassian_email=EMAIL, atlassian_api_token=TOKEN)
    try:
        assert not http.configured(get_settings())
        with pytest.raises(http.AtlassianNotConfigured, match="atlassian.net"):
            JiraCloudAdapter(get_settings())
    finally:
        get_settings.cache_clear()


def test_bledy_http_po_polsku_bez_tokenu(adapters, fake):
    jira, _ = adapters
    fake.fail(r"GET /rest/api/3/myself", 401, {"errorMessages": ["Unauthorized"]})
    with pytest.raises(IntegrationAccessDenied) as e:
        jira.api.get("/myself")
    assert "Token Atlassian wygasł" in e.value.message and TOKEN not in e.value.message

    fake.fail(r"GET /rest/api/3/project", 403, {"errorMessages": ["Brak dostępu"]})
    with pytest.raises(IntegrationAccessDenied, match="uprawnień"):
        jira.api.get("/project/KRED")

    fake.fail(r"POST /rest/api/3/search/jql", 429, {}, {"Retry-After": "120"})
    with pytest.raises(IntegrationUnavailable) as e:
        jira.list_items("KRED")
    assert e.value.retry_after == 120 and "120 s" in e.value.message

    fake.fail(r"GET /rest/api/3/issue/", 503)
    with pytest.raises(IntegrationUnavailable, match="503"):
        jira.get_item("KRED", "KRED-1")

    with pytest.raises(IntegrationNotFound, match="KRED-999 nie istnieje"):
        jira.get_item("KRED", "KRED-999")
    with pytest.raises(IntegrationNotFound, match="nie należy do projektu"):
        jira.get_item("KRED", "INNY-1")

    def timeout(request):
        raise httpx.ReadTimeout("timeout", request=request)

    jira.api.client = httpx.Client(transport=httpx.MockTransport(timeout))
    with pytest.raises(IntegrationUnavailable, match="nie odpowiedziała"):
        jira.get_item("KRED", "KRED-1")
    # Uwierzytelnienie: Basic z e-mailem i tokenem z konfiguracji.
    assert fake.requests[0].headers["Authorization"].startswith("Basic ")


# ---------------------------------------------------------------- adapter Jira Cloud (A-1)


def test_jira_odczyt_zgloszen_i_rewizja(adapters, fake):
    jira, _ = adapters
    items = jira.list_items("KRED")
    assert [i.external_id for i in items] == ["KRED-1", "KRED-2", "KRED-3"]  # najnowsze najpierw
    k1 = items[0]
    assert k1.revision == 4  # changelog.total (3) + 1 — Z15-4
    assert (
        k1.fields["issue_type"] == "Story" and k1.fields["sprint"] == "Sprint 7" and k1.fields["labels"] == ["scoring"]
    )
    assert k1.status == "Do zrobienia" and k1.url == f"{SITE}/browse/KRED-1"
    assert k1.acceptance_criteria == ["Decyzja w ciągu 60 sekund.", "Wynik zapisany w rejestrze decyzji."]
    assert items[2].fields["issue_type"] == "Błąd" and items[2].description is None
    full = jira.get_item("KRED", "KRED-1")
    assert full.detail["comments"][0]["body"] == "Potwierdzone z Ryzykiem."
    # Nowe wyszukiwanie JQL (stary /search usunięty) z historią zmian.
    [call] = fake.calls("POST", r"/search/jql$")
    assert b'"expand":"changelog"' in call.content.replace(b" ", b"")


def test_jira_stronicowanie_i_limit(adapters, fake, monkeypatch):
    jira, _ = adapters
    for n in range(10, 130):
        fake.issues[f"KRED-{n}"] = {
            **fake.issues["KRED-2"],
            "key": f"KRED-{n}",
            "fields": {**fake.issues["KRED-2"]["fields"], "updated": f"2026-11-{1 + n % 28:02d}T10:00:00.000+0100"},
        }
    assert len(jira.list_items("KRED")) == 123 and jira.truncated is False
    assert len(fake.calls("POST", r"/search/jql$")) == 3  # strony po 50 (nextPageToken)

    jira.limit = 60
    assert len(jira.list_items("KRED")) == 60 and jira.truncated is True

    # Błąd Atlassian: `nextPageToken` bez końca — twardy limit stron.
    fake.endless_token = True
    jira.limit = 10_000
    jira.list_items("KRED")
    assert len(fake.calls("POST", r"/search/jql$")) <= 3 + 2 + 10


def test_jira_wiele_zgloszen_gdy_jednego_juz_nie_ma(adapters, fake):
    jira, _ = adapters
    found = jira.get_items("KRED", ["KRED-1", "KRED-2", "KRED-404"])
    assert set(found) == {"KRED-1", "KRED-2"} and found["KRED-1"].revision == 4


def test_jira_tworzenie_i_aktualizacja_story(adapters, fake):
    jira, _ = adapters
    out = OutboundItem(kind="issue", title="Dane osobowe", description="Linia 1\nLinia 2", acceptance_criteria=AC,
                       labels=["awb", "awb-A 02"])  # fmt: skip
    created = jira.create_item("KRED", out)
    assert created.external_id == "KRED-10" and created.revision == 1
    assert created.description == "Linia 1\nLinia 2" and created.acceptance_criteria == AC
    [post] = fake.calls("POST", r"/rest/api/3/issue$")
    import json

    fields = json.loads(post.content)["fields"]
    assert fields["issuetype"] == {"id": "10001"}  # „Historyjka” w witrynie po polsku (Z15-6)
    assert fields["labels"] == ["awb", "awb-A-02"] and fields["description"]["type"] == "doc"

    out.title, out.comment = "Dane osobowe (zmiana)", "Zaktualizowano z Analyst Workbench."
    updated = jira.update_item("KRED", "KRED-10", out)
    assert updated.title == "Dane osobowe (zmiana)" and updated.revision > created.revision
    assert updated.detail["comments"][-1]["body"] == "Zaktualizowano z Analyst Workbench."

    with pytest.raises(IntegrationRejected, match="255"):
        jira.create_item("KRED", OutboundItem(kind="issue", title="x" * 256))
    fake.fail(r"POST /rest/api/3/issue$", 400, {"errors": {"customfield_1": "Field is required."}})
    with pytest.raises(IntegrationRejected, match="customfield_1: Field is required"):
        jira.create_item("KRED", OutboundItem(kind="issue", title="Nowa"))


def test_jira_wlasne_pole_kryteriow(fake, monkeypatch):
    _configure(monkeypatch, jira_ac_field="customfield_10050")
    jira = JiraCloudAdapter(get_settings())
    created = jira.create_item(
        "KRED", OutboundItem(kind="issue", title="T", description="Opis", acceptance_criteria=AC)
    )
    assert created.acceptance_criteria == AC and created.description == "Opis"
    stored = fake.issues[created.external_id]["fields"]
    assert stored["customfield_10050"]["content"][0]["type"] == "bulletList"
    assert "Kryteria" not in str(stored["description"])


def test_jira_bez_typu_story(adapters, fake):
    jira, _ = adapters
    fake.createmeta = {"issueTypes": [{"id": "1", "name": "Zadanie"}]}
    with pytest.raises(IntegrationRejected, match="nie ma typu zgłoszenia „Story”"):
        jira.create_item("KRED", OutboundItem(kind="issue", title="T"))


# ---------------------------------------------------------------- adapter Confluence Cloud (A-3)


def test_confluence_przestrzenie_strony_i_publikacja(adapters, fake):
    _, conf = adapters
    assert [c.key for c in conf.list_containers()] == ["KRED"]  # przestrzeń osobista pominięta
    parents = {p.id: p for p in conf.list_parents("KRED")}
    assert parents["1002"].parent_title == "Kredyt gotówkowy — strona główna"

    page = conf.create_item("KRED", OutboundItem(kind="page", title="Zestawienie", body_html="<p>A&nbsp;B<br>C</p>",
                                                 parent_id="1002"))  # fmt: skip
    assert (
        page.revision == 1 and page.fields["parent"] == "Analiza — AWB" and page.fields["space"] == "Kredyt gotówkowy"
    )
    assert page.url == f"{SITE}/wiki/spaces/KRED/pages/{page.external_id}"
    assert fake.pages[page.external_id]["body"]["storage"]["value"] == "<p>A\xa0B<br />C</p>"

    with pytest.raises(IntegrationRejected, match="jest już strona „Zestawienie”"):
        conf.create_item("KRED", OutboundItem(kind="page", title="Zestawienie", body_html="<p>x</p>"))
    with pytest.raises(IntegrationNotFound, match="przestrzeń INNA"):
        conf.create_item("INNA", OutboundItem(kind="page", title="X", body_html="<p>x</p>"))

    updated = conf.update_item(
        "KRED", page.external_id, OutboundItem(kind="page", title="Zestawienie", body_html="<p>Nowa</p>")
    )
    assert updated.revision == 2 and fake.pages[page.external_id]["body"]["storage"]["value"] == "<p>Nowa</p>"
    put = fake.calls("PUT", r"/pages/\d+$")[-1]
    assert b'"number":2' in put.content.replace(b" ", b"")

    many = conf.get_items("KRED", ["1003", page.external_id, "999"])
    assert set(many) == {"1003", page.external_id} and many["1003"].revision == 4


def test_confluence_tylko_strony_przestrzeni_projektu(owner, live_project, fake):
    fake.pages["2002"] = {**fake.pages["1003"], "id": "2002", "spaceId": "65538", "title": "Notatki prywatne"}
    url = f"/projects/{live_project['id']}/integrations/confluence/items"
    assert "nie należy do przestrzeni KRED" in owner.get(f"{url}/2002", 404).json()["detail"]
    owner.post(f"/projects/{live_project['id']}/sources/confluence", 404, json={"page_id": "2002"})
    assert owner.get(f"{url}/1003", 200).json()["revision"] == 4


def test_confluence_stronicowanie_kursorem(adapters, fake):
    _, conf = adapters
    fake.pages_size = 2
    assert len(conf.list_items("KRED")) == 3
    assert len(fake.calls("GET", r"/spaces/65537/pages$")) == 2


# ---------------------------------------------------------------- tryb per projekt (A-4, Z15-1)


def test_przelaczenie_trybu_projektu(owner, as_user, add_member, project, story, workspace, monkeypatch):
    url = f"/projects/{project['id']}/integrations/mode"
    add_member(ANALYST, "analyst")
    as_user(ANALYST).put(url, 403, json={"mode": "atlassian"})
    # Serwer w trybie symulacji — przełączenie niemożliwe.
    resp = owner.put(url, 409, json={"mode": "atlassian"})
    assert "AWB_INTEGRATIONS_MODE=live" in resp.json()["detail"]
    # Tryb live, ale bez danych połączenia.
    _configure(monkeypatch, integrations_mode="live", atlassian_base_url=None, atlassian_api_token=None)
    assert "danych połączenia" in owner.put(url, 409, json={"mode": "atlassian"}).json()["detail"]
    s = owner.get(f"/projects/{project['id']}/integrations/settings", 200).json()
    assert s["server_mode"] == "live" and s["atlassian_configured"] is False and s["effective_mode"] == "mock"

    # Powiązanie z symulacji blokuje przełączenie (wskazywałoby na nieistniejące zgłoszenie).
    push_story(owner, project, story)
    atlassian = FakeAtlassian()
    monkeypatch.setattr(http, "TRANSPORT", atlassian.transport)
    _configure(monkeypatch, atlassian_base_url=SITE, atlassian_email=EMAIL, atlassian_api_token=TOKEN)
    s = owner.get(f"/projects/{project['id']}/integrations/settings", 200).json()
    assert s["atlassian_configured"] is True and s["atlassian_site"] == "awb-test.atlassian.net"
    assert s["mode_blockers"] and "powiązania" in s["mode_blockers"][0]
    detail = owner.put(url, 409, json={"mode": "atlassian"}).json()["detail"]
    assert "powiązania z Jirą lub Confluence (1)" in detail

    [link] = links(owner, project)
    owner.delete(f"/integrations/links/{link['id']}", 204)
    s = owner.put(url, 200, json={"mode": "atlassian"}).json()
    assert s["mode"] == "atlassian" and s["effective_mode"] == "live" and s["mode_blockers"] == []
    overview = owner.get(f"/projects/{project['id']}/integrations", 200).json()
    assert overview["mode"] == "live"
    systems = {x["system"]: x for x in overview["systems"]}
    assert systems["jira"]["simulated"] is False and systems["jira"]["base_url"] == SITE
    assert systems["teams"]["simulated"] is True  # Teams zawsze symulacja (Z14-10)
    # Sterowanie symulacją niedostępne dla projektu na Atlassian.
    resp = owner.put(f"/projects/{project['id']}/integrations/jira/simulation/outage", 409, json={"enabled": True})
    assert "Atlassian Cloud" in resp.json()["detail"]
    # Lider zmienia ustawienia — tryb zostaje.
    owner.put(f"/projects/{project['id']}/integrations/settings", 200, json={"jira_project_key": "kred"})
    s = owner.get(f"/projects/{project['id']}/integrations/settings", 200).json()
    assert s["mode"] == "atlassian" and s["jira_project_key"] == "KRED"
    owner.put(f"/projects/{project['id']}/integrations/settings", 422, json={"jira_project_key": "1 zły"})
    # Klucza Jiry nie zmieniamy przy powiązanych zgłoszeniach (stare powiązania wskazywałyby na inny projekt).
    push_story(owner, project, story)
    resp = owner.put(f"/projects/{project['id']}/integrations/settings", 409, json={"jira_project_key": "INNY"})
    assert "odłącz je" in resp.json()["detail"]
    owner.delete(f"/integrations/links/{links(owner, project)[0]['id']}", 204)

    audit = _audit(owner, workspace)
    changed = [e for e in audit if e["action"] == "integration.mode_changed"]
    assert changed[0]["summary"] == "Projekt KRED przełączono na Atlassian Cloud (awb-test.atlassian.net)"
    # Powrót na symulację.
    assert owner.put(url, 200, json={"mode": "simulation"}).json()["effective_mode"] == "mock"
    get_settings.cache_clear()


def test_obcy_nie_widzi_ustawien_ani_trybu(as_user, project, fake):
    stranger = as_user("obcy@bank.example.com")
    stranger.get(f"/projects/{project['id']}/integrations/settings", 404)
    stranger.put(f"/projects/{project['id']}/integrations/mode", 404, json={"mode": "atlassian"})
    stranger.post(f"/projects/{project['id']}/integrations/check-connection", 404)


def test_klucz_jiry_inny_niz_klucz_projektu(owner, live_project, fake):
    fake.issues = {k.replace("KRED", "KR"): {**v, "key": k.replace("KRED", "KR"),
                   "fields": {**v["fields"], "project": {"key": "KR"}}} for k, v in fake.issues.items()}  # fmt: skip
    owner.put(f"/projects/{live_project['id']}/integrations/settings", 200, json={"jira_project_key": "KR"})
    items = owner.get(f"/projects/{live_project['id']}/integrations/jira/items", 200).json()
    assert [i["external_id"] for i in items] == ["KR-1", "KR-2", "KR-3"]


# ---------------------------------------------------------------- „Sprawdź połączenie” (A-6)


def test_sprawdz_polaczenie(owner, as_user, add_member, project, fake, workspace):
    url = f"/projects/{project['id']}/integrations/check-connection"
    add_member(ANALYST, "analyst")
    as_user(ANALYST).post(url, 403)
    # Projekt jeszcze na symulacji — serwer `live` sprawdza Atlassian przed przełączeniem.
    result = owner.post(url, 200).json()
    assert result["target"] == "atlassian" and result["ok"] is True
    labels = [c["label"] for c in result["checks"]]
    assert labels[0] == "Logowanie do Jiry (awb-test.atlassian.net)" and "Projekt Jiry KRED" in labels
    assert "Przestrzeń Confluence KRED" in labels and "Tworzenie stron w przestrzeni" in labels
    assert result["checks"][0]["detail"] == "Zalogowano jako Konto demo AWB."
    assert not [e for e in _audit(owner, workspace) if e["action"] == "integration.connection_checked"]

    fake.permissions["CREATE_ISSUES"] = False
    result = owner.post(url, 200).json()
    perms = next(c for c in result["checks"] if c["label"] == "Uprawnienia konta w projekcie")
    assert result["ok"] is False and perms["ok"] is False and "tworzenie zgłoszeń" in perms["detail"]

    fake.fail(r"/myself", 401)
    result = owner.post(url, 200).json()
    assert result["ok"] is False and len(result["checks"]) == 1 and "Token Atlassian" in result["checks"][0]["detail"]
    failed = [e for e in _audit(owner, workspace) if e["action"] == "integration.connection_checked"]
    assert len(failed) == 2 and TOKEN not in failed[0]["summary"]


def test_sprawdz_polaczenie_w_symulacji(owner, project):
    result = owner.post(f"/projects/{project['id']}/integrations/check-connection", 200).json()
    assert result["target"] == "simulation" and result["ok"] is True
    assert [c["label"] for c in result["checks"]] == ["Jira: symulacja", "Confluence: symulacja"]


# ---------------------------------------------------------------- kontrakt: symulacja i REST (A-7)


def test_kontrakt_przekazanie_zmiana_w_jirze_i_propozycja(owner, contract, story, workspace):
    project, fake_ = contract
    link = push_story(owner, project, story)
    assert link["sync_status"] == "synced" and link["simulated"] is (fake_ is None)
    art = owner.get(f"/artifacts/{story['id']}", 200).json()
    assert art["status"] == "handed_over"
    key = link["external_id"]

    # Ktoś w Jirze dopisuje kryterium akceptacji.
    if fake_ is None:
        owner.post(
            f"/projects/{project['id']}/integrations/jira/simulation/remote-change", 200, json={"external_id": key}
        )
    else:
        description = adf.split_criteria(fake_.issues[key]["fields"]["description"])[0]
        criteria = [*AC, "Dokument tożsamości klienta musi być ważny."]
        fake_.edit_issue(key, description=adf.text_to_adf(description, criteria))
    result = owner.post(f"/projects/{project['id']}/integrations/check", 200).json()
    assert result["created"] == 1 and result["conflicts"] == 0
    [p] = owner.get(f"/projects/{project['id']}/proposals", 200).json()
    assert p["payload"]["acceptance_criteria"][-1] == "Dokument tożsamości klienta musi być ważny."
    assert {d["field"] for d in p["payload"]["diff"]} == {"acceptance_criteria"}
    owner.post(f"/proposals/{p['id']}/accept", 200)
    [link] = links(owner, project)
    assert link["sync_status"] == "synced"

    # Zmiana w AWB → „Wyślij zmiany” przez kolejkę.
    owner.patch(f"/artifacts/{story['id']}", 200, json={"title": "Dane osobowe Wnioskodawcy (z banku)"})
    assert links(owner, project)[0]["sync_status"] == "local_changes"
    owner.post(f"/integrations/links/{link['id']}/send", 202, json={})
    run_outbox()
    [link] = links(owner, project)
    assert link["sync_status"] == "synced" and link["remote_title"] == "Dane osobowe Wnioskodawcy (z banku)"
    audit = _audit(owner, workspace)
    pushed = next(e for e in audit if e["action"] == "integration.pushed")
    assert pushed["summary"].endswith("(symulacja)") is (fake_ is None)
    if fake_ is not None:
        assert fake_.calls("POST", r"/comment$")  # komentarz „Zaktualizowano z AWB…”


def test_kontrakt_pobierz_z_jiry(owner, contract, process):
    project, fake_ = contract
    owner.put(
        f"/projects/{project['id']}/integrations/settings",
        200,
        json={"step_mapping": [{"match": "scoring", "step_id": process["steps"][2]["id"]}]},
    )
    result = owner.post(f"/projects/{project['id']}/integrations/jira/fetch", 200, json={}).json()
    assert result["created"] >= 2 and result["other_type"] >= 1 and result["truncated"] is False
    proposals = owner.get(f"/projects/{project['id']}/proposals", 200).json()
    scoring = [p for p in proposals if p["step_id"] == process["steps"][2]["id"]]
    assert scoring and scoring[0]["payload"]["step_match"]["match"] == "scoring"
    if fake_ is not None:
        p1 = next(p for p in proposals if p["ref"] == "KRED-1")
        assert p1["payload"]["acceptance_criteria"] == [
            "Decyzja w ciągu 60 sekund.",
            "Wynik zapisany w rejestrze decyzji.",
        ]
        assert p1["external_ref"]["url"] == f"{SITE}/browse/KRED-1" and p1["external_ref"]["revision"] == 4
        # Przyjęcie tworzy storkę powiązaną ze zgłoszeniem — od razu zsynchronizowaną.
        owner.post(f"/proposals/{p1['id']}/accept", 200)
        [link] = links(owner, project)
        assert link["external_id"] == "KRED-1" and link["sync_status"] == "synced"


def test_kontrakt_publikacja_i_strona_jako_zrodlo(owner, contract, story, process):
    project, fake_ = contract
    parent = "1002" if fake_ else "98340"
    link = publish(owner, project, {"subject": "collection", "kind": "stories", "artifact_ids": [story["id"]],
                                    "parent_id": parent})  # fmt: skip
    assert link["sync_status"] == "synced" and link["external_kind"] == "page"
    if fake_ is not None:
        page = fake_.pages[link["external_id"]]
        assert page["parentId"] == "1002" and "Numer PESEL" in page["body"]["storage"]["value"]

    # Ponowna publikacja po zmianie w AWB aktualizuje tę samą stronę.
    owner.patch(f"/artifacts/{story['id']}", 200, json={"title": "Dane osobowe (zmiana)"})
    again = publish(owner, project, {"subject": "collection", "kind": "stories", "artifact_ids": [story["id"]]})
    assert again["external_id"] == link["external_id"] and again["sync_status"] == "synced"

    page_id = "1003" if fake_ else "98315"
    src = owner.post(f"/projects/{project['id']}/sources/confluence", 201, json={"page_id": page_id}).json()
    assert src["kind"] == "document" and src["meta"]["confluence"]["simulated"] is (fake_ is None)
    if fake_ is not None:
        detail = owner.get(f"/sources/{src['id']}", 200).json()
        text = " ".join(f["text"] for f in detail["fragments"])
        assert "18–26 lat" in text and "20 000 zł" in text.replace("\xa0", " ") and "<" not in text


# ---------------------------------------------------------------- kolejka: Retry-After i błędy (A-5)


def test_kolejka_respektuje_retry_after(owner, live_project, story, fake):
    fake.fail(r"POST /rest/api/3/issue$", 429, {}, {"Retry-After": "900"})
    owner.post(f"/artifacts/{story['id']}/integrations/jira/send", 202, json={})
    run_outbox()
    with SessionLocal() as s:
        job = s.scalar(select(IntegrationOutbox))
        assert job.status.value == "retrying" and job.attempts == 1
        assert job.next_attempt_at >= utcnow() + timedelta(minutes=14)  # 15 min z Retry-After, nie 1 min
        assert "ogranicza liczbę zapytań" in job.last_error


def test_kolejka_nie_ponawia_po_wygasnieciu_tokenu(owner, live_project, story, fake):
    fake.fail(r"/rest/api/3/issue/createmeta", 401)
    owner.post(f"/artifacts/{story['id']}/integrations/jira/send", 202, json={})
    run_outbox()
    with SessionLocal() as s:
        job = s.scalar(select(IntegrationOutbox))
        assert job.status.value == "failed" and "Token Atlassian wygasł" in job.last_error
        assert TOKEN not in job.last_error


def test_kolejka_po_awarii_atlassian_wysyla(owner, live_project, story, fake):
    fake.fail(r"POST /rest/api/3/issue$", 502)
    owner.post(f"/artifacts/{story['id']}/integrations/jira/send", 202, json={})
    run_outbox()
    with SessionLocal.begin() as s:
        job = s.scalar(select(IntegrationOutbox))
        assert job.status.value == "retrying"
        job.next_attempt_at = utcnow() - timedelta(seconds=1)
    run_outbox()
    [link] = links(owner, live_project)
    assert link["external_id"] == "KRED-10" and link["sync_status"] == "synced"
    assert link["external_url"] == f"{SITE}/browse/KRED-10"


@pytest.mark.parametrize(
    ("value", "expected"), [("live", "live"), (" LIVE ", "live"), ("off", "off"), ("atlassian", "mock"), ("", "mock")]
)
def test_nieznany_tryb_integracji_nie_wywraca_startu(value, expected):
    from app.config import Settings

    assert Settings(integrations_mode=value).integrations_mode == expected


def test_dane_logowania_bez_bialych_znakow_i_podpowiedzi_przy_401(monkeypatch, fake):
    _configure(monkeypatch, atlassian_email=f"  {EMAIL}\n", atlassian_api_token=f'"{TOKEN} "\n')
    jira = JiraCloudAdapter(get_settings())
    assert jira.list_items("KRED")  # spacje, koniec linii i cudzysłów z panelu nie psują logowania

    fake.fail(r"/myself", 401, {}, {"X-Seraph-LoginReason": "AUTHENTICATED_FAILED"})
    [check] = jira.check_connection("KRED")
    assert check.ok is False and "de***@example.com" in check.detail and "z zakresami" in check.detail
    assert TOKEN not in check.detail
    fake.fail(r"/myself", 401, {}, {"X-Seraph-LoginReason": "AUTHENTICATION_DENIED"})
    assert "CAPTCHA" in jira.check_connection("KRED")[0].detail


def test_zly_format_emaila_atlassian(monkeypatch, owner, project, fake):
    _configure(monkeypatch, atlassian_email="jan@@example.com")
    assert not http.configured(get_settings())
    result = owner.post(f"/projects/{project['id']}/integrations/check-connection", 200).json()
    assert result["ok"] is False and "dokładnie jedna „@”" in result["checks"][0]["detail"]
