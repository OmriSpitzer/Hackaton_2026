"""Welfare nursing home collector. Address first; coordinates may be enriched later."""

from __future__ import annotations

import csv
import io

from ripple.inventory.context import AreaContext
from ripple.inventory.draft import NodeDraft
from ripple.inventory.http import fetch_text, load_cached_json, save_cached_json

CSV_URLS = (
    "https://data.gov.il/dataset/molsa-outerhomes-elderly/resource/7589de78-17f0-42a4-9f43-d617f1118fec/download/outerhomes.csv",
    "https://data.gov.il/api/3/action/datastore_search?resource_id=7589de78-17f0-42a4-9f43-d617f1118fec&limit=5",
)


def fetch_molsa_nursing_homes(context: AreaContext, force: bool = False) -> list[dict]:
    cache = context.cache_path("molsa_nursing_homes")
    cached = None if force else load_cached_json(cache)
    if cached is not None:
        return cached
    records: list[dict] = []
    for url in CSV_URLS:
        try:
            text = fetch_text(url)
            if text.lstrip().startswith("{") or text.lstrip().startswith("<"):
                continue
            records = list(csv.DictReader(io.StringIO(text)))
            if records:
                break
        except Exception:
            continue
    save_cached_json(cache, records)
    return records


def _city_match(row: dict, context: AreaContext) -> bool:
    values = " ".join(str(value) for value in row.values() if value)
    return context.name in values or str(context.cbs_locality_code) in values or "נהרי" in values


def collect_molsa_nursing_homes(context: AreaContext, records: list[dict] | None = None) -> list[NodeDraft]:
    rows = records if records is not None else fetch_molsa_nursing_homes(context)
    drafts: list[NodeDraft] = []
    for row in rows:
        if not _city_match(row, context):
            continue
        name = str(row.get("name") or row.get("שם בית האבות") or row.get("HomeName") or next(iter(row.values())))
        address = str(row.get("address") or row.get("כתובת") or row.get("Address") or "")
        drafts.append(
            NodeDraft(
                node_id=f"nursing_home_{name}".replace(" ", "_"),
                node_type="asset",
                name=name,
                data_type="senior_home",
                source_ids=("molsa_nursing_homes",),
                address=f"{address}, {context.name}" if address else f"{name}, {context.name}",
                cbs_locality_code=context.cbs_locality_code,
                source_feature_id=name,
                lives=50,
                money_nis=25000000,
                geo_scope=context.scope,
                notify=("MDA", "Health_Ministry"),
            )
        )
    return drafts
