#!/usr/bin/env python3
"""Edge hunt R, part R2 (23 Nov 2026): the X-post checklists, given to the combination model (R2a) and read as written (R2b).
Registration: design/EDGE_HUNT_R_PREREG_2026-11-23.md (md5 checked before anything runs). Part R1 is a separate script (edge_hunt_r1.py).
Usage, from SatMaps/: BHAV=<joined 2010-2026 store> EDGE_LONG_CACHE=<cache> OMP_NUM_THREADS=2 python3 tools/research/edge_hunt_r2.py
Output: design/data/edge_hunt_r2.json

R2a = edge hunt O2 (tools/research/edge_hunt_o.py with own=True, frozen, not imported because its block lives inside main()). Its 38 measures come
from web/tools/runner_model_core.measures (the tested copy of that block, frozen, imported read-only); the evening grid, row filter, own-unit
flags, folds, model settings and picks are O's lines. BASE = the 38; PLUS = the 38 and the 14 checklist measures below; same rows for both.

Choices made at build time (where the registration leaves a detail open; plainest reading, fixed before any number was seen):
 1. "the highest close of the last 60 sessions" is taken over the 60 sessions BEFORE today (t-60 .. t-1), so that today's close can be above it
    (bo_q3) and a base can have a length on a breakout day; on ties the earliest such close. "the 60 sessions before" it = ih-60 .. ih-1.
    "the lowest low since it" = the lowest adjusted low from the session after the high through today.
 2. leg_big: an up day of "2 or more usual daily moves on volume 1.5 times or more the 50-session average" uses O's own "move" and "vol_x"
    definitions on that day (that day's return over the mean range of the 20 sessions to that day; that day's volume over the mean of the 50
    sessions before it); the days counted are those after the leg's lowest close up to and including the highest close.
 3. "average" = simple average (as O's vs50 / vs200); "exponential average" = EMA with alpha 2/(n+1), started at a stock's first close in the
    loaded slice, carried unchanged over sessions with no close. Volume is the raw daily volume, as in O's measures.
 4. to_spike: today's money traded over the median of the 50 sessions before today. vol_dry10: mean volume of the last 10 sessions (t-9..t)
    over the mean of the 50 before them (t-59..t-10). lin_r2 and its slope: least squares of log adjusted close on session number over t-59..t,
    computed when 50 or more of the 60 closes exist. wick20: mean over t-19..t of (high - max(open, close)) / (high - low), days with no range
    left out. ema20_share: share of the closes that exist in t-19..t above that day's EMA20. undercut: some adjusted low in t-4..t under that
    day's EMA20, and today's close above today's EMA20. Booleans are 1/0; m_perm is the same for every stock on an evening.
 5. bo_q3's "top quarter of the day's range" = O's clv 0.75 or more; its volume test = O's vol_x 1.5 or more.
 6. Rule thresholds: "within 15% of its 250-session high" = O's under_high -15 or more; "within 3% of its 20-session high" = close 0.97 or more of
    the highest close of t-19..t; "today's close above its 20-session highest close" = above the highest close of t-20..t-1; "usual daily move in
    the top third" = O's percentile rank of `usual` among that evening's universe 200/3 or more; "20-session median money traded 2 times the 100
    before" = O's liq_chg 2 or more; QUALITY's "rising line" = lin_r2's slope above zero; its contraction = O's `contract`.
 7. "A stock counts again for a rule only after 20 sessions without it": an evening where the rule holds is counted only if the rule held on none
    of the 20 sessions before it (the rule is evaluated on universe stocks only; a stock out of the universe does not hold it).
 8. R2b runs on its own slice of the store loaded from 2019-06-01 (O2's slice starts 2020-04-01, so its universe, which needs 252 sessions of
    history, only exists from April 2021; the registration asks for every evening from 2021). Last R2b evening = O's last: a 60-session outcome
    must be complete. A signal whose next bar is missing or locked, or whose 60th close does not exist, has no outcome (as O2) and is counted apart.
 9. 60-session result against the average stock = O's x60 (close 60 sessions from the entry open, minus that evening's mean over the rows of that
    evening). 20-session result = the same at the 20th close (entry day's close = 1st), minus 0.40; a missing 20th close is left out.
    Year = the entry session's year (as O). Market state = O's breadth on the signal evening (60+ helping, 40 or less hurting, else mixed).
10. R2a reading: "more runners in a year" compares the unrounded yearly means; the pooled difference is PLUS minus BASE per test evening, the
    test evenings of the four years in order, moving blocks of 20 (edge hunt Q's block draw), 2,000 draws, seed 20261123, 5th and 95th percentile;
    "not below" compares the unrounded pooled 60-session means. One random generator (seed 20261123) is used in a fixed order: the reading first.
11. A column with fewer than two distinct finite values in a fold's training rows is left out of that fold and given weight 0 (edge hunt P).
12. Permutation weights: PLUS, each test year, 60,000 test rows drawn with a generator seeded 20261122, average precision, 3 repeats (O's settings).
13. Ranges beside the reading (descriptive): the same block bootstrap. R2b ranges: moving blocks of 20 consecutive R2b evenings, ratio of sums,
    2,000 draws, a generator seeded 20261123 started afresh for R2b; cells under 100 signals are counts only.
"""
import hashlib, json, os, sys, time, warnings
from collections import defaultdict
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; ROOT = H.parents[1]; sys.path.insert(0, str(H)); sys.path.insert(0, str(ROOT / "web" / "tools")); warnings.simplefilter("ignore")
REG = ROOT / "design" / "EDGE_HUNT_R_PREREG_2026-11-23.md"; REG_MD5 = "3fbe97868a63883780ca8501ccd9f63f"; OUT = ROOT / "design" / "data" / "edge_hunt_r2.json"
O2_JSON = ROOT / "design" / "data" / "edge_hunt_o2.json"
LONG = 60; STEP = 3; TOPN = 20; SEED = 20261122; SEED_R = 20261123; YEARS = ("2023", "2024", "2025", "2026"); COST = 0.40; DRAWS = 2000; BLOCK = 20; MIN_CELL = 100
NEW = {"m_perm": "market line not below both its 10- and 20-session averages", "stage2": "close above the 150-session average, 200-session average rising over 20 sessions",
       "leg": "first leg: rise to the 60-session highest close from the lowest close of the 60 before it (%)", "leg_big": "big up days on heavy volume inside that leg",
       "base_depth": "fall from that highest close to the lowest low since (%)", "base_len": "sessions since that highest close", "vol_dry10": "volume of the last 10 sessions against the 50 before",
       "bo_q3": "breakout: close above that highest close, top quarter of the range, volume 1.5x", "to_spike": "today's money traded against its 50-session median",
       "undercut": "low under the 20-session EMA in the last 5 sessions, close back above it", "lin_r2": "straightness of the last 60 sessions (R-squared of log closes)",
       "wick20": "average upper wick over 20 sessions, share of the range", "ema20_share": "share of the last 20 closes above the 20-session EMA", "above_emas": "close above the 10-, 20- and 50-session EMAs"}
