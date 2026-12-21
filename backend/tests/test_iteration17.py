"""Iteracja 17: operacje AI w pracy analityka (ADR-33) — na danych przykładowych projektu HIPO.

Dostosuj do zmiany (88), pytania do storki (luki i Compliance), scenariusze testowe, podpowiedź kroku dla propozycji
z integracji (132, najpierw skrypt) i treść elementu biblioteki z kandydata (94). Dostawca: symulacja.
"""

import pytest

from app.ai import evaluate_skills
from app.ai.providers.simulated_actions import simulate as simulate_action
from app.ai.providers.simulated_story import simulate
from app.config import get_settings
from app.db import SessionLocal
from app.models import ArtifactType, Proposal, ProposalKind, ProposalOrigin
from app.seed.kredyt import seed
from app.services import story_ai_extra

from .conftest import ensure_user
from .test_iteration8 import run_queue

GRACJAN = "gracjan.dubowski@bank.example.com"
MARIUSZ = "mariusz.kowalski@bank.example.com"
LEAD = "mateusz.nowak@bank.example.com"


@pytest.fixture
def hipo(as_user):
    """Dane przykładowe z projektem HIPO; Gracjan i Mariusz to analitycy zespołu Hipoteka."""
    with SessionLocal.begin() as s:
        seed(s)
    g = as_user(GRACJAN)
    ws = g.get("/me", 200).json()["workspaces"][0]
    project = next(p for p in g.get(f"/workspaces/{ws['id']}/projects", 200).json() if p["key"] == "HIPO")
    keys = {a["key"]: a for a in g.get(f"/projects/{project['id']}/artifacts?include_workspace=true", 200).json()}
    return g, project, keys


def draft_of(story: dict, **extra) -> dict:
    return {
        "artifact_id": story["id"],
        "step_id": story["step_id"],
        "title": story["title"],
        "body": story["body"],
        "acceptance_criteria": story["attributes"].get("acceptance_criteria", []),
        **extra,
    }


def act(api, project, action, body, expected=202):
    return api.post(f"/projects/{project['id']}/story-assist/{action}", expected, json=body).json()


def finish(api, out):
    run_queue()
    return api.get(f"/story-assist/{out['operation']['id']}", 200).json()


def fresh(api, key_or_id):
    return api.get(f"/artifacts/{key_or_id}", 200).json()


# ---------------------------------------------------------------- symulacja i walidacja (bez bazy)


def test_simulated_update_proposes_value_from_changed_rule():
    out = simulate(
        {
            "mode": "story_rule_update",
            "criteria": ["System pokazuje wstępny wskaźnik LTV i informację, czy wniosek może być kontynuowany."],
            "changes": [
                {"key": "R-H01", "title_before": "Maksymalny wskaźnik LTV jest parametrem",
                 "title_after": "Maksymalny wskaźnik LTV wynosi 80%", "body_before": "", "body_after": ""}
            ],
        }
    )  # fmt: skip
    assert out["verdict"] == "impact"
    assert out["fixes"][0]["index"] == 1 and "80%" in out["fixes"][0]["after"]


def test_simulated_update_without_overlap_is_no_impact():
    out = simulate(
        {
            "mode": "story_rule_update",
            "criteria": ["Każdy wnioskodawca składa zgody osobno."],
            "changes": [{"key": "R-H01", "title_before": "a", "title_after": "Maksymalny wskaźnik LTV wynosi 80%"}],
        }
    )
    assert out["verdict"] == "no_impact" and out["fixes"] == []


