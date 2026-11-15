#!/usr/bin/env python3
"""Independent audit of the tool-signals study (design/TOOL_SIGNALS_2026-11-16.md, EXPLORATORY), 16 Nov 2026.

Own code, plain loops: Mswing (read from indicators/10_momentum_rs/mswing.txt), the equal-weight market series, the Reactor Scale
(formula from web/src/lib/todaySlice.ts and DEC-032; "usual" = mean of the stock's 20 previous prints), first entries, outcomes,
controls, lifts and block-bootstrap ranges. Shared house machinery only where the registration says the study uses it unchanged:
panel_fixed.load_panel (prices), stalk_core.score_day (liquid mask, strength rank, breadth state), asym_core / explosion_core
(universe, fund screens, explosion events, the study-1 trade recipe), poly_core.overlays (MOTION_20) and teachers.market.mbi_em
(called directly, as item 2 asks). The builder's toolsig_core is imported ONLY to compare against.

Usage, from SatMaps/: BHAV=<folder> python3 tools/research/tool_signals_audit.py [--cache DIR]
Prints PASS / FAIL lines with tolerances; exit code 1 on any FAIL.
"""
import json, math, os, pickle, sys, time, warnings
from pathlib import Path
import numpy as np
import pandas as pd
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "web" / "tools")); sys.path.insert(0, str(ROOT / "tools" / "research"))
import panel_fixed
from stalk_core import score_day, PUB, DATA
import asym_core as A
import explosion_core as X
import poly_core as PC
from teachers.market import mbi_em
from teachers.dispatcher import liquid_universe
import toolsig_core as TS          # builder's code: comparison only
warnings.simplefilter("ignore")

STUDY = json.loads((DATA / "tool_signals.json").read_text(encoding="utf-8"))
DAILY = json.loads((PUB / "tool_signals_daily.json").read_text(encoding="utf-8"))
RESULTS = []
EXTRA = {}
T_STAGE0, GAP, H = 189, 20, 20
BANDS = (2, 3, 4, 5, 6.5, 9)
COEF = (1.165335, 1.046310, 1.152161, 0.213928, 0.84)


def check(name, ok, ours, builder="", tol=""):
    RESULTS.append((name, bool(ok)))
    print(f"{'PASS' if ok else 'FAIL'}  {name}: ours {ours}" + (f" | builder {builder}" if builder != "" else "") + (f" | tol {tol}" if tol else ""), flush=True)


def note(s): print("      " + s, flush=True)


# ============================================================================================ own Mswing (literal Pine)
def pine_momo_at(src, b, length):
    """f_momentum on a gap-free bar list: src[i] in Pine = src[b - i] here"""
    available = 0
    for i in range(0, length + 1):
        if b - i >= 0 and src[b - i] == src[b - i]: available = i
    actual = available if available > 0 else length
    if b - actual < 0: return float("nan")
    p = src[b - actual]
    return (src[b] - p) * 100 / p / actual


def pine_ema_list(x, length=9):
    """ta.ema: sum := na(sum[1]) ? ta.sma(src, length) : alpha * src + (1 - alpha) * sum[1] (na src gives na)"""
    a = 2 / (length + 1); out = []; prev = float("nan")
    for i in range(len(x)):
        if prev != prev:
            w = x[i - length + 1:i + 1] if i >= length - 1 else []
            prev = sum(w) / length if len(w) == length and all(v == v for v in w) else float("nan")
        else:
            prev = a * x[i] + (1 - a) * prev if x[i] == x[i] else float("nan")
        out.append(prev)
    return out


def mswing_loop(closes):
    """closes: the stock's own printed adjusted closes. Returns (mswing list, ema list)"""
    c = list(map(float, closes)); m = [pine_momo_at(c, b, 20) + pine_momo_at(c, b, 50) for b in range(len(c))]
    return m, pine_ema_list(m)


def mswing_panel_own(AC):
    """vector route of the same definition (checked against mswing_loop on samples)"""
    T, N = AC.shape; M = np.full((T, N), np.nan); E = np.full((T, N), np.nan)
    for j in range(N):
        idx = np.flatnonzero(np.isfinite(AC[:, j]))
        n = idx.size
        if n < 2: continue
        c = AC[idx, j]; b = np.arange(n); m = np.zeros(n)
        for L in (20, 50):
            a = np.minimum(L, b); a[0] = L; base = b - a
            v = np.full(n, np.nan); ok = base >= 0
            v[ok] = (c[ok] - c[base[ok]]) * 100 / c[base[ok]] / a[ok]; m = m + v
        M[idx, j] = m; E[idx, j] = np.array(pine_ema_list(list(m)))
    return M, E


def market_level_own(AC, Uprev):
    T = AC.shape[0]; lev = np.full(T, np.nan); cur = None
    for t in range(1, T):
        u = np.flatnonzero(Uprev[t - 1])
        if u.size == 0:
            if cur is not None: lev[t] = cur
            continue
        rs = [AC[t, j] / AC[t - 1, j] - 1 for j in u if np.isfinite(AC[t, j]) and np.isfinite(AC[t - 1, j])]
        if cur is None: cur = 100.0; lev[t - 1] = cur
        if rs: cur = cur * (1 + sum(rs) / len(rs))
        lev[t] = cur
    return lev


def series_mswing(level):
    idx = np.flatnonzero(np.isfinite(level)); m = np.full(level.size, np.nan); e = np.full(level.size, np.nan)
    if idx.size >= 2:
        a, b = mswing_loop(level[idx]); m[idx] = a; e[idx] = b
    return m, e


# ============================================================================================ own Reactor
def score(q, d):
    a, b, c, k, e = COEF
    return a * q + b * d + c * (q * d) ** e - k


def round_half_up(x):
    return math.copysign(math.floor(abs(x) * 10 + 0.5) / 10, x)


def reactor_own(P, skip=None):
    """T x N unrounded score. Bars = the stock's prints (minus special sessions when skip is given: those get no score and are not
    in anyone's 20 previous bars). q = (V/NT) / mean of the 20 previous bars' V/NT (bars with trades); d = delivery % / mean of the
    20 previous bars' delivery % (bars with a delivery figure)."""
    T, N = P.C.shape; R = np.full((T, N), np.nan)
    for j in range(N):
        idx = [u for u in range(T) if P.C[u, j] == P.C[u, j] and not (skip is not None and skip[u])]
        if len(idx) <= 20: continue
        v = [P.V[u, j] for u in idx]; nt = [P.NT[u, j] for u in idx]; dq = [P.DQ[u, j] for u in idx]
        ts = [v[i] / nt[i] if nt[i] == nt[i] and nt[i] > 0 and v[i] == v[i] else float("nan") for i in range(len(idx))]
        dp = [dq[i] / v[i] * 100 if v[i] == v[i] and v[i] > 0 and dq[i] == dq[i] else float("nan") for i in range(len(idx))]
        for b in range(20, len(idx)):
            pt = [x for x in ts[b - 20:b] if x == x]; pd_ = [x for x in dp[b - 20:b] if x == x]
            if not pt or not pd_ or ts[b] != ts[b] or dp[b] != dp[b]: continue
            ut, ud = sum(pt) / len(pt), sum(pd_) / len(pd_)
            if ut <= 0 or ud <= 0: continue
            R[idx[b], j] = score(ts[b] / ut, dp[b] / ud)
    return R


