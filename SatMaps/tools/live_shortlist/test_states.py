#!/usr/bin/env python3
"""S-31 state-machine tests. Stdlib only. Run: py -3.14 tools/live_shortlist/test_states.py"""
import json
import os
import sys
import tempfile
from datetime import datetime, timedelta

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

FAILED = []


def check(name, fn):
    try:
        fn()
        print("PASS -", name)
    except Exception as e:  # noqa: BLE001
        FAILED.append(name)
        print("FAIL -", name, "->", repr(e))


PLAN = {"symbol": "X", "series": "EQ", "plan_version": "v1",
        "source_session": "2026-10-01", "observation_session": "2026-10-02",
        "session_status": "open", "setup_id": "SETUP", "setup_version": "v1",
        "trigger": 100.0, "invalidation": 90.0}


def obs(ts, ltp, symbol="X", available=True):
    return {"symbol": symbol, "series": "EQ", "ltp": ltp, "available": available,
            "exchange_ts": ts, "session": "2026-10-02"}


def test_evaluate(stream, plan=PLAN, **kwargs):
    """Harness supplies an explicit fixture session/as-of; it does not test production clock discovery."""
    kwargs.setdefault("observation_session", "2026-10-02")
    kwargs.setdefault("session_status", "open")
    kwargs.setdefault("max_age_seconds", 86400)
    if "replay_clock" not in kwargs:
        stamps = []
        for item in stream:
            if isinstance(item, dict) and item.get("exchange_ts"):
                stamps.append(item["exchange_ts"])
        if stamps:
            latest = max(datetime.fromisoformat(ts.replace("Z", "+00:00")) for ts in stamps)
        else:
            latest = datetime.fromisoformat("2026-10-02T10:00:00+05:30")
        kwargs["replay_clock"] = (latest + timedelta(seconds=1)).isoformat()
    return states.evaluate(stream, plan, **kwargs)


def test_first_above_not_cross():
    r = test_evaluate([obs("2026-10-02T10:00:00+05:30", 101.0)], PLAN)
    kinds = [e["kind"] for e in r["events"]]
    assert kinds == ["ABOVE_ON_FIRST_OBSERVATION"], kinds
    assert "CROSS" not in " ".join(kinds)


def test_no_cross_from_duplicate_polls():
    stream = [obs("2026-10-02T10:00:00+05:30", 101.0),
              obs("2026-10-02T10:00:00+05:30", 101.0),
              obs("2026-10-02T10:00:00+05:30", 101.0)]
    r = test_evaluate(stream, PLAN)
    assert len([e for e in r["events"] if e["kind"] == "ABOVE_ON_FIRST_OBSERVATION"]) == 1
    assert sum(1 for s in r["suppressed"] if s["reason"] == "duplicate_poll") == 2
    assert "OBSERVED_HOLD" not in [e["kind"] for e in r["events"]]


def test_hold_requires_gap_and_samples():
    stream = [obs("2026-10-02T10:00:00+05:30", 101.0),
              obs("2026-10-02T10:00:20+05:30", 101.2),   # 20s apart — NOT enough
              obs("2026-10-02T10:00:40+05:30", 101.4)]   # first-to-last 40s — still <60s
    r = test_evaluate(stream, PLAN)
    assert "OBSERVED_HOLD" not in [e["kind"] for e in r["events"]]
    stream2 = [obs("2026-10-02T09:58:00+05:30", 99.0),
               obs("2026-10-02T10:00:00+05:30", 101.0),
               obs("2026-10-02T10:01:10+05:30", 101.4)]  # observed cross, then sampled hold
    r2 = test_evaluate(stream2, PLAN)
    assert [e["kind"] for e in r2["events"]] == ["OBSERVED_ABOVE", "OBSERVED_HOLD"]


