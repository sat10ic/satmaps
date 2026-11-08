"""SatMaps V1 spec-completion loop: picker / recorder / verifier.

Contract: design/SPEC_LOOP_CONTRACT_2026-09-29.md
Graph (nodes + status, single source of truth): design/build_graph_spec_v1.json

    python design/spec_loop.py --pick
    python design/spec_loop.py --record S-01 --evidence design/PREFLIGHT_...md --test "..."
    python design/spec_loop.py --brief | --budget | --verify
    python design/spec_loop.py --sync

Exit codes: 0 = picked/progress, 2 = LOOP_EXHAUSTED, 3 = STALL, 4 = VERIFY_FAILED.

Owner-role rule (owner grant 2026-09-29): owner-gated steps are EXECUTED by
adjudicating as the owner would and logging a DEC-nnn entry in
design/AUTONOMOUS_DECISIONS_2026-09-29.md. They are never skipped and never
block a pick. BLOCKED is reserved for external-data waits only.
"""
from __future__ import annotations

import argparse
import io
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

REPO = Path(__file__).resolve().parents[1]          # SatMaps root
GRAPH = REPO / "design" / "build_graph_spec_v1.json"
BOARD = REPO / "design" / "BUILD_GRAPH_SPEC_V1.md"
DECISIONS = "design/AUTONOMOUS_DECISIONS_2026-09-29.md"

SATISFIED = {"DONE"}
SKIP = {"BLOCKED", "DROPPED", "DONE"}


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def load_graph(graph_path: Path = GRAPH) -> dict:
    with io.open(graph_path, encoding="utf-8") as f:
        return json.load(f)


def save_graph(graph: dict, graph_path: Path = GRAPH) -> None:
    with io.open(graph_path, "w", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(graph, indent=2, ensure_ascii=False) + "\n")


def _nodes(graph: dict) -> dict[str, dict]:
    return {n["id"]: n for n in graph["nodes"]}


def _num(node_id: str) -> int:
    m = re.match(r"^S-(\d+)", node_id)
    return int(m.group(1)) if m else 10 ** 9


def _pick_priority(node: dict) -> int:
    """Explicit owner sequence first; legacy nodes keep stable id order."""
    value = node.get("pick_priority", 1000)
    return value if type(value) is int and value >= 0 else 1000


def _unsatisfied(node: dict, state: dict) -> list[str]:
    out = []
    for d in node.get("deps", []):
        st = (state.get(d) or {}).get("status")
        if st not in SATISFIED:
            out.append("%s=%s" % (d, st or "MISSING"))
    return out


def eligible_nodes(graph: dict) -> tuple[list[str], list[dict], list[dict]]:
    state = _nodes(graph)
    eligible, skipped, waiting = [], [], []
    for node_id in sorted(state, key=lambda n: (_pick_priority(state[n]), _num(n))):
        row = state[node_id]
        st = row.get("status")
        if st in ("BLOCKED", "DROPPED"):
            skipped.append({"node": node_id, "status": st,
                            "reason": (row.get("note") or "")[:140]})
            continue
        if st not in ("TODO", "RUNNING"):
            continue
        unsat = _unsatisfied(row, state)
        if unsat:
            waiting.append({"node": node_id, "needs": unsat})
            continue
        eligible.append(node_id)
    eligible.sort(key=lambda n: (_pick_priority(state[n]), _num(n)))
    return eligible, skipped, waiting


def _stall_check(graph: dict, pick: str) -> tuple[bool, str]:
    meta = graph["_meta"]
    hb = meta.setdefault("heartbeat", {})
    if hb.get("last_pick") != pick:
        return False, ""
    row = _nodes(graph)[pick]
    if row.get("attempts", 0) != hb.get("last_pick_attempts", 0):
        return False, ""
    return True, "same pick twice with no recorded progress"


