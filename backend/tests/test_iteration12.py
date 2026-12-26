"""Iteracja 12 (ADR-27): sprinty projektu z datami, termin gotowości storki, zamknięcie sprintu i pulpit lidera."""

import uuid
from datetime import date, timedelta

import pytest
from alembic.config import Config
from sqlalchemy import text

from alembic import command
from app.db import engine
from app.services import planning as pl

from .conftest import BACKEND_DIR

TODAY = pl.today()


def d(x: date) -> str:
    return x.isoformat()


def sprint(owner, project, start: date, length=14, **extra):
    body = {"starts_on": d(start), "ends_on": d(start + timedelta(days=length - 1)), **extra}
    return owner.post(f"/projects/{project['id']}/sprints", 201, json=body).json()


def story(make_artifact, key, step_id=None, **extra):
    return make_artifact(key, step_id=step_id, **extra) if step_id else make_artifact(key, **extra)


def set_status(api, a, *path):
    for s in path:
        api.post(f"/artifacts/{a['id']}/status", 200, json={"status": s})


# ---------------------------------------------------------------- dni robocze i termin


def test_dni_robocze_i_termin_ze_sprintu():
    mon = date(2027, 1, 11)  # poniedziałek
    assert pl.add_workdays(mon, -2) == date(2027, 1, 7)  # czwartek — przykład z planu (sekcja 3)
    assert pl.add_workdays(date(2027, 1, 8), 1) == mon  # piątek + 1 dzień roboczy = poniedziałek
    assert pl.workdays_between(date(2027, 1, 8), mon) == 1
    assert pl.workdays_between(mon, date(2027, 1, 8)) == -1
    assert pl.range_pl(date(2027, 1, 5), date(2027, 1, 9)) == "5–9 stycznia"
    assert pl.range_pl(date(2026, 12, 28), date(2027, 1, 3)) == "28 grudnia – 3 stycznia"


# ---------------------------------------------------------------- sprinty


def test_sprinty_tworzenie_nakladanie_i_kolejne(owner, project):
    s1 = sprint(owner, project, TODAY - timedelta(days=3), goal="Wniosek online")
    assert s1["number"] == 1 and s1["name"] == "Sprint 1" and s1["state"] == "active"
    assert s1["due"] == d(pl.add_workdays(TODAY - timedelta(days=3), -2))

    # Nakładanie się dat — komunikat po polsku z nazwą i datami.
    r = owner.post(
        f"/projects/{project['id']}/sprints",
        409,
        json={"starts_on": d(TODAY), "ends_on": d(TODAY + timedelta(days=5))},
    )
    assert "Sprint 2 nakłada się na Sprint 1" in r.json()["detail"]
    r = owner.post(
        f"/projects/{project['id']}/sprints", 422, json={"starts_on": d(TODAY), "ends_on": d(TODAY)}
    )  # fmt: skip
    assert "późniejsza" in r.json()["detail"]

    created = owner.post(f"/projects/{project['id']}/sprints/generate", 201, json={"count": 2}).json()
    assert [s["number"] for s in created] == [2, 3]
    assert created[0]["starts_on"] == d(date.fromisoformat(s1["ends_on"]) + timedelta(days=1))
    assert created[1]["state"] == "planned"

    plan = owner.get(f"/projects/{project['id']}/sprints", 200).json()
    assert plan["can_manage"] is True and plan["settings"]["sprint_length_days"] == 14
    assert [s["name"] for s in plan["sprints"]] == ["Sprint 1", "Sprint 2", "Sprint 3"]

    # Zmiana dat i celu, audyt.
    owner.patch(f"/sprints/{created[1]['id']}", 200, json={"goal": "Umowa", "name": "Wydanie marcowe"})
    hist = owner.get(f"/workspaces/{project['workspace_id']}/audit", 200).json()
    actions = [e["action"] for e in hist]
    assert "sprint.created" in actions and "sprint.updated" in actions


