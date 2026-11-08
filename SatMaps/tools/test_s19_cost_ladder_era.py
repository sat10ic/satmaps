#!/usr/bin/env python
"""tools/test_s19_cost_ladder_era.py -- independent stdlib-only check harness for S-19.

Build-graph node S-19 ("G2 E2/E3/E4 -- cost ladder, era+multiplicity, E2b next-open").
Deliverables under test (the E2/E3 engine lane):
  design/data/EDGE_TABLE_V2_COST_LADDER_2026-10-04.json       (E2 ladder + per-cell records)
  design/data/EDGE_TABLE_V2_ERA_MULTIPLICITY_2026-10-04.json  (E3 era + multiplicity aggregates)

This harness never imports tools/s19_cost_ladder_era.py (nor numpy/pyarrow); it is
standard library only. What it recomputes independently:
  * every published COUNT, re-derived from the per-cell records: the S-18 keep
    tally (also re-derived from the S-18 sidecar itself), the E2 ladder counts
    (74 / 31 / 10 / 23), the E3 era counts (29 / 45 / 20 and the all-testable
    variants), the multiplicity counts;
  * the ladder / era_sign / e3_keep / bh / holm booleans, re-derived from the
    recorded numbers (ci_lo > 0, mean > 0 conjunctions, q <= 0.10) instead of
    trusted as flags;
  * BH q-values and Holm rejections via a second, independently written
    implementation, recomputed from the recorded one-sided p-values on BOTH
    families (532 cells / 76 findings) and BOTH routes (bootstrap / normal);
  * the 76-finding collapse (groups, best cell, variant lists, n_variants sum);
  * internal partitions (630 = 532 testable + 98 INSUFFICIENT; KEEP + REJECT =
    testable; ladder dict iff testable; era denominators sum; cross-file and
    cross-artifact agreement, incl. the ladder's s18_* fields == the S-18
    sidecar cell-for-cell);
  * source-hash freshness: the outputs' recorded sha256 for the S-18 sidecar
    and the trades parquet must equal the files on disk;
  * the audit deltas are RECORDED, not smoothed (audit 38 vs measured 44 BH
    q=0.10 bootstrap; audit 5 vs measured 0 Holm bootstrap cell family), and
    the recorded measured values equal this harness's own recomputation;
  * no promotion (config/gates.json read-only: still sources the gross
    canonical sidecar, KEEP 172, no S-19 output filename referenced);
  * the E4 (E2b) output guard: metadata, NO NaN/inf anywhere in the file (a
    completion-pass fix -- the close-fill read had a key-collapse join bug and
    read NaN R values as if present; see the S-19 receipt), close/next/delta
    arithmetic, and denominator sums (pooled == per-policy, scored == sum of
    n_next_open);
  * the F12 seed scan (keep_count == 74 - flipped_out per seed; seed 42 ==
    74 / 0 / 0) and the console headline line.

NOT recomputed here (stated, not hidden): the month-block bootstrap draws
themselves -- they need numpy plus the 22M-row trades parquet, which this
stdlib-only harness deliberately avoids. Every statistic DERIVED from the
recorded bounds and p-values is re-derived above, and the seed-42 row of the
scan ties the scan to the recorded 1x bounds.

Read-only. Prints PASS/FAIL lines; exit code 0 only if every check passes.
Usage: python tools/test_s19_cost_ladder_era.py [--ladder PATH] [--era PATH]
"""
import argparse
import hashlib
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LADDER = os.path.join(ROOT, "design", "data", "EDGE_TABLE_V2_COST_LADDER_2026-10-04.json")
ERA = os.path.join(ROOT, "design", "data", "EDGE_TABLE_V2_ERA_MULTIPLICITY_2026-10-04.json")
SIDECAR = os.path.join(ROOT, "design", "data", "EDGE_TABLE_V2_CELLS_NET_R_2026-10-04.json")
TRADES = os.path.join(ROOT, "history", "trades_16y_r_clean.parquet")
GATES = os.path.join(ROOT, "config", "gates.json")
CONSOLE = os.path.join(ROOT, "tmp", "S19_ladder_console.txt")
ATTRIBUTION = "attr-satmaps-s19-cost-ladder-era-20261004-sub02"
MIN_EPISODES = 250
Q_LEVEL = 0.10
ALPHA_HOLM = 0.05
S18_TALLY = {"KEEP": 74, "REJECT": 458, "INSUFFICIENT": 98}
SEEDS = ("7", "42", "20260926")
# audit sec.6 oracles -- recorded for the crosscheck; never inputs to a computation
AUDIT_Q10 = 38
AUDIT_HOLM = 5

