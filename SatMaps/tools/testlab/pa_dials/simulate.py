"""Trade simulation on a trigger chart (daily or weekly bars), engine rules of addendum v2.

Fill rules (all on the trigger chart's bars, tick = Rs 0.05):
  * next-open entry: market fill at the next bar's open (slippage cost); a locked bar (high == low) cannot be entered.
  * limit entry: fills only on a bar that trades ONE TICK THROUGH the limit (low <= limit - tick), at the LIMIT price, never better on a gap.
  * target = a sell limit: fills when high >= target + tick, at the target price. Not credited on the fill bar after a limit entry (intrabar
    order unknowable); credited on the fill bar after a next-open entry.
  * hard stop: bar low <= stop -> exit one tick worse than the stop; a bar opening at/below the stop -> one tick worse than the open.
  * close-based stop: the first bar whose CLOSE is at/below the stop -> exit at that close.
  * stop and target in the same bar -> stop. Entry limit and stop in the same (fill) bar -> the stop counts (conservative).
  * structure exit (opposite CHoCH), EMA trail: exit at the close of the trigger bar. Time exit / cap: close of the bar.
  * partial: 1/3 sold at the close of day N, the rest keeps a hard/close stop moved to breakeven from the next bar.
Costs per trade in R: snipe_ledger.tier_costs IS the whole cost (base 0.10% buy / 0.15% sell on every fill, nothing else added); the tier's increment
over that base (slippage) is charged only on market entry, hard stop, close stop, structure exit and trail exit - none on limit entries, targets, time
exits and the partial.
"""
from __future__ import annotations

import numpy as np

from . import consts as K
from .consts import (ANN, DISC_END, DISC_START, ERA_SPLIT, NEXT_SWING_MIN_R, PARTIAL_FRAC, PCT_STOP, PCT_TARGET, R_MAX_ATR, R_MIN_ATR, STAT_BUY,
                     STAT_SELL, TICK)
from .setups import FILL_WINDOW, K_DEFAULT, exit_cap

BIG = 10 ** 6


def tick_round(x):
    return np.round(np.asarray(x, dtype=np.float64) / TICK) * TICK


def slip_arrays():
    """Per-tier INCREMENT of snipe_ledger.tier_costs over its base (COST_BUY, COST_SELL): 0 for the large tier, +0.10% / +0.25% below."""
    import snipe_ledger as SL
    cb, cs = zip(*(SL.tier_costs(n) for n in ("ge50cr", "10to50cr", "lt10cr")))
    return np.array(cb) - K.STAT_BUY, np.array(cs) - K.STAT_SELL


def _first(M):
    return np.where(M.any(axis=1), M.argmax(axis=1), BIG)


def trigger_exit_flags(ctx, v, TR):
    """(T,N) bool of bearish CHoCH on the trigger chart (structure exit); only built when needed."""
    if v["exit_choch"] != "exit":
        return None
    k = v["k"] if (v["k"] is not None and TR.tf == v["tf"]) else K_DEFAULT
    return ctx.structure(TR.tf, k).choch_dn


def trigger_swing_low(ctx, v, TR):
    """(T,N) last CONFIRMED swing low as of the PREVIOUS bar on the trigger chart - the swing-low trailing exit (no prior-bar-low ratchet, no day-2 choke)."""
    if v.get("trail", "off") != "swing_low":
        return None
    from .structure import shift1
    k = v["k"] if (v["k"] is not None and TR.tf == v["tf"]) else K_DEFAULT
    return shift1(ctx.structure(TR.tf, k).pl0_price, np.nan)