def pick(graph: dict, graph_path: Path = GRAPH) -> tuple[int, str]:
    meta = graph["_meta"]
    hb = meta.setdefault("heartbeat", {})
    if meta.get("round", 0) >= meta.get("max_rounds", 120):
        return 2, ("LOOP_EXHAUSTED\nPICK (none)\n"
                   "NEXT_ACTION: round budget reached (%d). Report and stop."
                   % meta["max_rounds"])
    for _ in range(50):
        eligible, skipped, waiting = eligible_nodes(graph)
        if not eligible:
            lines = ["LOOP_EXHAUSTED", "PICK (none)",
                     "NEXT_ACTION: no agent-doable node remains. List skipped, close out.",
                     "todo_open: %d" % sum(1 for n in _nodes(graph).values()
                                           if n.get("status") in ("TODO", "RUNNING"))]
            if skipped:
                lines.append("skipped_external:")
                lines += ["  %s %s %s" % (r["node"], r["status"], r["reason"]) for r in skipped]
            if waiting:
                lines.append("waiting_deps:")
                lines += ["  %s needs %s" % (r["node"], ", ".join(r["needs"])) for r in waiting]
            return 2, "\n".join(lines)

        choice = eligible[0]
        stalled, why = _stall_check(graph, choice)
        if not stalled:
            break
        row = _nodes(graph)[choice]
        row["stalls"] = row.get("stalls", 0) + 1
        save_graph(graph, graph_path)
        return 3, ("STALL\nPICK %s\nNEXT_ACTION: %s came back with no recorded progress. "
                   "Resume this node and record progress with --record when its done condition is met. "
                   "Use BLOCKED only for a genuine external-data wait, then --pick again. Do not stop."
                   % (choice, choice))

    row = _nodes(graph)[choice]
    row["status"] = "RUNNING"
    row["attempts"] = row.get("attempts", 0) + 1
    meta["round"] = meta.get("round", 0) + 1
    hb["last_pick"] = choice
    hb["last_pick_attempts"] = row["attempts"]
    hb["node"] = choice
    hb["last_pick_at"] = _now()
    save_graph(graph, graph_path)

    lines = ["CONTINUE", "PICK %s" % choice,
             "title: %s" % row.get("title", ""),
             "phase: %s | owner_gate: %s" % (row.get("phase", ""), row.get("owner_gate", False)),
             "acceptance: %s" % row.get("acceptance", ""),
             "done_condition: %s" % row.get("done_condition", ""),
             "round: %d/%d" % (meta["round"], meta.get("max_rounds", 120)),
             "NEXT_ACTION: execute %s now (adjudicate owner gates as owner + log DEC in %s). "
             "Record with --record, then --pick again. Do not ask the owner." % (choice, DECISIONS)]
    if skipped:
        lines.append("skipped_external:")
        lines += ["  %s %s %s" % (r["node"], r["status"], r["reason"]) for r in skipped[:10]]
    if waiting:
        lines.append("waiting_deps:")
        lines += ["  %s needs %s" % (r["node"], ", ".join(r["needs"])) for r in waiting[:10]]
    return 0, "\n".join(lines)


def record(graph: dict, graph_path: Path, node_id: str, evidence: list[str],
           test: Optional[str], note: Optional[str]) -> int:
    state = _nodes(graph)
    if node_id not in state:
        print("unknown node %s" % node_id)
        return 1
    row = state[node_id]
    row["status"] = "DONE"
    if evidence:
        row["evidence"] = evidence
    if test:
        row["test"] = test
    row["stalls"] = 0
    row["note"] = ((row.get("note") or "") + " | recorded %s%s"
                   % (_now(), (" | " + note) if note else ""))[:2000]
    hb = graph["_meta"].setdefault("heartbeat", {})
    hb["last_progress_at"] = _now()
    save_graph(graph, graph_path)
    print("RECORD %s DONE | evidence=%s | test=%s" % (node_id, evidence, test))
    return 0


def verify(graph: dict, graph_path: Path = GRAPH) -> int:
    demoted = []
    for node_id, row in _nodes(graph).items():
        if row.get("status") != "DONE":
            continue
        problems = []
        for rel in row.get("evidence") or []:
            p = REPO / rel
            if not p.exists():
                problems.append("missing artifact %s" % rel)
            elif not p.is_file():
                # G-01 (owner audit 2026-10-06, full-tool acceptance check 1):
                # a DIRECTORY is not evidence. `exists()` let eleven DONE nodes
                # carry a bare `views/audit/sNN/` entry that named a folder
                # rather than the receipt inside it, so the check could never
                # fail on the weakest form of the entry. Evidence must be a
                # concrete file that a reviewer can open.
                problems.append("evidence is a directory, not a file: %s" % rel)
        if not row.get("evidence"):
            problems.append("no evidence path")
        if problems:
            row["status"] = "TODO"
            row["note"] = "%s | VERIFY_FAILED: %s" % (row.get("note", ""), "; ".join(problems))
            demoted.append((node_id, problems))
    if demoted:
        save_graph(graph, graph_path)
        print("VERIFY_FAILED — %d node(s) demoted to TODO:" % len(demoted))
        for node_id, problems in demoted:
            print("  %s: %s" % (node_id, "; ".join(problems)))
        return 4
    print("verify OK — every DONE node has an existing evidence artifact")
    return 0