def test_uprawnienia_do_sprintow(owner, as_user, add_member, project):
    add_member("analityk@bank.example.com", "analyst")
    analyst = as_user("analityk@bank.example.com")
    r = analyst.post(
        f"/projects/{project['id']}/sprints", 403, json={"starts_on": d(TODAY), "ends_on": d(TODAY + timedelta(13))}
    )
    assert "lider zespołu projektu" in r.json()["detail"]
    assert analyst.get(f"/projects/{project['id']}/sprints", 200).json()["can_manage"] is False
    as_user("obcy@bank.example.com").get(f"/projects/{project['id']}/sprints", 404)
    analyst.patch(f"/projects/{project['id']}/planning-settings", 403, json={"wip_limit": 3})
    s = owner.patch(f"/projects/{project['id']}/planning-settings", 200, json={"wip_limit": 3}).json()
    assert s["wip_limit"] == 3


def test_zmiana_sprintu_storki_bez_nowej_wersji(owner, project, make_artifact):
    s1 = sprint(owner, project, TODAY + timedelta(days=20))
    s2 = sprint(owner, project, TODAY + timedelta(days=34))
    a = make_artifact("A-01")
    out = owner.patch(f"/artifacts/{a['id']}", 200, json={"sprint_id": s1["id"]}).json()
    assert out["current_version"] == 1 and out["sprint"]["name"] == "Sprint 1"
    assert out["due_source"] == "sprint" and out["due"] == s1["due"] and out["due_state"] == "ok"

    out = owner.patch(f"/artifacts/{a['id']}", 200, json={"sprint_id": s2["id"]}).json()
    assert out["current_version"] == 1  # niezmiennik 1 po ADR-27: sprint to pole planowania
    hist = owner.get(f"/artifacts/{a['id']}/history", 200).json()
    moved = next(e for e in hist if e["action"] == "artifact.planning_changed")
    assert moved["summary"] == "Przeniesiono A-01 ze Sprintu 1 do Sprintu 2"
    assert moved["data"]["from_number"] == 1 and moved["data"]["to_number"] == 2

    # Termin ręczny ma pierwszeństwo (Z12-8).
    manual = pl.add_workdays(TODAY, 1)
    out = owner.patch(f"/artifacts/{a['id']}", 200, json={"due_date": d(manual)}).json()
    assert out["due_source"] == "manual" and out["due"] == d(manual) and out["due_state"] == "due_soon"
    assert out["current_version"] == 1

    # Filtr listy po sprincie i stanie terminu.
    lst = owner.get(f"/projects/{project['id']}/artifacts", 200, params={"due_state": "due_soon"}).json()
    assert [x["key"] for x in lst] == ["A-01"]
    lst = owner.get(f"/projects/{project['id']}/artifacts", 200, params={"sprint_id": s1["id"]}).json()
    assert lst == []

    # Sprint z innego projektu / element biblioteki → 422.
    rule = make_artifact("R-01", type="rule")
    owner.patch(f"/artifacts/{rule['id']}", 422, json={"sprint_id": s1["id"]})


def test_stany_terminu(owner, project, make_artifact):
    past = sprint(owner, project, TODAY - timedelta(days=30))  # zakończony
    a = make_artifact("A-01", sprint_id=past["id"])
    assert a["due_state"] == "overdue" and a["due_days"] < 0
    b = make_artifact("A-02", sprint_id=past["id"])
    set_status(owner, b, "in_analysis", "in_review", "approved")
    assert owner.get(f"/artifacts/{b['id']}", 200).json()["due_state"] == "done_late"
    c = make_artifact("A-03", sprint_id=past["id"])
    set_status(owner, c, "on_hold")
    assert owner.get(f"/artifacts/{c['id']}", 200).json()["due_state"] == "none"

    sprints = owner.get(f"/projects/{project['id']}/sprints", 200).json()["sprints"]
    assert sprints[0]["state"] == "overdue" and sprints[0]["not_ready_count"] == 1


