"""Ministry of Housing elderly housing collector."""

from __future__ import annotations

from ripple.inventory.context import AreaContext
from ripple.inventory.draft import NodeDraft
from ripple.inventory.http import ckan_search, load_cached_json, save_cached_json

RESOURCE_ID = "0c6fa0a9-a0ef-4860-aa42-ba4d4c78caa4"


def fetch_elderly_housing_gis(context: AreaContext, force: bool = False) -> list[dict]:
    cache = context.cache_path("elderly_housing_gis")
    cached = None if force else load_cached_json(cache)
    if cached is not None:
        return cached
    records = ckan_search(RESOURCE_ID, filters={"CityCode": context.cbs_locality_code})
    save_cached_json(cache, records)
    return records


def collect_elderly_housing_gis(context: AreaContext, records: list[dict] | None = None) -> list[NodeDraft]:
    rows = records if records is not None else fetch_elderly_housing_gis(context)
    drafts: list[NodeDraft] = []
    for row in rows:
        city = row.get("CityCode")
        if city not in (None, "") and int(city) != context.cbs_locality_code:
            continue
        lat, lon = row.get("Latitude"), row.get("Longitude")
        if lat in (None, "") or lon in (None, ""):
            continue
        name = str(row.get("HomeName") or row.get("Address") or "Elderly housing")
        address = f"{row.get('Address')}, {context.name}" if row.get("Address") else f"{name}, {context.name}"
        units = float(row.get("HousingUnits") or 40)
        drafts.append(
            NodeDraft(
                node_id=f"senior_home_{name}_{row.get('Address', '')}".replace(" ", "_"),
                node_type="asset",
                name=name,
                data_type="senior_home",
                source_ids=("elderly_housing_gis",),
                lat=float(lat),
                lon=float(lon),
                itm_x=float(row["X"]) if row.get("X") not in (None, "") else None,
                itm_y=float(row["Y"]) if row.get("Y") not in (None, "") else None,
                address=address,
                cbs_locality_code=context.cbs_locality_code,
                source_feature_id=str(row.get("_id") or name),
                lives=units,
                money_nis=units * 400000,
                geo_scope=context.scope,
                notify=("MDA", "municipality"),
            )
        )
    return drafts
