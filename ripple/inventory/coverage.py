"""Coverage matrix of node collectors and arrow methods."""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path
from typing import Any

from ripple.inventory.context import ASHKELON, NAHARIYA, AreaContext
from ripple.inventory.http import fetch_json
from ripple.inventory.populate import populate_drafts

PACKAGE_ROOT = Path(__file__).resolve().parents[1]
DATA_TYPES_PATH = PACKAGE_ROOT / "data" / "catalog" / "data_types.json"
SOURCES_PATH = PACKAGE_ROOT / "data" / "sources.json"
CACHE_DIR = PACKAGE_ROOT / "data" / "inventory" / "nahariya"

KIND_LABELS = {
    "official": "Official fetch",
    "osm": "OSM / secondary map",
    "theory": "Paper or theory",
    "local": "Local computation",
    "overlay": "Event overlay",
    "missing": "Not collected",
}

NODE_PIPELINE: dict[str, dict[str, Any]] = {
    "locality": {
        "existence": [("cbs_localities", "collect_cbs_localities", "official")],
        "enrichment": [("cbs_localities", "enrich_cbs_localities", "official")],
    },
    "hospital": {
        "existence": [
            ("moh_hospital_directory", "collect_moh_hospitals", "official"),
            ("osm_hot", "collect_osm_hot", "osm"),
        ],
        "enrichment": [("osm_hot", "enrich_osm_hospitals", "osm")],
    },
    "school": {
        "existence": [("mosdot_edu", "collect_mosdot_edu", "official")],
        "enrichment": [("osm_hot", "enrich_osm_schools", "osm", "OSM fallback")],
    },
    "senior_home": {
        "existence": [
            ("molsa_nursing_homes", "collect_molsa_nursing_homes", "official"),
            ("elderly_housing_gis", "collect_elderly_housing_gis", "official"),
        ],
        "enrichment": [("nominatim", "enrich_missing_coordinates", "local", "geocode if needed")],
    },
    "river": {
        "existence": [
            ("water_authority_streams", "collect_water_authority_streams", "official"),
            ("osm_hot", "collect_osm_only_rivers", "osm", "named streams with no official id"),
        ],
        "enrichment": [("osm_hot", "enrich_river_geometry", "osm", "geometry fill")],
    },
    "river_section": {
        "existence": [("osm_hot", "collect_osm_hot", "osm")],
        "enrichment": [("water_authority_streams", "enrich_river_sections", "official", "name match")],
    },
    "hydrometric_station": {
        "existence": [("water_authority_stations", "collect_water_authority_stations", "official")],
        "enrichment": [("water_authority_stations", "enrich_water_authority_stations", "official")],
    },
    "road_section": {
        "existence": [("osm_hot", "collect_osm_hot", "osm")],
        "enrichment": [("osm_hot", "enrich_osm_roads", "osm")],
    },
    "rail_station": {
        "existence": [("mot_rail_stations", "collect_mot_rail_stations", "official")],
        "enrichment": [("osm_hot", "collect_osm_hot", "osm", "OSM fallback")],
    },
    "rail_section": {
        "existence": [("osm_hot", "collect_osm_hot", "osm")],
        "enrichment": [("osm_hot", "enrich_osm_rail_sections", "osm")],
    },
    "power_line_section": {
        "existence": [("osm_power", "collect_osm_power", "osm")],
        "enrichment": [("osm_power", "enrich_osm_power", "osm")],
    },
    "power_tower": {
        "existence": [("osm_power", "collect_osm_power", "osm")],
        "enrichment": [],
    },
    "substation": {
        "existence": [("osm_power", "collect_osm_power", "osm")],
        "enrichment": [("osm_power", "enrich_osm_power", "osm")],
    },
    "rain_station": {
        "existence": [("ims_stations", "collect_ims_stations", "official")],
        "enrichment": [],
    },
    "channel_occupancy": {
        "existence": [("historical_cases", "event_overlay", "overlay", "held-out overlay")],
        "enrichment": [("historical_cases", "enrich_event_overlay", "overlay")],
    },
    "power_feed": {
        "existence": [("historical_cases", "event_overlay", "overlay", "held-out overlay")],
        "enrichment": [("historical_cases", "enrich_event_overlay", "overlay")],
    },
    "driver": {
        "existence": [("historical_cases", "event_overlay", "overlay", "held-out overlay")],
        "enrichment": [],
    },
    "hazard": {
        "existence": [("historical_cases", "event_overlay", "overlay", "held-out overlay")],
        "enrichment": [("historical_cases", "enrich_event_overlay", "overlay")],
    },
    "service": {
        "existence": [("historical_cases", "event_overlay", "overlay", "held-out overlay")],
        "enrichment": [("historical_cases", "enrich_event_overlay", "overlay")],
    },
    "outcome": {
        "existence": [("historical_cases", "event_overlay", "overlay", "held-out overlay")],
        "enrichment": [("historical_cases", "enrich_event_overlay", "overlay")],
    },
}

