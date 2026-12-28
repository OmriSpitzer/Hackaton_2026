"""OSM topology existence collector."""

from __future__ import annotations

from ripple.inventory.arrows.draft import EdgeDraft
from ripple.inventory.arrows.geometry import (
    address_matches_road,
    highway_class,
    index_osm_geometry,
    index_osm_tags,
    node_line,
    point_to_polyline_m,
    polyline_distance_m,
    shares_endpoint,
)
from ripple.inventory.context import AreaContext
from ripple.inventory.draft import NodeDraft
from ripple.inventory.sources.osm_hot import fetch_osm_hot

FACILITY_TYPES = {"school", "senior_home", "hospital", "rail_station", "clinic"}
LINE_TYPES = {"road_section", "river_section", "rail_section"}
CROSSING_M = 28.0
NEAREST_FRONTAGE = 3


def collect_osm_topology(
    context: AreaContext,
    nodes: list[NodeDraft],
    payload: dict | None = None,
) -> list[EdgeDraft]:
    data = payload if payload is not None else fetch_osm_hot(context)
    geometry = index_osm_geometry(data)
    tags = index_osm_tags(data)
    drafts: list[EdgeDraft] = []
    lines = {kind: [node for node in nodes if node.data_type == kind] for kind in LINE_TYPES}

    for kind, group in lines.items():
        for i, left in enumerate(group):
            left_line = node_line(left, geometry)
            for right in group[i + 1 :]:
                if shares_endpoint(left_line, node_line(right, geometry)):
                    drafts.append(
                        EdgeDraft(
                            source=left.node_id,
                            target=right.node_id,
                            relation="correlates",
                            source_ids=("osm_topology", "osm_hot"),
                            method="osm_shared_endpoint",
                            geo_scope=context.scope,
                            extras={"kind": kind},
                        )
                    )
                    drafts.append(
                        EdgeDraft(
                            source=right.node_id,
                            target=left.node_id,
                            relation="correlates",
                            source_ids=("osm_topology", "osm_hot"),
                            method="osm_shared_endpoint",
                            geo_scope=context.scope,
                            extras={"kind": kind},
                        )
                    )

    rivers = lines["river_section"]
    roads = lines["road_section"]
    rails = lines["rail_section"]
    for river in rivers:
        river_line = node_line(river, geometry)
        for road in roads:
            distance = polyline_distance_m(river_line, node_line(road, geometry))
            if distance > 180:
                continue
            drafts.append(
                EdgeDraft(
                    source=river.node_id,
                    target=road.node_id,
                    relation="causes",
                    source_ids=("osm_topology", "osm_hot"),
                    method="osm_intersection" if distance <= CROSSING_M else "floodplain_distance",
                    geo_scope=context.scope,
                    extras={"distance_m": distance, "crossing": distance <= CROSSING_M},
                )
            )
        for rail in rails:
            distance = polyline_distance_m(river_line, node_line(rail, geometry))
            if distance > 160:
                continue
            drafts.append(
                EdgeDraft(
                    source=river.node_id,
                    target=rail.node_id,
                    relation="causes",
                    source_ids=("osm_topology", "osm_hot"),
                    method="osm_intersection" if distance <= CROSSING_M else "floodplain_distance",
                    geo_scope=context.scope,
                    extras={"distance_m": distance, "crossing": distance <= CROSSING_M},
                )
            )

    facilities = [node for node in nodes if node.data_type in FACILITY_TYPES]
    for facility in facilities:
        if facility.lat is None or facility.lon is None:
            continue
        ranked: list[tuple[float, NodeDraft]] = []
        named: list[tuple[float, NodeDraft]] = []
        for road in roads:
            distance = point_to_polyline_m((facility.lat, facility.lon), node_line(road, geometry))
            ranked.append((distance, road))
            if address_matches_road(facility.address, road, tags):
                named.append((distance, road))
        ranked.sort(key=lambda item: item[0])
        named.sort(key=lambda item: item[0])
        chosen: list[tuple[float, NodeDraft]] = []
        seen: set[str] = set()
        for distance, road in ranked[:NEAREST_FRONTAGE]:
            chosen.append((distance, road))
            seen.add(road.node_id)
        for distance, road in named:
            if road.node_id in seen:
                continue
            chosen.append((distance, road))
            seen.add(road.node_id)
        for distance, road in chosen:
            drafts.append(
                EdgeDraft(
                    source=road.node_id,
                    target=facility.node_id,
                    relation="causes",
                    source_ids=("osm_topology", "osm_hot"),
                    method="facility_frontage",
                    geo_scope=context.scope,
                    extras={
                        "distance_m": distance,
                        "highway": highway_class(road, tags),
                        "facility_type": facility.data_type,
                        "address_match": address_matches_road(facility.address, road, tags),
                    },
                )
            )
        for rail in rails:
            distance = point_to_polyline_m((facility.lat, facility.lon), node_line(rail, geometry))
            if facility.data_type == "rail_station" and distance <= 120:
                drafts.append(
                    EdgeDraft(
                        source=rail.node_id,
                        target=facility.node_id,
                        relation="causes",
                        source_ids=("osm_topology", "osm_hot"),
                        method="facility_frontage",
                        geo_scope=context.scope,
                        extras={"distance_m": distance, "facility_type": facility.data_type},
                    )
                )
    return drafts
