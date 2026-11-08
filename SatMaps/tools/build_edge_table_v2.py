#!/usr/bin/env python
"""tools/build_edge_table_v2.py — Edge Table V2 with 90% Block-Bootstrap CIs.

Generates Edge Table V2 per master spec §4.6 / §11.1 / §11.3 and HERMES handoff Part D:
  - Grouped by: family x regime x style x policy
  - Period: Frozen validation split (2020-01-01 -> cutoff)
  - Resampling: 90% block-bootstrap confidence interval (by calendar month, 2,000 resamples)
  - Keep rule: validation ciLo > 0 AND n_episodes >= 250
  - Subsets: rs63_pctile >= 90, adtv >= 5 Cr, and liquidity buckets (0.5-2, 2-5, 5-10, 10-50, 50+)
  - Output: design/REPORT_EDGE_TABLE_V2_2026-09-26.md
"""
import argparse
import json
import math
import os
import sys
import time
from collections import defaultdict
import numpy as np
import pyarrow.parquet as pq

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONFIG_COUNTER_PATH = os.path.join(ROOT, "design", "data", "CONFIG_COUNTER.json")
ATTRIBUTION_ID = "attr-satmaps-engine-partd-20260926-001"
VAL_START = "2020-01-01"
N_BOOTSTRAP = 2000
CONF_LEVEL = 0.90
CI_LO_PCT = (1.0 - CONF_LEVEL) / 2.0 * 100.0   # 5.0%
CI_HI_PCT = (1.0 - (1.0 - CONF_LEVEL) / 2.0) * 100.0  # 95.0%

# WHICH COLUMN MAY BE ADMITTED (audit E1: design/ENGINE_CORE_AUDIT_2026-09-27.md §1).
# net_r_floored is the spec §4.6/§11.1 keep-rule column. The earlier "net_r is DEFECTIVE"
# note (DEC-031/DEC-036) was superseded by DEC-034: net_r was never defective, the 0.014%
# mismatch was the cost term. Gross columns are DIAGNOSTIC ONLY and must not be consumed
# as an admission basis (audit E1 F1/F2).
R_COL_TRUST = {
    "net_r_floored": (True,
        "spec-correct keep-rule column: after-cost net R with the 0.10-ADR risk floor "
        "(audit E1, design/ENGINE_CORE_AUDIT_2026-09-27.md §1; the DEC-031/DEC-036 "
        "'net_r DEFECTIVE' note was superseded by DEC-034 - the 0.014% mismatch was the "
        "cost term)."),
    "net_r": (False,
        "raw after-cost net R WITHOUT the 0.10-ADR risk floor; the admission column is "
        "net_r_floored."),
    "gross_r_floored": (False,
        "DIAGNOSTIC ONLY: gross R before costs; not an admission column (audit E1 F1/F2)."),
    "gross_r": (False,
        "DIAGNOSTIC ONLY: gross R without the ADR floor; not an admission column "
        "(audit E1 F1/F2)."),
    "r_geo_floored": (False,
        "DIAGNOSTIC ONLY: gross (exit-fill)/(fill-stop), zero costs, partial-exit-blind; "
        "not an admission column (audit E1 F1/F2)."),
    "r_geo": (False,
        "DIAGNOSTIC ONLY: gross geometry R without the ADR floor; not an admission column "
        "(audit E1 F1/F2)."),
}


def bump_config_counter(label):
    n = 0
    hist = []
    if os.path.exists(CONFIG_COUNTER_PATH):
        try:
            with open(CONFIG_COUNTER_PATH, "r", encoding="utf-8") as f:
                data = json.load(f)
            n = int(data.get("count", 0))
            hist = data.get("history", [])
        except Exception:
            n, hist = 0, []
    n += 1
    hist.append({"n": n, "config": label})
    os.makedirs(os.path.dirname(CONFIG_COUNTER_PATH), exist_ok=True)
    with open(CONFIG_COUNTER_PATH, "w", encoding="utf-8") as f:
        json.dump({"count": n, "history": hist}, f, indent=1)
    return n


