# Adva public API

This is the teammate-facing contract for **Adva** (אדוה). Call these functions from Python, or use the HTTP wrapper in `ripple/server.py`. Callers never receive a NetworkX object.

Import from the repo root:

```python
from datetime import datetime
from ripple.api import load_adva, save_adva
from ripple.api_types import Drop, Node, Edge, Location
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
# alerts are ranked by expected_lives, then expected_money_nis

adva.mark_calm("road_26755670", datetime.fromisoformat("2020-01-08T18:00:00+02:00"))

result = adva.replay_case(
    "nahariya_2020_01_08",
    fade_threshold=0.15,
    seed_first_drop_only=True,
)
```

`RippleAlert` fields: `node_id`, `ripple_chance`, `lives`, `money_nis`, `expected_lives`, `expected_money_nis`, `relation`, `path`, `notify`, `evidence`.

Expected loss uses the winning path:

- `expected_lives = ripple_chance × node.lives × last_edge.severity_lives`
- `expected_money_nis = ripple_chance × node.money_nis × last_edge.severity_money`

`ReplayResult` fields: `case_id`, `steps`, `hit_node_ids`, `missed_node_ids`, `false_alarm_node_ids`, `calm_node_ids`, `calm_reasons`.

A `correlates` or `common_cause` label means the target is implicated by shared storm or spatial correlation, not because the source caused it.

## Graph inspection and edits

```python
node = adva.get_node("gaaton_flood")
nodes = adva.list_nodes(node_type="asset")
out_edges = adva.outgoing_edges("gaaton_flood")
in_edges = adva.incoming_edges("road_26755670")

adva.add_node(Node(
    node_id="pump_1",
    node_type="asset",
    name="Pump 1",
    lives=2,
    money_nis=150000,
    data_type="pumping_station",
    location=Location(lat=33.0076, lon=35.0967, geometry="point"),
    source_ids=("osm_hot",),
))
adva.update_node("pump_1", lives=3)
adva.add_edge(Edge(source="gaaton_flood", target="pump_1", relation="causes", chance=0.4, severity_lives=0.5, severity_money=0.8, source_ids=("osm_topology",), method="manual"))
adva.update_edge("gaaton_flood", "pump_1", "causes", chance=0.5)
adva.remove_edge("gaaton_flood", "pump_1", "causes")
adva.remove_node("pump_1")  # also removes incident edges
```

Rules:

- `chance`, `severity_lives`, and `severity_money` must be in `[0, 1]`
- `lives` and `money_nis` must be `>= 0` when set
- `add_edge` requires both endpoints to exist, except `located_in` / `serves` geography labels
- `update_edge` is keyed by `(source, target, relation)` so `causes` and `correlates` can coexist
- standing inventory nodes carry `data_type`, `location`, and `source_ids`
- standing arrows carry `source_ids` and `method`; `value_basis` is `theory`, `estimate`, or a published `documented` number
- historical cases are the replay oracle only; they do not create arrows or set chance, lag, or severity
- `location.lat` and `location.lon` are WGS84; `itm_x` / `itm_y` are optional EPSG:2039
- `address` is required for hospitals, clinics, schools, senior homes, rail stations, EOCs, and fuel depots
- `data_type` and `source_ids` must match the catalogs
- edits apply in memory immediately; `save()` persists them

## HTTP wrapper

```text
python ripple/server.py
```

- `GET /` demo replay page
- `GET /graph` graph viewer
- `GET /catalog` data coverage tables
- `GET /compare` historical case versus prediction
- `GET /api/nodes`
- `GET /api/graph`
- `GET /api/coverage` node-type and edge-method coverage matrix
- `GET /api/cases` historical case list, with `replayable` for the loaded graph
- `GET /api/case?case_id=` one historical case record
- `POST /api/drop` body: `{node_id, timestamp or time, source, severity?, fade_threshold?}`
- `POST /api/calm` body: `{node_id, timestamp}`
- `POST /api/replay` body: `{case_id, fade_threshold?, seed_first_drop_only?}`

Inbound microservice drop shape: `{source, time, node_id or geo, type, severity, confidence}`. The Python `Drop` uses `timestamp` for `time`.

`Node` fields include `data_type`, `location`, `source_ids`, and `inventory_status`.

`Edge` fields include `source_ids`, `method`, `lag_hours`, `severity_lives`, and `severity_money`.

`Location` fields: `lat`, `lon`, `itm_x`, `itm_y`, `address`, `geometry`, `cbs_locality_code`, `maagal_id`, `source_feature_id`, `elevation_m`.

## Data files

- Graph: `ripple/data/graph/nahariya_2020.json`
- Combined demo graph: `ripple/data/graph/nahariya_ashkelon.json` (Nahariya plus Ashkelon / Barzilai 2015)
- Ashkelon graph: `ripple/data/graph/ashkelon_2015.json`
- Cases: `ripple/data/examples/`
- Sources, inventory sources, and notify map: `ripple/data/sources.json`
- Data types: `ripple/data/catalog/data_types.json`
- Location types: `ripple/data/catalog/location_types.json`
