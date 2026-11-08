"""S-52 protection comparison: three phases, mirroring the S-56 pattern.

  before ....... pre-edit snapshot (the S-52 source edit is NOT yet in it)
  freeze ....... re-taken AFTER the final source edit and BEFORE the final
                  staging build, so it is the exact input the artifact embeds
  after ........ post-build, post-acceptance, post-work-log

Checks, in order:
  1. edit window: before -> freeze differs ONLY on the allowed edit set (the
     four S-52 UI sources; the graph JSON may also move because the concurrent
     lane-2 node S-19 owns the loop state, and the work log because other
     sessions append to it);
  2. build window: freeze -> after differs ONLY on the work log. Every source
     that the staged build embedded must be byte-identical across the build;
  3. freeze snapshot absent/incomplete is a FAIL - never silently skipped;
  4. the four UI sources must DIFFER from their accepted S-51 hashes (the S-52
     delta really is in them), and every non-allowed file must be unchanged
     across the whole window;
  5. the history store must be byte-identical in all three phases.

Usage:
  C:/Users/satta/AppData/Local/Programs/Python/Python314/python.exe tools/s52_protection_compare.py
Writes: views/audit/s52/protection_compare.json
Attribution-ID: attr-satmaps-s52-ipo-management-20261004-sub01
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "views" / "audit" / "s52"
UI_FILES = {
    "ui/js/setup_explanations.js",
    "ui/js/app.js",
    "ui/html/shell.html",
    "ui/css/app.css",
}
ALLOWED_EDIT_WINDOW = UI_FILES | {
    "design/MODEL_WORK_LOG.jsonl",        # other sessions append
    "design/build_graph_spec_v1.json",    # loop record/pick (incl. lane-2 S-19)
}
ALLOWED_BUILD_WINDOW = {"design/MODEL_WORK_LOG.jsonl"}
EXTERNAL_LOOP = {"design/build_graph_spec_v1.json"}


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
    ref51 = json.loads((ROOT / "views" / "audit" / "s51" / "protection_after.json").read_text(encoding="utf-8"))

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
        if snap.get("missing"):
            unexpected.append({"phase": phase, "file": snap["missing"], "issue": "snapshot is missing files"})

    # source delta vs the accepted S-51 state
    delta = {}
    for rel in sorted(UI_FILES):
        now = after["files"].get(rel, {}).get("sha256")
        ref = (ref51.get("files") or {}).get(rel, {}).get("sha256")
        delta[rel] = {"s51Accepted": ref, "s52Source": now, "deltaOk": bool(now and ref and now != ref)}
    delta_ok = all(entry["deltaOk"] for entry in delta.values())
    if not delta_ok:
        unexpected.append({"phase": "delta", "file": "ui sources",
                           "issue": "an S-52 UI source is byte-identical to the accepted S-51 source",
                           "detail": delta})

    hist_ok = before["history"] == freeze["history"] == after["history"]
    if not hist_ok:
        unexpected.append({"phase": "history", "file": "history/",
                           "issue": "the history store moved during this node",
                           "before": before["history"], "freeze": freeze["history"], "after": after["history"]})

    # The freeze snapshot is only meaningful if it matches the sources that are
    # actually inside the staged artifact. s52_embed_verify.py independently
    # proves the current worktree sources are byte-exact in the artifact, so
    # requiring freeze == worktree ties the freeze to the real build inputs.
    import hashlib

    def sha256_of(rel):
        digest = hashlib.sha256()
        with (ROOT / rel).open("rb") as fh:
            for block in iter(lambda: fh.read(1 << 20), b""):
                digest.update(block)
        return digest.hexdigest().upper()

    worktree_match = {}
    for rel in sorted(UI_FILES):
        current = sha256_of(rel)
        snap = freeze["files"].get(rel, {}).get("sha256")
        worktree_match[rel] = {"freeze": snap, "worktree": current, "match": snap == current}
    worktree_ok = all(entry["match"] for entry in worktree_match.values())
    if not worktree_ok:
        unexpected.append({"phase": "freeze", "file": "ui sources",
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
        "frozenSourcesUnchanged": sorted(rel for rel, _, _ in edit_moved if rel in UI_FILES),
        "protectedStableCount": sum(1 for rel in after["files"] if rel not in UI_FILES),
        "sourceDeltaVsS51": delta,
        "sourceDeltaOk": delta_ok,
        "freezeMatchesWorktree": worktree_match,
        "freezeMatchesWorktreeOk": worktree_ok,
        "freezeNote": ("the freeze snapshot is captured after the final source edit; "
                       "s52_embed_verify.py independently proves those exact bytes are embedded "
                       "in the staged artifact, so the freeze IS the build input set"),
        "historyEqual": hist_ok,
        "history": {"before": before["history"], "freeze": freeze["history"], "after": after["history"]},
        "unexpected": unexpected,
        "verdict": verdict,
    }
    (OUT_DIR / "protection_compare.json").write_text(json.dumps(report, indent=1), encoding="utf-8")
    print(json.dumps({k: report[k] for k in
                      ("editWindowChanged", "buildWindowChanged", "externalLoopChanged",
                       "frozenSourcesUnchanged", "sourceDeltaOk", "freezeMatchesWorktreeOk",
                       "historyEqual", "verdict")}, indent=1))
    if unexpected:
        print(json.dumps(unexpected, indent=1)[:3000])
    return 0 if verdict == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