def direction(P, u, j):
    c, av = P.C[u, j], P.AV[u, j]
    if not (c == c and av == av): return "U"
    return "A" if c > av else "D"


# ============================================================================================ statistics (own)
def block_boot(vals_fn, D, n=2000, block=10, seed=7):
    rng = np.random.default_rng(seed); nb = int(math.ceil(D / block)); out = []
    for _ in range(n):
        idx = []
        for s in rng.integers(0, D - block + 1, size=nb): idx.extend(range(s, s + block))
        out.append(vals_fn(np.array(idx[:D])))
    return np.nanpercentile(out, [5, 95])


def mean_range(xs):
    xs = np.array([x for x in xs if np.isfinite(x)])
    if xs.size < 20: return float(np.mean(xs)) if xs.size else None, None
    lo, hi = block_boot(lambda ii: xs[ii].mean(), xs.size)
    return float(xs.mean()), (float(lo), float(hi))


def first_entry_own(member):
    T, N = member.shape; out = np.zeros((T, N), bool)
    for t in range(T_STAGE0 + GAP, T):
        out[t] = member[t] & ~member[t - GAP:t].any(axis=0)
    return out


def adr_band_own(adr):
    out = np.full(adr.shape, -1)
    ok = np.isfinite(adr); b = np.zeros(adr.shape, int)
    for edge in BANDS: b = b + (adr >= edge)
    out[ok] = b[ok]; return out


def decile_own(rs):
    out = np.full(rs.shape, -1); ok = np.isfinite(rs); out[ok] = np.minimum(9, np.floor(rs[ok] / 10)).astype(int); return out


def ctrl_table(Y, U, G, days, ng):
    """per evening t: mean of Y over U stocks with group g (3+ stocks), dict t -> array(ng)"""
    out = {}
    for t in days:
        js = np.flatnonzero(U[t] & np.isfinite(Y[t]) & (G[t] >= 0)); m = np.full(ng, np.nan)
        for g in range(ng):
            sel = js[G[t, js] == g]
            if sel.size >= 3: m[g] = Y[t, sel].mean()
        out[t] = m
    return out


def lift(FE, Y, G, CT, days, late0=None):
    h = np.zeros(len(days)); e = np.zeros(len(days)); n = 0
    for i, t in enumerate(days):
        js = np.flatnonzero(FE[t] & np.isfinite(Y[t]))
        for j in js:
            g = G[t, j]
            if g < 0 or not np.isfinite(CT[t][g]): continue
            h[i] += Y[t, j]; e[i] += CT[t][g]; n += 1
    L = h.sum() / e.sum() if e.sum() > 0 else float("nan")
    lo, hi = block_boot(lambda ii: h[ii].sum() / e[ii].sum(), len(days))
    late = None
    if late0 is not None:
        m = np.array(days) >= late0; late = h[m].sum() / e[m].sum()
    return {"lift": L, "lo": lo, "hi": hi, "n": n, "late": late, "hits": h.sum(), "exp": e.sum()}


def r4(x):
    return None if x is None or not np.isfinite(x) else round(float(x), 4)


def fmt(L): return f"{L['lift']:.2f}x ({L['lo']:.2f}-{L['hi']:.2f}) n={L['n']}"


def close(a, b, tol): return a is not None and b is not None and abs(a - b) <= tol


# ============================================================================================ evenings
def evenings(P, cache):
    p = cache / "evenings.pkl" if cache else None
    if p and p.exists(): return pickle.loads(p.read_bytes())
    T, N = P.T, P.N; ev = X.events(P); Xc = X.precompute(P, ev)
    STATE = {}; RS = np.full((T, N), np.nan); ADR = np.full((T, N), np.nan); LIQ = np.zeros((T, N), bool)
    Ua = np.zeros((T, N), bool); U = np.zeros((T, N), bool); MOT = np.zeros((T, N), bool)
    VX, DZ, PK = (np.full((T, N), np.nan) for _ in range(3))
    for t in range(62, T):
        S = score_day(P, t)
        if S is None: continue
        STATE[t] = S["state"]; RS[t] = S["rs"]; ADR[t] = S["adr"]; LIQ[t] = S["liq"]
        Ua[t] = A.universe(P, t, S); U[t] = X.universe_mask(P, t, S)
        if t >= T_STAGE0:
            f = X.day_features(P, t, S, U[t], Xc, ev); ty = A.stock_types(P, t, S, Xc.first)
            MOT[t] = PC.overlays(f, ty)["MOTION_20"] & U[t]; VX[t] = f["vol_x"]; DZ[t] = f["deliv_z"]; PK[t] = f["pocket"]
    EX = ev["expl"] & ev["valid"]
    E = dict(STATE=STATE, RS=RS, ADR=ADR, LIQ=LIQ, Ua=Ua, U=U, MOT=MOT, VX=VX, DZ=DZ, PK=PK, EX=EX)
    if p: p.write_bytes(pickle.dumps(E))
    return E


def ref_trades(P, E, days, cap, cache):
    """study 1's recipe (asym_core, unchanged): open of t+1, LOW3 stop bounded 0.5-2.5 normal days, HALF3_TRAIL, 40 sessions, 0.40%"""
    p = cache / "ref.pkl" if cache else None
    if p and p.exists(): return pickle.loads(p.read_bytes())
    REF = np.full((P.T, P.N), np.nan)
    for t in days:
        if t > cap: continue
        js = np.flatnonzero(E["U"][t]); adr = E["ADR"][t, js]; e = t + 1; o = P.AO[e, js]
        st = A.stop_raw(P, "LOW3", t, js, o, adr); st, _, tw, _ = A.apply_bounds(o, st, adr)
        ok = np.isfinite(o) & np.isfinite(P.AC[e, js]) & np.isfinite(adr) & ~(P.AH[e, js] == P.AL[e, js]) & ~tw & (o - st > 0)
        ii = np.flatnonzero(ok)
        if ii.size:
            rr = A.simulate(P, js[ii], e, o[ii], st[ii], fill="open", exits=("HALF3_TRAIL",))
            REF[t, js[ii]] = rr["gross"]["HALF3_TRAIL"] - A.cost_r(o[ii], o[ii] - st[ii])
    if p: p.write_bytes(pickle.dumps(REF))
    return REF


def per_day(FE, Y, days):
    ser = {}
    for t in days:
        js = np.flatnonzero(FE[t] & np.isfinite(Y[t]))
        if js.size: ser[t] = float(Y[t, js].mean())
    return ser


