#!/usr/bin/env python3
"""Polymorphic read, core (14 Nov 2026): pure functions that route every universe stock, each evening, to a playbook chosen by WHAT
KIND of stock it is and WHAT the market is doing, and attach the MEASURED record of that state from the audited studies
(design/data/asym_map.json = study 1, design/data/explosion_signs.json = study 2). Used by web/tools/build_poly_read.py (tonight) and
tools/research/poly_replay_check.py (past sessions). Tests: web/tools/test_poly_core.py.

Nothing here decides a new rule. Every state value is an existing audited definition:
  market state, breadth, strength rank, normal day, normal days under the 20-session high   stalk_core.score_day
  universe (liquid, fund screens), stock type, LOW3 stop, floor / ceiling, cost in R           asym_core
  10%+ day counts, sessions since, day-two list (S5), buy-stop order, sign bins and features   explosion_core
The playbook table below names, for each kind of stock, the entry / stop / exit the studies MEASURED for it, and the study rows that
are its evidence. Every number attached to a playbook (tier, R, ranges, best exit and stop in sample) is read from a study file at run
time by the functions below; none is typed here.

ROUTING ORDER (first that holds wins; all that hold are listed in state.overlays):
  MOTION_20      type IN_MOTION and 5-session move >= 20%: study 1's row D|IN_MOTION|ret5_pct|20..999|LOW3 (bin lo 20, x >= lo)
  DAY_TWO        explosion_core.stacks S5: today up 7%+ on 3x+ volume, close in the top 15% of the range, not locked
  RESULTS_OUT    results filed on tonight's session after the 15:30 close (study 2's strict version (i)); None when the results feed
                 does not cover tonight (it is not refreshed in the cloud copy)
  JUST_EXPLODED  study 2's sign since10_split bin '2-5 sessions ago': since10 = (t + 1) - (session of the last 10%+ day) in 2..5,
                 i.e. counted from the NEXT session; the 10%+ day was 1 to 4 sessions before tonight's close
  else the stock's type (YOUNG, BOUNCE, IN_MOTION, NEAR_HIGH, PULLBACK, QUIET)
The order puts the one row that passed study 1's pre-set rule first, then the one tested trade of study 2, then the two signs whose
trade was never tested. A stock under several overlays is routed to the first.
"""
import math
import warnings
from datetime import datetime, timezone, timedelta
import numpy as np
import asym_core as A
import explosion_core as X

# ---------------------------------------------------------------- inputs a screen can re-compute with (stated in _meta)
CAPITAL = 150000.0          # rupees
RISK_PCT = 1.0              # of capital per trade
POS_CAP_PCT = 25.0          # of capital per position (spec section 6: "25% notional cap")
# market-state thresholds as stalk_core.score_day applies them (breadth >= 60 rising, <= 40 falling); build_poly_read checks every
# evening that classify_state(breadth) equals score_day's own label, so these cannot drift from it silently
BREADTH_RISING, BREADTH_FALLING = 60.0, 40.0

TIER_WORDS = {"EDGE": "shown to make money", "LEAD": "beats a random stock; not shown to make money", "NONE": "no advantage shown",
              "MAKES MONEY": "shown to make money", "BEATS RANDOM ONLY": "beats a random stock; not shown to make money", "NOTHING": "no advantage shown"}
TIER_CLASS = {"EDGE": "money", "MAKES MONEY": "money", "LEAD": "beats", "BEATS RANDOM ONLY": "beats", "NONE": "none", "NOTHING": "none"}
NOT_TESTED_TRADE = "not tested: the studies hold no trade record for this sign"
# scope words on the face of every record, so a screen cannot show a pooled record as one market state's result (audit 14 Nov)
POOLED = "pooled, all states"
def scope_pooled(state, extra=""):
    return f"{POOLED}{extra}: one record for rising, choppy and falling markets together, not a {state}-market result (the same record inside {state} markets is in tonight_state)"
OVERLAY_ORDER = ["MOTION_20", "DAY_TWO", "RESULTS_OUT", "JUST_EXPLODED"]
PLAYBOOK_IDS = OVERLAY_ORDER + list(A.TYPES)
MOTION_ROW = "D|IN_MOTION|ret5_pct|20..999|LOW3"
MOTION_MIN_RET5 = 20.0      # = that row's select.lo; build_poly_read asserts the two agree
RESULTS_STALE_REASON = "results feed not refreshed in the cloud copy"
EXT_SLOTS = ("stage", "base", "rhs", "vcp", "presence", "catalyst_dates")
EXT_REASON = "awaiting an audited study"
DESCRIPTIVE = "descriptive: best in sample, not selected in advance"

