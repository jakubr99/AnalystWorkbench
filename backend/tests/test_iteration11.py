"""Iteracja 11: routing modeli, limity per model, zapasowy dostawca, panel „Zużycie AI”, kontrakt adapterów (ADR-26)."""

import json
from pathlib import Path

import httpx
import pytest

from app.ai import routing
from app.ai.compare import compare, parse_expected_quality, parse_stories, to_markdown
from app.ai.provider import AiRequest, tier_model
from app.ai.providers.openai_compat import OpenAiCompatProvider
from app.ai.validate import parse_output
from app.config import Settings, get_settings
from app.services import story_ai

from .test_iteration8 import demo, extract_example, run_queue  # noqa: F401 — fixture danych przykładowych
from .test_iteration10 import draft_of, finish, run_action

CONTRACT = Path(__file__).parent / "data" / "kontrakt-dostawcow"


@pytest.fixture
def env(monkeypatch):
    """Zmienne AWB_* na czas testu (konfiguracja jak w Renderze), z odświeżeniem ustawień."""

    def set_env(**values):
        for key, value in values.items():
            monkeypatch.setenv(f"AWB_{key.upper()}", value if isinstance(value, str) else json.dumps(value))
        get_settings.cache_clear()

    yield set_env
    get_settings.cache_clear()


@pytest.fixture
def routed(env):
    """Symulacja z modelami poziomów jak na demo: Flash (duży i średni), Flash-Lite (mały), zapasowy Mistral."""
    env(
        ai_model_large="gemini-flash",
        ai_model_medium="gemini-flash",
        ai_model_small="gemini-flash-lite",
        ai_secondary_provider="simulated",
        ai_secondary_model="mistral-small-latest",
        ai_secondary_label="Mistral, UE",
    )
    return env


# ---------------------------------------------------------------- konfiguracja (bez bazy)


def test_routing_domyslny_i_nadpisanie_poziomu():
    s = Settings()
    # iteracja 17 (Z17-4): dostosuj do zmiany i pytania — średni; scenariusze, kroki, treść biblioteki — mały;
    # podsumowanie AI Coacha (ADR-40) — mały
    assert [routing.tier_for(k, s) for k in routing.DEFAULT_TIER_OF] == [
        "large", "medium", "medium", "small", "medium", "medium", "small", "small", "small", "small"
    ]  # fmt: skip
    s = Settings(ai_tier_of={"story_draft": "medium"})
    assert routing.tier_for("story_draft", s) == "medium"


def test_model_poziomu_ma_pierwszenstwo_przed_jednym_modelem():
    """AWB_AI_MODEL zostaje „jednym modelem dla wszystkiego”, ale model poziomu (np. mały) go nadpisuje."""
    s = Settings(ai_model="gemini-flash", ai_model_small="gemini-flash-lite")
    assert [tier_model(s, t) for t in ("small", "medium", "large")] == ["gemini-flash-lite", "gemini-flash"] * 1 + [
        "gemini-flash"
    ]
    assert tier_model(Settings(), "large") == "claude-opus-5-5"


def test_puste_zmienne_srodowiska_to_brak_wartosci(env):
    env(ai_model_small="", ai_secondary_provider="")
    s = get_settings()
    assert s.ai_model_small is None and s.ai_secondary_provider is None and not routing.secondary_configured(s)


def test_konfiguracja_zapasowego_dostawcy():
    s = Settings(
        ai_provider="openai",
        ai_api_key="gemini-key",
        ai_model="gemini-flash",
        ai_reasoning_effort="low",
        ai_fallback_model="gemini-flash-lite",
        ai_free_plan=True,
        ai_secondary_provider="openai",
        ai_secondary_base_url="https://api.mistral.ai/v1",
        ai_secondary_api_key="mistral-key",
        ai_secondary_model="mistral-small-latest",
        ai_secondary_json_mode="json_object",
    )
    sec = routing.secondary_settings(s)
    assert (sec.ai_api_key, sec.ai_base_url, sec.ai_model) == (
        "mistral-key",
        "https://api.mistral.ai/v1",
        "mistral-small-latest",
    )
    assert sec.ai_reasoning_effort is None and sec.ai_fallback_model is None and sec.ai_free_plan is False
    assert sec.ai_json_mode == "json_object" and s.ai_json_mode == "json_schema"
    assert routing.secondary_label(s) == "Mistral"
    assert routing.model_for("story_draft", "secondary", s) == "mistral-small-latest"
    assert routing.secondary_label(Settings()) is None


