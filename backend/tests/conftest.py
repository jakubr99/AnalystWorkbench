"""Testy działają na prawdziwym PostgreSQL (baza testowa), z migracjami Alembic — jak produkcja."""

import os

os.environ.setdefault("AWB_DATABASE_URL", "postgresql+psycopg://awb:awb@localhost:5432/awb_test")
os.environ["AWB_ENVIRONMENT"] = "test"
os.environ["AWB_AUTH_MODE"] = "dev"
# Symulacja integracji bez opóźnień i losowych awarii — testy mają być szybkie i powtarzalne.
os.environ["AWB_INTEGRATIONS_MOCK_LATENCY_MS"] = "0"
os.environ["AWB_INTEGRATIONS_MOCK_FAILURE_RATE"] = "0"
# Operacje AI w testach wykonuje test (run_next_operation), nie wątek w tle; dostawca: symulacja.
os.environ["AWB_AI_WORKER"] = "false"
os.environ["AWB_AI_PROVIDER"] = "simulated"
# Testy zakładają puste źródła po załadowaniu danych przykładowych; demo z przetworzonymi transkryptami włącza test.
os.environ["AWB_SEED_AI_DEMO"] = "false"
# Właściciel w testach jest też administratorem systemu (tworzy przestrzeń, projekt i proces w fixture'ach).
os.environ["AWB_ADMIN_EMAILS"] = '["wlasciciel@bank.example.com"]'

import pytest  # noqa: E402
from alembic.config import Config  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import text  # noqa: E402

from alembic import command  # noqa: E402
from app.db import engine  # noqa: E402
from app.main import app  # noqa: E402

BACKEND_DIR = os.path.dirname(os.path.dirname(__file__))


@pytest.fixture(scope="session", autouse=True)
def _migrated_database():
    cfg = Config(os.path.join(BACKEND_DIR, "alembic.ini"))
    cfg.set_main_option("script_location", os.path.join(BACKEND_DIR, "alembic"))
    command.downgrade(cfg, "base")
    command.upgrade(cfg, "head")
    yield


@pytest.fixture(autouse=True)
def _clean_tables():
    yield
    with engine.begin() as conn:
        tables = conn.execute(
            text("SELECT tablename FROM pg_tables WHERE schemaname='public' AND tablename <> 'alembic_version'")
        ).scalars()
        conn.execute(text(f"TRUNCATE {', '.join(tables)} RESTART IDENTITY CASCADE"))


def ensure_user(email: str, display_name: str | None = None) -> None:
    """Konto w katalogu użytkowników (ADR-32: konta zakłada administrator) — testy wołają API w imieniu wielu osób."""
    with engine.begin() as conn:
        conn.execute(
            text(
                "INSERT INTO users (id, email, display_name, is_active, is_admin, created_at) "
                "VALUES (gen_random_uuid(), :e, :n, true, false, now()) ON CONFLICT (email) DO NOTHING"
            ),
            {"e": email.strip().lower(), "n": display_name or email.split("@")[0]},
        )


class Api:
    """Klient API w imieniu konkretnego użytkownika (tryb uwierzytelniania dev)."""

    def __init__(self, client: TestClient, email: str):
        self.client, self.headers = client, {"X-User-Email": email}
        ensure_user(email)

    def __getattr__(self, method):
        def call(path, expected=None, **kw):
            resp = getattr(self.client, method)("/api/v1" + path, headers=self.headers, **kw)
            if expected is not None:
                assert resp.status_code == expected, resp.text
            return resp

        return call


@pytest.fixture
def client():
    with TestClient(app) as c:
        yield c


@pytest.fixture
def owner(client):
    return Api(client, "wlasciciel@bank.example.com")


@pytest.fixture
def as_user(client):
    return lambda email: Api(client, email)


@pytest.fixture
def workspace(owner):
    return owner.post("/workspaces", 201, json={"name": "Kredyty detaliczne", "slug": "kredyty"}).json()


@pytest.fixture
def team(owner):
    """Zespół projektu (ADR-18) z właścicielem jako liderem — daje mu dostęp do przestrzeni projektu."""
    leader = {"email": "wlasciciel@bank.example.com"}
    return owner.post("/teams", 201, json={"name": "Zespół kredytów", "leader": leader}).json()


@pytest.fixture
def add_member(owner, team):
    """Dodaje osobę do zespołu projektu z daną rolą."""

    def add(email, role, *, by=None, expected=200):
        ensure_user(email)
        return (by or owner).put(f"/teams/{team['id']}/members", expected, json={"email": email, "role": role})

    return add


@pytest.fixture
def project(owner, workspace, team):
    return owner.post(
        f"/workspaces/{workspace['id']}/projects",
        201,
        json={"key": "KRED", "name": "Cyfrowy kredyt gotówkowy", "team_id": team["id"]},
    ).json()


@pytest.fixture
def process(owner, project):
    steps = [{"code": f"S{i}", "name": n} for i, n in enumerate(["Identyfikacja", "Zgody", "Scoring"], 1)]
    return owner.post(
        f"/projects/{project['id']}/processes", 201, json={"name": "Wniosek kredytowy online", "steps": steps}
    ).json()


@pytest.fixture
def make_artifact(owner, project):
    def make(key, type="story", title=None, **extra):
        body = {"type": type, "key": key, "title": title or f"Artefakt {key}", **extra}
        if type == "story" and "body" not in extra and "attributes" not in extra:
            # minimum storki bez szablonu (iteracja 9) — inaczej nie da się jej przekazać do weryfikacji
            body["body"] = f"Jako analityk chcę sprawdzić {key}, aby test przeszedł."
            body["attributes"] = {"acceptance_criteria": ["Przykładowe kryterium."]}
        return owner.post(f"/projects/{project['id']}/artifacts", 201, json=body).json()

    return make
