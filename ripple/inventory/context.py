"""Area context passed into every source collector."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


PACKAGE_ROOT = Path(__file__).resolve().parents[1]


@dataclass(frozen=True)
class AreaContext:
    """Geographic filter for collectors. Swap this object to reuse the same sources."""

    name: str
    cbs_locality_code: int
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
    osm_relation_id=1932164,
    bbox=(32.987, 35.077, 33.045, 35.145),
    stream_ids=("199511",),
    cache_dir=PACKAGE_ROOT / "data" / "inventory" / "nahariya",
    geo_scope="nahariya",
)

ASHKELON = AreaContext(
    name="Ashkelon",
    cbs_locality_code=7100,
    osm_relation_id=1376782,
    bbox=(31.628, 34.520, 31.698, 34.620),
    cache_dir=PACKAGE_ROOT / "data" / "inventory" / "ashkelon",
    geo_scope="ashkelon",
)
