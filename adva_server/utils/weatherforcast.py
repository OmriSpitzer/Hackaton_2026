from __future__ import annotations

import math
import warnings
from io import BytesIO
from typing import Any

import httpx
import numpy as np
import tifffile

from config import CONFIG

IMS_TIMEOUT_SECONDS = 30.0
FASTFLOOD_TIMEOUT_SECONDS = 600.0
FILE_TIMEOUT_SECONDS = 60.0
RAIN_INTERVAL_HOURS = 10.0 / 60.0
STATION_SEARCH_PAD_DEGREES = 0.05
GRAPH_BBOX_PAD_DEGREES = 0.005
WEB_MERCATOR_RADIUS_M = 6378137.0
FLOOD_NODATA_CUTOFF = -1.0e20
CHANNEL_MATCH_LIMIT_M = 250.0


class WeatherForecastError(Exception):
    def __init__(self, message: str, status_code: int = 503) -> None:
        super().__init__(message)
        self.status_code = status_code


def ims_headers() -> dict[str, str]:
    token = CONFIG["weather_api_key"]
    if not token:
        raise WeatherForecastError("weather api key missing", 503)
    return {"Authorization": f"ApiToken {token}"}


def fastflood_headers() -> dict[str, str]:
    headers = {"Content-Type": "application/json"}
    api_key = CONFIG["fastflood_api_key"]
    if api_key:
        headers["api-key"] = api_key
        headers["Authorization"] = f"Bearer {api_key}"
    return headers


def node_location(node: dict[str, Any]) -> tuple[float, float] | None:
    location = node.get("location")
    if not isinstance(location, dict):
        return None
    lat = location.get("lat")
    lon = location.get("lon")
    if lat is None or lon is None:
        return None
    return float(lat), float(lon)


def graph_wgs84_bounds(graph: dict[str, Any]) -> tuple[float, float, float, float]:
    nodes = graph.get("nodes") if isinstance(graph.get("nodes"), list) else []
    lats: list[float] = []
    lons: list[float] = []
    for node in nodes:
        if not isinstance(node, dict):
            continue
        location = node_location(node)
        if location is None:
            continue
        lats.append(location[0])
        lons.append(location[1])
    if not lats or not lons:
        raise WeatherForecastError("graph has no node locations", 400)
    return min(lats), min(lons), max(lats), max(lons)


def graph_fastflood_bbox(graph: dict[str, Any]) -> list[float]:
    south, west, north, east = graph_wgs84_bounds(graph)
    pad = GRAPH_BBOX_PAD_DEGREES
    return [west - pad, north + pad, east + pad, south - pad]


def point_in_fastflood_bbox(lat: float, lon: float, bbox: list[float]) -> bool:
    west, north, east, south = bbox
    return west <= lon <= east and south <= lat <= north


