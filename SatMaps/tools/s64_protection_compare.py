#!/usr/bin/env python3
"""S-64 protection compare: before/after snapshots -> moved groups + verdict.

Verdict OK iff:
  - no must_not_change entry moved (canonical artifacts, the S-63 reuse sources,
    untouched remediation sources);
  - every remediation guard string is still present in the after snapshot;
  - the history store metadata is unchanged.
Node sources and the orchestrator-managed graph spec may move (named in the report).

Usage: python tools/s64_protection_compare.py
Writes: views/audit/s64/protection_compare.json (+ prints the verdict)
Attribution-ID: attr-satmaps-s64-watchlist-feed-health-20261005-sub01
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
AUD = ROOT / "views" / "audit" / "s64"


def main() -> int:
    before = json.loads((AUD / "protection_before.json").read_text(encoding="utf-8"))
    after = json.loads((AUD / "protection_after.json").read_text(encoding="utf-8"))
    report = {"must_not_change_moved": [], "orchestrator_managed_moved": [],
              "node_sources_moved": [], "remediation_guards_missing": [], "history_same": None}
    for group, key in (("must_not_change", "must_not_change_moved"),
                       ("orchestrator_managed", "orchestrator_managed_moved"),
                       ("node_sources", "node_sources_moved")):
        for rel, sha_before in before[group].items():
            sha_after = after[group].get(rel)
            if sha_before != sha_after:
                report[key].append({"path": rel, "before": sha_before, "after": sha_after})
    for rel, guards in after["remediation_guards"].items():
        for needle, present in guards.items():
            if present is not True:
                report["remediation_guards_missing"].append(rel + " :: " + needle)
    report["history_same"] = before["history"] == after["history"]
    ok = (not report["must_not_change_moved"] and not report["remediation_guards_missing"]
          and report["history_same"] is True)
    report["verdict"] = "OK" if ok else "FAIL"
    (AUD / "protection_compare.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print("S-64 protection compare verdict:", report["verdict"])
    print("  must_not_change moved:", len(report["must_not_change_moved"]),
          [m["path"] for m in report["must_not_change_moved"]])
    print("  remediation guards missing:", report["remediation_guards_missing"] or "none")
    print("  orchestrator-managed moved:", [m["path"] for m in report["orchestrator_managed_moved"]])
    print("  node sources moved:", len(report["node_sources_moved"]),
          [m["path"] for m in report["node_sources_moved"]])
    print("  history store same:", report["history_same"])
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
