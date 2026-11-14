#!/usr/bin/env python3
"""Hand-made cases for combo_core (14 Nov 2026). Run: python3 web/tools/test_combo_core.py
Every expected value is worked out by hand in the comment beside it."""
import sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
import combo_core as K
import explosion_core as X

n_ok = 0
def check(cond, what):
    global n_ok
    assert bool(cond), what
    n_ok += 1
def close(a, b, tol=1e-9): return abs(float(a) - float(b)) <= tol

# ------------------------------------------------------------------ 1. stages
T = 262
cols = []
cols.append(np.full(T, 100.0))                                        # 0 flat: S1 from session 189 (slope 0, every close on M)
c = np.full(T, 100.0); c[200:] = 120.0; cols.append(c)                # 1 jump to 120 at 200: last close <= M is 199 (100 = M 100)
cols.append(np.linspace(200, 100, T))                                 # 2 steady decline: close under M, slope about -11%: S4
c = np.linspace(200, 100, T); c[261] = 300.0; cols.append(c)          # 3 decline then a jump above M on 261: slope < 0, close > M: S3
cols.append(100 + 0.5 * np.arange(T))                                 # 4 rising from the start: never at or under M (censored)
AC = np.column_stack(cols)
code, slope, since, cens = K.stages(AC)
check(code[188, 0] == -1 and code[189, 0] == 0, "flat: undefined at 188 (M[148] missing), S1 from 189 (M[t-40] = M[149] exists)")
check(close(slope[200, 0], 0.0), "flat slope 0")
# case 1: at t = 259 M = (90*100 + 60*120)/150 = 108; M[219] = (130*100 + 20*120)/150 = 102.667; slope 5.19% > 2% so not S1;
# close 120 is 11% above M so not 'near' either; sessions since the last close at or below M = 259 - 199 = 60 -> S2E; 260 -> 61 -> S2L
check(since[259, 1] == 60 and code[259, 1] == 1, "60 sessions since the last close at or below M: S2E")
check(since[260, 1] == 61 and code[260, 1] == 2, "61 sessions: S2L")
check(code[230, 2] == 4 and code[261, 2] == 4, "steady decline: S4")
check(code[261, 3] == 3, "close above M with a falling slope: S3")
# case 4: M first defined at 149; at 189 the stock has been above M for all 41 sessions seen -> censored and <= 60 -> undefined;
# at 210 the censored count is 210 - 149 + 1 = 62 > 60 -> S2L
check(cens[189, 4] and code[189, 4] == -1, "censored run of 41 sessions: S2E cannot be told from S2L: undefined")
check(code[210, 4] == 2, "censored run of 62 sessions: S2L either way")
tr = K.transitions(code, 189, 261)
check(tr[1, 2] == 1, "case 1 moves S2E -> S2L exactly once (259 -> 260)")
# S1 near-count boundary: flat 100 then closes at 109 (9% above, not near) on the last k sessions; slope stays inside 2%
for k, want in ((10, 0), (11, None)):
    c = np.full(T, 100.0); c[T - k:] = 109.0
    cd, sl, _, _ = K.stages(c[:, None])
    near = 40 - k                                                     # within 8% on 30 of 40 (k = 10) or 29 of 40 (k = 11)
    check(abs(sl[T - 1, 0]) <= 0.02, "slope inside 2% (hand: M rises by k * 9 / 150, about 0.6%)")
    if want == 0: check(cd[T - 1, 0] == 0, "30 of 40 near M: S1")
    else: check(cd[T - 1, 0] != 0, "29 of 40 near M: not S1")