def sim_chunk(TR, chx, sig, v, slip, fw=None, swl=None):
    """Simulate the signals of `sig` (all keys equal length). Returns (trades dict, voids dict)."""
    FW, HM = (FILL_WINDOW[TR.tf] if fw is None else fw), exit_cap(v)
    s, e = sig["s"], sig["e_tr"]
    E = s.size
    ar = np.arange(E)
    voids = {}
    atr = sig["atr"]
    W = FW + HM
    rows = e[:, None] + 1 + np.arange(W)[None, :]
    g = lambda X: X[rows, s[:, None]].astype(np.float64)
    Ow, Hw, Lw = g(TR.O), g(TR.H), g(TR.L)
    Lk = TR.locked[rows, s[:, None]]
    if v["entry"] == "next_open":
        f = np.zeros(E, dtype=np.int64)
        entry = Ow[:, 0]
        fo = np.ones(E, bool)
        filled = np.isfinite(entry) & ~Lk[:, 0]
        mkt_in = np.ones(E, bool)
    else:
        L0 = tick_round(sig["lim"])
        with np.errstate(invalid="ignore"):
            cond = (Lw[:, :FW] <= (L0 - TICK)[:, None] + 1e-9) & ~Lk[:, :FW]
        anyc = cond.any(axis=1)
        f = np.where(anyc, cond.argmax(axis=1), 0)
        entry = L0.copy()
        fo = np.zeros(E, bool)
        filled = anyc & np.isfinite(entry)
        mkt_in = np.zeros(E, bool)
    if "mkt_in" in sig:
        mkt_in = np.asarray(sig["mkt_in"], dtype=bool)
    voids["not_filled"] = int((~filled).sum())
    idx2 = f[:, None] + np.arange(HM + 1)[None, :]
    Op, Hp, Lp = (X[ar[:, None], idx2] for X in (Ow, Hw, Lw))
    fb = e + 1 + f
    brow = fb[:, None] + np.arange(HM + 1)[None, :]
    Cp = TR.C[brow, s[:, None]].astype(np.float64)
    # stop price
    ref, buf = v["stop_ref"], float(v["stop_buf"] or 0.0)
    if ref == "pct4.5":
        S = entry * (1.0 - PCT_STOP)
    elif ref == "atr1.0":
        S = entry - 1.0 * atr
    elif ref == "atrx":                      # twins: per-row stop distance in ATR
        S = entry - sig["stop_atr"] * atr
    elif ref == "wick_cap":                  # BO100 ADR twin (spec 6.9 item 2): confirmation-bar low - buf x ATR, at most WICK_CAP_ATR below entry
        S = np.maximum(sig["wick"] - buf * atr, entry - K.WICK_CAP_ATR * atr)
    else:
        S = {"level": sig["bot"], "wick": sig["wick"], "swing": sig["swing"], "fvg_mid": sig["mid"]}[ref] - buf * atr
    floor = float(v.get("stop_floor") or 0.0)
    if floor > 0 and ref not in ("pct4.5", "atr1.0", "atrx", "wick_cap"):      # EGE plan M3: structural stops never tighter than 1.25-1.8 ADR
        S = np.minimum(S, entry - floor * atr)
    R = entry - S
    with np.errstate(invalid="ignore"):
        ok_r = np.isfinite(R) & (R > 0)
        if ref not in ("pct4.5", "atr1.0", "atrx"):
            ok_r &= (R >= R_MIN_ATR * atr - 1e-12) & (R <= R_MAX_ATR * atr + 1e-12)
    min_pct = float(v.get("min_stop_pct") or 0.0) / 100.0          # dial: void trades whose stop is narrower than this share of the entry price
    if min_pct > 0:
        with np.errstate(invalid="ignore"):
            ok_r &= (R / entry) >= min_pct - 1e-12
    voids["risk_band"] = int((filled & ~ok_r).sum())
    # target
    tk = v["target"]
    if tk[0] == "R":
        Tgt = entry + float(tk[1:]) * R
        has_t = np.ones(E, bool)
    elif tk == "atrx":
        Tgt = entry + sig["tgt_atr"] * atr
        has_t = np.isfinite(Tgt)
    elif tk == "pct12":
        Tgt = entry * (1.0 + PCT_TARGET)
        has_t = np.ones(E, bool)
    else:    # next_swing: nearest confirmed swing high (setup chart, as of e) above entry + 0.5R
        cand = sig["tgt"]
        with np.errstate(invalid="ignore"):
            cand = np.where(cand > (entry + NEXT_SWING_MIN_R * R)[:, None], cand, np.inf)
        Tgt = cand.min(axis=1)
        has_t = np.isfinite(Tgt)
        Tgt = np.where(has_t, Tgt, np.nan)
        voids["no_target"] = int((filled & ok_r & ~has_t).sum())
    alive = filled & ok_r & has_t
    d = np.arange(HM + 1)[None, :]
    te = v["time_exit"]
    dF = int(te) if te.isdigit() else HM
    pdy = int(v["partial"]) if v.get("partial", "off") != "off" else None
    Lkp = TR.locked[brow, s[:, None]]                         # a stop on a locked (circuit) bar cannot fill: it rolls to the next unlocked bar
    Sm = np.repeat(S[:, None], HM + 1, axis=1)
    if pdy is not None:
        Sm = np.where(d > pdy, entry[:, None], Sm)           # breakeven after the partial
    with np.errstate(invalid="ignore"):
        if v["stop_mode"] == "hard":
            breached = (Lp <= Sm)
            ever_breached = np.maximum.accumulate(breached, axis=1)
            stop_hit = ever_breached & ~Lkp
            carried = ever_breached & ~breached
            gap = ((Op <= Sm) & (d >= 1)) | carried
        else:
            breached = (Cp <= Sm)
            ever_breached = np.maximum.accumulate(breached, axis=1)
            stop_hit = ever_breached & ~Lkp
            carried = ever_breached & ~breached
            gap = carried
        tg = ((d == 0) & fo[:, None] & (Hp >= Tgt[:, None] + TICK)) | ((d >= 1) & (Hp >= Tgt[:, None] + TICK))
        xmask = np.zeros_like(stop_hit)
        if chx is not None:
            xmask |= chx[brow, s[:, None]]
        if v.get("trail", "off") != "off":
            if v["trail"] == "swing_low":
                level = swl[brow, s[:, None]].astype(np.float64)
            else:
                level = getattr(TR, v["trail"])[brow, s[:, None]].astype(np.float64)
            trail_hit = Cp < level
            if pdy is not None:                                       # spec 6.9: "trail the REMAINDER" - live only after the partial
                trail_hit &= d > pdy
            xmask |= trail_hit
        xmask &= d >= 1
        np_hit = np.zeros_like(stop_hit)
        if te.startswith("np"):
            # time-only no-progress exit: no close above the signal / confirmation bar's high on days 1..N -> out at the close of day N
            N_ = int(te[2:])
            up = (Cp > sig["sig_high"][:, None]) & (d >= 1) & (d <= N_)
            np_hit = (d == N_) & ~up.any(axis=1, keepdims=True)
    lim = d <= dF
    dS, dT, dX, dN = _first(stop_hit & lim), _first(tg & lim), _first(xmask & lim), _first(np_hit & lim)
    xd = np.minimum(np.minimum(np.minimum(dS, dT), np.minimum(dX, dN)), dF)
    reason = np.where(dS == xd, 0, np.where(dT == xd, 1, np.where(dX == xd, 2, np.where(dN == xd, 3, 4))))
    xdc = np.minimum(xd, HM)
    Oxd, Cxd = Op[ar, xdc], Cp[ar, xdc]
    Sx = Sm[ar, xdc]
    if v["stop_mode"] == "hard":
        stop_px = np.where(gap[ar, xdc], Oxd - TICK, Sx - TICK)
    else:
        stop_px = np.where(gap[ar, xdc], Oxd, Cxd)
    xp = np.where(reason == 0, stop_px, np.where(reason == 1, Tgt, Cxd))
    upto_x = d <= xdc[:, None]
    nanbar = (~np.isfinite(Hp) | ~np.isfinite(Lp) | ~np.isfinite(Cp)) & upto_x
    nan_row = nanbar.any(axis=1) | ~np.isfinite(xp)
    voids["nan_bar"] = int((alive & nan_row).sum())
    alive &= ~nan_row
    # partial tranche
    took = np.zeros(E, bool)
    c_dp = np.full(E, np.nan)
    if pdy is not None and pdy <= HM:
        took = xd > pdy
        c_dp = Cp[:, pdy]
        took &= np.isfinite(c_dp)
    F = np.where(took, PARTIAL_FRAC, 0.0)
    xp_w = F * np.where(took, c_dp, 0.0) + (1.0 - F) * xp
    mkt_exit = (reason == 0) | (reason == 2)
    tier = TR.tier[e, s].astype(np.int64)
    slipB, slipS = slip
    with np.errstate(invalid="ignore", divide="ignore"):
        gross = (xp_w - entry) / R
        cost = (STAT_BUY * entry + slipB[tier] * entry * mkt_in + STAT_SELL * xp_w + slipS[tier] * (1.0 - F) * xp * mkt_exit) / R
    net = gross - cost
    keep = alive
    return dict(ix=np.flatnonzero(keep), s=s[keep], e_tr=e[keep], f_bar=fb[keep], x_bar=(fb + xd)[keep], net=net[keep], gross=gross[keep], reason=reason[keep], w=sig["w"][keep],
                tier=tier[keep], r_atr=(R / atr)[keep], hold=xd[keep], partial=took[keep], entry=entry[keep], exit=xp[keep], mkt_in=mkt_in[keep],
                tgt_atr=((Tgt - entry) / atr)[keep], stop=S[keep], atr=atr[keep]), voids


