#!/usr/bin/env python3
"""Tool signals core (16 Nov 2026): Mswing, the MBI-EM series and the Reactor Scale candidates, computed from the NSE daily files.
Registered in design/TOOL_SIGNALS_PREREG_2026-11-16.md before any run. Pure functions on the panel_fixed panel (numpy / pandas).
Used by tools/research/tool_signals.py (the study) and web/tools/build_tool_signals_daily.py (the screen fields), so what is shown is
what was tested. Tests: web/tools/test_toolsig_core.py (run as a script).

MSWING ("Mswing Homma", indicators/10_momentum_rs/mswing.txt, IPO option on, the script's default)
  On each stock's own printed bars (a session with no print is not a bar, as on a TradingView chart), adjusted close c:
    available = largest i <= len with a bar i bars back = min(len, b) on the stock's bar b (b = 0 on its first bar)
    actual = available if available > 0 else len (then c[len] does not exist and the value is missing)
    momo(len) = (c[b] - c[b - actual]) * 100 / c[b - actual] / actual
  mswing = momo(20) + momo(50); its line = Pine ta.ema(mswing, 9) (seeded with the simple mean of the first 9 values).
MARKET (the script's index is not in the daily files): equal-weight index of the universe; the return from t-1 to t is the mean of
  AC_t / AC_(t-1) - 1 over the stocks in evening (t-1)'s universe that print on both sessions. Its mswing uses the same formula.
MBI-EM: web/tools/teachers/market.mbi_em on the closes of rows 0..t only, universe = teachers.dispatcher.liquid_universe minus the
  fund symbols passed in (stand-in for the NSE ETF list, which is not in this copy).
REACTOR (code not in this copy; formula text from web/src/lib/todaySlice.ts:170 and the coefficients of AUTONOMOUS_DECISIONS DEC-032):
  score = 1.165335 q + 1.046310 d + 1.152161 (q d)^0.84 - 0.213928, q = today's trade size / usual, d = today's delivery % / usual,
  over the stock's own 20 previous prints. Six candidate "usual" definitions (VARIANTS); the study picks the one that reproduces the
  stored 8 Nov values and uses it only if it passes the registered thresholds.
"""
import warnings
import numpy as np
import pandas as pd

L1, L2, EMA_LEN = 20, 50, 9
RC = (1.165335, 1.046310, 1.152161, 0.213928, 0.84)
SURGE = 5.0
VARIANTS = tuple((q, d) for q in ("mean", "median", "pooled") for d in ("mean", "median"))
PRIOR = 20


def _q(): return np.errstate(all="ignore")


# ---------------------------------------------------------------- Mswing
def momo_bars(c, length):
    """momo on a gap-free bar sequence c (1-D). Returns array of the same length."""
    c = np.asarray(c, float); n = c.size; out = np.full(n, np.nan)
    for b in range(1, n):
        a = min(length, b)
        p = c[b - a]
        if np.isfinite(p) and p != 0 and np.isfinite(c[b]): out[b] = (c[b] - p) * 100 / p / a
    return out


def pine_ema(x, length=EMA_LEN):
    """Pine ta.ema on a gap-free sequence: na until `length` consecutive values exist, seeded with their simple mean."""
    x = np.asarray(x, float); n = x.size; out = np.full(n, np.nan); a = 2 / (length + 1); prev = np.nan
    for i in range(n):
        if not np.isfinite(x[i]):
            out[i] = np.nan; prev = np.nan; continue        # Pine: na source -> na, and the next bar re-seeds from the simple mean
        if not np.isfinite(prev):
            w = x[max(0, i - length + 1):i + 1]
            if w.size == length and np.isfinite(w).all(): prev = float(w.mean())
            out[i] = prev
        else:
            prev = a * x[i] + (1 - a) * prev; out[i] = prev
    return out


def mswing_series(c):
    """(mswing, ema9) on a gap-free bar sequence"""
    m = momo_bars(c, L1) + momo_bars(c, L2)
    return m, pine_ema(m)


def mswing_panel(AC):
    """T x N mswing and its 9-EMA line on each stock's own printed bars (NaN on sessions without a print)"""
    T, N = AC.shape; M = np.full((T, N), np.nan); E = np.full((T, N), np.nan)
    for j in range(N):
        idx = np.where(np.isfinite(AC[:, j]))[0]
        if idx.size < 2: continue
        m, e = mswing_series(AC[idx, j]); M[idx, j] = m; E[idx, j] = e
    return M, E


