"""Minimal read-only repro for Phase D's DEP extraction failures.

Run from the SatMaps project root:
    python design/missed_signals_2026-10-28/repro_dep_extraction.py

Uses a synthetic qualifying Day-1 earnings gap. It does not run the study or write
production data.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
TOOLS = ROOT / "web" / "tools"
if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))

import archetypes as ARCH  # noqa: E402


def fixture():
    n = 220
    close = np.full(n, 100.0)
    open_ = close.copy()
    high = np.full(n, 101.0)
    low = np.full(n, 99.0)
    volume = np.full(n, 1000.0)
    turnover_lakhs = np.full(n, 3000.0)  # 30 Cr median, above 20 Cr gate
    day1 = 210
    open_[day1], high[day1], low[day1], close[day1] = 110.0, 113.0, 109.0, 112.0
    volume[day1], turnover_lakhs[day1] = 5000.0, 3500.0
    dates = [f"2025-{1 + (j // 28):02d}-{(j % 28) + 1:02d}" for j in range(n)]
    bars = ARCH.Bars(
        "FIXTURE", dates, open_, high, low, close, volume,
        t=turnover_lakhs, avg={dates[day1]: 111.5},
    )
    return bars, dates, day1, high, low


def main():
    bars, dates, day1, high, low = fixture()
    anchors, reason = ARCH.day1_anchors(bars, day1)
    assert isinstance(anchors, dict) and reason is None
    assert anchors["medTurnCr"] == 30.0
    kind, reason = ARCH.classify_day1(anchors)
    assert (kind, reason) == ("DEP_CAP", None), (kind, reason)

    # This is the exact Phase D call shape: tuple return passed as anchors dict.
    try:
        ARCH.classify_day1(ARCH.day1_anchors(bars, day1))
    except TypeError as exc:
        assert "tuple indices must be integers" in str(exc), str(exc)
    else:
        raise AssertionError("expected tuple-return mismatch to raise TypeError")

    # With tuple unpacking corrected, the study's synthetic state still fails:
    # production replay_event initializes these invalidation flags.
    incomplete_state = dict(
        inv={}, armed=dict(price=float(high[day1 + 1]) + 0.05,
                           stop=float(low[day1 + 1]) * 0.998),
        state="STALKING", transitions=[], firstSeen=dates[day1],
    )
    try:
        ARCH.build_event_candidate(
            bars, day1, day1 + 3, anchors, kind, incomplete_state, ctx={},
        )
    except KeyError as exc:
        assert exc.args == ("crap",), exc.args
    else:
        raise AssertionError("expected empty inv map to raise KeyError('crap')")

    print("PASS: correct anchors classify DEP_CAP")
    print("PASS: Phase D tuple call raises TypeError")
    print("PASS: synthetic empty inv state raises KeyError('crap')")


if __name__ == "__main__":
    main()
