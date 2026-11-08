"""Dials, validity rules, exact version counts and the version sets (spread / common / as-traded).

A VERSION is a dict with every key of ALL_KEYS (None where a dial does not apply to its setup). `version_id` hashes the canonical JSON.
Validity rules ("nonsense combinations removed") live in `is_valid`; `count_versions` counts every valid version of a setup exactly.
"""
from __future__ import annotations

import hashlib
import itertools
import json

import numpy as np

from .setups import SETUPS

SETUP_DIALS = {
    "level_bounce": dict(k=(2, 3, 5, 8), tol=(0.1, 0.25, 0.5), touches=(1, 2, 3, 4), shape=("line", "box"), age=(20, 60, 120)),
    "breakout": dict(k=(2, 3, 5, 8), tol=(0.1, 0.25, 0.5), touches=(1, 2, 3, 4), shape=("line", "box"), age=(20, 60, 120),
                     prior_move=("off", "pct30_63", "atr3_63"), bo_candle=("off", "0.7", "0.85"), bo_volz=("off", "1.0", "1.5", "2.0")),
    "flip_zone": dict(k=(2, 3, 5, 8), tol=(0.1, 0.25, 0.5), touches=(1, 2, 3, 4), shape=("line", "box"), window=(5, 10, 20),
                      flip_mode=("first", "any")),
    "trend_pullback": dict(k=(2, 3, 5, 8), pb_depth=(0.5, 1.0, 2.0), age=(20, 60, 120)),
    "trend_line": dict(k=(2, 3, 5, 8), tol=(0.1, 0.25, 0.5), touches=(2, 3), age=(20, 60, 120)),
    "bos_continuation": dict(k=(2, 3, 5, 8), age=(20, 60, 120)),
    "choch_reversal": dict(k=(2, 3, 5, 8), age=(20, 60, 120)),
    "sweep_reclaim": dict(k=(2, 3, 5, 8), sweep_depth=(0.05, 0.15, 0.3), reclaim_bars=(1, 2, 3), age=(20, 60, 120)),
    "demand_zone": dict(age=(20, 60, 120)),
    "fair_value_gap": dict(fvg_min=(0.1, 0.25, 0.5), age=(20, 60, 120)),
}
SETUP_KEYS = ("k", "tol", "touches", "shape", "age", "window", "flip_mode", "pb_depth", "sweep_depth", "reclaim_bars", "fvg_min", "prior_move", "bo_candle", "bo_volz")
SHARED = dict(
    tf=("D", "W"), trigger=("same", "lower"),
    confirm=("none", "close_back", "rejection", "engulfing", "either", "lower_bos", "hammer_after_bo", "engulf_after_nr", "gap_up_hold",
             "ma_bounce_post_bo", "ma_reclaim_after_failed_bo_at", "any_after_bo"),
    entry=("next_open", "limit"), stop_ref=("level", "wick", "swing", "fvg_mid", "pct4.5", "atr1.0", "wick_cap"), stop_buf=(0.0, 0.1, 0.25), stop_floor=("0", "1.25", "1.5", "1.8"),
    stop_mode=("hard", "close"),
    target=("R1", "R1.5", "R2", "R3", "R4", "R5", "next_swing", "pct12"), exit_choch=("hold", "exit"),
    time_exit=("none", "5", "10", "15", "20", "np3", "np4"), partial=("off", "3", "4", "5"), trail=("off", "ema10", "ema20", "ema21", "swing_low"), min_stop_pct=("0", "1.5", "2.5"),
    f_trend=("off", "setup", "higher"), f_chop=("off", "skip"), f_run=("off", "3", "5"), f_fresh=("off", "on"),
    f_results=("trade", "skip", "half"), f_pbdepth=("off", "1", "2"), f_gap=("off", "on"), f_tier=("off", "ge50", "10to50"),
    f_regime=("off", "not_flush", "normal_only"), f_pocket=("off", "sma50", "ema21", "ema21_ema50r", "sma200r"), f_bofail=("off", "w5", "w10", "w20"),
)
CONFIRM_WINDOWS = (1, 2, 3)
LATER_CONFIRM = ("hammer_after_bo", "engulf_after_nr", "gap_up_hold", "ma_bounce_post_bo", "ma_reclaim_after_failed_bo_at", "any_after_bo")
FIXED_STOPS = ("pct4.5", "atr1.0")
FLOORLESS = FIXED_STOPS + ("wick_cap",)        # these stop references already fix their own width: stop_floor must be "0"
FILTERS = ("f_trend", "f_chop", "f_run", "f_fresh", "f_results", "f_pbdepth", "f_gap", "f_tier", "f_regime", "f_pocket", "f_bofail")
DEFAULTS = dict(trigger="same", confirm="none", entry="next_open", stop_ref="level", stop_buf=0.0, stop_mode="hard", target="R2", exit_choch="hold",
                time_exit="none", partial="off", trail="off", min_stop_pct="0", stop_floor="0", tf="D")
