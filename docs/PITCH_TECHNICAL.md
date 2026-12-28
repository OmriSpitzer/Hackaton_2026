# Adva technical brief for pitch writers

This brief describes the Adva (אדוה) system as it exists in this repository. It is written for a later pitch writer or another machine. Every count, source, and Nahariya score below comes from the current catalogs, graphs, and a replay of the combined Nahariya–Ashkelon graph.

Adva is an Israel disaster-ripple system. A confirmed drop spreads on a sourced city graph. Alerts are ranked by expected lives, then expected money.

## 1. What Adva is

Adva turns a city inventory and a confirmed hazard drop into a ranked list of likely downstream impacts. Officials can see which facilities, roads, and services sit on the winning path, and which teams those nodes notify.

The current demo loads the combined graph:

- File: `ripple/data/graph/nahariya_ashkelon.json`
- Title: Nahariya and Ashkelon standing inventories with historical overlays
- Size: **3798 nodes**, **21199 edges**

Standing inventories that feed that graph:

| Graph | Nodes | Edges | Schools | Notes |
| --- | ---: | ---: | ---: | --- |
| Nahariya, January 2020 overlay | 1051 | 6232 | 184 | Includes Ga'aton replay vocabulary |
| Ashkelon, November 2015 overlay | 2747 | 14967 | 436 | Includes Barzilai Hospital flood overlay |
| Combined demo graph | 3798 | 21199 | 620 | Both historical cases can be replayed |

Demo surfaces, served by `python ripple/server.py` at `http://127.0.0.1:8765/`:

- `/` replay
- `/compare` historical case versus prediction
- `/graph` graph viewer
- `/catalog` data coverage tables

The teammate contract is `ripple/PUBLIC_API.md`. Callers use `load_adva`, `drop`, `mark_calm`, and `replay_case`. They never receive a NetworkX object.

## 2. How the system works

```mermaid
flowchart LR
  sources[OfficialAndOsmSources] --> inventory[StandingInventory]
  inventory --> arrows[SourcedArrows]
  arrows --> theory[TheoryChanceLagSeverity]
  theory --> graph[CityGraph]
  drop[ConfirmedDrop] --> spread[RippleSpread]
  graph --> spread
  spread --> alerts[RankedAlerts]
  cases[HistoricalCases] --> score[ReplayScorecard]
  alerts --> score
```

### Standing inventory

Reusable collectors in `ripple/inventory/sources/` populate one city at a time from an `AreaContext` (name, Hebrew name, CBS locality code, bounding box, cache). Each standing node carries:

- `data_type` from `ripple/data/catalog/data_types.json`
- WGS84 coordinates, with optional ITM (`EPSG:2039`)
- `source_ids` that name the collector or overlay that produced the node
- exposure fields `lives` and `money_nis` when the type has them

Nahariya and Ashkelon use the same collectors. After collection, city-specific overlays add the historical replay vocabulary: the rain drop, river flood, urban flood, hospital access, senior-home power loss, and related service or outcome nodes.

### Arrows

Arrows are collected the same way as nodes. Topology comes from sources. Chance, lag, and severity then come from published theory:

- **Kirpich time of concentration** (`kirpich_tc`): lag hours from `Tc = 0.0195 L^0.77 S^-0.385`. Missing slope uses a stated 1 hour default.
- **Floodplain distance** (`floodplain_distance`): chance falls with polyline distance from the channel. Crossings keep a higher chance.
- **Simplified depth-damage** (`depth_damage`): severity and chance fall with facility frontage distance. Schools and senior homes keep higher life severity.

OSM shared endpoints, polyline crossings, nearest facility frontage, and address-named approach roads create the couplings. Power arrows follow OSM line, tower, and substation geometry, then local feed exposure.

Historical cases are the replay oracle only. They do not create arrows or set chance, lag, or severity.

### Ripple spread

