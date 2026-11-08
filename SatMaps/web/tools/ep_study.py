"""Point-in-time EP / delayed-EP outcome ladder from daily bars.

This is descriptive evidence only. It does not select, rank, or size trades.
"""
from __future__ import annotations

import json
import math
import os
from collections import Counter, defaultdict
from pathlib import Path
from typing import Mapping, Sequence

import numpy as np
import pandas as pd

from adr import adr20_detail, SPLIT_HI, SPLIT_LO


HORIZONS = (1, 3, 5, 10, 20, 60)
GAP_BUCKETS = ("<6%", "6-8%", "8-12%", "12-20%", "20%+")
SHAPES = ("gap", "no_gap", "unknown_shape")
ROUTER_STATES = ("EXPANDING", "CHOPPY", "UNKNOWN_HISTORY", "UNKNOWN_STATE")
COHORTS = ("EP", "dEP")


def load_router_history(directory: str | os.PathLike | None = None, cache_paths: Sequence[str | os.PathLike] = (),
                       sample_from: str | None = None, sample_to: str | None = None,
                       history_path: str | os.PathLike | None = None) -> tuple[dict[str, str], dict[str, str], dict]:
    """Load the canonical as-of router history shared by the EP and IPO studies.

    The join source is `design/data/market_state_history_asof.jsonl` through
    `market_state_history.study_router_history()`. `directory` and `cache_paths` are kept only so
    old callers still resolve; neither is read. Provenance per session is `persisted`,
    `recomputed_asof`, or `UNKNOWN_WARMUP`.
    """
    import market_state_history as MSH

    history = MSH.study_router_history(history_path) if history_path is not None else MSH.study_router_history()
    states = dict(history["states"])
    provenance = dict(history["provenance"])
    dates = sorted(states)
    in_window = lambda d: (sample_from is None or d >= sample_from) and (sample_to is None or d <= sample_to)
    window_dates = [d for d in dates if in_window(d)]
    info = {
        "sources": history["sources"],
        "sessions": history["sessions"], "from": history["from"], "to": history["to"],
        "persisted_sessions": history["persisted_sessions"],
        "recomputed_sessions": history["recomputed_sessions"],
        "resolved_sessions_in_sample_window": len(window_dates),
        "router_counts_in_sample_window": {
            state: sum(states[d] == state for d in window_dates)
            for state in ("EXPANDING", "CHOPPY", "UNKNOWN_WARMUP", "UNKNOWN")},
        "provenance_counts_in_sample_window": {
            source: sum(provenance[d] == source for d in window_dates)
            for source in MSH.STUDY_ROUTER_PROVENANCE},
        "invalid_files": [],
        "point_in_time_basis": history["point_in_time_basis"],
        "missing_policy": history["missing_policy"],
        "legacy_persisted_dirs_read": False,
        "cache_paths_ignored": [Path(p).name for p in cache_paths],
    }
    return states, provenance, info


def _number(value):
    try:
        out = float(value)
    except (TypeError, ValueError):
        return None
    return out if math.isfinite(out) else None


def _gap_bucket(gap):
    if gap is None:
        return "<6%"
    if gap < 6:
        return "<6%"
    if gap < 8:
        return "6-8%"
    if gap < 12:
        return "8-12%"
    if gap < 20:
        return "12-20%"
    return "20%+"


def _shape(event):
    shape = str(event.get("shape") or "").lower()
    if shape in ("gap", "no_gap"):
        return shape
    if shape == "burst":
        return "no_gap"
    return "unknown_shape"


def _date(value):
    return str(value)[:10]


def _delayed_anchor(event_index: int, arrays: dict[str, np.ndarray], rules: Mapping):
    """First configured delayed-session satisfying the producer's rule as of that close."""
    opens, highs, lows, closes = (arrays[k] for k in ("open", "high", "low", "close"))
    event_low, event_high, event_close = lows[event_index], highs[event_index], closes[event_index]
    if not all(np.isfinite(x) for x in (event_low, event_high, event_close)) or event_high < event_low:
        return None
    hold = event_low + float(rules["hold"]) * (event_high - event_low)
    first_age, last_age = int(rules["dEpMin"]), int(rules["dEpMax"])
    for i in range(event_index + first_age, min(len(closes), event_index + last_age + 1)):
        # Existing build_ep state_at() is sticky: any intervening close below the EP day low breaks it.
        path = closes[event_index + 1:i + 1]
        if not np.isfinite(closes[i]) or (len(path) and np.any(path < event_low)):
            continue
        if i < 19 or not np.all(np.isfinite(closes[i - 19:i + 1])):
            continue
        sma20 = float(np.mean(closes[i - 19:i + 1]))
        drift = (closes[i] / event_close - 1.0) * 100.0
        if closes[i] >= hold and closes[i] >= sma20 and drift <= float(rules["dEpDrift"]):
            return i
    return None


