#!/usr/bin/env python3
"""S-48 IPO manual enumerator: freezes the owner-supplied JSON and produces a
deterministic full semantic-unit enumeration.

Owner source: C:/Users/satta/Downloads/indian_ipo_base_operating_manual_llm_v2_source_faithful.json
SHA256 must equal OWNER_SHA; never re-extracts or paraphrases the source (no duplicate corpus).

Output: design/data/ipo_manual_units.json  (deterministic; stable uid order)
Run:    py -3.14 tools/ipo_manual_enum.py
"""
import hashlib
import json
import os
import sys

OWNER_JSON = "C:/Users/satta/Downloads/indian_ipo_base_operating_manual_llm_v2_source_faithful.json"
OWNER_SHA = "39DAF4E3DBAA7902E43441BBE17A5184AC2B151474CEF717924469E9454F9862"
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
OUT = os.path.join(REPO, "design", "data", "ipo_manual_units.json")

FIDELITY = {
    "case": "SOURCE_OBSERVATION",
    "visual": "SOURCE_OBSERVATION",
    "section": "SOURCE_DERIVED",
    "concept": "SOURCE_DERIVED",
    "rule": "SOURCE_DERIVED",
    "term": "SOURCE_DERIVED",
    "example": "SOURCE_OBSERVATION",
    "conflict": "EDITORIAL_SYNTHESIS",
    "decision": "EDITORIAL_SYNTHESIS",
    "instruction": "EDITORIAL_SYNTHESIS",
    "structure": "EDITORIAL_SYNTHESIS",
    "template": "EDITORIAL_SYNTHESIS",
    "class": "EDITORIAL_SYNTHESIS",
}


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest().upper()


def first_words(text, n=9):
    return " ".join(str(text).split()[:n])


def unit(uid, layer, kind, title, provenance, payload):
    return {
        "uid": uid,
        "layer": layer,
        "kind": kind,
        "title": title,
        "provenance": provenance,
        "fidelity_class": FIDELITY[kind],
        "payload": payload,
    }


