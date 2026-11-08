"""G-01 repair: replace directory-only evidence entries with real literal files.

Owner audit design/AUDIT_S70_S16_S73_VISUAL_2026-10-06.md, full-tool section,
repair-sequence step 2: "Normalise the fourteen evidence entries to real files;
preserve receipts and history."

Eleven DONE nodes still carry a single `views/audit/sNN/` DIRECTORY entry. The
loop verifier tests `os.path.isfile` on every evidence entry, so each of those
nodes fails its own DONE contract and would be demoted by --verify.

Contract:
  * load and save through design/spec_loop.py's own functions — never a raw json
    round-trip from a different writer;
  * only `evidence` arrays may change. Node ids, statuses, deps, notes, tests and
    the _meta block must be byte-identical before and after;
  * existing real paths are PRESERVED, never replaced or reordered. The
    directory entry is removed only when at least one concrete file replaces it;
  * every inserted path must already exist on disk, checked before the write.

    python tools/fix_g01_evidence_paths.py --dry-run
    python tools/fix_g01_evidence_paths.py --apply
"""
from __future__ import annotations

import argparse
import io
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "design"))
import spec_loop  # noqa: E402  (design/spec_loop.py — the canonical writer)

# node id -> concrete files that replace that node's directory-only entry.
# Every path below was checked to exist; each one is the cold-review report /
# console / protection verdict that actually carries the node's pass claim.
REPLACEMENTS = {
    "S-38": [
        "views/audit/s38/s38_quant_cold_review_report.json",
        "views/audit/s38/s38_quant_cold_review_console_20261004.txt",
        "views/audit/s38/s38_quant_conservation_console_20261004.txt",
    ],
    "S-47": [
        "views/audit/s47/s47_cold_review_report.json",
        "views/audit/s47/s47_cold_review_console_20261004.txt",
        "views/audit/s47/postflight_hashes_after.txt",
    ],
    "S-60": [
        "views/audit/s60/s60_cold_review_report.json",
        "views/audit/s60/s60_cold_review_console_20261004.txt",
        "views/audit/s60/protection_compare.json",
    ],
    "S-61": [
        "views/audit/s61/s61_cold_review_report.json",
        "views/audit/s61/s61_cold_review_console_20261004.txt",
        "views/audit/s61/protection_compare.json",
    ],
    "S-62": [
        "views/audit/s62/s62_cold_review_report.json",
        "views/audit/s62/s62_cold_review_console_20261005.txt",
        "views/audit/s62/protection_compare.json",
    ],
    "S-63": [
        "views/audit/s63/s63_cold_review_report.json",
        "views/audit/s63/s63_cold_review_console_20261005.txt",
        "views/audit/s63/protection_compare.json",
    ],
    "S-64": [
        "views/audit/s64/s64_cold_review_report.json",
        "views/audit/s64/s64_cold_review_console_20261005.txt",
        "views/audit/s64/protection_compare.json",
    ],
    "S-66": [
        "views/audit/s66/s66_test_console_20261004.txt",
        "views/audit/s66/s66_demo_console_20261004.txt",
    ],
    "S-67": [
        "views/audit/s67/s67_cold_review_report.json",
        "views/audit/s67/s67_cold_review_console_20261005.txt",
        "views/audit/s67/protection_verdict.json",
    ],
    "S-68": [
        "views/audit/s68/s68_cold_review_report.json",
        "views/audit/s68/s68_cold_review_console_20261005.txt",
        "views/audit/s68/protection_verdict.json",
    ],
    "S-69": [
        "views/audit/s69/s69_test_console_20261005.txt",
        "views/audit/s69/s69_demo_console_20261005.txt",
        "views/audit/s69/s69_sample_console_20261005.txt",
    ],
}

# An evidence entry is a directory entry when it names a directory on disk.
SKIP_KEYS = ("status", "title", "deps", "phase", "spec_ref", "note", "test",
             "attempts", "stalls", "owner_gate", "pick_priority", "acceptance",
             "done_condition")


