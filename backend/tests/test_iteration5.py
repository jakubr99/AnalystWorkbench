"""Iteracja 5: administrator systemu (struktura), lider zespołu (zespół), brakujące powiązania, odrzucanie sugestii."""

import pytest

from tests.conftest import ensure_user

LEAD = "lider@bank.example.com"


@pytest.fixture
def admin(owner):
    """W testach „właściciel” jest administratorem systemu (AWB_ADMIN_EMAILS w conftest)."""
    assert owner.get("/me", 200).json()["user"]["is_admin"] is True
    return owner


@pytest.fixture
def led_workspace(admin):
    """Przestrzeń założona przez administratora; zespół z innym liderem przypisany do projektu (ADR-18)."""
    ws = admin.post("/workspaces", 201, json={"name": "Karty", "slug": "karty"}).json()
    ensure_user(LEAD, "Lider kart")
    team = admin.post(
        "/teams", 201, json={"name": "Zespół kart", "leader": {"email": LEAD, "display_name": "Lider kart"}}
    ).json()
    project = admin.post(
        f"/workspaces/{ws['id']}/projects", 201, json={"key": "KART", "name": "Karty kredytowe", "team_id": team["id"]}
    ).json()
    return {**ws, "team": team, "project": project}


def test_admin_creates_workspace_with_leader(admin, as_user, led_workspace):
    assert led_workspace["role"] is None  # administrator nie należy do zespołu
    assert led_workspace["team"]["role"] is None
    lead = as_user(LEAD)
    me = lead.get("/me", 200).json()
    assert me["user"]["is_admin"] is False
    assert [(w["slug"], w["role"]) for w in me["workspaces"]] == [("karty", "owner")]

    structure = admin.get("/admin/workspaces", 200).json()
    karty = next(w for w in structure if w["slug"] == "karty")
    assert [o["display_name"] for o in karty["owners"]] == ["Lider kart"] and karty["member_count"] == 1
    assert karty["projects"][0]["team"]["name"] == "Zespół kart"

    lead.post("/workspaces", 403, json={"name": "X", "slug": "xx"})  # tylko administrator
    lead.post("/teams", 403, json={"name": "X", "leader": {"email": LEAD}})
    lead.get("/admin/workspaces", 403)


def test_structure_only_by_admin(admin, as_user, led_workspace):
    lead = as_user(LEAD)
    ws = led_workspace["id"]
    lead.post(f"/workspaces/{ws}/projects", 403, json={"key": "KAR2", "name": "Karty debetowe"})
    as_user("obcy@bank.example.com").post(f"/workspaces/{ws}/projects", 404, json={"key": "KAR2", "name": "K"})

    project = led_workspace["project"]
    process = admin.post(
        f"/projects/{project['id']}/processes", 201,
        json={"name": "Wniosek o kartę", "steps": [{"code": "S1", "name": "Dane"}, {"code": "S2", "name": "Limit"}]},
    ).json()  # fmt: skip
    admin.post(f"/processes/{process['id']}/steps", 201, json={"code": "S3", "name": "Wydanie karty"})
    renamed = admin.patch(f"/processes/{process['id']}", 200, json={"name": "Wniosek o kartę kredytową"}).json()
    assert renamed["name"] == "Wniosek o kartę kredytową"
    step = renamed["steps"][0]
    admin.patch(f"/steps/{step['id']}", 200, json={"position": 2})
    assert [s["code"] for s in lead.get(f"/processes/{process['id']}", 200).json()["steps"]] == ["S2", "S3", "S1"]

    lead.post(f"/processes/{process['id']}/steps", 403, json={"code": "S9", "name": "X"})
    lead.patch(f"/processes/{process['id']}", 403, json={"name": "X"})
    lead.patch(f"/projects/{project['id']}", 403, json={"name": "X"})
    # lider widzi strukturę i pracuje w niej (storki), choć jej nie zmienia
    assert [p["key"] for p in lead.get(f"/workspaces/{ws}/projects", 200).json()] == ["KART"]