def test_legal_claims_in_questions_are_dropped():
    from app.services.story_ai import Draft

    draft = Draft(title="t", criteria=["a"], mode="compliance")
    res = story_ai_extra.QuestionsOut.model_validate(
        {
            "questions": [
                {"text": "Czy art. 105 Prawa bankowego wymaga zgody?", "addressees": ["Prawny"]},
                {"text": "Czy Rekomendacja S dotyczy tego kroku?", "addressees": ["Compliance"]},
                {"text": "Które zgody wymagają potwierdzenia Compliance", "addressees": ["Marketing"]},
            ]
        }
    )
    out = story_ai_extra.validate_questions(res, draft, None, existing=[])
    assert [d["reason"][:26] for d in out.dropped] == ["pytanie przesądza treść pr"] * 2
    assert len(out.changes) == 1
    q = out.changes[0]
    assert q["question"]["text"].endswith("?")
    assert q["question"]["addressees"] == ["Compliance"]  # spoza słownika trybu → domyślny adresat
    assert q["warnings"]


def test_simulated_step_suggestion_and_library_draft():
    signing = "Podpisanie umowy kredytowej"
    steps = [
        {"code": "S1", "name": "Nowy wniosek", "stories": []},
        {"code": "S7", "name": signing, "stories": [signing]},
    ]
    out = simulate_action(
        {"mode": "step_suggest", "steps": steps, "items": [{"ref": "HIPO-4", "title": "Harmonogram przed podpisaniem"}]}
    )
    assert out["assignments"][0]["step"] == "S7"
    draft = simulate_action(
        {"mode": "library_draft", "artifact_type": "rule", "value_conflict": ["35", "30"],
         "fragments": [{"key": "H-01", "text": "Okres kredytowania wynosi maksymalnie 35 lat."},
                       {"key": "H-03", "text": "Okres kredytowania do 30 lat."}]}
    )  # fmt: skip
    assert draft["conflicts"] and "DO USTALENIA" in draft["body"]


# ---------------------------------------------------------------- dostosuj do zmiany (uwaga 88)


def test_rule_update_requires_story_waiting_for_review(hipo):
    g, project, keys = hipo
    h01 = fresh(g, keys["H-01"]["id"])
    r = act(g, project, "rule_update", draft_of(h01), 422)
    assert "nie czeka na aktualizację" in r["detail"]


def test_rule_update_proposes_criterion_change_after_rule_edit(hipo, as_user):
    g, project, keys = hipo
    as_user(MARIUSZ).patch(
        f"/artifacts/{keys['R-H01']['id']}",
        200,
        json={"title": "Maksymalny wskaźnik LTV wynosi 80% (90% z ubezpieczeniem niskiego wkładu)"},
    )
    h01 = fresh(g, keys["H-01"]["id"])
    assert h01["review_required"] is True
    out = act(g, project, "rule_update", draft_of(h01))
    assert out["action"] == "rule_update" and out["operation"]["tier"] == "medium"
    done = finish(g, out)
    summary = done["operation"]["result_summary"]
    assert summary["verdict"] == "impact" and summary["changed_keys"] == ["R-H01"]
    change = done["proposals"][0]
    assert change["kind"] == "draft_change" and change["payload"]["field"] == "criterion"
    assert change["payload"]["index"] == 2 and "80%" in change["payload"]["after"]
    assert change["payload"]["source_refs"] == ["R-H01"]
    # Zmiana szkicu, nie bazy: propozycja nie trafia do skrzynki, storka czeka dalej na decyzję analityka.
    inbox = g.get(f"/projects/{project['id']}/proposals", 200).json()
    assert all(p["id"] != change["id"] for p in inbox)
    # Wynik z pamięci przy tym samym wejściu, bez nowego zapytania.
    again = act(g, project, "rule_update", draft_of(h01), 200)
    assert again["cached"] is True


def test_rule_update_no_impact_for_story_not_using_changed_part(hipo, as_user):
    g, project, keys = hipo
    # H-07 używa pojęcia Kredytobiorca (wspólne pojęcie przestrzeni z KRED) — zmiana opisu bez wpływu na kryteria.
    term = keys["T-KREDYTOBIORCA"]
    as_user(MARIUSZ).patch(f"/artifacts/{term['id']}", 200, json={"body": "<p>Osoba, która zawarła umowę.</p>"})
    h07 = fresh(g, keys["H-07"]["id"])
    assert h07["review_required"] is True
    done = finish(g, act(g, project, "rule_update", draft_of(h07)))
    assert done["operation"]["result_summary"]["verdict"] == "no_impact"
    assert done["proposals"] == []


