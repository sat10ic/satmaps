"""Behaviour tests (addendum v2 Prompt 2): do real levels / trend lines / zones / gaps hold more than random lines, and do breaks / sweeps /
candles lead to better forward moves than random moments? Discovery only; universe A with replication on B; daily and weekly, alone and pooled.
Fixed settings: swing strength 3, 0.25 ATR level tolerance.

Touch scoring: a touch HOLDS if price moves 1 ATR away (high >= zone top + 1 ATR) before any close more than 0.25 ATR through the level
(close < zone bottom - 0.25 ATR); it BREAKS if that close comes first (or in the same bar); unresolved after 50 bars. ATR = the ATR at the touch bar.
"""
from __future__ import annotations

import numpy as np

from .consts import SEED
from .levels import _col, _groups
from .structure import Structure
from . import zones as ZN
from .setups import candle_flags

K_B = 3
TOL_B = 0.25
AWAY_ATR, THROUGH_ATR = 1.0, 0.25
RESOLVE_BARS = 50
LIFE_CAP = 120
SHIFT_LO, SHIFT_HI, MIN_SEP, TRIES = 1.0, 3.0, 0.5, 30
FWD_BARS = 5
N_CTRL = 20


# ---------------------------------------------------------------------------------------------- line objects
def level_lines(ctx, tf, m=2, box=False):
    """Real support levels as line objects (cluster defs with min touches m, swing strength 3, tolerance 0.25 ATR)."""
    B = ctx.charts[tf]
    d = ctx.clusters(tf, K_B, TOL_B, "S").defs(m, box, TOL_B)
    return _finish_lines(B, d["s"], d["kb"], d["p"], np.zeros(d["s"].size), d["hw"])


def _finish_lines(B, s, t0, a, slope, hw):
    """Add the life end: first close more than THROUGH_ATR below the zone bottom (death), or the age cap."""
    t1 = np.minimum(t0 + LIFE_CAP, B.nvalid - 1).astype(np.int64)
    tg = np.arange(B.T)[None, :]
    for st, lo, hi in _groups(s):
        Cs, As = _col(B.C, st), _col(B.atr, st)
        v = a[lo:hi, None] + slope[lo:hi, None] * (tg - t0[lo:hi, None])
        with np.errstate(invalid="ignore"):
            dead = (Cs[None, :] < (v - hw[lo:hi, None]) - THROUGH_ATR * As[None, :]) & (tg > t0[lo:hi, None]) & (tg <= t1[lo:hi, None])
        anyd = dead.any(1)
        t1[lo:hi] = np.where(anyd, dead.argmax(1), t1[lo:hi])
    return dict(s=s.astype(np.int64), t0=t0.astype(np.int64), t1=t1, a=a.astype(float), slope=slope.astype(float), hw=hw.astype(float))


def trend_lines(ctx, tf, touches=2):
    B = ctx.charts[tf]
    st = ctx.structure(tf, K_B)
    tl = st.trendline(TOL_B, touches)
    key = np.where(tl["ok"], tl["i0"], -1)
    T, N = key.shape
    s_l, t0_l, a_l, sl_l, hw_l, t1_l = [], [], [], [], [], []
    for s in range(N):
        k = key[:, s]
        chg = np.flatnonzero(np.diff(np.r_[-2, k]) != 0)
        ends = np.r_[chg[1:], T]
        for a0, b0 in zip(chg, ends):
            if k[a0] < 0:
                continue
            t0 = int(max(a0, tl["kb0"][a0, s] + 1))
            t1 = int(min(b0 - 1, t0 + LIFE_CAP))
            if t1 <= t0:
                continue
            s_l.append(s); t0_l.append(t0); a_l.append(tl["v"][t0, s]); sl_l.append(tl["slope"][t0, s]); hw_l.append(TOL_B * B.atr[t0, s]); t1_l.append(t1)
    return dict(s=np.array(s_l, np.int64), t0=np.array(t0_l, np.int64), t1=np.array(t1_l, np.int64), a=np.array(a_l), slope=np.array(sl_l), hw=np.array(hw_l))


