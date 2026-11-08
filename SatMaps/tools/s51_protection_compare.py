"""S-51 protection comparison: before (pre-build freeze) vs after (post-acceptance).

SNAPSHOT TIMING NOTE (read before judging the numbers): the implementation
session (hermes06) edited the four UI source files BEFORE this node's
protection_before snapshot was captured, so the before snapshot already contains
the S-51 source bytes. The comparison therefore checks, in this order:

  1. freeze: every protected file outside the allowed-change set is byte-identical
     between before and after — the build/acceptance phase must not modify
     anything outside the allowed set;
  2. frozen inputs: the four UI files are byte-identical across the same window
     (they were the exact inputs of the staged build);
  3. source-delta cross-check vs the last accepted state: app.js must DIFFER from
     its hash recorded in views/audit/s50/protection_after.json (proving the
     S-51 edit is present). The other three files had no stored pre-edit hash;
     their source-delta evidence is the accepted-artifact embed check in
     views/audit/s51/embed_verify.json (current sources absent from the S-50
     artifact, byte-exact in the S-51 artifact);
  4. history store unchanged.

Usage: py -3.14 tools/s51_protection_compare.py
Writes: views/audit/s51/protection_compare.json
Attribution-ID: attr-satmaps-s51-ipo-entry-timeframes-20261004-hermes06
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "views" / "audit" / "s51"
UI_FILES = {
    "ui/js/setup_explanations.js",
    "ui/js/app.js",
    "ui/html/shell.html",
    "ui/css/app.css",
}
ALLOWED_CHANGED = UI_FILES | {
    "design/MODEL_WORK_LOG.jsonl",          # work-log append
    "design/build_graph_spec_v1.json",      # loop record/pick state
}
FROZEN_DURING_WINDOW = UI_FILES  # built artifact inputs; must not move after freeze


def main() -> int:
    before = json.loads((OUT_DIR / "protection_before.json").read_text(encoding="utf-8"))
    after = json.loads((OUT_DIR / "protection_after.json").read_text(encoding="utf-8"))
    ref50 = json.loads((ROOT / "views" / "audit" / "s50" / "protection_after.json").read_text(encoding="utf-8"))

    changed, unexpected, frozen_ok, unchanged = [], [], [], 0
    for rel, rec in before["files"].items():
        now = after["files"].get(rel)
        if now is None:
            unexpected.append({"file": rel, "issue": "missing in after snapshot"})
            continue
        moved = now["sha256"] != rec["sha256"] or now["bytes"] != rec["bytes"]
        if rel in FROZEN_DURING_WINDOW:
            if moved:
                unexpected.append({"file": rel, "issue": "frozen build input changed after freeze",
                                   "before": rec, "after": now})
            else:
                frozen_ok.append(rel)
            continue
        if moved:
            if rel in ALLOWED_CHANGED:
                changed.append({"file": rel, "before": rec, "after": now})
            else:
                unexpected.append({"file": rel, "issue": "changed but not expected",
                                   "before": rec, "after": now})
        else:
            unchanged += 1
    for rel in after["files"]:
        if rel not in before["files"]:
            unexpected.append({"file": rel, "issue": "new file in after snapshot"})

    # 3. source-delta cross-check: app.js vs the last accepted (S-50) state
    app_now = after["files"].get("ui/js/app.js", {}).get("sha256")
    app_ref = (ref50.get("files") or {}).get("ui/js/app.js", {}).get("sha256")
    app_delta_ok = bool(app_now and app_ref and app_now != app_ref)

    hist_ok = before["history"] == after["history"]
    missing_ok = not after.get("missing")
    verdict = "PASS" if (not unexpected and hist_ok and missing_ok and app_delta_ok) else "FAIL"
    report = {
        "note": "before snapshot was captured after the hermes06 source edits; see tool docstring",
        "frozenBuildInputsOk": sorted(frozen_ok),
        "allowedChanged": sorted(c["file"] for c in changed),
        "allowedChangedDetail": changed,
        "unexpected": unexpected,
        "unchangedCount": unchanged,
        "appJsSourceDeltaVsS50": {"s50Accepted": app_ref, "now": app_now, "deltaOk": app_delta_ok},
        "historyEqual": hist_ok,
        "historyBefore": before["history"],
        "historyAfter": after["history"],
        "missingAfter": after.get("missing"),
        "verdict": verdict,
    }
    (OUT_DIR / "protection_compare.json").write_text(json.dumps(report, indent=1), encoding="utf-8")
    print(json.dumps({k: report[k] for k in
                      ("frozenBuildInputsOk", "allowedChanged", "unexpected",
                       "unchangedCount", "appJsSourceDeltaVsS50", "historyEqual", "verdict")}, indent=1))
    if unexpected:
        print(json.dumps(unexpected, indent=1)[:3000])
    return 0 if verdict == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
