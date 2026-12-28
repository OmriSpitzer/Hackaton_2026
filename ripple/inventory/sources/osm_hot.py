"""OSM / HOT collector for roads, rivers, rail, and facility fallback geometry."""

from __future__ import annotations

from ripple.inventory.context import AreaContext
from ripple.inventory.draft import NodeDraft
from ripple.inventory.geo import in_bbox
from ripple.inventory.http import load_cached_json, overpass, save_cached_json
from ripple.inventory.names import osm_waterway_names

NAMED_HIGHWAY = {
    "motorway",
    "trunk",
    "primary",
    "secondary",
    "tertiary",
    "unclassified",
    "residential",
    "living_street",
    "trunk_link",
    "primary_link",
    "secondary_link",
}


def _area_clause(context: AreaContext) -> str:
    if context.osm_relation_id is not None:
        return f"area({3600000000 + context.osm_relation_id})->.a;"
    if context.bbox is None:
        raise ValueError("AreaContext needs osm_relation_id or bbox for OSM collectors.")
    south, west, north, east = context.bbox
    return ""


def _spatial(context: AreaContext) -> str:
    if context.osm_relation_id is not None:
        return "(area.a)"
    south, west, north, east = context.bbox  # type: ignore[misc]
    return f"({south},{west},{north},{east})"


def _bbox_clause(context: AreaContext) -> str:
    if context.bbox is None:
        return ""
    south, west, north, east = context.bbox
    return f"({south},{west},{north},{east})"


def fetch_osm_hot(context: AreaContext, force: bool = False) -> dict:
    cache = context.cache_path("osm_hot")
    cached = None if force else load_cached_json(cache)
    if cached is not None:
        return cached
    spatial = _spatial(context)
    bbox = _bbox_clause(context)
    waterway_bbox = f'way["waterway"]{bbox};' if bbox and context.osm_relation_id is not None else ""
    query = f"""
    [out:json][timeout:120];
    {_area_clause(context)}
    (
      way["highway"]["name"]{spatial};
      way["waterway"]{spatial};
      {waterway_bbox}
      way["railway"]{spatial};
      nwr["amenity"="hospital"]{spatial};
      nwr["amenity"="school"]{spatial};
      nwr["amenity"="kindergarten"]{spatial};
      nwr["railway"="station"]{spatial};
    );
    out tags center geom;
    """
    payload = overpass(query)
    save_cached_json(cache, payload)
    return payload


def _center(element: dict) -> tuple[float, float] | None:
    if "lat" in element and "lon" in element:
        return float(element["lat"]), float(element["lon"])
    center = element.get("center")
    if center:
        return float(center["lat"]), float(center["lon"])
    geometry = element.get("geometry") or []
    if geometry:
        lat = sum(point["lat"] for point in geometry) / len(geometry)
        lon = sum(point["lon"] for point in geometry) / len(geometry)
        return lat, lon
    return None