# ============================================================================================ main
def main():
    cache = None
    if "--cache" in sys.argv: cache = Path(sys.argv[sys.argv.index("--cache") + 1]); cache.mkdir(parents=True, exist_ok=True)
    t0 = time.time(); os.environ.pop("STALK_UNTIL", None)
    P = panel_fixed.load_panel(); T, N = P.T, P.N; D = list(P.dates)
    print(f"panel {T}x{N} {D[0]}..{D[-1]} ({time.time()-t0:.0f}s)", flush=True)
    E = evenings(P, cache); STATE, RS, U = E["STATE"], E["RS"], E["U"]
    print(f"evenings ({time.time()-t0:.0f}s)", flush=True)
    t_ev0 = T_STAGE0 + GAP
    days = [t for t in range(t_ev0, T - H) if t in STATE]; late0 = days[int(len(days) * 0.6)]
    m = STUDY["_meta"]["evenings"]
    check("evenings for rates", (D[days[0]], D[days[-1]], len(days), D[late0]) == (m["rates"][0], m["rates"][1], m["rates"][2], m["late_from"]),
          (D[days[0]], D[days[-1]], len(days), D[late0]), (m["rates"][0], m["rates"][1], m["rates"][2], m["late_from"]))

    # -------------------------------------------------------------------------------- 1. Mswing
    print("\n== 1. Mswing", flush=True)
    MS, MSE = mswing_panel_own(P.AC); BMS, BMSE = TS.mswing_panel(P.AC)
    rng = np.random.default_rng(20261116)
    firsts = np.array([np.argmax(np.isfinite(P.AC[:, j])) if np.isfinite(P.AC[:, j]).any() else T for j in range(N)])
    sess5 = sorted(rng.choice(np.arange(230, T), 5, replace=False).tolist())
    young = [j for j in range(N) if T - 60 <= firsts[j] < T - 3]; old = [j for j in range(N) if firsts[j] == 0 and np.isfinite(P.AC[-1, j])]
    pick = list(rng.choice(young, 10, replace=False)) + list(rng.choice(old, 20, replace=False))
    mx = 0.0; nloop = 0; nmiss = 0
    for j in pick:
        idx = np.flatnonzero(np.isfinite(P.AC[:, j])); ml, el = mswing_loop(P.AC[idx, j]); pos = {u: i for i, u in enumerate(idx)}
        uses = sess5 + [int(idx[min(len(idx) - 1, k)]) for k in (0, 1, 5, 9, 19, 21, 49, 51)] if firsts[j] >= T - 60 else sess5
        for u in uses:
            if u not in pos: continue
            a, b, c_, d_ = ml[pos[u]], BMS[u, j], el[pos[u]], BMSE[u, j]
            for x, y in ((a, b), (c_, d_)):
                if np.isfinite(x) != np.isfinite(y): nmiss += 1
                elif np.isfinite(x): mx = max(mx, abs(x - y))
            nloop += 1
    check("mswing + 9-EMA, own Pine loop vs builder, 30 stocks (10 listed in the last 60 sessions, incl. their bars 0,1,5,9,19,21,49,51) x 5 sessions",
          mx < 1e-9 and nmiss == 0, f"{nloop} stock-sessions, max diff {mx:.2e}, missing mismatches {nmiss}", "", "1e-9")
    dv = np.nanmax(np.abs(np.nan_to_num(MS - BMS))); dm = int((np.isfinite(MS) != np.isfinite(BMS)).sum())
    check("mswing whole panel own vector route vs builder", dv < 1e-9 and dm == 0, f"max diff {dv:.2e}, missing mismatch {dm}")
    lev = market_level_own(P.AC, E["Ua"]); MM, MME = series_mswing(lev)
    blev = TS.market_index(P.AC, E["Ua"]); BMM, _ = TS.market_mswing(blev)
    check("market mswing (equal-weight universe index) own vs builder", np.nanmax(np.abs(MM - BMM)) < 1e-9, f"max diff {np.nanmax(np.abs(MM - BMM)):.2e}")
    rhos = []
    for t in days:
        js = np.flatnonzero(U[t] & np.isfinite(MS[t]) & np.isfinite(RS[t]))
        if js.size >= 10: rhos.append(pd.Series(MS[t, js]).rank().corr(pd.Series(RS[t, js]).rank()))
    sb = STUDY["B_mswing"]["_meta"]["spearman_mswing_vs_strength"]
    check("rank correlation mswing vs 63-session strength (median over evenings)", close(np.median(rhos), sb["median"], 0.005),
          f"{np.median(rhos):.4f} (q25 {np.percentile(rhos, 25):.3f}, q75 {np.percentile(rhos, 75):.3f}, {len(rhos)} evenings)", sb["median"], "0.005")
    # sets
    TOP = np.zeros((T, N), bool); P70 = np.zeros((T, N), bool)
    for t in range(t_ev0, T):
        js = np.flatnonzero(U[t] & np.isfinite(MS[t]))
        if js.size >= 20:
            q90 = np.percentile(MS[t, js], 90); TOP[t, js] = MS[t, js] >= q90
    DIFF = MS - MM[:, None]
    ABR = U & (DIFF > 0) & (MS > MSE)
    CROSS = np.zeros((T, N), bool)
    for t in range(1, T):
        up = np.zeros(N, bool)
        for u in range(max(1, t - 4), t + 1): up |= (DIFF[u - 1] <= 0) & (DIFF[u] > 0)
        CROSS[t] = U[t] & (DIFF[t] > 0) & up
    sets = {"M_TOP10": U & TOP, "M_ABOVE_RISING": ABR, "M_CROSS5": CROSS, "RS95": U & (RS >= 95), "RS80": U & (RS >= 80), "RS90": U & (RS >= 90)}
    X20 = np.full((T, N), np.nan); F20 = np.full((T, N), np.nan); X1 = np.full((T, N), np.nan); R10 = np.full((T, N), np.nan); R5 = np.full((T, N), np.nan)
    for t in range(T - 1):
        X1[t] = E["EX"][t + 1]
        if t + H <= T - 1:
            X20[t] = E["EX"][t + 1:t + H + 1].any(axis=0)
            mn = np.nanmin(P.AC[t + 1:t + H + 1], axis=0); F20[t] = np.where(np.isfinite(mn), mn <= 0.85 * P.AC[t], 0.0)
        if t + 10 <= T - 1: R10[t] = (P.AC[t + 10] / P.AC[t] - 1) * 100
        if t + 5 <= T - 1: R5[t] = (P.AC[t + 5] / P.AC[t] - 1) * 100
    DEC = decile_own(RS); BAND = adr_band_own(E["ADR"])
    CT = {("x20", "str"): ctrl_table(X20, U, DEC, days, 10), ("x20", "vol"): ctrl_table(X20, U, BAND, days, 7),
          ("f20", "str"): ctrl_table(F20, U, DEC, days, 10), ("x1", "vol"): ctrl_table(X1, U, BAND, days, 7), ("x1", "str"): ctrl_table(X1, U, DEC, days, 10)}
    FE = {k: first_entry_own(v) for k, v in sets.items()}
    Bj = STUDY["B_mswing"]
    for k in ("M_TOP10", "M_ABOVE_RISING", "M_CROSS5", "RS95", "RS80"):
        L = lift(FE[k], X20, DEC, CT[("x20", "str")], days, late0); b = Bj[k]["x20"]["str"]["lift"]
        ne = int(sum(FE[k][t].sum() for t in days))
        check(f"{k} first entries / x20 lift vs same strength", ne == Bj[k]["first_entries"] and close(L["lift"], b["lift"], 0.01) and close(L["lo"], b["lo"], 0.08) and close(L["hi"], b["hi"], 0.08),
              f"{ne} entries, {fmt(L)}, late {L['late']:.2f}", f"{Bj[k]['first_entries']}, {b['lift']}x ({b['lo']}-{b['hi']})", "lift 0.01, range ends 0.08")
    L = lift(FE["M_TOP10"], F20, DEC, CT[("f20", "str")], days); b = Bj["M_TOP10"]["fall20"]["str"]["lift"]
    check("M_TOP10 15% fall lift vs same strength", close(L["lift"], b["lift"], 0.01), fmt(L), f"{b['lift']}x ({b['lo']}-{b['hi']})", "0.01")
    L = lift(FE["M_TOP10"], X20, BAND, CT[("x20", "vol")], days); b = Bj["M_TOP10"]["x20"]["vol"]["lift"]
    check("M_TOP10 x20 lift vs same volatility", close(L["lift"], b["lift"], 0.01), fmt(L), f"{b['lift']}x ({b['lo']}-{b['hi']})", "0.01")
    # first-entry effect, directly
    note("first-entry test (descriptive, own):")
    ALLM = {k: v.copy() for k, v in sets.items()}
    for k in ALLM:
        z = np.zeros((T, N), bool); z[t_ev0:] = ALLM[k][t_ev0:]; ALLM[k] = z
    newU = np.zeros((T, N), bool)
    for t in range(t_ev0, T): newU[t] = U[t] & ~U[t - 20:t].all(axis=0)
    fe_tab = {}
    for k in ("M_TOP10", "M_ABOVE_RISING", "M_CROSS5", "RS80", "RS95", "RS90"):
        Lm = lift(ALLM[k], X20, DEC, CT[("x20", "str")], days); Lf = lift(FE[k], X20, DEC, CT[("x20", "str")], days)
        Ln = lift(FE[k] & newU, X20, DEC, CT[("x20", "str")], days); Lo = lift(FE[k] & ~newU, X20, DEC, CT[("x20", "str")], days)
        Lv = lift(ALLM[k], X20, BAND, CT[("x20", "vol")], days)
        fe_tab[k] = dict(member=Lm, first=Lf, first_new=Ln, first_old=Lo, member_vol=Lv)
        note(f"  {k:15s} every member evening {fmt(Lm)} | first entries {fmt(Lf)} | first & new to universe (<20 ev) {fmt(Ln)} | first & not new {fmt(Lo)} | member vs same volatility {fmt(Lv)}")
    EXTRA["first_entry_test"] = {k: {kk: {"lift": r4(v["lift"]), "lo": r4(v["lo"]), "hi": r4(v["hi"]), "n": int(v["n"])} for kk, v in d_.items()} for k, d_ in fe_tab.items()}
    EXTRA["first_entry_test_rule"] = ("x20 lift against same-strength stocks (and against same-volatility stocks for every member evening). every member evening = every "
                                      "evening the stock is in the set; first = in the set and in none of the 20 evenings before; new = not in the universe on all of the "
                                      "20 evenings before; RS80 / RS90 member rows are 1.00 by construction (the set is whole strength deciles)")

    # -------------------------------------------------------------------------------- 2. MBI-EM
    print("\n== 2. MBI-EM", flush=True)
    fund_syms = frozenset(s for s, mm in zip(P.syms, A.fund_symbol_mask(P)) if mm)
    close_df = pd.DataFrame(P.AC, index=D, columns=list(P.syms)); turn_df = pd.DataFrame(P.TO, index=D, columns=list(P.syms))
    mbi_ts = [t for t in range(t_ev0, T) if t in STATE]

    def mbi_run(start=0, ts=mbi_ts, cdf=close_df, tdf=turn_df):
        out = {}
        for t in ts:
            uni, _ = liquid_universe({"close": cdf.iloc[:t + 1], "turnover_lacs": tdf.iloc[:t + 1]}, D[t])
            uni = [s for s in uni if s not in fund_syms]
            out[t] = mbi_em(cdf.iloc[start:t + 1][uni], uni)
        return out
    pm = cache / "mbi.pkl" if cache else None
    if pm and pm.exists(): MB = pickle.loads(pm.read_bytes())
    else:
        MB = mbi_run()
        if pm: pm.write_bytes(pickle.dumps(MB))
    MST = {t: MB[t].get("state") for t in MB}
    cnt = {s: sum(1 for t in mbi_ts if MST[t] == s) for s in ("GREEN", "NEUTRAL", "RED")}
    ds = STUDY["A_mbi"]["describe"]
    check("MBI states over the evenings", cnt == ds["counts"] and len(mbi_ts) == ds["evenings"], f"{cnt} of {len(mbi_ts)}", f"{ds['counts']} of {ds['evenings']}")
    sts = [t for t in mbi_ts if MST[t]]
    mch = [(sts[i], ("RED", "NEUTRAL", "GREEN").index(MST[sts[i]]) - ("RED", "NEUTRAL", "GREEN").index(MST[sts[i - 1]])) for i in range(1, len(sts)) if MST[sts[i]] != MST[sts[i - 1]]]
    bo = ("falling", "choppy", "rising")
    bch = [(sts[i], bo.index(STATE[sts[i]]) - bo.index(STATE[sts[i - 1]])) for i in range(1, len(sts)) if STATE[sts[i]] != STATE[sts[i - 1]]]
    check("state changes MBI / breadth", (len(mch), len(bch)) == (ds["mbi_changes"], ds["breadth_changes"]), (len(mch), len(bch)), (ds["mbi_changes"], ds["breadth_changes"]))
    pos = {t: i for i, t in enumerate(sts)}; leads = []
    for tb, sg in bch[-6:]:
        best = None
        for tm, sm in mch:
            if (sm > 0) != (sg > 0): continue
            dd = pos[tb] - pos[tm]
            if abs(dd) > 20: continue
            if best is None or abs(dd) < abs(best) or (abs(dd) == abs(best) and dd > best): best = dd
        leads.append(best)
    bl = [x["mbi_lead_sessions"] for x in ds["last_six_breadth_changes"]]
    check("lead / lag at the last six breadth turns", leads == bl, leads, bl)
    tj = json.loads((PUB / "teachers.json").read_text(encoding="utf-8")); t8 = D.index(tj["session"]); st8 = tj["market"]["mbi"]
    r8 = MB.get(t8)
    check("stored 8 Nov MBI state and score reproduced", r8 and r8["state"] == st8["state"] and r8["score"] == st8["score"], f"{r8['state']} {r8['score']}", f"stored {st8['state']} {st8['score']}")
    cdiff = [k for k in st8["components"] if st8["components"][k]["colour"] != r8["components"][k]["colour"]]
    note(f"8 Nov component colours differing from stored: {cdiff or 'none'} (values differ a little: stored uses raw closes, 420 days, the ETF list)")
    warn = [t for t in mbi_ts if MB[t].get("warning_day")]; wd = [t for t in warn if t in set(days)]
    oth = [t for t in days if t not in set(warn) and MST.get(t)]
    def ev_mean(Y, t): js = np.flatnonzero(U[t] & np.isfinite(Y[t])); return float(Y[t, js].mean())
    wm = np.mean([ev_mean(R10, t) for t in wd]); om = np.mean([ev_mean(R10, t) for t in oth])
    W = STUDY["A_mbi"]["warning"]["r10"]
    check("warning days / with outcomes / 10-session return warning vs other", len(warn) == ds["warning_days"] and len(wd) == W["warning_evenings"] and close(wm, W["warning_mean"], 0.005) and close(om, W["other_mean"], 0.005),
          f"{len(warn)} / {len(wd)} / {wm:+.2f}% vs {om:+.2f}%", f"{ds['warning_days']} / {W['warning_evenings']} / {W['warning_mean']:+.2f}% vs {W['other_mean']:+.2f}%")
    # separation test
    REF = ref_trades(P, E, days, T - 42, cache)
    FE95 = first_entry_own(U & (RS >= 95)); FEM = first_entry_own(E["MOT"])
    targets = {"average_stock_ref_net_R": per_day(U, REF, days), "LEADER_95_ref_net_R": per_day(FE95, REF, days), "MOTION_20_ref_net_R": per_day(FEM, REF, days),
               "explosions_per_day_share": {t: ev_mean(X1, t) for t in days}}

    def separation(ser, keep=lambda t: True):
        res = {}
        for axis, lab, states in (("mbi", MST, ("GREEN", "NEUTRAL", "RED")), ("breadth", STATE, ("rising", "choppy", "falling"))):
            for win, cond in (("whole", lambda t: True), ("late", lambda t: t >= late0)):
                by = {}
                for s in states:
                    xs = [ser[t] for t in sorted(ser) if lab.get(t) == s and cond(t) and keep(t)]
                    mu, rg = mean_range(xs) if len(xs) >= 30 else ((float(np.mean(xs)) if xs else None), None)
                    by[s] = (len(xs), mu, rg)
                ms_ = [v[1] for v in by.values() if v[0] >= 30]
                res[(axis, win)] = (by, max(ms_) - min(ms_) if len(ms_) >= 2 else None)
        rr = [v[2] for v in res[("mbi", "whole")][0].values() if v[2]]
        nonover = any(a[0] > b[1] or b[0] > a[1] for i, a in enumerate(rr) for b in rr[i + 1:])
        sl, bl_ = res[("mbi", "late")][1], res[("breadth", "late")][1]
        return res, nonover, bool(nonover and sl is not None and bl_ is not None and sl >= bl_)
    sup = 0; non = 0; sepres = {}
    for k, ser in targets.items():
        res, nonover, s = separation(ser); sepres[k] = res; sup += s; non += nonover
        bs = STUDY["A_mbi"]["separation"][k]["mbi_whole"]
        okm = all((bs[s]["mean"] is None and res[("mbi", "whole")][0][s][1] is None) or close(res[("mbi", "whole")][0][s][1], bs[s]["mean"], 0.002) for s in ("GREEN", "NEUTRAL", "RED"))
        check(f"separation {k}: MBI state means equal builder", okm, {s: (v[0], None if v[1] is None else round(v[1], 3)) for s, v in res[("mbi", "whole")][0].items()},
              {s: (bs[s]["evenings"], bs[s]["mean"]) for s in ("GREEN", "NEUTRAL", "RED")}, "0.002")
    bsup = sum(1 for x in STUDY["A_mbi"]["separation"].values() if x["support"].startswith("support"))
    check("separation test: targets with two non-overlapping MBI ranges / support", (non, sup) == (0, bsup), f"{non} of 4 / {sup} of 4", f"0 of 4 / {bsup} of 4")
    # 200-EMA seeding caveat
    print("-- 200-EMA seeding", flush=True)
    pk = cache / "mbi_seed.pkl" if cache else None
    if pk and pk.exists(): MB2 = pickle.loads(pk.read_bytes())
    else:
        MB2 = mbi_run(start=50)
        if pk: pk.write_bytes(pickle.dumps(MB2))
    diff_t = [t for t in mbi_ts if MB2[t].get("state") != MST[t]]
    c200 = [abs(MB2[t]["components"]["pct_above_200ema"]["value"] - MB[t]["components"]["pct_above_200ema"]["value"]) for t in mbi_ts]
    col200 = [t for t in mbi_ts if MB2[t]["components"]["pct_above_200ema"]["colour"] != MB[t]["components"]["pct_above_200ema"]["colour"]]
    note(f"seeding moved 50 sessions later: states differ on {len(diff_t)} of {len(mbi_ts)} evenings ({[D[t] for t in diff_t][:8]}); "
         f"pct_above_200ema differs by max {max(c200):.2f} pts (first evening {c200[0]:.2f}, last {c200[-1]:.2f}); its colour differs on {len(col200)} evenings")
    alpha = 2 / 201; note(f"200-EMA weight left on the seed after k sessions = (1-2/201)^k: k=209 {(1-alpha)**209:.3f}, k=250 {(1-alpha)**250:.3f}, k=475 {(1-alpha)**475:.3f}")
    keep = lambda t: t >= 250
    k_ts = [t for t in mbi_ts if t >= 250]; kc = {s: sum(1 for t in k_ts if MST[t] == s) for s in ("GREEN", "NEUTRAL", "RED")}
    sup2 = sum(separation(ser, keep)[2] for ser in targets.values()); non2 = sum(separation(ser, keep)[1] for ser in targets.values())
    wd2 = [t for t in wd if t >= 250]; oth2 = [t for t in oth if t >= 250]
    note(f"dropping sessions 0-249 (evenings from {D[250]}): {len(k_ts)} evenings {kc}; separation non-overlap {non2} of 4, support {sup2} of 4; "
         f"warning evenings with outcomes {len(wd2)}, 10-session {np.mean([ev_mean(R10, t) for t in wd2]):+.2f}% vs {np.mean([ev_mean(R10, t) for t in oth2]):+.2f}%")
    EXTRA["mbi_seeding"] = {"seed_moved_50_sessions_state_differences": len(diff_t), "evenings": len(mbi_ts), "pct200_max_abs_diff_pts": r4(max(c200)),
                            "pct200_colour_differences": len(col200), "seed_weight_at_first_evening": r4((1 - alpha) ** 209), "seed_weight_at_250": r4((1 - alpha) ** 250),
                            "drop_first_250": {"from": D[250], "evenings": len(k_ts), "counts": kc, "non_overlap": int(non2), "support": int(sup2), "warning_with_outcomes": len(wd2),
                                               "warning_r10": r4(np.mean([ev_mean(R10, t) for t in wd2])), "other_r10": r4(np.mean([ev_mean(R10, t) for t in oth2]))}}
    check("dropping the first 250 sessions changes no stated MBI conclusion (RED rare, 0 of 4 separation, warning-day sign)",
          kc["RED"] < 30 and non2 == 0 and sup2 == 0 and np.mean([ev_mean(R10, t) for t in wd2]) > np.mean([ev_mean(R10, t) for t in oth2]), f"RED {kc['RED']}, {non2}/{sup2} of 4")

    # -------------------------------------------------------------------------------- 3. Reactor
    print("\n== 3. Reactor", flush=True)
    pr = cache / "reactor.pkl" if cache else None
    if pr and pr.exists(): RE = pickle.loads(pr.read_bytes())
    else:
        RE = reactor_own(P)
        if pr: pr.write_bytes(pickle.dumps(RE))
    BRE = TS.reactor_panel(P, ("mean", "mean"))
    check("Reactor own loop vs builder mean/mean (whole panel, unrounded)", np.nanmax(np.abs(np.nan_to_num(RE - BRE))) < 1e-9 and int((np.isfinite(RE) != np.isfinite(BRE)).sum()) == 0,
          f"max diff {np.nanmax(np.abs(np.nan_to_num(RE - BRE))):.2e}, missing mismatch {int((np.isfinite(RE) != np.isfinite(BRE)).sum())}")
    sl = json.loads((PUB / "today_slice.json").read_text(encoding="utf-8")); ts8 = D.index(sl["session"]); sidx = {s: j for j, s in enumerate(P.syms)}
    stored = [(r["s"], float(r["reactor"]), r.get("reactorHist") or []) for r in sl["rows"] if r.get("reactor") is not None and r["s"] in sidx]
    n_ok = n_w = n_s = 0; rec = [0, 0]; prec = [0, 0]; prec_u = [0, 0]; extra = []
    for s, v, hist in stored:
        j = sidx[s]; x = RE[ts8, j]
        if not np.isfinite(x): continue
        x1 = round_half_up(x); n_ok += 1; n_w += abs(x1 - v) <= 0.1 + 1e-9; n_s += (x1 >= 5) == (v >= 5)
        if hist:
            own = [u for u in range(ts8 + 1) if np.isfinite(P.C[u, j])][-40:]
            ours = {(D[u], direction(P, u, j)) for u in own if np.isfinite(RE[u, j]) and round_half_up(RE[u, j]) >= 5}
            ours_u = {(D[u], direction(P, u, j)) for u in own if np.isfinite(RE[u, j]) and RE[u, j] >= 5}
            st = {(h[0], h[2]) for h in hist}
            rec[0] += len(st); rec[1] += len(st & ours); prec[0] += len(ours); prec[1] += len(ours & st); prec_u[0] += len(ours_u); prec_u[1] += len(ours_u & st)
            for e_ in ours - st: extra.append((s, e_[0], e_[1], RE[D.index(e_[0]), j]))
    vb = STUDY["C_reactor"]["validation"]["variants"]["mean/mean"]
    check("Reactor 8 Nov reproduction: within 0.1 / surge flag / stored events found / ours stored",
          close(n_w / n_ok, vb["share_within_0.1"], 0.001) and close(n_s / n_ok, vb["surge_flag_agree"], 0.001) and close(rec[1] / rec[0], vb["hist_recall"], 0.001) and close(prec[1] / prec[0], vb["hist_precision"], 0.001),
          f"{n_w/n_ok:.3f} of {n_ok} / {n_s/n_ok:.3f} / {rec[1]/rec[0]:.3f} of {rec[0]} / {prec[1]/prec[0]:.3f} of {prec[0]}",
          f"{vb['share_within_0.1']} of {vb['stocks_scored']} / {vb['surge_flag_agree']} / {vb['hist_recall']} / {vb['hist_precision']}")
    nb = sum(1 for e_ in extra if 4.95 <= e_[3] < 5.0)
    note(f"our events not stored: {len(extra)}; with a score 4.95-4.9999 (rounds to 5.0 but the stored history tests the UNROUNDED score >= 5.0, build_theme_matrix.py:8907): {nb}")
    note(f"with the unrounded threshold: ours stored {prec_u[1]}/{prec_u[0]} = {prec_u[1]/max(1,prec_u[0]):.3f}")
    rest = [e_ for e_ in extra if not (4.95 <= e_[3] < 5.0)]
    note(f"remaining {len(rest)}: " + ", ".join(f"{a} {b} {c} {d:.3f}" for a, b, c, d in rest[:12]))
    EXTRA["reactor_unstored_events"] = {"ours": prec[0], "not_stored": len(extra), "score_4_95_to_5": nb, "share_stored_unrounded_threshold": r4(prec_u[1] / max(1, prec_u[0])),
                                        "remaining": len(rest), "remaining_examples": [[a, b, c, r4(d)] for a, b, c, d in rest[:12]]}
    # 8 Nov Muhurat: stored behaviour
    sk = np.array([d in ("2026-11-08", "2024-01-20") for d in D])
    note(f"8 Nov in the store: {'2026-11-08' in D}; the stored 8 Nov value scores the Muhurat print itself against its 20 previous prints (no special session in them); "
         f"stored hist entries dated 2026-11-08: {sum(1 for _, _, h in stored for x in h if x[0] == '2026-11-08')}")

    # rates
    R1 = np.where(np.isfinite(RE), np.sign(RE) * np.floor(np.abs(RE) * 10 + 0.5) / 10, np.nan)
    DIRA = np.where(np.isfinite(P.C) & np.isfinite(P.AV), np.where(P.C > P.AV, 1, 0), -1)
    AS = U & (R1 >= 5) & (DIRA == 1); DSu = U & (R1 >= 5) & (DIRA == 0)
    sign = (E["VX"] >= 4) | (E["DZ"] >= 2) | (E["PK"] == 1); NOS = AS & ~sign
    FEA = first_entry_own(AS); FEN = first_entry_own(NOS)
    Cj = STUDY["C_reactor"]
    L1 = lift(FEA, X1, BAND, CT[("x1", "vol")], days); b = Cj["A_SURGE"]["x1"]["vol"]["lift"]
    check("A_SURGE next-day explosion vs same volatility", close(L1["lift"], b["lift"], 0.01), fmt(L1), f"{b['lift']}x ({b['lo']}-{b['hi']})", "0.01")
    L2 = lift(FEA, X20, DEC, CT[("x20", "str")], days); b = Cj["A_SURGE"]["x20"]["str"]["lift"]
    check("A_SURGE 20-session explosion vs same strength", close(L2["lift"], b["lift"], 0.01), fmt(L2), f"{b['lift']}x", "0.01")
    tt, jj = np.nonzero(FEA); keep_ = np.isin(tt, days); shr = 100 * np.nanmean(sign[tt[keep_], jj[keep_]])
    check("A_SURGE share with a study 2 sign", close(shr, Cj["A_SURGE"]["signs_share_pct"]["any"], 0.5), f"{shr:.1f}%", f"{Cj['A_SURGE']['signs_share_pct']['any']}%", "0.5")
    L3 = lift(FEN, X20, DEC, CT[("x20", "str")], days); b = Cj["A_NOSIGN"]["x20"]["str"]["lift"]
    check("A_NOSIGN 20-session explosion vs same strength", close(L3["lift"], b["lift"], 0.01), fmt(L3), f"{b['lift']}x", "0.01")
    q = STUDY["fdr"]["C|A_SURGE|x1_vs_same_volatility"]["q"]; note(f"A_SURGE x1 q (from the JSON's BH over 39 p) {q}")

    # -------------------------------------------------------------------------------- 4. combined
    print("\n== 4. Combined look", flush=True)
    A5 = np.zeros((T, N), bool)
    for t in range(T): A5[t] = AS[max(0, t - 4):t + 1].any(axis=0)
    NR = np.zeros((T, N), bool)
    for t in MST:
        if MST[t] in ("GREEN", "NEUTRAL"): NR[t] = U[t]
    COMB = first_entry_own(U & (RS >= 80) & NR & A5)
    ser = per_day(COMB, REF, days); fills = int(sum(np.isfinite(REF[t][COMB[t]]).sum() for t in days))
    mu, rg = mean_range(list(ser.values())); bc = STUDY["D_combined"]["COMB"]["ref"]
    check("COMB fills / net R per day", fills == bc["fills"] and close(mu, bc["net_per_day"]["mean"], 0.005), f"{fills}, {mu:+.3f} ({rg[0]:+.2f} to {rg[1]:+.2f})",
          f"{bc['fills']}, {bc['net_per_day']['mean']:+.3f} ({bc['net_per_day']['lo']:+.2f} to {bc['net_per_day']['hi']:+.2f})", "0.005")

    # -------------------------------------------------------------------------------- 5. FDR
    print("\n== 5. Multiple testing", flush=True)
    F = STUDY["fdr"]; names = sorted(F); ps = np.array([F[n]["p"] for n in names]); o = np.argsort(ps); qq = ps[o] * len(ps) / np.arange(1, len(ps) + 1)
    qq = np.minimum.accumulate(qq[::-1])[::-1]; qs = np.empty(len(ps)); qs[o] = np.minimum(qq, 1)
    surv = [n for n, x in zip(names, qs) if x <= 0.10]
    check("39 cells, BH recomputed from the stored p: q <= 0.10 cells, none a money result",
          len(names) == 39 and len(surv) == 6 and not any("net" in s for s in surv) and np.allclose(qs, [F[n]["q"] for n in names], atol=1e-3), f"{len(names)} cells, {len(surv)}: {surv}")
    txt = (ROOT / "design" / "TOOL_SIGNALS_2026-11-16.md").read_text(encoding="utf-8").lower()
    import re
    txt2 = txt.replace("nothing here is an edge", "").replace("not an edge", "").replace("no cell is an edge", "")
    bad = [w for w in ("is an edge", "edge found", "proven", "makes money", "beats random") if re.search(r"(?<![a-z])" + w + r"\b", txt2)]
    check("no cell called an edge in the report (negations removed first)", not bad, bad or "none")
    ans = txt.split("## the answer")[1].split("\n## ")[0] if "## the answer" in txt else ""
    perm = [w for w in ("cannot be leveraged", "no edge", "rejected", "does not work") if w in ans.replace("not rejected", "")]
    check("answer block worded as what this window shows, not a permanent verdict; MBI GREEN-RED called too few to test",
          not perm and "this window" in ans and "too few to test" in ans, perm or "ok")

    # -------------------------------------------------------------------------------- 6. cut stores
    print("\n== 6. Cut stores", flush=True)
    for cut in (255, 355, 462):
        os.environ["STALK_UNTIL"] = D[cut]; Pc = panel_fixed.load_panel(); os.environ.pop("STALK_UNTIL", None)
        nc = Pc.N; assert Pc.T == cut + 1 and list(Pc.syms) == list(P.syms[:nc])
        Mc, Ec = mswing_panel_own(Pc.AC)
        d1 = np.nanmax(np.abs(np.nan_to_num(Mc - MS[:cut + 1, :nc]))); d1n = int((np.isfinite(Mc) != np.isfinite(MS[:cut + 1, :nc])).sum())
        Uac = np.zeros((cut + 1, nc), bool); Uaf = np.zeros((cut + 1, nc), bool); fm = A.fund_symbol_mask(P)[:nc]
        for t in range(62, cut + 1):
            S = score_day(Pc, t)
            if S is not None: Uac[t] = A.universe(Pc, t, S); Uaf[t] = S["liq"] & ~A.fund_like(Pc, t) & ~fm
        MMc, _ = series_mswing(market_level_own(Pc.AC, Uaf)); d2 = np.nanmax(np.abs(MMc - MM[:cut + 1]))
        MMcc, _ = series_mswing(market_level_own(Pc.AC, Uac)); d2c = np.nanmax(np.abs(MMcc - MM[:cut + 1]))
        nfd = int((A.fund_symbol_mask(Pc) != fm).sum())
        note(f"cut {D[cut]}: asym_core.fund_symbol_mask (a whole-store screen) flags {nfd} symbols differently on the cut store; with the cut store's own mask the market mswing moves by up to {d2c:.4f}")
        cdf = pd.DataFrame(Pc.AC, index=list(Pc.dates), columns=list(Pc.syms)); tdf = pd.DataFrame(Pc.TO, index=list(Pc.dates), columns=list(Pc.syms))
        sample = [t for t in mbi_ts if t <= cut][-15:]
        mb = mbi_run(ts=sample, cdf=cdf, tdf=tdf); d3 = sum(1 for t in sample if mb[t].get("state") != MST[t] or mb[t].get("score") != MB[t].get("score"))
        REc = reactor_own(Pc); d4 = np.nanmax(np.abs(np.nan_to_num(REc - RE[:cut + 1, :nc]))); d4n = int((np.isfinite(REc) != np.isfinite(RE[:cut + 1, :nc])).sum())
        check(f"cut store at {D[cut]}: mswing / market mswing / MBI (last 15 evenings) / Reactor identical", d1 < 1e-9 and d1n == 0 and d2 < 1e-9 and d3 == 0 and d4 < 1e-9 and d4n == 0,
              f"{d1:.1e}/{d1n} {d2:.1e} {d3} {d4:.1e}/{d4n}")
        EXTRA.setdefault("cut_stores", []).append({"cut": D[cut], "mswing_max_diff": r4(d1), "market_mswing_max_diff": r4(d2), "market_mswing_max_diff_cut_fund_mask": r4(d2c),
                                                    "fund_symbols_flagged_differently": nfd, "mbi_evenings_compared": len(sample), "mbi_differences": d3, "reactor_max_diff": r4(d4)})
        del Pc

    # -------------------------------------------------------------------------------- 10. daily file
    print("\n== 10. Daily file", flush=True)
    t = T - 1; dm = DAILY["market"]["mbi"]; mine = MB[t]
    okc = all(dm["components"][k]["value"] == mine["components"][k]["value"] and dm["components"][k]["colour"] == mine["components"][k]["colour"] for k in mine["components"])
    check("daily MBI state / score / seven components and colours equal my mbi_em call", dm["state"] == mine["state"] and dm["score"] == mine["score"] and okc and len(dm["components"]) == 7,
          f"{mine['state']} {mine['score']}", f"{dm['state']} {dm['score']}")
    hist = DAILY["market"]["mbi_history"]; hd = [h for h in hist if D.index(h[0]) in MST and MST[D.index(h[0])] != h[1]]
    check("daily 250-session MBI history equals my calls where both exist", not hd, f"{len(hd)} differences")
    syms = sorted(DAILY["stocks"]); rs20 = list(np.random.default_rng(5).choice(syms, 20, replace=False))
    mxd = 0.0
    for s in rs20:
        j = sidx[s]; row = DAILY["stocks"][s]
        idx = np.flatnonzero(np.isfinite(P.AC[:, j])); ml, el = mswing_loop(P.AC[idx, j]); pos_ = {u: i for i, u in enumerate(idx)}
        for a, bb in ((row["mswing"], ml[pos_[t]]), (row["mswing_line"], el[pos_[t]]), (row["vs_market"], ml[pos_[t]] - MM[t])):
            if a is None and not np.isfinite(bb): continue
            mxd = max(mxd, abs(a - round(bb, 2)))
    check("daily mswing / line / vs_market for 20 stocks equal my loop", mxd <= 0.0051, f"max diff {mxd:.4f}", "", "0.005 (2 dp)")
    check("daily market mswing equals mine", close(DAILY["market"]["market_mswing"], round(MM[t], 2), 0.0051), f"{MM[t]:.2f}", DAILY["market"]["market_mswing"])
    # Reactor in the daily file: the house rule skips special sessions in the 20 previous prints and does not score them
    REs = reactor_own(P, skip=sk)
    nd = nd_inc = 0; nr = 0; nsurge = 0
    for s in syms:
        j = sidx[s]; row = DAILY["stocks"][s]
        if "reactor" not in row: continue
        nr += 1
        mine_s = None if not np.isfinite(REs[t, j]) else round_half_up(REs[t, j]); mine_i = None if not np.isfinite(RE[t, j]) else round_half_up(RE[t, j])
        nd += not ((row["reactor"] is None and mine_s is None) or (row["reactor"] is not None and mine_s is not None and abs(row["reactor"] - mine_s) < 1e-9))
        nd_inc += not ((row["reactor"] is None and mine_i is None) or (row["reactor"] is not None and mine_i is not None and abs(row["reactor"] - mine_i) < 1e-9))
        surge = mine_s is not None and mine_s >= 5
        nsurge += row["reactor_surge"] != surge or (row["reactor_dir"] != (direction(P, t, j) if surge else None))
        own = [u for u in range(t + 1) if np.isfinite(P.C[u, j])][-40:]
        h = [[D[u], round_half_up(REs[u, j]), direction(P, u, j)] for u in own if np.isfinite(REs[u, j]) and round_half_up(REs[u, j]) >= 5]
        if h != row["reactor_surges_40"]: nsurge += 1
    rule = DAILY["_meta"].get("reactor_special_sessions", "")
    check("daily Reactor fields (score, surge, dir, 40-session surges) equal mine with special sessions skipped (house rule)", nr > 0 and nd == 0 and nsurge == 0,
          f"{nr} rows, score diffs {nd} (with 8 Nov kept as a normal day: {nd_inc}), surge/dir/history diffs {nsurge}; _meta rule: {rule[:80]!r}")
    # universe size
    S = score_day(P, t); liq = int(S["liq"].sum()); ua = int(A.universe(P, t, S).sum()); u_ = int(U[t].sum())
    fl = int((S["liq"] & A.fund_like(P, t)).sum()); fs = int((S["liq"] & A.fund_symbol_mask(P)).sum()); cheap = int((A.universe(P, t, S) & (P.C[t] < 20)).sum())
    check("daily stock count = study universe on the latest session", DAILY["_meta"]["stocks"] == u_, f"{u_} (liquid {liq}; minus fund screens -> {ua} [fund_like {fl}, fund symbols {fs}, overlapping]; minus raw close < Rs 20: {cheap})", DAILY["_meta"]["stocks"])
    import re
    vals = json.dumps([list(DAILY["stocks"].values()), DAILY["market"]]).lower()      # values only: symbols such as DREDGECORP are keys
    words = sorted(set(re.findall(r"\b(buy|sell|edge|avoid|proven|confirmed|enter|exit)\b", vals)))
    check("no verdict words in the daily data fields; what_this_is_not present", not words and bool(DAILY["_meta"].get("what_this_is_not")), words or "none")

    lat = [r_ for r_ in DAILY["stocks"].values()]
    EXTRA["latest"] = {"session": DAILY["_meta"]["session"], "stocks": len(lat), "market_mswing": DAILY["market"]["market_mswing"],
                       "above_market_and_rising": sum(1 for r_ in lat if r_["vs_market"] is not None and r_["mswing_line"] is not None and r_["vs_market"] > 0 and r_["mswing"] > r_["mswing_line"]),
                       "accumulation_surges": sum(1 for r_ in lat if r_.get("reactor_surge") and r_.get("reactor_dir") == "A"),
                       "distribution_surges": sum(1 for r_ in lat if r_.get("reactor_surge") and r_.get("reactor_dir") == "D"),
                       "liquid": liq, "after_fund_screens": ua, "price_under_20": cheap}
    EXTRA["_meta"] = {"by": "tools/research/tool_signals_audit.py (independent audit, own code)", "status": "EXPLORATORY, descriptive; not pre-registered"}
    (DATA / "tool_signals_audit_extra.json").write_text(json.dumps(EXTRA, indent=1, sort_keys=True, default=lambda o: o.item() if hasattr(o, "item") else str(o)) + "\n", encoding="utf-8")
    print("\n== 8. MD trace", flush=True)
    nu = trace(); check("every number in the MD traces to the study JSON or the audit JSON", nu == 0, f"{nu} untraced")
    print("\n== summary", flush=True)
    nf = sum(1 for _, ok in RESULTS if not ok)
    print(f"{len(RESULTS) - nf} PASS, {nf} FAIL ({time.time()-t0:.0f}s)")
    return 1 if nf else 0



