"""Small HTTP helpers for inventory collectors."""

from __future__ import annotations

import json
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

USER_AGENT = "AdvaInventory/1.0 (hackathon; local research)"


def fetch_bytes(url: str, data: bytes | None = None, timeout: int = 90) -> bytes:
    request = urllib.request.Request(url, data=data, headers={"User-Agent": USER_AGENT})
    last_error: Exception | None = None
    for attempt in range(4):
        try:
            with urllib.request.urlopen(request, timeout=timeout) as response:
                return response.read()
        except (urllib.error.URLError, TimeoutError) as exc:
            last_error = exc
            time.sleep(2 ** attempt)
    raise RuntimeError(f"Failed to fetch {url}: {last_error}")


def fetch_json(url: str, data: bytes | None = None, timeout: int = 90) -> Any:
    return json.loads(fetch_bytes(url, data=data, timeout=timeout).decode("utf-8"))


def fetch_text(url: str, timeout: int = 90) -> str:
    return fetch_bytes(url, timeout=timeout).decode("utf-8-sig")


def ckan_search(resource_id: str, *, filters: dict | None = None, q: str | None = None, limit: int = 500) -> list[dict]:
    records: list[dict] = []
    offset = 0
    while True:
        params = {"resource_id": resource_id, "limit": str(limit), "offset": str(offset)}
        if filters:
            params["filters"] = json.dumps(filters, ensure_ascii=False)
        if q:
            params["q"] = q
        url = "https://data.gov.il/api/3/action/datastore_search?" + urllib.parse.urlencode(params)
        payload = fetch_json(url)
        batch = payload.get("result", {}).get("records", [])
        records.extend(batch)
        if len(batch) < limit:
            break
        offset += limit
    return records


def overpass(query: str) -> dict:
    body = urllib.parse.urlencode({"data": query}).encode("utf-8")
    return fetch_json("https://overpass-api.de/api/interpreter", data=body, timeout=120)


def load_cached_json(path: Path | None) -> Any | None:
    if path is None or not path.exists():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def save_cached_json(path: Path | None, payload: Any) -> None:
    if path is None:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