def zone_lines(ctx, tf, kind):
    """Demand zones / FVGs as horizontal boxes living from completion+1 to the age cap (first return only)."""
    B = ctx.charts[tf]
    z = ZN.demand_zones(B.O, B.H, B.L, B.C, B.atr) if kind == "demand" else ZN.fvg_zones(B.H, B.L, B.atr, 0.25)
    t0 = z["u"] + 1
    ok = t0 < B.nvalid
    return dict(s=z["s"][ok].astype(np.int64), t0=t0[ok].astype(np.int64), t1=np.minimum(t0[ok] + LIFE_CAP, B.nvalid - 1).astype(np.int64),
                a=0.5 * (z["top"] + z["bot"])[ok], slope=np.zeros(ok.sum()), hw=0.5 * (z["top"] - z["bot"])[ok])


def sub_lines(ln, m):
    return {k: v[m] for k, v in ln.items()}


# ---------------------------------------------------------------------------------------------- scoring
def score_lines(B, ln, first_only=False, lo=0, hi=None):
    """Touch events of the lines and their outcome. Returns dict: s, line, t, out (0 hold, 1 break, 2 unresolved). A touch episode starts on
    a bar whose range reaches the zone from above (previous close above the zone top). first_only: only each line's first touch."""
    hi = B.nvalid - 1 if hi is None else hi
    cols = {k: [] for k in ("s", "line", "t")}
    tg = np.arange(B.T)[None, :]
    for s, a, b in _groups(ln["s"]):
        Hs, Ls, Cs = _col(B.H, s), _col(B.L, s), _col(B.C, s)
        t0, t1 = ln["t0"][a:b, None], ln["t1"][a:b, None]
        v = ln["a"][a:b, None] + ln["slope"][a:b, None] * (tg - t0)
        top, bot = v + ln["hw"][a:b, None], v - ln["hw"][a:b, None]
        Cprev = np.concatenate([[np.nan], Cs[:-1]])
        with np.errstate(invalid="ignore"):
            epi = (Ls[None, :] <= top) & (Hs[None, :] >= bot) & (Cprev[None, :] > top) & (tg >= np.maximum(t0, 1)) & (tg <= t1)
        if first_only:
            has = epi.any(1)
            fi = epi.argmax(1)
            epi = np.zeros_like(epi)
            epi[np.flatnonzero(has), fi[has]] = True
        r, c = np.nonzero(epi)
        cols["s"].append(np.full(r.size, s)); cols["line"].append(a + r); cols["t"].append(c)
    cols = {k: (np.concatenate(v) if v else np.zeros(0, dtype=np.int64)) for k, v in cols.items()}
    ev = {k: np.asarray(v, dtype=np.int64) for k, v in cols.items()}
    keep = (ev["t"] >= lo) & (ev["t"] <= hi)
    ev = {k: v[keep] for k, v in ev.items()}
    n = ev["t"].size
    out = np.full(n, 2, dtype=np.int8)
    if n:
        t, s, j = ev["t"], ev["s"], ev["line"]
        atr = B.atr[t, s].astype(np.float64)
        u = t[:, None] + np.arange(RESOLVE_BARS)[None, :]
        okb = u < B.nvalid
        uc = np.clip(u, 0, B.T - 1)
        v = ln["a"][j][:, None] + ln["slope"][j][:, None] * (uc - ln["t0"][j][:, None])
        hw = ln["hw"][j][:, None]
        with np.errstate(invalid="ignore"):
            away = (B.H[uc, s[:, None]] >= v + hw + AWAY_ATR * atr[:, None]) & okb & (np.arange(RESOLVE_BARS)[None, :] >= 1)      # "away" is scored from t+1 (m5)
            through = (B.C[uc, s[:, None]] < v - hw - THROUGH_ATR * atr[:, None]) & okb
        fa = np.where(away.any(1), away.argmax(1), BIG)
        ft = np.where(through.any(1), through.argmax(1), BIG)
        out = np.where(ft <= fa, np.where(ft < BIG, 1, 2), 0).astype(np.int8)
        out = np.where((fa == BIG) & (ft == BIG), 2, out).astype(np.int8)
        # touches too close to the end of the data cannot resolve: drop them instead of calling them unresolved
        full = (t + RESOLVE_BARS) < B.nvalid
        resolved = (out != 2)
        keep = resolved | full
        ev = {k: v_[keep] for k, v_ in ev.items()}
        out = out[keep]
    ev["out"] = out
    return ev