def plan(graph: dict) -> list[tuple[str, str, list[str]]]:
    """Return (node_id, dropped_entry, inserted_paths) for every change."""
    out = []
    for node_id in sorted(REPLACEMENTS):
        row = spec_loop._nodes(graph).get(node_id)
        if row is None:
            raise SystemExit("unknown node %s" % node_id)
        ev = list(row.get("evidence") or [])
        for entry in ev:
            p = REPO / entry
            if entry.endswith("/") or p.is_dir():
                out.append((node_id, entry, list(REPLACEMENTS[node_id])))
                break
    return out


def apply_plan(graph: dict, changes) -> None:
    rows = spec_loop._nodes(graph)
    for node_id, dropped, inserted in changes:
        ev = rows[node_id]["evidence"]
        ev.remove(dropped)
        for rel in inserted:
            if rel not in ev:
                ev.append(rel)


def _strip_non_evidence(graph: dict) -> dict:
    """Everything the repair must NOT change, as a comparable structure."""
    return {
        "ids": sorted(n["id"] for n in graph["nodes"]),
        "status": {n["id"]: n.get("status") for n in graph["nodes"]},
        "deps": {n["id"]: n.get("deps") for n in graph["nodes"]},
        "title": {n["id"]: n.get("title") for n in graph["nodes"]},
        "note": {n["id"]: n.get("note") for n in graph["nodes"]},
        "test": {n["id"]: n.get("test") for n in graph["nodes"]},
        "other": {n["id"]: {k: v for k, v in n.items()
                            if k not in SKIP_KEYS and k != "evidence"}
                  for n in graph["nodes"]},
        "meta": graph["_meta"],
    }


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="G-01 evidence-path normaliser")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--apply", action="store_true")
    args = ap.parse_args(argv)
    if args.dry_run == args.apply:
        ap.error("choose exactly one of --dry-run / --apply")

    graph = spec_loop.load_graph()

    # SAFETY 1: a no-op save must be byte-identical, i.e. the file on disk is
    # already in spec_loop.py's own format. If it is not, a save would rewrite
    # unrelated formatting and this tool must refuse.
    original = io.open(spec_loop.GRAPH, encoding="utf-8").read()
    rendered = json.dumps(graph, indent=2, ensure_ascii=False) + "\n"
    if rendered != original:
        print("REFUSED: the graph on disk is not byte-identical to spec_loop's "
              "own rendering; saving would rewrite unrelated formatting")
        print("  on-disk bytes   : %d" % len(original))
        print("  spec_loop render : %d" % len(rendered))
        return 2

    changes = plan(graph)
    if not changes:
        print("nothing to repair — no directory-only evidence entries remain")
        return 0

    # SAFETY 2: every inserted path must already exist.
    missing = [rel for _, _, ins in changes for rel in ins
               if not (REPO / rel).is_file()]
    if missing:
        print("REFUSED: replacement paths that do not exist:")
        for rel in missing:
            print("  " + rel)
        return 2

    print("%-7s %-28s -> %s" % ("NODE", "DROPPED", "INSERTED"))
    for node_id, dropped, inserted in changes:
        print("%-7s %-28s -> %d real file(s)" % (node_id, dropped, len(inserted)))
        for rel in inserted:
            print("            %s" % rel)

    if args.dry_run:
        print("\nDRY RUN — nothing written")
        return 0

    before_shape = _strip_non_evidence(graph)
    apply_plan(graph, changes)

    # SAFETY 3: prove nothing but evidence moved.
    after_shape = _strip_non_evidence(graph)
    if before_shape != after_shape:
        print("REFUSED: a non-evidence field changed; aborting before save")
        return 2

    spec_loop.save_graph(graph)

    # SAFETY 4: re-read from disk and re-check both invariants.
    reloaded = spec_loop.load_graph()
    if _strip_non_evidence(reloaded) != before_shape:
        print("FAILED: post-write verification found a non-evidence change")
        return 3
    still_bad = []
    for n in reloaded["nodes"]:
        if n.get("status") != "DONE":
            continue
        for rel in n.get("evidence") or []:
            if not (REPO / rel).is_file():
                still_bad.append("%s: %s" % (n["id"], rel))
    if still_bad:
        print("FAILED: DONE nodes still carry non-file evidence:")
        for line in still_bad:
            print("  " + line)
        return 3

    done = sum(1 for n in reloaded["nodes"] if n.get("status") == "DONE")
    print("\nAPPLIED — %d nodes repaired; %d DONE nodes, every evidence entry "
          "is now an existing file" % (len(changes), done))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())