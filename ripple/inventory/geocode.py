"""Address enrichment via Nominatim. Used only when a node has an address and no coordinates."""

from __future__ import annotations

import json
import urllib.parse

from ripple.inventory.draft import NodeDraft
from ripple.inventory.http import fetch_json


def geocode_address(address: str) -> tuple[float, float] | None:
    query = urllib.parse.urlencode({"q": address, "format": "json", "limit": 1})
    try:
        payload = fetch_json("https://nominatim.openstreetmap.org/search?" + query, timeout=30)
    except Exception:
        return None
    if not payload:
        return None
    return float(payload[0]["lat"]), float(payload[0]["lon"])


def enrich_missing_coordinates(drafts: list[NodeDraft]) -> None:
    for draft in drafts:
        if draft.lat is not None and draft.lon is not None:
            continue
        if not draft.address:
            continue
        found = geocode_address(draft.address)
        if found:
            draft.lat, draft.lon = found
            draft.source_ids = tuple(dict.fromkeys(draft.source_ids + ("osm_hot",)))
