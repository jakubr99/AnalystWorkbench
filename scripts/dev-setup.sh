#!/usr/bin/env bash
# Przygotowanie środowiska deweloperskiego: PostgreSQL 16 + pgvector, rola i bazy awb/awb_test,
# zależności backendu (uv) i frontu (npm). Skrypt jest idempotentny — kolejne uruchomienie
# tylko sprawdza stan i kończy się w kilka sekund.
#
# Użycie: scripts/dev-setup.sh [--quiet]
# W sesji Claude Code w chmurze uruchamia go hook SessionStart (.claude/settings.json).
set -uo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
QUIET="${1:-}"
FAILED=0

say() { [ "$QUIET" = "--quiet" ] || echo "dev-setup: $*"; }
warn() { echo "dev-setup: UWAGA — $*" >&2; FAILED=1; }

as_postgres() {
  if [ "$(id -u)" = "0" ]; then su postgres -c "$1"; else sudo -u postgres sh -c "$1"; fi
}

# 1. PostgreSQL
if command -v pg_ctlcluster >/dev/null 2>&1; then
  if ! pg_lsclusters 2>/dev/null | grep -q "16 *main .*online"; then
    if [ ! -e /usr/share/postgresql/16/extension/vector.control ]; then
      say "instaluję pgvector"
      (apt-get install -y -q postgresql-16-pgvector >/dev/null 2>&1) || warn "nie udało się zainstalować pgvector"
    fi
    say "uruchamiam PostgreSQL 16"
    pg_ctlcluster 16 main start >/dev/null 2>&1 || warn "PostgreSQL się nie uruchomił"
  fi
  if pg_lsclusters 2>/dev/null | grep -q "16 *main .*online"; then
    if ! as_postgres "psql -tAc \"SELECT 1 FROM pg_roles WHERE rolname='awb'\"" | grep -q 1; then
      say "tworzę rolę awb"
      as_postgres "psql -qc \"CREATE ROLE awb LOGIN PASSWORD 'awb' CREATEDB\"" || warn "brak roli awb"
    fi
    for db in awb awb_test; do
      if ! as_postgres "psql -tAc \"SELECT 1 FROM pg_database WHERE datname='$db'\"" | grep -q 1; then
        say "tworzę bazę $db"
        as_postgres "psql -qc \"CREATE DATABASE $db OWNER awb\"" || warn "brak bazy $db"
      fi
      as_postgres "psql -q -d $db -c 'CREATE EXTENSION IF NOT EXISTS vector'" >/dev/null 2>&1 \
        || warn "brak rozszerzenia vector w bazie $db"
    done
  fi
else
  say "brak pg_ctlcluster — pomijam bazę (użyj docker compose up db)"
fi

# 2. Backend
if command -v uv >/dev/null 2>&1; then
  (cd "$ROOT/backend" && uv sync --frozen -q) || warn "uv sync nie przeszedł"
else
  warn "brak uv — zależności backendu niezainstalowane"
fi

# 3. Front — npm ci tylko gdy node_modules nie odpowiada package-lock.json
if command -v npm >/dev/null 2>&1; then
  stamp="$ROOT/frontend/node_modules/.package-lock.json"
  if [ ! -f "$stamp" ] || [ "$ROOT/frontend/package-lock.json" -nt "$stamp" ]; then
    say "instaluję zależności frontu (npm ci)"
    (cd "$ROOT/frontend" && NPM_CONFIG_UPDATE_NOTIFIER=false npm ci --no-audit --no-fund --loglevel=error >/dev/null) || warn "npm ci nie przeszedł"
  fi
else
  warn "brak npm — zależności frontu niezainstalowane"
fi

if [ "$FAILED" = "0" ]; then say "środowisko gotowe"; fi
# Hook SessionStart nie może blokować sesji — zawsze kończymy kodem 0, a problemy są wypisane wyżej.
exit 0
