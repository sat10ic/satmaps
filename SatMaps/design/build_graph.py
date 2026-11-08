"""Validate, select, and render the SatMaps build graph.

V2 is the default executable queue. Legacy remains available explicitly.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Iterable

HERE = Path(__file__).resolve().parent
START = "<!-- BOARD:START -->"
END = "<!-- BOARD:END -->"
ALLOWED_STATUSES = {"TODO", "IN_PROGRESS", "BLOCKED", "DONE", "PARKED", "SUPERSEDED", "DROPPED"}
ACTIONABLE_STATUSES = {"TODO"}
SATISFIED_DEP_STATUSES = {"DONE"}


def graph_paths(legacy: bool = False) -> tuple[Path, Path]:
    suffix = "" if legacy else "_v2"
    return HERE / f"build_graph{suffix}.json", HERE / f"BUILD_GRAPH{suffix.upper()}.md"


def load_graph(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def nodes_by_id(graph: dict) -> dict[str, dict]:
    return {node["id"]: node for node in graph["nodes"]}


def validate_graph(graph: dict, legacy: bool = False) -> list[str]:
    errors: list[str] = []
    nodes = graph.get("nodes", [])
    ids = [node.get("id") for node in nodes]
    duplicates = sorted({node_id for node_id in ids if ids.count(node_id) > 1})
    if duplicates:
        errors.append(f"duplicate node ids: {', '.join(duplicates)}")
    known = set(ids)
    indexed = nodes_by_id(graph)
    for node in nodes:
        node_id = node.get("id", "<missing>")
        status = node.get("status")
        valid_status = status in ALLOWED_STATUSES or (
            legacy and isinstance(status, str) and status.startswith("PARKED")
        )
        if not valid_status:
            errors.append(f"{node_id}: invalid status {status!r}")
        for dep in node.get("deps", []):
            if dep not in known:
                errors.append(f"{node_id}: dangling dependency {dep}")

    visiting: set[str] = set()
    visited: set[str] = set()

    def visit(node_id: str, trail: list[str]) -> None:
        if node_id in visiting:
            start = trail.index(node_id)
            errors.append("dependency cycle: " + " -> ".join(trail[start:] + [node_id]))
            return
        if node_id in visited or node_id not in known:
            return
        visiting.add(node_id)
        for dep in indexed[node_id].get("deps", []):
            visit(dep, trail + [node_id])
        visiting.remove(node_id)
        visited.add(node_id)

    for node_id in ids:
        visit(node_id, [])
    if not legacy:
        for item in graph.get("requirement_map", []):
            for node_id in item.get("nodes", []):
                if node_id not in known:
                    errors.append(f"requirement {item.get('id')}: unknown node {node_id}")
        for item in graph.get("legacy_absorption", []):
            for node_id in item.get("v2_nodes", []):
                if node_id not in known:
                    errors.append(f"legacy absorption {item.get('legacy_id')}: unknown node {node_id}")
    return errors


def actionable_nodes(graph: dict) -> list[dict]:
    nodes = nodes_by_id(graph)
    return sorted(
        (
            node
            for node in nodes.values()
            if node["status"] in ACTIONABLE_STATUSES
            and all(nodes[dep]["status"] in SATISFIED_DEP_STATUSES for dep in node.get("deps", []))
        ),
        key=lambda node: (node["priority"], node["id"]),
    )


def unsatisfied_dependencies(graph: dict, node_id: str) -> list[str]:
    nodes = nodes_by_id(graph)
    return [
        dep for dep in nodes[node_id].get("deps", [])
        if nodes[dep]["status"] not in SATISFIED_DEP_STATUSES
    ]


def render_board(graph: dict) -> str:
    lines = [
        "# SatMaps vNext build graph",
        "",
        "Canonical source: `design/build_graph_v2.json`. This file is generated with `python design/build_graph.py --sync`.",
        "",
        START,
        "| ID | Phase | Title | Deps | Status |",
        "|---|---|---|---|---|",
    ]
    ordered = sorted(graph["nodes"], key=lambda item: (item["priority"], item["id"]))
    for node in ordered:
        deps = ", ".join(node.get("deps", [])) or "—"
        lines.append(f"| {node['id']} | {node['phase']} | {node['title']} | {deps} | {node['status']} |")
    lines.extend([END, "", "## Acceptance", ""])
    for node in ordered:
        lines.extend([f"### {node['id']} — {node['title']}", ""])
        acceptance = node.get("acceptance", [])
        if isinstance(acceptance, str):
            acceptance = [acceptance]
        for item in acceptance:
            lines.append(f"- {item}")
        if node.get("decision"):
            lines.append(f"- Decision: {node['decision']}")
        lines.append("")
    lines.extend(["## Audit and requirement coverage", "", "| Requirement | Nodes | Evidence |", "|---|---|---|"])
    for item in graph.get("requirement_map", []):
        lines.append(f"| {item['id']} | {', '.join(item['nodes'])} | {item['evidence']} |")
    lines.extend(["", "## Legacy absorption", "", "| Legacy | Disposition | V2 landing | Reason |", "|---|---|---|---|"])
    for item in graph.get("legacy_absorption", []):
        landing = ", ".join(item.get("v2_nodes", [])) or "—"
        lines.append(f"| {item['legacy_id']} | {item['disposition']} | {landing} | {item['reason']} |")
    lines.extend(["", "## Queue rules", ""])
    for rule in graph.get("queue_rules", []):
        lines.append(f"- {rule}")
    return "\n".join(lines).rstrip() + "\n"


def sync_board(graph: dict, board_path: Path) -> None:
    board_path.write_text(render_board(graph), encoding="utf-8", newline="\n")


def sync_legacy_board(graph: dict, board_path: Path) -> None:
    """Preserve legacy narrative and replace only its generated status table."""
    markdown = board_path.read_text(encoding="utf-8") if board_path.exists() else ""
    lines = ["| ID | Title | Status |", "|---|---|---|"]
    for node in sorted(graph["nodes"], key=lambda item: (item["priority"], item["id"])):
        lines.append(f"| {node['id']} | {node['title']} | {node['status']} |")
    table = START + "\n" + "\n".join(lines) + "\n" + END
    if START in markdown and END in markdown:
        markdown = markdown[: markdown.index(START)] + table + markdown[markdown.index(END) + len(END) :]
    else:
        markdown = markdown.rstrip() + "\n\n" + table + "\n"
    board_path.write_text(markdown, encoding="utf-8", newline="\n")


def parse_args(argv: Iterable[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--legacy", action="store_true", help="operate on build_graph.json/BUILD_GRAPH.md")
    operation = parser.add_mutually_exclusive_group()
    operation.add_argument("--pick", action="store_true", help="print next actionable node (default)")
    operation.add_argument("--show", action="store_true", help="print all nodes")
    operation.add_argument("--sync", action="store_true", help="regenerate Markdown board from JSON")
    operation.add_argument("--mark", nargs=2, metavar=("ID", "STATUS"), help="change status and sync board")
    return parser.parse_args(argv)


def main(argv: Iterable[str] | None = None) -> int:
    args = parse_args(argv)
    graph_path, board_path = graph_paths(args.legacy)
    graph = load_graph(graph_path)
    errors = validate_graph(graph, legacy=args.legacy)
    if errors:
        for error in errors:
            print(f"GRAPH-ERROR: {error}")
        return 3
    nodes = nodes_by_id(graph)
    if args.mark:
        node_id, status = args.mark
        if node_id not in nodes:
            print(f"UNKNOWN-NODE: {node_id}")
            return 4
        if status not in ALLOWED_STATUSES:
            print(f"INVALID-STATUS: {status}; allowed: {', '.join(sorted(ALLOWED_STATUSES))}")
            return 4
        if status in {"DONE", "IN_PROGRESS"}:
            unsatisfied = unsatisfied_dependencies(graph, node_id)
            if unsatisfied:
                print(f"UNSATISFIED-DEPS: {node_id} requires DONE: {', '.join(unsatisfied)}")
                return 5
        nodes[node_id]["status"] = status
        graph_path.write_text(json.dumps(graph, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
        (sync_legacy_board if args.legacy else sync_board)(graph, board_path)
        print(f"marked {node_id} -> {status}; synced {board_path.name}")
        return 0
    if args.sync:
        (sync_legacy_board if args.legacy else sync_board)(graph, board_path)
        print(f"synced {board_path.name} from {graph_path.name}")
        return 0
    if args.show:
        for node in sorted(graph["nodes"], key=lambda item: (item["priority"], item["id"])):
            print(f"{node['status']:10} {node['id']:5} {node['title']}")
        return 0
    candidates = actionable_nodes(graph)
    if not candidates:
        print("LOOP_EXHAUSTED: no actionable TODO node; remaining work is complete, parked, superseded, dropped, or dependency-blocked.")
        return 2
    node = candidates[0]
    print(f"PICK {node['id']}: {node['title']}")
    print(f"  sources: {', '.join(node.get('sources', []))}")
    acceptance = node.get("acceptance", [])
    if isinstance(acceptance, str):
        acceptance = [acceptance]
    for index, item in enumerate(acceptance, 1):
        print(f"  acceptance {index}: {item}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
