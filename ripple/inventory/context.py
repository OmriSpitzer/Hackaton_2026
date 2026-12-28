"""Area context passed into every source collector."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path


PACKAGE_ROOT = Path(__file__).resolve().parents[1]


@dataclass(frozen=True)
class AreaContext:
    """Geographic filter for collectors. Swap this object to reuse the same sources."""

    name: str
    cbs_locality_code: int
    hebrew_name: str = ""
    osm_relation_id: int | None = None
    bbox: tuple[float, float, float, float] | None = None
    stream_ids: tuple[str, ...] = ()
    cache_dir: Path | None = None
    geo_scope: str | None = None

    @property
    def scope(self) -> str:
        return self.geo_scope or self.name.lower().replace(" ", "_")

    def cache_path(self, source_id: str, suffix: str = ".json") -> Path | None:
        if self.cache_dir is None:
            return None
        return self.cache_dir / f"{source_id}{suffix}"


NAHARIYA = AreaContext(
    name="Nahariya",
    cbs_locality_code=9100,
    hebrew_name="נהריה",
    osm_relation_id=1932164,
    bbox=(32.987, 35.077, 33.045, 35.145),
    stream_ids=("199511",),
    cache_dir=PACKAGE_ROOT / "data" / "inventory" / "nahariya",
    geo_scope="nahariya",
)

ASHKELON = AreaContext(
    name="Ashkelon",
    cbs_locality_code=7100,
    hebrew_name="אשקלון",
    osm_relation_id=1376782,
    bbox=(31.628, 34.520, 31.698, 34.620),
    cache_dir=PACKAGE_ROOT / "data" / "inventory" / "ashkelon",
    geo_scope="ashkelon",
)


def locality_needles(context: AreaContext) -> tuple[str, ...]:
    """English, Hebrew, CBS code, and cached CBS aliases for the current city."""
    needles = [context.name, context.hebrew_name, str(context.cbs_locality_code)]
    cache = context.cache_path("cbs_localities")
    if cache is not None and cache.exists():
        try:
            rows = json.loads(cache.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            rows = []
        if isinstance(rows, list):
            for row in rows:
                if not isinstance(row, dict):
                    continue
                for key in ("שם_ישוב", "שם_ישוב_לועזי", "english_name", "hebrew_name"):
                    value = str(row.get(key) or "").strip()
                    if value:
                        needles.append(value)
    return tuple(dict.fromkeys(needle for needle in needles if needle))


def text_matches_locality(text: str, context: AreaContext) -> bool:
    haystack = text or ""
    lowered = haystack.lower()
    for needle in locality_needles(context):
        if needle in haystack or needle.lower() in lowered:
            return True
    return False
