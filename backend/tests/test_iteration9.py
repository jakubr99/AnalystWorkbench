"""Iteracja 9: szablony storek (wymuszane przed weryfikacją), asystent storki bez AI — sprawdzenie szkicu na żywo."""

from app.db import SessionLocal
from app.models import StoryTemplate
from app.seed.kredyt import TEMPLATES
from app.seed.kredyt import seed as load_seed

TEMPLATE = {
    "name": "Integracja z systemem",
    "description": "Wymiana danych z systemem.",
    "body": "<h2>Kontekst</h2><p>{po co}</p><h2>Obsługa błędów</h2><p>{co gdy błąd}</p>",
    "required_sections": ["Kontekst", "Obsługa błędów"],
    "criteria": ["System {system} zwraca dane."],
    "min_criteria": 2,
    "require_negative": True,
    "min_body_words": 15,
}

GOOD_BODY = (
    "<p>Jako Bank chcę pobrać raport z BIK, aby ocenić historię kredytową Wnioskodawcy.</p>"
    "<h2>Kontekst</h2><p>Zapytanie wykonujemy po złożeniu zgód, przed scoringiem.</p>"
    "<h2>Obsługa błędów</h2><p>Brak odpowiedzi BIK kieruje wniosek do analityka ręcznie.</p>"
)


def _status(api, artifact, to, expected=200):
    return api.post(f"/artifacts/{artifact['id']}/status", expected, json={"status": to})


def _check(api, project, **body):
    return api.post(f"/projects/{project['id']}/story-check", 200, json=body).json()


def test_templates_managed_by_team_lead(owner, as_user, add_member, workspace, project):
    add_member("analityk@bank.example.com", "analyst")
    analyst = as_user("analityk@bank.example.com")
    analyst.post(f"/workspaces/{workspace['id']}/story-templates", 403, json=TEMPLATE)
    t = owner.post(f"/workspaces/{workspace['id']}/story-templates", 201, json=TEMPLATE).json()
    assert t["required_sections"] == ["Kontekst", "Obsługa błędów"] and t["used_by"] == 0
    owner.post(f"/workspaces/{workspace['id']}/story-templates", 409, json=TEMPLATE)  # nazwa zajęta

    assert [x["name"] for x in analyst.get(f"/workspaces/{workspace['id']}/story-templates", 200).json()] == [
        "Integracja z systemem"
    ]
    analyst.patch(f"/story-templates/{t['id']}", 403, json={"min_criteria": 3})
    owner.patch(f"/story-templates/{t['id']}", 200, json={"min_criteria": 3})
    owner.patch(f"/story-templates/{t['id']}", 200, json={"archived": True})
    assert owner.get(f"/workspaces/{workspace['id']}/story-templates", 200).json() == []
    assert len(owner.get(f"/workspaces/{workspace['id']}/story-templates?include_archived=true", 200).json()) == 1
    as_user("obcy@bank.example.com").get(f"/story-templates/{t['id']}", 404)

    actions = [h["action"] for h in owner.get(f"/workspaces/{workspace['id']}/audit", 200).json()]
    assert {"story_template.created", "story_template.updated", "story_template.archived"} <= set(actions)


def test_template_blocks_review_until_story_is_complete(owner, workspace, make_artifact):
    t = owner.post(f"/workspaces/{workspace['id']}/story-templates", 201, json=TEMPLATE).json()
    a = make_artifact(
        "A-01",
        body=TEMPLATE["body"],
        attributes={"template_id": t["id"], "acceptance_criteria": ["System {system} zwraca dane."]},
    )
    _status(owner, a, "in_analysis")
    options = {o["status"]: o for o in owner.get(f"/artifacts/{a['id']}/status-options", 200).json()}
    reason = options["in_review"]["reason"]
    assert options["in_review"]["allowed"] is False
    for expected in ("brak formy", "sekcja „Kontekst”", "za mało kryteriów", "scenariusza negatywnego", "{system}"):
        assert expected in reason, reason
    detail = _status(owner, a, "in_review", 409).json()["detail"]
    assert detail.startswith("Nie można przekazać do weryfikacji: uzupełnij storkę")

    owner.patch(
        f"/artifacts/{a['id']}",
        200,
        json={
            "body": GOOD_BODY,
            "attributes": {
                "template_id": t["id"],
                "acceptance_criteria": [
                    "BIK zwraca raport w czasie nie dłuższym niż 5 s.",
                    "Gdy BIK nie odpowiada, wniosek trafia do kolejki ręcznej.",
                ],
            },
        },
    )
    _status(owner, a, "in_review")
    _status(owner, a, "approved")
    templates = owner.get(f"/workspaces/{workspace['id']}/story-templates", 200).json()
    assert templates[0]["used_by"] == 1


def test_story_without_template_needs_story_form_and_criteria(owner, make_artifact):
    a = make_artifact("A-01", body="Ekran wniosku.", attributes={})
    _status(owner, a, "in_analysis")
    detail = _status(owner, a, "in_review", 409).json()["detail"]
    assert "brak formy „Jako… chcę… aby…”" in detail and "brak kryteriów akceptacji" in detail


