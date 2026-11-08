#!/usr/bin/env python
"""tools/test_s20_corporate_actions_circuits.py - build-graph node S-20 check harness.

Stdlib only. Two layers:

1. Unit tests of the pure circuit-rule functions in tools/s20_circuit_rules.py
   (synthetic bars; no numpy/pyarrow needed).
2. Independent re-derivation of the recorded S-20 outputs from their own
   numbers (counts, partitions, known episodes, contradictions retained) +
   no-promotion / no-silent-unadjusted statement checks.

Negative controls (prove the gate can fail):
    python tools/test_s20_corporate_actions_circuits.py --quarantine <tampered.json>
    python tools/test_s20_corporate_actions_circuits.py --circuit <tampered.json>

Exit code 0 = ALL PASS, 1 = FAIL. Bootstrap draws / parquet scans are NOT
re-drawn here (stdlib only; the engines are the place for that) - stated, not
hidden. Run:
    python tools/test_s20_corporate_actions_circuits.py
"""
from __future__ import annotations

import argparse
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import s20_circuit_rules as R  # noqa: E402  (stdlib-only module import)

QUARANTINE = os.path.join(ROOT, "design", "data", "S20_CORP_ACTION_QUARANTINE_2026-10-04.json")
CIRCUIT = os.path.join(ROOT, "design", "data", "S20_CIRCUIT_BZ_2026-10-04.json")

CHECKS = []


def check(name, ok, detail=""):
    CHECKS.append((name, bool(ok), str(detail)))
    print(f"  [{'PASS' if ok else 'FAIL'}] {name}" + (f"  -- {detail}" if detail and not ok else ""))


def bar(o, h, l, c=None):
    return {"o": o, "h": h, "l": l, "c": c if c is not None else (o + h + l) / 3.0}


def unit_tests():
    print("unit tests: pure rule functions")
    # is_locked
    check("is_locked(h==l)", R.is_locked(10.0, 10.0))
    check("is_locked(h>l) False", not R.is_locked(10.0, 9.5))
    check("is_locked(None) False", not R.is_locked(None, 5.0) and not R.is_locked(5.0, None))
    # bz_excluded
    check("bz_excluded('BZ')", R.bz_excluded("BZ"))
    check("bz_excluded('bz')", R.bz_excluded("bz"))
    check("bz_excluded('BE'/'EQ'/None) False",
          not R.bz_excluded("BE") and not R.bz_excluded("EQ") and not R.bz_excluded(None))
    # roll: locked at/below stop -> next open
    bars = [bar(100, 100, 100), bar(101, 102, 100.5), bar(103, 104, 102)]
    res = R.roll_locked_exit(bars, 0, 100.0)
    check("roll: locked at stop -> next open", res["rolled"] and res["new_exit"] == 101.0
          and res["sessions_delayed"] == 1, json.dumps(res))
    # roll: locked ABOVE stop -> rule not applied
    res = R.roll_locked_exit([bar(120, 120, 120), bar(121, 122, 119)], 0, 100.0)
    check("roll: locked above stop -> no roll", (not res["rule_applied"]) and (not res["rolled"]),
          json.dumps(res))
    # roll: non-locked exit bar -> no roll
    res = R.roll_locked_exit([bar(99, 101, 98), bar(100, 102, 99)], 0, 100.0)
    check("roll: non-locked bar -> no roll", (not res["rule_applied"]) and (not res["rolled"]),
          json.dumps(res))
    # roll: consecutive locked bars skipped
    bars = [bar(100, 100, 100), bar(99, 99, 99), bar(98, 98, 98), bar(97, 98, 96.5)]
    res = R.roll_locked_exit(bars, 0, 100.0)
    check("roll: consecutive locks skipped to 3rd open",
          res["rolled"] and res["new_exit"] == 97.0 and res["sessions_delayed"] == 3,
          json.dumps(res))
    # roll: horizon exhausted -> censored
    bars = [bar(100, 100, 100)] + [bar(99, 99, 99)] * 3
    res = R.roll_locked_exit(bars, 0, 100.0, horizon=2)
    check("roll: horizon exhausted -> censored", res["rule_applied"] and res["censored"]
          and res["new_exit"] is None, json.dumps(res))
    # roll: None open on the first tradable candidate -> continue forward
    bars = [bar(100, 100, 100), {"o": None, "h": 101, "l": 100.2}, bar(102, 103, 101)]
    res = R.roll_locked_exit(bars, 0, 100.0)
    check("roll: None open skipped", res["rolled"] and res["new_exit"] == 102.0
          and res["sessions_delayed"] == 2, json.dumps(res))
    # roll: locked-at-stop first subsequent bar is NOT tradable even if above? (below-stop lock)
    bars = [bar(100, 100, 100), bar(99.5, 99.5, 99.5), bar(101, 102, 100)]
    res = R.roll_locked_exit(bars, 0, 100.0)
    check("roll: below-stop lock skipped", res["rolled"] and res["new_exit"] == 101.0
          and res["sessions_delayed"] == 2, json.dumps(res))


