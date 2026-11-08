#!/usr/bin/env python3
"""S-58 test suite - independent checks on tools/s58_ep_outcome_research.py.

Deliberately does NOT import the runner's helpers for the recomputation checks:
every number is re-derived from the written JSON by a second route (plain
statistics over the emitted per-event records), so a bug in the runner's own
arithmetic cannot pass itself.

Negative controls (the ones that would catch a fake):
  N1  no-preview-input  : the forbidden illustrative-preview artifacts are not
                          wired as inputs
  N2  no-fabricated-n    : every claimed n is recomputed from the per-event
                          records and must match exactly
  N3  no-zero-fill       : no excluded/censored event may appear in a scored cell
  N4  no-holdout-claim   : the payload must carry the holdout-impossible
                          limitation and must not claim validation
  N5  no-source-promotion: no source claim may be labelled validated
  N6  determinism        : two runs are byte-identical

Run:
  C:/Users/satta/AppData/Local/Programs/Python/Python314/python.exe
      tools/test_s58_ep_outcome_research.py
"""
from __future__ import annotations

import json
import os
import statistics
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RUNNER = os.path.join("tools", "s58_ep_outcome_research.py")
OUT = os.path.join(ROOT, "views", "audit", "s58", "ep_controlled_outcomes.json")
EVENTS = os.path.join(ROOT, "views", "audit", "s58", "ep_event_records.jsonl")
CASEBOOK = os.path.join(ROOT, "design", "data", "EP_CASEBOOK_2026-10-06.json")
PY = sys.executable

# Frozen horizon, mirrored from the runner's payload so the check reads the
# declared value rather than hard-coding it twice.
H_MAX = 20

FAILS = []
NCHECK = [0]


def ck(cond, label, detail=""):
    NCHECK[0] += 1
    if cond:
        print("  ok   %s" % label)
    else:
        print("  FAIL %s  %s" % (label, detail))
        FAILS.append(label)


def run():
    print("# running the frozen protocol")
    r = subprocess.run([PY, RUNNER], cwd=ROOT, capture_output=True, text=True)
    if r.returncode != 0:
        print(r.stdout[-3000:])
        print(r.stderr[-3000:], file=sys.stderr)
        raise SystemExit("runner failed rc=%d" % r.returncode)
    return r.stdout


