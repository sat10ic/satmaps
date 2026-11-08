#!/usr/bin/env python3
"""S-32 sampled analytics over normalized observations + S-31 events. Stdlib only.

Binding rules (spec §S-32): sampled observations only — never tick-exact; unknown baselines/units
stay UNAVAILABLE (never guessed); no rVol without historical intraday baselines; cohort counts are
not market breadth; unrealized P&L requires recorded fills (else unavailable, never estimated).
"""
from __future__ import annotations

import math
from datetime import datetime

UNAVAILABLE = "unavailable"
_EVENT_SCOPE_FIELDS = ("symbol", "series", "plan_version", "session")


def _t(ts: str) -> float:
    dt = datetime.fromisoformat(ts.replace("Z", "+00:00"))
    if dt.tzinfo is None:
        raise ValueError("naive exchange timestamp")
    return dt.timestamp()


def _finite(value, *, positive=False):
    return (isinstance(value, (int, float)) and not isinstance(value, bool)
            and math.isfinite(value) and (not positive or value > 0))


def _scoped_events(events):
    """Validate, deduplicate and order events from one explicit plan/session scope."""
    if not isinstance(events, list) or not events:
        return None, "event list is empty or invalid"
    scope = None
    unique = {}
    for event in events:
        if not isinstance(event, dict) or not isinstance(event.get("kind"), str) or not event.get("kind"):
            return None, "event kind or record is malformed"
        current_scope = tuple(event.get(key) for key in _EVENT_SCOPE_FIELDS)
        if not all(isinstance(value, str) and value for value in current_scope):
            return None, "event identity/session scope is missing"
        if scope is None:
            scope = current_scope
        elif current_scope != scope:
            return None, "events contain mixed identity/session scope"
        if not isinstance(event.get("id"), str) or not event["id"]:
            return None, "event ID is missing"
        try:
            stamp = _t(event.get("ts", ""))
        except (AttributeError, TypeError, ValueError):
            return None, "event timestamp is invalid"
        previous = unique.get(event["id"])
        if previous is not None:
            if previous[1] != event:
                return None, "duplicate event ID has conflicting content"
            continue
        unique[event["id"]] = (stamp, event)
    ordered = [event for _, event in sorted(unique.values(), key=lambda item: (item[0], item[1]["id"]))]
    return {key: value for key, value in zip(_EVENT_SCOPE_FIELDS, scope)}, ordered


def _session_rows(observations, observation_session, *, symbol=None, series=None,
                  plan_version=None):
    if observation_session is None or not isinstance(observations, list):
        return []
    rows = []
    for obs in observations:
        if not isinstance(obs, dict) or not obs.get("available"):
            continue
        if obs.get("session") != observation_session:
            continue
        if symbol is not None and obs.get("symbol") != symbol:
            continue
        if series is not None and obs.get("series") != series:
            continue
        if plan_version is not None and obs.get("plan_version") not in (None, plan_version):
            continue
        if not _finite(obs.get("ltp"), positive=True):
            continue
        try:
            stamp = _t(obs.get("exchange_ts", ""))
        except (AttributeError, TypeError, ValueError):
            continue
        rows.append((stamp, obs))
    rows.sort(key=lambda row: row[0])
    deduped = []
    compare_fields = ("symbol", "series", "session", "ltp", "day_open",
                      "day_high", "day_low", "day_close", "cum_volume", "cum_value",
                      "prev_close", "value_unit", "volume_unit", "price_unit")
    for stamp, obs in rows:
        if deduped and stamp == deduped[-1][0]:
            prior = deduped[-1][1]
            if any(obs.get(key) != prior.get(key) for key in compare_fields):
                return None
            continue
        deduped.append((stamp, obs))
    return deduped


