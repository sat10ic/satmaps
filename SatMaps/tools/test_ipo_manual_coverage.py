#!/usr/bin/env python3
"""S-48 coverage verification. Stdlib only. Run: py -3.14 tools/test_ipo_manual_coverage.py

Independence: the test re-enumerates the owner JSON with its OWN walk (not the
generator's function), then checks units/manifest completeness, schema, provenance,
conflict fixtures and no-silent-change against the source file.
"""
import hashlib
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
OWNER_JSON = "C:/Users/satta/Downloads/indian_ipo_base_operating_manual_llm_v2_source_faithful.json"
OWNER_SHA = "39DAF4E3DBAA7902E43441BBE17A5184AC2B151474CEF717924469E9454F9862"
UNITS = os.path.join(REPO, "design", "data", "ipo_manual_units.json")
MANIFEST = os.path.join(REPO, "design", "data", "ipo_manual_coverage_manifest.json")
GRAPH = os.path.join(REPO, "design", "build_graph_spec_v1.json")

FAILED = []


def check(name, fn):
    try:
        fn()
        print("PASS -", name)
    except Exception as e:  # noqa: BLE001
        FAILED.append(name)
        print("FAIL -", name, "->", repr(e))


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest().upper()


def load():
    units = json.load(open(UNITS, encoding="utf-8"))
    manifest = json.load(open(MANIFEST, encoding="utf-8"))
    owner = json.load(open(OWNER_JSON, encoding="utf-8"))
    return units, manifest, owner


def independent_count(owner):
    """Independent walk of the owner JSON - counts only, deliberately simple."""
    sf, nol = owner["source_faithful_layer"], owner["normalized_operating_layer"]
    n = 0
    n += len(sf["S1"]["semantic_extraction"]["sections"])
    n += len(sf["S1"]["semantic_extraction"]["cases"])
    n += len(sf["S2"]["semantic_extraction"]["core_rules"]["setup_rules"])
    n += len(sf["S2"]["semantic_extraction"]["core_rules"]["trade_management_rules"])
    n += len(sf["S2"]["semantic_extraction"]["cases"])
    n += len(sf["S2"]["semantic_extraction"]["source_evolution_signals"])
    n += len(sf["S3"]["semantic_extraction"]["concepts"])
    n += len(sf["S3"]["semantic_extraction"]["example_index"])
    n += len(sf["S4"]["semantic_extraction"]["concepts"])
    n += len(sf["S5"]["semantic_extraction"]["rules"])
    n += len(sf["S5"]["semantic_extraction"]["visual_examples"])
    n += len(nol["canonical_terms"])
    n += len(nol["conflict_and_evolution_register"])
    n += len(nol["decision_engine"]["sequence"])
    n += len(nol["decision_engine"]["base_age_volume_logic"])
    n += len(nol["decision_engine"]["status_values"])
    n += len(nol["manual_structure"])
    n += len(nol["llm_instructions"]["source_priority_rules"])
    n += len(nol["llm_instructions"]["controlled_language"])
    n += len(nol["llm_instructions"]["anti_hindsight"])
    n += len(nol["llm_instructions"]["no_overcompression"])
    n += len(nol["core_operating_chain"])
    n += len(nol["output_template_for_stock_analysis"])
    n += len(nol["rule_classes"])
    return n


def test_source_frozen_hash():
    assert sha256_file(OWNER_JSON) == OWNER_SHA


def test_independent_count_matches():
    units, _, owner = load()
    n = independent_count(owner)
    assert units["meta"]["unit_count"] == n, (units["meta"]["unit_count"], n)
    assert len(units["units"]) == n


def test_completeness_no_orphans():
    units, manifest, _ = load()
    uids = [u["uid"] for u in units["units"]]
    muids = [e["uid"] for e in manifest["entries"]]
    assert len(uids) == len(set(uids)), "duplicate uids in units"
    assert len(muids) == len(set(muids)), "duplicate uids in manifest"
    assert set(uids) == set(muids), "manifest/units mismatch"


def test_deterministic_regeneration():
    units, _, _ = load()
    sys.path.insert(0, HERE)
    import ipo_manual_enum
    owner = json.load(open(OWNER_JSON, encoding="utf-8"))
    a = json.dumps(ipo_manual_enum.enumerate_units(owner), ensure_ascii=False)
    b = json.dumps(ipo_manual_enum.enumerate_units(owner), ensure_ascii=False)
    assert a == b, "enumeration not deterministic"
    on_disk = json.dumps(units["units"], ensure_ascii=False)
    assert a == on_disk, "units.json stale versus current enumerator"


