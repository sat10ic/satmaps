#!/usr/bin/env python3
"""Stock axes (15 Nov 2026): the DATA side of eight build-graph nodes, one file for the screens to read.
For the latest session in the NSE daily-file store, using nothing after its close, per liquid stock:

  SETUP_RS_VELOCITY         rs_change_20d: strength percentile tonight minus 20 sessions ago, and a rising / flat / fading word
  STOP_TRUST_BAND           how often the engine's LOW3 stop (with its floor / ceiling) was hit within 3 sessions over the stock's last
                            120 sessions, against the same rate across liquid stocks; plus ONE market reading for the night
  CARD_UP_DOWN_BASE_LABEL   UP_BASE / DOWN_BASE from weekly bars (tools/research/alpha/r3d_axes.detect_weekly_base, imported)
  GARCH_VOL_AXIS            GARCH(1,1) conditional sigma (package `arch`), its percentile in the stock's own last 250 sessions, a word
  PRESENCE_DVWAP120         120-session delivery-weighted average cost, distance of the close from it, the node's zone flag
  STOCK_STATE_VECTOR_L0_L7  L0-L7 with L4 = the stock's OWN group tonight, and one backdrop sentence; stale layers keep their data date
  SIZING_PROFILE_NAMES      the spec's profile names as aliases, the 25% notional cap and the 5%-of-volume cap, applied to the engine's plans
and a MARKET block: REGIME_TRANSITION_TABLE (next-session and 5-session-ahead transitions of the engine's market state, run lengths).

Every value is DESCRIPTIVE. None is a tested edge; none carries a tier. Research output, not a recommendation to trade.
Loader: web/tools/panel_fixed.load_panel (adjusted chain carried across missing sessions; was chain_fix_rerun.load_panel_chainfix, same code). Frozen cores are imported,
never edited. Writes web/public/data/stock_axes.json.
Usage: BHAV=<folder of NSE daily files> python3 web/tools/build_stock_axes.py
"""
import json, math, os, sys, warnings
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; SAT = H.parent.parent
sys.path.insert(0, str(H)); sys.path.insert(0, str(SAT / "tools" / "research"))
from stalk_core import score_day, rank_pct, PUB, DATA, ROOT
import asym_core as A
import poly_core as PC
import special_sessions as SS
from panel_fixed import load_panel as load_panel_chainfix, PRICE_LOADER   # the corrected loader, promoted to web/tools/panel_fixed.py (15 Nov 2026); same function as chain_fix_rerun.load_panel_chainfix
from alpha.r3d_axes import weekly_axis_at
warnings.simplefilter("ignore", RuntimeWarning)

OUT = PUB / "stock_axes.json"
F_SETUPS, F_MSTATE, F_POLY, F_RISK = PUB / "setups.json", PUB / "market_state.json", PUB / "poly_read.json", SAT / "config" / "risk.json"
F_MEMBER, F_SLICE = PUB / "member_history.json", PUB / "today_slice.json"
SIZE_LIMIT = 2 * 1024 * 1024
NOT_ADVICE = "Research output. Not a recommendation to trade."

# ---------------------------------------------------------------- fixed constants (each one is a rule, stated in _meta.rules)
THIN_N = 20                       # REGIME_TRANSITION: a cell with fewer observations is marked thin
AHEAD = 5                         # REGIME_TRANSITION: the second horizon (sessions)
RS_LAG, RS_CUT = 20, 10.0         # RS velocity: lag (sessions) and the +/- cut in percentile points
ST_WIN, ST_HOLD, ST_MIN_N = 120, 3, 40    # STOP_TRUST: window of entry sessions, hold (sessions), fewest scored entries for a word
ST_MKT_WIN = 20                   # STOP_TRUST market reading: last 20 entry sessions (about a month)
ST_MKT_MIN_HIST = 60              # fewest past 20-session readings before the market word is given
TERC = (1 / 3, 2 / 3)             # fixed tercile cuts (percentile of the comparison)
G_MIN, G_HIST, G_CUTS = 250, 250, (20.0, 80.0)  # GARCH: fewest returns, own-history window, percentile cuts compressed / expanded
DV_WIN, DV_MIN_OBS = 120, 20      # DVWAP120 window and fewest sessions with delivery (footprint.DVWAP_WINDOW / DVWAP_MIN_OBS)
DV_ZONE = (-5.0, 3.0)             # node flag: close -5%..+3% of the cost
DV_ATR_MAX, DV_DELIV_MIN, DV_TICKET_MIN = 0.70, 65.0, 1.0   # node flag: ATR10/ATR50 <= 0.70, delivery >= 65%, ticket size expanding (> 1.0x)
GROUP_MIN = 3                     # L4: fewest liquid members for a group reading
GROUP_LAG = 20                    # L4: group move window (sessions)
CAPITAL = 150000.0
NOTIONAL_CAP_PCT, ADV_CAP_PCT, ADV_WIN = 25.0, 5.0, 20

# spec v2.6 section 4.2 names -> the profile already in config/risk.json with the same risk per trade (owner decision taken on his behalf, 15 Nov)
SPEC_PROFILES = {
    "ULTRA_HIGH": {"alias_of": "ULTRA_HIGH", "risk_per_trade_pct": 2.0, "heat_pct": 12.0, "max_positions": 8, "role": "owner primary"},
    "STANDARD_1PCT": {"alias_of": "HIGH", "risk_per_trade_pct": 1.0, "heat_pct": 6.0, "max_positions": 6, "role": "comparison column"},
    "SHADOW_0_5PCT": {"alias_of": "BALANCED", "risk_per_trade_pct": 0.5, "heat_pct": 5.0, "max_positions": 10, "role": "comparison column (shadow, not selectable)"},
}
PROFILE_ORDER = ("ULTRA_HIGH", "STANDARD_1PCT", "SHADOW_0_5PCT")
FRICTION_PCT = 0.45               # spec round-trip friction per profile (design/explainer/src/13_ch13.md:60); the engine's plans use 0.40