_NEXT_OPEN = {"kind": "NEXT_OPEN", "words": "buy at the next session's open: the entry study 1 measured for every stock type. The plan uses tonight's close as the reference price, so a gap at the open moves the real risk."}
_BUY_STOP = {"kind": "BUY_STOP_DAY_HIGH", "words": "buy-stop at tonight's high + 0.1%: fills next session only if the price trades through it (at the open if it opens above), never on a session locked at one price (explosion_core.order / fill)."}
_LOW3 = {"kind": "LOW3", "words": "the lowest low of the last 3 sessions; risk under 0.5 normal days is widened to 0.5, over 2.5 normal days means no trade (asym_core.stop_raw / apply_bounds)"}
_DAYLOW_T = {"kind": "DAYLOW_FROM_TRIGGER", "words": "tonight's low; risk measured from the trigger, under 0.5 normal days widened to 0.5, over 2.5 normal days means no order (explosion_core.order)"}
_HALF3 = {"kind": "HALF3_TRAIL", "words": "sell half when the gain reaches 3 times the amount risked; once a close is 2 times the risk above the entry, trail the rest under the lowest low of the prior 5 sessions; out after 40 sessions at most (asym_core)"}
_WHY_LOW3_TYPE = "LOW3 is the stop study 1 computed every tier on (its primary measure), so the tier shown is the tier of this exact trade. The study's one other stop for the type cells (ADR1, one normal day) is compared in best_in_sample, cell by cell."

PLAYBOOKS = {
    "MOTION_20": {"kind": "overlay", "name": "Already running hard", "what": "A stock already in motion that rose 20% or more in the last 5 sessions.",
                  "entry": _NEXT_OPEN, "stop": dict(_LOW3, why="LOW3 is the stop the passing row was measured on; the same signals with other stops (ADR1, ADR15) are in the row's robustness block and are shown beside it."),
                  "exit": _HALF3, "evidence_rows": ["asym_map.json rows: " + MOTION_ROW, "asym_map.json robustness: " + MOTION_ROW, "asym_portfolio.json lanes: MOTION_20"],
                  "lineage": None, "lineage_note": "no clear mapping in spec section 2 (Tier 2 'spurts' are early entries with a fraction of the stop; this row's median risk is wide)"},
    "DAY_TWO": {"kind": "overlay", "name": "Day after a big up day", "what": "Up 7% or more today on 3 times its normal volume, closing near the day's high, not locked at one price.",
                "entry": _BUY_STOP, "stop": dict(_DAYLOW_T, why="the order study 2 measured for this list (S5): the only stop it tested for it."),
                "exit": _HALF3, "evidence_rows": ["explosion_signs.json verdict: S5", "explosion_signs.json capture: S5 take", "explosion_signs.json stacks: S5"],
                "lineage": None, "lineage_note": "no clear mapping in spec section 2"},
    "RESULTS_OUT": {"kind": "overlay", "name": "Results just filed", "what": "The company filed its results after tonight's close.",
                    "entry": _BUY_STOP, "stop": dict(_DAYLOW_T, why="study 2's order, used because no study measured a trade on this sign; the trade is NOT tested."),
                    "exit": _HALF3, "evidence_rows": ["explosion_signs.json signs: results_v1 (next-day explosion odds only)"],
                    "lineage": {"tier": "Tier 2: Umang (StocksGeeks) Engine", "spec_item": "Episodic Pivots (EP / PEAD)", "match": "partial: only the filing date and time are known here, not the earnings content or the gap"}},
    "JUST_EXPLODED": {"kind": "overlay", "name": "Exploded a few days ago", "what": "Had a 10%+ day in the last few sessions (1 to 4 sessions before tonight).",
                      "entry": _BUY_STOP, "stop": dict(_DAYLOW_T, why="study 2's order, used because no study measured a trade on this sign; the trade is NOT tested."),
                      "exit": _HALF3, "evidence_rows": ["explosion_signs.json signs: since10_split '2-5 sessions ago' (next-day explosion odds only)"],
                      "lineage": None, "lineage_note": "no clear mapping in spec section 2"},
    "YOUNG": {"kind": "type", "name": "New listing", "what": "Listed within the last 120 sessions.", "entry": _NEXT_OPEN, "stop": dict(_LOW3, why=_WHY_LOW3_TYPE), "exit": _HALF3,
              "lineage": {"tier": "Tier 4: Chhirag Kedia Engine", "spec_item": "5-Class IPO Base Taxonomy", "match": "partial: the type is only 'listed within 120 sessions'; the five base classes are not computed"}},
    "BOUNCE": {"kind": "type", "name": "Fallen and weak", "what": "30% or more under its 120-session high and weaker than half the market over 3 months.", "entry": _NEXT_OPEN, "stop": dict(_LOW3, why=_WHY_LOW3_TYPE), "exit": _HALF3,
               "lineage": None, "lineage_note": "no clear mapping in spec section 2"},
    "IN_MOTION": {"kind": "type", "name": "Moving now", "what": "Up 20% or more in 20 sessions, or among the strongest 10% and above its 20-session high.", "entry": _NEXT_OPEN, "stop": dict(_LOW3, why=_WHY_LOW3_TYPE), "exit": _HALF3,
                  "lineage": None, "lineage_note": "no clear mapping in spec section 2"},
    "NEAR_HIGH": {"kind": "type", "name": "Strong, resting near its high", "what": "Among the strongest 30% over 3 months and within 3 normal days under its 20-session high.",
                  "entry": dict(_NEXT_OPEN, note="A buy-stop above the 20-session high is the usual entry for this kind, but no study row measured it, so the plan uses the measured next-open entry."),
                  "stop": dict(_LOW3, why=_WHY_LOW3_TYPE), "exit": _HALF3,
                  "lineage": {"tier": "Tier 1: Manas Arora Engine", "spec_item": "Trend Continuation (breaking out of brief consolidations on above-average volume)", "match": "partial: no volume condition and no breakout entry in the measured trade"}},
    "PULLBACK": {"kind": "type", "name": "Strong, pulled back", "what": "Among the strongest 30% over 3 months but more than 3 normal days under its 20-session high.", "entry": _NEXT_OPEN, "stop": dict(_LOW3, why=_WHY_LOW3_TYPE), "exit": _HALF3,
                 "lineage": {"tier": "Tier 1: Manas Arora Engine", "spec_item": "Moving Average Pullbacks (retracing to the 20- or 50-day EMA as selling volume dries up)", "match": "partial: no moving-average or volume test in the type"}},
    "QUIET": {"kind": "type", "name": "Nothing special", "what": "None of the other kinds.", "entry": _NEXT_OPEN, "stop": dict(_LOW3, why=_WHY_LOW3_TYPE), "exit": _HALF3,
              "lineage": None, "lineage_note": "no clear mapping in spec section 2"},
}
for _ty in A.TYPES:
    PLAYBOOKS[_ty]["evidence_rows"] = [f"asym_map.json rows: B|{_ty}|{s}|LOW3 (tier) and B|{_ty}|{s}|ADR1 (stop comparison)" for s in A.STATES]


