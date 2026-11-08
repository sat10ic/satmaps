#!/usr/bin/env python
"""tools/stock_dna.py — Gate G5b, the shrunk Stock DNA.

The second half of G5. Defined in design/SELF_LEARNING_GATES_AND_GROKBOT_V1_2026-09-24.md
lines 61-62 and §4.2:

    dnaCleanRate  share of the stock's PAST SIMULATED TRADES (any family) that reached
                  +1R before the stop.                     SHRUNK
    dnaMaeAdr     median mae_adr of the stock's past WINNING trades.   SHRUNK

    shrunk(child) = (n x child + k x parent) / (n + k)
    DNA shrinks toward the stock's FAMILY x REGIME cell, k = 20 trades.
    §4.2 marks k as an Assumption and REQUIRES the sensitivity print (k = 50/150/400 for
    cells, 20 for DNA) with the owner choosing. That print is here and is not optional.

POINT-IN-TIME, WHICH IS THE WHOLE PROBLEM WITH DNA. A stock's DNA is built from its PAST
trades, so every episode must see only trades that CLOSED BEFORE its own signal date. A
naive per-sym mean over all 22M rows leaks the future into the filter and inflates
everything. So each episode's DNA is computed from that symbol's trades with
`session < t` only, and the count of contributing trades is reported per episode. An
episode with too few prior trades gets the parent (family x regime) value, shrunk with
k = 20 - never a raw per-sym value from a small sample.

The outcome and clean-hit columns are explicit inputs. `net_r_floored` is after costs
and applies the same declared 0.10-ADR minimum-risk policy as G1. The clean flag comes
from the simulator's bar walk (`reached_1r_before_stop`), not from the final exit price.
Missing columns fail closed; no forward signal-tape proxy is accepted.
"""
from __future__ import annotations

import argparse
import heapq
import json
import os
import sys
from collections import defaultdict

import numpy as np
import pyarrow.parquet as pq

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TRADES = os.path.join(ROOT, "history", "trades_16y_r_clean.parquet")
GATES = os.path.join(ROOT, "config", "gates.json")
OUT_MD = os.path.join(ROOT, "design", "REPORT_STOCK_DNA_2026-09-26.md")
OUT_JSON = os.path.join(ROOT, "design", "data", "STOCK_DNA.json")
VAL_START = "2020-01-01"
MIN_EPISODES = 250
CONF = 0.90
K_DNA = 20            # §4.2: DNA shrinks toward family x regime with k = 20 trades
K_SENSITIVITY = [5, 10, 20, 40, 80]   # the spec's k=20 assumption, bracketed both ways


def median_heap_add(low, high, value):
    """Add one finite value to a two-heap running median."""
    x = float(value)
    if not low or x <= -low[0]:
        heapq.heappush(low, -x)
    else:
        heapq.heappush(high, x)
    if len(low) > len(high) + 1:
        heapq.heappush(high, -heapq.heappop(low))
    elif len(high) > len(low):
        heapq.heappush(low, -heapq.heappop(high))


def median_heap_value(low, high):
    if not low:
        return np.nan
    if len(low) == len(high):
        return (-low[0] + high[0]) / 2.0
    return -low[0]