def test_first_above_hold_failure_reclaim_and_failure_again():
    stream = [obs("2026-10-02T10:00:00+05:30", 101.0),
              obs("2026-10-02T10:01:10+05:30", 102.0),
              obs("2026-10-02T10:02:00+05:30", 99.0),
              obs("2026-10-02T10:03:00+05:30", 101.0),
              obs("2026-10-02T10:04:00+05:30", 99.0)]
    result = test_evaluate(stream, PLAN)
    kinds = [event["kind"] for event in result["events"]]
    assert kinds == ["ABOVE_ON_FIRST_OBSERVATION", "OBSERVED_HOLD", "OBSERVED_FAILED",
                     "OBSERVED_RECLAIM", "OBSERVED_FAILED"]
    assert result["state"] == "OBSERVED_FAILED"


def test_old_observations_are_suppressed_by_absolute_age():
    stream = [obs("2026-10-02T10:00:00+05:30", 99.0),
              obs("2026-10-02T10:01:00+05:30", 101.0)]
    result = states.evaluate(stream, PLAN, observation_session="2026-10-02", session_status="open",
                             max_age_seconds=180, replay_clock="2026-10-02T15:30:00+05:30")
    assert result["events"] == []
    assert result["state"] == "STALE"
    assert len([row for row in result["suppressed"] if row["reason"] == "stale_observation_age"]) == 2


def test_closed_or_missing_session_metadata_cannot_create_events():
    stream = [obs("2026-10-02T10:00:00+05:30", 99.0),
              obs("2026-10-02T10:01:00+05:30", 101.0)]
    no_session_plan = {key: value for key, value in PLAN.items()
                       if key not in ("observation_session", "session_status")}
    missing_status = states.evaluate(stream, no_session_plan, observation_session="2026-10-02",
                                     replay_clock="2026-10-02T10:02:00+05:30")
    assert missing_status["state"] == "UNAVAILABLE" and missing_status["events"] == []
    assert any(row["reason"] == "session_status_unverified" for row in missing_status["suppressed"])

    closed_row = [dict(stream[0], session_status="closed"), stream[1]]
    closed = test_evaluate(closed_row, PLAN)
    assert "OBSERVED_ABOVE" not in [event["kind"] for event in closed["events"]]
    assert any(row["reason"] == "closed_session" for row in closed["suppressed"])


def test_stale_gap_not_bridged():
    th = {"stale_gap_seconds": 300}
    stream = [obs("2026-10-02T10:00:00+05:30", 99.0),    # below
              obs("2026-10-02T11:00:00+05:30", 101.0)]   # 1h gap, above — NOT a cross
    r = test_evaluate(stream, PLAN, thresholds=th)
    kinds = [e["kind"] for e in r["events"]]
    assert "STALE_GAP" in kinds
    assert "ABOVE_ON_FIRST_OBSERVATION" in kinds  # after gap, above is first-observation again
    assert r["suppressed"] == [] or all(s["reason"] != "cross" for s in r["suppressed"])


def test_unavailable_observation_breaks_transition_chain():
    unavailable = lambda stamp: dict(obs(stamp, None), available=False)
    crossed = test_evaluate([obs("2026-10-02T10:00:00+05:30", 99.0),
                             unavailable("2026-10-02T10:01:00+05:30"),
                             obs("2026-10-02T10:02:00+05:30", 101.0)], PLAN)
    assert [event["kind"] for event in crossed["events"]] == ["ABOVE_ON_FIRST_OBSERVATION"]
    assert crossed["state"] == "ABOVE_ON_FIRST_OBSERVATION"
    assert any(row["reason"] == "unavailable_or_missing_ts" for row in crossed["suppressed"])

    failed = test_evaluate([obs("2026-10-02T09:58:00+05:30", 99.0),
                            obs("2026-10-02T10:00:00+05:30", 101.0),
                            obs("2026-10-02T10:01:10+05:30", 102.0),
                            unavailable("2026-10-02T10:02:00+05:30"),
                            obs("2026-10-02T10:03:00+05:30", 99.0)], PLAN)
    assert [event["kind"] for event in failed["events"]] == ["OBSERVED_ABOVE", "OBSERVED_HOLD"]
    assert failed["state"] == "NEAR_LEVEL"

    reclaimed = test_evaluate([obs("2026-10-02T09:58:00+05:30", 99.0),
                               obs("2026-10-02T10:00:00+05:30", 101.0),
                               obs("2026-10-02T10:01:00+05:30", 99.0),
                               unavailable("2026-10-02T10:02:00+05:30"),
                               obs("2026-10-02T10:03:00+05:30", 101.0)], PLAN)
    assert [event["kind"] for event in reclaimed["events"]] == [
        "OBSERVED_ABOVE", "OBSERVED_FAILED", "ABOVE_ON_FIRST_OBSERVATION"]
    assert reclaimed["state"] == "ABOVE_ON_FIRST_OBSERVATION"