BIG = 10 ** 6


def _stock_rng(seed, sym):
    import zlib
    return np.random.default_rng([int(seed), zlib.crc32(str(sym).encode())])


def death_within(B, ln):
    """Shorten each line's life to its own death (first close more than THROUGH_ATR below the zone bottom, after t0), the same rule for real lines and
    for shifted controls, so a control cannot log several breaks per life while a real line logs at most one (m5)."""
    t1 = ln["t1"].copy()
    tg = np.arange(B.T)[None, :]
    for st, lo, hi in _groups(ln["s"]):
        Cs, As = _col(B.C, st), _col(B.atr, st)
        v = ln["a"][lo:hi, None] + ln["slope"][lo:hi, None] * (tg - ln["t0"][lo:hi, None])
        with np.errstate(invalid="ignore"):
            dead = (Cs[None, :] < (v - ln["hw"][lo:hi, None]) - THROUGH_ATR * As[None, :]) & (tg > ln["t0"][lo:hi, None]) & (tg <= t1[lo:hi, None])
        anyd = dead.any(1)
        t1[lo:hi] = np.where(anyd, dead.argmax(1), t1[lo:hi])
    return dict(ln, t1=t1)


def shift_lines(B, ln, seed):
    """Random-line controls: each real line moved up or down by 1-3 ATR (ATR at its start), at least 0.5 ATR from every real line of that stock
    whose life overlaps (checked at both ends of the life), same life, same slope, same width. Lines for which no valid shift is found in
    TRIES draws are dropped (both from the control and from the matched real set via the returned `kept` mask). The random stream is seeded per
    STOCK (seed + symbol), so a stock's controls do not depend on which other stocks share the batch."""
    n = ln["s"].size
    kept = np.zeros(n, bool)
    a_new = ln["a"].copy()
    for s, lo, hi in _groups(ln["s"]):
        rng = _stock_rng(seed, B.syms[s])
        idx = np.arange(lo, hi)
        t0, t1, a, sl, hw = (ln[k][idx] for k in ("t0", "t1", "a", "slope", "hw"))
        atr0 = B.atr[t0, s].astype(np.float64)
        P = idx.size
        mag = rng.uniform(SHIFT_LO, SHIFT_HI, size=(P, TRIES)) * atr0[:, None]
        sgn = rng.choice([-1.0, 1.0], size=(P, TRIES))
        dy = mag * sgn
        v0 = a[None, :] + sl[None, :] * (t0[:, None] - t0[None, :])          # real line j at the start of line i
        v1 = a[None, :] + sl[None, :] * (t1[:, None] - t0[None, :])          # real line j at the end of line i
        overlap = (t0[:, None] <= t1[None, :]) & (t0[None, :] <= t1[:, None])
        hwsum = hw[None, :] + hw[:, None]
        end_off = sl * (t1 - t0)
        chosen = np.full(P, -1)
        todo = np.arange(P)
        for q in range(TRIES):
            if todo.size == 0:
                break
            c0 = a[todo] + dy[todo, q]
            c1 = a[todo] + end_off[todo] + dy[todo, q]
            lim = MIN_SEP * atr0[todo, None]
            bad = ((np.abs(c0[:, None] - v0[todo]) - hwsum[todo] < lim) | (np.abs(c1[:, None] - v1[todo]) - hwsum[todo] < lim)) & overlap[todo]
            ok = ~bad.any(1) & ((c0 - hw[todo]) > 0)
            chosen[todo[ok]] = q
            todo = todo[~ok]
        has = chosen >= 0
        a_new[idx] = a + dy[np.arange(P), np.maximum(chosen, 0)]
        kept[idx] = has
    ctrl = dict(ln, a=a_new)
    return {k: v[kept] for k, v in ctrl.items()}, kept


