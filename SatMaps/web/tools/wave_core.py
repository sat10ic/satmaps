#!/usr/bin/env python3
"""Ride the wave, core (14 Nov 2026): entries, stops, exits and the add-on of the management grid registered in
design/RIDE_THE_WAVE_PREREG_2026-11-14.md, the Part 1 path measures, and the Rs 1.5 lakh account. Pure numpy on the stalk_core panel
(adjusted prices). Imports asym_core / combo_core unchanged (frozen); new behaviour lives here. Tests: web/tools/test_wave_core.py.

DECISION TIMES (nothing after them is read):
  E1  buy-stop at max high t-19..t x 1.001, working t+1..t+10            decided evening t; fill session d is the first that trades through
  E2  open of t+1                                                          evening t
  E3  first u in t+1..t+10: RET_u >= 5% and V_u / median V(u-49..u) >= 1.5; enter at the open of u+1          evening u
  E4  first u in t+1..t+10: |AC_u / MA10_u - 1| x 100 <= ADR_u and MA20_u > MA20_(u-5); open of u+1         evening u
  S1  lowest low of d-5..d-1, floor 0.5 / ceiling 2.5 normal days        known before the open of d (E1: bounds from the trigger)
  S2  entry x (1 - 2 ADR/100); S3 = S2 level, inactive on k 0..2           known at the fill
  X2 / X3 / X4 / the add-on signal on the close of session k and act at the open of k+1; X1 acts intraday on levels known at the open.
WALK: bars k = 0..39 from the fill session; window arrays carry LB = 10 bars before the fill (for the 5- and 10-session lows / highs).
  Order on each bar with a close: X1 ratchet; pending exit at the open; open <= stop (if active) exits at the open; pending add at the
  open (only if open >= entry + 1R); X1 half at the open; low <= stop exits at the stop (stop first if the bar also reaches a target);
  X1 half at +3R; close rules (X1 trail on, X2 / X3 / X4 signals, add signal); k 39 sells at the close. A bar without a close is skipped.
"""
import warnings
import numpy as np
import asym_core as A
import combo_core as K

HORIZON, LB = 40, 10
COST = A.COST                       # 0.40% round trip per lot
VALID, TRIG_X = K.VALID, K.TRIG_X   # 10 sessions, 1.001
CONF_UP, CONF_VOL, CONF_WIN = 0.05, 1.5, 10
PB_BAND, PB_WIN, MA_FAST, MA_SLOW, MA_LAG = 1.0, 10, 10, 20, 5
S2_ADR, S3_FREE = 2.0, 3
X2_LOW, X3_ADR, X4_K, X4_MIN = 10, 3.0, 6, 0.03
ADD_R, ADD_HIGH, ADD_MIN_OPEN_R = 1.5, 10, 1.0
ENTRIES, STOPS, EXITS, ADDS = ("E1", "E2", "E3", "E4"), ("S1", "S2", "S3"), ("X1", "X2", "X3", "X4"), ("A0", "A1")
WORDS = {"E1": "buy-stop at the 20-session high + 0.1% (10 sessions)", "E2": "next open",
         "E3": "after a 5%+ up close on 1.5x median volume within 10 sessions, next open",
         "E4": "first close within 1 normal day of the 10-session average while the 20-session average rises (10 sessions), next open",
         "S1": "lowest low of the 5 sessions before the fill (0.5-2.5 normal days)", "S2": "2 normal days under the entry",
         "S3": "no stop for 3 sessions, then 2 normal days under the entry",
         "X1": "HALF3_TRAIL: half at +3R, rest trailed under the 5-session low once a close is +2R",
         "X2": "close under the 10-session low, out next open", "X3": "close 3 normal days under the highest close, out next open",
         "X4": "X3 plus out next open if not up 3% after 7 sessions", "A0": "no add", "A1": "one add at +1.5R on a new 10-session high, stop to the first entry"}


def _q(): return np.errstate(all="ignore")


def recipes():
    return [(e, s, x, a) for e in ENTRIES for s in STOPS for x in EXITS for a in ADDS]