# ------------------------------------------------------------------ 2. character
is10 = np.zeros((300, 1), bool); is10[[10, 100, 280]] = True
c10 = np.vstack([np.zeros((1, 1)), np.cumsum(is10, axis=0)])
check(K.n10_prior(c10, 290)[0] == 2, "prior 250 at t=290 covers 41..290: days 100 and 280")
check(K.n10_prior(c10, 259)[0] == 2, "t=259 covers 10..259: days 10 and 100")
check(K.n10_prior(c10, 260)[0] == 1, "t=260 covers 11..260: day 100 only")
check(list(K.char_class([0, 1, 2, 3, 7])) == [0, 1, 1, 3, 3], "C0 / C1 / C1 / C3 / C3")
check(not K.resting(c10, 284)[0] and K.resting(c10, 285)[0], "RESTING: day 280 is inside 280..284, outside 281..285")

# ------------------------------------------------------------------ 3. PP's three parts
T, N = 100, 4; t = 90
heavy = np.zeros((T, N), bool)
heavy[[81, 85, 90], 0] = True                                         # 3 in t-9..t -> on
heavy[[80, 85, 90], 1] = True                                         # 80 = t-10 is outside: 2 -> off
cacc = np.vstack([np.zeros((1, N)), np.cumsum(heavy, axis=0)])
V = np.full((T, N), 1000.0); DQ = np.full((T, N), 400.0)
DQ[t - 19:t + 1, 0] = 450.0                                           # share 0.45 vs 0.40: +5 points exactly -> on
DQ[t - 19:t + 1, 1] = 449.0                                           # +4.9 points -> off
TK = np.full((T, N), 100.0); TK[t - 4:t + 1, 0] = 125.0; TK[t - 4:t + 1, 1] = 124.0     # 1.25x -> on; 1.24x -> off
cdq, cv = K.deliv_share_cum(DQ, V)
acc, ds, tk, score = K.pp_parts(t, cacc, cdq, cv, TK)
check(acc[0] and not acc[1], "3 heavy up-closes in t-9..t on; one at t-10 does not count")
check(ds[0] and not ds[1], "delivered share +5.0 points on, +4.9 off")
check(tk[0] and not tk[1], "rupees per trade 1.25x on, 1.24x off")
check(score[0] == 3 and score[1] == 0 and score[2] == 0, "scores 3 / 0 / 0")

# ------------------------------------------------------------------ 4. PD and PI on fake deals
dates = [str(np.datetime64("2026-01-01") + np.timedelta64(i, "D")) for i in range(100)]
syms = {"A": 0, "B": 1, "C": 2, "D": 3, "E": 4}
def deal(day, sym, client, side, v, cls, rt=False): return {"date": dates[day], "symbol": sym, "client": client, "side": side, "value_cr": v, "client_class": cls, "round_trip": rt}
deals = [deal(10, "A", "F1", "BUY", 10, "FPI"),
         deal(10, "B", "M1", "BUY", 5, "MF"), deal(20, "B", "M1", "SELL", 6, "MF"),            # net -1 from session 20
         deal(10, "C", "BR", "BUY", 50, "BROKER_PROP"),                                        # not institutional
         deal(10, "D", "F2", "BUY", 50, "FPI", rt=True),                                       # round trip: excluded
         deal(10, "E", "F3", "BUY", 5, "FPI"), deal(15, "E", "F4", "SELL", 20, "FPI")]         # another client's sale does not offset
pd = K.pd_flags(deals, dates, syms, 100, 5)
check(not pd[9, 0] and pd[10, 0] and pd[69, 0] and not pd[70, 0], "A: on from the deal evening for 60 sessions (10..69)")
check(pd[19, 1] and not pd[20, 1] and not pd[50, 1], "B: on 10..19, off once the same client's sale makes its net negative")
check(not pd[:, 2].any() and not pd[:, 3].any(), "broker desk and round-trip rows never count")
check(pd[30, 4], "E: the buyer's own net is +5; a different client's sale does not offset it")
check(not K.pd_flags(deals, dates, syms, 100, 5, classes=K.DII_CLASSES)[10, 0] and K.pd_flags(deals, dates, syms, 100, 5, classes=K.DII_CLASSES)[10, 1], "DII split: FPI deal out, MF deal in")
ins = [{"symbol": "A", "acq_disp": "ACQ", "mode": "Market Purchase", "security_type": "Equity Shares", "filed_date": dates[30]},
       {"symbol": "B", "acq_disp": "ACQ", "mode": "Gift", "security_type": "Equity Shares", "filed_date": dates[30]},
       {"symbol": "C", "acq_disp": "DISP", "mode": "Market Sale", "security_type": "Equity", "filed_date": dates[30]}]