RULES = {
    "REGIME_TRANSITION_v1": f"market state per session = the engine's rule (stalk_core.score_day): share of liquid stocks closing above their 50-session average, {PC.BREADTH_RISING:g}%+ rising, {PC.BREADTH_FALLING:g}% or less falling, else choppy. Transition counts over consecutive scored sessions (next session) and over pairs {AHEAD} sessions apart. A cell with fewer than {THIN_N} observations is marked thin. Run lengths: completed runs only (the first run, cut by the start of the store, and tonight's unfinished run are left out).",
    "RS_VELOCITY_v1": f"rs_change_20d = strength percentile tonight minus strength percentile {RS_LAG} sessions ago (strength = percentile of the 63-session move among liquid stocks that session, stalk_core rs). +{RS_CUT:g} points or more = rising, -{RS_CUT:g} or less = fading, else flat; null when the stock was not liquid {RS_LAG} sessions ago.",
    "STOP_TRUST_STOCK_v1": f"for each of the stock's last {ST_WIN} entry sessions whose next {ST_HOLD} sessions are known: entry = that close, stop = lowest low of that session and the 2 before (LOW3), widened to 0.5 normal days when tighter, session skipped when wider than 2.5 normal days (asym_core.apply_bounds, as poly_read plans). Hit = any low in the next {ST_HOLD} sessions at or under the stop. Rate = hits / entries (needs {ST_MIN_N}+ entries). Word from the stock's percentile among liquid stocks tonight (share at or under its rate, so equal rates share a word), fixed terciles: lowest third 'holds usually', middle third 'coin-flip', top third 'gets hit often'. The word is RELATIVE to other liquid stocks tonight: each word holds about a third of them every night by construction (ties can move a few), whatever the market does, so show the absolute hit rate (hit_within_3_pct) beside it.",
    "STOP_TRUST_MARKET_v1": f"the same hit test over all liquid stocks (liquid on the entry session) for the last {ST_MKT_WIN} entry sessions whose {ST_HOLD}-session outcome is known; compared with every earlier {ST_MKT_WIN}-session reading in the store (as-of tonight). Lowest third 'stops holding better than usual', middle third 'about usual', top third 'stops getting hit more than usual' (needs {ST_MKT_MIN_HIST}+ earlier readings).",
    "BASE_LABEL_v1": "weekly bars (Monday-Friday) built from the stock's adjusted daily bars up to tonight; tools/research/alpha/r3d_axes.weekly_axis_at / detect_weekly_base (AR_R3D): confirmed weekly pivot highs (one week each side), a base = 3+ weeks after the pivot and 8%+ deep, ending at the first weekly close above the pivot; the current base is compared with the last completed one by box midpoint. UP_BASE = current midpoint at or above the prior one; else DOWN_BASE (HIGH_SUPPLY when the drop's weekly volume is 1.5x+ the prior base's and the base is 20%+ deep, else REPAIRING).",
    "GARCH_VOL_v1": f"GARCH(1,1), constant mean, normal errors (package arch, arch_model(..., vol='GARCH', p=1, q=1), rescale off), fitted on the stock's daily log returns in % up to tonight (corporate-action days dropped). sigma = the one-session-ahead conditional sigma after tonight's close. Percentile = share of the stock's own last {G_HIST} in-sample conditional sigmas at or under it. Under {G_CUTS[0]:g} = compressed, {G_CUTS[1]:g} or more = expanded, else normal. Fewer than {G_MIN} returns = too_short.",
    "DVWAP120_v1": f"dvwap120 = sum(delivered quantity x average price) / sum(delivered quantity) over the last {DV_WIN} sessions with a delivered quantity (special-session volume excluded, as footprint.dvwap120_at), both adjusted for corporate actions with the corrected loader's factors; needs {DV_MIN_OBS}+ sessions. Distance = close / dvwap120 - 1 in %, and that % divided by the normal day.",
    "DVWAP120_ZONE_v1": f"flag (node PRESENCE_DVWAP120, doc v2 sec 9.3) when ALL hold tonight: close {DV_ZONE[0]:g}%..+{DV_ZONE[1]:g}% of dvwap120; ATR10 / ATR50 <= {DV_ATR_MAX:g} (true ranges on adjusted bars); delivery % (delivered / traded quantity) >= {DV_DELIV_MIN:g}; ticket size expanding = median rupees per trade of the last 5 sessions over the 55 before (explosion_core ticket_x) > {DV_TICKET_MIN:g}. Registered UNTESTED.",
    "GROUP_STATE_v1": f"L4 = the stock's own group tonight: its theme (setups.json th, the map poly_read uses), or its industry when the theme has fewer than {GROUP_MIN} liquid members. Group move = median {GROUP_LAG}-session move of its liquid members; groups with {GROUP_MIN}+ members ranked by it (1 = strongest); top third leading, bottom third lagging, else middle.",
    "SIZING_v1": f"per profile: shares = floor(min(capital x risk% / (entry - stop), capital x {NOTIONAL_CAP_PCT:g}% / entry, {ADV_CAP_PCT:g}% x average daily volume of the last {ADV_WIN} sessions)) on Rs {CAPITAL:,.0f}; entry and stop = the engine's plan in poly_read.json (same session only). binding = which of the three set the size.",
}


def _f(x, n=4):
    if x is None: return None
    try: x = float(x)
    except (TypeError, ValueError): return None
    return round(x, n) if math.isfinite(x) else None


def _j(path):
    try: return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError): return None


# ---------------------------------------------------------------- inputs besides the daily files
def load_inputs():
    st = _j(F_SETUPS) or {}; ms = _j(F_MSTATE) or {}; poly = _j(F_POLY) or {}; risk = _j(F_RISK) or {}; mem = _j(F_MEMBER) or {}
    sl = _j(F_SLICE) or {}
    stocks = st.get("stocks") or {}
    bd = {s: (v.get("backdrop") or {}) for s, v in stocks.items()}
    # group membership: today_slice.json rows (sub = theme, ind = industry; 2,600+ names), else setups.json th / ind (1,118 names)
    th = {s: v.get("th") for s, v in stocks.items() if v.get("th")}; ind = {s: v.get("ind") for s, v in stocks.items() if v.get("ind")}
    for r in sl.get("rows") or []:
        if r.get("s"):
            if r.get("sub"): th[r["s"]] = r["sub"]
            if r.get("ind"): ind[r["s"]] = r["ind"]
    plans = {}
    if poly.get("rows"):
        for r in poly["rows"]:
            plans[r["sym"]] = r.get("plan") or {}
    return {"setups_session": (st.get("_meta") or {}).get("as_of") or st.get("session"), "backdrop": bd, "ind": ind, "th": th, "slice_session": sl.get("session"),
            "mstate_session": ms.get("session"), "mbackdrop": ms.get("backdrop") or {},
            "poly_session": (poly.get("_meta") or {}).get("session"), "plans": plans, "risk_profiles": risk.get("profiles") or {},
            "member_session": mem.get("session")}


