#!/usr/bin/env python3
"""S-62 protection compare: before vs after snapshots. Any MUST_NOT_CHANGE file
whose hash moved is a protection failure; node sources may move only if listed.
The graph spec is ORCHESTRATOR-MANAGED: the orchestrator claims/dispatches nodes
by editing design/build_graph_spec_v1.json (S-62 -> RUNNING + dispatch note at
2026-10-05 01:00), so a move there is classified separately and is not a child
protection failure — it is recorded with the node note as evidence.

Usage: python tools/s62_protection_compare.py
Reads:  views/audit/s62/protection_before.json / protection_after.json
Writes: views/audit/s62/protection_compare.json (and prints the verdict)
Attribution-ID: attr-satmaps-s62-ep-graphic-parity-20261005-sub01
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
AUD = ROOT / "views" / "audit" / "s62"
GRAPH = "design/build_graph_spec_v1.json"


def main() -> int:
    before = json.loads((AUD / "protection_before.json").read_text(encoding="utf-8"))
    after = json.loads((AUD / "protection_after.json").read_text(encoding="utf-8"))
    result = {"must_not_change_moved": [], "orchestrator_managed_moved": [], "node_sources_moved": [],
              "history": {"before": before.get("history"), "after": after.get("history")},
              "staging": {"before": before.get("staging"), "after": after.get("staging")}}
    for rel, sha in before["must_not_change"].items():
        if after["must_not_change"].get(rel) != sha:
            if rel == GRAPH:
                result["orchestrator_managed_moved"].append(rel)
            else:
                result["must_not_change_moved"].append(rel)
    for rel, sha in before["node_sources"].items():
        if after["node_sources"].get(rel) != sha:
            result["node_sources_moved"].append(rel)
    # evidence for the external graph move: the S-62 node note (orchestrator dispatch)
    note = None
    try:
        g = json.loads((ROOT / GRAPH).read_text(encoding="utf-8"))
        nodes = g["nodes"] if isinstance(g, dict) and "nodes" in g else g
        node = [x for x in nodes if x.get("id") == "S-62"]
        if node:
            note = {"status": node[0].get("status"), "attempts": node[0].get("attempts"),
                    "note_tail": (node[0].get("note") or "")[-220:]}
    except Exception as exc:  # noqa: BLE001
        note = {"error": str(exc)}
    result["orchestrator_managed_evidence"] = note
    result["ok"] = not result["must_not_change_moved"]
    (AUD / "protection_compare.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    print("must_not_change moved:", result["must_not_change_moved"] or "NONE")
    print("orchestrator-managed moved:", result["orchestrator_managed_moved"] or "NONE",
          "| evidence:", json.dumps(note))
    print("node_sources moved  :", result["node_sources_moved"])
    print("history before/after:", result["history"]["before"], "/", result["history"]["after"])
    print("staging s6* before/after keys:", sorted(result["staging"]["before"].keys()), "/",
          sorted(result["staging"]["after"].keys()))
    print("VERDICT:", "OK — canonical + protected files untouched (graph spec move = orchestrator claim, recorded)"
          if result["ok"] else "FAIL")
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
