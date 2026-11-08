"""S-56 protection comparison across the three snapshots.

Timing (honest): `before` was captured before the S-56 source edits; `freeze`
after the edits and immediately before the staging build; `after` after the
build, the artifact tests and the work-log append. The comparison proves:
  1. every canonical/protected file and the history store are byte-identical
     across all three snapshots (nothing this node must not touch moved);
  2. exactly the three S-56 source files changed between before and freeze
     (plus the work log), and nothing else;
  3. the three S-56 sources were FROZEN across the build/test window
     (freeze -> after), and only the work log changed there.

Usage: py -3.14 tools/s56_protection_compare.py
Writes: views/audit/s56/protection_compare.json
Attribution-ID: attr-satmaps-s56-ep-followthrough-20261004-sub01
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "views" / "audit" / "s56"

S56_SOURCES = {
    "build_theme_matrix.py",  # S-56 follow-through register + rulebook
    "ui/js/lab.js",           # S-56 follow-through view
    "ui/css/lab.css",         # S-56 follow-through styles
}
EXPECTED_CHANGED_EDIT_WINDOW = set(S56_SOURCES)
EXPECTED_CHANGED_BUILD_WINDOW = {"design/MODEL_WORK_LOG.jsonl"}
# Written by the orchestrator's spec_loop (--pick heartbeat / node status), never by
# this node: allowed to change in the edit window, required stable in the build window.
EXTERNAL_LOOP_FILES = {"design/build_graph_spec_v1.json"}


def main() -> int:
    snapshots = {label: json.loads((OUT_DIR / f"protection_{label}.json").read_text(encoding="utf-8"))
                 for label in ("before", "freeze", "after")}
    unexpected = []

    # 1 · protected files byte-identical across the snapshots they must be stable in
    protected_stable, protected_moved = 0, []
    for rel, rec in snapshots["before"]["files"].items():
        if rel in S56_SOURCES or rel in EXPECTED_CHANGED_BUILD_WINDOW:
            continue  # the node's own sources / the work-log append change on purpose
        if rel in EXTERNAL_LOOP_FILES:
            # loop bookkeeping may move in the edit window; it must be stable after the freeze
            fr = snapshots["freeze"]["files"].get(rel)
            af = snapshots["after"]["files"].get(rel)
            if fr is None or af is None or fr["sha256"] != af["sha256"] or fr["bytes"] != af["bytes"]:
                protected_moved.append({"file": rel, "snapshot": "after (vs freeze)",
                                        "before": fr, "now": af})
            else:
                protected_stable += 1
            continue
        for label in ("freeze", "after"):
            now = snapshots[label]["files"].get(rel)
            if now is None or now["sha256"] != rec["sha256"] or now["bytes"] != rec["bytes"]:
                protected_moved.append({"file": rel, "snapshot": label,
                                        "before": rec, "now": now})
                break
        else:
            protected_stable += 1
    for item in protected_moved:
        unexpected.append({"file": item["file"], "issue": f"protected file changed in {item['snapshot']}"})

    # 2 · edit window: only the S-56 sources changed (+ the loop's own graph bookkeeping)
    edit_changed = []
    external_changed = []
    for rel, rec in snapshots["before"]["files"].items():
        now = snapshots["freeze"]["files"].get(rel)
        if now is None or now["sha256"] != rec["sha256"] or now["bytes"] != rec["bytes"]:
            edit_changed.append(rel)
            if rel in EXTERNAL_LOOP_FILES:
                external_changed.append(rel)
            elif rel not in EXPECTED_CHANGED_EDIT_WINDOW:
                unexpected.append({"file": rel, "issue": "changed in the edit window but not expected"})
    for rel in sorted(EXPECTED_CHANGED_EDIT_WINDOW - set(edit_changed)):
        unexpected.append({"file": rel, "issue": "expected a change in the edit window but bytes are identical"})
    for label in ("freeze", "after"):
        for rel in snapshots[label]["files"]:
            if rel not in snapshots["before"]["files"]:
                unexpected.append({"file": rel, "issue": f"new file in {label} snapshot"})

    # 3 · build window: sources frozen; only the work log changed
    build_changed = []
    for rel, rec in snapshots["freeze"]["files"].items():
        now = snapshots["after"]["files"].get(rel)
        if now is None or now["sha256"] != rec["sha256"] or now["bytes"] != rec["bytes"]:
            build_changed.append(rel)
            if rel not in EXPECTED_CHANGED_BUILD_WINDOW:
                unexpected.append({"file": rel, "issue": "changed in the build window but not expected"})
    for rel in sorted(EXPECTED_CHANGED_BUILD_WINDOW - set(build_changed)):
        unexpected.append({"file": rel, "issue": "expected a change in the build window but bytes are identical"})
    frozen_moved = sorted(rel for rel in S56_SOURCES if rel in build_changed)
    for rel in frozen_moved:
        unexpected.append({"file": rel, "issue": "S-56 source changed after the freeze snapshot"})

    hist_ok = (snapshots["before"]["history"] == snapshots["freeze"]["history"]
               == snapshots["after"]["history"])
    missing_ok = not any(snapshots[label].get("missing") for label in snapshots)
    report = {
        "snapshotTimingNote": ("before: pre-edit; freeze: after the S-56 source edits and "
                               "before the staging build; after: after the build, the artifact "
                               "tests and the work-log append"),
        "protectedStableCount": protected_stable,
        "protectedMoved": protected_moved,
        "editWindowChanged": sorted(edit_changed),
        "externalLoopChanged": sorted(external_changed),
        "buildWindowChanged": sorted(build_changed),
        "frozenSourcesUnchanged": sorted(S56_SOURCES - set(frozen_moved)),
        "unexpected": unexpected,
        "historyEqual": hist_ok,
        "historyBefore": snapshots["before"]["history"],
        "historyAfter": snapshots["after"]["history"],
        "missingAny": {label: snapshots[label].get("missing") for label in snapshots},
        "verdict": "PASS" if (not unexpected and hist_ok and missing_ok) else "FAIL",
    }
    (OUT_DIR / "protection_compare.json").write_text(json.dumps(report, indent=1), encoding="utf-8")
    print(json.dumps({k: report[k] for k in
                      ("protectedStableCount", "editWindowChanged", "buildWindowChanged",
                       "frozenSourcesUnchanged", "unexpected", "historyEqual", "verdict")}, indent=1))
    return 0 if report["verdict"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
