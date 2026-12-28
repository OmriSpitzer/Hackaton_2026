# Weather flood overlay data changes

`utils/weatherforcast.py` turns IMS rain observations into a FastFlood run, then reshapes the FastFlood files so they can be joined to the ripple graph by `node_id`. `GET /ripple` is the route the frontend uses. It loads `_graph` from the lifespan ripple fetch and drop, joins the flood overlay, and returns `graph`, `drop`, and `flood`.

## Pipeline

```text
ripple graph
  -> IMS stations + daily rain
  -> rain intensity and duration
  -> FastFlood request
  -> FastFlood file URLs
  -> node_flood records keyed by node_id
  -> graph nodes with a flood field
```

## 1. Graph pulled from ripple

`_graph`, filled from ripple `GET /api/graph` on startup, is the join target. Nodes already carry `node_id` and WGS84 `location`.

```json
{
  "graph_id": "nahariya_2020",
  "title": "Nahariya standing inventory and January 2020 ripple overlay",
  "nodes": [
    {
      "node_id": "river_199511",
      "name": "געתון",
      "node_type": "asset",
      "data_type": "river",
      "location": { "lat": 33.003776, "lon": 35.103831 }
    }
  ],
  "edges": []
}
```

The graph bounds become the FastFlood bbox:

```text
[min_longitude, max_latitude, max_longitude, min_latitude]
```

A three-node Nahariya smoke graph produced this padded bbox:

```json
[35.0946, 33.0226, 35.116, 32.998776]
```

## 2. IMS raw observation

IMS ObservationDataAPI: `https://api.ims.gov.il/v1/envista`. Auth header: `Authorization: ApiToken <WEATHER_API_KEY>`.

Stations near the graph, then daily 10-minute records:

```json
{
  "stationId": 343,
  "data": [
    {
      "datetime": "2026-12-28T10:20:00+02:00",
      "channels": [
        { "id": 1, "name": "Rain", "value": 0.0, "status": 1, "valid": true }
      ]
    }
  ]
}
```

`Rain` is millimetres in that 10-minute interval. Channel ids differ by station, so the helper matches the channel name `Rain`.

## 3. IMS rain changed into FastFlood forcing

Each nearby rain station is reduced to totals and intensity. FastFlood needs one event-average intensity in mm/hour and a duration in hours. The helper uses the wettest nearby station.

Live smoke values from 28 December 2026:

```json
{
  "source": "IMS",
  "station_count": 1,
  "forcing_station_id": 343,
  "forcing_station_name": "SHAVE ZIYYON",
  "rain_mm_per_hour": 2.038,
  "duration_hours": 10.5,
  "observed_at": "2026-12-28T10:30:00+02:00",
  "stations": [
    {
      "station_id": 343,
      "name": "SHAVE ZIYYON",
      "lat": 32.9836,
      "lon": 35.0923,
      "rain_total_mm": 21.4,
      "duration_hours": 10.5,
      "rain_mm_per_hour": 2.038,
      "last_hour_mm": 0.2,
      "last_hour_mm_per_hour": 0.2
    }
  ]
}
```

| IMS field | After change | FastFlood field |
| --- | --- | --- |
| `channels[].name = Rain`, `value` in mm / 10 min | sum of valid intervals / hours covered | `rain` (mm/hour) |
| count of valid 10-minute records | `interval_count * 10/60` | `dur` (hours) |
| station `location.latitude/longitude` | stations inside or near the graph bbox | chooses which rain drives the run |
| graph node `location.lat/lon` | padded min/max | `autodem.bbox` |

## 4. FastFlood request

`POST https://webapp-prod-fastflood.azurewebsites.net/v1/model/run-and-wait`

```json
{
  "autodem": {
    "bbox": [35.0946, 33.0226, 35.116, 32.998776],
    "resolution": "low"
  },
  "rain": 2.038,
  "dur": 10.5
}
```

## 5. FastFlood raw response

The API returns temporary file links. Those rasters are not graph records yet.

```json
{
  "status_code": 200,
  "message": "Model executed successfully",
  "data": {
    "files": [
      { "name": "whout.tif", "type": "ModelOutputFile", "href": "https://storageprodfastflood.blob.core.windows.net/..." },
      { "name": "qout.tif", "type": "ModelOutputFile", "href": "https://..." },
      { "name": "vel.tif", "type": "ModelOutputFile", "href": "https://..." },
      { "name": "dem.tif", "type": "ModelOutputFile", "href": "https://..." },
      { "name": "channel.geojson", "type": "ModelOutputFile", "href": "https://..." }
    ]
  },
  "errors": null
}
```