def _adr_pct(arrays: dict[str, np.ndarray], index: int):
    result = adr20_detail(arrays["high"][:index + 1], arrays["low"][:index + 1],
                          arrays["close"][:index + 1], arrays["open"][:index + 1])
    return _number(result.value)


def _entry_outcomes(arrays, anchor_i, source_i, adr_pct, horizons):
    opens, highs, lows, closes = (arrays[k] for k in ("open", "high", "low", "close"))
    dates = arrays["dates"]
    if anchor_i + 1 >= len(dates):
        return {"candidate": True, "filled": {}, "missing_fill": {"day2_open": 1, "day2_high_touch": 1},
                "execution_unknown": {}, "unfilled": {}}
    fill_i = anchor_i + 1
    o2, h2 = opens[fill_i], highs[fill_i]
    filled = {}
    lows = arrays["low"]
    closes = arrays["close"]
    volume = arrays["volume"][fill_i] if "volume" in arrays else np.nan
    ohlc_valid = all(np.isfinite(x) and x > 0 for x in (o2, h2, lows[fill_i], closes[fill_i]))
    locked = ohlc_valid and all(abs(float(x) - float(o2)) <= 1e-9 for x in (h2, lows[fill_i], closes[fill_i]))
    execution_ok = ohlc_valid and np.isfinite(volume) and volume > 0 and not locked
    missing_fill = {"day2_open": 0, "day2_high_touch": 0}
    execution_unknown = {"day2_open": 0, "day2_high_touch": 0}
    unfilled = {"day2_open": 0, "day2_high_touch": 0}
    if not ohlc_valid:
        missing_fill["day2_open"] = 1
    elif not execution_ok:
        execution_unknown["day2_open"] = 1
    else:
        filled["day2_open"] = float(o2)
    trigger = highs[anchor_i]
    if not ohlc_valid or not np.isfinite(trigger) or trigger <= 0:
        missing_fill["day2_high_touch"] = 1
    elif h2 < trigger:
        unfilled["day2_high_touch"] = 1
    elif not execution_ok:
        execution_unknown["day2_high_touch"] = 1
    else:
        filled["day2_high_touch"] = float(max(o2, trigger))
    return {"candidate": True, "filled": filled, "missing_fill": missing_fill,
            "execution_unknown": execution_unknown, "unfilled": unfilled, "fill_index": fill_i,
            "anchor_index": anchor_i, "source_index": source_i, "anchor_low": float(lows[anchor_i]),
            "adr_pct": adr_pct}


def _scale_break(arrays, lo, hi):
    """Same open/close ratio guard as archetypes.scale_break, without rebuilding Bars per cell."""
    closes, opens = arrays["close"], arrays["open"]
    for j in range(max(1, lo), min(hi, len(closes) - 1) + 1):
        previous = closes[j - 1]
        if not (np.isfinite(previous) and previous > 0):
            continue
        for value in (closes[j], opens[j]):
            if np.isfinite(value) and (value / previous <= SPLIT_LO or value / previous >= SPLIT_HI):
                return True
    return False


def _outcome(arrays, entry, fill_i, source_i, anchor_low, adr_pct, horizon):
    end = fill_i + horizon - 1
    if end >= len(arrays["dates"]):
        return None
    if _scale_break(arrays, max(1, source_i), end):
        return {"excluded": "scale_break"}
    closes, highs = arrays["close"], arrays["high"]
    path_close = closes[fill_i:end + 1]
    path_high = highs[fill_i:end + 1]
    if not (np.isfinite(entry) and entry > 0 and np.all(np.isfinite(path_close)) and np.all(np.isfinite(path_high))):
        return {"excluded": "invalid_bar"}
    anchor_close = closes[fill_i - 1]
    adr_rs = (float(anchor_close) * adr_pct / 100.0
              if adr_pct is not None and adr_pct > 0 and np.isfinite(anchor_close) and anchor_close > 0 else None)
    target_price = None if adr_rs is None else entry + 2.0 * adr_rs
    target_hit = False
    stopped = False
    if target_price is not None and np.isfinite(anchor_low):
        for c, h in zip(path_close, path_high):
            if h >= target_price:
                target_hit = True
                break
            if c < anchor_low:
                stopped = True
                break
    return {
        "return_pct": (float(path_close[-1]) / entry - 1.0) * 100.0,
        "mfe_pct": (float(np.max(path_high)) / entry - 1.0) * 100.0,
        "target_hit": target_hit,
        "target_stopped": stopped,
        "target_known": adr_rs is not None,
    }


