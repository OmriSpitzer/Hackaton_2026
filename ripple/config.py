"""Runtime settings for the Adva HTTP wrapper, loaded from .env."""

from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

PACKAGE_ROOT = Path(__file__).resolve().parent
REPO_ROOT = PACKAGE_ROOT.parent

load_dotenv(PACKAGE_ROOT / ".env")


def _resolve_path(name: str, default: Path) -> Path:
    value = os.getenv(name)
    if not value:
        return default
    candidate = Path(value)
    if candidate.is_absolute():
        return candidate
    repo_candidate = REPO_ROOT / candidate
    if repo_candidate.exists():
        return repo_candidate
    package_candidate = PACKAGE_ROOT / candidate
    if package_candidate.exists():
        return package_candidate
    return candidate


CONFIG = {
    "app_name": os.getenv("RIPPLE_APP_NAME") or "Adva",
    "host": os.getenv("RIPPLE_HOST") or "127.0.0.1",
    "port": int(os.getenv("RIPPLE_PORT") or "8765"),
    "graph_path": _resolve_path(
        "RIPPLE_GRAPH_PATH",
        PACKAGE_ROOT / "data" / "graph" / "nahariya_2020.json",
    ),
    "examples_dir": _resolve_path(
        "RIPPLE_EXAMPLES_DIR",
        PACKAGE_ROOT / "data" / "examples",
    ),
    "sources_path": _resolve_path(
        "RIPPLE_SOURCES_PATH",
        PACKAGE_ROOT / "data" / "sources.json",
    ),
    "fade_threshold": float(os.getenv("RIPPLE_FADE_THRESHOLD") or "0.15"),
}
