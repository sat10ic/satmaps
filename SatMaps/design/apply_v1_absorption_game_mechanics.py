# -*- coding: utf-8 -*-
"""Close the v1-absorption gap of the game-mechanics graph adaptation.

Attribution-ID: attr-satmaps-graph-adaptation-closeout-20260919-073

The mechanics adaptation (attr-satmaps-graph-game-mechanics-20260919-069) folded the game
verbs, the two-phase turn, scarcity and the honest states into build_graph_v2, but left the
`legacy_absorption` map without the v1 nodes that ALREADY implement the detectors those
mechanics must read. Owner direction for this adaptation: "most future graph nodes can easily
be adapted from v1" - the rubric's test 8 (one engine) is exactly this. Each row below cites a
real DONE node in design/build_graph.json so a v2 node inherits the rule instead of planning a
second implementation of it.

Idempotent: re-running makes no further change. Run
`py design/build_graph.py --sync` afterwards, then
`py -m unittest discover -s design -p "test_build_graph.py"` from the SatMaps dir.
"""
from __future__ import annotations

import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
GRAPH = HERE / "build_graph_v2.json"
ATTR = "attr-satmaps-graph-adaptation-closeout-20260919-073"

ROWS = [
    {
        "legacy_id": "G47",
        "disposition": "absorbed",
        "v2_nodes": ["V13"],
        "reason": "A cracked card (game mechanics S4) is the wide-base gate made visible on the card face; the gate itself is unchanged, so V13 reads G47's wideBase verdict instead of deriving a second one.",
    },
    {
        "legacy_id": "G61",
        "disposition": "absorbed",
        "v2_nodes": ["V13", "V26"],
        "reason": "Scenario D3's `young: n/200 sessions` badge is the dynamic young-base rule surfaced; young stays its own state and is never merged into pass or fail.",
    },
    {
        "legacy_id": "G4",
        "disposition": "absorbed",
        "v2_nodes": ["V16"],
        "reason": "S5's gap-through refusal and scenario E3's `realistic fill = open, not pivot` restate R at the open price on the same no-chase rule; one fill ladder, no second implementation.",
    },
    {
        "legacy_id": "G5",
        "disposition": "absorbed",
        "v2_nodes": ["V26"],
        "reason": "Scenario E4's `locked: no fill possible` inherits the circuit-day volume caveat: rvol is never read at face value on a lock, and locked is never merged with not-triggered.",
    },
    {
        "legacy_id": "G6",
        "disposition": "absorbed",
        "v2_nodes": ["V26"],
        "reason": "Scenario M1's T2T/ASM event marker and X6's exit-blocked state read the circuit-ladder detector (consecutive UC, exit-only), not a new surveillance path.",
    },
    {
        "legacy_id": "G7",
        "disposition": "absorbed",
        "v2_nodes": ["V26"],
        "reason": "Scenario E2's weak-volume trigger and the Fatigued status effect read the delivery-confirmation evidence; no new volume field is invented for the card.",
    },
    {
        "legacy_id": "G8",
        "disposition": "absorbed",
        "v2_nodes": ["V26"],
        "reason": "Scenario D2's `leader in weak group` tag is the divergent-strength badge re-surfaced, neutral, with the industry rank beside it.",
    },
    {
        "legacy_id": "G20",
        "disposition": "absorbed",
        "v2_nodes": ["V26"],
        "reason": "Scenario D1's `led by 2 of 18` disclosure and D7's `theme weakened since <date>` read theme leadership persistence and concentration, not new theme math.",
    },
    {
        "legacy_id": "G10",
        "disposition": "absorbed",
        "v2_nodes": ["V26"],
        "reason": "The unsafe/locked honest-state treatment reads ASM/GSM + block-deal surfacing; a surveillance state is a state of the rules, disclosed, never folded into pass or fail.",
    },
]

SOURCE_TAGS = {
    "V13": "LEGACY G47/G48/G50",
    "V16": "LEGACY G4/G5/G6",
    "V26": "LEGACY G5/G6/G7/G8/G10/G20/G61",
}


def main() -> int:
    g = json.loads(GRAPH.read_text(encoding="utf-8"))
    by_id = {n["id"]: n for n in g["nodes"]}
    report: list[str] = []

    known = {r["legacy_id"] for r in g.get("legacy_absorption", [])}
    for row in ROWS:
        if row["legacy_id"] in known:
            continue
        for vid in row["v2_nodes"]:
            if vid not in by_id:
                raise SystemExit(f"GRAPH-ERROR: absorption row names unknown v2 node {vid}")
        g["legacy_absorption"].append(row)
        report.append(f"legacy_absorption: +{row['legacy_id']} -> {','.join(row['v2_nodes'])}")

    for nid, tag in SOURCE_TAGS.items():
        if tag not in by_id[nid]["sources"]:
            by_id[nid]["sources"].append(tag)
            report.append(f"{nid}: sources += {tag}")

    GRAPH.write_text(json.dumps(g, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")

    print(ATTR)
    if report:
        for line in report:
            print("  " + line)
    else:
        print("  no change (already applied)")
    print(f"absorption rows: {len(g['legacy_absorption'])}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