def compare_touches(real_ev, ctrl_ev, ab, n_boot=1000, seed=SEED):
    """Hold rates (resolved touches), real vs control, with a stock-clustered bootstrap CI of the difference. `ab` = universe-A flags per column."""
    rng = np.random.default_rng(seed)

    def rates(ev):
        res = ev["out"] != 2
        h = (ev["out"] == 0)
        return dict(touches=int(ev["out"].size), resolved=int(res.sum()), hold=int(h.sum()), brk=int((ev["out"] == 1).sum()),
                    unresolved=int((ev["out"] == 2).sum()), hold_rate=(float(h.sum() / res.sum()) if res.sum() else None))
    r, c = rates(real_ev), rates(ctrl_ev)
    diff = (r["hold_rate"] - c["hold_rate"]) if (r["hold_rate"] is not None and c["hold_rate"] is not None) else None
    ci = None
    if diff is not None:
        stocks = np.unique(np.r_[real_ev["s"], ctrl_ev["s"]])
        def per(ev):
            res = ev["out"] != 2
            h = (ev["out"] == 0)
            a = np.bincount(ev["s"][res], minlength=ab.size)[stocks]
            b = np.bincount(ev["s"][h], minlength=ab.size)[stocks]
            return a, b
        ra, rb = per(real_ev)
        ca, cb = per(ctrl_ev)
        ds = []
        for _ in range(n_boot):
            pick = rng.integers(stocks.size, size=stocks.size)
            if ra[pick].sum() == 0 or ca[pick].sum() == 0:
                continue
            ds.append(rb[pick].sum() / ra[pick].sum() - cb[pick].sum() / ca[pick].sum())
        if ds:
            ci = [float(np.percentile(ds, 2.5)), float(np.percentile(ds, 97.5))]
    return dict(real=r, control=c, diff_pp=(100 * diff if diff is not None else None), ci_pp=([100 * x for x in ci] if ci else None))


def run_touch_tests(ctx, ab, tfs=("D", "W"), seed=SEED, n_boot=500):
    """All object types x charts x universe (A, B) x {alone, pooled over charts}."""
    kinds = {"level": lambda tf: level_lines(ctx, tf, 2), "level_single_swing": lambda tf: level_lines(ctx, tf, 1), "trend_line": lambda tf: trend_lines(ctx, tf, 2),
             "demand_zone": lambda tf: zone_lines(ctx, tf, "demand"), "fvg": lambda tf: zone_lines(ctx, tf, "fvg")}
    result = {}
    for kind, mk in kinds.items():
        per_chart = {}
        for tf in tfs:
            B = ctx.charts[tf]
            ln = mk(tf)
            first = kind in ("demand_zone", "fvg")
            lo, hi = B.window_idx("2023-11-01", "2025-10-31")
            ev_r_all, ctrl_all = {}, {}
            for uname, um in (("A", ab), ("B", ~ab)):
                sel = um[ln["s"]] if ln["s"].size else np.zeros(0, bool)
                lu = sub_lines(ln, sel)
                if lu["s"].size == 0:
                    per_chart[(tf, uname)] = None
                    continue
                ctrl, kept = shift_lines(B, lu, seed)
                real = sub_lines(lu, kept)
                er = score_lines(B, real, first, lo, hi)
                ec = score_lines(B, ctrl, first, lo, hi)
                per_chart[(tf, uname)] = (er, ec)
        for uname in ("A", "B"):
            for tf in tfs:
                pc = per_chart.get((tf, uname))
                if pc:
                    result[f"{kind}|{tf}|{uname}"] = compare_touches(pc[0], pc[1], ab, n_boot, seed)
            parts = [per_chart.get((tf, uname)) for tf in tfs if per_chart.get((tf, uname))]
            if len(parts) > 1:
                er = {k: np.concatenate([p[0][k] for p in parts]) for k in ("s", "out")}
                ec = {k: np.concatenate([p[1][k] for p in parts]) for k in ("s", "out")}
                result[f"{kind}|pooled|{uname}"] = compare_touches(er, ec, ab, n_boot, seed)
    return result


