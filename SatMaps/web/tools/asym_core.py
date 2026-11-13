#!/usr/bin/env python3
"""Asymmetry core (13 Nov 2026): every outcome measured in units of the trade's own risk (R), as a first-passage question.

A long trade in symbol j is entered on session e at `entry` (adjusted price) with an initial stop `stop` below it; risk per share
r = entry - stop. "+kR" is the price entry + k*r. Pure functions on the stalk_core panel (numpy only). Two implementations of the
same rules: plain per-trade loops (first_passage, realized: the reference, unit-tested by hand in test_asym_core.py) and a vectorised
one (simulate: one entry session, many stocks; used by the map for speed). test_asym_core.py asserts the two agree trade by trade.

BAR RULES (both implementations)
  Bars walked: u = e .. e+horizon-1, capped at the last session in the store ("truncated" when capped). For an entry at the open
  the whole entry bar counts; for an entry at the close (fill="close") the entry bar does not count, so the walk starts at e+1.
  A session with no close (NaN) is skipped.
  On each bar, in this order:
    1. open at or below the stop: exit at the open, R = (open - entry) / r (worse than -1 on a gap).
    2. open at or above a target: that target is reached at the open (the open is the first price of the bar, so this is
       unambiguous). For the FIX exits the sale fills at the OPEN, R = (open - entry) / r, above k: a resting limit order above
       the market fills at the open when the stock gaps through it.
    3. low at or below the stop: exit at the stop, -1R (or the trailed stop's R). If the same bar's high also reaches a target
       not yet reached, the STOP is assumed first (conservative) and the bar is counted as "ambiguous".
    4. otherwise each +kR level the high reaches is recorded (first passage) / the target sale fills at the level (FIX, HALF3).
    5. close-based rules last: TRAIL activation (close >= +2R), EMA10 exit at the close.
  Session counts ("t_hit", "t_exit") are u - e: 0 = the entry session itself.
  Not fillable: no open/close on the entry session, or high == low on the entry session (locked at one price).
  Mark at the horizon: the last close printed inside the walk ("stale" when the horizon session itself has no print).

EXIT RULES (all with the initial stop)
  FIX3 / FIX5   sell all at +3R / +5R
  TRAIL_LOW5    the stop never moves to breakeven; once a close is at or above +2R, from the next session the stop is the lowest
                low of the 5 sessions before that session, and it only ratchets up (never below the initial stop)
  TRAIL_EMA10   from the 4th session (u >= e+3), exit at the close on the first close under the 10-day exponential average
  HALF3_TRAIL   sell half at +3R, the rest by TRAIL_LOW5 (trail active from the start of the trade, as in TRAIL_LOW5)
  TIME10        stop, else the close of the 10th session (u = e+9; the old studies' exit)
COST: 0.40% of the entry price for the round trip, in R = 0.004 * entry / r (a tight stop pays more cost in R).
"""
import warnings
import numpy as np

KS = (2, 3, 5, 8)
EXITS = ("FIX3", "FIX5", "TRAIL_LOW5", "TRAIL_EMA10", "HALF3_TRAIL", "TIME10")
COST = 0.004
HORIZON = 40
STOP_KINDS = ("ADR1", "ADR15", "LOW3", "DAYLOW", "MID", "CL15", "LOW5P")
FLOOR_ADR, CEIL_ADR = 0.5, 2.5
TYPES = ["YOUNG", "BOUNCE", "IN_MOTION", "NEAR_HIGH", "PULLBACK", "QUIET"]
STATES = ["rising", "choppy", "falling"]


def cost_r(entry, r):
    return COST * entry / r


def ema10(P):
    """10-day exponential average of the adjusted close, seeded at each stock's first close, carried over missing sessions
    (same recursion as tools/research/asymmetry_engines.py). Cached on the panel."""
    if getattr(P, "_E10", None) is not None: return P._E10
    T, N = P.AC.shape; k = 2 / 11; E = np.full((T, N), np.nan); e = np.full(N, np.nan)
    for t in range(T):
        c = P.AC[t]; e = np.where(np.isfinite(c), np.where(np.isfinite(e), k * c + (1 - k) * e, c), e); E[t] = e
    P._E10 = E
    return E


