"""Swing pivots, level clusters, touch / flip / breakout event builders.

Conventions (all arrays are (T bars, N stocks), NaN = no bar):
  * a pivot HIGH at bar i with strength k: H[i] > max(H[i-k..i-1]) and H[i] >= max(H[i+1..i+k]); a pivot LOW mirrors it. Left strict /
    right non-strict, so a flat top yields one pivot (its first bar).
  * a pivot at i is KNOWABLE only from bar i+k (`kb`). Every level / event starts strictly AFTER its activation bar.
  * a LEVEL is a CLUSTER of same-side swings whose prices lie within `tol` x ATR(at the swing's knowable bar) of the cluster's running
    mean. With min touches m the level is ACTIVE from the knowable bar of its m-th swing, at the mean price of its first m swings
    (frozen). Drawn as a line (zero width) or a box (half-width = tol x ATR at activation).
  * ATR everywhere = Wilder 14 of PRIOR bars only (see engine.Bars).
"""
from __future__ import annotations

import numpy as np
from numpy.lib.stride_tricks import sliding_window_view as _swv


def _wred(X, k, side, fn):
    T, N = X.shape
    pad = np.full((k, N), np.nan, dtype=X.dtype)
    if side == "left":
        win = _swv(np.vstack([pad, X]), k, axis=0)[:T]
    else:
        win = _swv(np.vstack([X, pad]), k, axis=0)[1:T + 1]
    return fn(win, axis=-1)


def pivot_flags(H, L, k):
    """(ph, pl): boolean (T,N) flags AT the pivot bar i (not at its knowable bar)."""
    lmH, rmH = _wred(H, k, "left", np.max), _wred(H, k, "right", np.max)
    lmL, rmL = _wred(L, k, "left", np.min), _wred(L, k, "right", np.min)
    with np.errstate(invalid="ignore"):
        return (H > lmH) & (H >= rmH), (L < lmL) & (L <= rmL)


class Clusters:
    """Sequentially clustered swings of one side. Members are stored flat with per-cluster offsets."""

    def __init__(self, s, off, n, mem_i, mem_kb, mem_p, mem_a):
        self.s, self.off, self.n = s, off, n
        self.mem_i, self.mem_kb, self.mem_p, self.mem_a = mem_i, mem_kb, mem_p, mem_a

    def defs(self, m, box, tol):
        """Level definitions for min touches m: arrays s, i (first swing bar), kb (activation), p, hw."""
        ok = self.n >= m
        off = self.off[ok]
        idx = off + (m - 1)
        p = sum(self.mem_p[off + j] for j in range(m)) / m
        a = self.mem_a[idx]
        o = np.lexsort((self.mem_kb[idx], self.s[ok]))
        out = dict(s=self.s[ok][o], i=self.mem_i[off][o], kb=self.mem_kb[idx][o], p=p[o], hw=(tol * a if box else np.zeros(a.size))[o])
        return out


