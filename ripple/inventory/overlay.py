"""Event overlay and stable replay ids for a populated inventory."""

from __future__ import annotations

from ripple.inventory.context import AreaContext
from ripple.inventory.draft import NodeDraft
from ripple.inventory.geo import haversine_m


def _find(drafts: list[NodeDraft], predicate) -> NodeDraft | None:
    for draft in drafts:
        if predicate(draft):
            return draft
    return None


def _rename(draft: NodeDraft | None, node_id: str, name: str | None = None) -> None:
    if draft is None:
        return
    draft.node_id = node_id
    if name:
        draft.name = name


def apply_replay_aliases(context: AreaContext, drafts: list[NodeDraft]) -> list[NodeDraft]:
    ussishkin = _find(drafts, lambda item: item.source_feature_id == "211466" or "אוסישקין" in item.name)
    _rename(ussishkin, "nahariya_elementary_school", "Ussishkin School")
    if ussishkin:
        ussishkin.address = "Ezra 1, Nahariya"
        ussishkin.lives = 110
        ussishkin.evidence_ids = ("nahariya_2020_01_08",)
        ussishkin.value_basis = "documented"

    rails = [item for item in drafts if item.data_type == "rail_station"]
    rail = next((item for item in rails if item.source_feature_id in {"1600", "1600.0"}), None) or (rails[0] if rails else None)
    _rename(rail, "nahariya_rail", "Nahariya railway station")
    drafts[:] = [item for item in drafts if item.data_type != "rail_station" or item is rail]
    if rail:
        rail.address = rail.address or "2 HaGaaton Blvd, Nahariya"
        rail.source_feature_id = rail.source_feature_id or "1600"
        rail.source_ids = tuple(dict.fromkeys(rail.source_ids + ("mot_rail_stations", "rail")))

    hospital = _find(
        drafts,
        lambda item: item.data_type == "hospital"
        and ("galil" in item.name.lower() or "galilee" in item.name.lower() or "גליל" in item.name),
    ) or _find(drafts, lambda item: item.data_type == "hospital")
    _rename(hospital, "galilee_medical_center", "Galilee Medical Center")
    drafts[:] = [
        item
        for item in drafts
        if item.data_type != "hospital" or item is hospital or item.node_id == "galilee_medical_center_flooded"
    ]
    if hospital:
        hospital.address = hospital.address or "Sderot HaNasi Ben Zvi, Nahariya"
        hospital.source_ids = tuple(dict.fromkeys(hospital.source_ids + ("moh_hospital_directory", "osm_hot")))

    senior = _find(
        drafts,
        lambda item: item.data_type == "senior_home"
        and ("גליל" in item.name or "galil" in item.name.lower() or "HaGaaton 15" in (item.address or "")),
    )
    if senior is None:
        drafts.append(
            NodeDraft(
                node_id="nahariya_senior_home",
                node_type="asset",
                name="Beit Avot HaGalil",
                data_type="senior_home",
                source_ids=("molsa_nursing_homes", "historical_cases"),
                lat=33.005838,
                lon=35.097457,
                address="HaGaaton 15, Nahariya",
                cbs_locality_code=context.cbs_locality_code,
                lives=50,
                money_nis=25000000,
                geo_scope=context.scope,
                notify=("MDA", "Health_Ministry", "municipality"),
                value_basis="documented",
                evidence_ids=("nahariya_2020_01_08",),
            )
        )
    else:
        _rename(senior, "nahariya_senior_home", "Beit Avot HaGalil")
        senior.address = "HaGaaton 15, Nahariya"
        if senior.lat is None:
            senior.lat, senior.lon = 33.005838, 35.097457

    sprinzak = [
        item
        for item in drafts
        if item.data_type == "school"
        and item.lat is not None
        and haversine_m(item.lat, item.lon or 0, 33.003247, 35.100574) < 450
    ]
    gan = None
    if sprinzak:
        gan = min(sprinzak, key=lambda item: haversine_m(item.lat or 0, item.lon or 0, 33.003247, 35.100574))
    if gan is None:
        drafts.append(
            NodeDraft(
                node_id="nahariya_kindergarten",
                node_type="asset",
                name="Sprinzak kindergarten",
                data_type="school",
                source_ids=("moe_schools", "historical_cases"),
                lat=33.003247,
                lon=35.100574,
                address="Sprinzak neighborhood, Nahariya",
                cbs_locality_code=context.cbs_locality_code,
                lives=15,
                money_nis=2000000,
                geo_scope=context.scope,
                inventory_status="pending_identify",
                evidence_ids=("nahariya_2020_01_08",),
                value_basis="documented",
            )
        )
    else:
        _rename(gan, "nahariya_kindergarten")
        gan.lives = 15
        gan.evidence_ids = ("nahariya_2020_01_08",)
        gan.value_basis = "documented"
        if "שפרינצק" not in gan.name and "Sprinzak" not in gan.name:
            gan.inventory_status = "pending_identify"
    return drafts


