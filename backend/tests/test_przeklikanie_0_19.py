"""Poprawki z przeklikania aplikacji 0.19.1 (raport z 23.12.2026): błędy 1, 2, 4, 5, 12, 14, 16 i drobne."""

from datetime import date, timedelta

from app.db import SessionLocal
from app.models import Source
from app.services import ai_operations

PESEL = "85010112340"  # numer testowy z poprawną sumą kontrolną (jak w danych przykładowych)


# ---------------------------------------------------------------- nr 1: dane osobowe w tytule źródła


def test_tytul_zrodla_jest_maskowany_i_domyslny_tytul_nie_bierze_pierwszego_wiersza(owner, project):
    text = f"PESEL klienta {PESEL}\nKlient prosi o kredyt 20 000 zł.\n"
    src = owner.post(f"/projects/{project['id']}/sources/text", 201, json={"text": text}).json()
    assert src["title"] == f"Notatka {date.today():%d.%m.%Y}"
    assert PESEL not in src["title"]

    # Tytuł nadany ręcznie (np. z numerem) też nie idzie do modelu jawnie.
    with SessionLocal.begin() as s:
        row = s.get(Source, src["id"])
        row.title = f"Rozmowa {PESEL}"
        s.flush()
        prepared, _, _ = ai_operations.prepare_extraction(s, row)
    assert PESEL not in prepared.request.user
    assert "[PESEL-1]" in prepared.request.user


# ---------------------------------------------------------------- nr 2: równoległa edycja (ADR-37)


def test_zapis_z_nieaktualnej_wersji_jest_odrzucany(owner, make_artifact):
    a = make_artifact("A-01")
    url = f"/artifacts/{a['id']}"
    first = owner.patch(url, 200, json={"base_version": 1, "attributes": {"acceptance_criteria": ["Nowe."]}}).json()
    assert first["current_version"] == 2
    # Druga osoba zaczęła edycję od wersji 1 i zmienia tylko tytuł — nie wolno cofnąć kryteriów pierwszej.
    r = owner.patch(url, 409, json={"base_version": 1, "title": "Inny tytuł"})
    assert "nowszą wersję A-01 (wersja 2" in r.json()["detail"]
    assert owner.get(url, 200).json()["attributes"]["acceptance_criteria"] == ["Nowe."]
    # Świadome nadpisanie: edycja od aktualnej wersji przechodzi; metadane bez treści nie wymagają wersji.
    owner.patch(url, 200, json={"base_version": 2, "title": "Inny tytuł"})
    owner.patch(url, 200, json={"base_version": 1, "category": None})


# ---------------------------------------------------------------- nr 5: zatwierdzona storka po zmianie treści (ADR-36)


def test_zmiana_tresci_zatwierdzonej_storki_cofa_ja_do_weryfikacji(owner, project, make_artifact):
    a = make_artifact("A-02", status="approved")
    url = f"/artifacts/{a['id']}"
    # Metadane (właściciel, krok) nie zmieniają statusu.
    owner.patch(url, 200, json={"owner_id": None})
    assert owner.get(url, 200).json()["status"] == "approved"

    changed = owner.patch(url, 200, json={"attributes": {"acceptance_criteria": ["Całkiem inne kryterium."]}}).json()
    assert changed["status"] == "in_review"
    events = owner.get(f"/workspaces/{project['workspace_id']}/audit?entity_id={a['id']}", 200).json()
    back = next(e for e in events if e["action"] == "artifact.status_changed")
    assert "zatwierdzona → do weryfikacji" in back["summary"] and "zatwierdzenie trzeba powtórzyć" in back["summary"]


def test_storka_przekazana_do_realizacji_zostaje_w_statusie(owner, make_artifact):
    a = make_artifact("A-03", status="handed_over")
    changed = owner.patch(f"/artifacts/{a['id']}", 200, json={"title": "Zmieniony tytuł"}).json()
    assert changed["status"] == "handed_over"


# ---------------------------------------------------------------- nr 14: pola w klamrach bez szablonu