# ---------------------------------------------------------------------------------------------- random moments
def forward_outcome(B):
    """(T,N) long outcome for a decision at the close of bar t: (close[t+5] - open[t+1]) / ATR[t]; NaN where unavailable or past the data."""
    T = B.T
    out = np.full((T, B.N), np.nan)
    with np.errstate(invalid="ignore", divide="ignore"):
        out[:T - FWD_BARS] = (B.C[FWD_BARS:].astype(np.float64) - B.O[1:T - FWD_BARS + 1].astype(np.float64)) / B.atr[:T - FWD_BARS]
    out[max(B.nvalid - FWD_BARS, 0):] = np.nan
    return out


def moment_events(ctx, tf):
    """Event bars (s, t) per class: breaks (BOS up, resistance-cluster breakout), sweeps (0.15 ATR, reclaim 1), candles (rejection, engulfing)."""
    B = ctx.charts[tf]
    st = ctx.structure(tf, K_B)
    ev = {}
    t, s = np.nonzero(st.bos_up)
    ev["break_bos"] = (s, t)
    bo = ctx.level_events("breakout", tf, K_B, TOL_B, 2, False)
    ev["break_cluster"] = (bo["s"].astype(np.int64), bo["t"].astype(np.int64))
    sig, _, _ = st.sweep(0.15, 1)
    t, s = np.nonzero(sig)
    ev["sweep"] = (s, t)
    tt, ss = np.nonzero(np.isfinite(B.C) & B.liquid)
    rej, eng = candle_flags(B, np.clip(tt, 1, None), ss)
    ev["candle_rejection"] = (ss[rej], tt[rej])
    ev["candle_engulfing"] = (ss[eng], tt[eng])
    return ev