# ---------------------------------------------------------------- pytania do storki (Z17-5)


def test_questions_go_to_inbox_and_accept_adds_question_to_story(hipo):
    g, project, keys = hipo
    h01 = fresh(g, keys["H-01"]["id"])
    done = finish(g, act(g, project, "questions", draft_of(h01)))
    assert done["action"] == "questions"
    questions = done["proposals"]
    assert questions and all(p["kind"] == "new_question" and p["story_ref"] == "H-01" for p in questions)
    inbox = g.get(f"/projects/{project['id']}/proposals", 200).json()
    first = next(p for p in inbox if p["id"] == questions[0]["id"])
    assert first["source_title"] == "Asystent AI — pytania do H-01"
    g.post(f"/proposals/{first['id']}/accept", 200, json={})
    asked = g.get(f"/artifacts/{h01['id']}/questions", 200).json()
    assert any(q["text"] == first["payload"]["question"]["text"] for q in asked)


def test_compliance_questions_skip_question_story_already_has(hipo):
    g, project, keys = hipo
    h05 = fresh(g, keys["H-05"]["id"])  # ma już pytanie o zgody obowiązkowe i dobrowolne
    done = finish(g, act(g, project, "compliance", draft_of(h05)))
    assert done["action"] == "compliance"
    summary = done["operation"]["result_summary"]
    assert summary["mode"] == "compliance"
    assert any(d["reason"] == "takie pytanie już jest w storce" for d in summary["dropped_items"])
    for p in done["proposals"]:
        assert set(p["payload"]["question"]["addressees"]) <= {"Compliance", "Prawny", "Bezpieczeństwo", "Ryzyko"}


def test_questions_require_saved_story(hipo):
    g, project, keys = hipo
    body = {"title": "Nowa storka o wycenie", "body": "<p>Jako Wnioskodawca chcę zamówić wycenę online.</p>"}
    assert "zapisz storkę" in act(g, project, "questions", body, 422)["detail"]


# ---------------------------------------------------------------- scenariusze testowe


def test_test_scenarios_report_covers_criteria_without_new_version(hipo):
    g, project, keys = hipo
    h02 = fresh(g, keys["H-02"]["id"])
    version = h02["current_version"]
    out = act(g, project, "scenarios", draft_of(h02))
    assert out["operation"]["tier"] == "small"
    summary = finish(g, out)["operation"]["result_summary"]
    n = len(h02["attributes"]["acceptance_criteria"])
    assert summary["scenario_count"] >= n and summary["uncovered_criteria"] == []
    assert summary["markdown"].startswith("# Scenariusze testowe — H-02")
    assert fresh(g, h02["id"])["current_version"] == version


def test_test_scenarios_need_criteria(hipo):
    g, project, keys = hipo
    h02 = fresh(g, keys["H-02"]["id"])
    r = act(g, project, "scenarios", draft_of(h02, acceptance_criteria=[]), 422)
    assert "kryteriów akceptacji" in r["detail"]


def test_viewer_cannot_run_story_actions(hipo, owner, as_user):
    g, project, keys = hipo
    ensure_user("czyt.hipo@bank.example.com", "Czytelnik Hipoteka")
    owner.put(f"/teams/{project['team']['id']}/members", 200, json={"email": "czyt.hipo@bank.example.com",
                                                                     "role": "viewer"})  # fmt: skip
    viewer = as_user("czyt.hipo@bank.example.com")
    viewer.post(f"/projects/{project['id']}/story-assist/scenarios", 403, json=draft_of(keys["H-02"]))