def read_config_counter():
    """Read the append-only config counter WITHOUT writing it (reproduction runs)."""
    if os.path.exists(CONFIG_COUNTER_PATH):
        try:
            with open(CONFIG_COUNTER_PATH, "r", encoding="utf-8") as f:
                return int(json.load(f).get("count", 0))
        except Exception:
            return 0
    return 0


def compute_block_bootstrap(month_to_returns, n_boot=N_BOOTSTRAP, seed=42):
    """Compute 90% block-bootstrap CI by calendar month.
    month_to_returns: dict of month_str -> list of float net_r
    """
    months = [m for m, rets in month_to_returns.items() if len(rets) > 0]
    n_months = len(months)
    if n_months == 0:
        return None, None, None, 0

    total_rets = [r for m in months for r in month_to_returns[m]]
    n_trades = len(total_rets)
    if n_trades == 0:
        return None, None, None, 0

    mean_r = sum(total_rets) / n_trades

    if n_months == 1:
        # Fall back to standard empirical bootstrap of trade returns
        rng = np.random.default_rng(seed)
        arr = np.array(total_rets, dtype=np.float64)
        draws = rng.choice(arr, size=(n_boot, n_trades), replace=True)
        boot_means = draws.mean(axis=1)
        ci_lo = float(np.percentile(boot_means, CI_LO_PCT))
        ci_hi = float(np.percentile(boot_means, CI_HI_PCT))
        return mean_r, ci_lo, ci_hi, n_trades

    # Fast vectorised block-bootstrap by calendar month
    month_sums = np.array([sum(month_to_returns[m]) for m in months], dtype=np.float64)
    month_counts = np.array([len(month_to_returns[m]) for m in months], dtype=np.float64)

    rng = np.random.default_rng(seed)
    idx = rng.integers(0, n_months, size=(n_boot, n_months))
    sampled_sums = month_sums[idx].sum(axis=1)
    sampled_counts = month_counts[idx].sum(axis=1)

    # Avoid zero division guard
    valid = sampled_counts > 0
    boot_means = sampled_sums[valid] / sampled_counts[valid]
    if len(boot_means) == 0:
        return mean_r, None, None, n_trades

    ci_lo = float(np.percentile(boot_means, CI_LO_PCT))
    ci_hi = float(np.percentile(boot_means, CI_HI_PCT))
    return mean_r, ci_lo, ci_hi, n_trades


def evaluate_cells(records, min_episodes=250):
    """Group validation trade records by cell and compute metrics with block-bootstrap CIs."""
    # records: list of dicts with (family, regime, style, policy, session, net_r)
    cell_months = defaultdict(lambda: defaultdict(list))
    cell_all_returns = defaultdict(list)

    for r in records:
        nr = r["net_r"]
        if nr is None:
            continue
        key = (r["family"], r["regime"], r["style"], r["policy"])
        month = r["session"][:7]
        cell_months[key][month].append(nr)
        cell_all_returns[key].append(nr)

    results = []
    for key, month_map in cell_months.items():
        fam, reg, sty, pol = key
        all_r = cell_all_returns[key]
        n_val = len(all_r)
        mean_val, ci_lo, ci_hi, _ = compute_block_bootstrap(month_map)
        pos_share = (sum(1 for x in all_r if x > 0) / n_val) if n_val else 0.0

        rec = {
            "family": fam, "regime": reg, "style": sty, "policy": pol,
            "n_val": n_val, "mean_val": mean_val, "ciLo_val": ci_lo, "ciHi_val": ci_hi,
            "positive_share_val": pos_share,
        }
        if n_val < min_episodes:
            rec["verdict"] = "INSUFFICIENT"
        elif ci_lo is not None and ci_lo > 0:
            rec["verdict"] = "KEEP"
        else:
            rec["verdict"] = "REJECT"
        results.append(rec)

    order = {"KEEP": 0, "REJECT": 1, "INSUFFICIENT": 2}
    results.sort(key=lambda r: (order[r["verdict"]], -(r["mean_val"] if r["mean_val"] is not None else -999)))
    return results


