"""Generic consequence templates applied by data type."""

from __future__ import annotations

from ripple.inventory.arrows.draft import EdgeDraft
from ripple.inventory.arrows.geometry import (
    address_matches_road,
    highway_class,
    index_osm_tags,
    node_line,
    point_to_polyline_m,
    polyline_distance_m,
)
from ripple.inventory.context import AreaContext
from ripple.inventory.draft import NodeDraft
from ripple.inventory.geo import haversine_m
from ripple.inventory.names import any_name_match

ACCESS_CLASSES = {"motorway", "trunk", "primary", "secondary", "trunk_link", "primary_link", "secondary_link"}
CROSSING_CLASSES = {"motorway", "trunk", "primary", "trunk_link", "primary_link"}


def _nearest(node: NodeDraft, candidates: list[NodeDraft]) -> NodeDraft | None:
    located = [item for item in candidates if item.lat is not None and node.lat is not None]
    if not located:
        return candidates[0] if candidates else None
    return min(
        located,
        key=lambda item: haversine_m(node.lat or 0, node.lon or 0, item.lat or 0, item.lon or 0),
    )


def _nearest_to_any(anchors: list[NodeDraft], candidates: list[NodeDraft]) -> NodeDraft | None:
    located_anchors = [item for item in anchors if item.lat is not None]
    located = [item for item in candidates if item.lat is not None]
    if not located:
        return candidates[0] if candidates else None
    if not located_anchors:
        return located[0]
    return min(
        located,
        key=lambda item: min(
            haversine_m(anchor.lat or 0, anchor.lon or 0, item.lat or 0, item.lon or 0)
            for anchor in located_anchors
        ),
    )