def brief(graph: dict) -> int:
    meta = graph["_meta"]
    nodes = _nodes(graph)
    eligible, skipped, waiting = eligible_nodes(graph)
    done = [k for k, r in nodes.items() if r.get("status") == "DONE"]
    counts: dict[str, int] = {}
    for r in nodes.values():
        counts[r.get("status", "?")] = counts.get(r.get("status", "?"), 0) + 1
    lines = ["BRIEF — SatMaps spec-completion graph",
             "round %d/%d | %s" % (meta.get("round", 0), meta.get("max_rounds", 120),
                                   " | ".join("%s=%d" % kv for kv in sorted(counts.items()))),
             "next: %s" % (eligible[0] if eligible else "(none — LOOP_EXHAUSTED)")]
    if eligible:
        row = nodes[eligible[0]]
        lines += ["  title: %s" % row.get("title", ""),
                  "  done_condition: %s" % row.get("done_condition", "")]
    if skipped:
        lines.append("skipped_external: " + ", ".join(r["node"] for r in skipped))
    if waiting:
        lines.append("waiting_deps: " + ", ".join(r["node"] for r in waiting))
    lines.append("next command: python design/spec_loop.py --pick")
    print("\n".join(lines))
    return 0


def sync(graph: dict, graph_path: Path = GRAPH) -> int:
    nodes = sorted(_nodes(graph).values(), key=lambda r: _num(r["id"]))
    out = ["# SatMaps V1 spec-completion build graph",
           "",
           "Canonical source: `design/build_graph_spec_v1.json`. Generated by `python design/spec_loop.py --sync`.",
           "Contract: `design/SPEC_LOOP_CONTRACT_2026-09-29.md`. Owner-role grant: `%s`." % DECISIONS,
           "",
           "| ID | Phase | Title | Deps | Gate | Status |",
           "|---|---|---|---|---|---|"]
    for r in nodes:
        out.append("| %s | %s | %s | %s | %s | %s |" % (
            r["id"], r.get("phase", ""), r.get("title", ""),
            ", ".join(r.get("deps", [])) or "—",
            "OWNER" if r.get("owner_gate") else "—",
            r.get("status", "")))
    out.append("")
    io.open(BOARD, "w", encoding="utf-8", newline="\n").write("\n".join(out) + "\n")
    print("synced %s (%d nodes)" % (BOARD.name, len(nodes)))
    return 0


def main(argv: Optional[list[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="SatMaps spec-completion loop")
    ap.add_argument("--pick", action="store_true")
    ap.add_argument("--record")
    ap.add_argument("--evidence", action="append", default=[])
    ap.add_argument("--test")
    ap.add_argument("--note")
    ap.add_argument("--verify", action="store_true")
    ap.add_argument("--brief", action="store_true")
    ap.add_argument("--budget", action="store_true")
    ap.add_argument("--sync", action="store_true")
    args = ap.parse_args(argv)

    graph = load_graph()
    if args.sync:
        return sync(graph)
    if args.record:
        return record(graph, GRAPH, args.record, args.evidence, args.test, args.note)
    if args.verify:
        return verify(graph)
    if args.brief:
        return brief(graph)
    if args.budget:
        meta = graph["_meta"]
        counts: dict[str, int] = {}
        for r in _nodes(graph).values():
            counts[r.get("status", "?")] = counts.get(r.get("status", "?"), 0) + 1
        print("round %d/%d | %s" % (meta.get("round", 0), meta.get("max_rounds", 120),
                                    " | ".join("%s=%d" % kv for kv in sorted(counts.items()))))
        return 0
    if args.pick:
        code, text = pick(graph, GRAPH)
        print(text)
        return code
    ap.print_help()
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
