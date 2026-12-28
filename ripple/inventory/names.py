"""Stream-name helpers shared by river collectors and membership arrows."""

from __future__ import annotations

PREFIXES = (
    "נחל ",
    "nahal ",
    "stream ",
    "river ",
    "wadi ",
    "נחל-",
    "nahal-",
)
OSM_NAME_KEYS = (
    "name:he",
    "name",
    "name:en",
    "alt_name",
    "alt_name:en",
    "alt_name:he",
    "official_name",
)


def normalize_stream_name(name: str | None) -> str:
    text = (name or "").strip().lower()
    for mark in ("'", "'", "`", "׳", "״", '"'):
        text = text.replace(mark, "")
    text = " ".join(text.replace("-", " ").split())
    changed = True
    while changed and text:
        changed = False
        for prefix in PREFIXES:
            if text.startswith(prefix):
                text = text[len(prefix) :].strip()
                changed = True
    return text


def osm_waterway_names(tags: dict | None) -> list[str]:
    names: list[str] = []
    for key in OSM_NAME_KEYS:
        value = (tags or {}).get(key)
        if value and value not in names:
            names.append(str(value))
    return names


def names_match(left: str | None, right: str | None) -> bool:
    a = normalize_stream_name(left)
    b = normalize_stream_name(right)
    return bool(a) and a == b


def any_name_match(left_names: list[str] | tuple[str, ...], right_names: list[str] | tuple[str, ...]) -> bool:
    left = {normalize_stream_name(name) for name in left_names if normalize_stream_name(name)}
    right = {normalize_stream_name(name) for name in right_names if normalize_stream_name(name)}
    return bool(left & right)


def is_unnamed_waterway(name: str | None) -> bool:
    text = (name or "").strip().lower()
    return (not text) or text.startswith("waterway ")
