# tools/v07_ledger_detector_fixture.py - V07: negative fixtures for the promotion validator.
#
#   py tools/v07_ledger_detector_fixture.py
#
# Proves validate_entries() catches every bad promotion pattern (the detector must be able
# to FAIL, or it is not a check): illegal state, regression, APPROVED without criteria,
# overlapping validation windows, and a legal clean baseline with zero problems.
# Emits design/data/v07_detector_fixture_report.json; exit 0 only if all detections hold.
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

ATTR = "attr-satmaps-v07-detector-fixtures-20260920-122"
OUT = os.path.join(ROOT, "design", "data", "v07_detector_fixture_report.json")

from experiment_ledger import validate_entries  # noqa: E402


def prom(eid, to, criteria=None, vstart=None, vend=None):
    e = {"experiment_id": eid, "event": "promotion", "to": to}
    if criteria:
        e["criteria_ref"] = criteria
    if vstart:
        e["validation_start"], e["validation_end"] = vstart, vend
    return e


def main():
    results = {}

    # legal baseline: no problems
    clean = [prom("E1", "APPROVED", criteria="frozen-protocol-criteria"),
             prom("E2", "INSUFFICIENT")]
    p = validate_entries(clean)
    results["legal_baseline_zero_problems"] = len(p) == 0

    # illegal promotion state
    bad_state = [prom("E1", "MAYBE")]
    p = validate_entries(bad_state)
    results["illegal_state_detected"] = any("MAYBE" in x for x in p)

    # regression: APPROVED -> INSUFFICIENT -> APPROVED is a regression chain
    regress = [prom("E1", "APPROVED", criteria="c"), prom("E1", "INSUFFICIENT"), prom("E1", "APPROVED", criteria="c2")]
    p = validate_entries(regress)
    results["state_regression_detected"] = any("regression" in x for x in p)

    # APPROVED without criteria reference
    nocrit = [prom("E1", "APPROVED")]
    p = validate_entries(nocrit)
    results["approved_without_criteria_detected"] = any("criteria" in x for x in p)

    # overlapping validation windows between two experiments
    overlap = [prom("A", "APPROVED", criteria="c"), prom("B", "APPROVED", criteria="c")]
    overlap[0]["validation_start"], overlap[0]["validation_end"] = "2026-01-01", "2026-03-01"
    overlap[1]["validation_start"], overlap[1]["validation_end"] = "2026-02-01", "2026-04-01"
    p = validate_entries(overlap)
    results["overlapping_validation_windows_detected"] = any("overlap" in x for x in p)

    # non-overlapping windows: no problem
    sep = [prom("A", "APPROVED", criteria="c"), prom("B", "APPROVED", criteria="c")]
    sep[0]["validation_start"], sep[0]["validation_end"] = "2026-01-01", "2026-02-01"
    sep[1]["validation_start"], sep[1]["validation_end"] = "2026-03-01", "2026-04-01"
    p = validate_entries(sep)
    results["non_overlapping_windows_clean"] = len(p) == 0

    ok = all(results.values())
    report = {"attribution_id": ATTR, "checks": results, "pass": ok,
              "note": "negative fixtures: the promotion validator must catch every bad "
                      "pattern, or it is not a check"}
    with open(OUT, 'w', encoding='utf-8') as f:
        f.write(json.dumps(report, indent=1, ensure_ascii=False, default=str) + "\n")
    print(ATTR)
    print("  checks:", json.dumps(results))
    print("  PASS" if ok else "  FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