def test_zamkniecie_sprintu_przez_lidera(owner, as_user, add_member, project, make_artifact):
    s1 = sprint(owner, project, TODAY - timedelta(days=20))
    s2 = sprint(owner, project, TODAY - timedelta(days=6))
    a = make_artifact("A-01", sprint_id=s1["id"])
    b = make_artifact("A-02", sprint_id=s1["id"])
    done = make_artifact("A-03", sprint_id=s1["id"])
    set_status(owner, done, "in_analysis", "in_review", "approved")

    add_member("analityk@bank.example.com", "analyst")
    as_user("analityk@bank.example.com").post(f"/sprints/{s1['id']}/close", 403, json={})

    res = owner.post(
        f"/sprints/{s1['id']}/close", 200, json={"default_action": "move", "decisions": {b["id"]: "unassign"}}
    ).json()
    assert [x["key"] for x in res["moved"]] == ["A-01"] and [x["key"] for x in res["unassigned"]] == ["A-02"]
    assert res["sprint"]["state"] == "closed"
    assert owner.get(f"/artifacts/{a['id']}", 200).json()["sprint"]["id"] == s2["id"]
    assert owner.get(f"/artifacts/{b['id']}", 200).json()["sprint"] is None
    assert owner.get(f"/artifacts/{done['id']}", 200).json()["sprint"]["id"] == s1["id"]

    # Zamkniętego sprintu nie można wybrać dla storki; ponowne otwarcie — lider.
    owner.patch(f"/artifacts/{b['id']}", 409, json={"sprint_id": s1["id"]})
    owner.post(f"/sprints/{s1['id']}/close", 409, json={})
    assert owner.post(f"/sprints/{s1['id']}/reopen", 200).json()["state"] == "to_close"

    hist = owner.get(f"/artifacts/{a['id']}/history", 200).json()
    assert any("(zamknięcie sprintu)" in e["summary"] for e in hist)

    # Pulpit: przeniesienia przy zamknięciu ostatniego zamkniętego sprintu (KPI 10).
    owner.post(f"/sprints/{s1['id']}/close", 200, json={"default_action": "unassign"})
    dash = owner.get(f"/projects/{project['id']}/dashboard", 200).json()
    assert dash["moved_last_sprint"]["count"] == 1


def test_zamkniecie_bez_nastepnego_sprintu_i_usuwanie(owner, project, make_artifact):
    s1 = sprint(owner, project, TODAY - timedelta(days=20))
    make_artifact("A-01", sprint_id=s1["id"])
    r = owner.post(f"/sprints/{s1['id']}/close", 409, json={"default_action": "move"})
    assert "Nie ma następnego sprintu" in r.json()["detail"]
    r = owner.delete(f"/sprints/{s1['id']}", 409)
    assert "ma przypisane storki (1)" in r.json()["detail"]
    s2 = sprint(owner, project, TODAY + timedelta(days=40))
    owner.delete(f"/sprints/{s2['id']}", 204)


# ---------------------------------------------------------------- pulpit lidera


@pytest.fixture
def planned(owner, add_member, project, process, make_artifact, as_user):
    """Projekt z sprintem zakończonym, trwającym i następnym oraz storkami dwóch analityków."""
    add_member("analityk.a@bank.example.com", "analyst")
    add_member("analityk.b@bank.example.com", "analyst")
    users = {u["email"]: u["id"] for u in owner.get("/users", 200).json()}
    a_id, b_id = users["analityk.a@bank.example.com"], users["analityk.b@bank.example.com"]
    next_start = pl.add_workdays(TODAY, 4)  # termin następnego sprintu za 2 dni robocze
    old = sprint(owner, project, next_start - timedelta(days=28))
    cur = sprint(owner, project, next_start - timedelta(days=14))
    nxt = sprint(owner, project, next_start)
    later = sprint(owner, project, next_start + timedelta(days=14))
    steps = process["steps"]
    s = {
        "late": make_artifact("A-01", sprint_id=old["id"], owner_id=a_id, step_id=steps[0]["id"]),
        "soon": make_artifact("B-01", sprint_id=nxt["id"], owner_id=b_id, step_id=steps[2]["id"]),
        "ready": make_artifact("B-02", sprint_id=nxt["id"], owner_id=b_id, step_id=steps[2]["id"]),
        "review": make_artifact("B-03", sprint_id=cur["id"], owner_id=b_id, step_id=steps[1]["id"]),
        "later": make_artifact("A-02", sprint_id=later["id"], owner_id=a_id, step_id=steps[0]["id"]),
        "loose": make_artifact("A-03", step_id=steps[0]["id"]),
    }
    set_status(owner, s["soon"], "in_analysis")
    set_status(owner, s["ready"], "in_analysis", "in_review", "approved")
    set_status(owner, s["review"], "in_analysis", "in_review")
    owner.post(
        f"/artifacts/{s['late']['id']}/questions",
        201,
        json={"text": "Które zgody są obowiązkowe?", "addressees": ["Compliance"], "priority": "krytyczny"},
    )
    owner.post(
        f"/artifacts/{s['soon']['id']}/questions",
        201,
        json={"text": "Skąd dane o dochodach?", "addressees": ["Ryzyko"], "priority": "wysoki"},
    )
    # B-03 (trwający sprint) zależy od A-02 z późniejszego sprintu — zła kolejność.
    owner.post(
        "/relations", 201, json={"source_id": s["review"]["id"], "target_id": s["later"]["id"], "type": "depends_on"}
    )
    return {"stories": s, "sprints": {"old": old, "cur": cur, "next": nxt}, "a": a_id, "b": b_id}