def market_index(AC, U_prev):
    """equal-weight index level (T,): level_t = level_(t-1) x (1 + mean return over U_prev[t-1] stocks printing on t-1 and t).
    U_prev: T x N bool, the universe of each evening. NaN before the first evening with a universe."""
    T = AC.shape[0]; lev = np.full(T, np.nan); cur = np.nan
    with _q():
        for t in range(1, T):
            u = U_prev[t - 1]
            if not u.any():
                lev[t] = cur; continue
            r = AC[t, u] / AC[t - 1, u] - 1; r = r[np.isfinite(r)]
            if not np.isfinite(cur): cur = 100.0; lev[t - 1] = cur
            if r.size: cur = cur * (1 + float(r.mean()))
            lev[t] = cur
    return lev


def market_mswing(level):
    """mswing and its line on a market level series (NaN entries are not bars)"""
    lev = np.asarray(level, float); out = np.full(lev.size, np.nan); oute = np.full(lev.size, np.nan)
    idx = np.where(np.isfinite(lev))[0]
    if idx.size >= 2:
        m, e = mswing_series(lev[idx]); out[idx] = m; oute[idx] = e
    return out, oute


def cross_up_within(diff, k=5):
    """T x N bool: diff_t > 0 and some u in t-k+1..t had diff_(u-1) <= 0 < diff_u (sessions in panel order)"""
    T = diff.shape[0]; out = np.zeros(diff.shape, bool)
    with _q():
        up = np.zeros(diff.shape, bool); up[1:] = (diff[:-1] <= 0) & (diff[1:] > 0)
        for t in range(T):
            out[t] = (diff[t] > 0) & up[max(0, t - k + 1):t + 1].any(axis=0)
    return out


# ---------------------------------------------------------------- MBI-EM
def frames(P):
    """(close, turnover_lacs) DataFrames dates x symbols from the panel (adjusted close; the file's turnover in Rs lakh)"""
    return (pd.DataFrame(P.AC, index=list(P.dates), columns=list(P.syms)), pd.DataFrame(P.TO, index=list(P.dates), columns=list(P.syms)))


def mbi_at(close, turn, t, fund_syms=frozenset()):
    """MBI-EM read on session t from rows 0..t only (market.mbi_em + dispatcher.liquid_universe minus fund_syms)"""
    from teachers.dispatcher import liquid_universe
    from teachers.market import mbi_em
    c, tu = close.iloc[:t + 1], turn.iloc[:t + 1]
    uni, _ = liquid_universe({"close": c, "turnover_lacs": tu}, str(close.index[t]))
    uni = [s for s in uni if s not in fund_syms]
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        res = mbi_em(c[uni], uni) if uni else dict(state=None, reason="empty universe")
    res["universe_n_rule"] = len(uni)
    return res


def mbi_series(P, ts, fund_syms=frozenset()):
    close, turn = frames(P)
    return {int(t): mbi_at(close, turn, int(t), fund_syms) for t in ts}


# ---------------------------------------------------------------- Reactor candidates
def reactor_raw(q, d):
    a, b, c, k, e = RC
    with _q(): return a * q + b * d + c * np.power(q * d, e) - k


def _usual(x, kind, n=PRIOR):
    """usual over the n previous values of a gap-free sequence (NaN values dropped inside the window); NaN with fewer than n previous"""
    s = pd.Series(np.asarray(x, float)).shift(1)
    r = s.rolling(n, min_periods=1)
    u = r.mean() if kind == "mean" else r.median()
    u = u.to_numpy().copy(); u[:n] = np.nan
    return u


