#!/usr/bin/env python3
"""Tests for wave_core (14 Nov 2026). Run as a script: python3 web/tools/test_wave_core.py
Hand-made bars at every boundary of the registered entries (E1-E4), stops (S1-S3), exits (X1-X4) and the add-on (A1); the vectorised
walk against a plain per-trade loop written here (walk_ref) on random paths; X1 against asym_core.realized; E1-S1 against
combo_core.standing_order; no look-ahead (changing every bar after a decision session changes no decision made on or before it)."""
import sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
import asym_core as A
import combo_core as K
import wave_core as W

n_ok = 0
def check(cond, what):
    global n_ok
    assert cond, what
    n_ok += 1
def close(a, b, tol=1e-9): return abs(a - b) <= tol
LB, H = W.LB, W.HORIZON


class FP:
    """one-stock (or few-stock) panel from bars (o, h, l, c)"""
    def __init__(self, bars, vol=None):
        a = np.array(bars, float)
        if a.ndim == 2: a = a[:, None, :]
        self.AO, self.AH, self.AL, self.AC = (a[:, :, i].copy() for i in range(4)); self.T, self.N = a.shape[0], a.shape[1]
        prev = np.vstack([np.full((1, self.N), np.nan), self.AC[:-1]])
        with np.errstate(all="ignore"): self.RET = self.AC / prev - 1
        self.V = np.ones((self.T, self.N)) * 100 if vol is None else np.array(vol, float).reshape(self.T, self.N)
        with np.errstate(all="ignore"): self.rng = (self.AH / self.AL - 1) * 100


def win1(bars):
    """window dict for one trade whose fill bar is bars[LB]"""
    a = np.array(bars, float); pad = LB + H - a.shape[0]
    if pad > 0: a = np.vstack([a, np.full((pad, 4), np.nan)])
    return {"O": a[None, :, 0], "H": a[None, :, 1], "L": a[None, :, 2], "C": a[None, :, 3]}


def run1(bars, entry, stop, adr, ex, add=False, free=0, opt=False):
    w = W.walk(win1(bars), np.array([entry]), np.array([stop]), np.array([adr]), ex, add=add, free=free, opt=opt)
    return {k: (v[0] if hasattr(v, "__len__") else v) for k, v in w.items()}


def walk_ref(O, Hh, L, C, entry, stop, adr, ex, add, free, lb=LB, h=H):
    """plain loop, the registered bar order"""
    r = entry - stop; cur = stop; units = 1.0; pnl = -entry; half = False; trail = False; hc = -np.inf; lastc = entry; lastk = 0
    pend_x = pend_a = added = False; tgt = entry + 3 * r; au_ = 0.0; apx = 0.0
    def res(k, px):
        p = pnl + units * px; cost = W.COST * (entry + au_ * apx)
        return {"gross_R": p / r, "net_R": (p - cost) / r, "exit_k": k, "exit_px": px, "units_added": au_}
    for k in range(h):
        b = lb + k; o, hi, lo, c = O[b], Hh[b], L[b], C[b]
        if not np.isfinite(c): continue
        active = k >= free
        if ex == "X1" and trail:
            lo5 = L[b - 5:b]
            if np.isfinite(lo5).any(): cur = max(cur, float(np.nanmin(lo5)))
        if pend_x: return res(k, o if np.isfinite(o) else c)
        if np.isfinite(o) and active and o <= cur: return res(k, o)
        if add and pend_a and np.isfinite(o):
            pend_a = False; added = True
            if o >= entry + W.ADD_MIN_OPEN_R * r:
                au_ = r / (o - entry); apx = o; units += au_; pnl -= au_ * o; cur = max(cur, entry)
        if ex == "X1" and not half and np.isfinite(o) and o >= tgt: pnl += 0.5 * units * o; units *= 0.5; half = True
        if active and lo <= cur: return res(k, cur)
        if ex == "X1" and not half and hi >= tgt: pnl += 0.5 * units * tgt; units *= 0.5; half = True
        if ex == "X1" and c >= entry + 2 * r: trail = True
        hc = max(hc, c); sig = False
        if ex == "X2":
            l10 = L[b - 10:b]
            if np.isfinite(l10).any() and c < np.nanmin(l10): sig = True
        if ex in ("X3", "X4") and c < hc * (1 - W.X3_ADR * adr / 100): sig = True
        if ex == "X4" and k == W.X4_K and c < entry * (1 + W.X4_MIN): sig = True
        if add and not added and not pend_a and not sig and not pend_x and c >= entry + W.ADD_R * r:
            h10 = Hh[b - 10:b]
            if np.isfinite(h10).any() and hi > np.nanmax(h10): pend_a = True
        if sig: pend_x = True
        lastc, lastk = c, k
        if k == h - 1: return res(k, c)
    return res(lastk, lastc)


