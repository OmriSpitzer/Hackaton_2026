"""Israel Railways station collector."""

from __future__ import annotations

from ripple.inventory.context import AreaContext, text_matches_locality
from ripple.inventory.draft import NodeDraft
from ripple.inventory.geo import in_bbox, itm_to_wgs84
from ripple.inventory.http import ckan_search, load_cached_json, save_cached_json


def fetch_mot_rail_stations(context: AreaContext, force: bool = False) -> list[dict]:
    cache = context.cache_path("mot_rail_stations")
    cached = None if force else load_cached_json(cache)
    if cached is not None:
        return cached
    records = ckan_search("b6685ecf-2f87-4602-823e-af9790fd6aba")
    save_cached_json(cache, records)
    return records


def collect_mot_rail_stations(context: AreaContext, records: list[dict] | None = None) -> list[NodeDraft]:
    rows = records if records is not None else fetch_mot_rail_stations(context)
    drafts: list[NodeDraft] = []
    for row in rows:
        lat = row.get("lat") or row.get("Latitude")
        lon = row.get("lon") or row.get("Longitude")
        itm_x = row.get("X") or row.get("itm_x")
        itm_y = row.get("Y") or row.get("itm_y")
        if (lat in (None, "") or lon in (None, "")) and itm_x not in (None, "") and itm_y not in (None, ""):
            lat, lon = itm_to_wgs84(float(itm_x), float(itm_y))
        lat_f = float(lat) if lat not in (None, "") else None
        lon_f = float(lon) if lon not in (None, "") else None
        name_hint = str(row.get("ASSET_NAME") or row.get("name") or "")
        if lat_f is not None and lon_f is not None and not in_bbox(lat_f, lon_f, context.bbox):
            continue
        if lat_f is None and not text_matches_locality(name_hint, context):
            # Keep unmatched national rows out unless the current locality appears.
            if context.cbs_locality_code and name_hint:
                continue
        raw_id = row.get("ASSET_NO") or row.get("station_id") or row.get("id")
        station_id = str(int(float(raw_id))) if raw_id not in (None, "") else name_hint
        name = str(row.get("ASSET_NAME") or row.get("name") or station_id)
        address = str(row.get("address") or f"{name}, {context.name}")
        drafts.append(
            NodeDraft(
                node_id=f"rail_station_{station_id}",
                node_type="asset",
                name=name,
                data_type="rail_station",
                source_ids=("mot_rail_stations",),
                lat=lat_f,
                lon=lon_f,
                itm_x=float(itm_x) if itm_x not in (None, "") else None,
                itm_y=float(itm_y) if itm_y not in (None, "") else None,
                address=address,
                source_feature_id=station_id,
                lives=4,
                money_nis=25000000,
                geo_scope=context.scope,
                notify=("Israel_Railways", "police"),
            )
        )
    return drafts
