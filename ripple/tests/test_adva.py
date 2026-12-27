"""Tests for graph edits, ripple spread, and Nahariya replay."""

from __future__ import annotations

import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

from ripple.api import load_adva
from ripple.api_types import Drop, Edge, Node

ROOT = Path(__file__).resolve().parents[2]
GRAPH = ROOT / "ripple" / "data" / "graph" / "nahariya_2020.json"
EXAMPLES = ROOT / "ripple" / "data" / "examples"
SOURCES = ROOT / "ripple" / "data" / "sources.json"


def make_adva():
    return load_adva(str(GRAPH), str(EXAMPLES), str(SOURCES))


class AdvaTests(unittest.TestCase):
    def test_load_and_edit_roundtrip(self):
        adva = make_adva()
        adva.add_node(
            Node(
                node_id="test_pump",
                node_type="asset",
                name="Test pump",
                value=20,
                geo_scope="nahariya",
            )
        )
        adva.add_edge(
            Edge(
                source="gaaton_flood",
                target="test_pump",
                relation="causes",
                chance=0.4,
            )
        )
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "graph.json"
            adva.save(str(path))
            reloaded = load_adva(str(path), str(EXAMPLES), str(SOURCES))
            self.assertEqual(reloaded.get_node("test_pump").value, 20)
            relations = {(e.source, e.target, e.relation) for e in reloaded.outgoing_edges("gaaton_flood")}
            self.assertIn(("gaaton_flood", "test_pump", "causes"), relations)
        adva.remove_node("test_pump")
        self.assertFalse(any(n.node_id == "test_pump" for n in adva.list_nodes()))

    def test_ripple_from_nahariya_rain(self):
        adva = make_adva()
        alerts = adva.drop(
            Drop(
                node_id="extreme_rain_western_galilee",
                timestamp=datetime(2020, 1, 8, 8, 0, tzinfo=timezone.utc),
                source="test",
            )
        )
        by_id = {alert.node_id: alert for alert in alerts}
        for node_id in [
            "gaaton_flood",
            "nahariya_city_roads",
            "nahariya_north_south_split",
            "nahariya_rail",
            "nahariya_kindergarten",
            "nahariya_elementary_school",
            "ambulance_access_nahariya",
            "senior_home_evacuation",
            "delayed_care_nahariya",
            "galilee_medical_center_access",
            "kishon_flood",
        ]:
            self.assertIn(node_id, by_id, node_id)
        self.assertNotIn("galilee_medical_center_flooded", by_id)
        self.assertNotIn("galilee_medical_center_power_loss", by_id)
        self.assertNotIn("national_desalination", by_id)
        self.assertEqual(by_id["kishon_flood"].relation, "common_cause")
        self.assertGreater(by_id["delayed_care_nahariya"].crest, by_id["local_street_flooding"].crest)
        self.assertGreater(
            by_id["galilee_medical_center_access"].crest,
            by_id["local_street_flooding"].crest,
        )

    def test_correlation_label_from_gaaton_drop(self):
        adva = make_adva()
        alerts = adva.drop(
            Drop(
                node_id="gaaton_flood",
                timestamp=datetime(2020, 1, 8, 10, 0, tzinfo=timezone.utc),
                source="test",
            )
        )
        kishon = next(alert for alert in alerts if alert.node_id == "kishon_flood")
        self.assertEqual(kishon.relation, "correlates")

    def test_mark_calm_stops_branch(self):
        adva = make_adva()
        adva.mark_calm("nahariya_city_roads", datetime(2020, 1, 8, 18, 0, tzinfo=timezone.utc))
        alerts = adva.drop(
            Drop(
                node_id="extreme_rain_western_galilee",
                timestamp=datetime(2020, 1, 8, 8, 0, tzinfo=timezone.utc),
                source="test",
            )
        )
        ids = {alert.node_id for alert in alerts}
        self.assertNotIn("nahariya_city_roads", ids)
        self.assertNotIn("ambulance_access_nahariya", ids)

    def test_replay_nahariya(self):
        adva = make_adva()
        result = adva.replay_case("nahariya_2020_01_08")
        self.assertIn("gaaton_flood", result.hit_node_ids)
        self.assertIn("senior_home_evacuation", result.hit_node_ids)
        self.assertIn("delayed_care_nahariya", result.hit_node_ids)
        self.assertEqual(result.false_alarm_node_ids, ())
        self.assertIn("galilee_medical_center_flooded", result.calm_node_ids)
        self.assertIn("national_desalination", result.calm_node_ids)


if __name__ == "__main__":
    unittest.main()
