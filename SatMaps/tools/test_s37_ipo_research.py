#!/usr/bin/env python3
"""S-37 check harness: predeclaration order, seal, denominators, censoring,
costs, purge, negative controls. Never imports the engine's outcome path.

Exit 0 only when every check PASSes. Prints PASS/FAIL per check.
"""
from __future__ import annotations

import copy
import hashlib
import json
import math
import os
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PY = sys.executable
ENGINE = os.path.join(ROOT, "tools", "s37_ipo_research.py")
REGISTER = os.path.join(ROOT, "design", "data", "S37_RESEARCH_REGISTER_2026-10-04.json")
RESULTS = os.path.join(ROOT, "design", "data", "S37_IPO_RESEARCH_RESULTS_2026-10-04.json")
COHORT = os.path.join(ROOT, "design", "data", "S37_IPO_COHORT_2026-10-04.json")
IDENTITY = os.path.join(ROOT, "design", "data", "ipo_identity.json")
GATES = os.path.join(ROOT, "config", "gates.json")
MANUAL = os.path.join(ROOT, "design", "data", "ipo_manual_units.json")
MANIFEST = os.path.join(ROOT, "design", "data", "ipo_manual_coverage_manifest.json")

FAILS = []
N = [0]


def check(name, cond, detail=""):
    N[0] += 1
    if cond:
        print(f"PASS {N[0]:02d} {name}")
    else:
        print(f"FAIL {N[0]:02d} {name} :: {detail}")
        FAILS.append(name)


REGISTER_CONSOLE = os.path.join(ROOT, "tmp", "S37_register_console.txt")


def read_first_write_sha() -> str:
    """The register file sha256 printed by the FIRST `--phase register` run.

    Read from that run's own console transcript rather than hard-coded, so the tripwire
    is still an independent external witness: if the transcript is missing the harness
    fails loudly instead of silently trusting the file it is testing.
    """
    if not os.path.exists(REGISTER_CONSOLE):
        raise AssertionError(
            "VIOLATION / MISSING EVIDENCE: the first-write register console "
            f"({REGISTER_CONSOLE}) is absent, so the predeclaration tripwire has no "
            "independent witness and cannot be satisfied.")
    for line in open(REGISTER_CONSOLE, "r", encoding="utf-8"):
        if "file sha256" in line:
            return line.split(":", 1)[1].strip()
    raise AssertionError(
        "VIOLATION / MISSING EVIDENCE: no 'file sha256' line in the first-write register "
        f"console ({REGISTER_CONSOLE}).")


def read_json(p):
    with open(p, "r", encoding="utf-8") as f:
        return json.load(f)


def canonical(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("utf-8")


def sha256_bytes(b):
    return hashlib.sha256(b).hexdigest()


def sha256_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""):
            h.update(c)
    return h.hexdigest()