def cell_id(e, s, x, a): return f"{e}{s}{x}{a}"


# ---------------------------------------------------------------- panel helpers (session u uses data at or before u)
def adr_all(P):
    """T x N normal day in %: mean of rng over u-19..u (score_day's formula, every session)"""
    T, N = P.rng.shape; out = np.full((T, N), np.nan)
    with _q(), warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        for u in range(19, T): out[u] = np.nanmean(P.rng[u - 19:u + 1], axis=0)
    return out


def volx_all(P):
    """T x N volume / median volume of u-49..u (explosion_core's vol_x)"""
    T, N = P.V.shape; out = np.full((T, N), np.nan)
    with _q(), warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        for u in range(49, T): out[u] = P.V[u] / np.nanmedian(P.V[u - 49:u + 1], axis=0)
    return out


def fillable_open(P, d, js):
    """entry at the open of d is possible: open and close print, not locked (high == low)"""
    js = np.asarray(js, int); T = P.T
    if d > T - 1: return np.zeros(js.size, bool)
    o, h, l, c = P.AO[d, js], P.AH[d, js], P.AL[d, js], P.AC[d, js]
    with _q(): return np.isfinite(o) & np.isfinite(c) & np.isfinite(h) & (h > l)


# ---------------------------------------------------------------- entries: return (d, entry, adr_dec, ok) over js
def buystop_fill(AO, AH, AL, AC, t, js, trig, valid=VALID):
    """first session d in t+1..t+valid whose high reaches trig, not locked or missing; entry = max(trig, open). Always working."""
    js = np.asarray(js, int); n = js.size; T = AC.shape[0]; trig = np.asarray(trig, float)
    filled = np.zeros(n, bool); d_ = np.full(n, -1); entry = np.full(n, np.nan)
    with _q():
        for d in range(t + 1, min(T, t + valid + 1)):
            o, h, l, c = AO[d, js], AH[d, js], AL[d, js], AC[d, js]
            f = ~filled & np.isfinite(trig) & np.isfinite(o) & np.isfinite(h) & np.isfinite(c) & (h >= trig) & (h > l)
            entry = np.where(f, np.maximum(trig, o), entry); d_ = np.where(f, d, d_); filled |= f
    return filled, d_, entry


def entry_e1(P, t, js, adr_t, stop_kind):
    """E1. With S1: combo_core.standing_order(look=5) exactly (stop included). Else the always-working fill. Returns dict."""
    js = np.asarray(js, int); trig = K.trig_bs20(P.AH, t, js)
    if stop_kind == "S1":
        so = K.standing_order(P.AO, P.AH, P.AL, P.AC, t, js, trig, adr_t, look=5)
        return {"ok": so["filled"], "d": so["d"], "entry": so["entry"], "stop": so["stop"], "adr": np.asarray(adr_t, float), "dec": np.full(js.size, t), "trig": trig}
    ok, d, en = buystop_fill(P.AO, P.AH, P.AL, P.AC, t, js, trig)
    ok &= np.isfinite(adr_t)
    return {"ok": ok, "d": d, "entry": en, "stop": None, "adr": np.asarray(adr_t, float), "dec": np.full(js.size, t), "trig": trig}


def entry_e2(P, t, js, adr_t):
    js = np.asarray(js, int); d = t + 1
    ok = fillable_open(P, d, js) & np.isfinite(adr_t)
    en = P.AO[d, js] if d <= P.T - 1 else np.full(js.size, np.nan)
    return {"ok": ok, "d": np.full(js.size, d), "entry": en, "stop": None, "adr": np.asarray(adr_t, float), "dec": np.full(js.size, t)}


def _first_u(cond_fn, t, n, T, win, last_entry):
    """first u in t+1..t+win where cond_fn(u) holds (bool over n); entry session u+1 must be <= last_entry"""
    u_ = np.full(n, -1)
    for u in range(t + 1, t + win + 1):
        if u > T - 1: break
        c = cond_fn(u) & (u_ < 0)
        u_ = np.where(c, u, u_)
    u_ = np.where((u_ >= 0) & (u_ + 1 <= last_entry), u_, -1)
    return u_