def _bounds(P, e, horizon):
    T = P.AC.shape[0]; want = e + horizon - 1
    return min(want, T - 1), want > T - 1


def fillable(P, j, e, fill="open"):
    """(ok, reason). Locked entry bar (high == low) or no print = not fillable."""
    T = P.AC.shape[0]
    if e > T - 1: return False, "no data"
    px = P.AO[e, j] if fill == "open" else P.AC[e, j]
    if not (np.isfinite(px) and np.isfinite(P.AC[e, j])): return False, "no data"
    if P.AH[e, j] == P.AL[e, j]: return False, "locked"
    return True, ""


# ---------------------------------------------------------------- reference implementation (one trade, plain loops)
def first_passage(P, j, e, entry, stop, ks=KS, horizon=HORIZON, fill="open"):
    r = entry - stop
    if not r > 0: raise ValueError("stop must be below entry")
    ok, why = fillable(P, j, e, fill)
    if not ok: return {"fillable": False, "reason": why}
    last, trunc = _bounds(P, e, horizon); start = e if fill == "open" else e + 1
    lv = {k: entry + k * r for k in ks}; hit = {k: False for k in ks}; t_hit = {k: None for k in ks}
    mfe = 0.0; stopped = False; exit_r = None; t_exit = None; amb = False; lastc = entry
    for u in range(start, last + 1):
        o, h, l, c = P.AO[u, j], P.AH[u, j], P.AL[u, j], P.AC[u, j]
        if not np.isfinite(c): continue
        if np.isfinite(o):
            if o <= stop:
                stopped, exit_r, t_exit = True, (o - entry) / r, u - e; break
            mfe = max(mfe, (o - entry) / r)
            for k in ks:
                if not hit[k] and o >= lv[k]: hit[k], t_hit[k] = True, u - e
        if l <= stop:
            if any((not hit[k]) and h >= lv[k] for k in ks): amb = True
            stopped, exit_r, t_exit = True, -1.0, u - e; break
        mfe = max(mfe, (h - entry) / r)
        for k in ks:
            if not hit[k] and h >= lv[k]: hit[k], t_hit[k] = True, u - e
        lastc = c
    out = {"fillable": True, "hit": hit, "t_hit": t_hit, "mfe": mfe, "stopped": stopped, "exit_r": exit_r, "t_exit": t_exit,
           "ambiguous": amb, "truncated": trunc, "stale": False, "mark_r": None}
    if not stopped:
        out["mark_r"] = (lastc - entry) / r; out["stale"] = not np.isfinite(P.AC[last, j])
    return out


def realized(P, j, e, entry, stop, exit_rule, horizon=HORIZON, fill="open"):
    """realized R (gross) for one exit rule; None when not fillable. Net = gross - cost_r(entry, r)."""
    r = entry - stop
    if not r > 0: raise ValueError("stop must be below entry")
    if not fillable(P, j, e, fill)[0]: return None
    E10 = ema10(P) if exit_rule == "TRAIL_EMA10" else None
    last, _ = _bounds(P, e, 10 if exit_rule == "TIME10" else horizon); start = e if fill == "open" else e + 1
    k = 3 if exit_rule in ("FIX3", "HALF3_TRAIL") else 5; tgt = entry + k * r
    trail_rule = exit_rule in ("TRAIL_LOW5", "HALF3_TRAIL")
    cur = stop; trail_on = False; half = False; got = 0.0; lastc = entry
    def done(px):
        x = (px - entry) / r
        return 0.5 * got + 0.5 * x if half else x
    for u in range(start, last + 1):
        o, h, l, c = P.AO[u, j], P.AH[u, j], P.AL[u, j], P.AC[u, j]
        if not np.isfinite(c): continue
        if trail_rule and trail_on:
            lo5 = P.AL[max(0, u - 5):u, j]
            if np.isfinite(lo5).any(): cur = max(cur, float(np.nanmin(lo5)))
        if np.isfinite(o):
            if o <= cur: return done(o)
            if exit_rule in ("FIX3", "FIX5") and o >= tgt: return done(o)
            if exit_rule == "HALF3_TRAIL" and not half and o >= tgt: half, got = True, (o - entry) / r
        if l <= cur: return done(cur)
        if exit_rule in ("FIX3", "FIX5") and h >= tgt: return done(tgt)
        if exit_rule == "HALF3_TRAIL" and not half and h >= tgt: half, got = True, (tgt - entry) / r
        if trail_rule and c >= entry + 2 * r: trail_on = True
        if exit_rule == "TRAIL_EMA10" and u >= e + 3 and c < E10[u, j]: return done(c)
        lastc = c
    return done(lastc)


