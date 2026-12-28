"""Theory enrichment for existing arrows. Does not create new couplings."""

from __future__ import annotations

import math

from ripple.inventory.arrows.draft import EdgeDraft
from ripple.inventory.arrows.geometry import index_osm_geometry, node_line, polyline_length_m
from ripple.inventory.context import AreaContext
from ripple.inventory.draft import NodeDraft

DEFAULT_LAG_HOURS = 1.0
FLOODPLAIN_SCALE_M = 90.0
FRONTAGE_SCALE_M = 55.0


def kirpich_lag_hours(length_m: float, slope: float | None) -> float:
    if length_m <= 0 or slope is None or slope <= 0:
        return DEFAULT_LAG_HOURS
    minutes = 0.0195 * (length_m ** 0.77) * (slope ** -0.385)
    return max(0.15, minutes / 60.0)


def _nodes_by_id(nodes: list[NodeDraft]) -> dict[str, NodeDraft]:
    return {node.node_id: node for node in nodes}


def enrich_kirpich_lag(
    context: AreaContext,
    nodes: list[NodeDraft],
    edges: list[EdgeDraft],
    payload: dict | None = None,
) -> list[EdgeDraft]:
    geometry = index_osm_geometry(payload)
    by_id = _nodes_by_id(nodes)
    sections = [node for node in nodes if node.data_type == "river_section"]
    length = sum(polyline_length_m(node_line(section, geometry)) for section in sections)
    elevations = [node.elevation_m for node in nodes if node.elevation_m is not None]
    slope = None
    if len(elevations) >= 2 and length > 0:
        slope = abs(max(elevations) - min(elevations)) / length
    lag = kirpich_lag_hours(length, slope)
    for edge in edges:
        if edge.method != "kirpich_tc":
            continue
        edge.lag_hours = lag
        edge.chance = 0.78
        edge.value_basis = "theory"
        edge.source_ids = tuple(dict.fromkeys(edge.source_ids + ("kirpich_tc",)))
        edge.method = "kirpich_tc"
        edge.confidence = 0.65 if slope is None else 0.8
        target = by_id.get(edge.target)
        if target and target.data_type == "river_section":
            edge.severity_lives = 0.5
            edge.severity_money = 0.7
    return edges


def enrich_floodplain_values(
    context: AreaContext,
    nodes: list[NodeDraft],
    edges: list[EdgeDraft],
) -> list[EdgeDraft]:
    by_id = _nodes_by_id(nodes)
    for edge in edges:
        source = by_id.get(edge.source)
        target = by_id.get(edge.target)
        if source is None or target is None:
            continue
        distance = float(edge.extras.get("distance_m", 0.0) or 0.0)
        if edge.method == "river_section_membership":
            edge.chance = 0.8
            edge.value_basis = "theory"
            continue
        if source.data_type not in {"river_section", "river", "hazard"}:
            continue
        if target.data_type not in {
            "road_section",
            "rail_section",
            "hospital",
            "hazard",
            "hydrometric_station",
            "power_feed",
        }:
            if edge.method not in {"floodplain_distance", "osm_intersection", "urban_floodplain", "river_hazard"}:
                continue
        crossing = bool(edge.extras.get("crossing"))
        if edge.method in {"osm_intersection", "floodplain_distance"} and target.data_type in {
            "road_section",
            "rail_section",
        }:
            chance = 0.8 if crossing else max(0.16, 0.74 * math.exp(-distance / FLOODPLAIN_SCALE_M))
            edge.chance = chance
            edge.severity_lives = 0.35 if target.data_type == "road_section" else 0.45
            edge.severity_money = 0.75
            edge.value_basis = "theory"
            edge.confidence = 0.75
            edge.source_ids = tuple(dict.fromkeys(edge.source_ids + ("floodplain_distance",)))
            edge.method = "osm_intersection" if crossing else "floodplain_distance"
        elif edge.method == "urban_floodplain":
            edge.chance = 0.7
            edge.value_basis = "theory"
            edge.source_ids = tuple(dict.fromkeys(edge.source_ids + ("floodplain_distance",)))
        elif edge.method == "floodplain_distance" and target.data_type == "hospital":
            chance = max(0.05, 0.42 * math.exp(-distance / 400.0))
            edge.chance = chance
            edge.severity_lives = 0.8
            edge.severity_money = 0.9
            edge.value_basis = "theory"
            edge.source_ids = tuple(dict.fromkeys(edge.source_ids + ("floodplain_distance",)))
        elif edge.method == "floodplain_distance" and target.data_type == "power_feed":
            chance = max(0.05, 0.42 * math.exp(-distance / 400.0))
            edge.chance = chance
            edge.severity_lives = 0.6
            edge.severity_money = 0.7
            edge.value_basis = "theory"
            edge.source_ids = tuple(dict.fromkeys(edge.source_ids + ("floodplain_distance",)))
        elif edge.method == "river_hazard":
            edge.chance = 0.84
            edge.value_basis = "theory"
        elif edge.method == "gauge_on_channel":
            edge.chance = max(0.2, 0.7 * math.exp(-distance / 200.0))
            edge.value_basis = "theory"
    return edges


