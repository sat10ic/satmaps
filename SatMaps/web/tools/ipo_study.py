"""As-of IPO breakout outcome ladder over an explicit retrospective listing cohort."""
from __future__ import annotations

import math
from collections import Counter, defaultdict
from typing import Callable, Mapping, Sequence

from adr import SPLIT_HI, SPLIT_LO

HORIZONS = (3, 5, 10, 20, 40)
AGE_BUCKETS = (
    ("d15-29", 15, 30),
    ("d30-74", 30, 75),
    ("d75-249", 75, 250),
)
ROUTER_STATES = ("EXPANDING", "CHOPPY", "UNKNOWN_HISTORY", "UNKNOWN_STATE")
SIGNAL_TYPES = ("base_breakout", "initial_high_breakout")
UNKNOWN_CLASS = "UNKNOWN_CLASS"


def _finite(value) -> float | None:
    try:
        result = float(value)
    except (TypeError, ValueError):
        return None
    return result if math.isfinite(result) else None


def _date(value) -> str:
    return value.isoformat() if hasattr(value, "isoformat") else str(value)[:10]


def age_bucket(age: int) -> str | None:
    """Zero-based exchange sessions since listing; buckets are half-open."""
    for name, start, stop in AGE_BUCKETS:
        if start <= age < stop:
            return name
    return None


def _valid_bar(bars: Mapping, i: int) -> bool:
    o, h, l, c = (_finite(bars[k][i]) for k in ("o", "h", "l", "c"))
    return bool(o and h and l and c and o > 0 and h >= l > 0 and c > 0 and l <= c <= h)


def _scale_break(bars: Mapping, i: int) -> bool:
    close = _finite(bars["c"][i])
    prev = _finite(bars["pc"][i]) if "pc" in bars else None
    if prev is None and i > 0:
        prev = _finite(bars["c"][i - 1])
    if not close or not prev or prev <= 0:
        return False
    op = _finite(bars["o"][i])
    return bool(close / prev <= SPLIT_LO or close / prev >= SPLIT_HI or
                (op is not None and (op / prev <= SPLIT_LO or op / prev >= SPLIT_HI)))


def _empty_horizon():
    return dict(n=0, median_return_pct=None, win_pct=None, mfe_n=0, median_mfe_pct=None,
                plus_2adr_before_low_close_pct=None, target_n=0, target_stopped_n=0,
                target_unknown_adr_n=0, target_unknown_base_low_n=0, target_censored_n=0,
                scale_break_excluded_n=0, missing_bar_censored_n=0, not_mature_n=0)


def _horizon_outcome(event: Mapping, bars: Mapping, bar_by_date: Mapping, market_sessions: Sequence[str],
                     fill_session_i: int, entry: float, horizon: int) -> dict:
    out = _empty_horizon()
    end_session_i = fill_session_i + horizon - 1
    if end_session_i >= len(market_sessions):
        out["not_mature_n"] = 1
        return out
    path_dates = market_sessions[fill_session_i:end_session_i + 1]
    path_indices = [bar_by_date.get(d) for d in path_dates]
    if any(i is None or not _valid_bar(bars, i) for i in path_indices):
        out["missing_bar_censored_n"] = 1
        out["target_censored_n"] = 1
        return out
    if any(_scale_break(bars, i) for i in path_indices):
        out["scale_break_excluded_n"] = 1
        out["target_censored_n"] = 1
        return out

    end_i = path_indices[-1]
    close = _finite(bars["c"][end_i])
    highs = [_finite(bars["h"][i]) for i in path_indices]
    out["n"] = 1
    out["median_return_pct"] = round((close / entry - 1) * 100, 2)
    out["win_pct"] = 100.0 if close > entry else 0.0
    out["mfe_n"] = 1
    out["median_mfe_pct"] = round((max(highs) / entry - 1) * 100, 2)

    adr_pct = _finite(event.get("adr_pct"))
    signal_close = _finite(event.get("signal_close"))
    base_low = _finite(event.get("base_low"))
    if adr_pct is None or signal_close is None or adr_pct <= 0 or signal_close <= 0:
        out["target_unknown_adr_n"] = 1
        return out
    if base_low is None or base_low <= 0:
        out["target_unknown_base_low_n"] = 1
        return out
    target = entry + 2 * (signal_close * adr_pct / 100.0)
    out["target_n"] = 1
    reached = False
    for i in path_indices:
        if _finite(bars["h"][i]) >= target:
            reached = True
            break
        if _finite(bars["c"][i]) < base_low:
            out["target_stopped_n"] = 1
            break
    out["plus_2adr_before_low_close_pct"] = 100.0 if reached else 0.0
    return out