pi = K.pi_flags(ins, dates, syms, 100, 5)
check(not pi[29, 0] and pi[30, 0] and pi[89, 0] and not pi[90, 0], "PI on from the FILING session for 60 sessions")
check(not pi[:, 1].any() and not pi[:, 2].any(), "gifts and sales are not purchases")

# ------------------------------------------------------------------ 5. first entry
m = np.zeros((120, 1), bool); m[25:31] = True; m[51] = True; m[53] = True; m[72] = True
fe = K.first_entry(m, defined_from=0)
check(fe[25, 0] and not fe[26, 0], "first evening of a run, 20 sessions out before it (5..24)")
check(fe[51, 0], "31..50 = 20 sessions out -> a new first entry")
check(not fe[53, 0], "one session out (52) -> not a first entry")
check(not fe[72, 0], "54..71 = 18 sessions out -> not a first entry")
check(not K.first_entry(m, defined_from=10)[25, 0], "t-20 = 5 is before the pool's first defined evening (10): unknown, not counted")

# ------------------------------------------------------------------ 6. outcomes
T = 30; t = 5
AC = np.full((T, 6), 100.0)
ret = np.zeros((T, 6))
ret[10, 0] = 7.5; ret[10, 1] = 7.4; ret[10, 2] = 7.4                   # adr 3: need max(7.5, 7) = 7.5; adr 2: need 7
AC[12, 0] = 120.0; AC[12, 1] = 119.9                                   # RUN20 at 1.2x exactly on, 119.9 off
AC[15, 2] = 85.0; AC[15, 3] = 85.1                                     # FALL20 85 on, 85.1 off
AC[26, 3] = 150.0                                                      # t+21: outside the 20-session window
AC[12, 4] = 118.0                                                      # adr 3: RUNV20 needs 100 x 1.18 = 118 -> on
ev = {"expl": np.zeros((T, 6), bool), "valid": np.ones((T, 6), bool), "ret": ret}
ev["expl"][15, 5] = True; ev["expl"][26, 4] = True                     # t+10 counts for X10; t+21 does not count for X20
o = K.outcomes(ev, AC, np.array([3.0, 3.0, 2.0, 3.0, 3.0, 3.0]), t, np.arange(6))
check(list(o["xv20"][:3]) == [True, False, True], "XV20: 7.5 vs need 7.5 on; 7.4 vs 7.5 off; 7.4 vs 7.0 (adr 2) on")
check(o["run20"][0] and not o["run20"][1], "RUN20 boundary")
check(o["fall20"][2] and not o["fall20"][3], "FALL20 boundary")
check(not o["run20"][3], "a move on t+21 is outside the window")
check(o["runv20"][4] and not o["run20"][4], "case 4: 118 = 100 x (1 + 6 x 3%) -> RUNV20 on, RUN20 (needs 120) off")
check(o["runv20"][1], "case 1: 119.9 >= 118 -> RUNV20 on although RUN20 is off")
check(not o["runv20"][2], "case 2: adr 2 needs 112; its highest close is 100 -> off")
check(o["x10"][5] and o["x20"][5] and o["n20"][5] == 1 and not o["x20"][4], "X10 at t+10 on; an explosion at t+21 is outside X20")