def _f(x, n=4):
    if x is None: return None
    try: x = float(x)
    except (TypeError, ValueError): return None
    return round(x, n) if math.isfinite(x) else None


def classify_state(breadth):
    return "rising" if breadth >= BREADTH_RISING else "falling" if breadth <= BREADTH_FALLING else "choppy"


def tier_words(tier):
    return TIER_WORDS.get(tier, tier)


def char_label(n):
    """count of 10%+ days in explosion_core's n10_250 window: none / one or two / three or more"""
    if n is None or not np.isfinite(n): return None
    return "none" if n == 0 else "one or two" if n <= 2 else "three or more"


# ---------------------------------------------------------------- overlays and routing
def overlays(f, ty, results=None):
    """bool arrays over all N stocks. f = explosion_core.day_features of the evening; ty = asym_core.stock_types; results = bool
    array (RESULTS_OUT) or None when the feed does not cover the evening (then RESULTS_OUT is all False and reported as None)."""
    with np.errstate(invalid="ignore"):
        st = X.stacks(f)
        n = len(ty)
        return {"MOTION_20": (np.asarray(ty) == A.TYPES.index("IN_MOTION")) & (np.asarray(f["ret5"], float) >= MOTION_MIN_RET5),
                "DAY_TWO": np.asarray(st["S5"], bool),
                "RESULTS_OUT": np.zeros(n, bool) if results is None else np.asarray(results, bool),
                "JUST_EXPLODED": X.bin_index("since10_split", f["since10_split"]) == X.SIGNS["since10_split"][1].index("2-5 sessions ago")}


def route(ov, ty):
    """playbook id per stock: the first overlay in OVERLAY_ORDER that holds, else the stock's type"""
    ty = np.asarray(ty); out = np.array([A.TYPES[k] for k in ty], dtype=object)
    for name in reversed(OVERLAY_ORDER):
        out = np.where(ov[name], name, out)
    return out


def results_tonight(feed_rows, date, syms):
    """bool array: a results filing dated `date` with timing not Pre/During and a timestamp on `date` after 15:30 IST (the strict
    version (i) of tools/research/explosion_signs.results_calendar, decided from tonight's data alone; first row per (symbol, day)
    in file order, as there)."""
    IST = timezone(timedelta(hours=5, minutes=30)); idx = {s: j for j, s in enumerate(syms)}; out = np.zeros(len(syms), bool); seen = set()
    for r in feed_rows:
        s, fd, tm, ts = r.get("symbol"), r.get("filing_day"), r.get("timing"), r.get("event_ts")
        if not s or not fd or s not in idx or (s, fd) in seen: continue
        seen.add((s, fd))
        if fd != date or tm in ("Pre", "During") or not ts: continue
        dt = datetime.fromtimestamp(ts / 1000, IST)
        if dt.strftime("%Y-%m-%d") == date and dt.hour * 60 + dt.minute > 930: out[idx[s]] = True
    return out


