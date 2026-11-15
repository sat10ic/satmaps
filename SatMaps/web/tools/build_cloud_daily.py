#!/usr/bin/env python3
"""Cloud-native daily payloads (15 Nov 2026). The nightly payloads behind MARKET / TODAY / MAP / RADAR / IPO cannot be rebuilt in the
cloud copy (local store, index feed ending 8 Nov: design/PAYLOAD_FRESHNESS_2026-11-15.md). These files describe the LATEST session from
the NSE daily file alone, under their own names, beside the nightly files (never replacing them):

  cloud_market.json    the market by the engine's measure, 250 sessions of history + today's block
  cloud_movers.json    today's liquid movers (price, normal days, volume, delivery, trades, gaps, 52-week highs)
  cloud_groups.json    sectors / industries / sub-industries / themes, equal-weight, from the radar's taxonomy
  cloud_buyers.json    unusual-buying footprints from the daily file (combo_core / explosion_core definitions)
  cloud_listings.json  stocks first seen in the daily files within the last 250 sessions
  data_dates.json      the data date of every input and every payload (for per-card dates and the masthead)

Definitions are imported, never re-typed: adjusted prices = tools/research/chain_fix_rerun.load_panel_chainfix (stalk_core.load_panel
with the audited chain defect fixed); liquid stock, breadth, market state, normal day = stalk_core.score_day; fund exclusion =
asym_core.universe; explosive day = explosion_core.events / universe_mask; delivery footprints = combo_core.pp_parts and
explosion_core.precompute / day_features. Every value for session t uses daily files up to t only (exceptions, stated in each _meta:
the fund screen is one label over the whole store, as in the studies; the theme map is the 8 Nov taxonomy). Descriptions only: no study
verdict is restated here (they live in findings.json / poly_read.json).

Usage: BHAV=<folder of NSE daily files> python3 web/tools/build_cloud_daily.py [--out-dir DIR] [--dates-only]   (default web/public/data; --dates-only rewrites data_dates.json alone)
Tests: web/tools/test_build_cloud_daily.py
"""
import argparse, glob, hashlib, json, os, re, sys, warnings
from datetime import datetime, timezone
from pathlib import Path
import numpy as np

H = Path(__file__).resolve().parent
ROOT = H.parents[1]
sys.path.insert(0, str(H)); sys.path.insert(0, str(ROOT / "tools" / "research"))
warnings.simplefilter("ignore", RuntimeWarning)
import bhav_store as B
import stalk_core as SC
import asym_core as A
import explosion_core as X
import combo_core as CC
import poly_core as PC
from chain_fix_rerun import load_panel_chainfix

PUB, DATA = ROOT / "web" / "public" / "data", ROOT / "design" / "data"
FEEDS = DATA / "feeds"
SOURCE = "NSE daily file only"
HIST_N = 250                 # sessions of market history
CAP = 40                     # names per movers list
GROUP_MIN = 4                # liquid members for a group row
TOP_G = 15
HL_WIN = 250                 # 52 weeks = 250 sessions
HL_MIN_SHARE = 0.8           # a stock needs prints on 80% of the high/low window to count
GAP_PCT = X.RUN_PCT          # gap-up / gap-down: open 3%+ away from the previous close (explosion_core's RUN/MIXED boundary)
BUCKETS = (("large", 0, 100), ("mid", 100, 250), ("small", 250, None))
LISTING_WIN = 250
RELIST_OPEN_FAR = 0.5        # open more than 50% away from the first-day previous-close field
RET_KS = (1, 5, 20)
GROUP_KS = (1, 5, 20, 60)
NORM_N = 20                  # a stock's own norm: median of the 20 sessions before today
TIE = 1e-9                   # relative tolerance in price comparisons: a flat stock's close equals its average exactly, and rescaling by a later
                             # split must not flip it (score_day's breadth keeps its own strict comparison)

LIQUID_WORDS = ("liquid = stalk_core.score_day's rule: 20-session median turnover at least Rs 5 crore, a print on 15 of the last 20 sessions, "
                "and prints today and 62 sessions ago (so a stock listed under 63 sessions ago is never liquid)")
FUND_WORDS = ("funds removed = asym_core.universe: ETFs and index or metal funds found by the studies' fund screen (seed list, return "
              "correlation with a seed fund, basket test; one label over the whole store) and any instrument whose median daily range is under 0.4%")
ADJ_WORDS = ("prices adjusted for splits and bonuses with tools/research/chain_fix_rerun.load_panel_chainfix (stalk_core.load_panel with the "
             "audited chain defect fixed: the chain carries across missing sessions, so ratios between two sessions use only files between them)")


def _f(x, n=2):
    if x is None: return None
    try: x = float(x)
    except (TypeError, ValueError): return None
    return round(x, n) if np.isfinite(x) else None


def _i(x):
    try: return int(x) if np.isfinite(x) else None
    except (TypeError, ValueError): return None


def md5(p):
    p = Path(p)
    return hashlib.md5(p.read_bytes()).hexdigest() if p.exists() else None


# ---------------------------------------------------------------- the panel and its per-session context
class Ctx: pass


def context(P):
    """everything shared by the payloads; session-level results cached (data at or before each session only)"""
    c = Ctx(); c.P = P
    c.ev = X.events(P); c.Xc = X.precompute(P, c.ev)
    c.cdq, c.cv = CC.deliv_share_cum(P.DQ, P.V)
    c.fund = A.fund_symbol_mask(P)
    c._S = {}
    c.first = c.Xc.first
    return c


def S_of(c, t):
    if t not in c._S: c._S[t] = SC.score_day(c.P, t) if t >= 62 else None
    return c._S[t]


def U_of(c, t):
    S = S_of(c, t)
    return None if S is None else A.universe(c.P, t, S)


def Ux_of(c, t):
    S = S_of(c, t)
    return None if S is None else X.universe_mask(c.P, t, S)


def ret_k(P, t, k):
    """% move over k sessions on adjusted closes, NaN where either end is missing"""
    if t - k < 0: return np.full(P.N, np.nan)
    return (P.AC[t] / P.AC[t - k] - 1) * 100


def hl_flags(P, t, win=HL_WIN):
    """new high / new low today against the prior `win` sessions (adjusted intraday high / low); only stocks with prints on 80%+ of
    the window count. The window is shorter when the store holds fewer earlier sessions (returned)."""
    w = min(win, t)
    if w < 20: return np.zeros(P.N, bool), np.zeros(P.N, bool), w
    ph = np.nanmax(P.AH[t - w:t], axis=0); pl = np.nanmin(P.AL[t - w:t], axis=0)
    ok = (np.isfinite(P.AC[t - w:t]).sum(axis=0) >= HL_MIN_SHARE * w) & np.isfinite(P.AH[t])
    with np.errstate(invalid="ignore"):
        return ok & (P.AH[t] > ph * (1 + TIE)), ok & (P.AL[t] < pl * (1 - TIE)), w