def test_project_ai_actions_permissions(hipo, owner, as_user):
    g, project, keys = hipo
    _integration_proposal(project["id"], keys["H-01"]["workspace_id"], "HIPO-9", "Raport miesięczny dla zarządu")
    out = g.post(f"/projects/{project['id']}/proposals/suggest-steps", 202, json={}).json()
    ensure_user("czyt2.hipo@bank.example.com", "Czytelnik Hipoteka 2")
    owner.put(f"/teams/{project['team']['id']}/members", 200, json={"email": "czyt2.hipo@bank.example.com",
                                                                     "role": "viewer"})  # fmt: skip
    ensure_user("obcy@bank.example.com", "Osoba spoza zespołu")
    for email, code in (("czyt2.hipo@bank.example.com", 403), ("obcy@bank.example.com", 404)):
        api = as_user(email)
        api.post(f"/projects/{project['id']}/proposals/suggest-steps", code, json={})
        api.post(f"/projects/{project['id']}/library-draft", code, json={"fingerprint": "x" * 64})
        api.get(f"/ai-actions/{out['operation']['id']}", code)


# ---------------------------------------------------------------- podpowiedź kroku (uwaga 132, Z17-3)


def _integration_proposal(project_id: str, ws_id, ref: str, title: str, body: str = "") -> None:
    with SessionLocal.begin() as s:
        s.add(
            Proposal(
                origin=ProposalOrigin.integration,
                workspace_id=ws_id,
                project_id=project_id,
                ref=ref,
                kind=ProposalKind.new_artifact,
                artifact_type=ArtifactType.story,
                step_id=None,
                payload={"title": title, "body": body, "acceptance_criteria": [], "step_match": None},
                citations=[],
                external_ref={"system": "jira", "external_id": ref, "kind": "Story"},
            )
        )


def test_step_suggestion_script_first_then_ai_for_rest(hipo):
    g, project, keys = hipo
    ws_id = keys["H-01"]["workspace_id"]
    _integration_proposal(project["id"], ws_id, "HIPO-4", "Harmonogram spłat przed podpisaniem umowy",
                          "Kredytobiorca widzi harmonogram przed podpisaniem.")  # fmt: skip
    _integration_proposal(project["id"], ws_id, "HIPO-9", "Raport miesięczny dla zarządu")
    out = g.post(f"/projects/{project['id']}/proposals/suggest-steps", 202, json={}).json()
    assert out["by_script"] == 1 and out["for_ai"] == 1
    by_ref = {p["ref"]: p for p in out["proposals"]}
    script = by_ref["HIPO-4"]["payload"]["step_suggestion"]
    assert script["by"] == "skrypt" and script["step"].startswith("S7")
    assert out["operation"]["kind"] == "step_suggest" and out["operation"]["tier"] == "small"
    run_queue()
    result = g.get(f"/ai-actions/{out['operation']['id']}", 200).json()
    assert result["action"] == "steps" and result["operation"]["status"] == "succeeded"
    # Podpowiedź nie przypisuje kroku sama: propozycja dalej czeka bez kroku.
    waiting = g.get(f"/projects/{project['id']}/proposals?origin=integration", 200).json()
    hipo4 = next(p for p in waiting if p["ref"] == "HIPO-4")
    assert hipo4["step_id"] is None
    # Akceptacja z krokiem z podpowiedzi.
    g.post(f"/proposals/{hipo4['id']}/accept", 200, json={"step_id": script["step_id"]})
    # Drugie wywołanie: nic do zrobienia (podpowiedzi już są), bez nowego zapytania.
    again = g.post(f"/projects/{project['id']}/proposals/suggest-steps", 200, json={}).json()
    assert again["by_script"] == 0 and again["for_ai"] == 0 and again["operation"] is None


def test_step_suggestion_only_script_when_everything_matches(hipo):
    g, project, keys = hipo
    _integration_proposal(project["id"], keys["H-01"]["workspace_id"], "HIPO-5", "Dane nieruchomości do wyceny")
    out = g.post(f"/projects/{project['id']}/proposals/suggest-steps", 200, json={}).json()
    assert out["by_script"] == 1 and out["operation"] is None