FILTER_OFF = dict(f_trend="off", f_chop="off", f_run="off", f_fresh="off", f_results="trade", f_pbdepth="off", f_gap="off", f_tier="off", f_regime="off", f_pocket="off", f_bofail="off")
ALL_KEYS = ("setup",) + tuple(SHARED) + ("confirm_window",) + SETUP_KEYS
CLOSE_BACK_SETUPS = ("level_bounce", "flip_zone", "trend_line", "demand_zone", "fair_value_gap")
NO_LIMIT_SETUPS = ("trend_pullback",)


def is_valid(v):
    """The nonsense-combination rules. A version is valid iff all hold."""
    st = v["setup"]
    if st not in SETUPS:
        return False
    sd = SETUP_DIALS[st]
    for key in SETUP_KEYS:
        if (key in sd) != (v.get(key) is not None) or (key in sd and v[key] not in sd[key]):
            return False
    for key, vals in SHARED.items():
        if v.get(key) not in vals:
            return False
    if v["trigger"] == "lower" and v["tf"] != "W":
        return False
    if v["confirm"] == "lower_bos" and v["trigger"] != "lower":
        return False
    if v["confirm"] == "close_back" and st not in CLOSE_BACK_SETUPS:
        return False
    if (v["confirm"] in LATER_CONFIRM) != (v.get("confirm_window") is not None):
        return False
    if v.get("confirm_window") is not None and (v["confirm_window"] not in CONFIRM_WINDOWS or st != "breakout"):
        return False
    if v["stop_ref"] in FIXED_STOPS and v["stop_buf"] != 0.0:
        return False
    if v["stop_ref"] in FLOORLESS and v.get("stop_floor") != "0":
        return False
    if v["entry"] == "limit" and st in NO_LIMIT_SETUPS:
        return False
    if v["stop_ref"] == "fvg_mid" and st != "fair_value_gap":
        return False
    if v["f_trend"] == "higher" and v["tf"] != "D":
        return False
    if v["f_fresh"] == "on" and st != "breakout":
        return False
    return True


def dial_values(setup, dial):
    """Valid values of one dial for a setup (marginal list, before cross-dial coupling)."""
    if dial in SETUP_KEYS:
        return SETUP_DIALS[setup].get(dial)
    vals = list(SHARED[dial])
    if dial == "confirm":
        if setup not in CLOSE_BACK_SETUPS:
            vals.remove("close_back")
        if setup != "breakout":
            vals = [c for c in vals if c not in LATER_CONFIRM]
    if dial == "entry" and setup in NO_LIMIT_SETUPS:
        vals.remove("limit")
    if dial == "stop_ref" and setup != "fair_value_gap":
        vals.remove("fvg_mid")
    if dial == "f_fresh" and setup != "breakout":
        vals = ["off"]
    return tuple(vals)


COUPLED = ("tf", "trigger", "confirm", "confirm_window", "f_trend", "stop_ref", "stop_buf", "stop_floor")