def why_line(pb, v):
    """one line from the stock's state values (v: dict of floats) saying why it is routed to playbook pb"""
    g = lambda k, n=0: "?" if v.get(k) is None or not np.isfinite(v[k]) else f"{v[k]:.{n}f}"
    if pb == "MOTION_20": return f"moving now and up {g('ret5', 1)}% in 5 sessions (a 20%+ run is the one pattern that passed the rules set before the test)"
    if pb == "DAY_TWO": return f"up {g('ret_today', 1)}% today on {g('vol_x', 1)}x its normal volume, closing at {g('cir_pct')}% of the day's range"
    if pb == "RESULTS_OUT": return "results filed after tonight's close"
    if pb == "JUST_EXPLODED": return f"a 10%+ day {g('since_last')} session(s) before tonight"
    if pb == "YOUNG": return f"first traded {g('age')} sessions ago (120 or fewer counts as a new listing)"
    if pb == "BOUNCE": return f"{g('under_hi120', 1)}% under its 120-session high with strength rank {g('rs')} (under 50)"
    if pb == "IN_MOTION":
        if v.get("ret20") is not None and np.isfinite(v["ret20"]) and v["ret20"] >= 20: return f"up {g('ret20', 1)}% in 20 sessions"
        return f"strength rank {g('rs')} (90+) and above its 20-session high"
    if pb == "NEAR_HIGH": return f"strong for 3 months (strength rank {g('rs')}) and {g('below', 1)} normal days under its 20-session high"
    if pb == "PULLBACK": return f"strong for 3 months (strength rank {g('rs')}) but {g('below', 1)} normal days under its 20-session high (more than 3)"
    return f"none of the other kinds: strength rank {g('rs')}, {g('below', 1)} normal days under its 20-session high, {g('ret20', 1)}% in 20 sessions"


# ---------------------------------------------------------------- evidence (read from the study files)
def _rng(d):
    return None if not d else {"mean": _f(d.get("mean")), "lo": _f(d.get("lo")), "hi": _f(d.get("hi")), "days": d.get("days")}


def map_evidence(row, rid=None):
    """the record of one asym_map.json row, HALF3_TRAIL net of cost; 'not tested: N trades' when the study did not test it"""
    if row is None:
        return {"row": rid, "tested": False, "tier": None, "tier_words": "not tested: 0 trades", "trades": 0}
    if not row.get("tested"):
        return {"row": row["id"], "tested": False, "tier": None, "tier_words": f"not tested: {row.get('n', 0)} trades", "trades": row.get("n", 0)}
    return {"row": row["id"], "tested": True, "tier": row["tier"], "tier_words": tier_words(row["tier"]), "trades": row["n"], "stocks": row.get("stocks"),
            "days": row["days"], "market_phases": row.get("episodes"), "p_3r_before_stop_pct": (row.get("p_hit_pct") or {}).get("3R"),
            "net_r_per_trade": _f((row.get("net_mean_r") or {}).get("HALF3_TRAIL")), "net_r_per_day": _rng(row.get("day_net_mean_r_primary_exit")),
            "excess_over_random_per_day": _rng((row.get("excess") or {}).get("HALF3_TRAIL")), "q": _f(row.get("q")),
            "median_risk_pct": _f(row.get("median_risk_pct"), 3), "late_net_r_per_day": _rng(row.get("net_late")),
            "lacks_for_edge": row.get("lacks_v2") or [], "exit": "HALF3_TRAIL", "stop": row.get("stop")}


def best_in_sample(rows_by_stop):
    """the stop x exit with the best day-weighted net R among a cell's rows (study 1 measured LOW3 and ADR1 for the type cells, six
    exits each). DESCRIPTIVE ONLY. A range exists in the file only for HALF3_TRAIL (the primary exit)."""
    cands = []
    for sk, row in rows_by_stop.items():
        if not row or not row.get("tested"): continue
        for ex, v in (row.get("day_weighted_net_mean_r") or {}).items():
            if v is not None and np.isfinite(v): cands.append((float(v), sk, ex, row))
    if not cands: return None
    v, sk, ex, row = max(cands, key=lambda c: c[0])
    rg = row.get("day_net_mean_r_primary_exit") if ex == "HALF3_TRAIL" else None
    prim = rows_by_stop.get("LOW3")
    return {"label": DESCRIPTIVE, "stop": sk, "exit": ex, "net_r_per_day": _f(v), "range": None if rg is None else {"lo": _f(rg["lo"]), "hi": _f(rg["hi"])},
            "range_note": None if rg is not None else "the study file holds a range for a cell's own net R only under HALF3_TRAIL",
            "net_r_per_trade": _f((row.get("net_mean_r") or {}).get(ex)), "row": row["id"], "compared": len(cands),
            "primary_net_r_per_day": None if not prim else _f((prim.get("day_weighted_net_mean_r") or {}).get("HALF3_TRAIL"))}