# ---------------------------------------------------------------- treść elementu biblioteki (uwaga 94)


def test_library_draft_from_candidate(hipo, as_user):
    g, project, keys = hipo
    for key in ("H-03", "H-04"):
        s = fresh(g, keys[key]["id"])
        crit = [*s["attributes"]["acceptance_criteria"], "Okres kredytowania wynosi od 5 do 35 lat."]
        as_user(MARIUSZ).patch(f"/artifacts/{s['id']}", 200, json={"attributes": {"acceptance_criteria": crit}})
    lead = as_user(LEAD)
    candidates = lead.get(f"/projects/{project['id']}/reuse-candidates", 200).json()
    cand = next(c for c in candidates if c["kind"] == "repeated" and "35 lat" in c["text"])
    out = lead.post(f"/projects/{project['id']}/library-draft", 202,
                    json={"fingerprint": cand["fingerprint"], "artifact_type": "rule"}).json()  # fmt: skip
    assert out["operation"]["kind"] == "library_draft" and out["operation"]["tier"] == "small"
    run_queue()
    draft = lead.get(f"/ai-actions/{out['operation']['id']}", 200).json()["operation"]["result_summary"]["draft"]
    assert "35 lat" in draft["title"] and draft["story_keys"] == ["H-03", "H-04"]
    assert draft["body_html"].startswith("<p>")
    lead.post(f"/projects/{project['id']}/library-draft", 404, json={"fingerprint": "x" * 64})


def test_daily_limit_blocks_new_actions(hipo, monkeypatch):
    g, project, keys = hipo
    monkeypatch.setenv("AWB_AI_DAILY_REQUEST_LIMIT", "0")
    get_settings.cache_clear()
    try:
        act(g, project, "scenarios", draft_of(fresh(g, keys["H-02"]["id"])), 429)
    finally:
        monkeypatch.delenv("AWB_AI_DAILY_REQUEST_LIMIT")
        get_settings.cache_clear()


# ---------------------------------------------------------------- ocena skilli (uwaga 92, bez bazy)


@pytest.mark.parametrize("skill", evaluate_skills.SKILLS)
def test_wynik_wzorcowy_spelnia_zestaw_oceny(skill):
    suite = evaluate_skills.load_suite(skill)
    report = evaluate_skills.evaluate(skill, evaluate_skills.reference_path(suite).read_text(encoding="utf-8"), suite)
    assert report["zaliczony"] and report["wynik"] == 1.0 and not report["zakazane"], report
    assert report.get("adresaci_spoza_slownika", []) == []


def test_ocena_wykrywa_brakujaca_sprawe_i_przesadzenie_przepisu():
    suite = evaluate_skills.load_suite("ba-gap-discovery")
    md = evaluate_skills.reference_path(suite).read_text(encoding="utf-8")
    degraded = "\n".join(ln for ln in md.splitlines() if "sankcyjn" not in ln and "BIK" not in ln)
    degraded += "\n| P-99 | x | Czy wymaga tego art. 70 ustawy? | Wysoki | Prawny | — | — |"
    report = evaluate_skills.evaluate("ba-gap-discovery", degraded, suite)
    assert {m["id"] for m in report["brakujace"]} >= {"G-04", "G-05"}
    assert report["zakazane"] and report["wynik"] < 1.0


def test_ocena_jakosci_storek_z_json():
    result = {"stories": [{"id": "A-01", "score": 40, "checks": ["Q02"]}, {"id": "C-02", "score": 90, "checks": []}]}
    report = evaluate_skills.evaluate("ba-story-quality", result)
    rows = {r["storka"]: r for r in report["storki"]}
    assert not rows["A-01"]["w_tolerancji"] and rows["A-01"]["brakujace_kody"] == ["Q05", "Q09"]
    assert rows["C-02"]["w_tolerancji"] and rows["B-01"]["ocena"] is None
    assert not report["zaliczony"]