def test_schema_and_real_nodes():
    _, manifest, _ = load()
    graph = json.load(open(GRAPH, encoding="utf-8"))
    node_ids = {n["id"] for n in graph["nodes"]}
    statuses = {"covered_by_existing", "covered_by_new_node", "register_only", "definition_needed", "not_evaluated"}
    classes = {"SOURCE_DERIVED", "SOURCE_OBSERVATION", "EDITORIAL_SYNTHESIS", "ADVANCED_TECHNIQUE"}
    for e in manifest["entries"]:
        m = e["mapping"]
        assert m["owning_node"] in node_ids, "unknown node " + str(m["owning_node"]) + " for " + e["uid"]
        assert m["status"] in statuses, m["status"]
        assert e["fidelity_class"] in classes, e["fidelity_class"]
        assert isinstance(m["home_helper"], str) and isinstance(m["home_screen"], str)


def test_provenance_retained():
    units, _, _ = load()
    for u in units["units"]:
        p = u.get("provenance") or {}
        assert p, "no provenance for " + u["uid"]
        if u["layer"] in ("S1", "S2", "S5"):
            assert p.get("pages") or "S" in p.get("source", ""), u["uid"]
        if u["layer"] == "S3" and u["kind"] == "concept":
            assert p.get("lines"), u["uid"]
        if u["layer"] == "S4":
            assert p.get("anchor"), u["uid"]


def test_fixture_premium_listing_conflict():
    _, manifest, owner = load()
    reg = owner["normalized_operating_layer"]["conflict_and_evolution_register"]
    topic = "Premium listing requirement"
    src = [r for r in reg if r["topic"] == topic]
    assert src, "fixture topic missing from owner register"
    entry = [e for e in manifest["entries"] if e["kind"] == "conflict" and e["title"] == topic]
    assert entry, "conflict not mapped"
    e = entry[0]
    assert e["payload"]["resolution"] == src[0]["operating_resolution"], "resolution altered"
    assert len(e["payload"]["positions"]) == len(src[0]["source_positions"])


def test_fixture_eight_week_distinction():
    _, manifest, _ = load()
    flagged = [e["uid"] for e in manifest["entries"]
               if any("eight-week hold (source) kept distinct" in f for f in e.get("flags", []))]
    assert flagged, "no eight-week distinction flag present"
    for e in manifest["entries"]:
        if e["uid"] in flagged:
            assert any("S-43" in f for f in e["flags"]), "flag must cite S-43 DEC provenance"


def test_fixture_definition_needed_marker():
    _, manifest, _ = load()
    e = [x for x in manifest["entries"] if x["uid"] == "NOL-STATUS-06"][0]
    assert e["title"] == "ADVANCED_DISCRETION_REQUIRED", e["title"]
    assert e["mapping"]["status"] == "definition_needed", e["mapping"]["status"]


def test_no_silent_change_samples():
    _, manifest, owner = load()
    sf, nol = owner["source_faithful_layer"], owner["normalized_operating_layer"]
    by_id = {e["uid"]: e for e in manifest["entries"]}

    assert by_id["S2-RULE-SETUP-01"]["payload"]["text"] == sf["S2"]["semantic_extraction"]["core_rules"]["setup_rules"][0]
    assert by_id["S3-CON-01"]["payload"]["claims"] == sf["S3"]["semantic_extraction"]["concepts"][0]["claims"]
    assert by_id["S1-CASE-01"]["payload"]["facts"] == sf["S1"]["semantic_extraction"]["cases"][0]["facts"]
    t = nol["conflict_and_evolution_register"][0]["topic"]
    assert by_id["NOL-CONFLICT-01"]["title"] == t


def test_counts_partition():
    units, manifest, _ = load()
    m = manifest["meta"]
    assert sum(m["status_counts"].values()) == m["unit_count"]
    assert sum(m["node_counts"].values()) == m["unit_count"]
    assert units["meta"]["unit_count"] == m["unit_count"]


TESTS = [
    ("owner source sha256 frozen", test_source_frozen_hash),
    ("independent count == manifest count", test_independent_count_matches),
    ("completeness: no orphans/duplicates", test_completeness_no_orphans),
    ("enumeration deterministic + on-disk current", test_deterministic_regeneration),
    ("schema: real node ids, enums valid", test_schema_and_real_nodes),
    ("provenance retained per layer", test_provenance_retained),
    ("fixture: premium-listing conflict preserved", test_fixture_premium_listing_conflict),
    ("fixture: eight-week distinction flagged vs S-43", test_fixture_eight_week_distinction),
    ("fixture: definition-needed marker", test_fixture_definition_needed_marker),
    ("no silent change: verbatim samples", test_no_silent_change_samples),
    ("counts partition", test_counts_partition),
]


def main():
    print("S-48 coverage tests -", len(TESTS), "cases")
    for name, fn in TESTS:
        check(name, fn)
    print("=" * 46)
    print("FAILED:", len(FAILED), "of", len(TESTS))
    for f in FAILED:
        print(" -", f)
    return 1 if FAILED else 0


if __name__ == "__main__":
    sys.exit(main())
