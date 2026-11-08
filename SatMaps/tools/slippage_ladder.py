#!/usr/bin/env python
"""tools/slippage_ladder.py — Pillar C (master §11.3): the slippage ladder.

WHY. Master §11.3 specifies a per-bucket slippage model on top of the 0.35% round-trip
cost: an extra per side of

    ₹0.5-2 Cr  0.50%      ₹2-5 Cr  0.30%      ₹5-10 Cr  0.15%
    ₹10-50 Cr 0.05%       ₹50+ Cr  0.02%

with a sensitivity run at 2x these values. That ladder has never been run. DEC-042 found
the edge concentrating in the ILLIQUID bucket - 60 KEEP cells at ₹0.5-2 Cr against 17-27
in every liquid bucket - and an edge that lives where fills are hardest is the first thing
a slippage ladder should interrogate. An unpriced cost that grows as liquidity falls is the
classic way a simulated edge turns out to be a fill assumption.

HOW THE DRAG IS COMPUTED, and this is the whole method:

    entry' = entry x (1 + s)          (we buy slightly worse)
    exit'  = exit  x (1 - s)          (we sell slightly worse)
    R'     = (exit' - entry') / risk  =  R  -  s x (exit + entry) / risk

So the drag in R units is s x (exit + entry) / risk - it scales with how TIGHT the stop is,
not with the entry price. A 2% stop carries 50x the drag of a 0.04% stop at the same
slippage. The simulator's per-trade `net_r` already includes the 0.35% round trip; this
ADDS the bucket slippage on top, which is what §11.3 asks for. It never replaces a
recorded cost with an assumed one.

WHAT IT ANSWERS: for each KEEP cell, does the edge survive the ladder at 1x and at 2x? A
cell that fails 2x is reported as such and is NOT promoted - §11.3's decision the study
informs is whether any family earns a lower liquidity line, and a family that only works
before slippage does not earn one.

LIMITS, stated in the output rather than buried:
  * Slippage is modelled as a fixed per-side PERCENTAGE of price. It does not depend on the
    order's size relative to ADTV, so a ₹2-lakh order in a ₹0.5-Cr-ADTV name is charged the
    same 0.50% as a ₹2-cr one. The per-name position cap in §11.3 (<= 1% of ADTV) is the
    thing that keeps this conservative - but the cap is NOT enforced here, so the ladder is
    an optimistic floor on cost for any name where the cap binds.
  * The exit side assumes the same slippage as the entry. A stop-out is often worse than
    this (gap fills, circuit limits), and the simulator already applies its own conservative
    gap/circuit rules; this study does not double-count them nor credit them.
  * A `r_geo_floored` is null where the 0.10-ADR risk floor excluded the row; those rows
    are EXCLUDED and counted, never scored as zero.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import datetime

import numpy as np
import pyarrow.parquet as pq

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# master §11.3, verbatim. Keys are the bucket, values the extra slippage PER SIDE.
SLIPPAGE = {
    "0.5_2": 0.0050,
    "2_5": 0.0030,
    "5_10": 0.0015,
    "10_50": 0.0005,
    "50_plus": 0.0002,
}
BUCKET_ORDER = ["0.5_2", "2_5", "5_10", "10_50", "50_plus"]
MIN_EPISODES = 250
SENSITIVITY = (1.0, 2.0)


def bucket_of(adtv: np.ndarray) -> np.ndarray:
    """Bucket index per row; -1 for ADTV below the lowest defined bucket."""
    b = np.full(len(adtv), -1, dtype=np.int8)
    a = adtv
    b[(a >= 0.5) & (a < 2.0)] = 0
    b[(a >= 2.0) & (a < 5.0)] = 1
    b[(a >= 5.0) & (a < 10.0)] = 2
    b[(a >= 10.0) & (a < 50.0)] = 3
    b[a >= 50.0] = 4
    return b


def mean_ci(x: np.ndarray, w: int = 2000, alpha: float = 0.10, chunk: int = 200, seed: int = 20260926):
    """Bootstrap mean + percentile CI, chunked so memory stays bounded at any n."""
    x = x[np.isfinite(x)]
    n = len(x)
    if n == 0:
        return (float("nan"),) * 3 + (0,)
    m = float(x.mean())
    if n < 30:
        return m, m, m, n
    rng = np.random.default_rng(seed)
    means = np.empty(w, dtype=np.float64)
    done = 0
    while done < w:
        b = min(chunk, w - done)
        idx = rng.integers(0, n, size=(b, n))
        means[done:done + b] = x[idx].mean(axis=1)
        done += b
        del idx
    lo, hi = np.percentile(means, [100 * alpha / 2, 100 * (1 - alpha / 2)])
    return m, float(lo), float(hi), n


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--trades", default=os.path.join(ROOT, "history", "trades_16y_r_clean.parquet"))
    ap.add_argument("--cells", default=os.path.join(ROOT, "design", "data", "EDGE_TABLE_V2_CELLS.json"))
    ap.add_argument("--r-col", default="r_geo_floored")
    ap.add_argument("--out", default=os.path.join(ROOT, "design", "data", "SLIPPAGE_LADDER.json"))
    ap.add_argument("--report", default=os.path.join(ROOT, "design", "REPORT_SLIPPAGE_LADDER_2026-09-26.md"))
    args = ap.parse_args()

    for p in (args.trades, args.cells):
        if not os.path.exists(p):
            print(f"FAIL-CLOSED: {p} absent", file=sys.stderr)
            return 2

    with open(args.cells, encoding="utf-8") as f:
        cells_doc = json.load(f)
    src_col = cells_doc.get("r_column")
    if src_col and src_col != args.r_col:
        print(f"FAIL-CLOSED: the cell sidecar was scored on {src_col!r} but this ladder is "
              f"asked for {args.r_col!r}. A ladder on a different outcome column than the "
              "cells it is testing would answer a different question.", file=sys.stderr)
        return 2
    if cells_doc.get("r_column_trusted") is False:
        print("FAIL-CLOSED: the cell sidecar records an UNTRUSTED r column.", file=sys.stderr)
        return 2

    admitted = {(c["family"], c["regime"], c["style"], c["policy"])
                for c in cells_doc.get("cells", []) if c.get("verdict") == "KEEP"}
    print(f"slippage ladder: {len(admitted)} admitted KEEP cells to test")
    if not admitted:
        print("FAIL-CLOSED: no admitted cells.", file=sys.stderr)
        return 2

    cols = ["family", "regime", "style", "policy", "fill", "stop", "exit", "adtv_cr", "open"]
    have = set(pq.ParquetFile(args.trades).schema_arrow.names)
    missing = [c for c in cols + [args.r_col] if c not in have]
    if missing:
        print(f"FAIL-CLOSED: the trade artifact lacks {missing}", file=sys.stderr)
        return 2

    t = pq.read_table(args.trades, columns=cols + [args.r_col])
    n_all = t.num_rows
    fam = np.asarray([str(x) for x in t.column("family").to_pylist()])
    reg = np.asarray([str(x) for x in t.column("regime").to_pylist()])
    sty = np.asarray([str(x) for x in t.column("style").to_pylist()])
    pol = np.asarray([str(x) for x in t.column("policy").to_pylist()])
    fill = np.asarray(t.column("fill").to_numpy(zero_copy_only=False), dtype=np.float64)
    stop = np.asarray(t.column("stop").to_numpy(zero_copy_only=False), dtype=np.float64)
    ex = np.asarray(t.column("exit").to_numpy(zero_copy_only=False), dtype=np.float64)
    adtv = np.asarray(t.column("adtv_cr").to_numpy(zero_copy_only=False), dtype=np.float64)
    op = np.asarray(t.column("open").to_numpy(zero_copy_only=False), dtype=bool)
    r = np.asarray(t.column(args.r_col).to_numpy(zero_copy_only=False), dtype=np.float64)
    print(f"  rows {n_all:,}")

    adm = np.array([(f, g, s, p) in admitted for f, g, s, p in zip(fam, reg, sty, pol)])
    geo = np.isfinite(fill) & np.isfinite(stop) & np.isfinite(ex) & (fill > stop) & (fill > 0)
    rfin = np.isfinite(r)
    sel = adm & geo & rfin & (~op)
    n_no_r = int((adm & geo & (~op) & ~rfin).sum())
    b = bucket_of(adtv)
    n_below = int((sel & (b < 0)).sum())
    print(f"  admitted-cell episodes: {int(adm.sum()):,}")
    print(f"  closed, geometric, finite-R: {int(sel.sum()):,}")
    print(f"  excluded, no finite R after the risk floor: {n_no_r:,}")
    print(f"  excluded, ADTV below the lowest bucket (₹0.5 Cr): {n_below:,}")

    if sel.sum() < MIN_EPISODES:
        print("FAIL-CLOSED: fewer than 250 usable episodes; the ladder stays NOT RUN.",
              file=sys.stderr)
        return 2

    # rows in no bucket cannot be charged a bucket slippage, so they are EXCLUDED from the
    # scored set and reported, not assigned the cheapest rate.
    scored = sel & (b >= 0)
    print(f"  scored (inside a defined bucket): {int(scored.sum()):,}")

    slip = np.array([SLIPPAGE[k] for k in BUCKET_ORDER], dtype=np.float64)
    drag = (ex + fill) / (fill - stop)          # R of drag per unit of fractional slippage
    drag = np.where(np.isfinite(drag), drag, 0.0)

    results = {"1x": {}, "2x": {}}
    for mult in SENSITIVITY:
        for bi, bk in enumerate(BUCKET_ORDER):
            m = scored & (b == bi)
            if m.sum() < MIN_EPISODES:
                results[f"{mult:g}x"][bk] = {"n": int(m.sum()), "verdict": "INSUFFICIENT",
                                             "mean_r": None, "ci_lo": None, "ci_hi": None}
                continue
            r_s = r[m] - mult * slip[bi] * drag[m]
            mm, lo, hi, n = mean_ci(r_s)
            base_mm, base_lo, base_hi, _ = mean_ci(r[m])
            results[f"{mult:g}x"][bk] = {
                "n": int(n), "slippage_per_side_pct": round(SLIPPAGE[bk] * 100 * mult, 4),
                "mean_r": mm, "ci_lo": lo, "ci_hi": hi,
                "mean_r_before_slippage": base_mm,
                "ci_lo_before_slippage": base_lo, "ci_hi_before_slippage": base_hi,
                "drag_r": base_mm - mm,
                "survives": bool(lo > 0),
                "verdict": "SURVIVES" if lo > 0 else "FAILS",
            }

    # Per-CELL survival: does the cell keep ciLo > 0 after its own bucket's slippage?
    per_cell = []
    for (f, g, s, p) in sorted(admitted):
        m = scored & (fam == f) & (reg == g) & (sty == s) & (pol == p)
        if m.sum() < MIN_EPISODES:
            continue
        bi = int(np.bincount(b[m], minlength=5).argmax())
        s_frac = SLIPPAGE[BUCKET_ORDER[bi]]
        rc = r[m] - s_frac * drag[m]
        _, clo, chi, n = mean_ci(rc)
        _, blo, _, _ = mean_ci(r[m])
        rc2 = r[m] - 2.0 * s_frac * drag[m]
        _, clo2, chi2, _ = mean_ci(rc2)
        per_cell.append({
            "family": f, "regime": g, "style": s, "policy": p,
            "dominant_bucket": BUCKET_ORDER[bi], "n": n,
            "mean_r_before": float(r[m].mean()), "ci_lo_before": blo,
            "mean_r_after": float(rc.mean()),
            "ci_lo_after": clo, "ci_hi_after": chi,
            "mean_r_after_2x": float(rc2.mean()),
            "ci_lo_after_2x": clo2, "ci_hi_after_2x": chi2,
            "survives_1x": bool(clo > 0),
            "survives_2x": bool(clo2 > 0),
        })

    n_surv = sum(1 for c in per_cell if c["survives_1x"])
    print()
    for mult in SENSITIVITY:
        key = f"{mult:g}x"
        print(f"  {key}:")
        for bk in BUCKET_ORDER:
            d = results[key][bk]
            if d["mean_r"] is None:
                print(f"    {bk:<8} n={d['n']:>9,}  INSUFFICIENT")
            else:
                print(f"    {bk:<8} n={d['n']:>9,}  {d['mean_r']:+.4f}R "
                      f"CI [{d['ci_lo']:+.4f}, {d['ci_hi']:+.4f}]  drag {d['drag_r']:+.4f}R  "
                      f"-> {d['verdict']}")
    print()
    print(f"  per-cell: {len(per_cell):,} admitted cells with >= {MIN_EPISODES} episodes, "
          f"{n_surv:,} still ciLo>0 after 1x slippage")

    out = {
        "attribution_id": "attr-satmaps-slippage-20260926-001",
        "generated": datetime.now().astimezone().isoformat(),
        "method": ("bucket slippage added ON TOP of the simulator's recorded net_r; "
                   "R' = R - s x (exit + entry) / risk"),
        "r_column": args.r_col,
        "slippage_per_side_pct": {k: v * 100 for k, v in SLIPPAGE.items()},
        "sensitivity_multipliers": list(SENSITIVITY),
        "min_episodes": MIN_EPISODES,
        "episodes": {"total": n_all, "admitted_cells": int(adm.sum()),
                     "closed_geometry_finite_r": int(sel.sum()),
                     "excluded_no_finite_r": n_no_r,
                     "excluded_adtv_below_lowest_bucket": n_below,
                     "scored": int(scored.sum())},
        "by_bucket": results,
        "per_cell": per_cell,
        "per_cell_summary": {"tested": len(per_cell), "survives_1x": n_surv,
                             "survives_2x": sum(1 for c in per_cell if c["survives_2x"])},
        "conclusive": True,
        "completion_marker": "SLIPPAGE_LADDER_COMPLETE",
        "limits": [
            "Slippage is a flat per-side PERCENT of price and does not scale with the "
            "order's size relative to ADTV. The §11.3 cap (<= 1% of ADTV) is what keeps "
            "this honest, and it is NOT enforced here - so this is an optimistic floor on "
            "cost wherever the cap would bind.",
            "The same slippage is charged on entry and exit. A stop-out is often worse "
            "(gaps, circuit limits); the simulator already applies its own conservative gap "
            "and circuit fills and this study neither double-counts nor credits them.",
            f"{n_no_r:,} episodes were excluded for having no finite R after the 0.10-ADR "
            "risk floor. They are excluded and counted, never scored as zero.",
            f"{n_below:,} admitted episodes had ADTV below ₹0.5 Cr, the lowest defined "
            "bucket, and cannot be charged a bucket rate. They are EXCLUDED from the "
            "scored set rather than assigned the cheapest rate - which would flatter them.",
        ],
    }
    os.makedirs(os.path.dirname(args.out), exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(out, f, indent=1)

    L = ["# Slippage ladder — Pillar C (master §11.3) (2026-09-26)", "",
         f"**{out['completion_marker']}** — bucket slippage added on top of the recorded "
         f"`{args.r_col}`, at the §11.3 rates and at 2x.", "",
         "Per side, as specified: " + " · ".join(f"{k} {v*100:.2f}%" for k, v in SLIPPAGE.items()), "",
         "## By liquidity bucket", "",
         "| bucket | n | 1x mean R | 1x 90% CI | drag | 1x | 2x mean R | 2x 90% CI | 2x |",
         "|---|---:|---:|---|---:|---|---:|---|---|"]
    for bk in BUCKET_ORDER:
        d1, d2 = results["1x"][bk], results["2x"][bk]
        if d1["mean_r"] is None:
            L.append(f"| {bk} | {d1['n']:,} | — | — | — | INSUFFICIENT | — | — | — |")
            continue
        L.append(f"| {bk} | {d1['n']:,} | {d1['mean_r']:+.4f} | [{d1['ci_lo']:+.4f}, {d1['ci_hi']:+.4f}] | "
                 f"{d1['drag_r']:+.4f} | {d1['verdict']} | {d2['mean_r']:+.4f} | "
                 f"[{d2['ci_lo']:+.4f}, {d2['ci_hi']:+.4f}] | {d2['verdict']} |")
    L += ["", f"## Per-cell survival", "",
          f"- admitted cells with >= {MIN_EPISODES} episodes: **{len(per_cell):,}**",
          f"- still `ciLo > 0` after 1x slippage: **{n_surv:,}**",
          f"- still `ciLo > 0` after 2x slippage: **{out['per_cell_summary']['survives_2x']:,}**",
          "", "## Limits", ""] + [f"- {x}" for x in out["limits"]] + [""]
    with open(args.report, "w", encoding="utf-8") as f:
        f.write("\n".join(L))
    print(f"\nwrote {os.path.relpath(args.out, ROOT)} and {os.path.relpath(args.report, ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