log = lambda *a: print(time.strftime("%H:%M:%S"), *a, file=sys.stderr, flush=True)


class _Cols:
    """edge hunt P's wrapper: a fitted model that sees only the columns `use` (permutation importance still shuffles every column; a left-out one scores 0)"""
    _estimator_type = "classifier"
    def __init__(self, m, use): self.m, self.use = m, use
    def fit(self, X, y): self.m.fit(X[:, self.use], y); self.classes_ = self.m.classes_; return self
    def predict_proba(self, X): return self.m.predict_proba(X[:, self.use])
    def predict(self, X): return self.m.predict(X[:, self.use])
    def decision_function(self, X): return self.m.decision_function(X[:, self.use])
    def get_params(self, deep=False): return {"m": self.m, "use": self.use}
    def __sklearn_tags__(self): return self.m.__sklearn_tags__()


def bblock(d, rng):
    """mean of d with a 90% range: moving blocks of BLOCK consecutive evenings (edge hunt Q's draw), DRAWS draws"""
    d = np.asarray(d, float); n = len(d); nb = int(np.ceil(n / BLOCK))
    starts = rng.integers(0, max(1, n - BLOCK + 1), (DRAWS, nb)); idx = (starts[:, :, None] + np.arange(BLOCK)[None, None, :]).reshape(DRAWS, -1)[:, :n]; m = np.nanmean(d[np.minimum(idx, n - 1)], axis=1)
    return [round(float(np.nanmean(d)), 3), round(float(np.percentile(m, 5)), 3), round(float(np.percentile(m, 95)), 3)]


def bratio(num, den, rng):
    """sum(num)/sum(den) over evenings with a 90% range by moving blocks of BLOCK consecutive evenings"""
    num = np.asarray(num, float); den = np.asarray(den, float); n = len(num); nb = int(np.ceil(n / BLOCK))
    starts = rng.integers(0, max(1, n - BLOCK + 1), (DRAWS, nb)); idx = (starts[:, :, None] + np.arange(BLOCK)[None, None, :]).reshape(DRAWS, -1)[:, :n]
    with np.errstate(all="ignore"): m = num[idx].sum(1) / den[idx].sum(1)
    return [round(float(num.sum() / den.sum()), 3), round(float(np.nanpercentile(m, 5)), 3), round(float(np.nanpercentile(m, 95)), 3)]


def ema(AC, n):
    a = 2.0 / (n + 1); E = np.full(AC.shape, np.nan); cur = np.full(AC.shape[1], np.nan)
    for t in range(AC.shape[0]):
        x = AC[t]; f = np.isfinite(x); cur = np.where(f & ~np.isfinite(cur), x, cur); cur = np.where(f, cur + a * (x - cur), cur); E[t] = cur
    return E