# ================================================================== entries
# E1: trigger = max high of t-19..t x 1.001. History 20 bars high 100 -> trigger 100.1.
hist = [(99, 100, 98, 99)] * 20
P = FP(hist + [(99, 100.1, 98, 100), (100, 100.09, 99, 100)] + [(99, 99.5, 98, 99)] * 12)
ok, d, en = W.buystop_fill(P.AO, P.AH, P.AL, P.AC, 19, [0], K.trig_bs20(P.AH, 19, [0]))
check(ok[0] and d[0] == 20 and close(en[0], 100.1), "E1 high exactly at the trigger fills at the trigger")
P = FP(hist + [(99, 100.09, 98, 100)] + [(99, 99.5, 98, 99)] * 12)
ok, d, en = W.buystop_fill(P.AO, P.AH, P.AL, P.AC, 19, [0], K.trig_bs20(P.AH, 19, [0]))
check(not ok[0], "E1 high 0.01 under the trigger: no fill")
P = FP(hist + [(101, 101, 101, 101), (103, 105, 102, 104)] + [(99, 99.5, 98, 99)] * 12)
ok, d, en = W.buystop_fill(P.AO, P.AH, P.AL, P.AC, 19, [0], K.trig_bs20(P.AH, 19, [0]))
check(ok[0] and d[0] == 21 and close(en[0], 103), "E1 locked bar skipped; next session opens above the trigger: fill at the open")
P = FP(hist + [(99, 99.5, 98, 99)] * 10 + [(99, 101, 98, 100)] + [(99, 99.5, 98, 99)] * 3)
ok, d, en = W.buystop_fill(P.AO, P.AH, P.AL, P.AC, 19, [0], K.trig_bs20(P.AH, 19, [0]))
check(not ok[0], "E1 the 11th session is outside the 10-session window")
P = FP(hist + [(99, 99.5, 98, 99)] * 9 + [(99, 101, 98, 100)] + [(99, 99.5, 98, 99)] * 3)
ok, d, en = W.buystop_fill(P.AO, P.AH, P.AL, P.AC, 19, [0], K.trig_bs20(P.AH, 19, [0]))
check(ok[0] and d[0] == 29, "E1 the 10th session is inside")
# E1 with S1 is combo_core.standing_order itself; buystop_fill equals it whenever the 5-low stop is never too wide (normal day 50%)
rs = np.random.default_rng(3)
for trial in range(40):
    n = 6; T = 60; px = 100 * np.cumprod(1 + rs.normal(0, 0.03, (T, n)), axis=0)
    o = px * (1 + rs.normal(0, 0.01, (T, n))); hi = np.maximum(o, px) * (1 + rs.uniform(0, 0.03, (T, n))); lo = np.minimum(o, px) * (1 - rs.uniform(0, 0.03, (T, n)))
    bars = np.stack([o, hi, lo, px], axis=2); P = FP(bars); t = 25; js = np.arange(n); trig = K.trig_bs20(P.AH, t, js)
    so = K.standing_order(P.AO, P.AH, P.AL, P.AC, t, js, trig, np.full(n, 50.0), look=5)
    ok, d, en = W.buystop_fill(P.AO, P.AH, P.AL, P.AC, t, js, trig)
    e1 = W.entry_e1(P, t, js, np.full(n, 50.0), "S1")
    check(np.array_equal(ok, so["filled"]) and np.array_equal(d[ok], so["d"][ok]) and np.allclose(en[ok], so["entry"][ok]), "E1 fill = combo_core.standing_order")
    check(np.array_equal(e1["ok"], so["filled"]) and np.allclose(e1["stop"][e1["ok"]], so["stop"][so["filled"]]), "E1-S1 = standing_order with its stop")