TRADE_KEYS = ("s", "e_tr", "f_bar", "x_bar", "net", "gross", "reason", "w", "tier", "r_atr", "hold", "partial", "entry", "exit", "mkt_in", "tgt_atr", "stop", "atr")


def simulate(TR, ctx, sig, v, chunk=20000):
    slip = slip_arrays()
    chx = trigger_exit_flags(ctx, v, TR)
    swl = trigger_swing_low(ctx, v, TR)
    parts, voids = [], {}
    for c0 in range(0, sig["s"].size, chunk):
        part = {k: a[c0:c0 + chunk] for k, a in sig.items()}
        tr, vd = sim_chunk(TR, chx, part, v, slip, swl=swl)
        tr.pop("ix")
        parts.append(tr)
        for k, x in vd.items():
            voids[k] = voids.get(k, 0) + x
    if not parts:
        return {k: np.zeros(0) for k in TRADE_KEYS}, voids
    return {k: np.concatenate([p[k] for p in parts]) for k in parts[0]}, voids


def one_position(tr):
    """One position at a time per stock: keep a trade only if it fills after the previous KEPT trade of the same stock has exited."""
    n = tr["s"].size
    if n < 2:
        return tr
    o = np.lexsort((tr["x_bar"], tr["f_bar"], tr["s"]))
    tr = {k: a[o] for k, a in tr.items()}
    s, f, x = tr["s"], tr["f_bar"], tr["x_bar"]
    if not ((s[1:] == s[:-1]) & (f[1:] <= x[:-1])).any():
        return tr
    keep = np.ones(n, bool)
    last_s, last_x = -1, -1
    for j in range(n):
        if s[j] == last_s and f[j] <= last_x:
            keep[j] = False
        else:
            last_s, last_x = s[j], x[j]
    return {k: a[keep] for k, a in tr.items()}


