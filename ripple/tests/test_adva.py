"""Tests for graph edits, sourced arrows, collectors, and held-out Nahariya replay."""

from __future__ import annotations

import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

from ripple.api import load_adva
from ripple.api_types import Drop, Edge, Location, Node
from ripple.inventory.arrows.geometry import address_matches_road
from ripple.inventory.arrows.osm_topology import collect_osm_topology
from ripple.inventory.arrows.power import collect_power_topology
from ripple.inventory.arrows.templates import collect_consequence_templates
from ripple.inventory.context import ASHKELON, NAHARIYA, AreaContext
from ripple.inventory.coverage import build_coverage
from ripple.inventory.draft import NodeDraft
from ripple.inventory.sources.ims_stations import collect_ims_stations, fetch_ims_stations
from ripple.inventory.sources.molsa_nursing_homes import collect_molsa_nursing_homes
from ripple.inventory.sources.mosdot_edu import collect_mosdot_edu
from ripple.inventory.sources.mot_rail_stations import collect_mot_rail_stations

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
                lives=2,
                money_nis=150000,
                geo_scope="nahariya",
                value_basis="estimate",
                data_type="pumping_station",
                location=Location(lat=33.0076, lon=35.0967, geometry="point"),
                source_ids=("osm_hot",),
            )
        )
        adva.add_edge(
            Edge(
                source="gaaton_flood",
                target="test_pump",
                relation="causes",
                chance=0.4,
                severity_lives=0.5,
                severity_money=0.8,
                source_ids=("osm_topology",),
                method="manual",
            )
        )
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "graph.json"
            adva.save(str(path))
            reloaded = load_adva(str(path), str(EXAMPLES), str(SOURCES))
            pump = reloaded.get_node("test_pump")
            self.assertEqual(pump.lives, 2)
            self.assertEqual(pump.money_nis, 150000)
            self.assertEqual(pump.data_type, "pumping_station")
            self.assertEqual(pump.location.lat, 33.0076)
            self.assertEqual(pump.location.lon, 35.0967)
            self.assertEqual(pump.source_ids, ("osm_hot",))
            edge = next(
                item
                for item in reloaded.outgoing_edges("gaaton_flood")
                if item.target == "test_pump"
            )
            self.assertEqual(edge.severity_lives, 0.5)
            self.assertEqual(edge.severity_money, 0.8)
            self.assertEqual(edge.source_ids, ("osm_topology",))
            self.assertEqual(edge.method, "manual")
            relations = {(e.source, e.target, e.relation) for e in reloaded.outgoing_edges("gaaton_flood")}
            self.assertIn(("gaaton_flood", "test_pump", "causes"), relations)
        adva.remove_node("test_pump")
        self.assertFalse(any(n.node_id == "test_pump" for n in adva.list_nodes()))

    def test_arrows_are_sourced_and_held_out(self):
        adva = make_adva()
        edges = adva.graph.list_edges()
        self.assertGreater(len(edges), 100)
        for edge in edges:
            self.assertTrue(edge.source_ids, f"{edge.source}->{edge.target}")
            self.assertTrue(edge.method, f"{edge.source}->{edge.target}")
            self.assertNotIn("historical_cases", edge.source_ids)
            self.assertNotIn("nahariya_2020_01_08", edge.evidence_ids)

    def test_ripple_from_nahariya_rain(self):
        adva = make_adva()
        alerts = adva.drop(
            Drop(
                node_id="extreme_rain_western_galilee",
                timestamp=datetime(2020, 1, 8, 8, 0, tzinfo=timezone.utc),
                source="test",
            )
        )
        self.assertGreater(len(alerts), 0)
        ids = {alert.node_id for alert in alerts}
        self.assertIn("gaaton_flood", ids)
        ranked = [alert.expected_lives for alert in alerts]
        self.assertEqual(ranked, sorted(ranked, reverse=True))

    def test_mark_calm_stops_branch(self):
        adva = make_adva()
        outgoing = [
            edge
            for edge in adva.outgoing_edges("ambulance_access_nahariya")
            if edge.relation == "causes"
        ]
        self.assertTrue(outgoing)
        target = outgoing[0].target
        adva.mark_calm("ambulance_access_nahariya", datetime(2020, 1, 8, 18, 0, tzinfo=timezone.utc))
        alerts = adva.drop(
            Drop(
                node_id="extreme_rain_western_galilee",
                timestamp=datetime(2020, 1, 8, 8, 0, tzinfo=timezone.utc),
                source="test",
            )
        )
        ids = {alert.node_id for alert in alerts}
        self.assertNotIn("ambulance_access_nahariya", ids)
        self.assertNotIn(target, ids)

    def test_replay_nahariya_is_a_scorecard(self):
        adva = make_adva()
        result = adva.replay_case("nahariya_2020_01_08")
        self.assertEqual(result.case_id, "nahariya_2020_01_08")
        self.assertTrue(result.steps)
        self.assertIsInstance(result.hit_node_ids, tuple)
        self.assertIsInstance(result.missed_node_ids, tuple)
        self.assertIsInstance(result.false_alarm_node_ids, tuple)
        self.assertIsInstance(result.calm_node_ids, tuple)
        scored = set(result.hit_node_ids) | set(result.missed_node_ids)
        self.assertTrue(scored)

    def test_couplings_exist_without_historical_values(self):
        adva = make_adva()
        facilities = [
            node
            for node in adva.list_nodes()
            if node.data_type in {"school", "senior_home", "hospital", "rail_station", "clinic"}
        ]
        self.assertTrue(facilities)
        for facility in facilities:
            incoming = [
                edge
                for edge in adva.incoming_edges(facility.node_id)
                if edge.relation == "causes" and edge.method in {"depth_damage", "facility_frontage"}
            ]
            self.assertTrue(incoming, facility.node_id)
        access_in = adva.incoming_edges("galilee_medical_center_access")
        methods = {edge.method for edge in access_in}
        self.assertTrue(methods & {"hospital_approach", "hospital_isolation", "hospital_frontage"})
        self.assertTrue(any(edge.method == "hospital_approach" for edge in access_in))
        self.assertTrue(any(edge.method == "hospital_isolation" for edge in access_in))
        power_nodes = [
            node
            for node in adva.list_nodes()
            if node.data_type in {"power_line_section", "power_tower", "substation"}
        ]
        self.assertTrue(power_nodes)
        for node in power_nodes:
            incident = [
                edge
                for edge in list(adva.incoming_edges(node.node_id)) + list(adva.outgoing_edges(node.node_id))
                if edge.relation != "located_in"
            ]
            self.assertTrue(incident, node.node_id)
        self.assertTrue(adva.incoming_edges("power_senior_home"))
        for edge in adva.graph.list_edges():
            self.assertNotIn("historical_cases", edge.source_ids)

    def test_catalogs_and_nahariya_locations(self):
        adva = make_adva()
        type_ids = {item["id"] for item in adva.data_types["types"]}
        location_ids = {item["id"] for item in adva.location_types["types"]}
        inventory_ids = {item["id"] for item in adva.sources["inventory"]}
        for required in [
            "river",
            "river_section",
            "hiking_trail_section",
            "channel_occupancy",
            "power_tower",
            "power_line_section",
            "bridge",
            "road_section",
        ]:
            self.assertIn(required, type_ids)
        for required in ["wgs84", "itm", "address", "geometry", "cbs_locality_code", "maagal_id"]:
            self.assertIn(required, location_ids)
        self.assertIn("mapi_rivers", inventory_ids)
        self.assertIn("osm_power", inventory_ids)
        self.assertIn("mosdot_edu", inventory_ids)
        self.assertIn("osm_topology", inventory_ids)
        self.assertIn("floodplain_distance", inventory_ids)
        self.assertIn("kirpich_tc", inventory_ids)
        self.assertIn("depth_damage", inventory_ids)
        tzafit = adva.data_types["worked_examples"][0]
        self.assertEqual(tzafit["case_id"], "nahal_tzafit_2018_04_26")
        nodes = adva.list_nodes()
        self.assertGreaterEqual(len(nodes), 900)
        self.assertLessEqual(len(nodes), 1200)
        road_names = {}
        for node in nodes:
            self.assertIsNotNone(node.location, node.node_id)
            self.assertIsNotNone(node.location.lat, node.node_id)
            self.assertIsNotNone(node.location.lon, node.node_id)
            self.assertTrue(node.data_type, node.node_id)
            self.assertTrue(node.source_ids, node.node_id)
            if node.data_type == "road_section":
                road_names.setdefault(node.name, 0)
                road_names[node.name] += 1
        self.assertGreater(max(road_names.values()), 1)
        self.assertNotIn("nahariya_city_roads", {node.node_id for node in nodes})
        gaaton = adva.get_node("gaaton_flood")
        self.assertEqual(gaaton.location.geometry, "line")
        hospital = adva.get_node("galilee_medical_center")
        self.assertEqual(hospital.data_type, "hospital")
        self.assertTrue(hospital.location.address)
        school = adva.get_node("nahariya_elementary_school")
        self.assertEqual(school.data_type, "school")
        self.assertTrue(school.location.address)
        river_sections = [node for node in nodes if node.data_type == "river_section"]
        self.assertGreaterEqual(len(river_sections), 3)
        for section in river_sections:
            self.assertEqual(section.location.geometry, "line")

    def test_collector_accepts_other_context(self):
        context = AreaContext(
            name="Tel Aviv",
            cbs_locality_code=5000,
            bbox=(32.0, 34.7, 32.2, 34.9),
        )
        records = [
            {
                "SEMEL_MOSAD": 1,
                "SHEM_MOSAD": "Tel Aviv school",
                "SEMEL_ISHUV_PNIM": 5000,
                "TEUR_STATUS": "פעיל",
                "TEUR_TAT_SUG_MISGERET": "בית ספר",
                "X": 180000,
                "Y": 665000,
            },
            {
                "SEMEL_MOSAD": 211466,
                "SHEM_MOSAD": "אוסישקין-נהריה",
                "SEMEL_ISHUV_PNIM": 9100,
                "TEUR_STATUS": "פעיל",
                "TEUR_TAT_SUG_MISGERET": "בית ספר",
                "X": 210021,
                "Y": 767363,
            },
        ]
        drafts = collect_mosdot_edu(context, records=records)
        self.assertEqual(len(drafts), 1)
        self.assertEqual(drafts[0].source_feature_id, "1")
        self.assertEqual(drafts[0].cbs_locality_code, 5000)

        nodes = [
            NodeDraft(
                node_id="river_section_1",
                node_type="asset",
                name="Hayarkon",
                data_type="river_section",
                source_ids=("osm_hot",),
                lat=32.1,
                lon=34.8,
                geometry="line",
                source_feature_id="way/1",
            ),
            NodeDraft(
                node_id="road_2",
                node_type="asset",
                name="Example (primary)",
                data_type="road_section",
                source_ids=("osm_hot",),
                lat=32.1001,
                lon=34.8001,
                geometry="line",
                source_feature_id="way/2",
            ),
        ]
        payload = {
            "elements": [
                {
                    "type": "way",
                    "id": 1,
                    "geometry": [{"lat": 32.1, "lon": 34.8}, {"lat": 32.101, "lon": 34.801}],
                    "tags": {"waterway": "river"},
                },
                {
                    "type": "way",
                    "id": 2,
                    "geometry": [{"lat": 32.1005, "lon": 34.8004}, {"lat": 32.1006, "lon": 34.8005}],
                    "tags": {"highway": "primary", "name": "Example"},
                },
            ]
        }
        arrows = collect_osm_topology(context, nodes, payload)
        self.assertTrue(any(edge.source == "river_section_1" and edge.target == "road_2" for edge in arrows))

        school = NodeDraft(
            node_id="school_9",
            node_type="asset",
            name="Campus school",
            data_type="school",
            source_ids=("mosdot_edu",),
            lat=32.1014,
            lon=34.8004,
            address="Example 12, Tel Aviv",
        )
        frontage = collect_osm_topology(context, nodes + [school], payload)
        self.assertTrue(
            any(edge.source == "road_2" and edge.target == "school_9" for edge in frontage)
        )
        self.assertTrue(
            address_matches_road(
                "שדרות הנשיא בן צבי, Nahariya",
                NodeDraft(
                    node_id="road_3",
                    node_type="asset",
                    name="Sderot HaNasi Ben Zvi (secondary)",
                    data_type="road_section",
                    source_ids=("osm_hot",),
                    source_feature_id="way/3",
                ),
                {"way/3": {"name": "שדרות הנשיא בן צבי", "name:en": "Sderot HaNasi Ben Zvi"}},
            )
        )

        power_nodes = [
            NodeDraft(
                node_id="power_line_1",
                node_type="asset",
                name="Line 1",
                data_type="power_line_section",
                source_ids=("osm_power",),
                lat=32.1,
                lon=34.8,
                geometry="line",
                source_feature_id="way/11",
            ),
            NodeDraft(
                node_id="power_tower_1",
                node_type="asset",
                name="Tower 1",
                data_type="power_tower",
                source_ids=("osm_power",),
                lat=32.1,
                lon=34.8,
                source_feature_id="node/12",
            ),
            NodeDraft(
                node_id="power_feed_1",
                node_type="service",
                name="Feed 1",
                data_type="power_feed",
                source_ids=("iec",),
                lat=32.1002,
                lon=34.8002,
            ),
        ]
        power_payload = {
            "elements": [
                {
                    "type": "way",
                    "id": 11,
                    "geometry": [{"lat": 32.1, "lon": 34.8}, {"lat": 32.101, "lon": 34.801}],
                    "tags": {"power": "line"},
                },
                {"type": "node", "id": 12, "lat": 32.1, "lon": 34.8, "tags": {"power": "tower"}},
            ]
        }
        power_arrows = collect_power_topology(context, power_nodes, power_payload)
        self.assertTrue(
            any(edge.source == "power_line_1" and edge.target == "power_tower_1" for edge in power_arrows)
        )
        self.assertTrue(any(edge.target == "power_feed_1" for edge in power_arrows))

        hospital_nodes = nodes + [
            NodeDraft(
                node_id="hospital_1",
                node_type="asset",
                name="Example hospital",
                data_type="hospital",
                source_ids=("osm_hot",),
                lat=32.1005,
                lon=34.8004,
                address="Example, Tel Aviv",
            ),
            NodeDraft(
                node_id="hospital_access_1",
                node_type="service",
                name="Hospital access",
                data_type="service",
                source_ids=("osm_hot",),
                lat=32.1005,
                lon=34.8004,
            ),
            NodeDraft(
                node_id="split_1",
                node_type="outcome",
                name="City split",
                data_type="outcome",
                source_ids=("osm_hot",),
                lat=32.1,
                lon=34.8,
            ),
        ]
        templates = collect_consequence_templates(context, hospital_nodes, payload)
        self.assertTrue(
            any(
                edge.target == "hospital_access_1" and edge.method in {"hospital_approach", "hospital_frontage"}
                for edge in templates
            )
        )
        self.assertTrue(
            any(edge.source == "split_1" and edge.target == "hospital_access_1" for edge in templates)
        )

    def test_coverage_matrix_lists_collected_and_missing_types(self):
        adva = make_adva()
        payload = build_coverage(adva.list_nodes(), adva.graph.list_edges(), graph_id=adva.graph.graph_id)
        nodes = {row["id"]: row for row in payload["nodes"]}
        edges = {row["id"]: row for row in payload["edges"]}
        self.assertIn("school", nodes)
        self.assertIn("road_section", nodes)
        self.assertIn("bridge", nodes)
        self.assertGreater(nodes["school"]["count"], 0)
        self.assertEqual(nodes["bridge"]["count"], 0)
        self.assertEqual(nodes["bridge"]["existence"]["kind"], "missing")
        self.assertIn("kirpich_tc", edges)
        self.assertGreater(edges["kirpich_tc"]["count"], 0)
        for row in payload["nodes"] + payload["edges"]:
            self.assertTrue(row["existence"]["kind"])
            self.assertTrue(row["enrichment"]["kind"])
            for cell in (row["existence"], row["enrichment"]):
                for item in cell["items"]:
                    self.assertTrue(item["kind"])
                    self.assertTrue(item["function"])
        self.assertGreater(nodes["river"]["count"], 1)
        for row in payload["nodes"]:
            self.assertIn("available", row)
            self.assertIn("country", row)
        self.assertGreaterEqual(nodes["school"]["available"], nodes["school"]["count"])
        if nodes["school"]["country"] is not None:
            self.assertGreater(nodes["school"]["country"], nodes["school"]["available"])
        self.assertGreaterEqual(nodes["hydrometric_station"]["country"], nodes["hydrometric_station"]["available"])
        self.assertIsNone(nodes["road_section"]["country"])
        self.assertNotIn("available", edges["kirpich_tc"])
        for type_id in (
            "river_section",
            "hydrometric_station",
            "road_section",
            "rail_section",
            "power_line_section",
            "substation",
            "hazard",
            "service",
            "outcome",
        ):
            self.assertGreater(nodes[type_id]["count"], 0, type_id)
            self.assertTrue(nodes[type_id]["enrichment"]["items"], type_id)

    def test_area_rivers_keep_their_own_sections(self):
        adva = make_adva()
        rivers = [node for node in adva.list_nodes() if node.data_type == "river"]
        self.assertGreater(len(rivers), 1)
        river_ids = {node.node_id for node in rivers}
        self.assertIn("river_199511", river_ids)
        gula_sections = [
            node.node_id
            for node in adva.list_nodes(node_type="asset")
            if node.data_type == "river_section" and "gula" in node.name.lower()
        ]
        shaal_sections = [
            node.node_id
            for node in adva.list_nodes(node_type="asset")
            if node.data_type == "river_section" and "shaal" in node.name.lower()
        ]
        self.assertTrue(gula_sections)
        self.assertTrue(shaal_sections)
        for section_id in gula_sections + shaal_sections:
            parents = {
                edge.target
                for edge in adva.outgoing_edges(section_id)
                if edge.method == "river_section_membership"
            } | {
                edge.source
                for edge in adva.incoming_edges(section_id)
                if edge.method == "river_section_membership"
            }
            self.assertTrue(parents)
            self.assertNotIn("river_199511", parents, section_id)
        gaaton_parents = [
            edge
            for edge in adva.incoming_edges("gaaton_flood")
            if edge.method == "river_hazard"
        ]
        self.assertTrue(gaaton_parents)
        self.assertTrue(all(edge.source == "river_199511" for edge in gaaton_parents))

    def test_ims_fallback_is_city_specific(self):
        nahariya = fetch_ims_stations(NAHARIYA)
        ashkelon = fetch_ims_stations(ASHKELON)
        self.assertEqual(nahariya[0]["stn_num"], "110390")
        self.assertEqual(ashkelon[0]["stn_num"], "141625")
        self.assertEqual([draft.node_id for draft in collect_ims_stations(ASHKELON, nahariya)], [])
        ashkelon_drafts = collect_ims_stations(ASHKELON, ashkelon)
        self.assertEqual(len(ashkelon_drafts), 1)
        self.assertEqual(ashkelon_drafts[0].source_feature_id, "141625")
        self.assertIn("ims_stations", ashkelon_drafts[0].source_ids)

    def test_mot_rail_matches_hebrew_locality_names(self):
        records = [
            {"ASSET_NO": 1600, "ASSET_NAME": "נהריה"},
            {"ASSET_NO": 5900, "ASSET_NAME": "אשקלון"},
            {"ASSET_NO": 3300, "ASSET_NAME": "נתניה"},
        ]
        nahariya = collect_mot_rail_stations(NAHARIYA, records)
        ashkelon = collect_mot_rail_stations(ASHKELON, records)
        self.assertEqual([draft.source_feature_id for draft in nahariya], ["1600"])
        self.assertEqual([draft.source_feature_id for draft in ashkelon], ["5900"])

    def test_molsa_city_match_stays_inside_the_current_city(self):
        records = [
            {"HomeName": "Nahariya home", "city": "נהריה"},
            {"HomeName": "Ashkelon home", "city": "אשקלון"},
        ]
        nahariya = collect_molsa_nursing_homes(NAHARIYA, records)
        ashkelon = collect_molsa_nursing_homes(ASHKELON, records)
        self.assertEqual([draft.name for draft in nahariya], ["Nahariya home"])
        self.assertEqual([draft.name for draft in ashkelon], ["Ashkelon home"])

    def test_combined_coverage_uses_both_city_extracts(self):
        graph = ROOT / "ripple" / "data" / "graph" / "nahariya_ashkelon.json"
        adva = load_adva(str(graph), str(EXAMPLES), str(SOURCES))
        payload = build_coverage(adva.list_nodes(), adva.graph.list_edges(), graph_id=adva.graph.graph_id)
        nodes = {row["id"]: row for row in payload["nodes"]}
        self.assertEqual(payload["scope"], "Nahariya and Ashkelon")
        self.assertGreaterEqual(nodes["school"]["available"], nodes["school"]["count"])
        self.assertGreater(nodes["school"]["available"], 184)


if __name__ == "__main__":
    unittest.main()