# ---------------------------------------------------------------- panel helpers (session u uses rows <= u only)
def liq_at(P, u):
    """stalk_core.score_day's liquid mask on session u (same four clauses)"""
    w20 = slice(u - 19, u + 1)
    return (np.nanmedian(P.TO[w20], axis=0) >= 500) & (np.isfinite(P.C[w20]).sum(axis=0) >= 15) & np.isfinite(P.AC[u]) & np.isfinite(P.AC[u - 62])


def breadth_at(P, u, liq):
    ma50 = np.nanmean(P.AC[u - 49:u + 1], axis=0)
    return 100 * np.nanmean((P.AC[u] > ma50)[liq])


def adr_at(P, u):
    return np.nanmean(P.rng[u - 19:u + 1], axis=0)


def cache(P, t):
    """per-session arrays up to t, cached on the panel: liquid mask, breadth, state, adr, liquid stocks minus cash-like funds (asym_core.fund_like, as-of u)"""
    c = getattr(P, "_AXC", None)
    if c is None: c = P._AXC = {}
    for u in range(20, t + 1):
        if u in c: continue
        adr = adr_at(P, u)
        if u >= 62:
            liq = liq_at(P, u); b = breadth_at(P, u, liq) if liq.sum() >= 100 else np.nan
            c[u] = (liq, b, PC.classify_state(b) if np.isfinite(b) else None, adr, liq & ~A.fund_like(P, u))
        else:
            c[u] = (None, np.nan, None, adr, None)
    return c


# ---------------------------------------------------------------- REGIME_TRANSITION_TABLE
def transitions(states, lag):
    S = A.STATES; cnt = {a: {b: 0 for b in S} for a in S}
    for u in range(len(states) - lag):
        a, b = states[u], states[u + lag]
        if a in cnt and b in cnt[a]: cnt[a][b] += 1
    out = {}
    for a in S:
        n = sum(cnt[a].values())
        out[a] = {"from_count": n, "to": {b: {"count": cnt[a][b], "p": _f(cnt[a][b] / n, 4) if n else None, "thin": cnt[a][b] < THIN_N} for b in S}}
    return out


def run_lengths(states):
    runs = PC.runs_of(states)
    done = runs[1:-1]                                    # first run is cut by the store start, last is tonight's unfinished run
    out = {}
    for s in A.STATES:
        L = sorted(n for st, n in done if st == s)
        out[s] = {"runs": len(L), "median": _f(np.median(L), 1) if L else None, "q1": _f(np.percentile(L, 25), 1) if L else None,
                  "q3": _f(np.percentile(L, 75), 1) if L else None, "min": min(L) if L else None, "max": max(L) if L else None,
                  "lengths": L, "thin": len(L) < THIN_N}
    return runs, out


def market_block(P, t, C_):
    seq = [C_[u][2] for u in range(62, t + 1)]
    if any(s is None for s in seq):
        bad = [str(P.dates[62 + k]) for k, s in enumerate(seq) if s is None]
    else:
        bad = []
    nxt, ahead = transitions(seq, 1), transitions(seq, AHEAD)
    runs, rl = run_lengths(seq)
    cur, n = runs[-1]
    past = [m for s, m in runs[1:-1] if s == cur]
    reached = [m for m in past if m >= n]; longer = [m for m in reached if m > n]
    med = rl.get(cur, {}).get("median")
    p1 = (nxt.get(cur) or {}).get("to", {}).get(cur, {}); p5 = (ahead.get(cur) or {}).get("to", {}).get(cur, {})
    sent = (f"The market has been {cur} for {n} session{'s' if n != 1 else ''}; past {cur} runs lasted a median {med:g} sessions "
            f"({rl[cur]['runs']} completed runs). Of the {len(reached)} past {cur} runs that reached {n} sessions, {len(longer)} went on longer. "
            f"After a {cur} session the next one was {cur} {100 * p1['p']:.0f}% of the time ({p1['count']} of {nxt[cur]['from_count']}); "
            f"{AHEAD} sessions later it was {cur} {100 * p5['p']:.0f}% of the time ({p5['count']} of {ahead[cur]['from_count']}).") if cur in rl and med is not None and p1.get("p") is not None and p5.get("p") is not None else None
    return {"session": str(P.dates[t]), "state": cur, "breadth_pct_above_50d_average": _f(C_[t][1], 2), "liquid_stocks": int(C_[t][0].sum()),
            "sessions_scored": len(seq), "scored_from": str(P.dates[62]), "unscored_sessions": bad,
            "next_session": nxt, f"ahead_{AHEAD}_sessions": ahead, "run_lengths": rl,
            "current_run": {"state": cur, "sessions": n, "median_past_run": med, "past_runs_that_reached_this_length": len(reached), "of_those_went_longer": len(longer)},
            "previous_runs": [{"state": s, "sessions": m} for s, m in runs[:-1][-6:]], "sentence": sent, "rule": "REGIME_TRANSITION_v1",
            "thin_rule": f"a cell under {THIN_N} observations is thin: read its share as a rough count, not a rate"}


# ---------------------------------------------------------------- STOP_TRUST (hit test on every session; outcome window inside <= t)
def raw_scale(P, t):
    """adjusted OHLC rescaled to each stock's raw price on its last print at or before t, rounded to 4 dp. The adjusted chain of a full store
    and of a store cut at t differ by a constant factor per stock (float noise only); rounding on tonight's raw scale removes that noise, so
    equality tests (a low touching a stop, a weekly close at a pivot) give the same answer in both stores."""
    c = getattr(P, "_RAWS", None)
    if c is not None and c[0] == t: return c[1]
    K = np.full(P.N, np.nan)
    for u in range(t + 1):
        ok = np.isfinite(P.C[u]) & np.isfinite(P.AC[u]); K[ok] = P.C[u, ok] / P.AC[u, ok]
    R = {"K": K, "AC": np.round(P.AC[:t + 1] * K, 4), "AH": np.round(P.AH[:t + 1] * K, 4), "AL": np.round(P.AL[:t + 1] * K, 4)}
    P._RAWS = (t, R)
    return R


