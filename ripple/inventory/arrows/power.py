"""Power-line topology and local feed exposure collectors."""

from __future__ import annotations

from ripple.inventory.arrows.draft import EdgeDraft
from ripple.inventory.arrows.geometry import (
    node_line,
    point_to_polyline_m,
    polyline_distance_m,
    shares_endpoint,
)
from ripple.inventory.context import AreaContext
from ripple.inventory.draft import NodeDraft
from ripple.inventory.geo import haversine_m
from ripple.inventory.sources.osm_power import fetch_osm_power

LINE_ATTACH_M = 28.0
FEED_EXPOSURE_M = 90.0
ASSET_FEED_M = 250.0


def _located(nodes: list[NodeDraft], data_type: str) -> list[NodeDraft]:
    return [node for node in nodes if node.data_type == data_type and node.lat is not None]


def collect_power_topology(
    context: AreaContext,
    nodes: list[NodeDraft],
    payload: dict | None = None,
    geometry_index: dict | None = None,
) -> list[EdgeDraft]:
    data = payload if payload is not None else fetch_osm_power(context)
    geometry = dict(geometry_index or {})
    drafts: list[EdgeDraft] = []
    lines = _located(nodes, "power_line_section")
    towers = _located(nodes, "power_tower")
    substations = _located(nodes, "substation")
    feeds = _located(nodes, "power_feed")
    roads = _located(nodes, "road_section")
    hazards = [node for node in nodes if node.data_type == "hazard"]
    urban_hazards = [
        node
        for node in hazards
        if "ims" not in node.source_ids
        and "ims_stations" not in node.source_ids
        and "rain" not in node.name.lower()
        and node.geometry != "line"
        and "water_authority" not in " ".join(node.source_ids)
    ]

    for i, left in enumerate(lines):
        left_line = node_line(left, geometry)
        for right in lines[i + 1 :]:
            if not shares_endpoint(left_line, node_line(right, geometry)):
                continue
            for source, target in ((left, right), (right, left)):
                drafts.append(
                    EdgeDraft(
                        source=source.node_id,
                        target=target.node_id,
                        relation="causes",
                        source_ids=("osm_power", "osm_topology"),
                        method="osm_power_topology",
                        geo_scope=context.scope,
                    )
                )

    for line in lines:
        line_geom = node_line(line, geometry)
        for tower in towers:
            distance = point_to_polyline_m((tower.lat or 0, tower.lon or 0), line_geom)
            if distance > LINE_ATTACH_M:
                continue
            drafts.append(
                EdgeDraft(
                    source=line.node_id,
                    target=tower.node_id,
                    relation="causes",
                    source_ids=("osm_power", "osm_topology"),
                    method="osm_power_topology",
                    geo_scope=context.scope,
                    extras={"distance_m": distance},
                )
            )
            drafts.append(
                EdgeDraft(
                    source=tower.node_id,
                    target=line.node_id,
                    relation="causes",
                    source_ids=("osm_power", "osm_topology"),
                    method="osm_power_topology",
                    geo_scope=context.scope,
                    extras={"distance_m": distance},
                )
            )
        for substation in substations:
            distance = polyline_distance_m(line_geom, node_line(substation, geometry))
            if distance > LINE_ATTACH_M:
                continue
            drafts.append(
                EdgeDraft(
                    source=line.node_id,
                    target=substation.node_id,
                    relation="causes",
                    source_ids=("osm_power", "osm_topology"),
                    method="osm_power_topology",
                    geo_scope=context.scope,
                    extras={"distance_m": distance},
                )
            )
            drafts.append(
                EdgeDraft(
                    source=substation.node_id,
                    target=line.node_id,
                    relation="causes",
                    source_ids=("osm_power", "osm_topology"),
                    method="osm_power_topology",
                    geo_scope=context.scope,
                    extras={"distance_m": distance},
                )
            )

    assets = lines + towers + substations
    for feed in feeds:
        ranked: list[tuple[float, NodeDraft]] = []
        for asset in assets:
            if asset.geometry == "line" or asset.data_type == "substation":
                distance = point_to_polyline_m((feed.lat or 0, feed.lon or 0), node_line(asset, geometry))
            else:
                distance = haversine_m(feed.lat or 0, feed.lon or 0, asset.lat or 0, asset.lon or 0)
            ranked.append((distance, asset))
        ranked.sort(key=lambda item: item[0])
        chosen = [item for item in ranked if item[0] <= ASSET_FEED_M]
        if not chosen and ranked:
            chosen = ranked[:1]
        for distance, asset in chosen:
            drafts.append(
                EdgeDraft(
                    source=asset.node_id,
                    target=feed.node_id,
                    relation="causes",
                    source_ids=("osm_power", "depth_damage"),
                    method="facility_power_exposure",
                    geo_scope=context.scope,
                    extras={"distance_m": distance, "facility_type": "power_feed"},
                )
            )
        for road in roads:
            distance = point_to_polyline_m((feed.lat or 0, feed.lon or 0), node_line(road, geometry))
            if distance > FEED_EXPOSURE_M:
                continue
            drafts.append(
                EdgeDraft(
                    source=road.node_id,
                    target=feed.node_id,
                    relation="causes",
                    source_ids=("osm_topology", "depth_damage"),
                    method="facility_power_exposure",
                    geo_scope=context.scope,
                    extras={"distance_m": distance, "facility_type": "power_feed"},
                )
            )
        for hazard in urban_hazards:
            if hazard.lat is None:
                continue
            distance = haversine_m(feed.lat or 0, feed.lon or 0, hazard.lat, hazard.lon or 0)
            drafts.append(
                EdgeDraft(
                    source=hazard.node_id,
                    target=feed.node_id,
                    relation="causes",
                    source_ids=("floodplain_distance",),
                    method="floodplain_distance",
                    geo_scope=context.scope,
                    extras={"distance_m": distance},
                )
            )
    return drafts
