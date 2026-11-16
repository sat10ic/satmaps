#!/usr/bin/env python3
"""Tests for web/tools/results_reaction_core.py (registration design/EDGE_HUNT_B_PREREG_2026-11-16.md). Script-style: synthetic checks
always; with BHAV set, also the real session calendar and a cut-store no-look-ahead check (store cut at 2026-06-01 against the full
store). Run from SatMaps/:  [BHAV=<folder>] python3 web/tools/test_results_reaction_core.py   (exit 1 on a failure)"""
import os, sys, warnings
from datetime import datetime
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; sys.path.insert(0, str(H))
import results_reaction_core as R
warnings.simplefilter("ignore", RuntimeWarning)
fails, passes = [], [0]


def check(ok, name, info=""):
    (passes.__setitem__(0, passes[0] + 1) if ok else fails.append(f"FAIL  {name}  {info}"))


def ts(y, mo, d, h, mi, s=0):
    return int(datetime(y, mo, d, h, mi, s, tzinfo=R.IST).timestamp() * 1000)


# ---------------------------------------------------------------- timing: 15:30, midnight, pre-open, holidays, the 8 Nov session
SES = ["2026-11-04", "2026-11-05", "2026-11-06", "2026-11-08", "2026-11-09", "2026-11-11", "2026-11-12", "2026-11-13", "2026-11-16"]
def cls(*a): return R.classify(ts(*a), SES)
check(cls(2026, 11, 5, 15, 30, 0) == ("during", None), "15:30:00 exactly is during market (excluded)")
check(cls(2026, 11, 5, 15, 30, 1) == ("evening", 2), "15:30:01 is evening, reaction = next session", str(cls(2026, 11, 5, 15, 30, 1)))
check(cls(2026, 11, 5, 23, 59, 59) == ("evening", 2), "23:59:59 is still evening (by midnight)")
check(cls(2026, 11, 6, 0, 0, 1) == ("pre-open", 2), "00:00:01 on a session day is pre-open, reaction that day")
check(cls(2026, 11, 6, 9, 14, 59) == ("pre-open", 2), "09:14:59 pre-open")
check(cls(2026, 11, 6, 9, 15, 0) == ("during", None), "09:15:00 is during market")
check(cls(2026, 11, 4, 12, 0) == ("during", None), "midday filing excluded")
check(cls(2026, 11, 6, 16, 0)[0] == "special session", "evening before the 8 Nov special session is excluded")
check(cls(2026, 11, 7, 12, 0)[0] == "special session", "Saturday 7 Nov (next session = special) is excluded")
check(cls(2026, 11, 8, 10, 0)[0] == "special session", "a filing dated on the special session is excluded")
check(cls(2026, 11, 8, 20, 0)[0] == "special session", "an evening filing on the special session is excluded")
check(cls(2026, 11, 9, 17, 0) == ("evening", 5), "9 Nov evening -> 11 Nov across the 10 Nov holiday", str(cls(2026, 11, 9, 17, 0)))
check(cls(2026, 11, 10, 12, 0) == ("non-trading day", 5), "holiday filing -> first session after")
check(cls(2026, 11, 14, 12, 0) == ("non-trading day", 8), "Saturday filing -> Monday")
check(cls(2026, 11, 16, 16, 0)[0] == "after the store", "after the last session: no reaction day")
check(cls(2026, 11, 3, 18, 0) == ("non-trading day", 0) or cls(2026, 11, 3, 18, 0)[1] == 0, "a date before the first session maps to the first session")

# ---------------------------------------------------------------- reaction measures
class FP: pass
def fake(O, Hh, L, C, V=None, RET=None):
    P = FP(); P.AO, P.AH, P.AL, P.AC = (np.asarray(x, float) for x in (O, Hh, L, C)); P.O, P.Hh, P.L, P.C = P.AO, P.AH, P.AL, P.AC
    P.T, P.N = P.AC.shape
    P.V = np.ones(P.AC.shape) if V is None else np.asarray(V, float)
    if RET is None:
        RET = np.full(P.AC.shape, np.nan); RET[1:] = P.AC[1:] / P.AC[:-1] - 1
    P.RET = np.asarray(RET, float); return P