def shortlist_health(frozen: list, observations: list, *, observation_session: str = None,
                     adr_by_symbol: dict = None) -> dict:
    """Per-symbol: above/below frozen trigger, distance %, ADR units when a daily ADR is known."""
    adr_by_symbol = adr_by_symbol or {}
    rows = []
    for plan in frozen:
        sym = plan.get("symbol")
        trigger = plan.get("trigger")
        row = {"symbol": sym, "trigger": trigger, "state": UNAVAILABLE}
        if not _finite(trigger, positive=True):
            row.update({"state": "inspect_only", "distance_pct": None,
                        "why": "frozen trigger missing or invalid"})
            rows.append(row)
            continue
        scoped = _session_rows(observations, observation_session, symbol=sym,
                               series=plan.get("series"), plan_version=plan.get("plan_version"))
        if scoped is None:
            row["why"] = "conflicting values at the same timestamp"
            rows.append(row)
            continue
        if scoped:
            prev = scoped[-2][1] if len(scoped) >= 2 else None
            obs = scoped[-1][1]
            ltp = obs["ltp"]
            dist_pct = (ltp - trigger) / trigger * 100.0
            row.update({
                "state": "above" if ltp > trigger else "below",
                "ltp": ltp, "distance_pct": round(dist_pct, 2),
                "adr_units": (round((ltp - plan["trigger"]) / adr_by_symbol[sym], 2)
                              if _finite(adr_by_symbol.get(sym), positive=True) else UNAVAILABLE),
                "strengthening": (None if prev is None else ltp > prev["ltp"]),
                "exchange_ts": obs.get("exchange_ts"),
                "session": observation_session,
                "source_delay_seconds": plan.get("source_delay_seconds", UNAVAILABLE),
            })
        rows.append(row)
    scope_note = ("explicit observation session %s" % observation_session
                  if observation_session is not None else "observation session not supplied")
    return {"rows": rows, "note": "sampled observations; distances are sampled, not tick-exact; " + scope_note}


def breakout_lifecycle(events: list, *, stale_gap_seconds: int = 300) -> dict:
    """Lifecycle from S-31 events: dwell between sampled timestamps + explicit gaps."""
    scope, kinds = _scoped_events(events)
    if scope is None:
        return {"state": UNAVAILABLE, "why": kinds, "path": [], "dwells": [], "gaps": [],
                "crossing_time_claim": False}
    out = {"scope": scope, "path": [e["kind"] for e in kinds], "dwells": [], "gaps": [],
           "crossing_time_claim": False}
    for a, b in zip(kinds, kinds[1:]):
        dt = _t(b["ts"]) - _t(a["ts"])
        dwell = {"from": a["kind"], "to": b["kind"], "seconds": int(dt)}
        if dt > stale_gap_seconds:
            out["gaps"].append(dwell)
        else:
            out["dwells"].append(dwell)
    hold = [e for e in kinds if e["kind"] == "OBSERVED_HOLD"]
    out["hold_sampled"] = bool(hold)  # sampled hold, explicitly NOT continuous trading
    return out


def giveback(observations: list, *, monitoring_start_ts: str,
             observation_session: str = None) -> dict:
    """Retreat from the post-monitoring observed high. Daily-high giveback is separate."""
    try:
        start = _t(monitoring_start_ts)
    except (AttributeError, TypeError, ValueError):
        return {"state": UNAVAILABLE, "why": "invalid monitoring start timestamp"}
    scoped = _session_rows(observations, observation_session)
    if scoped is None:
        return {"state": UNAVAILABLE, "why": "conflicting values at the same timestamp"}
    post = [(stamp, obs) for stamp, obs in scoped if stamp >= start]
    if not post:
        why = ("no observations in the admitted session since monitoring start"
               if observation_session is not None else "observation session not supplied")
        return {"state": UNAVAILABLE, "why": why}
    identities = {(obs.get("symbol"), obs.get("series")) for _, obs in post}
    if len(identities) != 1 or None in next(iter(identities)):
        return {"state": UNAVAILABLE,
                "why": "giveback requires one symbol and series; mixed identity is not combined"}
    high = max(obs["ltp"] for _, obs in post)
    last = post[-1][1]["ltp"]
    day_highs = [obs["day_high"] for _, obs in post if _finite(obs.get("day_high"), positive=True)]
    out = {
        "observed_high_since_monitoring": high,
        "last": last,
        "session": observation_session,
        "giveback_pct": round((high - last) / high * 100.0, 2),
        "daily_high_giveback": (round((max(day_highs) - last) / max(day_highs) * 100.0, 2)
                                if day_highs else UNAVAILABLE),
        "daily_high_note": "daily values may include pre-monitoring movement",
        "unrealized_pnl": UNAVAILABLE,
        "unrealized_pnl_why": "requires recorded fills; not estimated from sampled LTP",
    }
    return out


