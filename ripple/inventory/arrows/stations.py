"""Rain and hydrometric station coupling collector."""

from __future__ import annotations

from ripple.inventory.arrows.draft import EdgeDraft
from ripple.inventory.arrows.geometry import node_line, point_to_polyline_m
from ripple.inventory.context import AreaContext
from ripple.inventory.draft import NodeDraft
from ripple.inventory.geo import haversine_m


def collect_station_couplings(
    context: AreaContext,
    nodes: list[NodeDraft],
    geometry_index: dict | None = None,
) -> list[EdgeDraft]:
    geometry_index = geometry_index or {}
    drafts: list[EdgeDraft] = []
    rivers = [node for node in nodes if node.data_type in {"river", "river_section"}]
    rains = [node for node in nodes if node.data_type == "rain_station"]
    gauges = [node for node in nodes if node.data_type == "hydrometric_station"]
    hazards = [node for node in nodes if node.data_type == "hazard"]
    drivers = [node for node in nodes if node.node_type == "driver"]

    rain_hazards = [
        node
        for node in hazards
        if "ims" in node.source_ids or "ims_stations" in node.source_ids or "rain" in node.name.lower()
    ]
    for driver in drivers:
        for hazard in rain_hazards:
            drafts.append(
                EdgeDraft(
                    source=driver.node_id,
                    target=hazard.node_id,
                    relation="causes",
                    source_ids=("ims_stations",),
                    method="driver_hazard",
                    geo_scope=context.scope,
                    chance=0.85,
                    value_basis="theory",
                )
            )
    for rain in rains:
        for hazard in rain_hazards:
            drafts.append(
                EdgeDraft(
                    source=rain.node_id,
                    target=hazard.node_id,
                    relation="correlates",
                    source_ids=("ims_stations",),
                    method="station_observation",
                    geo_scope=context.scope,
                    chance=0.8,
                    value_basis="theory",
                )
            )
        for river in rivers:
            if rain.lat is None or river.lat is None:
                continue
            distance = haversine_m(rain.lat, rain.lon or 0, river.lat, river.lon or 0)
            if distance > 25000:
                continue
            drafts.append(
                EdgeDraft(
                    source=rain.node_id,
                    target=river.node_id,
                    relation="correlates",
                    source_ids=("ims_stations",),
                    method="station_observation",
                    geo_scope=context.scope,
                    extras={"distance_m": distance},
                )
            )

    for hazard in rain_hazards:
        for river in rivers:
            drafts.append(
                EdgeDraft(
                    source=hazard.node_id,
                    target=river.node_id,
                    relation="causes",
                    source_ids=("kirpich_tc", "ims_stations"),
                    method="kirpich_tc",
                    geo_scope=context.scope,
                )
            )

    for gauge in gauges:
        if gauge.lat is None or gauge.lon is None:
            continue
        nearest = None
        nearest_d = 800.0
        for river in rivers:
            distance = point_to_polyline_m((gauge.lat, gauge.lon), node_line(river, geometry_index))
            if distance < nearest_d:
                nearest = river
                nearest_d = distance
        if nearest is None:
            continue
        drafts.append(
            EdgeDraft(
                source=nearest.node_id,
                target=gauge.node_id,
                relation="causes",
                source_ids=("water_authority_stations",),
                method="gauge_on_channel",
                geo_scope=context.scope,
                extras={"distance_m": nearest_d},
            )
        )
        drafts.append(
            EdgeDraft(
                source=gauge.node_id,
                target=nearest.node_id,
                relation="correlates",
                source_ids=("water_authority_stations",),
                method="station_observation",
                geo_scope=context.scope,
                extras={"distance_m": nearest_d},
            )
        )
    return drafts