def test_pulpit_lidera_zespolu(owner, project, planned):
    dash = owner.get(f"/projects/{project['id']}/dashboard", 200).json()
    assert dash["scope"] == "team"
    # KPI 0: zakończony sprint z niegotową storką → przeterminowany.
    assert [s["name"] for s in dash["sprints_attention"]] == ["Sprint 1"]
    assert dash["sprints_attention"][0]["state"] == "overdue"
    # KPI 1: po terminie z przyczyną (najdłużej po terminie u góry); B-03 z trwającego sprintu też jest po terminie,
    # bo termin gotowości minął przed startem sprintu.
    assert [i["key"] for i in dash["overdue"]] == ["A-01", "B-03"]
    assert "otwarte pytanie do biznesu" in dash["overdue"][0]["reasons"]
    assert "czeka na weryfikację" in dash["overdue"][1]["reasons"]
    # KPI 2: zbliża się termin z ryzykiem (w analizie, ≤ 2 dni robocze, otwarte pytanie).
    soon = dash["due_soon"]
    assert [i["key"] for i in soon] == ["B-01"] and soon[0]["risk"] is True and soon[0]["days"] == 2
    # KPI 3: gotowość następnego sprintu.
    ns = dash["next_sprint"]
    assert ns["sprint"]["name"] == "Sprint 3" and ns["total"] == 2 and ns["ready"] == 1 and ns["percent"] == 50
    assert ns["workdays_to_due"] == 2
    # KPI 5: obłożenie — limit z ustawień.
    wl = {w["user_id"]: w for w in dash["workload"]}
    assert wl[planned["b"]]["in_progress"] == 1 and wl[planned["b"]]["in_review"] == 1
    assert wl[planned["b"]]["limit"] == 5 and wl[planned["b"]]["over_limit"] is False
    # KPI 6: trwający + 2 planowane sprinty.
    assert [s["name"] for s in dash["sprint_load"]["sprints"]] == ["Sprint 2", "Sprint 3", "Sprint 4"]
    # KPI 7: dziury w planie.
    assert [i["key"] for i in dash["gaps"]["no_sprint"]] == ["A-03"]
    assert [i["key"] for i in dash["gaps"]["no_owner"]] == ["A-03"]
    # KPI 8: czeka na weryfikację.
    assert [i["key"] for i in dash["waiting_review"]["items"]] == ["B-03"]
    # KPI 9: pytania blokujące terminy (storka po terminie i storka następnego sprintu).
    assert {q["story"]["key"] for q in dash["blocking_questions"]["items"]} == {"A-01", "B-01"}
    assert {a["name"] for a in dash["blocking_questions"]["by_addressee"]} == {"Compliance", "Ryzyko"}
    # KPI 14: zależność w złej kolejności.
    wo = dash["wrong_order"]
    assert len(wo) == 1 and wo[0]["story"]["key"] == "B-03" and "późniejszego sprintu" in wo[0]["reason"]

    # Filtry: analityk, sprint.
    only_a = owner.get(f"/projects/{project['id']}/dashboard", 200, params={"owner_id": planned["a"]}).json()
    assert [i["key"] for i in only_a["overdue"]] == ["A-01"] and only_a["due_soon"] == []
    by_sprint = owner.get(
        f"/projects/{project['id']}/dashboard", 200, params={"sprint_id": planned["sprints"]["next"]["id"]}
    ).json()
    assert by_sprint["overdue"] == [] and [i["key"] for i in by_sprint["due_soon"]] == ["B-01"]