T = 60
C = np.full((T, 3), 100.0); O = C.copy(); Hh = C + 1; L = C - 1; V = np.ones((T, 3)) * 1000
O[55, 0] = 106; C[55, 0] = 110; Hh[55, 0] = 111; L[55, 0] = 105; V[55, 0] = 4000         # gap 6%, close (110-105)/(6)=0.833, 4x
O[55, 1] = 110; C[55, 1] = 110; Hh[55, 1] = 110; L[55, 1] = 110                            # locked up
V[5:55, 2] = np.nan; V[31:55, 2] = 1000; V[55, 2] = 2000                                  # only 25 prints in the 50 before
P = fake(O, Hh, L, C, V)
A = R.reaction_arrays(P)
check(abs(A["gap"][55, 0] - 0.06) < 1e-12, "gap from the raw previous close", str(A["gap"][55, 0]))
check(abs(A["cir"][55, 0] - 5 / 6) < 1e-12 and R.cir_third(A["cir"][55, 0]) == 2, "close in range, top third")
check(A["cir"][55, 1] == 1.0, "locked up day counts as close at the top")
check(abs(A["vx"][55, 0] - 4.0) < 1e-12, "volume against the median of the 50 sessions before")
check(np.isnan(A["vx"][55, 2]), "volume ratio needs 30 prints")
check(R.strong(0.04, 2 / 3, 2.0) and not R.strong(0.0399, 0.9, 5) and not R.strong(0.05, 0.66, 5) and not R.strong(0.05, 0.9, 1.99), "STRONG boundaries: gap 4%, top third 2/3, 2x")
check(R.quiet(0.0, 2 / 3, 2.0) and not R.quiet(0.04, 0.9, 3) and not R.quiet(-0.001, 0.9, 3), "QUIET boundaries: 0 <= gap < 4%")
check([R.bucket(x, R.GAP_EDGES) for x in (-0.03, -0.0301, 0.0, 0.03, 0.06, 0.10, 0.2)] == [1, 0, 2, 3, 4, 5, 5], "gap buckets: lower edge inclusive")
Pz = fake([[1234.55], [1234.55]], [[1240.0], [1241.0]], [[1230.0], [1233.0]], [[1234.55], [1240.1]])     # audit 16 Nov: open == previous close
gz = R.reaction_arrays(Pz)["gap"][1, 0]
check(gz == 0.0 and R.bucket(gz, R.GAP_EDGES) == 2 and R.quiet(gz, 0.9, 3), "an exact-zero gap is 0, not -2e-16: bucket 0..3% and QUIET", repr(gz))
check([R.bucket(x, R.VOL_EDGES) for x in (1.99, 2.0, 4.0)] == [0, 1, 2], "volume buckets")