def above_ma(P, t, n, min_n):
    """(close above its n-session average, average defined) over all stocks; defined needs min_n finite closes in the window"""
    if t - n + 1 < 0: return np.zeros(P.N, bool), np.zeros(P.N, bool)
    W = P.AC[t - n + 1:t + 1]; m = np.nanmean(W, axis=0); ok = (np.isfinite(W).sum(axis=0) >= min_n) & np.isfinite(P.AC[t])
    with np.errstate(invalid="ignore"):
        return ok & (P.AC[t] > m * (1 + TIE)), ok


def buckets(P, t, U):
    """(bucket name per stock or None): universe stocks ranked by 20-session median turnover, 1-100 large, 101-250 mid, rest small"""
    js = np.where(U)[0]
    to = np.nanmedian(P.TO[np.ix_(vol_sessions(P, t, 20, include_t=True), js)], axis=0)       # 20 non-special sessions, today included
    order = js[np.lexsort((np.array([P.syms[j] for j in js]), -np.nan_to_num(to, nan=-1)))]
    lab = {}
    for name, a, b in BUCKETS:
        for j in order[a:b]: lab[int(j)] = name
    return lab, order


def bucket_returns(P, t, U):
    lab, _ = buckets(P, t, U); out = {}
    for name, a, b in BUCKETS:
        js = np.array([j for j, v in lab.items() if v == name], int)
        d = {"stocks": int(js.size)}
        for k in RET_KS:
            r = ret_k(P, t, k)[js] if js.size else np.array([])
            r = r[np.isfinite(r)]
            d[f"ret_{k}d_pct"] = _f(r.mean()) if r.size else None
        out[name] = d
    return out


def market_day(c, t):
    """one session's row of the market history"""
    P = c.P; S = S_of(c, t)
    if S is None: return None
    U = U_of(c, t); Ux = Ux_of(c, t); liq = S["liq"]
    a20, d20 = above_ma(P, t, 20, 15); a200, d200 = above_ma(P, t, 200, 150)
    r = P.RET[t] * 100
    nh, nl, w = hl_flags(P, t)
    with np.errstate(invalid="ignore"):
        adv = int((U & (r > 0)).sum()); dec = int((U & (r < 0)).sum()); unch = int((U & (r == 0)).sum())
    m20 = liq & d20; m200 = liq & d200
    br = bucket_returns(P, t, U)
    return {"date": str(P.dates[t]), "state": S["state"], "breadth_50d_pct": _f(S["breadth"]),
            "above_20d_pct": _f(100 * a20[m20].mean()) if m20.any() else None,
            "above_200d_pct": _f(100 * a200[m200].mean()) if m200.sum() >= 100 else None,
            "advancers": adv, "decliners": dec, "unchanged": unch, "explosive_days": int((c.ev["expl"][t] & Ux).sum()),
            "new_52w_highs": int((nh & U).sum()), "new_52w_lows": int((nl & U).sum()), "hl_window_sessions": int(w),
            "median_move_pct": _f(np.nanmedian(r[U])) if U.any() else None,
            "turnover_all_cr": _f(np.nansum(P.TO[t]) / 100, 1), "turnover_liquid_cr": _f(np.nansum(P.TO[t][U]) / 100, 1),
            "liquid_stocks": int(liq.sum()), "universe_stocks": int(U.sum()),
            "large_1d_pct": br["large"]["ret_1d_pct"], "mid_1d_pct": br["mid"]["ret_1d_pct"], "small_1d_pct": br["small"]["ret_1d_pct"]}


HIST_FIELDS = ["date", "state", "breadth_50d_pct", "above_20d_pct", "above_200d_pct", "advancers", "decliners", "unchanged", "explosive_days",
               "new_52w_highs", "new_52w_lows", "hl_window_sessions", "median_move_pct", "turnover_all_cr", "turnover_liquid_cr", "liquid_stocks",
               "universe_stocks", "large_1d_pct", "mid_1d_pct", "small_1d_pct"]


CORE_NOTE = ("deliv_z, heavy_delivery_up_day, heavy_delivery_up_days_20, delivery_cluster_10, delivery_share_rising, rising_ticket, "
             "tape_presence_2of3, tape_parts, pocket_pivot, ticket_x_5v55 and vol_x_50d come from the frozen cores (explosion_core.precompute / "
             "day_features, combo_core.pp_parts), whose windows (20-session delivery z, 10-session pocket, 5 vs 55-session ticket, 20 vs 60-session "
             "delivery share, 50-session volume median) still include special sessions such as the 8 Nov 2026 Muhurat hour; the cores are not edited")


def special_words(P, t):
    sk = special_mask(P); inside = [str(P.dates[u]) for u in range(max(0, t - 79), t + 1) if sk[u]]
    return {"file": "design/data/special_sessions.json", "rule": "a special session's prices count; its volume, delivery, trades and turnover are left out of every volume-type normal computed in this file (the 20 non-special sessions before are used instead)",
            "in_the_last_80_sessions": inside}


def meta(c, t, definitions, not_this, extra=None):
    P = c.P
    m = {"session": str(P.dates[t]), "built_utc": None, "source": SOURCE, "built_by": "web/tools/build_cloud_daily.py",
         "uses_no_data_after": str(P.dates[t]), "store": {"first": str(P.dates[0]), "last": str(P.dates[-1]), "sessions": int(P.T)},
         "prices": ADJ_WORDS, "liquid": LIQUID_WORDS, "funds": FUND_WORDS,
         "fund_screen": {"excluded_symbols": int(c.fund.sum()), "md5_sorted_tickers_newline": hashlib.md5("\n".join(sorted(s for s, m_ in zip(P.syms, c.fund) if m_)).encode()).hexdigest()},
         "special_sessions": special_words(P, t),
         "definitions": definitions, "what_this_is_not": not_this}
    if extra: m.update(extra)
    return m