# E2: next open; locked next session = no trade
P = FP(hist + [(100, 100, 100, 100)] + [(99, 99.5, 98, 99)] * 3)
check(not W.entry_e2(P, 19, [0], np.array([2.0]))["ok"][0], "E2 locked next session: no trade")
P = FP(hist + [(100.5, 101, 99, 100)] + [(99, 99.5, 98, 99)] * 3)
e2 = W.entry_e2(P, 19, [0], np.array([2.0])); check(e2["ok"][0] and e2["d"][0] == 20 and close(e2["entry"][0], 100.5), "E2 fills at the open of t+1")

# E3: RET >= 5% and vol_x >= 1.5 on u in t+1..t+10, entry at the open of u+1
def e3_case(ret_on, vx_on, at, T=110, t=50):
    bars = [(100, 101, 99, 100)] * T; P = FP(bars); P.RET[:] = 0.0; VX = np.ones((T, 1)); ADR = np.full((T, 1), 2.0)
    P.RET[at, 0] = ret_on; VX[at, 0] = vx_on
    return W.entry_e3(P, t, [0], ADR, VX)
r_ = e3_case(0.05, 1.5, 55); check(r_["ok"][0] and r_["dec"][0] == 55 and r_["d"][0] == 56, "E3 exactly 5% on exactly 1.5x qualifies, entry next open")
check(not e3_case(0.0499, 1.5, 55)["ok"][0], "E3 4.99%: no")
check(not e3_case(0.05, 1.49, 55)["ok"][0], "E3 1.49x volume: no")
check(e3_case(0.06, 2.0, 60)["ok"][0], "E3 on t+10 qualifies")
check(not e3_case(0.06, 2.0, 61)["ok"][0], "E3 on t+11: outside")
check(not e3_case(0.06, 2.0, 50)["ok"][0], "E3 the signal evening itself does not count")
r_ = e3_case(0.06, 2.0, 60, T=101); check(r_["ok"][0], "E3 entry session 61 <= T-40 = 61 is taken")
r_ = e3_case(0.06, 2.0, 60, T=100); check(not r_["ok"][0], "E3 entry session 61 > T-40 = 60 is not taken")

# E4: |close / MA10 - 1| x 100 <= ADR and MA20 above its value 5 sessions earlier
def e4_case(close_at, rising=True, T=110, t=50, at=52, adr=1.5625):
    """average 128, normal day 1.5625% = 2 rupees: 130 and 126 sit exactly 1 normal day away (exact in binary)"""
    P = FP([(100, 101, 99, 100)] * T); ADR = np.full((T, 1), adr)
    M10 = np.full((T, 1), 128.0); M20 = np.full((T, 1), 100.0)
    M20[at, 0] = 100.01 if rising else 100.0
    P.AC[:, 0] = 200.0; P.AC[at, 0] = close_at                    # every other close far from the average
    return W.entry_e4(P, t, [0], ADR, M10, M20)
r_ = e4_case(130.0); check(r_["ok"][0] and r_["dec"][0] == 52 and r_["d"][0] == 53, "E4 close exactly 1 normal day over the average qualifies")
check(e4_case(126.0)["ok"][0], "E4 exactly 1 normal day under qualifies")
check(not e4_case(130.01)["ok"][0], "E4 just over 1 normal day: no")
check(not e4_case(129.0, rising=False)["ok"][0], "E4 20-session average flat: no")

