#!/usr/bin/env python3
"""S-32 analytics tests. Stdlib only. Run: py -3.14 tools/live_shortlist/test_analytics.py"""
import os
import sys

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


def obs(ts, ltp, symbol="X", day_high=None, cum_volume=None, value_unit=None,
        volume_unit=None, series="EQ", price_unit="INR"):
    return {"symbol": symbol, "series": series, "ltp": ltp, "available": True,
            "exchange_ts": ts, "session": "2026-10-02", "day_high": day_high,
            "cum_volume": cum_volume, "value_unit": value_unit, "volume_unit": volume_unit,
            "price_unit": price_unit}


PLAN = [{"symbol": "X", "trigger": 100.0, "invalidation": 90.0, "plan_version": "v1"}]
EVENT_SCOPE = {"symbol": "X", "series": "EQ", "plan_version": "v1", "session": "2026-10-02"}


def test_health_above_below_and_adr():
    o = [obs("2026-10-02T10:00:00+05:30", 99.0), obs("2026-10-02T10:05:00+05:30", 101.0)]
    r = analytics.shortlist_health(PLAN, o, observation_session="2026-10-02", adr_by_symbol={"X": 2.0})
    row = r["rows"][0]
    assert row["state"] == "above" and row["distance_pct"] == 1.0
    assert row["adr_units"] == 0.5 and row["strengthening"] is True
    r2 = analytics.shortlist_health(PLAN, o, observation_session="2026-10-02")
    assert r2["rows"][0]["adr_units"] == "unavailable"  # no ADR -> percent only


def test_health_inspect_only_and_unavailable():
    r = analytics.shortlist_health([{"symbol": "Y", "trigger": None}], [], observation_session="2026-10-02")
    assert r["rows"][0]["state"] == "inspect_only"
    r2 = analytics.shortlist_health(PLAN, [], observation_session="2026-10-02")
    assert r2["rows"][0]["state"] == "unavailable"


def test_lifecycle_dwell_and_gap_split():
    events = [
        {**EVENT_SCOPE, "id": "e1", "kind": "ABOVE_ON_FIRST_OBSERVATION", "ts": "2026-10-02T10:00:00+05:30"},
        {**EVENT_SCOPE, "id": "e2", "kind": "OBSERVED_HOLD", "ts": "2026-10-02T10:01:20+05:30"},
        {**EVENT_SCOPE, "id": "e3", "kind": "OBSERVED_FAILED", "ts": "2026-10-02T11:30:00+05:30"},
    ]
    r = analytics.breakout_lifecycle(events, stale_gap_seconds=300)
    assert r["crossing_time_claim"] is False and r["hold_sampled"] is True
    assert len(r["gaps"]) == 1 and len(r["dwells"]) == 1

    reversed_result = analytics.breakout_lifecycle(list(reversed(events)), stale_gap_seconds=300)
    assert reversed_result["path"] == r["path"]
    assert all(dwell["seconds"] >= 0 for dwell in reversed_result["dwells"] + reversed_result["gaps"])
    deduped = analytics.breakout_lifecycle([events[0], dict(events[0]), events[1]])
    assert deduped["path"] == [events[0]["kind"], events[1]["kind"]]
    mixed = analytics.breakout_lifecycle([events[0], dict(events[1], symbol="Y")])
    assert mixed["state"] == "unavailable" and "mixed" in mixed["why"]
    conflicting = analytics.breakout_lifecycle([events[0], dict(events[0], kind="OBSERVED_FAILED")])
    assert conflicting["state"] == "unavailable" and "conflicting" in conflicting["why"]
    assert analytics.breakout_lifecycle([{"id": "raw", "kind": "OBSERVED_ABOVE", "ts": events[0]["ts"]}])["state"] == "unavailable"


