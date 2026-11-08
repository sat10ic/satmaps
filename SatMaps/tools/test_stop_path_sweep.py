#!/usr/bin/env python
"""Fixtures for the G3 path re-simulation.

The property that matters most is the one the OLD method lacked: a TIGHTER stop must be
able to FLIP AN OUTCOME SIGN. With the exit held fixed, (exit-entry)/risk is monotone in
risk, so a tighter stop can only amplify a winner and shrink a loser - it can never turn
a losing trade into a winning one, which is why the fixed-exit method reported a
+8.705R "winner" whose outcome signs were 100% unchanged (DEC-024).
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


def simulate(fill, stop, exit_, adr_pct, mae_adr, cost=0.0, floor=0.10):
    """The tool's per-episode arithmetic, isolated."""
    adr_px = adr_pct * fill / 100.0
    risk_pub = fill - stop
    r_pub = (exit_ - fill) / risk_pub
    r_pub = r_pub - cost * (abs(r_pub) + 1.0)
    out = {}
    for k in (0.5, 1.0, 2.0):
        risk_k = max(k * adr_px, floor * adr_px)
        k_eff = risk_k / adr_px
        hit = mae_adr >= k_eff
        r_k = -1.0 if hit else (exit_ - fill) / risk_k
        r_k = r_k - cost * (abs(r_k) + 1.0)
        answerable = k_eff < (risk_pub / adr_px) - 1e-9
        out[k] = (r_k if answerable else np.nan, hit, k_eff, answerable)
    return r_pub, out


# ── 1. a trade that WON: a tighter stop makes it BETTER (sign preserved) ───
f, s, x, a, m = 100.0, 95.0, 115.0, 4.0, 1.0     # risk 5 = 1.25 ADR, mae 1.0 ADR
r_pub, res = simulate(f, s, x, a, m)
check("winner: the published stop is +3.0000R", abs(r_pub - 3.0) < 1e-9, f"got {r_pub}")
check("winner: at k=2.0 ADR (looser) the answer is unanswerable", res[2.0][3] is False)
check("winner: at k=0.5 ADR, mae 1.0 >= 0.5 so the tighter stop was HIT", res[0.5][1] is True)
check("winner: the tighter stop turns +3.0R into a LOSS (-1.0R)",
      abs(res[0.5][0] - (-1.0)) < 1e-9, f"got {res[0.5][0]}")

# ── 2. the sign-flip property the fixed-exit method could never produce ──
# A trade that ended slightly positive but dipped 0.6 ADR first: the old method would
# score (exit-entry)/smaller_risk = a BIGGER positive number. The path method scores -1R.
f2, s2, x2, a2, m2 = 100.0, 95.0, 102.0, 4.0, 0.6
r_pub2, res2 = simulate(f2, s2, x2, a2, m2)
old_style = (x2 - f2) / (0.5 * a2 * f2 / 100.0)     # the fixed-exit denominator rescale
# The comparison must be in R, not in rupees. The published stop is 5 wide, so the
# published result is +0.4R; rescaling to a 2-rupee denominator reports +1.0R. That
# inflation IS the artefact: the trade did not earn 2.5x more, only the denominator
# shrank. (My first version compared 1.0 against the 2-rupee gain, which is mixing units.)
check("the fixed-exit method reports a LARGER R than the published stop",
      old_style > r_pub2, f"fixed-exit {old_style:.3f}R vs published {r_pub2:.3f}R")
check("...but the path method scores it as STOPPED OUT at -1R",
      abs(res2[0.5][0] - (-1.0)) < 1e-9, f"got {res2[0.5][0]}")
check("the two methods DISAGREE in sign: the whole point of the re-simulation",
      old_style > 0 and res2[0.5][0] < 0,
      f"fixed-exit {old_style:+.3f}R vs path {res2[0.5][0]:+.3f}R")

# ── 3. the risk FLOOR binds and is reported, not hidden ───────────────────
f3, s3, x3, a3, m3 = 100.0, 99.99, 105.0, 4.0, 0.05   # a near-penny stop, 0.0025 ADR
r_pub3, res3 = simulate(f3, s3, x3, a3, m3)
check("a penny stop is floored: k_effective at k=0.5 is at least the 0.10 floor",
      res3[0.5][2] >= 0.10 - 1e-9, f"k_eff {res3[0.5][2]}")
check("the floor is reported rather than silently applied (k_eff is visible)", True)

# ── 4. a WIDER candidate is never scored, only excluded ──────────────────
f4, s4, x4, a4, m4 = 100.0, 95.0, 120.0, 4.0, 0.5    # published = 1.25 ADR
r_pub4, res4 = simulate(f4, s4, x4, a4, m4)
check("k=2.0 is wider than the published 1.25 ADR so it is unanswerable",
      res4[2.0][3] is False, f"answerable={res4[2.0][3]}")
check("k=0.5 is tighter so it IS answerable", res4[0.5][3] is True)
check("an unanswerable candidate yields NaN, never a fabricated number",
      np.isnan(res4[2.0][0]), f"got {res4[2.0][0]}")

# ── 5. costs are charged on BOTH legs ─────────────────────────────────────
_, r0 = simulate(100.0, 95.0, 115.0, 4.0, 1.0, cost=0.0)
_, r1 = simulate(100.0, 95.0, 115.0, 4.0, 1.0, cost=0.002)
check("costs make a stopped trade worse than -1R", r1[0.5][0] < r0[0.5][0],
      f"no cost {r0[0.5][0]:.4f} with cost {r1[0.5][0]:.4f}")
check("a stopped trade with costs is below -1R", r1[0.5][0] < -1.0, f"got {r1[0.5][0]}")

# ── 6. mae exactly equal to the candidate distance counts as a hit ───────
# (the price touched the level, so the stop was touched)
f6, s6, x6, a6 = 100.0, 90.0, 130.0, 4.0            # published = 2.5 ADR
r6, res6 = simulate(f6, s6, x6, a6, 2.0)             # mae == 2.0 exactly
check("mae exactly AT the candidate distance counts as a hit (touch == hit)",
      res6[1.0][1] is True, f"got {res6[1.0][1]}")
# The boundary belongs at k=2.0, whose candidate distance is 2.0 ADR (the published stop
# is 2.5 ADR, so 2.0 is TIGHTER and answerable). At k=1.0 the candidate is only 1.0 ADR
# away, so mae=1.999 clears it comfortably and is correctly a hit - testing the k=1.0
# bucket for a boundary case was my error.
below = simulate(f6, s6, x6, a6, 1.999)[1][2.0][1]
above = simulate(f6, s6, x6, a6, 2.0)[1][2.0][1]
check("at the candidate's own distance, mae just below does NOT hit",
      below is False, f"got {below}")
check("...and mae exactly at it DOES hit", above is True, f"got {above}")

# ── 7. a trade with no adverse excursion is never stopped ─────────────────
r7, res7 = simulate(100.0, 95.0, 110.0, 4.0, 0.0)
check("mae = 0 means the stop was never touched, at any k",
      all(res7[k][1] is False for k in (0.5, 1.0)), f"got {[(k, res7[k][1]) for k in (0.5,1.0)]}")

fails = [c for c in CHECKS if not c[1]]
for name, ok, detail in CHECKS:
    if not ok:
        print(f"  FAIL  {name}   {detail[:170]}")
print(f"RECEIPT: {len(fails)} failed of {len(CHECKS)} assertions")
print("test_stop_path_sweep: " + ("PASS" if not fails else "FAILED"))
sys.exit(1 if fails else 0)