def peer_confirmation(peer_symbols: list, observations_by_symbol: dict, *,
                      monitoring_start_ts: str, observation_session: str = None,
                      skew_warning_seconds: int = 300) -> dict:
    """Bounded cohort: same-age/session coverage, change since monitoring start, timestamp skew."""
    try:
        start = _t(monitoring_start_ts)
    except (AttributeError, TypeError, ValueError):
        return {"cohort_size": len(peer_symbols), "covered": 0,
                "coverage_note": "same-session coverage unavailable; shortlist breadth is NOT market breadth",
                "mean_change": UNAVAILABLE, "sample_count": 0,
                "timestamp_skew_seconds": UNAVAILABLE}
    covered, changes, stamps, start_stamps, units = [], [], [], [], []
    invalid_price_unit = False
    conflicting_observation = False
    for sym in peer_symbols:
        raw_stream = observations_by_symbol.get(sym, [])
        scoped = _session_rows(raw_stream, observation_session, symbol=sym)
        if scoped is None:
            conflicting_observation = True
            continue
        series_set = {obs.get("series") for _, obs in scoped}
        if len(series_set) != 1:
            continue
        post = [(stamp, obs) for stamp, obs in scoped if stamp >= start]
        if len(post) < 2:
            continue
        base, latest = post[0][1], post[-1][1]
        unit = base.get("price_unit")
        if not unit or any(row.get("price_unit") != unit for _, row in post):
            invalid_price_unit = True
            continue
        covered.append(sym)
        changes.append(latest["ltp"] - base["ltp"])
        stamps.append(post[-1][0])
        start_stamps.append(post[0][0])
        units.append(unit)
    out = {
        "cohort_size": len(peer_symbols),
        "covered": len(covered),
        "coverage_note": ("same admitted session %s only; shortlist breadth is NOT market breadth"
                          % observation_session if observation_session is not None
                          else "observation session not supplied; shortlist breadth is NOT market breadth"),
        "mean_change": UNAVAILABLE,
        "sample_count": len(changes),
        "change_definition": "mean raw LTP (last traded price) change in source price units; not percent",
    }
    if conflicting_observation:
        out["change_reason"] = "conflicting values at the same timestamp"
    elif len(set(units)) == 1 and changes and not invalid_price_unit:
        out["change_unit"] = units[0]
    if len(stamps) >= 2:
        skew = max(max(stamps) - min(stamps), max(start_stamps) - min(start_stamps))
        out["timestamp_skew_seconds"] = int(skew)
        out["skew_warning"] = skew > skew_warning_seconds
        if conflicting_observation:
            out["change_reason"] = "conflicting values at the same timestamp"
        elif skew > skew_warning_seconds:
            out["change_reason"] = "peer observations exceed the declared timestamp-skew limit"
        elif len(set(units)) == 1 and changes and not invalid_price_unit:
            out["mean_change"] = round(sum(changes) / len(changes), 3)
        elif changes or invalid_price_unit:
            out["change_reason"] = "peer price unit is missing or differs"
    else:
        out["timestamp_skew_seconds"] = UNAVAILABLE
        if len(changes) == 1 and units and not invalid_price_unit and not conflicting_observation:
            out["mean_change"] = round(changes[0], 3)
        elif conflicting_observation:
            out["change_reason"] = "conflicting values at the same timestamp"
        elif changes and (len(set(units)) != 1 or invalid_price_unit):
            out["change_reason"] = "peer price unit is missing or differs"
    return out


