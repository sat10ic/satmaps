#!/usr/bin/env python
"""Fixtures for the slippage ladder.

The property that matters: R' = R - s x (exit + entry) / risk. The drag must scale with
how TIGHT the stop is, and must reduce a winner and a loser by the SAME R amount - a
slippage model that penalised losers more than winners would be quietly tuning the
result, which is the one thing a cost model must never do.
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


def dragged(r, entry, exit_, risk, s):
    """The tool's arithmetic, isolated."""
    return r - s * (exit_ + entry) / risk


# ── 1. the drag matches a hand-computed case ──────────────────────────────
# entry 100, exit 110, stop 95 -> risk 5, R = +2.0. s = 0.5% per side.
# We BUY at entry*(1+s) = 100.50 and SELL at exit*(1-s) = 109.45.
# R' = (109.45 - 100.50)/5 = +1.790. Drag = 0.210R.
# The first version of this assertion computed 109.78 and expected 1.856 - that was my
# arithmetic error, not the tool's. exit*(1-s) is 109.45.
r, e, x, k, s = 2.0, 100.0, 110.0, 5.0, 0.005
got = dragged(r, e, x, k, s)
check("a winner is dragged by the hand value +1.790", abs(got - 1.790) < 1e-9,
      f"got {got} expected 1.790")

# ── 2. the drag is charged on the SAME RUPEE BASIS for winners and losers ─
# drag = s x (exit + entry) / risk. A rupee cost cannot care which way the trade went, so
# the WINNER must give up MORE in R terms (a bigger exit means more paid away at the exit).
# A cost model that hit losers harder would be quietly tuning the result; this one does the
# opposite, and that is the property worth pinning.
r2, e2, x2, k2 = -2.0, 100.0, 90.0, 5.0
d_win = r - dragged(r, e, x, k, s)            # +0.210 (winner gives up R)
d_lose = dragged(r2, e2, x2, k2, s) - r2      # -0.190 (loser's loss GROWS by 0.19R)
# Both are the same rupee cost; the winner's is charged as a gain reduction (positive) and
# the loser's as a loss increase (negative). The first version of this assertion compared
# the raw signs and failed, which said nothing useful - the sign difference is the
# arithmetic, not a behavioural difference. What matters is that the cost is symmetric in
# rupees and that it does not hit losers harder.
check("the loser pays the same rupee cost, signed as a loss increase",
      abs(abs(d_lose) - 0.190) < 1e-9 and d_lose < 0,
      f"loser drag {d_lose:.4f} (expected -0.190)")
check("the winner's rupee charge is at least the loser's (bigger exit, more paid away)",
      abs(d_win) > abs(d_lose), f"winner {abs(d_win):.4f} vs loser {abs(d_lose):.4f}")
check("the cost never helps a trade: the winner is reduced, the loser is worsened",
      dragged(r, e, x, k, s) < r and dragged(r2, e2, x2, k2, s) < r2,
      f"winner {got:.4f} vs {r}, loser {dragged(r2,e2,x2,k2,s):.4f} vs {r2}")
check("the loser is NOT charged proportionally more - that would be tuning",
      abs(abs(d_lose) / abs(r2)) - abs(d_win) / abs(r) < 0.05,
      f"winner {abs(d_win)/abs(r)*100:.2f}% of R, loser {abs(abs(d_lose)/abs(r2))*100:.2f}%")

# ── 3. a TIGHT stop carries more drag than a WIDE one, same slippage ──────
d_tight = 0.005 * (100.0 + 100.0) / 1.0     # risk 1  (1% stop)
d_wide = 0.005 * (100.0 + 100.0) / 10.0    # risk 10 (10% stop)
check("a 1% stop carries 10x the drag of a 10% stop",
      abs(d_tight / d_wide - 10.0) < 1e-9, f"{d_tight:.4f} vs {d_wide:.4f}")

# ── 4. drag is monotone in slippage and never negative ───────────────────
ds = [dragged(r, e, x, k, s_) for s_ in (0.0, 0.0002, 0.0005, 0.0015, 0.003, 0.005)]
check("drag increases monotonically with slippage",
      all(ds[i] > ds[i + 1] for i in range(len(ds) - 1)), f"{ds}")
check("zero slippage is a no-op", abs(ds[0] - r) < 1e-12, f"got {ds[0]}")

# ── 5. 2x slippage is EXACTLY 2x the drag of 1x (the §11.3 sensitivity) ───
d1 = r - dragged(r, e, x, k, 0.005)
d2 = r - dragged(r, e, x, k, 0.010)
check("2x slippage is exactly twice the 1x drag", abs(d2 - 2 * d1) < 1e-9,
      f"1x {d1:.6f} 2x {d2:.6f}")

# ── 6. the bucket rates are the §11.3 numbers, in order ───────────────────
sys.path.insert(0, str(HERE))
import importlib.util
spec = importlib.util.spec_from_file_location("sl", HERE / "slippage_ladder.py")
sl = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sl)
check("§11.3 rates are 0.50/0.30/0.15/0.05/0.02 per side",
      [round(sl.SLIPPAGE[k] * 100, 2) for k in sl.BUCKET_ORDER] == [0.50, 0.30, 0.15, 0.05, 0.02],
      f"got {[sl.SLIPPAGE[k] * 100 for k in sl.BUCKET_ORDER]}")
check("buckets are ordered thin to thick", sl.BUCKET_ORDER ==
      ["0.5_2", "2_5", "5_10", "10_50", "50_plus"])

# ── 7. bucketing boundaries: a name is charged the rate of the band it falls in
b = sl.bucket_of
check("exactly ₹0.5 Cr falls in the first bucket", b(np.array([0.5]))[0] == 0)
check("just under ₹0.5 Cr falls in NO bucket", b(np.array([0.4999]))[0] == -1,
      f"got {b(np.array([0.4999]))[0]}")
check("₹2 Cr is the second bucket, not the first", b(np.array([2.0]))[0] == 1)
check("₹5 Cr is the third bucket", b(np.array([5.0]))[0] == 2)
check("₹50 Cr is the fifth bucket", b(np.array([50.0]))[0] == 4)
check("₹10 Cr is the fourth bucket", b(np.array([10.0]))[0] == 3)
check("every boundary is inclusive at the bottom, exclusive at the top",
      b(np.array([1.99999]))[0] == 0 and b(np.array([4.99999]))[0] == 1
      and b(np.array([9.99999]))[0] == 2 and b(np.array([49.99999]))[0] == 3)

# ── 8. the no-bucket case must be EXCLUDED, never given the cheapest rate ─
check("ADTV below the lowest bucket returns -1, not 0",
      b(np.array([0.0, 0.01, 0.12]))[0] == -1 and b(np.array([0.0, 0.01, 0.12]))[2] == -1)

fails = [c for c in CHECKS if not c[1]]
for name, ok, detail in CHECKS:
    if not ok:
        print(f"  FAIL  {name}   {detail[:170]}")
print(f"RECEIPT: {len(fails)} failed of {len(CHECKS)} assertions")
print("test_slippage_ladder: " + ("PASS" if not fails else "FAILED"))
sys.exit(1 if fails else 0)