def count_versions(setup):
    """Exact number of valid versions of a setup (python int): independent dials multiply; the coupled dials (tf, trigger, confirm,
    confirm window, trend filter, stop reference, stop buffer) are enumerated against `is_valid`."""
    n = 1
    base = make_version(setup)
    for key, vals in SETUP_DIALS[setup].items():
        n *= len(vals)
        base[key] = vals[0]
    for dial in SHARED:
        if dial in COUPLED:
            continue
        vals = dial_values(setup, dial)
        n *= len(vals)
        base[dial] = vals[0]
    coupled = 0
    wins = (None,) + CONFIRM_WINDOWS
    for tf, trig, conf, win, trend, sref, sbuf, sfl in itertools.product(SHARED["tf"], SHARED["trigger"], SHARED["confirm"], wins, SHARED["f_trend"],
                                                                           SHARED["stop_ref"], SHARED["stop_buf"], SHARED["stop_floor"]):
        v = dict(base, tf=tf, trigger=trig, confirm=conf, confirm_window=win, f_trend=trend, stop_ref=sref, stop_buf=sbuf, stop_floor=sfl)
        coupled += is_valid(v)
    return n * coupled


def count_table():
    return {s: count_versions(s) for s in SETUPS}


def version_id(v):
    return "v" + hashlib.sha1(json.dumps({k: v.get(k) for k in ALL_KEYS}, sort_keys=True, separators=(",", ":")).encode()).hexdigest()[:12]


def make_version(setup, **kw):
    v = {k: None for k in ALL_KEYS}
    v.update(FILTER_OFF)
    v.update(DEFAULTS)
    v["setup"] = setup
    v.update(kw)
    for k_ in ("prior_move", "bo_candle", "bo_volz"):
        if k_ in SETUP_DIALS[setup] and v[k_] is None:
            v[k_] = "off"
    return v


# ---------------------------------------------------------------------------------------------- spread set (vectorised greedy)
def _draw_matrix(setup, n, rng):
    """n random draws (uniform per dial) as an int matrix over this setup's dial list (+ confirm_window); rows that break validity are
    dropped. confirm_window / stop_buf are coupled: they are forced to None / 0.0 where they do not apply."""
    dials = list(SETUP_DIALS[setup]) + list(SHARED) + ["confirm_window"]
    allvals = [list(SETUP_DIALS[setup][d]) if d in SETUP_DIALS[setup] else (list(CONFIRM_WINDOWS) + [None] if d == "confirm_window" else list(SHARED[d]))
               for d in dials]
    M = np.stack([rng.integers(3 if d == "confirm_window" else len(vals), size=n) for d, vals in zip(dials, allvals)], axis=1).astype(np.int16)
    col = {d: i for i, d in enumerate(dials)}
    val = lambda d: np.array(allvals[col[d]], dtype=object)[M[:, col[d]]]
    later = np.isin(val("confirm"), LATER_CONFIRM)
    M[~later, col["confirm_window"]] = 3                        # None
    fixed = np.isin(val("stop_ref"), FIXED_STOPS)
    M[fixed, col["stop_buf"]] = 0
    M[np.isin(val("stop_ref"), FLOORLESS), col["stop_floor"]] = 0
    ok = np.ones(n, bool)
    ok &= ~((val("trigger") == "lower") & (val("tf") != "W"))
    ok &= ~((val("confirm") == "lower_bos") & (val("trigger") != "lower"))
    if setup not in CLOSE_BACK_SETUPS:
        ok &= val("confirm") != "close_back"
    if setup != "breakout":
        ok &= ~later
    if setup in NO_LIMIT_SETUPS:
        ok &= val("entry") != "limit"
    if setup != "fair_value_gap":
        ok &= val("stop_ref") != "fvg_mid"
    ok &= ~((val("f_trend") == "higher") & (val("tf") != "D"))
    if setup != "breakout":
        ok &= val("f_fresh") != "on"
    return dials, allvals, M[ok]


def row_to_version(setup, dials, allvals, row):
    kw = {d: allvals[i][row[i]] for i, d in enumerate(dials)}
    return make_version(setup, **kw)