def _from_u(P, js, u_, ADR):
    n = js.size; has = u_ >= 0; d = np.where(has, u_ + 1, -1); dc = np.clip(d, 0, P.T - 1); uc = np.clip(u_, 0, P.T - 1)
    o, h, l, c = P.AO[dc, js], P.AH[dc, js], P.AL[dc, js], P.AC[dc, js]; a = ADR[uc, js]
    with _q(): ok = has & (d <= P.T - 1) & np.isfinite(o) & np.isfinite(c) & np.isfinite(h) & (h > l) & np.isfinite(a)
    return {"ok": ok, "d": d, "entry": np.where(ok, o, np.nan), "stop": None, "adr": np.where(has, a, np.nan), "dec": u_}


def entry_e3(P, t, js, ADR, VX, last_entry=None, win=CONF_WIN):
    js = np.asarray(js, int); T = P.T; last_entry = T - HORIZON if last_entry is None else last_entry
    def cond(u):
        with _q(): return np.isfinite(P.RET[u, js]) & (P.RET[u, js] >= CONF_UP) & np.isfinite(VX[u, js]) & (VX[u, js] >= CONF_VOL)
    return _from_u(P, js, _first_u(cond, t, js.size, T, win, last_entry), ADR)


def entry_e4(P, t, js, ADR, M10, M20, last_entry=None, win=PB_WIN):
    js = np.asarray(js, int); T = P.T; last_entry = T - HORIZON if last_entry is None else last_entry
    def cond(u):
        with _q():
            near = np.abs(P.AC[u, js] / M10[u, js] - 1) * 100 <= PB_BAND * ADR[u, js]
            rising = M20[u, js] > M20[u - MA_LAG, js]
            return np.isfinite(P.AC[u, js]) & np.isfinite(M10[u, js]) & np.isfinite(ADR[u, js]) & near & rising
    return _from_u(P, js, _first_u(cond, t, js.size, T, win, last_entry), ADR)


# ---------------------------------------------------------------- stops
def stop_levels(P, kind, js, d, entry, adr):
    """(stop, ok) for fills on sessions d (array). S1 bounds measured from the entry (E2-E4). S2 / S3: 2 normal days."""
    js = np.asarray(js, int); d = np.asarray(d, int); entry = np.asarray(entry, float); adr = np.asarray(adr, float)
    if kind in ("S2", "S3"):
        with _q():
            st = entry * (1 - S2_ADR * adr / 100)
            return st, np.isfinite(st) & (st < entry)
    with _q(), warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        rows = d[:, None] + np.arange(-5, 0)[None, :]; inside = rows >= 0
        raw = np.nanmin(np.where(inside, P.AL[np.clip(rows, 0, P.T - 1), js[:, None]], np.nan), axis=1)
        st, _, too_wide, _ = A.apply_bounds(entry, raw, adr)
        return st, np.isfinite(st) & np.isfinite(adr) & ~too_wide & (st < entry)


# ---------------------------------------------------------------- windows
def windows(P, js, d, lb=LB, h=HORIZON):
    """(n, lb+h) arrays of AO, AH, AL, AC for sessions d-lb .. d+h-1 (NaN outside the store)"""
    js = np.asarray(js, int); d = np.asarray(d, int); off = np.arange(-lb, h)
    rows = d[:, None] + off[None, :]; inside = (rows >= 0) & (rows <= P.T - 1); rc = np.clip(rows, 0, P.T - 1); cc = np.broadcast_to(js[:, None], rows.shape)
    W = {}
    for k, M in (("O", P.AO), ("H", P.AH), ("L", P.AL), ("C", P.AC)):
        W[k] = np.where(inside, M[rc, cc], np.nan)
    W["d"] = d; W["j"] = js
    return W


