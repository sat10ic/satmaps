#!/usr/bin/env python3
"""Independent audit of the combined-factor study (14 Nov 2026). Usage: BHAV=<folder> python3 tools/research/combo_audit.py
Re-derives in its own code (plain loops over evenings, arrays over stocks): the stages, the character count, the tape footprint (PP),
the base / right side / contraction, the insider-purchase flag (PI) and the shareholding flag (PS_FII), the first-entry rule, the
20-session outcomes, both controls (every universe stock on the evening; same normal-daily-range band on the evening), the standing
buy-stop and its R. Uses from the builder's side only stalk_core.load_panel / score_day, asym_core.universe, asym_core.realized (one
trade, reference walk), explosion_core's EXPLOSION event (the stop floor / ceiling are re-coded here) and, for the account check, asym_portfolio's audited engine
and combo_core (only to rebuild the builder's lane membership and compare it with mine).
Prints claimed vs recomputed and PASS / FAIL. Tolerances: counts exact, rates 0.05 percentage points, lifts 0.03x, R 0.005R."""
import json, sys, time, warnings
from collections import Counter, defaultdict
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "web" / "tools")); sys.path.insert(0, str(ROOT / "tools" / "research"))
from stalk_core import load_panel, score_day, DATA, PUB
import asym_core as A
warnings.simplefilter("ignore", RuntimeWarning)
np.seterr(all="ignore")
J = json.loads((DATA / "combo_factors.json").read_text())
FEEDS = DATA / "feeds"
FAILS, ROWS = [], []


def chk(name, claimed, mine, kind):
    tol = {"count": 0, "rate": 0.05, "R": 0.005, "lift": 0.03}[kind]
    ok = claimed is not None and mine is not None and np.isfinite(mine) and abs(float(claimed) - float(mine)) <= tol + 1e-9
    if not ok: FAILS.append(name)
    ROWS.append((name, claimed, mine, ok))
    print(f"  {'PASS' if ok else 'FAIL'}  {name:72s} claimed {claimed!s:>10}  mine {mine if mine is None else round(float(mine), 4)!s:>10}")