# ------------------------------------------------------------------ 7. standing buy-stop (BS20 and PIVOT), expiry, both bounds
T = 40; t = 20; N = 6
AO = np.full((T, N), 100.0); AH = np.full((T, N), 105.0); AL = np.full((T, N), 95.0); ACp = np.full((T, N), 100.0)
AH[t, :] = 110.0                                                       # 20-session high = 110 -> trigger 110.11
AH[t + 11, 0] = 120.0                                                  # 0: reaches the trigger only on t+11 -> expired
AH[t + 3, 1] = 112.0; AO[t + 3, 1] = 108.0                             # 1: fills on t+3 at the trigger
AO[t + 2, 2] = 115.0; AH[t + 2, 2] = 116.0                             # 2: opens above the trigger on t+2 -> fills at the open
AH[t + 1, 3] = 111.0; AL[t + 1, 3] = 111.0; AO[t + 1, 3] = 111.0; ACp[t + 1, 3] = 111.0; AH[t + 2, 3] = 112.0   # 3: t+1 locked -> fills t+2
AL[t - 5:t + 11, 4] = 60.0; AH[t + 2, 4] = 112.0                       # 4: stop 60 is 45% under 110.11 > 2.5 x 4%: order not working
AH[t + 2, 5] = 112.0
trig = K.trig_bs20(AH, t, np.arange(N))
check(close(trig[0], 110.11), "trigger = 20-session high x 1.001")
# stop 95 is (110.11 - 95) / 110.11 = 13.7% under the trigger: with a 4% normal day the ceiling is 10% -> too wide, never working
so4 = K.standing_order(AO, AH, AL, ACp, t, np.arange(N), trig, np.full(N, 4.0), look=5)
check(not so4["filled"].any() and (so4["working_days"] == 0).all(), "adr 4: every stop is over the 10% ceiling -> no order works")
adr = np.full(N, 6.0)                                                  # ceiling 15%: 13.7% fits, 45% (case 4) does not
so = K.standing_order(AO, AH, AL, ACp, t, np.arange(N), trig, adr, look=5)
check(not so["filled"][0] and so["expired"][0] and so["working_days"][0] == 10, "0: never reached inside t+1..t+10 -> expired after 10 working sessions")
check(so["filled"][1] and so["d"][1] == t + 3 and close(so["entry"][1], 110.11), "1: fills at the trigger on t+3")
check(close(so["stop"][1], 95.0), "1: stop = lowest low of the 5 sessions before the fill day (95)")
check(so["filled"][2] and close(so["entry"][2], 115.0), "2: open above the trigger -> filled at the open")
check(so["filled"][3] and so["d"][3] == t + 2, "3: a locked day cannot be bought; fills the next day")
check(not so["filled"][4] and so["working_days"][4] == 0, "4: 45% risk is over the ceiling every day -> never working, never filled")
# floor: with lows at 109 the risk would be 1.0% < 0.5 x 6% = 3% -> widened to 3%: stop = 110.11 x 0.97
AL2 = AL.copy(); AL2[t - 5:t + 3, 5] = 109.0
so2 = K.standing_order(AO, AH, AL2, ACp, t, np.array([5]), trig[[5]], np.array([6.0]), look=5)
check(so2["filled"][0] and close(so2["stop"][0], 110.11 * 0.97), "floor: stop widened to 0.5 normal day under the trigger")
# pivot order: trigger = H x 1.001; the stop looks back 10 sessions (a low of 90 on t-8 = d-11 for d = t+3 is outside; on t-6 it is inside)
AL3 = AL.copy(); AL3[t - 6, 1] = 90.0
sp = K.standing_order(AO, AH, AL3, ACp, t, np.array([1]), K.trig_pivot([110.0]), np.array([8.0]), look=10)
check(sp["filled"][0] and close(sp["stop"][0], 90.0), "pivot: lowest low of the 10 sessions before the fill day (t-7..t+2) = 90 at t-6")
sp5 = K.standing_order(AO, AH, AL3, ACp, t, np.array([1]), K.trig_pivot([110.0]), np.array([8.0]), look=5)
check(close(sp5["stop"][0], 95.0), "with look 5 (t-2..t+2) the 90 is outside")
# expiry exactly at 10 sessions: reaching the trigger on t+10 fills, on t+11 does not
AH4 = AH.copy(); AH4[t + 10, 5] = 112.0; AH4[t + 2, 5] = 105.0
s10 = K.standing_order(AO, AH4, AL, ACp, t, np.array([5]), trig[[5]], np.array([6.0]), look=5)
check(s10["filled"][0] and s10["d"][0] == t + 10, "the 10th session (t+10) is still inside the order's life")

