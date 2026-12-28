"""Structural located_in and serves arrows."""

from __future__ import annotations

from ripple.inventory.arrows.draft import EdgeDraft
from ripple.inventory.context import AreaContext
from ripple.inventory.draft import NodeDraft


def collect_structure(context: AreaContext, nodes: list[NodeDraft]) -> list[EdgeDraft]:
    localities = [node for node in nodes if node.data_type == "locality"]
    if not localities:
        return []
    locality = localities[0]
    drafts: list[EdgeDraft] = []
    for node in nodes:
        if node.node_id == locality.node_id:
            continue
        drafts.append(
            EdgeDraft(
                source=node.node_id,
                target=locality.node_id,
                relation="located_in",
                chance=1.0,
                source_ids=("cbs_localities",),
                method="locality_membership",
                geo_scope=context.scope,
                confidence=1.0,
                severity_lives=0.0,
                severity_money=0.0,
                value_basis="documented",
            )
        )
    return drafts
