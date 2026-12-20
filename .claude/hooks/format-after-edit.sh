#!/usr/bin/env bash
# Hook PostToolUse (Edit/Write): formatuje właśnie zmieniony plik, żeby CI nie odrzucało PR za lint.
#   *.py w backend/          → ruff format + ruff check --fix (tylko poprawki bezpieczne)
#   *.ts, *.tsx w frontend/  → eslint --fix (bez wygenerowanego src/api/schema.ts)
# Nie blokuje pracy: zawsze kończy się kodem 0; błędy, których nie da się poprawić, wypisuje.
set -uo pipefail
ROOT="${CLAUDE_PROJECT_DIR:-$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)}"
file="$(python3 -c 'import json,sys; d=json.load(sys.stdin); print((d.get("tool_input") or {}).get("file_path",""))' 2>/dev/null)"
[ -n "$file" ] && [ -f "$file" ] || exit 0
rel="${file#"$ROOT"/}"

case "$rel" in
  backend/*.py)
    cd "$ROOT/backend" || exit 0
    p="${rel#backend/}"
    uv run -q ruff format -q "$p" >/dev/null 2>&1
    uv run -q ruff check -q --fix "$p" 1>&2 || true
    ;;
  frontend/src/api/schema.ts) ;;
  frontend/*.ts | frontend/*.tsx)
    cd "$ROOT/frontend" || exit 0
    [ -d node_modules ] || exit 0
    npx --no-install eslint --fix "${rel#frontend/}" 1>&2 || true
    ;;
esac
exit 0
