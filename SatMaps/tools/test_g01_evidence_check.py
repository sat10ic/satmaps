"""G-01: prove the tightened evidence check can actually fail.

DEC-105's rule applies here too: a check that has never failed has not been
tested. This test injects the exact defect the owner audit found — a DONE node
carrying a DIRECTORY as its evidence — and asserts that design/spec_loop.py's
`verify()` demotes the node. It then injects a genuinely missing file and
asserts the same. Finally it asserts the real graph is clean.

Run:  python tools/test_g01_evidence_check.py
"""
from __future__ import annotations

import copy
import io
import json
import shutil
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "design"))
import spec_loop  # noqa: E402

failures: list[str] = []
passed = 0


def ok(cond: bool, name: str, detail: str = "") -> None:
    global passed
    if cond:
        passed += 1
        print("PASS  %s" % name)
    else:
        failures.append(name)
        print("FAIL  %s %s" % (name, ("- " + detail) if detail else ""))


def run_verify(graph: dict, graph_path: Path) -> tuple[int, dict]:
    """Call verify() against a throwaway graph file, and reload it after."""
    tmp = REPO / "design" / ("_g01_tmp_%s.json" % graph_path.stem)
    try:
        spec_loop.save_graph(graph, tmp)
        code = spec_loop.verify(spec_loop.load_graph(tmp), tmp)
        reloaded = spec_loop.load_graph(tmp)
    finally:
        if tmp.exists():
            tmp.unlink()
    return code, reloaded


def main() -> int:
    graph = spec_loop.load_graph()
    rows = spec_loop._nodes(graph)
    done_ids = [k for k, v in rows.items() if v.get("status") == "DONE"]
    ok(bool(done_ids), "the graph has DONE nodes to test against")

    # 1. THE REAL DEFECT: a directory entry must now be a failure.
    target = done_ids[0]
    victim = copy.deepcopy(graph)
    victim["nodes"] = [copy.deepcopy(n) for n in graph["nodes"]]
    vrow = spec_loop._nodes(victim)[target]
    dir_entry = next((e for e in vrow["evidence"]
                      if (REPO / e).is_dir()), None)
    if dir_entry is None:
        # the graph is already repaired — manufacture the shape from a real dir
        dir_entry = "views/audit/s16/"
        vrow["evidence"] = vrow["evidence"] + [dir_entry]
    code, reloaded = run_verify(victim, spec_loop.GRAPH)
    rrow = spec_loop._nodes(reloaded)[target]
    ok(code == 4, "a directory evidence entry returns VERIFY_FAILED",
       "got exit %d" % code)
    ok(rrow["status"] == "TODO", "the offending node is demoted to TODO",
       "status=%s" % rrow["status"])
    ok("directory, not a file" in (rrow.get("note") or ""),
       "the note names the directory defect",
       (rrow.get("note") or "")[-120:])

    # 2. A genuinely missing file must still be a failure.
    victim2 = copy.deepcopy(graph)
    victim2["nodes"] = [copy.deepcopy(n) for n in graph["nodes"]]
    v2 = spec_loop._nodes(victim2)[target]
    v2["evidence"] = list(v2["evidence"]) + ["design/_g01_does_not_exist.md"]
    code2, reloaded2 = run_verify(victim2, spec_loop.GRAPH)
    ok(code2 == 4, "a missing evidence file returns VERIFY_FAILED",
       "got exit %d" % code2)
    ok("missing artifact" in (spec_loop._nodes(reloaded2)[target].get("note") or ""),
       "the note names the missing artifact")

    # 3. An empty evidence list must still be a failure.
    victim3 = copy.deepcopy(graph)
    victim3["nodes"] = [copy.deepcopy(n) for n in graph["nodes"]]
    spec_loop._nodes(victim3)[target]["evidence"] = []
    code3, _ = run_verify(victim3, spec_loop.GRAPH)
    ok(code3 == 4, "an empty evidence list returns VERIFY_FAILED",
       "got exit %d" % code3)

    # 4. THE REAL GRAPH MUST BE CLEAN — no throwaway copy, the live file.
    code4 = spec_loop.verify(spec_loop.load_graph())
    ok(code4 == 0, "the live graph verifies clean after the G-01 repair",
       "exit %d" % code4)

    # 5. Independently re-check every DONE node's evidence without spec_loop,
    #    so a bug in verify() cannot mask itself.
    bad = []
    for n in graph["nodes"]:
        if n.get("status") != "DONE":
            continue
        if not n.get("evidence"):
            bad.append("%s: no evidence" % n["id"])
        for rel in n["evidence"]:
            if not (REPO / rel).is_file():
                bad.append("%s: %s" % (n["id"], rel))
    ok(not bad, "independent is_file() re-check finds no non-file evidence",
       "; ".join(bad[:5]))

    print("\nG-01 evidence check: %d passed, %d failed" % (passed, len(failures)))
    for f in failures:
        print("  FAIL %s" % f)
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())