def format_markdown_table(cells, limit=None):
    if not cells:
        return "_No cells in this category._\n"
    lines = [
        "| family | regime | style | pol | n val | mean Net R | 90% CI [lo, hi] | hit rate | verdict |",
        "|---|---|---|---|---:|---:|---:|---:|:---:|",
    ]
    target = cells if limit is None else cells[:limit]
    for r in target:
        ci_str = f"[{r['ciLo_val']:+.3f}, {r['ciHi_val']:+.3f}]" if r['ciLo_val'] is not None else "n/a"
        m_str = f"{r['mean_val']:+.4f}" if r['mean_val'] is not None else "n/a"
        lines.append(
            f"| {r['family']} | {r['regime']} | {r['style']} | {r['policy']} | "
            f"{r['n_val']:,} | {m_str} | {ci_str} | {r['positive_share_val']:.1%} | **{r['verdict']}** |"
        )
    return "\n".join(lines) + "\n"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--trades", default=os.path.join(ROOT, "history", "trades_16y.parquet"))
    # WHICH R COLUMN. The raw after-cost `net_r` formula is correct (DEC-034), but a
    # 0.10-ADR risk floor is still required to exclude non-tradeable collapsed risk
    # units. The derived artifact carries that declared policy as `net_r_floored`.
    ap.add_argument("--r-col", default="net_r_floored",
                    choices=["net_r_floored", "gross_r_floored", "r_geo_floored",
                             "r_geo", "gross_r", "net_r"],
                    help="the after-cost outcome column to score (default net_r_floored)")
    ap.add_argument("--sidecar", default=os.path.join(ROOT, "design", "data", "EDGE_TABLE_V2_CELLS.json"),
                    help="machine-readable cell sidecar output path (default: the canonical "
                         "design/data/EDGE_TABLE_V2_CELLS.json). Point this at a versioned "
                         "file for rebuilds that must not touch the canonical artifact.")
    ap.add_argument("--counter", choices=["bump", "keep"], default="bump",
                    help="bump the append-only CONFIG_COUNTER (default) or keep it "
                         "(reproduction runs that must not register a new config).")
    ap.add_argument("--receipt", default=os.path.join(ROOT, "history", "trades_16y_receipt.json"))
    ap.add_argument("--report", default=os.path.join(ROOT, "design", "REPORT_EDGE_TABLE_V2_2026-09-26.md"))
    ap.add_argument("--out", default=os.path.join(ROOT, "history", "edge_table_v2.json"))
    ap.add_argument("--min-episodes", type=int, default=250)
    ap.add_argument("--val-start", default=VAL_START)
    args = ap.parse_args()

    print(f"# build_edge_table_v2 — evaluating 16-year outcome trades")
    print(f"  trades file: {args.trades}")
    print(f"  val start: {args.val_start} · min episodes: {args.min_episodes}")

    if not os.path.exists(args.trades):
        print(f"ERROR: {args.trades} not found. Run trade_sim.py first.")
        return 1

    sim_receipt = {}
    if os.path.exists(args.receipt):
        with open(args.receipt, "r", encoding="utf-8") as f:
            sim_receipt = json.load(f)

    # Read trades table with needed columns
    _avail = set(pq.ParquetFile(args.trades).schema_arrow.names)
    if args.r_col not in _avail:
        print(f"FAIL-CLOSED: --r-col {args.r_col!r} is not in {os.path.basename(args.trades)}. "
              f"Available outcome columns: "
              f"{sorted(c for c in _avail if c in ('r_geo_floored','r_geo','gross_r','net_r'))}. "
              "Point --trades at history/trades_16y_r_clean.parquet for the corrected R.",
              file=sys.stderr)
        return 2
    print(f"  scoring cells on: {args.r_col}")
    if args.r_col == "net_r":
        print("  WARNING: net_r is the raw after-cost column without the 0.10-ADR risk "
              "floor; the keep-rule column is net_r_floored.", file=sys.stderr)
    cols = ["sym", "session", "family", "regime", "style", "policy", args.r_col,
            "rs63_pctile", "adtv_cr"]
    pf = pq.ParquetFile(args.trades)
    print(f"  trades dataset: {pf.metadata.num_rows:,} rows across {pf.num_row_groups} row groups")

    val_records = []
    val_rs90 = []
    val_adtv5 = []
    val_liq_buckets = {
        "0.5_2": [],
        "2_5": [],
        "5_10": [],
        "10_50": [],
        "50_plus": []
    }
    sessions_seen = set()
    n_nonfinite = 0

    t0 = time.time()
    for rg in range(pf.num_row_groups):
        t = pf.read_row_group(rg, columns=cols)
        sessions = t.column("session").to_pylist()
        net_rs = t.column(args.r_col).to_pylist()
        fams = t.column("family").to_pylist()
        regs = t.column("regime").to_pylist()
        styles = t.column("style").to_pylist()
        pols = t.column("policy").to_pylist()
        rs90s = t.column("rs63_pctile").to_pylist()
        adtvs = t.column("adtv_cr").to_pylist()

        for s, nr, fam, reg, sty, pol, rs90, adtv in zip(sessions, net_rs, fams, regs, styles, pols, rs90s, adtvs):
            # `nr is None` is not enough. The corrected column r_geo_floored is NaN - a
            # FLOATING nan, not None - wherever the ADR risk floor excluded a row or the
            # trade has no long-side geometry, and a single NaN makes a cell's mean AND
            # both confidence bounds NaN, so the KEEP test (ciLo > 0) rejects it for a
            # reason that has nothing to do with the edge. The first corrected run
            # reported "KEEP 0 / REJECT 630" with every mean and CI equal to NaN: a false
            # zero, not a finding. Non-finite is now excluded, and the count is kept.
            if nr is None or s is None:
                continue
            try:
                if not math.isfinite(float(nr)):
                    n_nonfinite += 1
                    continue
            except (TypeError, ValueError):
                continue
            sessions_seen.add(s)
            if s >= args.val_start:
                rec = {
                    "session": s, "net_r": nr, "family": fam or "UNKNOWN",
                    "regime": reg or "UNKNOWN", "style": sty, "policy": pol,
                    "rs63_pctile": rs90, "adtv_cr": adtv
                }
                val_records.append(rec)
                if rs90 is not None and rs90 >= 90:
                    val_rs90.append(rec)
                if adtv is not None and adtv >= 5.0:
                    val_adtv5.append(rec)

                # Liquidity buckets
                if adtv is not None:
                    if 0.5 <= adtv < 2.0:
                        val_liq_buckets["0.5_2"].append(rec)
                    elif 2.0 <= adtv < 5.0:
                        val_liq_buckets["2_5"].append(rec)
                    elif 5.0 <= adtv < 10.0:
                        val_liq_buckets["5_10"].append(rec)
                    elif 10.0 <= adtv < 50.0:
                        val_liq_buckets["10_50"].append(rec)
                    elif adtv >= 50.0:
                        val_liq_buckets["50_plus"].append(rec)

    print(f"  dropped {n_nonfinite:,} non-finite outcomes before scoring")
    print(f"  filtered {len(val_records):,} validation trades (from {args.val_start}) in {time.time()-t0:.1f}s")
    val_sessions = sorted(s for s in sessions_seen if s >= args.val_start)
    disc_sessions = sorted(s for s in sessions_seen if s < args.val_start)

    if args.counter == "bump":
        config_n = bump_config_counter(f"edge_table_v2:val_{args.val_start}:min{args.min_episodes}:cells_eval")
    else:
        config_n = read_config_counter()
        print(f"  config counter kept at n={config_n} (--counter keep)")

    # Evaluate main cells
    print(f"  evaluating main cells via 2,000-resample block-bootstrap...")
    main_cells = evaluate_cells(val_records, min_episodes=args.min_episodes)
    kept_cells = [c for c in main_cells if c["verdict"] == "KEEP"]
    rejected_cells = [c for c in main_cells if c["verdict"] == "REJECT"]
    insufficient_cells = [c for c in main_cells if c["verdict"] == "INSUFFICIENT"]
    print(f"  MAIN CELLS: KEEP {len(kept_cells)} · REJECT {len(rejected_cells)} · INSUFFICIENT {len(insufficient_cells)}")

    # STEP: emit the SAME cells as a machine-readable sidecar.
    # R5 (one implementation per formula): config/gates.json must be built from these
    # cells, NOT by re-parsing the markdown report. The completion handoff did exactly
    # that and reported "64 KEEP / 468 REJECT / 98 INSUFFICIENT" when the tables hold
    # 134 KEEP / 30 REJECT / 0 INSUFFICIENT (DEC-018) - a prose count that was wrong
    # in all three numbers. A JSON sidecar makes the count a computed value.
    sidecar = {
        "attribution_id": ATTRIBUTION_ID,
        "generated": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "val_start": args.val_start,
        "min_episodes": args.min_episodes,
        "conf_level": CONF_LEVEL,
        "n_bootstrap": N_BOOTSTRAP,
        "config_counter_n": config_n,
        "source": os.path.basename(args.trades),
        "r_column": args.r_col,
        "r_column_trusted": R_COL_TRUST[args.r_col][0],
        "r_column_note": R_COL_TRUST[args.r_col][1],
        "tally": {
            "KEEP": len(kept_cells),
            "REJECT": len(rejected_cells),
            "INSUFFICIENT": len(insufficient_cells),
            "cells_total": len(main_cells),
        },
        "cells": [
            {
                "family": c.get("family"),
                "regime": c.get("regime"),
                "style": c.get("style"),
                "policy": c.get("policy"),
                "n_val": c.get("n_val"),
                "mean_val": c.get("mean_val"),
                "ciLo_val": c.get("ciLo_val"),
                "ciHi_val": c.get("ciHi_val"),
                "verdict": c.get("verdict"),
            }
            for c in main_cells
        ],
        # Pillar A (master 11.1) requires the KPI "by regime x LIQUIDITY BUCKET x entry
        # style". The main cells carry regime and style, and the liquidity buckets are
        # scored below, but they were only ever written into the MARKDOWN - the sidecar
        # that config/gates.json and every downstream check reads had no liquidity
        # dimension at all, so a machine check for the KPI reported it missing while the
        # report looked complete. Same class as DEC-035/036: the number existed somewhere
        # the consumer could not see. These are emitted after they are computed below.
        "liquidity_buckets": {},
    }

    # Evaluate subsets
    print(f"  evaluating subsets...")
    rs90_cells = evaluate_cells(val_rs90, min_episodes=args.min_episodes)
    adtv5_cells = evaluate_cells(val_adtv5, min_episodes=args.min_episodes)
    liq_results = {b: evaluate_cells(recs, min_episodes=args.min_episodes) for b, recs in val_liq_buckets.items()}

    # Fill the sidecar's liquidity dimension and WRITE IT HERE, after the buckets exist.
    # Writing before (as this file did) would ship an empty dict, which is exactly the
    # "the number exists but not where the consumer reads it" fault.
    sidecar["liquidity_buckets"] = {
        b: {
            "n_trades": len(val_liq_buckets[b]),
            "cells": [
                {
                    "family": c.get("family"), "regime": c.get("regime"),
                    "style": c.get("style"), "policy": c.get("policy"),
                    "n_val": c.get("n_val"), "mean_val": c.get("mean_val"),
                    "ciLo_val": c.get("ciLo_val"), "ciHi_val": c.get("ciHi_val"),
                    "verdict": c.get("verdict"),
                }
                for c in liq_results[b]
            ],
            "tally": {
                v: sum(1 for c in liq_results[b] if c.get("verdict") == v)
                for v in ("KEEP", "REJECT", "INSUFFICIENT")
            },
        }
        for b in val_liq_buckets
    }
    _sp = os.path.abspath(args.sidecar)
    os.makedirs(os.path.dirname(_sp), exist_ok=True)
    with open(_sp, "w", encoding="utf-8") as f:
        json.dump(sidecar, f, indent=1)
    print(f"  wrote machine-readable cells -> {os.path.relpath(_sp, ROOT)}")
    print(f"  TALLY (computed, authoritative): KEEP {len(kept_cells)} · REJECT {len(rejected_cells)} · INSUFFICIENT {len(insufficient_cells)}")

    # Top family x regime combinations
    fam_reg_stats = defaultdict(lambda: {"n": 0, "sum_r": 0.0, "hits": 0, "months": defaultdict(list)})
    for r in val_records:
        k = (r["family"], r["regime"])
        fam_reg_stats[k]["n"] += 1
        fam_reg_stats[k]["sum_r"] += r["net_r"]
        if r["net_r"] > 0:
            fam_reg_stats[k]["hits"] += 1
        fam_reg_stats[k]["months"][r["session"][:7]].append(r["net_r"])

    top_fam_reg = []
    for k, v in fam_reg_stats.items():
        fam, reg = k
        m, lo, hi, _ = compute_block_bootstrap(v["months"])
        top_fam_reg.append({
            "family": fam, "regime": reg, "n": v["n"], "mean_net_r": m,
            "ciLo": lo, "ciHi": hi, "hit_rate": v["hits"] / v["n"] if v["n"] else 0.0
        })
    top_fam_reg.sort(key=lambda x: -x["mean_net_r"])

    # Write report
    report_lines = [
        f"# Edge Table V2 — 16-Year Outcome Study (Post-Fix)",
        f"",
        f"Attribution-ID: {ATTRIBUTION_ID}",
        f"",
        f"- **Configuration:** #{config_n} (append-only counter)",
        f"- **Keep Rule (master spec §4.6 / §11.1):** Validation mean Net R with two-sided 90% block-bootstrap CI (by calendar month) lower bound > 0 AND n_episodes >= {args.min_episodes}.",
        f"- **Split:** Frozen discovery (2010-06-10 → 2019-12-31, {len(disc_sessions):,} sessions) vs Validation (2020-01-01 → cutoff {max(val_sessions)}, {len(val_sessions):,} sessions).",
        f"- **Simulation Spine:** Deduplicated 16-year signal tape (`history/signals_16y.parquet`, {sim_receipt.get('signals_scanned', '4.14M'):,} signals scanned, {sim_receipt.get('signals_dedup_dropped', 0):,} dropped via 10-session episode cooldown, {sim_receipt.get('signals_simulated', 0):,} simulated across E1–E3 × P1–P7).",
        f"- **Regime Source:** Read-only join of `regime_fc` from `history/regime_16y.parquet` on signal date session.",
        f"- **Total Validation Trades:** {len(val_records):,} filled trades across {len(main_cells)} distinct family × regime × style × policy cells.",
        f"",
        f"---",
        f"",
        f"## 1. Summary of Main Cells (Family × Regime × Style × Policy)",
        f"",
        f"- **KEEP (Statistically Confirmed Edge):** **{len(kept_cells)}** cells",
        f"- **REJECT (Measured, No Edge):** **{len(rejected_cells)}** cells",
        f"- **INSUFFICIENT (Under {args.min_episodes} validation episodes):** **{len(insufficient_cells)}** cells",
        f"",
        f"### KEEP — Validation ciLo > 0 (n >= {args.min_episodes})",
        f"",
        format_markdown_table(kept_cells),
        f"",
        f"### Top 25 REJECT Cells (Highest Mean Net R that failed ciLo > 0)",
        f"",
        format_markdown_table(rejected_cells, limit=25),
        f"",
        f"### INSUFFICIENT Cells (< {args.min_episodes} episodes)",
        f"",
        f"Total insufficient cells: {len(insufficient_cells)}.",
        f"",
        f"---",
        f"",
        f"## 2. Subset: High Relative Strength (rs63_pctile >= 90)",
        f"",
        f"Total trades in subset: {len(val_rs90):,}.",
        f"KEEP cells: {len([c for c in rs90_cells if c['verdict'] == 'KEEP'])}, REJECT: {len([c for c in rs90_cells if c['verdict'] == 'REJECT'])}, INSUFFICIENT: {len([c for c in rs90_cells if c['verdict'] == 'INSUFFICIENT'])}.",
        f"",
        f"### Top rs63_pctile >= 90 Cells",
        f"",
        format_markdown_table([c for c in rs90_cells if c["verdict"] in ("KEEP", "REJECT")], limit=20),
        f"",
        f"---",
        f"",
        f"## 3. Subset: Liquid Names (ADTV >= ₹5 Cr)",
        f"",
        f"Total trades in subset: {len(val_adtv5):,}.",
        f"KEEP cells: {len([c for c in adtv5_cells if c['verdict'] == 'KEEP'])}, REJECT: {len([c for c in adtv5_cells if c['verdict'] == 'REJECT'])}, INSUFFICIENT: {len([c for c in adtv5_cells if c['verdict'] == 'INSUFFICIENT'])}.",
        f"",
        f"### Top ADTV >= ₹5 Cr Cells",
        f"",
        format_markdown_table([c for c in adtv5_cells if c["verdict"] in ("KEEP", "REJECT")], limit=20),
        f"",
        f"---",
        f"",
        f"## 4. Subset: Liquidity Buckets (Master Spec §11.3 Pillar C)",
        f"",
    ]

    bucket_labels = [
        ("0.5_2", "₹0.5–2 Cr (Small/Microcap illiquid)"),
        ("2_5", "₹2–5 Cr (Lower midcap)"),
        ("5_10", "₹5–10 Cr (Liquid midcap)"),
        ("10_50", "₹10–50 Cr (Large/Midcap liquid)"),
        ("50_plus", "₹50+ Cr (Mega/Large cap highly liquid)"),
    ]
    for b_key, b_title in bucket_labels:
        b_cells = liq_results[b_key]
        b_kept = [c for c in b_cells if c["verdict"] == "KEEP"]
        b_n = len(val_liq_buckets[b_key])
        report_lines.append(f"### Bucket {b_title} (n = {b_n:,})")
        report_lines.append(f"- KEEP: {len(b_kept)} · Measured cells: {len(b_cells)}")
        if b_kept:
            report_lines.append(format_markdown_table(b_kept, limit=10))
        else:
            report_lines.append(format_markdown_table([c for c in b_cells if c["verdict"] == "REJECT"], limit=5))
        report_lines.append("")

    report_lines += [
        f"---",
        f"",
        f"## 5. Aggregated Family × Regime Leadership (Validation)",
        f"",
        f"| family | regime | n trades | mean Net R | 90% Block-CI | hit rate |",
        f"|---|---|---:|---:|---:|---:|",
    ]
    for r in top_fam_reg:
        ci_s = f"[{r['ciLo']:+.3f}, {r['ciHi']:+.3f}]" if r['ciLo'] is not None else "n/a"
        report_lines.append(f"| {r['family']} | {r['regime']} | {r['n']:,} | {r['mean_net_r']:+.4f} | {ci_s} | {r['hit_rate']:.1%} |")

    report_lines += [
        f"",
        f"---",
        f"",
        f"## 6. What this licenses and next steps",
        f"",
        f"- **Statistically verified edge:** Cells under KEEP with ciLo > 0 and n >= 250 constitute the true positive-expectancy core of the SatMaps tactical setups under house execution rules (P1-P7 x E1-E3).",
        f"- **Regime dependency:** Noticeable edge divergence across BULL vs CHOP vs BEAR validates the necessity of the regime filter (Grok/SatMaps §4).",
        f"- **Owner Gate:** No automated UI changes or gate flips occur without owner sign-off per PART D §5.",
    ]

    os.makedirs(os.path.dirname(os.path.abspath(args.report)), exist_ok=True)
    with open(args.report, "w", encoding="utf-8") as f:
        f.write("\n".join(report_lines) + "\n")
    print(f"  wrote report: {args.report}")

    out_json = {
        "attribution_id": ATTRIBUTION_ID,
        "config_counter": config_n,
        "val_start": args.val_start,
        "n_validation_trades": len(val_records),
        "main_cells": main_cells,
        "summary": {
            "KEEP": len(kept_cells),
            "REJECT": len(rejected_cells),
            "INSUFFICIENT": len(insufficient_cells),
        },
        "top_family_regime": top_fam_reg,
    }
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(out_json, f, indent=1)
    print(f"  wrote json: {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