# ================================================================== stops
P = FP([(100, 101, 99, 100)] * 4 + [(100, 100, 97, 99), (100, 102, 99, 101)])
st, ok = W.stop_levels(P, "S1", [0], [5], [100.0], [2.0])
check(ok[0] and close(st[0], 97.0), "S1 lowest low of d-5..d-1 = 97 (risk 3% = 1.5 normal days)")
st, ok = W.stop_levels(P, "S1", [0], [5], [100.0], [1.2])
check(ok[0] and close(st[0], 97.0), "S1 risk exactly 2.5 normal days (3% / 1.2) kept")
st, ok = W.stop_levels(P, "S1", [0], [5], [100.0], [1.19])
check(not ok[0], "S1 risk over 2.5 normal days: no trade")
st, ok = W.stop_levels(P, "S1", [0], [5], [100.0], [8.0])
check(ok[0] and close(st[0], 96.0), "S1 risk under 0.5 normal days widened to 0.5 (4%)")
st, ok = W.stop_levels(P, "S2", [0], [5], [100.0], [3.0]); check(ok[0] and close(st[0], 94.0), "S2 = 2 normal days under the entry")

# ================================================================== exits (fill bar = index LB; history bars flat 100/101/99/100)
HB = [(100, 101, 99, 100)] * LB
def flat(n, px=100.5): return [(px, px + 0.5, px - 0.5, px)] * n
# S3: low under the stop on k 2: no exit; low under it on k 3: out at the stop
b = HB + [(100, 101, 99.5, 100), (100, 101, 99.5, 100), (95, 96, 80, 95), (97, 98, 93, 95)] + flat(40)
x = run1(b, 100, 96, 2.0, "X3", free=3)
check(x["exit_k"] == 3 and close(x["exit_px"], 96.0), "S3 no stop on k 2 (low 80); k 3 low 93 <= 96: out at the stop")
b = HB + [(100, 101, 99.5, 100), (100, 101, 99.5, 100), (95, 96, 80, 95), (90, 91, 88, 90)] + flat(40)
x = run1(b, 100, 96, 2.0, "X3", free=3)
check(x["exit_k"] == 3 and close(x["exit_px"], 90.0) and close(x["gross_R"], -2.5) and x["gap_exit_under_stop"], "S3 opens at 90 on k 3: out at the open, -2.5R (gap risk)")
x = run1(b, 100, 96, 2.0, "X3", free=0); check(x["exit_k"] == 2 and close(x["exit_px"], 95.0), "S2 same path: k 2 opens 95 under the stop 96: out at the open")
# X1 half at +3R then trail
b = HB + [(100, 105, 98, 104), (104, 131, 103, 130), (128, 129, 85, 86)] + flat(40)
x = run1(b, 100, 90, 2.0, "X1"); check(close(x["gross_R"], 1.4) and x["half_k"] == 1 and x["exit_k"] == 2, "X1 = asym_core case 1 (+1.4R)")
check(close(x["gross_R"], A.realized(type("P", (), {"AO": win1(b)["O"].T, "AH": win1(b)["H"].T, "AL": win1(b)["L"].T, "AC": win1(b)["C"].T})(), 0, LB, 100, 90, "HALF3_TRAIL")), "X1 = asym_core.realized")
# X2: close equal to the 10-session low: stays; under it: out at the next open
b = HB + [(100, 101, 99.5, 100)] + [(100, 101, 99.2, 99.0), (98, 99, 97, 98.0)] + flat(40)
x = run1(b, 100, 80, 5.0, "X2")
check(x["exit_k"] == 3 and close(x["exit_px"], 100.5) and x["reason"] == 1, "X2 k 1 close 99.0 = the 10-session low 99: stays; k 2 close 98 under it: out at the open of k 3 (100.5)")
b2 = HB + [(100, 101, 99.5, 100), (100, 101, 99.2, 98.9), (98, 99, 97, 98.0)] + flat(40)
x = run1(b2, 100, 80, 5.0, "X2"); check(x["exit_k"] == 2 and close(x["exit_px"], 98.0), "X2 k 1 close 98.9 under 99: out at the open of k 2")
# X3: level = highest close x (1 - 3 ADR / 100); ADR 2 -> 6% under. Highest close 110 -> 103.4
b = HB + [(100, 101, 99.5, 100), (105, 111, 104, 110), (108, 109, 103, 103.4), (103, 104, 102, 103.39), (101, 102, 100, 101)] + flat(40)
x = run1(b, 100, 80, 2.0, "X3"); check(x["exit_k"] == 4 and close(x["exit_px"], 101.0), "X3 close exactly at the level stays; just under: out at the next open")
# X4: close of k 6 exactly 1.03 x entry stays; under: out at the open of k 7
b = HB + [(100, 101, 99.5, 100.5)] * 6 + [(102, 103.5, 102, 103.0)] + flat(40, 103)
x = run1(b, 100, 80, 2.0, "X4"); check(x["exit_k"] == H - 1, "X4 k 6 close 103.0 = +3%: stays to the horizon")
b = HB + [(100, 101, 99.5, 100.5)] * 6 + [(102, 103.5, 102, 102.99), (102.5, 103, 102, 102.5)] + flat(40, 103)
x = run1(b, 100, 80, 2.0, "X4"); check(x["exit_k"] == 7 and close(x["exit_px"], 102.5), "X4 k 6 close +2.99%: out at the open of k 7")
x = run1(b, 100, 80, 2.0, "X3"); check(x["exit_k"] == H - 1 and close(x["exit_px"], 103.0), "X3 same path: held to the close of k 39")
# horizon
x = run1(HB + flat(45), 100, 80, 2.0, "X2"); check(x["exit_k"] == 39 and x["reason"] == 2, "horizon: sold at the close of k 39")
# add-on: R = 10 (stop 90). k 0 close 115 = +1.5R and high 116 > every earlier high -> add at the open of k 1 (116): units 10/16
b = HB + [(100, 116, 99, 115), (116, 120, 115, 119)] + flat(38, 119) + [(119, 120, 118, 119)]
x = run1(b, 100, 90, 2.0, "X3", add=True)
check(x["add_k"] == 1 and close(x["units_added"], 10 / 16) and close(x["add_px"], 116), "A1 add at the next open, same rupee risk to the first entry")
pnl = (119 - 100) + 10 / 16 * (119 - 116); check(close(x["gross_R"], pnl / 10) and close(x["net_R"], (pnl - 0.004 * (100 + 10 / 16 * 116)) / 10), "A1 P&L and cost per lot")
b = HB + [(100, 116, 99, 114.99), (116, 120, 115, 119)] + flat(40, 119)
x = run1(b, 100, 90, 2.0, "X3", add=True); check(x["add_k"] == 2, "A1 k 0 close +1.499R: no signal; k 1 close 119 on a new high signals, add at the open of k 2")
b = HB + [(100, 116, 99, 115), (109.9, 112, 109, 111)] + flat(40, 111)
x = run1(b, 100, 90, 2.0, "X3", add=True); check(x["add_k"] == -1 and close(x["units_added"], 0), "A1 next open under +1R (109.9): cancelled")
b = HB + [(100, 116, 99, 115), (110, 112, 109, 111)] + [(111, 130, 110, 125)] + flat(40, 125)
x = run1(b, 100, 90, 2.0, "X3", add=True); check(x["add_k"] == 1 and close(x["units_added"], 1.0), "A1 open exactly +1R: add of one unit; no second add later")
b = HB + [(100, 116, 99, 115), (116, 117, 99, 105)] + flat(40, 105)
x = run1(b, 100, 90, 2.0, "X3", add=True); check(x["exit_k"] == 1 and close(x["exit_px"], 100.0), "A1 stop moved to the first entry (low 99 on the add bar: out at 100)")
x = run1(b, 100, 90, 2.0, "X3", add=False); check(x["exit_k"] != 1, "A0 same path: no stop at 100")
# optimistic bound: fill bar low under the stop, close above the entry -> survives
b = HB + [(99, 103, 88, 102)] + flat(40, 102)
check(run1(b, 100.1, 90, 2.0, "X2")["exit_k"] == 0 and run1(b, 100.1, 90, 2.0, "X2", opt=True)["exit_k"] != 0, "fill-day bounds: pessimistic stopped, optimistic survives")

