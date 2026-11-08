import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import ep_study as E
import numpy as np


def test_target_uses_signal_day_adr_amount_when_the_fill_gaps():
    arrays = {
        "dates": ["2026-01-21", "2026-01-22"],
        "open": np.array([100.0, 110.0]),
        "high": np.array([102.0, 118.5]),
        "low": np.array([98.0, 109.0]),
        "close": np.array([100.0, 110.0]),
    }
    result = E._outcome(arrays, 110.0, 1, 0, 98.0, 4.0, 1)
    # Signal-day ADR is Rs4; target=110+2*4=118, reached by 118.5.
    # Rebasing ADR to the gapped entry would incorrectly set target=118.8.
    assert result["target_known"] is True
    assert result["target_hit"] is True


def _bars():
    rows = []
    for i in range(20):
        rows.append({
            "symbol": "TEST", "date": f"2026-01-{i + 1:02d}",
            "open": 100.0, "high": 102.0, "low": 98.0, "close": 100.0,
            "volume": 1000.0,
        })
    rows.extend([
        {"symbol": "TEST", "date": "2026-01-21", "open": 100.0, "high": 110.0, "low": 90.0, "close": 105.0, "volume": 1000.0},
        {"symbol": "TEST", "date": "2026-01-22", "open": 108.0, "high": 120.0, "low": 100.0, "close": 111.0, "volume": 1000.0},
        {"symbol": "TEST", "date": "2026-01-23", "open": 111.0, "high": 114.0, "low": 108.0, "close": 112.0, "volume": 1000.0},
        {"symbol": "TEST", "date": "2026-01-24", "open": 112.0, "high": 116.0, "low": 110.0, "close": 115.0, "volume": 1000.0},
        {"symbol": "TEST", "date": "2026-01-25", "open": 113.0, "high": 118.0, "low": 112.0, "close": 117.0, "volume": 1000.0},
    ])
    return rows


def _event():
    return {"s": "TEST", "d": "2026-01-21", "type": "EP", "shape": "Gap",
            "gap": 10.0, "o": 100.0, "h": 110.0, "l": 90.0, "c": 105.0}


def _rules():
    return {"dEpMin": 3, "dEpMax": 15, "dEpDrift": 15.0, "hold": 0.70}


def _cell(study, cohort, state, gap_bucket, shape):
    return next(c for c in study["cells"] if (c["cohort"], c["router_state"], c["gap_bucket"], c["shape"])
                == (cohort, state, gap_bucket, shape))


def test_ep_ladder_has_fillable_open_and_day1_high_touch_with_fill_relative_metrics():
    study = E.build_ladder([_event()], _bars(), {"2026-01-21": "EXPANDING"}, delayed_rules=_rules())
    cell = _cell(study, "EP", "EXPANDING", "8-12%", "gap")

    assert cell["n_candidates"] == 1
    assert cell["day2_open"]["n_filled"] == 1
    assert cell["day2_open"]["horizons"]["D1"]["median_return_pct"] == 2.78
    assert cell["day2_open"]["horizons"]["D1"]["median_mfe_pct"] == 11.11
    assert cell["day2_open"]["horizons"]["D1"]["plus_2adr_before_low_close_pct"] == 100.0
    assert cell["day2_high_touch"]["n_filled"] == 1
    assert cell["day2_high_touch"]["horizons"]["D1"]["median_return_pct"] == 0.91
    assert cell["day2_high_touch"]["trigger_basis"] == "day-1-high touch; tick increment unavailable"


def test_unfilled_buy_stop_is_not_counted_as_a_trade_and_missing_router_is_explicit():
    rows = _bars()
    rows[21]["high"] = 109.0
    study = E.build_ladder([_event()], rows, {}, delayed_rules=_rules())
    cell = _cell(study, "EP", "UNKNOWN_HISTORY", "8-12%", "gap")

    assert cell["day2_open"]["n_filled"] == 1
    assert cell["day2_high_touch"]["n_filled"] == 0
    assert cell["day2_high_touch"]["unfilled_n"] == 1
    assert cell["day2_high_touch"]["horizons"]["D1"]["n"] == 0


def test_delayed_ep_is_formed_at_first_asof_eligible_session_not_backdated():
    rows = _bars()
    rows[21]["close"] = 103.0
    rows[22]["close"] = 103.0
    rows[23]["close"] = 106.0
    rows[23]["open"] = 105.0
    rows[23]["high"] = 108.0
    rows[23]["low"] = 104.0
    rows[24]["open"] = 107.0
    rows[24]["high"] = 109.0
    rows[24]["low"] = 106.0
    rows[24]["close"] = 108.0

    study = E.build_ladder([_event()], rows, {"2026-01-24": "CHOPPY"}, delayed_rules=_rules(),
                           sample_from="2026-01-24", sample_to="2026-01-25")
    cell = _cell(study, "dEP", "CHOPPY", "8-12%", "gap")
    ep_cell = _cell(study, "EP", "UNKNOWN_HISTORY", "8-12%", "gap")

    assert cell["n_candidates"] == 1
    assert ep_cell["n_candidates"] == 0
    assert cell["candidate_dates"] == ["2026-01-24"]
    assert cell["day2_open"]["n_filled"] == 1


