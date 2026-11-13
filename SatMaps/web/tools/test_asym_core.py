#!/usr/bin/env python3
"""Hand-made bar sequences for asym_core (13 Nov 2026). Run: python3 web/tools/test_asym_core.py
Unless stated: two history bars (100, 101, 99, 100), entry session e = 2 at the open 100, stop 90, so r = 10 and +kR = 100 + 10k.
Every expected value is worked out by hand in the comment beside it."""
import sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
import asym_core as A

class FakePanel:
    def __init__(self, bars):
        a = np.array(bars, float).reshape(len(bars), 1, 4)          # one stock
        self.AO, self.AH, self.AL, self.AC = (a[:, :, i].copy() for i in range(4)); self.T, self.N = a.shape[0], 1

HIST = [(100, 101, 99, 100)] * 2
NAN = (np.nan,) * 4
def P_(*bars, hist=HIST): return FakePanel(list(hist) + list(bars))
def close(a, b, tol=1e-9): return abs(a - b) <= tol
def R(P, rule, horizon=40, entry=100.0, stop=90.0, fill="open", e=2): return A.realized(P, 0, e, entry, stop, rule, horizon=horizon, fill=fill)
def FP(P, horizon=40, entry=100.0, stop=90.0, fill="open", e=2): return A.first_passage(P, 0, e, entry, stop, horizon=horizon, fill=fill)
n_ok = 0
def check(cond, what):
    global n_ok
    assert cond, what
    n_ok += 1

# 1. target then stop
#    e: (100,105,98,104); u=e+1: high 131 reaches +2R (120) and +3R (130), close 130; u=e+2: low 85 hits the stop.
#    FP: +2R, +3R at session 1, +5R never; stopped at session 2, -1R; MFE = (131-100)/10 = 3.1.
#    FIX3 = +3.0 (high 131 >= 130 on e+1). FIX5 = -1 (stop on e+2). TIME10 = -1. EMA10 = -1 (stopped before session 4).
#    TRAIL_LOW5: close 130 >= 120 on e+1 -> from e+2 the stop = lowest low of the 5 sessions before e+2 = min(99,99,98,103) = 98;
#      e+2 opens 128 (> 98), low 85 <= 98 -> out at 98 = -0.2R.
#    HALF3_TRAIL: half at +3R on e+1 (got 3), trail on from the same close; rest out at 98 (-0.2) -> 0.5*3 + 0.5*(-0.2) = 1.4.
P = P_((100, 105, 98, 104), (104, 131, 103, 130), (128, 129, 85, 86), (86, 160, 85, 150))
f = FP(P)
check(f["hit"][2] and f["hit"][3] and not f["hit"][5] and f["t_hit"][3] == 1, "1 hits")
check(f["stopped"] and f["exit_r"] == -1 and f["t_exit"] == 2 and close(f["mfe"], 3.1) and not f["ambiguous"], "1 stop")
check(close(R(P, "FIX3"), 3.0) and R(P, "FIX5") == -1 and R(P, "TIME10") == -1 and R(P, "TRAIL_EMA10") == -1, "1 fixed exits")
check(close(R(P, "TRAIL_LOW5"), -0.2) and close(R(P, "HALF3_TRAIL"), 1.4), "1 trail exits")

# 2. stop then target: e+1 low 89 hits the stop; the 160 high on e+2 never counts. The stop bar's high (103) is NOT counted
#    (stop assumed first), its open is: MFE = max(e high 102, e+1 open 101) -> (102-100)/10 = 0.2.
P = P_((100, 102, 95, 101), (101, 103, 89, 92), (92, 160, 91, 150))
f = FP(P)
check(f["stopped"] and f["t_exit"] == 1 and not any(f["hit"].values()) and close(f["mfe"], 0.2) and not f["ambiguous"], "2 stop first")
check(all(R(P, x) == -1 for x in A.EXITS), "2 all exits -1")

# 3. stop and +2R in one bar: e+1 (100,125,88,110): the stop is assumed first; flagged ambiguous; +2R NOT counted.
P = P_((100, 101, 97, 100), (100, 125, 88, 110))
f = FP(P)
check(f["stopped"] and f["exit_r"] == -1 and f["ambiguous"] and not f["hit"][2], "3 ambiguous bar -> stop")
check(R(P, "FIX3") == -1 and R(P, "HALF3_TRAIL") == -1, "3 exits take the stop")

# 4. gap under the stop: e+1 opens 80 -> exit at the open, (80-100)/10 = -2.0 for every exit rule.
P = P_((100, 103, 96, 99), (80, 85, 78, 84))
f = FP(P)
check(f["stopped"] and close(f["exit_r"], -2.0) and f["t_exit"] == 1, "4 gap FP")
check(all(close(R(P, x), -2.0) for x in A.EXITS), "4 gap exits")

