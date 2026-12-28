"""Historical replay and hit/miss scoring."""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

from ripple.api_types import Drop, ReplayResult, ReplayStep, RippleAlert


def parse_timestamp(value: str) -> datetime:
    return datetime.fromisoformat(value)


def load_case(examples_dir: str | Path, case_id: str) -> dict:
    directory = Path(examples_dir)
    index = json.loads((directory / "index.json").read_text(encoding="utf-8"))
    for entry in index["cases"]:
        if entry["case_id"] == case_id:
            return json.loads((directory / entry["file"]).read_text(encoding="utf-8"))
    direct = directory / f"{case_id}.json"
    if direct.exists():
        return json.loads(direct.read_text(encoding="utf-8"))
    raise FileNotFoundError(f"Unknown case_id: {case_id}")


def drop_from_case(case: dict) -> Drop:
    raw = case["first_drop"]
    return Drop(
        node_id=raw["node_id"],
        timestamp=parse_timestamp(raw["timestamp"]),
        source=raw["source"],
        severity=raw.get("severity"),
        confidence=raw.get("confidence", 1.0),
    )


def score_replay(case: dict, alerts: list[RippleAlert], first_drop_id: str) -> ReplayResult:
    predicted = {alert.node_id for alert in alerts}
    happened = set(case.get("happened", [])) - {first_drop_id}
    calm = {item["node_id"] for item in case.get("did_not_happen", [])}
    hits = tuple(sorted(predicted & happened))
    misses = tuple(sorted(happened - predicted))
    false_alarms = tuple(sorted(predicted & calm))
    calm_ok = tuple(sorted(calm - predicted))
    reasons = tuple(
        (item["node_id"], item["reason"])
        for item in case.get("did_not_happen", [])
        if item["node_id"] in calm_ok
    )
    step = ReplayStep(drop=drop_from_case(case), alerts=tuple(alerts))
    return ReplayResult(
        case_id=case["case_id"],
        steps=(step,),
        hit_node_ids=hits,
        missed_node_ids=misses,
        false_alarm_node_ids=false_alarms,
        calm_node_ids=calm_ok,
        calm_reasons=reasons,
    )
