"""S-50 protection comparison: before vs after snapshots.

Fails if any file that must not change did change, if a change is missing that
this node made, or if the history store moved. The node's own source edits, the
work log, and the loop graph are expected to change and are listed explicitly.

Usage: py -3.14 tools/s50_protection_compare.py
Writes: views/audit/s50/protection_compare.json
Attribution-ID: attr-satmaps-s50-ipo-age-supply-20261004-hermes04
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "views" / "audit" / "s50"

EXPECTED_CHANGED = {
    "build_theme_matrix.py",             # S-50 age/supply evidence builder addition
    "ui/js/lab.js",                      # S-50 taxonomy card + per-name evidence wiring
    "ui/css/lab.css",                    # S-50 evidence styles
    "design/MODEL_WORK_LOG.jsonl",       # work-log append
    "design/build_graph_spec_v1.json",   # loop record/pick state
}
MUST_HAVE_CHANGED = {"build_theme_matrix.py", "ui/js/lab.js", "ui/css/lab.css"}


def main() -> int:
    before = json.loads((OUT_DIR / "protection_before.json").read_text(encoding="utf-8"))
    after = json.loads((OUT_DIR / "protection_after.json").read_text(encoding="utf-8"))
    changed, unexpected, unchanged = [], [], 0
    for rel, rec in before["files"].items():
        now = after["files"].get(rel)
        if now is None:
            unexpected.append({"file": rel, "issue": "missing in after snapshot"})
            continue
        if now["sha256"] != rec["sha256"] or now["bytes"] != rec["bytes"]:
            entry = {"file": rel, "before": rec, "after": now}
            if rel in EXPECTED_CHANGED:
                changed.append(entry)
            else:
                unexpected.append({"file": rel, "issue": "changed but not expected",
                                   "before": rec, "after": now})
        else:
            unchanged += 1
    for rel in after["files"]:
        if rel not in before["files"]:
            unexpected.append({"file": rel, "issue": "new file in after snapshot"})
    changed_files = {c["file"] for c in changed}
    for rel in sorted(MUST_HAVE_CHANGED - changed_files):
        unexpected.append({"file": rel, "issue": "expected a change but bytes are identical"})
    hist_ok = before["history"] == after["history"]
    missing_ok = not after.get("missing")
    report = {
        "expectedChanged": sorted(changed_files),
        "expectedChangedDetail": changed,
        "unexpected": unexpected,
        "unchangedCount": unchanged,
        "historyEqual": hist_ok,
        "historyBefore": before["history"],
        "historyAfter": after["history"],
        "missingAfter": after.get("missing"),
        "verdict": "PASS" if (not unexpected and hist_ok and missing_ok) else "FAIL",
    }
    (OUT_DIR / "protection_compare.json").write_text(json.dumps(report, indent=1), encoding="utf-8")
    print(json.dumps({k: report[k] for k in
                      ("expectedChanged", "unexpected", "unchangedCount",
                       "historyEqual", "verdict")}, indent=1))
    if unexpected:
        print(json.dumps(unexpected, indent=1)[:3000])
    return 0 if report["verdict"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