def enrich_depth_damage(
    context: AreaContext,
    nodes: list[NodeDraft],
    edges: list[EdgeDraft],
) -> list[EdgeDraft]:
    by_id = _nodes_by_id(nodes)
    life_weight = {
        "school": 0.85,
        "senior_home": 0.9,
        "hospital": 0.7,
        "rail_station": 0.4,
        "clinic": 0.6,
    }
    money_weight = {
        "school": 0.45,
        "senior_home": 0.55,
        "hospital": 0.9,
        "rail_station": 0.8,
        "clinic": 0.5,
    }
    for edge in edges:
        if edge.method not in {
            "facility_frontage",
            "hospital_frontage",
            "hospital_approach",
            "facility_power_exposure",
        }:
            continue
        target = by_id.get(edge.target)
        facility = (target.data_type if target else None) or edge.extras.get("facility_type")
        distance = float(edge.extras.get("distance_m", 40.0) or 40.0)
        edge.chance = max(0.12, 0.68 * math.exp(-distance / FRONTAGE_SCALE_M))
        edge.severity_lives = life_weight.get(str(facility), 0.5)
        edge.severity_money = money_weight.get(str(facility), 0.55)
        edge.value_basis = "theory"
        edge.confidence = 0.72
        edge.source_ids = tuple(dict.fromkeys(edge.source_ids + ("depth_damage",)))
        if edge.method == "facility_frontage":
            edge.method = "depth_damage"
        if edge.method in {"hospital_frontage", "hospital_approach"}:
            edge.chance = max(edge.chance, 0.45)
            edge.severity_money = 0.85
        if edge.method == "facility_power_exposure":
            edge.chance = 0.28
            edge.severity_lives = 0.6
            edge.severity_money = 0.7
    return edges


def enrich_road_criticality(
    context: AreaContext,
    nodes: list[NodeDraft],
    edges: list[EdgeDraft],
) -> list[EdgeDraft]:
    for edge in edges:
        if edge.method == "access_road_template":
            klass = str(edge.extras.get("highway") or "")
            edge.chance = 0.66 if klass in {"trunk", "primary", "motorway"} else 0.52
            edge.severity_lives = 0.7
            edge.severity_money = 0.6
            edge.value_basis = "theory"
        elif edge.method == "channel_crossing_split":
            edge.chance = 0.74
            edge.severity_lives = 0.55
            edge.severity_money = 0.8
            edge.value_basis = "theory"
        elif edge.method == "osm_power_topology":
            edge.chance = 0.72
            edge.severity_lives = 0.35
            edge.severity_money = 0.8
            edge.value_basis = "theory"
            edge.confidence = 0.75
        elif edge.method == "osm_shared_endpoint":
            # Keep adjacent-section correlation below fade so a flooded street does not paint the whole city.
            edge.chance = 0.12
            edge.value_basis = "theory"
            edge.confidence = 0.6
        elif edge.method in {"station_observation", "driver_hazard", "locality_membership"}:
            if edge.value_basis != "theory":
                edge.chance = 0.55 if edge.relation == "correlates" else edge.chance
                edge.value_basis = edge.value_basis or "estimate"
        elif edge.method in {
            "flood_ambulance_care",
            "senior_evacuation_template",
            "senior_power_template",
            "hospital_isolation",
        }:
            edge.value_basis = "theory"
    return edges


def enrich_arrows(
    context: AreaContext,
    nodes: list[NodeDraft],
    edges: list[EdgeDraft],
    payload: dict | None = None,
) -> list[EdgeDraft]:
    enrich_kirpich_lag(context, nodes, edges, payload)
    enrich_floodplain_values(context, nodes, edges)
    enrich_depth_damage(context, nodes, edges)
    enrich_road_criticality(context, nodes, edges)
    for edge in edges:
        if not edge.method:
            edge.method = "estimate"
        if not edge.source_ids:
            edge.source_ids = ("osm_topology",)
        if edge.geo_scope is None:
            edge.geo_scope = context.scope
    return edges
