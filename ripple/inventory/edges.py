"""Compatibility wrapper. Arrow construction lives in ripple.inventory.arrows."""

from __future__ import annotations

from ripple.api_types import Edge
from ripple.inventory.arrows import build_arrows
from ripple.inventory.context import NAHARIYA
from ripple.inventory.draft import NodeDraft


def build_edges(drafts: list[NodeDraft]) -> list[Edge]:
    return build_arrows(NAHARIYA, drafts)