def type_cell(amap_rows, ty, state):
    """evidence of a stock type in a market state: the LOW3 row (tier) plus best_in_sample over the LOW3 and ADR1 rows"""
    rid = f"B|{ty}|{state}|LOW3"
    ev = map_evidence(amap_rows.get(rid), rid); ev["scope"] = f"{state} markets only"
    ev["best_in_sample"] = best_in_sample({"LOW3": amap_rows.get(rid), "ADR1": amap_rows.get(f"B|{ty}|{state}|ADR1")})
    return ev


def motion20_evidence(amap, aport, state):
    rows = {r["id"]: r for r in amap["rows"]}; row = rows.get(MOTION_ROW); ev = map_evidence(row, MOTION_ROW)
    ev["scope"] = scope_pooled(state)
    if ev.get("tier"): ev["tier_words"] = f"{ev['tier_words']} ({POOLED})"
    rb = (amap.get("robustness") or {}).get(MOTION_ROW) or {}; cc = rb.get("concentration") or {}
    ev["concentration"] = None if not cc else {"top5_stocks": cc.get("top_5_stocks"), "top5_share_of_gross_r": _f(cc.get("top_5_stocks_share_of_total")),
                                               "net_r_per_trade_without_top5": _f(cc.get("net_mean_r_per_trade_without_top_5_stocks")),
                                               "net_r_per_day_without_top5": _rng(cc.get("net_mean_r_per_day_without_top_5_stocks")),
                                               "best_5pct_of_trades_share_of_gross_r": _f(cc.get("top_5pct_share_of_total"))}
    bs = (rb.get("by_state") or {}).get(state)
    ev["tonight_state"] = None if not bs else {"state": state, "days": bs.get("days"), "net_r_per_day": _rng(bs.get("own_net_r")), "excess_over_random_per_day": _rng(bs.get("excess")),
                                               "note": "the tier is for all market states pooled; this is the same row inside tonight's state"}
    ex = rb.get("exits") or {}; stp = rb.get("stops") or {}
    cands = [(float(v), "LOW3", e) for e, v in (ex.get("net_mean_r_per_day") or {}).items() if v is not None]
    cands += [(float((d.get("day_net_mean_r_primary_exit") or {}).get("mean")), sk, "HALF3_TRAIL") for sk, d in stp.items() if (d.get("day_net_mean_r_primary_exit") or {}).get("mean") is not None]
    if cands:
        v, sk, e = max(cands, key=lambda c: c[0])
        rg = (row or {}).get("day_net_mean_r_primary_exit") if (sk == "LOW3" and e == "HALF3_TRAIL") else (stp.get(sk, {}).get("day_net_mean_r_primary_exit") if e == "HALF3_TRAIL" else None)
        ev["best_in_sample"] = {"label": DESCRIPTIVE, "stop": sk, "exit": e, "net_r_per_day": _f(v), "range": None if not rg else {"lo": _f(rg["lo"]), "hi": _f(rg["hi"])},
                                "range_note": None if rg else "the study file holds no range for this exit on this row", "compared": len(cands),
                                "stops_compared_under_HALF3_TRAIL": {sk_: _f((d.get("day_net_mean_r_primary_exit") or {}).get("mean")) for sk_, d in stp.items()}}
    lane = ((aport or {}).get("lanes") or {}).get("MOTION_20") or {}
    if lane:
        ev["portfolio_rs_150000"] = {"without_top3_return_pct": (lane.get("without_top3_stocks") or {}).get("return_pct"), "without_top5_return_pct": (lane.get("without_top5_stocks") or {}).get("return_pct"),
                                     "without_top10_return_pct": (lane.get("without_top10_stocks") or {}).get("return_pct"), "note": "one simulated path through one 15-month window (asym_portfolio.json)"}
    return ev