# ---------------------------------------------------------------- entries
T = 40
C = np.full((T, 1), 100.0); O = C.copy(); Hh = C + 2; L = C - 2
k = 20; Hh[k, 0] = 110; L[k, 0] = 100; C[k, 0] = 108
O[k + 1, 0] = 100.0
P = fake(O, Hh, L, C)
check(R.next_open(P, 0, k, 100.0) == "gapped under the stop", "open exactly at the stop is not filled")
O[k + 1, 0] = 100.5; P = fake(O, Hh, L, C)
check(R.next_open(P, 0, k, 100.0) == "risk under 1%", "risk under 1% is not taken")
O[k + 1, 0] = 101.0; P = fake(O, Hh, L, C)
check(R.next_open(P, 0, k, 99.0) == (k + 1, 101.0, False), "open entry filled (risk 1.98%)", str(R.next_open(P, 0, k, 99.0)))
check(R.next_open(P, 0, k, 100.0) == "risk under 1%", "risk 0.99% (101 vs 100) is under 1%: not taken")
O2, H2, L2, C2 = O.copy(), Hh.copy(), L.copy(), C.copy(); O2[k + 1] = H2[k + 1] = L2[k + 1] = C2[k + 1] = 104
check(R.next_open(fake(O2, H2, L2, C2), 0, k, 100.0) == "locked", "locked entry bar is not filled")
check(R.next_open(P, 0, T - 1, 90.0) == "no session yet", "no entry session past the store")
# buy-stop
O3, H3, L3, C3 = O.copy(), Hh.copy(), L.copy(), C.copy()
O3[k + 1:k + 6] = 105; H3[k + 1:k + 6] = 107; L3[k + 1:k + 6] = 103; C3[k + 1:k + 6] = 105
H3[k + 3] = 110.0
check(R.buy_stop(fake(O3, H3, L3, C3), 0, k, 110.0, 100.0) == (k + 3, 110.0, True), "buy-stop: high exactly at the trigger fills at the trigger (intrabar)")
O3[k + 2] = 111; H3[k + 2] = 112; L3[k + 2] = 110.5; C3[k + 2] = 111.5
check(R.buy_stop(fake(O3, H3, L3, C3), 0, k, 110.0, 100.0) == (k + 2, 111.0, False), "buy-stop: open above the trigger fills at the open")
O3[k + 2] = H3[k + 2] = L3[k + 2] = C3[k + 2] = 112
check(R.buy_stop(fake(O3, H3, L3, C3), 0, k, 110.0, 100.0) == (k + 3, 110.0, True), "buy-stop: a locked session does not fill")
O4, H4, L4, C4 = O3.copy(), H3.copy(), L3.copy(), C3.copy(); H4[k + 1:k + 6] = 107; O4[k + 1:k + 6] = 105; L4[k + 1:k + 6] = 103; C4[k + 1:k + 6] = 105
H4[k + 6] = 120; O4[k + 6] = 111
check(R.buy_stop(fake(O4, H4, L4, C4), 0, k, 110.0, 100.0) == "not triggered", "buy-stop lasts 5 sessions only (6th session ignored)")
# pullback
T = 60; C = np.full((T, 1), 100.0); O = C.copy(); Hh = C + 1; L = C - 1
k = 30; C[k] = 110; O[k] = 106; Hh[k] = 111; L[k] = 105
for s in range(k + 1, k + 6): C[s] = 112; O[s] = 112; Hh[s] = 113; L[s] = 111
s0 = k + 6; C[s0] = 107; O[s0] = 108; Hh[s0] = 108; L[s0] = 106.5
P = fake(O, Hh, L, C)
sma = C[s0 - 9:s0 + 1, 0].mean(); adr = abs(107 - sma) / 107 * 100        # exactly one ADR away: qualifies (<=)
O[s0 + 1] = 108; P = fake(O, Hh, L, C)
r = R.pullback(P, 0, k, adr, 105.0)
check(isinstance(r, tuple) and r[2] == s0 and r[1] == 106.5 and r[0] == (s0 + 1, 108.0, False), "pullback: close exactly one ADR from the 10-session average, stop = pullback low", str(r))
r = R.pullback(P, 0, k, adr * 0.999, 105.0)
check(not (isinstance(r, tuple) and r[2] == s0), "pullback: just outside one ADR does not qualify on that session")
C5 = C.copy(); C5[k + 2] = 105.0
check(R.pullback(fake(O, Hh, L, C5), 0, k, adr, 105.0) == "reaction low broken first", "pullback: a close at the reaction low cancels")

