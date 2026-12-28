"""Typed directed multigraph for Adva, stored internally as NetworkX MultiDiGraph."""

from __future__ import annotations

import json
from copy import deepcopy
from pathlib import Path
from typing import Any, Iterable

import networkx as nx

from ripple.api_types import Edge, Location, Node, NodeType, Relation

RIPPLE_RELATIONS = {"causes", "depends_on", "common_cause", "correlates"}
STRUCTURAL_RELATIONS = {"mitigates", "located_in", "serves"}
ALL_RELATIONS = RIPPLE_RELATIONS | STRUCTURAL_RELATIONS
NODE_TYPES = {"driver", "hazard", "asset", "service", "outcome", "barrier"}


class GraphError(ValueError):
    """Raised when a graph edit or load is invalid."""


def _as_tuple(value: Any) -> tuple:
    if value is None:
        return ()
    if isinstance(value, tuple):
        return value
    if isinstance(value, list):
        return tuple(value)
    return (value,)


def _optional_float(value: Any) -> float | None:
    if value is None or value == "":
        return None
    return float(value)


def location_from_dict(data: Any) -> Location | None:
    if data is None or data == "":
        return None
    if isinstance(data, Location):
        return data
    cbs_code = data.get("cbs_locality_code")
    return Location(
        lat=float(data["lat"]),
        lon=float(data["lon"]),
        itm_x=_optional_float(data.get("itm_x")),
        itm_y=_optional_float(data.get("itm_y")),
        address=data.get("address"),
        geometry=data.get("geometry", "point"),
        cbs_locality_code=int(cbs_code) if cbs_code not in (None, "") else None,
        maagal_id=data.get("maagal_id"),
        source_feature_id=(
            str(data["source_feature_id"]) if data.get("source_feature_id") not in (None, "") else None
        ),
        elevation_m=_optional_float(data.get("elevation_m")),
    )


def location_to_dict(location: Location | None) -> dict | None:
    if location is None:
        return None
    payload = {
        "lat": location.lat,
        "lon": location.lon,
        "geometry": location.geometry,
    }
    if location.itm_x is not None:
        payload["itm_x"] = location.itm_x
    if location.itm_y is not None:
        payload["itm_y"] = location.itm_y
    if location.address:
        payload["address"] = location.address
    if location.cbs_locality_code is not None:
        payload["cbs_locality_code"] = location.cbs_locality_code
    if location.maagal_id:
        payload["maagal_id"] = location.maagal_id
    if location.source_feature_id:
        payload["source_feature_id"] = location.source_feature_id
    if location.elevation_m is not None:
        payload["elevation_m"] = location.elevation_m
    return payload


def node_from_dict(data: dict) -> Node:
    return Node(
        node_id=data["node_id"],
        node_type=data["node_type"],
        name=data.get("name", data["node_id"]),
        lives=_optional_float(data.get("lives")),
        money_nis=_optional_float(data.get("money_nis")),
        geo_scope=data.get("geo_scope"),
        notify=_as_tuple(data.get("notify")),
        combine=data.get("combine", "or"),
        requires=_as_tuple(data.get("requires")),
        value_basis=data.get("value_basis"),
        evidence_ids=_as_tuple(data.get("evidence_ids")),
        data_type=data.get("data_type"),
        location=location_from_dict(data.get("location")),
        source_ids=_as_tuple(data.get("source_ids")),
        inventory_status=data.get("inventory_status"),
    )


def edge_from_dict(data: dict) -> Edge:
    chance = float(data["chance"] if "chance" in data else data.get("weight"))
    return Edge(
        source=data["source"],
        target=data["target"],
        relation=data["relation"],
        chance=chance,
        lag_hours=data.get("lag_hours", data.get("lag")),
        geo_scope=data.get("geo_scope"),
        confidence=float(data.get("confidence", 1.0)),
        evidence_ids=_as_tuple(data.get("evidence_ids")),
        severity_lives=float(data.get("severity_lives", 1.0)),
        severity_money=float(data.get("severity_money", 1.0)),
        value_basis=data.get("value_basis"),
        source_ids=_as_tuple(data.get("source_ids")),
        method=data.get("method"),
    )


