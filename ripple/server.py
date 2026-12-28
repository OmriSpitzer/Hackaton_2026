"""Thin HTTP wrapper over the Adva public API."""

from __future__ import annotations

import json
import sys
from dataclasses import asdict, is_dataclass
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from ripple.algo.replay import load_case
from ripple.api import DEFAULT_GRAPH, load_adva
from ripple.api_types import Drop
from ripple.inventory.coverage import build_coverage

HOST = "127.0.0.1"
PORT = 8765
DEMO = Path(__file__).resolve().parent / "demo" / "index.html"
GRAPH_VIEW = Path(__file__).resolve().parent / "demo" / "graph.html"
CATALOG_VIEW = Path(__file__).resolve().parent / "demo" / "catalog.html"
COMPARE_VIEW = Path(__file__).resolve().parent / "demo" / "compare.html"
COMBINED_GRAPH = Path(__file__).resolve().parent / "data" / "graph" / "nahariya_ashkelon.json"
ADVA = load_adva(str(COMBINED_GRAPH if COMBINED_GRAPH.exists() else DEFAULT_GRAPH))


def list_cases() -> list[dict]:
    index = json.loads((ADVA.examples_dir / "index.json").read_text(encoding="utf-8"))
    cases = []
    for entry in index["cases"]:
        case = load_case(ADVA.examples_dir, entry["case_id"])
        drop_id = case.get("first_drop", {}).get("node_id")
        cases.append(
            {
                "case_id": case["case_id"],
                "title": case.get("title", case["case_id"]),
                "place": case.get("place"),
                "date_start": case.get("date_start"),
                "first_drop_id": drop_id,
                "replayable": bool(drop_id and ADVA.graph.has_node(drop_id)),
            }
        )
    return cases


def _json_default(value):
    if isinstance(value, datetime):
        return value.isoformat()
    if is_dataclass(value):
        return asdict(value)
    if isinstance(value, tuple):
        return list(value)
    raise TypeError(type(value))


def _read_json(handler: BaseHTTPRequestHandler) -> dict:
    length = int(handler.headers.get("Content-Length", "0"))
    if length == 0:
        return {}
    return json.loads(handler.rfile.read(length).decode("utf-8"))


class Handler(BaseHTTPRequestHandler):
    def _send(self, code: int, payload, content_type: str = "application/json") -> None:
        if content_type == "application/json":
            body = json.dumps(payload, default=_json_default, ensure_ascii=False).encode("utf-8")
        else:
            body = payload if isinstance(payload, bytes) else str(payload).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        path = parsed.path
        query = parse_qs(parsed.query)
        if path in {"/", "/demo"}:
            self._send(200, DEMO.read_bytes(), "text/html; charset=utf-8")
            return
        if path == "/graph":
            self._send(200, GRAPH_VIEW.read_bytes(), "text/html; charset=utf-8")
            return
        if path == "/catalog":
            self._send(200, CATALOG_VIEW.read_bytes(), "text/html; charset=utf-8")
            return
        if path == "/compare":
            self._send(200, COMPARE_VIEW.read_bytes(), "text/html; charset=utf-8")
            return
        if path == "/api/coverage":
            self._send(
                200,
                build_coverage(
                    ADVA.list_nodes(),
                    ADVA.graph.list_edges(),
                    graph_id=ADVA.graph.graph_id,
                ),
            )
            return
        if path == "/api/nodes":
            self._send(200, [asdict(node) for node in ADVA.list_nodes()])
            return
        if path == "/api/graph":
            self._send(
                200,
                {
                    "graph_id": ADVA.graph.graph_id,
                    "title": ADVA.graph.title,
                    "nodes": [asdict(node) for node in ADVA.list_nodes()],
                    "edges": [asdict(edge) for edge in ADVA.graph.list_edges()],
                },
            )
            return
        if path == "/api/cases":
            self._send(200, list_cases())
            return
        if path == "/api/case":
            case_id = (query.get("case_id") or ["nahariya_2020_01_08"])[0]
            try:
                self._send(200, load_case(ADVA.examples_dir, case_id))
            except Exception as exc:  # noqa: BLE001 - demo server returns the error text
                self._send(400, {"error": str(exc)})
            return
        self._send(404, {"error": "not found"})

    def do_POST(self) -> None:
        path = urlparse(self.path).path
        payload = _read_json(self)
        try:
            if path == "/api/drop":
                stamp = payload.get("timestamp") or payload.get("time") or datetime.now().isoformat()
                event = Drop(
                    node_id=payload["node_id"],
                    timestamp=datetime.fromisoformat(stamp),
                    source=payload.get("source", "http"),
                    severity=payload.get("severity"),
                    confidence=payload.get("confidence", 1.0),
                )
                alerts = ADVA.drop(event, fade_threshold=payload.get("fade_threshold", 0.15))
                self._send(200, [asdict(alert) for alert in alerts])
                return
            if path == "/api/calm":
                ADVA.mark_calm(payload["node_id"], datetime.fromisoformat(payload["timestamp"]))
                self._send(200, {"ok": True})
                return
            if path == "/api/replay":
                result = ADVA.replay_case(
                    payload.get("case_id", "nahariya_2020_01_08"),
                    fade_threshold=payload.get("fade_threshold", 0.15),
                    seed_first_drop_only=payload.get("seed_first_drop_only", True),
                )
                self._send(200, asdict(result))
                return
        except Exception as exc:  # noqa: BLE001 - demo server returns the error text
            self._send(400, {"error": str(exc)})
            return
        self._send(404, {"error": "not found"})

    def log_message(self, format: str, *args) -> None:
        return


def main() -> None:
    server = ThreadingHTTPServer((HOST, PORT), Handler)
    print(f"Adva demo: http://{HOST}:{PORT}/")
    server.serve_forever()


if __name__ == "__main__":
    main()