EDGE_PIPELINE: dict[str, dict[str, Any]] = {
    "osm_shared_endpoint": {
        "existence": [("osm_topology", "collect_osm_topology", "osm")],
        "enrichment": [("osm_topology", "enrich_road_criticality", "local", "chance 0.12")],
    },
    "locality_membership": {
        "existence": [("cbs_localities", "collect_structure", "local")],
        "enrichment": [],
    },
    "depth_damage": {
        "existence": [("osm_topology", "collect_osm_topology", "osm", "facility frontage")],
        "enrichment": [("depth_damage", "enrich_depth_damage", "theory")],
    },
    "floodplain_distance": {
        "existence": [("osm_topology", "collect_osm_topology", "osm")],
        "enrichment": [("floodplain_distance", "enrich_floodplain_values", "theory")],
    },
    "osm_intersection": {
        "existence": [("osm_topology", "collect_osm_topology", "osm")],
        "enrichment": [("floodplain_distance", "enrich_floodplain_values", "theory")],
    },
    "access_road_template": {
        "existence": [("osm_topology", "collect_consequence_templates", "local")],
        "enrichment": [("osm_topology", "enrich_road_criticality", "theory")],
    },
    "river_section_membership": {
        "existence": [("water_authority_streams", "collect_stream_topology", "official")],
        "enrichment": [("floodplain_distance", "enrich_floodplain_values", "theory")],
    },
    "hospital_approach": {
        "existence": [("osm_topology", "collect_consequence_templates", "osm", "address street")],
        "enrichment": [("depth_damage", "enrich_depth_damage", "theory")],
    },
    "hospital_frontage": {
        "existence": [("osm_topology", "collect_consequence_templates", "osm")],
        "enrichment": [("depth_damage", "enrich_depth_damage", "theory")],
    },
    "station_observation": {
        "existence": [("ims_stations", "collect_station_couplings", "official")],
        "enrichment": [("ims_stations", "enrich_road_criticality", "local")],
    },
    "channel_crossing_split": {
        "existence": [("osm_topology", "collect_consequence_templates", "osm")],
        "enrichment": [("osm_topology", "enrich_road_criticality", "theory")],
    },
    "kirpich_tc": {
        "existence": [("kirpich_tc", "collect_station_couplings", "theory")],
        "enrichment": [("kirpich_tc", "enrich_kirpich_lag", "theory")],
    },
    "osm_power_topology": {
        "existence": [("osm_power", "collect_power_topology", "osm")],
        "enrichment": [("osm_power", "enrich_road_criticality", "theory")],
    },
    "facility_power_exposure": {
        "existence": [("osm_power", "collect_power_topology", "osm")],
        "enrichment": [("depth_damage", "enrich_depth_damage", "theory")],
    },
    "senior_evacuation_template": {
        "existence": [("depth_damage", "collect_consequence_templates", "local")],
        "enrichment": [("depth_damage", "enrich_road_criticality", "theory")],
    },
    "gauge_on_channel": {
        "existence": [("water_authority_stations", "collect_station_couplings", "official")],
        "enrichment": [("floodplain_distance", "enrich_floodplain_values", "theory")],
    },
    "river_hazard": {
        "existence": [("osm_topology", "collect_consequence_templates", "local")],
        "enrichment": [("floodplain_distance", "enrich_floodplain_values", "theory")],
    },
    "urban_floodplain": {
        "existence": [("floodplain_distance", "collect_consequence_templates", "theory")],
        "enrichment": [("floodplain_distance", "enrich_floodplain_values", "theory")],
    },
    "driver_hazard": {
        "existence": [("ims_stations", "collect_station_couplings", "official")],
        "enrichment": [("ims_stations", "enrich_road_criticality", "local")],
    },
    "flood_ambulance_care": {
        "existence": [("osm_topology", "collect_consequence_templates", "local")],
        "enrichment": [("osm_topology", "enrich_road_criticality", "theory")],
    },
    "senior_power_template": {
        "existence": [("depth_damage", "collect_consequence_templates", "local")],
        "enrichment": [("depth_damage", "enrich_road_criticality", "theory")],
    },
    "hospital_isolation": {
        "existence": [("osm_topology", "collect_consequence_templates", "local")],
        "enrichment": [("osm_topology", "enrich_road_criticality", "theory")],
    },
    "downstream_stream": {
        "existence": [("water_authority_streams", "collect_stream_topology", "official")],
        "enrichment": [],
    },
}

