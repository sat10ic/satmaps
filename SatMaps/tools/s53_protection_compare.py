"""S-53 protection comparison: three phases, mirroring the S-52 pattern.

  before ....... pre-edit snapshot (the S-53 source edits and the casebook
                  dataset are NOT yet in it)
  freeze ....... re-taken AFTER the final source edit and BEFORE the staging
                  build, so it is the exact input set the artifact embeds
  after ........ post-build, post-acceptance, post-work-log

Checks, in order:
  1. edit window: before -> freeze differs ONLY on the allowed edit set (the
     three S-53 sources + the new design/data/ipo_casebook.json; the graph JSON
     may also move because the concurrent lane-2 nodes own the loop state, and
     the work log because other sessions append to it);
  2. build window: freeze -> after differs ONLY on the work log. Every source
     the staged build embedded must be byte-identical across the build;
  3. the new casebook dataset must APPEAR in the freeze (it did not exist in
     before) and must be byte-identical across the build window;
  4. freeze snapshot absent/incomplete is a FAIL - never silently skipped;
  5. the three edited sources must DIFFER from their accepted S-52 hashes (the
     S-53 delta really is in them); the sources this node did NOT touch must
     still equal their S-52 states;
  6. the history store must be byte-identical in all three phases.

Usage:
  C:/Users/satta/AppData/Local/Programs/Python/Python314/python.exe tools/s53_protection_compare.py
Writes: views/audit/s53/protection_compare.json
Attribution-ID: attr-satmaps-s53-ipo-casebook-20261004-sub01
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "views" / "audit" / "s53"
S52_DIR = ROOT / "views" / "audit" / "s52"

EDITED_SOURCES = {
    "build_theme_matrix.py",
    "ui/js/lab.js",
    "ui/css/lab.css",
}
NEW_FILES = {
    "design/data/ipo_casebook.json",
}
UNTOUCHED_BY_THIS_NODE = {
    "ui/js/setup_explanations.js",
    "ui/js/app.js",
    "ui/js/theme_analytics.js",
    "ui/js/levels.js",
    "ui/html/shell.html",
    "ui/css/app.css",
    "../data/bhavcopy/sec_bhavdata_full_02102026.csv",
    "design/data/ipo_identity.json",
    "design/data/ipo_identity.parquet",
    "design/data/ipo_identity_ingest_state.json",
    "design/data/ipo_in_year_2026-09-23.csv",
    "design/data/ipo_manual_units.json",
    "design/data/ipo_manual_coverage_manifest.json",
}
ALLOWED_EDIT_WINDOW = EDITED_SOURCES | NEW_FILES | {
    "design/MODEL_WORK_LOG.jsonl",        # other sessions append
    "design/build_graph_spec_v1.json",    # loop record/pick (concurrent lanes)
}
ALLOWED_BUILD_WINDOW = {"design/MODEL_WORK_LOG.jsonl"}
EXTERNAL_LOOP = {"design/build_graph_spec_v1.json"}
EXPECTED_MISSING_BEFORE = NEW_FILES


def load(label):
    path = OUT_DIR / ("protection_%s.json" % label)
    if not path.is_file():
        raise SystemExit("MISSING SNAPSHOT: %s - capture it before comparing" % path)
    return json.loads(path.read_text(encoding="utf-8"))


def diff(a, b):
    moved, same = [], 0
    for rel, rec in a["files"].items():
        now = b["files"].get(rel)
        if now is None:
            moved.append((rel, rec, None))
        elif now["sha256"] != rec["sha256"] or now["bytes"] != rec["bytes"]:
            moved.append((rel, rec, now))
        else:
            same += 1
    return moved, same


def fmt(moved):
    return [{"file": rel, "before": rec, "after": now} for rel, rec, now in moved]


def main() -> int:
    before, freeze, after = load("before"), load("freeze"), load("after")
    ref52 = json.loads((S52_DIR / "protection_after.json").read_text(encoding="utf-8"))

    unexpected = []
    edit_moved, _ = diff(before, freeze)
    build_moved, _ = diff(freeze, after)
    for rel, rec, now in edit_moved:
        if rel not in ALLOWED_EDIT_WINDOW:
            unexpected.append({"phase": "edit", "file": rel, "issue": "changed but not an allowed edit",
                               "before": rec, "after": now})
    for rel, rec, now in build_moved:
        if rel not in ALLOWED_BUILD_WINDOW:
            unexpected.append({"phase": "build", "file": rel, "issue": "frozen build input moved after the freeze",
                               "before": rec, "after": now})
    for phase, snap in (("before", before), ("freeze", freeze), ("after", after)):
        missing = set(snap.get("missing") or [])
        allowed = EXPECTED_MISSING_BEFORE if phase == "before" else set()
        if missing - allowed:
            unexpected.append({"phase": phase, "file": sorted(missing - allowed),
                               "issue": "snapshot is missing files"})

    # the new dataset really appeared in the freeze and is stable across the build
    dataset_ok = ("design/data/ipo_casebook.json" in freeze["files"]
                  and freeze["files"]["design/data/ipo_casebook.json"] == after["files"].get("design/data/ipo_casebook.json"))
    if not dataset_ok:
        unexpected.append({"phase": "freeze", "file": "design/data/ipo_casebook.json",
                           "issue": "the new casebook dataset is absent from the freeze or moved during the build"})

    # source delta vs the accepted S-52 state
    delta = {}
    for rel in sorted(EDITED_SOURCES):
        now = after["files"].get(rel, {}).get("sha256")
        ref = (ref52.get("files") or {}).get(rel, {}).get("sha256")
        delta[rel] = {"s52Accepted": ref, "s53Source": now, "deltaOk": bool(now and ref and now != ref)}
    delta_ok = all(entry["deltaOk"] for entry in delta.values())
    if not delta_ok:
        unexpected.append({"phase": "delta", "file": "edited sources",
                           "issue": "an S-53 edited source is byte-identical to the accepted S-52 source",
                           "detail": delta})

    untouched = {}
    for rel in sorted(UNTOUCHED_BY_THIS_NODE):
        now = after["files"].get(rel, {}).get("sha256")
        ref = (ref52.get("files") or {}).get(rel, {}).get("sha256")
        untouched[rel] = {"s52State": ref, "s53State": now, "same": bool(now and ref and now == ref)}
    untouched_ok = all(entry["same"] for entry in untouched.values())
    if not untouched_ok:
        unexpected.append({"phase": "untouched", "file": "sources this node did not edit",
                           "issue": "a file this node must not touch differs from its S-52 state",
                           "detail": untouched})

    hist_ok = before["history"] == freeze["history"] == after["history"]
    if not hist_ok:
        unexpected.append({"phase": "history", "file": "history/",
                           "issue": "the history store moved during this node",
                           "before": before["history"], "freeze": freeze["history"], "after": after["history"]})

    # freeze == worktree for the sources the artifact embeds
    import hashlib

    def sha256_of(rel):
        digest = hashlib.sha256()
        with (ROOT / rel).open("rb") as fh:
            for block in iter(lambda: fh.read(1 << 20), b""):
                digest.update(block)
        return digest.hexdigest().upper()

    worktree_match = {}
    for rel in sorted(EDITED_SOURCES | NEW_FILES):
        current = sha256_of(rel)
        snap = freeze["files"].get(rel, {}).get("sha256")
        worktree_match[rel] = {"freeze": snap, "worktree": current, "match": snap == current}
    worktree_ok = all(entry["match"] for entry in worktree_match.values())
    if not worktree_ok:
        unexpected.append({"phase": "freeze", "file": "embedded sources",
                           "issue": "the freeze snapshot does not match the current worktree sources",
                           "detail": worktree_match})

    verdict = "PASS" if not unexpected else "FAIL"
    report = {
        "phases": {"before": before["capturedAtUtc"], "freeze": freeze["capturedAtUtc"], "after": after["capturedAtUtc"]},
        "editWindowChanged": sorted(rel for rel, _, _ in edit_moved),
        "editWindowUnexpected": [u for u in unexpected if u["phase"] == "edit"],
        "buildWindowChanged": sorted(rel for rel, _, _ in build_moved),
        "buildWindowUnexpected": [u for u in unexpected if u["phase"] == "build"],
        "externalLoopChanged": sorted(rel for rel, _, _ in edit_moved if rel in EXTERNAL_LOOP),
        "newDatasetInFreeze": dataset_ok,
        "sourceDeltaVsS52": delta,
        "sourceDeltaOk": delta_ok,
        "untouchedSources": untouched,
        "untouchedOk": untouched_ok,
        "freezeMatchesWorktree": worktree_match,
        "freezeMatchesWorktreeOk": worktree_ok,
        "freezeNote": ("the freeze snapshot is captured after the final source edit; s53_embed_verify.py "
                       "independently proves lab.js/lab.css bytes and the ipoCasebook payload markers are "
                       "embedded in the staged artifact, so the freeze IS the build input set"),
        "historyEqual": hist_ok,
        "history": {"before": before["history"], "freeze": freeze["history"], "after": after["history"]},
        "protectedStableCount": sum(1 for rel in after["files"] if rel not in EDITED_SOURCES | NEW_FILES),
        "unexpected": unexpected,
        "verdict": verdict,
    }
    (OUT_DIR / "protection_compare.json").write_text(json.dumps(report, indent=1), encoding="utf-8")
    print(json.dumps({k: report[k] for k in
                      ("editWindowChanged", "buildWindowChanged", "externalLoopChanged",
                       "newDatasetInFreeze", "sourceDeltaOk", "untouchedOk",
                       "freezeMatchesWorktreeOk", "historyEqual", "verdict")}, indent=1))
    if unexpected:
        print(json.dumps(unexpected, indent=1)[:3000])
    return 0 if verdict == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