# ---------------------------------------------------------------- the walk (vectorised over trades)
def walk(W, entry, stop0, adr, exit_kind, add=False, free=0, opt=False, lb=LB, h=HORIZON):
    """Returns per-trade arrays: gross_R, net_R, gross_pct, net_pct, cost_R, units_added, add_k, add_px, half_k, half_px, exit_k, exit_px,
    reason (0 stop/gap, 1 exit rule at next open, 2 horizon or last close), open_gap_loss (exit at an open under the stop), r.
    free = bars at the start with no price stop (S3: 3). opt = optimistic fill-day bound (buy-stops)."""
    O, H, L, C = W["O"], W["H"], W["L"], W["C"]
    entry = np.asarray(entry, float); stop0 = np.asarray(stop0, float); adr = np.asarray(adr, float); n = entry.size; r = entry - stop0
    if opt:
        O = O.copy(); L = L.copy(); b0 = lb
        with _q():
            m = (L[:, b0] <= stop0) & (C[:, b0] >= entry)
        L[m, b0] = np.nextafter(stop0[m], np.inf)
        mo = m & (O[:, b0] <= stop0); O[mo, b0] = entry[mo]
    x1, x2, x3 = exit_kind == "X1", exit_kind == "X2", exit_kind in ("X3", "X4"); x4 = exit_kind == "X4"
    cur = stop0.copy(); alive = np.ones(n, bool); units = np.ones(n); pnl = -entry.copy(); half = np.zeros(n, bool); trail = np.zeros(n, bool)
    hc = np.full(n, -np.inf); lastc = entry.copy(); last_k = np.zeros(n, int); pend_x = np.zeros(n, bool); pend_a = np.zeros(n, bool); added = np.zeros(n, bool)
    add_u = np.zeros(n); add_px = np.full(n, np.nan); add_k = np.full(n, -1); half_k = np.full(n, -1); half_px = np.full(n, np.nan)
    exit_k = np.full(n, -1); exit_px = np.full(n, np.nan); reason = np.full(n, -1); gapl = np.zeros(n, bool); tgt = entry + 3 * r
    with _q(), warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        for k in range(h):
            b = lb + k; o, hi, lo, c = O[:, b], H[:, b], L[:, b], C[:, b]
            ok = alive & np.isfinite(c); of = ok & np.isfinite(o); active = k >= free
            if x1:
                lo5 = np.nanmin(L[:, b - 5:b], axis=1)
                cur = np.where(trail & ok & np.isfinite(lo5), np.maximum(cur, lo5), cur)
            px = np.full(n, np.nan); why = np.full(n, -1)
            pe = ok & pend_x
            px = np.where(pe, np.where(np.isfinite(o), o, c), px); why = np.where(pe, 1, why)
            g = of & ~pe & active & (o <= cur); px = np.where(g, o, px); why = np.where(g, 0, why); gapl |= g & (o < cur)
            if add:
                pa = of & pend_a & ~np.isfinite(px)
                do = pa & (o >= entry + ADD_MIN_OPEN_R * r)
                au = np.where(do, r / np.where(do, o - entry, 1.0), 0.0)
                add_u = np.where(do, au, add_u); add_px = np.where(do, o, add_px); add_k = np.where(do, k, add_k)
                units = units + au; pnl = pnl - au * np.where(do, o, 0.0); cur = np.where(do, np.maximum(cur, entry), cur)
                added |= pa; pend_a &= ~pa
            if x1:
                hs = of & ~np.isfinite(px) & ~half & (o >= tgt)
                pnl = pnl + np.where(hs, 0.5 * units * o, 0.0); units = np.where(hs, 0.5 * units, units); half |= hs
                half_k = np.where(hs, k, half_k); half_px = np.where(hs, o, half_px)
            rem = ok & ~np.isfinite(px)
            sl = rem & active & (lo <= cur); px = np.where(sl, cur, px); why = np.where(sl, 0, why); rem &= ~sl
            if x1:
                hs = rem & ~half & (hi >= tgt)
                pnl = pnl + np.where(hs, 0.5 * units * tgt, 0.0); units = np.where(hs, 0.5 * units, units); half |= hs
                half_k = np.where(hs, k, half_k); half_px = np.where(hs, tgt, half_px)
                trail |= rem & (c >= entry + 2 * r)
            hc = np.where(rem, np.fmax(hc, c), hc)
            sig = np.zeros(n, bool)
            if x2:
                lo10 = np.nanmin(L[:, b - X2_LOW:b], axis=1); sig |= rem & np.isfinite(lo10) & (c < lo10)
            if x3:
                sig |= rem & (c < hc * (1 - X3_ADR * adr / 100))
            if x4 and k == X4_K:
                sig |= rem & (c < entry * (1 + X4_MIN))
            if add:
                hh10 = np.nanmax(H[:, b - ADD_HIGH:b], axis=1)
                cand = rem & ~added & ~pend_a & ~sig & ~pend_x & (c >= entry + ADD_R * r) & np.isfinite(hh10) & (hi > hh10)
                pend_a |= cand
            pend_x |= sig
            lastc = np.where(rem, c, lastc); last_k = np.where(rem, k, last_k)
            if k == h - 1:
                px = np.where(rem, c, px); why = np.where(rem, 2, why)
            done = ok & np.isfinite(px)
            pnl = pnl + np.where(done, units * px, 0.0); exit_k = np.where(done, k, exit_k); exit_px = np.where(done, px, exit_px)
            reason = np.where(done, why, reason); alive &= ~done
    # bars without a close at the end (or past the store): out at the last close
    pnl = pnl + np.where(alive, units * lastc, 0.0); exit_k = np.where(alive, last_k, exit_k); exit_px = np.where(alive, lastc, exit_px); reason = np.where(alive, 2, reason)
    basis = entry + add_u * np.nan_to_num(add_px)
    cost = COST * basis
    with _q():
        out = {"r": r, "gross_R": pnl / r, "cost_R": cost / r, "net_R": (pnl - cost) / r, "gross_pct": pnl / entry * 100, "net_pct": (pnl - cost) / entry * 100,
               "units_added": add_u, "add_k": add_k, "add_px": add_px, "half_k": half_k, "half_px": half_px, "exit_k": exit_k, "exit_px": exit_px,
               "reason": reason, "gap_exit_under_stop": gapl, "truncated": alive}
    return out