def spread_set(setup, n, seed, step=400, ref_draws=300000):
    """n versions of one setup whose dial values appear about as often as random valid draws would give them. Greedy: take the next `step`
    random valid candidates, add the one that brings every dial's value shares closest to the target shares (target = marginal shares of
    a large random valid sample); no duplicates."""
    rng = np.random.default_rng(seed)
    dials, allvals, ref = _draw_matrix(setup, ref_draws, rng)
    nv = [len(v) for v in allvals]
    tgt = [np.bincount(ref[:, i], minlength=nv[i]) / ref.shape[0] for i in range(len(dials))]
    counts = [np.zeros(nv[i]) for i in range(len(dials))]
    chosen, seen, i_pool = [], set(), 0
    pool = np.zeros((0, len(dials)), dtype=np.int16)
    while len(chosen) < n:
        while pool.shape[0] - i_pool < step:
            _, _, more = _draw_matrix(setup, 200000, rng)
            pool = np.vstack([pool[i_pool:], more])
            i_pool = 0
        cand = pool[i_pool:i_pool + step]
        i_pool += step
        m = len(chosen) + 1
        gain = np.zeros(cand.shape[0])
        for i in range(len(dials)):
            gain += (tgt[i] * m - counts[i])[cand[:, i]]
        for j in np.argsort(-gain):
            key = cand[j].tobytes()
            if key in seen:
                continue
            seen.add(key)
            chosen.append(cand[j].copy())
            for i in range(len(dials)):
                counts[i][cand[j, i]] += 1
            break
    shares = {d: {str(allvals[i][a]): float(counts[i][a] / n) for a in range(nv[i])} for i, d in enumerate(dials)}
    target = {d: {str(allvals[i][a]): float(tgt[i][a]) for a in range(nv[i])} for i, d in enumerate(dials)}
    return [row_to_version(setup, dials, allvals, r) for r in chosen], shares, target


# ---------------------------------------------------------------------------------------------- common set and as-traded sample
USUAL = dict(k=3, tol=0.25, touches=2, shape="line", age=60, window=10, flip_mode="first", pb_depth=1.0, sweep_depth=0.15, reclaim_bars=1,
             fvg_min=0.25, prior_move="off", bo_candle="off", bo_volz="off")
USUAL_SHARED = dict(trigger="same", confirm="none", stop_buf=0.1, stop_mode="hard", exit_choch="hold", time_exit="10")
COMMON_ONE_FILTER = (("f_trend", "setup"), ("f_results", "skip"), ("f_regime", "not_flush"))
COMMON_TARGETS = ("R1", "R2", "R3", "next_swing")
COMMON_STOPS = ("level", "swing")


def common_set():
    """Each setup's usual settings x its usual entries x two stops x four targets x (no filter | exactly one of three), for both charts."""
    out = []
    for setup in SETUPS:
        sd = SETUP_DIALS[setup]
        for tf in ("D", "W"):
            for entry in dial_values(setup, "entry"):
                for stop in COMMON_STOPS:
                    for tgt in COMMON_TARGETS:
                        for filt in ((),) + tuple((f,) for f in COMMON_ONE_FILTER):
                            kw = {d: USUAL[d] for d in sd}
                            if setup == "trend_line":
                                kw["touches"] = 2
                            kw.update(USUAL_SHARED)
                            kw.update(tf=tf, entry=entry, stop_ref=stop, target=tgt)
                            for f, val in filt:
                                kw[f] = val
                            v = make_version(setup, **kw)
                            if "higher" == v["f_trend"] and tf != "D":
                                v["f_trend"] = "setup"
                            assert is_valid(v), v
                            out.append(v)
    return out