def test_giveback_separates_daily_and_refuses_pnl():
    o = [obs("2026-10-02T09:59:00+05:30", 105.0, day_high=110.0),
         obs("2026-10-02T10:05:00+05:30", 102.0, day_high=110.0),
         obs("2026-10-02T10:10:00+05:30", 100.0, day_high=110.0)]
    r = analytics.giveback(o, monitoring_start_ts="2026-10-02T10:00:00+05:30",
                           observation_session="2026-10-02")
    assert r["observed_high_since_monitoring"] == 102.0
    assert r["giveback_pct"] == 1.96                          # (102-100)/102
    assert r["daily_high_giveback"] == 9.09                   # (110-100)/110
    assert r["unrealized_pnl"] == "unavailable"               # never estimated


def test_peer_coverage_and_skew():
    obs_by = {
        "P1": [obs("2026-10-02T10:01:00+05:30", 10.0, symbol="P1"),
               obs("2026-10-02T10:20:00+05:30", 10.5, symbol="P1")],
        "P2": [obs("2026-10-02T10:18:00+05:30", 20.0, symbol="P2"),
               obs("2026-10-02T10:26:00+05:30", 19.0, symbol="P2")],
        "P3": [],  # uncovered
    }
    r = analytics.peer_confirmation(["P1", "P2", "P3"], obs_by,
                                    monitoring_start_ts="2026-10-02T10:00:00+05:30",
                                    observation_session="2026-10-02",
                                    skew_warning_seconds=300)
    assert r["cohort_size"] == 3 and r["covered"] == 2 and r["sample_count"] == 2
    assert r["mean_change"] == "unavailable"  # 6-minute skew exceeds the declared 5-minute bound
    assert "skew" in r["change_reason"]
    assert r["skew_warning"] is True                          # 10:25 vs 10:20 | >5m vs last stamps
    assert "not market breadth" in r["coverage_note"].lower() or "NOT market breadth" in r["coverage_note"]


def test_peer_raw_price_change_requires_comparable_units_and_timestamps():
    obs_by = {
        "P1": [obs("2026-10-02T10:00:00+05:30", 100.0, symbol="P1"),
               obs("2026-10-02T10:02:00+05:30", 101.0, symbol="P1")],
        "P2": [obs("2026-10-02T10:01:00+05:30", 200.0, symbol="P2"),
               obs("2026-10-02T10:03:00+05:30", 202.0, symbol="P2")],
    }
    r = analytics.peer_confirmation(["P1", "P2"], obs_by,
                                    monitoring_start_ts="2026-10-02T09:59:00+05:30",
                                    observation_session="2026-10-02")
    assert r["mean_change"] == 1.5
    assert r["change_unit"] == "INR"
    assert "raw LTP change" in r["change_definition"] and "not percent" in r["change_definition"]

    obs_by["P2"][0]["price_unit"] = None
    r2 = analytics.peer_confirmation(["P1", "P2"], obs_by,
                                     monitoring_start_ts="2026-10-02T09:59:00+05:30",
                                     observation_session="2026-10-02")
    assert r2["mean_change"] == "unavailable"
    assert "price unit" in r2["change_reason"]


def test_volume_pulse_units_gate_and_reset():
    o = [obs("2026-10-02T10:00:00+05:30", 100.0, cum_volume=1000, value_unit="INR", volume_unit="shares"),
         obs("2026-10-02T10:05:00+05:30", 100.5, cum_volume=1600, value_unit="INR", volume_unit="shares")]
    r = analytics.volume_pulse(o, observation_session="2026-10-02")
    assert r["state"] == "ok" and r["increment"] == 600 and r["rate_per_min"] == 120.0
    assert r["volume_unit"] == "shares"
    assert r["rvol"] == "unavailable"                          # no intraday baselines
    r2 = analytics.volume_pulse([dict(x, volume_unit=None) for x in o], observation_session="2026-10-02")
    assert r2["state"] == "unavailable"
    o3 = [obs("2026-10-02T10:00:00+05:30", 100.0, cum_volume=1000, volume_unit="shares"),
          obs("2026-10-02T10:05:00+05:30", 100.5, cum_volume=400, volume_unit="shares")]
    assert analytics.volume_pulse(o3, observation_session="2026-10-02")["state"] == "unavailable"  # reset never bridged


