"""Poprawki odrzucania kandydatów do biblioteki (uwaga 47 w docs/iteracje.md)."""


def _ac(*lines: str) -> dict:
    return {"attributes": {"acceptance_criteria": list(lines)}}


def test_one_library_match_per_story_and_rule(owner, project, make_artifact):
    """Dwa podobne kryteria jednej storki dają jedną sugestię — wcześniej dwie z tym samym odciskiem."""
    make_artifact("R-03", type="rule", title="Okres kredytowania w kanale online: od 6 do 60 miesięcy.")
    make_artifact(
        "B-01", **_ac("Okres kredytowania 15 miesięcy", "Klient podaje dochód.", "Okres kredytowania: 15 miesięcy.")
    )

    found = owner.get(f"/projects/{project['id']}/reuse-candidates", 200).json()
    assert len(found) == 1
    candidate = found[0]
    assert candidate["kind"] == "library_match" and candidate["library"]["key"] == "R-03"
    assert [o["index"] for o in candidate["occurrences"]] == [0, 2]
    assert candidate["suggested_relation"] == "applies"

    # odrzucenie, przywrócenie i ponowne odrzucenie tej samej sugestii
    url = f"/projects/{project['id']}/reuse-candidates/dismiss"
    d = owner.post(url, 201, json={"fingerprint": candidate["fingerprint"], "reason": "test1"}).json()
    assert owner.get(f"/projects/{project['id']}/reuse-candidates", 200).json() == []
    owner.delete(f"/reuse-dismissals/{d['id']}", 204)
    assert [c["fingerprint"] for c in owner.get(f"/projects/{project['id']}/reuse-candidates", 200).json()] == [
        candidate["fingerprint"]
    ]
    owner.post(url, 201, json={"fingerprint": candidate["fingerprint"], "reason": "test2"})
    assert owner.get(f"/projects/{project['id']}/reuse-candidates", 200).json() == []
    assert [d["reason"] for d in owner.get(f"/projects/{project['id']}/reuse-dismissals", 200).json()] == ["test2"]
