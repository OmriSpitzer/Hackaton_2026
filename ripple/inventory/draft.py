"""Node drafts used while collecting and enriching inventory."""

from __future__ import annotations

from dataclasses import dataclass, field, replace

from ripple.api_types import Location, Node
from ripple.inventory.geo import itm_to_wgs84, wgs84_to_itm


@dataclass
class NodeDraft:
    node_id: str
    node_type: str
    name: str
    data_type: str
    source_ids: tuple[str, ...]
    lat: float | None = None
    lon: float | None = None
    itm_x: float | None = None
    itm_y: float | None = None
    address: str | None = None
    geometry: str = "point"
    cbs_locality_code: int | None = None
    source_feature_id: str | None = None
    elevation_m: float | None = None
    lives: float | None = None
    money_nis: float | None = None
    geo_scope: str | None = None
    notify: tuple[str, ...] = ()
    value_basis: str | None = "estimate"
    evidence_ids: tuple[str, ...] = ()
    inventory_status: str | None = None
    extra_keys: tuple[str, ...] = field(default_factory=tuple)
    aliases: tuple[str, ...] = ()
    basin: str | None = None

    def match_key(self) -> tuple[str, str] | None:
        if self.source_feature_id:
            return (self.data_type, str(self.source_feature_id))
        return None

    def fill_coordinates(self) -> None:
        if self.lat is None or self.lon is None:
            if self.itm_x is not None and self.itm_y is not None:
                self.lat, self.lon = itm_to_wgs84(self.itm_x, self.itm_y)
        if self.itm_x is None or self.itm_y is None:
            if self.lat is not None and self.lon is not None:
                self.itm_x, self.itm_y = wgs84_to_itm(self.lat, self.lon)

    def enrich_from(self, other: "NodeDraft") -> None:
        if other.name and (not self.name or self.name == self.node_id):
            self.name = other.name
        for field_name in (
            "lat",
            "lon",
            "itm_x",
            "itm_y",
            "address",
            "elevation_m",
            "lives",
            "money_nis",
            "cbs_locality_code",
            "source_feature_id",
        ):
            if getattr(self, field_name) in (None, "") and getattr(other, field_name) not in (None, ""):
                setattr(self, field_name, getattr(other, field_name))
        if other.geometry and self.geometry == "point" and other.geometry != "point":
            self.geometry = other.geometry
        self.source_ids = tuple(dict.fromkeys(self.source_ids + other.source_ids))
        if other.inventory_status and not self.inventory_status:
            self.inventory_status = other.inventory_status
        if other.aliases:
            self.aliases = tuple(dict.fromkeys(self.aliases + other.aliases))
        if other.basin and not self.basin:
            self.basin = other.basin
        if other.value_basis == "documented":
            self.value_basis = "documented"
        if other.evidence_ids:
            self.evidence_ids = tuple(dict.fromkeys(self.evidence_ids + other.evidence_ids))

    def stream_names(self) -> tuple[str, ...]:
        return tuple(dict.fromkeys((self.name, *self.aliases)))

    def to_node(self) -> Node:
        self.fill_coordinates()
        if self.lat is None or self.lon is None:
            raise ValueError(f"Node {self.node_id} is missing coordinates after enrichment.")
        return Node(
            node_id=self.node_id,
            node_type=self.node_type,  # type: ignore[arg-type]
            name=self.name,
            lives=self.lives,
            money_nis=self.money_nis,
            geo_scope=self.geo_scope,
            notify=self.notify,
            value_basis=self.value_basis,
            evidence_ids=self.evidence_ids,
            data_type=self.data_type,
            location=Location(
                lat=round(self.lat, 6),
                lon=round(self.lon, 6),
                itm_x=None if self.itm_x is None else round(self.itm_x, 2),
                itm_y=None if self.itm_y is None else round(self.itm_y, 2),
                address=self.address,
                geometry=self.geometry,  # type: ignore[arg-type]
                cbs_locality_code=self.cbs_locality_code,
                source_feature_id=self.source_feature_id,
                elevation_m=self.elevation_m,
            ),
            source_ids=self.source_ids,
            inventory_status=self.inventory_status,
        )


SECTION_TYPES = {"road_section", "river_section", "rail_section", "power_line_section"}


def merge_drafts(drafts: list[NodeDraft]) -> list[NodeDraft]:
    by_id: dict[str, NodeDraft] = {}
    by_feature: dict[tuple[str, str], str] = {}
    by_name: dict[tuple[str, str], str] = {}
    merged: list[NodeDraft] = []

    def remember(draft: NodeDraft) -> None:
        by_id[draft.node_id] = draft
        key = draft.match_key()
        if key:
            by_feature[key] = draft.node_id
        if draft.data_type not in SECTION_TYPES:
            by_name[(draft.data_type, draft.name.strip().lower())] = draft.node_id

    for draft in drafts:
        existing_id = None
        if draft.node_id in by_id:
            existing_id = draft.node_id
        elif draft.match_key() and draft.match_key() in by_feature:
            existing_id = by_feature[draft.match_key()]
        elif (
            draft.data_type not in SECTION_TYPES
            and (draft.data_type, draft.name.strip().lower()) in by_name
        ):
            existing_id = by_name[(draft.data_type, draft.name.strip().lower())]
        if existing_id is None:
            clone = replace(draft)
            merged.append(clone)
            remember(clone)
            continue
        current = by_id[existing_id]
        current.enrich_from(draft)
        remember(current)
    return merged