def stop_hits(P, t, C_):
    """HIT, VAL arrays over sessions s = 0..t-ST_HOLD (rows) x stocks; s uses bars s-2..s for the stop and s+1..s+3 for the outcome"""
    T_, N = t + 1, P.N; R = raw_scale(P, t); AC, AL = R["AC"], R["AL"]
    HIT = np.zeros((T_, N), bool); VAL = np.zeros((T_, N), bool)
    for s in range(22, t - ST_HOLD + 1):
        e = AC[s]; st0 = np.nanmin(AL[s - 2:s + 1], axis=0); adr = C_[s][3]
        st, wid, tw, under = A.apply_bounds(e, st0, adr); st = np.round(st, 4)
        fut = AL[s + 1:s + 1 + ST_HOLD]; anyf = np.isfinite(fut).any(axis=0)
        lo = np.where(anyf, np.nanmin(np.where(np.isfinite(fut), fut, np.inf), axis=0), np.nan)
        v = np.isfinite(e) & np.isfinite(st) & np.isfinite(adr) & (adr > 0) & ~tw & anyf
        VAL[s] = v; HIT[s] = v & (lo <= st)
    return HIT, VAL


def stop_trust_rows(P, t, HIT, VAL, liq):
    lo = max(22, t - ST_HOLD - ST_WIN + 1); w = slice(lo, t - ST_HOLD + 1)
    n = VAL[w].sum(axis=0); h = HIT[w].sum(axis=0)
    rate = np.where(n > 0, h / np.maximum(n, 1), np.nan)
    okm = liq & (n >= ST_MIN_N)
    # fraction in (0, 1]: share of eligible stocks with a rate at or under this one, so equal rates share one percentile and one word
    # (audit 15 Nov: rank_pct broke ties by panel order and gave 4 stocks with the same rate as another a different word)
    pct = np.full(P.N, np.nan); v = rate[okm]
    if v.size: pct[okm] = np.searchsorted(np.sort(v), v, side="right") / v.size
    med = float(np.median(rate[okm])) if okm.any() else np.nan
    return n, h, rate, pct, med, okm, (str(P.dates[lo]), str(P.dates[t - ST_HOLD]))


def stop_trust_market(P, t, HIT, VAL, C_):
    vals = []
    first_e = 62 + ST_MKT_WIN - 1
    for e in range(first_e, t - ST_HOLD + 1):
        hs = ns = 0
        for s in range(e - ST_MKT_WIN + 1, e + 1):
            lq = C_[s][4]
            ns += int((VAL[s] & lq).sum()); hs += int((HIT[s] & lq).sum())
        vals.append((e, hs, ns))
    if not vals: return None
    e, hs, ns = vals[-1]; rate = hs / ns if ns else np.nan
    hist = np.array([h / n for _, h, n in vals[:-1] if n], float)
    allh = sum(h for _, h, _ in vals); alln = sum(n for _, _, n in vals)
    pct = float((hist <= rate).mean()) if hist.size else None
    word = None
    if hist.size >= ST_MKT_MIN_HIST and pct is not None:
        word = "stops holding better than usual" if pct < TERC[0] else ("about usual" if pct < TERC[1] else "stops getting hit more than usual")
    return {"rule": "STOP_TRUST_MARKET_v1", "word": word, "entry_sessions": [str(P.dates[e - ST_MKT_WIN + 1]), str(P.dates[e])],
            "hit_within_3_pct": _f(100 * rate, 2), "entries": ns, "hits": hs,
            "normal": {"median_of_past_readings_pct": _f(100 * np.median(hist), 2) if hist.size else None,
                       "q1_pct": _f(100 * np.percentile(hist, 25), 2) if hist.size else None, "q3_pct": _f(100 * np.percentile(hist, 75), 2) if hist.size else None,
                       "past_readings": int(hist.size), "pooled_all_sessions_pct": _f(100 * allh / alln, 2) if alln else None},
            "percentile_vs_past": _f(100 * pct, 1) if pct is not None else None,
            "honest_note": "This describes how ordinary day-to-day noise has treated a tight stop lately. It is not a tested edge: the audited studies found that tight stops lose (design/research/ASYMMETRIC_EDGE_STUDIES_2026-11-14.md)."}


# ---------------------------------------------------------------- GARCH
def garch_fit(r):
    """r: daily % log returns, oldest first. Returns dict(sigma, cond (array), omega, alpha, beta, mu, converged) or raises."""
    from arch import arch_model
    am = arch_model(r, mean="Constant", vol="GARCH", p=1, q=1, dist="normal", rescale=False)
    res = am.fit(disp="off", show_warning=False)
    pr = res.params; f = res.forecast(horizon=1, reindex=False).variance.values[-1, 0]
    return {"sigma": float(np.sqrt(f)), "cond": np.asarray(res.conditional_volatility, float), "mu": float(pr["mu"]), "omega": float(pr["omega"]),
            "alpha": float(pr["alpha[1]"]), "beta": float(pr["beta[1]"]), "converged": int(res.convergence_flag) == 0}


def garch_row(P, t, j):
    ac = P.AC[:t + 1, j]; ca = P.CA[:t + 1, j]
    idx = np.where(np.isfinite(ac))[0]
    if idx.size < 2: return {"status": "too_short", "n_returns": 0}
    lr = np.diff(np.log(ac[idx])) * 100; keep = ~ca[idx[1:]]
    r = np.round(lr[keep & np.isfinite(lr)], 6)      # rounded so a full store and a store cut at t feed the optimizer the same numbers
    if r.size < G_MIN: return {"status": "too_short", "n_returns": int(r.size)}
    try: g = garch_fit(r)
    except ImportError: return {"status": "not_computed", "reason": "package arch not installed (pip install arch)", "n_returns": int(r.size)}
    except Exception as e: return {"status": "fit_failed", "reason": str(e)[:80], "n_returns": int(r.size)}
    if not (g["converged"] and math.isfinite(g["sigma"])): return {"status": "fit_failed", "reason": "optimizer did not converge", "n_returns": int(r.size)}
    hist = g["cond"][-G_HIST:]; pct = 100 * float((hist <= g["sigma"]).mean())
    word = "compressed" if pct < G_CUTS[0] else ("expanded" if pct >= G_CUTS[1] else "normal")
    return {"status": "ok", "sigma_pct": _f(g["sigma"], 3), "pctile_own_250": _f(pct, 1), "word": word, "n_returns": int(r.size),
            "mu": _f(g["mu"], 4), "omega": _f(g["omega"], 5), "alpha": _f(g["alpha"], 4), "beta": _f(g["beta"], 4), "persistence": _f(g["alpha"] + g["beta"], 4),
            "median_sigma_own_250": _f(np.median(hist), 3)}