# ---------------------------------------------------------------- 1. market
def build_market(c, t):
    P = c.P
    t0 = max(62, t - HIST_N + 1)
    rows = [market_day(c, u) for u in range(t0, t + 1)]
    rows = [r for r in rows if r is not None]
    hist = {k: [r[k] for r in rows] for k in HIST_FIELDS}
    states = [S_of(c, u)["state"] if S_of(c, u) else None for u in range(62, t + 1)]
    runs = PC.runs_of(states)
    S = S_of(c, t); br = {u: S_of(c, u)["breadth"] for u in (t, t - 5, t - 20) if S_of(c, u)}
    today = {"date": str(P.dates[t]), "state": S["state"], "breadth_50d_pct": _f(S["breadth"]),
             "run": {"state": runs[-1][0], "sessions": runs[-1][1], "counted_from": str(P.dates[62])},
             "previous_runs": [{"state": s, "sessions": n} for s, n in runs[:-1][-6:]],
             "breadth_change_5_sessions_pts": _f(br[t] - br[t - 5]) if t - 5 in br else None,
             "breadth_change_20_sessions_pts": _f(br[t] - br[t - 20]) if t - 20 in br else None,
             "thresholds": {"rising_at_or_above_pct": PC.BREADTH_RISING, "falling_at_or_below_pct": PC.BREADTH_FALLING},
             "turnover_buckets": bucket_returns(P, t, U_of(c, t))}
    last = rows[-1]
    today.update({k: last[k] for k in ("above_20d_pct", "above_200d_pct", "advancers", "decliners", "unchanged", "explosive_days", "new_52w_highs",
                                       "new_52w_lows", "median_move_pct", "turnover_all_cr", "turnover_liquid_cr", "liquid_stocks", "universe_stocks")})
    d = {
        "state": "the market's state by the engine's breadth rule: rising when 60%+ of liquid stocks close above their 50-session average, falling at 40% or less, else choppy (stalk_core.score_day; poly_read.json's market block uses the same rule)",
        "breadth_50d_pct": "share of liquid stocks (funds included, exactly as the engine measures it) whose close is above their 50-session average",
        "above_20d_pct": "the same share against the 20-session average (stocks with 15+ closes in the 20)",
        "above_200d_pct": "the same share against the 200-session average (stocks with 150+ closes in the 200; null when under 100 such stocks)",
        "advancers / decliners / unchanged": "liquid stocks, funds removed, closing up / down / flat against NSE's previous close (a split or bonus day counts as neither)",
        "explosive_days": "liquid stocks (funds removed, Rs 20+) with an explosive day: closed at the upper circuit at the 20% or 10% band, or up 10%+ (explosion_core)",
        "new_52w_highs / new_52w_lows": "liquid stocks (funds removed) whose intraday high (low) today is above (below) every high (low) of the prior 250 sessions; a stock needs prints on 80% of them",
        "hl_window_sessions": "sessions in that window: 250, or fewer where the files start later (they start 11 Dec 2024)",
        "median_move_pct": "median close-to-close move of liquid stocks (funds removed), %",
        "turnover_all_cr": "total turnover of every EQ and BE print in the file, Rs crore", "turnover_liquid_cr": "the same over liquid stocks, funds removed",
        "liquid_stocks / universe_stocks": "count of liquid stocks / liquid stocks with funds removed",
        "large_1d_pct / mid_1d_pct / small_1d_pct": "equal-weight 1-session move of the turnover buckets (see turnover_buckets)",
        "today.run": "how many sessions in a row the market has been in today's state, counted from 11 Mar 2025 (the first session that can be scored)",
        "today.previous_runs": "the six runs before it, oldest first",
        "today.breadth_change_5_sessions_pts / _20_": "breadth today minus breadth 5 (20) sessions ago, percentage points",
        "today.turnover_buckets": "TURNOVER BUCKETS, NOT INDEX MEMBERSHIP: today's liquid stocks (funds removed) ranked by median turnover over the 20 latest non-special sessions; ranks 1-100 'large', 101-250 'mid', the rest 'small'. Equal-weight mean move over 1, 5 and 20 sessions of the stocks in each bucket today",
        "history": "one row per session, columns as named in history_fields; oldest first",
    }
    out = {"_meta": meta(c, t, d, "Not the Nifty-based mood of market_state.json / mood_calendar.json / decision_strip.json: that router reads the Nifty 500 index close and low from feeds/index_history.jsonl, last 8 Nov 2026, plus VIX and FII cash feeds; none of them is in the NSE daily stock file. Not an index: equal-weight counts of liquid stocks.",
                       {"history_sessions": len(rows)}),
           "today": today, "history_fields": HIST_FIELDS, "history": hist}
    return out


# ---------------------------------------------------------------- poly_read lookup (playbook and tier, if the row exists)
_POLY = {}


def poly_lookup(session):
    if session in _POLY: return _POLY[session]
    _POLY[session] = _poly_lookup(session)
    return _POLY[session]


def _poly_lookup(session):
    p = PUB / "poly_read.json"
    if not p.exists(): return {}, None
    d = json.loads(p.read_text(encoding="utf-8"))
    ps = (d.get("_meta") or {}).get("session")
    if ps != session: return {}, ps
    return {r["sym"]: {"playbook": r["playbook"]["id"], "playbook_name": r["playbook"]["name"],
                       "type": (r.get("state") or {}).get("type")} for r in d.get("rows") or []}, ps


# ---------------------------------------------------------------- 2. movers
_SPECIAL = None


def special_mask(P):
    """bool per session: a special session (design/data/special_sessions.json volume_excluded). House rule: its prices count, its
    volume, delivery, trades and turnover are skipped by every volume-type normal"""
    global _SPECIAL
    if _SPECIAL is None:
        cal = json.loads((DATA / "special_sessions.json").read_text(encoding="utf-8"))
        _SPECIAL = {e["date"] for e in cal.get("sessions") or [] if e.get("volume_excluded", True)}
    return np.array([str(d) in _SPECIAL for d in P.dates])


def vol_sessions(P, t, n, include_t=False):
    """the n latest NON-special sessions before t (or up to and including t), oldest first"""
    sk = special_mask(P); hi = t if include_t else t - 1
    ks = [u for u in range(hi, -1, -1) if not sk[u]][:n]
    return np.array(sorted(ks), int)


def norm_prior(Xa, t, n=NORM_N, P=None):
    """median of the n non-special sessions before t (today excluded); Xa a volume-type T x N array"""
    return np.nanmedian(Xa[vol_sessions(P, t, n)], axis=0)


def stock_today(c, t, S):
    """per-stock values of session t, arrays over N"""
    P = c.P; adr = S["adr"]
    r = P.RET[t] * 100
    prev = P.C[t] / (1 + P.RET[t])
    with np.errstate(all="ignore"):
        gap = (P.O[t] / prev - 1) * 100
        dpct = 100 * P.DQ[t] / P.V[t]; dpct_hist = 100 * P.DQ / P.V
        tk = c.Xc.TK
        v = {"close": P.C[t], "ret_pct": r, "normal_day_pct": adr, "normal_days": r / adr, "vol_x": P.V[t] / norm_prior(P.V, t, P=P),
             "deliv_qty": P.DQ[t], "deliv_x": P.DQ[t] / norm_prior(P.DQ, t, P=P), "deliv_pct": dpct, "deliv_pct_norm": norm_prior(dpct_hist, t, P=P),
             "trades": P.NT[t], "trades_x": P.NT[t] / norm_prior(P.NT, t, P=P), "ticket_rs": tk[t], "ticket_x": tk[t] / norm_prior(tk, t, P=P),
             "gap_pct": gap, "turnover_cr": P.TO[t] / 100}
    return v