def volume_pulse(observations: list, *, observation_session: str = None) -> dict:
    """Cumulative-volume increments between VALID observations. Units verified or unavailable."""
    valid = []
    if observation_session is not None and isinstance(observations, list):
        for obs in observations:
            if not isinstance(obs, dict) or not obs.get("available") or obs.get("session") != observation_session:
                continue
            value = obs.get("cum_volume")
            if not _finite(value) or value < 0:
                continue
            try:
                stamp = _t(obs.get("exchange_ts", ""))
            except (AttributeError, TypeError, ValueError):
                continue
            valid.append((stamp, obs))
    valid.sort(key=lambda row: row[0])
    deduped = []
    for stamp, obs in valid:
        if deduped and stamp == deduped[-1][0]:
            prior = deduped[-1][1]
            same = all(obs.get(key) == prior.get(key) for key in
                       ("symbol", "series", "session", "ltp", "cum_volume", "volume_unit"))
            if not same:
                return {"state": UNAVAILABLE,
                        "why": "conflicting observations at the same timestamp; increment not computed"}
            continue  # duplicate poll does not advance a sample
        deduped.append((stamp, obs))
    valid = [obs for _, obs in deduped]
    if len(valid) < 2:
        return {"state": UNAVAILABLE,
                "why": "needs >=2 valid cumulative observations; units must be verified"}
    identities = {(o.get("symbol"), o.get("series")) for o in valid}
    if len(identities) != 1 or None in next(iter(identities)):
        return {"state": UNAVAILABLE, "why": "volume pulse requires one symbol and series"}
    units = {o.get("volume_unit") for o in valid}
    if len(units) != 1 or None in units or "" in units:
        return {"state": UNAVAILABLE, "why": "volume units unverified — increments not reported"}
    if any(right["cum_volume"] < left["cum_volume"] for left, right in zip(valid, valid[1:])):
        return {"state": UNAVAILABLE, "why": "cumulative reset/correction detected — not bridged"}
    first, last = valid[0], valid[-1]
    inc = last["cum_volume"] - first["cum_volume"]
    if inc < 0:
        return {"state": UNAVAILABLE, "why": "cumulative reset/correction detected — not bridged"}
    secs = int(_t(last["exchange_ts"]) - _t(first["exchange_ts"]))
    return {
        "state": "ok",
        "increment": inc,
        "volume_unit": next(iter(units)),
        "window_seconds": secs,
        "rate_per_min": round(inc / (secs / 60.0), 1) if secs > 0 else UNAVAILABLE,
        "rvol": UNAVAILABLE,
        "rvol_why": "time-of-day rVol requires historical intraday baselines; not extrapolated",
    }


