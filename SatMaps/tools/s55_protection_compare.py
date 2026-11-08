"""S-55 protection comparison: before vs after snapshots.

Timing note (honest): the `before` snapshot was captured mid-session, AFTER the
S-55 source edits and immediately before the staging build; the `after` snapshot
follows the build, the artifact tests and the work-log append. The comparison
therefore proves three things:
  1. every canonical/protected file and the history store are byte-identical
     across the whole build/test window;
  2. the three S-55 source files (build_theme_matrix.py, ui/js/lab.js,
     ui/css/lab.css) were FROZEN across that window — no edit after the build;
  3. only design/MODEL_WORK_LOG.jsonl changed (the work-log append).
Any other change fails with the exact file.

Usage: py -3.14 tools/s55_protection_compare.py
Writes: views/audit/s55/protection_compare.json
Attribution-ID: attr-satmaps-s55-ep-event-board-20261004-sub01
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "views" / "audit" / "s55"

FROZEN_SOURCES = {
    "build_theme_matrix.py",  # S-55 epBoard register + row-loop collections
    "ui/js/lab.js",           # S-55 EP event board renderer
    "ui/css/lab.css",         # S-55 board styles
}
EXPECTED_CHANGED = {
    "design/MODEL_WORK_LOG.jsonl",  # work-log append (after the after-snapshot order note)
}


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
    for rel in sorted(EXPECTED_CHANGED - changed_files):
        unexpected.append({"file": rel, "issue": "expected a change but bytes are identical"})
    # the S-55 sources must NOT have moved between the snapshots (frozen for the build)
    frozen_moved = sorted(rel for rel in FROZEN_SOURCES if rel in changed_files)
    for rel in frozen_moved:
        unexpected.append({"file": rel, "issue": "source changed after the freeze snapshot"})
    hist_ok = before["history"] == after["history"]
    missing_ok = not after.get("missing")
    report = {
        "snapshotTimingNote": ("before captured after the S-55 source edits and before the "
                               "staging build; after captured after the build, the artifact "
                               "tests and the work-log append"),
        "frozenSourcesUnchanged": sorted(FROZEN_SOURCES - set(frozen_moved)),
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
                      ("frozenSourcesUnchanged", "expectedChanged", "unexpected",
                       "unchangedCount", "historyEqual", "verdict")}, indent=1))
    if unexpected:
        print(json.dumps(unexpected, indent=1)[:3000])
    return 0 if report["verdict"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