# both entry-day bounds (explosion_core.capture): fill day low 94 under the stop 95, close 104 above the entry 101
class Pn: pass
Pn_ = Pn(); T = 8
Pn_.AO = np.full((T, 1), 104.0); Pn_.AH = np.full((T, 1), 104.5); Pn_.AL = np.full((T, 1), 103.5); Pn_.AC = np.full((T, 1), 104.0)
d = 2; Pn_.AO[d] = 100.0; Pn_.AH[d] = 105.0; Pn_.AL[d] = 94.0; Pn_.AC[d] = 104.0
Po = X.OptPanel(Pn_)
cap = X.capture(Pn_, Po, d, np.array([0]), np.array([101.0]), np.array([95.0]))
check(close(cap["pess"]["gross"]["HALF3_TRAIL"][0], -1.0), "pessimistic: the low under the stop on the fill day stops the trade: -1R")
check(close(cap["opt"]["gross"]["HALF3_TRAIL"][0], 0.5), "optimistic: low ignored (close >= entry); marked at the last close (104 - 101) / 6 = 0.5R")

# ------------------------------------------------------------------ 8. BASE (each condition at its boundary)
def mk_base(t=199, h=150, Hval=100.0, L0val=85.0, l0=170, pre_low=70.0, n=200, tie=None):
    AH = np.full((n, 1), 96.0); AL = np.full((n, 1), 95.0); AC = np.full((n, 1), 95.5); V = np.full((n, 1), 1000.0)
    AH[h] = Hval; AL[l0] = L0val; AL[h - 30] = pre_low
    if tie is not None: AH[tie] = Hval
    RET = np.zeros((n, 1)); RET[1:] = AC[1:] / AC[:-1] - 1
    return AH, AL, AC, V, RET
def base_of(**kw):
    t = kw.pop("t", 199); AH, AL, AC, V, RET = mk_base(t=t, **kw); return K.base_features(AH, AL, AC, V, RET, t)
b = base_of(); check(b["base"][0] and close(b["depth"][0], 0.15) and b["age"][0] == 49, "base: H 100 at 150, L0 85, depth 15%, 49 sessions")
check(base_of(h=199 - 15, l0=190)["base"][0] and not base_of(h=199 - 14, l0=190)["base"][0], "age 15 in, 14 out")
check(base_of(h=199 - 119, l0=150)["base"][0], "age 119 (the oldest session in the 120-session window) in")
check(base_of(L0val=92.0)["base"][0] and not base_of(L0val=92.1)["base"][0], "depth 8% in, 7.9% out")
check(base_of(L0val=60.0)["base"][0] and not base_of(L0val=59.9)["base"][0], "depth 40% in, 40.1% out")
check(base_of(pre_low=75.0)["base"][0] and not base_of(pre_low=75.1)["base"][0], "advance: pre-high low 25% under H in, 24.9% out")
b = base_of(tie=160); check(b["h"][0] == 160 and b["age"][0] == 39, "two sessions print H: h is the latest")
# close <= H: a close can never exceed the high of its own session, and H is at least that high, so this condition only matters
# through h: a close AT a new high makes h = t (age 0) and the base fails by age
AH, AL, AC, V, RET = mk_base(); AH[199] = 100.5; AC[199] = 100.5
check(not K.base_features(AH, AL, AC, V, RET, 199)["base"][0], "a close at a new 120-session high is not inside a base")