def as_traded_set(n_per_setup, seed):
    """'As people trade them': 40% no filter, 40% one filter, 20% two filters; every other dial random; no duplicates."""
    rng = np.random.default_rng(seed)
    out, seen = [], set()
    for setup in SETUPS:
        got, tries = 0, 0
        while got < n_per_setup and tries < n_per_setup * 200:
            tries += 1
            kw = {}
            for d in list(SETUP_DIALS[setup]) + [x for x in SHARED if x not in FILTERS]:
                vals = SETUP_DIALS[setup][d] if d in SETUP_DIALS[setup] else dial_values(setup, d)
                kw[d] = vals[rng.integers(len(vals))]
            r = rng.random()
            nf = 0 if r < 0.4 else (1 if r < 0.8 else 2)
            pick = rng.choice(len(FILTERS), size=nf, replace=False) if nf else []
            for i in pick:
                f = FILTERS[i]
                vals = [x for x in dial_values(setup, f) if x not in (FILTER_OFF[f],)]
                if vals:
                    kw[f] = vals[rng.integers(len(vals))]
            if kw.get("confirm") in LATER_CONFIRM:
                kw["confirm_window"] = CONFIRM_WINDOWS[rng.integers(3)]
            if kw.get("stop_ref") in FIXED_STOPS:
                kw["stop_buf"] = 0.0
            if kw.get("stop_ref") in FLOORLESS:
                kw["stop_floor"] = "0"
            v = make_version(setup, **kw)
            if not is_valid(v):
                continue
            vid = version_id(v)
            if vid in seen:
                continue
            seen.add(vid)
            out.append(v)
            got += 1
    return out