def test_repeated_invalidation_breach_is_not_reemitted():
    result = test_evaluate([obs("2026-10-02T10:00:00+05:30", 89.0),
                            obs("2026-10-02T10:01:00+05:30", 88.0)], PLAN)
    assert result["state"] == "INVALIDATION_BREACHED"
    assert [event["kind"] for event in result["events"]] == ["INVALIDATION_BREACHED"]


def test_unavailable_observation_breaks_transition_chain():
    gap_row = dict(obs("2026-10-02T10:01:00+05:30", None), available=False)
    below_then_gap_then_above = [obs("2026-10-02T10:00:00+05:30", 99.0), gap_row,
                                 obs("2026-10-02T10:02:00+05:30", 101.0)]
    crossed = test_evaluate(below_then_gap_then_above, PLAN)
    assert [event["kind"] for event in crossed["events"]] == ["ABOVE_ON_FIRST_OBSERVATION"]
    assert crossed["state"] == "ABOVE_ON_FIRST_OBSERVATION"
    assert any(row["reason"] == "unavailable_or_missing_ts" for row in crossed["suppressed"])

    held_then_gap_then_below = [obs("2026-10-02T09:58:00+05:30", 99.0),
                                obs("2026-10-02T10:00:00+05:30", 101.0),
                                obs("2026-10-02T10:01:10+05:30", 102.0),
                                dict(obs("2026-10-02T10:02:00+05:30", None), available=False),
                                obs("2026-10-02T10:03:00+05:30", 99.0)]
    failed = test_evaluate(held_then_gap_then_below, PLAN)
    assert [event["kind"] for event in failed["events"]] == ["OBSERVED_ABOVE", "OBSERVED_HOLD"]
    assert failed["state"] == "NEAR_LEVEL"

    failed_then_gap_then_above = [obs("2026-10-02T09:58:00+05:30", 99.0),
                                  obs("2026-10-02T10:00:00+05:30", 101.0),
                                  obs("2026-10-02T10:01:00+05:30", 99.0),
                                  dict(obs("2026-10-02T10:02:00+05:30", None), available=False),
                                  obs("2026-10-02T10:03:00+05:30", 101.0)]
    reclaimed = test_evaluate(failed_then_gap_then_above, PLAN)
    assert [event["kind"] for event in reclaimed["events"]] == ["OBSERVED_ABOVE", "OBSERVED_FAILED",
                                                                   "ABOVE_ON_FIRST_OBSERVATION"]
    assert reclaimed["state"] == "ABOVE_ON_FIRST_OBSERVATION"

    duplicate_only = [obs("2026-10-02T10:00:00+05:30", 99.0),
                      obs("2026-10-02T10:00:00+05:30", 99.0),
                      obs("2026-10-02T10:01:00+05:30", 101.0)]
    duplicate = test_evaluate(duplicate_only, PLAN)
    assert [event["kind"] for event in duplicate["events"]] == ["OBSERVED_ABOVE"]