class New14:
    """the 14 checklist measures (and a few rule inputs) for every stock on evening t; panel-wide helpers built once"""
    def __init__(self, P, ctx):
        self.P, self.ctx = P, ctx; T, N = P.T, P.N; AC, RG, V = P.AC, P.rng, P.V
        self.E10, self.E20, self.E50 = ema(AC, 10), ema(AC, 20), ema(AC, 50)
        USUAL = np.full((T, N), np.nan); V50 = np.full((T, N), np.nan)
        with np.errstate(all="ignore"):
            for t in range(T):
                USUAL[t] = np.nanmean(RG[max(0, t - 19):t + 1], axis=0)
                if t >= 50: V50[t] = np.nanmean(V[t - 50:t], axis=0)
            R = np.full((T, N), np.nan); R[1:] = AC[1:] / AC[:-1] - 1
            self.MOVE = 100 * R / USUAL; self.VOLX = V / V50
        self.BIG = (self.MOVE >= 2) & (self.VOLX >= 1.5); self.CB = np.cumsum(self.BIG, axis=0).astype(np.int32)

    def __call__(self, t):
        P = self.P; AC, AO, AH, AL, V, TO = P.AC, P.AO, P.AH, P.AL, P.V, P.TO; N = P.N; mkt = self.ctx["mkt"]; E10, E20, E50 = self.E10, self.E20, self.E50; cols = np.arange(N)
        with np.errstate(all="ignore"):
            m_perm = not (mkt[t] < np.mean(mkt[t - 9:t + 1]) and mkt[t] < np.mean(mkt[t - 19:t + 1]))
            ma150 = np.nanmean(AC[t - 149:t + 1], axis=0); ma200 = np.nanmean(AC[t - 199:t + 1], axis=0); ma200_20 = np.nanmean(AC[t - 219:t - 19], axis=0)
            stage2 = (AC[t] > ma150) & (ma200 > ma200_20)
            W = AC[t - 60:t]; anyw = np.isfinite(W).any(axis=0); ih = t - 60 + np.argmax(np.where(np.isfinite(W), W, -np.inf), axis=0)
            hi = AC[ih, cols]; K = ih[None, :] + np.arange(-60, 0)[:, None]; G = AC[K, cols[None, :]]; anyg = np.isfinite(G).any(axis=0)
            il = ih - 60 + np.argmin(np.where(np.isfinite(G), G, np.inf), axis=0); lowc = AC[il, cols]
            leg = np.where(anyw & anyg, 100 * (hi / lowc - 1), np.nan); leg_big = np.where(anyw & anyg, (self.CB[ih, cols] - self.CB[il, cols]).astype(float), np.nan)
            rows = np.arange(t - 59, t + 1)[:, None]; Lw = np.where(rows > ih[None, :], AL[t - 59:t + 1], np.nan); minlow = np.nanmin(Lw, axis=0)
            base_depth = np.where(anyw, 100 * (1 - minlow / hi), np.nan); base_len = np.where(anyw, (t - ih).astype(float), np.nan)
            vol_dry10 = np.nanmean(V[t - 9:t + 1], axis=0) / np.nanmean(V[t - 59:t - 9], axis=0)
            span = AH[t] - AL[t]; clv = np.where(span > 0, (AC[t] - AL[t]) / span, np.nan)
            bo_q3 = anyw & (AC[t] > hi) & (clv >= 0.75) & (self.VOLX[t] >= 1.5)
            to_spike = TO[t] / np.nanmedian(TO[t - 50:t], axis=0)
            undercut = (AL[t - 4:t + 1] < E20[t - 4:t + 1]).any(axis=0) & (AC[t] > E20[t])
            y = np.log(AC[t - 59:t + 1]); f = np.isfinite(y); n = f.sum(axis=0); x = np.arange(60, dtype=float)[:, None]
            xm = (f * x).sum(0) / n; ym = np.where(f, y, 0).sum(0) / n; dx = np.where(f, x - xm, 0); dy = np.where(f, y - ym, 0)
            sxx = (dx * dx).sum(0); sxy = (dx * dy).sum(0); syy = (dy * dy).sum(0); ok = (n >= 50) & (syy > 0)
            lin_r2 = np.where(ok, sxy * sxy / (sxx * syy), np.nan); lin_slope = np.where(n >= 50, sxy / sxx, np.nan)
            sp = AH[t - 19:t + 1] - AL[t - 19:t + 1]; wk = np.where(sp > 0, (AH[t - 19:t + 1] - np.maximum(AO[t - 19:t + 1], AC[t - 19:t + 1])) / sp, np.nan); wick20 = np.nanmean(wk, axis=0)
            fc = np.isfinite(AC[t - 19:t + 1]); ema20_share = ((AC[t - 19:t + 1] > E20[t - 19:t + 1]) & fc).sum(0) / fc.sum(0)
            above_emas = (AC[t] > E10[t]) & (AC[t] > E20[t]) & (AC[t] > E50[t])
        f14 = {"m_perm": np.full(N, float(m_perm)), "stage2": stage2.astype(float), "leg": leg, "leg_big": leg_big, "base_depth": base_depth, "base_len": base_len, "vol_dry10": vol_dry10,
               "bo_q3": bo_q3.astype(float), "to_spike": to_spike, "undercut": undercut.astype(float), "lin_r2": lin_r2, "wick20": wick20, "ema20_share": ema20_share, "above_emas": above_emas.astype(float)}
        M = np.column_stack([np.where(np.isfinite(f14[k]), f14[k], np.nan) for k in NEW]).astype(np.float32)
        return M, {"lin_slope": lin_slope, "ma200": ma200}


def plain_check(P, ctx, nm, samples, rng):
    """second route: the 14 measures recomputed with plain loops for one stock-evening at a time (EMAs rebuilt from the slice start by a loop)"""
    AC, AO, AH, AL, V, TO, RG = P.AC, P.AO, P.AH, P.AL, P.V, P.TO, P.rng; mkt = ctx["mkt"]; keys = list(NEW); bad = defaultdict(int); n_ok = 0; worst = {}
    def mean(xs): xs = [x for x in xs if np.isfinite(x)]; return sum(xs) / len(xs) if xs else np.nan
    def emas(j, n, upto):
        a = 2.0 / (n + 1); e = np.nan; out = []
        for k in range(upto + 1):
            x = AC[k, j]
            if np.isfinite(x): e = x if not np.isfinite(e) else e + a * (x - e)
            out.append(e)
        return out
    for t, j in samples:
        e10, e20, e50 = emas(j, 10, t), emas(j, 20, t), emas(j, 50, t); c = lambda k: AC[k, j]
        mp = not (mkt[t] < sum(mkt[t - 9:t + 1]) / 10 and mkt[t] < sum(mkt[t - 19:t + 1]) / 20)
        st2 = c(t) > mean([c(k) for k in range(t - 149, t + 1)]) and mean([c(k) for k in range(t - 199, t + 1)]) > mean([c(k) for k in range(t - 219, t - 19)])
        ih, hv = None, -np.inf
        for k in range(t - 60, t):
            if np.isfinite(c(k)) and c(k) > hv: ih, hv = k, c(k)
        il, lv = None, np.inf
        for k in range(ih - 60, ih):
            if np.isfinite(c(k)) and c(k) < lv: il, lv = k, c(k)
        leg = 100 * (hv / lv - 1); big = 0
        for k in range(il + 1, ih + 1):
            us = mean([RG[q, j] for q in range(k - 19, k + 1)]); v50 = mean([V[q, j] for q in range(k - 50, k)]); mv = 100 * (c(k) / c(k - 1) - 1) / us
            if np.isfinite(mv) and mv >= 2 and V[k, j] / v50 >= 1.5: big += 1
        ml = min([AL[k, j] for k in range(ih + 1, t + 1) if np.isfinite(AL[k, j])], default=np.nan); depth = 100 * (1 - ml / hv); blen = t - ih
        vd = mean([V[k, j] for k in range(t - 9, t + 1)]) / mean([V[k, j] for k in range(t - 59, t - 9)])
        rg = AH[t, j] - AL[t, j]; v50t = mean([V[q, j] for q in range(t - 50, t)])
        bo = c(t) > hv and rg > 0 and (c(t) - AL[t, j]) / rg >= 0.75 and V[t, j] / v50t >= 1.5
        tos = [TO[k, j] for k in range(t - 50, t) if np.isfinite(TO[k, j])]; tsp = TO[t, j] / float(np.median(tos))
        uc = any(AL[k, j] < e20[k] for k in range(t - 4, t + 1)) and c(t) > e20[t]
        pts = [(k - (t - 59), np.log(c(k))) for k in range(t - 59, t + 1) if np.isfinite(c(k))]
        xs = [p[0] for p in pts]; ys = [p[1] for p in pts]; xm = sum(xs) / len(xs); ym = sum(ys) / len(ys)
        sxx = sum((a - xm) ** 2 for a in xs); sxy = sum((a - xm) * (b - ym) for a, b in pts); syy = sum((b - ym) ** 2 for b in ys); r2 = sxy * sxy / (sxx * syy) if len(pts) >= 50 and syy > 0 else np.nan
        wks = [(AH[k, j] - max(AO[k, j], c(k))) / (AH[k, j] - AL[k, j]) for k in range(t - 19, t + 1) if AH[k, j] - AL[k, j] > 0]; wk = sum(wks) / len(wks) if wks else np.nan
        fin = [k for k in range(t - 19, t + 1) if np.isfinite(c(k))]; es = sum(1 for k in fin if c(k) > e20[k]) / len(fin)
        ae = c(t) > e10[t] and c(t) > e20[t] and c(t) > e50[t]
        ref = {"m_perm": float(mp), "stage2": float(st2), "leg": leg, "leg_big": float(big), "base_depth": depth, "base_len": float(blen), "vol_dry10": vd, "bo_q3": float(bo), "to_spike": tsp,
               "undercut": float(uc), "lin_r2": r2, "wick20": wk, "ema20_share": es, "above_emas": float(ae)}
        M, _ = nm(t); n_ok += 1
        for i, k in enumerate(keys):
            a, b = float(M[j, i]), float(ref[k])
            same = (not np.isfinite(a) and not np.isfinite(b)) or (np.isfinite(a) and np.isfinite(b) and abs(a - b) <= 1e-4 * max(1.0, abs(b)))
            if not same: bad[k] += 1; worst.setdefault(k, [P.dates[t], str(P.syms[j]), a, b])
    return {"stock_evenings": n_ok, "measures": len(keys), "mismatches": dict(bad), "first_mismatch": {k: [str(v[0]), v[1], v[2], v[3]] for k, v in worst.items()}}


