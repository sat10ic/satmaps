#!/usr/bin/env python3
"""Deterministic observation-state machine (S-31). Stdlib only. Replay-first; no wall clock.

Spec: design/DELAYED_SHORTLIST_MONITOR_SPEC_2026-10-02.md §S-31.
Rules encoded (binding):
- First snapshot already above a level is ABOVE_ON_FIRST_OBSERVATION — NOT a crossing.
- A cross needs successive valid fresh observations, same identity/plan, strictly increasing
  distinct exchange timestamps, gap <= stale_gap_seconds. Duplicate polls never increment counters.
- HOLD = >= hold_samples distinct samples at least hold_min_gap_seconds apart (not continuous trading).
- Stale gaps are exposed and never bridged into crossings/failure/reclaim paths.
- Failure requires an observed prior breakout, then a later fresh move back below the frozen level.
- Invalidation breach is timely: never delayed to satisfy a hold counter.
- Out-of-order / future-dated / wrong-session / unavailable inputs are suppressed with reasons.
"""
from __future__ import annotations

import hashlib
import json
import math
import os
from datetime import datetime

DEFAULTS = {
    "near_band_pct": 1.0,          # % distance to trigger counted as NEAR_LEVEL (provisional)
    "hold_samples": 2,             # distinct samples required for OBSERVED_HOLD (provisional)
    "hold_min_gap_seconds": 60,    # min gap between those samples (provisional)
    "stale_gap_seconds": 300,      # gap beyond this = STALE; chain counters reset (provisional)
}

STATES = ("WATCHING", "NEAR_LEVEL", "ABOVE_ON_FIRST_OBSERVATION", "OBSERVED_ABOVE",
          "OBSERVED_HOLD", "OBSERVED_FAILED", "OBSERVED_RECLAIM", "INVALIDATION_BREACHED", "STALE")


def _ts(obs: dict) -> float:
    dt = datetime.fromisoformat(obs["exchange_ts"].replace("Z", "+00:00"))
    if dt.tzinfo is None:
        raise ValueError("naive exchange timestamp")
    return dt.timestamp()


def _positive_finite(value) -> bool:
    return (isinstance(value, (int, float)) and not isinstance(value, bool)
            and math.isfinite(value) and value > 0)


def _nonnegative_finite(value) -> bool:
    return (isinstance(value, (int, float)) and not isinstance(value, bool)
            and math.isfinite(value) and value >= 0)


def event_id(symbol: str, plan_version, kind: str, anchor_ts: str, *, series=None,
             setup_id=None, setup_version=None) -> str:
    raw = "|".join([symbol, str(series or ""), str(setup_id or ""), str(setup_version or ""),
                    str(plan_version), kind, str(anchor_ts)])
    return "ev-" + hashlib.sha1(raw.encode("utf-8")).hexdigest()[:12]


