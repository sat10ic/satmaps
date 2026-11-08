#!/usr/bin/env python
"""tools/cell_hit_rate.py — do KEEP cells differ in how OFTEN they win?

WHY. DEC-045 ended with a question for the owner that is only HALF taste: a KEEP cell can
be positive on average while most of its individual episodes lose, because a few large
winners carry the mean. The portfolio study tripped over exactly that: the 395,491
admitted episodes averaged +0.171R while the 11,493 the open-risk cap happened to keep
averaged -0.769R with a 14% win rate. That is a question about the admitted cells, and it
is answerable from data rather than argued about.

So this computes, for every admitted cell, the share of episodes with r > 0, alongside the
median R and the mean R. Mean and median are the tell: when the mean is positive and the
median is negative, the cell is carried by a minority of large winners, and sizing that
book on the mean is sizing it on a tail. A `hit_rate` is also the thing a desk can
actually act on - a plan that hits 14% of the time is a different product from one that
hits 50%, whatever its mean says.

This ADDS a reported field. It does not change any verdict and does not gate anything:
deciding whether a low hit rate disqualifies a cell is the owner's call (master §10.2), not
a threshold I should invent. The output says which side of a plain 50% each cell sits on,
purely as a description.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from collections import defaultdict
from datetime import datetime

import numpy as np
import pyarrow.parquet as pq

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--trades", default=os.path.join(ROOT, "history", "trades_16y_r_clean.parquet"))
    ap.add_argument("--gates", default=os.path.join(ROOT, "config", "gates.json"))
    ap.add_argument("--r-col", default="r_geo_floored")
    ap.add_argument("--val-start", default="2020-01-01")
    ap.add_argument("--out", default=os.path.join(ROOT, "design", "data", "CELL_HIT_RATE.json"))
    args = ap.parse_args()

    for p in (args.trades, args.gates):
        if not os.path.exists(p):
            print(f"FAIL-CLOSED: {p} absent", file=sys.stderr)
            return 2

    with open(args.gates, encoding="utf-8") as f:
        gates = json.load(f)
    admitted = {(c["family"], c["regime"], c["style"], c["policy"])
                for c in gates.get("admitted_cells", [])}
    print(f"cell hit rate: {len(admitted)} admitted cells")
    if not admitted:
        print("FAIL-CLOSED: the gates admit no cells.", file=sys.stderr)
        return 2

    cols = ["family", "regime", "style", "policy", "session", "open"]
    have = set(pq.ParquetFile(args.trades).schema_arrow.names)
    missing = [c for c in cols + [args.r_col] if c not in have]
    if missing:
        print(f"FAIL-CLOSED: the trade artifact lacks {missing}", file=sys.stderr)
        return 2

    t = pq.read_table(args.trades, columns=cols + [args.r_col])
    fam = np.asarray([str(x) for x in t.column("family").to_pylist()])
    reg = np.asarray([str(x) for x in t.column("regime").to_pylist()])
    sty = np.asarray([str(x) for x in t.column("style").to_pylist()])
    pol = np.asarray([str(x) for x in t.column("policy").to_pylist()])
    sess = np.asarray([str(x) for x in t.column("session").to_pylist()])
    op = np.asarray(t.column("open").to_numpy(zero_copy_only=False), dtype=bool)
    r = np.asarray(t.column(args.r_col).to_numpy(zero_copy_only=False), dtype=np.float64)
    print(f"  rows {t.num_rows:,}")

    adm = np.array([(a, b, c, d) in admitted for a, b, c, d in zip(fam, reg, sty, pol)])
    ok = adm & (~op) & np.isfinite(r) & np.array([s >= args.val_start for s in sess])
    print(f"  admitted-cell validation episodes with a finite R: {int(ok.sum()):,}")
    if ok.sum() < 1000:
        print("FAIL-CLOSED: too few episodes to describe a hit rate.", file=sys.stderr)
        return 2

    buckets = defaultdict(list)
    for k in np.flatnonzero(ok):
        buckets[(fam[k], reg[k], sty[k], pol[k])].append(r[k])

    cells = []
    for key, vals in buckets.items():
        a = np.asarray(vals, dtype=np.float64)
        hits = int((a > 0).sum())
        cells.append({
            "family": key[0], "regime": key[1], "style": key[2], "policy": key[3],
            "n": int(a.size),
            "hit_rate": float(hits / a.size),
            "mean_r": float(a.mean()),
            "median_r": float(np.median(a)),
            "p90_r": float(np.percentile(a, 90)),
            "mean_when_win": float(a[a > 0].mean()) if hits else None,
            "mean_when_loss": float(a[a <= 0].mean()) if hits < a.size else None,
            "median_is_negative": bool(np.median(a) < 0),
        })
    cells.sort(key=lambda c: -c["n"])

    below_half = [c for c in cells if c["hit_rate"] < 0.50]
    neg_median = [c for c in cells if c["median_is_negative"]]
    print()
    print(f"  cells described            : {len(cells)}")
    print(f"  hit rate BELOW 50%         : {len(below_half)}")
    print(f"  MEDIAN R NEGATIVE         : {len(neg_median)}  <- carried by a tail of winners")
    print()
    print("  the 12 largest cells:")
    print("  %-15s %-13s %8s %8s %9s %9s %6s" % (
        "family", "reg/sty/pol", "n", "hit%", "meanR", "medianR", "negMed"))
    for c in cells[:12]:
        print("  %-15s %-13s %8s %7.1f%% %+9.4f %+9.4f %6s" % (
            c["family"][:15], f"{c['regime'][:4]}/{c['style']}/{c['policy']}",
            f"{c['n']:,}", c["hit_rate"] * 100, c["mean_r"], c["median_r"],
            "YES" if c["median_is_negative"] else ""))

    hr = np.array([c["hit_rate"] for c in cells])
    mr = np.array([c["mean_r"] for c in cells])
    print()
    print(f"  hit rate across cells: min {hr.min()*100:.1f}%  median {np.median(hr)*100:.1f}%  "
          f"max {hr.max()*100:.1f}%")
    allr = r[ok]
    print(f"  the admitted set as a whole: hit {float((allr>0).mean())*100:.1f}%  "
          f"mean {allr.mean():+.4f}R  median {np.median(allr):+.4f}R")

    out = {
        "attribution_id": "attr-satmaps-hitrate-20260926-001",
        "generated": datetime.now().astimezone().isoformat(),
        "r_column": args.r_col,
        "val_start": args.val_start,
        "episodes_described": int(ok.sum()),
        "cells": cells,
        "summary": {
            "cells": len(cells),
            "hit_rate_below_50pct": len(below_half),
            "median_r_negative": len(neg_median),
            "hit_rate_min": float(hr.min()), "hit_rate_median": float(np.median(hr)),
            "hit_rate_max": float(hr.max()),
            "set_hit_rate": float((allr > 0).mean()),
            "set_mean_r": float(allr.mean()), "set_median_r": float(np.median(allr)),
        },
        "changes_any_verdict": False,
        "note": ("DESCRIPTIVE ONLY. A reported field, not a gate. Whether a low hit rate "
                 "disqualifies a cell is the owner's decision (master §10.2); no threshold "
                 "is invented here. A cell whose MEDIAN R is negative while its MEAN is "
                 "positive is carried by a minority of large winners, and sizing it on the "
                 "mean is sizing it on a tail."),
    }
    os.makedirs(os.path.dirname(args.out), exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(out, f, indent=1)
    print(f"\nwrote {os.path.relpath(args.out, ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