# ================================================================== vectorised walk = plain loop; X1 = asym_core.realized
rs = np.random.default_rng(7); n = 400; Wn = LB + H
px = 100 * np.cumprod(1 + rs.normal(0.002, 0.035, (n, Wn)) + np.where(rs.uniform(size=(n, Wn)) < 0.04, rs.normal(0, 0.08, (n, Wn)), 0), axis=1)
o = px * (1 + rs.normal(0, 0.012, (n, Wn))); hi = np.maximum(o, px) * (1 + rs.uniform(0, 0.03, (n, Wn))); lo = np.minimum(o, px) * (1 - rs.uniform(0, 0.03, (n, Wn)))
miss = rs.uniform(size=(n, Wn)) < 0.03; miss[:, LB] = False
for M in (o, hi, lo, px): M[miss] = np.nan
Wd = {"O": o, "H": hi, "L": lo, "C": px}
entry = o[:, LB].copy(); stop = entry * (1 - rs.uniform(0.02, 0.15, n)); adr = rs.uniform(1.5, 8, n)
bad = 0; tot = 0
for ex in W.EXITS:
    for add in (False, True):
        for free in (0, 3):
            v = W.walk(Wd, entry, stop, adr, ex, add=add, free=free)
            for i in range(n):
                rf = walk_ref(o[i], hi[i], lo[i], px[i], entry[i], stop[i], adr[i], ex, add, free)
                tot += 1; bad += not (close(rf["gross_R"], v["gross_R"][i], 1e-7) and rf["exit_k"] == v["exit_k"][i] and close(rf["net_R"], v["net_R"][i], 1e-7))