# ---------------------------------------------------------------------------------------------- daily P&L and statistics
def window_days(dates, lo=DISC_START, hi=DISC_END):
    a = next(i for i, d in enumerate(dates) if d >= lo)
    b = max(i for i, d in enumerate(dates) if d <= hi)
    return a, b


def daily_pnl(tr, TR, n_days, mask=None):
    """Sum of w x net R by the daily calendar index of the exit. Zero on days without an exit."""
    pnl = np.zeros(n_days)
    if tr["s"].size == 0:
        return pnl
    m = np.ones(tr["s"].size, bool) if mask is None else mask
    xday = TR.day_end[tr["x_bar"][m].astype(np.int64)]
    np.add.at(pnl, xday, (tr["w"] * tr["net"])[m])
    return pnl


def sharpe(x):
    x = np.asarray(x, dtype=float)
    if x.size < 2 or x.std(ddof=1) == 0:
        return None
    return float(x.mean() / x.std(ddof=1) * np.sqrt(ANN))


def stats_block(tr, TR, ab, dates, lo, hi, split):
    """Per-universe statistics from the daily P&L: n, mean R per trade, total R, Sharpe (mean/sd of daily P&L x sqrt(252)), per era."""
    out = {}
    n_days = len(dates)
    xday = TR.day_end[tr["x_bar"].astype(np.int64)] if tr["s"].size else np.zeros(0, dtype=np.int64)
    in_a = ab[tr["s"].astype(np.int64)] if tr["s"].size else np.zeros(0, bool)
    for name, um in (("A", in_a), ("B", ~in_a), ("AB", np.ones_like(in_a))):
        pnl = daily_pnl(tr, TR, n_days, um)
        res = {}
        for era, (a, b) in (("all", (lo, hi)), ("e1", (lo, split - 1)), ("e2", (split, hi))):
            sel = um & (xday >= a) & (xday <= b) if tr["s"].size else um
            res[era] = dict(n=int(sel.sum()), mean=(float(tr["net"][sel].mean()) if sel.any() else None), total=float(pnl[a:b + 1].sum()),
                            sharpe=sharpe(pnl[a:b + 1]))
        out[name] = res
        out[name]["pnl"] = pnl[lo:hi + 1]
    return out