# ---------------------------------------------------------------- kontrakt adapterów (nagrania, bez sieci)


@pytest.mark.parametrize("vendor", ["gemini", "mistral", "openai"])
def test_kontrakt_adaptera_na_nagraniach(vendor):
    """Ten sam adapter i parser dla trzech dostawców: treść (także w bloku kodu i jako lista bloków) i zużycie."""
    rec = json.loads((CONTRACT / f"{vendor}.json").read_text(encoding="utf-8"))
    for kind in ("extract", "quality"):
        provider = OpenAiCompatProvider(
            Settings(ai_provider="openai", ai_api_key="k", ai_model="m", ai_json_mode="json_object"),
            transport=httpx.MockTransport(lambda r, body=rec[kind]: httpx.Response(200, json=body)),
        )
        response = provider.complete(AiRequest("skill", "v", "large", "S", "U", {"type": "object"}, 1000))
        usage = response.usage
        assert [usage.input_tokens, usage.output_tokens, usage.cache_read_tokens] == rec["expected"][f"{kind}_usage"]
        assert response.model == rec[kind]["model"] and provider.requests_made == 1
        if kind == "extract":
            out, error = parse_output(response.content)
            assert error is None and [p.kind for p in out.proposals] == [
                "update_artifact",
                "new_question",
                "new_artifact",
            ]
        else:
            res, error = story_ai._parse(story_ai.AiOperationKind.story_quality, response.content)
            assert error is None and res.findings[0].check == "Q09"


# ---------------------------------------------------------------- routing i limity (PostgreSQL)


def test_kazdy_rodzaj_operacji_zapisuje_model_swojego_poziomu(demo, routed):  # noqa: F811
    analyst, project, process, keys = demo
    _, extraction = extract_example(analyst, project, process, "05-komitet-produktowy-decyzje.txt")
    assert (extraction["tier"], extraction["model"], extraction["provider_slot"]) == (
        "large",
        "gemini-flash",
        "primary",
    )
    a01 = analyst.get(f"/artifacts/{keys['A-01']['id']}", 200).json()
    criteria = finish(analyst, run_action(analyst, project, "criteria", draft_of(a01), 202))["operation"]
    assert (criteria["tier"], criteria["model"]) == ("medium", "gemini-flash")
    sketch = {"title": "", "sketch": "klient chce zmienić kwotę kredytu na ekranie oferty przed podpisem umowy"}
    draft = finish(analyst, run_action(analyst, project, "draft", sketch, 202))["operation"]
    assert (draft["tier"], draft["model"]) == ("small", "gemini-flash-lite")
    status = analyst.get("/ai/status", 200).json()
    assert status["tier_of"]["story_draft"] == "small" and status["secondary_label"] == "Mistral, UE"


def test_limit_jednego_modelu_blokuje_tylko_ten_model(demo, routed):  # noqa: F811
    analyst, project, _, keys = demo
    routed(ai_daily_request_limits={"gemini-flash": 1, "gemini-flash-lite": 500})
    a01 = analyst.get(f"/artifacts/{keys['A-01']['id']}", 200).json()
    finish(analyst, run_action(analyst, project, "criteria", draft_of(a01), 202))
    usage = analyst.get("/ai/usage/today", 200).json()
    routes = {r["kind"]: r for r in usage["routes"]}
    assert routes["story_criteria"]["blocked"] and routes["extract_from_source"]["blocked"]
    assert not routes["story_draft"]["blocked"] and not usage["blocked"]
    flash = next(m for m in usage["by_model"] if m["model"] == "gemini-flash")
    assert (flash["used"], flash["limit"], flash["remaining"]) == (1, 1, 0)
    # średni poziom zablokowany — z propozycją zapasowego dostawcy
    a03 = analyst.get(f"/artifacts/{keys['A-03']['id']}", 200).json()
    blocked = run_action(analyst, project, "criteria", draft_of(a03), 429)["detail"]
    assert "Limit modelu gemini-flash" in blocked and "zapasowego dostawcy (Mistral, UE)" in blocked
    # mały poziom działa dalej
    sketch = {"title": "", "sketch": "klient chce zmienić kwotę kredytu na ekranie oferty przed podpisem umowy"}
    assert finish(analyst, run_action(analyst, project, "draft", sketch, 202))["operation"]["status"] == "succeeded"


