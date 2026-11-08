"""Regression tests for process stalls in the SatMaps graph picker."""

from __future__ import annotations

import importlib.util
import copy
import re
import tempfile
import unittest
from pathlib import Path


REPO = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("satmaps_spec_loop", REPO / "design" / "spec_loop.py")
assert SPEC and SPEC.loader
spec_loop = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(spec_loop)


def stalled_graph(stalls: int = 1) -> dict:
    return {
        "_meta": {
            "round": 7,
            "max_rounds": 120,
            "heartbeat": {"last_pick": "S-14e", "last_pick_attempts": 3},
        },
        "nodes": [{
            "id": "S-14e",
            "title": "fixture node",
            "status": "RUNNING",
            "attempts": 3,
            "stalls": stalls,
            "deps": [],
            "note": "existing note",
        }],
    }


def add_next_node(graph: dict) -> None:
    graph["nodes"].append({
        "id": "S-15",
        "title": "next fixture node",
        "status": "TODO",
        "attempts": 0,
        "stalls": 0,
        "deps": [],
        "note": "",
    })


class StallGuardTests(unittest.TestCase):
    def test_repeated_process_stalls_never_become_external_blocked_or_exhausted(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            graph_path = Path(tmp) / "graph.json"
            graph = stalled_graph(stalls=1)

            for expected_stalls in (2, 3, 4):
                code, message = spec_loop.pick(graph, graph_path)
                self.assertEqual(code, 3, message)
                self.assertTrue(message.startswith("STALL\nPICK S-14e\n"))
                self.assertIn("Resume this node", message)
                self.assertNotIn("set BLOCKED", message)
                self.assertEqual(graph["nodes"][0]["status"], "RUNNING")
                self.assertEqual(graph["nodes"][0]["stalls"], expected_stalls)
                self.assertEqual(graph["nodes"][0]["note"], "existing note")
                self.assertEqual(graph["nodes"][0]["attempts"], 3)
                self.assertEqual(graph["_meta"]["round"], 7)

            persisted = spec_loop.load_graph(graph_path)
            self.assertEqual(persisted["nodes"][0]["status"], "RUNNING")
            self.assertEqual(persisted["nodes"][0]["stalls"], 4)

    def test_external_blocked_node_remains_skipped(self) -> None:
        graph = stalled_graph()
        graph["nodes"][0]["status"] = "BLOCKED"
        eligible, skipped, waiting = spec_loop.eligible_nodes(graph)
        self.assertEqual(eligible, [])
        self.assertEqual([row["node"] for row in skipped], ["S-14e"])
        self.assertEqual(waiting, [])

    def test_external_blocked_node_does_not_block_next_eligible_pick(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            graph_path = Path(tmp) / "graph.json"
            graph = stalled_graph()
            graph["nodes"][0]["status"] = "BLOCKED"
            add_next_node(graph)

            code, message = spec_loop.pick(graph, graph_path)

            self.assertEqual(code, 0, message)
            self.assertIn("PICK S-15", message)
            self.assertEqual(graph["nodes"][0]["status"], "BLOCKED")
            self.assertEqual(graph["nodes"][1]["status"], "RUNNING")
            self.assertEqual(graph["_meta"]["round"], 8)

    def test_recorded_progress_clears_stalls_and_allows_next_pick(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            graph_path = Path(tmp) / "graph.json"
            graph = stalled_graph(stalls=4)
            add_next_node(graph)

            self.assertEqual(spec_loop.record(graph, graph_path, "S-14e", ["evidence.md"], "checks ok", None), 0)
            self.assertEqual(graph["nodes"][0]["status"], "DONE")
            self.assertEqual(graph["nodes"][0]["stalls"], 0)
            code, message = spec_loop.pick(graph, graph_path)

            self.assertEqual(code, 0, message)
            self.assertIn("PICK S-15", message)
            self.assertEqual(graph["nodes"][1]["status"], "RUNNING")

    def test_priority_precedes_numeric_id_and_legacy_ties_use_id(self) -> None:
        graph = {
            "_meta": {"round": 1, "max_rounds": 120, "heartbeat": {}},
            "nodes": [
                {"id": "S-16", "status": "TODO", "deps": [], "pick_priority": 2000},
                {"id": "S-25", "status": "TODO", "deps": [], "pick_priority": 20},
                {"id": "S-35", "status": "TODO", "deps": [], "pick_priority": 10},
                {"id": "S-02", "status": "TODO", "deps": []},
                {"id": "S-03", "status": "TODO", "deps": [], "pick_priority": "bad"},
                {"id": "S-04", "status": "TODO", "deps": [], "pick_priority": -1},
                {"id": "S-05", "status": "TODO", "deps": [], "pick_priority": False},
            ],
        }
        eligible, skipped, waiting = spec_loop.eligible_nodes(graph)
        self.assertEqual(eligible, ["S-35", "S-25", "S-02", "S-03", "S-04", "S-05", "S-16"])
        self.assertEqual(skipped, [])
        self.assertEqual(waiting, [])

    def test_freshness_queue_waits_on_dependencies_and_external_block_does_not_stall(self) -> None:
        graph = {
            "_meta": {"round": 1, "max_rounds": 120, "heartbeat": {}},
            "nodes": [
                {"id": "S-35", "status": "BLOCKED", "deps": [], "pick_priority": 10,
                 "note": "external source publication pending"},
                {"id": "S-36", "status": "TODO", "deps": ["S-35"], "pick_priority": 40},
                {"id": "S-18", "status": "TODO", "deps": [], "pick_priority": 100},
            ],
        }
        eligible, skipped, waiting = spec_loop.eligible_nodes(graph)
        self.assertEqual(eligible, ["S-18"])
        self.assertEqual([row["node"] for row in skipped], ["S-35"])
        self.assertEqual(waiting, [{"node": "S-36", "needs": ["S-35=BLOCKED"]}])

    def test_live_graph_respects_current_priority_without_mutating_done_evidence(self) -> None:
        graph = spec_loop.load_graph()
        before_meta = copy.deepcopy(graph["_meta"])
        before_nodes = copy.deepcopy(graph["nodes"])
        before_done = {
            row["id"]: (row.get("status"), list(row.get("evidence", [])), row.get("note"))
            for row in graph["nodes"] if row.get("status") == "DONE"
        }
        eligible, _, _ = spec_loop.eligible_nodes(graph)
        state = spec_loop._nodes(graph)
        def independent_key(node_id: str) -> tuple[int, int]:
            value = state[node_id].get("pick_priority", 1000)
            priority = value if type(value) is int and value >= 0 else 1000
            return priority, int(re.match(r"^S-(\d+)", node_id).group(1))
        expected = sorted(eligible, key=lambda node_id: (
            independent_key(node_id)))
        self.assertEqual(eligible, expected)
        if "S-35" in eligible and "S-25" in eligible:
            self.assertLess(eligible.index("S-35"), eligible.index("S-25"))
        self.assertEqual(
            {row["id"]: (row.get("status"), list(row.get("evidence", [])), row.get("note"))
             for row in graph["nodes"] if row.get("status") == "DONE"},
            before_done,
        )
        self.assertEqual(graph["_meta"], before_meta)
        self.assertEqual(graph["nodes"], before_nodes)
        self.assertEqual(len(graph["nodes"]), graph["_meta"]["node_count_expected"])

    def test_freshness_reference_graph_scope_dependencies_and_dag(self) -> None:
        graph = spec_loop.load_graph()
        nodes = spec_loop._nodes(graph)
        node_ids = [row["id"] for row in graph["nodes"]]
        self.assertEqual(len(node_ids), len(set(node_ids)), "canonical graph IDs must be unique")
        self.assertEqual(len(node_ids), graph["_meta"]["node_count_expected"])
        required_closure = {"S-35", "S-36", "S-37", "S-38", "S-39",
                            "S-40", "S-41", "S-42", "S-43", "S-44",
                            "S-16", "S-17", "S-45"}
        for node_id in ("S-28", "S-29"):
            self.assertTrue(required_closure.issubset(set(nodes[node_id]["deps"])))

        # Source admission and research obligations do not depend on mutable
        # scheduling/status snapshots from an earlier owner decision.
        self.assertIn("S-35", nodes["S-36"]["deps"])
        self.assertNotIn("S-26", nodes["S-36"]["deps"])
        self.assertIn("S-35", nodes["S-30"]["deps"])
        rebuild = graph["_meta"]["feature_rebuild_20261010"]["order"]
        self.assertEqual(rebuild, ["S-14c", "S-25", "S-41", "S-17", "S-55", "S-38", "S-68", "S-73", "S-45"])
        self.assertEqual([nodes[n]["pick_priority"] for n in rebuild], list(range(1, 10)))
        for n in rebuild:
            self.assertIn("DEC-113", nodes[n]["acceptance"])
            self.assertIn("previous", nodes[n]["feature_rebuild_20261010"])
            self.assertTrue(nodes[n]["feature_rebuild_20261010"]["previous"]["acceptance"])
            self.assertIsInstance(nodes[n]["feature_rebuild_20261010"]["previous"]["evidence"], list)
        self.assertTrue(set(rebuild[:7]).issubset(nodes["S-73"]["deps"]))
        self.assertIn("S-73", nodes["S-45"]["deps"])
        self.assertIn("S-14c", nodes["S-28"]["deps"])
        self.assertIn("S-14c", nodes["S-29"]["deps"])
        self.assertTrue({"S-18", "S-19", "S-20", "S-21"}.issubset(set(nodes["S-37"]["deps"])))

        reference_ids = {f"S-{number}" for number in range(38, 45)}
        self.assertTrue(reference_ids.issubset(nodes))
        self.assertEqual(nodes["S-40"]["deps"], ["S-35", "S-21"])
        self.assertEqual(nodes["S-42"]["deps"], ["S-35"])
        self.assertEqual(nodes["S-43"]["deps"], ["S-35"])
        self.assertEqual(nodes["S-44"]["deps"], ["S-35"])
        self.assertTrue({"S-35", "S-10", "S-17", "S-73"}.issubset(nodes["S-45"]["deps"]))
        self.assertEqual(nodes["S-45"]["pick_priority"], 9)
        self.assertIn("18e_Lab_edge_heatmap.png", nodes["S-45"]["spec_ref"])
        self.assertIn("S-17's renderer", nodes["S-45"]["acceptance"])
        self.assertIn("newsprint_lab.html", nodes["S-16"]["acceptance"])
        self.assertIn("derive row/column axes, total grid combinations", nodes["S-16"]["acceptance"])
        self.assertIn("Baseline observations (84 queue rows", nodes["S-17"]["acceptance"])
        self.assertIn("cross-screen parity and fix review only", nodes["S-45"]["acceptance"])
        self.assertIn("route implementation changes through S-17", nodes["S-45"]["acceptance"])
        self.assertIn("total grid combinations", nodes["S-16"]["acceptance"])
        self.assertIn("not treat the currently observed 20 populated source cells as a fixed grid size", nodes["S-16"]["acceptance"])
        self.assertIn("not permanent expected counts or fixed grid geometry", nodes["S-17"]["acceptance"])
        self.assertIn("S-17's renderer", nodes["S-45"]["acceptance"])
        self.assertNotIn("Implement the Lab heatmap", nodes["S-45"]["acceptance"])

        screener = nodes["S-39"]["acceptance"]
        for phrase in ("C1 <= O1*1.5", "(O1-L1)/(C1-O1) >= 2", "C2>H1 or C2<L1",
                       "first and second daily candles", "remain disabled"):
            self.assertIn(phrase, screener)
        self.assertIn("daily/weekly position map", nodes["S-36"]["acceptance"])
        self.assertIn("multi-period return/strength bars", nodes["S-41"]["acceptance"])
        self.assertIn("Definition needed / Not tested", nodes["S-43"]["acceptance"])
        self.assertEqual(graph["_meta"]["node_count_expected"], len(graph["nodes"]))

        ipo_scope = nodes["S-36"]["acceptance"].lower()
        for phrase in ("fresh base", "later base", "retest", "failed break", "reclaim",
                       "mainboard", "sme", "daily/weekly", "dated detail charts",
                       "eligible name", "exclusions", "never-triggered", "inspection-quality"):
            self.assertIn(phrase, ipo_scope)

        indegree = {node_id: 0 for node_id in nodes}
        children = {node_id: [] for node_id in nodes}
        for node_id, node in nodes.items():
            for dep in node.get("deps", []):
                self.assertIn(dep, nodes)
                indegree[node_id] += 1
                children[dep].append(node_id)
        ready = [node_id for node_id, degree in indegree.items() if degree == 0]
        visited = 0
        while ready:
            parent = ready.pop()
            visited += 1
            for child in children[parent]:
                indegree[child] -= 1
                if indegree[child] == 0:
                    ready.append(child)
        self.assertEqual(visited, len(nodes), "graph dependencies must remain acyclic")


if __name__ == "__main__":
    unittest.main()
