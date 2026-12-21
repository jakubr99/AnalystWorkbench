"""Pomocnicze kroki integracji dla testów (ADR-30): wysyłka przez kolejkę i przyjmowanie zmian przez skrzynkę."""

from app.db import SessionLocal
from app.services import outbox


def run_outbox() -> int:
    """Wysyła zaległe zadania kolejki (w testach nie ma wątku roboczego)."""
    with SessionLocal.begin() as s:
        return outbox.run_due(s)


def links(api, project):
    return api.get(f"/projects/{project['id']}/integrations/links", 200).json()


def push_story(api, project, story, force=False):
    """„Wyślij do Jiry” i wysyłka z kolejki; zwraca powiązanie storki."""
    api.post(f"/artifacts/{story['id']}/integrations/jira/send", 202, json={"force": force})
    run_outbox()
    return next(link for link in links(api, project) if (link["artifact"] or {}).get("id") == story["id"])


def push(api, project, link, force=False):
    """„Wyślij zmiany” powiązania przez kolejkę; zwraca zadanie po próbie wysyłki."""
    job = api.post(f"/integrations/links/{link['id']}/send", 202, json={"force": force}).json()
    run_outbox()
    return _job(api, project, job["id"])


def _job(api, project, job_id):
    return next(j for j in api.get(f"/projects/{project['id']}/integrations/outbox", 200).json() if j["id"] == job_id)


def pull(api, project, link):
    """„Sprawdź zmiany” i przyjęcie propozycji aktualizacji dla powiązania; zwraca powiązanie po przyjęciu."""
    api.post(f"/projects/{project['id']}/integrations/check", 200)
    pending = api.get(f"/projects/{project['id']}/proposals", 200).json()
    proposal = next(p for p in pending if p["external_link_id"] == link["id"])
    api.post(f"/proposals/{proposal['id']}/accept", 200)
    return next(x for x in links(api, project) if x["id"] == link["id"])


def publish(api, project, body):
    """Publikacja w Confluence przez kolejkę; zwraca powiązanie strony."""
    job = api.post(f"/projects/{project['id']}/integrations/confluence/publications", 202, json=body).json()
    run_outbox()
    job = _job(api, project, job["id"])
    assert job["status"] == "sent", job
    return next(x for x in links(api, project) if x["id"] == job["link_id"])
