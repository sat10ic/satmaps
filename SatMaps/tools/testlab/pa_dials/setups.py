"""Signal events for the ten long-only setups, plus confirmation, filters, trigger-chart mapping and per-stock dedupe.

A variant `v` is a dict of dials (engine.DIALS). `generate(ctx, v, lo, hi)` returns the surviving signals on the SETUP chart as flat arrays
and, when the trigger chart is the lower one (weekly setup, daily trigger), the trigger-chart bar `e_tr` at whose close the order is placed.
Everything is judged with bars <= e only (e = the setup-chart bar whose close completes the signal). A higher-chart bar is used only
after its close.
"""
from __future__ import annotations

import numpy as np

from . import levels as LV
from . import zones as ZN
from .structure import Structure

SETUPS = ("level_bounce", "breakout", "flip_zone", "trend_pullback", "trend_line", "bos_continuation", "choch_reversal",
          "sweep_reclaim", "demand_zone", "fair_value_gap")
STRONG_REJ = 0.5          # rejection candle: lower wick >= this share of the bar range
K_DEFAULT = 3             # swing strength used by structure exits / next-swing targets / trend filters when the setup has no k
LC_WIN = 10               # trigger-chart bars after a weekly signal in which a lower-chart BOS must appear
FILL_WINDOW = {"D": 3, "W": 2}   # limit orders stay live this many TRIGGER bars after e_tr
CAP = {"D": 40, "W": 13}         # holding cap (trigger bars) when no time exit is chosen
FVG_GAP_MIN = 0.25        # FVG used by the gap-confluence filter
GAP_LOOKBACK = 30
PB_LOOKBACK = 20
PRIOR_LONG = {"D": 63, "W": 13}      # prior-move look-back (bars) for breakout bases
PRIOR_RECENT = {"D": 20, "W": 4}
PRIOR_PCT = 0.30
PRIOR_ATR = 3.0
LATER = ("hammer_after_bo", "engulf_after_nr", "gap_up_hold", "ma_bounce_post_bo", "ma_reclaim_after_failed_bo_at", "any_after_bo")
HAMMER_WICK_BODY = 2.0     # LAB DEFAULT (transcript gives no geometry): lower wick >= 2 x body
HAMMER_DCR = 0.65          # LAB DEFAULT
GAP_DCR = 0.65             # LAB DEFAULT (spec 6.9: gap_up_hold DCR >= 0.65)
NR_N = 4                   # NR4: the prior bar's range is the smallest of the last 4 bars
BOFAIL_MAX = 0.5           # LAB DEFAULT threshold of the failure-rate brake
EMA_SPANS = (10, 20, 50)


