"""CBS locality collector and coordinate enrichment."""

from __future__ import annotations

from ripple.inventory.context import AreaContext
from ripple.inventory.draft import NodeDraft
from ripple.inventory.geo import itm_to_wgs84
from ripple.inventory.http import ckan_search, load_cached_json, save_cached_json


def fetch_cbs_localities(context: AreaContext, force: bool = False) -> list[dict]:
    cache = context.cache_path("cbs_localities")
    cached = None if force else load_cached_json(cache)
    if cached is not None:
        return cached
    records: list[dict] = []
    try:
        records = ckan_search("5c78e9fa-c2e2-4771-93ff-7f400a12f7ba", q=str(context.cbs_locality_code))
    except Exception:
        records = []
    save_cached_json(cache, records)
    return records


def collect_cbs_localities(context: AreaContext, records: list[dict] | None = None) -> list[NodeDraft]:
    rows = records if records is not None else fetch_cbs_localities(context)
    drafts: list[NodeDraft] = []
    matched = False
    for row in rows:
        code = row.get("locality_code") or row.get("סמל_ישוב") or row.get("SEMEL_YISHUV") or row.get("city_code")
        if code not in (None, "") and int(float(code)) != context.cbs_locality_code:
            continue
        name = str(row.get("english_name") or row.get("שם_ישוב_לועזי") or context.name)
        coords = str(row.get("itm_coordinates") or row.get("coordinates") or "")
        itm_x = row.get("itm_x")
        itm_y = row.get("itm_y")
        lat = row.get("lat")
        lon = row.get("lon")
        if (itm_x in (None, "") or itm_y in (None, "")) and coords:
            parts = coords.replace(",", " ").split()
            if len(parts) >= 2:
                itm_x, itm_y = parts[0], parts[1]
        if lat in (None, "") and itm_x not in (None, "") and itm_y not in (None, ""):
            lat, lon = itm_to_wgs84(float(itm_x), float(itm_y))
        drafts.append(
            NodeDraft(
                node_id=f"locality_{context.cbs_locality_code}",
                node_type="asset",
                name=name,
                data_type="locality",
                source_ids=("cbs_localities",),
                lat=float(lat) if lat not in (None, "") else None,
                lon=float(lon) if lon not in (None, "") else None,
                itm_x=float(itm_x) if itm_x not in (None, "") else None,
                itm_y=float(itm_y) if itm_y not in (None, "") else None,
                address=context.name,
                geometry="polygon",
                cbs_locality_code=context.cbs_locality_code,
                source_feature_id=str(context.cbs_locality_code),
                elevation_m=float(row["elevation"]) if row.get("elevation") not in (None, "") else None,
                lives=float(row.get("population") or 0) or None,
                geo_scope=context.scope,
            )
        )
        matched = True
    if not matched:
        drafts.append(
            NodeDraft(
                node_id=f"locality_{context.cbs_locality_code}",
                node_type="asset",
                name=context.name,
                data_type="locality",
                source_ids=("cbs_localities",),
                address=context.name,
                geometry="polygon",
                cbs_locality_code=context.cbs_locality_code,
                source_feature_id=str(context.cbs_locality_code),
                geo_scope=context.scope,
            )
        )
    return drafts


def enrich_cbs_localities(context: AreaContext, records: list[dict] | None = None) -> list[NodeDraft]:
    return collect_cbs_localities(context, records)
