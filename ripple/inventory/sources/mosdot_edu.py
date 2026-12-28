"""Ministry of Education institutions collector."""

from __future__ import annotations

from ripple.inventory.context import AreaContext
from ripple.inventory.draft import NodeDraft
from ripple.inventory.http import ckan_search, load_cached_json, save_cached_json

RESOURCE_ID = "2055063b-93e8-4d6a-b2c5-c253d18c0cf6"

LIVES_BY_KIND = {
    "מעון יום": 20,
    "גן ילדים": 30,
    "בית ספר": 120,
}


def fetch_mosdot_edu(context: AreaContext, force: bool = False) -> list[dict]:
    cache = context.cache_path("mosdot_edu")
    cached = None if force else load_cached_json(cache)
    if cached is not None:
        return cached
    records = ckan_search(RESOURCE_ID, filters={"SEMEL_ISHUV_PNIM": context.cbs_locality_code})
    save_cached_json(cache, records)
    return records


def collect_mosdot_edu(context: AreaContext, records: list[dict] | None = None) -> list[NodeDraft]:
    rows = records if records is not None else fetch_mosdot_edu(context)
    drafts: list[NodeDraft] = []
    for row in rows:
        locality = row.get("SEMEL_ISHUV_PNIM")
        if locality not in (None, "") and int(locality) != context.cbs_locality_code:
            continue
        if str(row.get("TEUR_STATUS", "פעיל")) not in {"פעיל", "Active", ""}:
            continue
        x, y = row.get("X"), row.get("Y")
        if x in (None, "") or y in (None, ""):
            continue
        semel = str(row["SEMEL_MOSAD"])
        name = str(row.get("SHEM_MOSAD") or semel)
        kind = str(row.get("TEUR_TAT_SUG_MISGERET") or "")
        drafts.append(
            NodeDraft(
                node_id=f"school_{semel}",
                node_type="asset",
                name=name,
                data_type="school",
                source_ids=("mosdot_edu", "moe_schools"),
                itm_x=float(x),
                itm_y=float(y),
                address=f"{name}, {context.name}",
                cbs_locality_code=context.cbs_locality_code,
                source_feature_id=semel,
                lives=float(LIVES_BY_KIND.get(kind, 40)),
                money_nis=2500000,
                geo_scope=context.scope,
                notify=("municipality", "fire_rescue"),
            )
        )
    return drafts