# ---------------------------------------------------------------- exits at their boundaries
def path1(o, h, l, c, lpre=None, nv=None):
    o, h, l, c = (np.asarray(x, float)[None, :] for x in (o, h, l, c))
    lp = np.concatenate([np.full((1, R.LOW_LOOKBACK), np.nan) if lpre is None else np.asarray(lpre, float)[None, :], l], axis=1)
    return {"o": o, "h": h, "l": l, "c": c, "lpre": lp, "n_valid": np.array([c.shape[1] if nv is None else nv])}

def both(p, entry, stop, adr, rule, intrabar=False):
    v = R.run_exits(p, [entry], [stop], [adr], rule, [intrabar]); v = {k_: v[k_][0] for k_ in v}
    s = R.exit_one(p["o"][0], p["h"][0], p["l"][0], p["c"][0], p["lpre"][0], int(p["n_valid"][0]), entry, stop, adr, rule, intrabar)
    return v, s

n = 60; base = np.full(n, 101.0)
o = base.copy(); h = base + 0.5; l = base - 0.5; c = base.copy(); o[3] = 95.0; l[3] = 94; h[3] = 96; c[3] = 95
v, s = both(path1(o, h, l, c), 100.0, 95.0, 2.0, "HOLD20")
check(v["exit_bar"] == 3 and v["exit_px"] == 95.0 and v["reason"] == 0 and abs(v["gross_r"] + 1) < 1e-12, "open exactly at the stop exits at the open", str(v))
o = base.copy(); h = base + 0.5; l = base - 0.5; c = base.copy(); l[4] = 95.0
v, s = both(path1(o, h, l, c), 100.0, 95.0, 2.0, "HOLD20")
check(v["exit_bar"] == 4 and abs(v["gross_r"] + 1) < 1e-12, "low exactly at the stop exits at the stop (-1R)")
l[4] = 95.01; c[19] = 104; c[20] = 200
v, s = both(path1(o, h, l, c), 100.0, 95.0, 2.0, "HOLD20")
check(v["exit_bar"] == 19 and v["exit_px"] == 104 and v["reason"] == 2 and abs(v["gross_pct"] - 4) < 1e-9, "HOLD20 exits at the close of the 20th session (entry = 1st)", str(v))
# TRAIL3: closes to 110, ADR 2 -> trail 110 x 0.94 = 103.4, active next bar
o = np.full(n, 105.0); c = np.full(n, 105.0); h = c + 0.5; l = c - 0.5
TL = 110 * (1 - 3 * 2.0 / 100)
c[5] = 110; h[5] = 110.5; l[5] = TL                       # same bar as the new high close: trail not yet active
l[6] = TL; o[6] = 105; c[6] = 105
v, s = both(path1(o, h, l, c), 100.0, 95.0, 2.0, "TRAIL3")
check(v["exit_bar"] == 6 and abs(v["exit_px"] - TL) < 1e-9 and v["reason"] == 1, "TRAIL3: 3 ADR under the highest close, active from the next bar", str(v))
o[6] = 103.0; l[6] = 102
v, s = both(path1(o, h, l, c), 100.0, 95.0, 2.0, "TRAIL3")
check(v["exit_bar"] == 6 and v["exit_px"] == 103.0, "TRAIL3: an open under the trail exits at the open")
o = np.full(n, 101.0); c = np.full(n, 101.0); h = c + 0.5; l = c - 0.5; c[59] = 102
v, s = both(path1(o, h, l, c), 100.0, 95.0, 0.5, "TRAIL3")
check(v["exit_bar"] == 59 and v["exit_px"] == 102, "TRAIL3 horizon: the close of the 60th session")
# HALF3_LOW10: entry 100, stop 95, +3R = 115
o = np.full(n, 105.0); c = np.full(n, 105.0); h = c + 1; l = c - 1
h[2] = 115.0; c[2] = 114; l[2] = 104
v, s = both(path1(o, h, l, c), 100.0, 95.0, 2.0, "HALF3_LOW10")
check(v["half_bar"] == 2 and v["half_px"] == 115.0, "HALF3: high exactly at +3R sells half at the level", str(v))
# after the half sale the stop = lowest low of the 10 sessions before the bar: bars 0..9 have lows 104 -> from bar 3 the stop is 104
l2 = l.copy(); l2[5] = 104.0
v, s = both(path1(o, h, l2, c, lpre=np.full(10, 90.0)), 100.0, 95.0, 2.0, "HALF3_LOW10")
check(v["exit_bar"] != 5, "HALF3: lows before entry count in the 10-session low (90 keeps the stop at 95; no exit at 104)", str(v))
lp = np.full(10, 104.0)
v, s = both(path1(o, h, l2, c, lpre=lp), 100.0, 95.0, 2.0, "HALF3_LOW10")
check(v["exit_bar"] == 3 and abs(v["exit_px"] - 104.0) < 1e-9 and abs(v["gross_r"] - (0.5 * 3 + 0.5 * 0.8)) < 1e-9, "HALF3: after the half sale the rest's stop is the 10-session low (104 from bar 3)", str(v))
o3 = o.copy(); o3[2] = 120.0; h3 = h.copy(); h3[2] = 121
v, s = both(path1(o3, h3, l, c), 100.0, 95.0, 2.0, "HALF3_LOW10")
check(v["half_bar"] == 2 and v["half_px"] == 120.0, "HALF3: an open above +3R sells half at the open")
check(both(path1(o, h, l, c), 100.0, 95.0, 2.0, "HALF3_LOW10")[0]["half_bar"] == 2, "HALF3 half sale")
# intrabar entry (buy-stop): the entry bar's open is ignored, its low is not
o = np.full(n, 101.0); c = np.full(n, 101.0); h = c + 0.5; l = c - 0.5; o[0] = 94.0; l[0] = 96
v, s = both(path1(o, h, l, c), 100.0, 95.0, 2.0, "HOLD20", intrabar=True)
check(v["exit_bar"] == 19, "intrabar fill: the entry bar's open under the stop is ignored")
l[0] = 95.0
v, s = both(path1(o, h, l, c), 100.0, 95.0, 2.0, "HOLD20", intrabar=True)
check(v["exit_bar"] == 0 and abs(v["gross_r"] + 1) < 1e-12, "intrabar fill: a low at the stop on the fill bar is a stop-out (conservative)")
# truncated by the store: marked as open
o = np.full(n, 101.0); c = np.full(n, 101.0); h = c + 0.5; l = c - 0.5; c[7] = 103
v, s = both(path1(o, h, l, c, nv=8), 100.0, 95.0, 2.0, "HOLD20")
check(v["open"] and v["exit_bar"] == 7 and v["exit_px"] == 103, "a trade past the store is marked open at the last close")
c[7] = np.nan
v, s = both(path1(o, h, l, c, nv=8), 100.0, 95.0, 2.0, "HOLD20")
check(v["open"] and v["exit_px"] == 101.0, "last bar without a print: marked at the last printed close")
# cost
nr, npc = R.net([100.0], [95.0], [1.0], [5.0])
check(abs(nr[0] - (1 - 0.08)) < 1e-12 and abs(npc[0] - 4.6) < 1e-12, "cost 0.40% of entry, in R = 0.004 x entry / risk")