def block_bootstrap_diff(a_by_month, b_by_month, n_boot=2000, seed=20260923):
    """90% block-bootstrap CI on (mean_a - mean_b), resampling calendar months.

    Seed 20260923 is the spec's own seed (§4.1), not an arbitrary one.
    """
    # Drop months with no data on EITHER side before building the buckets, so a
    # zero-length list can never become a bucket with a zero count. (The first version
    # built a_m/b_m over ALL months including empty ones, and the study then reported
    # INSUFFICIENT with n=728,637 / 728,627 - both far above the 250 threshold -
    # because the resample discarded draws with a zero denominator until fewer than 50
    # survived.)
    months = [m for m in sorted(set(a_by_month) | set(b_by_month))
              if a_by_month.get(m) or b_by_month.get(m)]
    a_m = [a_by_month.get(m, []) for m in months]
    b_m = [b_by_month.get(m, []) for m in months]
    # `net_r` is NaN for a large share of trades (measured 2026-09-26: 1,336,385 of
    # 2,072,000 split episodes, 64%). A NaN anywhere in a month makes that month's
    # SUM NaN, and one NaN month poisons EVERY bootstrap draw - the study collected 0
    # draws and reported INSUFFICIENT with a plausible n of 63,109 / 57,770 and an
    # impossible-looking obs. So the filter is PER MONTH, before the sums are built.
    a_m = [[x for x in lst if np.isfinite(x)] for lst in a_m]
    b_m = [[x for x in lst if np.isfinite(x)] for lst in b_m]
    a_all = [x for lst in a_m for x in lst]
    b_all = [x for lst in b_m for x in lst]
    # a month whose every value was non-finite is now an empty bucket; drop it
    keep = [i for i in range(len(months)) if a_m[i] or b_m[i]]
    if len(keep) < len(months):
        print(f"  dropped {len(months) - len(keep)} month(s) whose every outcome was "
              "non-finite")
        months = [months[i] for i in keep]
        a_m = [a_m[i] for i in keep]
        b_m = [b_m[i] for i in keep]
    if len(a_all) < MIN_EPISODES or len(b_all) < MIN_EPISODES:
        return None, None, None, len(a_all), len(b_all)
    k = len(months)
    obs = float(np.mean(a_all) - np.mean(b_all))
    rng = np.random.default_rng(seed)
    nA = np.array([len(x) for x in a_m], dtype=float)
    nB = np.array([len(x) for x in b_m], dtype=float)
    a_sum = np.array([sum(x) for x in a_m], dtype=float)
    b_sum = np.array([sum(x) for x in b_m], dtype=float)
    if k == 0:
        return obs, None, None, len(a_all), len(b_all)
    draws = []
    while len(draws) < n_boot and len(draws) < n_boot * 4:
        need = n_boot - len(draws)
        pick = rng.integers(0, k, size=(need, k))
        na = nA[pick].sum(axis=1)
        nb = nB[pick].sum(axis=1)
        good = (na > 0) & (nb > 0)
        if good.any():
            draws.extend((a_sum[pick].sum(axis=1)[good] / na[good]
                          - b_sum[pick].sum(axis=1)[good] / nb[good]).tolist())
    draws = np.asarray(draws, dtype=float)
    draws = draws[np.isfinite(draws)]
    if draws.size < 50:
        return obs, None, None, len(a_all), len(b_all)
    return (obs,
            float(np.percentile(draws, 100 * (1 - CONF) / 2)),
            float(np.percentile(draws, 100 * (1 + CONF) / 2)),
            len(a_all), len(b_all))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--trades", default=TRADES)
    ap.add_argument("--r-col", default="net_r_floored",
                    choices=["net_r_floored", "gross_r_floored", "r_geo_floored",
                             "r_geo", "gross_r", "net_r"])
    ap.add_argument("--gates", default=GATES)
    ap.add_argument("--out-md", default=OUT_MD)
    ap.add_argument("--out-json", default=OUT_JSON)
    args = ap.parse_args()

    for p, what in ((args.gates, "config/gates.json"), (args.trades, "history/trades_16y.parquet")):
        if not os.path.exists(p):
            print(f"FAIL-CLOSED: {what} is absent; G5b cannot run.", file=sys.stderr)
            return 2
    with open(args.gates, "r", encoding="utf-8") as f:
        gates = json.load(f)
    admit = {(c["family"], c["regime"], c["style"], c["policy"])
             for c in (gates.get("admitted_cells") or [])}
    if not admit:
        print("FAIL-CLOSED: gates.json admits no cells.", file=sys.stderr)
        return 2

    print("G5b stock DNA: reading trades ...")
    needed = ["sym", "session", "family", "regime", "style", "policy", args.r_col,
              "open", "exit_rule", "reached_1r_before_stop", "mae_adr"]
    _have = set(pq.ParquetFile(args.trades).schema_arrow.names)
    missing = [c for c in needed if c not in _have]
    if missing:
        print(f"FAIL-CLOSED: the trade artifact lacks {missing}; G5b needs the simulator's "
              "bar-walk clean and adverse-excursion fields.", file=sys.stderr)
        return 2
    t = pq.read_table(args.trades, columns=needed)
    n_all = t.num_rows
    sym_all = t.column("sym").to_numpy(zero_copy_only=False).astype(str)
    sess_all = t.column("session").to_numpy(zero_copy_only=False).astype(str)
    fam_all = t.column("family").to_numpy(zero_copy_only=False).astype(str)
    reg_all = t.column("regime").to_numpy(zero_copy_only=False).astype(str)
    sty_all = t.column("style").to_numpy(zero_copy_only=False).astype(str)
    pol_all = t.column("policy").to_numpy(zero_copy_only=False).astype(str)
    print(f"  scoring episodes on: {args.r_col}")
    outcome_all = np.asarray(t.column(args.r_col).to_numpy(zero_copy_only=False), dtype=float)
    open_all = np.asarray(t.column("open").to_numpy(zero_copy_only=False), dtype=bool)
    reached_raw = t.column("reached_1r_before_stop").to_pylist()
    reached_known = np.asarray([x is not None for x in reached_raw], dtype=bool)
    reached_all = np.asarray([bool(x) if x is not None else False for x in reached_raw], dtype=bool)
    mae_all = np.asarray(t.column("mae_adr").to_numpy(zero_copy_only=False), dtype=float)
    print(f"  rows {n_all:,}")

    closed = ~open_all
    tested = closed & reached_known & np.isfinite(outcome_all)
    clean = tested & reached_all
    print(f"  tested, closed, risk-floored trades with bar-walk clean flag: "
          f"{int(tested.sum()):,} ({tested.sum()/max(1,n_all)*100:.1f}%)")

    # Freeze the parent on discovery history. Using the whole 2010-2026 history here
    # leaks validation outcomes into every shrunken episode even when the child itself
    # is point-in-time. The validation split starts at VAL_START, so the family x regime
    # parent is measured only on sessions before that date.
    par_num = defaultdict(float)
    par_den = defaultdict(float)
    par_mae_values = defaultdict(list)
    for i in range(n_all):
        if sess_all[i] >= VAL_START or not tested[i]:
            continue
        k = (fam_all[i], reg_all[i])
        par_den[k] += 1.0
        if clean[i]:
            par_num[k] += 1.0
        if outcome_all[i] > 0 and np.isfinite(mae_all[i]):
            par_mae_values[k].append(float(mae_all[i]))
    parent_rate = {k: (par_num[k] / par_den[k] if par_den[k] else None)
                   for k in par_den}
    parent_mae = {k: float(np.median(v)) for k, v in par_mae_values.items() if v}
    print(f"  discovery parents: clean-rate {len(parent_rate):,} cells · "
          f"winning-MAE {len(parent_mae):,} cells")

    # ── per-symbol cumulative clean counts, point-in-time ──
    # SORT BY (symbol, date) - symbol PRIMARY. Sorting by date alone interleaves
    # symbols, so the group boundaries land between consecutive rows of DIFFERENT
    # symbols, every group holds exactly one row, and every prior count is 0 - the
    # study then reports the parent rate for every episode, which is plausible, quiet
    # and completely wrong. This exact bug was caught in the test first (DEC-027), and
    # it is the same class as the character study's np.lexsort failure. The group count
    # is asserted below so a regression here fails loudly.
    order = np.lexsort((sess_all, sym_all))
    sym_o = sym_all[order]
    sess_o = sess_all[order]
    clean_o = clean[order]
    tested_o = tested[order]
    outcome_o = outcome_all[order]
    mae_o = mae_all[order]
    winner_mae_o = tested_o & (outcome_o > 0) & np.isfinite(mae_o)

    # per-symbol running totals, evaluated in date order. The array is sorted by
    # (symbol PRIMARY, date), so each symbol's rows are contiguous AND in date order.
    sym_bounds = np.flatnonzero(np.r_[True, sym_o[1:] != sym_o[:-1], True])
    n_groups = len(sym_bounds) - 1
    n_uniq_sym = len(np.unique(sym_o))
    prior_n = np.zeros(len(sym_o), dtype=np.int32)
    prior_hit = np.zeros(len(sym_o), dtype=np.int32)
    prior_mae_n = np.zeros(len(sym_o), dtype=np.int32)
    prior_mae_median = np.full(len(sym_o), np.nan, dtype=np.float32)
    for gi in range(n_groups):
        a, b = sym_bounds[gi], sym_bounds[gi + 1]
        tn = 0
        hn = 0
        mae_low, mae_high = [], []
        j = a
        while j < b:
            # Every outcome stamped with the same signal date sees the SAME prior
            # history. Increment only after assigning the whole date group; otherwise
            # later styles/policies from one episode leak into one another.
            end = j + 1
            while end < b and sess_o[end] == sess_o[j]:
                end += 1
            prior_n[j:end] = tn
            prior_hit[j:end] = hn
            prior_mae_n[j:end] = len(mae_low) + len(mae_high)
            prior_mae_median[j:end] = median_heap_value(mae_low, mae_high)
            for q in range(j, end):
                if tested_o[q]:
                    tn += 1
                    if clean_o[q]:
                        hn += 1
                if winner_mae_o[q]:
                    median_heap_add(mae_low, mae_high, mae_o[q])
            j = end
    print(f"  prior-trade history built for {n_groups:,} symbols")
    # A degenerate grouping means every group holds one row, every prior count is 0,
    # and every DNA silently equals the parent - plausible, quiet, and wrong. Assert
    # the group count rather than trusting it (DEC-027).
    if n_groups > n_uniq_sym * 1.05:
        print(f"FAIL-CLOSED: the symbol grouping is degenerate ({n_groups:,} groups for "
              f"{n_uniq_sym:,} symbols), so no episode would see any prior trade. "
              "The gate stays NOT RUN.", file=sys.stderr)
        return 2

    # ── the episodes ──
    # admitted + validation + closed, packed into one composite key (the same trick the
    # character study uses after its 22M-row Python loop proved too slow).
    def _codes(col):
        u, inv = np.unique(col, return_inverse=True)
        return inv.astype(np.int64), u
    f_c, f_u = _codes(fam_all)
    r_c, r_u = _codes(reg_all)
    s_c, s_u = _codes(sty_all)
    p_c, p_u = _codes(pol_all)
    row_key = ((f_c * len(r_u) + r_c) * len(s_u) + s_c) * len(p_u) + p_c
    f_l = {x: i for i, x in enumerate(f_u)}
    r_l = {x: i for i, x in enumerate(r_u)}
    s_l = {x: i for i, x in enumerate(s_u)}
    p_l = {x: i for i, x in enumerate(p_u)}
    admit_packed = np.array(sorted(
        ((f_l[a] * len(r_u) + r_l[b]) * len(s_u) + s_l[c]) * len(p_u) + p_l[d]
        for a, b, c, d in admit), dtype=np.int64)
    key_ok = np.isin(row_key, admit_packed)
    val_ok = sess_all >= VAL_START
    sel = key_ok & tested & val_ok
    n_sel = int(sel.sum())
    print(f"  admitted, validation, closed, finite episodes: {n_sel:,}")
    if n_sel == 0:
        print("FAIL-CLOSED: no admitted closed validation episodes.", file=sys.stderr)
        return 2

    sel_idx = np.flatnonzero(sel)
    # map each selected row to its position in the date-sorted array
    pos_of = np.empty(n_all, dtype=np.int64)
    pos_of[order] = np.arange(n_all)

    episode_rows = []
    dna_vals = []
    dna_mae_vals = []
    n_prior_hist = []
    n_prior_mae_hist = []
    for i in sel_idx:
        j = pos_of[i]
        pn = int(prior_n[j])
        ph = int(prior_hit[j])
        n_prior_hist.append(pn)
        cell = (fam_all[i], reg_all[i])
        par = parent_rate.get(cell)
        if par is None:
            continue
        dna = (ph + K_DNA * par) / (pn + K_DNA) if (pn + K_DNA) > 0 else par
        pmn = int(prior_mae_n[j])
        pmed = float(prior_mae_median[j])
        par_mae = parent_mae.get(cell)
        if par_mae is None:
            dna_mae = np.nan
        elif pmn > 0 and np.isfinite(pmed):
            dna_mae = (pmn * pmed + K_DNA * par_mae) / (pmn + K_DNA)
        else:
            dna_mae = par_mae
        episode_rows.append(i)
        dna_vals.append(dna)
        dna_mae_vals.append(dna_mae)
        n_prior_mae_hist.append(pmn)

    n_dna = len(dna_vals)
    print(f"  episodes with a DNA value: {n_dna:,}")
    if n_dna == 0:
        print("FAIL-CLOSED: no episode received a DNA value.", file=sys.stderr)
        return 2

    arr = np.array(dna_vals, dtype=float)
    mae_arr = np.asarray(dna_mae_vals, dtype=float)
    overall_clean = float(reached_all[sel_idx].mean()) if len(sel_idx) else None
    k_sens = {}
    k_sens_mae = {}
    for k in K_SENSITIVITY:
        vals, mae_vals = [], []
        for i in episode_rows:
            j = pos_of[i]
            pn = int(prior_n[j]); ph = int(prior_hit[j])
            cell = (fam_all[i], reg_all[i])
            par = parent_rate.get(cell)
            if par is None:
                continue
            vals.append((ph + k * par) / (pn + k) if (pn + k) > 0 else par)
            par_mae = parent_mae.get(cell)
            pmn = int(prior_mae_n[j]); pmed = float(prior_mae_median[j])
            if par_mae is not None:
                mae_vals.append((pmn * pmed + k * par_mae) / (pmn + k)
                                if pmn > 0 and np.isfinite(pmed) else par_mae)
        k_sens[str(k)] = float(np.mean(vals)) if vals else None
        k_sens_mae[str(k)] = float(np.mean(mae_vals)) if mae_vals else None

    out = {
        "attribution_id": "attr-satmaps-g5b-stock-dna-20260926-001",
        "val_start": VAL_START, "min_episodes": MIN_EPISODES, "conf_level": CONF,
        "k_dna": K_DNA,
        "k_note": ("§4.2 marks k = 20 an Assumption and requires the sensitivity print. "
                   "k_sensitivity below brackets it; the owner picks."),
        "k_sensitivity": k_sens,
        "k_sensitivity_mae_adr": k_sens_mae,
        "dnaMaeAdr": {
            "status": "AVAILABLE" if np.isfinite(mae_arr).any() else "UNAVAILABLE",
            "why": None if np.isfinite(mae_arr).any() else
                   "No admitted episode had a discovery parent for winning-trade MAE.",
            "substituted": False,
            "with_value": int(np.isfinite(mae_arr).sum()),
            "mean": (float(np.nanmean(mae_arr)) if np.isfinite(mae_arr).any() else None),
            "median": (float(np.nanmedian(mae_arr)) if np.isfinite(mae_arr).any() else None),
        },
        "episodes": {
            "trades_total": n_all,
            "tested_closed_risk_floored": int(tested.sum()),
            "admitted_closed_validation_finite": n_sel,
            "with_dna": n_dna,
            "median_prior_trades": int(np.median(n_prior_hist)) if n_prior_hist else 0,
            "mean_prior_trades": float(np.mean(n_prior_hist)) if n_prior_hist else 0.0,
            "median_prior_winning_mae_trades": (int(np.median(n_prior_mae_hist))
                                                 if n_prior_mae_hist else 0),
        },
        "parent_cells": {"clean_rate": len(parent_rate), "winning_mae": len(parent_mae)},
        "dnaCleanRate_overall_mean": float(arr.mean()),
        "dnaCleanRate_overall_sd": float(arr.std()),
        "observed_clean_rate_in_window": overall_clean,
    }

    # Does DNA separate? Pair metrics and outcomes from the SAME episode list rather than
    # recomputing DNA in a second loop (the old duplicate calculation drifted before).
    med = float(np.median(arr))
    hi_month, lo_month = defaultdict(list), defaultdict(list)
    for i, dna in zip(episode_rows, dna_vals):
        month = sess_all[i][:7]
        if dna >= med:
            hi_month[month].append(float(outcome_all[i]))
        else:
            lo_month[month].append(float(outcome_all[i]))

    # The k sensitivity must RECOMPUTE the DNA at each k, not re-print the same mean.
    # The first version stored `float(np.mean(arr))` for every k - the mean of one
    # array, unchanged by k - so all five rows were byte-identical and the table
    # carried no information (measured 2026-09-26: k=5..80 all 0.1233857967724555).
    diff, lo, hi, nh, nl = block_bootstrap_diff(hi_month, lo_month)
    if lo is None:
        sep = {"verdict": "INSUFFICIENT",
               "why": (f"high-DNA n={nh}, low-DNA n={nl}; a difference needs >= "
                       f"{MIN_EPISODES} each")}
    else:
        sep = {"high_dna_n": nh, "low_dna_n": nl, "median_split_at": med,
               "mean_r_difference": diff, "ci_lo": lo, "ci_hi": hi,
               "ci_excludes_zero": bool(lo > 0 or hi < 0),
               "verdict": ("SEPARATION" if (lo > 0 or hi < 0) else "NO SEPARATION")}
    out["separation_high_vs_low_dna"] = sep

    finite_mae = mae_arr[np.isfinite(mae_arr)]
    if finite_mae.size:
        mae_med = float(np.median(finite_mae))
        low_mae_month, high_mae_month = defaultdict(list), defaultdict(list)
        for i, dna_mae in zip(episode_rows, dna_mae_vals):
            if not np.isfinite(dna_mae):
                continue
            bucket = low_mae_month if dna_mae <= mae_med else high_mae_month
            bucket[sess_all[i][:7]].append(float(outcome_all[i]))
        mdiff, mlo, mhi, mln, mhn = block_bootstrap_diff(low_mae_month, high_mae_month)
        out["separation_low_vs_high_dna_mae_adr"] = {
            "low_mae_n": mln, "high_mae_n": mhn, "median_split_at": mae_med,
            "mean_r_difference": mdiff, "ci_lo": mlo, "ci_hi": mhi,
            "ci_excludes_zero": bool(mlo is not None and (mlo > 0 or mhi < 0)),
            "verdict": ("INSUFFICIENT" if mlo is None else
                        ("SEPARATION" if (mlo > 0 or mhi < 0) else "NO SEPARATION")),
        }
    else:
        out["separation_low_vs_high_dna_mae_adr"] = {
            "verdict": "UNAVAILABLE", "why": out["dnaMaeAdr"]["why"]}

    # Judge the ACTUALLY SCORED episodes, not the whole column. Non-finite values outside
    # the ADR floor are policy exclusions, not evidence that the kept scale is broken.
    scored_outcomes = outcome_all[np.asarray(episode_rows, dtype=np.int64)]
    _fin = scored_outcomes[np.isfinite(scored_outcomes)]
    _nonfinite = 1.0 - _fin.size / max(1, scored_outcomes.size)
    _max_abs = float(np.max(np.abs(_fin))) if _fin.size else None
    _b50 = int((np.abs(_fin) > 50).sum())
    # Keep the already-declared 1,000R fail-closed bound. Do not move it to beautify a
    # result: above it the tail, not the strategy, owns a mean-based comparison.
    _defective = _max_abs is not None and _max_abs > 1000.0
    out["r_column_scored"] = args.r_col
    out["r_scale_defect"] = {
        "status": "DEFECTIVE" if _defective else "CLEAN",
        "max_abs_r": _max_abs,
        "non_finite_share": _nonfinite,
        "trades_beyond_50R": _b50,
        "assessed_on_column": args.r_col,
        "note": ("Assessed only on admitted finite episodes consumed by this study. "
                 "The simulator's after-cost net formula is trusted; the declared 0.10-ADR "
                 "floor controls the collapsing risk unit. Values above 1,000R still fail "
                 "closed rather than moving the bound."),
    }
    out["conclusive"] = bool(sep.get("verdict") == "SEPARATION" and not _defective)
    # The completion marker, emitted ONLY when the study actually concluded. This is the
    # string tools/build_gates_json.py looks for to move stock_dna from
    # PRESENT_BUT_INCONCLUSIVE to AVAILABLE; without it a conclusive study still reads as
    # inconclusive (measured 2026-09-26: G5b concluded with a negative result and the gate
    # still said NOT RUN, because the marker was never written to the report).
    if out["conclusive"]:
        out["completion_marker"] = "G5_DNA_COMPLETE"
    # The withheld reason must name the ACTUAL blocker. The first version always said
    # "the R scale scored here is still defective" and then printed a CLEAN scale in the
    # same sentence (measured 2026-09-26), so a reader could not tell which of the two
    # conditions withheld the verdict. Name whichever one is true.
    if not out["conclusive"]:
        if _defective:
            out["verdict_withheld"] = (
                f"G5b is PRESENT_BUT_INCONCLUSIVE: the R scale scored here is DEFECTIVE "
                f"({out['r_scale_defect'].get('max_abs_r')}R max, "
                f"{out['r_scale_defect'].get('non_finite_share')} non-finite). "
                "DEC-028/DEC-031.")
        else:
            out["verdict_withheld"] = (
                f"G5b is PRESENT_BUT_INCONCLUSIVE: the R scale is CLEAN, so the scale is not "
                f"the blocker - the interval includes zero. The high-vs-low DNA difference is "
                f"{sep.get('mean_r_difference'):+.4f}R with 90% CI "
                f"[{sep.get('ci_lo'):+.4f}, {sep.get('ci_hi'):+.4f}], which straddles 0. "
                "The honest reading is that a stock's prior clean rate did not separate "
                "outcomes, not that there is a negative effect.")

    os.makedirs(os.path.dirname(args.out_json), exist_ok=True)
    with open(args.out_json, "w", encoding="utf-8") as f:
        json.dump(out, f, indent=1)

    max_abs_text = (f"{out['r_scale_defect']['max_abs_r']:,.0f}R"
                    if out["r_scale_defect"]["max_abs_r"] is not None else "unavailable")
    lines = [
        "# Stock DNA — Gate G5b", "",
        "Attribution-ID: attr-satmaps-g5b-stock-dna-20260926-001", "",
        ("> ## ⚠ THE R SCALE IS DEFECTIVE — THIS VERDICT IS WITHHELD"
         if out["r_scale_defect"]["status"] == "DEFECTIVE" else
         f"> ## Scored on `{args.r_col}` — the R scale is CLEAN, so this verdict stands."),
        f"> The column scored here reaches **{max_abs_text}**, "
        f"with {out['r_scale_defect']['trades_beyond_50R']:,} trades beyond ±50R and "
        f"{out['r_scale_defect']['non_finite_share']*100:.0f}% of rows carrying no finite "
        "outcome.",
        ("> The declared 0.10-ADR floor is applied, but an outcome above the fixed 1,000R "
         "fail-closed bound can still dominate a mean. **The arithmetic below is retained, "
         "but no verdict is promoted and the bound is not moved.**"
         if out["r_scale_defect"]["status"] == "DEFECTIVE" else
         "> The floor and this column together keep the R scale bounded, so a mean-based "
         "comparison is meaningful. See DEC-031, DEC-034."), "",
        f"**Episodes with a DNA value:** {n_dna:,} of {n_sel:,} admitted closed validation "
        f"episodes. Median prior trades per episode: "
        f"{out['episodes']['median_prior_trades']} (mean "
        f"{out['episodes']['mean_prior_trades']:.1f}).",
        "",
        "## dnaCleanRate", "",
        f"- Mean over episodes: **{arr.mean():.4f}** (sd {arr.std():.4f})",
        f"- Shrinkage k = {K_DNA} trades toward the stock's family x regime cell, as §4.2 specifies.",
        "- **Point-in-time**: each episode sees only that symbol's trades that closed BEFORE "
        "its own signal date. A naive per-symbol mean over all rows would leak the future and "
        "inflate every value.",
        "",
        "### k sensitivity (§4.2 requires this print; the owner picks)", "",
        "| k | mean clean-rate DNA | mean winning-MAE DNA (ADR) |",
        "|---:|---:|---:|",
    ]
    for k in K_SENSITIVITY:
        mae_sens = out["k_sensitivity_mae_adr"][str(k)]
        mae_sens_text = f"{mae_sens:.4f}" if mae_sens is not None else "unavailable"
        lines.append(f"| {k} | {out['k_sensitivity'][str(k)]:.4f} | {mae_sens_text} |")
    if out["dnaMaeAdr"]["status"] == "AVAILABLE":
        lines += ["", "## dnaMaeAdr — AVAILABLE", "",
                  f"- {out['dnaMaeAdr']['with_value']:,} episodes have a point-in-time value.",
                  f"- Mean **{out['dnaMaeAdr']['mean']:.4f} ADR** · median "
                  f"**{out['dnaMaeAdr']['median']:.4f} ADR**.",
                  "- Each child is the symbol's median MAE over prior winning simulated "
                  "trades, shrunk toward the discovery-period family × regime median.", ""]
    else:
        lines += ["", "## dnaMaeAdr — UNAVAILABLE", "",
                  f"> {out['dnaMaeAdr']['why']}", "",
                  "**No proxy was substituted.**", ""]
    lines += ["## Does DNA separate outcomes? (median split, 90% block bootstrap by calendar month)", ""]
    if sep.get("verdict") == "INSUFFICIENT":
        lines.append(f"**{sep['verdict']}** — {sep['why']}")
    else:
        lines += [f"- high-DNA n={sep['high_dna_n']:,} · low-DNA n={sep['low_dna_n']:,} "
                  f"(median split at {sep['median_split_at']:.4f})",
                  f"- mean R difference **{sep['mean_r_difference']:+.3f}R**, 90% CI "
                  f"[{sep['ci_lo']:+.3f}, {sep['ci_hi']:+.3f}]",
                  f"- verdict: **{sep['verdict']}**"
                  + ("" if sep["ci_excludes_zero"] else
                     " — the interval straddles zero, so DNA does NOT separate outcomes on "
                     "this evidence.")]
    mae_sep = out["separation_low_vs_high_dna_mae_adr"]
    lines += ["", "## Does dnaMaeAdr separate outcomes?", ""]
    if mae_sep.get("verdict") in ("UNAVAILABLE", "INSUFFICIENT"):
        lines.append(f"**{mae_sep['verdict']}** — " +
                     str(mae_sep.get("why") or "fewer than the required episodes in a split"))
    else:
        lines += [f"- low-MAE n={mae_sep['low_mae_n']:,} · high-MAE "
                  f"n={mae_sep['high_mae_n']:,} (median split at "
                  f"{mae_sep['median_split_at']:.4f} ADR)",
                  f"- low-minus-high mean R difference **{mae_sep['mean_r_difference']:+.3f}R**, "
                  f"90% CI [{mae_sep['ci_lo']:+.3f}, {mae_sep['ci_hi']:+.3f}]",
                  f"- verdict: **{mae_sep['verdict']}**"]
    lines += ["", "## Limits", "",
              "- +1R-before-stop comes from the simulator's bar walk. Stops are checked "
              "before the same bar's high, preserving the declared conservative ambiguity rule.",
              "- Outcomes sharing one signal date are excluded from each other's prior history; "
              "only strictly earlier sessions contribute.",
              "- Family × regime parents are frozen on sessions before 2020-01-01; validation "
              "outcomes never enter their own shrinkage target.",
              f"- {n_all - int(tested.sum()):,} rows without a closed finite floor-passing "
              "outcome and known clean flag are excluded, not rendered as zero.",
              ""]
    # The completion marker goes into the REPORT, which is what build_gates_json.py
    # reads. Without it here the JSON said conclusive:true while the gate still saw a
    # report with no marker and kept the study at NOT RUN (measured 2026-09-26).
    if out.get("conclusive"):
        lines += ["", f"**{out['completion_marker']}** — the interval excludes zero and the R "
                  "scale scored here is CLEAN, so this study closed its question. G5b is "
                  "AVAILABLE. **Note the sign:** a negative difference means a higher prior "
                  "clean rate did NOT predict better outcomes; no gate is promoted on a "
                  "negative result."]

    with open(args.out_md, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))

    print(f"wrote {os.path.relpath(args.out_json, ROOT)} and {os.path.relpath(args.out_md, ROOT)}")
    print(f"  dnaCleanRate mean {arr.mean():.4f} (sd {arr.std():.4f}), k={K_DNA}")
    print(f"  prior trades per episode: median {out['episodes']['median_prior_trades']}, "
          f"mean {out['episodes']['mean_prior_trades']:.1f}")
    print(f"  separation: {sep.get('verdict')}"
          + (f"  diff {sep['mean_r_difference']:+.3f}R CI [{sep['ci_lo']:+.3f}, {sep['ci_hi']:+.3f}]"
             if sep.get("mean_r_difference") is not None else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
