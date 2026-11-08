"""Market structure from CONFIRMED pivots: trend, BOS, CHoCH (both ways), sweeps with reclaim bars, trend lines, trend pullbacks.

Everything at row t uses pivots knowable at or before row t (a pivot at bar i is knowable from i+k). Signals at bar t are judged against
the pivot state as of t-1, so the signal bar cannot create its own level.
"""
from __future__ import annotations

import numpy as np

from .levels import _wred, pivot_flags

CHAIN = 6        # past pivot highs kept (next-swing targets)
BIG = 1.0e7


def ff_idx(mask):
    T = mask.shape[0]
    return np.maximum.accumulate(np.where(mask, np.arange(T)[:, None], -1), axis=0)


def pivot_chain(flag, k, depth):
    """chain[j][t] = bar index of the (j+1)-th most recent pivot knowable at t (-1 none)."""
    T, N = flag.shape
    kn = np.zeros_like(flag)
    kn[k:] = flag[:-k]
    m = ff_idx(kn)
    chain = [np.where(m >= 0, m - k, -1)]
    for _ in range(1, depth):
        prev = np.vstack([np.full((1, N), -1, dtype=chain[0].dtype), chain[-1][:-1]])
        chain.append(np.where(m >= 0, np.take_along_axis(prev, np.clip(m, 0, None), 0), -1))
    return chain


def gather(X, idx):
    g = np.take_along_axis(X, np.clip(idx, 0, None), 0).astype(np.float64)
    return np.where(idx >= 0, g, np.nan)


def shift1(X, fill, n=1):
    out = np.empty_like(X)
    out[:n] = fill
    out[n:] = X[:-n]
    return out


def seg_start(key):
    """Row index at which the current run of constant `key` began (per column)."""
    T = key.shape[0]
    chg = key != shift1(key, -2)
    return np.maximum.accumulate(np.where(chg, np.arange(T)[:, None], 0), axis=0)


def first_in_segment(cond, start):
    """cond is True and no earlier True since the segment start."""
    csx = np.vstack([np.zeros((1, cond.shape[1]), dtype=np.int64), np.cumsum(cond, axis=0)])[:cond.shape[0]]
    return cond & ((csx - np.take_along_axis(csx, start, 0)) == 0)


def seg_cummin(X, key, start=None):
    """Running minimum of X that restarts whenever `key` changes (per column)."""
    seg = np.cumsum(key != shift1(key, -2), axis=0).astype(np.float64)
    return np.minimum.accumulate(X.astype(np.float64) - seg * BIG, axis=0) + seg * BIG