def test_failure_then_reclaim():
    stream = [obs("2026-10-02T09:58:00+05:30", 99.0),
              obs("2026-10-02T10:00:00+05:30", 101.0),   # observed below-to-above
              obs("2026-10-02T10:02:00+05:30", 101.5),
              obs("2026-10-02T10:04:00+05:30", 99.0),    # back below -> failed
              obs("2026-10-02T10:06:00+05:30", 100.5)]  # above again -> reclaim
    kinds = [e["kind"] for e in test_evaluate(stream, PLAN)["events"]]
    assert "OBSERVED_FAILED" in kinds and "OBSERVED_RECLAIM" in kinds
    assert kinds.index("OBSERVED_FAILED") < kinds.index("OBSERVED_RECLAIM")


def test_above_only_is_not_crossing_and_reclaim_can_fail_again():
    above_only = [obs("2026-10-02T10:00:00+05:30", 101.0),
                  obs("2026-10-02T10:01:00+05:30", 102.0)]
    result = test_evaluate(above_only, PLAN)
    assert result["state"] == "OBSERVED_HOLD"
    assert [event["kind"] for event in result["events"]] == [
        "ABOVE_ON_FIRST_OBSERVATION", "OBSERVED_HOLD"]
    assert "OBSERVED_ABOVE" not in [event["kind"] for event in result["events"]]

    reclaim_then_fail = [obs("2026-10-02T09:59:00+05:30", 99.0),
                         obs("2026-10-02T10:00:00+05:30", 101.0),
                         obs("2026-10-02T10:01:00+05:30", 99.0),
                         obs("2026-10-02T10:02:00+05:30", 101.0),
                         obs("2026-10-02T10:03:00+05:30", 99.0)]
    result = test_evaluate(reclaim_then_fail, PLAN)
    kinds = [event["kind"] for event in result["events"]]
    assert kinds.count("OBSERVED_FAILED") == 2 and kinds.count("OBSERVED_RECLAIM") == 1
    assert result["state"] == "OBSERVED_FAILED"

    reclaimed_hold = [obs("2026-10-02T09:59:00+05:30", 99.0),
                      obs("2026-10-02T10:00:00+05:30", 101.0),
                      obs("2026-10-02T10:01:00+05:30", 99.0),
                      obs("2026-10-02T10:02:00+05:30", 101.0),
                      obs("2026-10-02T10:03:10+05:30", 102.0)]
    held = test_evaluate(reclaimed_hold, PLAN)
    kinds = [event["kind"] for event in held["events"]]
    assert kinds.index("OBSERVED_RECLAIM") < kinds.index("OBSERVED_HOLD")


def test_invalid_plan_and_wrong_identity_are_inspect_only():
    invalid = test_evaluate([obs("2026-10-02T10:00:00+05:30", 101.0)],
                            dict(PLAN, trigger=0))
    assert invalid["state"] == "UNAVAILABLE"
    assert invalid["events"] == []
    assert any(item["reason"] == "invalid_frozen_plan" for item in invalid["suppressed"])

    wrong_rows = [dict(obs("2026-10-02T10:00:00+05:30", 101.0), session="2026-10-01"),
                  dict(obs("2026-10-02T10:01:00+05:30", 101.0), series="BE", identity_status="validated"),
                  dict(obs("2026-10-02T10:02:00+05:30", 101.0), plan_version="old")]
    result = test_evaluate(wrong_rows, PLAN)
    assert result["events"] == []
    assert {item["reason"] for item in result["suppressed"]} >= {
        "wrong_session", "wrong_series", "wrong_plan_version"}


def test_invalidation_timely_not_gated():
    stream = [obs("2026-10-02T10:00:00+05:30", 101.0),
              obs("2026-10-02T10:00:20+05:30", 89.5)]    # <= invalidation, only 20s later
    r = test_evaluate(stream, PLAN)
    assert r["state"] == "INVALIDATION_BREACHED"
    assert "INVALIDATION_BREACHED" in [e["kind"] for e in r["events"]]


def test_suppression_rules():
    stream = [obs("2026-10-02T10:00:00+05:30", 101.0),
              obs("2026-10-02T09:59:00+05:30", 101.5),   # out of order
              obs("2026-10-02T10:05:00+05:30", None, available=False),  # unavailable
              obs("2026-10-02T10:06:00+05:30", 101.5, symbol="Y")]      # wrong symbol
    r = test_evaluate(stream, PLAN)
    reasons = {s["reason"] for s in r["suppressed"]}
    assert {"out_of_order", "unavailable_or_missing_ts", "wrong_symbol"} <= reasons