FAILURES = []
TOTAL = 0


def check(name, ok, detail=""):
    global TOTAL
    TOTAL += 1
    print(f"{'PASS' if ok else 'FAIL'}  {name}" + (f"  [{detail}]" if detail else ""))
    if not ok:
        FAILURES.append(name)


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def key_of(c):
    return (c["family"], c["regime"], c["style"], c["policy"])


def is_testable(rec):
    va = rec["eras"].get("validation_all", {})
    r1 = va.get("1x_net_r")
    return bool(r1 and r1.get("n") is not None and r1["n"] >= MIN_EPISODES)


def bh_qvalues(pairs):
    """Independent Benjamini-Hochberg step-up.

    Stable tie order (p, key-string) so tied p-values (many cells sit on the
    1/2000 floor) get the same rank order the engine used; the recurrence is
    re-derived from the definition, not copied.
    """
    m = len(pairs)
    if m == 0:
        return {}
    order = sorted(pairs, key=lambda kv: (kv[1], str(kv[0])))
    q = {}
    tail = 1.0
    for i in range(m - 1, -1, -1):
        val = m * order[i][1] / (i + 1)
        if val < tail:
            tail = val
        q[order[i][0]] = 1.0 if tail > 1.0 else tail
    return q


def holm_reject(pairs, alpha=ALPHA_HOLM):
    order = sorted(pairs, key=lambda kv: (kv[1], str(kv[0])))
    m = len(order)
    rej = set()
    for i, (k, p) in enumerate(order):
        if p <= alpha / (m - i):
            rej.add(k)
        else:
            break
    return rej


