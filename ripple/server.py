"""Thin HTTP wrapper over the Adva public API."""

from __future__ import annotations

import json
import sys
from dataclasses import asdict
from datetime import datetime
from pathlib import Path
from typing import Any

from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, JSONResponse

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from ripple.api import load_adva
from ripple.api_types import Drop
from ripple.config import CONFIG
from ripple.inventory.coverage import build_coverage

DEMO = Path(__file__).resolve().parent / "demo" / "index.html"
GRAPH_VIEW = Path(__file__).resolve().parent / "demo" / "graph.html"
CATALOG_VIEW = Path(__file__).resolve().parent / "demo" / "catalog.html"
ADVA = load_adva(
    graph_path=str(CONFIG["graph_path"]),
    examples_dir=str(CONFIG["examples_dir"]),
    sources_path=str(CONFIG["sources_path"]),
)

app = FastAPI(title=CONFIG["app_name"])


def _html(path: Path) -> FileResponse:
    return FileResponse(path, media_type="text/html; charset=utf-8")


def _error(exc: Exception) -> JSONResponse:
    return JSONResponse({"error": str(exc)}, status_code=400)


async def _read_json(request: Request) -> dict[str, Any]:
    body = await request.body()
    if not body:
        return {}
    payload = json.loads(body.decode("utf-8"))
    return payload if isinstance(payload, dict) else {}


@app.get("/")
@app.get("/demo")
def demo_page() -> FileResponse:
    return _html(DEMO)


@app.get("/graph")
def graph_page() -> FileResponse:
    return _html(GRAPH_VIEW)


@app.get("/catalog")
def catalog_page() -> FileResponse:
    return _html(CATALOG_VIEW)


@app.get("/api/coverage")
def coverage() -> dict[str, Any]:
    return build_coverage(ADVA.list_nodes(), ADVA.graph.list_edges())


@app.get("/api/nodes")
def nodes() -> list[dict[str, Any]]:
    return [asdict(node) for node in ADVA.list_nodes()]


@app.get("/api/graph")
def graph() -> dict[str, Any]:
    return {
        "graph_id": ADVA.graph.graph_id,
        "title": ADVA.graph.title,
        "nodes": [asdict(node) for node in ADVA.list_nodes()],
        "edges": [asdict(edge) for edge in ADVA.graph.list_edges()],
    }


@app.post("/api/drop")
async def drop(request: Request):
    payload = await _read_json(request)
    try:
        stamp = payload.get("timestamp") or payload.get("time") or datetime.now().isoformat()
        event = Drop(
            node_id=payload["node_id"],
            timestamp=datetime.fromisoformat(stamp),
            source=payload.get("source", "http"),
            severity=payload.get("severity"),
            confidence=payload.get("confidence", 1.0),
        )
        fade_threshold = payload.get("fade_threshold", CONFIG["fade_threshold"])
        alerts = ADVA.drop(event, fade_threshold=fade_threshold)
        return [asdict(alert) for alert in alerts]
    except Exception as exc:  # noqa: BLE001 - demo server returns the error text
        return _error(exc)


@app.post("/api/calm")
async def calm(request: Request):
    payload = await _read_json(request)
    try:
        ADVA.mark_calm(payload["node_id"], datetime.fromisoformat(payload["timestamp"]))
        return {"ok": True}
    except Exception as exc:  # noqa: BLE001 - demo server returns the error text
        return _error(exc)


@app.post("/api/replay")
async def replay(request: Request):
    payload = await _read_json(request)
    try:
        result = ADVA.replay_case(
            payload.get("case_id", "nahariya_2020_01_08"),
            fade_threshold=payload.get("fade_threshold", CONFIG["fade_threshold"]),
            seed_first_drop_only=payload.get("seed_first_drop_only", True),
        )
        return asdict(result)
    except Exception as exc:  # noqa: BLE001 - demo server returns the error text
        return _error(exc)


def main() -> None:
    import uvicorn

    print(f"Adva demo: http://{CONFIG['host']}:{CONFIG['port']}/")
    uvicorn.run(app, host=CONFIG["host"], port=CONFIG["port"])


if __name__ == "__main__":
    main()
