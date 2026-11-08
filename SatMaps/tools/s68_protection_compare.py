#!/usr/bin/env python3
"""S-68 protection compare: diff the before/after snapshots and print a verdict.

Usage: python tools/s68_protection_compare.py
Reads:  views/audit/s68/protection_before.json + protection_after.json
Writes: views/audit/s68/protection_verdict.json
Stdlib only.
Attribution-ID: attr-satmaps-s68-explain-drafting-20261005-sub01
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
AUD = ROOT / "views" / "audit" / "s68"


def main() -> int:
    before = json.loads((AUD / "protection_before.json").read_text(encoding="utf-8"))
    after = json.loads((AUD / "protection_after.json").read_text(encoding="utf-8"))
    verdict = {"ok": True, "must_not_change_moved": [], "orchestrator_managed_moved": [],
               "node_sources_changed": [], "remediation_guards_missing": [],
               "staging_notes": [], "canonical": {}}
    for rel, sha in before["must_not_change"].items():
        now = after["must_not_change"].get(rel)
        if now != sha:
            verdict["ok"] = False
            verdict["must_not_change_moved"].append({"path": rel, "before": sha, "after": now})
    for rel, sha in before["orchestrator_managed"].items():
        now = after["orchestrator_managed"].get(rel)
        if now != sha:
            verdict["orchestrator_managed_moved"].append({"path": rel, "before": sha, "after": now})
    for rel, sha in before["node_sources"].items():
        now = after["node_sources"].get(rel)
        if now != sha:
            verdict["node_sources_changed"].append({"path": rel, "before": sha, "after": now})
    for rel, checks in after["remediation_guards"].items():
        for needle, present in checks.items():
            if present is not True:
                verdict["ok"] = False
                verdict["remediation_guards_missing"].append({"path": rel, "needle": needle})
    for name, meta in sorted(after["staging"].items()):
        if name not in before["staging"]:
            verdict["staging_notes"].append({"added": name, "sha256": meta["sha256"], "bytes": meta["bytes"]})
    verdict["canonical"] = {
        "market_map_2026-10-01.html": after["must_not_change"].get("market_map_2026-10-01.html"),
        "expected": "61eee99843986e9524f34eaf9bae91e32032e4d59371e552dab25e2bd9977dc3",
    }
    verdict["canonical"]["matches_expected"] = (
        verdict["canonical"]["market_map_2026-10-01.html"] == verdict["canonical"]["expected"])
    if not verdict["canonical"]["matches_expected"]:
        verdict["ok"] = False
    (AUD / "protection_verdict.json").write_text(json.dumps(verdict, indent=2), encoding="utf-8")
    print("protection verdict:", "OK" if verdict["ok"] else "FAIL")
    print(json.dumps(verdict, indent=2))
    return 0 if verdict["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