def quarantine_checks(q):
    print("quarantine artifact checks")
    check("branch == quarantine", q.get("branch_taken") == "quarantine")
    check("adjustment_applied False / quarantine_applied True",
          q.get("adjustment_applied") is False and q.get("quarantine_applied") is True)
    sv = q.get("spot_verification", {})
    check("spot verdict FAIL with reasons", sv.get("verdict") == "FAIL"
          and len(sv.get("fail_reasons", [])) >= 1, json.dumps(sv.get("fail_reasons"))[:200])
    check("fetch explained 0/6 known episodes",
          sv.get("known_episodes_explained_by_fetch") == "0/6")
    ke = sv.get("known_episodes", [])
    check("6 known episodes all detected in scan",
          len(ke) == 6 and all(k.get("detected_in_panel_scan") for k in ke))
    log = q.get("quarantine", {}).get("per_action_log", [])
    check("per-action log length == events_total",
          len(log) == q.get("quarantine", {}).get("events_total") == 2523,
          f"len={len(log)}")
    check("every event has a non-null +/-60-session window",
          all(e.get("window_start") and e.get("window_end") and e.get("window_sessions", 0) > 0
              for e in log))
    infy = [e for e in log if e["sym"] == "INFY" and e["date"] == "2018-09-04"]
    check("INFY 2018-09-04 detected with ~-49.7% drop",
          len(infy) == 1 and abs(infy[0]["drop_pct"] + 0.496601) < 0.001
          and infy[0]["window_sessions"] == 121, json.dumps(infy[:1])[:200])
    t = q.get("quarantine", {}).get("totals", {})
    s_sum = sum(e.get("signals_excluded", 0) for e in log)
    check("signal exclusions: 0 < union <= per-event sum",
          0 < t.get("signals_excluded", 0) <= s_sum,
          f"union={t.get('signals_excluded')} sum={s_sum}")
    check("spanning crosscheck: per-event sum == total",
          sum(e.get("trades_spanning_e2", 0) for e in log) == t.get("trades_spanning_e2"))
    check("counts present (rows 250530 / filled 68537 / netKEEP 2345)",
          t.get("trades_excluded_rows") == 250530 and t.get("trades_excluded_filled") == 68537
          and t.get("trades_excluded_net_keep_val") == 2345, json.dumps(t))
    check("events_le_45pct == log count of <=-45% events",
          q["quarantine"].get("events_le_45pct") == sum(1 for e in log if e["drop_pct"] <= -0.45))
    check("contradiction recorded: measured 2523 vs audit 2343 both present",
          q["quarantine"]["audit_crosscheck"].get("measured_suspect_rows") == 2523
          and q["quarantine"]["audit_crosscheck"].get("audit_suspect_rows") == 2343)
    check("no-silent-unadjusted + no-promotion statements present",
          "never_silent_unadjusted" in q and "no_promotion" in q)
    check("fetch raw + log recorded",
          q["fetch_attempt"].get("entries") == 7 and q["fetch_attempt"].get("raw_file"))


def circuit_checks(c):
    print("circuit/BZ artifact checks")
    im = c.get("impact_sample", {})
    check("E2 stop population == 110660", im.get("n_e2_stop_exits") == 110660)
    check("exit-bar check: 0 mismatches over 110660",
          im.get("n_exit_bars_checked") == 110660 and im.get("exit_check_mismatches") == 0)
    check("locked == 9075 (audit 9181)", im.get("n_locked") == 9075)
    check("plan-stop split partitions locked",
          im.get("n_locked_plan_stop_subset", 0) + im.get("n_locked_above_plan_stop", 0) == 9075
          and im.get("n_locked_plan_stop_subset") == 5541 and im.get("n_locked_above_plan_stop") == 3534)
    ro = im.get("rolled", {})
    check("rolled + censored == locked",
          ro.get("n_rolled", 0) + ro.get("n_censored", 0) == 9075,
          json.dumps(ro))
    check("rolled 9014 / censored 61", ro.get("n_rolled") == 9014 and ro.get("n_censored") == 61)
    check("roll makes the sample worse (delta < 0)",
          ro.get("mean_rolled_net_r") is not None and ro.get("mean_recorded_net_r") is not None
          and ro["mean_rolled_net_r"] < ro["mean_recorded_net_r"],
          f"{ro.get('mean_recorded_net_r')} -> {ro.get('mean_rolled_net_r')}")
    bz = c.get("bz_exclusion", {})
    sc = bz.get("series_counts_filled_trades", {})
    check("series join complete: EQ+BE+BZ == filled",
          sc.get("EQ", 0) + sc.get("BE", 0) + sc.get("BZ", 0) == bz.get("n_filled_trades") == 6030710,
          json.dumps(sc))
    check("BZ excluded == 38311 (audit 38367)",
          bz.get("bz_excluded_filled_trades") == 38311 and sc.get("BZ") == 38311)
    check("BE kept 417298 (audit 419664)", sc.get("BE") == 417298)
    rule = c.get("rule", {})
    check("rule quotes the audit's roll + BZ sentences",
          "roll the exit to the next tradable open" in rule.get("quote", "")
          and "Exclude the BZ series" in rule.get("quote", ""))
    check("trade_sim not touched / no promotion",
          rule.get("trade_sim_touched") is False and "no_promotion" in c)
    check("contradiction recorded (master 11.3 vs F8)",
          "contradiction_recorded" in rule)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--quarantine", default=QUARANTINE)
    ap.add_argument("--circuit", default=CIRCUIT)
    args = ap.parse_args()

    unit_tests()
    with open(args.quarantine, encoding="utf-8") as fh:
        q = json.load(fh)
    quarantine_checks(q)
    with open(args.circuit, encoding="utf-8") as fh:
        c = json.load(fh)
    circuit_checks(c)

    n_pass = sum(1 for _, ok, _ in CHECKS if ok)
    n_total = len(CHECKS)
    print("=" * 70)
    if n_pass == n_total:
        print(f"ALL PASS {n_pass}/{n_total}")
        return 0
    print(f"FAIL {n_pass}/{n_total}")
    for name, ok, detail in CHECKS:
        if not ok:
            print(f"  FAILED: {name}  -- {detail}")
    return 1


if __name__ == "__main__":
    sys.exit(main())
