from datetime import date, timedelta
import sys
from pathlib import Path
import pytest

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import ipo_study as I
import build_ipo as B


def _dates(n=80):
    start = date(2026, 1, 1)
    return [(start + timedelta(days=i)).isoformat() for i in range(n)]


def _bars(symbol, dates, *, fill_open=110.0, fill_high=120.0, fill_low=89.0,
          fill_close=89.0, fill_volume=100.0):
    n = len(dates)
    bars = {
        "s": symbol, "d": list(dates), "o": [99.0] * n, "h": [101.0] * n,
        "l": [98.0] * n, "c": [100.0] * n, "v": [100.0] * n,
        "t": [10.0] * n, "pc": [100.0] * n,
    }
    bars["o"][16], bars["h"][16], bars["l"][16], bars["c"][16], bars["v"][16] = (
        fill_open, fill_high, fill_low, fill_close, fill_volume)
    return bars


def _evaluate(bars, k, _item, _listed, _index):
    if k != 15:
        return {"bo": False, "initialHigh": {"breakToday": False}}
    return {
        "bo": False, "inBaseC": True, "pivot": 100.0, "baseClass": "J_CURVE", "baseLow": 90.0,
        "adr": 5.0, "close": 99.0, "d": bars["d"][k],
        "initialHigh": {"breakToday": False},
    }


def _study(bars, dates, listings=None, router=None, provenance=None):
    return I.build_study(
        listings or [{"symbol": "TEST", "listed_on": dates[0], "identity_match": True}],
        bars, dates, router or {dates[15]: "CHOPPY"}, _evaluate,
        {"J_CURVE": "J-curve"},
        reference_meta={"historical_point_in_time": False},
        router_provenance=provenance,
    )


def _cell(study, *, age="d15-29", state="CHOPPY", cls="J_CURVE", signal="base_breakout"):
    return next(c for c in study["cells"] if (c["age_bucket"], c["router_state"], c["class_code"], c["signal_type"])
                == (age, state, cls, signal))


def test_buy_stop_gaps_to_open_and_target_uses_signal_day_adr_amount_before_stop():
    dates = _dates()
    bars = _bars("TEST", dates)
    bars["o"][18], bars["h"][18], bars["l"][18], bars["c"][18] = 118.0, 122.0, 117.0, 121.0
    study = _study({"TEST": bars}, dates)
    cell = _cell(study)

    assert cell["n_candidates"] == 1
    assert cell["buy_stop"]["n_filled"] == 1
    assert study["events"][0]["entry_price"] == 110.0
    # Entry is max(open=110, trigger=100). Signal close=99 and ADR=5% => Rs4.95;
    # the Rs10 target is touched before the same-day close below the base low.
    assert cell["buy_stop"]["horizons"]["D3"]["median_return_pct"] == 10.0
    assert cell["buy_stop"]["horizons"]["D3"]["plus_2adr_before_low_close_pct"] == 100.0


def test_unreached_trigger_is_unfilled_and_zero_volume_or_locked_touch_is_unknown():
    dates = _dates()
    no_touch = _bars("NO_TOUCH", dates, fill_open=95, fill_high=99, fill_low=94, fill_close=98)
    zero_volume = _bars("ZERO_VOL", dates, fill_volume=0)
    locked = _bars("LOCKED", dates, fill_open=100, fill_high=100, fill_low=100, fill_close=100)
    study = _study({"NO_TOUCH": no_touch, "ZERO_VOL": zero_volume, "LOCKED": locked}, dates, [
        {"symbol": s, "listed_on": dates[0], "identity_match": True}
        for s in ("NO_TOUCH", "ZERO_VOL", "LOCKED")
    ])
    cell = _cell(study)

    assert cell["n_candidates"] == 3
    assert cell["buy_stop"]["unfilled_n"] == 1
    assert cell["buy_stop"]["execution_evidence_missing_n"] == 2
    assert cell["buy_stop"]["n_filled"] == 0


