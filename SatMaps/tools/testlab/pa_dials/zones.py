"""Demand zones (runs of 2-5 up candles covering 1.5-3 ATR) and bullish fair value gaps (three candles), with first-return events.

Zones are known at the close of the bar that completes them (run end / third FVG candle); events start strictly after that bar.
"""
from __future__ import annotations

import numpy as np

from .levels import _col, _cat, _groups

RUN_MIN, RUN_MAX = 2, 5
COVER_LO, COVER_HI = 1.5, 3.0


def demand_zones(O, H, L, C, atr):
    """Zone list: s, u (completion bar = activation), base (base candle bar), top, bot, cover. The base candle is the bar just before the
    run; the run is n consecutive up-closing candles (C>O) whose open-to-close move covers COVER_LO..COVER_HI ATR (ATR of the bar before
    the run). For every end bar the longest qualifying run wins; one zone per base candle (the earliest completing bar)."""
    T, N = C.shape
    up = (C > O)
    best_n = np.zeros((T, N), dtype=np.int8)
    cov = np.full((T, N), np.nan)
    with np.errstate(invalid="ignore", divide="ignore"):
        for n in range(RUN_MIN, RUN_MAX + 1):
            allup = np.ones((T, N), dtype=bool)
            for j in range(n):
                s_ = np.zeros((T, N), dtype=bool)
                s_[j:] = up[:T - j] if j else up
                allup &= s_
            a = np.arange(T)[:, None] - (n - 1)             # first candle of the run ending at each bar
            ai = np.clip(a, 1, None)
            o_a = np.take_along_axis(O, ai, 0)
            atr_b = np.take_along_axis(atr, np.clip(a - 1, 0, None), 0)
            c = (C - o_a) / atr_b
            ok = allup & (a >= 1) & (c >= COVER_LO) & (c <= COVER_HI)
            best_n = np.where(ok, n, best_n)
            cov = np.where(ok, c, cov)
    u, s = np.nonzero(best_n > 0)
    n = best_n[u, s].astype(np.int64)
    base = u - n
    key = s.astype(np.int64) * T + base
    o = np.lexsort((u, key))
    u, s, n, base, key = u[o], s[o], n[o], base[o], key[o]
    first = np.r_[True, key[1:] != key[:-1]]
    u, s, base = u[first], s[first], base[first]
    o = np.lexsort((u, s))
    u, s, base = u[o], s[o], base[o]
    return dict(s=s, u=u, base=base, top=H[base, s].astype(np.float64), bot=L[base, s].astype(np.float64), cover=cov[u, s])


def fvg_zones(H, L, atr, fvg_min):
    """Bullish three-candle gaps at bar a: L[a] > H[a-2], size >= fvg_min ATR (ATR of bar a-1). Zone = [H[a-2], L[a]]; mid = the middle
    candle (a-1). Columns: s, u (= a, activation), top, bot, mid_low."""
    T, N = H.shape
    Hp2 = np.full((T, N), np.nan); Hp2[2:] = H[:-2]
    atr1 = np.full((T, N), np.nan); atr1[1:] = atr[:-1]
    with np.errstate(invalid="ignore"):
        ok = (L > Hp2) & ((L - Hp2) >= fvg_min * atr1)
    u, s = np.nonzero(ok)
    return dict(s=s, u=u, top=L[u, s].astype(np.float64), bot=Hp2[u, s].astype(np.float64), mid_low=L[u - 1, s].astype(np.float64))


def first_return_events(H, L, C, atr, z):
    """First bar t > u whose low enters the zone (L <= top). Valid when the close is not below the zone bottom. Columns: s, t, p (zone
    centre), hw (half height), kb (= u), cab (close above zone top), extra columns of `z` (mid_low / base) carried per zone."""
    T = H.shape[0]
    order = np.lexsort((z["u"], z["s"]))
    z = {k: v[order] for k, v in z.items()}
    cols = {k: [] for k in ("s", "t", "p", "hw", "kb", "cab", "mid_low")}
    tg = np.arange(T)
    for s, a, b in _groups(z["s"]):
        Ls, Cs = _col(L, s), _col(C, s)
        top, bot, u = z["top"][a:b][:, None], z["bot"][a:b][:, None], z["u"][a:b]
        with np.errstate(invalid="ignore"):
            touch = (Ls[None, :] <= top) & (tg[None, :] > u[:, None])
            has = touch.any(1)
            ft = np.where(has, touch.argmax(1), 0)
            ok = has & (Cs[ft] >= bot[:, 0])
        idx = np.flatnonzero(ok)
        if idx.size == 0:
            continue
        t = ft[idx]
        top1, bot1 = top[idx, 0], bot[idx, 0]
        mid = z["mid_low"][a:b][idx] if "mid_low" in z else np.full(idx.size, np.nan)
        for key, val in (("s", np.full(idx.size, s)), ("t", t), ("p", 0.5 * (top1 + bot1)), ("hw", 0.5 * (top1 - bot1)), ("kb", u[idx]),
                         ("cab", Cs[t] > top1), ("mid_low", mid)):
            cols[key].append(val)
    return _cat(cols)