# ---------------------------------------------------------------- Part 1 path measures (entries at the open of k 0)
def path_measures(W, entry, adr, lb=LB, h=HORIZON):
    """per-trade measures over bars k 0..h-1 (window from windows()). Bars without a close are skipped (NaN)."""
    O, H, L, C = (W[x][:, lb:lb + h].astype(float) for x in ("O", "H", "L", "C"))
    entry = np.asarray(entry, float); adr = np.asarray(adr, float); n = entry.size; ks = np.arange(h)
    ok = np.isfinite(C); H = np.where(ok, H, np.nan); L = np.where(ok, L, np.nan); O = np.where(ok, O, np.nan)
    e = entry[:, None]
    with _q(), warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        def first(mask):
            any_ = mask.any(axis=1); return np.where(any_, np.argmax(mask, axis=1), -1)
        k20 = first(C >= 1.2 * e); kf = first(C <= 0.85 * e); k10c = first(C >= 1.1 * e)
        def before(mask, kk):
            """mask on a bar strictly before kk; same = on kk itself"""
            pre = mask & (ks[None, :] < kk[:, None]); same = mask[np.arange(n), np.maximum(kk, 0)] & (kk >= 0)
            return pre.any(axis=1) & (kk >= 0), same & ~(pre.any(axis=1))
        out = {"k20": k20, "kf": kf, "k10": k10c, "winner20": k20 >= 0, "faller15": kf >= 0}
        for p in (8, 10, 15):
            out[f"down{p}_before20"], out[f"down{p}_same20"] = before(L <= (1 - p / 100) * e, k20)
            out[f"down{p}_any"] = (L <= (1 - p / 100) * e).any(axis=1)
        for p in (10, 20):
            out[f"up{p}_beforef"], out[f"up{p}_samef"] = before(H >= (1 + p / 100) * e, kf)
            out[f"up{p}_any"] = (H >= (1 + p / 100) * e).any(axis=1)
        mfe = np.nanmax(H, axis=1) / entry - 1; mae = np.nanmin(L, axis=1) / entry - 1
        lastc = np.array([C[i][ok[i]][-1] if ok[i].any() else np.nan for i in range(n)])
        out.update({"mfe_pct": 100 * mfe, "mae_pct": 100 * mae, "mfe_adr": 100 * mfe / adr, "mae_adr": 100 * mae / adr,
                    "final_pct": 100 * (lastc / entry - 1), "up_at_end": lastc > entry})
        Hf = np.where(np.isfinite(H), H, -np.inf); peak = np.argmax(Hf, axis=1)
        runc = np.fmax.accumulate(np.where(ok, C, -np.inf), axis=1); ddc = np.where(ok, C / runc - 1, np.nan)
        runh_prev = np.concatenate([e, np.fmax.accumulate(Hf, axis=1)[:, :-1]], axis=1); runh_prev = np.maximum(runh_prev, e)
        ddl = np.where(ok, L / runh_prev - 1, np.nan)
        upto = ks[None, :] <= peak[:, None]
        out["pullback_close_pct"] = 100 * np.nanmin(np.where(upto, ddc, np.nan), axis=1)
        out["pullback_low_pct"] = 100 * np.nanmin(np.where(upto, ddl, np.nan), axis=1)
        out["pullback_close_adr"] = out["pullback_close_pct"] / adr; out["pullback_low_adr"] = out["pullback_low_pct"] / adr
        out["peak_k"] = peak
        out["k10"] = k10c
        out["c4_under3"] = ~(C[:, 4] >= 1.03 * entry); out["c9_under3"] = ~(C[:, 9] >= 1.03 * entry)     # a missing close counts as under
        # gap-downs of 5%+ on bars 1..kf: open / previous printed close within the trade
        prevc = np.full((n, h), np.nan); lc = entry.copy()
        for k in range(h):
            prevc[:, k] = lc; lc = np.where(ok[:, k], C[:, k], lc)
        gd = (O / prevc <= 0.95) & (ks[None, :] >= 1)
        out["gapdown5_to_fall"] = (gd & (ks[None, :] <= kf[:, None])).any(axis=1) & (kf >= 0)
        out["fall_crossed_on_gap"] = (kf >= 0) & (O[np.arange(n), np.maximum(kf, 0)] <= 0.85 * entry)
    return out