def test_latest_by_timestamp_and_explicit_session_only():
    reversed_stream = [obs("2026-10-02T10:02:00+05:30", 110.0, day_high=110.0),
                      obs("2026-10-02T10:01:00+05:30", 100.0, day_high=110.0)]
    health = analytics.shortlist_health(PLAN, reversed_stream, observation_session="2026-10-02")
    assert health["rows"][0]["ltp"] == 110.0
    assert health["rows"][0]["strengthening"] is True
    giveback = analytics.giveback(reversed_stream,
                                  monitoring_start_ts="2026-10-02T10:00:00+05:30",
                                  observation_session="2026-10-02")
    assert giveback["last"] == 110.0 and giveback["giveback_pct"] == 0.0

    crossed_session = [obs("2026-10-02T15:29:00+05:30", 100.0, symbol="P1"),
                       dict(obs("2026-10-03T09:16:00+05:30", 110.0, symbol="P1"),
                            session="2026-10-03")]
    peer = analytics.peer_confirmation(["P1"], {"P1": crossed_session},
                                        monitoring_start_ts="2026-10-02T09:00:00+05:30",
                                        observation_session="2026-10-02")
    assert peer["covered"] == 0 and peer["mean_change"] == "unavailable"
    pulse = analytics.volume_pulse(crossed_session, observation_session="2026-10-02")
    assert pulse["state"] == "unavailable"


def test_volume_reset_is_not_bridged_and_units_are_volume_units():
    observations = [
        obs("2026-10-02T10:00:00+05:30", 10, cum_volume=100, value_unit="INR", volume_unit="shares"),
        obs("2026-10-02T10:01:00+05:30", 10, cum_volume=50, value_unit="INR", volume_unit="shares"),
        obs("2026-10-02T10:02:00+05:30", 10, cum_volume=150, value_unit="INR", volume_unit="shares"),
    ]
    result = analytics.volume_pulse(observations, observation_session="2026-10-02")
    assert result["state"] == "unavailable" and "reset" in result["why"]
    mixed_symbol = [
        obs("2026-10-02T10:00:00+05:30", 100, symbol="A", day_high=100),
        obs("2026-10-02T10:01:00+05:30", 50, symbol="B", day_high=100),
    ]
    giveback = analytics.giveback(mixed_symbol, monitoring_start_ts="2026-10-02T09:00:00+05:30",
                                  observation_session="2026-10-02")
    assert giveback["state"] == "unavailable" and "one symbol" in giveback["why"]


def test_invalid_prices_and_levels_are_unavailable():
    invalid_price_stream = [obs("2026-10-02T10:00:00+05:30", 0.0),
                            obs("2026-10-02T10:01:00+05:30", float("nan"))]
    result = analytics.giveback(invalid_price_stream,
                                monitoring_start_ts="2026-10-02T09:00:00+05:30",
                                observation_session="2026-10-02")
    assert result["state"] == "unavailable"
    health = analytics.shortlist_health([dict(PLAN[0], trigger=0)],
                                        [obs("2026-10-02T10:00:00+05:30", 101.0)],
                                        observation_session="2026-10-02")
    assert health["rows"][0]["state"] == "inspect_only"
    assert health["rows"][0]["distance_pct"] is None