def collect_consequence_templates(
    context: AreaContext,
    nodes: list[NodeDraft],
    payload: dict | None = None,
    geometry_index: dict | None = None,
) -> list[EdgeDraft]:
    tags = index_osm_tags(payload)
    geometry_index = geometry_index or {}
    drafts: list[EdgeDraft] = []
    roads = [node for node in nodes if node.data_type == "road_section"]
    rivers = [node for node in nodes if node.data_type == "river_section"]
    hospitals = [node for node in nodes if node.data_type == "hospital"]
    seniors = [node for node in nodes if node.data_type == "senior_home"]
    services = [node for node in nodes if node.data_type == "service"]
    outcomes = [node for node in nodes if node.data_type == "outcome"]
    power_feeds = [node for node in nodes if node.data_type == "power_feed"]
    hazards = [node for node in nodes if node.data_type == "hazard"]
    localities = [node for node in nodes if node.data_type == "locality"]

    ambulance = None
    hospital_access = None
    if hospitals and services:
        hospital_access = _nearest(hospitals[0], services)
    remaining_services = [item for item in services if hospital_access is None or item.node_id != hospital_access.node_id]
    if remaining_services:
        ambulance = remaining_services[0] if not localities else _nearest(localities[0], remaining_services)

    delayed = None
    evacuation = None
    split = None
    remaining_outcomes = list(outcomes)
    if ambulance and remaining_outcomes:
        delayed = _nearest(ambulance, remaining_outcomes)
        remaining_outcomes = [item for item in remaining_outcomes if delayed is None or item.node_id != delayed.node_id]
    if seniors and remaining_outcomes:
        evacuation = _nearest_to_any(seniors, remaining_outcomes)
        remaining_outcomes = [
            item for item in remaining_outcomes if evacuation is None or item.node_id != evacuation.node_id
        ]
    if remaining_outcomes:
        split = remaining_outcomes[0] if not rivers else _nearest_to_any(rivers, remaining_outcomes)

    rain_hazards = [
        node
        for node in hazards
        if "ims" in node.source_ids or "ims_stations" in node.source_ids or "rain" in node.name.lower()
    ]
    river_hazards = [
        node
        for node in hazards
        if node not in rain_hazards
        and (node.geometry == "line" or "water_authority" in " ".join(node.source_ids))
    ]
    urban_hazards = [
        node
        for node in hazards
        if node not in rain_hazards and node not in river_hazards
    ]
    for river in [node for node in nodes if node.data_type == "river"]:
        for hazard in river_hazards or hazards:
            if hazard in urban_hazards or hazard.geometry == "line":
                same_stream = (
                    bool(hazard.source_feature_id)
                    and bool(river.source_feature_id)
                    and str(hazard.source_feature_id) == str(river.source_feature_id)
                ) or any_name_match(river.stream_names(), (hazard.name, *hazard.aliases))
                if not same_stream:
                    continue
                drafts.append(
                    EdgeDraft(
                        source=river.node_id,
                        target=hazard.node_id,
                        relation="causes",
                        source_ids=("osm_topology",),
                        method="river_hazard",
                        geo_scope=context.scope,
                    )
                )
        for urban in urban_hazards:
            drafts.append(
                EdgeDraft(
                    source=river.node_id,
                    target=urban.node_id,
                    relation="causes",
                    source_ids=("floodplain_distance",),
                    method="urban_floodplain",
                    geo_scope=context.scope,
                )
            )

    for road in roads:
        klass = highway_class(road, tags)
        if ambulance and klass in ACCESS_CLASSES:
            drafts.append(
                EdgeDraft(
                    source=road.node_id,
                    target=ambulance.node_id,
                    relation="causes",
                    source_ids=("osm_topology",),
                    method="access_road_template",
                    geo_scope=context.scope,
                    extras={"highway": klass},
                )
            )
        if hospital_access and hospitals:
            hospital = hospitals[0]
            if road.lat is not None and hospital.lat is not None:
                if haversine_m(road.lat, road.lon or 0, hospital.lat, hospital.lon or 0) <= 250:
                    drafts.append(
                        EdgeDraft(
                            source=road.node_id,
                            target=hospital_access.node_id,
                            relation="causes",
                            source_ids=("osm_topology",),
                            method="hospital_frontage",
                            geo_scope=context.scope,
                            extras={
                                "distance_m": point_to_polyline_m(
                                    (hospital.lat, hospital.lon or 0),
                                    node_line(road, geometry_index),
                                )
                            },
                        )
                    )
            if any(address_matches_road(hospital.address, road, tags) for hospital in hospitals):
                drafts.append(
                    EdgeDraft(
                        source=road.node_id,
                        target=hospital_access.node_id,
                        relation="causes",
                        source_ids=("osm_topology", "osm_hot"),
                        method="hospital_approach",
                        geo_scope=context.scope,
                        extras={
                            "distance_m": point_to_polyline_m(
                                (hospital_access.lat or 0, hospital_access.lon or 0),
                                node_line(road, geometry_index),
                            )
                            if hospital_access.lat is not None
                            else 40.0,
                            "highway": klass,
                            "facility_type": "hospital",
                        },
                    )
                )
        if split and klass in CROSSING_CLASSES:
            crosses = False
            road_line = node_line(road, geometry_index)
            for river in rivers:
                if polyline_distance_m(road_line, node_line(river, geometry_index)) <= 40:
                    crosses = True
                    break
            if crosses:
                drafts.append(
                    EdgeDraft(
                        source=road.node_id,
                        target=split.node_id,
                        relation="causes",
                        source_ids=("osm_topology", "floodplain_distance"),
                        method="channel_crossing_split",
                        geo_scope=context.scope,
                        extras={"highway": klass},
                    )
                )

    if hospital_access and split:
        drafts.append(
            EdgeDraft(
                source=split.node_id,
                target=hospital_access.node_id,
                relation="causes",
                source_ids=("osm_topology",),
                method="hospital_isolation",
                geo_scope=context.scope,
                chance=0.66,
                severity_lives=0.7,
                severity_money=0.85,
                value_basis="theory",
            )
        )

    if ambulance and delayed:
        drafts.append(
            EdgeDraft(
                source=ambulance.node_id,
                target=delayed.node_id,
                relation="causes",
                source_ids=("osm_topology",),
                method="flood_ambulance_care",
                geo_scope=context.scope,
                chance=0.72,
                severity_lives=0.9,
                severity_money=0.5,
                value_basis="theory",
            )
        )

    for senior in seniors:
        if evacuation:
            drafts.append(
                EdgeDraft(
                    source=senior.node_id,
                    target=evacuation.node_id,
                    relation="causes",
                    source_ids=("depth_damage",),
                    method="senior_evacuation_template",
                    geo_scope=context.scope,
                    chance=0.7,
                    severity_lives=0.9,
                    value_basis="theory",
                )
            )
        for feed in power_feeds:
            if senior.lat is None or feed.lat is None:
                continue
            if haversine_m(senior.lat, senior.lon or 0, feed.lat, feed.lon or 0) <= 200:
                drafts.append(
                    EdgeDraft(
                        source=feed.node_id,
                        target=senior.node_id,
                        relation="causes",
                        source_ids=("depth_damage",),
                        method="senior_power_template",
                        geo_scope=context.scope,
                    )
                )
                if evacuation:
                    drafts.append(
                        EdgeDraft(
                            source=feed.node_id,
                            target=evacuation.node_id,
                            relation="causes",
                            source_ids=("depth_damage",),
                            method="senior_evacuation_template",
                            geo_scope=context.scope,
                            chance=0.68,
                            value_basis="theory",
                        )
                    )

    for hospital in hospitals:
        for hazard in urban_hazards:
            drafts.append(
                EdgeDraft(
                    source=hazard.node_id,
                    target=hospital.node_id,
                    relation="causes",
                    source_ids=("floodplain_distance",),
                    method="floodplain_distance",
                    geo_scope=context.scope,
                    extras={
                        "distance_m": haversine_m(
                            hazard.lat or 0,
                            hazard.lon or 0,
                            hospital.lat or 0,
                            hospital.lon or 0,
                        )
                    },
                )
            )
    return drafts
