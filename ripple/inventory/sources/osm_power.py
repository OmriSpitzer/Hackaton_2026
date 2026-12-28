"""OSM power collector."""

from __future__ import annotations

from ripple.inventory.context import AreaContext
from ripple.inventory.draft import NodeDraft
from ripple.inventory.geo import in_bbox
from ripple.inventory.http import load_cached_json, overpass, save_cached_json
from ripple.inventory.sources.osm_hot import _area_clause, _center, _spatial


def fetch_osm_power(context: AreaContext, force: bool = False) -> dict:
    cache = context.cache_path("osm_power")
    cached = None if force else load_cached_json(cache)
    if cached is not None:
        return cached
    spatial = _spatial(context)
    query = f"""
    [out:json][timeout:90];
    {_area_clause(context)}
    (
      node["power"="tower"]{spatial};
      way["power"~"line|minor_line|cable"]{spatial};
      nwr["power"="substation"]{spatial};
    );
    out tags center geom;
    """
    payload = overpass(query)
    save_cached_json(cache, payload)
    return payload


def collect_osm_power(context: AreaContext, payload: dict | None = None) -> list[NodeDraft]:
    data = payload if payload is not None else fetch_osm_power(context)
    drafts: list[NodeDraft] = []
    for element in data.get("elements", []):
        tags = element.get("tags") or {}
        center = _center(element)
        if center is None:
            continue
        lat, lon = center
        if context.osm_relation_id is None and not in_bbox(lat, lon, context.bbox):
            continue
        feature_id = f"{element.get('type', 'node')}/{element['id']}"
        power = tags.get("power")
        if power == "tower":
            drafts.append(
                NodeDraft(
                    node_id=f"power_tower_{element['id']}",
                    node_type="asset",
                    name=tags.get("ref") or f"Power tower {element['id']}",
                    data_type="power_tower",
                    source_ids=("osm_power",),
                    lat=lat,
                    lon=lon,
                    source_feature_id=feature_id,
                    money_nis=250000,
                    geo_scope=context.scope,
                    notify=("IEC",),
                )
            )
        elif power in {"line", "minor_line", "cable"}:
            drafts.append(
                NodeDraft(
                    node_id=f"power_line_{element['id']}",
                    node_type="asset",
                    name=tags.get("name") or f"Power line {element['id']}",
                    data_type="power_line_section",
                    source_ids=("osm_power",),
                    lat=lat,
                    lon=lon,
                    geometry="line",
                    source_feature_id=feature_id,
                    money_nis=1500000,
                    geo_scope=context.scope,
                    notify=("IEC",),
                )
            )
        elif power == "substation":
            drafts.append(
                NodeDraft(
                    node_id=f"substation_{element['id']}",
                    node_type="asset",
                    name=tags.get("name:en") or tags.get("name") or f"Substation {element['id']}",
                    data_type="substation",
                    source_ids=("osm_power",),
                    lat=lat,
                    lon=lon,
                    source_feature_id=feature_id,
                    lives=5,
                    money_nis=8000000,
                    geo_scope=context.scope,
                    notify=("IEC",),
                )
            )
    return drafts


def _voltage_label(tags: dict) -> str | None:
    raw = tags.get("voltage")
    if not raw:
        return None
    try:
        volts = int(str(raw).split(";")[0])
    except ValueError:
        return str(raw)
    if volts >= 1000:
        return f"{volts // 1000} kV"
    return f"{volts} V"


def enrich_osm_power(context: AreaContext, drafts: list[NodeDraft], payload: dict | None = None) -> None:
    data = payload if payload is not None else fetch_osm_power(context)
    tags_by_id = {
        f"{element.get('type', 'node')}/{element['id']}": dict(element.get("tags") or {})
        for element in data.get("elements", [])
    }
    for draft in drafts:
        if draft.data_type not in {"power_line_section", "substation"} or not draft.source_feature_id:
            continue
        tags = tags_by_id.get(draft.source_feature_id) or {}
        voltage = _voltage_label(tags)
        extras = [part for part in (voltage, tags.get("circuits") and f"{tags['circuits']} circuits") if part]
        if extras and extras[0] not in draft.name:
            draft.name = f"{draft.name} ({', '.join(extras)})"
        draft.source_ids = tuple(dict.fromkeys(draft.source_ids + ("osm_power",)))
