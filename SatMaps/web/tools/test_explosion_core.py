#!/usr/bin/env python3
"""Hand-made cases for explosion_core (14 Nov 2026). Run: python3 web/tools/test_explosion_core.py
Every expected value is worked out by hand in the comment beside it."""
import sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
import explosion_core as X
import asym_core as A

n_ok = 0
def check(cond, what):
    global n_ok
    assert cond, what
    n_ok += 1
def close(a, b, tol=1e-9): return abs(a - b) <= tol

# 1. UC inference at each band, tick tolerance
#    close 120, high 120.05: tolerance max(0.05, 0.06) = 0.06 -> at high; return 20.0 -> UC20
check(X.infer_uc(120.0, 120.05, 20.0) == 20, "UC20 within tick")
check(X.infer_uc(120.0, 120.10, 20.0) == 0, "0.10 under the high is beyond one tick (0.06): not at high")
check(X.infer_uc(120.0, 120.0, 19.86) == 20, "19.86 is within 0.15 points of 20")
check(X.infer_uc(120.0, 120.0, 19.80) == 0, "19.80 is 0.20 points from 20: not UC")
check(X.infer_uc(110.0, 110.0, 10.10) == 10, "UC10")
check(X.infer_uc(105.0, 105.0, 5.0) == 5, "UC5")
check(X.infer_uc(107.0, 107.0, 7.0) == 0, "7% at the high is no band")
check(X.infer_uc(21.0, 21.05, 5.0) == 5, "low price: tick 0.05 is larger than 0.05% (0.0105); 21.05 - 21 = 0.05 is within it")
check(X.infer_uc(21.0, 21.10, 5.0) == 0, "two ticks under the high")
check(X.infer_uc(5000.0, 5002.4, 10.0) == 10, "high price: 0.05% of 5000 = 2.5 > 0.05; 2.4 under the high is within it")
check(X.infer_uc(120.0, 120.0, np.nan) == 0, "no return (corporate-action day) is never an event")
check(bool(X.is_explosion(np.array([0]), np.array([10.0]))[0]) and not bool(X.is_explosion(np.array([5]), np.array([5.0]))[0]), "BIG10 counts, UC5 does not")
check(bool(X.is_explosion(np.array([10]), np.array([9.9]))[0]), "UC10 at +9.9% (within 0.15 of 10) is an EXPLOSION though under 10%")

# 2. GAP / RUN / MIXED
s, g = X.shape_code(np.array([106.0, 102.0, 103.0, 105.0, 104.99, np.nan]), np.full(6, 100.0))
check(list(s) == [2, 0, 1, 2, 1, -1], f"shapes {list(s)}: 6% GAP, 2% RUN, 3% MIXED (3 is not under 3), 5% GAP, 4.99% MIXED, missing")

# 3. locked day through events() on a tiny raw panel (2 sessions, 2 stocks)
class Raw: pass
R = Raw()
R.C = np.array([[100.0, 50.0], [120.0, 55.0]]); R.Hh = np.array([[101.0, 51.0], [120.0, 55.0]]); R.L = np.array([[99.0, 49.0], [120.0, 50.0]])
R.O = np.array([[100.0, 50.0], [120.0, 51.0]]); R.RET = np.array([[np.nan, np.nan], [0.20, 0.10]])
ev = X.events(R)
check(ev["uc"][1, 0] == 20 and ev["locked"][1, 0] and ev["shape"][1, 0] == 2, "stock 0: opened, closed, high = low = 120, +20%: UC20, locked, GAP")
check(ev["uc"][1, 1] == 10 and not ev["locked"][1, 1] and ev["shape"][1, 1] == 0 and ev["expl"][1, 1], "stock 1: open 51 (+2%), ran to close at high 55 (+10%): UC10 RUN")

# 4. buy-stop fill at the trigger vs at the open; locked; gap-skip
trig = 101.0 * X.TRIG_X                                      # 101.101
f_, e_, k_ = X.fill(100.0, 103.0, 99.0, 102.0, trig); check(bool(f_) and close(float(e_), trig) and not bool(k_), "opens under, trades through: filled at the trigger")
f_, e_, k_ = X.fill(102.0, 103.0, 101.5, 102.5, trig); check(bool(f_) and close(float(e_), 102.0), "opens above the trigger: filled at the open 102")
f_, e_, k_ = X.fill(100.0, 101.05, 99.0, 100.0, trig); check(not bool(f_), "high 101.05 under the trigger 101.101: no fill")
f_, e_, k_ = X.fill(110.0, 110.0, 110.0, 110.0, trig); check(not bool(f_), "locked all session at 110: cannot be bought")
f_, e_, k_ = X.fill(106.0, 108.0, 105.0, 107.0, trig); check(bool(f_) and bool(k_), "open 106 > trigger x 1.04 = 105.145: the gap-skip variant skips")
f_, e_, k_ = X.fill(105.0, 108.0, 104.0, 107.0, trig); check(bool(f_) and not bool(k_), "open 105 < 105.145: taken in both variants")