# ---------------------------------------------------------------- the account
class Account:
    """Rs eq0, at most max_open positions, position value <= cap x equity (previous close), risk x equity per trade, whole shares at
    the raw entry price, no leverage, cost_side on traded value. trades: list of dicts (j, d, entry, r, f, rank, events), events =
    [(session, kind, value, adjusted price)] with kind 'add' (value = add units per initial unit), 'half' or 'exit'."""
    def __init__(self, AC, eq0=150000.0, risk=0.01, max_open=6, cap=0.25, cost_side=0.002):
        self.AC, self.eq0, self.risk, self.max_open, self.cap, self.cs = AC, eq0, risk, max_open, cap, cost_side

    def run(self, by_day, u_first, u_last, pick=None):
        """by_day: {fill session: [trade, ...] in rank order}; pick(u, list) -> iterable in walking order (random runs)."""
        AC, cs = self.AC, self.cs; cash = self.eq0; pos = []; closed = []; curve = []; last_px = {}
        for u in range(u_first, u_last + 1):
            eq_prev = curve[-1] if curve else self.eq0
            cands = by_day.get(u, [])
            if cands and len(pos) < self.max_open:
                held = {p["j"] for p in pos}
                for tr in (pick(u, cands) if pick else cands):
                    if len(pos) >= self.max_open: break
                    if tr["j"] in held: continue
                    e_raw, r_raw = tr["entry"] * tr["f"], tr["r"] * tr["f"]
                    want = int(np.floor(self.risk * eq_prev / r_raw)) if r_raw > 0 else 0
                    c25 = int(np.floor(self.cap * eq_prev / e_raw)); cc = int(np.floor(cash / (e_raw * (1 + cs))))
                    nsh = min(want, c25, cc)
                    if nsh <= 0: continue
                    spent = nsh * e_raw * (1 + cs); cash -= spent
                    p = {"j": tr["j"], "tr": tr, "sh0": nsh, "held": nsh, "spent": spent, "got": 0.0, "lastc": tr["entry"], "ev": sorted(tr["events"], key=lambda x: (x[0], {"add": 0, "half": 1, "exit": 2}[x[1]]))}
                    pos.append(p); held.add(tr["j"])
            keep = []
            for p in pos:
                tr = p["tr"]; f = tr["f"]; done = False
                for (s, kind, val, px) in [x for x in p["ev"] if x[0] == u]:
                    if kind == "add":
                        want = int(np.floor(p["sh0"] * val)); room = int(np.floor(max(0.0, self.cap * eq_prev - p["held"] * px * f) / (px * f)))
                        k_ = min(want, room, int(np.floor(cash / (px * f * (1 + cs)))))
                        if k_ > 0:
                            c_ = k_ * px * f * (1 + cs); cash -= c_; p["spent"] += c_; p["held"] += k_
                    elif kind == "half":
                        k_ = p["held"] // 2
                        if k_ > 0:
                            g = k_ * px * f * (1 - cs); cash += g; p["got"] += g; p["held"] -= k_
                    else:
                        g = p["held"] * px * f * (1 - cs); cash += g; p["got"] += g; p["held"] = 0; done = True
                c = AC[u, tr["j"]]
                if np.isfinite(c): p["lastc"] = c
                if done:
                    pnl = p["got"] - p["spent"]
                    closed.append({"j": tr["j"], "d": tr["d"], "exit": u, "pnl": pnl, "r_net": pnl / (p["sh0"] * tr["r"] * f), "open": False})
                else: keep.append(p)
            pos = keep
            curve.append(cash + sum(q["held"] * q["lastc"] * q["tr"]["f"] for q in pos))
        for p in pos:
            tr = p["tr"]; pnl = p["got"] + p["held"] * p["lastc"] * tr["f"] - p["spent"]
            closed.append({"j": tr["j"], "d": tr["d"], "exit": None, "pnl": pnl, "r_net": pnl / (p["sh0"] * tr["r"] * tr["f"]), "open": True})
        return {"trades": closed, "curve": curve}

    def summary(self, res):
        cv = np.array(res["curve"], float); tr = res["trades"]; pnl = np.array([x["pnl"] for x in tr]); rr = np.array([x["r_net"] for x in tr])
        if cv.size == 0: return {"return_pct": 0.0, "max_drawdown_pct": 0.0, "trades": 0}
        pk = np.maximum.accumulate(np.concatenate([[self.eq0], cv])); dd = float(((np.concatenate([[self.eq0], cv]) - pk) / pk).min())
        run = best = 0
        for x in sorted([x for x in tr if not x["open"]], key=lambda x: x["exit"]):
            run = run + 1 if x["pnl"] < 0 else 0; best = max(best, run)
        return {"end_equity": round(float(cv[-1]), 0), "return_pct": round(100 * (cv[-1] / self.eq0 - 1), 2), "max_drawdown_pct": round(100 * dd, 2), "trades": len(tr),
                "win_rate_pct": round(100 * float((pnl > 0).mean()), 1) if tr else None, "net_R_per_trade": round(float(rr.mean()), 4) if tr else None,
                "longest_losing_run": best, "open_at_end": int(sum(x["open"] for x in tr))}


def trade_events(d, wk, i):
    """account events of trade i of walk output wk with fill session d (sessions = d + bar)"""
    ev = []
    if wk["add_k"][i] >= 0: ev.append((int(d + wk["add_k"][i]), "add", float(wk["units_added"][i]), float(wk["add_px"][i])))
    if wk["half_k"][i] >= 0: ev.append((int(d + wk["half_k"][i]), "half", 0.5, float(wk["half_px"][i])))
    ev.append((int(d + wk["exit_k"][i]), "exit", 1.0, float(wk["exit_px"][i])))
    return ev
