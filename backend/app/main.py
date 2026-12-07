"""Analyst Workbench — aplikacja FastAPI (API + serwowanie zbudowanego interfejsu)."""

from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import select, text

from app.api.routes import artifacts, audit, projects, workspaces
from app.config import get_settings
from app.db import SessionLocal, engine
from app.models import User
from app.schemas import AuthInfo, UserOut

API_PREFIX = "/api/v1"


@asynccontextmanager
async def lifespan(_: FastAPI):
    if get_settings().seed_on_start:
        from app.seed.kredyt import seed

        with SessionLocal.begin() as session:
            seed(session)
    yield


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title="Analyst Workbench API",
        version="0.2.0",
        description=(
            "Żywy model wymagań: przestrzenie, projekty, procesy, artefakty z wersjami, relacje, "
            "aktualność (podejrzane powiązania), analiza wpływu i dziennik audytu."
        ),
        lifespan=lifespan,
    )

    @app.get("/health", tags=["System"], summary="Stan aplikacji i bazy danych")
    def health():
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        return {"status": "ok", "database": "ok"}

    @app.get(f"{API_PREFIX}/auth/info", response_model=AuthInfo, tags=["System"], summary="Tryb uwierzytelniania")
    def auth_info():
        dev = settings.auth_mode == "dev"
        return AuthInfo(mode=settings.auth_mode, dev_user_email=settings.dev_user_email if dev else None)

    @app.get(
        f"{API_PREFIX}/auth/dev-users",
        response_model=list[UserOut],
        tags=["System"],
        summary="Użytkownicy do przełącznika w trybie deweloperskim",
    )
    def dev_users():
        if settings.auth_mode != "dev":
            raise HTTPException(404)
        with SessionLocal() as session:
            return session.scalars(select(User).where(User.is_active).order_by(User.display_name)).all()

    for module in (workspaces, projects, artifacts, audit):
        app.include_router(module.router, prefix=API_PREFIX)

    _mount_frontend(app, Path(settings.frontend_dist))
    return app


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