def enumerate_units(d):
    units = []
    sf, nol = d["source_faithful_layer"], d["normalized_operating_layer"]

    s1 = sf["S1"]["semantic_extraction"]
    for i, sec in enumerate(s1["sections"], 1):
        units.append(unit("S1-SEC-%02d" % i, "S1", "section", sec["topic"],
                          {"pages": sec.get("pages", []), "source": "S1"}, {"claims": sec.get("claims", [])}))
    for i, case in enumerate(s1["cases"], 1):
        units.append(unit("S1-CASE-%02d" % i, "S1", "case", case.get("symbol", "case-%02d" % i),
                          {"pages": case.get("pages", []), "source": "S1"}, {"facts": case.get("facts", [])}))

    s2 = sf["S2"]["semantic_extraction"]
    for i, rule in enumerate(s2["core_rules"]["setup_rules"], 1):
        units.append(unit("S2-RULE-SETUP-%02d" % i, "S2", "rule", first_words(rule),
                          {"pages": [], "source": "S2"}, {"text": rule}))
    for i, rule in enumerate(s2["core_rules"]["trade_management_rules"], 1):
        units.append(unit("S2-RULE-TM-%02d" % i, "S2", "rule", first_words(rule),
                          {"pages": [], "source": "S2"}, {"text": rule}))
    for i, case in enumerate(s2["cases"], 1):
        units.append(unit("S2-CASE-%02d" % i, "S2", "case", case.get("symbol", "case-%02d" % i),
                          {"pages": case.get("pages", []), "source": "S2"}, {"facts": case.get("facts", [])}))
    for i, evo in enumerate(s2["source_evolution_signals"], 1):
        units.append(unit("S2-EVO-%02d" % i, "S2", "conflict", first_words(evo),
                          {"pages": [], "source": "S2"}, {"text": evo}))

    s3 = sf["S3"]["semantic_extraction"]
    for i, con in enumerate(s3["concepts"], 1):
        units.append(unit("S3-CON-%02d" % i, "S3", "concept", con.get("topic", "concept-%02d" % i),
                          {"lines": con.get("lines", []), "source": "S3"}, {"claims": con.get("claims", [])}))
    for i, ex in enumerate(s3["example_index"], 1):
        units.append(unit("S3-EX-%02d" % i, "S3", "example", ex.get("name_as_transcribed", "example-%02d" % i),
                          {"lines": [], "source": "S3 (phonetic transcript)"}, {"lesson": ex.get("lesson", "")}))

    s4 = sf["S4"]["semantic_extraction"]
    for i, con in enumerate(s4["concepts"], 1):
        units.append(unit("S4-CON-%02d" % i, "S4", "concept", con.get("topic", "concept-%02d" % i),
                          {"anchor": con.get("anchor", ""), "source": "S4 (Hindi transcript)"},
                          {"claims": con.get("claims", [])}))

    s5 = sf["S5"]["semantic_extraction"]
    for i, rule in enumerate(s5["rules"], 1):
        units.append(unit("S5-RULE-%02d" % i, "S5", "rule", first_words(rule),
                          {"pages": [], "source": "S5"}, {"text": rule}))
    for i, vis in enumerate(s5["visual_examples"], 1):
        units.append(unit("S5-VIS-%02d" % i, "S5", "visual", vis.get("symbol", "visual-%02d" % i),
                          {"pages": [vis.get("page")] if vis.get("page") else [], "source": "S5"},
                          {"visual_notes": vis.get("visual_notes", [])}))

    for i, (term, definition) in enumerate(nol["canonical_terms"].items(), 1):
        units.append(unit("NOL-TERM-%02d" % i, "NOL", "term", term,
                          {"source": "normalized_operating_layer"}, {"definition": definition}))
    for i, conf in enumerate(nol["conflict_and_evolution_register"], 1):
        units.append(unit("NOL-CONFLICT-%02d" % i, "NOL", "conflict", conf.get("topic", "conflict-%02d" % i),
                          {"source": "normalized_operating_layer"},
                          {"positions": conf.get("source_positions", []),
                           "resolution": conf.get("operating_resolution", ""),
                           "resolution_type": conf.get("resolution_type", "")}))
    for i, step in enumerate(nol["decision_engine"]["sequence"], 1):
        units.append(unit("NOL-STEP-%02d" % i, "NOL", "decision", step.get("name", "step-%02d" % i),
                          {"source": "decision_engine"},
                          {"questions": step.get("questions", []), "if_missing": step.get("if_missing", "")}))
    for i, ba in enumerate(nol["decision_engine"]["base_age_volume_logic"], 1):
        units.append(unit("NOL-BASEAGE-%02d" % i, "NOL", "decision", first_words(ba.get("base_age", "")),
                          {"source": "decision_engine"}, {"detail": ba}))
    for i, sv in enumerate(nol["decision_engine"]["status_values"], 1):
        units.append(unit("NOL-STATUS-%02d" % i, "NOL", "decision", sv,
                          {"source": "decision_engine"}, {"value": sv}))
    for i, ms in enumerate(nol["manual_structure"], 1):
        units.append(unit("NOL-STRUCT-%02d" % i, "NOL", "structure", ms,
                          {"source": "manual_structure"}, {}))
    for i, p in enumerate(nol["llm_instructions"]["source_priority_rules"], 1):
        units.append(unit("NOL-PRIO-%02d" % i, "NOL", "instruction", first_words(p),
                          {"source": "llm_instructions"}, {"text": p}))
    for i, p in enumerate(nol["llm_instructions"]["controlled_language"], 1):
        units.append(unit("NOL-LANG-%02d" % i, "NOL", "instruction", first_words(p),
                          {"source": "llm_instructions"}, {"text": p}))
    for i, p in enumerate(nol["llm_instructions"]["anti_hindsight"], 1):
        units.append(unit("NOL-AH-%02d" % i, "NOL", "instruction", first_words(p),
                          {"source": "llm_instructions"}, {"text": p}))
    for i, p in enumerate(nol["llm_instructions"]["no_overcompression"], 1):
        units.append(unit("NOL-OVER-%02d" % i, "NOL", "instruction", first_words(p),
                          {"source": "llm_instructions"}, {"text": p}))
    for i, p in enumerate(nol["core_operating_chain"], 1):
        units.append(unit("NOL-CHAIN-%02d" % i, "NOL", "decision", p,
                          {"source": "core_operating_chain"}, {}))
    for i, p in enumerate(nol["output_template_for_stock_analysis"], 1):
        units.append(unit("NOL-OUT-%02d" % i, "NOL", "template", p,
                          {"source": "output_template_for_stock_analysis"}, {}))
    for i, (name, desc) in enumerate(nol["rule_classes"].items(), 1):
        units.append(unit("NOL-CLASS-%02d" % i, "NOL", "class", name,
                          {"source": "rule_classes"}, {"description": desc}))
    return units


def main():
    actual = sha256_file(OWNER_JSON)
    if actual != OWNER_SHA:
        print("SHA MISMATCH - refusing to enumerate")
        print(" expected:", OWNER_SHA)
        print(" actual  :", actual)
        return 1
    d = json.load(open(OWNER_JSON, encoding="utf-8"))
    units = enumerate_units(d)
    uids = [u["uid"] for u in units]
    if len(uids) != len(set(uids)):
        print("DUPLICATE UIDS - refusing to write")
        return 1
    doc = {
        "meta": {
            "source_file": OWNER_JSON,
            "source_sha256": OWNER_SHA,
            "schema_version": d.get("schema_version"),
            "artifact_type": d.get("artifact_type"),
            "unit_count": len(units),
            "layer_counts": {lyr: sum(1 for u in units if u["layer"] == lyr)
                             for lyr in ["S1", "S2", "S3", "S4", "S5", "NOL"]},
            "kind_counts": {k: sum(1 for u in units if u["kind"] == k)
                            for k in sorted({u["kind"] for u in units})},
        },
        "units": units,
    }
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    payload = json.dumps(doc, indent=1, ensure_ascii=False, sort_keys=False)
    open(OUT, "w", encoding="utf-8", newline="").write(payload)
    body_sha = hashlib.sha256(payload.encode("utf-8")).hexdigest().upper()
    print("units:", len(units))
    print("layers:", doc["meta"]["layer_counts"])
    print("kinds:", doc["meta"]["kind_counts"])
    print("units.json sha256:", body_sha)
    print("written:", OUT)
    return 0


if __name__ == "__main__":
    sys.exit(main())