def day_two_evidence(esig, state):
    v = (esig.get("verdict") or {}).get("S5") or {}; cl = (((esig.get("capture") or {}).get("S5") or {}).get("take") or {}).get("late") or {}
    stl = (((esig.get("stacks") or {}).get("S5") or {}).get("late")) or {}
    if not v: return {"row": "S5", "tested": False, "tier": None, "tier_words": "not tested: 0 trades", "trades": 0}
    cc = v.get("concentration_late") or {}
    bst = cl.get("by_state_net_pess_HALF3_per_trade") or {}; bsn = cl.get("by_state_trades") or {}
    ev = {"row": "S5", "tested": True, "tier": v["label"], "tier_words": f"{tier_words(v['label'])} ({POOLED}; late 40% of evenings)", "window": "late 40% of evenings, pessimistic entry-day bound",
          "scope": scope_pooled(state, "; late 40% of evenings (the last 40% of the study's evenings, pessimistic entry-day bound): every number here is from that window unless named whole_window"),
          "trades": v.get("late_fills_full_horizon"), "days": (v.get("own_net_pess_HALF3_per_day_late") or {}).get("days"), "market_phases": None,
          "market_phases_note": "study 2 does not count market phases per list", "p_3r_before_stop_pct": _f(cl.get("p3R_pess_pct")),
          "net_r_per_trade": _f(v.get("net_pess_HALF3_per_trade_late")), "net_r_per_day": _rng(v.get("own_net_pess_HALF3_per_day_late")),
          "net_r_per_day_whole_window": _rng(v.get("own_net_pess_HALF3_per_day_whole")), "excess_over_random_per_day": _rng(v.get("excess_late")),
          "q": _f(v.get("q_late")), "median_risk_pct": _f(cl.get("median_risk_pct"), 3), "exit": "HALF3_TRAIL", "stop": "DAYLOW_FROM_TRIGGER",
          "concentration": None if not cc else {"top5_stocks": cc.get("top5_stocks"), "top5_share_of_gross_r": _f(cc.get("top5_share_of_total_gross")),
                                                "net_r_per_trade_without_top5": _f(cc.get("net_pess_HALF3_per_trade_without_top5"))},
          "by_quarter_net_r_per_trade": cl.get("by_quarter_net_pess_HALF3_per_trade"),
          "tonight_state": None if state not in bst else {"state": state, "trades": bsn.get(state), "net_r_per_trade": _f(bst.get(state)), "note": "the tier is for all market states pooled; no range by state in the file"},
          "explosion_next_day": {"p_pct": _f(stl.get("p_pct")), "base_pct": _f(stl.get("base_pct")), "lift": _f((stl.get("lift") or {}).get("lift")), "window": "late 40%"}}
    ex = {e: cl.get(f"net_pess_{e}_per_day") for e in X.EXITS}
    cands = [(float(d["mean"]), e, d) for e, d in ex.items() if d and d.get("mean") is not None]
    if cands:
        m, e, d = max(cands, key=lambda c: c[0])
        ev["best_in_sample"] = {"label": DESCRIPTIVE, "stop": "DAYLOW_FROM_TRIGGER (the only stop measured)", "exit": e, "net_r_per_day": _f(m), "range": {"lo": _f(d.get("lo")), "hi": _f(d.get("hi"))},
                                "compared": len(cands), "window": "late 40%, pessimistic"}
    return ev


def sign_bin(esig, sign, label):
    for b in ((esig.get("signs") or {}).get(sign) or {}).get("bins") or []:
        if b.get("bin") == label:
            return {"sign": sign, "bin": label, "p_next_day_pct": _f(b.get("p_pct")), "lift": _f(b.get("lift")), "p_within_3_pct": _f(b.get("p_within3_pct")),
                    "share_of_stock_days_pct": _f(b.get("share_of_stock_days_pct")), "recall_pct": _f(b.get("recall_pct"))}
    return None


def sign_overlay_evidence(esig, pb):
    sign, label = ("results_v1", "(i) results filed on evening t after the 15:30 close and by midnight IST") if pb == "RESULTS_OUT" else ("since10_split", "2-5 sessions ago")
    return {"row": f"signs.{sign}", "tested": False, "tier": None, "tier_words": NOT_TESTED_TRADE, "trades": None, "scope": f"{POOLED}: next-day explosion odds only, no trade record",
            "explosion_next_day": sign_bin(esig, sign, label), "explosion_note": "how often the NEXT session was an explosion (study 2); not a trade result"}


def overlay_evidence(pb, amap, esig, aport, state):
    if pb == "MOTION_20": return motion20_evidence(amap, aport, state)
    if pb == "DAY_TWO": return day_two_evidence(esig, state)
    return sign_overlay_evidence(esig, pb)


ROW_EV_KEYS = ("row", "tested", "tier", "tier_words", "scope", "window", "trades", "days", "market_phases", "p_3r_before_stop_pct", "net_r_per_trade", "net_r_per_day",
               "excess_over_random_per_day", "q", "concentration", "tonight_state", "explosion_next_day")


def compact(ev):
    """the record a row carries inline (the numbers the brief lists); the full record, with best_in_sample, sits in playbooks.by_state"""
    return {k: ev[k] for k in ROW_EV_KEYS if k in ev}


def tier_class(ev):
    """'money' / 'beats' / 'none' / 'not_tested' for the board"""
    if not ev or not ev.get("tested"): return "not_tested"
    return TIER_CLASS.get(ev.get("tier"), "none")