def _router_join(signal_date: str, router_history: Mapping[str, str],
                 router_provenance: Mapping[str, str] | None) -> tuple[str, str]:
    """Router state plus provenance for one observation (as-of history join)."""
    state = router_history.get(signal_date)
    provenance = (router_provenance or {}).get(signal_date)
    if state in ("EXPANDING", "CHOPPY"):
        return state, (provenance if provenance in ("persisted", "recomputed_asof") else "recomputed_asof")
    if state == "UNKNOWN_WARMUP":
        return "UNKNOWN_STATE", "UNKNOWN_WARMUP"
    if state is None:
        return "UNKNOWN_HISTORY", "UNKNOWN_HISTORY"
    return "UNKNOWN_STATE", (provenance if provenance in ("persisted", "recomputed_asof") else "recomputed_asof")


def _base_episode(symbol: str, k: int, outcome: Mapping) -> str | None:
    """(symbol, base episode) key: the base clock is sessions since the base high (CLASS_RULES durationD, CK-277).

    The class rule takes the highest high before the current bar as the base anchor. A new high becomes that
    anchor on the following bar and therefore starts a new episode; while the same prior high is the anchor,
    repeated daily attempts stay in one episode. No fixed session window is applied.
    """
    duration = _finite(outcome.get("durationD"))
    if duration is None or duration < 0:
        return None
    return f"{symbol}:base:{int(k - int(duration))}"


def _initial_high_episode(symbol: str, level: float) -> str:
    """Initial-high episodes use CLASS_RULES.initialHighSessions; the level is fixed after that window."""
    return f"{symbol}:initial_high:{level:.6f}"