| FastFlood file | Meaning |
| --- | --- |
| `whout.tif` | Peak flood depth in metres, Web Mercator GeoTIFF |
| `qout.tif` | Peak discharge |
| `vel.tif` | Peak flow velocity |
| `dem.tif` | Terrain |
| `channel.geojson` | Channel lines in WGS84 with `q` and `drainage` |

## 6. FastFlood data changed so it can join the graph

The helper downloads the rasters and channel GeoJSON, then writes one record per graph node. Join key is `node_id`. Location is copied from the graph so the sample is taken at the same point the graph uses.

Live smoke sample for `river_199511`:

```json
{
  "source": "fastflood",
  "graph_id": "nahariya_smoke",
  "bbox": [35.0946, 33.0226, 35.116, 32.998776],
  "rain": {
    "source": "IMS",
    "rain_mm_per_hour": 2.038,
    "duration_hours": 10.5,
    "forcing_station_id": 343,
    "forcing_station_name": "SHAVE ZIYYON",
    "observed_at": "2026-12-28T10:30:00+02:00"
  },
  "files": {
    "flood_depth": "https://.../whout.tif",
    "peak_discharge": "https://.../qout.tif",
    "flow_velocity": "https://.../vel.tif",
    "terrain": "https://.../dem.tif",
    "channels": "https://.../channel.geojson"
  },
  "node_flood": [
    {
      "node_id": "river_199511",
      "name": "Gaaton",
      "node_type": "asset",
      "data_type": "river",
      "lat": 33.003776,
      "lon": 35.103831,
      "in_flood_domain": true,
      "flood_depth_m": 0.000000,
      "flow_velocity": 0.001923,
      "peak_discharge_m3s": 0.000073,
      "nearest_channel": {
        "distance_m": 17.8,
        "discharge_m3s": 0.644056,
        "drainage_km2": 1.617876
      }
    }
  ]
}
```

| FastFlood output | Graph-ready field |
| --- | --- |
| `whout.tif` sampled at node lat/lon | `node_flood[].flood_depth_m` |
| `vel.tif` sampled at node lat/lon | `node_flood[].flow_velocity` |
| `qout.tif` sampled at node lat/lon | `node_flood[].peak_discharge_m3s` |
| `channel.geojson` nearest vertex within 250 m | `node_flood[].nearest_channel` |
| node inside FastFlood bbox | `node_flood[].in_flood_domain` |
| graph `node_id` | `node_flood[].node_id` |

## 7. Combined graph node

`combine_graph_with_flood_overlay()` copies each graph node and attaches the matching `node_flood` row under `flood`.

```json
{
  "node_id": "river_199511",
  "name": "Gaaton",
  "node_type": "asset",
  "data_type": "river",
  "location": { "lat": 33.003776, "lon": 35.103831 },
  "flood": {
    "in_flood_domain": true,
    "flood_depth_m": 0.000000,
    "flow_velocity": 0.001923,
    "peak_discharge_m3s": 0.000073,
    "nearest_channel": {
      "distance_m": 17.8,
      "discharge_m3s": 0.644056,
      "drainage_km2": 1.617876
    }
  }
}
```

`GET /ripple` returns the frontend payload with flood joined onto graph nodes and drop alerts:

```json
{
  "graph": { "graph_id": "nahariya_2020", "nodes": ["... with flood ..."], "edges": [] },
  "drop": [
    {
      "node_id": "river_199511",
      "ripple_chance": 0.8,
      "flood": {
        "in_flood_domain": true,
        "flood_depth_m": 0.000000,
        "flow_velocity": 0.001923,
        "peak_discharge_m3s": 0.000073
      }
    }
  ],
  "flood": {
    "source": "fastflood",
    "bbox": [35.0946, 33.0226, 35.116, 32.998776],
    "rain": { "rain_mm_per_hour": 2.038, "duration_hours": 10.5 },
    "files": { "flood_depth": "https://.../whout.tif" }
  }
}
```

The flood overlay is cached in `DB_CONFIG` as ripple kind `flood` for 10 minutes. If IMS or FastFlood is unavailable, `GET /ripple` still returns the original graph and drop.