# ---------------------------------------------------------------- plan geometry (one stock, scalars, adjusted prices in, raw out)
def plan(entry_kind, entry, stop0, adr, hi_prior, to_raw=1.0, capital=CAPITAL, risk_pct=RISK_PCT, cap_pct=POS_CAP_PCT, locked_tonight=False):
    """entry: reference entry (tonight's close for NEXT_OPEN, the trigger for a buy-stop); stop0: the stop before bounds; adr: normal
    day %; hi_prior: highest high of the 120 sessions before tonight; to_raw: raw / adjusted price on tonight's session.
    Floor and ceiling by asym_core.apply_bounds; size = whole shares, the smaller of 1% risk and the 25% position cap."""
    out = {"entry_kind": entry_kind, "status": None}
    if not all(np.isfinite(x) for x in (entry, stop0, adr)) or entry <= 0:
        out.update(status="no plan: no price or no normal day tonight"); return out
    st, wid, tw, under = (np.asarray(x).item() for x in A.apply_bounds(np.float64(entry), np.float64(stop0), np.float64(adr)))
    risk_pct_entry = (entry - st) / entry * 100; raw_risk = (entry - stop0) / entry * 100
    out.update(trigger=_f(entry * to_raw, 2) if entry_kind != "NEXT_OPEN" else None, reference_entry=_f(entry * to_raw, 2),
               stop=_f(st * to_raw, 2), risk_pct=_f(risk_pct_entry, 2), stop_widened_to_floor=bool(wid), open_or_entry_at_or_under_stop=bool(under))
    if tw:
        out.update(status="stop too wide: no plan", reason=f"risk {raw_risk:.2f}% of the entry is above the ceiling of 2.5 normal days ({A.CEIL_ADR * adr:.2f}%)",
                   stop=_f(stop0 * to_raw, 2), risk_pct=_f(raw_risk, 2)); return out
    r = entry - st
    if not r > 0:
        out.update(status="no plan: the stop is not below the entry"); return out
    er = round(entry * to_raw, 2); rr = er - round(st * to_raw, 2)       # size from the prices shown (raw, 2 dp), so a screen re-computes the same shares
    if not rr > 0:
        out.update(status="no plan: the stop rounds to the entry"); return out
    by_risk = int(math.floor(capital * risk_pct / 100 / rr + 1e-9)); by_cap = int(math.floor(capital * cap_pct / 100 / er + 1e-9)); sh = min(by_risk, by_cap)
    room = None if (not np.isfinite(hi_prior) or entry >= hi_prior) else _f((hi_prior - entry) / r, 1)
    out.update(status="plan", plus3r=_f((entry + 3 * r) * to_raw, 2), plus5r=_f((entry + 5 * r) * to_raw, 2), room_to_120_high_r=room,
               no_prior_supply_120=bool(np.isfinite(hi_prior) and entry >= hi_prior), cost_r=_f(A.cost_r(entry, r), 3),
               shares=sh, shares_by_risk=by_risk, shares_by_cap=by_cap, capped_by_25pct=bool(by_cap < by_risk),
               position_rs=_f(sh * er, 0), risk_rs=_f(sh * rr, 0))
    if sh == 0: out["size_note"] = "one share costs more than the risk budget or the position cap"
    if locked_tonight: out["entry_bar_note"] = "locked at one price tonight: a locked session cannot be bought, and the next one may lock too"
    if entry_kind == "NEXT_OPEN": out["entry_note"] = "reference = tonight's close; the measured entry is the next open, so a gap moves the real risk"
    return out


# ---------------------------------------------------------------- market block helpers
def runs_of(states):
    """[[state, length], ...] oldest first; None (an unscored session) is its own run"""
    out = []
    for s in states:
        if out and out[-1][0] == s: out[-1][1] += 1
        else: out.append([s, 1])
    return out


def explosion_rank(nexp):
    """nexp: explosion counts of the last 60 sessions, tonight last. Position of tonight among them, and study 2's hot-tape flag
    (tonight in the top quarter: count >= the 75% quantile of the 60)."""
    a = np.asarray(nexp, float); x = a[-1]; ok = a[np.isfinite(a)]
    if not np.isfinite(x) or ok.size == 0: return None
    return {"tonight": int(x), "sessions": int(ok.size), "sessions_with_fewer": int((ok < x).sum()), "sessions_with_more": int((ok > x).sum()),
            "min": int(ok.min()), "median": _f(np.median(ok), 1), "max": int(ok.max()),
            "hot_tape": bool(x >= np.quantile(ok, 0.75)) if np.isfinite(a).all() else None}