A `Drop` names a node, timestamp, source, and optional severity. Spread walks `causes`, `correlates`, and `common_cause` edges. Path chance is the product of edge chances, times any mitigation on the target. Spread stops when chance falls below `fade_threshold` (default **0.15**).

A `correlates` or `common_cause` label means the target is implicated by shared storm or spatial correlation. The source is not claimed to have caused the target.

`mark_calm` can silence a node. Spread then skips that node and does not continue through it.

### Ranking and expected loss

Each alert carries `ripple_chance`, `lives`, `money_nis`, `expected_lives`, `expected_money_nis`, `relation`, `path`, `notify`, and `evidence`.

Expected loss uses the winning path:

- `expected_lives = ripple_chance × node.lives × last_edge.severity_lives`
- `expected_money_nis = ripple_chance × node.money_nis × last_edge.severity_money`

Alerts sort by expected lives, then expected money, then ripple chance, then node id.

### Replay scorecard

`replay_case` seeds only the first historical drop by default, spreads the ripple, and scores the alerts against the held-out case:

- **Hit**: predicted and listed in `happened`
- **Miss**: listed in `happened` and not predicted
- **Calm held**: listed in `did_not_happen` and not predicted
- **False alarm**: listed in `did_not_happen` and predicted

Predicted nodes that the case file never labeled are shown as extras. They are not scored as false alarms, because the historical record is incomplete.

## 3. Notable data sources

`ripple/data/sources.json` is the source catalog. Two groups matter for the pitch: sources that currently fill the graphs, and sources that are named but not yet live.

### Used in the current graphs

| Source | What it contributes now |
| --- | --- |
| CBS localities (`cbs_localities`) | Locality node, CBS code, Hebrew and English names. Nahariya `9100` / נהריה. Ashkelon `7100` / אשקלון. |
| Ministry of Education (`mosdot_edu`) | Schools, kindergartens, and daycares with ITM coordinates. 184 Nahariya institutions, 436 Ashkelon institutions. |
| Ministry of Housing elderly-housing GIS (`elderly_housing_gis`) | Located senior homes. Current senior-home nodes come from this source. |
| Water Authority streams (`water_authority_streams`) | Named rivers. Nahariya graph has 5 rivers, including Ga'aton (געתון), Kziv (כזיב), Shaal (שעל), and Beit HaEmek (בית-העמק). |
| Water Authority hydrometric stations (`water_authority_stations`) | 5 Nahariya-area gauges on the standing inventory. |
| Israel Railways / MOT rail stations (`mot_rail_stations`) | Official station ids, merged with OSM coordinates. Nahariya station `1600` becomes `nahariya_rail`. Ashkelon station `5900` is `rail_station_5900`. |
| IMS station table (`ims_stations`) | Rain stations. Nahariya: `110390` Nahariyya Rasko. Ashkelon: `141625` Ashqelon. |
| OSM / HOT (`osm_hot`) | Road sections, rail sections, river geometry, hospital coordinates, rail-station fallback geometry. Nahariya has 783 road sections. Ashkelon has 2154. |
| OSM power (`osm_power`) | Power line sections, towers, and substations. Nahariya: 2 towers, 3 line sections, 1 substation. Ashkelon: 55 towers, 18 line sections, 3 substations. |
| Historical cases (`historical_cases`) | Replay oracle, event overlay nodes, and cited news / State Comptroller sources. These files do not set arrow values. |

Nahariya case citations used as the scorecard:

- Times of Israel, Ga'aton diversion and mall construction
- State Comptroller, local-authority flood preparedness, winter 2020
- Ynet, Nahariya cloudburst
- Matzav, senior-home evacuation after flooding and power loss
- Walla, northern floods and the Nahariya drowning
- Israel Hayom, man killed trying to save family near Nahariya

### Catalogued or inbound, not live in the current graph

These appear in `ripple/data/sources.json` and are part of the intended system. The current inventory builders do not ingest them as live drops or as the primary geometry for the named type.