def test_leader_configures_team(admin, as_user, led_workspace):
    lead = as_user(LEAD)
    ws, tid = led_workspace["id"], led_workspace["team"]["id"]
    for email in ("anna@bank.example.com", "po@bank.example.com", "x@bank.example.com"):
        ensure_user(email)
    m = lead.put(f"/teams/{tid}/members", 200, json={"email": "anna@bank.example.com", "role": "analyst"}).json()
    lead.put(f"/teams/{tid}/members", 200, json={"email": "po@bank.example.com", "role": "contributor"})
    lead.put(f"/teams/{tid}/members", 200, json={"user_id": m["user"]["id"], "role": "owner"})
    roles = {x["user"]["email"]: x["role"] for x in lead.get(f"/workspaces/{ws}/members", 200).json()}
    assert roles == {LEAD: "owner", "anna@bank.example.com": "owner", "po@bank.example.com": "contributor"}

    analyst = as_user("po@bank.example.com")
    analyst.put(f"/teams/{tid}/members", 403, json={"email": "x@bank.example.com", "role": "viewer"})
    as_user("obcy@bank.example.com").get(f"/teams/{tid}", 404)

    lead.delete(f"/teams/{tid}/members/{m['user']['id']}", 204)
    assert "anna@bank.example.com" not in {x["user"]["email"] for x in lead.get(f"/workspaces/{ws}/members").json()}
    as_user("anna@bank.example.com").get(f"/workspaces/{ws}", 404)  # bez zespołu — bez dostępu
    lead_id = next(x["user"]["id"] for x in lead.get(f"/teams/{tid}", 200).json()["members"] if x["role"] == "owner")
    lead.delete(f"/teams/{tid}/members/{lead_id}", 409)  # ostatni lider zostaje
    admin.delete(f"/teams/{tid}/members/{m['user']['id']}", 404)  # już usunięta

    history = lead.get(f"/workspaces/{ws}/audit?action=membership", 200).json()
    assert history[0]["summary"] == "Zespół „Zespół kart”: usunięto anna"


def _ac(*items):
    return {"attributes": {"acceptance_criteria": list(items)}}


def test_missing_link_and_dismissal(owner, project, make_artifact):
    core = make_artifact("C-CORE", type="component", title="System centralny (core banking)")
    make_artifact("T-KB", type="term", title="Kredytobiorca")
    b2 = make_artifact("B-02", **_ac("Integracja z systemem centralnym.", "Wynik kredytu jest zapisany."))
    c1 = make_artifact("C-01", **_ac("W systemie centralnym tworzony jest rachunek."))
    owner.post("/relations", 201, json={"type": "touches", "source_id": c1["id"], "target_id": core["id"]})

    found = owner.get(f"/projects/{project['id']}/reuse-candidates", 200).json()
    assert [(c["kind"], c["occurrences"][0]["story"]["key"], c["library"]["key"]) for c in found] == [
        ("missing_link", "B-02", "C-CORE")  # C-01 już powiązana; „kredytu” to nie „Kredytobiorca”
    ]
    candidate = found[0]
    assert candidate["suggested_relation"] == "touches"

    d = owner.post(
        f"/projects/{project['id']}/reuse-candidates/dismiss", 201,
        json={"fingerprint": candidate["fingerprint"], "reason": "integracja pośrednia, przez szynę"},
    ).json()  # fmt: skip
    assert owner.get(f"/projects/{project['id']}/reuse-candidates", 200).json() == []
    listed = owner.get(f"/projects/{project['id']}/reuse-dismissals", 200).json()
    assert listed[0]["reason"] == "integracja pośrednia, przez szynę" and "B-02 → C-CORE" in listed[0]["summary"]
    owner.post(f"/projects/{project['id']}/reuse-candidates/dismiss", 404, json={"fingerprint": "0" * 64})

    # drobna zmiana zdania (kropka, odmiana) — sugestia nadal odrzucona; istotna zmiana treści — wraca
    owner.patch(
        f"/artifacts/{b2['id']}", 200, json=_ac("Integracja z systemem centralnym", "Wynik kredytu jest zapisany.")
    )
    assert owner.get(f"/projects/{project['id']}/reuse-candidates", 200).json() == []
    owner.patch(
        f"/artifacts/{b2['id']}", 200, json=_ac("Integracja online z systemem centralnym i księgowaniem.", "Wynik.")
    )
    assert len(owner.get(f"/projects/{project['id']}/reuse-candidates", 200).json()) == 1

    # przywrócenie odrzuconej sugestii
    owner.delete(f"/reuse-dismissals/{d['id']}", 204)
    assert owner.get(f"/projects/{project['id']}/reuse-dismissals", 200).json() == []
    actions = [e["action"] for e in owner.get(f"/workspaces/{project['workspace_id']}/audit?action=reuse", 200).json()]
    assert actions == ["reuse.restored", "reuse.dismissed"]


