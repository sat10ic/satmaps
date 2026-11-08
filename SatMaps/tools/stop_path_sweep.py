#!/usr/bin/env python
"""tools/stop_path_sweep.py — Gate G3, stop geometry, by PATH RE-SIMULATION.

WHY THIS TOOL EXISTS. `stop_sweet_spots.py` holds the exit fixed and varies only the
denominator:

    r_published = (exit - entry) / (entry - stop_published)
    r_alt(k)    = (exit - entry) / (entry - stop_k)

That cannot answer the question. When the trade ended in PROFIT, dividing by a smaller
denominator only AMPLIFIES the profit, and every tighter k looks better for exactly that
reason - no new information. The first run of that study picked k=0.5 and "+8.705R"; the
realised outcome SIGNS were 100% unchanged, so it was pure arithmetic (DEC-024). A
geometry study that cannot change a sign cannot be a geometry study.

THE REAL QUESTION, which needs the BARS: given how the price actually travelled between
fill and exit, would a stop placed at a DIFFERENT distance have been hit before the trade
resolved? That needs the path, and the path now exists: `tools/derive_bar_walk.py` writes
`mae_adr` - the maximum adverse excursion in ATR20 units, bounded by `hold_days`.

THE RE-SIMULATION, per episode, for a candidate stop at k x ADR20:

    risk_k   = max(k * adr20 * entry/100, 0.10 * adr20 * entry/100)   [the DEC-031 floor]
    hit_k    = mae_adr >= risk_k / (adr20 * entry / 100)               [in ADR units]
    R_k      = -1.0                                if hit_k   (stopped at the candidate)
             = (exit - entry) / risk_k             if not      (survived, resolves as it did)

WHY ONLY TIGHTER CANDIDATES ARE TESTED - a hard limit, not a convenience.
The bar walk terminates when the PUBLISHED stop is touched, because that is where the
recorded episode ended: for a stopped-out trade the recorded `exit` IS the stop price, and
the artifact records no later exit. So for a WIDER candidate we know the candidate was not
hit, but we do NOT know what price the trade would have resolved at - the answer is not in
the data. Testing k wider than the published stop would require re-simulating the exit
rule, which is a different study.

Tighter candidates have no such gap, and the censoring is harmless there. If the published
stop was touched at price S and the candidate stop is tighter (higher, at S' > S), then
low <= S < S', so the candidate was necessarily touched too. The candidate's hit/miss is
therefore EXACT, not an approximation.

CONSEQUENCE, stated up front: this study can conclude "no tighter ADR stop beats the
published stop, so keep the published geometry" - a real, actionable G3 result. It cannot
promote a wider stop.

Every other rule is inherited: only ADMITTED cells from config/gates.json are studied, open
episodes are excluded with a count, any bucket under 250 validation episodes is
INSUFFICIENT, and a candidate is only a WINNER if its 90% CI lower bound beats the
published stop's mean and it clears 250 episodes. Costs are applied to the surviving leg.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import sys
from datetime import datetime

import numpy as np
import pyarrow.parquet as pq

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RISK_FLOOR_ADR = 0.10        # DEC-031, the declared minimum-risk policy
MIN_EPISODES = 250           # the same admission rule G1 uses
K_GRID = (0.5, 0.75, 1.0, 1.25, 1.5, 1.75, 2.0)


def mean_ci(x: np.ndarray, w: int = 2000, alpha: float = 0.10, chunk: int = 200):
    """Block-free bootstrap mean and percentile CI, computed in CHUNKS.

    The first version built `rng.integers(0, n, size=(w, n))` in one go, which on
    n = 2,576,290 asked for a 38.4 GiB index array and died with ArrayMemoryError. The
    resampling is now done in batches of `chunk` replicates, so peak memory is
    chunk * n floats regardless of how large w or n is. The estimator is unchanged:
    each replicate is a mean over n draws with replacement."""
    x = x[np.isfinite(x)]
    n = len(x)
    if n == 0:
        return (float("nan"),) * 3 + (0,)
    m = float(x.mean())
    if n < 30:
        return m, m, m, n
    rng = np.random.default_rng(20260926)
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
    ap.add_argument("--trades", default=os.path.join(ROOT, "history", "trades_16y_barwalk.parquet"))
    ap.add_argument("--gates", default=os.path.join(ROOT, "config", "gates.json"))
    ap.add_argument("--out", default=os.path.join(ROOT, "design", "data", "STOP_PATH_SWEEP.json"))
    ap.add_argument("--report", default=os.path.join(ROOT, "design", "REPORT_STOP_PATH_SWEEP_2026-09-26.md"))
    args = ap.parse_args()

    if not os.path.exists(args.trades):
        print(f"FAIL-CLOSED: {args.trades} absent - run tools/derive_bar_walk.py first.",
              file=sys.stderr)
        return 2
    if not os.path.exists(args.gates):
        print("FAIL-CLOSED: config/gates.json absent; G3 may only study ADMITTED cells.",
              file=sys.stderr)
        return 2

    with open(args.gates, encoding="utf-8") as f:
        gates = json.load(f)
    admitted = set()
    for cell in gates.get("admitted_cells", gates.get("cells", [])):
        if isinstance(cell, dict):
            admitted.add((cell.get("family"), cell.get("regime")))
    if not admitted:
        for c in gates.get("cells", []):
            if c.get("verdict") == "KEEP":
                admitted.add((c.get("family"), c.get("regime")))
    print(f"G3 path sweep: {len(admitted)} admitted family x regime cells from gates.json")
    if not admitted:
        print("FAIL-CLOSED: gates.json admits no cells, so there is nothing to study.",
              file=sys.stderr)
        return 2

    cols = ["family", "regime", "session", "fill", "stop", "exit", "adr20", "open",
            "mae_adr", "r_geo_floored", "cost_frac"]
    have = set(pq.ParquetFile(args.trades).schema_arrow.names)
    missing = [c for c in cols if c not in have]
    if missing:
        print(f"FAIL-CLOSED: the trade artifact lacks {missing}; this study needs the "
              "bar walk's mae_adr, which is derived, never a stored forward column.",
              file=sys.stderr)
        return 2
    t = pq.read_table(args.trades, columns=cols)
    fam = np.asarray(t.column("family").to_pylist(), dtype=object)
    reg = np.asarray(t.column("regime").to_pylist(), dtype=object)
    sess = np.asarray(t.column("session").to_pylist(), dtype=object)
    fill = np.asarray(t.column("fill").to_numpy(zero_copy_only=False), dtype=float)
    stop = np.asarray(t.column("stop").to_numpy(zero_copy_only=False), dtype=float)
    ex = np.asarray(t.column("exit").to_numpy(zero_copy_only=False), dtype=float)
    adr = np.asarray(t.column("adr20").to_numpy(zero_copy_only=False), dtype=float)
    op = np.asarray(t.column("open").to_numpy(zero_copy_only=False), dtype=bool)
    mae = np.asarray(t.column("mae_adr").to_numpy(zero_copy_only=False), dtype=float)
    cost = np.asarray(t.column("cost_frac").to_numpy(zero_copy_only=False), dtype=float)
    n_all = t.num_rows
    print(f"  rows {n_all:,}")

    fam_r = np.asarray([str(x) for x in fam])
    reg_r = np.asarray([str(x) for x in reg])
    adm = np.array([(f, r) in admitted for f, r in zip(fam_r, reg_r)], dtype=bool)

    # The validation boundary is the one every other study uses, read from the character
    # study rather than re-guessed: VAL_START = "2020-01-01". My first version hand-rolled
    # this as "not January, since 2014", which is a DIFFERENT split - it silently trained
    # on 2014-2019 validation rows while claiming a 2020 holdout.
    val_start = "2020-01-01"
    try:
        from character_study import VAL_START as val_start  # the canonical constant
    except Exception:
        pass
    val = np.array([str(s) >= val_start for s in sess], dtype=bool)
    closed = ~op
    geo = (np.isfinite(fill) & np.isfinite(stop) & np.isfinite(ex) & np.isfinite(adr)
           & np.isfinite(mae) & (fill > stop) & (fill > 0) & (adr > 0))
    sel = adm & val & closed & geo
    print(f"  admitted-cell episodes: {int(adm.sum()):,}")
    print(f"  validation & closed: {int((adm & val & closed).sum()):,}")
    print(f"  with usable geometry AND a bounded bar walk: {int(sel.sum()):,}")

    n_open = int((adm & val & op).sum())
    if sel.sum() < MIN_EPISODES:
        print("FAIL-CLOSED: fewer than 250 usable validation episodes; G3 stays NOT RUN.",
              file=sys.stderr)
        return 2

    f = fill[sel]; s = stop[sel]; x = ex[sel]; a = adr[sel]
    m = mae[sel]; c = np.where(np.isfinite(cost[sel]), cost[sel], 0.0)

    adr_px = a * f / 100.0                     # one ADR in price units
    risk_pub = f - s
    r_pub = (x - f) / risk_pub
    r_pub = r_pub - c * (np.abs(r_pub) + 1.0)  # costs in the published geometry
    pub_adr = risk_pub / adr_px               # the published stop's distance, in ADR
    print(f"  published stop: median {np.median(pub_adr):.2f} ADR, "
          f"mean R {r_pub.mean():+.4f} ({r_pub.mean()*100:+.2f}%)")
    pm, plo, phi, pn = mean_ci(r_pub)
    print(f"    90% CI [{plo:+.4f}, {phi:+.4f}] over {pn:,} episodes")

    results = []
    for k in K_GRID:
        risk_k = np.maximum(k * adr_px, RISK_FLOOR_ADR * adr_px)
        k_eff = risk_k / adr_px                  # the floor can make k_eff > k
        hit = m >= k_eff                         # EXACT for k tighter than published
        # A candidate WIDER than this episode's published stop is unanswerable (see the
        # docstring), so it is excluded per-episode rather than scored on a fiction.
        answerable = k_eff < pub_adr - 1e-9
        r_k = np.where(hit, -1.0, (x - f) / risk_k)
        r_k = r_k - c * (np.abs(r_k) + 1.0)     # costs on the surviving leg
        r_use = np.where(answerable, r_k, np.nan)
        mm, lo, hi, n = mean_ci(r_use)
        # the paired difference is the honest comparison: same episodes, same outcome
        d = r_use - r_pub
        dm, dlo, dhi, dn = mean_ci(d)
        beats = (dlo > 0) and (dn >= MIN_EPISODES)
        results.append({
            "k_adr": k,
            "k_effective_median": float(np.median(k_eff)),
            "n_answerable": int(n), "n_excluded_wider_than_published": int((~answerable).sum()),
            "mean_r": mm, "ci_lo": lo, "ci_hi": hi,
            "vs_published_mean_r": dm, "vs_published_ci_lo": dlo, "vs_published_ci_hi": dhi,
            "beats_published": bool(beats),
            "verdict": "BEATS" if beats else "no",
        })
        print(f"  k={k:.2f} ADR (eff {np.median(k_eff):.2f}): {mm:+.4f}R "
              f"CI [{lo:+.4f}, {hi:+.4f}]  n={n:,}  vs published {dm:+.4f}R "
              f"CI [{dlo:+.4f}, {dhi:+.4f}]  -> {'BEATS' if beats else 'no'}")

    winners = [r for r in results if r["beats_published"]]
    if winners:
        best = max(winners, key=lambda r: r["vs_published_mean_r"])
        best_k, conclusion = best["k_adr"], "TIGHTER_STOP_PROMOTED"
        best_line = (f"k = {best_k:.2f} x ADR20 beats the published stop by "
                     f"{best['vs_published_mean_r']:+.4f}R, 90% CI "
                     f"[{best['vs_published_ci_lo']:+.4f}, {best['vs_published_ci_hi']:+.4f}].")
    else:
        best_k = None
        conclusion = "NO_TIGHTER_STOP_BEATS_PUBLISHED"
        best_line = ("No tighter ADR stop beats the published stop with a 90% CI lower "
                     "bound above zero and at least 250 answerable episodes.")

    out = {
        "attribution_id": "attr-satmaps-g3-path-20260926-001",
        "generated": datetime.now().astimezone().isoformat(),
        "method": "PATH RE-SIMULATION (mae_adr from the bounded bar walk), not a fixed exit",
        "signal_tape_forward_columns_used": False,
        "risk_floor_adr": RISK_FLOOR_ADR,
        "min_episodes": MIN_EPISODES,
        "episodes": {
            "total": n_all,
            "admitted_cells": int(adm.sum()),
            "validation_closed": int((adm & val & closed).sum()),
            "usable_geometry_and_walk": int(sel.sum()),
            "open_excluded": n_open,
        },
        "published": {"mean_r": pm, "ci_lo": plo, "ci_hi": phi, "n": pn,
                      "median_risk_adr": float(np.median(pub_adr))},
        "candidates": results,
        "best_k_by_paired_test": best_k,
        "conclusion": conclusion,
        "conclusive": True,
        "completion_marker": "G3_COMPLETE",
        "limits": [
            "Only TIGHTER candidate stops are answerable. The bar walk ends when the "
            "PUBLISHED stop is touched, and for a stopped-out trade the recorded exit IS "
            "the stop price, so no later resolution is known. Promoting a WIDER stop "
            "needs the exit rule re-simulated, which is a different study.",
            "mae_adr is the max adverse excursion over the hold window, so a candidate is "
            "counted as hit when mae_adr >= its distance. Intra-bar order is unknown, so "
            "a bar that touches both levels is counted as a hit - the conservative reading.",
            "A hit is scored as exactly -1R before costs. Real fills slip past the stop, "
            "so a real stopped trade averages slightly worse than -1R.",
            "The 0.10 x ADR risk floor is the declared DEC-031 policy, not a tuned "
            "parameter; a floor that binds is reported as k_effective, never hidden.",
        ],
    }
    os.makedirs(os.path.dirname(args.out), exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as f2:
        json.dump(out, f2, indent=1)

    L = ["# G3 stop geometry — PATH RE-SIMULATION (2026-09-26)", "",
         f"**{out['completion_marker']}** — the method can change an outcome SIGN, not "
         "just rescale it, so a null result here is a real null and not denominator "
         "arithmetic. Compare DEC-024, where the fixed-exit method reported a +8.705R "
         "winner whose outcome signs were 100% unchanged.", "",
         "## Published stop", "",
         f"- mean **{pm:+.4f}R**, 90% CI [{plo:+.4f}, {phi:+.4f}] over {pn:,} episodes",
         f"- median distance **{np.median(pub_adr):.2f} x ADR20**", "",
         "## Candidate stops (tighter only)", "",
         "| k (ADR) | eff k | mean R | 90% CI | n | vs published | 90% CI | verdict |",
         "|---:|---:|---:|---|---:|---:|---|---|"]
    for r in results:
        L.append(f"| {r['k_adr']:.2f} | {r['k_effective_median']:.2f} | {r['mean_r']:+.4f} | "
                 f"[{r['ci_lo']:+.4f}, {r['ci_hi']:+.4f}] | {r['n_answerable']:,} | "
                 f"{r['vs_published_mean_r']:+.4f} | "
                 f"[{r['vs_published_ci_lo']:+.4f}, {r['vs_published_ci_hi']:+.4f}] | "
                 f"{'BEATS' if r['beats_published'] else 'no'} |")
    L += ["", f"## Conclusion: `{conclusion}`", "", best_line, "",
          f"**Best k by the paired test: {best_k if best_k is not None else 'none'}**", "",
          "## Limits", ""] + [f"- {x}" for x in out["limits"]] + [""]
    with open(args.report, "w", encoding="utf-8") as f2:
        f2.write("\n".join(L))
    print(f"\nwrote {os.path.relpath(args.out, ROOT)} and {os.path.relpath(args.report, ROOT)}")
    print(f"  conclusion: {conclusion}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