- Live IMS rain observations and accumulated rain
- data.gov.il IMS rain history tables
- Live Water Authority river flow and forecasts (`floods.online`)
- Water Authority historical peak discharge
- Israel Police road closures
- Israel Railways live suspensions
- IEC outage portal
- Home Front Command civil alerts
- MDA / news live operational feeds (live MDA is mostly closed; cases currently use after-action reports)
- MOT numbered road segments and road-authority layers
- Survey of Israel rivers GIS (`mapi_rivers`)
- MOT bridges GIS
- Maagal national emergency geo ids
- GovMap / Survey of Israel mapping portal
- Ministry of Energy official power-asset codelist (tower coordinates are often closed; OSM is the open geometry now)
- MOLSA nursing-home table (collector exists; both city caches are empty)
- Israel climate-risks portal (future context only; it must not set arrow chances or replay outcomes)

## 4. Missing data we want

These gaps are visible in the catalogs, coverage matrix, caches, and Nahariya replay.

**Official road geometry and authority.** Road sections currently come from OSM. MOT `roadnumbers` and `roadauthority` are catalogued and unused. Official closures and numbered segments would give the ripple a street identity that matches police and municipal reports.

**Bridges and culverts.** Both types are in the data-type catalog. Coverage lists `bridge_crossing` and `culvert_crossing` as missing edge methods. Nahariya’s Ga'aton crossings are a natural place for those couplings.

**Live hazard and response feeds.** The inbound catalog names IMS rain, Water Authority flow, police closures, rail suspensions, IEC outages, and Home Front Command alerts. Replay today starts from one overlay rain drop. A live or historical observation series would replace that single seed with measured rain and discharge.

**Drainage and water infrastructure.** Clinics, EOCs, drainage channels, pumping stations, WWTPs, desalination plants, dams, reservoirs, and fuel depots are catalogued. They are absent from the Nahariya and Ashkelon standing inventories.

**Topographic elevation.** Roads, schools, hospitals, and the urban-flood overlay currently carry planar coordinates. Rain stations keep a published height. A Survey of Israel digital terrain model, available through GovMap, would give each asset a ground elevation, a local slope, and a height above the nearest channel or drain. Urban flood today spreads by planar distance from a city-centroid point, so a road within 1500 m can cross the fade from distance alone. Terrain would keep flood chance on low streets, underpasses, and the Ga'aton or Ashkelon wadi corridor.

**Street drainage and ponding.** The State Comptroller found that Nahariya had no drainage master plan. Storm sewers, street culverts, and known ponding spots would show which blocks fill when the channel or the urban drain overflows. Combined with terrain, that network is the street-level flood path the current distance fan is standing in for.

**Channel occupancy and hiking trails.** The catalog uses Nahal Tzafit (2018) as the river-hiker example: rain near Arad produced a flash flood in a distant Dead Sea canyon. That case is recorded and is not on the Nahariya replay graph. Hiking-trail sections and channel occupancy would let a flash-flood ripple rank people in the channel.

**Street-level after-action lists.** News and the State Comptroller named some streets, schools, and services. They did not list every OSM segment or campus. A municipal impact list would tighten both hits and the extras that currently sit outside the scorecard.

**Nursing-home source completeness.** The MOLSA collector is in the pipeline. Both city caches are empty arrays, so senior homes currently come from elderly-housing GIS.

**Power inventory in Nahariya.** The Nahariya graph has 2 power towers, 3 line sections, and 1 substation. The 9 January senior-home power loss is therefore weakly grounded compared with Ashkelon’s denser OSM power extract.

## 5. Nahariya case, 8–9 January 2020

Case id: `nahariya_2020_01_08`  
Place: Nahariya, Western Galilee  
Replay graph: combined `nahariya_ashkelon`  
Settings: seed first drop only, `fade_threshold` 0.15

### What happened