# ---------------------------------------------------------------- vectorised implementation (one entry session, many stocks)
def simulate(P, js, e, entry, stop, fill="open", horizon=HORIZON, ks=KS, exits=EXITS):
    """js: stock indices; entry, stop: arrays (adjusted). Caller guarantees fillable and stop < entry.
    Returns arrays: hit (K x n bool), t_hit (K x n, -1 = not reached), mfe, stopped, exit_r, t_exit, ambiguous, mark_r, stale,
    truncated (scalar), and gross[exit] for each exit rule."""
    js = np.asarray(js, int); entry = np.asarray(entry, float); stop0 = np.asarray(stop, float); r = entry - stop0; n = js.size
    T = P.AC.shape[0]; ksa = np.array(ks, float)
    last, trunc = _bounds(P, e, horizon); start = e if fill == "open" else e + 1
    lv = entry[None, :] + ksa[:, None] * r[None, :]
    hit = np.zeros((len(ks), n), bool); thit = np.full((len(ks), n), -1); mfe = np.zeros(n); alive = np.ones(n, bool)
    stopped = np.zeros(n, bool); exit_r = np.full(n, np.nan); t_exit = np.full(n, -1); amb = np.zeros(n, bool); lastc = entry.copy()
    with np.errstate(invalid="ignore"):
        for u in range(start, last + 1):
            o, h, l, c = P.AO[u, js], P.AH[u, js], P.AL[u, js], P.AC[u, js]
            ok = alive & np.isfinite(c); of = ok & np.isfinite(o)
            gap = of & (o <= stop0)
            exit_r = np.where(gap, (o - entry) / r, exit_r)
            oo = of & ~gap
            mfe = np.where(oo, np.maximum(mfe, (o - entry) / r), mfe)
            nh = oo[None, :] & ~hit & (o[None, :] >= lv); hit |= nh; thit = np.where(nh, u - e, thit)
            st = ok & ~gap & (l <= stop0)
            amb |= st & (~hit & (h[None, :] >= lv)).any(axis=0)
            exit_r = np.where(st, -1.0, exit_r)
            out_now = gap | st; stopped |= out_now; t_exit = np.where(out_now, u - e, t_exit)
            go = ok & ~out_now
            mfe = np.where(go, np.maximum(mfe, (h - entry) / r), mfe)
            nh = go[None, :] & ~hit & (h[None, :] >= lv); hit |= nh; thit = np.where(nh, u - e, thit)
            lastc = np.where(go, c, lastc); alive &= ~out_now
    mark_r = np.where(alive, (lastc - entry) / r, np.nan); stale = alive & ~np.isfinite(P.AC[last, js])
    res = {"hit": hit, "t_hit": thit, "mfe": mfe, "stopped": stopped, "exit_r": exit_r, "t_exit": t_exit, "ambiguous": amb, "mark_r": mark_r,
           "stale": stale, "truncated": trunc, "gross": {}}
    for ex in exits: res["gross"][ex] = _exit_vec(P, js, e, entry, stop0, fill, horizon, ex)
    return res


