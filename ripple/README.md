# Adva Ripple Server

**Adva cascade engine** — standing Nahariya inventory, historical replay, and FastAPI demo. A confirmed drop spreads along static ripple chances until the path fades. Alerts rank by expected lives, then expected money.

![Python 3.12](https://img.shields.io/badge/Python-3.12-3776AB?style=for-the-badge&logo=python&logoColor=white)![FastAPI](https://img.shields.io/badge/FastAPI-0.115+-009688?style=for-the-badge&logo=fastapi&logoColor=white)![NetworkX](https://img.shields.io/badge/NetworkX-3.0+-2C5F2D?style=for-the-badge)![Uvicorn](https://img.shields.io/badge/Uvicorn-0.34+-4051B5?style=for-the-badge)![Docker](https://img.shields.io/badge/Docker-Compose-2496ED?style=for-the-badge&logo=docker&logoColor=white)

`ripple` owns the cascade graph, catalogs, and replay oracle. Callers use the Python API in [`PUBLIC_API.md`](PUBLIC_API.md) or the HTTP wrapper in `server.py`. NetworkX stays behind `ripple.api`.

The Nahariya graph is a standing city inventory of 1051 nodes and 6232 edges, collected by reusable per-source functions, plus the January 2020 event overlay. Every node carries a data type, WGS84 coordinates, and source ids. Arrows carry topology from sources, then chance, lag, and severity from published theory. Historical cases score replay; they do not set arrow values.

## Contents

- [Architecture](#architecture)
- [Demo](#demo)
- [HTTP API](#http-api)
- [JSON responses](#json-responses)
- [Layout](#layout)
- [Prerequisites](#prerequisites)
- [Run with Docker Compose](#run-with-docker-compose)
- [Run locally](#run-locally)
- [Configuration](#configuration)
- [Data files](#data-files)

## Architecture

```mermaid
flowchart LR
    BROWSER["Demo pages"] --> HTTP["server.py FastAPI"]
    HTTP --> API["ripple.api"]
    API --> GRAPH["RippleGraph"]
    API --> REPLAY["replay oracle"]
    HTTP --> COV["inventory.coverage"]
    GRAPH --> DATA["data/graph + catalogs"]
    REPLAY --> CASES["data/examples"]
```

| Layer | Role |
| --- | --- |
| `server.py` | FastAPI routes, HTML demo pages, JSON encoding of dataclasses |
| `config.py` | Host, port, graph paths, and fade threshold from `.env` |
| `api.py` | Load, drop, calm, replay, and graph edits |
| `algo/` | Graph load, ripple spread, catalog validation, replay scoring |
| `inventory/` | Source collectors, arrow builders, coverage matrix |
| `demo/` | Replay, graph viewer, and coverage tables |

A drop starts at one node. Each outgoing arrow multiplies path chance. The walk stops when chance falls below `fade_threshold` (default `0.15`). Expected loss uses the winning path:

- `expected_lives = ripple_chance × node.lives × last_edge.severity_lives`
- `expected_money_nis = ripple_chance × node.money_nis × last_edge.severity_money`

A `correlates` or `common_cause` label means the target is implicated by shared storm or spatial correlation.

## Demo

Three HTML pages ship with the FastAPI app. They call the same JSON routes a client would use.

| Page | URL | What it does |
| --- | --- | --- |
| Replay | [http://127.0.0.1:8765/](http://127.0.0.1:8765/) | Nahariya, 8 January 2020. Seeds only the first rain drop (`extreme_rain_western_galilee` at `2020-01-08T08:00:00+02:00`). The page posts `/api/replay` on load and on **Replay first drop**. It shows hits, calm nodes, false alarms, misses, and the top 25 ranked alerts. |
| Graph viewer | [http://127.0.0.1:8765/graph](http://127.0.0.1:8765/graph) | Loads `/api/graph`, plots nodes by WGS84, and lists nodes and edges. **Spread drop** posts `/api/drop` for the selected node and outlines cascade hits. |
| Data coverage | [http://127.0.0.1:8765/catalog](http://127.0.0.1:8765/catalog) | Loads `/api/coverage`. Each cell names the source and collector function. Color marks official fetch, OSM, theory, local computation, event overlay, or missing. |

`GET /demo` serves the same replay page as `GET /`. OpenAPI UI is at [http://127.0.0.1:8765/docs](http://127.0.0.1:8765/docs).

The replay page is a held-out scorecard: predicted alerts compared with what the historical case recorded. Hits are case nodes that appeared in the ripple. Misses are case nodes the ripple never reached. Calm nodes stayed below fade, with a recorded reason.

## HTTP API

The server listens on port `8765` by default. Successful reads return `200`. Domain errors on `POST` return `400` with `{ "error": "..." }`.

| Method | Path | Result |
| --- | --- | --- |
| `GET` | `/` `/demo` | Replay HTML |
| `GET` | `/graph` | Graph viewer HTML |
| `GET` | `/catalog` | Coverage HTML |
| `GET` | `/api/nodes` | All nodes |
| `GET` | `/api/graph` | Graph id, title, nodes, edges |
| `GET` | `/api/coverage` | Node-type and edge-method coverage matrix |
| `POST` | `/api/drop` | Ranked alerts from one confirmed drop |
| `POST` | `/api/calm` | Mark a node calm at a timestamp |
| `POST` | `/api/replay` | Score one historical case |
| `GET` | `/docs` | OpenAPI UI |

### Request bodies

`POST /api/drop`

```json
{
  "node_id": "extreme_rain_western_galilee",
  "timestamp": "2020-01-08T08:00:00+02:00",
  "source": "IMS",
  "severity": 0.95,
  "confidence": 1.0,
  "fade_threshold": 0.15
}
```

`timestamp` or `time` is accepted. Missing time uses now. Missing `source` defaults to `"http"`. Missing `fade_threshold` uses `RIPPLE_FADE_THRESHOLD`.

`POST /api/calm`

```json
{
  "node_id": "road_26755670",
  "timestamp": "2020-01-08T18:00:00+02:00"
}
```

`POST /api/replay`

```json
{
  "case_id": "nahariya_2020_01_08",
  "fade_threshold": 0.15,
  "seed_first_drop_only": true
}
```

Missing `case_id` defaults to `nahariya_2020_01_08`. Missing `seed_first_drop_only` defaults to `true`.

## JSON responses

Samples below are live payloads from the Nahariya graph. Lists are shortened; field names and types match the real responses. Datetimes serialize as ISO-8601 strings. Tuples serialize as JSON arrays.

### `GET /api/nodes` and node objects

Returns an array of nodes. Current graph: 1051 nodes.

```json
{
  "node_id": "gaaton_flood",
  "node_type": "hazard",
  "name": "Ga'aton River flood",
  "lives": 20.0,
  "money_nis": 80000000.0,
  "geo_scope": "nahariya",
  "notify": ["drainage_authority", "municipality", "police", "fire_rescue"],
  "combine": "or",
  "requires": [],
  "value_basis": "documented",
  "evidence_ids": ["nahariya_2020_01_08"],
  "data_type": "hazard",
  "location": {
    "lat": 33.003776,
    "lon": 35.103831,
    "itm_x": 210120.5,
    "itm_y": 767678.89,
    "address": "Nahariya",
    "geometry": "line",
    "cbs_locality_code": 9100,
    "maagal_id": null,
    "source_feature_id": "199511",
    "elevation_m": null
  },
  "source_ids": ["water_authority_streams", "osm_hot", "historical_cases"],
  "inventory_status": null
}
```

| Field | Meaning |
| --- | --- |
| `node_type` | `driver`, `hazard`, `asset`, `service`, `outcome`, or `barrier` |
| `lives` / `money_nis` | Standing exposure; `null` when unset |
| `notify` | Roles to alert, from `data/sources.json` |
| `combine` | `or` or `and` for inbound requirements |
| `data_type` | Catalog type such as `locality`, `hospital`, `hazard` |
| `location.lat` / `location.lon` | WGS84 |
| `location.itm_x` / `location.itm_y` | Optional EPSG:2039 |
| `location.geometry` | `point`, `line`, or `polygon` |
| `source_ids` | Catalog source ids that produced the node |

### `GET /api/graph`

```json
{
  "graph_id": "nahariya_2020",
  "title": "Nahariya standing inventory and January 2020 ripple overlay",
  "nodes": [{ "node_id": "gaaton_flood", "node_type": "hazard" }],
  "edges": [
    {
      "source": "extreme_rain_western_galilee",
      "target": "river_199515",
      "relation": "causes",
      "chance": 0.78,
      "lag_hours": 1.0,
      "geo_scope": "nahariya",
      "confidence": 0.65,
      "evidence_ids": [],
      "severity_lives": 1.0,
      "severity_money": 1.0,
      "value_basis": "theory",
      "source_ids": ["kirpich_tc", "ims_stations"],
      "method": "kirpich_tc"
    }
  ]
}
```

Current graph: 6232 edges. `relation` is one of `causes`, `depends_on`, `common_cause`, `correlates`, `mitigates`, `located_in`, `serves`. `chance`, `severity_lives`, and `severity_money` are in `[0, 1]`. `value_basis` is `theory`, `estimate`, or `documented`. `method` names the collector or rule that built the arrow.

### `POST /api/drop`

Returns a ranked array of alerts. A drop on `extreme_rain_western_galilee` currently returns 270 alerts. Rank is `expected_lives`, then `expected_money_nis`.

```json
[
  {
    "node_id": "school_211516",
    "ripple_chance": 0.2976,
    "lives": 120.0,
    "money_nis": 2500000.0,
    "expected_lives": 30.3601,
    "expected_money_nis": 334854.0,
    "relation": "causes",
    "path": [
      "extreme_rain_western_galilee",
      "river_section_1109974553",
      "road_73173726",
      "school_211516"
    ],
    "notify": ["municipality", "fire_rescue"],
    "evidence": []
  }
]
```

`path` is the winning node chain from the drop to the alerted node. `relation` is the last arrow on that path.

### `POST /api/calm`

```json
{ "ok": true }
```

### `POST /api/replay`

The demo posts `{ "case_id": "nahariya_2020_01_08", "seed_first_drop_only": true }`. With that flag the result has one step.

```json
{
  "case_id": "nahariya_2020_01_08",
  "steps": [
    {
      "drop": {
        "node_id": "extreme_rain_western_galilee",
        "timestamp": "2020-01-08T08:00:00+02:00",
        "source": "IMS / news",
        "severity": 0.95,
        "confidence": 1.0
      },
      "alerts": [
        {
          "node_id": "school_211516",
          "ripple_chance": 0.2976,
          "lives": 120.0,
          "money_nis": 2500000.0,
          "expected_lives": 30.3601,
          "expected_money_nis": 334854.0,
          "relation": "causes",
          "path": [
            "extreme_rain_western_galilee",
            "river_section_1109974553",
            "road_73173726",
            "school_211516"
          ],
          "notify": ["municipality", "fire_rescue"],
          "evidence": []
        }
      ]
    }
  ],
  "hit_node_ids": ["gaaton_flood", "nahariya_urban_flood", "nahariya_rail"],
  "missed_node_ids": ["nahariya_elementary_school", "road_26755876", "road_28090254"],
  "false_alarm_node_ids": [],
  "calm_node_ids": ["galilee_medical_center_flooded", "galilee_medical_center_power_loss"],
  "calm_reasons": [
    [
      "galilee_medical_center_flooded",
      "Galilee Medical Center is about 3 km from the city center on higher ground; the building was not reported flooded."
    ]
  ]
}
```

| Field | Meaning |
| --- | --- |
| `steps[].drop` | Seed drop applied for that step |
| `steps[].alerts` | Ranked ripple alerts after that drop |
| `hit_node_ids` | Case nodes the prediction reached |
| `missed_node_ids` | Case nodes the prediction missed |
| `false_alarm_node_ids` | Predicted nodes the case does not record |
| `calm_node_ids` | Nodes that correctly stayed below fade |
| `calm_reasons` | `[node_id, reason]` pairs for those calm nodes |

The live Nahariya first-drop replay currently scores 14 hits, 3 misses, 0 false alarms, 2 calm nodes, and 270 alerts.

### `GET /api/coverage`

```json
{
  "kinds": {
    "official": "Official fetch",
    "osm": "OSM / secondary map",
    "theory": "Paper or theory",
    "local": "Local computation",
    "overlay": "Event overlay",
    "missing": "Not collected"
  },
  "relations": ["causes", "correlates", "located_in"],
  "nodes": [
    {
      "id": "locality",
      "kind": "standing",
      "count": 1,
      "available": 1,
      "country": 1331,
      "existence": {
        "kind": "official",
        "label": "cbs_localities / collect_cbs_localities",
        "items": [
          {
            "source_id": "cbs_localities",
            "source_name": "CBS localities",
            "url": "https://data.gov.il/he/datasets/lamas/localities-in-israel",
            "function": "collect_cbs_localities",
            "kind": "official",
            "note": null
          }
        ]
      },
      "enrichment": {
        "kind": "official",
        "label": "cbs_localities / enrich_cbs_localities",
        "items": [
          {
            "source_id": "cbs_localities",
            "source_name": "CBS localities",
            "url": "https://data.gov.il/he/datasets/lamas/localities-in-israel",
            "function": "enrich_cbs_localities",
            "kind": "official",
            "note": null
          }
        ]
      }
    }
  ],
  "edges": [
    {
      "id": "osm_shared_endpoint",
      "count": 3366,
      "existence": {
        "kind": "osm",
        "label": "osm_topology / collect_osm_topology",
        "items": [
          {
            "source_id": "osm_topology",
            "source_name": "OSM shared-node and crossing topology",
            "url": "https://www.openstreetmap.org/",
            "function": "collect_osm_topology",
            "kind": "osm",
            "note": null
          }
        ]
      },
      "enrichment": {
        "kind": "local",
        "label": "osm_topology / enrich_road_criticality",
        "items": [
          {
            "source_id": "osm_topology",
            "source_name": "OSM shared-node and crossing topology",
            "url": "https://www.openstreetmap.org/",
            "function": "enrich_road_criticality",
            "kind": "local",
            "note": "chance 0.12"
          }
        ]
      }
    }
  ]
}
```

Node rows use catalog `data_type` ids. Edge rows use arrow `method` ids. `count` is collected in the current graph. `available` is the local Nahariya extract. `country` is the national source total when that extract is national.

### Error body

```json
{ "error": "'node_id'" }
```

## Layout

```
ripple/
  README.md
  PUBLIC_API.md
  Dockerfile
  compose.yaml
  requirements.txt
  .env
  .dockerignore
  config.py
  server.py
  api.py
  api_types.py
  algo/
    catalog.py
    graph.py
    infer.py
    replay.py
  inventory/
    build.py
    coverage.py
    sources/
    arrows/
  demo/
    index.html
    graph.html
    catalog.html
  data/
    graph/nahariya_2020.json
    examples/
    catalog/
    sources.json
    inventory/nahariya/
  tests/
    test_adva.py
```

- `config.py` loads `.env` and resolves graph, examples, and sources paths.
- `server.py` creates the FastAPI app, serves the demo pages, and wraps `load_adva()`.
- `api.py` is the teammate Python surface. `api_types.py` holds `Drop`, `Node`, `Edge`, `Location`, `RippleAlert`, and `ReplayResult`.
- `algo/` loads the graph, spreads a ripple, and scores replay against a case file.
- `inventory/` rebuilds the Nahariya standing graph. Run `python -m ripple.inventory.build` from the repo root.
- `demo/` is static HTML. Each page fetches the JSON routes above.

## Prerequisites

- Python 3.11+ locally, or Docker with Compose
- Repo root on `PYTHONPATH` when running `python ripple/server.py`

## Run with Docker Compose

From `ripple/`:

```powershell
docker compose up --build
```

The API listens on [http://localhost:8765](http://localhost:8765).

Compose builds from the repo root so the `ripple` package and `data/` files are in the image. The container binds `0.0.0.0:8765`, runs as `appuser`, and health-checks `GET /`.

Stop with:

```powershell
docker compose down
```

## Run locally

From the repo root:

```powershell
pip install -r ripple/requirements.txt
python -m unittest ripple.tests.test_adva -v
python ripple/server.py
```

Then open [http://127.0.0.1:8765/](http://127.0.0.1:8765/) for the replay demo.

## Configuration

Put settings in `ripple/.env`. Keep `.env` out of version control. `config.py` loads that file on import.

| Variable | Meaning |
| --- | --- |
| `RIPPLE_APP_NAME` | FastAPI title. Default `Adva`. |
| `RIPPLE_HOST` | Bind address. Default `127.0.0.1`. Compose sets `0.0.0.0`. |
| `RIPPLE_PORT` | HTTP port. Default `8765`. |
| `RIPPLE_GRAPH_PATH` | Graph JSON. Default `ripple/data/graph/nahariya_2020.json`. |
| `RIPPLE_EXAMPLES_DIR` | Historical cases. Default `ripple/data/examples`. |
| `RIPPLE_SOURCES_PATH` | Sources catalog. Default `ripple/data/sources.json`. |
| `RIPPLE_FADE_THRESHOLD` | Default drop and replay fade. Default `0.15`. |

## Data files

| Path | Contents |
| --- | --- |
| [`PUBLIC_API.md`](PUBLIC_API.md) | Python contract for teammates |
| [`data/graph/nahariya_2020.json`](data/graph/nahariya_2020.json) | Standing Nahariya graph |
| [`data/examples/`](data/examples/) | Historical cases; `nahariya_2020_01_08` is the demo oracle |
| [`data/sources.json`](data/sources.json) | Sources, inventory sources, notify map |
| [`data/catalog/data_types.json`](data/catalog/data_types.json) | Node data types |
| [`data/catalog/location_types.json`](data/catalog/location_types.json) | Location types |

Catalogs also record rivers, hiking trails, channel occupancy, power towers, and other infrastructure. Nahal Tzafit is the river-hiker example in those catalogs.