MOVER_COLS = ["sym", "close", "ret_pct", "normal_days", "normal_day_pct", "vol_x", "deliv_qty", "deliv_x", "deliv_pct", "deliv_pct_norm", "trades",
              "trades_x", "ticket_rs", "ticket_x", "gap_pct", "turnover_cr", "explosive", "new_52w_high", "bucket", "playbook", "playbook_name"]


def build_movers(c, t, poly=None):
    P = c.P; S = S_of(c, t); U = U_of(c, t); Ux = Ux_of(c, t)
    v = stock_today(c, t, S); nh, nl, w = hl_flags(P, t)
    lab, _ = buckets(P, t, U)
    if poly is None: poly, _ = poly_lookup(str(P.dates[t]))
    js = np.where(U)[0]
    expl = c.ev["expl"][t] & Ux
    def row(j):
        pr = poly.get(P.syms[j]) or {}
        rnd = {"close": 2, "ret_pct": 2, "normal_days": 2, "normal_day_pct": 2, "vol_x": 2, "deliv_x": 2, "deliv_pct": 1, "deliv_pct_norm": 1, "trades_x": 2,
               "ticket_rs": 0, "ticket_x": 2, "gap_pct": 2, "turnover_cr": 2}
        d = {"sym": P.syms[j]}
        for k in MOVER_COLS[1:16]:
            d[k] = _i(v[k][j]) if k in ("deliv_qty", "trades") else _f(v[k][j], rnd[k])
        d.update({"explosive": bool(expl[j]), "new_52w_high": bool(nh[j]), "bucket": lab.get(int(j)),
                  "playbook": pr.get("playbook"), "playbook_name": pr.get("playbook_name")})
        return d
    def ranked(key, mask, desc=True):
        ok = js[mask[js] & np.isfinite(v[key][js])]
        vals = v[key][ok]
        order = ok[np.lexsort((np.array([P.syms[j] for j in ok]), -vals if desc else vals))] if ok.size else ok
        return order
    with np.errstate(invalid="ignore"):
        allm = np.ones(P.N, bool)
        lists_spec = {
            "gainers": ("ret_pct", v["ret_pct"] > 0, True, "up today, largest close-to-close % first"),
            "losers": ("ret_pct", v["ret_pct"] < 0, False, "down today, largest fall first"),
            "gainers_normal_days": ("normal_days", v["ret_pct"] > 0, True, "up today, largest move in normal days first (move / the stock's 20-session normal daily range)"),
            "losers_normal_days": ("normal_days", v["ret_pct"] < 0, False, "down today, largest fall in normal days first"),
            "explosive": ("ret_pct", expl, True, "explosive day today (explosion_core: upper circuit at the 20% or 10% band, or up 10%+), Rs 20+ only"),
            "volume": ("vol_x", v["vol_x"] >= 2, True, "volume at least 2x the stock's median of the 20 non-special sessions before today, largest multiple first"),
            "delivery": ("deliv_x", (v["deliv_x"] >= 2) & (v["ret_pct"] > 0), True, "up today with delivered quantity at least 2x its median of the 20 non-special sessions before, largest multiple first"),
            "trades": ("trades_x", v["trades_x"] >= 2, True, "number of trades at least 2x its median of the 20 non-special sessions before"),
            "ticket": ("ticket_x", v["ticket_x"] >= 1.5, True, "average rupees per trade at least 1.5x its median of the 20 non-special sessions before (bigger orders than usual)"),
            "gap_up": ("gap_pct", v["gap_pct"] >= GAP_PCT, True, f"opened {GAP_PCT:g}%+ above the previous close"),
            "gap_down": ("gap_pct", v["gap_pct"] <= -GAP_PCT, False, f"opened {GAP_PCT:g}%+ below the previous close"),
            "new_52w_highs": ("ret_pct", nh, True, "intraday high above every high of the prior 250 sessions (prints on 80% of them)"),
            "new_52w_lows": ("ret_pct", nl, False, "intraday low under every low of the prior 250 sessions"),
        }
    lists, used = {}, set()
    for name, (key, mask, desc, words) in lists_spec.items():
        o = ranked(key, np.asarray(mask, bool) & allm, desc)
        names = [P.syms[j] for j in o[:CAP]]; used.update(int(j) for j in o[:CAP])
        lists[name] = {"rule": words, "sorted_by": key + (" high to low" if desc else " low to high"), "count": int(o.size), "shown": len(names), "names": names}
    stocks = {P.syms[j]: row(j) for j in sorted(used, key=lambda j: P.syms[j])}
    d = {"lists": "each list names up to 40 stocks (sorted as stated), 'count' is how many qualified in all; every named stock's values are in stocks",
         "ret_pct": "close against NSE's previous close, %", "normal_days": "ret_pct / normal_day_pct", "normal_day_pct": "the stock's normal daily range: mean of (high / low - 1) over 20 sessions, % (stalk_core adr)",
         "vol_x": "today's volume / median volume of the 20 sessions before today (special sessions skipped)", "deliv_qty": "delivered quantity today (shares)",
         "deliv_x": "delivered quantity / its median of the 20 sessions before (special sessions skipped)", "deliv_pct": "delivered quantity / traded quantity today, %",
         "deliv_pct_norm": "the stock's median delivery % of the 20 sessions before (special sessions skipped)", "trades": "number of trades today", "trades_x": "trades / median of the 20 sessions before (special sessions skipped)",
         "ticket_rs": "average rupees per trade today (turnover / trades)", "ticket_x": "ticket today / its median of the 20 sessions before (special sessions skipped)",
         "gap_pct": "today's open against the previous close, %", "turnover_cr": "today's turnover, Rs crore",
         "explosive": "in the explosive list today", "new_52w_high": "in the new 52-week highs list today",
         "bucket": "turnover bucket today (large = 1-100, mid = 101-250, small = the rest, by median turnover of the 20 latest non-special sessions; not index membership)",
         "playbook / playbook_name": "the playbook id and plain name copied from poly_read.json's row for the stock when that file is for the same session; what it means is in poly_read.json, not here",
         "universe": "liquid stocks, funds removed (cloud_market _meta.liquid / funds); a stock listed under 63 sessions ago is never liquid (see cloud_listings.json)"}
    ps = poly_lookup(str(P.dates[t]))[1]
    return {"_meta": meta(c, t, d, "Not today_slice.json's movers (the nightly theme matrix from the local store, last 8 Nov). Not a buy list: a description of what moved. No intraday data, no news.",
                          {"universe_stocks": int(U.sum()), "poly_read_session": ps, "hl_window_sessions": int(w)}),
            "counts": {k: v_["count"] for k, v_ in lists.items()}, "lists": lists, "stocks": stocks}