Record rain fell over the Western Galilee: more than 400 mm in two weeks, then a violent cloudburst on 8 January. The narrowed Ga'aton channel overflowed through Nahariya. Downtown streets became impassable. The city was closed from north to south of the Ga'aton; only rescue teams could cross. Israel Railways stopped Haifa–Akko–Nahariya service because of flooded tracks. A kindergarten on Sprinzak flooded and 15 children were rescued. About 100 elementary students at Ussishkin were trapped for hours because parents could not reach the school. Hospital access risk rose even though Galilee Medical Center sits outside the Ga'aton channel. Ambulance access depended on military trucks and local tractors. Rescue of people trapped in floodwater was delayed; one rescuer drowned. On 9 January a senior residence lost power and flooded, and more than 50 dependent elderly residents were evacuated.

The State Comptroller later found that Nahariya had no drainage master plan, no comprehensive flood procedure, and an unprepared operating center. Municipal hotline 106 did not operate for several hours.

### Replay setup

First drop:

- Node: `extreme_rain_western_galilee`
- Time: `2020-01-08T08:00:00+02:00`
- Source: IMS / news
- Severity: 0.95
- Description: extreme rain over the Western Galilee; more than 400 mm in two weeks, with a violent cloudburst on 8 January

The case file lists 18 `happened` nodes, including the seed. Scoring excludes the seed, so the documented impact set is **17** nodes.

Calm nodes, both held:

- `galilee_medical_center_flooded`: the hospital is about 3 km from the city center on higher ground; the building was not reported flooded
- `galilee_medical_center_power_loss`: no report that the hospital lost power

### Scorecard

| Measure | Result |
| --- | --- |
| Documented impacts recovered | **14 / 17 (82%)** |
| Misses | **3** |
| Calm held | **2 / 2** |
| False alarms on calm nodes | **0** |
| Alerts emitted | **270** |
| Median rank of hits | **26** |
| Hits inside the first 25 alerts | **7** |

Hits, with alert rank:

| Rank | Node | Name |
| ---: | --- | --- |
| 3 | `galilee_medical_center_access` | Galilee Medical Center access |
| 4 | `nahariya_urban_flood` | Nahariya urban flood |
| 11 | `gaaton_flood` | Ga'aton River flood |
| 12 | `nahariya_north_south_split` | Nahariya north-south split |
| 13 | `senior_home_evacuation` | Senior home evacuation |
| 15 | `ambulance_access_nahariya` | Ambulance access in Nahariya |
| 22 | `power_senior_home` | Senior home power |
| 30 | `delayed_care_nahariya` | Delayed care in Nahariya |
| 33 | `nahariya_kindergarten` | גן חוחית (Sprinzak kindergarten overlay) |
| 99 | `road_116805919` | HaAtzmaut |
| 115 | `road_26755670` | HaGaaton Avenue |
| 122 | `road_35549655` | Sderot HaNasi Ben Zvi |
| 174 | `nahariya_rail` | Nahariya railway station |
| 178 | `road_54358399` | Sprinzak |

Misses:

| Node | Name | Why it matters |
| --- | --- | --- |
| `nahariya_elementary_school` | Ussishkin School | About 100–117 students were trapped for hours. This is a life-critical miss. |
| `road_26755876` | Weizmann | Documented flooded street; the case links Ussishkin’s cutoff to this road. |
| `road_28090254` | Herzl | Documented flooded street in the happened list. |

The case timeline records Ussishkin as reached from `road_26755876`. Both the school and that street stayed below the fade threshold, so the school miss and the Weizmann miss travel together.

### How to read the ranking

Several life-critical hits land early: hospital access at rank 3, urban flood at 4, Ga'aton flood at 11, the north-south split at 12, and senior-home evacuation at 13. Other true hits rank late: the railway station at 174 and Sprinzak street at 178. Seven of the 14 hits sit inside the first 25 alerts. The median hit rank is 26.