check(bad == 0, f"vectorised walk = plain loop on {tot} random trades ({bad} differ)")
Pf = type("P", (), {})(); Pf.AO, Pf.AH, Pf.AL, Pf.AC = o.T, hi.T, lo.T, px.T; Pf.T, Pf.N = Wn, n
v = W.walk(Wd, entry, stop, adr, "X1")
ref = np.array([A.realized(Pf, i, LB, entry[i], stop[i], "HALF3_TRAIL") for i in range(n)], float)
check(np.allclose(ref, v["gross_R"], atol=1e-9), "X1 (S1 / S2: stop from the start) = asym_core.realized HALF3_TRAIL on 400 random trades")
sim = A.simulate(Pf, np.arange(n), LB, entry, stop, exits=("HALF3_TRAIL",))
check(np.allclose(sim["gross"]["HALF3_TRAIL"], v["gross_R"], atol=1e-9), "X1 = asym_core.simulate")

# ================================================================== no look-ahead
diff = 0
for ex in W.EXITS:
    for add in (False, True):
        base = W.walk(Wd, entry, stop, adr, ex, add=add, free=3)
        for kcut in (0, 3, 6, 15, 30):
            o2, h2, l2, c2 = (M.copy() for M in (o, hi, lo, px)); b0 = LB + kcut + 1
            sh = rs.uniform(0.5, 1.6, (n, Wn - b0))
            for M in (o2, h2, l2, c2): M[:, b0:] = M[:, b0:] * sh
            h2[:, b0:] = np.fmax(h2[:, b0:], np.fmax(o2[:, b0:], c2[:, b0:])); l2[:, b0:] = np.fmin(l2[:, b0:], np.fmin(o2[:, b0:], c2[:, b0:]))
            alt = W.walk({"O": o2, "H": h2, "L": l2, "C": c2}, entry, stop, adr, ex, add=add, free=3)
            for i in range(n):
                for key in ("exit_k", "add_k", "half_k"):
                    a_, b_ = base[key][i], alt[key][i]
                    if (0 <= a_ <= kcut or 0 <= b_ <= kcut) and a_ != b_: diff += 1
                if 0 <= base["exit_k"][i] <= kcut and not close(base["exit_px"][i], alt["exit_px"][i]): diff += 1
                # an exit decided on the close of kcut executes at the open of kcut+1 in both
                if base["exit_k"][i] == kcut + 1 and base["reason"][i] == 1 and not (alt["exit_k"][i] == kcut + 1 and alt["reason"][i] == 1): diff += 1
