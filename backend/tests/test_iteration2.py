"""Iteracja 2: historia zmian z wartościami, notatki, kategorie, liczba użyć, wyodrębnianie reguł."""


def test_history_records_before_and_after(owner, make_artifact, process):
    step1, step2 = process["steps"][0]["id"], process["steps"][1]["id"]
    a = make_artifact("A-01", step_id=step1, attributes={"sprint": 7, "acceptance_criteria": ["AC1"]})
    owner.patch(f"/artifacts/{a['id']}", 200, json={"attributes": {"sprint": 8, "acceptance_criteria": ["AC1"]}})
    owner.patch(f"/artifacts/{a['id']}", 200, json={"step_id": step2})
    owner.post(f"/artifacts/{a['id']}/status", 200, json={"status": "in_analysis"})

    history = owner.get(f"/artifacts/{a['id']}/history", 200).json()
    status_change, meta, content, created = history[0], history[1], history[2], history[-1]
    assert status_change["summary"] == "Zmieniono status A-01: szkic → w analizie"
    assert meta["action"] == "artifact.metadata_changed"
    assert meta["summary"] == "Zmieniono A-01: krok procesu: S1 Identyfikacja → S2 Zgody"
    assert content["action"] == "artifact.updated"
    assert "sprint: 7 → 8" in content["summary"]
    assert content["data"]["changes"] == [{"field": "attributes.sprint", "label": "sprint", "before": 7, "after": 8}]
    assert created["action"] == "artifact.created"


def test_history_includes_relations_flags_reviews_and_notes(owner, make_artifact):
    rule = make_artifact("R-01", type="rule")
    story = make_artifact("A-01")
    owner.post("/relations", 201, json={"type": "applies", "source_id": story["id"], "target_id": rule["id"]})
    owner.patch(f"/artifacts/{rule['id']}", 200, json={"body": "limit 60 000 zł"})
    owner.post(f"/artifacts/{story['id']}/review", 200, json={"note": "sprawdzone"})
    owner.post(f"/artifacts/{story['id']}/notes", 201, json={"text": "Uzgodnione z PO 05.12"})

    actions = [e["action"] for e in owner.get(f"/artifacts/{story['id']}/history", 200).json()]
    assert actions == ["note.added", "artifact.reviewed", "freshness.flagged", "relation.created", "artifact.created"]
    # historia reguły nie zawiera przeglądu storki ani notatki
    rule_actions = [e["action"] for e in owner.get(f"/artifacts/{rule['id']}/history", 200).json()]
    assert "artifact.reviewed" not in rule_actions and "note.added" not in rule_actions


def test_notes_by_role(owner, as_user, workspace, make_artifact):
    a = make_artifact("A-01")
    ws = workspace["id"]
    owner.put(f"/workspaces/{ws}/members", 200, json={"email": "po@bank.example.com", "role": "contributor"})
    owner.put(f"/workspaces/{ws}/members", 200, json={"email": "czytelnik@bank.example.com", "role": "viewer"})
    as_user("po@bank.example.com").post(f"/artifacts/{a['id']}/notes", 201, json={"text": "Pytanie od PO"})
    as_user("czytelnik@bank.example.com").post(f"/artifacts/{a['id']}/notes", 403, json={"text": "x"})
    owner.post(f"/artifacts/{a['id']}/notes", 422, json={"text": ""})
    (note,) = owner.get(f"/artifacts/{a['id']}/notes", 200).json()
    assert note["text"] == "Pytanie od PO" and note["author_name"]


def test_categories_filter_and_usage(owner, project, workspace, make_artifact):
    limit = make_artifact("R-01", type="rule", category="Limity i progi")
    make_artifact("R-02", type="rule", category="Decyzja")
    owner.post(
        f"/workspaces/{workspace['id']}/artifacts",
        201,
        json={"type": "term", "key": "T-KLIENT", "title": "Klient", "category": "Słownik ogólny"},
    )
    for k in ("A-01", "A-04"):
        s = make_artifact(k)
        owner.post("/relations", 201, json={"type": "applies", "source_id": s["id"], "target_id": limit["id"]})

    pid = project["id"]
    assert owner.get(f"/projects/{pid}/categories", 200).json() == ["Decyzja", "Limity i progi", "Słownik ogólny"]
    rules = owner.get(f"/projects/{pid}/artifacts?type=rule&category=Limity%20i%20progi", 200).json()
    assert [(r["key"], r["used_by_count"]) for r in rules] == [("R-01", 2)]
    assert owner.get(f"/artifacts/{limit['id']}", 200).json()["used_by_count"] == 2
    changed = owner.patch(f"/artifacts/{limit['id']}", 200, json={"category": "Produkt"}).json()
    assert changed["category"] == "Produkt" and changed["current_version"] == 1  # kategoria to metadane


def test_extract_rule_from_acceptance_criterion(owner, project, make_artifact):
    story = make_artifact("A-04", attributes={"acceptance_criteria": ["Oferta wg decyzji", "Limit 50 000 zł"]})
    dependent = make_artifact("C-01")
    owner.post("/relations", 201, json={"type": "depends_on", "source_id": dependent["id"], "target_id": story["id"]})

    rule = owner.post(
        f"/artifacts/{story['id']}/extract-rule",
        201,
        json={"criterion_index": 1, "key": "R-05", "title": "Limit kwoty online", "category": "Limity i progi"},
    ).json()
    assert rule["type"] == "rule" and rule["body"] == "Limit 50 000 zł" and rule["used_by_count"] == 1

    story = owner.get(f"/artifacts/{story['id']}", 200).json()
    assert story["current_version"] == 2
    assert story["attributes"]["acceptance_criteria"][1] == "Limit 50 000 zł (reguła R-05)"
    (rel,) = [r for r in owner.get(f"/artifacts/{story['id']}/relations", 200).json() if r["type"] == "applies"]
    assert rel["target"]["key"] == "R-05"
    # zmiana redakcyjna — storki zależne nie trafiają do przeglądu
    assert owner.get(f"/artifacts/{dependent['id']}", 200).json()["review_required"] is False

    owner.post(f"/artifacts/{story['id']}/extract-rule", 422, json={"criterion_index": 9, "key": "R-06"})
    owner.post(f"/artifacts/{story['id']}/extract-rule", 409, json={"criterion_index": 0, "key": "R-05"})
