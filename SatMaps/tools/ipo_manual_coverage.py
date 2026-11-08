#!/usr/bin/env python3
"""S-48 coverage mapper: maps every enumerated manual unit to an existing helper,
screen and owning node; preserves conflicts/evolution and definition gaps.

Input : design/data/ipo_manual_units.json (from tools/ipo_manual_enum.py)
Output: design/data/ipo_manual_coverage_manifest.json
Run   : py -3.14 tools/ipo_manual_coverage.py
"""
import hashlib
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
UNITS = os.path.join(REPO, "design", "data", "ipo_manual_units.json")
MANIFEST = os.path.join(REPO, "design", "data", "ipo_manual_coverage_manifest.json")

NODES = {
    "S-36": "descriptive Lab map/lifecycle (DONE)",
    "S-37": "predeclared IPO research register (TODO)",
    "S-42": "explanation/diagram registry (DONE)",
    "S-48": "source register + coverage (this node)",
    "S-49": "context + data sufficiency (TODO)",
    "S-50": "age/type + supply evidence (TODO)",
    "S-51": "entry + multi-timeframe checklist (TODO)",
    "S-52": "management + setup-specific exits (TODO)",
    "S-53": "casebook/chart atlas/review template (TODO)",
}
SCREENS = ["Lab", "Detail / Plans", "Casebook (planned)", "Register / docs only"]
HELPERS = ["ipo_radar_pattern", "ipo_radar_supply", "fz_ipo_classify", "ui/js/lab.js",
           "ui/js/app.js (detail/plans)", "tools/ir_case_replay.py", "none yet - register only"]

KEYWORDS = [
    ("S-49", ["demand", "subscription", "premium", "listing", "discount", "oversubs", "float/ownership", "issue size"]),
    ("S-51", ["entry", "breakout", "trigger", "pivot", "inside bar", "coil", "reversal", "reverse", "left-side", "cheat", "follow through"]),
    ("S-52", ["exit", "stop", "hold", "trail", "sell", "reduce", "cut", "management", "profit"]),
    ("S-50", ["supply", "depth", "volume", "absorption", "shakeout", "consolidation", "base age", "base depth", "tighter", "dry"]),
    ("S-53", ["case", "example", "review", "hindsight", "mistake", "failure", "atlas"]),
]


def text_of(u):
    parts = [str(u.get("title", ""))]
    p = u.get("payload") or {}
    for v in p.values():
        if isinstance(v, list):
            parts.extend(str(x) for x in v)
        elif isinstance(v, dict):
            parts.append(json.dumps(v, ensure_ascii=False))
        else:
            parts.append(str(v))
    return " ".join(parts).lower()


def keyword_node(u):
    t = text_of(u)
    for node, kws in KEYWORDS:
        if any(k in t for k in kws):
            return node
    return None


def map_unit(u):
    kind, layer, t = u["kind"], u["layer"], text_of(u)
    node, helper, screen, status = None, "none yet - register only", "Register / docs only", "covered_by_new_node"

    if kind in ("case", "example", "visual"):
        node, screen = "S-53", "Casebook (planned)"
        helper = "tools/ir_case_replay.py"
    elif kind == "section":
        node, screen = "S-49", "Detail / Plans"
        node = keyword_node(u) or node
    elif kind == "concept":
        if layer == "S3":
            node, helper, screen, status = "S-42", "ipo_radar_pattern", "Lab", "covered_by_existing"
        else:
            node, screen = keyword_node(u) or "S-51", "Detail / Plans"
    elif kind == "rule":
        if "S2-RULE-TM" in u["uid"]:
            node, screen = "S-52", "Detail / Plans"
        else:
            node, screen = keyword_node(u) or "S-50", "Detail / Plans"
        helper = "ipo_radar_supply" if node == "S-50" else helper
    elif kind == "term":
        node, helper, screen, status = "S-36", "fz_ipo_classify", "Lab", "covered_by_existing"
    elif kind == "conflict":
        node = keyword_node(u) or "S-48"
        screen = "Register / docs only" if node == "S-48" else "Detail / Plans"
    elif kind == "decision":
        node = keyword_node(u) or "S-49"
        screen = "Detail / Plans"
    elif kind == "structure":
        node, status = "S-48", "register_only"
    elif kind == "instruction":
        node, screen = "S-53", "Casebook (planned)"
    elif kind == "template":
        node, screen = "S-53", "Casebook (planned)"
    elif kind == "class":
        node, status = "S-48", "register_only"

    flags = []
    if any(k in t for k in ("eight week", "eight-week", "8 week")):
        flags.append("eight-week hold (source) kept distinct from undefined eight-week pivot (S-43; DEC-072/073 preserved)")
    if "advanced" in t:
        flags.append("advanced-technique class indicated by source")
    if "phonetic" in t or "as transcribed" in t or "name_as_transcribed" in t:
        flags.append("extraction limit: phonetic/uncertain name (retained as transcribed)")
    if "undefined" in t or "not defined" in t or "not evaluated" in t:
        flags.append("definition gap indicated by source text")
    note = ""
    if kind == "conflict":
        note = "conflict register entry - resolution preserved verbatim from normalized layer"
    if u["uid"] == "NOL-STATUS-06":
        flags.append("advanced discretion - definition_needed marker per source")
        status = "definition_needed"
    return {
        "mapping": {
            "home_helper": helper,
            "home_screen": screen,
            "owning_node": node,
            "status": status,
        },
        "flags": flags,
        "note": note,
    }


def main():
    raw = open(UNITS, encoding="utf-8").read()
    units_doc = json.loads(raw)
    units = units_doc["units"]
    entries = []
    for u in units:
        m = map_unit(u)
        e = dict(u)
        e.update(m)
        entries.append(e)

    status_counts, node_counts, helper_counts = {}, {}, {}
    for e in entries:
        status_counts[e["mapping"]["status"]] = status_counts.get(e["mapping"]["status"], 0) + 1
        node_counts[e["mapping"]["owning_node"]] = node_counts.get(e["mapping"]["owning_node"], 0) + 1
        helper_counts[e["mapping"]["home_helper"]] = helper_counts.get(e["mapping"]["home_helper"], 0) + 1

    doc = {
        "meta": {
            "source_sha256": units_doc["meta"]["source_sha256"],
            "units_json_sha256": hashlib.sha256(raw.encode("utf-8")).hexdigest().upper(),
            "unit_count": len(entries),
            "nodes_used": {k: NODES.get(k, "?") for k in sorted(node_counts)},
            "screens_vocab": SCREENS,
            "helpers_vocab": HELPERS,
            "status_counts": status_counts,
            "node_counts": node_counts,
            "helper_counts": helper_counts,
            "rule": "each enumerated unit appears exactly once; statuses: covered_by_existing | covered_by_new_node | register_only | definition_needed | not_evaluated",
        },
        "entries": entries,
    }
    payload = json.dumps(doc, indent=1, ensure_ascii=False)
    open(MANIFEST, "w", encoding="utf-8", newline="").write(payload)
    print("mapped:", len(entries), "units")
    print("status:", status_counts)
    print("nodes:", node_counts)
    print("helpers:", helper_counts)
    print("manifest sha256:", hashlib.sha256(payload.encode("utf-8")).hexdigest().upper())
    print("written:", MANIFEST)
    return 0


if __name__ == "__main__":
    sys.exit(main())