def _exit_vec(P, js, e, entry, stop0, fill, horizon, rule):
    r = entry - stop0; n = js.size
    last, _ = _bounds(P, e, 10 if rule == "TIME10" else horizon); start = e if fill == "open" else e + 1
    k = 3 if rule in ("FIX3", "HALF3_TRAIL") else 5; tgt = entry + k * r
    fix = rule in ("FIX3", "FIX5"); halfr = rule == "HALF3_TRAIL"; trail_rule = rule in ("TRAIL_LOW5", "HALF3_TRAIL"); emar = rule == "TRAIL_EMA10"
    E10 = ema10(P) if emar else None
    cur = stop0.copy(); alive = np.ones(n, bool); out = np.full(n, np.nan); half = np.zeros(n, bool); got = np.zeros(n); trail = np.zeros(n, bool); lastc = entry.copy()
    with np.errstate(invalid="ignore"), warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        for u in range(start, last + 1):
            o, h, l, c = P.AO[u, js], P.AH[u, js], P.AL[u, js], P.AC[u, js]
            ok = alive & np.isfinite(c)
            if trail_rule:
                lo5 = np.nanmin(P.AL[max(0, u - 5):u, js], axis=0)
                cur = np.where(trail & ok & np.isfinite(lo5), np.maximum(cur, lo5), cur)
            of = ok & np.isfinite(o); px = np.full(n, np.nan)
            gap = of & (o <= cur); px = np.where(gap, o, px)
            if fix:
                tg = of & ~gap & (o >= tgt); px = np.where(tg, o, px)
            if halfr:
                hs = of & ~gap & ~half & (o >= tgt); got = np.where(hs, (o - entry) / r, got); half |= hs
            rem = ok & ~np.isfinite(px)
            sl = rem & (l <= cur); px = np.where(sl, cur, px); rem &= ~sl
            if fix:
                th = rem & (h >= tgt); px = np.where(th, tgt, px); rem &= ~th
            if halfr:
                hs = rem & ~half & (h >= tgt); got = np.where(hs, (tgt - entry) / r, got); half |= hs
            if trail_rule: trail |= rem & (c >= entry + 2 * r)
            if emar and u >= e + 3:
                ex = rem & (c < E10[u, js]); px = np.where(ex, c, px); rem &= ~ex
            lastc = np.where(rem, c, lastc)
            dn = ok & np.isfinite(px); x = (px - entry) / r
            out = np.where(dn, np.where(half, 0.5 * got + 0.5 * x, x), out); alive &= ~dn
    x = (lastc - entry) / r
    return np.where(alive, np.where(half, 0.5 * got + 0.5 * x, x), out)


# ---------------------------------------------------------------- stops (signal day t, all in adjusted prices)
def stop_raw(P, kind, t, js, entry, adr):
    """stop before the floor / ceiling. ADR kinds are measured from the entry; structure kinds from day t's bars.
    CL15 = 1.5 normal days under the signal close (ENGINE_B's own stop); LOW5P = lowest low of t-5..t-1 (AVWAP's own stop)."""
    js = np.asarray(js, int)
    with np.errstate(invalid="ignore"), warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        if kind == "ADR1": return entry * (1 - adr / 100)
        if kind == "ADR15": return entry * (1 - 1.5 * adr / 100)
        if kind == "LOW3": return np.nanmin(P.AL[t - 2:t + 1, js], axis=0)
        if kind == "DAYLOW": return P.AL[t, js].astype(float)
        if kind == "MID": return (P.AH[t, js] + P.AL[t, js]) / 2
        if kind == "CL15": return P.AC[t, js] * (1 - 1.5 * adr / 100)
        if kind == "LOW5P": return np.nanmin(P.AL[t - 5:t, js], axis=0)
    raise ValueError(kind)


def apply_bounds(entry, stop, adr):
    """floor: risk under 0.5 normal days is widened to 0.5 normal days (this includes an open at or under a structure stop);
    ceiling: risk above 2.5 normal days is 'too wide' and excluded. Returns (stop, widened, too_wide, open_under_stop)."""
    with np.errstate(invalid="ignore"):
        risk = (entry - stop) / entry * 100
        under = stop >= entry
        widened = np.isfinite(risk) & (risk < FLOOR_ADR * adr)
        st = np.where(widened, entry * (1 - FLOOR_ADR * adr / 100), stop)
        too_wide = np.isfinite(risk) & (risk > CEIL_ADR * adr)
    return st, widened, too_wide, under


# ---------------------------------------------------------------- universe
def fund_like(P, t, lookback=250, min_med_range=0.004):
    """True for cash-like funds / ETFs: median daily (high - low) / close over the trailing `lookback` sessions up to t under 0.4%
    (web/tools/regime.py's fund-like rule, as-of t). In R units such an instrument is meaningless: 0.40% cost on a 0.01% risk is 40R.
    regime.py also removes names on NSE_ETF_list.csv; that list is not in the cloud copy, so index ETFs (range ~1%+) stay in."""
    with np.errstate(invalid="ignore", divide="ignore"), warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        w = slice(max(0, t - lookback + 1), t + 1)
        med = np.nanmedian((P.AH[w] - P.AL[w]) / P.AC[w], axis=0)
    return np.isfinite(med) & (med < min_med_range)


