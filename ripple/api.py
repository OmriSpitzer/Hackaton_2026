"""Public Adva API for teammates. NetworkX stays behind this module."""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

from ripple.algo.catalog import load_json, validate_catalogs, validate_edge_catalog, validate_node_catalog
from ripple.algo.graph import GraphError, RippleGraph, load_graph, node_from_dict
from ripple.algo.infer import spread_ripple
from ripple.algo.replay import drop_from_case, load_case, score_replay
from ripple.api_types import (
    Drop,
    Edge,
    Node,
    NodeType,
    Relation,
    ReplayResult,
    RippleAlert,
)

PACKAGE_ROOT = Path(__file__).resolve().parent
REPO_ROOT = PACKAGE_ROOT.parent

DEFAULT_GRAPH = PACKAGE_ROOT / "data" / "graph" / "nahariya_2020.json"
DEFAULT_EXAMPLES = PACKAGE_ROOT / "data" / "examples"
DEFAULT_SOURCES = PACKAGE_ROOT / "data" / "sources.json"
DEFAULT_DATA_TYPES = PACKAGE_ROOT / "data" / "catalog" / "data_types.json"
DEFAULT_LOCATION_TYPES = PACKAGE_ROOT / "data" / "catalog" / "location_types.json"
INVENTORY_GRAPH_IDS = {"nahariya_2020", "ashkelon_2015", "nahariya_ashkelon"}


def _resolve(path: str | Path) -> Path:
    candidate = Path(path)
    if candidate.exists():
        return candidate
    repo_candidate = REPO_ROOT / candidate
    if repo_candidate.exists():
        return repo_candidate
    package_candidate = PACKAGE_ROOT / candidate
    if package_candidate.exists():
        return package_candidate
    return candidate


class Adva:
    def __init__(
        self,
        graph_path: str | Path,
        examples_dir: str | Path,
        sources_path: str | Path,
        data_types_path: str | Path = DEFAULT_DATA_TYPES,
        location_types_path: str | Path = DEFAULT_LOCATION_TYPES,
    ) -> None:
        self.graph_path = _resolve(graph_path)
        self.examples_dir = _resolve(examples_dir)
        self.sources_path = _resolve(sources_path)
        self.data_types_path = _resolve(data_types_path)
        self.location_types_path = _resolve(location_types_path)
        self.graph: RippleGraph = load_graph(self.graph_path)
        self.sources = json.loads(self.sources_path.read_text(encoding="utf-8"))
        self.data_types = load_json(self.data_types_path)
        self.location_types = load_json(self.location_types_path)
        validate_catalogs(self.data_types, self.location_types, self.sources)
        require_location = self.graph.graph_id in INVENTORY_GRAPH_IDS
        for node in self.graph.list_nodes():
            validate_node_catalog(
                node,
                self.data_types,
                self.sources,
                require_location=require_location,
            )
        for edge in self.graph.list_edges():
            validate_edge_catalog(edge, self.sources, require_sources=require_location)
        self._calm: dict[str, datetime] = {}

    def drop(self, event: Drop, fade_threshold: float = 0.15) -> list[RippleAlert]:
        """Spread a ripple from a confirmed drop until path chance falls below fade_threshold."""
        return spread_ripple(
            self.graph,
            event.node_id,
            fade_threshold=fade_threshold,
            calm_nodes=set(self._calm),
        )

    def mark_calm(self, node_id: str, timestamp: datetime) -> None:
        if not self.graph.has_node(node_id):
            raise GraphError(f"Unknown node: {node_id}")
        self._calm[node_id] = timestamp

    def replay_case(
        self,
        case_id: str,
        fade_threshold: float = 0.15,
        seed_first_drop_only: bool = True,
    ) -> ReplayResult:
        case = load_case(self.examples_dir, case_id)
        first = drop_from_case(case)
        if not self.graph.has_node(first.node_id):
            raise GraphError(
                f"Case {case_id} first drop {first.node_id} is not in graph {self.graph.graph_id}"
            )
        alerts = self.drop(first, fade_threshold=fade_threshold)
        if not seed_first_drop_only:
            # MVP scoring still uses the first-drop ripple; later steps stay in the case file.
            pass
        return score_replay(case, alerts, first.node_id)

    def save(self, graph_path: str | None = None) -> None:
        self.graph.save(graph_path or self.graph_path)

    def get_node(self, node_id: str) -> Node:
        return self.graph.get_node(node_id)

    def list_nodes(self, node_type: NodeType | None = None) -> list[Node]:
        return self.graph.list_nodes(node_type)

    def outgoing_edges(self, node_id: str) -> list[Edge]:
        return self.graph.outgoing_edges(node_id)

    def incoming_edges(self, node_id: str) -> list[Edge]:
        return self.graph.incoming_edges(node_id)

    def add_node(self, node: Node) -> None:
        validate_node_catalog(node, self.data_types, self.sources)
        self.graph.add_node(node)

    def update_node(self, node_id: str, **changes) -> Node:
        current = self.graph.get_node(node_id)
        payload = {
            "node_id": current.node_id,
            "node_type": current.node_type,
            "name": current.name,
            "lives": current.lives,
            "money_nis": current.money_nis,
            "geo_scope": current.geo_scope,
            "notify": current.notify,
            "combine": current.combine,
            "requires": current.requires,
            "value_basis": current.value_basis,
            "evidence_ids": current.evidence_ids,
            "data_type": current.data_type,
            "location": current.location,
            "source_ids": current.source_ids,
            "inventory_status": current.inventory_status,
        }
        payload.update(changes)
        preview = node_from_dict(payload)
        validate_node_catalog(
            preview,
            self.data_types,
            self.sources,
            require_location=self.graph.graph_id in INVENTORY_GRAPH_IDS,
        )
        return self.graph.update_node(node_id, **changes)

    def remove_node(self, node_id: str) -> None:
        self.graph.remove_node(node_id)
        self._calm.pop(node_id, None)

    def add_edge(self, edge: Edge) -> None:
        validate_edge_catalog(edge, self.sources, require_sources=False)
        self.graph.add_edge(edge)

    def update_edge(self, source: str, target: str, relation: Relation, **changes) -> Edge:
        updated = self.graph.update_edge(source, target, relation, **changes)
        validate_edge_catalog(updated, self.sources, require_sources=False)
        return updated

    def remove_edge(self, source: str, target: str, relation: Relation) -> None:
        self.graph.remove_edge(source, target, relation)


def load_adva(
    graph_path: str = str(DEFAULT_GRAPH),
    examples_dir: str = str(DEFAULT_EXAMPLES),
    sources_path: str = str(DEFAULT_SOURCES),
    data_types_path: str = str(DEFAULT_DATA_TYPES),
    location_types_path: str = str(DEFAULT_LOCATION_TYPES),
) -> Adva:
    return Adva(
        graph_path,
        examples_dir,
        sources_path,
        data_types_path=data_types_path,
        location_types_path=location_types_path,
    )


def save_adva(adva: Adva, graph_path: str | None = None) -> None:
    adva.save(graph_path)