def evaluate(stream: list, frozen_plan: dict, *, observation_session: str = None,
             session_status: str = None, max_age_seconds: int = 180,
             thresholds: dict = None, replay_clock: str = None):
    """Deterministic evaluation of ONE symbol's observation stream against ONE frozen plan.

    Returns {"symbol", "state", "events":[...], "suppressed":[...]}.
    """
    if not isinstance(frozen_plan, dict):
        return {"symbol": None, "state": "UNAVAILABLE", "events": [],
                "suppressed": [{"ts": None, "reason": "invalid_frozen_plan"}]}
    if not isinstance(stream, list):
        return {"symbol": frozen_plan.get("symbol"), "state": "UNAVAILABLE", "events": [],
                "suppressed": [{"ts": None, "reason": "invalid_observation_stream"}]}
    th = dict(DEFAULTS)
    if thresholds is not None and not isinstance(thresholds, dict):
        return {"symbol": frozen_plan.get("symbol"), "state": "UNAVAILABLE", "events": [],
                "suppressed": [{"ts": None, "reason": "invalid_thresholds"}]}
    th.update(thresholds or {})
    symbol = frozen_plan.get("symbol")
    trigger = frozen_plan.get("trigger")
    invalidation = frozen_plan.get("invalidation")
    plan_version = frozen_plan.get("plan_version")
    series = frozen_plan.get("series")
    setup_id = frozen_plan.get("setup_id")
    setup_version = frozen_plan.get("setup_version")
    if observation_session is None:
        observation_session = frozen_plan.get("observation_session")
    if session_status is None:
        session_status = frozen_plan.get("session_status")

    events, suppressed = [], []
    state = "WATCHING"
    last_ts = None
    above_samples = []           # (ts) of distinct samples above trigger in the current chain
    last_valid_ts = None
    below_seen = False

    def suppress_and_break(reason, ts=None, **details):
        """Expose an unusable interval and prevent transitions across it."""
        nonlocal state, above_samples, last_valid_ts, below_seen
        suppressed.append({"ts": ts, "reason": reason, **details})
        state = "STALE"
        above_samples = []
        last_valid_ts = None
        below_seen = False

    valid_plan = (isinstance(symbol, str) and bool(symbol.strip())
                  and isinstance(plan_version, str) and bool(plan_version.strip())
                  and isinstance(setup_id, str) and bool(setup_id.strip())
                  and isinstance(setup_version, str) and bool(setup_version.strip())
                  and series in ("EQ", "BE", "BZ")
                  and _positive_finite(trigger) and _positive_finite(invalidation)
                  and invalidation < trigger)
    if observation_session is None:
        suppressed.append({"ts": None, "reason": "missing_observation_session"})
        return {"symbol": symbol, "state": "UNAVAILABLE", "events": [], "suppressed": suppressed}
    if session_status != "open":
        reason = "closed_session" if session_status == "closed" else "session_status_unverified"
        suppressed.append({"ts": None, "reason": reason})
        return {"symbol": symbol, "state": "UNAVAILABLE", "events": [], "suppressed": suppressed}
    if isinstance(max_age_seconds, bool) or not isinstance(max_age_seconds, int) or max_age_seconds <= 0:
        suppressed.append({"ts": None, "reason": "invalid_freshness_budget"})
        return {"symbol": symbol, "state": "UNAVAILABLE", "events": [], "suppressed": suppressed}
    if replay_clock is None:
        suppressed.append({"ts": None, "reason": "missing_replay_clock"})
        return {"symbol": symbol, "state": "UNAVAILABLE", "events": [], "suppressed": suppressed}
    try:
        asof_ts = _ts({"exchange_ts": replay_clock})
    except (AttributeError, TypeError, ValueError):
        suppressed.append({"ts": replay_clock, "reason": "invalid_replay_clock"})
        return {"symbol": symbol, "state": "UNAVAILABLE", "events": [], "suppressed": suppressed}
    if not valid_plan:
        suppressed.append({"ts": None, "reason": "invalid_frozen_plan"})
        return {"symbol": symbol, "state": "UNAVAILABLE", "events": [], "suppressed": suppressed}
    valid_thresholds = (
        _nonnegative_finite(th.get("near_band_pct"))
    ) and (isinstance(th.get("hold_samples"), int) and not isinstance(th.get("hold_samples"), bool)
           and th["hold_samples"] >= 2) and \
        (isinstance(th.get("hold_min_gap_seconds"), int) and not isinstance(th.get("hold_min_gap_seconds"), bool)
         and th["hold_min_gap_seconds"] >= 0) and \
        (isinstance(th.get("stale_gap_seconds"), int) and not isinstance(th.get("stale_gap_seconds"), bool)
         and th["stale_gap_seconds"] > 0)
    if not valid_thresholds:
        suppressed.append({"ts": None, "reason": "invalid_thresholds"})
        return {"symbol": symbol, "state": "UNAVAILABLE", "events": [], "suppressed": suppressed}

    for obs in stream:
        if not isinstance(obs, dict):
            suppress_and_break("malformed_observation")
            continue
        if obs.get("symbol") != symbol:
            suppressed.append({"ts": obs.get("exchange_ts"), "reason": "wrong_symbol"})
            continue
        if not obs.get("available", False) or not obs.get("exchange_ts"):
            suppress_and_break("unavailable_or_missing_ts", obs.get("exchange_ts"))
            continue
        if obs.get("session") != observation_session:
            suppress_and_break("wrong_session", obs.get("exchange_ts"))
            continue
        if obs.get("session_status") not in (None, "open"):
            reason = "closed_session" if obs.get("session_status") == "closed" else "session_status_unverified"
            suppress_and_break(reason, obs.get("exchange_ts"))
            continue
        if obs.get("series") != series:
            suppress_and_break("wrong_series", obs.get("exchange_ts"))
            continue
        if obs.get("plan_version") is not None and obs.get("plan_version") != plan_version:
            suppress_and_break("wrong_plan_version", obs.get("exchange_ts"))
            continue
        try:
            ts = _ts(obs)
        except (TypeError, ValueError, AttributeError):
            suppress_and_break("invalid_timestamp", obs.get("exchange_ts"))
            continue
        age_seconds = asof_ts - ts
        if age_seconds < 0:
            suppress_and_break("future_dated", obs["exchange_ts"])
            continue
        if age_seconds > max_age_seconds:
            suppress_and_break("stale_observation_age", obs["exchange_ts"],
                               age_seconds=int(age_seconds), max_age_seconds=max_age_seconds)
            continue
        if last_ts is not None and ts == last_ts:
            suppressed.append({"ts": obs["exchange_ts"], "reason": "duplicate_poll"})
            continue
        if last_ts is not None and ts < last_ts:
            suppress_and_break("out_of_order", obs["exchange_ts"])
            continue

        # stale gap: never bridge
        if last_valid_ts is not None and (ts - last_valid_ts) > th["stale_gap_seconds"]:
            state = "STALE"
            above_samples = []
            below_seen = False
            events.append({"kind": "STALE_GAP", "ts": obs["exchange_ts"],
                           "id": event_id(symbol, plan_version, "STALE_GAP", obs["exchange_ts"],
                                          series=series, setup_id=setup_id, setup_version=setup_version),
                           "reason": "gap %.0fs exceeds stale_gap_seconds" % (ts - last_valid_ts)})

        last_ts = ts
        ltp = obs.get("ltp")
        if not _positive_finite(ltp):
            suppress_and_break("invalid_or_missing_price", obs["exchange_ts"])
            continue  # inspect-only: no level, no transition speculation
        last_valid_ts = ts

        # invalidation breach — timely, never gated by hold counters
        if invalidation is not None and ltp <= invalidation:
            if state != "INVALIDATION_BREACHED":
                events.append({"kind": "INVALIDATION_BREACHED", "ts": obs["exchange_ts"],
                               "id": event_id(symbol, plan_version, "INVALIDATION_BREACHED", obs["exchange_ts"],
                                              series=series, setup_id=setup_id, setup_version=setup_version),
                               "price": ltp, "level": invalidation})
            state = "INVALIDATION_BREACHED"
            continue

        above = ltp > trigger
        near = abs(ltp - trigger) / trigger * 100.0 <= th["near_band_pct"]

        if state == "ABOVE_ON_FIRST_OBSERVATION" and not above:
            # The initial above-level snapshot is not a breakout. A later observed
            # move below establishes the baseline for a subsequent crossing.
            below_seen = True
            above_samples = []
            state = "NEAR_LEVEL" if near else "WATCHING"
            continue

        if state in ("WATCHING", "NEAR_LEVEL", "STALE") and above:
            state = "OBSERVED_ABOVE" if below_seen else "ABOVE_ON_FIRST_OBSERVATION"
            events.append({"kind": state, "ts": obs["exchange_ts"],
                           "id": event_id(symbol, plan_version, state, obs["exchange_ts"],
                                          series=series, setup_id=setup_id, setup_version=setup_version),
                           "price": ltp, "level": trigger})
            above_samples = [ts]
            continue

        if state == "ABOVE_ON_FIRST_OBSERVATION" and above:
            # Keep the first-above label (not a crossing), but count distinct
            # above-level samples toward the separately defined observed hold.
            above_samples.append(ts)
            if len(above_samples) >= th["hold_samples"] and \
                    (above_samples[-1] - above_samples[0]) >= th["hold_min_gap_seconds"]:
                state = "OBSERVED_HOLD"
                events.append({"kind": "OBSERVED_HOLD", "ts": obs["exchange_ts"],
                               "id": event_id(symbol, plan_version, "OBSERVED_HOLD", obs["exchange_ts"],
                                              series=series, setup_id=setup_id, setup_version=setup_version),
                               "samples": len(above_samples)})
            continue

        if state in ("OBSERVED_ABOVE", "OBSERVED_HOLD", "OBSERVED_RECLAIM") and above:
            above_samples.append(ts)
            if len(above_samples) >= th["hold_samples"] and \
                    (above_samples[-1] - above_samples[0]) >= th["hold_min_gap_seconds"] and state != "OBSERVED_HOLD":
                state = "OBSERVED_HOLD"
                events.append({"kind": "OBSERVED_HOLD", "ts": obs["exchange_ts"],
                               "id": event_id(symbol, plan_version, "OBSERVED_HOLD", obs["exchange_ts"],
                                              series=series, setup_id=setup_id, setup_version=setup_version),
                               "samples": len(above_samples)})
            continue

        if state in ("OBSERVED_ABOVE", "OBSERVED_HOLD", "OBSERVED_RECLAIM") and not above:
            state = "OBSERVED_FAILED"
            above_samples = []
            below_seen = True
            events.append({"kind": "OBSERVED_FAILED", "ts": obs["exchange_ts"],
                           "id": event_id(symbol, plan_version, "OBSERVED_FAILED", obs["exchange_ts"],
                                          series=series, setup_id=setup_id, setup_version=setup_version),
                           "price": ltp, "level": trigger})
            continue

        if state == "OBSERVED_FAILED" and above:
            state = "OBSERVED_RECLAIM"
            above_samples = [ts]
            below_seen = True
            events.append({"kind": "OBSERVED_RECLAIM", "ts": obs["exchange_ts"],
                           "id": event_id(symbol, plan_version, "OBSERVED_RECLAIM", obs["exchange_ts"],
                                          series=series, setup_id=setup_id, setup_version=setup_version),
                           "price": ltp, "level": trigger})
            continue

        if state in ("WATCHING", "NEAR_LEVEL", "STALE") and not above and near:
            state = "NEAR_LEVEL"
            below_seen = True
        elif state in ("WATCHING", "NEAR_LEVEL", "STALE") and not above:
            state = "WATCHING"
            below_seen = True

    return {"symbol": symbol, "state": state, "events": events, "suppressed": suppressed}


def append_events(path: str, events: list) -> int:
    """Append-only ledger, idempotent by event id. Returns count of NEW events appended."""
    known = set()
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line:
                    try:
                        known.add(json.loads(line)["id"])
                    except Exception:  # noqa: BLE001
                        continue
    new = []
    for event in events:
        identity = event.get("id")
        if identity is not None and identity in known:
            continue
        new.append(event)
        if identity is not None:
            known.add(identity)
    with open(path, "a", encoding="utf-8") as f:
        for e in new:
            f.write(json.dumps(e, ensure_ascii=False) + "\n")
    return len(new)