class Structure:
    """Pivot chains and derived structure arrays for one (bars, k)."""

    def __init__(self, H, L, C, atr, k, O=None):
        self.k = k
        self.T, self.N = H.shape
        self.H, self.L, self.C, self.atr, self.O = H, L, C, atr, O
        ph, pl = pivot_flags(H, L, k)
        self.phi = pivot_chain(ph, k, CHAIN)
        self.pli = pivot_chain(pl, k, 4)
        T, N = self.T, self.N
        ph0, ph1 = gather(H, self.phi[0]), gather(H, self.phi[1])
        pl0, pl1 = gather(L, self.pli[0]), gather(L, self.pli[1])
        with np.errstate(invalid="ignore"):
            self.up_now = (ph0 > ph1) & (pl0 > pl1)       # HH + HL as of t
            self.down_now = (ph0 < ph1) & (pl0 < pl1)     # LH + LL as of t
        self.pl0_price, self.pl0_idx = pl0, self.pli[0]
        self.ph0_price = ph0
        up_p, dn_p = shift1(self.up_now, False), shift1(self.down_now, False)
        Cf = C.astype(np.float64)
        # --- BOS / CHoCH up: first close above the last confirmed swing high (state as of t-1)
        lvl, lvl_idx = shift1(ph0, np.nan), shift1(self.phi[0], -1)
        with np.errstate(invalid="ignore"):
            cross = Cf > lvl
        first = first_in_segment(cross, seg_start(lvl_idx)) & (lvl_idx >= 0)
        self.bos_up, self.choch_up = first & up_p, first & dn_p
        self.brk_lvl, self.brk_idx = lvl, lvl_idx
        # --- bearish CHoCH (structure exit for longs): first close below the last confirmed swing low while trend up
        pll, pll_idx = shift1(pl0, np.nan), shift1(self.pli[0], -1)
        with np.errstate(invalid="ignore"):
            xdn = Cf < pll
        self.choch_dn = first_in_segment(xdn, seg_start(pll_idx)) & (pll_idx >= 0) & up_p
        self._cache = {}

    # ------------------------------------------------------------------ sweeps
    def sweep(self, depth, reclaim):
        """(signal, level, level_idx): pierce of the last confirmed swing low (as of j-1) by >= depth ATR at bar j, then the FIRST close back
        above that level within `reclaim` bars (j..j+reclaim-1). The signal is the reclaim bar t."""
        key = ("sweep", depth, reclaim)
        if key in self._cache:
            return self._cache[key]
        T, N = self.T, self.N
        pl, pidx = shift1(self.pl0_price, np.nan), shift1(self.pl0_idx, -1)
        with np.errstate(invalid="ignore"):
            pierce = (self.L < pl - depth * self.atr) & (pidx >= 0)
        done = np.zeros((T, N), dtype=bool)
        sig = np.zeros((T, N), dtype=bool)
        slvl = np.full((T, N), np.nan)
        sidx = np.full((T, N), -1, dtype=np.int64)
        for r in range(reclaim):
            Cr = np.full((T, N), np.nan)
            Cr[:T - r] = self.C[r:] if r else self.C
            with np.errstate(invalid="ignore"):
                new = pierce & ~done & (Cr > pl)
            done |= new
            if r:
                new_s = np.zeros((T, N), dtype=bool)
                new_s[r:] = new[:-r]
                lv, ix = shift1(pl, np.nan, r), shift1(pidx, -1, r)
            else:
                new_s, lv, ix = new, pl, pidx
            fill = new_s & ~sig
            sig |= new_s
            slvl = np.where(fill, lv, slvl)
            sidx = np.where(fill, ix, sidx)
        self._cache[key] = (sig, slvl, sidx)
        return self._cache[key]

    def chain_prices(self, t, s):
        out = np.full((t.size, CHAIN), np.nan)
        for j in range(CHAIN):
            idx = self.phi[j][t, s]
            ok = idx >= 0
            out[ok, j] = self.H[idx[ok], s[ok]]
        return out

    # ------------------------------------------------------------------ trend line (ascending, through the last two swing lows)
    def trendline(self, tol, touches):
        """Per (t, stock): state as of t-1. Returns dict of (T,N) arrays: v (line value at t), ok (line valid and unbroken), start (activation
        bar = knowable bar of the newest swing low), i0 (its bar), slope. `touches` 3 additionally needs the third most recent swing low
        within tol ATR of the line."""
        key = ("tl", tol, touches)
        if key in self._cache:
            return self._cache[key]
        T = self.T
        ar = np.arange(T)[:, None]
        i0, i1, i2 = (shift1(self.pli[j], -1) for j in range(3))
        p0, p1, p2 = (gather(self.L, x) for x in (i0, i1, i2))
        with np.errstate(invalid="ignore", divide="ignore"):
            slope = (p0 - p1) / (i0 - i1)
            v = p0 + slope * (ar - i0)
            ok = (i0 >= 0) & (i1 >= 0) & (slope > 0)
            if touches >= 3:
                line_at_2 = p0 + slope * (i2 - i0)
                a2 = gather(self.atr, np.clip(i2 + self.k, 0, T - 1))
                ok &= (i2 >= 0) & (np.abs(p2 - line_at_2) <= tol * a2)
            tola = tol * self.atr
            brk = (self.C < v - tola) & ok & (ar > i0 + self.k)
        start = seg_start(i0)
        csx = np.vstack([np.zeros((1, self.N), dtype=np.int64), np.cumsum(brk, axis=0)])[:T]
        unbroken = (csx - np.take_along_axis(csx, start, 0)) == 0
        out = dict(v=v, ok=ok & unbroken, i0=i0, slope=slope, kb0=np.where(i0 >= 0, i0 + self.k, -1))
        self._cache[key] = out
        return out

    # ------------------------------------------------------------------ trend pullback
    def pullback(self, depth):
        """Signal bar t: trend up (as of t-1); pullback from the last confirmed swing high by >= depth ATR (lowest low since that high,
        through t); that low is still above the last confirmed swing low (trend intact); the bar closes up (C>O) above the previous high.
        First such bar per swing-high segment. Returns (signal, swing_high_price, swing_high_idx, pullback_low)."""
        key = ("pb", depth)
        if key in self._cache:
            return self._cache[key]
        lvl, lidx = shift1(self.ph0_price, np.nan), shift1(self.phi[0], -1)
        up_p = shift1(self.up_now, False)
        # lowest low since the swing high bar: right-hand min of the swing (i+1..i+k) joined with the running min after it is known
        rmin = _wred(self.L, self.k, "right", np.min)
        pre = gather(rmin, lidx)
        run = seg_cummin(np.where(np.isfinite(self.L), self.L, np.inf), lidx)
        pb_low = np.fmin(pre, np.where(np.isinf(run), np.nan, run))
        pl_prev = shift1(self.pl0_price, np.nan)
        Hprev = shift1(self.H.astype(np.float64), np.nan)
        Of = self.O if self.O is not None else self.C
        with np.errstate(invalid="ignore"):
            cond = (up_p & ((lvl - pb_low) >= depth * self.atr) & (pb_low > pl_prev) & (self.C > Of) & (self.C > Hprev) & (lidx >= 0))
        sig = first_in_segment(cond, seg_start(lidx))
        self._cache[key] = (sig, lvl, lidx, pb_low)
        return self._cache[key]
