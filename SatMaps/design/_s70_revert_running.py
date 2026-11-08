"""Revert S-70 to RUNNING after spec_loop --record forced DONE.

`spec_loop.record()` hardcodes status = "DONE" (design/spec_loop.py:176) with no
keep-running mode. This fire recorded the mechanical V70 evidence, but the owner
audit (design/AUDIT_S70_S16_S73_VISUAL_2026-10-06.md) requires an explicit
composition / spacing / colour judgment before S-70 may be accepted, and that
judgment was NOT made. So the status is put back to RUNNING while the new
evidence, test string and note are kept.

Uses spec_loop's own load_graph/save_graph so the write format matches the
tool of record. Never a raw json round-trip of the graph.

CLI: python design/_s70_revert_running.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import spec_loop  # noqa: E402

NODE = "S-70"
REASON = (
    " | 2026-10-06 10:35 CORRECTION: status reverted DONE -> RUNNING by "
    "design/_s70_revert_running.py. The --record above forced DONE (spec_loop.py:176 "
    "hardcodes it), but the owner audit bars acceptance of S-70 until an explicit "
    "composition/spacing/colour judgment exists, and several states are still "
    "uncaptured on orch17. Evidence, test and note from that record are retained; "
    "only the status was wrong."
)


def main() -> int:
    graph = spec_loop.load_graph()
    row = spec_loop._nodes(graph)[NODE]
    before = row.get("status")
    row["status"] = "RUNNING"
    row["note"] = ((row.get("note") or "") + REASON)[:2000]
    spec_loop.save_graph(graph)
    print("S-70 %s -> %s" % (before, row["status"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
