"""Iteracja 3: przepływ statusów z kontrolą Definition of Ready, pytania do biznesu, treść z formatowaniem, pliki."""

import pytest


def _status(api, artifact, to, expected=200, **kw):
    return api.post(f"/artifacts/{artifact['id']}/status", expected, json={"status": to, **kw})


def test_default_statuses_by_type(make_artifact):
    assert make_artifact("A-01")["status"] == "draft"
    assert make_artifact("R-01", type="rule")["status"] == "active"


def test_status_change_only_through_workflow(owner, make_artifact):
    a = make_artifact("A-01")
    owner.patch(f"/artifacts/{a['id']}", 422, json={"status": "approved"})


def test_story_workflow_and_roles(owner, as_user, workspace, make_artifact):
    owner.put(
        f"/workspaces/{workspace['id']}/members", 200, json={"email": "po@bank.example.com", "role": "contributor"}
    )
    po = as_user("po@bank.example.com")
    a = make_artifact("A-01")

    _status(owner, a, "approved", 422)  # nie da się przeskoczyć ze szkicu do zatwierdzonej
    _status(owner, a, "in_analysis")
    _status(po, a, "in_review", 403)  # przekazanie do weryfikacji — analityk
    _status(owner, a, "in_review", comment="gotowe do przeglądu PO")
    options = {o["status"]: o for o in owner.get(f"/artifacts/{a['id']}/status-options", 200).json()}
    assert set(options) == {"approved", "changes_requested", "in_analysis"}

    _status(po, a, "changes_requested", comment="brak scenariusza negatywnego")  # decyzja weryfikującego
    _status(owner, a, "in_review")
    assert _status(po, a, "approved").json()["status"] == "approved"
    _status(owner, a, "handed_over")

    history = owner.get(f"/artifacts/{a['id']}/history?action=artifact.status_changed", 200).json()
    assert [h["data"]["to"] for h in history] == [
        "handed_over", "approved", "in_review", "changes_requested", "in_review", "in_analysis"
    ]  # fmt: skip
    assert "brak scenariusza negatywnego" in history[3]["summary"]


def test_definition_of_ready_blocks_approval(owner, make_artifact):
    a = make_artifact("A-01")
    _status(owner, a, "in_analysis")
    _status(owner, a, "in_review")
    q = owner.post(
        f"/artifacts/{a['id']}/questions", 201, json={"text": "Jaki limit?", "addressees": ["Ryzyko"]}
    ).json()

    options = {o["status"]: o for o in owner.get(f"/artifacts/{a['id']}/status-options", 200).json()}
    assert options["approved"]["allowed"] is False and "pytanie" in options["approved"]["reason"]
    r = _status(owner, a, "approved", 409)
    assert "niezamknięte pytanie" in r.json()["detail"]

    owner.patch(f"/questions/{q['id']}", 200, json={"status": "closed"})
    _status(owner, a, "approved")


def test_library_lifecycle(owner, make_artifact):
    r = make_artifact("R-01", type="rule")
    _status(owner, r, "archived")
    _status(owner, r, "in_review", 422)
    _status(owner, r, "active")


