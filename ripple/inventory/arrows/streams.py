"""Water Authority stream topology collector."""

from __future__ import annotations

from ripple.inventory.arrows.draft import EdgeDraft
from ripple.inventory.context import AreaContext
from ripple.inventory.draft import NodeDraft
from ripple.inventory.geo import haversine_m
from ripple.inventory.names import any_name_match, is_unnamed_waterway
from ripple.inventory.sources.water_authority_streams import fetch_water_authority_streams


def _membership_edge(context: AreaContext, source: str, target: str) -> EdgeDraft:
    return EdgeDraft(
        source=source,
        target=target,
        relation="causes",
        source_ids=("osm_topology", "water_authority_streams"),
        method="river_section_membership",
        geo_scope=context.scope,
    )


def _nearest_named_river(section: NodeDraft, rivers: list[NodeDraft]) -> NodeDraft | None:
    located = [river for river in rivers if river.lat is not None and section.lat is not None]
    if not located:
        return rivers[0] if rivers else None
    return min(
        located,
        key=lambda river: haversine_m(section.lat or 0, section.lon or 0, river.lat or 0, river.lon or 0),
    )


def collect_stream_topology(
    context: AreaContext,
    nodes: list[NodeDraft],
    records: list[dict] | None = None,
) -> list[EdgeDraft]:
    rows = records if records is not None else fetch_water_authority_streams(context)
    rivers_by_id = {
        str(node.source_feature_id): node
        for node in nodes
        if node.data_type == "river" and node.source_feature_id
    }
    river_nodes = [node for node in nodes if node.data_type == "river"]
    drafts: list[EdgeDraft] = []
    for row in rows:
        stream_id = str(row.get("stream_id") or row.get("זיהוי נחל") or row.get("id") or "")
        downstream_name = str(row.get("downstream_river") or row.get("נחל אליו הוא נשפך") or "").strip()
        source = rivers_by_id.get(stream_id)
        if source is None or not downstream_name:
            continue
        target = next(
            (
                river
                for river in river_nodes
                if any_name_match(river.stream_names(), (downstream_name,))
            ),
            None,
        )
        if target is None or target.node_id == source.node_id:
            continue
        drafts.append(
            EdgeDraft(
                source=source.node_id,
                target=target.node_id,
                relation="causes",
                source_ids=("water_authority_streams",),
                method="downstream_stream",
                geo_scope=context.scope,
                chance=0.7,
                value_basis="documented",
            )
        )
    sections = [node for node in nodes if node.data_type == "river_section"]
    for section in sections:
        matched = [
            river
            for river in river_nodes
            if any_name_match(section.stream_names(), river.stream_names())
        ]
        if not matched and is_unnamed_waterway(section.name):
            nearest = _nearest_named_river(section, river_nodes)
            matched = [nearest] if nearest is not None else []
        for river in matched:
            drafts.append(_membership_edge(context, section.node_id, river.node_id))
            drafts.append(_membership_edge(context, river.node_id, section.node_id))
    return drafts