def alert_review(events: list, *, source_delay_seconds=None, observations=None,
                 outcome_horizon_seconds=None) -> dict:
    """Scoped sampled review; forward outcomes need a supplied horizon and later samples."""
    raw_event_count = len(events) if isinstance(events, list) else 0
    scope, events = _scoped_events(events)
    if scope is None:
        reason = events
        return {"state": "not_evaluated", "why": reason,
                "outcome_state": "not_evaluated", "outcome_reason": reason,
                "n": raw_event_count, "outcome_n": 0}
    counts = {}
    for e in events:
        counts[e["kind"]] = counts.get(e["kind"], 0) + 1
    failures, observeds = [], []
    for e in events:
        if e["kind"] == "OBSERVED_FAILED":
            failures.append(e)
        elif e["kind"] in ("OBSERVED_ABOVE", "OBSERVED_HOLD", "ABOVE_ON_FIRST_OBSERVATION"):
            observeds.append(e)
    ttf = []
    active_call = None
    for event in events:
        kind = event["kind"]
        if kind in ("STALE_GAP", "STALE", "UNAVAILABLE", "SESSION_GAP", "INVALIDATION_BREACHED"):
            active_call = None
        elif kind in ("ABOVE_ON_FIRST_OBSERVATION", "OBSERVED_ABOVE"):
            if active_call is None:
                active_call = event
        elif kind == "OBSERVED_FAILED":
            if active_call is not None:
                ttf.append(int(_t(event["ts"]) - _t(active_call["ts"])))
                active_call = None
    outcome_state, outcome_reason = "not_evaluated", "no authorized outcome horizon supplied"
    outcomes, outcome_missing = [], []
    if _finite(outcome_horizon_seconds, positive=True):
        outcome_state, outcome_reason = "evaluated", None
        eligible_events = 0
        for event in events:
            if event.get("kind") not in ("OBSERVED_ABOVE", "OBSERVED_HOLD", "ABOVE_ON_FIRST_OBSERVATION", "OBSERVED_FAILED"):
                continue
            eligible_events += 1
            try:
                event_ts = _t(event.get("ts", ""))
            except (AttributeError, TypeError, ValueError):
                outcome_missing.append({"id": event.get("id"), "missingness_reason": "invalid event timestamp"})
                continue
            price = event.get("price")
            scoped_obs = []
            for row in observations if isinstance(observations, list) else []:
                if (not isinstance(row, dict) or not row.get("available")
                        or any(row.get(k) != scope[k] for k in _EVENT_SCOPE_FIELDS)):
                    continue
                try:
                    stamp = _t(row.get("exchange_ts", ""))
                except (AttributeError, TypeError, ValueError):
                    continue
                if event_ts < stamp <= event_ts + outcome_horizon_seconds and _finite(row.get("ltp"), positive=True):
                    scoped_obs.append((stamp, row["ltp"]))
            scoped_obs.sort()
            if not _finite(price, positive=True) or not scoped_obs or scoped_obs[-1][0] < event_ts + outcome_horizon_seconds:
                outcome_missing.append({"id": event.get("id"), "missingness_reason": "full observation horizon not present"})
                continue
            values = [value for _, value in scoped_obs]
            outcomes.append({"id": event.get("id"), "forward_return_pct": round((values[-1] - price) / price * 100, 2),
                             "adverse_excursion_pct": round(max(0, price - min(values)) / price * 100, 2)})
        if eligible_events == 0:
            outcome_state = "not_evaluated"
            outcome_reason = "no eligible sampled alert event for prospective review"
        elif outcome_missing:
            outcome_state = "partially_evaluated" if outcomes else "not_evaluated"
            outcome_reason = "some events lack a complete sampled horizon"
    return {
        "state": "evaluated",
        "scope": scope,
        "event_counts": counts,
        "observed_above_events": len(observeds),
        "failures": len(failures),
        "false_alert_definition": "failures / (observed_above-style events) over sampled observations",
        "false_alert_rate": UNAVAILABLE,
        "false_alert_state": "not_evaluated",
        "false_alert_reason": "S-31 events do not carry a frozen call/episode denominator; raw events are not independent calls",
        "time_to_failure_seconds": ttf or UNAVAILABLE,
        "n": len(events),
        "missingness": "only sampled observations counted; gaps are not bridged",
        "source_delay_seconds": source_delay_seconds if source_delay_seconds is not None else UNAVAILABLE,
        "outcome_state": outcome_state,
        "outcome_reason": outcome_reason,
        "outcome_horizon_seconds": outcome_horizon_seconds if _finite(outcome_horizon_seconds, positive=True) else UNAVAILABLE,
        "outcome_n": len(outcomes),
        "outcomes": outcomes,
        "outcome_missingness": outcome_missing or "no missing sampled outcomes",
        "disclaimer": "sampled, prospective; a triggered alert is not a fill or realized P&L",
    }
