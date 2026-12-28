"""Polyline helpers for arrow topology."""

from __future__ import annotations

import re

from ripple.inventory.draft import NodeDraft
from ripple.inventory.geo import haversine_m

Point = tuple[float, float]
ROAD_NAME_KEYS = (
    "name",
    "name:en",
    "name:he",
    "name:ar",
    "alt_name",
    "alt_name:en",
    "alt_name:he",
    "official_name",
)
HIGHWAY_CLASS_TOKENS = {
    "motorway",
    "trunk",
    "trunk_link",
    "primary",
    "primary_link",
    "secondary",
    "secondary_link",
    "tertiary",
    "residential",
    "unclassified",
    "living_street",
}


def osm_feature_id(element: dict) -> str:
    return f"{element.get('type', 'way')}/{element['id']}"


def index_osm_geometry(payload: dict | None) -> dict[str, list[Point]]:
    index: dict[str, list[Point]] = {}
    if not payload:
        return index
    for element in payload.get("elements", []):
        geometry = element.get("geometry") or []
        if geometry:
            index[osm_feature_id(element)] = [(float(p["lat"]), float(p["lon"])) for p in geometry]
        elif "lat" in element and "lon" in element:
            index[osm_feature_id(element)] = [(float(element["lat"]), float(element["lon"]))]
    return index


def index_osm_tags(payload: dict | None) -> dict[str, dict]:
    tags: dict[str, dict] = {}
    if not payload:
        return tags
    for element in payload.get("elements", []):
        tags[osm_feature_id(element)] = dict(element.get("tags") or {})
    return tags


def node_line(draft: NodeDraft, geometry_index: dict[str, list[Point]]) -> list[Point]:
    if draft.source_feature_id and draft.source_feature_id in geometry_index:
        return geometry_index[draft.source_feature_id]
    if draft.lat is None or draft.lon is None:
        return []
    return [(draft.lat, draft.lon)]


def polyline_length_m(points: list[Point]) -> float:
    if len(points) < 2:
        return 0.0
    return sum(
        haversine_m(points[i][0], points[i][1], points[i + 1][0], points[i + 1][1])
        for i in range(len(points) - 1)
    )


def _point_to_segment_m(point: Point, start: Point, end: Point) -> float:
    if start == end:
        return haversine_m(point[0], point[1], start[0], start[1])
    # Local equirectangular projection around the segment.
    lat0 = (start[0] + end[0] + point[0]) / 3
    meters_per_deg_lat = 111_320.0
    meters_per_deg_lon = 111_320.0 * max(0.2, abs(__import__("math").cos(__import__("math").radians(lat0))))
    px, py = point[1] * meters_per_deg_lon, point[0] * meters_per_deg_lat
    ax, ay = start[1] * meters_per_deg_lon, start[0] * meters_per_deg_lat
    bx, by = end[1] * meters_per_deg_lon, end[0] * meters_per_deg_lat
    dx, dy = bx - ax, by - ay
    denom = dx * dx + dy * dy
    t = 0.0 if denom == 0 else max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / denom))
    qx, qy = ax + t * dx, ay + t * dy
    return ((px - qx) ** 2 + (py - qy) ** 2) ** 0.5


def point_to_polyline_m(point: Point, line: list[Point]) -> float:
    if not line:
        return float("inf")
    if len(line) == 1:
        return haversine_m(point[0], point[1], line[0][0], line[0][1])
    return min(_point_to_segment_m(point, line[i], line[i + 1]) for i in range(len(line) - 1))


def polyline_distance_m(a: list[Point], b: list[Point]) -> float:
    if not a or not b:
        return float("inf")
    distances = [point_to_polyline_m(point, b) for point in a]
    distances.extend(point_to_polyline_m(point, a) for point in b)
    return min(distances)


def endpoints(line: list[Point]) -> tuple[Point, ...]:
    if not line:
        return ()
    if len(line) == 1:
        return (line[0],)
    return (line[0], line[-1])


def shares_endpoint(a: list[Point], b: list[Point], meters: float = 18.0) -> bool:
    for left in endpoints(a):
        for right in endpoints(b):
            if haversine_m(left[0], left[1], right[0], right[1]) <= meters:
                return True
    return False


def normalize_street(value: str) -> str:
    text = (value or "").lower().replace("(", " ").replace(")", " ")
    text = re.sub(r"[^\w\s\u0590-\u05ff]", " ", text, flags=re.UNICODE)
    tokens = [token for token in text.split() if token not in HIGHWAY_CLASS_TOKENS and not token.isdigit()]
    return " ".join(tokens)


def street_from_address(address: str | None) -> str:
    if not address:
        return ""
    return normalize_street(address.split(",")[0])


def road_street_names(draft: NodeDraft, tags_index: dict[str, dict]) -> tuple[str, ...]:
    names: list[str] = []
    tags = tags_index.get(draft.source_feature_id or "", {})
    for key in ROAD_NAME_KEYS:
        value = tags.get(key)
        if value:
            names.append(str(value))
    if draft.name:
        names.append(draft.name.split(" (")[0])
    unique: list[str] = []
    seen: set[str] = set()
    for name in names:
        key = normalize_street(name)
        if key and key not in seen:
            seen.add(key)
            unique.append(name)
    return tuple(unique)


def address_matches_road(address: str | None, draft: NodeDraft, tags_index: dict[str, dict]) -> bool:
    street = street_from_address(address)
    if len(street) < 3:
        return False
    for name in road_street_names(draft, tags_index):
        road = normalize_street(name)
        if len(road) < 3:
            continue
        if road in street or street in road:
            return True
    return False


def highway_class(draft: NodeDraft, tags_index: dict[str, dict]) -> str:
    tags = tags_index.get(draft.source_feature_id or "", {})
    if tags.get("highway"):
        return str(tags["highway"])
    name = draft.name.lower()
    for token in (
        "motorway",
        "trunk_link",
        "trunk",
        "primary_link",
        "primary",
        "secondary_link",
        "secondary",
        "tertiary",
        "residential",
        "unclassified",
        "living_street",
    ):
        if token in name:
            return token
    return ""