def test_missing_price_history_stays_in_listing_coverage():
    dates = _dates()
    study = _study({}, dates, [{"symbol": "MISSING", "listed_on": dates[0], "identity_match": True}])

    assert study["listing_coverage"]["n_reference_rows"] == 1
    assert study["listing_coverage"]["statuses"]["missing_price_history"] == 1
    assert study["listing_coverage"]["missing_price_symbols"] == ["MISSING"]


def test_listing_age_buckets_are_half_open_and_nonoverlapping():
    assert [I.age_bucket(n) for n in (14, 15, 29, 30, 74, 75, 249, 250)] == [
        None, "d15-29", "d15-29", "d30-74", "d30-74", "d75-249", "d75-249", None]


def test_initial_high_breakout_is_a_distinct_prior_level_signal():
    dates = _dates()

    def evaluate(bars, k, _item, _listed, _index):
        if k == 15:
            return {"bo": False, "inBaseC": False, "baseClass": "DEEP_NARROW", "baseLow": 80.0, "adr": 4.0,
                    "close": 95.0, "d": bars["d"][k],
                    "initialHigh": {"breakToday": False, "level": 96.0}}
        return {"bo": False, "initialHigh": {"breakToday": False}}

    study = I.build_study([{"symbol": "TEST", "listed_on": dates[0]}],
                          {"TEST": _bars("TEST", dates)}, dates, {dates[15]: "EXPANDING"},
                          evaluate, {"DEEP_NARROW": "Deep narrow"})
    cell = _cell(study, age="d15-29", state="EXPANDING", cls="DEEP_NARROW", signal="initial_high_breakout")

    assert cell["n_candidates"] == 1
    assert study["events"][0]["trigger_price"] == 96.0
    assert study["events"][0]["trigger_basis"] == "first-session-period high from CLASS_RULES"


def test_missing_next_exchange_session_bar_is_counted_not_backfilled():
    dates = _dates()
    bars = _bars("TEST", dates)
    for key in bars:
        if isinstance(bars[key], list):
            del bars[key][16]
    study = _study({"TEST": bars}, dates)
    cell = _cell(study)

    assert cell["buy_stop"]["n_filled"] == 0
    assert cell["buy_stop"]["missing_fill_n"] == 1
    assert study["events"][0]["fill_status"] == "missing_next_session_bar"


def test_immature_horizons_keep_null_metrics_and_censor_count():
    dates = _dates(20)
    study = _study({"TEST": _bars("TEST", dates)}, dates)
    cell = _cell(study)

    assert cell["buy_stop"]["horizons"]["D3"]["n"] == 1
    assert cell["buy_stop"]["horizons"]["D20"]["n"] == 0
    assert cell["buy_stop"]["horizons"]["D20"]["not_mature_n"] == 1
    assert cell["buy_stop"]["horizons"]["D20"]["median_return_pct"] is None


def test_existing_chhirag_class_and_pivot_are_signal_close_asof():
    dates = _dates(30)
    bars = {"d": dates, "o": [100.0] * 30, "h": [101.0] * 30, "l": [99.0] * 30,
            "c": [100.0] * 30, "v": [100.0] * 30, "t": [10.0] * 30}
    before = B.evaluate(bars, 20, {"kind": "ipo", "issue": None}, dates[0], None)
    changed = {k: list(v) for k, v in bars.items()}
    changed["h"][21:] = [1000.0] * 9
    changed["l"][21:] = [1.0] * 9
    changed["c"][21:] = [900.0] * 9
    after = B.evaluate(changed, 20, {"kind": "ipo", "issue": None}, dates[0], None)

    assert before["baseClass"] == "SHALLOW_WIDE"
    assert (before["baseClass"], before["pivot"], before["adr"], before["baseLow"]) == (
        after["baseClass"], after["pivot"], after["adr"], after["baseLow"])


def test_default_build_runs_study_after_legacy_build_and_surfaces_study_failure(monkeypatch):
    calls = []
    monkeypatch.setattr(B, "main", lambda: calls.append("legacy"))

    def fail_study():
        calls.append("study")
        raise RuntimeError("study export failed")

    monkeypatch.setattr(B, "main_study_only", fail_study)
    with pytest.raises(RuntimeError, match="study export failed"):
        B.run_default_build()

    assert calls == ["legacy", "study"]