def _summarize(records):
    returns = [r["return_pct"] for r in records if "return_pct" in r]
    mfes = [r["mfe_pct"] for r in records if "mfe_pct" in r]
    target = [r for r in records if r.get("target_known")]
    return {
        "n": len(returns),
        "median_return_pct": round(float(np.median(returns)), 2) if returns else None,
        "win_pct": round(100.0 * sum(x > 0 for x in returns) / len(returns), 2) if returns else None,
        "median_mfe_pct": round(float(np.median(mfes)), 2) if mfes else None,
        "plus_2adr_before_low_close_pct": round(100.0 * sum(r["target_hit"] for r in target) / len(target), 2) if target else None,
        "target_n": len(target),
        "target_stopped_n": sum(r.get("target_stopped", False) for r in target),
        "target_unknown_adr_n": sum(not r.get("target_known", False) for r in records if "return_pct" in r),
    }


def _empty_cell(cohort, state, gap, shape):
    return {
        "cohort": cohort, "router_state": state, "gap_bucket": gap, "shape": shape,
        "n_candidates": 0, "candidate_dates": [],
        "day2_open": {"n_filled": 0, "unfilled_n": 0, "missing_fill_n": 0, "execution_evidence_missing_n": 0,
                       "horizons": {f"D{h}": {**_summarize([]), "scale_break_excluded_n": 0, "not_mature_n": 0}
                                    for h in HORIZONS}},
        "day2_high_touch": {"n_filled": 0, "unfilled_n": 0, "missing_fill_n": 0, "execution_evidence_missing_n": 0,
                             "trigger_basis": "day-1-high touch; tick increment unavailable",
                             "horizons": {f"D{h}": {**_summarize([]), "scale_break_excluded_n": 0, "not_mature_n": 0}
                                          for h in HORIZONS}},
    }


