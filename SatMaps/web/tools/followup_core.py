#!/usr/bin/env python3
"""Follow-up tests helpers (14 Nov 2026). New behaviour for the pre-registered follow-up tests
(design/FOLLOWUP_TESTS_PREREG_2026-11-14.md) and the who-is-buying paper lanes (web/tools/paper_ledger_who.py), built ON the frozen
cores without editing them: asym_core (md5 a2d047777fffb92da615d2a8d8595ea2), combo_core, explosion_core. Pure functions (numpy only).
Unit tests: web/tools/test_followup_core.py.

apply_bounds_floor  asym_core.apply_bounds with a different floor: risk under max(floor_adr normal days, floor_pct % of entry) is
                    widened to it; the ceiling (raw risk over ceil_adr normal days = too wide) is judged on the RAW stop, as in
                    asym_core. Defaults reproduce asym_core.apply_bounds exactly.
trig_high           highest high of the n sessions t-n+1..t x 1.001 (n = 20 is combo_core.trig_bs20)
standing_order_x    combo_core.standing_order with either a rolling stop (lowest low of the `look` sessions before each day, as
                    combo_core) or a stop fixed on evening t (`fixed_stop`). Same working-day, fill and expiry rules.
capture_ext         explosion_core.capture for HALF3_TRAIL only, plus the pessimistic bound's stopped flag and exit session
risen_since_trade   move from the insider's trade session to the filing evening (adjusted closes)
pick_trigger        the triggering insider filing for an event evening
fill_day_order      with intraday bars of the fill day: did a low under the stop come after the fill (pessimistic right) or not?
"""
import warnings
import numpy as np
import asym_core as A
import combo_core as K
import explosion_core as X


def apply_bounds_floor(entry, stop, adr, floor_adr=A.FLOOR_ADR, floor_pct=0.0, ceil_adr=A.CEIL_ADR):
    """returns (stop, widened, too_wide, open_under_stop) like asym_core.apply_bounds"""
    entry = np.asarray(entry, float); stop = np.asarray(stop, float); adr = np.asarray(adr, float)
    with np.errstate(invalid="ignore"):
        risk = (entry - stop) / entry * 100
        under = stop >= entry
        fl = np.maximum(floor_adr * adr, floor_pct)
        widened = np.isfinite(risk) & (risk < fl)
        st = np.where(widened, entry * (1 - fl / 100), stop)
        too_wide = np.isfinite(risk) & (risk > ceil_adr * adr)
    return st, widened, too_wide, under


def trig_high(AH, t, js, n):
    with np.errstate(all="ignore"), warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        return np.nanmax(AH[t - n + 1:t + 1, np.asarray(js, int)], axis=0) * K.TRIG_X


def contraction_low(AL, t, js, n=K.VCP_BLOCK):
    """lowest low of t-n+1..t (combo_core's last contraction block B3 for n = 10)"""
    with np.errstate(all="ignore"), warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        return np.nanmin(AL[t - n + 1:t + 1, np.asarray(js, int)], axis=0)


def standing_order_x(AO, AH, AL, AC, t, js, trig, adr_t, look=None, fixed_stop=None, valid=K.VALID):
    """exactly one of look / fixed_stop. Returns the dict of combo_core.standing_order."""
    if (look is None) == (fixed_stop is None): raise ValueError("give look or fixed_stop")
    js = np.asarray(js, int); n = js.size; T = AC.shape[0]
    trig = np.asarray(trig, float); adr_t = np.asarray(adr_t, float)
    filled = np.zeros(n, bool); d_ = np.full(n, -1); entry = np.full(n, np.nan); stop = np.full(n, np.nan); work = np.zeros(n, int)
    with np.errstate(all="ignore"), warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        for d in range(t + 1, min(T, t + valid + 1)):
            st_raw = np.nanmin(AL[d - look:d, js], axis=0) if look is not None else np.asarray(fixed_stop, float)
            st, _, too_wide, _ = A.apply_bounds(trig, st_raw, adr_t)
            working = ~filled & np.isfinite(trig) & np.isfinite(st) & np.isfinite(adr_t) & ~too_wide & (st < trig)
            work += working
            o, h, l, c = AO[d, js], AH[d, js], AL[d, js], AC[d, js]
            f = working & np.isfinite(o) & np.isfinite(h) & np.isfinite(c) & (h >= trig) & (h > l)
            entry = np.where(f, np.maximum(trig, o), entry); stop = np.where(f, st, stop); d_ = np.where(f, d, d_); filled |= f
    complete = (t + valid) <= T - 1
    return {"filled": filled, "d": d_, "entry": entry, "stop": stop, "working_days": work, "expired": ~filled & complete, "window_complete": complete}