def collect_osm_hot(context: AreaContext, payload: dict | None = None) -> list[NodeDraft]:
    data = payload if payload is not None else fetch_osm_hot(context)
    drafts: list[NodeDraft] = []
    for element in data.get("elements", []):
        tags = element.get("tags") or {}
        center = _center(element)
        if center is None:
            continue
        lat, lon = center
        if context.osm_relation_id is None and not in_bbox(lat, lon, context.bbox):
            continue
        feature_id = f"{element.get('type', 'way')}/{element['id']}"
        highway = tags.get("highway")
        if highway and tags.get("name") and highway in NAMED_HIGHWAY:
            road_name = tags.get("name:en") or tags["name"]
            drafts.append(
                NodeDraft(
                    node_id=f"road_{element['id']}",
                    node_type="asset",
                    name=f"{road_name} ({highway})",
                    data_type="road_section",
                    source_ids=("osm_hot",),
                    lat=lat,
                    lon=lon,
                    geometry="line",
                    cbs_locality_code=context.cbs_locality_code,
                    source_feature_id=feature_id,
                    lives=2,
                    money_nis=400000,
                    geo_scope=context.scope,
                    notify=("police", "MDA"),
                    aliases=tuple(osm_waterway_names(tags)),
                )
            )
            continue
        waterway = tags.get("waterway")
        if waterway in {"river", "stream", "canal", "drain"}:
            names = osm_waterway_names(tags)
            river_name = tags.get("name:en") or tags.get("name") or f"waterway {element['id']}"
            drafts.append(
                NodeDraft(
                    node_id=f"river_section_{element['id']}",
                    node_type="asset",
                    name=river_name,
                    data_type="river_section",
                    source_ids=("osm_hot",),
                    lat=lat,
                    lon=lon,
                    geometry="line",
                    cbs_locality_code=context.cbs_locality_code,
                    source_feature_id=feature_id,
                    lives=4,
                    money_nis=2000000,
                    geo_scope=context.scope,
                    notify=("drainage_authority",),
                    aliases=tuple(names),
                    inventory_status="culvert" if tags.get("tunnel") == "culvert" else None,
                )
            )
            continue
        railway = tags.get("railway")
        if railway == "station":
            drafts.append(
                NodeDraft(
                    node_id=f"osm_rail_station_{element['id']}",
                    node_type="asset",
                    name=tags.get("name:en") or tags.get("name") or f"Rail station {element['id']}",
                    data_type="rail_station",
                    source_ids=("osm_hot",),
                    lat=lat,
                    lon=lon,
                    address=tags.get("addr:full")
                    or ", ".join(part for part in [tags.get("addr:street"), tags.get("addr:housenumber"), context.name] if part)
                    or f"{tags.get('name') or 'Rail station'}, {context.name}",
                    source_feature_id=feature_id,
                    lives=4,
                    money_nis=25000000,
                    geo_scope=context.scope,
                    notify=("Israel_Railways", "police"),
                )
            )
            continue
        if railway in {"rail", "light_rail"}:
            rail_name = tags.get("name:en") or tags.get("name") or f"rail {element['id']}"
            drafts.append(
                NodeDraft(
                    node_id=f"rail_section_{element['id']}",
                    node_type="asset",
                    name=rail_name,
                    data_type="rail_section",
                    source_ids=("osm_hot",),
                    lat=lat,
                    lon=lon,
                    geometry="line",
                    cbs_locality_code=context.cbs_locality_code,
                    source_feature_id=feature_id,
                    lives=3,
                    money_nis=3000000,
                    geo_scope=context.scope,
                    notify=("Israel_Railways",),
                )
            )
            continue
        amenity = tags.get("amenity")
        if amenity == "hospital":
            drafts.append(
                NodeDraft(
                    node_id=f"osm_hospital_{element['id']}",
                    node_type="asset",
                    name=tags.get("name:en") or tags.get("name") or "Hospital",
                    data_type="hospital",
                    source_ids=("osm_hot",),
                    lat=lat,
                    lon=lon,
                    address=tags.get("addr:full")
                    or ", ".join(part for part in [tags.get("addr:street"), tags.get("addr:housenumber"), context.name] if part)
                    or context.name,
                    source_feature_id=feature_id,
                    lives=400,
                    money_nis=800000000,
                    geo_scope=context.scope,
                    notify=("Health_Ministry", "MDA"),
                )
            )
            continue
        if amenity in {"school", "kindergarten"}:
            drafts.append(
                NodeDraft(
                    node_id=f"osm_school_{element['id']}",
                    node_type="asset",
                    name=tags.get("name:en") or tags.get("name") or f"School {element['id']}",
                    data_type="school",
                    source_ids=("osm_hot",),
                    lat=lat,
                    lon=lon,
                    address=tags.get("addr:full")
                    or ", ".join(part for part in [tags.get("addr:street"), tags.get("addr:housenumber"), context.name] if part)
                    or None,
                    source_feature_id=feature_id,
                    lives=40,
                    money_nis=2500000,
                    geo_scope=context.scope,
                    notify=("municipality", "fire_rescue"),
                    aliases=tuple(
                        name
                        for name in (tags.get("name"), tags.get("name:he"), tags.get("name:en"))
                        if name
                    ),
                )
            )
    return drafts


def enrich_osm_roads(context: AreaContext, drafts: list[NodeDraft], payload: dict | None = None) -> None:
    data = payload if payload is not None else fetch_osm_hot(context)
    tags_by_id = {
        f"{element.get('type', 'way')}/{element['id']}": dict(element.get("tags") or {})
        for element in data.get("elements", [])
    }
    for draft in drafts:
        if draft.data_type != "road_section" or not draft.source_feature_id:
            continue
        tags = tags_by_id.get(draft.source_feature_id) or {}
        ref = tags.get("ref") or tags.get("ref:IL:cbs")
        if ref and str(ref) not in draft.name:
            draft.name = f"{draft.name} [{ref}]"
        draft.source_ids = tuple(dict.fromkeys(draft.source_ids + ("osm_hot",)))


def enrich_osm_rail_sections(context: AreaContext, drafts: list[NodeDraft], payload: dict | None = None) -> None:
    data = payload if payload is not None else fetch_osm_hot(context)
    tags_by_id = {
        f"{element.get('type', 'way')}/{element['id']}": dict(element.get("tags") or {})
        for element in data.get("elements", [])
    }
    for draft in drafts:
        if draft.data_type != "rail_section" or not draft.source_feature_id:
            continue
        tags = tags_by_id.get(draft.source_feature_id) or {}
        extra = tags.get("usage") or tags.get("service")
        if extra and extra not in draft.name:
            draft.name = f"{draft.name} ({extra})"
        if draft.cbs_locality_code is None:
            draft.cbs_locality_code = context.cbs_locality_code
        draft.source_ids = tuple(dict.fromkeys(draft.source_ids + ("osm_hot",)))


def enrich_osm_schools(context: AreaContext, drafts: list[NodeDraft], payload: dict | None = None) -> None:
    from ripple.inventory.geo import haversine_m
    from ripple.inventory.names import any_name_match

    osm_schools = [item for item in collect_osm_hot(context, payload) if item.data_type == "school"]
    schools = [item for item in drafts if item.data_type == "school"]
    for school in schools:
        match = None
        for osm in osm_schools:
            if any_name_match(school.stream_names(), osm.stream_names()):
                match = osm
                break
        if match is None and school.lat is not None:
            nearby = [
                osm
                for osm in osm_schools
                if osm.lat is not None
                and haversine_m(school.lat, school.lon or 0, osm.lat, osm.lon or 0) <= 80
            ]
            if nearby:
                match = min(
                    nearby,
                    key=lambda osm: haversine_m(school.lat or 0, school.lon or 0, osm.lat or 0, osm.lon or 0),
                )
        if match is None:
            continue
        if match.address and not school.address:
            school.address = match.address
        school.source_ids = tuple(dict.fromkeys(school.source_ids + ("osm_hot",)))
        school.aliases = tuple(dict.fromkeys(school.aliases + match.aliases + (match.name,)))