def build_study(listings: Sequence[Mapping], bars_by_symbol: Mapping[str, Mapping], market_sessions: Sequence,
                router_history: Mapping[str, str], evaluate_fn: Callable, class_labels: Mapping[str, str],
                *, reference_meta: Mapping | None = None,
                router_provenance: Mapping[str, str] | None = None) -> dict:
    """Build the listing-age × class × router × signal-type ladder.

    `evaluate_fn` must be the producer's existing point-in-time evaluator. A signal is
    an as-of-close base setup whose existing buy point is still unbroken; the next
    exchange session's high may trigger its order. This records the original level
    touch, not a close-confirmed breakout bought the following session.

    Attempts are de-duplicated to one event per (symbol, base/breakout episode). The
    episode key comes from the existing class fields: a base episode is the base high
    anchor (`durationD` sessions before the current bar, the CK-277 base clock), so a
    new base high moves the anchor and starts a new episode, while a maturing base does
    not. The initial-high level is fixed by CLASS_RULES.initialHighSessions, so it yields
    one episode per symbol. Raw attempts are counted separately in every cell and in
    diagnostics.
    """
    sessions = sorted({_date(x) for x in market_sessions})
    session_i = {d: i for i, d in enumerate(sessions)}
    class_codes = tuple(class_labels) + (UNKNOWN_CLASS,)
    class_name = dict(class_labels); class_name[UNKNOWN_CLASS] = "Unknown class at signal"
    cell_map: dict[tuple[str, str, str, str], list[dict]] = defaultdict(list)
    raw_cell_counts: Counter = Counter()
    raw_state_counts: Counter = Counter()
    raw_provenance_counts: Counter = Counter()
    raw_signal_counts: Counter = Counter()
    listing_rows = []
    events = []
    coverage = Counter()
    eval_errors = 0
    raw_attempts = 0
    episode_fallbacks = 0

    for listing in listings:
        symbol = str(listing.get("symbol") or "").strip()
        listed_on = _date(listing.get("listed_on") or "")
        raw = bars_by_symbol.get(symbol)
        row = dict(symbol=symbol, listed_on=listed_on,
                   identity_match=bool(listing.get("identity_match", False)),
                   identity_first_seen_at=listing.get("identity_first_seen_at"),
                   identity_state=listing.get("identity_state"),
                   identity_origin=listing.get("identity_origin"),
                   identity_source_as_of=listing.get("identity_source_as_of"),
                   identity_replay_label=listing.get("identity_replay_label"),
                   price_bars=0, first_price_date=None, last_price_date=None, status=None)
        if not raw or not raw.get("d"):
            row["status"] = "missing_price_history"
            coverage[row["status"]] += 1
            listing_rows.append(row)
            continue
        dates = [_date(x) for x in raw["d"]]
        row.update(price_bars=len(dates), first_price_date=dates[0], last_price_date=dates[-1])
        listed_session_i = session_i.get(listed_on)
        if listed_session_i is None:
            row["status"] = "missing_listing_session"
            coverage[row["status"]] += 1
            listing_rows.append(row)
            continue
        try:
            start = dates.index(listed_on)
        except ValueError:
            row["status"] = "missing_listing_day_bar"
            coverage[row["status"]] += 1
            listing_rows.append(row)
            continue
        bars = {key: list(values[start:]) for key, values in raw.items() if isinstance(values, (list, tuple))}
        if not all(len(bars.get(k, [])) == len(bars["d"]) for k in ("o", "h", "l", "c", "v")):
            row["status"] = "misaligned_price_arrays"
            coverage[row["status"]] += 1
            listing_rows.append(row)
            continue
        row["status"] = "observed_listing_day"
        coverage[row["status"]] += 1
        listing_rows.append(row)
        history_valid = True
        seen_episodes = set()
        for k, raw_date in enumerate(bars["d"]):
            signal_date = _date(raw_date)
            global_i = session_i.get(signal_date)
            if global_i is None:
                continue
            age = global_i - listed_session_i
            age_key = age_bucket(age)
            if age_key is None or k == 0 or not history_valid:
                history_valid = history_valid and _valid_bar(bars, k)
                continue
            if not _valid_bar(bars, k):
                history_valid = False
                continue
            try:
                outcome = evaluate_fn(bars, k, {"kind": "ipo", "issue": None}, listed_on, None)
            except (IndexError, KeyError, TypeError, ValueError, ZeroDivisionError):
                eval_errors += 1
                history_valid = False
                continue
            cls = outcome.get("baseClass") or UNKNOWN_CLASS
            state, provenance = _router_join(signal_date, router_history, router_provenance)
            signal_specs = []
            trigger = _finite(outcome.get("pivot"))
            signal_close = _finite(outcome.get("close"))
            if (outcome.get("inBaseC") and trigger is not None and signal_close is not None
                    and signal_close <= trigger):
                episode = _base_episode(symbol, k, outcome)
                if episode is None:
                    episode = f"{symbol}:base_signal:{signal_date}"
                    episode_fallbacks += 1
                signal_specs.append(("base_breakout", trigger,
                                     "prior 20-session buy point from build_ipo.evaluate", episode))
            initial = outcome.get("initialHigh") or {}
            initial_trigger = _finite(initial.get("level"))
            if initial_trigger is not None and signal_close is not None and signal_close < initial_trigger:
                signal_specs.append(("initial_high_breakout", initial_trigger,
                                     "first-session-period high from CLASS_RULES",
                                     _initial_high_episode(symbol, initial_trigger)))
            for signal_type, trigger, trigger_basis, episode in signal_specs:
                raw_attempts += 1
                raw_cell_counts[(cls, age_key, state, signal_type)] += 1
                raw_state_counts[state] += 1
                raw_provenance_counts[provenance] += 1
                raw_signal_counts[signal_type] += 1
                if episode in seen_episodes:
                    continue
                seen_episodes.add(episode)
                event = dict(
                    symbol=symbol, signal_date=signal_date, signal_age=age, age_bucket=age_key,
                    class_code=cls, class_label=class_name.get(cls, cls), router_state=state,
                    router_provenance=provenance, episode=episode,
                    signal_type=signal_type, trigger_price=trigger, trigger_basis=trigger_basis,
                    signal_close=_finite(outcome.get("close")), adr_pct=_finite(outcome.get("adr")),
                    base_low=_finite(outcome.get("baseLow")),
                    signal_adr_rs=(lambda c, a: None if c is None or a is None else c * a / 100.0)(
                        _finite(outcome.get("close")), _finite(outcome.get("adr"))),
                )
                events.append(event)
                cell_map[(cls, age_key, state, signal_type)].append(event)

    class_codes_ordered = list(class_codes)
    cells = []
    for cls in class_codes_ordered:
        for age_key, _start, _stop in AGE_BUCKETS:
            for state in ROUTER_STATES:
                for signal_type in SIGNAL_TYPES:
                    candidates = cell_map.get((cls, age_key, state, signal_type), [])
                    mode = dict(n_candidates=len(candidates), candidate_dates=[e["signal_date"] for e in candidates],
                                candidate_symbols=[e["symbol"] for e in candidates], n_filled=0, unfilled_n=0,
                                missing_fill_n=0, execution_evidence_missing_n=0, scale_break_excluded_n=0,
                                horizons={f"D{h}": _empty_horizon() for h in HORIZONS})
                    for event in candidates:
                        signal_i = session_i[event["signal_date"]]
                        fill_i = signal_i + 1
                        if fill_i >= len(sessions):
                            mode["missing_fill_n"] += 1
                            event.update(fill_status="missing_next_session", fill_date=None, entry_price=None)
                            continue
                        fill_date = sessions[fill_i]
                        bars = bars_by_symbol[event["symbol"]]
                        date_map = {_date(d): i for i, d in enumerate(bars["d"])}
                        fill_bar_i = date_map.get(fill_date)
                        if fill_bar_i is None or not _valid_bar(bars, fill_bar_i):
                            mode["missing_fill_n"] += 1
                            event.update(fill_status="missing_next_session_bar", fill_date=fill_date, entry_price=None)
                            continue
                        high = _finite(bars["h"][fill_bar_i]); volume = _finite(bars["v"][fill_bar_i])
                        op = _finite(bars["o"][fill_bar_i])
                        if high < event["trigger_price"]:
                            mode["unfilled_n"] += 1
                            event.update(fill_status="trigger_not_reached", fill_date=fill_date, entry_price=None)
                            continue
                        locked = all(abs(_finite(bars[k][fill_bar_i]) - _finite(bars["o"][fill_bar_i])) <= 1e-9
                                     for k in ("h", "l", "c"))
                        if volume is None or volume <= 0 or locked:
                            mode["execution_evidence_missing_n"] += 1
                            event.update(fill_status="execution_evidence_missing", fill_date=fill_date, entry_price=None)
                            continue
                        if op is None or _scale_break(bars, fill_bar_i):
                            if _scale_break(bars, fill_bar_i):
                                mode["scale_break_excluded_n"] += 1
                                event.update(fill_status="scale_break_at_fill", fill_date=fill_date, entry_price=None)
                            else:
                                mode["missing_fill_n"] += 1
                                event.update(fill_status="missing_open", fill_date=fill_date, entry_price=None)
                            continue
                        entry = max(op, event["trigger_price"])
                        mode["n_filled"] += 1
                        event.update(fill_status="filled", fill_date=fill_date, entry_price=round(entry, 4))
                        for horizon in HORIZONS:
                            metrics = _horizon_outcome(event, bars, date_map, sessions, fill_i, entry, horizon)
                            cell_h = mode["horizons"][f"D{horizon}"]
                            for key, value in metrics.items():
                                if key in ("median_return_pct", "median_mfe_pct") and value is not None:
                                    # One observation per de-duplicated episode; aggregate below from raw lists.
                                    cell_h.setdefault("_returns", []).append(value) if key == "median_return_pct" else cell_h.setdefault("_mfes", []).append(value)
                                elif key in ("win_pct", "plus_2adr_before_low_close_pct") and value is not None:
                                    cell_h.setdefault("_wins", []).append(value) if key == "win_pct" else cell_h.setdefault("_targets", []).append(value)
                                elif value is not None:
                                    cell_h[key] += value
                    for hdata in mode["horizons"].values():
                        returns = hdata.pop("_returns", [])
                        mfes = hdata.pop("_mfes", [])
                        wins = hdata.pop("_wins", [])
                        targets = hdata.pop("_targets", [])
                        hdata["n"] = len(returns)
                        hdata["median_return_pct"] = round(float(sorted(returns)[len(returns) // 2]) if len(returns) % 2 else
                                                               (sorted(returns)[len(returns)//2-1] + sorted(returns)[len(returns)//2]) / 2, 2) if returns else None
                        hdata["win_pct"] = round(sum(wins) / len(wins), 1) if wins else None
                        hdata["mfe_n"] = len(mfes)
                        hdata["median_mfe_pct"] = round(float(sorted(mfes)[len(mfes) // 2]) if len(mfes) % 2 else
                                                            (sorted(mfes)[len(mfes)//2-1] + sorted(mfes)[len(mfes)//2]) / 2, 2) if mfes else None
                        hdata["plus_2adr_before_low_close_pct"] = round(sum(targets) / len(targets), 1) if targets else None
                    cells.append(dict(class_code=cls, class_label=class_name.get(cls, cls), age_bucket=age_key,
                                      router_state=state, signal_type=signal_type, n_candidates=len(candidates),
                                      raw_attempts=raw_cell_counts.get((cls, age_key, state, signal_type), 0),
                                      deduped_away=max(0, raw_cell_counts.get((cls, age_key, state, signal_type), 0)
                                                       - len(candidates)),
                                      provenance_counts={key: count for key, count in Counter(
                                          e["router_provenance"] for e in candidates).items()
                                          if key in ("persisted", "recomputed_asof", "UNKNOWN_WARMUP", "UNKNOWN_HISTORY")},
                                      candidate_dates=mode["candidate_dates"], candidate_symbols=mode["candidate_symbols"],
                                      buy_stop={k: v for k, v in mode.items() if k not in ("candidate_dates", "candidate_symbols")}))

    status_counts = dict(sorted(coverage.items()))
    age_counts = Counter(e["age_bucket"] for e in events)
    signal_counts = Counter(e["signal_type"] for e in events)
    return {
        "schema": "ipo-outcome-ladder-1", "horizons": [f"D{x}" for x in HORIZONS],
        "age_buckets": [{"key": name, "start_inclusive": start, "end_exclusive": stop,
                         "basis": "zero-based NSE sessions since listing"} for name, start, stop in AGE_BUCKETS],
        "classes": [{"key": code, "label": class_name[code]} for code in class_codes_ordered],
        "router_states": list(ROUTER_STATES), "signal_types": list(SIGNAL_TYPES),
        "provenance_values": ["persisted", "recomputed_asof", "UNKNOWN_WARMUP"],
        "fill_definition": "As-of-close setup; following-session level touch fills at max(open,trigger) when high reaches trigger, volume>0, OHLC not locked; tick increment unavailable. Base setup uses existing inBaseC and prior-20-session buy point; initial-high setup uses CLASS_RULES.initialHighSessions.",
        "horizon_basis": "D3/D5/D10/D20/D40 close and MFE measured from fill session, counting fill session as day 1",
        "return_basis": "horizon close / actual filled entry - 1; unconditional among fully observed horizon bars",
        "target_basis": "entry + 2 x (signal close x signal-day canonical ADR20 percent / 100); target high tested before same-session close under Chhirag baseLow",
        "point_in_time": "signal eligibility, Chhirag class, base/initial-high levels and ADR use bars through signal close; router uses the canonical as-of market-state history (data dated on or before the session); listing identity is a retrospective current reference cohort",
        "order_cooldown_sessions": 0,
        "order_cooldown_basis": "No fixed session cooldown. Raw attempts are de-duplicated to one event per (symbol, base/breakout episode); raw attempt counts are kept per cell and in diagnostics.",
        "dedup": {
            "rule": "one event per (symbol, base/breakout episode)",
            "base_episode_key": "symbol + base-high bar (current bar index minus CLASS_RULES durationD)",
            "base_reset": "the base clock is sessions since the highest high before the bar (CK-277 durationD); a new high becomes the anchor on the next bar and starts a new episode; a maturing base (class threshold crossing) does not",
            "initial_high_episode_key": "symbol + CLASS_RULES.initialHighSessions high; the level is fixed after that window",
            "raw_attempts": raw_attempts,
            "deduped_events": len(events),
            "deduped_away": raw_attempts - len(events),
        },
        "market_index_context": "Not used by the existing class calculation: build_ipo.evaluate does not read its idx argument and classify_ipo_base uses only as-of bars and ADR. No normal-market assumption or benchmark-conditioned class is inferred.",
        "reference_meta": dict(reference_meta or {}),
        "listing_coverage": {"n_reference_rows": len(listings), "statuses": status_counts,
                             "identity_join_unmatched_n": sum(not r["identity_match"] for r in listing_rows),
                             "missing_price_symbols": sorted(r["symbol"] for r in listing_rows if r["status"] == "missing_price_history"),
                             "missing_listing_day_symbols": sorted(r["symbol"] for r in listing_rows if r["status"] == "missing_listing_day_bar"),
                             "listing_rows": listing_rows},
        "diagnostics": {"signals": len(events), "raw_attempts": raw_attempts,
                        "deduped_away": raw_attempts - len(events),
                        "episode_key_fallbacks": episode_fallbacks,
                        "signal_type_counts": dict(signal_counts),
                        "raw_signal_type_counts": dict(raw_signal_counts),
                        "age_bucket_counts": dict(age_counts), "evaluation_errors": eval_errors,
                        "router_history_source": "design/data/market_state_history_asof.jsonl (canonical as-of history)",
                        "router_history_coverage": {state: sum(1 for e in events if e["router_state"] == state) for state in ROUTER_STATES},
                        "raw_router_history_coverage": {state: raw_state_counts.get(state, 0) for state in ROUTER_STATES},
                        "router_provenance_coverage": {key: count for key, count in Counter(
                            e["router_provenance"] for e in events).items()
                            if key in ("persisted", "recomputed_asof", "UNKNOWN_WARMUP", "UNKNOWN_HISTORY")},
                        "raw_router_provenance_coverage": {key: count for key, count in raw_provenance_counts.items()
                                                           if key in ("persisted", "recomputed_asof", "UNKNOWN_WARMUP", "UNKNOWN_HISTORY")}},
        "events": events, "cells": cells,
        "evidence_status": "UNPROVEN", "use_note": "Descriptive IPO breakout outcomes; no selection or sizing rule changed.",
        "limitations": ["Listing cohort is retrospective and not point-in-time certified.",
                        "Price-history membership is not a verified complete historical IPO universe; candidates without bars remain in listing_coverage.",
                        "Daily bars cannot establish queue position or exact above-level tick execution.",
                        "No holdout claim: observations overlap the project's spent historical period."],
    }