# 5. gap over a target at the open (horizon 4: bars e..e+3).
#    e+1 opens 135: +2R and +3R reached at the open (session 1). FIX3 sells at the OPEN: (135-100)/10 = 3.5 (a resting limit above
#    the market fills at the open). e+2 high 152 >= 150: FIX5 = 5.0 at the level. e+3 (150,151,149,150) is the horizon bar.
#    HALF3_TRAIL: half at the open 135 (got 3.5); close 138 >= 120 -> trail on; e+2 stop = min(lows e-2..e+1) = 99, e+3 stop =
#    min(99,99,133,137)... = 99 (window e-1..e+2 = 99,99,133,137); never touched; mark at 150 = 5.0 -> 0.5*3.5 + 0.5*5.0 = 4.25.
#    TRAIL_LOW5 marks at 150 = 5.0. FP: +5R reached on e+2 (high 152), +8R (180) never; mark 5.0.
P = P_((100, 104, 99, 103), (135, 140, 133, 138), (138, 152, 137, 150), (150, 151, 149, 150))
f = FP(P, horizon=4)
check(f["hit"][3] and f["t_hit"][3] == 1 and f["t_hit"][5] == 2 and not f["hit"][8] and close(f["mark_r"], 5.0), "5 FP")
check(close(R(P, "FIX3", 4), 3.5) and close(R(P, "FIX5", 4), 5.0) and close(R(P, "HALF3_TRAIL", 4), 4.25) and close(R(P, "TRAIL_LOW5", 4), 5.0), "5 gap-over exits")

# 6. close entry is not stopped by its own bar: entry at e's close 100, e low 85 is below the stop but the bar does not count.
#    horizon 3 -> bars e+1, e+2. e+2 high 121 reaches +2R at session 2; mark at e+2 close 120 = 2.0.
P = P_((105, 106, 85, 100), (100, 112, 95, 111), (111, 121, 110, 120))
f = FP(P, horizon=3, fill="close")
check(f["fillable"] and not f["stopped"] and f["t_hit"][2] == 2 and close(f["mark_r"], 2.0), "6 close entry")
check(close(R(P, "TIME10", fill="close"), 2.0), "6 close entry TIME10 marks at the last print (store ends)")

# 7. locked entry bar (high == low): not fillable.
P = P_((100, 100, 100, 100), (100, 120, 99, 119))
check(FP(P)["fillable"] is False and FP(P)["reason"] == "locked" and R(P, "FIX3") is None, "7 locked")

# 8. NaN bars are skipped; a missing horizon bar marks at the last print (stale).
#    e (100,104,98,102); e+1 missing; e+2 (102,121,101,119): +2R at session 2; horizon 4 -> e+3 missing -> mark 119 = 1.9, stale.
P = P_((100, 104, 98, 102), NAN, (102, 121, 101, 119), NAN)
f = FP(P, horizon=4)
check(f["t_hit"][2] == 2 and close(f["mark_r"], 1.9) and f["stale"] and not f["stopped"], "8 NaN skipped, stale mark")
check(close(R(P, "TRAIL_LOW5", 4), 1.9), "8 exit mark")

# 9. horizon mark: no target, no stop in 3 bars; mark at the e+2 close 115 = 1.5. MFE = (116-100)/10 = 1.6.
P = P_((100, 104, 97, 103), (103, 110, 101, 108), (108, 116, 107, 115), (115, 200, 114, 190))
f = FP(P, horizon=3)
check(not f["stopped"] and close(f["mark_r"], 1.5) and close(f["mfe"], 1.6) and not f["stale"], "9 horizon mark")

# 10. TRAIL_LOW5 ratchet (horizon 8). Closes 104, 121 (>= 120: trail on), then the stop rises with the 5-session low.
#    bars e..e+5 lows: 98, 104, 112, 118, 119, 125 ; e+6 low 117.
#    stop on e+2 = min(lows e-3..e+1) -> window e-3 is before the store start, so min(99, 99, 98, 104) = 98
#    e+3: min(99,98,104,112)... window = sessions e-2..e+2 = 99, 98... let me list sessions 0..: 0:99 1:99 2(e):98 3:104 4:112 5:118 6:119 7:125
#      u=4 (e+2): AL[0:4] = 99,99,98,104 -> 98 ; u=5: AL[0:5] -> 98 ; u=6: AL[1:6] = 99,98,104,112,118 -> 98 ; u=7: AL[2:7] -> 98 ;
#      u=8: AL[3:8] = 104,112,118,119,125 -> 104 ; e+6 = u 8 opens 126, low 103 <= 104 -> out at 104 = +0.4R.
#    HALF3_TRAIL: +3R (130) reached on u 7 (high 131) -> got 3; rest out at 104 (0.4): 0.5*3 + 0.5*0.4 = 1.7.
P = P_((100, 105, 98, 104), (104, 122, 104, 121), (121, 125, 112, 124), (124, 127, 118, 126), (126, 128, 119, 127), (127, 131, 125, 129), (126, 127, 103, 105), (105, 106, 104, 105))
check(close(R(P, "TRAIL_LOW5", 8), 0.4) and close(R(P, "HALF3_TRAIL", 8), 1.7), "10 trail ratchet")