def test_alert_review_shape():
    scope = {"symbol": "X", "series": "EQ", "plan_version": "v1", "session": "2026-10-02"}
    events = [
        {**scope, "id": "above", "kind": "ABOVE_ON_FIRST_OBSERVATION", "ts": "2026-10-02T10:00:00+05:30", "price": 100.0},
        {**scope, "id": "hold", "kind": "OBSERVED_HOLD", "ts": "2026-10-02T10:02:00+05:30", "price": 101.0},
        {**scope, "id": "failed", "kind": "OBSERVED_FAILED", "ts": "2026-10-02T10:10:00+05:30", "price": 99.0},
    ]
    observations = [dict(obs("2026-10-02T10:00:00+05:30", 100.0), **scope),
                    obs("2026-10-02T10:02:00+05:30", 98.0),
                    obs("2026-10-02T10:05:00+05:30", 103.0),
                    obs("2026-10-02T10:10:00+05:30", 99.0)]
    observations = [dict(row, **scope) for row in observations]
    r = analytics.alert_review(list(reversed(events)), source_delay_seconds=180,
                               observations=observations, outcome_horizon_seconds=300)
    assert r["event_counts"]["OBSERVED_FAILED"] == 1
    assert r["time_to_failure_seconds"] == [600]
    assert r["false_alert_rate"] == "unavailable"
    assert r["false_alert_state"] == "not_evaluated"
    assert "not a fill" in r["disclaimer"]
    assert r["source_delay_seconds"] == 180
    assert r["scope"] == scope and r["n"] == 3
    assert r["outcome_state"] == "partially_evaluated"
    assert r["outcome_horizon_seconds"] == 300 and r["outcome_n"] == 1
    assert r["outcomes"][0]["forward_return_pct"] == 3.0
    assert r["outcomes"][0]["adverse_excursion_pct"] == 2.0
    assert r["outcome_missingness"][0]["missingness_reason"] == "full observation horizon not present"

    no_horizon = analytics.alert_review(events, source_delay_seconds=180, observations=observations)
    assert no_horizon["outcome_state"] == "not_evaluated"
    assert "horizon" in no_horizon["outcome_reason"]
    mixed = [dict(events[0]), dict(events[1], symbol="Y")]
    refused = analytics.alert_review(mixed, observations=observations, outcome_horizon_seconds=300)
    assert refused["state"] == "not_evaluated" and "mixed identity" in refused["why"]

    unscoped = analytics.alert_review([{"kind": "OBSERVED_FAILED", "ts": events[2]["ts"]}])
    assert unscoped["state"] == "not_evaluated" and "identity/session" in unscoped["why"]


def test_event_review_does_not_bridge_stale_gap_or_count_hold_as_call():
    events = [
        {**EVENT_SCOPE, "id": "above", "kind": "OBSERVED_ABOVE", "ts": "2026-10-02T10:00:00+05:30", "price": 100.0},
        {**EVENT_SCOPE, "id": "hold", "kind": "OBSERVED_HOLD", "ts": "2026-10-02T10:01:00+05:30", "price": 101.0},
        {**EVENT_SCOPE, "id": "gap", "kind": "STALE_GAP", "ts": "2026-10-02T10:02:00+05:30"},
        {**EVENT_SCOPE, "id": "failed", "kind": "OBSERVED_FAILED", "ts": "2026-10-02T10:20:00+05:30", "price": 99.0},
    ]
    result = analytics.alert_review(events)
    assert result["event_counts"]["OBSERVED_ABOVE"] == 1
    assert result["event_counts"]["OBSERVED_HOLD"] == 1
    assert result["false_alert_rate"] == "unavailable"
    assert result["time_to_failure_seconds"] == "unavailable"


def test_volume_same_timestamp_duplicates_do_not_advance_or_conflict():
    first = obs("2026-10-02T10:00:00+05:30", 100.0, cum_volume=100, volume_unit="shares")
    duplicate = dict(first)
    result = analytics.volume_pulse([first, duplicate], observation_session="2026-10-02")
    assert result["state"] == "unavailable"
    conflict = dict(first, cum_volume=200)
    refused = analytics.volume_pulse([first, conflict], observation_session="2026-10-02")
    assert refused["state"] == "unavailable" and "same timestamp" in refused["why"]


