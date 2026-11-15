"""Focused invariants for the SatMaps V2 build graph and picker."""
import copy
import importlib.util
import json
import subprocess
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
SPEC = importlib.util.spec_from_file_location("satmaps_build_graph", HERE / "build_graph.py")
build_graph = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
SPEC.loader.exec_module(build_graph)


class BuildGraphV2Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.graph = json.loads((HERE / "build_graph_v2.json").read_text(encoding="utf-8"))
        cls.nodes = build_graph.nodes_by_id(cls.graph)

    def test_graph_has_no_dangling_references_or_cycles(self):
        self.assertEqual([], build_graph.validate_graph(self.graph))

    def test_parked_and_superseded_nodes_are_neither_candidates_nor_satisfied_deps(self):
        graph = {
            "nodes": [
                {"id": "P", "priority": 0, "status": "PARKED", "deps": []},
                {"id": "S", "priority": 1, "status": "SUPERSEDED", "deps": []},
                {"id": "A", "priority": 2, "status": "TODO", "deps": ["P"]},
                {"id": "B", "priority": 3, "status": "TODO", "deps": ["S"]},
                {"id": "C", "priority": 4, "status": "TODO", "deps": []},
            ]
        }
        self.assertEqual(["C"], [node["id"] for node in build_graph.actionable_nodes(graph)])

    def test_generated_board_is_exactly_canonical_json_render(self):
        expected = build_graph.render_board(self.graph)
        actual = (HERE / "BUILD_GRAPH_V2.md").read_text(encoding="utf-8")
        self.assertEqual(expected, actual)

    def test_blocked_is_valid_but_cannot_run_or_satisfy_a_dependency(self):
        graph = {"nodes": [
            {"id": "BLOCK", "priority": 0, "status": "BLOCKED", "deps": []},
            {"id": "WAIT", "priority": 1, "status": "TODO", "deps": ["BLOCK"]},
            {"id": "READY", "priority": 2, "status": "TODO", "deps": []},
        ]}
        self.assertEqual([], build_graph.validate_graph(graph))
        self.assertEqual(["READY"], [n["id"] for n in build_graph.actionable_nodes(graph)])
        self.assertEqual(["BLOCK"], build_graph.unsatisfied_dependencies(graph, "WAIT"))

    def test_cutover_closure_contains_all_release_domains(self):
        release = self.nodes["V23"]
        required = {
            "V00D",
            "V00E",
            "V04",
            "V05",
            "V06",
            "V07",
            "V12",
            "V13",
            "V14",
            "V15",
            "V16",
            "V17",
            "V18",
            "V19",
            "V20",
            "V25",
            "V26",
        }
        self.assertEqual(required, set(release["deps"]))
        self.assertEqual(["V23"], self.nodes["V22"]["deps"])
        # derived, not hardcoded: a newly parked node must never slip into the closure
        terminal = {
            node["id"]
            for node in self.graph["nodes"]
            if node["status"] in ("PARKED", "SUPERSEDED", "DROPPED")
        }
        self.assertTrue(terminal, "expected at least one parked or superseded node")
        # AMENDED 2026-11-15 (attr-satmaps-cloud-build-graph-reconcile-20261115-082): the owner dropped the V2 line on
        # 2026-09-21 (TASKS.md:778), so V15 and V25 are SUPERSEDED. A closure member may be terminal only as SUPERSEDED
        # by that recorded owner decision (reason cites it, salvage names the carrier); never PARKED or DROPPED.
        for node_id in sorted(required & terminal):
            node = self.nodes[node_id]
            self.assertEqual("SUPERSEDED", node["status"], node_id)
            self.assertIn("TASKS.md:778", node.get("reason", ""), node_id)
            self.assertTrue(node.get("superseded_by") and node.get("salvage"), node_id)

    def test_v00e_and_v00f_gate_v00a(self):
        self.assertEqual([], self.nodes["V00E"]["deps"])
        self.assertEqual(["V00E"], self.nodes["V00F"]["deps"])
        self.assertEqual(["V00E", "V00F"], self.nodes["V00A"]["deps"])
        # The queue front was V00E while it was TODO; the freeze gates completed 2026-09-19.
        # AMENDED 2026-09-21 (parent, attr-satmaps-v30-20260921-192): the original pinned
        # `actionable_nodes(graph)[0]` and errored once the graph legitimately reached
        # LOOP_EXHAUSTED (every non-parked node DONE). The durable rule: no actionable node is
        # ever one of the frozen gate nodes, and every actionable node has no unsatisfied deps;
        # an empty actionable set is a legal terminal state (asserted above to hold vacuously).
        fronts = [n["id"] for n in build_graph.actionable_nodes(self.graph)]
        for node_id in fronts:
            self.assertNotIn(node_id, {"V00A", "V00B", "V00C", "V00D", "V00E", "V00F"})
            self.assertEqual([], build_graph.unsatisfied_dependencies(self.graph, node_id))

    def test_final_composition_precedes_validation_and_post_core_progression(self):
        self.assertTrue({"V20", "V25", "V26"}.issubset(self.nodes["V19"]["deps"]))
        self.assertTrue({"V13", "V14", "V15", "V25"}.issubset(self.nodes["V20"]["deps"]))
        self.assertTrue({"V20", "V25"}.issubset(self.nodes["V26"]["deps"]))
        self.assertIn("V25", self.nodes["V23"]["deps"])
        self.assertNotIn("V24", self.nodes["V23"]["deps"])
        self.assertEqual("PARKED", self.nodes["V24"]["status"])
        self.assertEqual(["V23"], self.nodes["V24"]["deps"])
        self.assertEqual({"V23", "V26"}, set(self.nodes["V27"]["deps"]))

    def test_v00e_freezes_the_canonical_honest_state_contract(self):
        contract = " ".join(self.nodes["V00E"]["acceptance"])
        for term in (
            "WATCH (W)", "ACT (A)", "SKIP (S)", "DIRECT", "CONDITIONAL", "Stance",
            "BRIEF", "DECIDE", "REVEAL", "REVIEW",
            "HAND", "RESERVE", "LOCKED", "RESOLVED", "CRUMBLED",
            "CONCEALED", "REVEALED", "UNAVAILABLE", "MODELED", "ACTUAL",
            "PLANNED", "NOT_TRIGGERED", "NO_FILL", "FILL_UNKNOWN", "LOCKED_MARKET",
            "AVAILABLE", "MISSING", "STALE", "WRONG_SESSION", "DUPLICATE_SESSION",
            "BUILD_DEGRADED", "UNREVIEWED", "REVIEWED", "append-only",
            "counterbalanced", "directional", "T0 / T1 / T2", "six-pillar",
        ):
            self.assertIn(term, contract)
        for obsolete in ("turnPhase", "MUSTER", "DEAL", "scoutingState"):
            self.assertNotIn(obsolete, contract)

    def test_historical_core_starts_without_calibration_or_personal_policy_dependencies(self):
        self.assertNotIn("V11", self.nodes["V12"]["deps"])
        for node_id in ("V13", "V15"):
            self.assertTrue({"V01", "V02", "V03"}.isdisjoint(self.nodes[node_id]["deps"]))
        self.assertTrue({"V01", "V02", "V03"}.isdisjoint(self.nodes["V23"]["deps"]))

    def test_v25_is_declared_plan_monitor_and_v95_stays_parked(self):
        monitor = self.nodes["V25"]
        self.assertEqual(["V00D", "V15", "V00E"], monitor["deps"])
        acceptance = " ".join(monitor["acceptance"])
        for term in ("predeclared EOD ACT plan", "UNAVAILABLE", "no order action", "V95", "MODELED"):
            self.assertIn(term, acceptance)
        self.assertEqual("PARKED", self.nodes["V95"]["status"])

    def test_core_contract_nodes_exclude_rejected_presentation_vocabulary(self):
        core_ids = ("V00E", "V00A", "V00B", "V00C", "V12", "V13", "V14", "V15", "V16", "V25")
        text = " ".join(" ".join(self.nodes[node_id]["acceptance"]) for node_id in core_ids).lower()
        for term in ("muster", "scouting fog", "campaign map", "unit-card", "medieval", "loot", " hp "):
            self.assertNotIn(term, text)

    def test_requirement_map_is_unique_and_covers_new_gates(self):
        ids = [row["id"] for row in self.graph["requirement_map"]]
        self.assertEqual(len(ids), len(set(ids)))
        by_id = {row["id"]: row for row in self.graph["requirement_map"]}
        self.assertIn("V00F", by_id["Professional desk modes, commands and honest states"]["nodes"])
        self.assertIn("V25", by_id["Live Monitor source and non-order boundary"]["nodes"])

    def test_adapter_is_idempotent(self):
        graph_path = HERE / "build_graph_v2.json"
        before = graph_path.read_bytes()
        result = subprocess.run(
            ["py", str(HERE / "apply_game_mechanics_graph.py")],
            cwd=HERE.parent,
            check=True,
            capture_output=True,
            text=True,
        )
        self.assertIn("no change (already applied)", result.stdout)
        self.assertEqual(before, graph_path.read_bytes())

    def test_completed_and_parked_contract_nodes_keep_their_required_statuses(self):
        self.assertEqual("PARKED", self.nodes["V96"]["status"])
        self.assertEqual({"V01": "DONE", "V02": "DONE", "V03": "DONE"}, {
            node_id: self.nodes[node_id]["status"] for node_id in ("V01", "V02", "V03")
        })

    def test_formula_change_invalidation_is_an_explicit_gate(self):
        rules = " ".join(self.graph["queue_rules"])
        experiment_acceptance = " ".join(self.nodes["V07"]["acceptance"])
        self.assertIn("formula", rules)
        self.assertIn("invalidates", rules)
        self.assertIn("formula", experiment_acceptance)
        self.assertIn("invalidates approval", experiment_acceptance)

    def test_mark_cannot_bypass_cutover_dependencies(self):
        # STRENGTHENED 2026-09-20 (V23 closed, attr-satmaps-v23-20260920-187): the original form
        # pinned the live board (V22 blocked by V23) and broke the moment V23 legitimately closed.
        # Mechanism: an open dep must be refused and named — proven on a synthetic board.
        graph = copy.deepcopy(self.graph)
        nodes = build_graph.nodes_by_id(graph)
        nodes["V23"]["status"] = "TODO"
        self.assertEqual(["V23"], build_graph.unsatisfied_dependencies(graph, "V22"))
        # Live board: the refusal list must equal exactly the still-open deps of the cutover node
        # (no bypass, and no stale pinned expectation once deps close).
        live = build_graph.unsatisfied_dependencies(self.graph, "V22")
        self.assertEqual(
            [dep for dep in self.nodes["V22"]["deps"] if self.nodes[dep]["status"] != "DONE"],
            live,
        )

    def test_sync_round_trip_writes_rendered_board(self):
        with tempfile.TemporaryDirectory() as directory:
            board = Path(directory) / "board.md"
            build_graph.sync_board(self.graph, board)
            self.assertEqual(build_graph.render_board(self.graph), board.read_text(encoding="utf-8"))

    def test_legacy_sync_preserves_narrative_and_updates_only_marker_table(self):
        graph = {"nodes": [{"id": "G1", "title": "one", "priority": 1, "status": "TODO"}]}
        with tempfile.TemporaryDirectory() as directory:
            board = Path(directory) / "legacy.md"
            board.write_text("legacy intro\n\n<!-- BOARD:START -->\nold\n<!-- BOARD:END -->\nlegacy tail\n", encoding="utf-8")
            build_graph.sync_legacy_board(graph, board)
            result = board.read_text(encoding="utf-8")
            self.assertTrue(result.startswith("legacy intro"))
            self.assertTrue(result.endswith("legacy tail\n"))
            self.assertIn("| G1 | one | TODO |", result)

    def test_dependency_cycle_is_rejected(self):
        graph = copy.deepcopy(self.graph)
        nodes = build_graph.nodes_by_id(graph)
        nodes["V00A"]["deps"] = ["V22"]
        errors = build_graph.validate_graph(graph)
        self.assertTrue(any("dependency cycle" in error for error in errors))


if __name__ == "__main__":
    unittest.main()
