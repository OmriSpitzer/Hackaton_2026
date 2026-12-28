from datetime import datetime, timezone

from fastapi import HTTPException

from config import CONFIG
from db.connection import get_database_client
from db.schemas.ripple import RIPPLE_COLLECTION


def get_ripple_collection():
    client = get_database_client()
    if client is None:
        raise HTTPException(status_code=503, detail="database unavailable")
    return client[CONFIG["mongo_db"]][RIPPLE_COLLECTION]


def ripple_source() -> str:
    return "demo" if CONFIG["is_demo"] else "real"


async def save_ripple_payload(kind: str, payload: dict | list) -> dict:
    collection = get_ripple_collection()
    document = {
        "kind": kind,
        "source": ripple_source(),
        "payload": payload,
        "fetched_at": datetime.now(timezone.utc).isoformat(),
    }
    await collection.replace_one({"kind": kind}, document, upsert=True)
    return document


async def load_ripple_payload(kind: str) -> dict | list | None:
    collection = get_ripple_collection()
    document = await collection.find_one({"kind": kind})
    if document is None:
        return None
    return document["payload"]


async def load_ripple_document(kind: str) -> dict | None:
    collection = get_ripple_collection()
    return await collection.find_one({"kind": kind})


def drop_alerts_from_demo(demo: dict | list | None) -> list:
    if not isinstance(demo, dict):
        return []
    steps = demo.get("steps") or []
    if not steps:
        return []
    first_step = steps[0] if isinstance(steps[0], dict) else {}
    alerts = first_step.get("alerts") or []
    return alerts if isinstance(alerts, list) else []


def combine_graph_and_drop(graph: dict, drop_alerts: list) -> dict:
    nodes = graph.get("nodes") if isinstance(graph.get("nodes"), list) else []
    nodes_by_id = {
        node.get("node_id"): node
        for node in nodes
        if isinstance(node, dict) and node.get("node_id")
    }
    combined_drop = []
    for alert in drop_alerts:
        if not isinstance(alert, dict):
            continue
        node = nodes_by_id.get(alert.get("node_id"))
        combined_alert = dict(alert)
        if isinstance(node, dict):
            combined_alert["name"] = node.get("name")
            combined_alert["node_type"] = node.get("node_type")
            combined_alert["location"] = node.get("location")
        combined_drop.append(combined_alert)
    return {"graph": graph, "drop": combined_drop}


async def load_combined_graph_and_drop() -> dict:
    graph = await load_ripple_payload("graph")
    if not isinstance(graph, dict):
        raise HTTPException(status_code=404, detail="graph not found")
    drop_alerts = await load_ripple_payload("drop")
    if not isinstance(drop_alerts, list):
        drop_alerts = drop_alerts_from_demo(await load_ripple_payload("demo"))
    return combine_graph_and_drop(graph, drop_alerts)
