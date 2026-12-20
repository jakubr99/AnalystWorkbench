"""Poprawki z przeglądu 0.12.0: szablon wymaga tylko tego, co widać w szkielecie (uwaga 1), historia synchronizacji
z zakresem różnic (uwaga 7), zużycie AI „od początku” (uwaga 9)."""

from .test_integrations import _links, story  # noqa: F401 — fixture storki zatwierdzonej

TEMPLATE = {
    "name": "testowy szablon",
    "body": "<p>Opis: {kontekst}</p><h2>Produkt</h2><p>{cecha produktu}</p>",
    "required_sections": ["Produkt"],
    "criteria": [],
    "min_criteria": 1,
    "require_negative": False,
    "require_story_form": False,
}


def test_gotowosc_sprawdza_tylko_wymagania_wybranego_szablonu(owner, workspace, project):
    """Uwaga 1: szablon z polami {kontekst} i {cecha produktu} — Gotowość nie wymaga formy, scenariusza negatywnego
    ani sekcji „Kontekst”, których ten szablon nie ma."""
    t = owner.post(f"/workspaces/{workspace['id']}/story-templates", 201, json=TEMPLATE).json()
    check = owner.post(
        f"/projects/{project['id']}/story-check",
        200,
        json={"template_id": t["id"], "title": "Test", "body": TEMPLATE["body"], "acceptance_criteria": []},
    ).json()
    assert check["template_name"] == "testowy szablon"
    labels = [i["label"] for i in check["checklist"]]
    assert labels == ["Kryteria akceptacji (co najmniej 1)", "Sekcja „Produkt”", "Uzupełnione pola szablonu"]
    fields = next(i for i in check["checklist"] if i["code"] == "placeholders")
    assert "{cecha produktu}, {kontekst}" in fields["problem"]

    filled = "<p>Opis: wniosek online</p><h2>Produkt</h2><p>Kredyt gotówkowy do 80 000 zł na 60 miesięcy.</p>"
    check = owner.post(
        f"/projects/{project['id']}/story-check",
        200,
        json={"template_id": t["id"], "title": "Test", "body": filled, "acceptance_criteria": ["Kwota do 80 000 zł."]},
    ).json()
    assert check["ready_for_review"] is True


def test_wymagana_sekcja_musi_byc_w_szkielecie(owner, workspace, project):
    """Uwaga 1: wymaganie sekcji, której nie ma w szkielecie, było niewidoczne dla analityka — teraz zapis odmawia."""
    url = f"/workspaces/{workspace['id']}/story-templates"
    resp = owner.post(url, 422, json={**TEMPLATE, "required_sections": ["Kontekst"]})
    assert "„Kontekst” nie występuje w szkielecie" in resp.json()["detail"]
    t = owner.post(url, 201, json=TEMPLATE).json()
    # Usunięcie nagłówka ze szkieletu przy nadal wymaganej sekcji — odmowa; razem ze zdjęciem wymagania — zgoda.
    owner.patch(f"/story-templates/{t['id']}", 422, json={"body": "<p>{kontekst}</p>"})
    owner.patch(f"/story-templates/{t['id']}", 200, json={"body": "<p>{kontekst}</p>", "required_sections": []})
    # Szablon bez szkieletu może wymagać dowolnych sekcji (sekcje pisze analityk).
    owner.post(url, 201, json={**TEMPLATE, "name": "bez szkieletu", "body": None, "required_sections": ["Kontekst"]})


def test_historia_synchronizacji_zachowuje_zakres_roznic(owner, project, story):  # noqa: F811
    """Uwaga 7: po synchronizacji różnice znikają ze stanu, ale zostają w historii powiązania."""
    owner.post(f"/artifacts/{story['id']}/integrations/jira/push", 200, json={})
    [link] = _links(owner, project)
    assert [e["action"] for e in link["history"]] == ["integration.pushed"]
    assert link["history"][0]["diff"] == [] and link["history"][0]["actor"]

    owner.post(
        f"/projects/{project['id']}/integrations/jira/simulation/remote-change", 200, json={"external_id": "KRED-150"}
    )
    pulled = owner.post(f"/integrations/links/{link['id']}/pull", 200, json={}).json()
    assert pulled["sync_status"] == "synced" and pulled["diff"] == []
    last = pulled["history"][0]
    assert last["action"] == "integration.pulled" and last["label"] == "przyjęto zmiany do AWB"
    assert "Dokument tożsamości" in last["diff"][0]["remote"]
    [link] = _links(owner, project)
    assert [e["action"] for e in link["history"]] == ["integration.pulled", "integration.pushed"]

    # Ponowne powiązanie tego samego zgłoszenia nie dziedziczy historii poprzedniego powiązania.
    owner.delete(f"/integrations/links/{link['id']}", 204)
    owner.post(
        f"/projects/{project['id']}/integrations/jira/items/KRED-150/link", 201, json={"artifact_id": story["id"]}
    )
    [link] = _links(owner, project)
    assert [e["action"] for e in link["history"]] == ["integration.linked"]