def r2a(out):
    os.environ["STALK_SINCE"] = "2020-04-01"; os.environ["STALK_UNTIL"] = "2026-11-20"
    import panel_ca, runner_model_core as RMC
    from sklearn.ensemble import HistGradientBoostingClassifier
    from sklearn.inspection import permutation_importance
    log("R2a: loading O2's slice"); P = panel_ca.load_panel(); dates = [str(d) for d in P.dates]; T = P.T; AO, AC, AH, AL, RG = P.AO, P.AC, P.AH, P.AL, P.rng
    ctx = RMC.context(P); nm = New14(P, ctx); breadth = ctx["breadth"]; log("context built", T, P.N, ctx["fund_source"])
    FE = RMC.FEATS + list(NEW); NAMES = {**RMC.NAMES, **NEW}; fi = {k: i for i, k in enumerate(FE)}; X, Y, FELL, X60, X20, TT, YR, JJ = [], [], [], [], [], [], [], []; grid = []
    for t in range(ctx["first_evening"], T - 1 - LONG, STEP):
        u = ctx["U"][t]; e = t + 1
        with np.errstate(all="ignore"):
            o = AO[e]; path = AC[e:e + LONG] / o - 1; good = u & np.isfinite(o) & (AH[e] != AL[e]) & np.isfinite(path[LONG - 1])
            if good.sum() < 200: continue
            runner, fell = RMC.own_flags(path, np.nanmean(RG[t - 19:t + 1], axis=0))
            x60 = 100 * (path[LONG - 1] - float(np.nanmean(path[LONG - 1][good]))); x20 = 100 * (path[19] - float(np.nanmean(path[19][good])))
        M38, _ = RMC.measures(P, t); M14, _ = nm(t); idx = np.nonzero(good)[0]; grid.append(t)
        X.append(np.hstack([M38[idx], M14[idx]])); Y.append(runner[idx]); FELL.append(fell[idx]); X60.append(x60[idx]); X20.append(x20[idx]); TT.append(np.full(idx.size, t)); YR.append(np.full(idx.size, int(dates[e][:4]))); JJ.append(idx)
    X = np.vstack(X); Y = np.concatenate(Y).astype(int); FELL = np.concatenate(FELL); X60 = np.concatenate(X60); X20 = np.concatenate(X20); TT = np.concatenate(TT); YR = np.concatenate(YR); JJ = np.concatenate(JJ)
    log("rows", X.shape, "evenings", len(grid))
    # second route on the 14: plain loops on a sample of row stock-evenings
    crng = np.random.default_rng(SEED_R); smp = crng.choice(len(Y), 300, replace=False); samples = [(int(TT[i]), int(JJ[i])) for i in smp]
    chk = plain_check(P, ctx, nm, samples, crng)
    chk["matrix_rows_equal_plain"] = int(sum(1 for i, (t, j) in zip(smp, samples) if np.allclose(np.nan_to_num(X[i, 38:], nan=-7.0), np.nan_to_num(nm(t)[0][j], nan=-7.0))))
    out["_checks"] = {"new14_plain_loops_R2a_rows": chk}; log("plain check", chk)
    rng = np.random.default_rng(SEED_R); years = {}; per = []; weights = {}; left = {}; base_cols = list(range(38)); plus_cols = list(range(len(FE)))
    for yr in YEARS:
        first = next((i for i, d in enumerate(dates) if d[:4] == yr), None); te = YR == int(yr); tr = TT + LONG + 1 < first
        if te.sum() == 0 or tr.sum() < 50000: years[yr] = {"note": "not enough rows", "train_rows": int(tr.sum())}; continue
        sc = {}; models = {}
        for name, cols in (("base", base_cols), ("plus", plus_cols)):
            use = [i for i in cols if np.unique(X[tr][:, i][np.isfinite(X[tr][:, i])]).size >= 2]; left.setdefault(yr, {})[name] = [FE[i] for i in cols if i not in use]
            model = _Cols(HistGradientBoostingClassifier(max_depth=4, learning_rate=0.05, max_iter=300, min_samples_leaf=200, l2_regularization=1.0, random_state=SEED), use).fit(X[tr], Y[tr])
            sc[name] = model.predict_proba(X[te])[:, 1]; models[name] = model; log("fold", yr, name, "train", int(tr.sum()), "rounds", int(model.m.n_iter_))
        tt = TT[te]; yy, ff, xx, x2 = Y[te], FELL[te], X60[te], X20[te]; r63, ryr = X[te][:, fi["rk63"]], X[te][:, fi["rkyear"]]; rows = []
        for t in sorted(set(tt.tolist())):
            m = np.nonzero(tt == t)[0]; pick = lambda v: m[np.argsort(-np.nan_to_num(v[m], nan=-1e9))[:TOPN]]
            sel = {"base": pick(sc["base"]), "plus": pick(sc["plus"]), "strong63": pick(r63), "strongyear": pick(ryr)}
            row = {"t": int(t), "year": yr, "state": "helping" if breadth[t] >= 60 else "hurting" if breadth[t] <= 40 else "mixed", "n": int(m.size), "any_run": float(yy[m].mean()), "any_fell": float(ff[m].mean()), "any_x20": float(np.nanmean(x2[m]))}
            for k, ix in sel.items(): row[k + "_run"] = float(yy[ix].mean()); row[k + "_fell"] = float(ff[ix].mean()); row[k + "_x60"] = float(np.nanmean(xx[ix])); row[k + "_x20"] = float(np.nanmean(x2[ix]))
            rows.append(row)
        per += rows; mean = lambda k: 100 * float(np.mean([r[k] for r in rows])); mx = lambda k: float(np.mean([r[k] for r in rows]))
        years[yr] = {"train_rows": int(tr.sum()), "test_rows": int(te.sum()), "test_evenings": len(rows), "any_stock": {"runners_per_100": round(mean("any_run"), 2), "fell_first_per_100": round(mean("any_fell"), 2), "after_20_vs_average_net_pct": round(mx("any_x20") - COST, 3)},
                     **{k: {"runners_per_100": round(mean(k + "_run"), 2), "fell_first_per_100": round(mean(k + "_fell"), 2), "after_60_vs_average_pct": round(mx(k + "_x60"), 3), "after_20_vs_average_net_pct": round(mx(k + "_x20") - COST, 3)} for k in ("base", "plus", "strongyear", "strong63")},
                     "_plus_minus_base_runners_unrounded": mean("plus_run") - mean("base_run")}
        # permutation weights of all 52 measures (PLUS), this test year
        fr = np.random.default_rng(SEED); sub = np.nonzero(te)[0]; sub = sub[fr.permutation(sub.size)[:60000]]
        imp = permutation_importance(models["plus"], X[sub], Y[sub], scoring="average_precision", n_repeats=3, random_state=SEED); order = np.argsort(-imp.importances_mean)
        weights[yr] = [{"rank": r + 1, "key": FE[i], "measure": NAMES[FE[i]], "checklist": FE[i] in NEW, "weight": round(float(imp.importances_mean[i]), 5)} for r, i in enumerate(order)]; log("weights", yr)
    A = lambda k: np.array([r[k] for r in per])
    # ---- the registered reading, first draw of the generator
    wins = sum(1 for y in YEARS if "plus" in years.get(y, {}) and years[y]["_plus_minus_base_runners_unrounded"] > 0)
    diff = [round(100 * v, 2) for v in bblock(A("plus_run") - A("base_run"), rng)]; x60p, x60b = float(A("plus_x60").mean()), float(A("base_x60").mean())
    passed = wins >= 3 and diff[1] > 0 and x60p >= x60b
    out["R2a_reading"] = {"registered_text": "the posts' measures add something if PLUS's 20 a night hold more own-unit runners than BASE's 20 in 3 or more of the 4 test years, AND the pooled difference has its 90% range above zero (moving-block bootstrap over test evenings, blocks of 20 evenings, 2,000 draws, seed 20261123), AND PLUS's 60-session result against the average stock is not below BASE's. Otherwise not shown here.",
                          "years_plus_ahead_of_base": wins, "of": sum(1 for y in YEARS if "plus" in years.get(y, {})), "pooled_plus_minus_base_runners_per_100": diff, "pooled_after_60_vs_average_pct": {"plus": round(x60p, 3), "base": round(x60b, 3)},
                          "word": "the posts' measures add something" if passed else "not shown here"}
    # ---- beside it: pooled and by market state, with ranges
    lists = ("base", "plus", "strongyear")
    def block(sel):
        rows_ = [r for r in per if sel(r)]
        if not rows_: return {"test_evenings": 0}
        a = lambda k: np.array([r[k] for r in rows_]); d = {"test_evenings": len(rows_), "any_stock": {"runners_per_100": [round(100 * v, 2) for v in bblock(a("any_run"), rng)], "fell_first_per_100": [round(100 * v, 2) for v in bblock(a("any_fell"), rng)], "after_20_vs_average_net_pct": round(float(a("any_x20").mean()) - COST, 3)}}
        for k in lists:
            d[k] = {"runners_per_100": [round(100 * v, 2) for v in bblock(a(k + "_run"), rng)], "fell_first_per_100": [round(100 * v, 2) for v in bblock(a(k + "_fell"), rng)],
                    "after_60_vs_average_pct": bblock(a(k + "_x60"), rng), "after_20_vs_average_net_pct": bblock(a(k + "_x20") - COST, rng)}
        d["plus_minus_base"] = {"runners_per_100": [round(100 * v, 2) for v in bblock(a("plus_run") - a("base_run"), rng)], "fell_first_per_100": [round(100 * v, 2) for v in bblock(a("plus_fell") - a("base_fell"), rng)],
                                "after_60_vs_average_pct": bblock(a("plus_x60") - a("base_x60"), rng), "after_20_vs_average_pct": bblock(a("plus_x20") - a("base_x20"), rng)}
        d["plus_minus_strongyear_runners_per_100"] = [round(100 * v, 2) for v in bblock(a("plus_run") - a("strongyear_run"), rng)]; d["plus_minus_any_runners_per_100"] = [round(100 * v, 2) for v in bblock(a("plus_run") - a("any_run"), rng)]
        return d
    out["R2a_pooled"] = block(lambda r: True); out["R2a_by_state"] = {s: block(lambda r, s=s: r["state"] == s) for s in ("helping", "mixed", "hurting")}
    for y in years: years[y].pop("_plus_minus_base_runners_unrounded", None)
    out["R2a_years"] = years; out["R2a_left_out_columns"] = left; out["R2a_weights_plus"] = weights
    out["R2a_checklist_ranks"] = {y: {w["key"]: w["rank"] for w in weights[y] if w["checklist"]} for y in weights}
    # ---- BASE against O2's published file (O's own rounding and O's own iid bootstrap, seed 20261122)
    o2 = json.loads(O2_JSON.read_text(encoding="utf-8")); comp = []; n_same = 0
    for yr in YEARS:
        rows = [r for r in per if r["year"] == yr]; mean = lambda k: round(100 * float(np.mean([r[k] for r in rows])), 1); mx = lambda k: round(float(np.mean([r[k] for r in rows])), 2)
        mine = {"train_rows": years[yr]["train_rows"], "test_evenings": len(rows), "any_stock_runners_per_100": mean("any_run"), "any_stock_fell_first_per_100": mean("any_fell"),
                **{k2: {"runners_per_100": mean(k + "_run"), "fell_first_per_100": mean(k + "_fell"), "after_60_vs_average_pct": mx(k + "_x60")} for k, k2 in (("base", "model"), ("strong63", "strong63"), ("strongyear", "strongyear"))}}
        def flat(d, p=""): return {**{p + k: v for k, v in d.items() if not isinstance(v, dict)}, **{q: w for k, v in d.items() if isinstance(v, dict) for q, w in flat(v, p + k + ".").items()}}
        a, b = flat(mine), flat(o2["years"][yr])
        for k in sorted(b):
            same = a.get(k) == b[k]; n_same += same
            if not same: comp.append({"year": yr, "figure": k, "this_run": a.get(k), "o2_file": b[k]})
    orng = np.random.default_rng(SEED)
    def oboot(ka, kb):
        a = np.array([r[ka] for r in per]); b = np.array([r[kb] for r in per]); n = len(a); idx = orng.integers(0, n, (2000, n)); d = (a[idx].mean(1) - b[idx].mean(1)) * 100
        return {"difference_per_100": round(100 * float(a.mean() - b.mean()), 2), "range90": [round(float(np.percentile(d, 5)), 2), round(float(np.percentile(d, 95)), 2)]}
    mine_p = {"test_evenings": len(per), "model": round(100 * float(A("base_run").mean()), 1), "strong63": round(100 * float(A("strong63_run").mean()), 1), "strongyear": round(100 * float(A("strongyear_run").mean()), 1), "any_stock": round(100 * float(A("any_run").mean()), 1),
              "model_minus_strong63": oboot("base_run", "strong63_run"), "model_minus_strongyear": oboot("base_run", "strongyear_run"), "model_minus_any_stock": oboot("base_run", "any_run")}
    pooled_same = all(mine_p[k] == o2["pooled"][k] for k in mine_p)
    out["BASE_vs_O2"] = {"rows_this_run": int(len(Y)), "rows_o2": o2["_meta"]["rows"], "evenings_this_run": len(grid), "evenings_o2": o2["_meta"]["evenings"], "store": f"{dates[0]} .. {dates[-1]}", "store_o2": o2["_meta"]["store"],
                         "per_year_figures_compared": n_same + len(comp), "per_year_figures_identical": n_same, "differences": comp, "pooled_identical_incl_O_bootstrap": pooled_same, "pooled_this_run": mine_p,
                         "word": "BASE reproduces O2's published figures" if not comp and pooled_same and len(Y) == o2["_meta"]["rows"] else "BASE does NOT reproduce O2 exactly (see differences)"}
    out["_meta"]["R2a"] = {"store": f"{dates[0]} .. {dates[-1]} ({T} sessions)", "rows": int(len(Y)), "evenings": len(grid), "measures_base": 38, "measures_plus": len(FE), "fund_list": ctx["fund_source"],
                           "runners_per_100_all_rows": round(100 * float(Y.mean()), 2), "measure_coverage_finite_share": {k: round(float(np.isfinite(X[:, fi[k]]).mean()), 4) for k in NEW},
                           "measure_middle_values": {k: [round(float(np.nanpercentile(X[:, fi[k]], q)), 3) for q in (10, 50, 90)] for k in NEW}}
    log("R2a done", out["R2a_reading"]["word"], out["BASE_vs_O2"]["word"])


