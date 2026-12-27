# Adva public API

This is the teammate-facing contract for **Adva** (אדוה). Call these functions from Python, or use the HTTP wrapper in `ripple/server.py`. Callers never receive a NetworkX object.

Import from the repo root:

```python
from datetime import datetime
from ripple.api import load_adva, save_adva
from ripple.api_types import Drop, Node, Edge
```

## Load and save

```python
adva = load_adva(
    graph_path="ripple/data/graph/nahariya_2020.json",
    examples_dir="ripple/data/examples",
    sources_path="ripple/data/sources.json",
)
save_adva(adva)                 # writes back to the load path
adva.save("tmp/nahariya.json")  # writes to another path
```

## Drop, calm, replay

```python
alerts = adva.drop(
    Drop(
        node_id="extreme_rain_western_galilee",
        timestamp=datetime.fromisoformat("2020-01-08T08:00:00+02:00"),
        source="IMS",
        severity=0.95,
    ),
    fade_threshold=0.15,
)
# alerts are ranked by crest = ripple_chance * node value

adva.mark_calm("nahariya_city_roads", datetime.fromisoformat("2020-01-08T18:00:00+02:00"))

result = adva.replay_case(
    "nahariya_2020_01_08",
    fade_threshold=0.15,
    seed_first_drop_only=True,
)
```

`RippleAlert` fields: `node_id`, `ripple_chance`, `value`, `crest`, `relation`, `path`, `notify`, `evidence`.

`ReplayResult` fields: `case_id`, `steps`, `hit_node_ids`, `missed_node_ids`, `false_alarm_node_ids`, `calm_node_ids`, `calm_reasons`.

A `correlates` or `common_cause` label means the target is implicated by shared storm or spatial correlation, not because the source caused it.

## Graph inspection and edits

```python
node = adva.get_node("gaaton_flood")
nodes = adva.list_nodes(node_type="asset")
out_edges = adva.outgoing_edges("gaaton_flood")
in_edges = adva.incoming_edges("nahariya_city_roads")

adva.add_node(Node(node_id="pump_1", node_type="asset", name="Pump 1", value=30))
adva.update_node("pump_1", value=35)
adva.add_edge(Edge(source="gaaton_flood", target="pump_1", relation="causes", chance=0.4))
adva.update_edge("gaaton_flood", "pump_1", "causes", chance=0.5)
adva.remove_edge("gaaton_flood", "pump_1", "causes")
adva.remove_node("pump_1")  # also removes incident edges
```

Rules:

- `chance` must be in `[0, 1]`
- `add_edge` requires both endpoints to exist, except `located_in` / `serves` geography labels
- `update_edge` is keyed by `(source, target, relation)` so `causes` and `correlates` can coexist
- edits apply in memory immediately; `save()` persists them

## HTTP wrapper

```text
python ripple/server.py
```

- `GET /` demo replay page
- `GET /api/nodes`
- `POST /api/drop` body: `{node_id, timestamp or time, source, severity?, fade_threshold?}`
- `POST /api/calm` body: `{node_id, timestamp}`
- `POST /api/replay` body: `{case_id, fade_threshold?, seed_first_drop_only?}`

Inbound microservice drop shape: `{source, time, node_id or geo, type, severity, confidence}`. The Python `Drop` uses `timestamp` for `time`.

## Data files

- Graph: `ripple/data/graph/nahariya_2020.json`
- Cases: `ripple/data/examples/`
- Sources and notify map: `ripple/data/sources.json`
