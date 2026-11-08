#!/usr/bin/env python
"""Throwaway probe: E2b re-walk rate + cost-bucket reverse check.

Not a deliverable. Measures (a) the compact panel build, (b) the trade_sim
run_policy walk rate on E2b geometry (fill = next open), and (c) whether each
row's recorded cost_frac recovers the simulator's own bucket mapping.
"""
import os
import sys
import time
from collections import Counter

import numpy as np
import pyarrow.parquet as pq

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import trade_sim  # noqa: E402

PANEL = os.path.join(ROOT, "history", "panel_16y.parquet")
TRADES = os.path.join(ROOT, "history", "trades_16y_r_clean.parquet")
SLIP = {0.0050: "0.5_2", 0.0030: "2_5", 0.0015: "5_10", 0.0005: "10_50", 0.0002: "50_plus"}


def build_panel():
    t0 = time.time()
    codes = {}
    parts = {k: [] for k in ("date", "o", "h", "l", "c", "ema10")}
    syms = []
    pf = pq.ParquetFile(PANEL)
    for b in pf.iter_batches(batch_size=500_000,
                             columns=["sym", "date", "o", "h", "l", "c", "ema10"]):
        sy = b.column(0).to_pylist()
        syms.append(np.array([codes.setdefault(s, len(codes)) for s in sy], dtype=np.int32))
        parts["date"].append(np.asarray(b.column(1).to_numpy(zero_copy_only=False))
                            .astype("datetime64[D]").astype(np.int32))
        for i, k in enumerate(("o", "h", "l", "c", "ema10")):
            parts[k].append(np.asarray(b.column(2 + i).to_numpy(zero_copy_only=False),
                                       dtype=np.float64))
    out = {k: np.concatenate(v) for k, v in parts.items()}
    out["sym"] = np.concatenate(syms)
    order = np.lexsort((out["date"], out["sym"]))
    for k in out:
        out[k] = out[k][order]
    idx = np.arange(len(codes))
    starts = np.searchsorted(out["sym"], idx, side="left")
    ends = np.searchsorted(out["sym"], idx, side="right")
    print(f"  panel: {len(out['sym']):,} rows / {len(codes)} syms in {time.time()-t0:.1f}s")
    return out, codes, starts, ends


def main():
    panel, codes, starts, ends = build_panel()
    pf = pq.ParquetFile(TRADES)
    cols = ["sym", "session", "style", "policy", "fill", "stop", "exit", "adtv_cr",
            "adr20", "net_r_floored", "cost_frac", "exit_rule", "hold_days",
            "partial_price", "partial_idx"]
    bucket_check = Counter()
    walked = 0
    missing_next = 0
    missing_sym = 0
    below_stop = 0
    t0 = time.time()
    for rg in range(pf.num_row_groups):
        t = pf.read_row_group(rg, columns=cols)
        d = {c: t.column(c).to_pylist() for c in cols}
        for i in range(t.num_rows):
            if d["style"][i] != "E2" or d["fill"][i] is None:
                continue
            cf = d["cost_frac"][i]
            if cf is not None:
                sl = round((cf - 0.0035) / 2.0, 6)
                want = SLIP.get(round(trade_sim.slippage_per_side(d["adtv_cr"][i]), 6))
                bucket_check[(want, SLIP.get(sl, f"?{sl}"))] += 1
            sc = codes.get(d["sym"][i])
            if sc is None:
                missing_sym += 1
                continue
            lo, hi = starts[sc], ends[sc]
            ds = panel["date"][lo:hi]
            want = np.datetime64(d["session"][i]).astype("datetime64[D]").astype(np.int32)
            pos = int(np.searchsorted(ds, want))
            if pos >= (hi - lo) or ds[pos] != want:
                missing_sym += 1
                continue
            g = pos + 1
            if g >= (hi - lo):
                missing_next += 1
                continue
            if walked < 5000:
                bars = [{"o": float(panel["o"][lo + j]), "h": float(panel["h"][lo + j]),
                         "l": float(panel["l"][lo + j]), "c": float(panel["c"][lo + j]),
                         "ema10": (float(panel["ema10"][lo + j])
                                   if np.isfinite(panel["ema10"][lo + j]) else None)}
                        for j in range(g, min(g + trade_sim.HORIZON, hi - lo))]
                stop = float(d["stop"][i])
                nb = bars[0]["o"]
                if nb <= stop:
                    below_stop += 1
                res = trade_sim.run_policy(d["policy"][i], "E1", bars, 0, nb, stop)
                walked += 1
                if walked <= 5:
                    print(f"    {d['sym'][i]} {d['session'][i]} {d['policy'][i]} "
                          f"close={d['fill'][i]:.2f} open={nb:.2f} stop={stop:.2f} "
                          f"E2 rule={d['exit_rule'][i]} exit={d['exit'][i]} -> "
                          f"E2b rule={res['rule']} px={res['final_price']}")
    dt = time.time() - t0
    print(f"  walked {walked} in {dt:.2f}s ({walked/dt:.0f}/s) -> full 310k est "
          f"{309904/(walked/dt):.0f}s")
    print(f"  missing next session {missing_next}, missing sym/session {missing_sym}, "
          f"open<=stop {below_stop}")
    bad = sum(v for (w, g), v in bucket_check.items() if w != g)
    print(f"  cost_frac bucket mismatches: {bad:,} of {sum(bucket_check.values()):,}")
    for k, v in bucket_check.most_common(8):
        print(f"    {k} x{v}")


if __name__ == "__main__":
    main()
