"""Iteracja 10: asystent AI w edytorze storki — ocena, kryteria, szkic, pamięć wyników, dzienny limit (ADR-25)."""

import uuid
from datetime import UTC, datetime

import httpx
import pytest

from app.ai.providers.openai_compat import OpenAiCompatProvider
from app.ai.providers.simulated_story import simulate
from app.config import Settings, get_settings
from app.services import story_ai
from app.services.story_ai import Draft, score, script_findings

from .test_iteration8 import demo, run_queue  # noqa: F401 — fixture danych przykładowych

A01_BODY = "<p>Jako Wnioskodawca chcę rozpocząć wniosek o kredyt w aplikacji mobilnej, aby szybko otrzymać kredyt.</p>"
A01_AC = [
    "Wnioskodawca jest zalogowany do aplikacji mobilnej.",
    "Formularz wniosku ładuje się szybko.",
    "Wnioskodawca wybiera kwotę od 1 000 do 50 000 zł.",
    "Wnioskodawca wybiera okres od 6 do 60 miesięcy.",
]


def draft_of(story: dict, **extra) -> dict:
    return {
        "artifact_id": story["id"],
        "step_id": story["step_id"],
        "title": story["title"],
        "body": story["body"],
        "acceptance_criteria": story["attributes"].get("acceptance_criteria", []),
        **extra,
    }


def run_action(api, project, action, body, expected=None):
    resp = api.post(f"/projects/{project['id']}/story-assist/{action}", expected, json=body)
    return resp.json()


def finish(api, out):
    run_queue()
    return api.get(f"/story-assist/{out['operation']['id']}", 200).json()


@pytest.fixture
def limit(monkeypatch):
    def set_limit(value):
        monkeypatch.setenv("AWB_AI_DAILY_REQUEST_LIMIT", str(value))
        get_settings.cache_clear()

    yield set_limit
    monkeypatch.delenv("AWB_AI_DAILY_REQUEST_LIMIT", raising=False)
    get_settings.cache_clear()


# ---------------------------------------------------------------- skrypt (bez bazy)


def test_script_score_for_a01_matches_example():
    """Skrypt: Q02 (wysoka, w AC) i Q05 → 70; z Q09 od modelu → 62 jak w wyniki/02-jakosc-ba-story-quality.md."""
    found = script_findings(Draft(title="Rozpoczęcie wniosku online", body=A01_BODY, criteria=A01_AC))
    assert [(f["check"], f["severity"]) for f in found] == [("Q02", "wysoka"), ("Q05", "wysoka")]
    assert score(found)[0] == 70
    q09 = {"check": "Q09", "severity": "średnia", "quote": "szybko", "comment": "", "by": "AI"}
    assert score([*found, q09]) == (62, "wymaga_pracy", "Wymaga pracy")


def test_score_counts_each_check_once_and_skips_q04_on_q02_fragment():
    f = [
        {"check": "Q02", "severity": "wysoka", "quote": "x"},
        {"check": "Q02", "severity": "średnia", "quote": "y"},
        {"check": "Q04", "severity": "wysoka", "quote": "x"},
    ]
    assert score(f)[0] == 85


def test_simulation_proposes_criteria_from_linked_rule():
    out = simulate(
        {
            "mode": "story_criteria",
            "text": "Jako Wnioskodawca chcę złożyć wniosek, aby dostać kredyt.",
            "criteria": [],
            "library": [{"key": "R-01", "type": "rule", "title": "Maksymalna kwota wynosi 50 000 zł.", "body": ""}],
        }
    )
    kinds = [(c["kind"], c["status"], c["source_refs"]) for c in out["criteria"]]
    assert kinds == [("negatywny", "confirmed", ["R-01"]), ("brzegowy", "confirmed", ["R-01"]),
                     ("negatywny", "assumption", [])]  # fmt: skip
    assert "50 000 zł" in out["criteria"][1]["text"]


