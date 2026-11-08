"""Source-backed IPO position-map fixtures. No outcome or signal evaluation.

Attribution-ID: attr-satmaps-luna-s36-ipo-position-map-tests-20261003-001
"""
import datetime as dt
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import build_theme_matrix as B


def bars_for(dates):
    return [{"date": day, "o": 100.0, "h": 102.0, "l": 98.0, "c": 100.0} for day in dates]


def trading_dates(weeks):
    return [dt.date(2026, 1, 5) + dt.timedelta(weeks=w, days=d)
            for w in range(weeks) for d in range(5)]


def test_daily_history_and_warmup():
    dates = trading_dates(5)
    short = B.ipo_radar_position_data(bars_for(dates[:14]), session_day=dates[13])
    assert len(short["history"]) == 14
    assert short["history"][0]["date"] == "2026-01-05"
    assert short["daily"]["ema21"] is None
    assert short["daily"]["atr14"] is None
    assert short["daily"]["reason"] == "EMA21 needs 21 dated daily bars; 14 available"

    ready = B.ipo_radar_position_data(bars_for(dates[:21]), session_day=dates[20])
    assert ready["daily"]["ema21"] == 100.0
    assert ready["daily"]["atr14"] == 4.0
    assert ready["daily"]["distanceAtr"] == 0.0

    long_dates = trading_dates(30)
    bounded = B.ipo_radar_position_data(bars_for(long_dates), session_day=long_dates[-1])
    assert bounded["historyTotalBars"] == 150
    assert len(bounded["history"]) == B.CANDLE_WINDOW_BARS
    assert bounded["history"][0]["date"] == long_dates[30].isoformat()


def test_weekly_history_and_warmup():
    dates = trading_dates(16)
    ready = B.ipo_radar_position_data(bars_for(dates), session_day=dates[-1])
    assert len(ready["weekly"]["bars"]) == 16
    assert ready["weekly"]["completedBars"] == 15
    assert ready["weekly"]["sma10"] == 100.0
    assert ready["weekly"]["atr14"] == 4.0
    assert ready["weekly"]["distanceAtr"] == 0.0
    assert ready["state"] == "near_daily_within_weekly"

    short_dates = trading_dates(10)
    short = B.ipo_radar_position_data(bars_for(short_dates), session_day=short_dates[-1])
    assert short["weekly"]["sma10"] is None
    assert short["weekly"]["reason"] == "SMA10 needs 10 completed listing-week bars; 9 available"

    gap_dates = [day for index, day in enumerate(dates) if index // 5 != 7]
    gap = B.ipo_radar_position_data(bars_for(gap_dates), session_day=gap_dates[-1])
    assert gap["weekly"]["distanceAtr"] is None
    assert "unobserved Monday–Sunday interval" in gap["weekly"]["reason"]

    long_dates = trading_dates(32)
    old_gap_dates = [day for index, day in enumerate(long_dates) if index // 5 != 1]
    old_gap = B.ipo_radar_position_data(bars_for(old_gap_dates), session_day=long_dates[-1])
    assert old_gap["weekly"]["distanceAtr"] is None
    assert "unobserved Monday–Sunday interval" in old_gap["weekly"]["reason"]


def test_partition_boundaries_and_bad_history():
    assert B.ipo_position_state(-0.5, 0.0) == "near_daily_within_weekly"
    assert B.ipo_position_state(1.0, 4.0) == "near_daily_within_weekly"
    assert B.ipo_position_state(-0.501, 4.001) == "below_daily_above_weekly"
    assert B.ipo_position_state(1.001, 4.001) == "above_daily_above_weekly"
    assert B.ipo_position_state(0.0, -0.001) == "below_weekly_average"
    assert B.ipo_position_state(-0.5001, 2.0) == "below_daily_within_weekly"
    assert B.ipo_position_state(1.0001, 2.0) == "above_daily_within_weekly"
    assert B.ipo_position_state(0.0, 4.0001) == "near_daily_above_weekly"
    assert B.ipo_position_state(None, 0.0) == "unavailable"

    dates = trading_dates(5)[:21]
    duplicate = bars_for(dates)
    duplicate[1]["date"] = duplicate[0]["date"]
    duplicate_result = B.ipo_radar_position_data(duplicate)
    assert duplicate_result["daily"]["distanceAtr"] is None
    assert "duplicate or out-of-order" in duplicate_result["daily"]["reason"]

    nonfinite = bars_for(dates)
    nonfinite[3]["h"] = float("nan")
    nonfinite_result = B.ipo_radar_position_data(nonfinite)
    assert nonfinite_result["daily"]["distanceAtr"] is None
    assert "non-finite" in nonfinite_result["daily"]["reason"]

    future_dates = trading_dates(5)[:21]
    future = B.ipo_radar_position_data(bars_for(future_dates), session_day=future_dates[19])
    assert future["daily"]["bars"] == 20
    assert future["daily"]["ema21"] is None
    assert future["history"][-1]["date"] == future_dates[19].isoformat()

    malformed = bars_for(dates)
    malformed[0]["date"] = None
    malformed_result = B.ipo_radar_position_data(malformed)
    assert malformed_result["daily"]["distanceAtr"] is None
    assert "invalid session date" in malformed_result["daily"]["reason"]

    inconsistent = bars_for(dates)
    inconsistent[2]["h"] = 97.0
    inconsistent_result = B.ipo_radar_position_data(inconsistent)
    assert inconsistent_result["daily"]["distanceAtr"] is None
    assert "inconsistent positive OHLC" in inconsistent_result["daily"]["reason"]

    flat = [{"date": day, "o": 100.0, "h": 100.0, "l": 100.0, "c": 100.0}
            for day in future_dates[:21]]
    zero_atr = B.ipo_radar_position_data(flat, session_day=future_dates[20])
    assert zero_atr["daily"]["distanceAtr"] is None
    assert "ATR14 is zero" in zero_atr["daily"]["reason"]


if __name__ == "__main__":
    test_daily_history_and_warmup()
    test_weekly_history_and_warmup()
    test_partition_boundaries_and_bad_history()
    print("IPO position map: source/history fixtures PASS")