def test_questions_thread_and_statuses(owner, as_user, workspace, project, make_artifact):
    owner.put(
        f"/workspaces/{workspace['id']}/members", 200, json={"email": "po@bank.example.com", "role": "contributor"}
    )
    a = make_artifact("B-02")
    q1 = owner.post(
        f"/artifacts/{a['id']}/questions", 201,
        json={"text": "Skąd dane o dochodach?", "addressees": ["Ryzyko"], "priority": "krytyczny"},
    ).json()  # fmt: skip
    q2 = owner.post(f"/artifacts/{a['id']}/questions", 201, json={"text": "Co przy niedostępności BIK?"}).json()
    assert (q1["number"], q2["number"], q1["status"]) == (1, 2, "open")
    assert owner.get(f"/artifacts/{a['id']}", 200).json()["open_questions"] == 2

    owner.patch(f"/questions/{q1['id']}", 200, json={"status": "asked"})
    owner.post(f"/questions/{q1['id']}/entries", 201, json={"kind": "clarification", "text": "Chodzi o kanał online"})
    # PO (kontrybutor) dopisuje odpowiedź — pytanie samo przechodzi w „odpowiedziane”
    q1 = (
        as_user("po@bank.example.com")
        .post(
            f"/questions/{q1['id']}/entries",
            201,
            json={"kind": "answer", "text": "Deklaracja klienta + dane z rachunku"},
        )
        .json()
    )
    assert q1["status"] == "answered" and [e["kind"] for e in q1["entries"]] == ["clarification", "answer"]
    assert q1["entries"][1]["author_name"]
    as_user("po@bank.example.com").patch(f"/questions/{q1['id']}", 403, json={"status": "closed"})
    owner.patch(f"/questions/{q1['id']}", 200, json={"status": "closed"})
    owner.patch(f"/questions/{q2['id']}", 200, json={"status": "obsolete"})
    assert owner.get(f"/artifacts/{a['id']}", 200).json()["open_questions"] == 0

    actions = [e["action"] for e in owner.get(f"/artifacts/{a['id']}/history?action=question.", 200).json()]
    assert actions.count("question.entry_added") == 2 and "question.created" in actions

    all_q = owner.get(f"/projects/{project['id']}/questions", 200).json()
    assert [(q["story"]["key"], q["number"], q["status"]) for q in all_q] == [
        ("B-02", 1, "closed"),
        ("B-02", 2, "obsolete"),
    ]
    assert owner.get(f"/projects/{project['id']}/questions?open_only=true", 200).json() == []

    rule = make_artifact("R-01", type="rule")
    owner.post(f"/artifacts/{rule['id']}/questions", 422, json={"text": "x"})


def test_rich_text_is_sanitized(owner, make_artifact):
    html = (
        '<h2>Cel</h2><p style="color: rgb(220, 38, 38); position: fixed">Ważne <strong>pogrubienie</strong>'
        "<u>podkreślenie</u></p><script>alert(1)</script>"
        '<table><tbody><tr><td colspan="2">komórka</td></tr></tbody></table>'
        '<img src="/api/v1/files/abc"><img src="https://zly.example.com/x.png" onerror="alert(1)">'
        '<a href="javascript:alert(1)">link</a>'
    )
    a = make_artifact("A-01", body=html)
    body = a["body"]
    assert "<script" not in body and "onerror" not in body and "javascript:" not in body
    assert "position" not in body and "color:rgb(220, 38, 38)" in body
    assert '<td colspan="2">komórka</td>' in body and "<strong>pogrubienie</strong>" in body
    assert '<img src="/api/v1/files/abc">' in body and "zly.example.com" not in body
    updated = owner.patch(f"/artifacts/{a['id']}", 200, json={"body": "<p onclick='x()'>nowa</p>"}).json()
    assert updated["body"] == "<p>nowa</p>"
    plain = make_artifact("A-02", body="Zwykły tekst <bez znaczników")
    assert plain["body"] == "Zwykły tekst <bez znaczników"


PNG = (
    b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01\x08\x06\x00\x00\x00\x1f\x15\xc4\x89"
    b"\x00\x00\x00\rIDATx\x9cc\xf8\x0f\x00\x00\x01\x01\x00\x05\x18\xd8N\x00\x00\x00\x00IEND\xaeB`\x82"
)


def test_image_upload_and_download(owner, as_user, client, workspace):
    ws = workspace["id"]
    f = owner.post(f"/workspaces/{ws}/files", 201, files={"file": ("schemat.png", PNG, "image/png")}).json()
    assert f["url"] == f"/api/v1/files/{f['id']}" and f["size"] == len(PNG)
    r = client.get(f["url"])
    assert r.status_code == 200 and r.content == PNG and r.headers["content-type"] == "image/png"
    owner.post(f"/workspaces/{ws}/files", 415, files={"file": ("x.svg", b"<svg/>", "image/svg+xml")})
    owner.post(f"/workspaces/{ws}/files", 413, files={"file": ("big.png", b"0" * (2 * 1024 * 1024 + 1), "image/png")})
    as_user("obcy@bank.example.com").post(f"/workspaces/{ws}/files", 404, files={"file": ("a.png", PNG, "image/png")})


@pytest.mark.parametrize("bad", ["/api/v1/files/../../etc", "data:image/png;base64,AAA"])
def test_image_sources_outside_file_store_are_removed(make_artifact, bad):
    a = make_artifact("A-09", body=f'<p>x</p><img src="{bad}">')
    assert ("etc" not in a["body"] or bad.startswith("/api/v1/files/")) and "data:" not in a["body"]