def test_day_start_is_nine_polish_time():
    before = story_ai.day_start(datetime(2026, 12, 16, 7, 30, tzinfo=UTC))  # 8:30 w Polsce → poprzedni dzień 9:00
    after = story_ai.day_start(datetime(2026, 12, 16, 8, 30, tzinfo=UTC))  # 9:30 w Polsce → dziś 9:00
    assert (before.day, before.hour) == (15, 9)
    assert (after.day, after.hour) == (16, 9)


def test_free_plan_retries_at_most_once():
    calls = []

    def handler(request):
        calls.append(1)
        return httpx.Response(503, json={"error": {"message": "overloaded"}})

    settings = Settings(ai_provider="openai", ai_api_key="k", ai_model="m", ai_free_plan=True, ai_retries=3)
    provider = OpenAiCompatProvider(settings, transport=httpx.MockTransport(handler), sleep=lambda s: None)
    from app.ai.provider import AiError, AiRequest

    with pytest.raises(AiError):
        provider.complete(AiRequest("s", "1", "small", "sys", "u", {}, 100))
    assert len(calls) == 2 and provider.requests_made == 2


# ---------------------------------------------------------------- przez API


def test_quality_of_a01_gives_62_with_script_and_ai_findings(demo):  # noqa: F811
    analyst, project, _, keys = demo
    a01 = analyst.get(f"/artifacts/{keys['A-01']['id']}", 200).json()
    out = run_action(analyst, project, "quality", draft_of(a01), 202)
    assert out["operation"]["status"] == "queued" and out["cached"] is False
    out = finish(analyst, out)
    summary = out["operation"]["result_summary"]
    assert summary["score"] == 62
    assert [(f["check"], f["by"]) for f in summary["findings"]] == [("Q02", "skrypt"), ("Q05", "skrypt"), ("Q09", "AI")]
    fields = sorted(p["payload"]["field"] for p in out["proposals"])
    assert fields == ["body", "criterion"]
    fix = next(p for p in out["proposals"] if p["payload"]["field"] == "criterion")
    assert fix["payload"]["before"] == "Formularz wniosku ładuje się szybko."
    assert "NFR-01" in fix["payload"]["after"]
    assert out["operation"]["requests"] == 1
    # Propozycje z edytora nie trafiają do skrzynki.
    assert analyst.get(f"/projects/{project['id']}/proposals", 200).json() == []
    assert analyst.get(f"/projects/{project['id']}/proposals/count", 200).json() == 0


def test_same_input_returns_cached_result_without_request(demo):  # noqa: F811
    analyst, project, _, keys = demo
    a01 = analyst.get(f"/artifacts/{keys['A-01']['id']}", 200).json()
    first = finish(analyst, run_action(analyst, project, "quality", draft_of(a01), 202))
    again = run_action(analyst, project, "quality", draft_of(a01), 200)
    assert again["cached"] is True and again["operation"]["id"] == first["operation"]["id"]
    assert analyst.get("/ai/usage/today", 200).json()["used"] == 1
    forced = run_action(analyst, project, "quality", draft_of(a01, force=True), 202)
    assert forced["operation"]["id"] != first["operation"]["id"]


def test_gate_answers_without_model(demo):  # noqa: F811
    analyst, project, _, keys = demo
    a01 = analyst.get(f"/artifacts/{keys['A-01']['id']}", 200).json()
    empty = run_action(analyst, project, "criteria", {"title": "", "body": None, "acceptance_criteria": []}, 422)
    assert "prawie pusta" in empty["detail"]
    no_ac = run_action(analyst, project, "quality", draft_of(a01, acceptance_criteria=[]), 200)
    assert no_ac["operation"]["status"] == "succeeded" and no_ac["operation"]["provider"] == "skrypt"
    assert no_ac["operation"]["result_summary"]["script_only"] is True
    assert any(f["check"] == "Q03" for f in no_ac["operation"]["result_summary"]["findings"])
    assert analyst.get("/ai/usage/today", 200).json()["used"] == 0
    sketch = run_action(analyst, project, "draft", {"title": "", "sketch": "krótko"}, 422)
    assert "szkic" in sketch["detail"]