# scalar vs vectorised on random paths
rng = np.random.default_rng(5); m = 400; bad = 0
for rule in R.EXITS:
    hz = R.EXITS[rule]
    ret = rng.normal(0.003, 0.03, (m, hz)); c = 100 * np.exp(np.cumsum(ret, axis=1)); o = c * np.exp(rng.normal(0, 0.01, (m, hz)))
    h = np.maximum(o, c) * (1 + rng.uniform(0, 0.03, (m, hz))); l = np.minimum(o, c) * (1 - rng.uniform(0, 0.03, (m, hz)))
    nanm = rng.random((m, hz)) < 0.03; o[nanm] = h[nanm] = l[nanm] = c[nanm] = np.nan
    lpre = np.concatenate([95 + rng.uniform(0, 8, (m, R.LOW_LOOKBACK)), l], axis=1)
    nv = np.where(rng.random(m) < 0.2, rng.integers(1, hz, m), hz)
    entry = np.where(np.isfinite(o[:, 0]), o[:, 0], 100.0); stop = entry * (1 - rng.uniform(0.02, 0.08, m)); adr = rng.uniform(1, 5, m)
    ib = rng.random(m) < 0.3
    p = {"o": o, "h": h, "l": l, "c": c, "lpre": lpre, "n_valid": nv}
    V_ = R.run_exits(p, entry, stop, adr, rule, ib)
    for i in range(m):
        S_ = R.exit_one(o[i], h[i], l[i], c[i], lpre[i], int(nv[i]), entry[i], stop[i], adr[i], rule, bool(ib[i]))
        same = (S_["exit_bar"] == V_["exit_bar"][i] and S_["half_bar"] == V_["half_bar"][i] and abs(S_["gross_r"] - V_["gross_r"][i]) < 1e-9
                and bool(S_["open"]) == bool(V_["open"][i]))
        if not same: bad += 1