def test_story_check_hints_and_library_suggestions(owner, workspace, project, process, make_artifact):
    step = process["steps"][0]
    rule = make_artifact("R-01", type="rule", title="Maksymalna kwota kredytu w kanale online wynosi 50 000 zł.")
    term = owner.post(
        f"/workspaces/{workspace['id']}/artifacts",
        201,
        json={"type": "term", "key": "T-KLIENT", "title": "Klient banku"},
    ).json()
    nfr = make_artifact("NFR-01", type="nfr", title="Czas wyświetlenia formularza wniosku")
    other = make_artifact(
        "A-02",
        step_id=step["id"],
        body="Jako Wnioskodawca chcę złożyć wniosek o kredyt online w aplikacji, aby szybko dostać pieniądze.",
        attributes={"acceptance_criteria": ["Wnioskodawca wybiera kwotę kredytu online."]},
    )
    owner.post(f"/artifacts/{other['id']}/questions", 201, json={"text": "Jaki limit kwoty?"})

    r = _check(
        owner,
        project,
        title="Wniosek o kredyt online",
        body="<p>Jako Wnioskodawca chcę złożyć wniosek o kredyt online w aplikacji, aby dostać pieniądze. "
        "Dane Klienta pobieramy z systemu. Zob. NFR-01.</p>",
        acceptance_criteria=[
            "Maksymalna kwota kredytu online wynosi 80 000 zł.",
            "Formularz ładuje się szybko.",
        ],
        step_id=step["id"],
    )
    assert r["template_name"] is None and r["ready_for_review"] is True
    codes = [h["code"] for h in r["hints"]]
    assert "ambiguous" in codes and "negative" in codes and "term" in codes
    links = {s["artifact"]["key"]: s for s in r["links"]}
    assert links["R-01"]["kind"] == "library_match" and links["R-01"]["relation_type"] == "applies"
    assert links["R-01"]["value_conflict"] == ["50000", "80000"]
    assert links["NFR-01"]["kind"] == "reference" and links["NFR-01"]["relation_type"] == "constrained_by"
    assert "T-KLIENT" not in links  # „Klient” to nie „Klient banku” — tylko ostrzeżenie o spójności
    assert [s["artifact"]["key"] for s in r["similar"]] == ["A-02"]
    assert [(q["story"]["key"], q["text"]) for q in r["questions"]] == [("A-02", "Jaki limit kwoty?")]

    # powiązanie usuwa sugestię (zostaje tylko konflikt wartości bez przycisku „powiąż”)
    owner.post("/relations", 201, json={"source_id": other["id"], "target_id": rule["id"], "type": "applies"})
    r = _check(
        owner,
        project,
        artifact_id=other["id"],
        title="Wniosek",
        body="Jako Wnioskodawca chcę wniosek, aby kredyt. Klient banku podaje dane.",
        acceptance_criteria=["Maksymalna kwota kredytu online wynosi 80 000 zł."],
    )
    links = {s["artifact"]["key"]: s for s in r["links"]}
    assert links["R-01"]["relation_type"] is None and links["R-01"]["value_conflict"]
    assert links["T-KLIENT"]["kind"] == "mention" and links["T-KLIENT"]["relation_type"] == "uses_term"
    assert any(c["code"] == "readiness" and c["gate"] == "approval" for c in r["checklist"])  # otwarte pytanie
    assert term and nfr


def test_story_check_with_template_lists_checklist(owner, workspace, project):
    t = owner.post(f"/workspaces/{workspace['id']}/story-templates", 201, json=TEMPLATE).json()
    r = _check(owner, project, template_id=t["id"], title="x", body=TEMPLATE["body"], acceptance_criteria=[])
    assert r["template_name"] == "Integracja z systemem" and r["ready_for_review"] is False
    labels = {c["label"]: c["ok"] for c in r["checklist"]}
    assert labels["Sekcja „Kontekst”"] is False and labels["Uzupełnione pola szablonu"] is False
    r = _check(
        owner,
        project,
        template_id=t["id"],
        title="BIK",
        body=GOOD_BODY,
        acceptance_criteria=["BIK zwraca raport w 5 s.", "Gdy BIK nie odpowiada, wniosek trafia do kolejki."],
    )
    assert r["ready_for_review"] is True, r["checklist"]


def test_story_check_rejects_foreign_template(owner, as_user, project):
    other = as_user("inny@bank.example.com")
    ws = owner.post("/workspaces", 201, json={"name": "Inna", "slug": "inna"}).json()
    t = owner.post(f"/workspaces/{ws['id']}/story-templates", 404, json=TEMPLATE)  # właściciel nie jest członkiem
    assert t.status_code == 404
    other.post(f"/projects/{project['id']}/story-check", 404, json={"title": "x"})


def test_seed_has_starter_templates():
    with SessionLocal() as session:
        load_seed(session)
        session.commit()
        names = sorted(t.name for t in session.query(StoryTemplate))
        load_seed(session)  # ponowne uruchomienie nie dubluje szablonów
        session.commit()
        assert sorted(t.name for t in session.query(StoryTemplate)) == names
    assert names == sorted(t[0] for t in TEMPLATES) and len(names) == 6