def test_future_dated_suppressed():
    r = states.evaluate([obs("2026-10-02T10:00:00+05:30", 101.0),
                         obs("2026-10-02T12:00:00+05:30", 102.0)],
                        PLAN, replay_clock="2026-10-02T10:30:00+05:30")
    assert any(s["reason"] == "future_dated" for s in r["suppressed"])


def test_near_level_band():
    r = test_evaluate([obs("2026-10-02T10:00:00+05:30", 99.5)], PLAN,
                      thresholds={"near_band_pct": 1.0})
    assert r["state"] == "NEAR_LEVEL"


def test_missing_closed_stale_and_bad_threshold_context_is_unavailable():
    sample = [obs("2026-10-02T10:00:00+05:30", 101.0)]
    no_session_plan = {key: value for key, value in PLAN.items()
                       if key not in ("observation_session", "session_status")}
    cases = [
        (dict(observation_session=None, session_status="open", replay_clock="2026-10-02T10:00:01+05:30"), "missing_observation_session"),
        (dict(observation_session="2026-10-02", session_status="closed", replay_clock="2026-10-02T10:00:01+05:30"), "closed_session"),
        (dict(observation_session="2026-10-02", session_status="open", replay_clock="2026-10-02T10:10:00+05:30", max_age_seconds=30), "stale_observation_age"),
    ]
    for context, reason in cases:
        result = states.evaluate(sample, no_session_plan if reason == "missing_observation_session" else PLAN, **context)
        if reason == "stale_observation_age":
            assert result["state"] == "STALE"
            assert any(row["reason"] == reason for row in result["suppressed"])
        else:
            assert result["state"] == "UNAVAILABLE"
            assert any(row["reason"] == reason for row in result["suppressed"])
    for near_band in (False, True, float("nan"), -0.1, "0"):
        result = test_evaluate(sample, PLAN, thresholds={"near_band_pct": near_band})
        assert result["state"] == "UNAVAILABLE", near_band
        assert any(row["reason"] == "invalid_thresholds" for row in result["suppressed"])


def test_event_identity_includes_series_and_setup():
    stamp = "2026-10-02T10:00:00+05:30"
    base = states.event_id("X", "v1", "OBSERVED_ABOVE", stamp, series="EQ", setup_id="A")
    assert base != states.event_id("X", "v1", "OBSERVED_ABOVE", stamp, series="BE", setup_id="A")
    assert base != states.event_id("X", "v1", "OBSERVED_ABOVE", stamp, series="EQ", setup_id="B")
    assert base != states.event_id("X", "v1", "OBSERVED_ABOVE", stamp, series="EQ",
                                  setup_id="A", setup_version="setup-v2")
    assert base != states.event_id("X", "v2", "OBSERVED_ABOVE", stamp, series="EQ", setup_id="A")


def test_near_level_resets_when_far_below():
    stream = [obs("2026-10-02T10:00:00+05:30", 99.5),
              obs("2026-10-02T10:01:00+05:30", 95.0)]
    result = test_evaluate(stream, PLAN)
    assert result["state"] == "WATCHING"


def test_fresh_below_sample_exits_stale_state():
    stream = [obs("2026-10-02T09:54:59+05:30", 99.0),
              obs("2026-10-02T10:00:00+05:30", 95.0)]
    result = test_evaluate(stream, PLAN)
    assert result["state"] == "WATCHING"
    assert any(event["kind"] == "STALE_GAP" for event in result["events"])