# ---------------------------------------------------------------- 3. groups
def taxonomy():
    """(sym -> {sector, industry, sub_industry}, theme id -> (name, member set), date). today_slice.json rows carry the taxonomy the
    radar uses; member_history.json lists the same symbols but holds no group names. Themes: config/super_themes.json rule."""
    ts = json.loads((PUB / "today_slice.json").read_text(encoding="utf-8"))
    tax = {r["s"]: {"sector": r.get("sector"), "industry": r.get("ind"), "sub_industry": r.get("sub")} for r in ts["rows"]}
    cfg = json.loads((ROOT / "config" / "super_themes.json").read_text(encoding="utf-8"))
    themes = {}
    for th in cfg.get("themes") or []:
        subs, inds, syms, ex = set(th.get("subs") or []), set(th.get("inds") or []), set(th.get("symbols") or []), set(th.get("exclude_symbols") or [])
        mem = {s for s, x in tax.items() if x["sub_industry"] in subs or x["industry"] in inds} | syms
        themes[th["id"]] = (th["name"], mem - ex)
    return tax, themes, ts.get("session")


def group_members(P, tax, themes):
    """level -> {group name: index array over all symbols in it}"""
    idx = {s: j for j, s in enumerate(P.syms)}; lv = {"sector": {}, "industry": {}, "sub_industry": {}, "theme": {}}
    for s, x in tax.items():
        j = idx.get(s)
        if j is None: continue
        for k in ("sector", "industry", "sub_industry"):
            if x[k]: lv[k].setdefault(x[k], []).append(j)
    for tid, (name, mem) in themes.items():
        lv["theme"][name] = [idx[s] for s in mem if s in idx]
    return {k: {g: np.array(sorted(v), int) for g, v in d.items()} for k, d in lv.items()}


def group_ret20(c, t, G):
    """group -> equal-weight 20-session move on session t over its liquid members (funds removed); groups with 4+ members only"""
    U = U_of(c, t); r = ret_k(c.P, t, 20); out = {}
    if U is None: return out
    for g, js in G.items():
        m = js[U[js] & np.isfinite(r[js])]
        if m.size >= GROUP_MIN: out[g] = float(r[m].mean())
    return out


def ranks(vals):
    order = sorted(vals, key=lambda g: (-vals[g], g))
    return {g: i + 1 for i, g in enumerate(order)}


def build_groups(c, t):
    P = c.P; tax, themes, tax_date = taxonomy(); GM = group_members(P, tax, themes)
    U = U_of(c, t); a50, d50 = above_ma(P, t, 50, 1)
    rets = {k: ret_k(P, t, k) for k in GROUP_KS}
    exp5 = (c.ev["expl"][max(0, t - 4):t + 1]).any(axis=0)
    with np.errstate(invalid="ignore"):
        hi20 = np.isfinite(P.AH[t]) & (P.AH[t] >= np.nanmax(P.AH[t - 19:t + 1], axis=0) * (1 - TIE))
    levels = {}
    for lvl, G in GM.items():
        r_now, r5, r20 = (ranks(group_ret20(c, u, G)) for u in (t, t - 5, t - 20))
        rows = []
        for g, js in G.items():
            m = js[U[js]]
            if m.size < GROUP_MIN: continue
            d = {"name": g, "members_total": int((c.first[js] <= t).sum()), "members_liquid": int(m.size)}
            for k in GROUP_KS:
                x = rets[k][m]; x = x[np.isfinite(x)]
                d[f"ret_{k}d_pct"] = _f(x.mean()) if x.size >= GROUP_MIN else None
            d["above_50d_pct"] = _f(100 * a50[m].mean(), 1)
            d["explosive_last_5"] = int(exp5[m].sum()); d["at_20d_high_today"] = int(hi20[m].sum())
            d["rank"] = r_now.get(g)
            d["rank_5_sessions_ago"] = r5.get(g); d["rank_20_sessions_ago"] = r20.get(g)
            d["rank_change_5"] = (r5[g] - r_now[g]) if g in r5 and g in r_now else None
            d["rank_change_20"] = (r20[g] - r_now[g]) if g in r20 and g in r_now else None
            d["liquid_symbols"] = sorted(P.syms[j] for j in m)
            rows.append(d)
        rows.sort(key=lambda d: (d["rank"] is None, d["rank"] or 0, d["name"]))
        ranked_rows = [d for d in rows if d["rank"] is not None]
        levels[lvl] = {"taxonomy_date": tax_date, "taxonomy_file": "web/public/data/today_slice.json" if lvl != "theme" else "config/super_themes.json over today_slice.json",
                       "groups": len(rows), "ranked": len(ranked_rows), "top": [d["name"] for d in ranked_rows[:TOP_G]],
                       "bottom": [d["name"] for d in ranked_rows[::-1][:TOP_G]], "rows": rows}
    d = {"levels": "sector, industry, sub_industry (NSE taxonomy as carried in today_slice.json rows) and theme (config/super_themes.json: a theme's members are the stocks in its listed sub-industries or industries, plus listed symbols, minus excluded ones)",
         "members_total": "symbols of the group with a print in the daily files on or before the session", "members_liquid": "of them, liquid today with funds removed; a group needs 4+ to have a row",
         "ret_Nd_pct": "equal-weight mean move of today's liquid members over N sessions (adjusted closes), %; null when under 4 members have both closes",
         "above_50d_pct": "share of today's liquid members closing above their 50-session average", "explosive_last_5": "members with an explosive day (explosion_core) in the last 5 sessions, today included",
         "at_20d_high_today": "members whose intraday high today is the highest of the last 20 sessions",
         "rank": "rank within its level by ret_20d_pct, 1 = strongest (groups with 4+ liquid members with both closes on that session)",
         "rank_5_sessions_ago / rank_20_sessions_ago": "the same rank computed on that earlier session with that session's liquid members",
         "rank_change_5 / rank_change_20": "earlier rank minus today's rank: positive = climbed", "top / bottom": "the 15 best and worst ranked groups of the level", "liquid_symbols": "today's liquid members"}
    return {"_meta": meta(c, t, d, "Not cluster_radar.json's lens scores or states, and not today_slice.json groups: plain equal-weight returns and counts. Group membership is as of the taxonomy file, not as of each session.",
                          {"membership": {"taxonomy_file": "web/public/data/today_slice.json rows (sector / ind / sub)", "taxonomy_date": tax_date, "themes_file": "config/super_themes.json",
                                          "note": "member_history.json (the radar's member list) holds the same symbols but no group names, so the names come from today_slice.json, the file the radar reads"}}),
            "levels": levels}