class Ctx:
    """Caches for the charts of one stock sample. charts: dict tf -> engine.Bars ('D' always, 'W' optional)."""

    def __init__(self, charts, maps):
        self.charts, self.maps = charts, maps
        self._st, self._cl, self._ev, self._misc = {}, {}, {}, {}

    def drop_k(self, tf, k):
        """Free every cache that belongs to (chart, swing strength k): the structure (the trend-filter array `up3` stays referenced from the misc cache),
        the level clusters and the level event tables. Zone events are small and kept."""
        self._st.pop((tf, k), None)
        for key in [x for x in self._cl if x[0] == tf and x[1] == k]:
            del self._cl[key]
        for key in [x for x in self._ev if x[0] in ("bounce", "breakout", "flip") and x[1] == tf and x[2] == k]:
            del self._ev[key]

    def structure(self, tf, k):
        key = (tf, k)
        if key not in self._st:
            B = self.charts[tf]
            self._st[key] = Structure(B.H, B.L, B.C, B.atr, k, B.O)
        return self._st[key]

    def clusters(self, tf, k, tol, side):
        key = (tf, k, tol, side)
        if key not in self._cl:
            B = self.charts[tf]
            self._cl[key] = LV.build_clusters(B.H, B.L, B.atr, k, tol, side)
        return self._cl[key]

    def level_events(self, kind, tf, k, tol, m, box):
        key = (kind, tf, k, tol, m, box)
        if key not in self._ev:
            B = self.charts[tf]
            side = "S" if kind == "bounce" else "R"
            d = self.clusters(tf, k, tol, side).defs(m, box, tol)
            fn = {"bounce": LV.support_events, "breakout": LV.breakout_events, "flip": LV.flip_events}[kind]
            self._ev[key] = fn(B.H, B.L, B.C, B.atr, d)
        return self._ev[key]

    def zone_events(self, kind, tf, arg):
        key = (kind, tf, arg)
        if key not in self._ev:
            B = self.charts[tf]
            z = ZN.demand_zones(B.O, B.H, B.L, B.C, B.atr) if kind == "demand" else ZN.fvg_zones(B.H, B.L, B.atr, arg)
            self._ev[key] = ZN.first_return_events(B.H, B.L, B.C, B.atr, z)
        return self._ev[key]

    def misc(self, name, tf):
        key = (name, tf)
        if key not in self._misc:
            B = self.charts[tf]
            if name == "hh":      # highest high of the PB_LOOKBACK bars before t
                import pandas as pd
                x = pd.DataFrame(B.H.astype(np.float64)).rolling(PB_LOOKBACK, min_periods=PB_LOOKBACK).max().to_numpy()
                self._misc[key] = np.vstack([np.full((1, B.N), np.nan), x[:-1]])
            elif name == "fvg":   # latest bullish FVG formed within GAP_LOOKBACK bars (top, bot)
                z = ZN.fvg_zones(B.H, B.L, B.atr, FVG_GAP_MIN)
                T, N = B.T, B.N
                mark = np.zeros((T, N), dtype=bool)
                mark[z["u"], z["s"]] = True
                from .structure import ff_idx
                f = ff_idx(mark)
                age = np.arange(T)[:, None] - f
                top, bot = np.full((T, N), np.nan), np.full((T, N), np.nan)
                tmp_t, tmp_b = np.full((T, N), np.nan), np.full((T, N), np.nan)
                tmp_t[z["u"], z["s"]], tmp_b[z["u"], z["s"]] = z["top"], z["bot"]
                ok = (f >= 0) & (age <= GAP_LOOKBACK)
                top = np.where(ok, np.take_along_axis(tmp_t, np.clip(f, 0, None), 0), np.nan)
                bot = np.where(ok, np.take_along_axis(tmp_b, np.clip(f, 0, None), 0), np.nan)
                self._misc[key] = (top, bot)
            elif name == "prior":
                import pandas as pd
                Cd = pd.DataFrame(B.C.astype(np.float64))
                lo = Cd.rolling(PRIOR_LONG[tf], min_periods=PRIOR_LONG[tf]).min()                 # lowest close of the look-back ending at j (j included)
                with np.errstate(invalid="ignore", divide="ignore"):
                    ratio = (Cd / lo)                                                             # rise from a low that came BEFORE (or at) j - order respected (m6)
                    rise_atr = (Cd - lo) / pd.DataFrame(B.atr.astype(np.float64))
                best_pct = ratio.rolling(PRIOR_RECENT[tf], min_periods=PRIOR_RECENT[tf]).max().to_numpy()
                best_atr = rise_atr.rolling(PRIOR_RECENT[tf], min_periods=PRIOR_RECENT[tf]).max().to_numpy()
                best_pct, best_atr = (np.vstack([np.full((1, B.N), np.nan), x[:-1]]) for x in (best_pct, best_atr))   # prior bars only
                self._misc[key] = (best_pct - 1.0, best_atr)
            elif name == "up3":
                self._misc[key] = self.structure(tf, K_DEFAULT).up_now
        return self._misc[key]