def boot_mean(xs, block=10, n=2000, seed=7):
    """my own 10-session block bootstrap of a mean over an ordered series"""
    xs = np.asarray([x for x in xs if np.isfinite(x)], float); D = xs.size
    if D < 2 * block: return (float(xs.mean()) if D else np.nan, np.nan, np.nan)
    rng = np.random.default_rng(seed); nb = -(-D // block); ms = np.empty(n)
    for g in range(n):
        st = rng.integers(0, D - block + 1, size=nb); ix = np.concatenate([np.arange(s, s + block) for s in st])[:D]; ms[g] = xs[ix].mean()
    return float(xs.mean()), float(np.percentile(ms, 5)), float(np.percentile(ms, 95))


def boot_ratio(h, e, block=10, n=2000, seed=7):
    h, e = np.asarray(h, float), np.asarray(e, float); D = h.size
    if D < 2 * block or e.sum() <= 0: return (np.nan, np.nan, np.nan)
    rng = np.random.default_rng(seed); nb = -(-D // block); L = np.empty(n)
    for g in range(n):
        st = rng.integers(0, D - block + 1, size=nb); ix = np.concatenate([np.arange(s, s + block) for s in st])[:D]; L[g] = h[ix].sum() / e[ix].sum()
    return float(h.sum() / e.sum()), float(np.nanpercentile(L, 5)), float(np.nanpercentile(L, 95))


t00 = time.time()
P = load_panel(); T, N = P.T, P.N; dates = list(P.dates); syms = list(P.syms)
AO, AH, AL, AC, C, RET, V, TO, DQ, NT = P.AO, P.AH, P.AL, P.AC, P.C, P.RET, P.V, P.TO, P.DQ, P.NT
print(f"panel {T}x{N} {dates[0]}..{dates[-1]} ({time.time()-t00:.0f}s)")

# ---------------------------------------------------------------- universe per evening (asym_core.universe + raw close Rs 20)
U = np.zeros((T, N), bool); ADR = np.full((T, N), np.nan); STATE = {}
for t in range(149, T):
    S = score_day(P, t)
    if S is None: continue
    U[t] = A.universe(P, t, S) & (C[t] >= 20); ADR[t] = S["adr"]; STATE[t] = S["state"]
print(f"universe: {len(STATE)} evenings ({time.time()-t00:.0f}s)")
T0 = 189                                                    # first stage evening
EVD = [t for t in range(T0 + 20, T - 20) if t in STATE]      # event evenings with a full 20-session window
ST_DAYS = [t for t in range(T0, T - 20) if t in STATE]
CAP = T - 1 - 39 - 10                                       # buy-stop signal evenings with 40 sessions after a fill on t+10

# ---------------------------------------------------------------- 1. stage (own loops)
M = np.full((T, N), np.nan)
for t in range(149, T):
    w = AC[t - 149:t + 1]; n = np.isfinite(w).sum(0)
    M[t] = np.where(n >= 135, np.nansum(w, 0) / np.maximum(n, 1), np.nan)
slope = np.full((T, N), np.nan); slope[40:] = M[40:] / M[:-40] - 1
near = np.isfinite(M) & np.isfinite(AC) & (np.abs(AC / M - 1) <= 0.08)
stage = np.full((T, N), -1)
first_m = np.full(N, -1); last_le = np.full(N, -1)
for t in range(149, T):
    mf = np.isfinite(M[t])
    first_m[~mf] = -1; last_le[~mf] = -1
    first_m[mf & (first_m < 0)] = t
    le = mf & np.isfinite(AC[t]) & (AC[t] <= M[t]); last_le[le] = t
    if t < T0: continue
    since = np.where(last_le >= 0, t - last_le, t - first_m + 1); censored = last_le < 0
    n40 = near[t - 39:t + 1].sum(0)
    sl, c, m = slope[t], AC[t], M[t]
    defined = mf & np.isfinite(sl) & np.isfinite(c)
    for j in np.where(defined)[0]:
        if abs(sl[j]) <= 0.02 and n40[j] >= 30: stage[t, j] = 0
        elif c[j] > m[j] and sl[j] > 0:
            if since[j] > 60: stage[t, j] = 2
            elif not censored[j]: stage[t, j] = 1
            else: stage[t, j] = -1
        elif c[j] < m[j] and sl[j] < -0.02: stage[t, j] = 4
        else: stage[t, j] = 3
print(f"stages done ({time.time()-t00:.0f}s)")
print("1. STAGES")
ud = sum(int(U[t].sum()) for t in ST_DAYS)
cnt = Counter()
for t in ST_DAYS: cnt.update(stage[t][U[t]].tolist())
chk("universe stock-days 189..455", 244990, ud, "count"); chk("stock-days S1", 27600, cnt[0], "count")
for i, (nm, cl) in enumerate((("S1", 11.27), ("S2E", 15.02), ("S2L", 18.89), ("S3", 22.42), ("S4", 24.90))):
    chk(f"share {nm} %", J["factors"]["stage_share_of_universe_stock_days_pct"][nm], 100 * cnt[i] / ud, "rate")
chk("share undefined %", J["factors"]["stage_share_of_universe_stock_days_pct"]["undefined"], 100 * cnt[-1] / ud, "rate")
chk("first stage evening index / count of stage evenings 189..455", 267, len(ST_DAYS), "count")

# ---------------------------------------------------------------- 2. character, PP, ADR, base family, tightness (own)
big10 = np.isfinite(RET) & np.isfinite(C) & (RET * 100 >= 10)
cb = np.vstack([np.zeros((1, N)), np.cumsum(big10, 0)])
lDQ = np.log(np.where(DQ > 0, DQ, np.nan)); Z = np.full((T, N), np.nan)
for u in range(20, T):
    w = lDQ[u - 20:u]; Z[u] = (lDQ[u] - np.nanmean(w, 0)) / np.nanstd(w, 0)
heavy_up = (Z > 1) & (RET > 0)
okdv = np.isfinite(DQ) & np.isfinite(V) & (V > 0); DQ0 = np.where(okdv, DQ, 0.0); V0 = np.where(okdv, V, 0.0)
TK = TO * 1e5 / NT
F = {k: np.zeros((T, N), bool) for k in ("STAGE12", "STAGE_ANY", "C3", "RESTING", "C3R", "PP", "ADR4", "BASE", "RHS", "VCP2", "TIGHT3")}
for t in range(T0, T):
    if t not in STATE: continue
    u = U[t]; st = stage[t]
    n10 = cb[t + 1] - cb[max(0, t - 249)]; rest = (cb[t + 1] - cb[max(0, t - 4)]) == 0
    acc = heavy_up[t - 9:t + 1].sum(0) >= 3
    s20 = DQ0[t - 19:t + 1].sum(0) / V0[t - 19:t + 1].sum(0); s60 = DQ0[t - 79:t - 19].sum(0) / V0[t - 79:t - 19].sum(0)
    ds = np.isfinite(s20) & np.isfinite(s60) & (s20 - s60 >= 0.05 - 1e-12)
    tk = np.nanmedian(TK[t - 4:t + 1], 0) / np.nanmedian(TK[t - 59:t - 4], 0); tkb = np.isfinite(tk) & (tk >= 1.25)
    pp = (acc.astype(int) + ds + tkb) >= 2
    adr = ADR[t]
    # base: H over t-119..t (latest print), L0 = lowest low from h on (latest print), advance = lowest low of h-60..h-1 <= 0.75 H
    lo = t - 119; Wh = np.where(np.isfinite(AH[lo:t + 1]), AH[lo:t + 1], -np.inf); H = Wh.max(0)
    h = np.full(N, -1); L0 = np.full(N, np.nan); l0 = np.full(N, -1); pre = np.full(N, np.nan)
    for j in np.where(u & np.isfinite(H) & (H > -np.inf))[0]:
        hh = lo + max(k for k in range(120) if Wh[k, j] == H[j]); h[j] = hh
        seg = AL[hh:t + 1, j]
        if np.isfinite(seg).any():
            mn = np.nanmin(seg); L0[j] = mn; l0[j] = hh + max(k for k in range(seg.size) if seg[k] == mn)
        pseg = AL[hh - 60:hh, j]
        if np.isfinite(pseg).any(): pre[j] = np.nanmin(pseg)
    Hf = np.where(np.isfinite(H) & (H > -np.inf), H, np.nan); c = AC[t]; age = t - h; depth = (Hf - L0) / Hf
    base = u & np.isfinite(Hf) & np.isfinite(L0) & np.isfinite(c) & (h >= 0) & (age >= 15) & (age <= 120) & (c <= Hf) & (depth >= 0.08 - 1e-12) & \
        (depth <= 0.40 + 1e-12) & np.isfinite(pre) & (pre <= 0.75 * Hf + 1e-12)
    rhs = np.zeros(N, bool); vcp2 = np.zeros(N, bool)
    ma20 = np.nanmean(AC[t - 19:t + 1], 0); ma20b = np.nanmean(AC[t - 24:t - 4], 0); ma50 = np.nanmean(AC[t - 49:t + 1], 0)
    for j in np.where(base)[0]:
        upv = dnv = 0.0
        for d in range(l0[j] + 1, t + 1):
            vv = V[d, j] if np.isfinite(V[d, j]) else 0.0
            if RET[d, j] > 0: upv += vv
            elif RET[d, j] < 0: dnv += vv
        rhs[j] = (t - l0[j] >= 5) and (c[j] >= L0[j] + 0.6 * (Hf[j] - L0[j]) - 1e-12) and c[j] > ma20[j] and c[j] > ma50[j] and ma20[j] > ma20b[j] and upv > dnv
        if age[j] >= 30:
            r2 = np.nanmax(AH[t - 19:t - 9, j]) / np.nanmin(AL[t - 19:t - 9, j]) - 1; r3 = np.nanmax(AH[t - 9:t + 1, j]) / np.nanmin(AL[t - 9:t + 1, j]) - 1
            bv = np.nanmean(V[h[j]:t + 1, j]); v10 = np.nanmean(V[t - 9:t + 1, j])
            vcp2[j] = (r3 <= 0.75 * r2 + 1e-12) and (v10 < 0.8 * bv) and (c[j] >= L0[j] + 0.5 * (Hf[j] - L0[j]) - 1e-12)
    coil = (np.nanmax(AH[t - 2:t + 1], 0) / np.nanmin(AL[t - 2:t + 1], 0) - 1) * 100 / adr
    F["STAGE12"][t] = u & ((st == 0) | (st == 1)); F["STAGE_ANY"][t] = u & (st >= 0) & (st <= 2)
    F["C3"][t] = u & (n10 >= 3); F["RESTING"][t] = u & rest; F["C3R"][t] = F["C3"][t] & rest; F["PP"][t] = u & pp
    F["ADR4"][t] = u & np.isfinite(adr) & (adr >= 4); F["BASE"][t] = base; F["RHS"][t] = rhs; F["VCP2"][t] = vcp2
    F["TIGHT3"][t] = u & np.isfinite(coil) & (coil < 1)
print(f"factors done ({time.time()-t00:.0f}s)")


def first_entry(mem, fr, gap=20):
    out = np.zeros((T, N), bool)
    for t in range(max(fr + gap, gap), T):
        out[t] = mem[t] & ~mem[t - gap:t].any(0)
    return out


# ---------------------------------------------------------------- outcomes and controls
X20 = np.zeros((T, N)); FALL = np.zeros((T, N))
import explosion_core as XC
_ev = XC.events(P); EXPL = _ev["expl"] & _ev["valid"]          # the audited EXPLOSION event
for t in range(T0, T - 20):
    X20[t] = EXPL[t + 1:t + 21].any(0); FALL[t] = np.nanmin(AC[t + 1:t + 21], 0) <= 0.85 * AC[t]
EDG = (2, 3, 4, 5, 6.5, 9)
BAND = np.where(np.isfinite(ADR), np.digitize(ADR, EDG), -1)
CP, CM = {}, {}
for o, Y in (("x20", X20), ("fall20", FALL)):
    cp = np.full(T, np.nan); cm = np.full((T, 7), np.nan)
    for t in ST_DAYS:
        u = U[t]; cp[t] = Y[t][u].mean()
        for b in range(7):
            m = u & (BAND[t] == b)
            if m.sum() >= 3: cm[t, b] = Y[t][m].mean()
    CP[o], CM[o] = cp, cm


def lifts(EV, days, o="x20", Y=None):
    Y = {"x20": X20, "fall20": FALL}[o]
    dpos = {t: i for i, t in enumerate(days)}; hp = np.zeros(len(days)); ep = np.zeros(len(days)); hm = np.zeros(len(days)); em = np.zeros(len(days)); n = 0
    for t in days:
        for j in np.where(EV[t])[0]:
            n += 1; i = dpos[t]; y = Y[t, j]; hp[i] += y; ep[i] += CP[o][t]
            b = BAND[t, j]
            if b >= 0 and np.isfinite(CM[o][t, b]): hm[i] += y; em[i] += CM[o][t, b]
    return {"n": n, "hits": hp.sum(), "exp": ep.sum(), "plain": boot_ratio(hp, ep), "matched": boot_ratio(hm, em)}


# ---------------------------------------------------------------- standing buy-stop (own) and R
class Patched:
    def __init__(s): s.AO, s.AL, s.AH, s.AC = AO.copy(), AL.copy(), AH, AC


PO = Patched()


def order(t, j, look=5, valid=10):
    a = ADR[t, j]; trig = np.nanmax(AH[t - 19:t + 1, j]) * 1.001
    if not (np.isfinite(a) and np.isfinite(trig)): return None
    for d in range(t + 1, min(T, t + valid + 1)):
        st = np.nanmin(AL[d - look:d, j])
        if not np.isfinite(st): continue
        risk = (trig - st) / trig * 100
        if risk < 0.5 * a: st = trig * (1 - 0.5 * a / 100); risk = 0.5 * a
        if risk > 2.5 * a or not st < trig: continue
        o, hh, ll, cc = AO[d, j], AH[d, j], AL[d, j], AC[d, j]
        if np.isfinite(o) and np.isfinite(hh) and np.isfinite(cc) and hh >= trig and hh > ll:
            return d, max(trig, o), st
    return "expired"


def trade(t, j):
    o = order(t, j)
    if o is None or o == "expired": return None
    d, en, st = o; r = en - st; cost = 0.004 * en / r
    gp = A.realized(P, j, d, en, st, "HALF3_TRAIL", fill="open")
    l, cc, op = AL[d, j], AC[d, j], AO[d, j]
    if l <= st and cc >= en:                                   # optimistic bound: the entry-day low (and an open under the stop) ignored
        PO.AL[d, j] = np.nextafter(st, np.inf)
        if op <= st: PO.AO[d, j] = en
        go = A.realized(PO, j, d, en, st, "HALF3_TRAIL", fill="open"); PO.AL[d, j] = l; PO.AO[d, j] = op
    else: go = gp
    return {"t": t, "j": j, "d": d, "entry": en, "stop": st, "gross_p": gp, "net_p": gp - cost, "net_o": go - cost, "risk": r / en * 100}


CTRL_R = {}                                                  # (t) -> list of (band, net_p) for every universe stock's order
def control_r(t):
    if t not in CTRL_R:
        CTRL_R[t] = [(BAND[t, j], tr["net_p"]) for j in np.where(U[t])[0] for tr in [trade(t, j)] if tr is not None]
    return CTRL_R[t]


def rblock(EV, days, matched=False):
    trs = [tr for t in days if t <= CAP for j in np.where(EV[t])[0] for tr in [trade(t, j)] if tr is not None]
    orders = sum(int(EV[t].sum()) for t in days if t <= CAP)
    if not trs: return {"orders": orders, "fills": 0}
    x = np.array([z["net_p"] for z in trs]); xo = np.array([z["net_o"] for z in trs]); tt = np.array([z["t"] for z in trs]); jj = np.array([z["j"] for z in trs])
    g = np.array([z["gross_p"] for z in trs])
    per = defaultdict(float)
    for z in trs: per[z["j"]] += z["gross_p"]
    top5 = sorted(per, key=per.get, reverse=True)[:5]; keep = ~np.isin(jj, top5)
    ud = sorted(set(tt.tolist())); own = [x[tt == t].mean() for t in ud]
    out = {"orders": orders, "fills": len(trs), "net": x.mean(), "net_o": xo.mean(), "net_wo5": x[keep].mean(), "per_day": boot_mean(own), "days": len(ud),
           "risk_med": float(np.median([z["risk"] for z in trs])), "top5": [syms[j] for j in top5], "top5_gross": sum(per[j] for j in top5), "gross": g.sum(), "trs": trs}
    if matched:
        exs = []
        for t in ud:
            cr = control_r(t); vals = []
            for z in [z for z in trs if z["t"] == t]:
                b = BAND[t, z["j"]]; cc_ = [v for bb, v in cr if bb == b]
                if b >= 0 and len(cc_) >= 3: vals.append(z["net_p"] - np.mean(cc_))
            if vals: exs.append(np.mean(vals))
        out["excess_matched_day"] = boot_mean(exs)
    return out


# ---------------------------------------------------------------- 2. OWNER_COMBO and C3R
print("2. OWNER_COMBO / C3R (first entry)")
OC = F["STAGE12"] & F["C3R"] & F["PP"]; EV_OC = first_entry(OC, T0); EV_C3R = first_entry(F["C3R"], T0)
lo_ = lifts(EV_OC, EVD); chk("OWNER_COMBO events", 207, lo_["n"], "count"); chk("OWNER_COMBO X20 hits", 42, lo_["hits"], "count")
chk("OWNER_COMBO X20 expected", 16.404, lo_["exp"], "R"); chk("OWNER_COMBO X20 lift plain", 2.56, lo_["plain"][0], "lift"); chk("OWNER_COMBO X20 lift same-vol", 1.37, lo_["matched"][0], "lift")
lf = lifts(EV_OC, EVD, "fall20"); chk("OWNER_COMBO FALL20 lift plain", 2.15, lf["plain"][0], "lift"); chk("OWNER_COMBO FALL20 lift same-vol", 1.31, lf["matched"][0], "lift")
print(f"     my ranges: X20 plain {lo_['plain'][1]:.2f}-{lo_['plain'][2]:.2f}, same-vol {lo_['matched'][1]:.2f}-{lo_['matched'][2]:.2f}")
lc = lifts(EV_C3R, EVD); chk("C3R events", 440, lc["n"], "count"); chk("C3R X20 lift plain", 2.60, lc["plain"][0], "lift"); chk("C3R X20 lift same-vol", 1.22, lc["matched"][0], "lift")
print(f"     C3R ranges: plain {lc['plain'][1]:.2f}-{lc['plain'][2]:.2f}; OWNER_COMBO beats C3R plain? lo {lo_['plain'][1]:.2f} > {lc['plain'][0]:.2f}: {lo_['plain'][1] > lc['plain'][0]}")
# fairness of the band match: pool ADR vs its matched control's ADR
pa, ca, nn_h, nn_e = [], [], 0.0, 0.0
for t in EVD:
    for j in np.where(EV_OC[t])[0]:
        b = BAND[t, j]; m = U[t] & (BAND[t] == b); pa.append(ADR[t, j]); ca.append(np.nanmedian(ADR[t][m]))
        # finer control: the 20 universe stocks with the nearest normal daily range that evening (stock itself excluded)
        cand = np.where(U[t] & np.isfinite(ADR[t]))[0]; cand = cand[cand != j]; near20 = cand[np.argsort(np.abs(ADR[t, cand] - ADR[t, j]))[:20]]
        nn_h += X20[t, j]; nn_e += X20[t, near20].mean()
print(f"     same-vol control check: pool median normal day {np.median(pa):.2f}% vs its band-mates' median {np.median(ca):.2f}%; "
      f"pool above its band median in {100*np.mean(np.array(pa) > np.array(ca)):.0f}% of events; X20 lift vs 20 nearest-ADR stocks {nn_h/nn_e:.2f}x")
fl_oc = sum(1 for t in EVD for j in np.where(EV_OC[t])[0] if not U[t - 20:t, j].all())
print(f"     OWNER_COMBO events whose stock was out of the universe on some of the 20 evenings before (entry by universe re-entry possible): {fl_oc} of {lo_['n']}")
MATCH = {"pool_adr_med": float(np.median(pa)), "ctrl_adr_med": float(np.median(ca)), "share_above": float(np.mean(np.array(pa) > np.array(ca))), "nn20_lift": nn_h / nn_e}

# ---------------------------------------------------------------- 3. OWNER_COMBO buy-stop
print("3. OWNER_COMBO buy-stop")
rb = rblock(EV_OC, EVD, matched=False)
chk("OWNER_COMBO orders", 195, rb["orders"], "count"); chk("OWNER_COMBO fills", 94, rb["fills"], "count"); chk("OWNER_COMBO fill share %", 48.2, 100 * rb["fills"] / rb["orders"], "rate")
chk("OWNER_COMBO net R / trade pess", 0.034, rb["net"], "R"); chk("OWNER_COMBO net R / trade opt", 0.034, rb["net_o"], "R"); chk("OWNER_COMBO net R w/o top5", -0.175, rb["net_wo5"], "R")
chk("OWNER_COMBO net R / day", -0.018, rb["per_day"][0], "R"); chk("OWNER_COMBO median stop %", 10.1, rb["risk_med"], "rate")
print(f"     my R/day range {rb['per_day'][1]:+.3f} to {rb['per_day'][2]:+.3f}; top5 {rb['top5']} {rb['top5_gross']:.1f} of {rb['gross']:.1f} gross R")

# ---------------------------------------------------------------- 4. dose-response
print("4. dose-response (first entry at exactly k)")
CNT = sum(F[k].astype(int) for k in ("STAGE_ANY", "ADR4", "C3", "PP", "BASE", "RHS", "VCP2"))
cl_p = {0: 0.80, 1: 1.14, 2: 1.31, 3: 1.61, 4: 2.22, 5: 2.25, 6: 2.35}; cl_m = {0: 1.22, 1: 1.18, 2: 1.05, 3: 1.06, 4: 1.36, 5: 1.34, 6: 1.33}
cl_n = {0: 1282, 1: 2205, 2: 2498, 3: 1788, 4: 996, 5: 340, 6: 80}; cl_f = {0: 0.82, 1: 1.02, 2: 1.18, 3: 1.56, 4: 1.59, 5: 1.69, 6: 1.39}
UD = np.zeros((T, N), bool)
for t in STATE:
    if t >= T0: UD[t] = U[t]
DOSE = {}
for k in range(7):
    ek = first_entry(UD & (CNT == k), T0); a = lifts(ek, EVD); b = lifts(ek, EVD, "fall20"); DOSE[k] = (a, b)
    chk(f"k={k} events", cl_n[k], a["n"], "count"); chk(f"k={k} X20 lift plain", cl_p[k], a["plain"][0], "lift"); chk(f"k={k} X20 lift same-vol", cl_m[k], a["matched"][0], "lift")
    chk(f"k={k} FALL20 lift plain", cl_f[k], b["plain"][0], "lift")

# ---------------------------------------------------------------- 5. VCP2 and TIGHT3
print("5. VCP2 vs TIGHT3")
ev2 = first_entry(F["VCP2"], T0); a = lifts(ev2, EVD); b = lifts(ev2, EVD, "fall20")
chk("VCP2 events", 288, a["n"], "count"); chk("VCP2 X20 lift plain", 1.66, a["plain"][0], "lift"); chk("VCP2 X20 lift same-vol", 1.50, a["matched"][0], "lift"); chk("VCP2 FALL20 lift plain", 0.82, b["plain"][0], "lift")
evt = first_entry(F["TIGHT3"], T0); a = lifts(evt, EVD); chk("TIGHT3 X20 lift plain", 0.97, a["plain"][0], "lift"); chk("TIGHT3 X20 lift same-vol", 0.85, a["matched"][0], "lift")

# ---------------------------------------------------------------- 6. PI
print("6. PI (insider / promoter market purchases)")
ins = [json.loads(l) for l in open(FEEDS / "insider.jsonl", encoding="utf-8")]
mp = [r for r in ins if r.get("mode") == "Market Purchase"]
print("     'Market Purchase' rows by acq_disp / security_type:", dict(Counter((r.get("acq_disp"), str(r.get("security_type"))) for r in mp)))
buys = [r for r in ins if r.get("acq_disp") == "ACQ" and r.get("mode") == "Market Purchase" and str(r.get("security_type", "")).startswith("Equity")]
print(f"     used: {len(buys)} rows, {len({r['symbol'] for r in buys})} symbols; promoter rows {sum(1 for r in buys if r.get('is_promoter'))}; "
      f"person_category: {dict(Counter(r.get('person_category') for r in buys).most_common(6))}")
idx = {s: j for j, s in enumerate(syms)}
import bisect
def sess(d):
    k = bisect.bisect_left(dates, d[:10]); return k if k < T else None
MON = {m: f"{i+1:02d}" for i, m in enumerate(("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"))}
def fat(r):
    s = r.get("filed_at") or ""
    try: return f"{s[7:11]}-{MON[s[3:6]]}-{s[0:2]}", s[12:17]
    except Exception: return None, None
mism = sum(1 for r in buys if fat(r)[0] and fat(r)[0] != r["filed_date"]); late = [r for r in buys if fat(r)[1] and fat(r)[1] >= "15:30"]
print(f"     filed_at date != filed_date: {mism}; filed at or after 15:30: {len(late)} of {len(buys)} ({100*len(late)/len(buys):.0f}%); no time: {sum(1 for r in buys if not fat(r)[1])}")
i0 = sess(min(r["filed_date"] for r in ins)); PI_FROM = i0 + 59


def pi_member(shift_late):
    hits = np.zeros((T, N), bool); trig = defaultdict(list)
    for r in buys:
        j = idx.get(r["symbol"])
        if j is None: continue
        k = sess(r["filed_date"])
        if k is None: continue
        if shift_late:
            d_, hm = fat(r)
            if hm is None or hm >= "15:30":
                if dates[k] == r["filed_date"]: k += 1
                if k >= T: continue
        hits[k, j] = True; trig[(k, j)].append(r)
    mem = np.zeros((T, N), bool)
    for t in range(T):
        mem[t] = hits[max(0, t - 59):t + 1].any(0)
    mem &= U; mem[:PI_FROM] = False
    return mem, trig, hits


PI, TRIG, HITS = pi_member(False); EV_PI = first_entry(PI, PI_FROM); DPI = [t for t in EVD if t >= PI_FROM + 20]
a = lifts(EV_PI, DPI); b = lifts(EV_PI, DPI, "fall20")
chk("PI events", 123, a["n"], "count"); chk("PI X20 lift plain", 2.79, a["plain"][0], "lift"); chk("PI X20 lift same-vol", 1.80, a["matched"][0], "lift"); chk("PI FALL20 lift plain", 0.85, b["plain"][0], "lift")
print(f"     PI window {dates[DPI[0]]}..{dates[DPI[-1]]}; same-vol range {a['matched'][1]:.2f}-{a['matched'][2]:.2f}")
rpi = rblock(EV_PI, DPI, matched=True)
chk("PI fills", 47, rpi["fills"], "count"); chk("PI net R / trade", 0.374, rpi["net"], "R"); chk("PI net R / day", 0.673, rpi["per_day"][0], "R")
chk("PI net R / trade w/o top5", 0.048, rpi["net_wo5"], "R"); chk("PI top5 gross R (JSON 15.8565)", 15.8565, rpi["top5_gross"], "R"); chk("PI gross R (JSON 19.7085)", 19.7085, rpi["gross"], "R")
print(f"     (e) my bootstrap R/day {rpi['per_day'][0]:+.3f} ({rpi['per_day'][1]:+.3f} to {rpi['per_day'][2]:+.3f}) over {rpi['days']} days; excess same-vol/day "
      f"{rpi['excess_matched_day'][0]:+.3f} ({rpi['excess_matched_day'][1]:+.3f} to {rpi['excess_matched_day'][2]:+.3f}); top5 {rpi['top5']}")
# (a) late filings shifted to the next session
PIs, TRIGs, _ = pi_member(True); EVs = first_entry(PIs, PI_FROM); a2 = lifts(EVs, DPI); r2 = rblock(EVs, DPI)
late_ev = sum(1 for t in DPI for j in np.where(EV_PI[t])[0] if all((fat(r)[1] or "99") >= "15:30" for r in TRIG.get((t, j), [])) and TRIG.get((t, j)))
print(f"     (a) events whose triggering filings on the event evening were all stamped 15:30 or later: {late_ev} of {a['n']}")
print(f"     (a) filings from 15:30 moved to the next evening: {a2['n']} events, X20 plain {a2['plain'][0]:.2f}x, same-vol {a2['matched'][0]:.2f}x "
      f"({a2['matched'][1]:.2f}-{a2['matched'][2]:.2f}); buy-stop {r2['fills']} fills, {r2['net']:+.3f} R/trade, {r2['per_day'][0]:+.3f} R/day ({r2['per_day'][1]:+.3f} to {r2['per_day'][2]:+.3f})")
PI_A = (a2, r2)
# event-level detail: triggering filing = latest filing at or before t in the window
evrows = []
for t in DPI:
    for j in np.where(EV_PI[t])[0]:
        rs = [r for k in range(max(0, t - 59), t + 1) for r in TRIG.get((k, j), [])]
        r = max(rs, key=lambda r: r["filed_date"])
        kt = sess(r["trade_to"]) if r.get("trade_to") else None
        if kt is not None and kt > t: kt = t
        ret_tf = AC[t, j] / AC[kt, j] - 1 if kt is not None and np.isfinite(AC[kt, j]) else np.nan
        lag = (np.datetime64(r["filed_date"]) - np.datetime64(r["trade_to"])).astype(int) if r.get("trade_to") else np.nan
        evrows.append({"t": t, "j": j, "prom": any(x.get("is_promoter") for x in rs), "ret": ret_tf, "lag": lag, "x20": X20[t, j], "state": STATE[t], "mon": dates[t][:7],
                       "fresh": t - sess(r["filed_date"])})
prom = sum(e["prom"] for e in evrows)
print(f"     (b) events with a promoter among the filings: {prom} of {len(evrows)}; other insiders only: {len(evrows)-prom}")
for flag, lab in ((True, "promoter among the filings"), (False, "other insiders only")):
    sb = np.zeros((T, N), bool)
    for e in evrows:
        if e["prom"] == flag: sb[e["t"], e["j"]] = True
    ab = lifts(sb, DPI); rb_ = rblock(sb, DPI)
    print(f"     (b) {lab}: {ab['n']} events, X20 plain {ab['plain'][0]:.2f}x same-vol {ab['matched'][0]:.2f}x; {rb_['fills']} fills {rb_.get('net', float('nan')):+.3f} R/trade")
fl = sum(1 for e in evrows if not U[e["t"] - 20:e["t"], e["j"]].all())
print(f"     PI events whose stock was out of the universe on some of the 20 evenings before: {fl} of {len(evrows)}")
lags = np.array([e["lag"] for e in evrows], float); rets = np.array([e["ret"] for e in evrows], float)
print(f"     (c) filing lag after trade_to (calendar days): median {np.nanmedian(lags):.0f}, p90 {np.nanpercentile(lags, 90):.0f}, max {np.nanmax(lags):.0f}; "
      f"sessions from filing to event: median {np.median([e['fresh'] for e in evrows]):.0f}")
print(f"     (c) return trade_to -> event evening: median {100*np.nanmedian(rets):+.1f}%, share >= 5% {100*np.nanmean(rets >= 0.05):.0f}%, share >= 10% {100*np.nanmean(rets >= 0.10):.0f}%")
sub = np.zeros((T, N), bool)
for e in evrows:
    if np.isfinite(e["ret"]) and e["ret"] < 0.05: sub[e["t"], e["j"]] = True
a3 = lifts(sub, DPI); r3 = rblock(sub, DPI)
print(f"     (c) events with that return under 5%: {a3['n']}, X20 plain {a3['plain'][0]:.2f}x, same-vol {a3['matched'][0]:.2f}x ({a3['matched'][1]:.2f}-{a3['matched'][2]:.2f}); "
      f"buy-stop {r3['fills']} fills {r3['net']:+.3f} R/trade")
sub2 = np.zeros((T, N), bool)
for e in evrows:
    if np.isfinite(e["ret"]) and e["ret"] >= 0.05: sub2[e["t"], e["j"]] = True
a4 = lifts(sub2, DPI); print(f"     (c) events with that return 5%+: {a4['n']}, X20 plain {a4['plain'][0]:.2f}x, same-vol {a4['matched'][0]:.2f}x")
PI_C = (a3, r3, a4)
print("     (d) by month (events, X20 hits, plain expected) and fills / net R:")
trs_by = defaultdict(list)
for z in rpi["trs"]: trs_by[dates[z["t"]][:7]].append(z["net_p"])
for mth in sorted({e["mon"] for e in evrows}):
    es = [e for e in evrows if e["mon"] == mth]; ex = sum(CP["x20"][e["t"]] for e in es)
    print(f"        {mth}: {len(es)} events, {int(sum(e['x20'] for e in es))} X20 vs {ex:.1f} expected ({sum(e['x20'] for e in es)/ex:.2f}x); fills {len(trs_by[mth])} net {np.mean(trs_by[mth]) if trs_by[mth] else float('nan'):+.3f}")
for s_ in ("rising", "choppy", "falling"):
    es = [e for e in evrows if e["state"] == s_]
    if es:
        ex = sum(CP["x20"][e["t"]] for e in es); zz = [z["net_p"] for z in rpi["trs"] if STATE[z["t"]] == s_]
        print(f"        state {s_}: {len(es)} events, X20 {sum(e['x20'] for e in es)/ex:.2f}x plain; fills {len(zz)} net {np.mean(zz) if zz else float('nan'):+.3f}")
# five best stocks removed (by gross R) from the event set
top5 = {idx[s] for s in rpi["top5"]}; sub5 = EV_PI.copy(); sub5[:, list(top5)] = False
a5 = lifts(sub5, DPI); r5 = rblock(sub5, DPI)
print(f"     (d) without the five best stocks: {a5['n']} events, X20 plain {a5['plain'][0]:.2f}x same-vol {a5['matched'][0]:.2f}x; {r5['fills']} fills {r5['net']:+.3f} R/trade, "
      f"{r5['per_day'][0]:+.3f} R/day ({r5['per_day'][1]:+.3f} to {r5['per_day'][2]:+.3f})")
PI_D = (a5, r5)

# ---------------------------------------------------------------- 7. shareholding PS_FII
print("7. PS_FII (shareholding, supplementary)")
sh = [json.loads(l) for l in open(FEEDS / "shareholding.jsonl", encoding="utf-8")]
print(f"     rows {len(sh)}, symbols {len({r['symbol'] for r in sh})}, quarters {dict(sorted(Counter(r['quarter_end'] for r in sh).items()))}, "
      f"published {min(r['published_at'] for r in sh if r.get('published_at'))[:10]}..{max(r['published_at'] for r in sh if r.get('published_at'))[:10]}, "
      f"no publication time {sum(1 for r in sh if not r.get('published_at'))}, after 15:30 {sum(1 for r in sh if (r.get('published_at') or '')[11:16] > '15:30')}")
by = defaultdict(list)
for r in sh:
    j = idx.get(r["symbol"])
    if j is None or not r.get("published_at"): continue
    k = sess(r["published_at"][:10])
    if k is None: continue
    if r["published_at"][11:16] > "15:30" and dates[k] == r["published_at"][:10]: k += 1
    if k >= T: continue
    by[j].append((k, r))
PSF = np.zeros((T, N), bool); QOF = np.full((T, N), "", object)
for j, lst in by.items():
    lst.sort(key=lambda x: x[0])
    for i, (k, r) in enumerate(lst):
        k2 = lst[i + 1][0] if i + 1 < len(lst) else T
        if r.get("d_fpi_pp") is None: continue
        PSF[k:k2, j] = float(r["d_fpi_pp"] or 0) > 0; QOF[k:k2, j] = r["quarter_end"]
k0 = sess("2026-05-15"); PSF &= U; PSF[:k0] = False
EV_PS = first_entry(PSF, k0); DPS = [t for t in EVD if t >= k0 + 20]
rps = rblock(EV_PS, DPS, matched=True)
chk("PS_FII fills", 119, rps["fills"], "count"); chk("PS_FII net R / trade", 0.218, rps["net"], "R"); chk("PS_FII excess same-vol R / day", 0.286, rps["excess_matched_day"][0], "R")
print(f"     my excess range {rps['excess_matched_day'][1]:+.3f} to {rps['excess_matched_day'][2]:+.3f}; own R/day {rps['per_day'][0]:+.3f}; w/o top5 {rps['net_wo5']:+.3f}")
qc = Counter(QOF[z["t"], z["j"]] for z in rps["trs"]); qe = Counter(QOF[t, j] for t in DPS for j in np.where(EV_PS[t])[0])
print(f"     events by the quarter of the filing that put the stock in: {dict(qe)}; fills by quarter: {dict(qc)}")
PS_Q = (dict(qe), dict(qc), rps)

# ---------------------------------------------------------------- 8. account lanes: membership vs mine
print("8. account lane membership (20 sampled evenings)")
import asym_portfolio as AP, combo_core as K
inputs = {t: v for t, v in AP.build_inputs(P).items() if t >= EVD[0]}
Xc = XC.precompute(P, _ev); Cx = K.context(P, Xc, [], [])
memK = np.zeros((T, N), bool)
for t in range(T0, T):
    if t not in STATE: continue
    S = score_day(P, t); Ux = XC.universe_mask(P, t, S); f, _ = K.evening_flags(P, t, S, Ux, Cx); memK[t] = K.pool_member(f, "OWNER_COMBO")
EVK = K.first_entry(memK, T0)
rng = np.random.default_rng(3); sample = sorted(rng.choice(sorted(inputs), 20, replace=False).tolist())
same = 0
for t in sample:
    d = inputs[t]; mine = [j for j in d["order"] if EV_OC[t, j]]; theirs = [j for j in d["order"] if EVK[t, j]]
    same += mine == theirs
chk("account lane OWNER_COMBO: sampled evenings where builder lane == my events", 20, same, "count")
chk("OWNER_COMBO events: builder flags == mine on every evening (stock-evenings differing)", 0, int((EVK[T0:] != EV_OC[T0:]).sum()), "count")
cd = {}
for t, d in inputs.items():
    pos = {j: i for i, j in enumerate(d["js"])}
    cd[t] = [(int(j), float(d["entry"][pos[j]]), float(d["stop"][pos[j]]), float(d["f"][pos[j]]), str(d["status"][pos[j]])) for j in d["order"] if EV_OC[t, j]]
sm = AP.summarise(AP.run_portfolio(P, cd, min(inputs) + 1, T - 1, 0.01))
chk("account OWNER_COMBO return % (my lane)", -0.07, sm["total_return_pct"], "R"); chk("account OWNER_COMBO trades", 122, sm["trades"], "count")
chk("account OWNER_COMBO max drawdown %", -31.41, sm["max_drawdown_pct"], "R")

# ---------------------------------------------------------------- 9. tiers, one BH family
print("9. tiers")
tiers = J["tiers"]; tv = Counter(v["tier"].split(":")[0] for v in tiers.values())
chk("pools MAKES MONEY", 0, tv.get("MAKES MONEY", 0), "count"); chk("pools BEATS RANDOM ONLY", 1, tv.get("BEATS RANDOM ONLY", 0), "count")
bad = [n for n, v in tiers.items() if (J["pools"][n].get("n") or 0) < 60 and not v["tier"].startswith("cannot be judged")]
chk("pools under 60 events not marked 'cannot be judged'", 0, len(bad), "count")
fam = list(tiers); pm = [tiers[n]["p_matched"] for n in fam]; pp = [tiers[n]["p_plain"] for n in fam]
q1 = A.bh(pm + pp); qi = q1[len(fam) + fam.index("PI")]
print(f"     one family of {2*len(fam)} tests: PI plain-control q {qi:.4f} (two families: {tiers['PI']['q_plain']}); PI matched q {q1[fam.index('PI')]:.4f}")
for n in fam:
    i = fam.index(n)
    if q1[len(fam) + i] <= 0.10 and n != "PI": print(f"     also q <= 0.10 in one family (plain): {n} {q1[len(fam)+i]:.4f}")

# ---------------------------------------------------------------- 10. public file
pj = json.loads((PUB / "combo_pool.json").read_text())
named = [n for n, v in pj["pools"].items() if "names" in v]
chk("combo_pool.json pools listing names", 0, len(named), "count")
txt = json.dumps(pj); leak = [s for s in ("STLTECH", "PAISALO", "DEEDEV", "EMIL", "QPOWER") if s in txt]
chk("combo_pool.json contains a ticker", 0, len(leak), "count")

print(f"\n{len(ROWS) - len(FAILS)} PASS, {len(FAILS)} FAIL ({time.time()-t00:.0f}s)")
for f_ in FAILS: print("  FAIL:", f_)
