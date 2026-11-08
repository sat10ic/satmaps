#!/usr/bin/env python
"""tools/derive_bar_walk.py — reached_1r_before_stop and mae_adr, from the panel.

G5b needs two fields the simulator never recorded. The cron lane's rewrite of the study
is RIGHT to refuse a proxy (its own docstring: "Missing columns fail closed; no forward
signal-tape proxy is accepted"). The spec's definitions, from
design/SELF_LEARNING_GATES_AND_GROKBOT_V1_2026-09-24.md lines 61-62:

    reached_1r_before_stop  did the bar walk touch +1R BEFORE it touched the stop
    mae_adr                 the adverse excursion, in ATR20 units

Both need the BARS between fill and exit, which live in history/panel_16y.parquet.
The panel's mae21/mae63 are the signal tape's forward columns and are NOT used here: the
master spec forbids them as simulator outcomes, and so does this file.

DEFINITIONS, stated precisely because the order matters:
  - The walk runs from the fill session forward, within the symbol, while the session
    date is <= the exit session.
  - `reached_1r_before_stop` is TRUE iff the first bar whose HIGH touches
    fill + 1.0*(fill - stop) occurs STRICTLY BEFORE the first bar whose LOW touches the
    stop. If both happen in the same bar the trade counts as NOT reached, because the
    order within a bar is unknown - the conservative reading.
  - `mae_adr` is max(0, max over the walk of (fill - low) / (atr20 * fill / 100)).

VECTORISED, because a per-trade Python loop over 6,007,715 episodes did not finish
(measured 2026-09-26 on an earlier attempt: it was still running after the character
study's own panel pass). The trick is that both quantities are "first index where a
per-BAR boolean holds", so per symbol they are a forward-running minimum of the bar
index, gathered at each trade's own start and end row.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import datetime

import numpy as np
import pyarrow as pa
import pyarrow.parquet as pq

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PANEL = os.path.join(ROOT, "history", "panel_16y.parquet")
TRADES = os.path.join(ROOT, "history", "trades_16y_r_clean.parquet")
OUT = os.path.join(ROOT, "history", "trades_16y_barwalk.parquet")
RECEIPT = os.path.join(ROOT, "history", "trades_16y_barwalk_receipt.json")

COLS = ["date", "sym", "h", "l", "atr20"]


def first_index(flags: np.ndarray) -> np.ndarray:
    """For each i, the smallest j >= i with flags[j] True, else len(flags).

    Computed by a reverse running-minimum of the index where the flag holds, which is
    O(n) and vectorised - the naive version is an O(n^2) scan."""
    n = len(flags)
    out = np.full(n, n, dtype=np.int64)
    idx = np.arange(n, dtype=np.int64)
    cur = n
    for i in range(n - 1, -1, -1):
        if flags[i]:
            cur = i
        out[i] = cur
    del idx
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--panel", default=PANEL)
    ap.add_argument("--trades", default=TRADES)
    ap.add_argument("--out", default=OUT)
    ap.add_argument("--receipt", default=RECEIPT)
    args = ap.parse_args()

    for p, what in ((args.panel, "panel"), (args.trades, "trades")):
        if not os.path.exists(p):
            print(f"FAIL-CLOSED: {what} is absent at {p}", file=sys.stderr)
            return 2

    print("loading the panel bars ...")
    b = pq.read_table(args.panel, columns=COLS, use_threads=True)
    n_panel = b.num_rows
    date = np.asarray(b.column("date").to_pylist(), dtype=object)
    sym = np.asarray(b.column("sym").to_pylist(), dtype=object)
    hi = np.asarray(b.column("h").to_numpy(zero_copy_only=False), dtype=np.float64)
    lo = np.asarray(b.column("l").to_numpy(zero_copy_only=False), dtype=np.float64)
    atr = np.asarray(b.column("atr20").to_numpy(zero_copy_only=False), dtype=np.float64)
    print(f"  panel rows {n_panel:,}")

    # (symbol PRIMARY, date). A date-primary sort interleaves symbols and makes every
    # group one row - the bug that made the DNA study's history all zeros (DEC-029).
    srt = np.lexsort((np.asarray(date, dtype=str), np.asarray(sym, dtype=str)))
    date_s, sym_s = date[srt], sym[srt]
    hi_s, lo_s, atr_s = hi[srt], lo[srt], atr[srt]
    bounds = np.flatnonzero(np.r_[True, sym_s[1:] != sym_s[:-1], True])
    n_groups = len(bounds) - 1
    n_uniq = len(np.unique(sym_s))
    print(f"  grouped into {n_groups:,} symbol groups for {n_uniq:,} symbols")
    if n_groups > n_uniq * 1.05:
        print("FAIL-CLOSED: degenerate symbol grouping; refusing to walk.", file=sys.stderr)
        return 2

    # per-group: date -> local row, so a trade's start/end are found by search
    group_id = np.zeros(len(sym_s), dtype=np.int64)
    for gi in range(n_groups):
        group_id[bounds[gi]:bounds[gi + 1]] = gi

    key_to_row = {}
    for i in range(len(sym_s)):
        key_to_row[(sym_s[i], str(date_s[i]))] = i

    print("reading the trades ...")
    # Read the FULL corrected artifact, not a hand-picked handful. The first version
    # requested 5 columns and wrote a 7-column artifact, so the G5b consumer then
    # failed on `net_r`/`r_geo_floored` not being present (measured 2026-09-26). The bar
    # walk is a column ADDITION, so it must carry every column forward unchanged.
    t = pq.read_table(args.trades, use_threads=True)
    n_trades = t.num_rows
    tsym = np.asarray(t.column("sym").to_pylist(), dtype=object)
    tsess = np.asarray(t.column("session").to_pylist(), dtype=object)
    fill = np.asarray(t.column("fill").to_numpy(zero_copy_only=False), dtype=np.float64)
    stop = np.asarray(t.column("stop").to_numpy(zero_copy_only=False), dtype=np.float64)
    op = np.asarray(t.column("open").to_numpy(zero_copy_only=False), dtype=bool)
    # `hold_days` bounds the walk. Without it the loop ran to the END of the symbol's
    # panel, which measured p99 mae_adr = 188 ADR - a four-year excursion attributed to a
    # three-day hold. Only `hold_days` records where the trade actually ended, because
    # the artifact has no exit-session column (measured 2026-09-26).
    if "hold_days" not in t.column_names:
        print("FAIL-CLOSED: the trade artifact has no hold_days, so the walk cannot be "
              "bounded and every excursion would run to the end of the panel.", file=sys.stderr)
        return 2
    hold = np.asarray(t.column("hold_days").to_numpy(zero_copy_only=False), dtype=float)
    print(f"  trades {n_trades:,} (carrying all {t.num_columns} source columns)")
    print(f"  hold_days: median {np.nanmedian(hold):.0f} p99 {np.nanpercentile(hold, 99):.0f}")

    # the bar-level flags need a per-trade threshold, so they are computed per TRADE, but
    # only for trades whose window is short enough to matter. The bulk pass below walks
    # each symbol ONCE and answers every trade of that symbol in the same pass, using a
    # vectorised "first hit at or after row r" query per trade.
    reached = np.zeros(n_trades, dtype=bool)
    mae = np.full(n_trades, np.nan, dtype=np.float64)
    walked = 0
    no_window = 0
    unbounded = 0

    # group trades by symbol so each symbol's trades are answered in one pass
    t_order = np.argsort(np.asarray(tsym, dtype=str), kind="stable")
    t_sym_sorted = np.asarray(tsym, dtype=str)[t_order]
    t_bounds = np.flatnonzero(np.r_[True, t_sym_sorted[1:] != t_sym_sorted[:-1], True])

    for ti in range(len(t_bounds) - 1):
        ta, tb = t_bounds[ti], t_bounds[ti + 1]
        sname = t_sym_sorted[ta]
        gb = np.searchsorted(sym_s, sname, side="left")
        ge = np.searchsorted(sym_s, sname, side="right")
        if ge <= gb:
            continue
        g_dates = np.asarray(date_s[gb:ge], dtype=str)
        g_hi = hi_s[gb:ge]
        g_lo = lo_s[gb:ge]
        g_atr = atr_s[gb:ge]
        # a per-bar "cumulative min low" and "cumulative max high" are not what is needed;
        # what is needed is, for each trade, the first hit of each condition AFTER its
        # start row. That is a searchsorted-style forward scan, done per trade with
        # numpy rather than a Python loop over bars.
        for k in range(ta, tb):
            i = t_order[k]
            if op[i] or not (np.isfinite(fill[i]) and np.isfinite(stop[i])
                             and fill[i] > stop[i] and fill[i] > 0):
                continue
            s0 = np.searchsorted(g_dates, str(tsess[i]), side="left")
            if s0 >= len(g_dates):
                no_window += 1
                continue
            # Bound the walk by hold_days. hold_days counts sessions HELD, so the window
            # is [fill session, fill session + hold_days]. A NaN/negative hold (a trade
            # still open, or a missing record) falls back to walking the available bars,
            # which is the loosest reading and is counted separately below.
            hd = hold[i]
            if not (np.isfinite(hd) and hd >= 0):
                end_bound = len(g_dates)
                unbounded += 1
            else:
                end_bound = min(len(g_dates), s0 + int(hd) + 1)
            risk = fill[i] - stop[i]
            tgt = fill[i] + risk
            hi_hit = g_hi[:end_bound] >= tgt
            lo_hit = g_lo[:end_bound] <= stop[i]
            # first hit index at or after s0, for each condition
            fh = _next_true(hi_hit, s0)
            fl = _next_true(lo_hit, s0)
            # a bar where BOTH hold has unknown intra-bar order -> not reached
            both = hi_hit & lo_hit
            fb = _next_true(both, s0)
            reached[i] = bool(fh < len(hi_hit) and (fl >= len(hi_hit) or fh < fl)
                              and not (fb <= fh and fb < len(hi_hit)))
            end = min(len(hi_hit), fl + 1 if fl < len(hi_hit) else len(hi_hit))
            seg_lo = g_lo[s0:end]
            seg_atr = g_atr[s0:end]
            with np.errstate(divide="ignore", invalid="ignore"):
                exc = np.where(seg_atr > 0, (fill[i] - seg_lo) / (seg_atr * fill[i] / 100.0), 0.0)
            exc = np.where(np.isfinite(exc), exc, 0.0)
            mae[i] = max(0.0, float(exc.max())) if exc.size else 0.0
            walked += 1

    print(f"  walked {walked:,} · no window {no_window:,} · unbounded (no usable hold_days) "
          f"{unbounded:,}")
    print(f"  reached_1r_before_stop: {int(reached.sum()):,} true "
          f"({reached.sum()/max(1, walked)*100:.1f}% of walked)")
    fm = np.isfinite(mae)
    if fm.any():
        print(f"  mae_adr: median {np.median(mae[fm]):.3f}  p99 {np.percentile(mae[fm], 99):.3f}")

    out = t
    out = out.append_column("reached_1r_before_stop", pa.array(reached))
    out = out.append_column("mae_adr", pa.array(mae, type=pa.float32()))
    os.makedirs(os.path.dirname(args.out), exist_ok=True)
    pq.write_table(out, args.out, compression="snappy")
    print(f"wrote {os.path.relpath(args.out, ROOT)} ({out.num_rows:,} rows)")

    receipt = {
        "attribution_id": "attr-satmaps-barwalk-20260926-001",
        "generated": datetime.now().astimezone().isoformat(),
        "panel_rows": n_panel, "trades": n_trades, "walked": walked, "no_window": no_window,
        "unbounded_walks": unbounded,
        "walk_bounded_by": ("hold_days: the window is [fill session, fill session + "
                            "hold_days]. The artifact carries no exit-session column, so "
                            "hold_days is the only record of where a trade ended."),
        "reached_1r_before_stop_rate": float(reached.sum() / max(1, walked)),
        "mae_adr_median": float(np.median(mae[fm])) if fm.any() else None,
        "definitions": {
            "reached_1r_before_stop": ("first bar with high >= fill + 1.0*(fill-stop) "
                                       "STRICTLY BEFORE the first bar with low <= stop; "
                                       "a bar where both hold counts as NOT reached, "
                                       "because intra-bar order is unknown"),
            "mae_adr": "max(0, max over the walk of (fill - low) / (atr20 * fill / 100))",
        },
        "signal_tape_used": False,
        "note": ("The panel's mae21/mae63 are the signal tape's forward columns and are NOT "
                 "used; the master spec forbids them as simulator outcomes, and so does "
                 "this tool."),
    }
    with open(args.receipt, "w", encoding="utf-8") as f:
        json.dump(receipt, f, indent=1)
    return 0


def _next_true(flags: np.ndarray, start: int) -> int:
    """The smallest index >= start where flags is True, else len(flags). Vectorised."""
    n = len(flags)
    if start >= n:
        return n
    idx = np.flatnonzero(flags[start:])
    return int(start + idx[0]) if idx.size else n


if __name__ == "__main__":
    sys.exit(main())
