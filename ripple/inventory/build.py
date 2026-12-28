"""Build an inventory graph for an area context."""

from __future__ import annotations

import json
from pathlib import Path

from ripple.algo.graph import node_to_dict, edge_to_dict
from ripple.inventory.context import NAHARIYA, AreaContext
from ripple.inventory.draft import merge_drafts
from ripple.inventory.arrows import build_arrows
from ripple.inventory.sources.osm_hot import fetch_osm_hot
from ripple.inventory.geocode import enrich_missing_coordinates
from ripple.inventory.overlay import apply_replay_aliases, enrich_event_overlay, event_overlay
from ripple.inventory.populate import populate_drafts

PACKAGE_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_GRAPH = PACKAGE_ROOT / "data" / "graph" / "nahariya_2020.json"


def _merge_rail_stations(drafts):
    rails = [draft for draft in drafts if draft.data_type == "rail_station"]
    missing = [draft for draft in rails if draft.lat is None]
    located = [draft for draft in rails if draft.lat is not None]
    if len(missing) == 1 and located:
        missing[0].enrich_from(located[0])
        located[0].node_id = missing[0].node_id
        located[0].source_ids = missing[0].source_ids
        located[0].address = missing[0].address or located[0].address
    return drafts


def build_inventory_graph(context: AreaContext, graph_id: str, title: str) -> dict:
    drafts = populate_drafts(context)
    drafts = merge_drafts(drafts)
    _merge_rail_stations(drafts)
    enrich_missing_coordinates(drafts)
    drafts = [draft for draft in drafts if draft.lat is not None and draft.lon is not None]
    drafts = apply_replay_aliases(context, drafts)
    drafts = event_overlay(context, drafts)
    drafts = enrich_event_overlay(context, drafts)
    nodes = []
    for draft in drafts:
        node = draft.to_node()
        nodes.append(node_to_dict(node))
    # Deduplicate by node_id after aliases.
    unique = {}
    for node in nodes:
        unique[node["node_id"]] = node
    node_ids = set(unique)
    edges = [
        edge_to_dict(edge)
        for edge in build_arrows(context, drafts, fetch_osm_hot(context))
        if edge.source in node_ids and edge.target in node_ids
    ]
    return {"graph_id": graph_id, "title": title, "nodes": list(unique.values()), "edges": edges}


def build_nahariya_graph(path: Path | None = None) -> Path:
    payload = build_inventory_graph(
        NAHARIYA,
        graph_id="nahariya_2020",
        title="Nahariya standing inventory and January 2020 ripple overlay",
    )
    target = path or DEFAULT_GRAPH
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    summary = {
        "nodes": len(payload["nodes"]),
        "edges": len(payload["edges"]),
        "by_type": {},
    }
    for node in payload["nodes"]:
        summary["by_type"][node["data_type"]] = summary["by_type"].get(node["data_type"], 0) + 1
    summary_path = NAHARIYA.cache_dir / "build_summary.json" if NAHARIYA.cache_dir else None
    if summary_path:
        summary_path.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    return target


if __name__ == "__main__":
    output = build_nahariya_graph()
    print(output)
