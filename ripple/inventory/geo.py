"""WGS84 / ITM helpers and planar distance."""

from __future__ import annotations

import math

# EPSG:2039 Israel Transverse Mercator on GRS80.
_A = 6378137.0
_F = 1 / 298.257222101
_E2 = _F * (2 - _F)
_K0 = 1.0000067
_LAT0 = math.radians(31.73439361111111)
_LON0 = math.radians(35.20451694444445)
_FE = 219529.584
_FN = 626907.39


def _meridian_arc(lat: float) -> float:
    e2 = _E2
    return _A * (
        (1 - e2 / 4 - 3 * e2**2 / 64 - 5 * e2**3 / 256) * lat
        - (3 * e2 / 8 + 3 * e2**2 / 32 + 45 * e2**3 / 1024) * math.sin(2 * lat)
        + (15 * e2**2 / 256 + 45 * e2**3 / 1024) * math.sin(4 * lat)
        - (35 * e2**3 / 3072) * math.sin(6 * lat)
    )


def wgs84_to_itm(lat: float, lon: float) -> tuple[float, float]:
    lat_r = math.radians(lat)
    lon_r = math.radians(lon)
    e2 = _E2
    ep2 = e2 / (1 - e2)
    n = _A / math.sqrt(1 - e2 * math.sin(lat_r) ** 2)
    t = math.tan(lat_r) ** 2
    c = ep2 * math.cos(lat_r) ** 2
    a = (lon_r - _LON0) * math.cos(lat_r)
    m = _meridian_arc(lat_r)
    m0 = _meridian_arc(_LAT0)
    x = _FE + _K0 * n * (
        a + (1 - t + c) * a**3 / 6 + (5 - 18 * t + t**2 + 72 * c - 58 * ep2) * a**5 / 120
    )
    y = _FN + _K0 * (
        m
        - m0
        + n
        * math.tan(lat_r)
        * (a**2 / 2 + (5 - t + 9 * c + 4 * c**2) * a**4 / 24 + (61 - 58 * t + t**2 + 600 * c - 330 * ep2) * a**6 / 720)
    )
    return x, y


def itm_to_wgs84(x: float, y: float) -> tuple[float, float]:
    e2 = _E2
    ep2 = e2 / (1 - e2)
    m = _meridian_arc(_LAT0) + (y - _FN) / _K0
    mu = m / (_A * (1 - e2 / 4 - 3 * e2**2 / 64 - 5 * e2**3 / 256))
    e1 = (1 - math.sqrt(1 - e2)) / (1 + math.sqrt(1 - e2))
    fp = (
        mu
        + (3 * e1 / 2 - 27 * e1**3 / 32) * math.sin(2 * mu)
        + (21 * e1**2 / 16 - 55 * e1**4 / 32) * math.sin(4 * mu)
        + (151 * e1**3 / 96) * math.sin(6 * mu)
    )
    n = _A / math.sqrt(1 - e2 * math.sin(fp) ** 2)
    r = _A * (1 - e2) / (1 - e2 * math.sin(fp) ** 2) ** 1.5
    t = math.tan(fp) ** 2
    c = ep2 * math.cos(fp) ** 2
    d = (x - _FE) / (n * _K0)
    lat = fp - (n * math.tan(fp) / r) * (
        d**2 / 2
        - (5 + 3 * t + 10 * c - 4 * c**2 - 9 * ep2) * d**4 / 24
        + (61 + 90 * t + 298 * c + 45 * t**2 - 252 * ep2 - 3 * c**2) * d**6 / 720
    )
    lon = _LON0 + (
        d
        - (1 + 2 * t + c) * d**3 / 6
        + (5 - 2 * c + 28 * t - 3 * c**2 + 8 * ep2 + 24 * t**2) * d**5 / 120
    ) / math.cos(fp)
    return math.degrees(lat), math.degrees(lon)


def haversine_m(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    r = 6371000.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlmb = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dlmb / 2) ** 2
    return 2 * r * math.asin(min(1.0, math.sqrt(a)))


def in_bbox(lat: float, lon: float, bbox: tuple[float, float, float, float] | None) -> bool:
    if bbox is None:
        return True
    south, west, north, east = bbox
    return south <= lat <= north and west <= lon <= east


def line_intersects_bbox(points: list[tuple[float, float]], bbox: tuple[float, float, float, float] | None) -> bool:
    if bbox is None:
        return True
    return any(in_bbox(lat, lon, bbox) for lat, lon in points)