# ====================================================================================== raw events
def _raw(ctx, v):
    """Raw signal bars for the setup. Returns dict: s, t, top, bot, lim, cab (or None), mid (fvg middle low or None), n_prev (or None)."""
    setup, tf, k, A = v["setup"], v["tf"], v["k"], v["age"]
    B = ctx.charts[tf]
    box = v.get("shape") == "box"
    tol = v.get("tol")
    out = {}

    def pack(s, t, top, bot, lim=None, cab=None, mid=None, n_prev=None, lvl_idx=None):
        out.update(s=np.asarray(s, np.int64), t=np.asarray(t, np.int64), top=np.asarray(top, float), bot=np.asarray(bot, float),
                   lim=np.asarray(top if lim is None else lim, float), cab=None if cab is None else np.asarray(cab, bool),
                   mid=None if mid is None else np.asarray(mid, float), n_prev=None if n_prev is None else np.asarray(n_prev))
        return out

    if setup == "level_bounce":
        e = ctx.level_events("bounce", tf, k, tol, v["touches"], box)
        m = (e["t"] - e["kb"]) <= A
        return pack(e["s"][m], e["t"][m], (e["p"] + e["hw"])[m], (e["p"] - e["hw"])[m], cab=e["cab"][m])
    if setup == "breakout":
        e = ctx.level_events("breakout", tf, k, tol, v["touches"], box)
        m = (e["t"] - e["kb"]) <= A
        if v.get("prior_move") not in (None, "off"):
            pct, atrm = ctx.misc("prior", tf)
            pm = pct[e["t"], e["s"]] >= PRIOR_PCT if v["prior_move"] == "pct30_63" else atrm[e["t"], e["s"]] >= PRIOR_ATR
            m &= pm
        if v.get("bo_volz") not in (None, "off"):
            m &= B.volz[e["t"], e["s"]] >= float(v["bo_volz"])
        if v.get("bo_candle") not in (None, "off"):
            rng = (B.H[e["t"], e["s"]] - B.L[e["t"], e["s"]]).astype(np.float64)
            with np.errstate(invalid="ignore", divide="ignore"):
                m &= ((B.C[e["t"], e["s"]] - B.L[e["t"], e["s"]]) / rng) >= float(v["bo_candle"])
        top, bot = (e["p"] + e["hw"])[m], (e["p"] - e["hw"])[m]
        return pack(e["s"][m], e["t"][m], top, bot, cab=np.ones(m.sum(), bool), n_prev=e["n_prev"][m])
    if setup == "flip_zone":
        e = ctx.level_events("flip", tf, k, tol, v["touches"], box)
        m = e["age_break"] <= v["window"]
        if v["flip_mode"] == "first":
            m &= e["is_first"].astype(bool)
        return pack(e["s"][m], e["t"][m], (e["p"] + e["hw"])[m], (e["p"] - e["hw"])[m], cab=e["cab"][m])
    st = ctx.structure(tf, k if k is not None else K_DEFAULT)
    if setup == "trend_pullback":
        sig, lvl, lidx, pbl = st.pullback(v["pb_depth"])
        t, s = np.nonzero(sig)
        m = (t - lidx[t, s]) <= A
        t, s = t[m], s[m]
        return pack(s, t, lvl[t, s], pbl[t, s])
    if setup == "trend_line":
        tl = st.trendline(tol, v["touches"])
        tola = tol * B.atr
        with np.errstate(invalid="ignore"):
            touch = tl["ok"] & (B.L <= tl["v"] + tola) & (B.C >= tl["v"] - tola)
            epi = touch.copy()
            epi[1:] &= ~touch[:-1]
            epi &= (np.arange(B.T)[:, None] - tl["kb0"]) <= A
        t, s = np.nonzero(epi)
        vv = tl["v"][t, s]
        return pack(s, t, vv, vv - tola[t, s], cab=B.C[t, s] > vv)
    if setup in ("bos_continuation", "choch_reversal"):
        flag = st.bos_up if setup == "bos_continuation" else st.choch_up
        t, s = np.nonzero(flag)
        lvl = st.brk_lvl[t, s]
        m = (t - st.brk_idx[t, s]) <= A
        return pack(s[m], t[m], lvl[m], lvl[m])
    if setup == "sweep_reclaim":
        sig, lv, lidx = st.sweep(v["sweep_depth"], v["reclaim_bars"])
        t, s = np.nonzero(sig)
        m = (t - lidx[t, s]) <= A
        t, s = t[m], s[m]
        return pack(s, t, lv[t, s], lv[t, s])
    if setup in ("demand_zone", "fair_value_gap"):
        e = ctx.zone_events("demand" if setup == "demand_zone" else "fvg", tf, None if setup == "demand_zone" else v["fvg_min"])
        m = (e["t"] - e["kb"]) <= A
        mid = e["mid_low"][m] if setup == "fair_value_gap" else None
        return pack(e["s"][m], e["t"][m], (e["p"] + e["hw"])[m], (e["p"] - e["hw"])[m], cab=e["cab"][m], mid=mid)
    raise ValueError(f"unknown setup {setup}")


