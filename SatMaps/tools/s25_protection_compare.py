"""S-25 protection comparison: before -> after window.

  before ... captured before the two staging builds (after the isolated refresh)
  after .... captured after builds + fixtures + screenshots + receipt

Checks:
  1. every MUST-STABLE file is byte-identical across the window;
  2. the external movers (loop graph JSON, work log, S-23 engine-lane files) are
     reported with before/after hashes - a move there is attributed, never silent;
  3. the history store inventory is identical;
  4. the deliverables of this node exist at compare time;
  5. cross-check vs views/audit/s25/pre_state_hashes.json (captured before the
     isolated refresh): overlapping files must equal their pre-refresh hashes.

Usage: C:/Users/satta/AppData/Local/Programs/Python/Python314/python.exe tools/s25_protection_compare.py
Writes: views/audit/s25/protection_compare.json
Attribution-ID: attr-satmaps-s25-track-refresh-20261004-sub01
"""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "views" / "audit" / "s25"

# External writers that legitimately move during this window (attribution only).
EXTERNAL_MAY_MOVE = {
    "design/build_graph_spec_v1.json",   # loop record/pick
    "design/MODEL_WORK_LOG.jsonl",       # every session appends
    "config/gates.json",                 # S-23 engine lane
    "tools/build_edge_table_v2.py",      # S-23 engine lane
    "tools/trade_sim.py",                # S-23 engine lane
}

NEW_DELIVERABLES = [
    "tools/s25_protection_check.py",
    "tools/s25_protection_compare.py",
    "tools/s25_track_drift_diag.py",
    "tools/test_s25_track_refresh.py",
    "tools/test_s25_track_refresh.cjs",
    "tools/s25_payload_extract.cjs",
    "tools/s25_payload_diff.py",
    "views/audit/s25/refresh/track_record.json",
    "views/audit/s25/refresh/track_record_full.json",
    "views/audit/s25/refresh/track_record_gz.json",
    "views/staging/s25_track_refresh_first_20261004_hermes_sub01.html",
    "views/staging/s25_track_refresh_20261004_hermes_sub01.html",
]


def load(label):
    path = OUT_DIR / ("protection_%s.json" % label)
    if not path.is_file():
        raise SystemExit("MISSING SNAPSHOT: %s - capture it before comparing" % path)
    return json.loads(path.read_text(encoding="utf-8"))


def diff(a, b):
    moved = []
    for rel, rec in a["files"].items():
        now = b["files"].get(rel)
        if now is None:
            moved.append((rel, rec, None))
        elif now["sha256"] != rec["sha256"] or now["bytes"] != rec["bytes"]:
            moved.append((rel, rec, now))
    return moved


def main() -> int:
    before, after = load("before"), load("after")
    pre_path = OUT_DIR / "pre_state_hashes.json"
    pre = json.loads(pre_path.read_text(encoding="utf-8")) if pre_path.is_file() else {}

    unexpected = []
    moved = diff(before, after)
    must_stable_moved, external_moved = [], []
    for rel, rec, now in moved:
        if rel in EXTERNAL_MAY_MOVE:
            external_moved.append({"file": rel, "before": rec, "after": now})
        else:
            must_stable_moved.append({"file": rel, "before": rec, "after": now})
            unexpected.append({"phase": "window", "file": rel,
                               "issue": "protected file moved during the S-25 window",
                               "before": rec, "after": now})

    hist_ok = before["history"] == after["history"]
    if not hist_ok:
        unexpected.append({"phase": "history", "file": "history/",
                           "issue": "the history store moved during this node",
                           "before": before["history"], "after": after["history"]})

    # cross-check vs the pre-refresh capture (18:12, before the isolated rebuild).
    # The ad-hoc pre capture wrote lowercase hex; normalize case before comparing.
    pre_check = {}
    for rel, rec in pre.items():
        if "sha256" not in rec:
            continue
        now = after["files"].get(rel)
        if now is None:
            continue
        pre_check[rel] = {"preRefresh": rec["sha256"], "after": now["sha256"],
                          "same": rec["sha256"].lower() == now["sha256"].lower()}
    pre_ok = all(v["same"] for v in pre_check.values())
    if not pre_ok:
        unexpected.append({"phase": "pre-refresh", "file": "overlap set",
                           "issue": "a file differs from its pre-refresh capture",
                           "detail": {k: v for k, v in pre_check.items() if not v["same"]}})

    deliverables = {}
    for rel in NEW_DELIVERABLES:
        p = (ROOT / rel)
        deliverables[rel] = {"exists": p.is_file(), "bytes": p.stat().st_size if p.is_file() else None}
    missing_new = [k for k, v in deliverables.items() if not v["exists"]]
    if missing_new:
        unexpected.append({"phase": "deliverables", "file": missing_new,
                           "issue": "a declared deliverable is absent"})

    verdict = "PASS" if not unexpected else "FAIL"
    report = {
        "phases": {"before": before["capturedAtUtc"], "after": after["capturedAtUtc"]},
        "mustStableCount": sum(1 for rel in after["files"] if rel not in EXTERNAL_MAY_MOVE),
        "mustStableMoved": must_stable_moved,
        "externalMoved": external_moved,
        "externalStable": sorted(rel for rel in EXTERNAL_MAY_MOVE
                                 if rel not in [m["file"] for m in external_moved]),
        "historyEqual": hist_ok,
        "history": {"before": before["history"], "after": after["history"]},
        "preRefreshCrossCheck": pre_check,
        "preRefreshCrossCheckOk": pre_ok,
        "deliverables": deliverables,
        "unexpected": unexpected,
        "verdict": verdict,
    }
    (OUT_DIR / "protection_compare.json").write_text(json.dumps(report, indent=1), encoding="utf-8")
    print(json.dumps({
        "mustStableCount": report["mustStableCount"],
        "mustStableMoved": [m["file"] for m in must_stable_moved],
        "externalMoved": [m["file"] for m in external_moved],
        "historyEqual": hist_ok,
        "preRefreshCrossCheckOk": pre_ok,
        "deliverablesMissing": missing_new,
        "verdict": verdict,
    }, indent=1))
    return 0 if verdict == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