def test_pola_w_klamrach_blokuja_storke_bez_szablonu(owner, project):
    body = {
        "title": "Storka z odpowiedzi",
        "body": "<p>Jako {rola} chcę {cel}, aby {korzyść}.</p>",
        "acceptance_criteria": ["Kryterium."],
    }
    check = owner.post(f"/projects/{project['id']}/story-check", 200, json=body).json()
    item = next(i for i in check["checklist"] if i["code"] == "placeholders")
    assert not item["ok"] and item["label"] == "Uzupełnione pola w klamrach"
    assert "{cel}" in item["problem"]


# ---------------------------------------------------------------- nr 12 i usprawnienie: Historia


def test_historia_szuka_w_calym_dzienniku_i_filtruje_projekt(owner, workspace, team, project, make_artifact):
    for i in range(1, 30):
        make_artifact(f"A-{i:02d}", type="story")
    c02 = make_artifact("C-02", type="rule")
    other = owner.post(
        f"/workspaces/{workspace['id']}/projects", 201, json={"key": "HIPO", "name": "Hipoteka", "team_id": team["id"]}
    ).json()
    owner.post(
        f"/projects/{other['id']}/artifacts",
        201,
        json={"type": "rule", "key": "H-R1", "title": "Reguła hipoteki", "body": "<p>Reguła C-02.</p>"},
    )
    url = f"/workspaces/{workspace['id']}/audit"
    # C-02 jest daleko poza pierwszą stroną (limit 5) — serwer i tak go znajduje.
    found = owner.get(f"{url}?limit=5&q=C-02", 200).json()
    assert [e["entity_id"] for e in found] == [c02["id"]]
    assert found[0]["summary"].startswith("Utworzono regułę C-02")  # bez mieszania języków („rule”)
    me = owner.get("/me", 200).json()["user"]
    assert len(owner.get(f"{url}?limit=200&actor_id={me['id']}", 200).json()) >= 30
    tomorrow = (date.today() + timedelta(days=2)).isoformat()
    assert owner.get(f"{url}?since={tomorrow}T00:00:00Z", 200).json() == []
    only_kred = owner.get(f"{url}?limit=200&project_id={project['id']}", 200).json()
    assert not any("hipoteki" in e["summary"] for e in only_kred)
    assert any("hipoteki" in e["summary"] for e in owner.get(f"{url}?limit=200", 200).json())


# ---------------------------------------------------------------- drobne: sprint, który się nie zaczął


def test_nie_mozna_zamknac_sprintu_ktory_sie_nie_zaczal(owner, project):
    start = date.today() + timedelta(days=7)
    sprint = owner.post(
        f"/projects/{project['id']}/sprints",
        201,
        json={"name": "Sprint 9", "starts_on": start.isoformat(), "ends_on": (start + timedelta(days=13)).isoformat()},
    ).json()
    r = owner.post(f"/sprints/{sprint['id']}/close", 409, json={"default_action": "move", "decisions": {}})
    assert "jeszcze się nie zaczął" in r.json()["detail"]


# ---------------------------------------------------------------- nr 16: ta sama storka z dwóch źródeł


def test_podobna_propozycja_z_innego_zrodla_jest_oznaczona(owner, project):
    from app.models import Proposal, ProposalKind, ProposalOrigin

    with SessionLocal.begin() as s:
        for ref, origin, title in (
            ("J-02", ProposalOrigin.integration, "Operat szacunkowy nieruchomości przed decyzją"),
            ("J-01", ProposalOrigin.integration, "Operat szacunkowy nieruchomości w decyzji"),
            ("J-03", ProposalOrigin.integration, "Zgoda na przetwarzanie danych"),
        ):
            s.add(
                Proposal(
                    origin=origin,
                    workspace_id=project["workspace_id"],
                    project_id=project["id"],
                    ref=ref,
                    kind=ProposalKind.new_artifact,
                    artifact_type="story",
                    payload={"title": title},
                    external_ref={"system": "jira", "external_id": f"HIPO-{ref}", "kind": "issue"},
                )
            )
    rows = {p["ref"]: p for p in owner.get(f"/projects/{project['id']}/proposals", 200).json()}
    assert [t["ref"] for t in rows["J-02"]["twins"]] == ["J-01"]
    assert [t["ref"] for t in rows["J-01"]["twins"]] == ["J-02"]
    assert rows["J-03"]["twins"] == []
