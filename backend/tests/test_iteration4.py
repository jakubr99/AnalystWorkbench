"""Iteracja 4: adresaci pytań ze słownika, powiązanie ze storkami przy tworzeniu, graf, kandydaci do biblioteki."""


def _ac(*items):
    return {"attributes": {"acceptance_criteria": list(items)}}


def test_question_addressees_from_dictionary(owner, make_artifact):
    a = make_artifact("A-01")
    dictionary = owner.get("/dictionaries/question-addressees", 200).json()
    assert "Compliance" in dictionary and "Prawny" in dictionary

    q = owner.post(
        f"/artifacts/{a['id']}/questions", 201, json={"text": "Jaki tryb?", "addressees": ["Prawny", "Compliance"]}
    ).json()
    assert q["addressees"] == ["Compliance", "Prawny"]  # kolejność słownika, bez powtórzeń
    owner.post(f"/artifacts/{a['id']}/questions", 422, json={"text": "X?", "addressees": ["Marketing"]})

    q = owner.patch(f"/questions/{q['id']}", 200, json={"addressees": ["Ryzyko"]}).json()
    assert q["addressees"] == ["Ryzyko"]
    history = owner.get(f"/artifacts/{a['id']}/history?action=question", 200).json()
    assert "adresat: Compliance, Prawny → Ryzyko" in history[0]["summary"]


def test_create_library_element_linked_to_stories(owner, make_artifact):
    a, b = make_artifact("A-01"), make_artifact("B-01")
    rule = make_artifact("R-09", type="rule", title="Limit", link_story_ids=[a["id"], b["id"]])
    rels = owner.get(f"/artifacts/{rule['id']}/relations", 200).json()
    assert sorted((r["source"]["key"], r["type"]) for r in rels) == [("A-01", "applies"), ("B-01", "applies")]

    term = make_artifact("T-X", type="term", title="Pojęcie", link_story_ids=[a["id"]])
    assert owner.get(f"/artifacts/{term['id']}/relations", 200).json()[0]["type"] == "uses_term"

    # storki nie wiąże się z innymi storkami tą drogą, a nieistniejące identyfikatory są odrzucane
    owner.post(
        f"/projects/{a['project_id']}/artifacts", 422,
        json={"type": "story", "key": "C-01", "title": "C", "link_story_ids": [a["id"]]},
    )  # fmt: skip
    owner.post(
        f"/projects/{a['project_id']}/artifacts", 422,
        json={"type": "rule", "key": "R-10", "title": "R", "link_story_ids": [rule["id"]]},
    )  # fmt: skip


def test_graph_neighborhood_and_project(owner, project, make_artifact):
    a, b, c = make_artifact("A-01"), make_artifact("B-01"), make_artifact("C-01")
    rule = make_artifact("R-01", type="rule", title="Limit", link_story_ids=[a["id"]])
    owner.post("/relations", 201, json={"type": "depends_on", "source_id": b["id"], "target_id": a["id"]})
    owner.post("/relations", 201, json={"type": "depends_on", "source_id": c["id"], "target_id": b["id"]})

    g1 = owner.get(f"/artifacts/{rule['id']}/graph?depth=1", 200).json()
    assert g1["root_id"] == rule["id"]
    assert {n["key"] for n in g1["nodes"]} == {"R-01", "A-01"}
    g2 = owner.get(f"/artifacts/{rule['id']}/graph?depth=2", 200).json()
    assert {n["key"] for n in g2["nodes"]} == {"R-01", "A-01", "B-01"}
    assert len(g2["edges"]) == 2

    full = owner.get(f"/projects/{project['id']}/graph", 200).json()
    assert {n["key"] for n in full["nodes"]} == {"A-01", "B-01", "C-01", "R-01"}
    assert len(full["edges"]) == 3
    owner.get(f"/artifacts/{rule['id']}/graph?depth=5", 422)


def test_reuse_candidates(owner, project, make_artifact):
    make_artifact("A-02", **_ac("Numer PESEL jest walidowany (11 cyfr, suma kontrolna).", "Adres jest edytowalny."))
    make_artifact("B-01", **_ac("Numer PESEL jest walidowany.", "Klient jest wyszukiwany w bazie."))
    b3 = make_artifact("B-03", **_ac("Maksymalna kwota kredytu online dla Klienta wynosi 80 000 zł."))
    make_artifact("R-01", type="rule", title="Maksymalna kwota kredytu w kanale online wynosi 50 000 zł.")

    found = owner.get(f"/projects/{project['id']}/reuse-candidates", 200).json()
    repeated = [c for c in found if c["kind"] == "repeated"]
    assert len(repeated) == 1
    assert sorted(o["story"]["key"] for o in repeated[0]["occurrences"]) == ["A-02", "B-01"]

    match = [c for c in found if c["kind"] == "library_match"]
    assert len(match) == 1 and match[0]["library"]["key"] == "R-01"
    assert match[0]["occurrences"][0]["story"]["key"] == "B-03"
    assert match[0]["value_conflict"] == ["50000", "80000"] and match[0]["linked"] is False

    # po powiązaniu i ujednoliceniu wartości kandydat znika
    r01 = owner.get(f"/projects/{project['id']}/artifacts?q=R-01", 200).json()[0]
    owner.post("/relations", 201, json={"type": "applies", "source_id": b3["id"], "target_id": r01["id"]})
    owner.patch(
        f"/artifacts/{b3['id']}", 200, json=_ac("Maksymalna kwota kredytu online dla Klienta wynosi 50 000 zł.")
    )
    found = owner.get(f"/projects/{project['id']}/reuse-candidates", 200).json()
    assert [c["kind"] for c in found] == ["repeated"]


def test_reuse_analysis_ignores_references_and_inflection():
    from app.services.graph import _analyze, _similar

    words, numbers = _analyze("Wnioskodawca może zmienić kwotę w ramach limitu 50 000 zł. (reguła R-04)")
    assert numbers == ("50000",)  # odnośnik „(reguła R-04)” nie jest wartością
    a, _ = _analyze("Numer PESEL jest walidowany (11 cyfr, suma kontrolna).")
    b, _ = _analyze("Numery PESEL są walidowane.")
    assert _similar(a, b)
