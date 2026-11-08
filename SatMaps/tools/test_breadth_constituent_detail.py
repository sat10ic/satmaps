"""S44 exact-population fixtures for the existing market above-50% measure.

Attribution-ID: attr-satmaps-luna-s44-breadth-detail-20261003-001
"""
from __future__ import annotations

import datetime as dt
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
import build_theme_matrix as builder  # noqa: E402


def test_market_detail_keeps_daily_population_and_reconciles_value() -> None:
    days = [dt.date(2026, 1, 1) + dt.timedelta(days=i) for i in range(52)]
    x = [100.0] * 50 + [120.0, 80.0]
    y = [100.0] * 50 + [101.0, None]
    closes = pd.DataFrame({"X": x, "Y": y}, index=days)
    sma50 = closes.rolling(50).mean()

    detail = builder.market50_member_payload(days, closes, sma50, sessions=3)

    assert detail == {
        "dates": [d.isoformat() for d in days[-3:]],
        "symbols": ["X", "Y"],
        "states": {"X": "010", "Y": "01."},
        "counts": [2, 2, 1],
        "aboveCounts": [0, 2, 0],
        "source": "loaded canonical dated bhavcopy sessions",
        "sourceThrough": days[-1].isoformat(),
        "sourceSessionCount": len(days),
        "calendarNote": "Observed source sessions only; exchange-calendar completeness is not certified.",
    }
    for i, value in enumerate((0.0, 100.0, 0.0)):
        assert round(100 * detail["aboveCounts"][i] / detail["counts"][i], 2) == value


def test_compute_market_detail_matches_existing_series_population() -> None:
    days = [dt.date(2026, 1, 1) + dt.timedelta(days=i) for i in range(52)]
    data = {
        "A": {"dates": days, "closes": [100.0] * 50 + [110.0, 90.0],
              "changes": [0.0] * 52, "turnovers": [1.0] * 52},
        "B": {"dates": days, "closes": [100.0] * 50 + [90.0, 110.0],
              "changes": [0.0] * 52, "turnovers": [1.0] * 52},
    }
    breadth, _ = builder.compute_breadth_and_regime(days, data)
    detail = breadth["market50Detail"]
    assert detail["dates"] == [d.isoformat() for d in days[-60:]]
    for i, pct in enumerate(breadth["series"]["above50dma"]):
        if pct is None:
            assert detail["counts"][i] == 0
        else:
            assert round(100 * detail["aboveCounts"][i] / detail["counts"][i], 2) == pct
    assert detail["counts"][-2:] == [2, 2]
    assert detail["aboveCounts"][-2:] == [1, 1]


if __name__ == "__main__":
    test_market_detail_keeps_daily_population_and_reconciles_value()
    test_compute_market_detail_matches_existing_series_population()
    print("S44 market constituent detail: PASS (2 fixture groups)")
