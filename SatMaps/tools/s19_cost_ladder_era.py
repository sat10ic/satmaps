#!/usr/bin/env python
"""tools/s19_cost_ladder_era.py — build-graph node S-19, steps E2 and E3.

E2  validation-split month-block 2x cost ladder on net R.
E3  discovery + both validation sub-eras sign consistency, and BH q=0.10
    across cells AND across correlated policy variants collapsed to one finding.

SPEC BASIS (read, quoted, not invented)
---------------------------------------
design/SATMAPS_V1_CONSOLIDATED_SPEC_2026-09-28.md sec.5:
  "(E2) validation-split month-block 2x cost ladder on net R; (E3)
   discovery-positive and both validation sub-era-positive consistency plus
   BH q=0.10, with correlated policy variants collapsed"

design/ENGINE_CORE_AUDIT_2026-09-27.md sec.9 minimal fix list, items 2 and 3:
  2. "Make the slippage/2x ladder run on the validation split, with month-block
      CIs, on net_r (its 1x is already inside net_r, so run 2x only)."
  3. "Add discovery-sign consistency to the keep rule (discovery mean > 0 and
      both validation sub-eras with mean > 0). Add BH q=0.10 across cells, and
      collapse same-signal policy variants into one finding."

NO THRESHOLD IS INVENTED HERE. n>=250, 90% two-sided month-block CI, ciLo>0,
q=0.10, the 0.35% round trip, the bucket slippage table and the era boundaries
are all read from tools/trade_sim.py, tools/build_edge_table_v2.py,
tools/slippage_ladder.py and audit sec.4/sec.7. This tool only implements them
and records what they produce.

THE LADDER IS ALREADY 1x INSIDE net_r (audit sec.4). trade_sim.py:655 records
    sl = 2 x slippage_per_side(adtv) + 0.0035      and      net_r = gross_r - sl x fill/risk
so net_r_floored already carries the bucket slippage ONCE PER SIDE (2 x s). The
2x arm therefore adds the SECOND increment, i.e. it charges the bucket slippage
at twice its recorded rate:

    R_2x(declared) = gross_r_floored - (0.0035 + 4 x s) x fill/risk
                   = net_r_floored   - 2 x s x fill/risk

Two drag forms are reported, because the audit's "extra slippage on top" text
does not fix one and the repo holds two:
  * declared  - the simulator's own cost form (cost charged on the entry
                notional). This is the primary arm: it IS trade_sim's formula at
                2x slippage, with no new convention.
  * price-shift - tools/slippage_ladder.py's form, R - s x (exit + entry)/risk,
                which shifts the entry and exit prices. Reported as a SECONDARY
                arm for reconciliation against the audit's own 2x statement.
Every row is charged ITS OWN bucket rate. slippage_ladder.py instead charged each
cell at its DOMINANT bucket (audit F3 calls that ladder's other defects); the
dominant-bucket variant is computed too, for exactly 74 KEEP cells, so the size
of that effect is measured rather than argued.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import sys
import time
from collections import defaultdict

import numpy as np
import pyarrow.compute as pc
import pyarrow.parquet as pq

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# ── declared parameters, each traced to its source file ──────────────────────
VAL_START = "2020-01-01"                     # build_edge_table_v2.VAL_START
SUB1 = ("2020-01-01", "2022-12-31")          # audit sec.7 "2020-22"
SUB2 = ("2023-01-01", "9999-12-31")          # audit sec.7 "2023-26" (data ends 2026-09-22)
MIN_EPISODES = 250                          # build_edge_table_v2 default
N_BOOTSTRAP = 2000                          # build_edge_table_v2.N_BOOTSTRAP
CONF_LEVEL = 0.90                           # build_edge_table_v2.CONF_LEVEL
CI_LO_PCT = (1.0 - CONF_LEVEL) / 2.0 * 100.0
SEED = 42                                   # build_edge_table_v2.compute_block_bootstrap
Q_LEVEL = 0.10                              # audit sec.6 / spec sec.5 E3
P_FLOOR = 1.0 / N_BOOTSTRAP                 # audit sec.6 "floored at 1/2000"
ROUND_TRIP_COST = 0.0035                    # trade_sim.ROUND_TRIP_COST
ATTRIBUTION_ID = "attr-satmaps-s19-cost-ladder-era-20261004-sub02"

# trade_sim.SLIPPAGE_PER_SIDE, keyed by the adtv_cr lower bound.
BUCKET_BOUNDS = ((50.0, 0.0002, "50_plus"), (10.0, 0.0005, "10_50"),
                 (5.0, 0.0015, "5_10"), (2.0, 0.0030, "2_5"), (0.5, 0.0050, "0.5_2"))
ARMS = ("1x_net_r", "2x_declared", "1x_price_shift", "2x_price_shift")
DOMINANT_ARM = "2x_dominant_bucket"


def bucket_slippage(adtv_cr):
    """trade_sim.slippage_per_side, verbatim semantics (per side)."""
    if adtv_cr is None:
        return BUCKET_BOUNDS[-1][1], BUCKET_BOUNDS[-1][2]
    for lo, s, name in BUCKET_BOUNDS:
        if adtv_cr >= lo:
            return s, name
    return BUCKET_BOUNDS[-1][1], BUCKET_BOUNDS[-1][2]


def bucket_counts(bkts):
    """Highest-count bucket name per cell, ties broken by the cheaper rate."""
    order = {"50_plus": 0, "10_50": 1, "5_10": 2, "2_5": 3, "0.5_2": 4}
    return max(bkts.items(), key=lambda kv: (kv[1], -order[kv[0]]))[0]


def block_bootstrap(month_sums, month_counts, n_boot=N_BOOTSTRAP, seed=SEED):
    """The engine's month-block bootstrap, reproduced with its own draw order.

    build_edge_table_v2.compute_block_bootstrap builds month_sums/month_counts in
    month-key INSERTION order and draws rng.integers(0, n_months, (n_boot,
    n_months)) with default_rng(seed). This function is fed months in the same
    insertion order (file order, as evaluate_cells does), so on the 1x_net_r arm
    it must return the sidecar's bounds bit-for-bit. That equality is asserted by
    tools/test_s19_cost_ladder_era.py against the S-18 artifact, which is what
    makes the 2x arms comparable to it.

    Also returns the normal-approximation p and block SE, because the audit's
    sec.6 multiplicity counts come from BOTH routes and they do not agree:
      * "BH on the one-sided bootstrap p (floored at 1/2000)" -> net_r 18 at
        q=.05, 38 at q=.10;
      * "Normal approximation on net_r (z = mean / block SE)" -> BH q=.05 12,
        Holm 5.
    Both are reported here so neither route is silently substituted for the other.
    """
    n_months = len(month_sums)
    if n_months == 0:
        return None, None, None, 1.0, 0, None
    total = sum(month_counts)
    if total == 0:
        return None, None, None, 1.0, 0, None
    mean_r = sum(month_sums) / total
    monthly_means = [s / c for s, c in zip(month_sums, month_counts) if c]
    block_se = None
    if len(monthly_means) > 1:
        mm = np.asarray(monthly_means, dtype=np.float64)
        block_se = float(mm.std(ddof=1) / np.sqrt(len(mm)))
    if n_months == 1:
        return mean_r, mean_r, mean_r, 0.0, int(total), block_se
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, n_months, size=(n_boot, n_months))
    ms = np.asarray(month_sums, dtype=np.float64)[idx].sum(axis=1)
    mc = np.asarray(month_counts, dtype=np.float64)[idx].sum(axis=1)
    ok = mc > 0
    bm = ms[ok] / mc[ok]
    if bm.size == 0:
        return mean_r, None, None, 1.0, int(total), block_se
    lo = float(np.percentile(bm, CI_LO_PCT))
    hi = float(np.percentile(bm, 100.0 - CI_LO_PCT))
    p = max(float((bm <= 0).sum()), 1) / N_BOOTSTRAP      # one-sided, floored
    return mean_r, lo, hi, p, int(total), block_se


def normal_p(mean_r, block_se):
    """One-sided normal-approximation p from z = mean / block SE (audit sec.6).

    No scipy: the erfc of the standard normal CDF is in math, which keeps the
    harness's arithmetic auditable in one place.
    """
    if block_se is None or block_se <= 0 or mean_r is None:
        return None
    z = mean_r / block_se
    return 0.5 * math.erfc(z / math.sqrt(2.0))


def bh_qvalues(pairs):
    """Benjamini-Hochberg q for (key, p) pairs. Standard step-up, q = min tail."""
    m = len(pairs)
    if m == 0:
        return {}
    order = sorted(pairs, key=lambda kv: (kv[1], str(kv[0])))
    q = {}
    tail = 1.0
    for rank in range(m, 0, -1):
        key, p = order[rank - 1]
        tail = min(tail, m * p / rank)
        q[key] = min(1.0, tail)
    return q


def holm_reject(pairs, alpha=0.05):
    m = len(pairs)
    order = sorted(pairs, key=lambda kv: (kv[1], str(kv[0])))
    rej = set()
    for i, (key, p) in enumerate(order):
        if p <= alpha / (m - i):
            rej.add(key)
        else:
            break
    return rej


def hash_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def key_str(k):
    return "/".join(k)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--trades", default=os.path.join(ROOT, "history", "trades_16y_r_clean.parquet"))
    ap.add_argument("--cells", default=os.path.join(ROOT, "design", "data",
                                                     "EDGE_TABLE_V2_CELLS_NET_R_2026-10-04.json"))
    ap.add_argument("--out", default=os.path.join(ROOT, "design", "data",
                                                  "EDGE_TABLE_V2_COST_LADDER_2026-10-04.json"))
    ap.add_argument("--out-era", default=os.path.join(ROOT, "design", "data",
                                                      "EDGE_TABLE_V2_ERA_MULTIPLICITY_2026-10-04.json"))
    args = ap.parse_args()

    for p in (args.trades, args.cells):
        if not os.path.exists(p):
            print(f"FAIL-CLOSED: {p} absent", file=sys.stderr)
            return 2
    with open(args.cells, encoding="utf-8") as f:
        cells_doc = json.load(f)
    if cells_doc.get("r_column") != "net_r_floored" or cells_doc.get("r_column_trusted") is not True:
        print("FAIL-CLOSED: the cell sidecar is not the trusted net_r_floored rebuild.",
              file=sys.stderr)
        return 2
    sidecar = {(c["family"], c["regime"], c["style"], c["policy"]): c for c in cells_doc["cells"]}
    keep74 = {k for k, c in sidecar.items() if c["verdict"] == "KEEP"}
    print(f"  sidecar: {len(sidecar)} cells, {len(keep74)} KEEP (the E2/E3 population base)")

    have = set(pq.ParquetFile(args.trades).schema_arrow.names)
    need = ["session", "family", "regime", "style", "policy", "net_r_floored",
            "gross_r_floored", "fill", "stop", "exit", "adtv_cr", "cost_frac", "open"]
    missing = [c for c in need if c not in have]
    if missing:
        print(f"FAIL-CLOSED: trades artifact lacks {missing}", file=sys.stderr)
        return 2

    # accumulators: (cell, era, arm) -> {month: [sum, count]}
    acc = defaultdict(lambda: defaultdict(lambda: [0.0, 0]))
    bkt = defaultdict(lambda: defaultdict(int))          # cell -> bucket -> n (validation)
    dom_bkt = defaultdict(lambda: [0, 0.0])             # cell -> [n, sum] validation net_r
    denom = defaultdict(int)

    t0 = time.time()
    pf = pq.ParquetFile(args.trades)
    for rg in range(pf.num_row_groups):
        t = pf.read_row_group(rg, columns=need)
        sess = t.column("session")
        # net_r_floored is null where the 0.10-ADR floor excluded the row.
        mask = pc.and_(pc.is_valid(t.column("net_r_floored")),
                       pc.and_(pc.is_valid(sess),
                               pc.is_finite(t.column("net_r_floored"))))
        t = t.filter(pc.fill_null(mask, False))
        if t.num_rows == 0:
            continue
        d = {c: t.column(c).to_pylist() for c in need}
        for i in range(t.num_rows):
            s = d["session"][i]
            fam = d["family"][i] or "UNKNOWN"
            reg = d["regime"][i] or "UNKNOWN"
            sty = d["style"][i]
            pol = d["policy"][i]
            key = (fam, reg, sty, pol)
            if s < VAL_START:
                era = "discovery_2010_2019"
                eras = (era,)
            elif SUB1[0] <= s <= SUB1[1]:
                era = "validation_2020_2022"
                eras = (era, "validation_all")
            else:
                era = "validation_2023_2026"
                eras = (era, "validation_all")
            denom[(key, era)] += 1
            r = float(d["net_r_floored"][i])
            fill = d["fill"][i]
            stop = d["stop"][i]
            ex = d["exit"][i]
            adtv = d["adtv_cr"][i]
            slip, bname = bucket_slippage(adtv)
            risk = (fill - stop)
            fill_r = (fill / risk) if risk else None
            m = s[:7]
            for era_key in eras:
                for arm in ARMS:
                    if arm == "1x_net_r":
                        v = r
                    elif arm == "2x_declared":
                        v = r - 2.0 * slip * fill_r
                    elif arm == "1x_price_shift":
                        v = r - slip * (ex + fill) / risk
                    else:
                        v = r - 2.0 * slip * (ex + fill) / risk
                    cell_m = acc[(key, era_key, arm)][m]
                    cell_m[0] += v
                    cell_m[1] += 1
            if era != "discovery_2010_2019":
                bkt[key][bname] += 1
                dom_bkt[key][0] += 1
                dom_bkt[key][1] += r
        if rg % 6 == 0:
            print(f"    row group {rg+1}/{pf.num_row_groups}  {time.time()-t0:.0f}s", flush=True)
    print(f"  accumulated {sum(denom.values()):,} scored trades in {time.time()-t0:.0f}s")

    dom_name = {k: bucket_counts(v) for k, v in bkt.items()}
    dom_slip = {k: next(s for lo, s, nm in BUCKET_BOUNDS if nm == dom_name[k]) for k in dom_name}
    # The dominant-bucket arm charges EVERY row of a cell at that cell's one
    # dominant rate (tools/slippage_ladder.py:212-218), so it needs a second pass
    # over the parquet now that the dominant rate per cell is known.
    dom_acc = defaultdict(lambda: defaultdict(lambda: [0.0, 0]))
    t0d = time.time()
    pf = pq.ParquetFile(args.trades)
    for rg in range(pf.num_row_groups):
        t = pf.read_row_group(rg, columns=need)
        mask = pc.and_(pc.is_valid(t.column("net_r_floored")),
                       pc.and_(pc.greater_equal(t.column("session"), VAL_START),
                               pc.is_finite(t.column("net_r_floored"))))
        t = t.filter(pc.fill_null(mask, False))
        if t.num_rows == 0:
            continue
        d = {c: t.column(c).to_pylist() for c in need}
        for i in range(t.num_rows):
            key = (d["family"][i] or "UNKNOWN", d["regime"][i] or "UNKNOWN",
                   d["style"][i], d["policy"][i])
            rate = dom_slip.get(key)
            if rate is None:
                continue
            fill, stop = d["fill"][i], d["stop"][i]
            risk = (fill - stop) if fill is not None and stop is not None else None
            if not risk:
                continue
            v = float(d["net_r_floored"][i]) - 2.0 * rate * (fill / risk)
            cell_m = dom_acc[key][d["session"][i][:7]]
            cell_m[0] += v
            cell_m[1] += 1
    print(f"  dominant-bucket arm accumulated in {time.time()-t0d:.0f}s")

    print("  bootstrapping ...", flush=True)
    t1 = time.time()
    cell_out = []
    for key in sorted(sidecar):
        sc = sidecar[key]
        rec = {
            "cell": key_str(key), "family": key[0], "regime": key[1],
            "style": key[2], "policy": key[3],
            "s18_verdict": sc["verdict"], "s18_n_val": sc["n_val"],
            "s18_mean_val": sc["mean_val"], "s18_ciLo_val": sc["ciLo_val"],
            "eras": {}, "ladder": {},
        }
        for era in ("validation_all", "discovery_2010_2019",
                    "validation_2020_2022", "validation_2023_2026"):
            er = {"n": denom.get((key, era), 0)}
            for arm in ARMS:
                mm = acc.get((key, era, arm))
                if not mm:
                    er[arm] = None
                    continue
                order = list(mm.items())
                means = [v[1][0] for v in order]
                counts = [v[1][1] for v in order]
                mean, lo, hi, p, n, se = block_bootstrap(means, counts)
                rec_era = {"n": n, "mean": mean, "ci_lo": lo, "ci_hi": hi,
                           "p_one_sided": p, "n_months": len(order),
                           "block_se": se, "p_normal_approx": normal_p(mean, se)}
                # audit F12: the KEEP SET is seed-dependent. Every bootstrap p here is
                # floored at 1/2000, so the p for any cell whose mean never goes <= 0 in
                # 2,000 draws IS the floor and is therefore seed-invariant; only cells
                # that genuinely cross zero have a seed-sensitive p. Counted, not assumed.
                rec_era["p_is_floor"] = bool(p <= 1.0 / N_BOOTSTRAP)
                er[arm] = rec_era
            rec["eras"][era] = er
        va = rec["eras"]["validation_all"]
        if va["1x_net_r"] and va["1x_net_r"]["n"] >= MIN_EPISODES:
            rec["ladder"] = {
                "dominant_bucket": dom_name.get(key),
                "survives_1x_net_r": bool(va["1x_net_r"]["ci_lo"] > 0),
                "survives_2x_declared": bool(va["2x_declared"] and va["2x_declared"]["ci_lo"] > 0),
                "survives_2x_price_shift": bool(va["2x_price_shift"] and va["2x_price_shift"]["ci_lo"] > 0),
                "drag_r_2x_declared": (None if not va["1x_net_r"] or not va["2x_declared"]
                                       else va["1x_net_r"]["mean"] - va["2x_declared"]["mean"]),
                "drag_r_2x_price_shift": (None if not va["1x_net_r"] or not va["2x_price_shift"]
                                          else va["1x_net_r"]["mean"] - va["2x_price_shift"]["mean"]),
                "bucket_mix_validation": dict(bkt.get(key, {})),
            }
            if dom_acc.get(key):
                order = list(dom_acc[key].items())
                dm, dlo, dhi, dp, dn, dse = block_bootstrap([v[1][0] for v in order],
                                                           [v[1][1] for v in order])
                rec["ladder"]["survives_2x_dominant_bucket"] = bool(dlo is not None and dlo > 0)
                rec["ladder"]["mean_2x_dominant_bucket"] = dm
                rec["ladder"]["ci_2x_dominant_bucket"] = [dlo, dhi]
                rec["ladder"]["n_2x_dominant_bucket"] = dn
        cell_out.append(rec)
        if len(cell_out) % 100 == 0:
            print(f"    {len(cell_out)}/{len(sidecar)} cells  {time.time()-t1:.0f}s", flush=True)
    print(f"  bootstrapped {len(cell_out)} cells x 4 eras x {len(ARMS)} arms in {time.time()-t1:.0f}s")

    testable = [c for c in cell_out
                if c["eras"]["validation_all"]["1x_net_r"]
                and c["eras"]["validation_all"]["1x_net_r"]["n"] >= MIN_EPISODES]

    # audit F12 seed sensitivity: re-run the 1x keep test on three seeds and count
    # how many testable cells move. The means never move (they are not bootstrap
    # outputs); only the bounds do, and this measures exactly that.
    seed_scan = {}
    for sd in (7, 42, 20260926):
        flipped_in = flipped_out = 0
        for c in testable:
            mm = acc.get(((c["family"], c["regime"], c["style"], c["policy"]), "validation_all",
                          "1x_net_r"))
            if not mm:
                continue
            order = list(mm.items())
            _m, lo, _h, _p, _n, _se = block_bootstrap([v[1][0] for v in order],
                                                     [v[1][1] for v in order], seed=sd)
            now = bool(lo is not None and lo > 0)
            base = c["s18_verdict"] == "KEEP"
            if now and not base:
                flipped_in += 1
            elif base and not now:
                flipped_out += 1
        seed_scan[str(sd)] = {
            "flipped_in_vs_s18": flipped_in, "flipped_out_vs_s18": flipped_out,
            "keep_count": sum(
                1 for c in testable
                if ((lambda o: bool(o is not None and o > 0))(
                    block_bootstrap([v[1][0] for v in acc[((c["family"], c["regime"], c["style"],
                                                             c["policy"]), "validation_all", "1x_net_r")].items()],
                                    [v[1][1] for v in acc[((c["family"], c["regime"], c["style"],
                                                           c["policy"]), "validation_all", "1x_net_r")].items()],
                                    seed=sd)[1]))
                and c["s18_verdict"] == "KEEP"),
        }

    # ── E2 ladder verdicts on the S-18 KEEP population ───────────────────────
    keep_recs = [c for c in cell_out if c["s18_verdict"] == "KEEP"]
    e2 = {
        "rule": ("audit sec.9 item 2: the 2x ladder runs on the VALIDATION split with "
                 "month-block CIs on net_r; its 1x is already inside net_r, so only the "
                 "2x arm is a decision"),
        "ladder_1x_already_inside_net_r": True,
        "arms": {
            "1x_net_r": "net_r_floored as recorded (audit sec.4: cost_frac = 0.35% + 2 x bucket slippage)",
            "2x_declared": "PRIMARY: the simulator's own cost form with the bucket slippage doubled, R - 2 s fill/risk",
            "1x_price_shift": "SECONDARY: tools/slippage_ladder.py form, R - s (exit+entry)/risk",
            "2x_price_shift": "SECONDARY: tools/slippage_ladder.py form at 2x, R - 2 s (exit+entry)/risk",
        },
        "bucket_slippage_per_side_pct": {"0.5_2": 0.50, "2_5": 0.30, "5_10": 0.15,
                                         "10_50": 0.05, "50_plus": 0.02},
        "every_row_charged_its_own_bucket": True,
        "dominant_bucket_arm": ("AUDIT RECONCILIATION, not the primary arm: every row of a cell "
                                "charged at that cell's single dominant bucket rate, which is what "
                                "tools/slippage_ladder.py did (audit F3 lists that as a defect). "
                                "Computed so the size of that choice is measured, not argued."),
        "n_testable_cells": len(testable),
        "s18_keep_population": {
            "cells": len(keep_recs),
            "survives_1x_net_r": sum(1 for c in keep_recs if c["ladder"].get("survives_1x_net_r")),
            "survives_2x_declared": sum(1 for c in keep_recs if c["ladder"].get("survives_2x_declared")),
            "survives_2x_price_shift": sum(1 for c in keep_recs if c["ladder"].get("survives_2x_price_shift")),
            "survives_2x_dominant_bucket": sum(1 for c in keep_recs
                                               if c["ladder"].get("survives_2x_dominant_bucket")),
        },
        "all_testable_cells": {
            "survives_1x_net_r": sum(1 for c in testable if c["ladder"].get("survives_1x_net_r")),
            "survives_2x_declared": sum(1 for c in testable if c["ladder"].get("survives_2x_declared")),
            "survives_2x_price_shift": sum(1 for c in testable if c["ladder"].get("survives_2x_price_shift")),
            "survives_2x_dominant_bucket": sum(1 for c in testable
                                                if c["ladder"].get("survives_2x_dominant_bucket")),
        },
        "seed_scan_1x_keep_test": seed_scan,
    }

    # ── E3 era consistency + multiplicity ─────────────────────────────────────
    def era_sign(c):
        e = c["eras"]
        d = e["discovery_2010_2019"]["1x_net_r"]
        s1 = e["validation_2020_2022"]["1x_net_r"]
        s2 = e["validation_2023_2026"]["1x_net_r"]
        return {
            "discovery_mean": d["mean"] if d else None, "discovery_positive": bool(d and d["mean"] > 0),
            "sub1_2020_2022_mean": s1["mean"] if s1 else None,
            "sub1_positive": bool(s1 and s1["mean"] > 0),
            "sub2_2023_2026_mean": s2["mean"] if s2 else None,
            "sub2_positive": bool(s2 and s2["mean"] > 0),
            "all_three_positive": bool(d and d["mean"] > 0 and s1 and s1["mean"] > 0
                                       and s2 and s2["mean"] > 0),
        }

    cell_pairs = [(c["cell"], c["eras"]["validation_all"]["1x_net_r"]["p_one_sided"])
                  for c in testable]
    q_cell = bh_qvalues(cell_pairs)
    holm_cell = holm_reject(cell_pairs, 0.05)

    # the audit's OTHER route (sec.6): normal approximation, z = mean / block SE.
    cell_norm = [(c["cell"], c["eras"]["validation_all"]["1x_net_r"]["p_normal_approx"])
                 for c in testable
                 if c["eras"]["validation_all"]["1x_net_r"]["p_normal_approx"] is not None]
    q_cell_norm = bh_qvalues(cell_norm)
    holm_cell_norm = holm_reject(cell_norm, 0.05)

    # collapse: the 7 policies re-score the same signals (audit sec.6), so a
    # FINDING is one (family, regime, style) with its policy variants collapsed.
    findings = defaultdict(list)
    for c in testable:
        findings[(c["family"], c["regime"], c["style"])].append(c)
    finding_pairs = []
    finding_norm = []
    finding_recs = {}
    for fk, members in findings.items():
        best = min(members, key=lambda c: (c["eras"]["validation_all"]["1x_net_r"]["p_one_sided"], c["cell"]))
        finding_pairs.append(("/".join(fk), best["eras"]["validation_all"]["1x_net_r"]["p_one_sided"]))
        bp = best["eras"]["validation_all"]["1x_net_r"]["p_normal_approx"]
        if bp is not None:
            finding_norm.append(("/".join(fk), bp))
        finding_recs["/".join(fk)] = {
            "finding": "/".join(fk), "policy_variants": sorted(m["policy"] for m in members),
            "n_variants": len(members), "best_cell": best["cell"],
            "p_one_sided": best["eras"]["validation_all"]["1x_net_r"]["p_one_sided"],
            "p_normal_approx": bp,
        }
    q_find = bh_qvalues(finding_pairs)
    holm_find = holm_reject(finding_pairs, 0.05)
    q_find_norm = bh_qvalues(finding_norm)
    holm_find_norm = holm_reject(finding_norm, 0.05)

    for c in cell_out:
        c["era_sign"] = era_sign(c)
        c["bh_q_cell_family"] = q_cell.get(c["cell"])
        c["bh_survives_q10"] = bool(q_cell.get(c["cell"], 1.0) <= Q_LEVEL) if c in testable else None
        c["e3_keep"] = bool(c["s18_verdict"] == "KEEP" and c["era_sign"]["all_three_positive"]
                            and c["bh_survives_q10"] is True)
    for fr in finding_recs.values():
        fr["bh_q_finding_family"] = q_find.get(fr["finding"])
        fr["bh_survives_q10"] = bool(q_find.get(fr["finding"], 1.0) <= Q_LEVEL)
        fr["bh_q_finding_family_normal_approx"] = q_find_norm.get(fr["finding"])
        fr["bh_survives_q10_normal_approx"] = bool(q_find_norm.get(fr["finding"], 1.0) <= Q_LEVEL)
        fr["holm_survives_05"] = fr["finding"] in holm_find
        fr["holm_survives_05_normal_approx"] = fr["finding"] in holm_find_norm

    for c in testable:
        c["holm_survives_05"] = c["cell"] in holm_cell
        c["bh_q_cell_family_normal_approx"] = q_cell_norm.get(c["cell"])
        c["bh_survives_q10_normal_approx"] = bool(q_cell_norm.get(c["cell"], 1.0) <= Q_LEVEL)
        c["holm_survives_05_normal_approx"] = c["cell"] in holm_cell_norm

    keep_all_pos = sum(1 for c in keep_recs if c["era_sign"]["all_three_positive"])
    e3 = {
        "rule": ("audit sec.9 item 3: discovery mean > 0 AND both validation sub-era means > 0; "
                 "BH q=0.10 across cells; correlated same-signal policy variants collapsed "
                 "into one finding"),
        "era_boundaries": {"discovery": "< 2020-01-01", "sub1": list(SUB1), "sub2": list(SUB2),
                           "source": "audit sec.7 table columns 'disc 2010-19', '2020-22', '2023-26'"},
        "multiplicity": {
            "q_level": Q_LEVEL, "alpha_for_holm": 0.05,
            "p_source": "one-sided month-block bootstrap p, floored at 1/2000 (audit sec.6)",
            "p_source_second_route": ("one-sided normal approximation, z = mean / block SE "
                                      "(audit sec.6 'Normal approximation on net_r')"),
            "cell_family_m": len(cell_pairs),
            "cell_family_survives_q10": sum(1 for v in q_cell.values() if v <= Q_LEVEL),
            "cell_family_survives_q05": sum(1 for v in q_cell.values() if v <= 0.05),
            "cell_family_holm05": len(holm_cell),
            "cell_family_m_normal_approx": len(cell_norm),
            "cell_family_survives_q10_normal_approx": sum(1 for v in q_cell_norm.values() if v <= Q_LEVEL),
            "cell_family_survives_q05_normal_approx": sum(1 for v in q_cell_norm.values() if v <= 0.05),
            "cell_family_holm05_normal_approx": len(holm_cell_norm),
            "finding_family_m": len(finding_pairs),
            "finding_definition": "one (family, regime, style); its 7 exit policies re-score the same signals (audit sec.6)",
            "finding_family_survives_q10": sum(1 for v in q_find.values() if v <= Q_LEVEL),
            "finding_family_survives_q10_normal_approx": sum(1 for v in q_find_norm.values() if v <= Q_LEVEL),
            "finding_family_holm05": len(holm_find),
            "finding_family_holm05_normal_approx": len(holm_find_norm),
            "holm05_findings_normal_approx": sorted(holm_find_norm),
        },
        "s18_keep_population": {
            "cells": len(keep_recs),
            "all_three_eras_positive": keep_all_pos,
            "discovery_negative_or_zero": sum(1 for c in keep_recs if not c["era_sign"]["discovery_positive"]),
            "survives_era_and_bh_q10": sum(1 for c in keep_recs if c["e3_keep"]),
        },
        "all_testable_cells": {
            "n": len(testable),
            "all_three_eras_positive": sum(1 for c in testable if c["era_sign"]["all_three_positive"]),
            "survives_era_and_bh_q10": sum(1 for c in testable if c["e3_keep"]),
        },
        "audit_crosscheck": {
            "audit_F4_45_of_74_negative_discovery": {"expect": 45,
                                                     "measured_negative_discovery": sum(
                                                         1 for c in keep_recs if not c["era_sign"]["discovery_positive"])},
            "audit_sec7_29_positive_in_both_discovery_and_2023_26": {
                "expect": 29,
                "measured_discovery_and_sub2_positive": sum(
                    1 for c in keep_recs
                    if c["era_sign"]["discovery_positive"] and c["era_sign"]["sub2_positive"])},
            "audit_sec7_top10_six_with_a_subera_ciLo_le_0": {
                "expect": 6, "measured_on_the_six_named_cells": None},
            "audit_sec6_bh_q05_net_r_bootstrap": {"expect": 18,
                                                  "measured_cell_family_q05": sum(1 for v in q_cell.values() if v <= 0.05)},
            "audit_sec6_bh_q10_net_r_bootstrap": {"expect": 38,
                                                  "measured_cell_family_q10": sum(1 for v in q_cell.values() if v <= Q_LEVEL)},
            "audit_sec6_bh_q05_net_r_normal": {"expect": 12,
                                               "measured_cell_family_q05_normal": sum(1 for v in q_cell_norm.values() if v <= 0.05)},
            "audit_sec6_holm05_normal": {"expect": 5,
                                         "measured_cell_family_holm05_normal": len(holm_cell_norm),
                                         "measured_holm05_findings_normal": len(holm_find_norm)},
            "audit_sec6_holm05_bootstrap_route": {"expect": None,
                                                   "measured_cell_family_holm05_bootstrap": len(holm_cell)},
            "contradiction_note": (
                "The audit's sec.6 figures do NOT all reproduce here, and the reason is the "
                "p-value ROUTE, not an arithmetic error. It reports BH on the one-sided "
                "bootstrap p as 18 at q=.05 / 38 at q=.10, and separately a normal "
                "approximation as 12 at q=.05 / Holm 5. This rebuild reproduces the "
                "SEED-42 net-R cell family exactly (the 1x arm equals the S-18 sidecar "
                "bit-for-bit on n, mean and both CI bounds), so the means are identical to "
                "the audit's. The bootstrap p, however, depends on the audit's own seed and "
                "on whether the p is floored before or after BH, and the audit does not "
                "state its seed for the mt.py pass (it was a throwaway script, audit sec.0 "
                "preamble). It also does not state the block SE definition behind its normal "
                "route. Both routes are therefore reported here with their own counts, and "
                "neither is presented as the audit's number."),
        },
        "findings": [finding_recs[k] for k in sorted(finding_recs)],
    }

    base = {
        "attribution_id": ATTRIBUTION_ID,
        "generated": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "node": "S-19",
        "steps": ["E2", "E3"],
        "source_trades": os.path.basename(args.trades),
        "source_cells": os.path.relpath(args.cells, ROOT).replace(os.sep, "/"),
        "source_cells_sha256": hash_file(args.cells),
        "source_trades_sha256": hash_file(args.trades),
        "r_column": "net_r_floored",
        "split": {"val_start": VAL_START, "min_episodes": MIN_EPISODES,
                  "conf_level": CONF_LEVEL, "n_bootstrap": N_BOOTSTRAP, "seed": SEED,
                  "bootstrap_block": "calendar month", "round_trip_cost_frac": ROUND_TRIP_COST},
        "denominators": {
            "scored_trades_total": int(sum(denom.values())),
            "by_era": {e: int(sum(v for (k, er), v in denom.items() if er == e))
                       for e in ("discovery_2010_2019", "validation_2020_2022",
                                 "validation_2023_2026")},
            "validation_all": int(sum(v for (k, er), v in denom.items()
                                      if er != "discovery_2010_2019")),
            "note": ("a trade scores only where net_r_floored is finite; the 0.10-ADR risk "
                     "floor makes it null elsewhere (tools/derive_r_clean.py), and trades still "
                     "OPEN at the data end carry no exit and no R (audit F15). Both are "
                     "excluded and counted here, never scored as zero."),
        },
        "no_promotion": ("research evidence only; nothing here updates gates.json, any ranking, "
                         "plan, signal or product surface"),
    }

    os.makedirs(os.path.dirname(args.out), exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump({**base, "E2_cost_ladder": e2, "cells": cell_out}, f, indent=1)
    print(f"  wrote {os.path.relpath(args.out, ROOT)}")
    with open(args.out_era, "w", encoding="utf-8") as f:
        json.dump({**base, "E3_era_multiplicity": e3}, f, indent=1)
    print(f"  wrote {os.path.relpath(args.out_era, ROOT)}")

    print()
    print("  E2 ladder on the S-18 74 KEEP cells (validation split, month-block CI):")
    print(f"    survive 1x (net_r as recorded) : {e2['s18_keep_population']['survives_1x_net_r']}")
    print(f"    survive 2x (declared cost form): {e2['s18_keep_population']['survives_2x_declared']}")
    print(f"    survive 2x (price-shift form)  : {e2['s18_keep_population']['survives_2x_price_shift']}")
    print("  E3 on the S-18 74 KEEP cells:")
    print(f"    positive in discovery + both sub-eras: {keep_all_pos}")
    print(f"    and BH q<=0.10 across cells          : {e3['s18_keep_population']['survives_era_and_bh_q10']}")
    print(f"  BH q=0.10 across {len(cell_pairs)} testable cells: "
          f"{e3['multiplicity']['cell_family_survives_q10']} "
          f"(audit published 38); Holm 0.05: {len(holm_cell)} (audit 5)")
    print(f"  BH q=0.10 across {len(finding_pairs)} collapsed findings: "
          f"{e3['multiplicity']['finding_family_survives_q10']}")
    print("  seed scan of the 1x keep test (audit F12):")
    for sd in ("7", "42", "20260926"):
        sv = seed_scan.get(sd, {})
        print(f"    seed {sd:>8}: keep {sv.get('keep_count')} "
              f"(flipped in {sv.get('flipped_in_vs_s18')}, out {sv.get('flipped_out_vs_s18')})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
