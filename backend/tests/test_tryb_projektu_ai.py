"""Jeden przełącznik symulacji na projekt (ADR-34): projekt w symulacji integracji ma też AI w symulacji,
projekt na prawdziwych systemach używa dostawcy z ustawień serwera."""

from app.config import get_settings

GEMINI = "https://generativelanguage.googleapis.com/v1beta/openai/"


def _real_ai(monkeypatch) -> None:
    settings = get_settings()
    for key, value in {
        "ai_provider": "openai",
        "ai_api_key": "test-key",
        "ai_base_url": GEMINI,
        "ai_model": "gemini-flash",
        "ai_free_plan": True,
        "ai_daily_request_limit": 20,
    }.items():
        monkeypatch.setattr(settings, key, value)


def _seeded(as_user):
    from app.db import SessionLocal
    from app.seed.kredyt import seed

    with SessionLocal.begin() as s:
        seed(s)
    analyst = as_user("analityk.a@bank.example.com")
    ws = analyst.get("/me", 200).json()["workspaces"][0]
    project = analyst.get(f"/workspaces/{ws['id']}/projects", 200).json()[0]
    return analyst, project


def _set_atlassian(project_id: str) -> None:
    from app.db import SessionLocal
    from app.models import Project

    with SessionLocal.begin() as s:
        p = s.get(Project, project_id)
        p.integration_settings = {**(p.integration_settings or {}), "mode": "atlassian"}


def test_projekt_w_symulacji_ma_ai_w_symulacji(as_user, monkeypatch):
    _real_ai(monkeypatch)
    analyst, project = _seeded(as_user)
    assert project["simulation"] is True
    assert analyst.get(f"/projects/{project['id']}", 200).json()["simulation"] is True

    source = analyst.post(f"/projects/{project['id']}/sources/examples/02-warsztat-ryzyko-scoring.srt", 201).json()
    estimate = analyst.get(f"/sources/{source['id']}/estimate", 200).json()
    assert estimate["provider"] == "simulated" and estimate["estimated_cost"] == 0

    usage = analyst.get(f"/ai/usage/today?project_id={project['id']}", 200).json()
    assert usage["provider"] == "simulated" and usage["limit"] is None and not usage["blocked"]
    # Bez projektu licznik pokazuje prawdziwego dostawcę z ustawień serwera.
    assert analyst.get("/ai/usage/today", 200).json()["provider"] == "openai"

    op = analyst.post(f"/sources/{source['id']}/extract", 202, json={}).json()
    assert op["provider"] == "simulated"
    # Zapytanie symulacji nie zużywa dziennego limitu prawdziwego dostawcy.
    assert analyst.get("/ai/usage/today", 200).json()["used"] == 0


def test_projekt_na_prawdziwych_systemach_uzywa_dostawcy_serwera(as_user, monkeypatch):
    _real_ai(monkeypatch)
    monkeypatch.setattr(get_settings(), "integrations_mode", "live")
    analyst, project = _seeded(as_user)
    _set_atlassian(project["id"])
    assert analyst.get(f"/projects/{project['id']}", 200).json()["simulation"] is False

    source = analyst.post(f"/projects/{project['id']}/sources/examples/02-warsztat-ryzyko-scoring.srt", 201).json()
    estimate = analyst.get(f"/sources/{source['id']}/estimate", 200).json()
    assert estimate["provider"] == "openai" and estimate["model"] == "gemini-flash"
    usage = analyst.get(f"/ai/usage/today?project_id={project['id']}", 200).json()
    assert usage["provider"] == "openai" and usage["limit"] == 20


def test_serwer_bez_integracji_nie_wlacza_symulacji_ai(as_user, monkeypatch):
    """Integracje wyłączone na serwerze (off) to nie symulacja — AI idzie do dostawcy z ustawień."""
    _real_ai(monkeypatch)
    monkeypatch.setattr(get_settings(), "integrations_mode", "off")
    analyst, project = _seeded(as_user)
    assert project["simulation"] is False
    source = analyst.post(f"/projects/{project['id']}/sources/examples/02-warsztat-ryzyko-scoring.srt", 201).json()
    assert analyst.get(f"/sources/{source['id']}/estimate", 200).json()["provider"] == "openai"