def test_zuzycie_ai_od_poczatku(owner, project):
    """Uwaga 9: okres „od początku” (days=0) liczy od założenia projektu."""
    data = owner.get(f"/projects/{project['id']}/ai-usage?days=0", 200).json()
    assert data["days"] == 0 and data["since"] == project["created_at"]
    owner.get(f"/projects/{project['id']}/ai-usage?days=-1", 422)


ANNA = "anna@bank.example.com"
JAN = "jan@bank.example.com"
REPEATED = "Numer PESEL jest walidowany (11 cyfr, suma kontrolna)."


def test_lider_procesu_ma_uprawnienia_tylko_w_swoim_procesie(owner, as_user, workspace, project, process, add_member):
    """Uwaga 11 / ADR-28: lider procesu nie staje się liderem zespołu — jego uprawnienia dotyczą tylko jego procesu."""
    other = owner.post(
        f"/projects/{project['id']}/processes",
        201,
        json={"name": "Testowy proces", "steps": [{"code": "S1", "name": "X"}]},
    ).json()
    anna_id = add_member(ANNA, "analyst").json()["user"]["id"]
    add_member(JAN, "analyst")
    owner.put(f"/processes/{other['id']}/lead", 200, json={"user_id": anna_id})
    anna = as_user(ANNA)

    # rola w przestrzeni bez zmian — analityk, nie lider zespołu
    roles = {m["user"]["email"]: m["role"] for m in owner.get(f"/workspaces/{workspace['id']}/members", 200).json()}
    assert roles[ANNA] == "analyst"
    last = owner.get(f"/workspaces/{workspace['id']}/audit?action=process", 200).json()[0]
    assert "Testowy proces" in last["summary"] and "→" not in last["summary"]

    # kroki: swój proces tak, cudzy nie
    anna.post(f"/processes/{other['id']}/steps", 201, json={"code": "S2", "name": "Nowy krok"})
    anna.post(f"/processes/{process['id']}/steps", 403, json={"code": "S9", "name": "X"})
    # uprawnienia lidera zespołu (skład zespołu, szablony, lider procesu, Zużycie AI) — nie
    team_id = project["team"]["id"]
    anna.put(f"/teams/{team_id}/members", 403, json={"email": JAN, "role": "contributor"})
    anna.post(f"/workspaces/{workspace['id']}/story-templates", 403, json=TEMPLATE)
    anna.put(f"/processes/{process['id']}/lead", 403, json={"user_id": anna_id})
    anna.get(f"/projects/{project['id']}/ai-usage", 403)

    # kandydaci do biblioteki: lider procesu widzi te ze storek swojego procesu, inny analityk — nie
    step = other["steps"][0]["id"]
    for key in ("B-01", "B-02"):
        owner.post(
            f"/projects/{project['id']}/artifacts",
            201,
            json={
                "type": "story",
                "key": key,
                "title": f"Storka {key}",
                "body": "<p>Jako klient chcę złożyć wniosek, aby dostać kredyt.</p>",
                "attributes": {"acceptance_criteria": [REPEATED]},
                "step_id": step,
            },
        )
    url = f"/projects/{project['id']}/reuse-candidates"
    assert any(c["kind"] == "repeated" for c in owner.get(url, 200).json())
    assert any(c["kind"] == "repeated" for c in anna.get(url, 200).json())
    assert not any(c["kind"] == "repeated" for c in as_user(JAN).get(url, 200).json())


def test_okres_zuzycia_nie_siega_przed_zalozenie_projektu(owner, project):
    """Projekt młodszy niż 7/30/90 dni: „od” to data założenia, nie data sprzed istnienia projektu."""
    for days in (7, 30, 90):
        data = owner.get(f"/projects/{project['id']}/ai-usage?days={days}", 200).json()
        assert data["since"] == project["created_at"]