MISSING_EDGE_METHODS = ("bridge_crossing", "culvert_crossing")

EXTRA_SOURCES = {
    "nominatim": {
        "id": "nominatim",
        "name": "Nominatim geocoder",
        "url": "https://nominatim.openstreetmap.org/",
    }
}

OVERLAY_TYPES = {
    "channel_occupancy",
    "power_feed",
    "driver",
    "hazard",
    "service",
    "outcome",
}

NATIONAL_CACHE_FILES = {
    "hydrometric_station": "water_authority_stations.json",
    "river": "water_authority_streams.json",
    "rail_station": "mot_rail_stations.json",
}

CKAN_COUNTRY_RESOURCES = {
    "school": "2055063b-93e8-4d6a-b2c5-c253d18c0cf6",
    "locality": "5c78e9fa-c2e2-4771-93ff-7f400a12f7ba",
    "senior_home": "0c6fa0a9-a0ef-4860-aa42-ba4d4c78caa4",
}

_CKAN_TOTALS: dict[str, int | None] = {}
_AVAILABLE_COUNTS: dict[tuple[str, ...], dict[str, int]] = {}

GRAPH_CONTEXTS: dict[str, tuple[AreaContext, ...]] = {
    "nahariya_2020": (NAHARIYA,),
    "ashkelon_2015": (ASHKELON,),
    "nahariya_ashkelon": (NAHARIYA, ASHKELON),
}

GRAPH_SCOPE_LABELS = {
    "nahariya_2020": "Nahariya",
    "ashkelon_2015": "Ashkelon",
    "nahariya_ashkelon": "Nahariya and Ashkelon",
}


def _load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def _source_index(sources: dict) -> dict[str, dict]:
    index = dict(EXTRA_SOURCES)
    for group in ("inbound", "inventory"):
        for item in sources.get(group, []):
            index[item["id"]] = item
    return index


def _cell_item(raw: tuple, sources: dict[str, dict]) -> dict[str, Any]:
    source_id, function, kind = raw[0], raw[1], raw[2]
    note = raw[3] if len(raw) > 3 else None
    source = sources.get(source_id, {})
    return {
        "source_id": source_id,
        "source_name": source.get("name") or source_id,
        "url": source.get("url"),
        "function": function,
        "kind": kind,
        "note": note,
    }


def _cell(items: list[tuple] | None, sources: dict[str, dict], empty_label: str) -> dict[str, Any]:
    if not items:
        return {
            "kind": "missing",
            "label": empty_label,
            "items": [],
        }
    built = [_cell_item(item, sources) for item in items]
    return {
        "kind": built[0]["kind"],
        "label": " · ".join(
            f"{item['source_id']} / {item['function']}" for item in built
        ),
        "items": built,
    }