def build_clusters(H, L, atr, k, tol, side):
    """Cluster the pivot highs ('R') or lows ('S'). A swing joins the nearest existing cluster (running mean) within tol x ATR at its
    knowable bar, else opens a new one. Clusters are not killed by price breaking through (the event builders handle that)."""
    ph, pl = pivot_flags(H, L, k)
    flag, X = (ph, H) if side == "R" else (pl, L)
    T = H.shape[0]
    i_all, s_all = np.nonzero(flag)
    kb_all = i_all + k
    ok = kb_all < T
    i_all, s_all, kb_all = i_all[ok], s_all[ok], kb_all[ok]
    a_all = atr[kb_all, s_all].astype(np.float64)
    p_all = X[i_all, s_all].astype(np.float64)
    ok = np.isfinite(a_all) & (a_all > 0) & np.isfinite(p_all)
    i_all, s_all, kb_all, a_all, p_all = i_all[ok], s_all[ok], kb_all[ok], a_all[ok], p_all[ok]
    o = np.lexsort((kb_all, s_all))
    i_all, s_all, kb_all, a_all, p_all = i_all[o], s_all[o], kb_all[o], a_all[o], p_all[o]
    cl_s, cl_members = [], []
    if s_all.size:
        cut = np.flatnonzero(np.diff(s_all)) + 1
        bounds = list(zip(np.r_[0, cut], np.r_[cut, s_all.size]))
    else:
        bounds = []
    for a0, b0 in bounds:
        means = np.empty(b0 - a0)
        cnt = np.zeros(b0 - a0, dtype=np.int64)
        mem = []
        nc = 0
        pp, aa = p_all[a0:b0], a_all[a0:b0]
        for j in range(b0 - a0):
            c = -1
            if nc:
                d = np.abs(means[:nc] - pp[j])
                c = int(d.argmin())
                if d[c] > tol * aa[j]:
                    c = -1
            if c < 0:
                c = nc
                means[c] = pp[j]
                cnt[c] = 1
                mem.append([a0 + j])
                nc += 1
            else:
                means[c] = (means[c] * cnt[c] + pp[j]) / (cnt[c] + 1)
                cnt[c] += 1
                mem[c].append(a0 + j)
        for m_ in mem:
            cl_s.append(int(s_all[m_[0]]))
            cl_members.append(m_)
    n = np.array([len(m_) for m_ in cl_members], dtype=np.int64)
    off = np.r_[0, np.cumsum(n)][:-1] if n.size else np.zeros(0, dtype=np.int64)
    flat = np.concatenate([np.array(m_, dtype=np.int64) for m_ in cl_members]) if cl_members else np.zeros(0, dtype=np.int64)
    return Clusters(np.array(cl_s, dtype=np.int64), off, n, i_all[flat], kb_all[flat], p_all[flat], a_all[flat])


def _groups(s):
    if s.size == 0:
        return []
    cut = np.flatnonzero(np.diff(s)) + 1
    return [(int(s[a]), int(a), int(b)) for a, b in zip(np.r_[0, cut], np.r_[cut, s.size])]


def _col(X, s):
    return np.ascontiguousarray(X[:, s]).astype(np.float64)


def _cat(cols):
    return {k: (np.concatenate(v) if v else np.zeros(0, dtype=np.int64)) for k, v in cols.items()}


def support_events(H, L, C, atr, d):
    """Touch candidates on support levels `d`. A signal bar t: first bar of a touch episode (zone intersected, after activation), the
    close not through the zone bottom, and the level never closed through before. Columns: s, t, p, hw, i, kb, touches (1 + earlier
    bar-touch episodes), depth (wick penetration below the zone bottom in ATR, negative = none), cab (close above the zone top)."""
    T = H.shape[0]
    cols = {k: [] for k in ("s", "t", "p", "hw", "i", "kb", "touches", "depth", "cab")}
    tg = np.arange(T)
    for s, a, b in _groups(d["s"]):
        Hs, Ls, Cs, As = _col(H, s), _col(L, s), _col(C, s), _col(atr, s)
        p, hw, kb, ii = d["p"][a:b], d["hw"][a:b], d["kb"][a:b], d["i"][a:b]
        top, bot = (p + hw)[:, None], (p - hw)[:, None]
        after = tg[None, :] > kb[:, None]
        with np.errstate(invalid="ignore"):
            touch = (Ls[None, :] <= top) & (Hs[None, :] >= bot) & after
            below = (Cs[None, :] < bot) & after
            fb = np.where(below.any(1), below.argmax(1), T)
            epi = touch.copy()
            epi[:, 1:] &= ~touch[:, :-1]
            nprev = np.cumsum(epi, axis=1) - epi
            ok = epi & (Cs[None, :] >= bot) & (tg[None, :] < fb[:, None])
        r, c = np.nonzero(ok)
        if r.size == 0:
            continue
        a_c = As[c]
        good = np.isfinite(a_c) & (a_c > 0)
        r, c, a_c = r[good], c[good], a_c[good]
        for key, val in (("s", np.full(r.size, s)), ("t", c), ("p", p[r]), ("hw", hw[r]), ("i", ii[r]), ("kb", kb[r]),
                         ("touches", 1 + nprev[r, c]), ("depth", ((p[r] - hw[r]) - Ls[c]) / a_c), ("cab", Cs[c] > top[r, 0])):
            cols[key].append(val)
    return _cat(cols)


