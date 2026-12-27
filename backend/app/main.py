"""Analyst Workbench — aplikacja FastAPI (API + serwowanie zbudowanego interfejsu)."""

import base64
import binascii
import logging
import secrets
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, PlainTextResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import select, text

from app import __version__
from app.api.errors import add_conflict_handlers, add_validation_handler
from app.api.routes import (
    ai,
    ai_actions,
    artifacts,
    audit,
    deletion,
    graph,
    integrations,
    planning,
    projects,
    proposals,
    sources,
    story_ai,
    story_templates,
    teams,
    users,
    workflow,
    workspaces,
)
from app.config import get_settings
from app.db import SessionLocal, engine, utcnow
from app.models import Membership, User, Workspace
from app.schemas import AuthInfo, DevUserOut, SystemInfo

API_PREFIX = "/api/v1"


def _configure_logging() -> None:
    """Komunikaty aplikacji (np. wątku AI) na stderr — widoczne w logach hostingu (Render) obok logów uvicorna."""
    app_log = logging.getLogger("app")
    if not app_log.handlers:
        handler = logging.StreamHandler()
        handler.setFormatter(logging.Formatter("%(levelname)s:     %(name)s: %(message)s"))
        app_log.addHandler(handler)
        app_log.setLevel(logging.INFO)
        app_log.propagate = False


_configure_logging()


@asynccontextmanager
async def lifespan(_: FastAPI):
    settings = get_settings()
    if settings.seed_on_start:
        from app.seed.kredyt import seed

        with SessionLocal.begin() as session:
            seed(session)
    worker = None
    if settings.ai_worker:
        from app.ai.worker import Worker

        worker = Worker()
        worker.start()
    yield
    if worker:
        worker.stop()


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title="Analyst Workbench API",
        version=__version__,
        description=(
            "Żywy model wymagań: przestrzenie, projekty, procesy, artefakty z wersjami, relacje, "
            "aktualność (podejrzane powiązania), analiza wpływu i dziennik audytu."
        ),
        lifespan=lifespan,
    )

    add_validation_handler(app)
    add_conflict_handlers(app)

    @app.get("/health", tags=["System"], summary="Stan aplikacji i bazy danych")
    def health():
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        return {"status": "ok", "database": "ok"}

    started_at = utcnow()

    @app.get(f"{API_PREFIX}/system", response_model=SystemInfo, tags=["System"], summary="Nazwa i wersja systemu")
    def system_info():
        commit = settings.build_commit[:7] if settings.build_commit else None
        return SystemInfo(
            name="Analyst Workbench",
            version=__version__,
            environment=settings.environment,
            commit=commit,
            started_at=started_at,
        )

    @app.get(f"{API_PREFIX}/auth/info", response_model=AuthInfo, tags=["System"], summary="Tryb uwierzytelniania")
    def auth_info():
        dev = settings.auth_mode == "dev"
        return AuthInfo(mode=settings.auth_mode, dev_user_email=settings.dev_user_email if dev else None)

    @app.get(
        f"{API_PREFIX}/auth/dev-users",
        response_model=list[DevUserOut],
        tags=["System"],
        summary="Użytkownicy do przełącznika w trybie deweloperskim",
    )
    def dev_users():
        if settings.auth_mode != "dev":
            raise HTTPException(404)
        with SessionLocal() as session:
            # Dostęp: członkostwo w aktywnej przestrzeni (z zespołów jej projektów) albo rola administratora.
            with_access = set(
                session.scalars(
                    select(Membership.user_id)
                    .join(Workspace, Workspace.id == Membership.workspace_id)
                    .where(Workspace.archived.is_(False))
                )
            )
            users = session.scalars(select(User).where(User.is_active).order_by(User.display_name)).all()
            return [
                DevUserOut.model_validate(u).model_copy(update={"has_access": u.is_admin or u.id in with_access})
                for u in users
            ]

    for module in (
        workspaces,
        teams,
        projects,
        artifacts,
        workflow,
        graph,
        audit,
        integrations,
        sources,
        proposals,
        ai,
        story_templates,
        story_ai,
        ai_actions,
        planning,
        users,
        deletion,
    ):
        app.include_router(module.router, prefix=API_PREFIX)

    _mount_frontend(app, Path(settings.frontend_dist))
    if settings.demo_password or settings.guest_password:
        _add_demo_guard(app, settings.demo_password, settings.guest_password)
    return app


def _add_demo_guard(app: FastAPI, password: str | None, guest_password: str | None) -> None:
    """Hasło do wersji demonstracyjnej (HTTP Basic) na wszystko poza /health (sprawdzanym przez hosting).

    Hasło demo działa z dowolną nazwą użytkownika, hasło gościa tylko z loginem „guest”.
    """

    def matches(given: str, expected: str | None) -> bool:
        return bool(expected) and secrets.compare_digest(given.encode(), expected.encode())

    def authorized(header: str | None) -> bool:
        if not header or not header.startswith("Basic "):
            return False
        try:
            login, _, given = base64.b64decode(header[6:]).decode("utf-8").partition(":")
        except (binascii.Error, UnicodeDecodeError):
            return False
        return matches(given, password) or (login.strip().lower() == "guest" and matches(given, guest_password))

    @app.middleware("http")
    async def demo_guard(request: Request, call_next):
        if request.url.path == "/health" or authorized(request.headers.get("authorization")):
            return await call_next(request)
        return PlainTextResponse(
            "Wersja demonstracyjna Analyst Workbench — podaj hasło.",
            status_code=401,
            headers={"WWW-Authenticate": 'Basic realm="Analyst Workbench (demo)", charset="UTF-8"'},
        )


def _mount_frontend(app: FastAPI, dist: Path) -> None:
    """Pliki interfejsu + powrót do index.html dla ścieżek aplikacji (routing po stronie przeglądarki)."""
    index = dist / "index.html"
    if not index.is_file():
        return
    app.mount("/assets", StaticFiles(directory=dist / "assets"), name="assets")

    @app.get("/{path:path}", include_in_schema=False)
    def spa(path: str):
        if path.startswith(("api/", "docs", "openapi.json", "redoc", "health")):
            raise HTTPException(404)
        candidate = (dist / path).resolve()
        if path and candidate.is_file() and dist.resolve() in candidate.parents:
            return FileResponse(candidate)
        return FileResponse(index)


app = create_app()