# ---------------------------------------------------------------- stock types and traits (signal evening t)
def stock_types(P, t, S, first):
    """The six types of web/tools/winners_polymorphic.py, judged on the evening of t (the evening before the entry). Returns int
    array 0..5 = TYPES. Same definitions, factored here so the map and the board use one copy."""
    with np.errstate(invalid="ignore", divide="ignore"):
        hi120 = (P.AC[t] / np.nanmax(P.AH[t - 119:t + 1], axis=0) - 1) * 100
        r20 = (P.AC[t] / P.AC[t - 20] - 1) * 100
        young = (t - first) <= 120
        rs, below = S["rs"], S["below"]
        return np.where(young, 0, np.where((hi120 <= -30) & (rs < 50), 1, np.where((r20 >= 20) | ((rs >= 90) & (below <= 0)), 2,
                        np.where((rs >= 70) & (below > 0) & (below <= 3), 3, np.where((rs >= 70) & (below > 3), 4, 5)))))


def traits(P, t, S, lDQ):
    """Trait values on the evening of t (data at or before the close of t only). Definitions as winners_polymorphic.py /
    engine_rules.day_signals; risk_low3_pct is the LOW3 stop's distance under the SIGNAL close (not the next open)."""
    AC, AH, AL, V, RET = P.AC, P.AH, P.AL, P.V, P.RET; N = P.N; liq = S["liq"]
    with np.errstate(all="ignore"), warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        zs = np.stack([(lDQ[u] - np.nanmean(lDQ[u - 20:u], axis=0)) / np.nanstd(lDQ[u - 20:u], axis=0) for u in range(t - 9, t + 1)])
        acc = ((zs > 1) & (RET[t - 9:t + 1] > 0)).sum(axis=0).astype(float)
        thh = np.zeros(N)
        for g in np.unique(P.th[liq]):
            if g == P.q_id: continue
            m = liq & (P.th == g)
            if m.sum() >= 4: thh[m] = (RET[t][m] >= 0.05).sum()
        thh_other = thh - (RET[t] >= 0.05)
        low3 = np.nanmin(AL[t - 2:t + 1], axis=0)
        return {"coil3": S["coil"], "adr_pct": S["adr"], "ret5_pct": (AC[t] / AC[t - 5] - 1) * 100, "rs63": S["rs"], "below_adr": S["below"],
                "vol_x": V[t] / np.nanmedian(V[t - 49:t + 1], axis=0), "close_in_range": P.cir[t], "accum10": acc, "theme_hot_other": thh_other,
                "risk_low3_pct": (AC[t] - low3) / AC[t] * 100}


# ---------------------------------------------------------------- statistics
def boot(xs, n=2000, block=10, seed=11):
    """10-session block bootstrap over the series of per-day values (days in order), as in the repo's studies. Returns mean,
    90% range, and a one-sided p for 'mean > 0' = share of re-centred bootstrap means at or above the observed mean (shifted null),
    (1 + count) / (n + 1). None when fewer than 2 blocks of days."""
    xs = np.asarray([x for x in xs if np.isfinite(x)], float)
    if xs.size < 2 * block: return None
    rng = np.random.default_rng(seed); nb = int(np.ceil(xs.size / block))
    st = rng.integers(0, xs.size - block + 1, size=(n, nb))
    idx = (st[:, :, None] + np.arange(block)[None, None, :]).reshape(n, -1)[:, :xs.size]
    ms = xs[idx].mean(axis=1); m = float(xs.mean())
    lo, hi = np.percentile(ms, [5, 95]); p = (1 + int(((ms - m) >= m).sum())) / (n + 1)
    return {"mean": round(m, 4), "lo": round(float(lo), 4), "hi": round(float(hi), 4), "p": round(p, 4), "days": int(xs.size)}


def bh(ps):
    """Benjamini-Hochberg q-values (same order as ps)."""
    ps = np.asarray(ps, float); m = ps.size
    if m == 0: return ps
    o = np.argsort(ps); q = ps[o] * m / np.arange(1, m + 1)
    q = np.minimum.accumulate(q[::-1])[::-1]; out = np.empty(m); out[o] = np.minimum(q, 1.0)
    return out
