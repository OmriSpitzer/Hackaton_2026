"""Run existence collectors, then theory enrichment."""

from __future__ import annotations

from ripple.api_types import Edge
from ripple.inventory.arrows.draft import EdgeDraft, merge_edge_drafts
from ripple.inventory.arrows.geometry import index_osm_geometry
from ripple.inventory.arrows.osm_topology import collect_osm_topology
from ripple.inventory.arrows.power import collect_power_topology
from ripple.inventory.arrows.stations import collect_station_couplings
from ripple.inventory.arrows.streams import collect_stream_topology
from ripple.inventory.arrows.structure import collect_structure
from ripple.inventory.arrows.templates import collect_consequence_templates
from ripple.inventory.arrows.theory import enrich_arrows
from ripple.inventory.context import AreaContext
from ripple.inventory.draft import NodeDraft
from ripple.inventory.sources.osm_hot import fetch_osm_hot
from ripple.inventory.sources.osm_power import fetch_osm_power


def collect_arrow_drafts(
    context: AreaContext,
    nodes: list[NodeDraft],
    payload: dict | None = None,
) -> list[EdgeDraft]:
    data = payload if payload is not None else fetch_osm_hot(context)
    power = fetch_osm_power(context)
    geometry = index_osm_geometry(data)
    geometry.update(index_osm_geometry(power))
    existence: list[EdgeDraft] = []
    existence.extend(collect_osm_topology(context, nodes, data))
    existence.extend(collect_stream_topology(context, nodes))
    existence.extend(collect_station_couplings(context, nodes, geometry))
    existence.extend(collect_consequence_templates(context, nodes, data, geometry))
    existence.extend(collect_power_topology(context, nodes, power, geometry))
    existence.extend(collect_structure(context, nodes))
    node_ids = {node.node_id for node in nodes}
    kept = [
        draft
        for draft in merge_edge_drafts(existence)
        if draft.source in node_ids and draft.target in node_ids and draft.source != draft.target
    ]
    return enrich_arrows(context, nodes, kept, data)


def build_arrows(
    context: AreaContext,
    nodes: list[NodeDraft],
    payload: dict | None = None,
) -> list[Edge]:
    return [draft.to_edge() for draft in collect_arrow_drafts(context, nodes, payload)]