# ------------------------------------------------------------------ 9. RHS (each condition failing in turn)
def mk_rhs(n=260):
    t = n - 1; h = t - 60; l0 = t - 30
    AC = np.full(n, 95.0); AC[h:l0 + 1] = np.linspace(97, 81, l0 - h + 1); AC[l0:] = np.linspace(81, 95, t - l0 + 1)
    AH = AC + 1; AL = AC - 1; AH[h] = 100.0; AL[l0] = 80.0; AL[h - 30] = 70.0
    V = np.full(n, 1000.0); RET = np.zeros(n); RET[1:] = AC[1:] / AC[:-1] - 1; V[RET > 0] = 2000.0
    return t, h, l0, AH, AL, AC, V, RET
def rhs_of(t, AH, AL, AC, V, RET):
    RET = np.zeros_like(AC); RET[1:] = AC[1:] / AC[:-1] - 1
    return K.base_features(AH[:, None], AL[:, None], AC[:, None], V[:, None], RET[:, None], t)
t, h, l0, AH, AL, AC, V, RET = mk_rhs(); b = rhs_of(t, AH, AL, AC, V, RET)
check(b["base"][0] and b["rhs"][0] and all(v[0] for v in b["rhs_parts"].values()), "the hand-made right side passes every condition")
check(close(b["pivot_dist"][0], 0.05) and b["pivot_near"][0], "close 95 is 5% under H 100: PIVOT_NEAR (boundary)")
def only_fails(b, part):
    return b["base"][0] and not b["rhs"][0] and not b["rhs_parts"][part][0] and all(v[0] for k, v in b["rhs_parts"].items() if k != part)
t, h, l0, AH, AL, AC, V, RET = mk_rhs(); AL[t - 4] = 79.0                     # new base low 4 sessions ago
check(only_fails(rhs_of(t, AH, AL, AC, V, RET), "low_age"), "base low made 4 sessions ago fails (needs 5)")
t, h, l0, AH, AL, AC, V, RET = mk_rhs(); AC[t] = 91.9; AH[t] = 92.5; AL[t] = 91.0     # needs 80 + 0.6 x 20 = 92
check(only_fails(rhs_of(t, AH, AL, AC, V, RET), "upper"), "close 91.9 under the upper 40% line (92) fails")
t, h, l0, AH, AL, AC, V, RET = mk_rhs(); AC[t] = 92.0; AH[t] = 92.5; AL[t] = 91.0
check(rhs_of(t, AH, AL, AC, V, RET)["rhs_parts"]["upper"][0], "close exactly 92 passes the upper line")
t, h, l0, AH, AL, AC, V, RET = mk_rhs(); AC[t - 12:t] = 99.0; AH[t - 12:t] = 99.5; AL[t - 12:t] = 98.5; AC[t] = 94.0; AH[t] = 95.0; AL[t] = 93.5
check(only_fails(rhs_of(t, AH, AL, AC, V, RET), "above20"), "a close under its 20-session average fails")
t, h, l0, AH, AL, AC, V, RET = mk_rhs()
AC[t - 24:t] = np.linspace(96.0, 94.9, 24); AH[t - 24:t] = AC[t - 24:t] + 1; AL[t - 24:t] = AC[t - 24:t] - 1; AC[t] = 95.6; AH[t] = 96.0; AL[t] = 95.0
V[:] = 1000.0; V[l0 + 1:t - 24] = 5000.0
check(only_fails(rhs_of(t, AH, AL, AC, V, RET), "ma20_rising"), "a 20-session average lower than 5 sessions ago fails")
t, h, l0, AH, AL, AC, V, RET = mk_rhs(); V[:] = 1.0; AC[t - 10] = AC[t - 11] - 0.01; V[t - 10] = 1e6
check(only_fails(rhs_of(t, AH, AL, AC, V, RET), "up_volume"), "more volume on down closes since the low fails")
# above50 alone: a shelf at 99.4 on t-49..t-26, a drop to 82 on t-25, then a straight climb to 92.8: 50-session average about 93.1 is
# above the close; the 20-session average (about 88.7) is under it and rising; the upper line is 81.5 + 0.6 x 18.5 = 92.6
t, h, l0, AH, AL, AC, V, RET = mk_rhs()
for u in range(t - 60, t - 49): AC[u] = 95.0
AC[t - 49:t - 25] = 99.4; AC[t - 25:] = np.linspace(82.0, 92.8, 26)
AH[:] = AC + 0.5; AL[:] = AC - 0.5; AH[t - 60] = 100.0; AL[t - 90] = 70.0
V[:] = 1000.0; RET2 = np.zeros_like(AC); RET2[1:] = AC[1:] / AC[:-1] - 1; V[RET2 > 0] = 3000.0
b = rhs_of(t, AH, AL, AC, V, RET)
check(only_fails(b, "above50"), f"a close under its 50-session average fails (parts {[(k, bool(v[0])) for k, v in b['rhs_parts'].items()]})")

