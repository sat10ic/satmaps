#!/usr/bin/env python3
"""Sizing and slot logic of asym_portfolio.run_portfolio on a tiny fake panel (round 2, 13 Nov 2026).
Run: python3 tools/research/test_asym_portfolio.py. Expected values are worked out in the comments. Flat bars (100, 101, 99, 100) never
reach a stop at 90 or a target, so positions stay open unless a test says otherwise."""
import sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
import asym_portfolio as AP

class FP:
    def __init__(self, T, N, price=100.0):
        self.T, self.N = T, N
        self.AO = np.full((T, N), price); self.AH = np.full((T, N), price * 1.01); self.AL = np.full((T, N), price * 0.99); self.AC = np.full((T, N), price)

def c(j, entry=100.0, stop=90.0, status="ok", f=1.0): return (j, entry, stop, f, status)
ok = 0
def check(cond, what):
    global ok
    assert cond, what
    ok += 1

# 1. whole-share rounding: equity 1,50,000, risk 1% = 1,500; entry 100, stop 93 -> risk 7 a share -> 1500/7 = 214.28 -> 214 shares
#    (25% cap 375, heat 18000/7 = 2571, cash 1495: none binds)
P = FP(5, 1); r = AP.run_portfolio(P, {0: [c(0, 100.0, 93.0)]}, 1, 4, 0.01)
check(r["trades"][0]["shares"] == 214 and r["counts"]["cap25_binds"] == 0, "1 whole shares")

# 2. the 25% cap: entry 1000, stop 999 -> risk 1 a share -> 1,500 shares wanted; 25% of 1,50,000 = 37,500 -> 37 shares; cap binds once
P = FP(5, 1, 1000.0); r = AP.run_portfolio(P, {0: [c(0, 1000.0, 999.0)]}, 1, 4, 0.01)
check(r["trades"][0]["shares"] == 37 and r["counts"]["cap25_binds"] == 1, "2 25% cap")

# 3. a share dearer than 25% of equity is skipped: 40,000 > 37,500
P = FP(5, 1, 40000.0); r = AP.run_portfolio(P, {0: [c(0, 40000.0, 39000.0)]}, 1, 4, 0.01)
check(r["counts"]["skip_too_expensive"] == 1 and r["counts"]["entries"] == 0, "3 too expensive")

# 4. heat cap (set to 1.5% here): first trade risks 1% (150 shares x 10 = 1,500); open risk 1,500; room = 2,250 - 1,500 = 750
#    -> second trade 750/10 = 75 shares, heat binds once. (Equity at the open of session 1 is still 1,50,000: nothing is marked yet.)
P = FP(5, 2); r = AP.run_portfolio(P, {0: [c(0), c(1)]}, 1, 4, 0.01, heat=0.015)
sh = sorted(x["shares"] for x in r["trades"])
check(sh == [75, 150] and r["counts"]["heat_binds"] == 1, "4 heat cap")

# 5. at most 2 new entries a day: five candidates, two entered
P = FP(5, 5); r = AP.run_portfolio(P, {0: [c(j) for j in range(5)]}, 1, 4, 0.01)
check(r["counts"]["entries"] == 2 and sorted(x["sym_j"] for x in r["trades"]) == [0, 1], "5 two a day")

# 6. no second position in a name held: day 0 takes 0, 1; day 1 list is 0, 1, 2, 3 -> 0 and 1 skipped as held, 2 and 3 taken
P = FP(6, 4); r = AP.run_portfolio(P, {0: [c(0), c(1)], 1: [c(0), c(1), c(2), c(3)]}, 1, 5, 0.01)
check(r["counts"]["skip_held"] == 2 and sorted(x["sym_j"] for x in r["trades"]) == [0, 1, 2, 3], "6 no duplicates")

# 7. at most 8 open: 2 a day for 5 days from 10 names -> 8 entries, the fifth day none
P = FP(8, 10); r = AP.run_portfolio(P, {t: [c(j) for j in range(10)] for t in range(5)}, 1, 7, 0.01)
check(r["counts"]["entries"] == 8, "7 eight slots")

# 8. skipped statuses do not use a slot: locked and too wide are skipped, the walk continues to the third name
P = FP(5, 3); r = AP.run_portfolio(P, {0: [c(0, status="locked"), c(1, status="too_wide"), c(2)]}, 1, 4, 0.01)
check(r["counts"]["skip_locked"] == 1 and r["counts"]["skip_too_wide"] == 1 and [x["sym_j"] for x in r["trades"]] == [2], "8 skips")

# 9. rupee accounting with a half sale: entry 100 (session 1 open), stop 90, 150 shares (1,500 / 10).
#    session 2 high 131 >= 130: 75 shares sold at 130; close 130 >= 120 starts the trail; session 3: stop = lowest low of
#    sessions 0..2 = 99; session 3 opens 125, low 95 -> the other 75 out at 99.
#    spent 150 x 100 x 1.002 = 15,030; got 75 x 130 x 0.998 + 75 x 99 x 0.998 = 9,730.50 + 7,410.15 -> pnl 2,110.65; R net = 2110.65 / 1500 = 1.4071
P = FP(6, 1); P.AH[2, 0], P.AC[2, 0] = 131.0, 130.0; P.AO[3, 0], P.AH[3, 0], P.AL[3, 0], P.AC[3, 0] = 125.0, 126.0, 95.0, 96.0
r = AP.run_portfolio(P, {0: [c(0)]}, 1, 5, 0.01); tr = r["trades"][0]
check(tr["shares"] == 150 and abs(tr["pnl"] - 2110.65) < 0.01 and abs(tr["r_net"] - 1.4071) < 1e-4 and not tr["open"] and abs(r["curve"][-1] - (150000 + 2110.65)) < 0.01, "9 half sale rupees")

# 10. half sale and stop on the same bar (gap over +3R at the open, then the low takes the trailed... initial stop):
#     session 2 opens 135 (>= 130: 75 sold at 135), low 85 <= 90 -> the other 75 out at 90 on the same bar.
#     got 75 x 135 x 0.998 + 75 x 90 x 0.998 = 10,104.75 + 6,736.50 = 16,841.25; pnl = 1,811.25
P = FP(6, 1); P.AO[2, 0], P.AH[2, 0], P.AL[2, 0], P.AC[2, 0] = 135.0, 136.0, 85.0, 88.0
r = AP.run_portfolio(P, {0: [c(0)]}, 1, 5, 0.01); tr = r["trades"][0]
check(abs(tr["pnl"] - 1811.25) < 0.01, "10 half and stop in one bar")
print(f"test_asym_portfolio: {ok} checks passed")
