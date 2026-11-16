#!/usr/bin/env python3
"""Defect demonstration (audit of the Track Record lane, 16 Nov 2026): snipe_ledger.resolve_trade with the X5 exit books a time exit
early when it is handed fewer than its 10 bars.

resolve_trade sets the X5 window to min(bars given, 10) (`max_bars = min(len(cl), 10)`), so a call handed 4 bars of a window that is
still running comes back CLOSED with a 'day4' time exit, a final result that does not exist yet. lane_ledger.resolve_entry guards this
(it calls only when the whole window exists); any other caller does not. On the 13 Nov store, 1,660 frozen lane calls would be closed
this way (design/data/track_record_audit.json, reconciliation[lane_ledgers.json].counted.resolver_time_exit_on_short_window).

snipe_ledger.py is frozen and is not edited here. This file shows the defect on the real function (test 1), then the proposed guard
(`guarded`) fixing it (tests 2-4). Proposed fix for the local machine (SatMaps/TASKS.md): for the extended rules, use max_bars = 10 so
the loop's own `if k > len(cl): return None` reports a short window as undecided; or keep the function and make every caller apply
`guarded`.

Run: python web/tools/test_resolve_trade_short_window.py   (or pytest)
"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import snipe_ledger as SL  # noqa: E402

WINDOW = 10
EXTENDED = ("half_1r_trail", "X5")

# a buy-stop at 100 with the stop at 95 (+1R = 105): filled on day 1, then drifting between stop and target
OP = [99.5, 100.4, 100.8, 101.0, 101.2, 101.5, 101.9, 102.3, 102.6, 103.0]
HI = [101.0, 101.5, 102.0, 102.2, 102.5, 102.8, 103.1, 103.4, 103.8, 104.0]
LO = [99.0, 99.6, 100.1, 100.4, 100.7, 101.0, 101.3, 101.7, 102.0, 102.4]
CL = [100.5, 101.0, 101.6, 101.9, 102.1, 102.5, 102.8, 103.2, 103.5, 103.9]


def call(n, hi=HI, lo=LO, cl=CL, op=OP):
    return SL.resolve_trade(100.0, 95.0, np.array(hi[:n]), np.array(lo[:n]), np.array(cl[:n]), rule="X5", fill_mode="E1",
                            op=np.array(op[:n]), liquidity_tier="ge50cr")


def guarded(entry, stop, hi, lo, cl, rule="X5", **kw):
    """the proposed guard: an extended-rule call with fewer than WINDOW bars is undecided unless it ended on a stop or trail inside them"""
    res = SL.resolve_trade(entry, stop, hi, lo, cl, rule=rule, **kw)
    if rule in EXTENDED and len(cl) < WINDOW and res and "void" not in res and str(res.get("exit", "")).endswith(f"day{len(cl)}"):
        return None
    return res


def gcall(n, hi=HI, lo=LO, cl=CL, op=OP):
    return guarded(100.0, 95.0, np.array(hi[:n]), np.array(lo[:n]), np.array(cl[:n]), rule="X5", fill_mode="E1",
                   op=np.array(op[:n]), liquidity_tier="ge50cr")


def test_defect_unguarded_books_a_time_exit_on_a_short_window():
    """the defect, on the real function: 4 bars of a running 10-bar window come back as a final 'day4' exit (should be undecided)"""
    r = call(4)
    assert r is not None and r.get("exit") == "day4" and r.get("day") == 4, r


def test_guard_keeps_a_short_window_open():
    for n in range(1, WINDOW):
        assert gcall(n) is None, (n, gcall(n))


def test_guard_equals_the_function_on_a_full_window():
    full = call(WINDOW)
    assert full is not None and full["exit"] == "day10"
    assert gcall(WINDOW) == full


def test_guard_keeps_a_real_stop_inside_a_short_window():
    lo = list(LO)
    lo[2] = 94.0                     # day 3 trades through the stop
    r = gcall(4, lo=lo)
    assert r is not None and r["exit"] == "stop" and r["day"] == 3, r
    assert r == call(4, lo=lo)


if __name__ == "__main__":
    bad = 0
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            try:
                fn()
                print("ok  ", name)
            except AssertionError as e:
                bad += 1
                print("FAIL", name, e)
    print("ALL PASS" if not bad else f"{bad} FAILED")
    sys.exit(1 if bad else 0)
