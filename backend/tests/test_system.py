"""Wersja systemu: jedno źródło prawdy, zgodne we wszystkich miejscach, widoczne w API."""

import json
import re
import tomllib
from pathlib import Path

from app import __version__

ROOT = Path(__file__).resolve().parents[2]


def test_version_is_consistent_everywhere():
    pyproject = tomllib.loads((ROOT / "backend/pyproject.toml").read_text())["project"]["version"]
    package = json.loads((ROOT / "frontend/package.json").read_text())["version"]
    changelog = re.search(r"^## (\d+\.\d+\.\d+)", (ROOT / "CHANGELOG.md").read_text(), re.M).group(1)
    assert __version__ == pyproject == package == changelog


def test_system_info(client):
    info = client.get("/api/v1/system").json()
    assert info["name"] == "Analyst Workbench"
    assert info["version"] == __version__
    assert info["started_at"]