check(bad == 0, "vectorised exits equal the scalar reference on 1,200 random trades (3 rules, NaN bars, truncation, intrabar)", f"{bad} differ")

# ---------------------------------------------------------------- statistics and the account
b = R.boot_trades(np.full(50, 0.7), np.arange(50) % 40, 40)
check(b["mean"] == 0.7 and b["lo"] == 0.7 and b["hi"] == 0.7, "bootstrap of a constant is the constant")
d = R.boot_diff(np.full(50, 0.7), np.arange(50) % 40, np.full(30, 0.2), np.arange(30), 40)
check(abs(d["mean"] - 0.5) < 1e-9 and abs(d["lo"] - 0.5) < 1e-9, "paired-session difference of constants")
check(np.allclose(R.bh([0.01, 0.04, 0.03]), [0.03, 0.04, 0.04]), "BH q-values")
ACm = np.full((10, 1), 100.0); ACm[3:, 0] = 110
tr = [{"e": 1, "entry": 100.0, "stop": 95.0, "j": 0, "rank": 0, "sales": [(3, 1.0, 110.0)]}]
a = R.account(tr, ACm, 0, 9)
want = 150000 - 300 * 100 * 1.002 + 300 * 110 * 0.998
check(a["trades"] == 1 and abs(a["final"] - round(want)) <= 1, "account: 1% risk sizing (300 shares), 0.20% a side", str(a))
tr = [{"e": 1, "entry": 100.0, "stop": 99.0, "j": 0, "rank": 0, "sales": [(3, 1.0, 110.0)]}]
check(R.account(tr, ACm, 0, 9)["final"] == round(150000 - 375 * 100 * 1.002 + 375 * 110 * 0.998), "account: 25% position cap binds on a tight stop")
tr = [{"e": 1, "entry": 100.0, "stop": 50.0, "j": 0, "rank": i, "sales": [(3, 1.0, 110.0)]} for i in range(8)]
check(R.account(tr, ACm, 0, 9)["skipped_no_slot"] == 2, "account: at most 6 open")

