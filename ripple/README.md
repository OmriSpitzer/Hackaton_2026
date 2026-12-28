# Adva ripple engine

This folder is the cascade graph, historical catalog, and Nahariya replay for Adva (אדוה). A confirmed drop spreads along static ripple chances until the path fades. Alerts are ranked by expected lives, then expected money.

- Teammate API: [PUBLIC_API.md](PUBLIC_API.md)
- Data types: [data/catalog/data_types.json](data/catalog/data_types.json)
- Location types: [data/catalog/location_types.json](data/catalog/location_types.json)
- Sources: [data/sources.json](data/sources.json)

The catalogs record standing inventory types, including rivers, hiking trails, channel occupancy, power towers, and other infrastructure. The Nahariya graph is a standing city inventory of about 1000 nodes, collected by reusable per-source functions, plus the January 2020 event overlay. The same collectors populate Ashkelon and overlay the November 2015 Barzilai Hospital flood. The demo loads the combined Nahariya–Ashkelon graph so both historical cases can be replayed. Every node carries a data type, WGS84 coordinates, and source ids. Arrows are collected the same way: topology from sources, then chance, lag, and severity from published theory. Facility frontage uses the nearest road lines and any street named in the facility address. Hospital access follows campus frontage, the address-named approach road, and locality isolation. Power arrows follow OSM line, tower, and substation geometry, then local feed exposure. Historical cases stay the replay oracle and do not set arrow values. Nahal Tzafit is recorded in the catalogs as the river-hiker example.

Rebuild the Nahariya inventory graph with `python -m ripple.inventory.build`. Rebuild Ashkelon and the combined demo graph with `python -c "from ripple.inventory.build import build_ashkelon_graph, build_combined_graph; build_ashkelon_graph(); build_combined_graph()"`.

```bash
pip install -r ripple/requirements.txt
python -m unittest ripple.tests.test_adva -v
python ripple/server.py
```

Then open http://127.0.0.1:8765/ for the Nahariya 8 January 2020 replay, http://127.0.0.1:8765/compare to score a historical case against the prediction, http://127.0.0.1:8765/graph to inspect the Nahariya and Ashkelon inventories, or http://127.0.0.1:8765/catalog to see which sources and functions produced each node type and edge method.