def test_restart_idempotence():
    stream = [obs("2026-10-02T10:00:00+05:30", 101.0),
              obs("2026-10-02T10:02:00+05:30", 99.0)]
    r = test_evaluate(stream, PLAN)
    with tempfile.TemporaryDirectory() as tmp:
        ledger = os.path.join(tmp, "events.jsonl")
        first = states.append_events(ledger, r["events"])
        second = states.append_events(ledger, r["events"])   # restart: replay same stream
        assert first == len(r["events"]) and second == 0, (first, second)
        rows = [json.loads(l) for l in open(ledger, encoding="utf-8")]
        assert len(rows) == len({row["id"] for row in rows})  # no duplicate ids


def test_duplicate_ids_inside_one_append_batch():
    event = {"id": "same", "kind": "OBSERVED_ABOVE", "ts": "2026-10-02T10:00:00+05:30"}
    with tempfile.TemporaryDirectory() as tmp:
        ledger = os.path.join(tmp, "events.jsonl")
        assert states.append_events(ledger, [event, dict(event)]) == 1
        rows = [json.loads(line) for line in open(ledger, encoding="utf-8")]
        assert rows == [event]


def test_corrupt_ledger_line_is_preserved_and_restart_stays_idempotent():
    old = {"id": "existing", "kind": "OBSERVED_ABOVE"}
    new = {"id": "new", "kind": "OBSERVED_FAILED"}
    with tempfile.TemporaryDirectory() as tmp:
        ledger = os.path.join(tmp, "events.jsonl")
        with open(ledger, "w", encoding="utf-8") as f:
            f.write("{corrupt line}\n")
            f.write(json.dumps(old) + "\n")
        assert states.append_events(ledger, [old, new, dict(new)]) == 1
        assert states.append_events(ledger, [old, new]) == 0
        rows = open(ledger, encoding="utf-8").read().splitlines()
        assert rows[0] == "{corrupt line}"
        assert [json.loads(line)["id"] for line in rows[1:]] == ["existing", "new"]


if __name__ == "__main__":
    import states  # noqa: E402

    tests = [
        ("first above is not a cross", test_first_above_not_cross),
        ("duplicate polls never increment", test_no_cross_from_duplicate_polls),
        ("hold needs samples + gap", test_hold_requires_gap_and_samples),
        ("first-above hold/failure/reclaim transitions", test_first_above_hold_failure_reclaim_and_failure_again),
        ("absolute observation age suppresses old samples", test_old_observations_are_suppressed_by_absolute_age),
        ("closed/missing session metadata fails closed", test_closed_or_missing_session_metadata_cannot_create_events),
        ("stale gap not bridged", test_stale_gap_not_bridged),
        ("unavailable observation breaks transition chain", test_unavailable_observation_breaks_transition_chain),
        ("repeated invalidation breach is not reemitted", test_repeated_invalidation_breach_is_not_reemitted),
        ("failure then reclaim", test_failure_then_reclaim),
        ("above-only is not a crossing; reclaimed break can fail", test_above_only_is_not_crossing_and_reclaim_can_fail_again),
        ("invalid plan and wrong identity are inspect-only", test_invalid_plan_and_wrong_identity_are_inspect_only),
        ("invalidation timely, not gated", test_invalidation_timely_not_gated),
        ("suppression rules", test_suppression_rules),
        ("future-dated suppressed", test_future_dated_suppressed),
        ("near-level band", test_near_level_band),
        ("missing/closed/stale session and invalid thresholds", test_missing_closed_stale_and_bad_threshold_context_is_unavailable),
        ("event identity includes series/setup", test_event_identity_includes_series_and_setup),
        ("near-level clears when far below", test_near_level_resets_when_far_below),
        ("fresh below sample exits stale state", test_fresh_below_sample_exits_stale_state),
        ("restart idempotence (event ids)", test_restart_idempotence),
        ("same-batch event IDs deduplicated", test_duplicate_ids_inside_one_append_batch),
        ("corrupt ledger is preserved and restart stays idempotent", test_corrupt_ledger_line_is_preserved_and_restart_stays_idempotent),
    ]
    for name, fn in tests:
        check(name, fn)
    total = len(tests)
    print("%d/%d PASS" % (total - len(FAILED), total))
    sys.exit(1 if FAILED else 0)
