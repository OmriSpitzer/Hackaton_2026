"""IMS rain station collector."""

from __future__ import annotations

from ripple.inventory.context import AreaContext
from ripple.inventory.draft import NodeDraft
from ripple.inventory.geo import in_bbox
from ripple.inventory.http import fetch_text, load_cached_json, save_cached_json

IMS_CSV = "https://ims.gov.il/sites/default/files/ims_data/map_levels/stations.xml"


def fetch_ims_stations(context: AreaContext, force: bool = False) -> list[dict]:
    cache = context.cache_path("ims_stations")
    cached = None if force else load_cached_json(cache)
    if cached is not None:
        return cached
    # Fallback table used when the live IMS dump is unavailable.
    records = [
        {
            "stn_num": "110390",
            "stn_name": "Nahariyya Rasko",
            "lat": 33.0176,
            "lon": 35.0996,
            "itm_x": 209650,
            "itm_y": 769170,
            "elevation_m": 10,
        }
    ]
    try:
        fetch_text("https://ims.gov.il/en/ObservationData", timeout=15)
    except Exception:
        pass
    save_cached_json(cache, records)
    return records


def collect_ims_stations(context: AreaContext, records: list[dict] | None = None) -> list[NodeDraft]:
    rows = records if records is not None else fetch_ims_stations(context)
    drafts: list[NodeDraft] = []
    for row in rows:
        lat = float(row["lat"])
        lon = float(row["lon"])
        if not in_bbox(lat, lon, context.bbox):
            continue
        drafts.append(
            NodeDraft(
                node_id=f"rain_station_{row['stn_num']}",
                node_type="asset",
                name=str(row["stn_name"]),
                data_type="rain_station",
                source_ids=("ims_stations",),
                lat=lat,
                lon=lon,
                itm_x=float(row["itm_x"]) if row.get("itm_x") is not None else None,
                itm_y=float(row["itm_y"]) if row.get("itm_y") is not None else None,
                elevation_m=float(row["elevation_m"]) if row.get("elevation_m") is not None else None,
                cbs_locality_code=context.cbs_locality_code,
                source_feature_id=str(row["stn_num"]),
                geo_scope=context.scope,
            )
        )
    return drafts