# ---------------------------------------------------------------- real store: calendar and cut-store no-look-ahead
if os.environ.get("BHAV"):
    import panel_fixed, explosion_core as X
    from stalk_core import score_day
    Pf = panel_fixed.load_panel(); dates = [str(x) for x in Pf.dates]
    check("2026-11-08" in dates and "2026-11-10" not in dates, "the real store holds the 8 Nov special session and not 10 Nov")
    i9 = dates.index("2026-11-09")
    check(R.classify(ts(2026, 11, 9, 18, 0), dates) == ("evening", i9 + 1) and dates[i9 + 1] == "2026-11-11", "real calendar: 9 Nov evening -> 11 Nov")
    CUT = "2026-06-01"
    os.environ["STALK_UNTIL"] = CUT
    Pc = panel_fixed.load_panel(); del os.environ["STALK_UNTIL"]
    dc = [str(x) for x in Pc.dates]
    check(dc == dates[:len(dc)], "cut store is a prefix of the full store")
    feed = H.parents[1] / "design" / "data" / "feeds" / "ep_earnings_merged.jsonl"
    Ef, _ = R.load_events(feed, dates, list(Pf.syms)); Ec, _ = R.load_events(feed, dc, list(Pc.syms))
    tc = len(dc) - 1
    kf = {(e["sym"], e["quarter"]): (e["cls"], e["k"]) for e in Ef if e["k"] is not None and e["k"] <= tc - 1}
    kc = {(e["sym"], e["quarter"]): (e["cls"], e["k"]) for e in Ec if e["k"] is not None and e["k"] <= tc - 1}
    cs = set(Pc.syms); jf0 = {s_: j for j, s_ in enumerate(Pf.syms)}
    extra = [key for key in kf if key not in kc]
    check(all(key[0] not in cs and not np.isfinite(Pf.C[:tc + 1, jf0[key[0]]]).any() for key in extra),
          "events only on the full store belong to stocks with no price inside the cut window (not yet listed)", f"{len(extra)}")
    kf = {key: v for key, v in kf.items() if key[0] in cs}
    check(kf == kc and len(kf) > 1000, "events with a reaction day inside the cut store are the same on both stores", f"{len(kf)} vs {len(kc)}")
    Af, Ac = R.reaction_arrays(Pf), R.reaction_arrays(Pc)
    jf = {s: j for j, s in enumerate(Pf.syms)}
    diff = 0; diff_stop = 0; diff_u = 0; nchk = 0; evs = sorted(kc.items(), key=lambda kv: kv[1][1])
    jc_map = {s: j for j, s in enumerate(Pc.syms)}
    sample = [x for x in evs if x[1][1] >= 70][::5]
    for (s, q), (c_, k) in sample:
        a, b_ = jf[s], jc_map[s]
        for key in ("gap", "cir", "vx"):
            x, y = Af[key][k, a], Ac[key][k, b_]
            if not ((np.isnan(x) and np.isnan(y)) or abs(x - y) < 1e-9): diff += 1
        if k + 1 <= tc:
            rf = (Pf.AO[k + 1, a] - Pf.AL[k, a]) / Pf.AO[k + 1, a]; rc = (Pc.AO[k + 1, b_] - Pc.AL[k, b_]) / Pc.AO[k + 1, b_]
            if not ((np.isnan(rf) and np.isnan(rc)) or abs(rf - rc) < 1e-9): diff_stop += 1
        nchk += 1
    check(diff == 0 and nchk > 200, "reaction measures equal on the cut store", f"{diff} of {nchk}")
    check(diff_stop == 0, "E-A risk (next open vs reaction low) equal on the cut store", f"{diff_stop}")
    for t in sorted({k - 1 for (_, (_, k)) in sample})[::4]:
        Sf, Sc = score_day(Pf, t), score_day(Pc, t)
        if Sf is None or Sc is None: continue
        Uf, Uc = X.universe_mask(Pf, t, Sf), X.universe_mask(Pc, t, Sc)
        for (s, q), (c_, k) in sample:
            if k - 1 == t and Uf[jf[s]] != Uc[jc_map[s]] and s not in ("BANKBETA", "SILVER360"): diff_u += 1
    check(diff_u == 0, "universe membership of sampled events equal on the cut store (fund-label exception BANKBETA, SILVER360)", f"{diff_u}")
else:
    print("BHAV not set: real-store checks skipped")

print(f"{passes[0]} passed, {len(fails)} failed")
for f in fails: print(f)
sys.exit(1 if fails else 0)