# ---------------------------------------------------------------- 4. buyers
SIGN_WORDS = {
    "heavy_delivery_up_day": "up today on heavy delivery: delivered quantity's log more than 1 standard deviation above its 20 sessions before (explosion_core deliv_z > 1)",
    "pocket_pivot": "up today on volume above the largest down-day volume of the 10 sessions before (explosion_core pocket)",
    "rising_ticket": "median rupees per trade of the last 5 sessions at least 1.25x the median of the 55 before (combo_core pp_parts, ticket part)",
    "delivery_cluster_10": "3+ up days on heavy delivery in the last 10 sessions (combo_core pp_parts, accumulation part)",
    "delivery_share_rising": "delivered share of volume over the last 20 sessions at least 5 points above its share over the 60 before (combo_core pp_parts)",
    "tape_presence_2of3": "2+ of combo_core's three tape parts (delivery_cluster_10, delivery_share_rising, rising_ticket): combo_core's PP flag",
}


def build_buyers(c, t, poly=None):
    P = c.P; S = S_of(c, t); U = U_of(c, t); Ux = Ux_of(c, t)
    f = X.day_features(P, t, S, Ux, c.Xc, c.ev)
    acc, ds, tkb, score = CC.pp_parts(t, c.Xc.cacc, c.cdq, c.cv, c.Xc.TK)
    with np.errstate(invalid="ignore"):
        heavy = (c.Xc.Z[t] > 1) & (P.RET[t] > 0)
        acc20 = c.Xc.cacc[t + 1] - c.Xc.cacc[t - 19]
        dpct = 100 * P.DQ[t] / P.V[t]; dnorm = norm_prior(100 * P.DQ / P.V, t, P=P)
    flags = {"heavy_delivery_up_day": heavy, "pocket_pivot": f["pocket"] > 0, "rising_ticket": tkb, "delivery_cluster_10": acc, "delivery_share_rising": ds,
             "tape_presence_2of3": score >= 2}
    if poly is None: poly, _ = poly_lookup(str(P.dates[t]))
    rows = []
    for j in np.where(U)[0]:
        on = [k for k in SIGN_WORDS if bool(flags[k][j])]
        if not on: continue
        pr = poly.get(P.syms[j]) or {}
        rows.append({"sym": P.syms[j], "close": _f(P.C[t, j]), "ret_pct": _f(P.RET[t, j] * 100), "signs": on, "n_signs": len(on),
                     "heavy_delivery_up_days_20": _i(acc20[j]), "deliv_z": _f(c.Xc.Z[t, j]), "deliv_pct": _f(dpct[j], 1), "deliv_pct_norm": _f(dnorm[j], 1),
                     "ticket_x_5v55": _f(f["ticket_x"][j]), "vol_x_50d": _f(f["vol_x"][j]), "tape_parts": int(score[j]),
                     "playbook": pr.get("playbook"), "playbook_name": pr.get("playbook_name")})
    rows.sort(key=lambda r: (-r["n_signs"], -(r["heavy_delivery_up_days_20"] or 0), r["sym"]))
    counts = {k: int((flags[k] & U).sum()) for k in SIGN_WORDS}
    d = dict(SIGN_WORDS, **{
        "signs": "the signs on today for the stock", "n_signs": "how many", "heavy_delivery_up_days_20": "up days on heavy delivery (deliv_z > 1) in the last 20 sessions",
        "deliv_z": "today's delivery z (explosion_core)", "deliv_pct / deliv_pct_norm": "delivery % today / the stock's median of the 20 non-special sessions before",
        "ticket_x_5v55": "median ticket of the last 5 sessions / median of the 55 before (explosion_core ticket_x)", "vol_x_50d": "today's volume / 50-session median (explosion_core vol_x)",
        "tape_parts": "combo_core's tape score 0-3", "rows": "liquid stocks (funds removed) with at least one sign today, most signs first",
        "playbook / playbook_name": "the playbook id and plain name copied from poly_read.json when it is for the same session"})
    return {"_meta": meta(c, t, d, "A footprint in the daily file, not a record of who bought. No bulk or block deals, insider trades or shareholding: those feeds end 26 Oct to 8 Nov 2026 (shareholding 26 Oct, insider 7 Nov, deals 8 Nov) and are not refreshed in the cloud copy. Not presence.json.",
                          {"universe_stocks": int(U.sum()), "poly_read_session": poly_lookup(str(P.dates[t]))[1],
                           "core_windows_keep_special_sessions": CORE_NOTE}),
            "counts": counts, "rows": rows}


# ---------------------------------------------------------------- 5. listings
def raw_first_seen():
    """sym -> (first date in any series, set of series seen before its first EQ/BE day): one pass over the files"""
    first_any, first_eq, ser_before = {}, {}, {}
    for d, path in B.sessions():
        for r in B.rows(path):
            s = r["sym"]; ser = r.get("ser")
            if s not in first_any: first_any[s] = str(d)
            if ser in ("EQ", "BE"):
                if s not in first_eq: first_eq[s] = str(d)
            elif s not in first_eq:
                ser_before.setdefault(s, set()).add(ser)
    return first_any, ser_before