The top of the list is broader than the news scorecard. Rank 1 and rank 2 are unlabeled schools (`רמז -נהריה`, `אורט מגשימים`). Ranks 5–9 are local rivers, including the inventory Ga'aton node `river_199511` and nearby streams. Rank 10 is the senior-home building `nahariya_senior_home`. Expected-lives ranking plus theory spread puts high-occupancy facilities and named rivers above some labeled roads and the rail station.

Predicted-but-unrecorded nodes are extras, not false alarms. Many are:

- other OSM segments of labeled streets
- inventory twins of the Ga'aton flood, including `river_199511` and Ga'aton gauges
- Water Authority flows on Beit HaEmek, Kziv, and Shaal
- schools and low-lives road segments the papers never named
- theory fans: Kirpich rain-to-river couplings, and floodplain or frontage spread onto roads and schools

The compare page states this directly: papers named the Sprinzak kindergarten and Ussishkin, and said many streets were blocked, without listing every campus or OSM id.

### Where more data would improve the Nahariya prediction

**Official street closures and a fuller municipal impact list.** Weizmann, Herzl, and Ussishkin are the three misses. OSM frontage and floodplain distance did not carry enough chance onto those nodes. Recorded closures and a municipal list of blocked streets and cut-off schools would let those couplings follow observed blockage.

**Live or historical IMS rain and Ga'aton discharge.** The replay starts from one overlay rain node. Station `110390` is on the graph as a standing rain station. Historical IMS rain and Water Authority Ga'aton discharge would replace a single severity-0.95 drop with measured forcing, and would give Kirpich lag a real hydrograph.

**Stronger power inventory.** Senior-home power loss on 9 January is a hit, but Nahariya’s OSM power extract is thin: 2 towers, 3 line sections, 1 substation. IEC outage records and a denser feeder map would ground `power_senior_home` in the actual supply path.

**Channel geometry closer to the built Ga'aton.** Times of Israel reported that the river had been diverted and narrowed for mall construction. The graph uses Water Authority named streams and OSM river sections. Survey of Israel river geometry, plus the narrowed concrete channel, would put floodplain distance on the channel that actually overflowed.

**Topographic elevation and street drainage.** Urban flood currently fans from the Nahariya centroid onto nearby roads by planar distance. A digital terrain model would give each street and campus a height above the Ga'aton and the local drains. Storm-sewer geometry, culverts, and known ponding spots would then decide which blocks fill. That is the data needed to keep unlabeled downtown segments from lighting up together.

**Named school catchments and rescue logs.** Ussishkin is on the graph with 110 lives. The miss is a coupling and ranking problem as much as an inventory problem. Rescue logs, catchment streets, and parent-access routes would connect a trapped-school outcome to the roads that closed, instead of inferring that risk only from nearby flooded frontage.

## 6. Pitch-ready takeaways

- Adva spreads a confirmed drop on a sourced city graph and ranks alerts by expected lives, then expected money.
- The demo graph joins Nahariya and Ashkelon: 3798 nodes and 21199 edges, built from official tables plus OSM geometry, with theory setting chance, lag, and severity.
- Historical cases score the prediction. They do not write the arrows.
- On the Nahariya 8–9 January 2020 case, seeding only the rain drop recovered **14 of 17** documented impacts (**82%**), held both hospital calm nodes, and raised **0** calm false alarms.
- The three misses are Ussishkin School, Weizmann Street, and Herzl Street. Ussishkin is the life-critical gap.
- Ranking already lifts hospital access, urban flood, Ga'aton flood, the city split, and senior-home evacuation into the first 15 alerts. Rail and some labeled roads rank much later, and unlabeled schools and rivers occupy the top of the list.
- The highest-value missing data for this case are official street closures, a fuller municipal impact list, historical IMS rain and Ga'aton discharge, a denser Nahariya power map, channel geometry for the narrowed Ga'aton, a digital terrain model, and street drainage with known ponding spots.