def test_zapasowy_dostawca_po_zgodzie_analityka(demo, routed):  # noqa: F811
    analyst, project, process, keys = demo
    routed(ai_daily_request_limit="1")
    a01 = analyst.get(f"/artifacts/{keys['A-01']['id']}", 200).json()
    finish(analyst, run_action(analyst, project, "criteria", draft_of(a01), 202))
    assert analyst.get("/ai/usage/today", 200).json()["blocked"]
    a03 = analyst.get(f"/artifacts/{keys['A-03']['id']}", 200).json()
    assert "Limit darmowego AI" in run_action(analyst, project, "criteria", draft_of(a03), 429)["detail"]
    # Analityk świadomie wybiera zapasowego dostawcę — operacja idzie do niego, nie do głównego.
    out = finish(analyst, run_action(analyst, project, "criteria", draft_of(a03, provider_slot="secondary"), 202))
    op = out["operation"]
    assert (op["provider_slot"], op["model"], op["status"]) == ("secondary", "mistral-small-latest", "succeeded")
    assert out["proposals"]
    # Zapytania zapasowego nie liczą się do limitu głównego dostawcy.
    usage = analyst.get("/ai/usage/today", 200).json()
    assert usage["used"] == 1 and usage["secondary"]["used"] == 1
    # Ekstrakcja też: zgoda w żądaniu, wpis w historii mówi o zapasowym dostawcy.
    source = analyst.post(
        f"/projects/{project['id']}/sources/examples/05-komitet-produktowy-decyzje.txt",
        201,
        json={"process_id": process["id"]},
    ).json()
    assert "zapasowego dostawcy" in analyst.post(f"/sources/{source['id']}/extract", 429, json={}).json()["detail"]
    ext = analyst.post(f"/sources/{source['id']}/extract", 202, json={"provider_slot": "secondary"}).json()
    run_queue()
    ext = analyst.get(f"/ai-operations/{ext['id']}", 200).json()
    assert (ext["provider_slot"], ext["model"], ext["status"]) == ("secondary", "mistral-small-latest", "succeeded")
    audit = analyst.get(f"/workspaces/{project['workspace_id']}/audit", 200).json()
    assert any("u zapasowego dostawcy AI" in e["summary"] for e in audit)


def test_zapasowy_bez_konfiguracji_i_limit_zapasowego(demo, env):  # noqa: F811
    analyst, project, _, keys = demo
    a01 = analyst.get(f"/artifacts/{keys['A-01']['id']}", 200).json()
    detail = run_action(analyst, project, "criteria", draft_of(a01, provider_slot="secondary"), 422)["detail"]
    assert detail == "Zapasowy dostawca AI nie jest skonfigurowany."
    env(ai_secondary_provider="simulated", ai_secondary_model="mistral-small-latest",
        ai_daily_request_limits={"mistral-small-latest": 0})  # fmt: skip
    detail = run_action(analyst, project, "criteria", draft_of(a01, provider_slot="secondary"), 429)["detail"]
    assert "zapasowego dostawcy AI" in detail


# ---------------------------------------------------------------- panel „Zużycie AI”


def test_panel_zuzycia_ai_dla_lidera(demo, routed, as_user):  # noqa: F811
    analyst, project, process, keys = demo
    _, extraction = extract_example(analyst, project, process, "05-komitet-produktowy-decyzje.txt")
    a01 = analyst.get(f"/artifacts/{keys['A-01']['id']}", 200).json()
    out = finish(analyst, run_action(analyst, project, "criteria", draft_of(a01), 202))
    first, second = out["proposals"][0]["id"], out["proposals"][1]["id"]
    analyst.post(f"/proposals/{first}/draft-decision", 200, json={"decision": "accepted"})
    analyst.post(f"/proposals/{second}/draft-decision", 200, json={"decision": "rejected", "reason": "nie dotyczy"})
    inbox = analyst.get(f"/projects/{project['id']}/proposals?status=pending", 200).json()
    analyst.post(f"/proposals/{inbox[0]['id']}/accept", 200, json={})

    # analityk nie widzi panelu, lider i administrator — tak (Z11-4)
    analyst.get(f"/projects/{project['id']}/ai-usage", 403)
    as_user("obcy@bank.example.com").get(f"/projects/{project['id']}/ai-usage", 404)
    lead = as_user("lider@bank.example.com")
    data = lead.get(f"/projects/{project['id']}/ai-usage?days=30", 200).json()
    assert data["totals"]["operations"] == 2 and data["totals"]["ai_artifacts"] >= 1
    kinds = {k["kind"]: k for k in data["by_kind"]}
    assert kinds["extract_from_source"]["tier"] == "large" and kinds["story_criteria"]["operations"] == 1
    assert {m["model"] for m in data["by_model"]} == {"gemini-flash"}
    assert data["acceptance_editor"]["accepted"] == 1 and data["acceptance_editor"]["rejected"] == 1
    assert data["acceptance_editor"]["acceptance_rate"] == 0.5
    assert data["acceptance_sources"]["accepted"] == 1
    # Symulacja nie ma ceny katalogowej — panel mówi to wprost zamiast pokazywać 0 USD.
    assert data["totals"]["list_cost_complete"] is False and "gemini-flash" in data["totals"]["unpriced_models"]
    assert len(data["top_operations"]) == 2 and data["top_operations"][0]["subject"]
    assert data["today"]["routes"]

    admin = as_user("admin@bank.example.com")
    admin_view = admin.get(f"/projects/{project['id']}/ai-usage", 200).json()
    assert admin_view["totals"]["operations"] == 2 and admin_view["top_operations"][0]["subject"] is None