def candle_flags(B, t, s):
    """Rejection (long lower wick) and bullish-engulfing flags of bar t."""
    O, H, L, C = (X[t, s].astype(np.float64) for X in (B.O, B.H, B.L, B.C))
    rng = H - L
    with np.errstate(invalid="ignore", divide="ignore"):
        rej = (rng > 0) & ((np.minimum(O, C) - L) >= STRONG_REJ * rng)
        Op, Cp = B.O[t - 1, s].astype(np.float64), B.C[t - 1, s].astype(np.float64)
        eng = (C > O) & (Cp < Op) & (O <= Cp) & (C >= Op) & (t >= 1)
    return rej, eng


def later_confirm(B, v, t, s, top, bot):
    """First bar j in (t, t+window] that confirms a breakout (the breakout bar itself is skipped). Returns j or -1.
      hammer_after_bo        lower wick >= 2 x body (LAB DEFAULT), DCR >= 0.65 (LAB DEFAULT), closing back above the zone top
      engulf_after_nr        bullish engulfing right after a narrow-range (NR4) day
      gap_up_hold            open above the breakout bar's high, low above the prior close, DCR >= 0.65
      ma_bounce_post_bo      FIRST touch since the breakout of a rising EMA10/20/50 from above that closes back above it (touch count == 1)
      ma_reclaim_after_failed_bo_at   OWN detector: the breakout closes back below the pivot (zone bottom) or the EMA20, then the first close back
                                      above that EMA20, all inside the window (NOT ema50_break_retest_at)
    The first four are void if a close below the zone bottom happened first (a failed breakout); the reclaim detector requires that failure."""
    n = t.size
    out = np.full(n, -1, np.int64)
    failed = np.zeros(n, bool)            # a close below the zone bottom since the breakout bar
    fail_any = np.zeros(n, bool)          # failure for the reclaim detector: close below the zone bottom OR below the EMA20
    touched = np.zeros(n, bool)           # an EMA touch has already happened (bounce must be the first)
    kind = v["confirm"]
    for r in range(1, int(v["confirm_window"]) + 1):
        j = t + r
        okb = j < B.nvalid
        jj = np.clip(j, 2, B.T - 1)
        with np.errstate(invalid="ignore", divide="ignore"):
            C, O, H, L = (X[jj, s].astype(np.float64) for X in (B.C, B.O, B.H, B.L))
            body, rng = np.abs(C - O), H - L
            dcr = (C - L) / rng
            lower = np.minimum(O, C) - L
            hammer = (rng > 0) & (lower >= HAMMER_WICK_BODY * body) & (dcr >= HAMMER_DCR) & (C > top)
            Cp, Op, Hp, Lp = (X[jj - 1, s].astype(np.float64) for X in (B.C, B.O, B.H, B.L))
            rng_p = [(B.H[jj - 1 - q, s] - B.L[jj - 1 - q, s]).astype(np.float64) for q in range(NR_N)]
            nr = rng_p[0] <= np.minimum.reduce(rng_p)
            eng = (C > O) & (Cp < Op) & (O <= Cp) & (C >= Op) & nr
            gap = (O > B.H[t, s].astype(np.float64)) & (L > Cp) & (dcr >= GAP_DCR)
            # EMA bounce (first touch, rising EMA)
            bounce = np.zeros(n, bool)
            touch_now = np.zeros(n, bool)
            for span in EMA_SPANS:
                ema = getattr(B, f"ema{span}")
                e_now, e_prev = ema[jj, s].astype(np.float64), ema[jj - 2, s].astype(np.float64)
                tch = (L <= e_now) & (e_now > e_prev) & (Cp > e_now)
                touch_now |= tch
                bounce |= tch & (C > e_now)
            bounce &= ~touched & (C > O)
            touched |= okb & touch_now
            e20, e20p = B.ema20[jj, s].astype(np.float64), B.ema20[jj - 1, s].astype(np.float64)
            fail_here = (C < bot) | (C < e20)
            reclaim = fail_any & (C > e20) & (C > top)           # a failure on an EARLIER bar, now back above the MA AND above the failed pivot (spec 6.9 A6, M5)
        failed |= okb & (C < bot)
        hit = {"hammer_after_bo": hammer, "engulf_after_nr": eng, "gap_up_hold": gap, "ma_bounce_post_bo": bounce,
               "ma_reclaim_after_failed_bo_at": reclaim}
        clean = ~failed
        if kind == "any_after_bo":
            ok = (hammer | eng | gap | bounce) & clean | reclaim
        elif kind == "ma_reclaim_after_failed_bo_at":
            ok = reclaim
        else:
            ok = hit[kind] & clean
        new = okb & ok & (out < 0)
        out = np.where(new, j, out)
        fail_any |= okb & fail_here
    return out


