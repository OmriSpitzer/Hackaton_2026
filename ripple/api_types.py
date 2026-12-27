"""Shared dataclasses for the Adva public API."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Literal

Relation = Literal[
    "causes",
    "depends_on",
    "common_cause",
    "correlates",
    "mitigates",
    "located_in",
    "serves",
]
NodeType = Literal["driver", "hazard", "asset", "service", "outcome", "barrier"]
Combine = Literal["or", "and"]


@dataclass
class Node:
    node_id: str
    node_type: NodeType
    name: str
    value: float | None = None
    geo_scope: str | None = None
    notify: tuple[str, ...] = ()
    combine: Combine = "or"
    requires: tuple[str, ...] = ()


@dataclass
class Edge:
    source: str
    target: str
    relation: Relation
    chance: float
    lag_hours: float | None = None
    geo_scope: str | None = None
    confidence: float = 1.0
    evidence_ids: tuple[str, ...] = ()


@dataclass(frozen=True)
class Drop:
    node_id: str
    timestamp: datetime
    source: str
    severity: float | None = None
    confidence: float = 1.0


@dataclass(frozen=True)
class RippleAlert:
    node_id: str
    ripple_chance: float
    value: float
    crest: float
    relation: Relation
    path: tuple[str, ...]
    notify: tuple[str, ...]
    evidence: tuple[str, ...]


@dataclass(frozen=True)
class ReplayStep:
    drop: Drop
    alerts: tuple[RippleAlert, ...]


@dataclass(frozen=True)
class ReplayResult:
    case_id: str
    steps: tuple[ReplayStep, ...]
    hit_node_ids: tuple[str, ...]
    missed_node_ids: tuple[str, ...]
    false_alarm_node_ids: tuple[str, ...]
    calm_node_ids: tuple[str, ...] = ()
    calm_reasons: tuple[tuple[str, str], ...] = ()
