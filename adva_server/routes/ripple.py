from datetime import datetime, timedelta, timezone
from typing import Any

import httpx
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from config import CONFIG
from db.connection import get_database_client
from db.ripple import (
    load_combined_graph_and_drop,
    load_ripple_document,
    load_ripple_payload,
    save_ripple_payload,
)
from db.schemas.ripple import apply_ripple_schema
from utils.weatherforcast import (
    WeatherForecastError,
    build_weather_flood_overlay,
    combine_drop_with_flood_overlay,
    combine_graph_with_flood_overlay,
)

router = APIRouter(tags=["ripple"])


class DropRequest(BaseModel):
    node_id: str = Field(min_length=1)
    timestamp: str | None = None
    time: str | None = None
    source: str = "http"
    severity: float | None = None
    confidence: float = 1.0
    fade_threshold: float | None = None


def ripple_url(path: str) -> str:
    return CONFIG["ripple_base_url"].rstrip("/") + path


async def request_ripple(method: str, path: str, payload: dict[str, Any] | None = None) -> Any:
    try:
        async with httpx.AsyncClient(timeout=60.0) as client:
            response = await client.request(method, ripple_url(path), json=payload)
    except httpx.RequestError as error:
        raise HTTPException(status_code=503, detail="ripple unavailable") from error
    if response.status_code >= 400:
        detail = "ripple request failed"
        try:
            body = response.json()
            if isinstance(body, dict) and body.get("error"):
                detail = str(body["error"])
        except ValueError:
            detail = response.text or detail
        raise HTTPException(status_code=response.status_code, detail=detail)
    return response.json()


async def fetch_and_store_ripple(kind: str, method: str, path: str, payload: dict[str, Any] | None = None) -> Any:
    data = await request_ripple(method, path, payload)
    await save_ripple_payload(kind, data)
    return data


async def fetch_ripple_or_store(kind: str, method: str, path: str, payload: dict[str, Any] | None = None) -> Any:
    try:
        return await fetch_and_store_ripple(kind, method, path, payload)
    except HTTPException as error:
        if error.status_code != 503:
            raise
        stored = await load_ripple_payload(kind)
        if stored is None:
            raise
        return stored


async def prepare_ripple_store() -> None:
    client = get_database_client()
    if client is None:
        raise RuntimeError("database unavailable")
    await apply_ripple_schema(client[CONFIG["mongo_db"]])


async def load_ripple_startup_data() -> None:
    await prepare_ripple_store()
    try:
        await fetch_and_store_ripple("graph", "GET", "/api/graph")
        await fetch_and_store_ripple("nodes", "GET", "/api/nodes")
        if CONFIG["is_demo"]:
            demo = await fetch_and_store_ripple(
                "demo",
                "POST",
                "/api/replay",
                {
                    "case_id": CONFIG["ripple_demo_case_id"],
                    "seed_first_drop_only": True,
                },
            )
            steps = demo.get("steps") if isinstance(demo, dict) else None
            first_step = steps[0] if isinstance(steps, list) and steps else {}
            alerts = first_step.get("alerts") if isinstance(first_step, dict) else []
            await save_ripple_payload("drop", alerts if isinstance(alerts, list) else [])
    except HTTPException as error:
        print(f"ripple startup load skipped: {error.detail}")


FLOOD_OVERLAY_MAX_AGE = timedelta(minutes=10)


def flood_overlay_is_fresh(document: dict[str, Any] | None, graph: dict[str, Any]) -> bool:
    if not isinstance(document, dict):
        return False
    payload = document.get("payload")
    fetched_at = document.get("fetched_at")
    if not isinstance(payload, dict) or not isinstance(payload.get("node_flood"), list):
        return False
    if payload.get("graph_id") and graph.get("graph_id") and payload.get("graph_id") != graph.get("graph_id"):
        return False
    if not isinstance(fetched_at, str):
        return False
    try:
        fetched = datetime.fromisoformat(fetched_at)
    except ValueError:
        return False
    if fetched.tzinfo is None:
        fetched = fetched.replace(tzinfo=timezone.utc)
    return datetime.now(timezone.utc) - fetched <= FLOOD_OVERLAY_MAX_AGE


async def load_or_build_flood_overlay(graph: dict[str, Any]) -> dict[str, Any]:
    cached = await load_ripple_document("flood")
    if flood_overlay_is_fresh(cached, graph) and isinstance(cached, dict):
        payload = cached.get("payload")
        if isinstance(payload, dict):
            return payload
    overlay = await build_weather_flood_overlay(graph)
    await save_ripple_payload("flood", overlay)
    return overlay


@router.get("/")
async def get_ripple_graph_and_drop() -> dict[str, Any]:
    # Load the combined graph and drop
    combined = await load_combined_graph_and_drop()
    
    graph = combined.get("graph")
    drop_alerts = combined.get("drop")
    if not isinstance(graph, dict) or not isinstance(drop_alerts, list):
        return combined
    try:
        overlay = await load_or_build_flood_overlay(graph)
    except WeatherForecastError as error:
        print(f"weather flood overlay skipped: {error}")
        cached = await load_ripple_payload("flood")
        if not isinstance(cached, dict):
            return combined
        overlay = cached
    flooded = combine_graph_with_flood_overlay(graph, overlay)
    combined["graph"] = flooded["graph"]
    combined["drop"] = combine_drop_with_flood_overlay(drop_alerts, overlay)
    combined["flood"] = flooded["flood"]
    return combined


@router.get("/graph")
async def get_ripple_graph() -> dict[str, Any]:
    return await fetch_ripple_or_store("graph", "GET", "/api/graph")


@router.get("/nodes")
async def get_ripple_nodes() -> list[dict[str, Any]]:
    return await fetch_ripple_or_store("nodes", "GET", "/api/nodes")


@router.post("/drop")
async def post_ripple_drop(drop: DropRequest) -> list[dict[str, Any]]:
    payload = drop.model_dump(exclude_none=True)
    return await fetch_and_store_ripple("drop", "POST", "/api/drop", payload)


@router.get("/demo")
async def get_ripple_demo() -> dict[str, Any]:
    return await fetch_ripple_or_store(
        "demo",
        "POST",
        "/api/replay",
        {
            "case_id": CONFIG["ripple_demo_case_id"],
            "seed_first_drop_only": True,
        },
    )


async def load_weather_flood_for_ripple_graph() -> dict[str, Any]:
    graph = await fetch_ripple_or_store("graph", "GET", "/api/graph")
    if not isinstance(graph, dict):
        raise HTTPException(status_code=502, detail="ripple graph invalid")
    try:
        overlay = await build_weather_flood_overlay(graph)
    except WeatherForecastError as error:
        raise HTTPException(status_code=error.status_code, detail=str(error)) from error
    return combine_graph_with_flood_overlay(graph, overlay)