def _cache_len(filename: str) -> int | None:
    path = CACHE_DIR / filename
    if not path.exists():
        return None
    payload = _load_json(path)
    if isinstance(payload, list):
        return len(payload)
    if isinstance(payload, dict) and isinstance(payload.get("elements"), list):
        return len(payload["elements"])
    return None


def _ckan_total(resource_id: str) -> int | None:
    if resource_id in _CKAN_TOTALS:
        return _CKAN_TOTALS[resource_id]
    try:
        payload = fetch_json(
            "https://data.gov.il/api/3/action/datastore_search?"
            + f"resource_id={resource_id}&limit=0",
            timeout=20,
        )
        total = payload.get("result", {}).get("total")
        _CKAN_TOTALS[resource_id] = int(total) if total is not None else None
    except Exception:
        _CKAN_TOTALS[resource_id] = None
    return _CKAN_TOTALS[resource_id]


def _contexts_for_graph(graph_id: str | None) -> tuple[AreaContext, ...]:
    if graph_id and graph_id in GRAPH_CONTEXTS:
        return GRAPH_CONTEXTS[graph_id]
    return (NAHARIYA,)


def _available_counts(graph_id: str | None = None) -> dict[str, int]:
    contexts = _contexts_for_graph(graph_id)
    cache_key = tuple(context.scope for context in contexts)
    cached = _AVAILABLE_COUNTS.get(cache_key)
    if cached is None:
        counts: Counter[str] = Counter()
        for context in contexts:
            counts.update(draft.data_type for draft in populate_drafts(context))
        cached = dict(counts)
        _AVAILABLE_COUNTS[cache_key] = cached
    return cached


def _country_count(type_id: str) -> int | None:
    cache_name = NATIONAL_CACHE_FILES.get(type_id)
    if cache_name:
        return _cache_len(cache_name)
    resource_id = CKAN_COUNTRY_RESOURCES.get(type_id)
    if resource_id:
        return _ckan_total(resource_id)
    return None


def build_coverage(
    nodes: list[Any] | None = None,
    edges: list[Any] | None = None,
    graph_id: str | None = None,
) -> dict[str, Any]:
    data_types = _load_json(DATA_TYPES_PATH)
    sources = _source_index(_load_json(SOURCES_PATH))
    node_counts = Counter(getattr(node, "data_type", None) or node.get("data_type") for node in (nodes or []))
    edge_counts = Counter(getattr(edge, "method", None) or edge.get("method") for edge in (edges or []))
    available = _available_counts(graph_id)
    scope = GRAPH_SCOPE_LABELS.get(graph_id or "", "Nahariya")

    node_rows = []
    for item in data_types["types"]:
        type_id = item["id"]
        pipeline = NODE_PIPELINE.get(type_id, {})
        collected = int(node_counts.get(type_id, 0))
        if type_id in OVERLAY_TYPES:
            local_available = collected
        else:
            local_available = int(available.get(type_id, 0))
        node_rows.append(
            {
                "id": type_id,
                "kind": item.get("kind"),
                "count": collected,
                "available": local_available,
                "country": _country_count(type_id),
                "existence": _cell(pipeline.get("existence"), sources, "not collected"),
                "enrichment": _cell(pipeline.get("enrichment"), sources, "none"),
            }
        )

    method_ids = list(EDGE_PIPELINE)
    for method in edge_counts:
        if method and method not in method_ids:
            method_ids.append(method)
    for method in MISSING_EDGE_METHODS:
        if method not in method_ids:
            method_ids.append(method)

    edge_rows = []
    for method in method_ids:
        pipeline = EDGE_PIPELINE.get(method, {})
        edge_rows.append(
            {
                "id": method,
                "count": int(edge_counts.get(method, 0)),
                "existence": _cell(pipeline.get("existence"), sources, "not collected"),
                "enrichment": _cell(pipeline.get("enrichment"), sources, "none"),
            }
        )

    return {
        "kinds": KIND_LABELS,
        "relations": ["causes", "correlates", "located_in"],
        "scope": scope,
        "nodes": node_rows,
        "edges": edge_rows,
    }