# 11. TRAIL_EMA10. History: five closes of 100 (EMA = 100). e = 5 at the open 100. Closes: e 101, e+1 100, e+2 104, e+3 99.
#    EMA: e 100.181818, e+1 100.148760 (close 100 is under it, but session 2 is before the 4th session: ignored),
#    e+2 100.848986, e+3 100.512807 -> close 99 < 100.512807 on the 4th session -> out at 99 = -0.1R.
P = P_((100, 102, 99, 101), (101, 101.5, 99.5, 100), (100, 104.5, 99.8, 104), (104, 104.2, 98.5, 99), (99, 99, 98, 98), hist=[(100, 101, 99, 100)] * 5)
E = A.ema10(P)[:, 0]
check(close(E[6], 100.148760, 1e-5) and close(E[8], 100.512807, 1e-5), "11 EMA values")
check(close(R(P, "TRAIL_EMA10", e=5), -0.1), "11 EMA exit on the 4th session")

# 12. TIME10: no stop, no +3R; the close of the 10th session (e+9) is 108 -> 0.8. FIX3 (40-bar horizon) marks at the last close 110 = 1.0.
bars = [(100, 101, 99.5, 100.5)] + [(100 + i, 101 + i, 99 + i, 100 + i) for i in range(1, 9)] + [(108, 109, 107, 108), (108, 111, 107, 110)]
P = P_(*bars)
check(close(R(P, "TIME10"), 0.8) and close(R(P, "FIX3"), 1.0), "12 TIME10")

# 13. floor and ceiling on structure stops: normal day 4%.
st, wid, tw, under = A.apply_bounds(np.array([100.0, 100, 100, 100]), np.array([99.0, 95, 89, 101]), np.array([4.0, 4, 4, 4]))
#    risk 1% < 2% floor -> widened to 98; 5% inside; 11% > 10% ceiling -> too wide; stop 101 above the entry -> widened to 98, flagged.
check(close(st[0], 98) and wid[0] and close(st[1], 95) and not wid[1] and tw[2] and close(st[3], 98) and wid[3] and under[3], "13 bounds")

# 14. vectorised simulate == reference, trade by trade, on random panels with gaps, NaN holes and close entries.
rng = np.random.default_rng(5); T, N = 70, 400
lc = np.log(100) + np.cumsum(rng.normal(0, 0.025, (T, N)), axis=0); C = np.exp(lc)
O = np.vstack([C[:1], C[:-1]]) * np.exp(rng.normal(0, 0.012, (T, N)))
Hh = np.maximum(O, C) * np.exp(np.abs(rng.normal(0, 0.012, (T, N)))); Ll = np.minimum(O, C) * np.exp(-np.abs(rng.normal(0, 0.012, (T, N))))
hole = rng.random((T, N)) < 0.03; hole[[10, 40]] = False
for X in (O, Hh, Ll, C): X[hole] = np.nan
RP = FakePanel([(0, 0, 0, 0)] * T); RP.AO, RP.AH, RP.AL, RP.AC, RP.N = O, Hh, Ll, C, N
for fill, e, H in (("open", 10, 40), ("close", 10, 40), ("open", 40, 40), ("open", 10, 7)):
    js = np.arange(N); entry = (O if fill == "open" else C)[e]; stop = entry * (1 - rng.uniform(0.01, 0.08, N))
    v = A.simulate(RP, js, e, entry, stop, fill=fill, horizon=H)
    for j in range(N):
        f = A.first_passage(RP, j, e, entry[j], stop[j], horizon=H, fill=fill)
        assert f["stopped"] == v["stopped"][j] and f["ambiguous"] == v["ambiguous"][j] and close(f["mfe"], v["mfe"][j], 1e-9), (fill, e, j)
        for i, k in enumerate(A.KS): assert f["hit"][k] == v["hit"][i, j] and (f["t_hit"][k] if f["t_hit"][k] is not None else -1) == v["t_hit"][i, j]
        if f["stopped"]: assert close(f["exit_r"], v["exit_r"][j], 1e-9) and f["t_exit"] == v["t_exit"][j]
        else: assert close(f["mark_r"], v["mark_r"][j], 1e-9) and f["stale"] == v["stale"][j]
        for ex in A.EXITS: assert close(A.realized(RP, j, e, entry[j], stop[j], ex, horizon=H, fill=fill), v["gross"][ex][j], 1e-9), (fill, e, j, ex)