def test_pulpit_lidera_procesu_i_analityka(owner, as_user, add_member, workspace, project, process, planned):
    # Drugi proces z liderem — analityk A (ADR-28: lider procesu bez roli lidera zespołu).
    body = {"name": "Inny proces", "steps": [{"code": "X1", "name": "X"}]}
    other = owner.post(f"/projects/{project['id']}/processes", 201, json=body).json()
    owner.put(f"/processes/{other['id']}/lead", 200, json={"user_id": planned["a"]})
    a = as_user("analityk.a@bank.example.com")
    dash = a.get(f"/projects/{project['id']}/dashboard", 200).json()
    assert dash["scope"] == "process" and [p["name"] for p in dash["processes"]] == ["Inny proces"]
    assert dash["overdue"] == [] and dash["workload"][0]["items"] == []  # storki A są w innym procesie
    a.get(f"/projects/{project['id']}/dashboard", 403, params={"process_id": process["id"]})

    # Analityk bez procesu → tylko „Moje terminy”.
    b = as_user("analityk.b@bank.example.com")
    mine = b.get(f"/projects/{project['id']}/dashboard", 200).json()
    assert mine["scope"] == "mine" and [i["key"] for i in mine["due_soon"]] == ["B-01"]
    assert mine["workload"] == [] and mine["sprints_attention"] == []

    add_member("czytelnik@bank.example.com", "viewer")
    as_user("czytelnik@bank.example.com").get(f"/projects/{project['id']}/dashboard", 403)
    # Administrator spoza przestrzeni nie widzi treści (ADR-16).
    as_user("obcy@bank.example.com").get(f"/projects/{project['id']}/dashboard", 404)


# ---------------------------------------------------------------- migracja


def test_migracja_zamienia_liczby_sprintow_na_sprinty_bez_dat():
    cfg = Config(f"{BACKEND_DIR}/alembic.ini")
    cfg.set_main_option("script_location", f"{BACKEND_DIR}/alembic")
    command.downgrade(cfg, "cfe2120c7783")
    try:
        ws, proj, art = uuid.uuid4(), uuid.uuid4(), uuid.uuid4()
        with engine.begin() as c:
            c.execute(
                text("INSERT INTO workspaces (id, name, slug, created_at) VALUES (:i, 'W', 'w', now())"), {"i": ws}
            )
            c.execute(
                text(
                    "INSERT INTO projects (id, workspace_id, key, name, archived, created_at)"
                    " VALUES (:i, :w, 'K', 'K', false, now())"
                ),
                {"i": proj, "w": ws},
            )
            c.execute(
                text(
                    "INSERT INTO artifacts (id, workspace_id, project_id, type, key, title, status, current_version,"
                    " review_required, created_at, updated_at) VALUES (:i, :w, :p, 'story', 'A-01', 'T', 'draft', 2,"
                    " false, now(), now())"
                ),
                {"i": art, "w": ws, "p": proj},
            )
            for v, n in ((1, 3), (2, 7)):
                c.execute(
                    text(
                        "INSERT INTO artifact_versions (id, artifact_id, version, title, attributes, origin,"
                        " created_at) VALUES (:i, :a, :v, 'T', CAST(:attrs AS jsonb), 'human', now())"
                    ),
                    {"i": uuid.uuid4(), "a": art, "v": v, "attrs": f'{{"sprint": {n}}}'},
                )
        command.upgrade(cfg, "head")
        with engine.begin() as c:
            rows = c.execute(text("SELECT number, name, starts_on FROM sprints")).all()
            assert rows == [(7, "Sprint 7", None)]  # z bieżącej wersji, bez dat (Z12-3)
            sid = c.execute(text("SELECT sprint_id FROM artifacts WHERE id = :i"), {"i": art}).scalar()
            assert sid is not None
            attrs = c.execute(text("SELECT attributes FROM artifact_versions WHERE version = 2")).scalar()
            assert attrs == {"sprint": 7}  # wersje nie są przepisywane
        command.downgrade(cfg, "cfe2120c7783")
        with engine.begin() as c:
            assert c.execute(text("SELECT to_regclass('sprints')")).scalar() is None
    finally:
        command.upgrade(cfg, "head")