def test_daily_limit_blocks_third_action_and_counts_extraction(demo, limit):  # noqa: F811
    analyst, project, _, keys = demo
    limit(2)
    for key in ("A-01", "A-03"):
        story = analyst.get(f"/artifacts/{keys[key]['id']}", 200).json()
        finish(analyst, run_action(analyst, project, "criteria", draft_of(story), 202))
    usage = analyst.get("/ai/usage/today", 200).json()
    assert (usage["used"], usage["limit"], usage["remaining"], usage["blocked"]) == (2, 2, 0, True)
    story = analyst.get(f"/artifacts/{keys['A-04']['id']}", 200).json()
    blocked = run_action(analyst, project, "quality", draft_of(story), 429)
    assert "Limit darmowego AI na dziś wyczerpany" in blocked["detail"] and "9:00" in blocked["detail"]
    # wynik z pamięci nadal działa — nie zużywa zapytania
    a01 = analyst.get(f"/artifacts/{keys['A-01']['id']}", 200).json()
    assert run_action(analyst, project, "criteria", draft_of(a01), 200)["cached"] is True


def test_criteria_accept_reject_and_save_version_with_ai_provenance(demo):  # noqa: F811
    analyst, project, _, keys = demo
    a01 = analyst.get(f"/artifacts/{keys['A-01']['id']}", 200).json()
    out = finish(analyst, run_action(analyst, project, "criteria", draft_of(a01), 202))
    props = out["proposals"]
    assert len(props) == 3
    statuses = [(p["payload"]["finding_status"], p["payload"]["source_refs"]) for p in props]
    assert statuses[0] == ("confirmed", ["R-01"]) and statuses[2] == ("assumption", [])
    a, b, c = (p["id"] for p in props)
    analyst.post(f"/proposals/{a}/draft-decision", 200, json={"decision": "accepted"})
    edited = analyst.post(
        f"/proposals/{b}/draft-decision", 200, json={"decision": "edited", "text": "Kwota 50 000 zł jest przyjmowana."}
    ).json()
    assert edited["status"] == "edited" and edited["payload"]["edited_after"].startswith("Kwota")
    rej = analyst.post(f"/proposals/{c}/draft-decision", 200, json={"decision": "rejected", "reason": "poza zakresem"})
    assert rej.json()["decision_note"] == "poza zakresem"
    analyst.post(f"/proposals/{c}/draft-decision", 409, json={"decision": "accepted"})
    # Skrzynka nie przyjmie propozycji z edytora.
    analyst.post(f"/proposals/{c}/reject", 422, json={"reason": "x"})

    criteria = [
        *a01["attributes"]["acceptance_criteria"],
        props[0]["payload"]["after"],
        "Kwota 50 000 zł jest przyjmowana.",
    ]
    saved = analyst.patch(
        f"/artifacts/{a01['id']}",
        200,
        json={"attributes": {**a01["attributes"], "acceptance_criteria": criteria}, "ai_proposal_ids": [a, b]},
    ).json()
    assert saved["current_version"] == a01["current_version"] + 1
    versions = analyst.get(f"/artifacts/{a01['id']}/versions", 200).json()
    assert versions[-1]["change_note"] == "zmiana z pomocą AI (2 z 3 propozycji przyjęte)"
    assert versions[-1]["ai_operation_id"] == out["operation"]["id"]
    history = analyst.get(f"/artifacts/{a01['id']}/history", 200).json()
    assert any("z pomocą AI" in e["summary"] for e in history)
    # Odrzuconej nie wolno podać jako przyjętej.
    analyst.patch(f"/artifacts/{a01['id']}", 422, json={"title": "Nowy tytuł", "ai_proposal_ids": [c]})