def event_overlay(context: AreaContext, drafts: list[NodeDraft]) -> list[NodeDraft]:
    rain_station = _find(drafts, lambda item: item.data_type == "rain_station")
    lat = rain_station.lat if rain_station and rain_station.lat else 33.0176
    lon = rain_station.lon if rain_station and rain_station.lon else 35.0996
    seed_ids = set(context.stream_ids)
    river = _find(
        drafts,
        lambda item: item.data_type == "river" and item.source_feature_id in seed_ids,
    ) or _find(
        drafts,
        lambda item: item.data_type == "river"
        and any(token in item.name.lower() or token in item.name for token in ("געתון", "gaaton", "ga'aton")),
    ) or _find(drafts, lambda item: item.data_type == "river")
    river_lat = river.lat if river and river.lat else 33.006467
    river_lon = river.lon if river and river.lon else 35.094281
    hospital = _find(drafts, lambda item: item.node_id == "galilee_medical_center")
    hlat = hospital.lat if hospital and hospital.lat else 33.0100224
    hlon = hospital.lon if hospital and hospital.lon else 35.1169063
    haddr = hospital.address if hospital and hospital.address else "Sderot HaNasi Ben Zvi, Nahariya"
    senior = _find(drafts, lambda item: item.node_id == "nahariya_senior_home")
    slat = senior.lat if senior and senior.lat else 33.005838
    slon = senior.lon if senior and senior.lon else 35.097457

    overlay = [
        NodeDraft(
            node_id="western_galilee_storm",
            node_type="driver",
            name="Western Galilee winter storm",
            data_type="driver",
            source_ids=("ims", "ims_stations", "historical_cases"),
            lat=lat,
            lon=lon,
            geometry="polygon",
            cbs_locality_code=context.cbs_locality_code,
            geo_scope=context.scope,
        ),
        NodeDraft(
            node_id="extreme_rain_western_galilee",
            node_type="hazard",
            name="Extreme rain, Western Galilee",
            data_type="hazard",
            source_ids=("ims", "ims_stations", "historical_cases"),
            lat=lat,
            lon=lon,
            geometry="polygon",
            cbs_locality_code=context.cbs_locality_code,
            lives=2,
            money_nis=5000000,
            geo_scope=context.scope,
            notify=("IMS", "drainage_authority", "municipality"),
            evidence_ids=("nahariya_2020_01_08",),
        ),
        NodeDraft(
            node_id="gaaton_flood",
            node_type="hazard",
            name="Ga'aton River flood",
            data_type="hazard",
            source_ids=("water_authority_streams", "osm_hot", "historical_cases"),
            lat=river_lat,
            lon=river_lon,
            geometry="line",
            source_feature_id="199511",
            cbs_locality_code=context.cbs_locality_code,
            lives=20,
            money_nis=80000000,
            geo_scope=context.scope,
            notify=("drainage_authority", "municipality", "police", "fire_rescue"),
            evidence_ids=("nahariya_2020_01_08",),
        ),
        NodeDraft(
            node_id="nahariya_urban_flood",
            node_type="hazard",
            name="Nahariya urban flood",
            data_type="hazard",
            source_ids=("cbs_localities", "historical_cases"),
            lat=33.007649,
            lon=35.096651,
            geometry="polygon",
            address="Nahariya",
            cbs_locality_code=context.cbs_locality_code,
            lives=30,
            money_nis=120000000,
            geo_scope=context.scope,
            notify=("municipality", "fire_rescue", "police"),
            evidence_ids=("nahariya_2020_01_08",),
        ),
        NodeDraft(
            node_id="channel_occupancy_gaaton_mouth",
            node_type="asset",
            name="People in the Ga'aton mouth channel",
            data_type="channel_occupancy",
            source_ids=("historical_cases", "osm_hot"),
            lat=33.006467,
            lon=35.094281,
            lives=8,
            geo_scope=context.scope,
            notify=("nature_parks", "MDA"),
            evidence_ids=("nahariya_2020_01_08",),
        ),
        NodeDraft(
            node_id="galilee_medical_center_flooded",
            node_type="asset",
            name="Galilee Medical Center building flood",
            data_type="hospital",
            source_ids=("historical_cases",),
            lat=hlat,
            lon=hlon,
            address=haddr,
            lives=400,
            money_nis=800000000,
            geo_scope=context.scope,
        ),
        NodeDraft(
            node_id="galilee_medical_center_power_loss",
            node_type="asset",
            name="Galilee Medical Center power loss",
            data_type="power_feed",
            source_ids=("historical_cases", "iec"),
            lat=hlat,
            lon=hlon,
            lives=400,
            money_nis=20000000,
            geo_scope=context.scope,
        ),
        NodeDraft(
            node_id="galilee_medical_center_access",
            node_type="service",
            name="Galilee Medical Center access",
            data_type="service",
            source_ids=("historical_cases",),
            lat=hlat,
            lon=hlon,
            lives=80,
            money_nis=5000000,
            geo_scope=context.scope,
            notify=("Health_Ministry", "hospital", "MDA"),
        ),
        NodeDraft(
            node_id="ambulance_access_nahariya",
            node_type="service",
            name="Ambulance access in Nahariya",
            data_type="service",
            source_ids=("historical_cases", "mda_news"),
            lat=33.007649,
            lon=35.096651,
            lives=25,
            money_nis=2000000,
            geo_scope=context.scope,
            notify=("MDA",),
        ),
        NodeDraft(
            node_id="power_senior_home",
            node_type="service",
            name="Senior home power",
            data_type="power_feed",
            source_ids=("historical_cases", "iec"),
            lat=slat,
            lon=slon,
            lives=50,
            money_nis=1000000,
            geo_scope=context.scope,
        ),
        NodeDraft(
            node_id="nahariya_north_south_split",
            node_type="outcome",
            name="Nahariya north-south split",
            data_type="outcome",
            source_ids=("historical_cases",),
            lat=river_lat,
            lon=river_lon,
            lives=40,
            money_nis=15000000,
            geo_scope=context.scope,
            evidence_ids=("nahariya_2020_01_08",),
        ),
        NodeDraft(
            node_id="senior_home_evacuation",
            node_type="outcome",
            name="Senior home evacuation",
            data_type="outcome",
            source_ids=("historical_cases",),
            lat=slat,
            lon=slon,
            lives=50,
            money_nis=4000000,
            geo_scope=context.scope,
            evidence_ids=("nahariya_2020_01_08",),
        ),
        NodeDraft(
            node_id="delayed_care_nahariya",
            node_type="outcome",
            name="Delayed care in Nahariya",
            data_type="outcome",
            source_ids=("historical_cases", "mda_news"),
            lat=33.007649,
            lon=35.096651,
            lives=12,
            money_nis=3000000,
            geo_scope=context.scope,
            evidence_ids=("nahariya_2020_01_08",),
        ),
    ]
    return drafts + overlay