def test_same_timestamp_conflicts_fail_closed_across_shared_analytics():
    first = obs("2026-10-02T10:00:00+05:30", 100.0, symbol="X", day_high=100.0)
    identical = dict(first)
    health = analytics.shortlist_health(PLAN, [first, identical], observation_session="2026-10-02")
    assert health["rows"][0]["ltp"] == 100.0 and health["rows"][0]["strengthening"] is None

    conflict = dict(first, ltp=110.0, day_high=110.0)
    health_conflict = analytics.shortlist_health(PLAN, [first, conflict], observation_session="2026-10-02")
    assert health_conflict["rows"][0]["state"] == "unavailable"
    assert "same timestamp" in health_conflict["rows"][0]["why"]
    giveback = analytics.giveback([first, conflict], monitoring_start_ts="2026-10-02T09:59:00+05:30",
                                  observation_session="2026-10-02")
    assert giveback["state"] == "unavailable" and "same timestamp" in giveback["why"]
    peer = analytics.peer_confirmation(["X"], {"X": [first, conflict]},
                                       monitoring_start_ts="2026-10-02T09:59:00+05:30",
                                       observation_session="2026-10-02")
    assert peer["mean_change"] == "unavailable" and "same timestamp" in peer["change_reason"]


def test_no_fabricated_values_anywhere():
    """Every 'unavailable' claim in outputs must be the literal string, never a guessed number."""
    r = analytics.giveback([], monitoring_start_ts="2026-10-02T10:00:00+05:30",
                            observation_session="2026-10-02")
    assert r["state"] == "unavailable"
    r2 = analytics.volume_pulse([], observation_session="2026-10-02")
    assert r2["state"] == "unavailable"
    r3 = analytics.shortlist_health(PLAN, [], observation_session="2026-10-02")
    assert r3["rows"][0]["state"] == "unavailable"


def test_price_unit_is_preserved_only_when_provider_supplies_it():
    raw = {"symbol": "X", "series": "EQ", "ltp": 10.0,
           "exchange_ts": "2026-10-02T10:00:00+05:30", "price_unit": "INR"}
    observed = adapter.normalize_observation(raw, provider="fixture", received_at="2026-10-02T10:01:00+05:30",
                                              session="2026-10-02")
    assert observed["price_unit"] == "INR"
    raw.pop("price_unit")
    assert adapter.normalize_observation(raw, provider="fixture", received_at="2026-10-02T10:01:00+05:30",
                                          session="2026-10-02")["price_unit"] is None


if __name__ == "__main__":
    import analytics  # noqa: E402
    import adapter  # noqa: E402

    tests = [
        ("health: above/below + ADR gate", test_health_above_below_and_adr),
        ("health: inspect_only + unavailable", test_health_inspect_only_and_unavailable),
        ("lifecycle: dwell vs gap + no crossing claim", test_lifecycle_dwell_and_gap_split),
        ("giveback: daily separate, P&L refused", test_giveback_separates_daily_and_refuses_pnl),
        ("timestamp ordering and explicit session scope", test_latest_by_timestamp_and_explicit_session_only),
        ("invalid prices and levels are unavailable", test_invalid_prices_and_levels_are_unavailable),
        ("peer: coverage + skew warning", test_peer_coverage_and_skew),
        ("volume: units gate + reset refused", test_volume_pulse_units_gate_and_reset),
        ("volume reset and symbol identity are not bridged", test_volume_reset_is_not_bridged_and_units_are_volume_units),
        ("alert review: counts + ttf + disclaimer", test_alert_review_shape),
        ("alert review resets pairing at stale gaps", test_event_review_does_not_bridge_stale_gap_or_count_hold_as_call),
        ("volume same-time duplicate and conflict handling", test_volume_same_timestamp_duplicates_do_not_advance_or_conflict),
        ("same-time conflicts fail closed across shared analytics", test_same_timestamp_conflicts_fail_closed_across_shared_analytics),
        ("no fabricated values anywhere", test_no_fabricated_values_anywhere),
        ("explicit price unit passes through; absent unit stays unknown", test_price_unit_is_preserved_only_when_provider_supplies_it),
    ]
    for name, fn in tests:
        check(name, fn)
    total = len(tests)
    print("%d/%d PASS" % (total - len(FAILED), total))
    sys.exit(1 if FAILED else 0)