# ---------------------------------------------------------------- weekly base
def base_row(P, t, j, F):
    R = raw_scale(P, t); AC, AH, AL = R["AC"][:, j], R["AH"][:, j], R["AL"][:, j]
    idx = np.where(np.isfinite(AC) & np.isfinite(AH) & np.isfinite(AL))[0]
    if idx.size < 25: return {"label": None, "reason": "fewer than 25 sessions of bars"}
    vol = np.round(P.V[idx, j] / (F[idx, j] * R["K"][j]), 1)          # shares on tonight's raw scale
    rec = {"i": idx, "adj_high": AH[idx], "adj_low": AL[idx], "adj_close": AC[idx], "adj_volume": vol}
    o = weekly_axis_at(rec, np.asarray(P.dates), idx.size - 1)
    lab = o.get("base_vs_prior_weekly_base")
    if lab in (None, "NOT-COVERED"):
        return {"label": None, "reason": o.get("base_vs_prior_weekly_base_reason") or "not covered"}
    top = "UP_BASE" if lab == "UP_BASE" else "DOWN_BASE"
    dr = o.get("base_duration_ratio"); vr = o.get("prior_base_drop_volume_ratio")
    return {"label": top, "detail": lab, "duration_ratio": _f(dr, 3), "drop_volume_ratio": _f(vr, 3) if isinstance(vr, (int, float)) else None,
            "failed_pivot_cuts": o.get("failed_pivot_cuts_in_base") if isinstance(o.get("failed_pivot_cuts_in_base"), (int, np.integer)) else None}


# ---------------------------------------------------------------- DVWAP120
def special_mask(P):
    m = getattr(P, "_SPEC", None)
    if m is None: m = P._SPEC = np.array(SS.volume_excluded([str(d) for d in P.dates]), bool)
    return m


def dvwap_row(P, t, j, F, adr):
    spec = special_mask(P); lo = max(0, t - DV_WIN + 1)
    num = den = 0.0; obs = 0
    for s in range(lo, t + 1):
        dq = P.DQ[s, j]
        if spec[s] or not np.isfinite(dq) or dq < 0 or not np.isfinite(F[s, j]): continue
        av = P.AV[s, j]
        v = av * F[s, j] if (np.isfinite(av) and av > 0) else (P.AH[s, j] + P.AL[s, j] + P.AC[s, j]) / 3
        if not np.isfinite(v) or v <= 0: continue
        q = dq / F[s, j]; num += q * v; den += q; obs += 1
    out = {"obs": obs}
    if obs < DV_MIN_OBS or den <= 0:
        out.update(value=None, reason=f"fewer than {DV_MIN_OBS} sessions with delivery"); return out
    dv = num / den; to_raw = P.C[t, j] / P.AC[t, j]
    cv = (P.AC[t, j] / dv - 1) * 100
    # ATR10 / ATR50 on adjusted bars (previous session's adjusted close)
    tr = np.full(t + 1, np.nan)
    for s in range(max(1, t - 49), t + 1):
        h, l, pc = P.AH[s, j], P.AL[s, j], P.AC[s - 1, j]
        if np.isfinite(h) and np.isfinite(l) and np.isfinite(pc): tr[s] = max(h - l, abs(h - pc), abs(l - pc))
    t10, t50 = tr[t - 9:t + 1], tr[t - 49:t + 1]
    atr = (np.nanmean(t10) / np.nanmean(t50)) if (np.isfinite(t10).sum() >= 8 and np.isfinite(t50).sum() >= 40) else np.nan
    dp = 100 * P.DQ[t, j] / P.V[t, j] if (np.isfinite(P.DQ[t, j]) and np.isfinite(P.V[t, j]) and P.V[t, j] > 0) else np.nan
    tk = P.TO[:t + 1, j] * 1e5 / P.NT[:t + 1, j]
    tx = np.nanmedian(tk[t - 4:t + 1]) / np.nanmedian(tk[t - 59:t - 4]) if t >= 59 else np.nan
    cond = {"zone": bool(DV_ZONE[0] <= cv <= DV_ZONE[1]), "atr": bool(np.isfinite(atr) and atr <= DV_ATR_MAX),
            "deliv": bool(np.isfinite(dp) and dp >= DV_DELIV_MIN), "ticket": bool(np.isfinite(tx) and tx > DV_TICKET_MIN)}
    known = np.isfinite(atr) and np.isfinite(dp) and np.isfinite(tx)
    out.update(value=_f(dv * to_raw, 2), close_vs_pct=_f(cv, 2), close_vs_normal_days=_f(cv / adr, 2) if np.isfinite(adr) and adr > 0 else None,
               atr10_atr50=_f(atr, 3), delivery_pct_today=_f(dp, 1), ticket_x=_f(tx, 3), conditions=cond,
               flag=bool(all(cond.values())) if known or not cond["zone"] else None)
    return out


# ---------------------------------------------------------------- L4 groups
def groups(P, t, liq, th, ind):
    mv = (P.AC[t] / P.AC[t - GROUP_LAG] - 1) * 100
    ma50 = np.nanmean(P.AC[t - 49:t + 1], axis=0); above = P.AC[t] > ma50
    def table(keyf):
        g = {}
        for j in np.where(liq & np.isfinite(mv))[0]:
            k = keyf(P.syms[j])
            if k and k != "?": g.setdefault(k, []).append(j)
        rows = {k: {"members": len(js), "move_20d_median_pct": float(np.median(mv[js])), "above_50d_pct": 100 * float(above[js].mean())} for k, js in g.items() if len(js) >= GROUP_MIN}
        order = sorted(rows, key=lambda k: (-rows[k]["move_20d_median_pct"], k)); n = len(order)
        for r_, k in enumerate(order, 1):
            rows[k]["rank"] = r_; rows[k]["of"] = n
            rows[k]["word"] = "leading" if r_ <= n / 3 else ("lagging" if r_ > 2 * n / 3 else "middle")
        return {k: {kk: (_f(vv, 2) if isinstance(vv, float) else vv) for kk, vv in v.items()} for k, v in rows.items()}
    return table(lambda s: th.get(s)), table(lambda s: ind.get(s))


