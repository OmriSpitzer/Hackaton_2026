"""Per-source inventory collectors."""

from ripple.inventory.sources.cbs_localities import collect_cbs_localities, enrich_cbs_localities
from ripple.inventory.sources.elderly_housing_gis import collect_elderly_housing_gis
from ripple.inventory.sources.ims_stations import collect_ims_stations
from ripple.inventory.sources.moh_hospital import collect_moh_hospitals, enrich_osm_hospitals
from ripple.inventory.sources.molsa_nursing_homes import collect_molsa_nursing_homes
from ripple.inventory.sources.mosdot_edu import collect_mosdot_edu
from ripple.inventory.sources.mot_rail_stations import collect_mot_rail_stations
from ripple.inventory.sources.osm_hot import collect_osm_hot, enrich_osm_rail_sections, enrich_osm_roads, enrich_osm_schools
from ripple.inventory.sources.osm_power import collect_osm_power, enrich_osm_power
from ripple.inventory.sources.water_authority_stations import (
    collect_water_authority_stations,
    enrich_water_authority_stations,
)
from ripple.inventory.sources.water_authority_streams import (
    collect_osm_only_rivers,
    collect_water_authority_streams,
    enrich_river_geometry,
    enrich_river_sections,
)

__all__ = [
    "collect_cbs_localities",
    "collect_elderly_housing_gis",
    "collect_ims_stations",
    "collect_moh_hospitals",
    "collect_molsa_nursing_homes",
    "collect_mosdot_edu",
    "collect_mot_rail_stations",
    "collect_osm_hot",
    "collect_osm_power",
    "collect_water_authority_stations",
    "collect_water_authority_streams",
    "enrich_cbs_localities",
    "enrich_osm_hospitals",
]