def test_each_group_materializes_all_horizons_and_split_scale_break_is_excluded():
    rows = _bars()
    rows[22]["open"] = 50.0
    rows[22]["close"] = 50.0
    rows[22]["high"] = 51.0
    rows[22]["low"] = 49.0
    study = E.build_ladder([_event()], rows, {"2026-01-21": "CHOPPY"}, delayed_rules=_rules())
    cell = _cell(study, "EP", "CHOPPY", "8-12%", "gap")

    assert set(cell["day2_open"]["horizons"]) == {"D1", "D3", "D5", "D10", "D20", "D60"}
    assert cell["day2_open"]["horizons"]["D1"]["n"] == 1
    assert cell["day2_open"]["horizons"]["D3"]["n"] == 0
    assert cell["day2_open"]["horizons"]["D3"]["scale_break_excluded_n"] == 1


def test_zero_sample_cells_are_present_with_n_zero():
    study = E.build_ladder([], _bars(), {}, delayed_rules=_rules())
    cell = _cell(study, "dEP", "UNKNOWN_HISTORY", "<6%", "no_gap")

    assert cell["n_candidates"] == 0
    assert cell["day2_open"]["horizons"]["D60"]["n"] == 0


def test_zero_volume_touch_is_not_asserted_fillable():
    rows = _bars()
    rows[21]["volume"] = 0
    study = E.build_ladder([_event()], rows, {"2026-01-21": "CHOPPY"}, delayed_rules=_rules())
    cell = _cell(study, "EP", "CHOPPY", "8-12%", "gap")

    assert cell["day2_open"]["n_filled"] == 0
    assert cell["day2_open"]["execution_evidence_missing_n"] == 1
    assert cell["day2_high_touch"]["n_filled"] == 0
    assert cell["day2_high_touch"]["execution_evidence_missing_n"] == 1


def test_ladder_preserves_pattern_event_catalyst_provenance_counts():
    events = [_event() | {"type": kind} for kind in ("EP", "Thrust", "Unknown")]
    study = E.build_ladder(events, _bars(), {}, delayed_rules=_rules())

    assert study["event_provenance"]["price_pattern_event_count"] == 3
    assert study["event_provenance"]["catalyst_status_counts"] == {"EP": 1, "Thrust": 1, "Unknown": 1}


def test_router_history_uses_asof_jsonl_and_keeps_provenance(tmp_path):
    history = tmp_path / "market_state_history_asof.jsonl"
    rows = [
        {"session": "2026-01-20", "router": "CHOPPY", "provenance": "persisted"},
        {"session": "2026-01-21", "router": "EXPANDING", "provenance": "recomputed_asof"},
        {"session": "2026-01-22", "router": "UNKNOWN_WARMUP", "provenance": "recomputed_asof"},
    ]
    history.write_text("\n".join(json.dumps(r) for r in rows) + "\n", encoding="utf-8")

    states, provenance, info = E.load_router_history(history_path=history)

    assert states == {"2026-01-20": "CHOPPY", "2026-01-21": "EXPANDING", "2026-01-22": "UNKNOWN_WARMUP"}
    assert provenance == {"2026-01-20": "persisted", "2026-01-21": "recomputed_asof",
                          "2026-01-22": "UNKNOWN_WARMUP"}
    assert info["sources"] == ["design/data/market_state_history_asof.jsonl"]
    assert info["persisted_sessions"] == 1
    assert info["recomputed_sessions"] == 1
    assert info["legacy_persisted_dirs_read"] is False


def test_router_history_excludes_absent_dates_and_counts_sample_window_provenance(tmp_path):
    history = tmp_path / "market_state_history_asof.jsonl"
    rows = [
        {"session": "2026-01-20", "router": "CHOPPY", "provenance": "persisted"},
        {"session": "2026-01-21", "router": "EXPANDING", "provenance": "recomputed_asof"},
        {"session": "2026-01-22", "router": "UNKNOWN_WARMUP", "provenance": "recomputed_asof"},
    ]
    history.write_text("\n".join(json.dumps(r) for r in rows) + "\n", encoding="utf-8")

    states, _provenance, info = E.load_router_history(history_path=history, sample_from="2026-01-21",
                                                      sample_to="2026-01-22")

    assert "2026-01-23" not in states
    assert info["resolved_sessions_in_sample_window"] == 2
    assert info["provenance_counts_in_sample_window"] == {"persisted": 0, "recomputed_asof": 1,
                                                          "UNKNOWN_WARMUP": 1}


def test_ladder_keeps_per_cell_router_provenance_counts():
    study = E.build_ladder([_event()], _bars(), {"2026-01-21": "EXPANDING"}, delayed_rules=_rules(),
                           router_provenance_by_date={"2026-01-21": "recomputed_asof"})
    cell = _cell(study, "EP", "EXPANDING", "8-12%", "gap")

    assert cell["n_candidates"] == 1
    assert cell["provenance_counts"] == {"recomputed_asof": 1}


def test_warmup_router_state_is_unknown_state_with_warmup_provenance():
    study = E.build_ladder([_event()], _bars(), {"2026-01-21": "UNKNOWN_WARMUP"}, delayed_rules=_rules(),
                           router_provenance_by_date={"2026-01-21": "UNKNOWN_WARMUP"})
    cell = _cell(study, "EP", "UNKNOWN_STATE", "8-12%", "gap")

    assert cell["n_candidates"] == 1
    assert cell["provenance_counts"] == {"UNKNOWN_WARMUP": 1}