def _episode_evaluate(bars, k, _item, _listed, _index):
    if 15 <= k <= 17:
        return {"inBaseC": True, "pivot": 100.0, "baseClass": "J_CURVE", "baseLow": 90.0, "adr": 5.0,
                "close": 99.0, "durationD": k - 10, "initialHigh": {"breakToday": False}}
    if 20 <= k <= 21:
        return {"inBaseC": True, "pivot": 100.0, "baseClass": "J_CURVE", "baseLow": 90.0, "adr": 5.0,
                "close": 99.0, "durationD": k - 20, "initialHigh": {"breakToday": False}}
    return {"bo": False, "initialHigh": {"breakToday": False}}


def test_base_episode_dedup_keeps_one_event_per_base_high_anchor():
    dates = _dates(40)
    router = {dates[k]: "CHOPPY" for k in (15, 16, 17, 20, 21)}
    study = I.build_study([{"symbol": "TEST", "listed_on": dates[0]}],
                          {"TEST": _bars("TEST", dates)}, dates, router,
                          _episode_evaluate, {"J_CURVE": "J-curve"})
    cell = _cell(study, state="CHOPPY", cls="J_CURVE", signal="base_breakout")

    assert cell["n_candidates"] == 2
    assert cell["raw_attempts"] == 5
    assert cell["deduped_away"] == 3
    assert sorted(e["episode"] for e in study["events"]) == ["TEST:base:10", "TEST:base:20"]
    assert study["diagnostics"]["raw_attempts"] == 5
    assert study["diagnostics"]["signals"] == 2
    assert study["diagnostics"]["deduped_away"] == 3


def test_initial_high_episode_is_one_event_per_symbol_because_the_level_is_fixed():
    dates = _dates(30)

    def evaluate(bars, k, _item, _listed, _index):
        if k >= 15:
            return {"bo": False, "inBaseC": False, "baseClass": "DEEP_NARROW", "baseLow": 80.0, "adr": 4.0,
                    "close": 95.0, "durationD": 10, "initialHigh": {"breakToday": False, "level": 96.0}}
        return {"bo": False, "initialHigh": {"breakToday": False}}

    study = I.build_study([{"symbol": "TEST", "listed_on": dates[0]}],
                          {"TEST": _bars("TEST", dates)}, dates,
                          {dates[k]: "EXPANDING" for k in range(15, 30)},
                          evaluate, {"DEEP_NARROW": "Deep narrow"})
    cell = _cell(study, state="EXPANDING", cls="DEEP_NARROW", signal="initial_high_breakout")

    assert cell["n_candidates"] == 1
    assert cell["raw_attempts"] == 15
    assert cell["deduped_away"] == 14


def test_ipo_cell_keeps_router_provenance_counts():
    dates = _dates()
    study = I.build_study([{"symbol": "TEST", "listed_on": dates[0]}],
                          {"TEST": _bars("TEST", dates)}, dates,
                          {dates[15]: "UNKNOWN_WARMUP"}, _evaluate, {"J_CURVE": "J-curve"},
                          router_provenance={dates[15]: "UNKNOWN_WARMUP"})
    cell = _cell(study, state="UNKNOWN_STATE")

    assert study["events"][0]["router_provenance"] == "UNKNOWN_WARMUP"
    assert cell["provenance_counts"] == {"UNKNOWN_WARMUP": 1}


def test_ipo_persisted_provenance_is_counted_per_cell():
    dates = _dates()
    study = I.build_study([{"symbol": "TEST", "listed_on": dates[0]}],
                          {"TEST": _bars("TEST", dates)}, dates,
                          {dates[15]: "CHOPPY"}, _evaluate, {"J_CURVE": "J-curve"},
                          router_provenance={dates[15]: "persisted"})
    cell = _cell(study, state="CHOPPY")

    assert cell["provenance_counts"] == {"persisted": 1}
