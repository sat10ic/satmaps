"""G-01: normalise one node's packed evidence string into literal paths,
WITHOUT changing any node status.

Why not `--record`: spec_loop.record() sets status DONE. S-70 is still RUNNING
(the visual gate is open), so recording it would forge an acceptance. This uses
the module's own load_graph/save_graph so the file is written by the canonical
writer, never a raw json round-trip (owner hard rule).

Usage: python tools/fix_s70_evidence_paths.py <node-id>
"""
import io
import os
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, "design"))
import spec_loop  # noqa: E402


def main() -> int:
    node_id = sys.argv[1] if len(sys.argv) > 1 else "S-70"
    graph = spec_loop.load_graph(spec_loop.GRAPH)
    node = spec_loop._nodes(graph)[node_id]

    paths = []
    for entry in node.get("evidence") or []:
        for part in entry.split(";"):
            part = part.strip()
            if part and part not in paths:
                paths.append(part)

    missing = [p for p in paths if not os.path.isfile(os.path.join(REPO, p))]
    if missing:
        print("REFUSING: %d path(s) do not exist:" % len(missing))
        for m in missing:
            print("  MISSING " + m)
        return 1

    before_status = node.get("status")
    node["evidence"] = paths
    assert node.get("status") == before_status, "status must not change"
    spec_loop.save_graph(graph, spec_loop.GRAPH)

    print("NORMALISED %s: 1 packed entry -> %d literal paths" % (node_id, len(paths)))
    print("status untouched: %s" % before_status)
    for p in paths:
        print("  OK " + p)
    return 0


if __name__ == "__main__":
    sys.exit(main())