RULES = ("HASEEB_3Q", "QUALITY", "YASH_SMALL_ACCOUNT")


def r2b(out):
    os.environ["STALK_SINCE"] = "2019-06-01"; os.environ["STALK_UNTIL"] = "2026-11-20"
    import panel_ca, runner_model_core as RMC
    log("R2b: loading the 2019-06 slice"); P = panel_ca.load_panel(); dates = [str(d) for d in P.dates]; T, N = P.T, P.N; AO, AC, AH, AL, RG = P.AO, P.AC, P.AH, P.AL, P.rng
    ctx = RMC.context(P); nm = New14(P, ctx); breadth = ctx["breadth"]; ki = {k: i for i, k in enumerate(RMC.FEATS)}; ni = {k: i for i, k in enumerate(NEW)}
    t21 = next(i for i, d in enumerate(dates) if d >= "2021-01-01"); t_last = T - 2 - LONG; t0 = t21 - 25; assert t0 - 220 >= 0 and t0 >= 252
    log("R2b evenings", dates[t21], "..", dates[t_last], "store", dates[0], dates[-1])
    COND = {r: np.zeros((T, N), bool) for r in RULES}; UND = np.zeros((T, N), bool); CON = np.full((T, N), np.nan, np.float32); VD = np.full((T, N), np.nan, np.float32)
    for t in range(t0 - 10, t_last + 1):
        M38, u = RMC.measures(P, t); M14, aux = nm(t); g = lambda k: M38[:, ki[k]]; h = lambda k: M14[:, ni[k]]
        UND[t] = h("undercut") == 1; CON[t] = g("contract"); VD[t] = h("vol_dry10")
        if t < t0: continue
        with np.errstate(all="ignore"):
            ma50 = np.nanmean(AC[t - 49:t + 1], axis=0); m_perm = h("m_perm") == 1; vd_prev = VD[t - 1]
            has = (u & (g("under_high") >= -15) & (AC[t] > ma50) & (ma50 > aux["ma200"]) & (h("leg") >= 30) & (h("leg_big") >= 2) & (h("base_depth") <= 20) & (h("base_len") >= 5) & (vd_prev <= 0.8) & (h("bo_q3") == 1) & m_perm)
            wmed = np.nanmedian(h("wick20")[u]); hi20 = np.nanmax(AC[t - 19:t + 1], axis=0)
            qua = (u & m_perm & (g("g_rank") >= 80) & (h("stage2") == 1) & (h("lin_r2") >= 0.8) & (aux["lin_slope"] > 0) & (h("wick20") < wmed) & (g("contract") <= 0.8) & (h("above_emas") == 1) & (g("vol_x") >= 1.5) & (AC[t] >= 0.97 * hi20))
            urank = RMC.pct_rank(g("usual"), u); hc20 = np.nanmax(AC[t - 20:t], axis=0)
            yas = (u & (urank >= 200.0 / 3) & ((h("to_spike") >= 3) | (g("liq_chg") >= 2)) & UND[t - 9:t + 1].any(axis=0) & (CON[t - 9:t + 1] <= 0.7).any(axis=0) & (AC[t] > hc20))
        COND["HASEEB_3Q"][t], COND["QUALITY"][t], COND["YASH_SMALL_ACCOUNT"][t] = has, qua, yas
        if t >= t21 and (t - t21) % 97 == 0: log("evening", dates[t], {r: int(COND[r][t].sum()) for r in RULES})
    # counted signals, outcomes
    SIG = {r: [] for r in RULES}; EVN = []; NOOUT = {r: 0 for r in RULES}
    for t in range(t21, t_last + 1):
        e = t + 1; u = ctx["U"][t]
        with np.errstate(all="ignore"):
            o = AO[e]; path = AC[e:e + LONG] / o - 1; good = u & np.isfinite(o) & (AH[e] != AL[e]) & np.isfinite(path[LONG - 1]); usual0 = np.nanmean(RG[t - 19:t + 1], axis=0)
            runner, fell = RMC.own_flags(path, usual0); a60 = float(np.nanmean(path[LONG - 1][good])) if good.any() else np.nan; a20 = float(np.nanmean(path[19][good])) if good.any() else np.nan
        st = "helping" if breadth[t] >= 60 else "hurting" if breadth[t] <= 40 else "mixed"; yr = int(dates[e][:4])
        EVN.append({"t": t, "year": yr, "state": st, "any_run": float(runner[good].mean()) if good.any() else np.nan, "any_fell": float(fell[good].mean()) if good.any() else np.nan, "n_any": int(good.sum())})
        for r in RULES:
            cnt = COND[r][t] & ~COND[r][t - 20:t].any(axis=0)
            for j in np.nonzero(cnt)[0]:
                if not good[j]: NOOUT[r] += 1; continue
                SIG[r].append({"t": t, "j": int(j), "year": yr, "state": st, "run": bool(runner[j]), "fell": bool(fell[j]), "x60": 100 * (path[LONG - 1][j] - a60), "x20": 100 * (path[19][j] - a20) if np.isfinite(path[19][j]) else np.nan,
                               "any_run": EVN[-1]["any_run"], "any_fell": EVN[-1]["any_fell"], "usual0": float(usual0[j])})
    # second route: the runner flag of every signal by edge hunt O2's loop-form outcome (runner_model_core.own_outcome), and the rules re-read by plain code for a sample
    chk = {}
    for r in RULES:
        agree = 0
        for s in SIG[r]:
            t, j = s["t"], s["j"]; res, _ = RMC.own_outcome(AC[t + 1:t + 1 + LONG, j] / AO[t + 1, j], s["usual0"]); agree += (res == "runner") == s["run"] and (res == "fell first") == s["fell"]
        chk[r] = {"signals": len(SIG[r]), "runner_flags_equal_loop_outcome": agree}
    out["_checks"]["R2b_outcome_flags_by_loop"] = chk
    # rules re-read with plain per-stock code on a sample of fired and not-fired universe stock-evenings
    crng = np.random.default_rng(SEED_R); rule_chk = {r: {"checked": 0, "agree": 0, "disagree": []} for r in RULES}
    def plain_rules(t, j):
        c = lambda k: AC[k, j]; M38, u = RMC.measures(P, t); M14, aux = nm(t); g = lambda k: float(M38[j, ki[k]]); h = lambda k: float(M14[j, ni[k]])
        ma = lambda n, end: np.mean([c(k) for k in range(end - n + 1, end + 1) if np.isfinite(c(k))])
        hi250 = max(c(k) for k in range(t - 249, t + 1) if np.isfinite(c(k))); vdp = float(nm(t - 1)[0][j, ni["vol_dry10"]])
        has = bool(u[j]) and h("m_perm") == 1 and c(t) >= 0.85 * hi250 and c(t) > ma(50, t) and ma(50, t) > ma(200, t) and h("leg") >= 30 and h("leg_big") >= 2 and h("base_depth") <= 20 and h("base_len") >= 5 and vdp <= 0.8 and h("bo_q3") == 1
        uu = np.nonzero(u)[0]; wks = sorted(float(M14[q, ni["wick20"]]) for q in uu if np.isfinite(M14[q, ni["wick20"]])); wmed = float(np.median(wks))
        hi20 = max(c(k) for k in range(t - 19, t + 1) if np.isfinite(c(k)))
        qua = bool(u[j]) and h("m_perm") == 1 and g("g_rank") >= 80 and h("stage2") == 1 and h("lin_r2") >= 0.8 and aux["lin_slope"][j] > 0 and h("wick20") < wmed and g("contract") <= 0.8 and h("above_emas") == 1 and g("vol_x") >= 1.5 and c(t) >= 0.97 * hi20
        us = [float(M38[q, ki["usual"]]) for q in uu if np.isfinite(M38[q, ki["usual"]])]; below = sum(1 for v in us if v < float(M38[j, ki["usual"]]))
        rank = 100.0 * below / (len(us) - 1) if np.isfinite(M38[j, ki["usual"]]) else np.nan
        und = any(float(nm(k)[0][j, ni["undercut"]]) == 1 for k in range(t - 9, t + 1)); con = any(float(RMC.measures(P, k)[0][j, ki["contract"]]) <= 0.7 for k in range(t - 9, t + 1))
        yas = bool(u[j]) and rank >= 200.0 / 3 and (h("to_spike") >= 3 or g("liq_chg") >= 2) and und and con and c(t) > max(c(k) for k in range(t - 20, t) if np.isfinite(c(k)))
        return {"HASEEB_3Q": has, "QUALITY": qua, "YASH_SMALL_ACCOUNT": yas}
    picks = []
    for r in RULES:
        fired = [(s["t"], s["j"]) for s in SIG[r]]; picks += [fired[i] for i in crng.choice(len(fired), min(8, len(fired)), replace=False)] if fired else []
    evs = crng.choice(np.arange(t21, t_last + 1), 6, replace=False)
    for t in evs: uu = np.nonzero(ctx["U"][int(t)])[0]; picks += [(int(t), int(j)) for j in crng.choice(uu, 4, replace=False)]
    for t, j in picks:
        pr = plain_rules(t, j)
        for r in RULES:
            rule_chk[r]["checked"] += 1; same = pr[r] == bool(COND[r][t, j]); rule_chk[r]["agree"] += same
            if not same: rule_chk[r]["disagree"].append([dates[t], str(P.syms[j])])
    out["_checks"]["R2b_rules_plain_code_sample"] = rule_chk
    # tables
    rng = np.random.default_rng(SEED_R); ev_t = np.array([e["t"] for e in EVN]); pos = {t: i for i, t in enumerate(ev_t.tolist())}
    def cell(sigs, evsel):
        n = len(sigs); d = {"signals": n}
        if n < MIN_CELL: d["note"] = "under 100 signals: count only"; return d
        ne = len(ev_t); k = np.zeros(ne); run = np.zeros(ne); fl = np.zeros(ne); x60 = np.zeros(ne); x20 = np.zeros(ne); k20 = np.zeros(ne); arun = np.zeros(ne); afl = np.zeros(ne)
        for s in sigs:
            i = pos[s["t"]]; k[i] += 1; run[i] += s["run"]; fl[i] += s["fell"]; x60[i] += s["x60"]; arun[i] += s["any_run"]; afl[i] += s["any_fell"]
            if np.isfinite(s["x20"]): x20[i] += s["x20"] - COST; k20[i] += 1
        keep = np.array([evsel(e) for e in EVN])
        k, run, fl, x60, x20, k20, arun, afl = (v[keep] for v in (k, run, fl, x60, x20, k20, arun, afl))
        d.update({"evenings_with_a_signal": int((k > 0).sum()), "runners_per_100": [round(100 * v, 2) for v in bratio(run, k, rng)], "fell_first_per_100": [round(100 * v, 2) for v in bratio(fl, k, rng)],
                  "after_60_vs_average_pct": bratio(x60, k, rng), "after_20_vs_average_net_pct": bratio(x20, k20, rng),
                  "any_stock_same_evenings": {"runners_per_100": round(100 * float(arun.sum() / k.sum()), 2), "fell_first_per_100": round(100 * float(afl.sum() / k.sum()), 2), "after_60_vs_average_pct": 0.0, "after_20_vs_average_net_pct": -COST},
                  "runners_minus_any_stock_per_100": [round(100 * v, 2) for v in bratio(run - arun, k, rng)], "fell_first_minus_any_stock_per_100": [round(100 * v, 2) for v in bratio(fl - afl, k, rng)]})
        return d
    res = {}
    for r in RULES:
        S = SIG[r]; yrs = sorted(set(s["year"] for s in S) | set(e["year"] for e in EVN))
        res[r] = {"counted_signals_with_outcome": len(S), "signals_without_outcome_next_bar_or_60th_close_missing": NOOUT[r], "stocks": len(set(s["j"] for s in S)),
                  "all": cell(S, lambda e: True), "by_year": {str(y): cell([s for s in S if s["year"] == y], lambda e, y=y: e["year"] == y) for y in yrs},
                  "by_state": {st: cell([s for s in S if s["state"] == st], lambda e, st=st: e["state"] == st) for st in ("helping", "mixed", "hurting")},
                  "by_year_and_state_counts": {str(y): {st: sum(1 for s in S if s["year"] == y and s["state"] == st) for st in ("helping", "mixed", "hurting")} for y in yrs}}
    anyall = {"evenings": len(EVN), "runners_per_100_evening_mean": round(100 * float(np.nanmean([e["any_run"] for e in EVN])), 2), "fell_first_per_100_evening_mean": round(100 * float(np.nanmean([e["any_fell"] for e in EVN])), 2),
              "evenings_by_state": {st: sum(1 for e in EVN if e["state"] == st) for st in ("helping", "mixed", "hurting")}}
    out["R2b"] = {"evenings": f"{dates[t21]} .. {dates[t_last]}", "store": f"{dates[0]} .. {dates[-1]} ({T} sessions)", "any_universe_stock_all_evenings": anyall, "rules": res}
    out["_meta"]["R2b"] = {"store": f"{dates[0]} .. {dates[-1]}", "fund_list": ctx["fund_source"], "first_evening": dates[t21], "last_evening_with_outcome": dates[t_last]}
    log("R2b done", {r: res[r]["counted_signals_with_outcome"] for r in RULES})


def main():
    if hashlib.md5(REG.read_bytes()).hexdigest() != REG_MD5: raise SystemExit("the registration file changed: nothing is run")
    out = {"_meta": {"built_by": "tools/research/edge_hunt_r2.py", "registration": str(REG.relative_to(ROOT)), "registration_md5": REG_MD5, "cost_pct": COST, "top_n": TOPN,
                     "bootstrap": f"moving blocks of {BLOCK} consecutive evenings, {DRAWS} draws, seed {SEED_R}, 90% range = 5th to 95th percentile", "model": "HistGradientBoosting depth 4, learning rate 0.05, 300 rounds, 200 rows a leaf, L2 1.0, seed 20261122",
                     "checklist_measures": NEW}}
    only = sys.argv[1] if len(sys.argv) > 1 else "all"
    if only in ("all", "a"): r2a(out)
    if only in ("all", "b"):
        out.setdefault("_checks", {}); r2b(out)
    if only == "all": OUT.write_text(json.dumps(out, indent=1, default=float), encoding="utf-8"); log("wrote", OUT)
    else: p = Path(os.environ.get("R2_PART_OUT", "/dev/stdout")); p.write_text(json.dumps(out, indent=1, default=float), encoding="utf-8")


if __name__ == "__main__":
    main()