def close(a, b, tol=1e-12):
    if a is None or b is None:
        return a is None and b is None
    return abs(a - b) <= tol


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ladder", default=LADDER)
    ap.add_argument("--era", default=ERA)
    args = ap.parse_args()

    for p in (args.ladder, args.era, SIDECAR, TRADES, GATES):
        if not os.path.exists(p):
            print(f"FAIL  required file missing: {p}")
            return 1
    lad = json.load(open(args.ladder, encoding="utf-8"))
    era = json.load(open(args.era, encoding="utf-8"))
    side = json.load(open(SIDECAR, encoding="utf-8"))
    cells = lad["cells"]
    recs = {c["cell"]: c for c in cells}
    e3 = era["E3_era_multiplicity"]
    mult = e3["multiplicity"]

    # ---- 1. metadata ----------------------------------------------------------
    check("metadata: node S-19, attribution id, E2/E3 blocks, steps, r_column",
          lad.get("node") == "S-19" and era.get("node") == "S-19"
          and lad.get("attribution_id") == ATTRIBUTION and era.get("attribution_id") == ATTRIBUTION
          and "E2_cost_ladder" in lad and "E3_era_multiplicity" in era
          and lad.get("steps") == ["E2", "E3"] and era.get("steps") == ["E2", "E3"]
          and lad.get("r_column") == "net_r_floored",
          f"attribution={lad.get('attribution_id')}")

    # ---- 2. source-hash freshness ----------------------------------------------
    sc_sha = sha256_file(SIDECAR)
    tr_sha = sha256_file(TRADES)
    check("source hashes: recorded sha256 == files on disk, both files agree",
          lad.get("source_cells_sha256") == sc_sha == era.get("source_cells_sha256")
          and lad.get("source_trades_sha256") == tr_sha == era.get("source_trades_sha256")
          and lad.get("source_cells") == "design/data/EDGE_TABLE_V2_CELLS_NET_R_2026-10-04.json",
          f"cells={sc_sha[:12]} trades={tr_sha[:12]}")

    # ---- 3. cell list shape -----------------------------------------------------
    keys = [key_of(c) for c in cells]
    check("cell list: 630 unique records, sorted, cell string == family/regime/style/policy",
          len(cells) == 630 and len(recs) == 630 and keys == sorted(keys)
          and all(c["cell"] == "/".join(key_of(c)) for c in cells),
          f"n={len(cells)} unique={len(recs)}")

    # ---- 4. S-18 tally recomputed from the sidecar AND from the ladder ----------
    s18 = {}
    for c in side["cells"]:
        s18[c["verdict"]] = s18.get(c["verdict"], 0) + 1
    lad_tally = {}
    for c in cells:
        lad_tally[c["s18_verdict"]] = lad_tally.get(c["s18_verdict"], 0) + 1
    check("S-18 tally 74/458/98 recomputed from the sidecar and matched by the ladder",
          s18 == S18_TALLY and lad_tally == S18_TALLY,
          f"sidecar {s18} ladder {lad_tally}")

    # ---- 5. ladder s18_* fields == sidecar cell-for-cell ------------------------
    sidek = {key_of(c): c for c in side["cells"]}
    mbad = [c["cell"] for c in cells
            if c["s18_verdict"] != sidek[key_of(c)]["verdict"]
            or c["s18_n_val"] != sidek[key_of(c)]["n_val"]
            or c["s18_mean_val"] != sidek[key_of(c)]["mean_val"]
            or not close(c["s18_ciLo_val"], sidek[key_of(c)]["ciLo_val"])]
    check("ladder s18_* fields == S-18 sidecar cell-for-cell (630)",
          not mbad and len(sidek) == 630, f"bad={len(mbad)}")

    # ---- 6. testable partition ---------------------------------------------------
    testable = [c for c in cells if is_testable(c)]
    ins = [c for c in cells if c["s18_verdict"] == "INSUFFICIENT"]
    bad_ladder = [c["cell"] for c in cells if bool(c.get("ladder")) != is_testable(c)]
    bad_ins = [c["cell"] for c in ins
               if c["bh_q_cell_family"] is not None or c["bh_survives_q10"] is not None
               or c["e3_keep"] is True or "holm_survives_05" in c]
    check("partition: 630 = 532 testable + 98 INSUFFICIENT; ladder dict iff testable; "
          "INSUFFICIENT cells carry no multiplicity fields",
          len(testable) == 532 and len(ins) == 98 and not bad_ladder and not bad_ins,
          f"testable={len(testable)} insuff={len(ins)} bad_ladder={len(bad_ladder)} bad_ins={len(bad_ins)}")

    # ---- 7. ladder booleans re-derived from recorded bounds ----------------------
    lbad = []
    for c in testable:
        lad_ = c["ladder"]
        va = c["eras"]["validation_all"]
        for k in ("survives_2x_dominant_bucket", "ci_2x_dominant_bucket"):
            if k not in lad_:
                lbad.append((c["cell"], k, "missing"))
        exp = {
            "survives_1x_net_r": bool(va["1x_net_r"]["ci_lo"] > 0),
            "survives_2x_declared": bool(va["2x_declared"] and va["2x_declared"]["ci_lo"] > 0),
            "survives_2x_price_shift": bool(va["2x_price_shift"] and va["2x_price_shift"]["ci_lo"] > 0),
            "survives_2x_dominant_bucket": bool(lad_.get("ci_2x_dominant_bucket")
                                                and lad_["ci_2x_dominant_bucket"][0] > 0),
        }
        for k, v in exp.items():
            if lad_.get(k) != v:
                lbad.append((c["cell"], k, lad_.get(k), v))
        if lad_["survives_1x_net_r"] != (c["s18_verdict"] == "KEEP"):
            lbad.append((c["cell"], "1x-vs-verdict", lad_["survives_1x_net_r"], c["s18_verdict"]))
        if not close(lad_["drag_r_2x_declared"],
                     (va["1x_net_r"]["mean"] - va["2x_declared"]["mean"]) if va["2x_declared"] else None):
            lbad.append((c["cell"], "drag_declared"))
        if not close(lad_["drag_r_2x_price_shift"],
                     (va["1x_net_r"]["mean"] - va["2x_price_shift"]["mean"]) if va["2x_price_shift"] else None):
            lbad.append((c["cell"], "drag_price_shift"))
    check("ladder booleans re-derived from ci_lo/means (532 cells; 1x flag == KEEP identity)",
          not lbad, f"bad={len(lbad)}")
    for b in lbad[:3]:
        print("      ", b)

    # ---- 8. E2 counts recount ------------------------------------------------------
    keep = [c for c in cells if c["s18_verdict"] == "KEEP"]

    def cnt(recs_, k):
        return sum(1 for c in recs_ if c["ladder"].get(k))

    e2 = lad["E2_cost_ladder"]
    exp_keep = {"cells": len(keep), "survives_1x_net_r": cnt(keep, "survives_1x_net_r"),
                "survives_2x_declared": cnt(keep, "survives_2x_declared"),
                "survives_2x_price_shift": cnt(keep, "survives_2x_price_shift"),
                "survives_2x_dominant_bucket": cnt(keep, "survives_2x_dominant_bucket")}
    exp_all = {"survives_1x_net_r": cnt(testable, "survives_1x_net_r"),
               "survives_2x_declared": cnt(testable, "survives_2x_declared"),
               "survives_2x_price_shift": cnt(testable, "survives_2x_price_shift"),
               "survives_2x_dominant_bucket": cnt(testable, "survives_2x_dominant_bucket")}
    check("E2 recount: KEEP 74/31/10/23 == published block; all-testable block == recount",
          exp_keep == e2["s18_keep_population"] and exp_all == e2["all_testable_cells"]
          and e2.get("n_testable_cells") == 532
          and exp_keep["survives_1x_net_r"] == 74 and exp_keep["survives_2x_declared"] == 31
          and exp_keep["survives_2x_price_shift"] == 10 and exp_keep["survives_2x_dominant_bucket"] == 23,
          f"keep {exp_keep}")

    # ---- 9. era_sign re-derived ------------------------------------------------------
    ebad = []
    for c in cells:
        es = c["era_sign"]
        e = c["eras"]
        d = e["discovery_2010_2019"]["1x_net_r"]
        s1 = e["validation_2020_2022"]["1x_net_r"]
        s2 = e["validation_2023_2026"]["1x_net_r"]
        exp = {
            "discovery_mean": d["mean"] if d else None,
            "discovery_positive": bool(d and d["mean"] > 0),
            "sub1_2020_2022_mean": s1["mean"] if s1 else None,
            "sub1_positive": bool(s1 and s1["mean"] > 0),
            "sub2_2023_2026_mean": s2["mean"] if s2 else None,
            "sub2_positive": bool(s2 and s2["mean"] > 0),
            "all_three_positive": bool(d and d["mean"] > 0 and s1 and s1["mean"] > 0
                                       and s2 and s2["mean"] > 0),
        }
        for k, v in exp.items():
            if es.get(k) != v:
                ebad.append((c["cell"], k, es.get(k), v))
    check("era_sign re-derived for all 630 cells (means + sign booleans)",
          not ebad, f"bad={len(ebad)}")

    # ---- 10. E3 counts recount ---------------------------------------------------------
    keep_pos = sum(1 for c in keep if c["era_sign"]["all_three_positive"])
    keep_neg = sum(1 for c in keep if not c["era_sign"]["discovery_positive"])
    keep_e3 = sum(1 for c in keep if c["e3_keep"])
    all_pos = sum(1 for c in testable if c["era_sign"]["all_three_positive"])
    all_e3 = sum(1 for c in testable if c["e3_keep"])
    e3bad = [c["cell"] for c in testable
             if bool(c["e3_keep"]) != (c["s18_verdict"] == "KEEP"
                                       and c["era_sign"]["all_three_positive"]
                                       and c["bh_survives_q10"] is True)]
    e3keep = {"cells": len(keep), "all_three_eras_positive": keep_pos,
              "discovery_negative_or_zero": keep_neg, "survives_era_and_bh_q10": keep_e3}
    e3all = {"n": len(testable), "all_three_eras_positive": all_pos,
             "survives_era_and_bh_q10": all_e3}
    check("E3 recount: KEEP 29 / 45 / 20 and testable 30 / 20 == published blocks; "
          "e3_keep == KEEP & all-three & q<=0.10",
          e3keep == e3["s18_keep_population"] and e3all == e3["all_testable_cells"]
          and keep_pos == 29 and keep_neg == 45 and keep_e3 == 20 and all_pos == 30 and all_e3 == 20
          and not e3bad,
          f"keep {e3keep}")

    # ---- 11. BH/Holm recomputation: bootstrap route, cell family -------------------------
    pairs_boot = [(c["cell"], c["eras"]["validation_all"]["1x_net_r"]["p_one_sided"])
                  for c in testable]
    q_boot = bh_qvalues(pairs_boot)
    holm_boot = holm_reject(pairs_boot)
    qbad = [k for k, v in q_boot.items() if not close(v, recs[k]["bh_q_cell_family"])]
    flagbad = [k for k, v in q_boot.items()
               if recs[k]["bh_survives_q10"] != (v <= Q_LEVEL)]
    check("BH q recomputed (independent impl) == recorded per-cell q; flags == q<=0.10",
          not qbad and not flagbad, f"qbad={len(qbad)} flagbad={len(flagbad)}")
    q10b = sum(1 for v in q_boot.values() if v <= Q_LEVEL)
    q05b = sum(1 for v in q_boot.values() if v <= 0.05)
    check("bootstrap cell family counts: q10=44, q05=14, Holm=0 (recomputed == published)",
          q10b == 44 == mult["cell_family_survives_q10"]
          and q05b == 14 == mult["cell_family_survives_q05"]
          and len(holm_boot) == 0 == mult["cell_family_holm05"]
          and mult["cell_family_m"] == 532,
          f"q10={q10b} q05={q05b} holm={len(holm_boot)}")
    check("Holm bootstrap flags: no testable cell rejected (holm_survives_05 all False)",
          len(holm_boot) == 0
          and all(recs[c["cell"]]["holm_survives_05"] is False for c in testable),
          "all False")

    # ---- 12. normal route, cell family ----------------------------------------------------
    pairs_norm = [(c["cell"], c["eras"]["validation_all"]["1x_net_r"]["p_normal_approx"])
                  for c in testable
                  if c["eras"]["validation_all"]["1x_net_r"].get("p_normal_approx") is not None]
    q_norm = bh_qvalues(pairs_norm)
    holm_norm = holm_reject(pairs_norm)
    qnbad = [k for k, v in q_norm.items() if not close(v, recs[k]["bh_q_cell_family_normal_approx"])]
    hnbad = [c["cell"] for c in testable
             if c["holm_survives_05_normal_approx"] != (c["cell"] in holm_norm)
             or c["bh_survives_q10_normal_approx"] != (q_norm.get(c["cell"], 1.0) <= Q_LEVEL)]
    q10n = sum(1 for v in q_norm.values() if v <= Q_LEVEL)
    q05n = sum(1 for v in q_norm.values() if v <= 0.05)
    check("normal-route cell family: q10=23, q05=15, Holm=4 == published; per-cell q/flags match",
          len(pairs_norm) == 532 == mult["cell_family_m_normal_approx"]
          and q10n == 23 == mult["cell_family_survives_q10_normal_approx"]
          and q05n == 15 == mult["cell_family_survives_q05_normal_approx"]
          and len(holm_norm) == 4 == mult["cell_family_holm05_normal_approx"]
          and not qnbad and not hnbad,
          f"q10={q10n} q05={q05n} holm={len(holm_norm)}")

    # ---- 13. findings collapse re-derived --------------------------------------------------
    groups = {}
    for c in testable:
        groups.setdefault((c["family"], c["regime"], c["style"]), []).append(c)
    exp_findings = {}
    for fk, members in groups.items():
        best = min(members, key=lambda c: (c["eras"]["validation_all"]["1x_net_r"]["p_one_sided"],
                                           c["cell"]))
        exp_findings["/".join(fk)] = {
            "policy_variants": sorted(m["policy"] for m in members),
            "n_variants": len(members),
            "best_cell": best["cell"],
            "p_one_sided": best["eras"]["validation_all"]["1x_net_r"]["p_one_sided"],
            "p_normal_approx": best["eras"]["validation_all"]["1x_net_r"].get("p_normal_approx"),
        }
    fbad = []
    got_findings = {f["finding"] for f in e3["findings"]}
    if got_findings != set(exp_findings):
        fbad.append(("coverage", len(got_findings), len(exp_findings)))
    for fr in e3["findings"]:
        ef = exp_findings.get(fr["finding"])
        if ef is None:
            continue
        if (fr["policy_variants"] != ef["policy_variants"] or fr["n_variants"] != ef["n_variants"]
                or fr["best_cell"] != ef["best_cell"] or fr["p_one_sided"] != ef["p_one_sided"]):
            fbad.append((fr["finding"], "mismatch"))
    check("findings: 76 groups re-derived (best cell / variants / p); sum n_variants == 532",
          len(e3["findings"]) == 76 == mult["finding_family_m"]
          and sum(f["n_variants"] for f in e3["findings"]) == 532 and not fbad,
          f"findings={len(e3['findings'])} bad={len(fbad)}")

    # ---- 14. findings multiplicity, both routes ---------------------------------------------
    f_pairs = [(k, v["p_one_sided"]) for k, v in exp_findings.items()]
    q_f = bh_qvalues(f_pairs)
    holm_f = holm_reject(f_pairs)
    fflagbad = [fr["finding"] for fr in e3["findings"]
                if fr["bh_survives_q10"] != (q_f.get(fr["finding"], 1.0) <= Q_LEVEL)
                or fr["holm_survives_05"] != (fr["finding"] in holm_f)
                or not close(q_f.get(fr["finding"]), fr["bh_q_finding_family"])]
    q10f = sum(1 for v in q_f.values() if v <= Q_LEVEL)
    check("findings bootstrap route: q10=16, Holm=5 == published; per-finding q/flags match",
          q10f == 16 == mult["finding_family_survives_q10"]
          and len(holm_f) == 5 == mult["finding_family_holm05"] and not fflagbad,
          f"q10={q10f} holm={len(holm_f)}")
    f_pairs_n = [(k, v["p_normal_approx"]) for k, v in exp_findings.items()
                 if v["p_normal_approx"] is not None]
    q_fn = bh_qvalues(f_pairs_n)
    holm_fn = holm_reject(f_pairs_n)
    fnbad = [fr["finding"] for fr in e3["findings"]
             if fr["bh_survives_q10_normal_approx"] != (q_fn.get(fr["finding"], 1.0) <= Q_LEVEL)
             or fr["holm_survives_05_normal_approx"] != (fr["finding"] in holm_fn)
             or not close(q_fn.get(fr["finding"]), fr["bh_q_finding_family_normal_approx"])]
    q10fn = sum(1 for v in q_fn.values() if v <= Q_LEVEL)
    check("findings normal route: q10=11, Holm=4 == published; names list matches; flags match",
          q10fn == 11 == mult["finding_family_survives_q10_normal_approx"]
          and len(holm_fn) == 4 == mult["finding_family_holm05_normal_approx"]
          and sorted(holm_fn) == sorted(mult["holm05_findings_normal_approx"]) and not fnbad,
          f"q10={q10fn} holm={len(holm_fn)}")

    # ---- 15. denominators partition ----------------------------------------------------------
    den = lad["denominators"]
    by_era = den["by_era"]
    check("denominators: 6,007,715 == sum(by_era) = 3,036,481+1,240,259+1,730,975; "
          "validation_all == sub1+sub2 == 2,971,234; both files agree",
          den == era["denominators"] and den["scored_trades_total"] == 6007715
          and by_era == {"discovery_2010_2019": 3036481, "validation_2020_2022": 1240259,
                         "validation_2023_2026": 1730975}
          and den["validation_all"] == by_era["validation_2020_2022"] + by_era["validation_2023_2026"]
          == 2971234,
          f"total={den['scored_trades_total']} val={den['validation_all']}")

    # ---- 16. cross-file agreement --------------------------------------------------------------
    check("cross-file: same generated timestamp / attribution / denominators; "
          "era aggregates == ladder recounts",
          lad["generated"] == era["generated"] and lad["attribution_id"] == era["attribution_id"]
          and lad["denominators"] == era["denominators"]
          and e3["s18_keep_population"]["cells"] == len(keep)
          and e3["s18_keep_population"]["all_three_eras_positive"] == keep_pos
          and e3["s18_keep_population"]["survives_era_and_bh_q10"] == keep_e3,
          f"generated={lad['generated']}")

    # ---- 17. audit deltas recorded, not smoothed -------------------------------------------------
    cc = e3["audit_crosscheck"]
    d10 = cc["audit_sec6_bh_q10_net_r_bootstrap"]
    d05 = cc["audit_sec6_bh_q05_net_r_bootstrap"]
    dn5 = cc["audit_sec6_holm05_normal"]
    db5 = cc["audit_sec6_holm05_bootstrap_route"]
    check("audit deltas RECORDED (BH q10 44 vs 38; Holm bootstrap 0 vs audit 5), measured == "
          "recomputation, and unequal (not smoothed); contradiction note present",
          d10["expect"] == AUDIT_Q10 and d10["measured_cell_family_q10"] == q10b == 44
          and q10b != d10["expect"]
          and db5["measured_cell_family_holm05_bootstrap"] == len(holm_boot) == 0
          and dn5["expect"] == AUDIT_HOLM
          and dn5["measured_cell_family_holm05_normal"] == len(holm_norm)
          and dn5["measured_holm05_findings_normal"] == len(holm_fn)
          and d05["measured_cell_family_q05"] == q05b
          and isinstance(cc.get("contradiction_note"), str) and len(cc["contradiction_note"]) > 100,
          f"q10 {d10['measured_cell_family_q10']} vs audit {d10['expect']}; "
          f"holm boot {db5['measured_cell_family_holm05_bootstrap']} vs audit {dn5['expect']}")

    # ---- 18. seed scan (audit F12) ----------------------------------------------------------------
    ss = lad["E2_cost_ladder"]["seed_scan_1x_keep_test"]
    s42 = ss.get("42", {})
    sbad = [k for k, v in ss.items() if v["keep_count"] != 74 - v["flipped_out_vs_s18"]]
    check("seed scan (F12): keys 7/42/20260926; keep_count == 74 - flipped_out; "
          "seed 42 == 74 / 0 / 0 (ties the scan to the recorded 1x bounds)",
          set(ss) == set(SEEDS) and not sbad
          and (s42.get("flipped_in_vs_s18"), s42.get("flipped_out_vs_s18"),
               s42.get("keep_count")) == (0, 0, 74),
          f"keep {[(k, ss[k]['keep_count']) for k in sorted(ss)]}")

    # ---- 19. no promotion (read-only) ---------------------------------------------------------------
    gtxt = open(GATES, encoding="utf-8").read()
    g = json.loads(gtxt)
    check("no promotion: gates.json still sources the gross canonical sidecar (KEEP 172); "
          "no S-19 output filename referenced",
          g.get("provenance", {}).get("cells_source") == "design/data/EDGE_TABLE_V2_CELLS.json"
          and g.get("admission_tally", {}).get("source_tally", {}).get("KEEP") == 172
          and all(f not in gtxt for f in ("EDGE_TABLE_V2_COST_LADDER_2026-10-04.json",
                                          "EDGE_TABLE_V2_ERA_MULTIPLICITY_2026-10-04.json",
                                          "E2B_NEXT_OPEN")),
          f"cells_source={g.get('provenance', {}).get('cells_source')}")
    check("no_promotion statements present in both outputs",
          bool(lad.get("no_promotion")) and bool(era.get("no_promotion")),
          str(lad.get("no_promotion", ""))[:60])

    # ---- 20. console evidence -----------------------------------------------------------------------
    if not os.path.exists(CONSOLE):
        check("console evidence tmp/S19_ladder_console.txt present", False, "missing")
    else:
        ctxt = open(CONSOLE, encoding="utf-8", errors="replace").read()
        check("console evidence: headline 44-vs-38 / 0-vs-5 line + scored-trades total present",
              "BH q=0.10 across 532 testable cells: 44 (audit published 38); "
              "Holm 0.05: 0 (audit 5)" in ctxt
              and "accumulated 6,007,715 scored trades" in ctxt,
              "ok")

    # ---- 21. E4 (E2b next-open) deliverable ----------------------------------------------------------
    e4p = os.path.join(ROOT, "design", "data", "E2B_NEXT_OPEN_2026-10-04.json")
    if not os.path.exists(e4p):
        check("E4 E2b output present (design/data/E2B_NEXT_OPEN_2026-10-04.json)", False, "missing")
    else:
        e4 = json.load(open(e4p, encoding="utf-8"))

        def any_nonfinite(o):
            if isinstance(o, float):
                return o != o or o in (float("inf"), float("-inf"))
            if isinstance(o, dict):
                return any(any_nonfinite(v) for v in o.values())
            if isinstance(o, list):
                return any(any_nonfinite(v) for v in o)
            return False

        pols4 = e4.get("by_policy", {})
        fin_ok = all(
            v.get("close_fill_mean_r") is not None and v.get("next_open_mean_r") is not None
            and all(c is not None for c in v.get("close_fill_ci", []))
            and all(c is not None for c in v.get("next_open_ci", []))
            for v in pols4.values())
        delta_ok = all(
            abs((v["next_open_mean_r"] - v["close_fill_mean_r"]) - v["delta_r"]) <= 1e-9
            for v in pols4.values() if v.get("delta_r") is not None)
        check("E4 metadata + NO NaN/inf anywhere in the E2b output; close/next/delta arithmetic holds",
              e4.get("node") == "S-19" and e4.get("step") == "E4"
              and e4.get("attribution_id") == ATTRIBUTION
              and bool(e4.get("no_promotion")) and not any_nonfinite(e4)
              and fin_ok and delta_ok,
              f"policies={len(pols4)}")

        pc4 = e4["pooled_P1_P6_P7_validation"]
        pa4 = e4["pooled_all_policies_validation"]
        den4 = e4["denominators"]
        sum_cl = sum(v["n_close_fill"] for v in pols4.values())
        sum_no = sum(v["n_next_open"] for v in pols4.values())
        check("E4 denominators: pooled == per-policy sums; scored-validation == sum n_next_open; "
              "close-fill skips counted (nonfinite_r > 0); every policy n >= 250",
              pc4["n_close_fill"] == sum(v["n_close_fill"] for k, v in pols4.items() if k in ("P1", "P6", "P7"))
              and pc4["n_next_open"] == sum(v["n_next_open"] for k, v in pols4.items() if k in ("P1", "P6", "P7"))
              and pa4["n_close_fill"] == sum_cl and pa4["n_next_open"] == sum_no
              and den4.get("e2_rows_scored_next_open_validation") == sum_no
              and den4.get("close_fill_excluded_nonfinite_r", 0) > 0
              and all(v["n_close_fill"] >= MIN_EPISODES and v["n_next_open"] >= MIN_EPISODES
                      for v in pols4.values()),
              f"close={sum_cl} next={sum_no}")

        se = e4["by_sub_era_P1_P6_P7"]
        se_ok = (set(se) == {"validation_2020_2022", "validation_2023_2026"}
                 and all(v["n_close_fill"] >= MIN_EPISODES and v["n_next_open"] >= MIN_EPISODES
                         and v.get("close_fill_excluded_nonfinite_r", 0) > 0
                         for v in se.values())
                 and sum(v["n_next_open"] for v in se.values()) == pc4["n_next_open"]
                 and all(abs((v["next_open_mean_r"] - v["close_fill_mean_r"]) - v["delta_r"]) <= 1e-9
                         for v in se.values() if v.get("delta_r") is not None))
        check("E4 sub-era split partitions the pooled P1/P6/P7 rows (sum n_next_open == pooled); "
              "per-era close/next/delta arithmetic; both eras n >= 250; skips counted",
              se_ok,
              f"n_next={[v['n_next_open'] for v in se.values()]}")

    print()
    if FAILURES:
        print(f"FAILURES ({len(FAILURES)}/{TOTAL} failed): " + "; ".join(FAILURES))
        return 1
    print(f"ALL PASS ({TOTAL}/{TOTAL})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
