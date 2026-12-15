# Analyst Workbench — jeden obraz: zbudowany interfejs (React) serwowany przez backend (FastAPI).

# --- 1. Budowa interfejsu
FROM node:22-slim AS frontend
WORKDIR /frontend
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY frontend/ ./
RUN npm run build

# --- 2. Backend + zbudowany interfejs
FROM python:3.13-slim
RUN pip install --no-cache-dir uv==0.11.32
ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    PYTHONUNBUFFERED=1 \
    PATH="/app/.venv/bin:$PATH" \
    AWB_FRONTEND_DIST=/app/frontend_dist \
    AWB_SKILLS_DIR=/app/skills
WORKDIR /app

COPY backend/pyproject.toml backend/uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project

COPY backend/alembic.ini ./
COPY backend/alembic ./alembic
COPY backend/app ./app
# Skille operacji AI (prompt systemowy i schemat wyniku, ADR-19); transkrypty przykładowe są w app/integrations/mock_data.
COPY skills ./skills
COPY --from=frontend /frontend/dist ./frontend_dist

RUN useradd --create-home --uid 10001 awb && chown -R awb /app
USER awb

EXPOSE 8000
HEALTHCHECK --interval=15s --timeout=3s --start-period=10s \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/health')"

# Migracje przy starcie, potem serwer. Port z PORT (hostingi typu Render/Railway), domyślnie 8000.
CMD ["sh", "-c", "alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000} --proxy-headers"]
