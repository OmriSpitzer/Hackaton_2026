"""Arrow drafts used while collecting and enriching couplings."""

from __future__ import annotations

from dataclasses import dataclass, field, replace

from ripple.api_types import Edge, Relation


def _clip(value: float) -> float:
    return round(min(0.99, max(0.01, value)), 3)


@dataclass
class EdgeDraft:
    source: str
    target: str
    relation: Relation
    chance: float = 0.5
    source_ids: tuple[str, ...] = ()
    method: str | None = None
    lag_hours: float | None = None
    geo_scope: str | None = None
    confidence: float = 0.7
    evidence_ids: tuple[str, ...] = ()
    severity_lives: float = 1.0
    severity_money: float = 1.0
    value_basis: str | None = "estimate"
    extras: dict = field(default_factory=dict)

    def key(self) -> tuple[str, str, str]:
        return (self.source, self.target, self.relation)

    def enrich_from(self, other: "EdgeDraft") -> None:
        self.source_ids = tuple(dict.fromkeys(self.source_ids + other.source_ids))
        if other.method and (self.value_basis != "theory" or other.value_basis == "theory"):
            self.method = other.method
        if other.value_basis == "theory" or self.value_basis != "theory":
            self.chance = other.chance
            self.severity_lives = other.severity_lives
            self.severity_money = other.severity_money
            self.confidence = other.confidence
            self.value_basis = other.value_basis or self.value_basis
        if other.lag_hours is not None:
            self.lag_hours = other.lag_hours
        if other.geo_scope and not self.geo_scope:
            self.geo_scope = other.geo_scope
        self.extras.update(other.extras)

    def to_edge(self) -> Edge:
        return Edge(
            source=self.source,
            target=self.target,
            relation=self.relation,
            chance=_clip(self.chance),
            lag_hours=None if self.lag_hours is None else round(self.lag_hours, 3),
            geo_scope=self.geo_scope,
            confidence=round(min(1.0, max(0.0, self.confidence)), 3),
            evidence_ids=self.evidence_ids,
            severity_lives=round(min(1.0, max(0.0, self.severity_lives)), 3),
            severity_money=round(min(1.0, max(0.0, self.severity_money)), 3),
            value_basis=self.value_basis,
            source_ids=self.source_ids,
            method=self.method,
        )


def merge_edge_drafts(drafts: list[EdgeDraft]) -> list[EdgeDraft]:
    by_key: dict[tuple[str, str, str], EdgeDraft] = {}
    ordered: list[EdgeDraft] = []
    for draft in drafts:
        current = by_key.get(draft.key())
        if current is None:
            clone = replace(draft, extras=dict(draft.extras), source_ids=tuple(draft.source_ids))
            by_key[draft.key()] = clone
            ordered.append(clone)
            continue
        current.enrich_from(draft)
    return ordered