# ---------------------------------------------------------------- sizing
def sizing_profiles(I):
    out = {}
    for name in PROFILE_ORDER:
        sp = SPEC_PROFILES[name]; ip = I["risk_profiles"].get(sp["alias_of"]) or {}
        internal = {k: ip.get(k) for k in ("risk_per_trade_pct", "heat_pct", "max_positions")}
        diff = [k for k in internal if internal[k] is not None and float(internal[k]) != float(sp[k])]
        out[name] = {"alias_of": sp["alias_of"], "role": sp["role"], "risk_per_trade_pct": sp["risk_per_trade_pct"], "heat_pct": sp["heat_pct"],
                     "max_positions": sp["max_positions"], "single_position_notional_cap_pct": NOTIONAL_CAP_PCT, "adv_cap_pct": ADV_CAP_PCT,
                     "friction_round_trip_pct": FRICTION_PCT, "config_risk_json_values": internal, "differs_from_config": diff}
        if diff:
            out[name]["spec_vs_config"] = ("uses the spec's numbers (v2.6 sec 4.2: " + ", ".join(f"{k} {sp[k]:g}" for k in diff) + "), not config/risk.json "
                                           + sp["alias_of"] + "'s (" + ", ".join(f"{k} {float(internal[k]):g}" for k in diff) + "); decision taken on the owner's behalf, 15 Nov 2026")
    return out


def size_one(entry, stop, adv, rpct):
    rr = entry - stop
    if not (rr > 0 and entry > 0): return None
    by_r = int(math.floor(CAPITAL * rpct / 100 / rr + 1e-9)); by_n = int(math.floor(CAPITAL * NOTIONAL_CAP_PCT / 100 / entry + 1e-9))
    by_a = int(math.floor(ADV_CAP_PCT / 100 * adv + 1e-9)) if np.isfinite(adv) else None
    c = {"risk": by_r, "notional_25pct": by_n}
    if by_a is not None: c["volume_5pct"] = by_a
    b = min(c, key=lambda k: (c[k], list(c).index(k))); sh = c[b]
    return [sh, round(sh * entry), round(sh * rr), b]


# ---------------------------------------------------------------- main compute
def compute(P, t, I):
    date = str(P.dates[t])
    S = score_day(P, t)
    C_ = cache(P, t)
    liq, breadth, state, adr, U = C_[t]
    checks = {}
    if S is not None:
        checks["state_matches_score_day"] = S["state"] == state
        checks["liquid_matches_score_day"] = bool((S["liq"] == liq).all())
    F = P.AC / P.C
    js = np.where(U)[0]
    # RS velocity
    rs_now = rank_pct(P.AC[t] / P.AC[t - 62] - 1, liq) * 100
    u = t - RS_LAG; liq_u = C_[u][0] if C_[u][0] is not None else np.zeros(P.N, bool)
    rs_then = rank_pct(P.AC[u] / P.AC[u - 62] - 1, liq_u) * 100 if u >= 62 else np.full(P.N, np.nan)
    if S is not None: checks["rs_matches_score_day"] = bool(np.allclose(np.nan_to_num(S["rs"][js], nan=-1), np.nan_to_num(rs_now[js], nan=-1)))
    # stop trust
    HIT, VAL = stop_hits(P, t, C_)
    sn, sh_, srate, spct, smed, sok, swin = stop_trust_rows(P, t, HIT, VAL, U)
    st_mkt = stop_trust_market(P, t, HIT, VAL, C_)
    mkt = market_block(P, t, C_)
    mkt["stop_trust"] = st_mkt
    themes, inds = groups(P, t, U, I["th"], I["ind"])
    mkt["groups"] = {"themes": themes, "industries": inds, "rule": "GROUP_STATE_v1"}
    # backdrop stale layers
    mb = I["mbackdrop"]; ms_date = I["mstate_session"]; su_date = I["setups_session"]
    l0d = (mb.get("L0") or {}).get("asof") or ms_date
    sess_poly = I["poly_session"] == date
    rows = {}
    for j in sorted(js, key=lambda j: P.syms[j]):
        sym = P.syms[j]; a = adr[j]
        # RS
        rc = rs_now[j] - rs_then[j] if np.isfinite(rs_then[j]) and np.isfinite(rs_now[j]) else np.nan
        rsw = None if not np.isfinite(rc) else ("rising" if rc >= RS_CUT else "fading" if rc <= -RS_CUT else "flat")
        rs = {"now": _f(rs_now[j], 1), "then": _f(rs_then[j], 1), "rs_change_20d": _f(rc, 1), "word": rsw}
        # stop trust
        if sok[j]:
            p = spct[j]; stw = "holds usually" if p <= TERC[0] else ("coin-flip" if p <= TERC[1] else "gets hit often")
        else: stw = None
        stt = {"hit_within_3_pct": _f(100 * srate[j], 1), "entries": int(sn[j]), "hits": int(sh_[j]), "liquid_median_pct": _f(100 * smed, 1),
               "vs_liquid_pts": _f(100 * (srate[j] - smed), 1), "pctile_among_liquid": _f(100 * spct[j], 1) if sok[j] else None, "word": stw}
        if not sok[j]: stt["reason"] = f"fewer than {ST_MIN_N} scored entries"
        # backdrop
        b = I["backdrop"].get(sym)
        th = I["th"].get(sym); gsrc, gname, grow = None, None, None
        if th and th != "?" and th in themes: gsrc, gname, grow = "theme", th, themes[th]
        elif I["ind"].get(sym) and I["ind"][sym] in inds: gsrc, gname, grow = "industry", I["ind"][sym], inds[I["ind"][sym]]
        lay = {"L0": (mb.get("L0") or {}).get("word"), "L1": (mb.get("L1") or {}).get("word"), "L2": (mb.get("L2") or {}).get("word"),
               "L3": state, "L4": f"{gname} {grow['word']}" if grow else None,
               "L5": (b or {}).get("L5"), "L6": (b or {}).get("L6"), "L7": (b or {}).get("L7")}
        miss = {}
        if not grow: miss["L4"] = f"no theme or industry with {GROUP_MIN}+ liquid members"
        if b is None: miss["L5-L7"] = f"not in setups.json ({su_date})"
        fresh = [f"Market {state} ({mkt['current_run']['sessions']} sessions)"]
        if grow: fresh.append(f"its group {gname} {grow['word']} ({grow['rank']} of {grow['of']}, {grow['move_20d_median_pct']:+.1f}% in 20 sessions)")
        old = [x for x in (f"yields {lay['L0'].replace('yields ', '')}" if lay["L0"] else None,
                           f"nerves {lay['L1']}" if lay["L1"] else None, lay["L2"],
                           f"foreign holding {lay['L5']}" if lay["L5"] else None,
                           f"pattern {lay['L6']}" if lay["L6"] else None,
                           f"IPO class {lay['L7']}" if lay["L7"] else None) if x]
        sentence = "; ".join(fresh) + "." + (f" Older readings ({_short(ms_date)}): " + ", ".join(old) + "." if old else "")
        bdrop = {"layers": lay, "group": {"name": gname, "kind": gsrc, "rank": grow["rank"], "of": grow["of"]} if grow else None, "sentence": sentence}
        if miss: bdrop["missing"] = miss
        # sizing
        sz = None
        pl = I["plans"].get(sym) if sess_poly else None
        if pl and pl.get("status") == "plan" and pl.get("reference_entry") and pl.get("stop"):
            e, s_ = float(pl["reference_entry"]), float(pl["stop"])
            spec = special_mask(P); w = [s for s in range(t - ADV_WIN + 1, t + 1) if not spec[s]]
            vv = np.array([P.V[s, j] * F[t, j] / F[s, j] for s in w], float)
            adv = float(np.nanmean(vv)) if np.isfinite(vv).sum() >= 10 else np.nan
            sz = {"entry": e, "stop": s_, "adv_shares_20": _f(adv, 0), "engine_plan_shares": pl.get("shares"),
                  "profiles": {n: size_one(e, s_, adv, SPEC_PROFILES[n]["risk_per_trade_pct"]) for n in PROFILE_ORDER}}
        rows[sym] = {"theme": th if th != "?" else None, "industry": I["ind"].get(sym), "close": _f(P.C[t, j], 2), "normal_day_pct": _f(a, 2),
                     "rs_velocity": rs, "stop_trust": stt, "garch": garch_row(P, t, j), "base": base_row(P, t, j, F),
                     "dvwap120": dvwap_row(P, t, j, F, a), "backdrop": bdrop, "sizing": sz}
    return {"session": date, "checks": checks, "market": mkt, "rows": rows, "stop_trust_window": swin}