def reactor_bars(v, nt, dq, variant):
    """Reactor score on a stock's own bar sequence (volume, number of trades, delivered qty). Returns (score, q, d)."""
    v, nt, dq = (np.asarray(a, float) for a in (v, nt, dq)); qk, dk = variant
    with _q():
        ts = np.where(nt > 0, v / nt, np.nan); dp = np.where((v > 0) & np.isfinite(dq), dq / v * 100, np.nan)
        if qk == "pooled":
            sv = pd.Series(np.where(nt > 0, v, np.nan)).shift(1).rolling(PRIOR, min_periods=1).sum().to_numpy()
            sn = pd.Series(np.where(nt > 0, nt, np.nan)).shift(1).rolling(PRIOR, min_periods=1).sum().to_numpy()
            uq = sv / sn; uq = np.array(uq, float); uq[:PRIOR] = np.nan
        else:
            uq = _usual(ts, qk)
        ud = _usual(dp, dk)
        q = ts / uq; d = dp / ud
        ok = np.isfinite(q) & np.isfinite(d) & (uq > 0) & (ud > 0)
        sc = np.where(ok, reactor_raw(q, d), np.nan)
    return sc, q, d


def reactor_panel(P, variant, skip=None):
    """T x N Reactor score (unrounded) on each stock's own prints; NaN without 20 previous prints, trades or delivery.
    skip (optional bool per session, e.g. special_sessions.special_flags): those sessions get no score and are left out of every
    stock's 20 previous prints (house rule: a special session's volume, trades and delivery enter no normal). Default None = every
    print counts, which is how the stored 8 Nov values were built (the study's validation uses the default)."""
    T, N = P.C.shape; R = np.full((T, N), np.nan)
    keep = np.ones(T, bool) if skip is None else ~np.asarray(skip, bool)
    for j in range(N):
        idx = np.where(np.isfinite(P.C[:, j]) & keep)[0]
        if idx.size <= PRIOR: continue
        sc, _, _ = reactor_bars(P.V[idx, j], P.NT[idx, j], P.DQ[idx, j], variant); R[idx, j] = sc
    return R


def reactor_dir(P):
    """T x N: 1 = close above the day's average price ('A'), 0 = at or below ('D'), -1 unknown"""
    with _q(): return np.where(np.isfinite(P.C) & np.isfinite(P.AV), np.where(P.C > P.AV, 1, 0), -1)


def round1(x):
    """round half away from zero to 0.1 (Python's round on the builder side is banker's on exact halves; differences are counted)"""
    x = np.asarray(x, float)
    with _q(): return np.sign(x) * np.floor(np.abs(x) * 10 + 0.5) / 10


# ---------------------------------------------------------------- statistics
def strength_decile(rs):
    with _q(): return np.where(np.isfinite(rs), np.minimum(9, np.floor(np.asarray(rs, float) / 10)), -1).astype(int)


def _boot_means(xs, n=2000, block=10, seed=11):
    xs = np.asarray([x for x in xs if np.isfinite(x)], float)
    if xs.size < 2 * block: return None, xs
    rng = np.random.default_rng(seed); nb = int(np.ceil(xs.size / block))
    st = rng.integers(0, xs.size - block + 1, size=(n, nb))
    idx = (st[:, :, None] + np.arange(block)[None, None, :]).reshape(n, -1)[:, :xs.size]
    return xs[idx].mean(axis=1), xs


def contrast(a, b, n=2000, block=10, seed=11):
    """difference of means a - b (two groups of per-evening values, each in time order) with a 90% range and a two-sided p from
    separate 10-session block bootstraps of each group. None when either group has fewer than 2 blocks."""
    ma, xa = _boot_means(a, n, block, seed); mb, xb = _boot_means(b, n, block, seed + 1)
    if ma is None or mb is None: return None
    dif = ma - mb; m = float(xa.mean() - xb.mean()); lo, hi = np.percentile(dif, [5, 95])
    p = min(1.0, 2 * min((1 + int((dif <= 0).sum())) / (n + 1), (1 + int((dif >= 0).sum())) / (n + 1)))
    return {"diff": round(m, 4), "lo": round(float(lo), 4), "hi": round(float(hi), 4), "p": round(p, 4), "days_a": int(xa.size), "days_b": int(xb.size)}


def spearman(x, y):
    x, y = np.asarray(x, float), np.asarray(y, float); ok = np.isfinite(x) & np.isfinite(y)
    if ok.sum() < 10: return np.nan
    rx = pd.Series(x[ok]).rank().to_numpy(); ry = pd.Series(y[ok]).rank().to_numpy()
    return float(np.corrcoef(rx, ry)[0, 1])