def run_moment_tests(ctx, ab, tfs=("D", "W"), seed=SEED, n_boot=500):
    rng = np.random.default_rng(seed)
    result, pooled_parts = {}, {}
    for tf in tfs:
        B = ctx.charts[tf]
        fwd = forward_outcome(B)
        lo, hi = B.window_idx("2023-11-01", "2025-10-31")
        valid = np.isfinite(fwd) & B.liquid
        valid[:lo] = False
        valid[hi + 1:] = False
        for cls, (s, t) in moment_events(ctx, tf).items():
            for uname, um in (("A", ab), ("B", ~ab)):
                m = valid[t, s] & um[s]
                s_, t_ = s[m], t[m]
                if s_.size < 30:
                    result[f"{cls}|{tf}|{uname}"] = dict(events=int(s_.size), note="fewer than 30 events")
                    continue
                o_ev = fwd[t_, s_]
                # (a) 20 random bars of the same stock-chart
                ctrl_a = np.full(s_.size, np.nan)
                for st_, a, b in _groups(np.sort(s_)):
                    pass
                uniq = np.unique(s_)
                for stk in uniq:
                    ix = np.flatnonzero(s_ == stk)
                    bars = np.flatnonzero(valid[:, stk])
                    if bars.size < 5:
                        continue
                    draw = bars[rng.integers(bars.size, size=(ix.size, N_CTRL))]
                    ctrl_a[ix] = np.nanmean(fwd[draw, stk], axis=1)
                # (b) same date, 20 random stocks of the same liquidity tier (same universe)
                ctrl_b = np.full(s_.size, np.nan)
                tier_ev = B.tier[t_, s_]
                for i in range(s_.size):
                    cand = np.flatnonzero(valid[t_[i]] & um & (B.tier[t_[i]] == tier_ev[i]) & (np.arange(B.N) != s_[i]))
                    if cand.size >= 5:
                        ctrl_b[i] = np.nanmean(fwd[t_[i], cand[rng.integers(cand.size, size=N_CTRL)]])
                res = {}
                for name, ctrl in (("same_stock_random_bars", ctrl_a), ("same_date_random_stocks", ctrl_b)):
                    okm = np.isfinite(ctrl)
                    d = (o_ev - ctrl)[okm]
                    ss_ = s_[okm]
                    if d.size < 30:
                        res[name] = dict(n=int(d.size))
                        continue
                    ci = _boot_mean(d, ss_, n_boot, rng)
                    res[name] = dict(n=int(d.size), event_mean=float(o_ev[okm].mean()), control_mean=float(ctrl[okm].mean()), diff=float(d.mean()), ci=ci)
                result[f"{cls}|{tf}|{uname}"] = res
                pooled_parts.setdefault(f"{cls}|{uname}", []).append((o_ev, ctrl_a, ctrl_b, s_))
    for key, parts in pooled_parts.items():
        if len(parts) < 2:
            continue
        o = np.concatenate([p[0] for p in parts]); sa = np.concatenate([p[3] for p in parts])
        res = {}
        for name, idx in (("same_stock_random_bars", 1), ("same_date_random_stocks", 2)):
            ctrl = np.concatenate([p[idx] for p in parts])
            okm = np.isfinite(ctrl)
            d = (o - ctrl)[okm]
            if d.size >= 30:
                res[name] = dict(n=int(d.size), event_mean=float(o[okm].mean()), control_mean=float(ctrl[okm].mean()), diff=float(d.mean()), ci=_boot_mean(d, sa[okm], n_boot, rng))
        result[f"{key.split('|')[0]}|pooled|{key.split('|')[1]}"] = res
    return result


def _boot_mean(d, g, n_boot, rng):
    u, inv = np.unique(g, return_inverse=True)
    s = np.bincount(inv, weights=d, minlength=u.size)
    c = np.bincount(inv, minlength=u.size).astype(float)
    w = rng.multinomial(u.size, np.full(u.size, 1.0 / u.size), size=n_boot).astype(float)
    den = w @ c
    bm = (w @ s) / np.where(den > 0, den, np.nan)
    bm = bm[np.isfinite(bm)]
    return [float(np.percentile(bm, 2.5)), float(np.percentile(bm, 97.5))] if bm.size else None


# ---------------------------------------------------------------------------------------------- per-stock counts, random-walk null, excess
KINDS = {"level": lambda ctx, tf: level_lines(ctx, tf, 2), "level_single_swing": lambda ctx, tf: level_lines(ctx, tf, 1),
         "trend_line": lambda ctx, tf: trend_lines(ctx, tf, 2), "demand_zone": lambda ctx, tf: zone_lines(ctx, tf, "demand"),
         "fvg": lambda ctx, tf: zone_lines(ctx, tf, "fvg")}
COUNT_COLS = ("real_hold", "real_resolved", "real_touches", "ctrl_hold", "ctrl_resolved", "ctrl_touches")


def touch_stock_counts(ctx, tfs=("D", "W"), seed=SEED):
    """dict 'kind|tf' -> (N, 6) int64 per-stock counts (COUNT_COLS) of real-line and random-line touches in the discovery window."""
    out = {}
    for kind, mk in KINDS.items():
        for tf in tfs:
            B = ctx.charts[tf]
            counts = np.zeros((B.N, 6), dtype=np.int64)
            ln = mk(ctx, tf)
            if ln["s"].size:
                first = kind in ("demand_zone", "fvg")
                lo, hi = B.window_idx("2023-11-01", "2025-10-31")
                ctrl, kept = shift_lines(B, ln, seed)
                real = death_within(B, sub_lines(ln, kept))
                ctrl = death_within(B, ctrl)
                for ev, off in ((score_lines(B, real, first, lo, hi), 0), (score_lines(B, ctrl, first, lo, hi), 3)):
                    r = ev["out"] != 2
                    counts[:, off] += np.bincount(ev["s"][ev["out"] == 0], minlength=B.N)
                    counts[:, off + 1] += np.bincount(ev["s"][r], minlength=B.N)
                    counts[:, off + 2] += np.bincount(ev["s"], minlength=B.N)
            out[f"{kind}|{tf}"] = counts
    return out


