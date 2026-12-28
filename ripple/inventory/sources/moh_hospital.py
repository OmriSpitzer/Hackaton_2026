"""Hospital existence from the directory, coordinates from OSM."""

from __future__ import annotations

from ripple.inventory.context import AreaContext
from ripple.inventory.draft import NodeDraft
from ripple.inventory.http import load_cached_json, save_cached_json
from ripple.inventory.sources.osm_hot import collect_osm_hot, fetch_osm_hot


def fetch_moh_hospitals(context: AreaContext, force: bool = False) -> list[dict]:
    cache = context.cache_path("moh_hospital_directory")
    cached = None if force else load_cached_json(cache)
    if cached is not None:
        return cached
    records: list[dict] = []
    save_cached_json(cache, records)
    return records


def collect_moh_hospitals(context: AreaContext, records: list[dict] | None = None) -> list[NodeDraft]:
    rows = records if records is not None else fetch_moh_hospitals(context)
    drafts: list[NodeDraft] = []
    for row in rows:
        name = str(row.get("Eng_Description_Hospital") or row.get("name") or "")
        if context.name.lower() not in name.lower() and context.name not in str(row.values()):
            continue
        drafts.append(
            NodeDraft(
                node_id=f"hospital_{row.get('Hospital_Code') or name}".replace(" ", "_"),
                node_type="asset",
                name=name,
                data_type="hospital",
                source_ids=("moh_hospital_directory",),
                address=str(row.get("address") or f"{name}, {context.name}"),
                source_feature_id=str(row.get("Hospital_Code") or name),
                lives=400,
                money_nis=800000000,
                geo_scope=context.scope,
                notify=("Health_Ministry", "MDA"),
            )
        )
    return drafts


def enrich_osm_hospitals(context: AreaContext, payload: dict | None = None) -> list[NodeDraft]:
    data = payload if payload is not None else fetch_osm_hot(context)
    return [draft for draft in collect_osm_hot(context, data) if draft.data_type == "hospital"]