def _confirm(B, v, r):
    mode = v["confirm"]
    n = r["t"].size
    if mode in ("none", "lower_bos") or mode in LATER:
        return np.ones(n, bool)
    rej, eng = candle_flags(B, r["t"], r["s"])
    if mode == "close_back":
        return r["cab"].copy() if r["cab"] is not None else np.zeros(n, bool)
    return {"rejection": rej, "engulfing": eng, "either": rej | eng}[mode]


def _filters(ctx, v, B, e, s, r_sub):
    keep = np.ones(e.size, bool)
    tf = v["tf"]
    f = v["f_trend"]
    if f == "setup":
        keep &= ctx.misc("up3", tf)[e, s]
    elif f == "higher":      # tf D only: the last COMPLETE weekly bar
        wk = ctx.maps["w_complete"][e]
        W_up = ctx.misc("up3", "W")
        keep &= (wk >= 0) & W_up[np.clip(wk, 0, None), s]
    if v["f_chop"] == "skip":
        keep &= B.chop[e] != "CHOP"
    if v["f_run"] != "off":
        n = int(v["f_run"])
        e0 = np.clip(e - n, 0, None)
        with np.errstate(invalid="ignore"):
            run = B.C[e, s].astype(np.float64) / B.C[e0, s].astype(np.float64) - 1.0
        keep &= np.isfinite(run) & (run <= 0) & (e >= n)
    if v["f_fresh"] == "on" and r_sub["n_prev"] is not None:
        keep &= r_sub["n_prev"] == 0
    if v["f_pbdepth"] != "off":
        hh = ctx.misc("hh", tf)[e, s]
        with np.errstate(invalid="ignore"):
            keep &= ((hh - B.L[e, s]) / B.atr[e, s]) >= float(v["f_pbdepth"])
    if v["f_gap"] == "on":
        gt, gb = ctx.misc("fvg", tf)
        with np.errstate(invalid="ignore"):
            keep &= (gt[e, s] >= r_sub["bot"]) & (gb[e, s] <= r_sub["top"])
    if v["f_tier"] != "off":
        keep &= (B.tier[e, s] == 0) if v["f_tier"] == "ge50" else (B.tier[e, s] == 1)
    if v.get("f_pocket", "off") != "off":
        keep &= B.pocket[v["f_pocket"]][e]
    if v.get("f_bofail", "off") != "off":
        with np.errstate(invalid="ignore"):
            keep &= B.bofail[int(v["f_bofail"][1:])][e] < BOFAIL_MAX
    if v["f_regime"] != "off":
        rg = B.regime[e]
        keep &= (rg != "FLUSH") & (rg != "UNKNOWN") if v["f_regime"] == "not_flush" else (rg == "NORMAL")
    w = np.ones(e.size)
    if v["f_results"] != "trade":
        fl = B.results[e, s]
        if v["f_results"] == "skip":
            keep &= fl == 0
        else:
            w = np.where(fl == 0, 1.0, 0.5)
    return keep, w


def exit_cap(v):
    te = v["time_exit"]
    if te.isdigit():
        return int(te)
    return CAP["D" if v["trigger"] == "lower" else v["tf"]]