# ------------------------------------------------------------------ 10. VCP2 / VCP3
def mk_vcp(r1=0.16, r2=0.12, r3=0.09, v_last=700.0, h_age=50, close_=95.0, n=200):
    t = n - 1; h = t - h_age
    AH = np.full(n, 96.0); AL = np.full(n, 95.0); AC = np.full(n, 95.5); V = np.full(n, 1000.0)
    AH[h] = 100.0; AL[t - 40] = 80.0; AL[h - 30] = 70.0
    for (a, b_), r in (((t - 29, t - 20), r1), ((t - 19, t - 10), r2), ((t - 9, t), r3)):
        AH[a:b_ + 1] = 99.0; AL[a:b_ + 1] = 99.0 / (1 + r); AC[a:b_ + 1] = 95.0
    AC[t] = close_; V[t - 9:] = v_last
    RET = np.zeros(n); RET[1:] = AC[1:] / AC[:-1] - 1
    return K.base_features(AH[:, None], AL[:, None], AC[:, None], V[:, None], RET[:, None], t)
b = mk_vcp(); check(b["base"][0] and b["vcp2"][0] and b["vcp3"][0], "ranges 16% / 12% / 9%: each exactly 0.75 of the one before: VCP2 and VCP3")
check(close(b["r1"][0], 0.16) and close(b["r3"][0], 0.09), "block ranges = max high / min low - 1")
check(not mk_vcp(r3=0.0901)["vcp2"][0], "last block 0.0901 > 0.75 x 0.12: not VCP2")
b = mk_vcp(r2=0.1201); check(b["vcp2"][0] and not b["vcp3"][0], "middle 0.1201 > 0.75 x 0.16: VCP2 (0.09 <= 0.0901) but not VCP3")
# volume: base h..t = 41 sessions at 1000 + 10 at v_last; v_last 700 -> mean 941.2, 0.8x = 752.9 -> on; 760 -> mean 952.9, 0.8x 762.4 -> on;
# 770 -> mean 954.9, 0.8x 763.9 -> off
check(mk_vcp(v_last=760.0)["vcp2"][0] and not mk_vcp(v_last=770.0)["vcp2"][0], "last 10 sessions' volume under 0.8x the base's: 760 in, 770 out")
check(not mk_vcp(close_=89.9)["vcp2"][0] and mk_vcp(close_=90.0)["vcp2"][0], "close in the upper half of the base (>= 80 + 10 = 90)")
check(not mk_vcp(h_age=29)["vcp2"][0], "a base of 29 sessions is too short for three blocks of 10")

# ------------------------------------------------------------------ 11. factor count and ADR bands
fc = K.factor_count([np.array([1, 0, 1]), np.array([1, 1, 0]), np.array([1, 0, 0])])
check(list(fc) == [3, 1, 1], "factor count")
check(list(K.adr_band(np.array([1.9, 2.0, 3.5, 4.0, 6.5, 9.0, np.nan]))) == [0, 1, 2, 3, 5, 6, -1], "ADR bands 0-2 / 2-3 / 3-4 / 4-5 / 5-6.5 / 6.5-9 / 9+")

print(f"test_combo_core: {n_ok} checks passed")