def evidence_for(pb, ty, state, amap, esig, aport, _rows=None):
    """(cell evidence = the type x state row, overlay evidence or None) for a playbook id and a stock type"""
    rows = _rows if _rows is not None else {r["id"]: r for r in amap["rows"]}
    cell = type_cell(rows, ty, state)
    return cell, (overlay_evidence(pb, amap, esig, aport, state) if pb in OVERLAY_ORDER else None)


def build_matrix(amap, esig, aport, tonight_state, counts):
    """playbook x market state. Each cell: the study record of that playbook in that state (type playbooks: their B row; overlays: the
    overlay's record, pooled over states, with the same row inside the state where the file has it). counts = {playbook: n tonight}."""
    rows = {r["id"]: r for r in amap["rows"]}; out = {}
    for pb in PLAYBOOK_IDS:
        out[pb] = {}
        for s in A.STATES:
            ev = type_cell(rows, pb, s) if pb in A.TYPES else overlay_evidence(pb, amap, esig, aport, s)
            ev = dict(ev); ev["tier_class"] = tier_class(ev); ev["tonight"] = s == tonight_state
            if s == tonight_state: ev["stocks_routed_tonight"] = int(counts.get(pb, 0))
            out[pb][s] = ev
    return out


# ---------------------------------------------------------------- board
def board(rows, state, matrix):
    """first view: the matrix (copied), and the three lists, derived from the rows only"""
    money, beats, none_, nt = [], {}, {}, {}
    wide_money = 0
    for r in rows:
        pb = r["playbook"]["id"]; c = r["evidence"]["tier_class"]
        if c == "money":
            if r["plan"]["status"] == "plan": money.append(r)
            else: wide_money += 1
        elif c == "beats": beats[pb] = beats.get(pb, 0) + 1
        elif c == "none": none_[pb] = none_.get(pb, 0) + 1
        else: nt[pb] = nt.get(pb, 0) + 1
    money_pbs = [pb for pb in PLAYBOOK_IDS if (matrix.get(pb, {}).get(state) or {}).get("tier_class") == "money"]
    hdr_caveat = []
    for pb in money_pbs:
        cc = (matrix.get(pb, {}).get(state) or {}).get("concentration")
        if cc: hdr_caveat.append(f"{PLAYBOOKS[pb]['name']} ({pb}, {POOLED}): its five best stocks ({', '.join(cc.get('top5_stocks') or [])}) carry {100 * (cc.get('top5_share_of_gross_r') or 0):.1f}% of its gain before cost; without them the average trade made {cc.get('net_r_per_trade_without_top5')} per ₹1 risked")
    if money: why = None
    elif wide_money: why = f"{wide_money} stock(s) fit a record shown to make money (all market states pooled), but each one's stop is wider than 2.5 normal days (the study did not take such trades), so there is no plan"
    else: why = "no stock tonight fits a record shown to make money"
    lst = [{"sym": r["sym"], "playbook": r["playbook"]["id"], "why": r["playbook"]["why"], "close": r["close"], "trigger": r["plan"].get("trigger"), "reference_entry": r["plan"].get("reference_entry"),
            "stop": r["plan"].get("stop"), "risk_pct": r["plan"].get("risk_pct"), "plus3r": r["plan"].get("plus3r"), "plus5r": r["plan"].get("plus5r"), "shares": r["plan"].get("shares"),
            "rs63": r["state"]["rs63"]} for r in money]
    lst.sort(key=lambda x: (-(x["rs63"] if x["rs63"] is not None else -1), x["sym"]))
    nb = sum(beats.values()); nn = sum(none_.values()); nnt = sum(nt.values())
    mx = {pb: {s: compact(v) | {k: v[k] for k in ("tier_class", "tonight", "stocks_routed_tonight") if k in v} for s, v in cells.items()} for pb, cells in matrix.items()}
    return {"market_state": state, "matrix": mx, "matrix_note": "playbook x market state; full records (with best_in_sample) in playbooks.<id>.by_state",
            "shown_to_make_money": {"header": "Stocks that fit tonight a record 'shown to make money'. " + ("; ".join(hdr_caveat) + ". " if hdr_caveat else "") +
                                    "Past data, not a forecast: forward paper trading is the judge.", "names": lst, "count": len(lst), "routed_but_stop_too_wide": wide_money, "why_empty": why},
            "beats_random_only": {"words": TIER_WORDS["LEAD"], "count": nb, "by_playbook": beats, "note": "counts only, no names"},
            "no_advantage": {"words": TIER_WORDS["NONE"], "count": nn, "by_playbook": none_},
            "not_tested": {"words": NOT_TESTED_TRADE, "count": nnt, "by_playbook": nt},
            "nothing_to_do": len(lst) == 0,
            "nothing_to_do_sentence": ("Nothing to do tonight: " + why + ". Every other stock fits a record that at best beats a random stock, or one never tested as a trade.") if not lst else None,
            "rows_counted": len(rows)}
