"""Analyst Workbench — aplikacja FastAPI."""

from fastapi import FastAPI
from sqlalchemy import text

from app.api.routes import artifacts, audit, projects, workspaces
from app.db import engine

API_PREFIX = "/api/v1"


def create_app() -> FastAPI:
    app = FastAPI(
        title="Analyst Workbench API",
        version="0.1.0",
        description=(
            "Żywy model wymagań: przestrzenie, projekty, procesy, artefakty z wersjami, relacje, "
            "aktualność (podejrzane powiązania), analiza wpływu i dziennik audytu."
        ),
    )

    @app.get("/health", tags=["System"], summary="Stan aplikacji i bazy danych")
    def health():
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        return {"status": "ok", "database": "ok"}

    for module in (workspaces, projects, artifacts, audit):
        app.include_router(module.router, prefix=API_PREFIX)
    return app


app = create_app()