def build_listings(c, t, poly=None, raw=None):
    P = c.P; T = t + 1
    if poly is None: poly, _ = poly_lookup(str(P.dates[t]))
    first_any, ser_before = raw if raw is not None else raw_first_seen()
    ipo_issue = {}
    pi = PUB / "ipo.json"
    if pi.exists():
        for it in json.loads(pi.read_text(encoding="utf-8")).get("items") or []:
            if it.get("issue"): ipo_issue[it["s"]] = float(it["issue"])
    S = S_of(c, t); U = U_of(c, t)
    rows = []
    lo = max(1, t - LISTING_WIN + 1)
    for j in range(P.N):
        f0 = int(c.first[j])
        if lo <= f0 <= t and not c.fund[j]: rows.append((j, f0))
    # first-day raw fields (load_panel drops the return of a >25% day, so the previous-close field is read from the file), one read per first day
    by_day = {}
    for j, f0 in rows: by_day.setdefault(f0, []).append(j)
    sess = dict(B.sessions()); fields = {}
    for f0, js in by_day.items():
        want = {P.syms[j] for j in js}
        for r in B.rows(sess[P.dates[f0]]):
            if r["sym"] in want and r.get("ser") in ("EQ", "BE"): fields[r["sym"]] = r
    # symbol-change candidates: a symbol whose last print is the session before and whose last close equals the new symbol's previous-close field
    lastp = np.where(np.isfinite(P.C[:T]).any(axis=0), T - 1 - np.argmax(np.isfinite(P.C[:T][::-1]), axis=0), -1)
    out = []
    fl = A.fund_like(P, t); SK = special_mask(P)
    for j, f0 in sorted(rows, key=lambda x: (x[1], P.syms[x[0]])):
        if fl[j]: continue
        sym = P.syms[j]; r0 = fields.get(sym) or {}
        prevf = r0.get("prev"); o0, c0 = r0.get("o"), r0.get("c")
        cand = []
        if prevf and f0 >= 1:
            ks = np.where((lastp == f0 - 1) & np.isfinite(P.C[f0 - 1]))[0]
            for k in ks:
                if k != j and abs(P.C[f0 - 1, k] / prevf - 1) <= 0.005: cand.append(P.syms[k])
        iss = ipo_issue.get(sym)
        flags = []
        if ser_before.get(sym): flags.append("traded in another series before (" + ", ".join(sorted(ser_before[sym])) + "): a move from the SME platform or a relisting")
        if cand: flags.append("previous-close field equals the last close of " + ", ".join(cand[:5]) + ", whose last print was the session before: possible symbol change")
        if prevf and o0 and abs(o0 / prevf - 1) > RELIST_OPEN_FAR: flags.append("opened more than 50% away from the previous-close field")
        if iss is not None and prevf and abs(prevf / iss - 1) > 0.001: flags.append(f"previous-close field ({prevf:g}) differs from ipo.json's issue price ({iss:g})")
        seg = slice(f0, t + 1)
        AHs = P.AH[seg, j]; hi = np.nanmax(AHs); hk = f0 + int(np.where(AHs >= hi * (1 - TIE))[0][-1])     # the latest session that printed the high (ties: rescaling noise)
        low_since = np.nanmin(P.AL[hk:t + 1, j])
        to_raw = P.C[t, j] / P.AC[t, j] if np.isfinite(P.AC[t, j]) else np.nan
        ks = [u for u in range(f0 + 1, t) if not SK[u]]
        vnorm = np.nanmedian(P.V[ks, j]) if ks else np.nan
        pr = poly.get(sym) or {}
        out.append({"sym": sym, "first_seen": str(P.dates[f0]), "sessions_since": int(t - f0), "first_series_eqbe": r0.get("ser"),
                    "first_day": {"prev_close_field": _f(prevf), "open": _f(o0), "close": _f(c0), "high": _f(r0.get("h")), "low": _f(r0.get("l")),
                                  "close_vs_prev_field_pct": _f((c0 / prevf - 1) * 100) if prevf and c0 else None,
                                  "turnover_cr": _f((r0.get("turn") or np.nan) / 100)},
                    "close": _f(P.C[t, j]), "high_since": _f(hi * to_raw), "high_since_date": str(P.dates[hk]),
                    "pct_from_high": _f((P.AC[t, j] / hi - 1) * 100), "base_depth_pct": _f((1 - low_since / hi) * 100), "base_sessions": int(t - hk),
                    "vol_x_post_listing": _f(P.V[t, j] / vnorm) if np.isfinite(vnorm) and vnorm > 0 else None,
                    "turnover_20d_median_cr": _f(np.nanmedian(P.TO[[u for u in vol_sessions(P, t, 20, include_t=True) if u >= f0], j]) / 100),
                    "liquid_today": bool(U[j]), "listing_flags": flags, "ipo_json_issue": iss,
                    "playbook": pr.get("playbook"), "playbook_name": pr.get("playbook_name"), "poly_type": pr.get("type")})
    out.sort(key=lambda r: (r["first_seen"], r["sym"]), reverse=True)
    d = {"first_seen": "first session the symbol prints in EQ or BE in these daily files. The files start 11 Dec 2024, so 'first seen' is not always a listing: a relisting, a move from the SME platform, or a symbol change looks the same (see listing_flags)",
         "sessions_since": "sessions from that day to today", "first_series_eqbe": "EQ or BE on that day",
         "first_day.prev_close_field": "NSE's previous-close field on the first day: for a new listing it is the issue price; for a relisting or symbol change it is an old close",
         "first_day.open / close / high / low / turnover_cr": "the first day's raw prices and turnover", "first_day.close_vs_prev_field_pct": "first-day close against that field, %",
         "close": "today's close", "high_since / high_since_date": "highest intraday high since the first day (on today's price scale: adjusted for later splits) and the latest session that printed it",
         "pct_from_high": "today's close against that high, %", "base_depth_pct": "fall from that high to the lowest low after it, %", "base_sessions": "sessions since that high",
         "vol_x_post_listing": "today's volume / median volume since the first day (first day, today and special sessions excluded)",
         "turnover_20d_median_cr": "median turnover over the last 20 non-special sessions (or since the first day)", "liquid_today": "liquid by score_day's rule today (needs 63 sessions of prints)",
         "listing_flags": "reasons the first print may not be a new listing: traded in another series before; previous-close field equal to the last close of a symbol that stopped the session before; open more than 50% from the field; field different from ipo.json's issue price",
         "ipo_json_issue": "issue price in ipo.json (8 Nov file) when it has the stock; a cross-check only",
         "playbook / playbook_name / poly_type": "playbook id, plain name and stock type from poly_read.json when the stock has a row there (liquid stocks only) and it is for the same session"}
    return {"_meta": meta(c, t, d, "Not ipo.json (the nightly IPO table from the local store and the IPO identity file, last 8 Nov). Not a list of IPOs: stocks first seen in these files. SME-platform listings (series SM / ST) are not in it until they move to EQ or BE.",
                          {"window_sessions": LISTING_WIN, "window_from": str(P.dates[lo]), "poly_read_session": poly_lookup(str(P.dates[t]))[1]}),
            "count": len(out), "rows": out}


# ---------------------------------------------------------------- 6. data dates
FEED_FIELDS = {"index_history": "date", "india_vix": "date", "fiidii_cash": "date", "participant_oi": "date", "deals": "date", "deals_short": "date",
               "fo_oi": "date", "fo_ban": "trade_date", "announcements": "date", "ep_earnings_merged": "filing_day", "results_backfill": "filing_day",
               "insider": "filed_date", "shareholding": "filed_date", "sast": "published_at", "price_bands": "trade_date", "fno_symbols": "as_of", "corp_actions": "as_of"}
DATE_RE = re.compile(r"(20\d\d-\d\d-\d\d)")


