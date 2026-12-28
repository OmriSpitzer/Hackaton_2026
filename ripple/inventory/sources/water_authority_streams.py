"""Water Authority named stream collector. Geometry is enriched later from OSM."""

from __future__ import annotations

from ripple.inventory.context import AreaContext
from ripple.inventory.draft import NodeDraft
from ripple.inventory.geo import in_bbox, itm_to_wgs84, line_intersects_bbox
from ripple.inventory.http import ckan_search, load_cached_json, save_cached_json
from ripple.inventory.names import (
    any_name_match,
    is_unnamed_waterway,
    normalize_stream_name,
    osm_waterway_names,
)
from ripple.inventory.sources.osm_hot import collect_osm_hot, fetch_osm_hot
from ripple.inventory.sources.water_authority_stations import fetch_water_authority_stations

RESOURCE_ID = "a5b71d6c-c2b5-4c1d-8d0a-placeholder"


def fetch_water_authority_streams(context: AreaContext, force: bool = False) -> list[dict]:
    cache = context.cache_path("water_authority_streams")
    cached = None if force else load_cached_json(cache)
    if cached is not None:
        return cached
    records: list[dict] = []
    try:
        records = ckan_search("b6b421ce-c8ad-4582-bdf2-765b5fb4fed5")
    except Exception:
        records = []
        if context.stream_ids:
            records = [
                {
                    "stream_id": stream_id,
                    "stream_name": stream_id,
                    "basin": context.name,
                }
                for stream_id in context.stream_ids
            ]
    save_cached_json(cache, records)
    return records


def _stream_id(row: dict) -> str:
    return str(row.get("stream_id") or row.get("זיהוי נחל") or row.get("מזהה נחל") or row.get("id") or "")


def _stream_name(row: dict, stream_id: str) -> str:
    return str(row.get("stream_name") or row.get("שם נחל") or row.get("name") or stream_id)


def _element_points(element: dict) -> list[tuple[float, float]]:
    geometry = element.get("geometry") or []
    if geometry:
        return [(float(point["lat"]), float(point["lon"])) for point in geometry]
    if "lat" in element and "lon" in element:
        return [(float(element["lat"]), float(element["lon"]))]
    center = element.get("center")
    if center:
        return [(float(center["lat"]), float(center["lon"]))]
    return []


def _waterway_in_area(context: AreaContext, element: dict) -> bool:
    points = _element_points(element)
    if not points:
        return False
    if context.bbox is None:
        return True
    return line_intersects_bbox(points, context.bbox)


def _osm_stream_names(context: AreaContext, osm_payload: dict | None) -> set[str]:
    payload = osm_payload if osm_payload is not None else fetch_osm_hot(context)
    names: set[str] = set()
    for element in payload.get("elements", []):
        tags = element.get("tags") or {}
        if tags.get("waterway") not in {"river", "stream", "canal", "drain"}:
            continue
        if not _waterway_in_area(context, element):
            continue
        for name in osm_waterway_names(tags):
            key = normalize_stream_name(name)
            if key and not is_unnamed_waterway(name):
                names.add(key)
    return names


def _station_basins(context: AreaContext, station_records: list[dict] | None) -> set[str]:
    rows = station_records if station_records is not None else fetch_water_authority_stations(context)
    basins: set[str] = set()
    for row in rows:
        x = row.get("נ.צ. X (רוחב)", row.get("itm_x"))
        y = row.get("נ.צ. Y (רוחב)", row.get("itm_y"))
        if x in (None, "") or y in (None, ""):
            continue
        lat, lon = itm_to_wgs84(float(x), float(y))
        if not in_bbox(lat, lon, context.bbox):
            continue
        basin = str(row.get("תחום התנקזות של נחל ראשי") or row.get("basin") or "").strip()
        key = normalize_stream_name(basin)
        if key:
            basins.add(key)
    return basins


def _river_draft(
    context: AreaContext,
    *,
    node_id: str,
    name: str,
    source_ids: tuple[str, ...],
    source_feature_id: str,
    aliases: tuple[str, ...] = (),
    basin: str | None = None,
) -> NodeDraft:
    return NodeDraft(
        node_id=node_id,
        node_type="asset",
        name=name,
        data_type="river",
        source_ids=source_ids,
        geometry="line",
        cbs_locality_code=context.cbs_locality_code,
        source_feature_id=source_feature_id,
        lives=20,
        money_nis=80000000,
        geo_scope=context.scope,
        notify=("drainage_authority", "municipality"),
        aliases=aliases,
        basin=basin,
    )


def collect_water_authority_streams(
    context: AreaContext,
    records: list[dict] | None = None,
    osm_payload: dict | None = None,
    station_records: list[dict] | None = None,
) -> list[NodeDraft]:
    rows = records if records is not None else fetch_water_authority_streams(context)
    wanted = set(context.stream_ids)
    osm_names = _osm_stream_names(context, osm_payload)
    basins = _station_basins(context, station_records)
    drafts: list[NodeDraft] = []
    for row in rows:
        stream_id = _stream_id(row)
        name = _stream_name(row, stream_id)
        if not stream_id:
            continue
        key = normalize_stream_name(name)
        in_area = bool(key) and (key in osm_names or key in basins)
        if wanted and stream_id not in wanted and not in_area:
            continue
        if not wanted and not in_area:
            continue
        drafts.append(
            _river_draft(
                context,
                node_id=f"river_{stream_id}",
                name=name,
                source_ids=("water_authority_streams",),
                source_feature_id=stream_id,
                aliases=(name,),
                basin=str(row.get("תחום התנקזות ראשי") or row.get("basin") or "") or None,
            )
        )
    return drafts


