"""Komunikaty walidacji wejścia: po polsku, biznesowe, bez wyrażeń regularnych."""


def test_project_key_accepts_underscore(owner, workspace):
    r = owner.post(f"/workspaces/{workspace['id']}/projects", 201, json={"key": "KART_ONLINE", "name": "Karty"})
    assert r.json()["key"] == "KART_ONLINE"


def test_project_key_error_is_business_message(owner, workspace):
    r = owner.post(f"/workspaces/{workspace['id']}/projects", 422, json={"key": "kart-1", "name": "Karty"})
    detail = r.json()["detail"]
    assert "Klucz" in detail and "wielkie litery" in detail
    assert "^" not in detail and "pattern" not in detail


def test_missing_and_short_fields_are_polish(owner, workspace):
    r = owner.post(f"/workspaces/{workspace['id']}/projects", 422, json={"key": "K"})
    detail = r.json()["detail"]
    assert "Pole „Nazwa” jest wymagane" in detail and "Pole „Klucz” jest za krótkie" in detail