def feed_last(name, field):
    p = FEEDS / f"{name}.jsonl"
    if not p.exists(): return None
    best = None; used = field
    with open(p, encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line: continue
            try: r = json.loads(line)
            except ValueError: continue
            v = r.get(field)
            if v is None:
                for alt in ("date", "as_of", "trade_date", "filed_date", "filing_day", "published_at"):
                    if r.get(alt): v = r[alt]; break
            m = DATE_RE.search(str(v)) if v else None
            if m and (best is None or m.group(1) > best): best = m.group(1)
    return best


PAYLOAD_FIELDS = ("_meta.as_of", "_meta.session", "_meta.asof", "session", "meta.session", "asof", "latestSession", "expected", "generated")


def _get(d, path):
    for k in path.split("."):
        if not isinstance(d, dict) or k not in d: return None
        d = d[k]
    return d


def payload_date(p):
    """(date, field) of one payload file or folder"""
    if p.is_dir():
        idx = p / "_index.json"
        if idx.exists():
            try:
                v = _get(json.loads(idx.read_text(encoding="utf-8")), "session")
                if v: return DATE_RE.search(str(v)).group(1), "_index.json session"
            except (ValueError, AttributeError): pass
        names = [DATE_RE.search(f.name) for f in p.iterdir()]
        ds = sorted(m.group(1) for m in names if m)
        if ds: return ds[-1], "newest date in a file name"
        best, how = None, None
        for f in sorted(p.glob("*.json")):
            try: d = json.loads(f.read_text(encoding="utf-8"))
            except ValueError: continue
            if not isinstance(d, dict): continue
            v, k = (d.get("asof"), "asof") if d.get("asof") else ((d.get("d") or [None])[-1], "series dates (d)") if isinstance(d.get("d"), list) else (None, None)
            m = DATE_RE.search(str(v)) if v else None
            if m and (best is None or m.group(1) > best): best, how = m.group(1), k
        return (best, f"newest {how} in its files") if best else (None, "none")
    try: d = json.loads(p.read_text(encoding="utf-8"))
    except ValueError: return None, "unreadable"
    if p.name == "findings.json":
        s = _get(d, "_meta.sessions") or {}
        if isinstance(s, dict) and s: return max(str(v) for v in s.values()), "_meta.sessions (newest)"
    for f in PAYLOAD_FIELDS:
        v = _get(d, f)
        if v:
            m = DATE_RE.search(str(v))
            if m: return m.group(1), f
    led = _get(d, "_meta.ledgers")                      # a reader of several ledgers (paper_read_cohorts.json): its newest ledger session
    if isinstance(led, dict):
        ds = [DATE_RE.search(str(v.get("session"))) for v in led.values() if isinstance(v, dict) and v.get("session")]
        ds = sorted(m.group(1) for m in ds if m)
        if ds: return ds[-1], "_meta.ledgers.*.session (newest)"
    return None, "none"


def build_data_dates(c, t, new_names, read_new=False):
    P = c.P; session = str(P.dates[t])
    fr = json.loads((PUB / "freshness.json").read_text(encoding="utf-8")) if (PUB / "freshness.json").exists() else {}
    fd = json.loads((PUB / "findings.json").read_text(encoding="utf-8")) if (PUB / "findings.json").exists() else {}
    st = (fd.get("_meta") or {}).get("sessions") or {}
    files, fields = {}, {}
    for p in sorted(PUB.iterdir(), key=lambda p: p.name):
        name = p.name + ("/" if p.is_dir() else "")
        if p.name in new_names or p.name == "data_dates.json": continue
        dt, fld = payload_date(p); files[name] = dt; fields[name] = fld
    for n in new_names:                                  # written in this run (dated by it), or, with read_new, dated from inside the file on disk
        files[n], fields[n] = payload_date(PUB / n) if read_new and (PUB / n).exists() else (session, "_meta.session")
    files["data_dates.json"] = session; fields["data_dates.json"] = "prices"
    feeds = {k: feed_last(k, v) for k, v in FEED_FIELDS.items()}
    filings = {k: feeds[k] for k in ("ep_earnings_merged", "announcements", "deals", "deals_short", "insider", "shareholding", "sast", "fo_oi", "fo_ban", "participant_oi", "results_backfill")}
    return {"_meta": {"session": session, "built_utc": None, "source": "the NSE daily files (prices) plus the date inside every other file named here", "built_by": "web/tools/build_cloud_daily.py",
                      "definitions": {"prices": "newest session in the NSE daily files of the cloud copy",
                                      "studies": "newest session among findings.json _meta.sessions (the replay studies)",
                                      "nightly": "freshness.json 'expected': the session of the last local nightly run; the masthead shows this date (web/src/lib/honesty.ts mastDate reads F.expected)",
                                      "index_feed": "last date in design/data/feeds/index_history.jsonl (the Nifty indices the mood router reads)",
                                      "filings": "last date in each filings feed under design/data/feeds (field per feed in feed_fields)",
                                      "files": "data date of every file or folder under web/public/data, read from inside it (field in files_field)"},
                      "what_this_is_not": "Not a freshness check of the screens: it lists dates; a screen decides what to say about them.", "feed_fields": FEED_FIELDS},
            "prices": session, "studies": max((str(v) for v in st.values()), default=None),
            "nightly": fr.get("expected"), "nightly_field": "web/public/data/freshness.json expected",
            "index_feed": feeds["index_history"], "other_feeds": {k: feeds[k] for k in ("india_vix", "fiidii_cash", "price_bands", "fno_symbols", "corp_actions")},
            "filings": filings, "files": files, "files_field": fields}


# ---------------------------------------------------------------- build and write
NAMES = ["cloud_market.json", "cloud_movers.json", "cloud_groups.json", "cloud_buyers.json", "cloud_listings.json"]


def build_all(c, t, raw=None, with_dates=True):
    poly, _ = poly_lookup(str(c.P.dates[t]))
    out = {"cloud_market.json": build_market(c, t), "cloud_movers.json": build_movers(c, t, poly), "cloud_groups.json": build_groups(c, t),
           "cloud_buyers.json": build_buyers(c, t, poly), "cloud_listings.json": build_listings(c, t, poly, raw)}
    if with_dates: out["data_dates.json"] = build_data_dates(c, t, NAMES)
    return out


def dumps(d, built_utc):
    d["_meta"]["built_utc"] = built_utc
    return json.dumps(d, separators=(",", ":"), ensure_ascii=False, sort_keys=False)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--out-dir", default=str(PUB))
    ap.add_argument("--dates-only", action="store_true", help="rewrite data_dates.json only (after another builder adds or refreshes a payload)"); a = ap.parse_args()
    out_dir = Path(a.out_dir); out_dir.mkdir(parents=True, exist_ok=True)
    P = load_panel_chainfix(); t = P.T - 1
    if a.dates_only:
        import types
        res = {"data_dates.json": build_data_dates(types.SimpleNamespace(P=P), t, NAMES, read_new=True)}   # the cloud_* files too are dated from inside them
        txt = dumps(res["data_dates.json"], datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%MZ")); (out_dir / "data_dates.json").write_text(txt, encoding="utf-8")
        print(f"data_dates.json: {len(res['data_dates.json']['files'])} files, prices {res['data_dates.json']['prices']}"); return
    c = context(P)
    res = build_all(c, t)
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%MZ")
    for n, d in res.items():
        txt = dumps(d, now); (out_dir / n).write_text(txt, encoding="utf-8")
        print(f"{n}: {len(txt.encode()) / 1e6:.3f} MB")
    m = res["cloud_market.json"]["today"]
    print(f"cloud daily {P.dates[t]}: market {m['state']} breadth {m['breadth_50d_pct']} (run {m['run']['sessions']}), explosive {m['explosive_days']}")


if __name__ == "__main__":
    main()
