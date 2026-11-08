"""S41 selected Theme/Sector position-map source fixtures.

Attribution-ID: attr-satmaps-luna-s41-position-source-20261003-001
"""
import datetime as dt
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import build_theme_matrix as B


def trading_dates(weeks):
    return [dt.date(2026, 1, 5) + dt.timedelta(weeks=w, days=d)
            for w in range(weeks) for d in range(5)]


def series_for(dates):
    return {
        "dates": dates,
        "opens": [100.0] * len(dates),
        "highs": [102.0] * len(dates),
        "lows": [98.0] * len(dates),
        "closes": [100.0] * len(dates),
        "prevs": [100.0] * len(dates),
        "volumes": [1.0] * len(dates),
        "turnovers": [1.0] * len(dates),
    }


def test_theme_position_map_reuses_frozen_daily_weekly_definitions_and_partitions_members():
    dates = trading_dates(32)
    future = dates[-1] + dt.timedelta(days=7)
    data = {
        "FULL": series_for(dates + [future]),
        "SHORT_WEEKLY": series_for(trading_dates(7)),
    }
    rows = [
        {"s": "FULL", "etf": "", "sub": "Group A", "sector": "Sector A", "ind": "Industry A"},
        {"s": "SHORT_WEEKLY", "etf": "", "sub": "Group A", "sector": "Sector A", "ind": "Industry A"},
        {"s": "NO_HISTORY", "etf": "", "sub": "Group A", "sector": "Sector A", "ind": "Industry A"},
        {"s": "ETF_ROW", "etf": "UNDERLYING", "sub": "Group A", "sector": "Sector A", "ind": "Industry A"},
        {"s": "UNMAPPED", "etf": "", "sub": B.UNMAPPED, "sector": B.UNMAPPED, "ind": B.UNMAPPED},
    ]

    result = B.build_theme_position_map(
        rows, data, dates, session_day=dates[-1], source_file="sec_bhavdata_full_01102026.csv"
    )

    assert result["definition"] == "theme-sector-position-v1.0"
    assert result["session"] == dates[-1].isoformat()
    assert result["source"] == "data/bhavcopy/sec_bhavdata_full_01102026.csv"
    assert result["sourceFirstDate"] == dates[0].isoformat()
    assert result["sourceLastDate"] == dates[-1].isoformat()
    assert set(result["bySymbol"]) == {"FULL", "SHORT_WEEKLY", "NO_HISTORY"}

    full = result["bySymbol"]["FULL"]
    assert full["daily"]["averageName"] == "EMA21"
    assert full["daily"]["average"] == 100.0
    assert full["daily"]["atr14"] == 4.0
    assert full["daily"]["distanceAtr"] == 0.0
    assert full["daily"]["distanceAtrExact"] == 0.0
    assert full["weekly"]["averageName"] == "SMA10"
    assert full["weekly"]["average"] == 100.0
    assert full["weekly"]["atr14"] == 4.0
    assert full["weekly"]["distanceAtr"] == 0.0
    assert full["weekly"]["distanceAtrExact"] == 0.0
    assert full["weekly"]["closeDate"] == dates[-6].isoformat()
    assert full["state"] == "near_daily_within_weekly"

    short = result["bySymbol"]["SHORT_WEEKLY"]
    assert short["daily"]["distanceAtr"] == 0.0
    assert short["weekly"]["distanceAtr"] is None
    assert "SMA10 needs 10 completed" in short["weekly"]["reason"]
    assert short["state"] == "unavailable"

    missing = result["bySymbol"]["NO_HISTORY"]
    assert missing["daily"]["distanceAtr"] is None
    assert missing["weekly"]["distanceAtr"] is None
    assert missing["daily"]["reason"]
    assert missing["weekly"]["reason"]

    states = [result["bySymbol"][symbol]["state"] for symbol in result["bySymbol"]]
    assert len(states) == 3
    assert states.count("unavailable") == 2
    assert len(states) == sum(states.count(state) for state in set(states))


def test_theme_position_map_preserves_exact_coordinates_at_frozen_state_boundaries():
    day = dt.date(2026, 10, 1)
    cases = {
        "WNEG": (0.0, -0.0004),
        "DLOW": (-0.5001, 0.0),
        "DHIGH": (1.0001, 0.0),
        "WHIGH": (0.0, 4.0001),
        "EQUAL": (-0.5, 4.0),
    }
    ordered = sorted(cases)
    original = B.ipo_radar_position_data
    calls = {"index": 0}

    def exact_fixture(_bars, session_day=None):
        symbol = ordered[calls["index"]]
        calls["index"] += 1
        daily_exact, weekly_exact = cases[symbol]
        return {
            "daily": {
                "ema21": 100.0, "atr14": 4.0,
                "distanceAtr": round(daily_exact, 3), "distanceAtrExact": daily_exact,
                "bars": 30, "reason": None,
            },
            "weekly": {
                "sma10": 100.0, "atr14": 4.0,
                "distanceAtr": round(weekly_exact, 3), "distanceAtrExact": weekly_exact,
                "bars": [], "totalBars": 15, "completedBars": 15, "reason": None,
            },
            "state": B.ipo_position_state(daily_exact, weekly_exact),
        }

    B.ipo_radar_position_data = exact_fixture
    try:
        rows = [{"s": symbol, "etf": "", "sub": "Group A"} for symbol in cases]
        series = {symbol: series_for([day]) for symbol in cases}
        result = B.build_theme_position_map(rows, series, [day], day, "fixture.csv")
    finally:
        B.ipo_radar_position_data = original

    for symbol, (daily_exact, weekly_exact) in cases.items():
        member = result["bySymbol"][symbol]
        assert member["daily"]["distanceAtrExact"] == daily_exact
        assert member["weekly"]["distanceAtrExact"] == weekly_exact
        assert member["state"] == B.ipo_position_state(daily_exact, weekly_exact)
    assert result["bySymbol"]["WNEG"]["weekly"]["distanceAtr"] == 0.0
    assert result["bySymbol"]["WNEG"]["state"] == "below_weekly_average"


if __name__ == "__main__":
    test_theme_position_map_reuses_frozen_daily_weekly_definitions_and_partitions_members()
    test_theme_position_map_preserves_exact_coordinates_at_frozen_state_boundaries()
    print("Theme/Sector position-map source fixture: PASS")
