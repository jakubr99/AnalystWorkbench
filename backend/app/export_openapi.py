"""Zapis schematu OpenAPI do pliku — źródło typów TypeScript dla frontendu.

Użycie:  uv run python -m app.export_openapi ../frontend/src/api/openapi.json
"""

import json
import sys
from pathlib import Path

from app.main import create_app

if __name__ == "__main__":
    out = Path(sys.argv[1] if len(sys.argv) > 1 else "openapi.json")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(create_app().openapi(), ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Zapisano {out}")