check(diff == 0, "walk: bars after k change no exit, half sale or add decided on or before k")
# entries E3 / E4: bars after s change no decision made on or before s
T = 90; t = 40; P = FP(np.stack([o[:3, :T].T, hi[:3, :T].T, lo[:3, :T].T, px[:3, :T].T], axis=2)); P.AC = np.where(np.isfinite(P.AC), P.AC, 100.0)
P.AO = np.where(np.isfinite(P.AO), P.AO, P.AC); P.AH = np.fmax(np.where(np.isfinite(P.AH), P.AH, P.AC), P.AO); P.AL = np.fmin(np.where(np.isfinite(P.AL), P.AL, P.AC), P.AO)
P.RET = np.vstack([np.full((1, 3), np.nan), P.AC[1:] / P.AC[:-1] - 1]); P.V = rs.uniform(50, 300, (T, 3)); P.rng = (P.AH / P.AL - 1) * 100
ADR = W.adr_all(P); VX = W.volx_all(P); M10 = K.moving_average(P.AC, 10, 10); M20 = K.moving_average(P.AC, 20, 20)
dd = 0
for s in range(t, t + 11):
    e3 = W.entry_e3(P, t, [0, 1, 2], ADR, VX); e4 = W.entry_e4(P, t, [0, 1, 2], ADR, M10, M20)
    Q = FP(np.stack([P.AO, P.AH, P.AL, P.AC], axis=2)); Q.V = P.V.copy(); Q.RET = P.RET.copy()
    Q.RET[s + 1:] = rs.uniform(-0.1, 0.1, Q.RET[s + 1:].shape); Q.V[s + 1:] = rs.uniform(10, 900, Q.V[s + 1:].shape); Q.AC[s + 1:] *= rs.uniform(0.8, 1.2, Q.AC[s + 1:].shape)
    Q.rng = P.rng.copy(); Q.rng[s + 1:] = rs.uniform(0, 10, Q.rng[s + 1:].shape)
    ADR2 = W.adr_all(Q); VX2 = W.volx_all(Q); M10b = K.moving_average(Q.AC, 10, 10); M20b = K.moving_average(Q.AC, 20, 20)
    e3b = W.entry_e3(Q, t, [0, 1, 2], ADR2, VX2); e4b = W.entry_e4(Q, t, [0, 1, 2], ADR2, M10b, M20b)
    for a_, b_ in ((e3, e3b), (e4, e4b)):
        for i in range(3):
            if (0 <= a_["dec"][i] <= s) or (0 <= b_["dec"][i] <= s): dd += a_["dec"][i] != b_["dec"][i]
check(dd == 0, "E3 / E4: bars after s change no entry decided on or before s")

# ================================================================== account
P = FP([(100, 101, 99, 100)] * 3 + [(100, 101, 99, 100), (100, 131, 99, 130), (130, 131, 120, 125)])
tr = {"j": 0, "d": 3, "entry": 100.0, "r": 10.0, "f": 1.0, "events": [(4, "half", 0.5, 130.0), (5, "exit", 1.0, 120.0)]}
acc = W.Account(P.AC, eq0=150000.0, risk=0.01); res = acc.run({3: [tr]}, 3, 5)
x = res["trades"][0]; sh = 150   # min(1500 / 10, 0.25 x 150000 / 100 = 375) = 150 shares
exp = 75 * 130 * 0.998 + 75 * 120 * 0.998 - 150 * 100 * 1.002
check(close(x["pnl"], exp, 1e-6) and close(res["curve"][-1], 150000 + exp, 1e-6), "account: sizing by risk, half sale, cost per side")
acc = W.Account(P.AC, eq0=150000.0, risk=0.05); res = acc.run({3: [tr]}, 3, 5)
check(res["trades"][0]["pnl"] < 1e9 and close(res["trades"][0]["pnl"], (187 * 130 * 0.998 + 188 * 120 * 0.998 - 375 * 100 * 1.002), 1e-6), "account: 25% cap binds (375 shares)")
trs = [dict(tr, j=k) for k in range(8)]; P2 = FP(np.repeat(np.array([(100, 101, 99, 100)] * 3 + [(100, 101, 99, 100), (100, 131, 99, 130), (130, 131, 120, 125)], float)[:, None, :], 8, axis=1))
res = W.Account(P2.AC, risk=0.001).run({3: trs}, 3, 5); check(len(res["trades"]) == 6, "account: at most 6 open positions")

print(f"test_wave_core: {n_ok} checks passed")
