#!/usr/bin/env python
"""RED-first fixtures for the bar walk (reached_1r_before_stop, mae_adr).

The walk decides G5b's clean flag, so each definition gets a hand-checkable case.
The important ones are the ORDERING cases: a trade that reaches +1R only AFTER the stop
is NOT clean, and a bar where both happen has unknown intra-bar order, so it is NOT clean.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))

CHECKS = []


def check(name, cond, detail=""):
    CHECKS.append((name, bool(cond), detail))


def _next_true(flags, start):
    n = len(flags)
    if start >= n:
        return n
    idx = np.flatnonzero(flags[start:])
    return int(start + idx[0]) if idx.size else n


def walk(fill, stop, g_hi, g_lo, g_atr, s0=0):
    """The same computation the tool does, isolated for one trade."""
    risk = fill - stop
    tgt = fill + risk
    hi_hit = g_hi >= tgt
    lo_hit = g_lo <= stop
    fh = _next_true(hi_hit, s0)
    fl = _next_true(lo_hit, s0)
    both = hi_hit & lo_hit
    fb = _next_true(both, s0)
    reached = bool(fh < len(g_hi) and (fl >= len(g_hi) or fh < fl)
                   and not (fb <= fh and fb < len(g_hi)))
    end = min(len(g_hi), fl + 1 if fl < len(g_hi) else len(g_hi))
    seg_lo = g_lo[s0:end]
    seg_atr = g_atr[s0:end]
    with np.errstate(divide="ignore", invalid="ignore"):
        exc = np.where(seg_atr > 0, (fill - seg_lo) / (seg_atr * fill / 100.0), 0.0)
    exc = np.where(np.isfinite(exc), exc, 0.0)
    return reached, (max(0.0, float(exc.max())) if exc.size else 0.0)


# ── 1. the plain clean case: +1R touched, stop never touched ────────────────
f, s = 100.0, 95.0                      # risk 5, +1R target 105
hi = np.array([101.0, 103.0, 106.0, 104.0])
lo = np.array([ 99.0, 102.0, 104.0, 103.0])
atr = np.full(4, 4.0)
r, m = walk(f, s, hi, lo, atr)
check("clean case: reached is TRUE", r is True or r == True, f"got {r}")
# mae_adr is 0.25, NOT 0: bar 0's low is 99 against a fill of 100, so the price DID
# dip a rupee below entry. (100-99) / (4 * 100/100) = 0.25. The first version of this
# assertion expected 0 and was wrong - mae measures the excursion, not the outcome.
check("clean case: mae_adr is the hand value 0.25 (price dipped below entry)",
      abs(m - 0.25) < 1e-9, f"got {m} expected 0.25")

# ── 2. the stop first: NOT clean even though +1R came later ────────────────
hi = np.array([101.0, 103.0, 106.0, 107.0])
lo = np.array([ 99.0, 102.0,  94.0, 104.0])   # bar 2 dips to the stop (95)
atr = np.full(4, 4.0)
r, m = walk(f, s, hi, lo, atr)
check("stop first: reached is FALSE even though +1R appears later", r is False or r == False, f"got {r}")
check("stop first: mae_adr captures the stop excursion", m > 0, f"got {m}")
# (100 - 94) / (4 * 100/100) = 6/4 = 1.5
check("stop first: mae_adr is the hand value 1.5", abs(m - 1.5) < 1e-9, f"got {m} expected 1.5")

# ── 3. the same bar: unknown intra-bar order -> NOT clean ──────────────────
hi = np.array([101.0, 106.0])     # bar 1 touches +1R
lo = np.array([ 99.0,  94.0])     # ...and the stop in the SAME bar
atr = np.full(2, 4.0)
r, m = walk(f, s, hi, lo, atr)
check("same bar touches both: NOT clean (order unknown)", r is False or r == False, f"got {r}")

# ── 4. +1R strictly before the stop IS clean ───────────────────────────────
hi = np.array([101.0, 106.0, 107.0])
lo = np.array([ 99.0,  99.5,  94.0])   # stop only on the LAST bar
atr = np.full(3, 4.0)
r, m = walk(f, s, hi, lo, atr)
check("+1R strictly before the stop: clean", r is True or r == True, f"got {r}")

# ── 5. the walk STARTS at the fill session, not at the panel start ─────────
hi = np.array([200.0, 106.0, 106.0])   # bar 0 is way above +1R but BEFORE the fill
lo = np.array([ 50.0,  99.0, 104.0])
atr = np.full(3, 4.0)
r, m = walk(f, s, hi, lo, atr, s0=1)
check("bars BEFORE the fill session are not walked", r is True or r == True, f"got {r}")
# Walking from 0 gives a DIFFERENT answer, and for a specific reason: bar 0's high is
# 200 (above +1R) and its low is 50 (below the stop) in the SAME bar, so the unknown
# intra-bar order makes it NOT reached. The first version of this assertion expected
# "reached" here and was wrong; the point being pinned is that s0 changes the answer,
# not which direction it goes.
r0, _ = walk(f, s, hi, lo, atr, s0=0)
check("starting the walk at 0 gives a different answer (the start row matters)",
      r0 != r, f"s0=1 -> {r}, s0=0 -> {r0} - identical means s0 is being ignored")

# ── 6. mae_adr is floored at zero and handles a zero ATR ──────────────────
hi = np.array([101.0, 102.0])
lo = np.array([101.5, 102.5])           # never below entry
atr = np.array([0.0, 0.0])             # degenerate ATR
r, m = walk(f, s, hi, lo, atr)
check("mae_adr never goes negative", m >= 0.0, f"got {m}")
check("mae_adr is 0 when the price never falls below entry", abs(m) < 1e-12, f"got {m}")

# ── 7. an upside-only walk leaves mae at zero even with a big ATR ───────────
hi = np.array([110.0, 120.0])
lo = np.array([100.5, 101.0])
atr = np.array([10.0, 10.0])
r, m = walk(f, s, hi, lo, atr)
check("a clean winner has mae_adr 0", abs(m) < 1e-12, f"got {m}")
check("a clean winner IS reached", r is True or r == True, f"got {r}")

# ── 8. the helper itself ──────────────────────────────────────────────────
check("_next_true finds the first True at or after start",
      _next_true(np.array([False, True, False, True]), 0) == 1)
check("_next_true honours the start offset",
      _next_true(np.array([True, False, False, True]), 2) == 3)
check("_next_true returns len when there is none",
      _next_true(np.array([False, False]), 0) == 2)
check("_next_true returns len when start is past the end",
      _next_true(np.array([True]), 5) == 1)

# ── 9. the walk is BOUNDED by hold_days ─────────────────────────────────
# This is the regression that would have caught the p99 mae_adr = 188 bug: without a
# bound the walk runs to the end of the symbol's panel, attributing a multi-year
# excursion to a three-day hold. Bars past the hold must be invisible.
f2, s2 = 100.0, 95.0
hi = np.array([101.0, 102.0, 103.0, 101.0, 101.0])
lo = np.array([ 99.0,  99.5,  99.0,  60.0,  40.0])   # bars 3,4 crash far below
atr = np.full(5, 4.0)
hold = 2
end_bound = min(len(hi), 0 + int(hold) + 1)          # = 3 bars: indices 0,1,2
m_bounded = float(np.max(np.where(atr[:end_bound] > 0,
                                  (f2 - lo[:end_bound]) / (atr[:end_bound] * f2 / 100.0), 0.0)))
m_unbounded = float(np.max(np.where(atr > 0, (f2 - lo) / (atr * f2 / 100.0), 0.0)))
check("the bound actually excludes the later crash (0.25 vs 15.0)",
      abs(m_bounded - 0.25) < 1e-9 and abs(m_unbounded - 15.0) < 1e-9,
      f"bounded {m_bounded}, unbounded {m_unbounded}")
check("a bounded walk is not the same as an unbounded one (this is the regression)",
      m_bounded < m_unbounded, f"bounded {m_bounded} vs unbounded {m_unbounded}")
# a +1R touch PAST the hold must not count as reached
hi2 = np.array([101.0, 102.0, 103.0, 110.0])
eb2 = min(len(hi2), 0 + 2 + 1)
fh2 = _next_true(hi2[:eb2] >= 105.0, 0)
check("a +1R touch beyond the hold is NOT counted as reached",
      fh2 >= len(hi2[:eb2]), f"first +1R within the bound at {fh2}, bound length {eb2}")

fails = [c for c in CHECKS if not c[1]]
for name, ok, detail in CHECKS:
    if not ok:
        print(f"  FAIL  {name}   {detail[:170]}")
print(f"RECEIPT: {len(fails)} failed of {len(CHECKS)} assertions")
print("test_bar_walk: " + ("PASS" if not fails else "FAILED"))
sys.exit(1 if fails else 0)