def build_ladder(events: Sequence[Mapping], daily, router_by_date: Mapping[str, str], router_history_info: Mapping | None = None,
                 delayed_rules: Mapping | None = None, sample_from: str | None = None, sample_to: str | None = None,
                 router_provenance_by_date: Mapping[str, str] | None = None) -> dict:
    """Build all EP/dEP cells from raw bars and exact-date persisted router states."""
    if not delayed_rules or not {"dEpMin", "dEpMax", "dEpDrift", "hold"}.issubset(delayed_rules):
        raise ValueError("delayed_rules must come from build_ep.R (dEpMin, dEpMax, dEpDrift, hold)")
    frame = daily if isinstance(daily, pd.DataFrame) else pd.DataFrame(daily)
    required = {"symbol", "date", "open", "high", "low", "close"}
    if not required.issubset(frame.columns):
        raise ValueError("daily bars require symbol, date, open, high, low, close")
    # build_ep.load() already de-duplicates and sorts this frame. Avoid a full-universe copy here.
    if not isinstance(daily, pd.DataFrame):
        frame = frame.drop_duplicates(["symbol", "date"]).sort_values(["symbol", "date"])
    events_by_symbol = defaultdict(list)
    missing_symbols = 0
    for event in events:
        symbol = str(event.get("s") or event.get("symbol") or "")
        if symbol:
            events_by_symbol[symbol].append(event)
        else:
            missing_symbols += 1
    pending = defaultdict(list)
    unknown_dates = set()
    bad_anchors = 0
    scale_check_excluded_candidates = 0

    for raw_symbol, group in frame.groupby("symbol", sort=False):
        symbol = str(raw_symbol)
        symbol_events = events_by_symbol.pop(symbol, [])
        if not symbol_events:
            continue
        dates = [_date(x) for x in group.date.tolist()]
        index_by_date = {d: i for i, d in enumerate(dates)}
        arrays = {"dates": dates}
        for name, col in (("open", "open"), ("high", "high"), ("low", "low"), ("close", "close"), ("volume", "volume")):
            if col in group:
                arrays[name] = pd.to_numeric(group[col], errors="coerce").to_numpy(dtype=float)
            else:
                arrays[name] = np.full(len(group), np.nan)
        for event in symbol_events:
            event_date = _date(event.get("d") or event.get("date") or "")
            source_i = index_by_date.get(event_date)
            if source_i is None:
                bad_anchors += 1
                continue
            gap = _number(event.get("gap"))
            if gap is None:
                prev = arrays["close"][source_i - 1] if source_i > 0 else np.nan
                op = arrays["open"][source_i]
                gap = (op / prev - 1) * 100 if np.isfinite(prev) and prev > 0 and np.isfinite(op) else None
            bucket = _gap_bucket(gap)
            shape = _shape(event)
            anchors = (("EP", source_i), ("dEP", _delayed_anchor(source_i, arrays, delayed_rules)))
            for cohort, anchor_i in anchors:
                if anchor_i is None:
                    continue
                anchor_date = dates[anchor_i]
                if sample_from and anchor_date < sample_from:
                    continue
                if sample_to and anchor_date > sample_to:
                    continue
                router = router_by_date.get(anchor_date)
                provenance = (router_provenance_by_date or {}).get(anchor_date)
                if router in ("EXPANDING", "CHOPPY"):
                    state = router
                    if provenance not in ("persisted", "recomputed_asof"):
                        provenance = "recomputed_asof"
                elif router == "UNKNOWN_WARMUP":
                    state = "UNKNOWN_STATE"
                    provenance = "UNKNOWN_WARMUP"
                elif router is not None:
                    state = "UNKNOWN_STATE"
                    if provenance not in ("persisted", "recomputed_asof"):
                        provenance = "recomputed_asof"
                else:
                    state = "UNKNOWN_HISTORY"
                    provenance = "UNKNOWN_HISTORY"
                adr = _adr_pct(arrays, anchor_i)
                outcome = _entry_outcomes(arrays, anchor_i, source_i, adr, HORIZONS)
                if outcome.get("fill_index") is not None:
                    scale_hi = min(len(dates) - 1, outcome["fill_index"] + max(HORIZONS) - 1)
                    if _scale_break(arrays, max(1, source_i), scale_hi):
                        scale_check_excluded_candidates += 1
                candidate = {
                    "cohort": cohort, "router_state": state, "gap_bucket": bucket, "shape": shape,
                    "provenance": provenance,
                    "anchor_date": anchor_date, "source_event_date": event_date,
                    "arrays": arrays, "anchor_i": anchor_i, "source_i": source_i,
                    "adr_pct": adr, "outcome": outcome,
                }
                pending[(cohort, state, bucket, shape)].append(candidate)
                if state == "UNKNOWN_HISTORY":
                    unknown_dates.add(anchor_date)
    missing_symbols += sum(len(rows) for rows in events_by_symbol.values())

    all_states = ROUTER_STATES
    cells = []
    for cohort in COHORTS:
        for state in all_states:
            for gap in GAP_BUCKETS:
                for shape in SHAPES:
                    cell = _empty_cell(cohort, state, gap, shape)
                    members = pending.get((cohort, state, gap, shape), [])
                    cell["n_candidates"] = len(members)
                    cell["candidate_dates"] = sorted(x["anchor_date"] for x in members)
                    prov = Counter(x["provenance"] for x in members)
                    cell["provenance_counts"] = {key: prov[key] for key in
                                                 ("persisted", "recomputed_asof", "UNKNOWN_WARMUP", "UNKNOWN_HISTORY")
                                                 if prov[key]}
                    for mode in ("day2_open", "day2_high_touch"):
                        out = cell[mode]
                        out["missing_fill_n"] = sum(x["outcome"].get("missing_fill", {}).get(mode, 0) for x in members)
                        out["unfilled_n"] = sum(x["outcome"].get("unfilled", {}).get(mode, 0) for x in members)
                        out["execution_evidence_missing_n"] = sum(
                            x["outcome"].get("execution_unknown", {}).get(mode, 0) for x in members)
                        out["n_filled"] = sum(mode in x["outcome"]["filled"] for x in members)
                        for horizon in HORIZONS:
                            key = f"D{horizon}"
                            records = []
                            scale_n = not_mature_n = 0
                            for x in members:
                                price = x["outcome"]["filled"].get(mode)
                                if price is None:
                                    continue
                                result = _outcome(x["arrays"], price, x["outcome"]["fill_index"], x["source_i"],
                                                  x["outcome"]["anchor_low"], x["adr_pct"], horizon)
                                if result is None:
                                    not_mature_n += 1
                                elif result.get("excluded") == "scale_break":
                                    scale_n += 1
                                elif result.get("excluded"):
                                    not_mature_n += 1
                                else:
                                    records.append(result)
                            out["horizons"][key] = {**_summarize(records),
                                                   "scale_break_excluded_n": scale_n,
                                                   "not_mature_n": not_mature_n}
                    cells.append(cell)
    source_events = [e for e in events
                     if (not sample_from or _date(e.get("d") or e.get("date") or "") >= sample_from)
                     and (not sample_to or _date(e.get("d") or e.get("date") or "") <= sample_to)]
    catalyst_counts = {kind: sum(str(e.get("type") or "Unknown") == kind for e in source_events)
                       for kind in ("EP", "Thrust", "Unknown")}
    return {
        "schema": "ep-horizon-ladder.v1",
        "horizons": [f"D{h}" for h in HORIZONS],
        "horizon_basis": "fill session is D1; Dn close is the nth session including the fill session",
        "cohorts": {"EP": "original producer event day", "dEP": f"first D{delayed_rules['dEpMin']}-D{delayed_rules['dEpMax']} close meeting the producer's existing held / SMA20 / <= {delayed_rules['dEpDrift']}% drift rule"},
        "gap_buckets": list(GAP_BUCKETS), "shapes": list(SHAPES), "router_states": list(ROUTER_STATES),
        "provenance_values": ["persisted", "recomputed_asof", "UNKNOWN_WARMUP"],
        "provenance_note": "Per-observation router provenance: persisted / recomputed_asof / UNKNOWN_WARMUP; "
                           "UNKNOWN_HISTORY marks a date absent from the as-of history. Each cell carries provenance_counts.",
        "fill_definitions": {
            "day2_open": "next session open after the cohort's signal day; requires positive volume and non-locked OHLC",
            "day2_high_touch": "next-session high reaches signal-day high; fill=max(next open, signal-day high); requires positive volume and non-locked OHLC; tick increment unavailable",
        },
        "return_basis": "unconditional fill-price-to-horizon-close return; continues after a close below signal-day low",
        "mfe_basis": "maximum high from fill session through and including horizon close, relative to fill price",
        "target_basis": "entry + 2 x (signal-day close x signal-day ADR20 percent / 100) before a close below signal-day low; a same-session high target touch is tested before that session's close",
        "split_check": "existing archetypes.scale_break thresholds (open/close vs prior close) on raw bars; affected horizon observations excluded and counted; no price back-adjustment",
        "point_in_time": "dEP eligibility uses bars through its formation close only; router uses the canonical as-of market-state history (data dated on or before the session); missing dates remain UNKNOWN_HISTORY; daily OHLCV cannot establish queue position",
        "n_note": "Each cell includes n_candidates, provenance_counts, n_filled, unfilled_n, missing_fill_n, execution_evidence_missing_n and per-horizon n; n < 30 is left for presentation to grey",
        "sample_window": {"from": sample_from, "to": sample_to, "dEP_source_buffer_sessions": int(delayed_rules["dEpMax"])},
        "evidence_status": "UNPROVEN",
        "event_provenance": {
            "price_pattern_event_count": len(source_events),
            "catalyst_status_counts": catalyst_counts,
            "semantics": "The producer detects EP-shaped gap/burst price events. EP is news-confirmed; Thrust means no filing found while news data covers the date; Unknown means news coverage/date is unavailable. All categories remain in the same price-pattern cohort.",
        },
        "use_note": "descriptive study only; no entry selection, veto, sizing, or strategy-performance claim",
        "caveat": "2025-11-01..2026-10-27 is a spent period; this study makes no holdout claim",
        "unknown_history_dates": sorted(unknown_dates),
        "router_history": dict(router_history_info or {"sources": ["design/data/market_state_history_asof.jsonl"],
                                                        "sessions": len(router_by_date),
                                                        "missing_policy": "UNKNOWN_HISTORY; no state is backfilled or recomputed"}),
        "diagnostics": {"events_missing_symbol_bars": missing_symbols, "events_missing_anchor_bar": bad_anchors,
                        "scale_check_candidates_flagged": scale_check_excluded_candidates,
                        "provenance_counts": dict(sorted(Counter(
                            x["provenance"] for members in pending.values() for x in members).items()))},
        "cells": cells,
    }