def collect_osm_only_rivers(
    context: AreaContext,
    official: list[NodeDraft],
    osm_payload: dict | None = None,
) -> list[NodeDraft]:
    payload = osm_payload if osm_payload is not None else fetch_osm_hot(context)
    official_names = [name for river in official for name in river.stream_names()]
    grouped: dict[str, NodeDraft] = {}
    for section in collect_osm_hot(context, payload):
        if section.data_type != "river_section":
            continue
        if is_unnamed_waterway(section.name) and not section.aliases:
            continue
        if context.bbox and section.source_feature_id:
            element = next(
                (
                    item
                    for item in payload.get("elements", [])
                    if f"{item.get('type', 'way')}/{item['id']}" == section.source_feature_id
                ),
                None,
            )
            if element is not None and not _waterway_in_area(context, element):
                continue
        elif context.bbox and section.lat is not None and not in_bbox(section.lat, section.lon or 0, context.bbox):
            continue
        names = [name for name in section.stream_names() if not is_unnamed_waterway(name)]
        if not names:
            continue
        if any_name_match(names, official_names):
            continue
        key = normalize_stream_name(names[0])
        if not key or key in grouped:
            if key in grouped and section.lat is not None and grouped[key].lat is None:
                grouped[key].lat = section.lat
                grouped[key].lon = section.lon
            continue
        grouped[key] = _river_draft(
            context,
            node_id=f"river_osm_{key.replace(' ', '_')}",
            name=section.name,
            source_ids=("osm_hot",),
            source_feature_id=f"osm:{key}",
            aliases=tuple(names),
        )
    return list(grouped.values())


def enrich_river_geometry(
    context: AreaContext,
    drafts: list[NodeDraft],
    osm_payload: dict | None = None,
) -> None:
    sections = [draft for draft in drafts if draft.data_type == "river_section" and draft.lat is not None]
    gauges = [draft for draft in drafts if draft.data_type == "hydrometric_station" and draft.lat is not None]
    for river in drafts:
        if river.data_type != "river":
            continue
        named = [
            section
            for section in sections
            if any_name_match(river.stream_names(), section.stream_names())
        ]
        in_area = [
            section
            for section in named
            if section.lat is not None and in_bbox(section.lat, section.lon or 0, context.bbox)
        ]
        gauge = next(
            (
                item
                for item in gauges
                if any_name_match(river.stream_names(), (item.basin or "", item.name, *item.aliases))
            ),
            None,
        )
        match = in_area[0] if in_area else gauge or (named[0] if named else None)
        if match is None:
            continue
        if river.lat is not None and river.lon is not None and in_bbox(river.lat, river.lon, context.bbox):
            continue
        river.lat = match.lat
        river.lon = match.lon
        extra = "osm_hot" if match.data_type == "river_section" else "water_authority_stations"
        river.source_ids = tuple(dict.fromkeys(river.source_ids + (extra,)))


def enrich_river_sections(
    context: AreaContext,
    drafts: list[NodeDraft],
    osm_payload: dict | None = None,
    records: list[dict] | None = None,
) -> None:
    payload = osm_payload if osm_payload is not None else fetch_osm_hot(context)
    rows = records if records is not None else fetch_water_authority_streams(context)
    tags_by_id = {
        f"{element.get('type', 'way')}/{element['id']}": dict(element.get("tags") or {})
        for element in payload.get("elements", [])
    }
    official = [draft for draft in drafts if draft.data_type == "river" and "water_authority_streams" in draft.source_ids]
    official_by_name = []
    for row in rows:
        stream_id = _stream_id(row)
        name = _stream_name(row, stream_id)
        official_by_name.append((name, stream_id))
    for section in drafts:
        if section.data_type != "river_section":
            continue
        tags = tags_by_id.get(section.source_feature_id or "") or {}
        names = osm_waterway_names(tags)
        if names:
            section.aliases = tuple(dict.fromkeys(section.aliases + tuple(names)))
            hebrew = tags.get("name:he") or tags.get("name")
            if hebrew and is_unnamed_waterway(section.name):
                section.name = str(hebrew)
        if tags.get("tunnel") == "culvert":
            section.inventory_status = "culvert"
        matched = next(
            (
                river
                for river in official
                if any_name_match(section.stream_names(), river.stream_names())
            ),
            None,
        )
        if matched is None:
            matched_row = next(
                (
                    name
                    for name, _stream_id in official_by_name
                    if any_name_match(section.stream_names(), (name,))
                ),
                None,
            )
            if matched_row:
                section.source_ids = tuple(dict.fromkeys(section.source_ids + ("water_authority_streams", "osm_hot")))
            continue
        section.source_ids = tuple(dict.fromkeys(section.source_ids + ("water_authority_streams", "osm_hot")))
        if matched.basin:
            section.basin = matched.basin
