#!/usr/bin/env python3
"""S-60 protection compare: before vs after snapshots. Any MUST_NOT_CHANGE file
whose hash moved is a protection failure; node sources may move only if listed.

Usage: py -3.14 tools/s60_protection_compare.py
Reads:  views/audit/s60/protection_before.json / protection_after.json
Writes: views/audit/s60/protection_compare.json (and prints the verdict)
Attribution-ID: attr-satmaps-s60-data-needed-graphic-20261004-sub01
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
AUD = ROOT / "views" / "audit" / "s60"


def main() -> int:
    before = json.loads((AUD / "protection_before.json").read_text(encoding="utf-8"))
    after = json.loads((AUD / "protection_after.json").read_text(encoding="utf-8"))
    result = {"must_not_change_moved": [], "node_sources_moved": [], "history": {"before": before.get("history"), "after": after.get("history")}, "staging": {"before": before.get("staging"), "after": after.get("staging")}}
    for rel, sha in before["must_not_change"].items():
        if after["must_not_change"].get(rel) != sha:
            result["must_not_change_moved"].append(rel)
    for rel, sha in before["node_sources"].items():
        if after["node_sources"].get(rel) != sha:
            result["node_sources_moved"].append(rel)
    result["ok"] = not result["must_not_change_moved"]
    (AUD / "protection_compare.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    print("must_not_change moved:", result["must_not_change_moved"] or "NONE")
    print("node_sources moved  :", result["node_sources_moved"])
    print("history before/after:", result["history"]["before"], "/", result["history"]["after"])
    print("staging s60 before/after:", result["staging"]["before"], "/", result["staging"]["after"])
    print("VERDICT:", "OK — canonical + protected files untouched" if result["ok"] else "FAIL")
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