def haversine_m(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    radius_m = 6371000.0
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    d_phi = math.radians(lat2 - lat1)
    d_lambda = math.radians(lon2 - lon1)
    a = math.sin(d_phi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(d_lambda / 2) ** 2
    return 2 * radius_m * math.asin(min(1.0, math.sqrt(a)))


def wgs84_to_web_mercator(lat: float, lon: float) -> tuple[float, float]:
    x = math.radians(lon) * WEB_MERCATOR_RADIUS_M
    y = math.log(math.tan(math.pi / 4.0 + math.radians(lat) / 2.0)) * WEB_MERCATOR_RADIUS_M
    return x, y


async def fetch_ims_json(path: str) -> Any:
    url = CONFIG["ims_base_url"].rstrip("/") + path
    try:
        async with httpx.AsyncClient(timeout=IMS_TIMEOUT_SECONDS) as client:
            response = await client.get(url, headers=ims_headers())
    except httpx.RequestError as error:
        raise WeatherForecastError("ims unavailable") from error
    if response.status_code >= 400:
        raise WeatherForecastError("ims request failed", response.status_code)
    return response.json()


def station_has_rain(station: dict[str, Any]) -> bool:
    monitors = station.get("monitors")
    if not isinstance(monitors, list):
        return False
    for monitor in monitors:
        if isinstance(monitor, dict) and monitor.get("name") == "Rain" and monitor.get("active"):
            return True
    return False


def station_coordinates(station: dict[str, Any]) -> tuple[float, float] | None:
    location = station.get("location")
    if not isinstance(location, dict):
        return None
    lat = location.get("latitude")
    lon = location.get("longitude")
    if lat is None or lon is None:
        return None
    return float(lat), float(lon)


def select_rain_stations_for_graph(
    stations: list[dict[str, Any]], graph: dict[str, Any]
) -> list[dict[str, Any]]:
    south, west, north, east = graph_wgs84_bounds(graph)
    pad = STATION_SEARCH_PAD_DEGREES
    nearby: list[dict[str, Any]] = []
    ranked: list[tuple[float, dict[str, Any]]] = []
    center_lat = (south + north) / 2.0
    center_lon = (west + east) / 2.0
    for station in stations:
        if not isinstance(station, dict) or not station.get("active") or not station_has_rain(station):
            continue
        coordinates = station_coordinates(station)
        if coordinates is None:
            continue
        lat, lon = coordinates
        ranked.append((haversine_m(center_lat, center_lon, lat, lon), station))
        if (south - pad) <= lat <= (north + pad) and (west - pad) <= lon <= (east + pad):
            nearby.append(station)
    if nearby:
        return nearby
    ranked.sort(key=lambda item: item[0])
    return [station for _, station in ranked[:3]]


def channel_value(channels: list[Any], name: str) -> float | None:
    for channel in channels:
        if not isinstance(channel, dict) or channel.get("name") != name:
            continue
        if channel.get("valid") is False:
            return None
        value = channel.get("value")
        if value is None:
            return None
        return float(value)
    return None


def summarize_station_rain(station: dict[str, Any], daily_payload: dict[str, Any]) -> dict[str, Any]:
    records = daily_payload.get("data") if isinstance(daily_payload.get("data"), list) else []
    rain_values: list[float] = []
    last_hour_values: list[float] = []
    observed_at = None
    for record in records:
        if not isinstance(record, dict):
            continue
        channels = record.get("channels") if isinstance(record.get("channels"), list) else []
        rain_mm = channel_value(channels, "Rain")
        if rain_mm is None:
            continue
        rain_values.append(rain_mm)
        observed_at = record.get("datetime")
    last_hour_values = rain_values[-6:]
    duration_hours = max(len(rain_values) * RAIN_INTERVAL_HOURS, RAIN_INTERVAL_HOURS)
    rain_total_mm = sum(rain_values)
    last_hour_mm = sum(last_hour_values)
    coordinates = station_coordinates(station) or (None, None)
    return {
        "station_id": station.get("stationId"),
        "name": station.get("name"),
        "lat": coordinates[0],
        "lon": coordinates[1],
        "observed_at": observed_at,
        "interval_count": len(rain_values),
        "rain_total_mm": round(rain_total_mm, 3),
        "duration_hours": round(duration_hours, 3),
        "rain_mm_per_hour": round(rain_total_mm / duration_hours, 3),
        "last_hour_mm": round(last_hour_mm, 3),
        "last_hour_mm_per_hour": round(last_hour_mm / max(len(last_hour_values) * RAIN_INTERVAL_HOURS, RAIN_INTERVAL_HOURS), 3)
        if last_hour_values
        else 0.0,
    }


def summarize_area_rain(station_summaries: list[dict[str, Any]]) -> dict[str, Any]:
    if not station_summaries:
        raise WeatherForecastError("no ims rain stations found", 404)
    wettest = max(station_summaries, key=lambda item: item.get("rain_mm_per_hour") or 0.0)
    duration_hours = max(item.get("duration_hours") or 1.0 for item in station_summaries)
    rain_mm_per_hour = max(item.get("rain_mm_per_hour") or 0.0 for item in station_summaries)
    return {
        "source": "IMS",
        "station_count": len(station_summaries),
        "stations": station_summaries,
        "forcing_station_id": wettest.get("station_id"),
        "forcing_station_name": wettest.get("name"),
        "rain_mm_per_hour": rain_mm_per_hour,
        "duration_hours": duration_hours,
        "observed_at": wettest.get("observed_at"),
    }


async def load_ims_rain_for_graph(graph: dict[str, Any]) -> dict[str, Any]:
    stations_payload = await fetch_ims_json("/stations")
    if not isinstance(stations_payload, list):
        raise WeatherForecastError("ims stations response invalid", 502)
    stations = select_rain_stations_for_graph(stations_payload, graph)
    summaries: list[dict[str, Any]] = []
    for station in stations:
        station_id = station.get("stationId")
        daily_payload = await fetch_ims_json(f"/stations/{station_id}/data/daily")
        if not isinstance(daily_payload, dict):
            continue
        summaries.append(summarize_station_rain(station, daily_payload))
    return summarize_area_rain(summaries)


def build_fastflood_payload(graph: dict[str, Any], rain_summary: dict[str, Any]) -> dict[str, Any]:
    return {
        "autodem": {
            "bbox": graph_fastflood_bbox(graph),
            "resolution": "low",
        },
        "rain": rain_summary["rain_mm_per_hour"],
        "dur": rain_summary["duration_hours"],
    }


async def run_fastflood(payload: dict[str, Any]) -> dict[str, Any]:
    url = CONFIG["fastflood_base_url"].rstrip("/") + "/v1/model/run-and-wait"
    try:
        async with httpx.AsyncClient(timeout=FASTFLOOD_TIMEOUT_SECONDS) as client:
            response = await client.post(url, headers=fastflood_headers(), json=payload)
    except httpx.RequestError as error:
        raise WeatherForecastError("fastflood unavailable") from error
    try:
        body = response.json()
    except ValueError as error:
        raise WeatherForecastError("fastflood response invalid", 502) from error
    if response.status_code >= 400:
        message = "fastflood request failed"
        if isinstance(body, dict) and body.get("message"):
            message = str(body["message"])
        raise WeatherForecastError(message, response.status_code)
    if not isinstance(body, dict):
        raise WeatherForecastError("fastflood response invalid", 502)
    return body


def index_fastflood_files(fastflood_response: dict[str, Any]) -> dict[str, str]:
    data = fastflood_response.get("data") if isinstance(fastflood_response.get("data"), dict) else {}
    files = data.get("files") if isinstance(data.get("files"), list) else []
    indexed: dict[str, str] = {}
    for item in files:
        if not isinstance(item, dict):
            continue
        name = item.get("name")
        href = item.get("href")
        if isinstance(name, str) and isinstance(href, str):
            indexed[name] = href
    return indexed


async def download_bytes(url: str) -> bytes:
    try:
        async with httpx.AsyncClient(timeout=FILE_TIMEOUT_SECONDS) as client:
            response = await client.get(url)
    except httpx.RequestError as error:
        raise WeatherForecastError("fastflood file unavailable") from error
    if response.status_code >= 400:
        raise WeatherForecastError("fastflood file request failed", response.status_code)
    return response.content


async def download_json(url: str) -> Any:
    try:
        async with httpx.AsyncClient(timeout=FILE_TIMEOUT_SECONDS) as client:
            response = await client.get(url)
    except httpx.RequestError as error:
        raise WeatherForecastError("fastflood file unavailable") from error
    if response.status_code >= 400:
        raise WeatherForecastError("fastflood file request failed", response.status_code)
    return response.json()


def read_geotiff(content: bytes) -> dict[str, Any]:
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        with tifffile.TiffFile(BytesIO(content)) as tif:
            page = tif.pages[0]
            values = page.asarray()
            metadata = tif.geotiff_metadata or {}
            scale = metadata.get("ModelPixelScale") or page.tags["ModelPixelScaleTag"].value
            tiepoint = metadata.get("ModelTiepoint") or page.tags["ModelTiepointTag"].value
    return {
        "values": np.array(values, dtype=np.float32),
        "origin_x": float(tiepoint[3]),
        "origin_y": float(tiepoint[4]),
        "scale_x": float(scale[0]),
        "scale_y": float(scale[1]),
    }


def sample_geotiff(grid: dict[str, Any], lat: float, lon: float) -> float | None:
    x, y = wgs84_to_web_mercator(lat, lon)
    column = int((x - grid["origin_x"]) / grid["scale_x"])
    row = int((grid["origin_y"] - y) / grid["scale_y"])
    values = grid["values"]
    if row < 0 or column < 0 or row >= values.shape[0] or column >= values.shape[1]:
        return None
    sample = float(values[row, column])
    if sample <= FLOOD_NODATA_CUTOFF or math.isnan(sample):
        return None
    return round(sample, 6)


def channel_vertices(channel_geojson: dict[str, Any] | None) -> list[dict[str, Any]]:
    if not isinstance(channel_geojson, dict):
        return []
    features = channel_geojson.get("features")
    if not isinstance(features, list):
        return []
    vertices: list[dict[str, Any]] = []
    for feature in features:
        if not isinstance(feature, dict):
            continue
        geometry = feature.get("geometry") if isinstance(feature.get("geometry"), dict) else {}
        properties = feature.get("properties") if isinstance(feature.get("properties"), dict) else {}
        coordinates = geometry.get("coordinates") if isinstance(geometry.get("coordinates"), list) else []
        for point in coordinates:
            if not isinstance(point, list) or len(point) < 2:
                continue
            vertices.append(
                {
                    "lon": float(point[0]),
                    "lat": float(point[1]),
                    "discharge_m3s": properties.get("q"),
                    "drainage_km2": properties.get("drainage"),
                }
            )
    return vertices


def nearest_channel(lat: float, lon: float, vertices: list[dict[str, Any]]) -> dict[str, Any] | None:
    nearest: dict[str, Any] | None = None
    nearest_distance = None
    for vertex in vertices:
        distance = haversine_m(lat, lon, vertex["lat"], vertex["lon"])
        if nearest_distance is None or distance < nearest_distance:
            nearest_distance = distance
            nearest = vertex
    if nearest is None or nearest_distance is None or nearest_distance > CHANNEL_MATCH_LIMIT_M:
        return None
    return {
        "distance_m": round(nearest_distance, 1),
        "discharge_m3s": nearest.get("discharge_m3s"),
        "drainage_km2": nearest.get("drainage_km2"),
    }


def build_node_flood_records(
    graph: dict[str, Any],
    bbox: list[float],
    depth_grid: dict[str, Any] | None,
    velocity_grid: dict[str, Any] | None,
    discharge_grid: dict[str, Any] | None,
    vertices: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    nodes = graph.get("nodes") if isinstance(graph.get("nodes"), list) else []
    records: list[dict[str, Any]] = []
    for node in nodes:
        if not isinstance(node, dict) or not node.get("node_id"):
            continue
        location = node_location(node)
        record = {
            "node_id": node.get("node_id"),
            "name": node.get("name"),
            "node_type": node.get("node_type"),
            "data_type": node.get("data_type"),
            "lat": None if location is None else location[0],
            "lon": None if location is None else location[1],
            "in_flood_domain": False,
            "flood_depth_m": None,
            "flow_velocity": None,
            "peak_discharge_m3s": None,
            "nearest_channel": None,
        }
        if location is None:
            records.append(record)
            continue
        lat, lon = location
        record["in_flood_domain"] = point_in_fastflood_bbox(lat, lon, bbox)
        if depth_grid is not None:
            record["flood_depth_m"] = sample_geotiff(depth_grid, lat, lon)
        if velocity_grid is not None:
            record["flow_velocity"] = sample_geotiff(velocity_grid, lat, lon)
        if discharge_grid is not None:
            record["peak_discharge_m3s"] = sample_geotiff(discharge_grid, lat, lon)
        record["nearest_channel"] = nearest_channel(lat, lon, vertices)
        records.append(record)
    return records


def transform_fastflood_for_graph(
    graph: dict[str, Any],
    rain_summary: dict[str, Any],
    payload: dict[str, Any],
    fastflood_response: dict[str, Any],
    files: dict[str, str],
    node_flood: list[dict[str, Any]],
) -> dict[str, Any]:
    bbox = payload.get("autodem", {}).get("bbox") if isinstance(payload.get("autodem"), dict) else None
    return {
        "source": "fastflood",
        "graph_id": graph.get("graph_id"),
        "bbox": bbox,
        "rain": {
            "source": rain_summary.get("source"),
            "rain_mm_per_hour": rain_summary.get("rain_mm_per_hour"),
            "duration_hours": rain_summary.get("duration_hours"),
            "forcing_station_id": rain_summary.get("forcing_station_id"),
            "forcing_station_name": rain_summary.get("forcing_station_name"),
            "observed_at": rain_summary.get("observed_at"),
        },
        "files": {
            "flood_depth": files.get("whout.tif"),
            "peak_discharge": files.get("qout.tif"),
            "flow_velocity": files.get("vel.tif"),
            "terrain": files.get("dem.tif"),
            "channels": files.get("channel.geojson"),
        },
        "fastflood_status": {
            "status_code": fastflood_response.get("status_code"),
            "message": fastflood_response.get("message"),
        },
        "node_flood": node_flood,
    }


def flood_fields_from_record(flood: dict[str, Any]) -> dict[str, Any]:
    return {
        "in_flood_domain": flood.get("in_flood_domain"),
        "flood_depth_m": flood.get("flood_depth_m"),
        "flow_velocity": flood.get("flow_velocity"),
        "peak_discharge_m3s": flood.get("peak_discharge_m3s"),
        "nearest_channel": flood.get("nearest_channel"),
    }


def flood_records_by_node_id(overlay: dict[str, Any]) -> dict[str, dict[str, Any]]:
    return {
        record.get("node_id"): record
        for record in overlay.get("node_flood", [])
        if isinstance(record, dict) and record.get("node_id")
    }


def combine_graph_with_flood_overlay(graph: dict[str, Any], overlay: dict[str, Any]) -> dict[str, Any]:
    flood_by_id = flood_records_by_node_id(overlay)
    nodes = graph.get("nodes") if isinstance(graph.get("nodes"), list) else []
    combined_nodes = []
    for node in nodes:
        if not isinstance(node, dict):
            continue
        combined = dict(node)
        flood = flood_by_id.get(node.get("node_id"))
        if isinstance(flood, dict):
            combined["flood"] = flood_fields_from_record(flood)
        combined_nodes.append(combined)
    combined_graph = dict(graph)
    combined_graph["nodes"] = combined_nodes
    return {
        "graph": combined_graph,
        "flood": {
            "source": overlay.get("source"),
            "bbox": overlay.get("bbox"),
            "rain": overlay.get("rain"),
            "files": overlay.get("files"),
        },
    }


def combine_drop_with_flood_overlay(drop_alerts: list[Any], overlay: dict[str, Any]) -> list[dict[str, Any]]:
    flood_by_id = flood_records_by_node_id(overlay)
    combined_drop = []
    for alert in drop_alerts:
        if not isinstance(alert, dict):
            continue
        combined = dict(alert)
        flood = flood_by_id.get(alert.get("node_id"))
        if isinstance(flood, dict):
            combined["flood"] = flood_fields_from_record(flood)
        combined_drop.append(combined)
    return combined_drop


async def load_optional_geotiff(files: dict[str, str], name: str) -> dict[str, Any] | None:
    href = files.get(name)
    if not href:
        return None
    return read_geotiff(await download_bytes(href))


async def build_weather_flood_overlay(graph: dict[str, Any]) -> dict[str, Any]:
    rain_summary = await load_ims_rain_for_graph(graph)
    payload = build_fastflood_payload(graph, rain_summary)
    fastflood_response = await run_fastflood(payload)
    files = index_fastflood_files(fastflood_response)
    channel_geojson = None
    if files.get("channel.geojson"):
        loaded_channels = await download_json(files["channel.geojson"])
        if isinstance(loaded_channels, dict):
            channel_geojson = loaded_channels
    node_flood = build_node_flood_records(
        graph,
        payload["autodem"]["bbox"],
        await load_optional_geotiff(files, "whout.tif"),
        await load_optional_geotiff(files, "vel.tif"),
        await load_optional_geotiff(files, "qout.tif"),
        channel_vertices(channel_geojson),
    )
    overlay = transform_fastflood_for_graph(
        graph,
        rain_summary,
        payload,
        fastflood_response,
        files,
        node_flood,
    )
    overlay["ims"] = rain_summary
    overlay["fastflood_request"] = payload
    return overlay