def capture_ext(P, Po, d, js, entry, stop, horizon=A.HORIZON):
    """explosion_core.capture restricted to HALF3_TRAIL, plus 'stopped' and 't_exit' of the pessimistic bound. Each stock once per call."""
    js = np.asarray(js, int); entry = np.asarray(entry, float); stop = np.asarray(stop, float)
    if js.size == 0: return None
    r = entry - stop; cost = A.cost_r(entry, r); out = {}; ks = list(A.KS)
    res = A.simulate(P, js, d, entry, stop, fill="open", horizon=horizon, exits=("HALF3_TRAIL",))
    out["pess"] = {"hit3": res["hit"][ks.index(3)], "hit5": res["hit"][ks.index(5)], "gross": res["gross"]["HALF3_TRAIL"],
                   "net": res["gross"]["HALF3_TRAIL"] - cost, "stopped": res["stopped"], "t_exit": res["t_exit"]}
    with X.optimistic(Po, d, js, entry, stop) as saved:
        ro = A.simulate(Po, js, d, entry, stop, fill="open", horizon=horizon, exits=("HALF3_TRAIL",))
        saved = saved.copy()
    out["opt"] = {"hit3": ro["hit"][ks.index(3)], "hit5": ro["hit"][ks.index(5)], "gross": ro["gross"]["HALF3_TRAIL"],
                  "net": ro["gross"]["HALF3_TRAIL"] - cost, "saved": saved}
    out["truncated"] = bool(res["truncated"])
    return out


def risen_since_trade(AC, dates, j, filed_session, trade_to):
    """adjusted close of the filing session / adjusted close of the trade session - 1. Trade session = first session on or after
    trade_to (YYYY-MM-DD), capped at the filing session. None when trade_to is missing or a close is missing."""
    if not trade_to or filed_session is None: return None
    kt = K.date_to_session(dates, str(trade_to)[:10])
    if kt is None or kt > filed_session: kt = filed_session
    a, b = AC[filed_session, j], AC[kt, j]
    if not (np.isfinite(a) and np.isfinite(b)) or b <= 0: return None
    return float(a / b - 1)


def cohort(risen, cut=0.05):
    return "unknown" if risen is None else ("under5" if risen < cut else "5plus")


def insider_index(rows, dates, sym_idx):
    """{j: [(filing session k, trade_to, file order)]} for insider market purchases (combo_core.insider_buy), as pi_flags maps them"""
    out = {}
    for i, r in enumerate(rows):
        if not K.insider_buy(r) or not r.get("filed_date"): continue
        j = sym_idx.get(r.get("symbol")); k = K.date_to_session(dates, r["filed_date"]) if j is not None else None
        if k is None: continue
        out.setdefault(j, []).append((k, r.get("trade_to") or "", i))
    return out


def pick_trigger(entries, t, win=K.PD_WIN):
    """the triggering filing for evening t: latest filing session in t-win+1..t, then latest trade date, then file order. None if none."""
    c = [e for e in entries if t - win + 1 <= e[0] <= t]
    if not c: return None
    return max(c, key=lambda e: (e[0], e[1], -e[2]))


def fill_day_order(bars, trigger, stop):
    """bars: list of (time, open, high, low, close) for the fill day, in time order. Returns
    'no_fill'               no bar reaches the trigger;
    'same_bar'              the bar that first reaches the trigger also trades at or under the stop: order unknown, keep the pessimistic bound;
    'stopped_after_fill'    a later bar trades at or under the stop: the pessimistic bound (stopped on the fill day) is right;
    'survived_fill_day'     no later bar reaches the stop: the low (if under the stop) came before the fill, the optimistic bound is right."""
    hit_t = next((i for i, b in enumerate(bars) if b[2] >= trigger), None)
    if hit_t is None: return "no_fill"
    if bars[hit_t][3] <= stop: return "same_bar"
    if any(b[3] <= stop for b in bars[hit_t + 1:]): return "stopped_after_fill"
    return "survived_fill_day"


def shareholding_index(rows, dates, sym_idx):
    """{j: [(k, row)]} sorted by k: each per-company shareholding row mapped to the first evening it can be used, exactly as
    tools/research/combo_factors.shareholding_flags maps it (publication date -> first session on or after it; published after 15:30 on a
    session day -> the next session)."""
    T = len(dates); by = {}
    for r in rows:
        j = sym_idx.get(r.get("symbol"))
        if j is None or not r.get("published_at"): continue
        k = K.date_to_session(dates, r["published_at"][:10])
        if k is None: continue
        if r["published_at"][11:16] > "15:30" and k < T and dates[k] == r["published_at"][:10]: k += 1
        if k >= T: continue
        by.setdefault(j, []).append((k, r))
    for j in by: by[j].sort(key=lambda x: x[0])
    return by


def active_filing(entries, t):
    """the shareholding row in force on evening t (the latest with k <= t), or None"""
    c = [e for e in entries if e[0] <= t]
    return c[-1] if c else None
