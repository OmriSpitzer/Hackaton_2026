"""Run source collectors and merge existence plus enrichment."""

from __future__ import annotations

from ripple.inventory.context import AreaContext
from ripple.inventory.draft import NodeDraft, merge_drafts
from ripple.inventory.arrows.geometry import index_osm_geometry
from ripple.inventory.geo import in_bbox, line_intersects_bbox
from ripple.inventory.sources.cbs_localities import collect_cbs_localities, enrich_cbs_localities
from ripple.inventory.sources.elderly_housing_gis import collect_elderly_housing_gis
from ripple.inventory.sources.ims_stations import collect_ims_stations
from ripple.inventory.sources.moh_hospital import collect_moh_hospitals, enrich_osm_hospitals
from ripple.inventory.sources.molsa_nursing_homes import collect_molsa_nursing_homes
from ripple.inventory.sources.mosdot_edu import collect_mosdot_edu
from ripple.inventory.sources.mot_rail_stations import collect_mot_rail_stations
from ripple.inventory.sources.osm_hot import (
    collect_osm_hot,
    enrich_osm_rail_sections,
    enrich_osm_roads,
    enrich_osm_schools,
    fetch_osm_hot,
)
from ripple.inventory.sources.osm_power import collect_osm_power, enrich_osm_power, fetch_osm_power
from ripple.inventory.sources.water_authority_stations import (
    collect_water_authority_stations,
    enrich_water_authority_stations,
    fetch_water_authority_stations,
)
from ripple.inventory.sources.water_authority_streams import (
    collect_osm_only_rivers,
    collect_water_authority_streams,
    enrich_river_geometry,
    enrich_river_sections,
    fetch_water_authority_streams,
)


KEEP_OUTSIDE_BBOX = {
    "hydrometric_station",
    "rain_station",
    "hospital",
    "river",
    "locality",
}


def _merge_rail_stations(drafts: list[NodeDraft]) -> list[NodeDraft]:
    rails = [draft for draft in drafts if draft.data_type == "rail_station"]
    missing = [draft for draft in rails if draft.lat is None]
    located = [draft for draft in rails if draft.lat is not None]
    if len(missing) == 1 and located:
        missing[0].enrich_from(located[0])
        located[0].node_id = missing[0].node_id
        located[0].source_ids = missing[0].source_ids
        located[0].address = missing[0].address or located[0].address
        if missing[0].source_feature_id:
            located[0].source_feature_id = missing[0].source_feature_id
        if missing[0].name:
            located[0].name = missing[0].name
        return [draft for draft in drafts if draft.data_type != "rail_station" or draft is missing[0]]
    return drafts


def _bbox_center(context: AreaContext) -> tuple[float, float] | None:
    if not context.bbox:
        return None
    south, west, north, east = context.bbox
    return (south + north) / 2, (west + east) / 2


def populate_drafts(context: AreaContext) -> list[NodeDraft]:
    osm_payload = fetch_osm_hot(context)
    power_payload = fetch_osm_power(context)
    stream_records = fetch_water_authority_streams(context)
    station_records = fetch_water_authority_stations(context)
    osm_drafts = collect_osm_hot(context, osm_payload)
    official_rivers = collect_water_authority_streams(
        context,
        stream_records,
        osm_payload,
        station_records,
    )

    existence: list[NodeDraft] = []
    existence.extend(collect_cbs_localities(context))
    existence.extend(official_rivers)
    existence.extend(collect_osm_only_rivers(context, official_rivers, osm_payload))
    existence.extend(collect_moh_hospitals(context))
    existence.extend(collect_molsa_nursing_homes(context))
    existence.extend(collect_mot_rail_stations(context))
    existence.extend(collect_ims_stations(context))
    existence.extend(collect_water_authority_stations(context, station_records))
    existence.extend(collect_mosdot_edu(context))
    existence.extend(collect_elderly_housing_gis(context))
    existence.extend(draft for draft in osm_drafts if draft.data_type != "school")
    existence.extend(collect_osm_power(context, power_payload))

    enrichment: list[NodeDraft] = []
    enrichment.extend(enrich_cbs_localities(context))
    enrichment.extend(enrich_osm_hospitals(context, osm_payload))
    enrichment.extend(
        draft
        for draft in osm_drafts
        if draft.data_type in {"river_section", "rail_station", "hospital"}
    )

    merged = merge_drafts(existence + enrichment)
    for draft in merged:
        draft.fill_coordinates()
    enrich_water_authority_stations(context, merged, station_records)
    enrich_river_sections(context, merged, osm_payload, stream_records)
    enrich_river_geometry(context, merged, osm_payload)
    enrich_osm_roads(context, merged, osm_payload)
    enrich_osm_rail_sections(context, merged, osm_payload)
    enrich_osm_schools(context, merged, osm_payload)
    enrich_osm_power(context, merged, power_payload)

    center = _bbox_center(context)
    geometry = index_osm_geometry(osm_payload)
    kept: list[NodeDraft] = []
    for draft in merged:
        if (draft.lat is None or draft.lon is None) and center and draft.data_type in {"locality", "river"}:
            draft.lat, draft.lon = center
        draft.fill_coordinates()
        if draft.lat is None or draft.lon is None:
            if draft.data_type == "rail_station":
                kept.append(draft)
            continue
        if context.bbox and not in_bbox(draft.lat, draft.lon, context.bbox) and draft.data_type not in KEEP_OUTSIDE_BBOX:
            line = geometry.get(draft.source_feature_id or "", [])
            if draft.data_type != "river_section" or not line_intersects_bbox(line, context.bbox):
                continue
        kept.append(draft)
    kept = _merge_rail_stations(kept)
    return [
        draft
        for draft in kept
        if draft.data_type != "rail_station" or (draft.lat is not None and draft.lon is not None)
    ]