# 5. order: stop floor and ceiling measured from the trigger
t_, s_, ok = X.order(np.array([101.0]), np.array([100.0]), np.array([4.0]))
check(bool(ok[0]) and close(float(s_[0]), trig * 0.98), "low 100 is 0.98% under the trigger, under 0.5 x 4% = 2%: stop widened to trigger x 0.98")
t_, s_, ok = X.order(np.array([101.0]), np.array([90.0]), np.array([4.0]))
check(not bool(ok[0]), "low 90 is 10.98% under the trigger, over 2.5 x 4% = 10%: no order")
t_, s_, ok = X.order(np.array([101.0]), np.array([96.0]), np.array([4.0]))
check(bool(ok[0]) and close(float(s_[0]), 96.0), "low 96 is 4.95% under: inside the bounds, stop = 96")

# 6. both entry-day bounds. One stock; sessions 0-1 history, entry session d = 2; entry 101, stop 96 (r = 5, +3R = 116).
class FP_:
    def __init__(self, bars):
        a = np.array(bars, float).reshape(len(bars), 1, 4); self.AO, self.AH, self.AL, self.AC = (a[:, :, i].copy() for i in range(4)); self.T, self.N = a.shape[0], 1; self._E10 = None
H = [(100, 101, 99, 100)] * 2
def both(bars, entry=101.0, stop=96.0, horizon=40):
    P = FP_(H + bars); Po = X.OptPanel(P); out = X.capture(P, Po, 2, np.array([0]), np.array([entry]), np.array([stop]), horizon=horizon)
    return P, Po, out
cost = A.cost_r(101.0, 5.0)
#  6a. entry bar (100, 104, 95, 103): low 95 <= stop 96, close 103 >= entry 101. Next bar (103, 117, 102, 116): high reaches +3R = 116.
#      pessimistic: stopped on the entry day, -1R (FIX3 gross -1). optimistic: low ignored; next bar sells all at +3R: FIX3 gross +3.
P, Po, out = both([(100, 104, 95, 103), (103, 117, 102, 116)], horizon=2)
check(close(out["pess"]["gross"]["FIX3"][0], -1.0) and close(out["opt"]["gross"]["FIX3"][0], 3.0), f"6a FIX3 pess {out['pess']['gross']['FIX3']} opt {out['opt']['gross']['FIX3']}")
check(close(out["pess"]["net"]["FIX3"][0], -1.0 - cost), "net = gross - 0.004 x 101 / 5")
check(bool(out["opt"]["hit3"][0]) and not bool(out["pess"]["hit3"][0]), "first passage +3R: optimistic yes, pessimistic no")
check(close(A.realized(P, 0, 2, 101.0, 96.0, "FIX3", horizon=2), -1.0), "pessimistic equals asym_core.realized on the unpatched panel")
check(Po.AL[2, 0] == 95 and Po.AO[2, 0] == 100, "the optimistic patch is undone after use")
#  6b. low under the stop and close under the entry (100 < 101): stopped in both bounds.
P, Po, out = both([(100, 104, 95, 100), (103, 117, 102, 116)], horizon=2)
check(close(out["pess"]["gross"]["FIX3"][0], -1.0) and close(out["opt"]["gross"]["FIX3"][0], -1.0), "6b both stopped")
#  6c. opens UNDER the stop at 95, rallies through the trigger to close 103: pessimistic exits at the open, (95 - 101) / 5 = -1.2R;
#      optimistic ignores the open and the low; next bar reaches +3R.
P, Po, out = both([(95, 104, 94, 103), (103, 117, 102, 116)], horizon=2)
check(close(out["pess"]["gross"]["FIX3"][0], -1.2) and close(out["opt"]["gross"]["FIX3"][0], 3.0), f"6c pess {out['pess']['gross']['FIX3']} opt {out['opt']['gross']['FIX3']}")
#  6d. low stays above the stop: the bounds agree. Entry bar (101, 118, 100, 117): +3R = 116 reached on the entry day itself -> FIX3 +3 both.
P, Po, out = both([(101, 118, 100, 117), (117, 117, 110, 112)], horizon=2)
check(close(out["pess"]["gross"]["FIX3"][0], 3.0) and close(out["opt"]["gross"]["FIX3"][0], 3.0), "6d both +3R on the entry day")
#  6e. HALF3_TRAIL and TIME10 agree with asym_core.realized for the pessimistic bound on a longer path.
bars = [(101, 105, 99, 104), (104, 112, 103, 111), (111, 118, 110, 117), (117, 119, 112, 113), (113, 114, 105, 106), (106, 107, 100, 101)]
P, Po, out = both(bars, horizon=6)
for ex in ("HALF3_TRAIL", "TIME10", "FIX3"):
    check(close(out["pess"]["gross"][ex][0], A.realized(P, 0, 2, 101.0, 96.0, ex, horizon=6)), f"6e {ex} equals realized")