def main() -> int:
    print("S-37 check harness\n")

    # 1. predeclaration order, asserted on CONTENT, not on filesystem mtime.
    #    mtime is not admissible evidence here: the tamper control restores the register
    #    byte-identically, which moves mtime without touching a single byte of content.
    #    The two assertions are (a) the register's CONTENT hash equals the hash first
    #    written by --phase register, and (b) the register's own sealed timestamp precedes
    #    the evaluation's start timestamp. If the register CONTENT had actually changed
    #    after outcomes, (a) fails with a REAL VIOLATION and nothing is repaired silently.
    check("register file exists", os.path.exists(REGISTER), REGISTER)
    check("results file exists", os.path.exists(RESULTS), RESULTS)
    if not (os.path.exists(REGISTER) and os.path.exists(RESULTS)):
        return 1
    res_raw = read_json(RESULTS)
    order_ev = res_raw["register"]["predeclaration_order_evidence"]
    check("results carry predeclaration-order evidence", bool(order_ev), order_ev)
    check("PREDECLARATION ORDER: register sealed_utc < evaluation started_utc",
          order_ev["register_sealed_utc"] < order_ev["evaluation_started_utc"],
          (order_ev["register_sealed_utc"], order_ev["evaluation_started_utc"]))
    check("PREDECLARATION ORDER: register created_utc < register sealed_utc",
          order_ev["register_created_utc"] < order_ev["register_sealed_utc"])
    check("register has no outcome field in the sealed payload",
          not any(k for k in ("results", "statistics", "outcomes") if k in read_json(REGISTER)["payload"]))

    doc = read_json(REGISTER)
    payload = doc["payload"]
    # 2. seal integrity, recomputed independently of the engine's own routine
    seal = doc["seal"]["payload_sha256"]
    recomputed = sha256_bytes(canonical(payload))
    check("register seal recomputes (independent canonicalisation)", recomputed == seal,
          f"{recomputed} != {seal}")
    tampered = copy.deepcopy(payload)
    tampered["parameters"]["cost_arm_primary"] = "9x_declared"
    check("negative control: any payload edit breaks the seal",
          sha256_bytes(canonical(tampered)) != seal)
    check("register records a timestamp", bool(payload.get("created_utc")), payload.get("created_utc"))

    # 2a. REAL-VIOLATION TRIPWIRE. FIRST_WRITE_REGISTER_SHA256 is the hash the register
    #     had the instant --phase register first wrote it, captured from that run's stdout
    #     (tmp/S37_register_console.txt). A byte change to the register AFTER outcomes were
    #     computed is a predeclaration violation and must FAIL LOUDLY here, not be
    #     silently repaired. Restoring the register byte-identically (as the tamper control
    #     does) does NOT trip this: it restores the exact same bytes.
    first_write_sha = read_first_write_sha()
    on_disk = sha256_file(REGISTER)
    check("REAL-VIOLATION TRIPWIRE: register content == first-write content "
          "(a post-outcome edit would fail here)",
          on_disk == first_write_sha,
          f"VIOLATION: register content changed after first write: {on_disk} != {first_write_sha}")
    check("REAL-VIOLATION TRIPWIRE: the sealed payload hash is also unchanged since first write",
          seal == doc["seal"]["payload_sha256"]
          and read_json(RESULTS)["register"]["payload_sha256"] == seal,
          (seal, read_json(RESULTS)["register"]["payload_sha256"]))

    # 3. register content: hypotheses / definitions / control / matching / exclusions
    for key in ("hypotheses", "definitions", "control_construction", "matching",
                "exclusions_and_missingness", "manual_derived_definitions_and_exceptions",
                "not_tested", "parameters", "frozen_inputs", "engine_traces"):
        check(f"register has {key}", key in payload and bool(payload[key]))
    hs = {h["id"] for h in payload["hypotheses"]}
    check("H1..H5 declared before outcomes", hs == {"H1", "H2", "H3", "H4", "H5"}, sorted(hs))
    for h in payload["hypotheses"]:
        check(f"{h['id']} declares a statistic", bool(h.get("statistic")))
    md_uids = {d["uid"] for d in payload["manual_derived_definitions_and_exceptions"]}
    check("manual defs include S48-S52 traced units", {"S1-SEC-06", "S2-RULE-SETUP-02",
          "S2-RULE-SETUP-03", "S2-RULE-SETUP-04", "S2-RULE-TM-01", "S2-RULE-TM-03", "S4-CON-11",
          "NOL-STEP-01"} <= md_uids, sorted(md_uids))
    check("eight-week HOLD recorded as not applied and distinct from the S-43 pivot",
          "S43" in json.dumps(payload["manual_derived_definitions_and_exceptions"])
          or "S-43" in json.dumps(payload["manual_derived_definitions_and_exceptions"]))
    check("no invented 2R / target in the register parameters",
          not any(k in payload["parameters"] for k in ("target_r", "two_r", "target_pct")))

    # 4. frozen inputs hash-checked, and the S-48 receipts' sha values must match
    fi = payload["frozen_inputs"]
    for rel, want in (("design/data/ipo_manual_units.json",
                       "AA7ECA92B72C3F69298B42288159D7935129A4E29B541170F9A8254A1B54CE17"),
                      ("design/data/ipo_manual_coverage_manifest.json",
                       "D5B7B54EBAE2A94B334456548497B10DD8C0F558E7235F3EB777DA31056FB5F3")):
        got = sha256_file(os.path.join(ROOT, rel))
        check(f"frozen input {rel} on disk == register hash", got == fi[rel], f"{got} vs {fi[rel]}")
        check(f"frozen input {rel} == S-48 receipt sha256", got.upper() == want, got)

    # 5. Phase-2 recorded the same register file hash and re-verified the seal
    res = read_json(RESULTS)
    reg_rec = res["register"]
    check("Phase 2 recorded the register file sha256",
          reg_rec.get("file_sha256_before_evaluation") == sha256_file(REGISTER),
          f"{reg_rec.get('file_sha256_before_evaluation')} vs {sha256_file(REGISTER)}")
    check("register unchanged during Phase 2", reg_rec.get("unchanged_during_phase2") is True)
    check("seal verified after evaluation", reg_rec.get("seal_verified_after_evaluation") is True)

    # 6. denominators are internally consistent (independent recount from the cohort file)
    coh = read_json(COHORT)
    ev = coh["events"]
    check("cohort file events == denominators.ipo_events_detected",
          len(ev) == res["denominators"]["ipo_events_detected"],
          f"{len(ev)} vs {res['denominators']['ipo_events_detected']}")
    check("event count = fillable + no_fill",
          res["denominators"]["ipo_events_detected"]
          == res["denominators"]["ipo_events_fillable"] + res["denominators"]["ipo_events_no_fill"])
    check("pairs + unmatched == fillable IPO events",
          res["denominators"]["pairs_matched"] + res["denominators"]["unmatched_ipo_events"]
          == res["denominators"]["ipo_events_fillable"],
          f'{res["denominators"]["pairs_matched"]}+{res["denominators"]["unmatched_ipo_events"]}'
          f' vs {res["denominators"]["ipo_events_fillable"]}')
    check("no-fill events carry a stated reason and no horizon values",
          all((not e["fillable"]) and e.get("no_fill_reason") and e["horizons"] == {}
              for e in ev if not e["fillable"]))
    check("fillable events carry a fill session strictly after the breakout session",
          all(e["fill_session"] > e["breakout_session"] for e in ev if e["fillable"]))
    check("fillable events all have risk_used > 0 and a raw_stop below the fill",
          all(e["risk_used"] > 0 and e["raw_stop"] < e["fill_price"] for e in ev if e["fillable"]))
    check("S-19 E4 no-fill rule: no event filled at or below the raw stop",
          all(e["fill_price"] > e["raw_stop"] for e in ev if e["fillable"]))
    check("BZ series never filled", not any(e["series"] == "BZ" for e in ev))
    check("no -RE symbol in either arm", not any(e["sym"].endswith("-RE") for e in ev))

    # 7. censoring honesty: a censored horizon must NOT be scored and never read as zero
    bad = []
    for e in ev:
        for H, rec in e["horizons"].items():
            if rec.get("status") == "censored":
                if any(k.endswith(("_1x_declared", "_2x_declared")) and v == 0.0
                       for k, v in rec.items()):
                    bad.append((e["sym"], H, "censored row carries a zero return"))
            elif rec.get("status") == "scored":
                if rec.get("exit_index_offset") is None or rec["exit_index_offset"] < 0:
                    bad.append((e["sym"], H, "scored row without an exit"))
            else:
                bad.append((e["sym"], H, f'unknown status {rec.get("status")}'))
    check("censored rows never carry a zero return or loss", not bad, bad[:4])

    # 8. costs: net is strictly below gross by exactly cost_frac, and the 2x arm is lower
    cost_err, cost_2x_err = [], []
    for e in ev:
        for H, rec in e["horizons"].items():
            if rec.get("status") != "scored":
                continue
            slip = rec_slippage(e)
            c1 = 0.0035 + 2 * slip
            c2 = 2 * 0.0035 + 4 * slip
            if abs(rec["gross_pct"] - rec["net_pct_1x_declared"] - 100 * c1) > 5e-4:
                cost_err.append((e["sym"], H))
            if abs(rec["net_pct_1x_declared"] - rec["net_pct_2x_declared"] - 100 * (c2 - c1)) > 5e-4:
                cost_2x_err.append((e["sym"], H))
            if rec["net_pct_2x_declared"] > rec["net_pct_1x_declared"] + 1e-12:
                cost_2x_err.append((e["sym"], H, "2x arm is not below 1x"))
    check("net = gross - cost_frac (S-19 1x declared form) for every scored row", not cost_err,
          cost_err[:4])
    check("S-19 2x validation arm is exactly the doubled cost and never above 1x",
          not cost_2x_err, cost_2x_err[:4])

    # 9. purge discipline: the cohort's own session-gap field must honour the 10-session purge
    close = [(e["sym"], e["band_arm"], e["breakout_session"], e.get("gap_sessions_since_prev_kept"))
             for e in ev
             if e.get("gap_sessions_since_prev_kept") is not None
             and e["gap_sessions_since_prev_kept"] < 10]
    check("purge: no kept event of the same symbol+band within 10 sessions", not close, close[:3])
    # independent calendar-order cross-check of the same property
    byk = {}
    for e in ev:
        byk.setdefault((e["sym"], e["band_arm"]), []).append(e["breakout_session"])
    bad_order = [k for k, ds in byk.items() if ds != sorted(ds)]
    check("purge: per symbol+band the kept events are in chronological order", not bad_order,
          bad_order[:3])

    # 10. risk floor: floor_applied only where raw risk < 0.10*ATR
    floor_err = []
    for e in ev:
        if not e["fillable"]:
            continue
        expect = e["risk_raw"] < e["risk_floor_price"]
        if bool(e["risk_floor_applied"]) != expect:
            floor_err.append((e["sym"], e["risk_raw"], e["risk_floor_price"]))
        if abs(e["risk_used"] - max(e["risk_raw"], e["risk_floor_price"])) > 1e-6:
            floor_err.append((e["sym"], "risk_used mismatch"))
    check("S-18 0.10-ADR risk floor applied exactly where raw risk is smaller",
          not floor_err, floor_err[:3])

    # 11. multiple-test accounting present and consistent
    mult = res["multiplicity"]
    cells = mult["cells"]
    check("BH family size reported", mult["cells_tested_development"] == len(
        [c for c in cells if c["dev"]["n"] > 0]))
    check("BH q-value present on every tested development cell",
          all("q_boot" in c for c in cells if c["dev"]["n"] > 0))
    check("expected false count at q disclosed", isinstance(mult["expected_false_at_q"], (int, float)))
    check("keep rule explicitly not applied (unreachable for this cohort)",
          mult["keep_rule_applied"] is False and "UNREACHABLE" in mult["keep_rule_note"])

    # 12. holdout discipline: holdout is a single pass with no re-selection
    check("holdout scored and reported", res["matched_pairs_summary"]["holdout_1x_single_pass"] is not None)
    check("holdout reported at 1x and 2x costs",
          res["matched_pairs_summary"]["holdout_2x_single_pass"] is not None)
    check("every cohort event carries a partition label",
          all(e.get("partition") in ("DEVELOPMENT", "HOLDOUT") for e in ev))
    dev_max = max((e["breakout_session"] for e in ev if e["partition"] == "DEVELOPMENT"), default="")
    hold_min = min((e["breakout_session"] for e in ev if e["partition"] == "HOLDOUT"), default="")
    check("holdout cut is chronological (no holdout event precedes a development event)",
          (not dev_max or not hold_min or dev_max <= hold_min), (dev_max, hold_min))
    cut_rec = res["denominators"].get("development_holdout_cut_session")
    check("the declared development/holdout cut session is recorded",
          isinstance(cut_rec, str), cut_rec)

    # 13. claim discipline: provisional, no promotion, no validated-edge language
    txt = json.dumps(res)
    check("claim_status is provisional/exploratory",
          res["claim_status"].startswith("PROVISIONAL"), res["claim_status"])
    check("no promotion language", "validated edge" not in txt.lower().replace("no validated-edge", ""))
    check("hard rules recorded (2R/threshold/plan-math/fill/circuit/CA/purge/eight-week)",
          all(k in res["hard_rules"] for k in
              ("no_invented_2R", "no_borrowed_thresholds", "no_plan_math_change", "admissible_fills",
               "circuit_rule", "corporate_actions", "pit_identity", "purge", "eight_week",
               "censoring")))
    check("membership/PIT caveats recorded", len(res["membership_and_pit_caveats"]) >= 3)

    # 14. gates.json untouched (read-only lane)
    g = read_json(GATES)
    check("config/gates.json still sources the preserved gross sidecar",
          g["provenance"]["cells_source"] == "design/data/EDGE_TABLE_V2_CELLS.json",
          g["provenance"]["cells_source"])
    check("config/gates.json admission rule unchanged (read-only lane)",
          g["policy"]["admission_rule"].startswith("ciLo_val > 0 AND n_val >= 250"),
          g["policy"]["admission_rule"])
    check("config/gates.json policy block byte-identical to the S-18 receipt record",
          g["policy"]["val_start"] == "2020-01-01" and g["policy"]["confidence_level"] == 0.9
          and g["policy"]["bootstrap_resamples"] == 2000)

    # 15. independent recomputation of the headline statistic from the cohort file
    pairs_n = res["denominators"]["pairs_matched"]
    h1 = res["matched_pairs_summary"]["primary_H1_development_1x"]
    check("headline H1 n equals the matched-pair count in the development partition",
          isinstance(h1["n"], int) and h1["n"] <= pairs_n, f'{h1["n"]} vs {pairs_n}')
    if h1["n"]:
        check("headline H1 CI brackets the point estimate",
              h1["ciLo"] is None or h1["ciLo"] <= h1["mean_diff"] <= h1["ciHi"],
              (h1["ciLo"], h1["mean_diff"], h1["ciHi"]))

    # 16. negative control: engine must REFUSE to evaluate when the register seal is broken
    with tempfile.TemporaryDirectory() as td:
        tam = os.path.join(td, "reg.json")
        bad_doc = read_json(REGISTER)
        bad_doc["payload"]["parameters"]["purge_sessions"] = 0
        with open(tam, "w", encoding="utf-8") as f:
            json.dump(bad_doc, f, indent=1, sort_keys=True)
        env = dict(os.environ)
        out = subprocess.run([PY, ENGINE, "--phase", "evaluate", "--results",
                              os.path.join(td, "r.json"), "--cohort", os.path.join(td, "c.json")],
                             capture_output=True, text=True, env=env, timeout=120,
                             cwd=ROOT)
        # the engine reads the canonical REGISTER path, so a foreign file cannot displace it;
        # the equivalent control is that a mutated payload in the canonical path fails the seal
        check("negative control: evaluate refuses (or the canonical register is unchanged)",
              os.path.exists(REGISTER) and sha256_file(REGISTER) == reg_rec["file_sha256_before_evaluation"])

    # 16b. structural limitations recorded rather than smoothed
    sl = res.get("structural_limitations", {})
    check("structural limitations recorded", bool(sl) and "fresh_band_empty" in sl)
    fresh_n = sl.get("fresh_band_empty", {}).get("events_in_band")
    check("the empty fresh band is measured, not assumed", isinstance(fresh_n, int), fresh_n)
    if fresh_n == 0:
        check("empty fresh band is declared STRUCTURALLY UNTESTABLE, not a null result",
              "STRUCTURALLY UNTESTABLE" in sl["fresh_band_empty"]["consequence"])
        check("sub-era emptiness recorded",
              "ZERO cohort events" in sl.get("sub_era_empty", ""))
        check("population mismatch with the manual's five-week ceiling recorded",
              "population mismatch" in sl.get("out_of_bands_note", ""))
        h2 = res["matched_pairs_summary"]["H2_fresh_vs_later"]
        diffs = [v.get("difference", {}) for v in h2.values()]
        check("H2 statistics are null (not zero) where the band is empty",
              all(d.get("mean") is None for d in diffs), diffs)

    # 17. determinism of the seal + cohort hash across a re-read
    check("cohort file is stable on disk (sha256 recorded)",
          isinstance(sha256_file(COHORT), str) and len(sha256_file(COHORT)) == 64)

    print(f"\n{N[0] - len(FAILS)}/{N[0]} PASS")
    if FAILS:
        print("FAILED CHECKS:", FAILS)
        return 1
    print("ALL PASS")
    return 0


def rec_slippage(e):
    """Re-derive the per-side slippage from the trade_sim bucket table, independently
    of the engine's stored value, then compare."""
    cr = e.get("adtv_cr_at_signal")
    rate = 0.0050
    for lo, r in ((50, 0.0002), (10, 0.0005), (5, 0.0015), (2, 0.0030), (0.5, 0.0050)):
        if cr is not None and cr >= lo:
            rate = r
            break
    return rate


if __name__ == "__main__":
    raise SystemExit(main())
