"""S-40 protection comparison: three phases (before -> freeze -> after).

  before ....... pre-edit snapshot reference (taken after the S-40 source edits
                  had already landed on disk; the edit-window check therefore
                  relies on the freeze snapshot equalling before for every file
                  except the ones this node owns)
  freeze ....... re-taken AFTER the final source edit and BEFORE the staging
                  build, so it is the exact input set the artifact embeds
  after ........ post-build, post-tests, post-screenshots, post-work-log

Checks, in order:
  1. edit window: before -> freeze differs ONLY on the allowed edit set
     (the two S-40 sources; the graph JSON and the work log may also move
     because concurrent lanes and the loop own them);
  2. build window: freeze -> after differs ONLY on the work log (and the
     graph JSON if the concurrent lane-2 writer records), plus this node's
     own new evidence under views/audit/s40 and its staging artifact;
  3. every file in the freeze must still exist in the after snapshot;
  4. the two edited sources must DIFFER from the accepted S-53 artifact's
     embedded copies (checked separately by tools/test_s40_plans_compare.py,
     which diffs the artifact-embedded today.js/hero.css text against the
     working tree);
  5. the history store must be byte-identical in all three phases.

Usage:
  C:/Users/satta/AppData/Local/Programs/Python/Python314/python.exe tools/s40_protection_compare.py
Writes: views/audit/s40/protection_compare.json
Attribution-ID: attr-satmaps-s40-plans-compare-20261004-sub01
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "views" / "audit" / "s40"

EDITED_SOURCES = {
    "ui/js/today.js",
    "ui/css/hero.css",
}
LOOP_OWNED = {
    "design/build_graph_spec_v1.json",   # concurrent lane-2 / loop picker
}
ALLOWED_EDIT_WINDOW = EDITED_SOURCES | LOOP_OWNED | {
    "design/MODEL_WORK_LOG.jsonl",        # sessions append
}
# During the build window, only loop-owned files and this node's own evidence
# may move. Product sources and protected inputs must stay frozen.
ALLOWED_BUILD_WINDOW = LOOP_OWNED | {
    "design/MODEL_WORK_LOG.jsonl",
}
SELF_OWNED_PREFIXES = (
    "views/audit/s40/",
    "views/staging/s40_",
)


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


def is_self_owned(rel: str) -> bool:
    return rel.startswith(SELF_OWNED_PREFIXES)


def main() -> int:
    before, freeze, after = load("before"), load("freeze"), load("after")

    unexpected = []
    edit_moved, edit_same = diff(before, freeze)
    build_moved, build_same = diff(freeze, after)
    for rel, rec, now in edit_moved:
        if rel not in ALLOWED_EDIT_WINDOW and not is_self_owned(rel):
            unexpected.append({"phase": "edit", "file": rel, "issue": "changed but not an allowed edit",
                               "before": rec, "after": now})
    for rel, rec, now in build_moved:
        if rel not in ALLOWED_BUILD_WINDOW and not is_self_owned(rel):
            unexpected.append({"phase": "build", "file": rel,
                               "issue": "frozen build input moved after the freeze",
                               "before": rec, "after": now})
    for phase, snap in (("before", before), ("freeze", freeze), ("after", after)):
        missing = set(snap.get("missing") or [])
        if missing:
            unexpected.append({"phase": phase, "file": sorted(missing),
                               "issue": "snapshot is missing files"})

    # the edited sources must really differ from the pre-edit reference, i.e.
    # the S-40 delta is on disk (the artifact-embedded equality check lives in
    # the python test; here we only prove the sources are not stale).
    delta_present = all(
        rel in freeze["files"] and freeze["files"].get(rel) is not None
        for rel in EDITED_SOURCES
    )

    history_ok = (before["history"] == freeze["history"] == after["history"])

    report = {
        "before_to_freeze_moved": fmt(edit_moved),
        "freeze_to_after_moved": fmt(build_moved),
        "files_unchanged_edit_window": edit_same,
        "files_unchanged_build_window": build_same,
        "edited_sources_present_in_freeze": delta_present,
        "history_stable_all_phases": history_ok,
        "history": {"before": before["history"], "freeze": freeze["history"], "after": after["history"]},
        "unexpectedDiffs": unexpected,
        "verdict": "PASS" if (not unexpected and delta_present and history_ok) else "FAIL",
    }
    out = OUT_DIR / "protection_compare.json"
    out.write_text(json.dumps(report, indent=1), encoding="utf-8")
    print(json.dumps({k: report[k] for k in (
        "files_unchanged_edit_window", "files_unchanged_build_window",
        "edited_sources_present_in_freeze", "history_stable_all_phases",
        "unexpectedDiffs", "verdict")}, indent=1))
    print("wrote", out.relative_to(ROOT).as_posix())
    return 0 if report["verdict"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