# ---------------------------------------------------------------------------------------------- named versions from our research
NAMED = [
    dict(name="named_mets_flip_confluence", source="catalogue_modern_traders.md rows M01/M07/S04 (JLaw M.E.T.S.): retest of a broken swing high that flips to support, trend in force, stop just below the zone",
         mapped="flip zone retest (box 0.25 ATR, first retest within 10 bars), trend agrees on the higher chart, hard stop 0.1 ATR below the zone, target next swing, time exit 20",
         unmapped="MA confluence count (10/20 MA), light-volume condition, discretionary edge weighting (M03/M04); lab default for target/time exit",
         v=dict(setup="flip_zone", tf="D", trigger="same", k=3, tol=0.25, touches=1, shape="box", window=10, flip_mode="first", confirm="none",
                entry="next_open", stop_ref="level", stop_buf=0.1, stop_mode="hard", target="next_swing", exit_choch="hold", time_exit="20", f_trend="higher")),
    dict(name="named_mets_weekly_layer", source="catalogue_modern_traders.md rows F01/F02/F07 (JLaw multiple time frames): weekly setup, daily trigger",
         mapped="weekly flip-zone retest, daily lower-chart BOS trigger, trend agrees on setup chart, stop beyond the zone, target 3R",
         unmapped="weekly engulfing add (F07), MA layers; lab default for target",
         v=dict(setup="flip_zone", tf="W", trigger="lower", k=3, tol=0.25, touches=1, shape="box", window=10, flip_mode="first", confirm="lower_bos",
                entry="next_open", stop_ref="level", stop_buf=0.1, stop_mode="hard", target="R3", exit_choch="hold", time_exit="none", f_trend="setup")),
    dict(name="named_qullamagi_flag_breakout", source="catalogue_discretionary_smc.md Q1 (Qullamagi flag / HTF breakout, second-hand): breakout of the tight-range highs with the day's low as the stop",
         mapped="fresh breakout of a 2-touch resistance cluster, trend agrees, stop = signal-bar low, structure exit (opposite CHoCH) in place of the 10/20-MA trail, no fixed target (next swing), cap 40 bars",
         unmapped="top-1-2% 63-day rank scan, ADR floor, 10/20 MA trail and partial sale (not engine dials), buy-stop at high+1 tick (engine fills next open / limit only)",
         v=dict(setup="breakout", tf="D", trigger="same", k=3, tol=0.25, touches=2, shape="line", age=60, confirm="none", entry="next_open",
                stop_ref="wick", stop_buf=0.0, stop_mode="hard", target="next_swing", exit_choch="exit", time_exit="none", f_trend="setup", f_fresh="on")),
    dict(name="named_minervini_pivot_breakout", source="catalogue_discretionary_smc.md C1/C2/C3 (Minervini trend template + VCP pivot, Likely-grade): buy through the last tight pullback high, stop under the last low",
         mapped="fresh breakout of the last swing high (1 touch, strength 3), trend agrees, stop under the last confirmed swing low, hold with structure exit",
         unmapped="trend-template MA stack, RS rating >= 70, volume dry-up and contraction count, 7-8% stop cap",
         v=dict(setup="breakout", tf="D", trigger="same", k=3, tol=0.25, touches=1, shape="line", age=20, confirm="none", entry="next_open",
                stop_ref="swing", stop_buf=0.0, stop_mode="hard", target="next_swing", exit_choch="exit", time_exit="none", f_trend="setup", f_fresh="on")),
    dict(name="named_smc_sweep_system", source="catalogue_discretionary_smc.md S1 (liquidity sweep / Turtle Soup) with S2 CHoCH confirmation",
         mapped="pierce of the last swing low by 0.15 ATR with the close back above within 1 bar, limit back at the swept low (trade-through), stop below the wick, time exit 5 (source: close of day t+2; 5 is the nearest dial)",
         unmapped="20-day-low definition with >=4-day-old low, delivery-% and VWAP arms, 1.5 ATR14 stop skip; exit 'close above prior 10-day high'",
         v=dict(setup="sweep_reclaim", tf="D", trigger="same", k=3, sweep_depth=0.15, reclaim_bars=1, age=60, confirm="none", entry="limit",
                stop_ref="wick", stop_buf=0.0, stop_mode="hard", target="R2", exit_choch="hold", time_exit="5")),
    dict(name="named_smc_zone_system", source="catalogue_discretionary_smc.md S3 (order block) / S4 (fair value gap) and M07 zone entries",
         mapped="demand zone from a 2-5 candle impulse covering 1.5-3 ATR, limit at the zone top (trade-through), stop below the zone, target next swing, time exit 20",
         unmapped="OB = last down-close bar with displacement + BOS requirement; zone midpoint entries; 10-session validity (engine: age dial)",
         v=dict(setup="demand_zone", tf="D", trigger="same", age=60, confirm="none", entry="limit", stop_ref="level", stop_buf=0.1, stop_mode="hard",
                target="next_swing", exit_choch="hold", time_exit="20")),
    dict(name="named_fvg_midpoint", source="catalogue_discretionary_smc.md S4 (fair value gap), size >= 0.25 ATR",
         mapped="bullish FVG >= 0.25 ATR, limit back into the gap top (source entry is the 50% midpoint: engine uses the zone top), stop below the middle candle, time exit 10",
         unmapped="midpoint entry, exit 'zone top + 1 gap size'; the source's primary question is fill-rate lift, not P&L",
         v=dict(setup="fair_value_gap", tf="D", trigger="same", fvg_min=0.25, age=20, confirm="none", entry="limit", stop_ref="fvg_mid", stop_buf=0.0,
                stop_mode="hard", target="R2", exit_choch="hold", time_exit="10")),
    dict(name="named_bo100_confirm", source="design/research/books/breakouts_100_trades_transcript.md rows A1-A8, B1-B4, C1 and section F item 1 (NSE practitioner, evidence grade C: single practitioner, self-reported; every rule a hypothesis): BO100_CONFIRM 'as taught'",
         mapped="breakout of a 2-touch base cluster after a >=30% rise from the 63-bar low (A7; approximation, see rulebook), breakout bar skipped, first confirmation bar within 3 sessions (hammer / engulfing after an NR day / held gap up / EMA bounce / MA reclaim after a failed breakout = any_after_bo, A2-A6), breakout-bar DCR >= 0.7 (A8), breakout volZ >= 1.5 (LAB DEFAULT - the transcript gives no number), entry next open, hard stop 4.5% below entry (B1), sell 1/3 at day 4 then stop to breakeven (B3, middle of day 3-5), time-only no-progress exit at day 3 if no close has been above the confirmation-bar high (B4 as taught 3-4 days; the definition is a lab default, dial {3,4}), rest on a 10-EMA trail or a 12% target (B2/B5), pocket_on = Nifty50 AND NiftyMidcap150 close > SMA50 (C1, QUANT_EDGE_UPGRADE_SPEC 6.9 item 4; dials > EMA21, > EMA21 with EMA50 rising, > rising SMA200)",
         unmapped="the E1 buy-stop entry and the wait-for-extension arm of the partial (G1/G23: only stop-to-breakeven is built), the alternative no-progress definition (close back inside the base), max stop cap for the gap-up (A4), failure-rate brake (C3) is a separate filter dial f_bofail (lab default window 10, threshold 0.5), the practitioner's base-tightness judgement (A9), CAN SLIM EPS/sales filter (A14), 52-week-high distance (A15), pyramiding (A16); pocket_on uses the official Nifty 50 / Midcap 150 history with an equal-weight panel proxy only as warm-up fallback; day 3-5 / 3-4 ranges collapsed to 4 / 3 (lab choice); lab defaults, NOT as taught: volZ >= 1.5, hammer lower wick >= 2x body with DCR >= 0.65, the no-progress definition, failure-rate window 10",
         v=dict({'setup': 'breakout', 'tf': 'D', 'trigger': 'same', 'k': 3, 'tol': 0.25, 'touches': 2, 'shape': 'line', 'age': 60, 'prior_move': 'pct30_63', 'bo_candle': '0.7', 'confirm': 'any_after_bo', 'confirm_window': 3, 'entry': 'next_open', 'stop_buf': 0.0, 'stop_mode': 'hard', 'target': 'pct12', 'exit_choch': 'hold', 'time_exit': 'np3', 'partial': '4', 'trail': 'ema10', 'f_pocket': 'sma50', 'bo_volz': '1.5'}, stop_ref="pct4.5")),
    dict(name="named_bo100_confirm_adr_stop", source="same as named_bo100_confirm (breakouts_100_trades_transcript.md B1/G3): lab twin with the ADR-based stop",
         mapped="identical to named_bo100_confirm except the stop is spec 6.9 item 2's ADR twin: confirmation-bar low - 0.1 ATR, never wider than 1.5 ATR below entry (stop_ref wick_cap; ATR stands in for ADR). B1: 4.5% is < 1 ADR on volatile smallcaps and > 2 ADR on large caps; G3/G22 settles it by test",
         unmapped="same as named_bo100_confirm",
         v=dict({'setup': 'breakout', 'tf': 'D', 'trigger': 'same', 'k': 3, 'tol': 0.25, 'touches': 2, 'shape': 'line', 'age': 60, 'prior_move': 'pct30_63', 'bo_candle': '0.7', 'confirm': 'any_after_bo', 'confirm_window': 3, 'entry': 'next_open', 'stop_buf': 0.0, 'stop_mode': 'hard', 'target': 'pct12', 'exit_choch': 'hold', 'time_exit': 'np3', 'partial': '4', 'trail': 'ema10', 'f_pocket': 'sma50', 'bo_volz': '1.5'}, stop_ref="wick_cap", stop_buf=0.1)),
    dict(name="named_daily_version", source="catalogue_modern_traders.md F02 (daily primary, weekly above): the daily-chart level bounce with the weekly trend agreeing",
         mapped="daily level bounce at a 2-touch support, weekly trend agrees, rejection-candle confirmation, next open, stop below the zone, target 2R",
         unmapped="the exact 'Bare Minimum / Checklist' wording is not in our corpus (Assumption: reconstructed from F01/F02, S02) - tell me if wrong",
         v=dict(setup="level_bounce", tf="D", trigger="same", k=3, tol=0.25, touches=2, shape="box", age=60, confirm="rejection", entry="next_open",
                stop_ref="level", stop_buf=0.1, stop_mode="hard", target="R2", exit_choch="hold", time_exit="20", f_trend="higher")),
]


def named_versions():
    out = []
    for n in NAMED:
        v = make_version(n["v"]["setup"], **{k: x for k, x in n["v"].items() if k != "setup"})
        assert is_valid(v), n["name"]
        out.append(dict(name=n["name"], source=n["source"], mapped=n["mapped"], unmapped=n["unmapped"], version=v, id=version_id(v)))
    return out