# ---------------------------------------------------------------- dane przykładowe (scenariusz demo, sekcja 7)


def test_seed_scenariusz_pulpitu(as_user):
    from app.db import SessionLocal
    from app.seed.kredyt import seed

    with SessionLocal.begin() as s:
        seed(s)
    lead = as_user("lider@bank.example.com")
    ws = lead.get("/me", 200).json()["workspaces"][0]
    project = lead.get(f"/workspaces/{ws['id']}/projects", 200).json()[0]
    plan = lead.get(f"/projects/{project['id']}/sprints", 200).json()
    states = {s["name"]: s["state"] for s in plan["sprints"]}
    # Iteracja 13 (D-02): Sprinty 4–5 zamknięte, trwa 6, planowany 7 — demo nie zaczyna się od alarmów.
    assert states["Sprint 6"] == "active" and states["Sprint 7"] == "planned"
    assert states["Sprint 4"] == "closed" and states["Sprint 5"] == "closed"

    dash = lead.get(f"/projects/{project['id']}/dashboard", 200).json()
    assert sorted(i["key"] for i in dash["overdue"]) == ["A-04", "B-01"]
    assert {"A-01", "A-03"} <= {i["key"] for i in dash["due_soon"]}
    b02 = next(i for i in dash["due_soon"] if i["key"] == "B-02")
    assert b02["risk"] is True and b02["days"] == 2
    assert dash["next_sprint"]["sprint"]["name"] == "Sprint 7"
    over = [w["name"] for w in dash["workload"] if w["over_limit"]]
    assert over == ["Analityk B — scoring i decyzja"]
    pairs = {(w["story"]["key"], w["depends_on"]["key"]) for w in dash["wrong_order"]}
    assert ("A-04", "B-03") in pairs and ("B-03", "B-02") in pairs

    stories = lead.get(f"/projects/{project['id']}/artifacts?type=story", 200).json()
    assert all("sprint" not in s["attributes"] for s in stories)
    assert {s["key"]: s["sprint"]["number"] for s in stories}["C-01"] == 8


def test_administrator_spoza_przestrzeni(owner, client, project, make_artifact):
    """Administrator bez członkostwa zarządza sprintami (Z12-1), ale nie widzi treści ani pulpitu (ADR-16)."""
    from app.db import SessionLocal
    from app.models import User

    from .conftest import Api

    with SessionLocal.begin() as s:
        s.add(User(email="admin2@bank.example.com", display_name="Admin 2", is_admin=True))
    admin = Api(client, "admin2@bank.example.com")
    s1 = sprint(admin, project, TODAY - timedelta(days=20))
    sprint(admin, project, TODAY + timedelta(days=30))
    make_artifact("A-01", sprint_id=s1["id"])
    assert len(admin.get(f"/projects/{project['id']}/sprints", 200).json()["sprints"]) == 2
    res = admin.post(f"/sprints/{s1['id']}/close", 200, json={"default_action": "move"}).json()
    assert res["moved_count"] == 1 and res["moved"] == []
    admin.get(f"/projects/{project['id']}/dashboard", 404)


def test_dni_robocze_bez_polskich_swiat_adr38():
    """ADR-38: termin gotowości pomija polskie święta ustawowe (także ruchome i Wigilię od 2025)."""
    assert pl.add_workdays(date(2026, 12, 23), 1) == date(2026, 12, 28)  # 24–26.12 wolne, potem weekend
    assert pl.add_workdays(date(2027, 3, 30), -1) == date(2027, 3, 26)  # poniedziałek wielkanocny 29.03
    assert not pl.is_workday(date(2027, 5, 27))  # Boże Ciało
    assert pl.is_workday(date(2024, 12, 24))  # Wigilia przed 2025 r. była dniem roboczym
    assert pl.workdays_between(date(2027, 1, 5), date(2027, 1, 7)) == 1  # 6.01 — Trzech Króli