check(True, "14 vectorised == reference on 1,600 random trades x 6 exits")

# 16. HalfTrail stepped one bar at a time == realized(HALF3_TRAIL), same random trades (open and close entries, short horizon)
for fill, e, H in (("open", 10, 40), ("close", 10, 40), ("open", 40, 40), ("open", 10, 7)):
    entry = (O if fill == "open" else C)[e]; stop = entry * (1 - np.random.default_rng(9).uniform(0.01, 0.08, N))
    for j in range(N):
        ht = A.HalfTrail(RP, j, e, entry[j], stop[j], fill=fill, horizon=H)
        for u in range(e, min(e + H - 1, T - 1) + 1): ht.step(u)
        got = ht.exit_r if ht.done else ht.mark_r()
        assert close(got, A.realized(RP, j, e, entry[j], stop[j], "HALF3_TRAIL", horizon=H, fill=fill), 1e-9), (fill, e, j)
check(True, "16 HalfTrail == realized HALF3_TRAIL on 1,600 random trades")
# 17. fund-symbol heuristic
check(A.fund_symbol("NIFTYBEES") == "b seed" and A.fund_symbol("MONQ50") == "b seed" and A.fund_symbol("JETFREIGHT") == "" and A.fund_symbol("RELIANCE") == "", "17 seed list, exact tickers")
# 18. clause (c) on a fake store: a clone of a seed fund (corr ~0.99, small turnover, small range) is a fund; the same clone with Rs 200 crore
#     turnover is not; a clone one session late is caught by the lagged test; an independent series is not
FS = FakePanel([(0, 0, 0, 0)] * 300); rng5 = np.random.default_rng(3); base = rng5.normal(0, 0.01, 300)
ser = {"NIFTYBEES": base, "CLONE": base + rng5.normal(0, 0.001, 300), "BIGCLONE": base + rng5.normal(0, 0.001, 300), "LATE": np.r_[0.0, base[:-1]] + rng5.normal(0, 0.002, 300), "OTHER": rng5.normal(0, 0.01, 300)}
FS.syms = list(ser); FS.RET = np.column_stack(list(ser.values())); FS.AC = 100 * np.exp(np.cumsum(FS.RET, axis=0)); FS.AH = FS.AC * 1.01; FS.AL = FS.AC * 0.99
FS.TO = np.full(FS.AC.shape, 50.0); FS.TO[:, 2] = 20000.0; FS.N = len(ser)
sc = A.fund_screen(FS, liquid=np.ones(FS.N, bool))
check(sc["CLONE"]["clause"] == "c corr" and sc["BIGCLONE"]["clause"] == "" and sc["LATE"]["clause"] == "c lagged corr" and sc["OTHER"]["clause"] == "", "18 clause (c): correlation, turnover guard, lag")
A._SCREEN.clear()
# 19. clause (d), the basket test: 20 stocks = one common factor + large own noise (pairwise correlation about 0.3); BASKETFUND = the average
#     of 15 of them + tiny noise -> its correlation with the average of its 15 best-correlated stocks is near 1 -> 'd basket'; a single
#     stock's correlation with its 15-stock basket is far under 0.90 -> not a fund. (No seed fund is related to either.)
rng6 = np.random.default_rng(8); fac = rng6.normal(0, 0.01, 300); stk = {f"S{i}": fac + rng6.normal(0, 0.015, 300) for i in range(20)}
ser = {"NIFTYBEES": rng6.normal(0, 0.01, 300), **stk, "BASKETFUND": np.mean([stk[f"S{i}"] for i in range(15)], axis=0) + rng6.normal(0, 0.0005, 300)}
FD = FakePanel([(0, 0, 0, 0)] * 300); FD.syms = list(ser); FD.RET = np.column_stack(list(ser.values())); FD.AC = 100 * np.exp(np.cumsum(FD.RET, axis=0)); FD.AH = FD.AC * 1.01; FD.AL = FD.AC * 0.99
FD.TO = np.full(FD.AC.shape, 50.0); FD.N = len(ser)
sd = A.fund_screen(FD, liquid=np.ones(FD.N, bool))
check(sd["BASKETFUND"]["clause"] == "d basket" and sd["BASKETFUND"]["basket_corr"] > 0.95 and sd["S0"]["clause"] == "" and sd["S0"]["basket_corr"] < 0.9, "19 clause (d) basket test")
A._SCREEN.clear()

# 15. BH q-values on a textbook example: p = .01,.02,.03,.04,.20 -> q = .05,.05,.05,.05,.20
q = A.bh([0.01, 0.02, 0.03, 0.04, 0.20])
check(np.allclose(q, [0.05, 0.05, 0.05, 0.05, 0.20]), "15 BH")
print(f"test_asym_core: {n_ok} checks passed")