def _short(d):
    try: return datetime.strptime(d, "%Y-%m-%d").strftime("%-d %b")
    except (TypeError, ValueError): return str(d)


def counts(rows):
    def c(f):
        out = {}
        for r in rows.values():
            k = f(r); out[str(k)] = out.get(str(k), 0) + 1
        return dict(sorted(out.items()))
    return {"rs_velocity": c(lambda r: r["rs_velocity"]["word"]), "stop_trust": c(lambda r: r["stop_trust"]["word"]),
            "garch": c(lambda r: r["garch"].get("word") or r["garch"]["status"]), "base": c(lambda r: r["base"]["label"]),
            "dvwap120_flag": c(lambda r: r["dvwap120"].get("flag")), "L4": c(lambda r: (r["backdrop"]["layers"]["L4"] or "none").split(" ")[-1]),
            "sizing_rows": sum(1 for r in rows.values() if r["sizing"])}


def build(P, t, I):
    R = compute(P, t, I)
    if not all(R["checks"].values()): raise SystemExit(f"self-check failed: {R['checks']}")
    meta = {
        "session": R["session"], "built_by": "web/tools/build_stock_axes.py", "tests": "web/tools/test_build_stock_axes.py",
        "built_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%MZ"), "uses_no_data_after": R["session"],
        "loader": "web/tools/panel_fixed.load_panel (was tools/research/chain_fix_rerun.load_panel_chainfix; same code)", "price_loader": PRICE_LOADER, "store": {"first": str(P.dates[0]), "last": str(P.dates[t]), "sessions": t + 1},
        "rows": "one per stock liquid tonight (stalk_core liquid rule: 20-session median turnover Rs 5 crore+, 15+ prints in 20, prices 62 sessions back) minus cash-like funds (asym_core.fund_like, as-of tonight). 'Liquid stocks' in every comparison means this set. poly_read also drops names on its whole-store fund-symbol screen, so a few index ETFs appear here and not there.",
        "row_count": len(R["rows"]), "checks": R["checks"], "counts": counts(R["rows"]),
        "descriptive_only": "Every value here is descriptive. None is a tested edge and none carries a tier. History ranks; forward paper is the judge.",
        "rules": RULES,
        "definitions": {
            "market.next_session / ahead_5_sessions": "for each state: how many scored sessions were in it (from_count), and how many of them were followed (next session, or 5 sessions later) by each state, with the share p and a thin mark",
            "market.run_lengths": "how many sessions in a row each state lasted, over completed runs: median, quartiles, min, max and every length",
            "market.current_run / sentence": "how long tonight's state has lasted and how that compares with its past runs, in plain words",
            "market.stop_trust": "one reading for the night: share of liquid-stock tight stops (LOW3) hit within 3 sessions over the last 20 entry sessions, against the store's own past readings",
            "market.groups": "tonight's group table behind L4: each theme / industry with 3+ liquid members, its median 20-session move, share above its 50-day average, rank and word",
            "rows.<sym>.rs_velocity": "strength percentile now and 20 sessions ago, the change, and its word",
            "rows.<sym>.stop_trust": "share of the stock's last 120 tight-stop entry sessions hit within 3 sessions (hit_within_3_pct, the absolute rate), the liquid-stock median, the stock's percentile among them and its word; the word is relative to other liquid stocks tonight (a third each by construction), so it is shown with the absolute rate beside it",
            "rows.<sym>.garch": "GARCH(1,1) sigma for the next session (% a day), its percentile in the stock's own last 250 sessions, the word, the fitted parameters; status too_short / fit_failed / not_computed with no word",
            "rows.<sym>.base": "UP_BASE or DOWN_BASE (detail: UP_BASE / DOWN_BASE_HIGH_SUPPLY / DOWN_BASE_REPAIRING) from weekly bars; null with a reason when no current and prior weekly base exist",
            "rows.<sym>.dvwap120": "delivery-weighted cost of the last 120 sessions on tonight's price scale, the close's distance from it in % and in normal days, the four zone conditions and the flag",
            "rows.<sym>.backdrop": "L0-L7 words (each layer's data date in _meta.layer_dates); L3 = tonight's engine market state (the older local router word is in _meta.layer_dates); L4 = the stock's own group tonight (group: name, theme or industry, rank of how many; numbers in market.groups); missing = why a layer is empty; one sentence, tonight's readings first",
            "rows.<sym>.dvwap120.conditions": "zone = close -5%..+3% of the cost; atr = ATR10/ATR50 <= 0.70; deliv = delivery % >= 65; ticket = ticket size expanding (> 1.0x)",
            "rows.<sym>.sizing": "the engine's plan entry and stop, 20-session average volume, the engine's own share count (1% risk, 25% cap), and per profile [shares, position rupees, risk rupees, binding cap]",
            "sizing_profiles": "the spec profile names, the profile in config/risk.json each one aliases, and the caps",
        },
        "sources": {"daily_files": f"NSE daily files (sec_bhavdata_full), {P.dates[0]} to {P.dates[t]}, folder $BHAV",
                    "setups.json": f"per-stock L5-L7 words and the loader's theme map (stalk_core), data date {I['setups_session']}",
                    "today_slice.json": f"group membership for L4 (sub = theme, ind = industry), data date {I['slice_session']}; setups.json th / ind fill names it lacks",
                    "market_state.json": f"L0-L3 market-level words, data date {I['mstate_session']} (L0's US 10Y observation {(I['mbackdrop'].get('L0') or {}).get('asof')})",
                    "poly_read.json": f"the engine's plan entry and stop, session {I['poly_session']} (sizing is given only when it is tonight's session)",
                    "config/risk.json": "profile numbers the aliases point to",
                    "member_history.json": f"read for its data date only ({I['member_session']}): it holds per-stock 1- and 5-session returns, not group membership, so group membership comes from today_slice.json (sub / ind)"},
        "layer_dates": {"L0": (I["mbackdrop"].get("L0") or {}).get("asof") or I["mstate_session"], "L1": I["mstate_session"], "L2": I["mstate_session"],
                        "L3": R["session"], "L3_router_word": {"word": (I["mbackdrop"].get("L3") or {}).get("word"), "data_date": I["mstate_session"]},
                        "L4": R["session"], "L4_membership": I["slice_session"], "L5": I["setups_session"], "L6": I["setups_session"], "L7": I["setups_session"]},
        "stale_inputs": {"L0": (I["mbackdrop"].get("L0") or {}).get("asof"), "L1": I["mstate_session"], "L2": I["mstate_session"], "L3_router_word": I["mstate_session"],
                         "L5": I["setups_session"], "L6": I["setups_session"], "L7": I["setups_session"], "group_membership_today_slice": I["slice_session"], "loader_theme_map_setups": I["setups_session"]},
        "notes": [
            f"REGIME_TRANSITION: the daily files start {P.dates[0]}, so the table rests on {R['market']['sessions_scored']} scored sessions (a state needs 63 sessions of history); the node's 2010 history (3,900 rows) needs the local store.",
            "GARCH_VOL_AXIS: the audited studies found that plain tightness LOWERS next-day big-move odds (design/research/ASYMMETRIC_EDGE_STUDIES_2026-11-14.md), so this axis is descriptive until tested. It is added to the list of candidate axes for a pre-registered test (not tested here).",
            "STOP_TRUST: this describes how ordinary noise treats a tight stop; it is not a tested edge, and the audited studies found that tight stops lose.",
            "CARD_UP_DOWN_BASE_LABEL: the repo definition (AR_R3D, r3d_axes) needs only weekly OHLC and volume, which the daily files give, so it is used unchanged; the difference is the history: about 100 weeks here (from Dec 2024), so a stock whose prior base is older than that gets no label.",
            "PRESENCE_DVWAP120: ATR10/ATR50 here uses adjusted bars (footprint.py's chip uses raw bars); the zone flag is the node's definition, not footprint's five chip states.",
            "SIZING: STANDARD_1PCT aliases HIGH (same 1% / 6% / 6); SHADOW_0_5PCT aliases BALANCED (same 0.5% risk; the spec's 5% heat and 10 positions differ from BALANCED's 4% and 6, and the spec numbers are shown). The engine's plans size at 1% risk and a 25% cap with no volume cap.",
            f"STOP_TRUST market reading: unlike the node's acceptance text (market_state.json, a local file), it is written here, in the cloud-built market block, as the reconcile proposed.",
        ],
        "candidate_axes_for_preregistered_test": ["GARCH_VOL_v1 word (compressed / normal / expanded)", "DVWAP120_ZONE_v1 flag", "STOP_TRUST_STOCK_v1 word", "RS_VELOCITY_v1 word", "BASE_LABEL_v1 label"],
        "not_a_recommendation": NOT_ADVICE,
    }
    return {"_meta": meta, "market": R["market"], "sizing_profiles": sizing_profiles(I), "rows": R["rows"]}


def _np(o):
    if isinstance(o, np.bool_): return bool(o)
    if isinstance(o, np.integer): return int(o)
    if isinstance(o, np.floating): return _f(o, 6)
    raise TypeError(type(o).__name__)


def dumps(out):
    return json.dumps(out, separators=(",", ":"), ensure_ascii=False, default=_np)


def main():
    I = load_inputs(); P = load_panel_chainfix(); t = P.T - 1
    out = build(P, t, I)
    txt = dumps(out)
    if len(txt.encode()) > SIZE_LIMIT: raise SystemExit(f"stock_axes.json would be {len(txt.encode()) / 1e6:.2f} MB, over the 2 MB limit")
    OUT.write_text(txt, encoding="utf-8")
    m = out["market"]
    print(f"stock axes {out['_meta']['session']}: {len(out['rows'])} rows, {len(txt.encode()) / 1e6:.2f} MB")
    print(m["sentence"]); print("counts:", json.dumps(out["_meta"]["counts"]))


if __name__ == "__main__":
    main()