def test_draft_from_sketch_fills_template_and_leaves_gaps(demo):  # noqa: F811
    analyst, project, process, _ = demo
    ws = analyst.get("/me", 200).json()["workspaces"][0]
    templates = analyst.get(f"/workspaces/{ws['id']}/story-templates", 200).json()
    template = templates[0]
    sketch = (
        "Zmiana kwoty na ekranie oferty\n"
        "- Wnioskodawca chce zmienić kwotę na ekranie oferty\n"
        "- nowa kwota nie może przekroczyć limitu z R-01\n"
        "- kontakt: jan.kowalski@bank.example.com, tel. 601 202 303"
    )
    body = {"title": "", "body": None, "template_id": template["id"], "step_id": process["steps"][0]["id"],
            "sketch": sketch}  # fmt: skip
    preview = analyst.post(f"/projects/{project['id']}/story-assist/draft/preview", 200, json=body).json()
    assert "jan.kowalski" not in preview["user_message"] and "601 202 303" not in preview["user_message"]
    assert preview["replacements"] == {"EMAIL": 1, "TELEFON": 1}
    out = finish(analyst, run_action(analyst, project, "draft", body, 202))
    by_field = {}
    for p in out["proposals"]:
        by_field.setdefault(p["payload"]["field"], []).append(p["payload"])
    assert by_field["title"][0]["after"] == "Zmiana kwoty na ekranie oferty"
    assert "{do uzupełnienia}" in by_field["body"][0]["after"] or "{korzyść}" in by_field["body"][0]["after"]
    crit = by_field["criterion"]
    assert any(c["finding_status"] == "confirmed" and c["source_refs"] == ["R-01"] for c in crit)
    # odmaskowane w wyniku
    assert any("jan.kowalski@bank.example.com" in c["after"] for c in crit)
    assert out["operation"]["result_summary"]["missing"]


def test_non_member_gets_404_and_foreign_step_is_rejected(demo, as_user):  # noqa: F811
    analyst, project, _, keys = demo
    outsider = as_user("obcy@bank.example.com")
    resp = outsider.post(f"/projects/{project['id']}/story-assist/quality", json={"title": "x y z a b c"})
    assert resp.status_code == 404
    a01 = analyst.get(f"/artifacts/{keys['A-01']['id']}", 200).json()
    bad = run_action(analyst, project, "quality", draft_of(a01, step_id=str(uuid.uuid4())), 422)
    assert "Krok procesu" in bad["detail"]


def test_cache_differs_by_personal_data_and_skips_decided(demo):  # noqa: F811
    analyst, project, _, keys = demo
    a01 = analyst.get(f"/artifacts/{keys['A-01']['id']}", 200).json()
    one = finish(analyst, run_action(analyst, project, "criteria", draft_of(a01, title="Wniosek Jan Kowalski"), 202))
    other = run_action(analyst, project, "criteria", draft_of(a01, title="Wniosek Anna Nowak"), 202)
    assert other["operation"]["id"] != one["operation"]["id"]
    run_queue()
    pid = one["proposals"][0]["id"]
    analyst.post(f"/proposals/{pid}/draft-decision", 200, json={"decision": "accepted"})
    again = run_action(analyst, project, "criteria", draft_of(a01, title="Wniosek Jan Kowalski"), 202)
    assert again["cached"] is False


def test_failed_model_counts_requests_and_reports_polish_error(demo, monkeypatch):  # noqa: F811
    analyst, project, _, keys = demo
    a01 = analyst.get(f"/artifacts/{keys['A-01']['id']}", 200).json()
    out = run_action(analyst, project, "quality", draft_of(a01), 202)

    from app.ai.providers import simulated

    monkeypatch.setattr(simulated.SimulatedProvider, "complete", _broken_complete)
    run_queue()
    res = analyst.get(f"/story-assist/{out['operation']['id']}", 200).json()
    assert res["operation"]["status"] == "failed"
    assert "niezgodny ze schematem" in res["operation"]["error"]
    assert res["operation"]["requests"] == 2  # zapytanie + jedno ponowienie przy złym JSON


def _broken_complete(self, request):
    from app.ai.provider import AiResponse, AiUsage

    self.requests_made = getattr(self, "requests_made", 0) + 1
    return AiResponse(content={"findings": "zle"}, raw_text="{}", usage=AiUsage(), model="symulacja", latency_ms=0)