def test_koszt_gdyby_byl_platny(demo, env):  # noqa: F811
    """Darmowy plan: koszt operacji 0, ale panel pokazuje szacunek wg cen dopisanych w konfiguracji."""
    from app.db import SessionLocal
    from app.models import AiOperation

    analyst, project, process, _ = demo
    _, op = extract_example(analyst, project, process, "05-komitet-produktowy-decyzje.txt")
    with SessionLocal.begin() as s:  # operacja jak u prawdziwego dostawcy na darmowym planie
        row = s.get(AiOperation, op["id"])
        row.provider, row.model, row.cost = "openai", "gemini-flash", 0.0
        row.input_tokens, row.output_tokens = 1_000_000, 100_000
    env(ai_free_plan="true", ai_extra_prices={"gemini-flash": {"input": 0.3, "output": 2.5}})
    lead_total = None
    from fastapi.testclient import TestClient

    from app.main import app

    with TestClient(app) as client:
        resp = client.get(
            f"/api/v1/projects/{project['id']}/ai-usage", headers={"X-User-Email": "lider@bank.example.com"}
        )
        lead_total = resp.json()["totals"]
    assert lead_total["cost"] == 0 and lead_total["list_cost"] == pytest.approx(0.55)
    assert lead_total["list_cost_complete"] is True


def test_proby_na_modelu_zapasowym_licza_sie_na_nim(demo, routed, as_user):  # noqa: F811
    from app.db import SessionLocal
    from app.models import AiOperation

    analyst, project, process, _ = demo
    _, op = extract_example(analyst, project, process, "05-komitet-produktowy-decyzje.txt")
    with SessionLocal.begin() as s:  # główny model 2 × 503, odpowiedział zapasowy
        row = s.get(AiOperation, op["id"])
        row.model, row.requests = "zapasowy", 3
        row.model_calls = [
            {"model": "gemini-flash", "requests": 2, "unreported": 2, "unreported_input_tokens": 1800},
            {"model": "zapasowy", "requests": 1, "unreported": 0, "unreported_input_tokens": 0},
        ]
    data = as_user("lider@bank.example.com").get(f"/projects/{project['id']}/ai-usage", 200).json()
    rows = {m["model"]: m for m in data["by_model"]}
    assert (rows["gemini-flash"]["requests"], rows["zapasowy"]["requests"]) == (2, 1)
    assert rows["gemini-flash"]["unreported_input_tokens"] == data["totals"]["unreported_input_tokens"] == 1800
    today = {m["model"]: m["used"] for m in data["today"]["by_model"]}
    assert (today["gemini-flash"], today["zapasowy"]) == (2, 1)


# ---------------------------------------------------------------- porównanie modeli (skrypt)


def test_porownanie_modeli_na_symulacji_tworzy_raport(tmp_path):
    stories = parse_stories()
    expected = parse_expected_quality()
    assert [s["key"] for s in stories][:2] == ["A-01", "A-02"] and expected["A-01"]["score"] == 62
    assert expected["A-01"]["codes"] == {"Q02", "Q05", "Q09"}
    report = compare(["symulacja"], settings=Settings(ai_provider="simulated"))
    row = report["models"][0]
    assert row["model"] == "symulacja" and row["extraction"] and row["quality"]["stories"] == len(stories)
    md = to_markdown(report)
    assert "# Porównanie modeli" in md and "symulacja" in md and "Trafność" in md