def breakout_events(H, L, C, atr, d):
    """Breakout candidates on resistance levels `d`: bar t after activation with close above the zone top and the previous close at or
    below it. `n_prev` = earlier such crossings since the swing bar i (0 = a fresh breakout). Columns: s, t, p, hw, i, kb, n_prev."""
    T = H.shape[0]
    cols = {k: [] for k in ("s", "t", "p", "hw", "i", "kb", "n_prev")}
    tg = np.arange(T)
    for s, a, b in _groups(d["s"]):
        Cs = _col(C, s)
        p, hw, kb, ii = d["p"][a:b], d["hw"][a:b], d["kb"][a:b], d["i"][a:b]
        top = (p + hw)[:, None]
        with np.errstate(invalid="ignore"):
            up = Cs[None, :] > top
            cross = up.copy()
            cross[:, 1:] &= ~up[:, :-1]
            cross &= tg[None, :] > ii[:, None]
            nprev = np.cumsum(cross, axis=1) - cross
            ok = cross & (tg[None, :] > kb[:, None])
        r, c = np.nonzero(ok)
        if r.size == 0:
            continue
        for key, val in (("s", np.full(r.size, s)), ("t", c), ("p", p[r]), ("hw", hw[r]), ("i", ii[r]), ("kb", kb[r]), ("n_prev", nprev[r, c])):
            cols[key].append(val)
    return _cat(cols)


def flip_events(H, L, C, atr, d):
    """Flip-zone retest candidates on resistance levels `d`. Broken by a CLOSE above the zone top at b (first, after activation).
    Retest bar t > b: zone intersected, no close below the zone bottom in (b, t]. `is_first`: t is the first zone-touching bar after b
    (a touch that then closes below the bottom kills the flip; a touch closing inside it is a failed first retest). Columns: s, t, p,
    hw, i, kb, b, touches (bar-touch episodes before the break + 1), is_first, age_break (t-b), cab (close above the zone top)."""
    T = H.shape[0]
    cols = {k: [] for k in ("s", "t", "p", "hw", "i", "kb", "b", "touches", "is_first", "age_break", "cab")}
    tg = np.arange(T)
    for s, a, b_ in _groups(d["s"]):
        Hs, Ls, Cs = _col(H, s), _col(L, s), _col(C, s)
        p, hw, kb, ii = d["p"][a:b_], d["hw"][a:b_], d["kb"][a:b_], d["i"][a:b_]
        top, bot = (p + hw)[:, None], (p - hw)[:, None]
        after = tg[None, :] > kb[:, None]
        with np.errstate(invalid="ignore"):
            brk = (Cs[None, :] > top) & after
            anyb = brk.any(1)
            if not anyb.any():
                continue
            bb = np.where(anyb, brk.argmax(1), T)
            aft_b = tg[None, :] > bb[:, None]
            inzone = (Ls[None, :] <= top) & (Hs[None, :] >= bot)
            touch2 = inzone & aft_b
            cumfail = np.cumsum((Cs[None, :] < bot) & aft_b, axis=1)
            first_t = np.where(touch2.any(1), touch2.argmax(1), T)
            ok = touch2 & (cumfail == 0)
            touch1 = inzone & after & (tg[None, :] < bb[:, None])
            epi1 = touch1.copy()
            epi1[:, 1:] &= ~touch1[:, :-1]
            n_ep = epi1.sum(1) + 1
        r, c = np.nonzero(ok)
        if r.size == 0:
            continue
        for key, val in (("s", np.full(r.size, s)), ("t", c), ("p", p[r]), ("hw", hw[r]), ("i", ii[r]), ("kb", kb[r]), ("b", bb[r]),
                         ("touches", n_ep[r]), ("is_first", c == first_t[r]), ("age_break", c - bb[r]), ("cab", Cs[c] > top[r, 0])):
            cols[key].append(val)
    return _cat(cols)