def test_history_restores_full_text_of_old_truncated_entries(owner, make_artifact):
    """Wpisy sprzed zapisu `full_text` (stare bazy) dostają pełną treść przy odczycie historii (uwaga 52)."""
    from sqlalchemy import text as sql

    from app.db import engine

    a = make_artifact("A-01")
    long_text = "Czy wniosek online jest dostępny tylko dla obecnych klientów banku, czy także dla nowych klientów?"
    q = owner.post(f"/artifacts/{a['id']}/questions", 201, json={"text": long_text, "addressees": []}).json()
    with engine.begin() as conn:  # symulacja starego wpisu: bez full_text (wyzwalacz blokuje tylko UPDATE/DELETE)
        conn.execute(
            sql(
                "INSERT INTO audit_events"
                " (workspace_id, occurred_at, actor_type, action, entity_type, entity_id, summary, data)"
                " SELECT workspace_id, now(), actor_type, 'question.created', entity_type, entity_id, :s,"
                " jsonb_build_object('question_id', CAST(:q AS text))"
                " FROM audit_events WHERE action = 'question.created' LIMIT 1"
            ),
            {"s": f"Pytanie #1 do A-01: {long_text[:80]}…", "q": q["id"]},
        )
    history = owner.get(f"/artifacts/{a['id']}/history?action=question", 200).json()
    assert len(history) == 2
    assert all(e["data"]["full_text"] == long_text for e in history)


def test_reuse_candidates_visibility_by_role(add_member, owner, workspace, project, make_artifact, as_user):
    """Lider zespołu widzi wszystkie propozycje do biblioteki, analityk tylko te z własnych storek (uwaga 53)."""
    ws = workspace["id"]
    add_member("anna@bank.example.com", "analyst")
    add_member("jan@bank.example.com", "analyst")
    ids = {m["user"]["email"]: m["user"]["id"] for m in owner.get(f"/workspaces/{ws}/members", 200).json()}
    pesel = "Numer PESEL jest walidowany (11 cyfr, suma kontrolna)."
    make_artifact("A-02", owner_id=ids["anna@bank.example.com"], **_ac(pesel))
    make_artifact("B-01", owner_id=ids["jan@bank.example.com"], **_ac(pesel))
    make_artifact("C-01", owner_id=ids["jan@bank.example.com"], **_ac("Adres jest edytowalny w całym formularzu."))
    make_artifact("C-02", owner_id=ids["jan@bank.example.com"], **_ac("Adres jest edytowalny w całym formularzu."))
    url = f"/projects/{project['id']}/reuse-candidates"

    def keys(api):
        return sorted(sorted(o["story"]["key"] for o in c["occurrences"]) for c in api.get(url, 200).json())

    assert keys(owner) == [["A-02", "B-01"], ["C-01", "C-02"]]  # lider: wszystkie
    assert keys(as_user("anna@bank.example.com")) == [["A-02", "B-01"]]  # tylko dotyczące jej storek
    assert keys(as_user("jan@bank.example.com")) == [["A-02", "B-01"], ["C-01", "C-02"]]
    fingerprint = next(
        c["fingerprint"] for c in owner.get(url, 200).json() if c["occurrences"][0]["story"]["key"] == "C-01"
    )
    as_user("anna@bank.example.com").post(f"{url}/dismiss", 404, json={"fingerprint": fingerprint})


def test_dismissals_are_personal_leader_sees_all(add_member, owner, workspace, project, make_artifact, as_user):
    """Odrzucone sugestie: każdy widzi własne, lider wszystkie — z osobą i datą (uwaga 53)."""
    ws = workspace["id"]
    add_member("anna@bank.example.com", "analyst")
    add_member("jan@bank.example.com", "analyst")
    ids = {m["user"]["email"]: m["user"]["id"] for m in owner.get(f"/workspaces/{ws}/members", 200).json()}
    pesel = "Numer PESEL jest walidowany (11 cyfr, suma kontrolna)."
    make_artifact("A-02", owner_id=ids["anna@bank.example.com"], **_ac(pesel))
    make_artifact("B-01", owner_id=ids["jan@bank.example.com"], **_ac(pesel))
    anna, jan = as_user("anna@bank.example.com"), as_user("jan@bank.example.com")
    base = f"/projects/{project['id']}"
    fingerprint = anna.get(f"{base}/reuse-candidates", 200).json()[0]["fingerprint"]

    d = anna.post(f"{base}/reuse-candidates/dismiss", 201, json={"fingerprint": fingerprint, "reason": "celowe"}).json()
    assert anna.get(f"{base}/reuse-candidates", 200).json() == []  # dla Anny ukryta
    assert len(jan.get(f"{base}/reuse-candidates", 200).json()) == 1  # dla Jana nadal widoczna
    assert len(anna.get(f"{base}/reuse-dismissals", 200).json()) == 1
    assert jan.get(f"{base}/reuse-dismissals", 200).json() == []
    seen = owner.get(f"{base}/reuse-dismissals", 200).json()
    assert len(seen) == 1 and seen[0]["dismissed_by_name"] and seen[0]["created_at"]
    jan.delete(f"/reuse-dismissals/{d['id']}", 404)  # cudzego nie przywróci
    owner.delete(f"/reuse-dismissals/{d['id']}", 204)  # lider może
    assert len(anna.get(f"{base}/reuse-candidates", 200).json()) == 1