def null_daily(Dd, cols, R, seed):
    """Sign-flip random-walk re-simulation of each stock in `cols`, R times: every bar keeps its own shape relative to the previous close (open, high, low,
    close / previous close) IN ITS OWN POSITION - so the volatility path, gaps and wick sizes are the stock's own - but each bar is independently
    reflected (log-returns negated, high and low swapped) with probability 1/2, then chained from the stock's first close. Trend and any serial
    dependence of the SIGN are destroyed; the |return| sequence is kept (m5). Same dates, presence of bars and turnover / liquidity as the real stock.
    Columns are stock-major: column j*R + r is replicate r of stock cols[j]."""
    T, n = len(Dd["dates"]), len(cols)
    O0, H0, L0, C0 = (Dd[k][:, cols].astype(np.float64) for k in ("O", "H", "L", "C"))
    prev = np.vstack([np.full((1, n), np.nan), C0[:-1]])
    with np.errstate(invalid="ignore", divide="ignore"):
        ro, rh, rl, rc = O0 / prev, H0 / prev, L0 / prev, C0 / prev
    good = np.isfinite(ro) & np.isfinite(rh) & np.isfinite(rl) & np.isfinite(rc)
    out = {k: np.full((T, n * R), np.nan, dtype=np.float32) for k in ("O", "H", "L", "C")}
    for j in range(n):
        rng = _stock_rng(seed, Dd["syms"][cols[j]])
        pres = np.flatnonzero(np.isfinite(C0[:, j]))
        vidx = np.flatnonzero(good[:, j])
        if pres.size < 30 or vidx.size < 30:
            continue
        f = pres[0]
        times = pres[1:]
        src = np.where(good[times, j], times, vidx[rng.integers(vidx.size, size=times.size)])           # a bar with no valid shape borrows a random good one
        flip = rng.random((times.size, R)) < 0.5
        lo_, lh_, ll_, lc_ = (np.log(X[src, j])[:, None] for X in (ro, rh, rl, rc))
        sg = np.where(flip, -1.0, 1.0)
        n_o, n_c = sg * lo_, sg * lc_
        n_h = np.where(flip, -ll_, lh_)
        n_l = np.where(flip, -lh_, ll_)
        cum = np.cumprod(np.exp(n_c), axis=0) * C0[f, j]
        pc = np.vstack([np.full((1, R), C0[f, j]), cum[:-1]])
        sl = slice(j * R, (j + 1) * R)
        for k, X0, nn in (("O", O0, n_o), ("H", H0, n_h), ("L", L0, n_l)):
            out[k][times, sl] = (pc * np.exp(nn)).astype(np.float32)
            out[k][f, sl] = X0[f, j]
        out["C"][times, sl] = cum.astype(np.float32)
        out["C"][f, sl] = C0[f, j]
    rep = lambda X: np.repeat(X[:, cols], R, axis=1)
    syms = np.array([f"{Dd['syms'][c]}|r{r}" for c in cols for r in range(R)], dtype=object)
    with np.errstate(invalid="ignore"):
        locked = out["H"] == out["L"]
    z = np.zeros(T, dtype=bool)
    return dict(dates=Dd["dates"], syms=syms, O=out["O"], H=out["H"], L=out["L"], C=out["C"], turn_med=rep(Dd["turn_med"]), liquid=rep(Dd["liquid"]),
                locked=locked, results=np.zeros((T, n * R), dtype=np.int8), breadth=np.zeros(T), pocket={k: z for k in ("sma50", "ema21", "ema21_ema50r", "sma200r")})