def enrich_event_overlay(context: AreaContext, drafts: list[NodeDraft]) -> list[NodeDraft]:
    hospital = _find(drafts, lambda item: item.node_id == "galilee_medical_center")
    senior = _find(drafts, lambda item: item.node_id == "nahariya_senior_home")
    locality = _find(drafts, lambda item: item.data_type == "locality")
    hospital_address = (hospital.address if hospital and hospital.address else None) or f"Galilee Medical Center, {context.name}"
    senior_address = (senior.address if senior and senior.address else None) or f"HaGaaton 15, {context.name}"
    locality_address = (locality.address if locality and locality.address else None) or context.name
    overlay_types = {"channel_occupancy", "power_feed", "hazard", "service", "outcome"}
    for draft in drafts:
        if draft.data_type not in overlay_types:
            continue
        if draft.evidence_ids:
            draft.value_basis = "documented"
        if draft.address:
            continue
        if draft.node_id in {
            "galilee_medical_center_power_loss",
            "galilee_medical_center_access",
            "galilee_medical_center_flooded",
        }:
            draft.address = hospital_address
        elif draft.node_id in {"power_senior_home", "senior_home_evacuation"}:
            draft.address = senior_address
        elif draft.data_type in {"hazard", "service", "outcome", "channel_occupancy"}:
            draft.address = locality_address
        draft.source_ids = tuple(dict.fromkeys(draft.source_ids + ("historical_cases",)))
    return drafts