# ============================================================================================ 8. trace every MD number to the JSON
def trace():
    """every number in design/TOOL_SIGNALS_2026-11-16.md must appear, in some rounding, among the JSON leaves (study JSON + audit extra
    JSON), or be a registered constant / date / identifier. Prints the untraced ones."""
    import re
    md = (ROOT / "design" / "TOOL_SIGNALS_2026-11-16.md").read_text(encoding="utf-8")
    ex = json.loads((DATA / "tool_signals_audit_extra.json").read_text(encoding="utf-8"))
    cand = set()

    def walk(o):
        if isinstance(o, dict): [walk(k) or walk(v) for k, v in o.items()]
        elif isinstance(o, list): [walk(v) for v in o]
        elif isinstance(o, bool): pass
        elif isinstance(o, (int, float)):
            for v in (o, 100 * o):
                for n in range(0, 5):
                    s = f"{v:.{n}f}"; cand.add(s); cand.add(s.lstrip("-")); cand.add(f"{v:+.{n}f}")
        elif isinstance(o, str):
            for tok in re.findall(r"-?\d[\d,]*\.?\d*", o): cand.add(tok); cand.add(tok.replace(",", ""))
    walk(STUDY); walk(ex)
    # registered constants and structural numbers (registration, definitions); ordinals and identifiers are stripped first
    REG = {"20", "50", "9", "63", "5", "10", "15", "0.40", "90", "3", "40", "250", "200", "80", "95", "70", "30", "60", "2", "1", "4", "0.10", "5.0", "4.95", "4.99", "6", "39", "0", "7", "16", "2026", "2025", "8", "11", "13"}
    body = re.sub(r"`[^`]*`|attr-[a-z0-9-]+", " ", md)                                   # code / paths / md5
    body = re.sub(r"\b[A-Z][A-Z0-9_]*\d[A-Z0-9_]*\b|\b[A-Z_]+\|[^ ;]*", " ", body)   # identifiers such as RS80, M_TOP10, cell names
    body = re.sub(r"\d{4}-\d{2}-\d{2}(T[\d:]+Z)?", lambda mm: " " if mm.group(0)[:10] in json.dumps([STUDY, ex]) or mm.group(0) in json.dumps(STUDY) else f" UNTRACED_DATE{mm.group(0)} ", body)
    bad = []
    for mm in re.finditer(r"[-+]?\d[\d,]*\.?\d*", body):
        tok = mm.group(0).rstrip(".").replace(",", "")
        if tok in cand or tok.lstrip("+-") in cand or tok.lstrip("+-") in REG or tok in REG: continue
        bad.append((tok, body[max(0, mm.start() - 40):mm.end() + 10].replace("\n", " ")))
    bad += [(x, "date") for x in re.findall(r"UNTRACED_DATE(\S+)", body)]
    print(f"trace: {len(bad)} untraced numbers in the MD")
    for b in bad[:40]: print("   ", b)
    return len(bad)


if __name__ == "__main__":
    sys.exit(main())