# 7. stacks on hand-made feature rows (row 0 is a member, row 1 is not)
def F(**kw):
    base = dict(below20=[0.5, 0.5], coil3=[0.9, 0.9], vol3_x=[0.7, 0.7], rs63=[80, 80], n10_60=[0, 0], above20=[0, 0], theme_expl_other=[0, 0], ret_today=[1, 1],
                accum10=[0, 0], ticket_x=[1, 1], vol_x=[1, 1], cir=[0.5, 0.5], locked_today=[0, 0], pocket=[0, 0], ret20=[5, 5], nr7=[0, 0], n10_250=[0, 0])
    base.update(kw); return {k: np.array(v, float) for k, v in base.items()}
st = X.stacks(F(vol3_x=[0.7, 0.9]))
check(st["S1"][0] and not st["S1"][1], "S1: last-3 volume 0.7 in, 0.9 out")
st = X.stacks(F(below20=[1.0, -0.1]))
check(st["S1"][0] and not st["S1"][1], "S1: exactly 1 normal day under is in; above the high is not 'under'")
st = X.stacks(F(n10_60=[2, 1], coil3=[1.2, 1.2], above20=[1, 1]))
check(st["S2"][0] and not st["S2"][1], "S2: two 10% days in 60 sessions in, one out")
st = X.stacks(F(theme_expl_other=[1, 1], ret_today=[2.9, 3.0], rs63=[55, 55]))
check(st["S3"][0] and not st["S3"][1], "S3: own move 2.9% in, 3.0% out")
st = X.stacks(F(accum10=[3, 3], ticket_x=[1.25, 1.24], below20=[2, 2]))
check(st["S4"][0] and not st["S4"][1], "S4: ticket 1.25 in, 1.24 out")
st = X.stacks(F(ret_today=[8, 8], vol_x=[3, 3], cir=[0.9, 1.0], locked_today=[0, 1]))
check(st["S5"][0] and not st["S5"][1], "S5: locked all session is out")
st = X.stacks(F(pocket=[1, 1], below20=[2.5, 2.5], ret20=[10, 16]))
check(st["S6"][0] and not st["S6"][1], "S6: 20-session move 16% is out")
st = X.stacks(F(nr7=[1, 1], vol_x=[0.4, 0.4], below20=[-0.4, 0.6]))
check(st["S7"][0] and not st["S7"][1], "S7: 0.4 above the high is within 0.5 of it; 0.6 under is not")
st = X.stacks(F(n10_250=[3, 3], below20=[0.3, 0.3], vol_x=[0.9, 1.1]))
check(st["S8"][0] and not st["S8"][1], "S8: volume 1.1x the median is out")

# 8. bins
check(list(X.bin_index("below20", np.array([-1, 0, 0.3, 0.5, 0.51, 3, 3.1, np.nan]))) == [0, 0, 1, 1, 2, 4, 5, 6], "below20 right-closed: 0 is 'above it', 0.5 is '0-0.5', NaN is n/a")
check(list(X.bin_index("n10_250", np.array([0, 1, 2, 3, 5, 6]))) == [0, 1, 2, 3, 3, 4], "n10_250 counts")
check(list(X.bin_index("since10", np.array([1, 5, 6, 250, 9999]))) == [0, 0, 1, 3, 4], "since10")

# 9. learned weights: shrinkage toward zero
bb = {"adr": np.array([0] * 10 + [1] * 990)}; y = np.array([1] * 10 + [0] * 990, bool)
w, b0 = X.fit_weights(bb, y, signs=["adr"], prior=200)
check(close(b0, 0.01) and close(w["adr"][0], np.log(((10 + 2) / 210) / 0.01)) and w["adr"][1] < 0, "bin 0: (10 + 200 x 0.01) / (10 + 200) over 0.01")
print(f"test_explosion_core: {n_ok} checks passed")