def null_counts_chunk(Dd, cols, R, seed, regime_d, chop_d, nvalid_date="2025-10-31"):
    """dict 'kind|tf' -> (R, len(cols), 6): per-stock counts for R random-walk replicates of each stock, run through the SAME harness."""
    from . import engine as EN
    from . import setups as SU
    sd = null_daily(Dd, cols, R, seed)
    charts, maps = EN.build_charts(sd, np.arange(sd["O"].shape[1]), regime_d, chop_d, nvalid_date)
    ctx = SU.Ctx(charts, maps)
    flat = touch_stock_counts(ctx, ("D", "W"), seed)
    return {k: v.reshape(len(cols), R, 6).transpose(1, 0, 2).astype(np.int32) for k, v in flat.items()}


def _gap(c):
    with np.errstate(invalid="ignore", divide="ignore"):
        return c[..., 0] / c[..., 1] - c[..., 3] / c[..., 4]


def null_adjust(obs, null, ab, n_boot=2000, seed=SEED):
    """EXCESS over the random-walk null. obs: 'kind|tf' -> (N,6); null: 'kind|tf' -> (R,N,6); ab: bool per stock (universe A). For every kind x chart
    (D, W, pooled) x universe (A, B): gap = real hold rate - random-line hold rate (pp); null gap distribution = aggregate over the universe's
    stocks where each stock independently draws one of its R re-simulations (n_boot draws); excess = observed gap - mean null gap; the CI pairs a
    stock-bootstrap of the observed gap with a null draw. PASS = excess CI lower bound > 0."""
    rng = np.random.default_rng(seed)
    out = {}
    kinds = sorted({k.split("|")[0] for k in obs})
    for kind in kinds:
        for chart, tfs in (("D", ("D",)), ("W", ("W",)), ("pooled", ("D", "W"))):
            for uname, um in (("A", ab), ("B", ~ab)):
                o = sum(obs[f"{kind}|{tf}"][um] for tf in tfs).astype(float)                     # (nU, 6)
                nl = sum(null[f"{kind}|{tf}"][:, um, :] for tf in tfs).astype(float)            # (R, nU, 6)
                if o[:, 1].sum() < 30 or o[:, 4].sum() < 30:
                    continue
                R, nU = nl.shape[0], nl.shape[1]
                obs_gap = float(_gap(o.sum(0)))
                ng = np.empty(n_boot)
                for q0 in range(0, n_boot, 500):
                    q1 = min(q0 + 500, n_boot)
                    pick = rng.integers(R, size=(q1 - q0, nU))
                    ng[q0:q1] = _gap(nl[pick, np.arange(nU)[None, :], :].sum(1))
                w = rng.multinomial(nU, np.full(nU, 1.0 / nU), size=n_boot).astype(float)
                og = _gap(w @ o)
                ex = (og - ng)[np.isfinite(og - ng)]
                null_mean = float(np.nanmean(ng))
                lo, hi = np.percentile(ex, [2.5, 97.5]) if ex.size else (np.nan, np.nan)
                out[f"{kind}|{chart}|{uname}"] = dict(
                    real_hold_rate=float(o[:, 0].sum() / o[:, 1].sum()), random_line_hold_rate=float(o[:, 3].sum() / o[:, 4].sum()), observed_gap_pp=100 * obs_gap,
                    null_gap_mean_pp=100 * null_mean, null_gap_sd_pp=100 * float(np.nanstd(ng)), null_replicates_per_stock=int(R),
                    excess_pp=100 * (obs_gap - null_mean), excess_ci_pp=[100 * float(lo), 100 * float(hi)],
                    verdict=("PASS (excess CI > 0)" if lo > 0 else ("BELOW NULL (excess CI < 0)" if hi < 0 else "NO EXCESS (CI spans 0)")),
                    touches_real=int(o[:, 2].sum()), touches_random=int(o[:, 5].sum()))
    return out