def generate(ctx, v, lo, hi, census=None, censor=True):
    """Signals of variant `v` with effective setup-chart bar e in [lo, hi]. Returns flat arrays (see module doc)."""
    tf = v["tf"]
    B = ctx.charts[tf]
    cnt = census if census is not None else {}
    r = _raw(ctx, v)
    cnt["raw"] = int(r["t"].size)
    keep = _confirm(B, v, r)
    sub = lambda a: None if a is None else a[keep]
    r = {k: sub(x) for k, x in r.items()}
    cnt["after_confirm"] = int(r["t"].size)
    s, t = r["s"], r["t"]
    e = t.copy()
    if v["confirm"] in LATER:
        e = later_confirm(B, v, t, s, r["top"], r["bot"])
        okl = e >= 0
        r = {k: sub2(x, okl) for k, x in r.items()}
        s, t, e = s[okl], t[okl], e[okl]
    m = (e >= lo) & (e <= hi) & (e < B.nvalid)
    r = {k: sub2(x, m) for k, x in r.items()}
    s, t, e = s[m], t[m], e[m]
    cnt["in_window"] = int(t.size)
    m = B.liquid[e, s] & np.isfinite(B.atr[e, s]) & (B.atr[e, s] > 0)
    r = {k: sub2(x, m) for k, x in r.items()}
    s, t, e = s[m], t[m], e[m]
    cnt["liquid"] = int(t.size)
    keep, w = _filters(ctx, v, B, e, s, r)
    r = {k: sub2(x, keep) for k, x in r.items()}
    s, t, e, w = s[keep], t[keep], e[keep], w[keep]
    cnt["after_filters"] = int(t.size)
    # trigger-chart mapping (+ lower-chart BOS confirmation)
    if v["trigger"] == "lower":
        D = ctx.charts["D"]
        e_tr = ctx.maps["w_day_end"][e]
        if v["confirm"] == "lower_bos":
            bos = ctx.structure("D", K_DEFAULT).bos_up
            rows = e_tr[:, None] + 1 + np.arange(LC_WIN)[None, :]
            okr = rows < D.nvalid
            hit = np.where(okr, bos[np.clip(rows, 0, D.T - 1), s[:, None]], False)
            anyh = hit.any(1)
            e_tr = np.where(anyh, rows[np.arange(rows.shape[0]), hit.argmax(1)], -1)
            m = anyh
            r = {k: sub2(x, m) for k, x in r.items()}
            s, t, e, w, e_tr = s[m], t[m], e[m], w[m], e_tr[m]
        TR = D
    else:
        e_tr, TR = e.copy(), B
    cnt["after_trigger"] = int(t.size)
    if censor:
        cap = exit_cap(v)
        m = (e_tr + 1 + FILL_WINDOW[TR.tf] + cap) <= (TR.nvalid - 1)
        r = {k: sub2(x, m) for k, x in r.items()}
        s, t, e, w, e_tr = s[m], t[m], e[m], w[m], e_tr[m]
    cnt["after_censor"] = int(t.size)
    if t.size:     # one signal per (stock, e): the level nearest the signal close
        dist = np.abs(B.C[t, s] - 0.5 * (r["top"] + r["bot"]))
        o = np.lexsort((dist, e, s))
        s, t, e, w, e_tr = s[o], t[o], e[o], w[o], e_tr[o]
        r = {k: sub2(x, o) for k, x in r.items()}
        first = np.ones(s.size, bool)
        first[1:] = ~((s[1:] == s[:-1]) & (e[1:] == e[:-1]))
        r = {k: sub2(x, first) for k, x in r.items()}
        s, t, e, w, e_tr = s[first], t[first], e[first], w[first], e_tr[first]
    cnt["final"] = int(t.size)
    kk = v["k"] if v["k"] is not None else K_DEFAULT
    st = ctx.structure(tf, kk)
    atr = B.atr[e, s].astype(np.float64)
    wick = B.L[e, s].astype(np.float64)
    pl0 = st.pl0_price[e, s]
    swing = np.where(np.isfinite(pl0), np.fmin(pl0, wick), np.nan)
    tgt = st.chain_prices(e, s)
    return dict(s=s, t=t, e=e, e_tr=e_tr, w=w, top=r["top"], bot=r["bot"], lim=r["lim"], atr=atr, wick=wick, swing=swing,
                sig_high=B.H[e, s].astype(np.float64),
                mid=(r["mid"] if r["mid"] is not None else np.full(t.size, np.nan)), tgt=tgt)


def sub2(x, m):
    return None if x is None else x[m]
