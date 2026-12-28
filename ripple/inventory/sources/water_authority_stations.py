"""Water Authority hydrometric station collector."""

from __future__ import annotations

from ripple.inventory.context import AreaContext
from ripple.inventory.draft import NodeDraft
from ripple.inventory.geo import in_bbox, itm_to_wgs84
from ripple.inventory.http import ckan_search, load_cached_json, save_cached_json

RESOURCE_ID = "a0522b41-00ad-4367-a00a-2d97b050ec1d"


def fetch_water_authority_stations(context: AreaContext, force: bool = False) -> list[dict]:
    cache = context.cache_path("water_authority_stations")
    cached = None if force else load_cached_json(cache)
    if cached is not None:
        return cached
    records = ckan_search(RESOURCE_ID, limit=500)
    save_cached_json(cache, records)
    return records


def collect_water_authority_stations(context: AreaContext, records: list[dict] | None = None) -> list[NodeDraft]:
    rows = records if records is not None else fetch_water_authority_stations(context)
    drafts: list[NodeDraft] = []
    for row in rows:
        x = row.get("נ.צ. X (רוחב)", row.get("itm_x"))
        y = row.get("נ.צ. Y (רוחב)", row.get("itm_y"))
        if x in (None, "") or y in (None, ""):
            continue
        itm_x, itm_y = float(x), float(y)
        lat, lon = itm_to_wgs84(itm_x, itm_y)
        if not in_bbox(lat, lon, context.bbox):
            continue
        station_id = str(row.get("זיהוי תחנה", row.get("station_id")))
        english = str(row.get("שם אנגלית") or row.get("english_name") or "").strip()
        hebrew = str(row.get("שם עברית") or row.get("hebrew_name") or "").strip()
        name = english or hebrew or station_id
        basin = str(row.get("תחום התנקזות של נחל ראשי") or row.get("basin") or "").strip() or None
        drafts.append(
            NodeDraft(
                node_id=f"hydrometric_{station_id}",
                node_type="asset",
                name=name,
                data_type="hydrometric_station",
                source_ids=("water_authority_stations",),
                lat=lat,
                lon=lon,
                itm_x=itm_x,
                itm_y=itm_y,
                source_feature_id=station_id,
                money_nis=200000,
                geo_scope=context.scope,
                notify=("drainage_authority",),
                aliases=tuple(part for part in (english, hebrew) if part),
                basin=basin,
            )
        )
    return drafts


def enrich_water_authority_stations(
    context: AreaContext,
    drafts: list[NodeDraft],
    records: list[dict] | None = None,
) -> None:
    rows = records if records is not None else fetch_water_authority_stations(context)
    by_id = {str(row.get("זיהוי תחנה", row.get("station_id"))): row for row in rows}
    for draft in drafts:
        if draft.data_type != "hydrometric_station" or not draft.source_feature_id:
            continue
        row = by_id.get(str(draft.source_feature_id))
        if row is None:
            continue
        hebrew = str(row.get("שם עברית") or row.get("hebrew_name") or "").strip()
        english = str(row.get("שם אנגלית") or row.get("english_name") or "").strip()
        status = str(row.get("סטטוס תחנה נוכחי") or row.get("status") or "").strip()
        basin = str(row.get("תחום התנקזות של נחל ראשי") or row.get("basin") or "").strip()
        if hebrew and hebrew not in draft.name:
            draft.name = f"{draft.name} ({hebrew})" if draft.name else hebrew
        if status:
            draft.inventory_status = status
        if basin:
            draft.basin = basin
        draft.aliases = tuple(dict.fromkeys(draft.aliases + tuple(part for part in (english, hebrew, basin) if part)))
        draft.source_ids = tuple(dict.fromkeys(draft.source_ids + ("water_authority_stations",)))