def node_to_dict(node: Node) -> dict:
    payload = {
        "node_id": node.node_id,
        "node_type": node.node_type,
        "name": node.name,
        "lives": node.lives,
        "money_nis": node.money_nis,
        "geo_scope": node.geo_scope,
        "notify": list(node.notify),
        "value_basis": node.value_basis,
        "evidence_ids": list(node.evidence_ids),
        "data_type": node.data_type,
        "location": location_to_dict(node.location),
        "source_ids": list(node.source_ids),
    }
    if node.combine != "or":
        payload["combine"] = node.combine
    if node.requires:
        payload["requires"] = list(node.requires)
    if node.inventory_status:
        payload["inventory_status"] = node.inventory_status
    return payload


def edge_to_dict(edge: Edge) -> dict:
    return {
        "source": edge.source,
        "target": edge.target,
        "relation": edge.relation,
        "chance": edge.chance,
        "lag_hours": edge.lag_hours,
        "geo_scope": edge.geo_scope,
        "confidence": edge.confidence,
        "evidence_ids": list(edge.evidence_ids),
        "severity_lives": edge.severity_lives,
        "severity_money": edge.severity_money,
        "value_basis": edge.value_basis,
        "source_ids": list(edge.source_ids),
        "method": edge.method,
    }


class RippleGraph:
    """Public graph wrapper. Callers never receive the NetworkX object."""

    def __init__(self) -> None:
        self._graph = nx.MultiDiGraph()
        self.graph_id = ""
        self.title = ""
        self.path: Path | None = None

    def load(self, path: str | Path) -> None:
        graph_path = Path(path)
        payload = json.loads(graph_path.read_text(encoding="utf-8"))
        self._graph = nx.MultiDiGraph()
        self.graph_id = payload.get("graph_id", graph_path.stem)
        self.title = payload.get("title", self.graph_id)
        for raw in payload.get("nodes", []):
            self.add_node(node_from_dict(raw))
        for raw in payload.get("edges", []):
            edge = edge_from_dict(raw)
            if edge.relation in {"located_in", "serves"} and not self.has_node(edge.target):
                # Geography labels are allowed as dangling targets.
                self._graph.add_edge(
                    edge.source,
                    edge.target,
                    key=edge.relation,
                    **edge_to_dict(edge),
                )
            else:
                self.add_edge(edge)
        self.path = graph_path

    def save(self, path: str | Path | None = None) -> Path:
        target = Path(path) if path is not None else self.path
        if target is None:
            raise GraphError("No graph path given for save.")
        payload = {
            "graph_id": self.graph_id,
            "title": self.title,
            "nodes": [node_to_dict(node) for node in self.list_nodes()],
            "edges": [edge_to_dict(edge) for edge in self.list_edges()],
        }
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        self.path = target
        return target

    def has_node(self, node_id: str) -> bool:
        return node_id in self._graph and "node_type" in self._graph.nodes[node_id]

    def get_node(self, node_id: str) -> Node:
        if not self.has_node(node_id):
            raise GraphError(f"Unknown node: {node_id}")
        data = dict(self._graph.nodes[node_id])
        data["node_id"] = node_id
        return node_from_dict(data)

    def list_nodes(self, node_type: NodeType | None = None) -> list[Node]:
        nodes = []
        for node_id, data in self._graph.nodes(data=True):
            if "node_type" not in data:
                continue
            node = self.get_node(node_id)
            if node_type is None or node.node_type == node_type:
                nodes.append(node)
        return nodes

    def list_edges(self) -> list[Edge]:
        edges = []
        for source, target, key, data in self._graph.edges(keys=True, data=True):
            payload = dict(data)
            payload["source"] = source
            payload["target"] = target
            payload["relation"] = data.get("relation", key)
            edges.append(edge_from_dict(payload))
        return edges

    def outgoing_edges(self, node_id: str) -> list[Edge]:
        if node_id not in self._graph:
            raise GraphError(f"Unknown node: {node_id}")
        edges = []
        for _, target, key, data in self._graph.out_edges(node_id, keys=True, data=True):
            payload = dict(data)
            payload["source"] = node_id
            payload["target"] = target
            payload["relation"] = data.get("relation", key)
            edges.append(edge_from_dict(payload))
        return edges

    def incoming_edges(self, node_id: str) -> list[Edge]:
        if node_id not in self._graph:
            raise GraphError(f"Unknown node: {node_id}")
        edges = []
        for source, _, key, data in self._graph.in_edges(node_id, keys=True, data=True):
            payload = dict(data)
            payload["source"] = source
            payload["target"] = node_id
            payload["relation"] = data.get("relation", key)
            edges.append(edge_from_dict(payload))
        return edges

    def add_node(self, node: Node) -> None:
        if node.node_type not in NODE_TYPES:
            raise GraphError(f"Invalid node type: {node.node_type}")
        self._validate_node(node)
        if self.has_node(node.node_id):
            raise GraphError(f"Node already exists: {node.node_id}")
        self._graph.add_node(node.node_id, **node_to_dict(node))

    def update_node(self, node_id: str, **changes: Any) -> Node:
        node = self.get_node(node_id)
        payload = node_to_dict(node)
        payload.update(changes)
        payload["node_id"] = node_id
        updated = node_from_dict(payload)
        if updated.node_type not in NODE_TYPES:
            raise GraphError(f"Invalid node type: {updated.node_type}")
        self._validate_node(updated)
        self._graph.nodes[node_id].clear()
        self._graph.nodes[node_id].update(node_to_dict(updated))
        return updated

    def remove_node(self, node_id: str) -> None:
        if not self.has_node(node_id):
            raise GraphError(f"Unknown node: {node_id}")
        self._graph.remove_node(node_id)

    def add_edge(self, edge: Edge) -> None:
        self._validate_edge(edge)
        if not self.has_node(edge.source):
            raise GraphError(f"Unknown source node: {edge.source}")
        if edge.relation not in {"located_in", "serves"} and not self.has_node(edge.target):
            raise GraphError(f"Unknown target node: {edge.target}")
        if self._graph.has_edge(edge.source, edge.target, key=edge.relation):
            raise GraphError(
                f"Edge already exists: {edge.source} -> {edge.target} ({edge.relation})"
            )
        self._graph.add_edge(
            edge.source,
            edge.target,
            key=edge.relation,
            **edge_to_dict(edge),
        )

    def update_edge(self, source: str, target: str, relation: Relation, **changes: Any) -> Edge:
        if not self._graph.has_edge(source, target, key=relation):
            raise GraphError(f"Unknown edge: {source} -> {target} ({relation})")
        current = edge_from_dict(
            {
                **self._graph.edges[source, target, relation],
                "source": source,
                "target": target,
                "relation": relation,
            }
        )
        payload = edge_to_dict(current)
        payload.update(changes)
        payload["source"] = source
        payload["target"] = target
        payload["relation"] = relation
        updated = edge_from_dict(payload)
        self._validate_edge(updated)
        self._graph.edges[source, target, relation].clear()
        self._graph.edges[source, target, relation].update(edge_to_dict(updated))
        return updated

    def remove_edge(self, source: str, target: str, relation: Relation) -> None:
        if not self._graph.has_edge(source, target, key=relation):
            raise GraphError(f"Unknown edge: {source} -> {target} ({relation})")
        self._graph.remove_edge(source, target, key=relation)

    def mitigation_factor(self, node_id: str) -> float:
        factor = 1.0
        for edge in self.incoming_edges(node_id):
            if edge.relation == "mitigates":
                factor *= max(0.0, 1.0 - edge.chance)
        return factor

    def clone(self) -> "RippleGraph":
        cloned = RippleGraph()
        cloned._graph = deepcopy(self._graph)
        cloned.graph_id = self.graph_id
        cloned.title = self.title
        cloned.path = self.path
        return cloned

    def _validate_node(self, node: Node) -> None:
        if node.lives is not None and node.lives < 0:
            raise GraphError("Node lives must be >= 0.")
        if node.money_nis is not None and node.money_nis < 0:
            raise GraphError("Node money_nis must be >= 0.")
        if node.location is not None:
            if not -90.0 <= node.location.lat <= 90.0:
                raise GraphError("Node latitude must be in [-90, 90].")
            if not -180.0 <= node.location.lon <= 180.0:
                raise GraphError("Node longitude must be in [-180, 180].")
            if node.location.geometry not in {"point", "line", "polygon"}:
                raise GraphError("Node geometry must be point, line, or polygon.")

    def _validate_edge(self, edge: Edge) -> None:
        if edge.relation not in ALL_RELATIONS:
            raise GraphError(f"Invalid relation: {edge.relation}")
        if not 0.0 <= edge.chance <= 1.0:
            raise GraphError("Edge chance must be in [0, 1].")
        if not 0.0 <= edge.confidence <= 1.0:
            raise GraphError("Edge confidence must be in [0, 1].")
        if not 0.0 <= edge.severity_lives <= 1.0:
            raise GraphError("Edge severity_lives must be in [0, 1].")
        if not 0.0 <= edge.severity_money <= 1.0:
            raise GraphError("Edge severity_money must be in [0, 1].")


def load_graph(path: str | Path) -> RippleGraph:
    graph = RippleGraph()
    graph.load(path)
    return graph
