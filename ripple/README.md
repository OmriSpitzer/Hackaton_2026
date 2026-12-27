# Adva ripple engine

This folder is the cascade graph, historical catalog, and Nahariya replay for Adva (אדוה). A confirmed drop spreads along static ripple chances until the path fades. Alerts are ranked by crest (`path chance × node value`).

- Teammate API: [PUBLIC_API.md](PUBLIC_API.md)

```bash
pip install -r ripple/requirements.txt
python -m unittest ripple.tests.test_adva -v
python ripple/server.py
```

Then open http://127.0.0.1:8765/ for the Nahariya 8 January 2020 replay.
