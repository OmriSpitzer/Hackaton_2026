"""Load and validate Adva data-type, location-type, and source catalogs."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from ripple.api_types import Edge, Node
from ripple.algo.graph import GraphError

FACILITY_DATA_TYPES = {
    "hospital",
    "clinic",
    "school",
    "senior_home",
    "rail_station",
    "eoc",
    "fuel_depot",
}


def load_json(path: str | Path) -> dict[str, Any]:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def catalog_ids(payload: dict[str, Any]) -> set[str]:
    return {item["id"] for item in payload.get("types", [])}


def source_ids(sources: dict[str, Any]) -> set[str]:
    ids = set()
    for key in ("inbound", "inventory", "notify_sources"):
        for item in sources.get(key, []):
            ids.add(item["id"])
    ids.add("historical_cases")
    return ids


def validate_catalogs(data_types: dict, location_types: dict, sources: dict) -> None:
    type_ids = catalog_ids(data_types)
    location_ids = catalog_ids(location_types)
    known_sources = source_ids(sources)
    if not type_ids:
        raise GraphError("data_types catalog is empty.")
    if "wgs84" not in location_ids:
        raise GraphError("location_types catalog must include wgs84.")
    for item in data_types.get("types", []):
        missing = [source_id for source_id in item.get("source_ids", []) if source_id not in known_sources]
        if missing:
            raise GraphError(f"data type {item['id']} has unknown sources: {missing}")
        unknown_locations = [
            location_id
            for location_id in item.get("required_location", [])
            if location_id not in location_ids and location_id != "geometry"
        ]
        if unknown_locations:
            raise GraphError(
                f"data type {item['id']} has unknown location types: {unknown_locations}"
            )
    for item in sources.get("inventory", []):
        unknown_types = [type_id for type_id in item.get("data_types", []) if type_id not in type_ids]
        if unknown_types:
            raise GraphError(f"source {item['id']} has unknown data types: {unknown_types}")
        unknown_locations = [
            location_id
            for location_id in item.get("location_types", [])
            if location_id not in location_ids
        ]
        if unknown_locations:
            raise GraphError(
                f"source {item['id']} has unknown location types: {unknown_locations}"
            )


def validate_node_catalog(
    node: Node,
    data_types: dict,
    sources: dict,
    require_location: bool = False,
) -> None:
    type_ids = catalog_ids(data_types)
    known_sources = source_ids(sources)
    if node.data_type and node.data_type not in type_ids:
        raise GraphError(f"Unknown data_type on {node.node_id}: {node.data_type}")
    unknown_sources = [source_id for source_id in node.source_ids if source_id not in known_sources]
    if unknown_sources:
        raise GraphError(f"Unknown source_ids on {node.node_id}: {unknown_sources}")
    needs_location = require_location or bool(node.data_type)
    if needs_location:
        if node.location is None:
            raise GraphError(f"Node {node.node_id} is missing location.")
        if node.location.lat is None or node.location.lon is None:
            raise GraphError(f"Node {node.node_id} is missing WGS84 coordinates.")
    if node.location is not None:
        if not -90.0 <= node.location.lat <= 90.0:
            raise GraphError(f"Node {node.node_id} latitude is out of range.")
        if not -180.0 <= node.location.lon <= 180.0:
            raise GraphError(f"Node {node.node_id} longitude is out of range.")
        if node.location.geometry not in {"point", "line", "polygon"}:
            raise GraphError(f"Node {node.node_id} has invalid geometry.")
        if node.data_type in FACILITY_DATA_TYPES and not node.location.address:
            raise GraphError(f"Facility node {node.node_id} is missing address.")


def validate_edge_catalog(edge: Edge, sources: dict, *, require_sources: bool = False) -> None:
    known_sources = source_ids(sources)
    if require_sources and not edge.source_ids:
        raise GraphError(f"Edge {edge.source} -> {edge.target} is missing source_ids.")
    if require_sources and not edge.method:
        raise GraphError(f"Edge {edge.source} -> {edge.target} is missing method.")
    unknown_sources = [source_id for source_id in edge.source_ids if source_id not in known_sources]
    if unknown_sources:
        raise GraphError(
            f"Unknown source_ids on {edge.source} -> {edge.target}: {unknown_sources}"
        )
    if "historical_cases" in edge.source_ids:
        raise GraphError(
            f"Edge {edge.source} -> {edge.target} cannot cite historical_cases as a value source."
        )