def main():
    out = run()
    print(out.rstrip())
    ck(os.path.exists(OUT), "output JSON exists")
    ck(os.path.exists(CASEBOOK), "casebook JSON exists")
    p = json.load(open(OUT, encoding="utf-8"))
    cb = json.load(open(CASEBOOK, encoding="utf-8"))

    # ---------------- protocol integrity ----------------
    ck(p["node"] == "S-58", "node is S-58")
    ck(p["reuse_manifest"]["parallel_backtester_built"] is False,
       "N-reuse: no parallel backtester declared")
    ck(p["reuse_manifest"]["engine_net_r_used"] is False,
       "engine net_r not silently claimed")
    ck("SHAPE ONLY" in p["reuse_manifest"]["keep_rule_reused_as"],
       "keep-rule reuse declared as shape-only")
    ck(p["protocol"]["round_trip_cost_frac"] == 0.0035, "frozen cost carried")
    ck(p["protocol"]["min_episodes"] == 250, "frozen min_episodes 250")
    ck(p["protocol"]["fdr_q"] == 0.10, "frozen FDR q 0.10")
    ck(p["protocol"]["h_max_sessions"] == 20, "frozen horizon 20 sessions")

    # ---------------- N1 no illustrative preview as data ----------------
    ck(p["inputs"]["illustrative_preview_artifacts_used_as_data"] is False,
       "N1: illustrative preview not used as data")
    for bad in ("catalysed_ep_results", "newsprint", "views/staging", "previews"):
        blob = json.dumps(p)
        ck(bad not in blob, "N1: payload free of %r" % bad)

    # ---------------- cohort bookkeeping ----------------
    c = p["cohort"]
    ck(c["events_total"] == 1985, "events_total is the full admitted set (1985)")
    ck(c["events_anchored"] + c["events_excluded_no_price_series"]
       + c["events_excluded_no_reaction_session"] == c["events_total"],
       "anchored + excluded == total (nothing silently dropped)",
       "%d + %d + %d != %d" % (c["events_anchored"], c["events_excluded_no_price_series"],
                               c["events_excluded_no_reaction_session"], c["events_total"]))
    ck(c["independent_symbols_anchored"] <= c["independent_symbols_total"],
       "anchored symbol count <= total symbol count")
    ck(c["events_complete_h20"] + c["events_censored_at_tape_end"] == c["events_anchored"],
       "complete + censored == anchored")

    # ---------------- independent recomputation, second route --------------
    # Re-derive every family cell's n / mean / win-share straight from the
    # per-event sidecar with plain statistics. The runner's own arithmetic is NOT
    # used, so an arithmetic bug in it fails here.
    ev = [json.loads(l) for l in open(EVENTS, encoding="utf-8") if l.strip()]
    cells_all = [cell for fam in p["families"] for cell in fam["cells"]]
    ck(len(ev) == p["cohort"]["events_total"],
       "N2: sidecar holds every event", "%d vs %d" % (len(ev), p["cohort"]["events_total"]))

    def bucket_of(r, dim):
        g = r.get("src_gap_pct")
        if dim == "timing_bucket":
            return r["timing"]
        if dim == "quality_bucket":
            return r["quality"]
        if dim == "cap_type_bucket":
            return r["cap_type"]
        if dim == "liquidity_bucket":
            return None if r["illiquid"] is None else ("illiquid" if r["illiquid"] else "liquid")
        if dim == "gap_bucket":
            if not isinstance(g, (int, float)):
                return None
            return "gap_neg" if g < 0 else ("gap_0_5" if g < 5 else "gap_ge_5")
        if dim == "ed_low_broken":
            return (None if r["ed_low_broken"] is None
                    else ("ed_low_broken" if r["ed_low_broken"] else "ed_low_held"))
        if dim == "source_status":
            return r["gap_status_label"]
        raise AssertionError(dim)

    recomputed = {}
    for fam in p["families"]:
        dim = fam["dimension"]
        for cell in fam["cells"]:
            vals = [r["fwd"]["h20"]["net_ret_pct"] for r in ev
                    if r["status"] == "ANCHORED"
                    and not r["censored"]
                    and bucket_of(r, dim) == cell["bucket"]
                    and "h20" in r["fwd"]]
            recomputed[(fam["id"], cell["bucket"])] = vals

    bad = []
    for fam in p["families"]:
        for cell in fam["cells"]:
            vals = recomputed[(fam["id"], cell["bucket"])]
            if len(vals) != cell["n_events"]:
                bad.append(("n", fam["id"], cell["bucket"], len(vals), cell["n_events"]))
                continue
            m = statistics.fmean(vals)
            if abs(m - cell["mean_net_ret_pct"]) > 5e-4:
                bad.append(("mean", fam["id"], cell["bucket"], round(m, 5),
                            cell["mean_net_ret_pct"]))
            w = sum(1 for x in vals if x > 0) / len(vals)
            if abs(w - cell["win_share"]) > 5e-4:
                bad.append(("win", fam["id"], cell["bucket"], round(w, 5), cell["win_share"]))
    ck(not bad, "N2: every cell n/mean/win-share recomputed from the sidecar",
       str(bad[:4]))

    # the pooled control, recomputed independently
    ctrl = p["control"][0]
    ctrl_vals = [r["fwd"]["h20"]["net_ret_pct"] for r in ev
                 if r["status"] == "ANCHORED" and not r["censored"] and "h20" in r["fwd"]]
    ck(len(ctrl_vals) == ctrl["n_events"],
       "N2: control n recomputed", "%d vs %d" % (len(ctrl_vals), ctrl["n_events"]))
    ck(abs(statistics.fmean(ctrl_vals) - ctrl["mean_net_ret_pct"]) <= 5e-4,
       "N2: control mean recomputed",
       "%r vs %r" % (statistics.fmean(ctrl_vals), ctrl["mean_net_ret_pct"]))
    # MAE/MFE envelope recomputed (mean of per-event MAE at h20)
    h20 = next(c for c in p["forward_curve_net_ret_pct"] if c["h"] == H_MAX)
    maes = [r["fwd"]["h20"]["mae_pct"] for r in ev
            if r["status"] == "ANCHORED" and not r["censored"] and "h20" in r["fwd"]]
    ck(abs(statistics.fmean(maes) - h20["mean_mae_pct"]) <= 5e-4,
       "N2: MAE envelope recomputed",
       "%r vs %r" % (statistics.fmean(maes), h20["mean_mae_pct"]))

    # Failure counters must be counted in the unit their NAME claims. The
    # runner once reported events_with_mae_below_minus_10pct_any_h = 5118,
    # which was (event x horizon) samples, not events; the true full-curve
    # event count is 496. Only the *_sidecar_basis figures are re-derivable
    # from the written sidecar (which stores sampled horizons 1/5/10/20), so
    # those are recomputed exactly; the full-curve pair is checked for the
    # invariant that must hold regardless of basis.
    fails = p["failures"]
    sc_h = tuple(fails["counter_basis"]["sidecar_horizons"])
    per_event = sum(
        1 for r in ev if r["status"] == "ANCHORED"
        and any(isinstance(r["fwd"].get("h%d" % h), dict)
                and r["fwd"]["h%d" % h].get("mae_pct") is not None
                and r["fwd"]["h%d" % h]["mae_pct"] < -10.0 for h in sc_h))
    per_path = sum(
        1 for r in ev if r["status"] == "ANCHORED" for h in sc_h
        if isinstance(r["fwd"].get("h%d" % h), dict)
        and r["fwd"]["h%d" % h].get("mae_pct") is not None
        and r["fwd"]["h%d" % h]["mae_pct"] < -10.0)
    ck(fails["events_with_mae_below_minus_10pct_any_h_sidecar_basis"] == per_event,
       "N2: events_with_mae_below_minus_10pct_any_h_sidecar_basis counts EVENTS",
       "%d vs %d" % (fails["events_with_mae_below_minus_10pct_any_h_sidecar_basis"], per_event))
    ck(fails["horizon_paths_with_mae_below_minus_10pct_any_h_sidecar_basis"] == per_path,
       "N2: horizon_paths..._sidecar_basis counts SAMPLES",
       "%d vs %d" % (fails["horizon_paths_with_mae_below_minus_10pct_any_h_sidecar_basis"], per_path))
    ck(per_event <= per_path,
       "N2: an event count can never exceed its sample count (sidecar basis)")
    ck(fails["events_with_mae_below_minus_10pct_any_h"]
       <= fails["horizon_paths_with_mae_below_minus_10pct_any_h"],
       "N2: an event count can never exceed its sample count (full curve)")
    ck(fails["events_with_mae_below_minus_10pct_any_h_sidecar_basis"]
       <= fails["events_with_mae_below_minus_10pct_any_h"],
       "N2: the sidecar-sampled event set is contained in the full-curve set")

    # ---------------- N3 no zero-fill / no censored in a scored cell -------
    scored_total = sum(cell["n_events"] for fam in p["families"] for cell in fam["cells"])
    ck(scored_total <= len(ctrl_vals) * len(p["families"]),
       "N3: scored events cannot exceed complete-case count per family")
    n_censored_scored = sum(
        1 for fam in p["families"] for cell in fam["cells"]
        for r in ev
        if r["status"] == "ANCHORED" and r["censored"] and "h20" in r["fwd"]
        and bucket_of(r, fam["dimension"]) == cell["bucket"])
    ck(n_censored_scored == 0,
       "N3: no censored event carries an h20 value in any cell",
       str(n_censored_scored))
    ck(p["failures"]["kept_not_dropped"] is True, "N3: failures kept, not dropped")

    # ---------------- keep rule applied honestly ---------------------------
    # A cell may only be KEEP when BOTH frozen gates are cleared and BH rejects
    # with ciLo>0. Anything else is a named insufficiency or an honest REJECT.
    min_n = p["protocol"]["min_episodes"]
    min_blocks = p["protocol"]["min_bootstrap_blocks"]
    bad_verdict = []
    for fam in p["families"]:
        for cell in fam["cells"]:
            expect_insuf = cell["n_events"] < min_n or cell["n_months"] < min_blocks
            if expect_insuf and not str(cell["verdict"]).startswith("INSUFFICIENT"):
                bad_verdict.append(("insufficient_expected", fam["id"], cell["bucket"],
                                    cell["n_events"], cell["n_months"], cell["verdict"]))
            if cell["verdict"] == "KEEP" and not (cell.get("bh_reject")
                                                 and (cell["ciLo_net_ret_pct"] or 0) > 0):
                bad_verdict.append(("keep_without_bh_and_ci", fam["id"], cell["bucket"],
                                    cell["verdict"]))
    ck(not bad_verdict, "every cell verdict matches the frozen gates", str(bad_verdict[:4]))
    ck(p["protocol"]["min_bootstrap_blocks"] == 12,
       "frozen min_bootstrap_blocks 12 is declared in the protocol")
    ck(all(c.get("bh_eligible") is (not c["insufficient_n"] and not c["insufficient_blocks"])
           for fam in p["families"] for c in fam["cells"]),
       "BH eligibility tracks the frozen gates, not the outcome")

    ck(ctrl["verdict"] == ("INSUFFICIENT_N" if ctrl["n_events"] < min_n
                           else ("INSUFFICIENT_BLOCKS" if ctrl["n_months"] < min_blocks
                                 else ("KEEP" if ctrl["ciLo_net_ret_pct"] > 0 else "REJECT"))),
       "control verdict matches the frozen keep rule",
       "%s n=%d months=%d ciLo=%s" % (ctrl["verdict"], ctrl["n_events"],
                                      ctrl["n_months"], ctrl["ciLo_net_ret_pct"]))

    # ---------------- BH present on every cell ----------------------------
    ck(all("bh_verdict" in cell and "p_approx" in cell
           for fam in p["families"] for cell in fam["cells"]),
       "every cell carries a BH outcome (multiple-tests control)")

    # ---------------- N4 no validation / holdout claim ---------------------
    lim_ids = {x["id"] for x in p["limitations"]}
    ck("L1_holdout_impossible" in lim_ids, "N4: holdout-impossible limitation present")
    ck(len(lim_ids) >= 5, "named limitations are substantive", str(sorted(lim_ids)))
    ck(p["bottom_line"]["tested_edge_found"] is (p["bottom_line"]["cells_kipped"] > 0),
       "bottom_line is consistent with the cells")
    blob = json.dumps(p).lower()
    for banned in ("validated edge", "edge validated", "proven edge", "we recommend"):
        ck(banned not in blob, "N4: no validation claim %r" % banned)

    # ---------------- N5 no source-claim promotion ------------------------
    src = cb["source_side"]["numeric_heuristics_and_claims"]
    ck(len(src) == 17, "all 17 source heuristics carried", str(len(src)))
    labels = {s["label"] for s in src}
    ck(all(not l.lower().startswith("validated") for l in labels),
       "N5: no source heuristic labelled validated")
    ck(cb["labels_summary"]["tested"] + cb["labels_summary"]["not_tested"] == len(src),
       "N5: every heuristic got an explicit label")
    ck(len(cb["source_side"]["ep_family_topics"]) == 11,
       "N5: all 11 EP family topics listed (source-side, not tested)")
    ck(all(v.startswith("NOT TESTED") for v in cb["source_side"]["ep_family_topics"].values()),
       "N5: no EP family silently marked tested")
    tests_cb = cb["tested_edge"]["tests"]
    ck(len(tests_cb) == 7, "N5: 7 predeclared tests carried into the casebook", str(len(tests_cb)))
    ck(all(t["note"] for t in tests_cb), "N5: every tested family carries its caveat")
    ck(sum(t["n_cells"] for t in tests_cb) == len(cells_all),
       "N5: casebook cell count == payload cell count")
    ck(any(r["pre_ret_20"] is not None for r in ev),
       "pre-event context recorded per event (source 20-session lookback)")

    # ---------------- N7 point-in-time chronology --------------------------
    # The done_condition requires an independent point-in-time check. A cell may
    # only score an outcome observed AFTER the reaction session, and the
    # reaction session itself may never precede the filing day. Any violation is
    # look-ahead and invalidates every cell it touches.
    anchored_ev = [r for r in ev if r["status"] == "ANCHORED"]
    ck(all(r["reaction_day"] for r in anchored_ev),
       "N7: every anchored event has a reaction session")
    early = [(r["symbol"], r["filing_day"], r["reaction_day"]) for r in anchored_ev
             if r["reaction_day"] and str(r["reaction_day"]) < str(r["filing_day"])]
    ck(not early, "N7: no reaction session precedes its filing day", str(early[:4]))
    same_day = sum(1 for r in anchored_ev
                   if r["reaction_day"] and str(r["reaction_day"]) == str(r["filing_day"]))
    ck(same_day == sum(1 for r in anchored_ev if r.get("timing") == "Pre"),
       "N7: only pre-open filings anchor on the filing day itself",
       "%d same-day vs %d Pre" % (same_day, sum(1 for r in anchored_ev
                                               if r.get("timing") == "Pre")))
    censored_ev = [r for r in anchored_ev if r["censored"]]
    ck(all(r["horizon_available"] is None or r["horizon_available"] < H_MAX
           for r in censored_ev),
       "N7: a censored event never carries a full-horizon session count")
    ck(all("h%d" % H_MAX not in r["fwd"] for r in censored_ev),
       "N7: a censored event carries no h%d outcome" % H_MAX)
    # The `censored` FLAG is written by the same run that produced the tape, so
    # trusting it proves nothing. Re-derive censoring from what the tape can
    # actually support: an event is censored exactly when fewer than H_MAX
    # sessions exist after its reaction day. A flipped flag, or a zero-filled
    # short event, fails here.
    flagbad = [(r["symbol"], r["horizon_available"], r["censored"])
               for r in anchored_ev
               if bool(r["censored"]) != bool((r["horizon_available"] or 0) < H_MAX)]
    ck(not flagbad,
       "N7: censored flag is re-derivable from horizon_available (no silent zero-fill)",
       str(flagbad[:4]))
    # The sidecar is a SAMPLED curve (SIDECAR_H in the runner), not every
    # horizon, so contiguity is wrong. What must hold: every retained key is a
    # declared sample horizon, and none exceeds the sessions actually available
    # for that event. A key beyond horizon_available is look-ahead.
    declared_h = (1, 5, 10, 20)
    stepbad = []
    for r in anchored_ev:
        hs = sorted(int(k[1:]) for k in r["fwd"])
        if hs != [h for h in declared_h if h <= (r["horizon_available"] or 0)]:
            stepbad.append((r["symbol"], r["horizon_available"], hs))
    ck(not stepbad,
       "N7: sidecar holds exactly the declared sample horizons up to horizon_available",
       str(stepbad[:4]))

    # ---------------- recompute casebook control numbers (second route) ---
    cc = cb["tested_edge"]["controls"][0]
    ck(cc["n"] == h20["n"], "N2: casebook control n == curve n")
    ck(cc["mean_net_ret_pct"] == h20["mean_net_ret_pct"],
       "N2: casebook control mean == curve mean")

    # ---------------- N6 determinism --------------------------------------
    print("# determinism re-run")
    first = open(OUT, "rb").read()
    first_cb = open(CASEBOOK, "rb").read()
    run()
    ck(open(OUT, "rb").read() == first, "N6: output JSON byte-identical on re-run")
    ck(open(CASEBOOK, "rb").read() == first_cb, "N6: casebook byte-identical on re-run")

    # ---------------- closure arithmetic, recomputed ----------------------
    ck(p["bottom_line"]["cells_kipped"]
       + p["bottom_line"]["cells_insufficient"]
       + sum(1 for cell in cells_all if cell["verdict"] == "REJECT")
       == len(cells_all),
       "bottom_line cell arithmetic sums to the cell count",
       "%d KEEP + %d INSUF + REJECT != %d"
       % (p["bottom_line"]["cells_kipped"], p["bottom_line"]["cells_insufficient"], len(cells_all)))

    print("\n%d checks, %d failed" % (NCHECK[0], len(FAILS)))
    if FAILS:
        for f in FAILS:
            print("  FAILED: %s" % f)
        return 1
    print("ALL PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())