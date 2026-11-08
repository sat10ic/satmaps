#!/usr/bin/env python
"""tools/test_score_calls.py - deterministic fixtures for tools/score_calls.py.

  py tools/test_score_calls.py

Standalone (no pytest): prints one PASS/FAIL line per check and exits non-zero on any
failure. Covers the style-aware fill rules added to score_calls.py (master §5.4 Review
line, master §4.2 entry styles E1/E2/E3): fill / no-fill / gap-through / stop-same-day
per style, style_outcomes() aggregation, load_cum_filled() history read, and
review_line() formatting.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from score_calls import (  # noqa: E402
    STYLES, load_cum_filled, review_line, style_fill, style_outcomes,
)

FAILS = []


def check(name, cond):
    ok = bool(cond)
    print(("PASS" if ok else "FAIL") + " " + name)
    if not ok:
        FAILS.append(name)


# ---------------------------------------------------------------------------
# style_fill(): one bar at a time, per style
# ---------------------------------------------------------------------------

def test_e1_fill_plain():
    # high clears pivot, open below pivot -> fills at pivot (not a gap)
    filled, fill = style_fill("E1", pivot=100.0, adr_pct=3.0, open_=99.0, high=102.0, low=98.0, close=101.0)
    check("E1 fill (high>=pivot) fills True", filled is True)
    check("E1 fill price = max(open, pivot) = pivot when open below pivot", fill == 100.0)


def test_e1_no_fill():
    filled, fill = style_fill("E1", pivot=100.0, adr_pct=3.0, open_=95.0, high=99.5, low=94.0, close=97.0)
    check("E1 no-fill (high<pivot) filled False", filled is False)
    check("E1 no-fill has no fill price", fill is None)


def test_e1_gap_through():
    # open already above pivot -> fills at the open, not the stale trigger
    filled, fill = style_fill("E1", pivot=100.0, adr_pct=3.0, open_=105.0, high=107.0, low=104.0, close=106.0)
    check("E1 gap-through fills True", filled is True)
    check("E1 gap-through fills at the open (worse of open/pivot)", fill == 105.0)


def test_e2_fill_strong_close():
    # close >= pivot, in top 30% of day's range, <= pivot + 0.5 ADR
    # range 100..104 (span 4); top 30% starts at 104 - 0.3*4 = 102.8
    filled, fill = style_fill("E2", pivot=100.0, adr_pct=3.0, open_=100.5, high=104.0, low=100.0, close=103.0)
    # cap = 100 * (1 + 0.5*3/100) = 101.5 -> 103.0 close exceeds cap -> should NOT fill
    check("E2 close above the 0.5 ADR cap does not fill", filled is False)


def test_e2_fill_within_cap():
    # same shape but a smaller ADR cap that the close clears comfortably
    filled, fill = style_fill("E2", pivot=100.0, adr_pct=6.0, open_=100.5, high=101.6, low=100.0, close=101.5)
    # range 100..101.6 (span 1.6); top30 starts at 101.6-0.48=101.12; close 101.5 qualifies
    # cap = 100*(1+0.5*6/100) = 103.0; close 101.5 <= cap and >= pivot
    check("E2 strong close within cap fills True", filled is True)
    check("E2 fills at the close itself", fill == 101.5)


def test_e2_no_fill_low_in_range():
    # close >= pivot and under the cap, but NOT in the top 30% of the day's range
    filled, fill = style_fill("E2", pivot=100.0, adr_pct=6.0, open_=100.0, high=104.0, low=100.0, close=101.0)
    check("E2 close not in top 30% of range does not fill", filled is False)
    check("E2 non-fill has no fill price", fill is None)


def test_e3_fill_retest():
    filled, fill = style_fill("E3", pivot=100.0, adr_pct=3.0, open_=101.0, high=103.0, low=99.5, close=102.0)
    check("E3 retest touched (low<=pivot) fills True", filled is True)
    check("E3 fill price = min(open, pivot) = pivot when open above pivot", fill == 100.0)


def test_e3_no_fill():
    filled, fill = style_fill("E3", pivot=100.0, adr_pct=3.0, open_=103.0, high=105.0, low=101.0, close=104.0)
    check("E3 no retest (low>pivot) filled False", filled is False)


def test_e3_gap_through():
    # open already below pivot -> fills at the (better) open, not the stale limit
    filled, fill = style_fill("E3", pivot=100.0, adr_pct=3.0, open_=97.0, high=99.0, low=96.0, close=98.0)
    check("E3 gap-through fills True", filled is True)
    check("E3 gap-through fills at the open (better of open/pivot)", fill == 97.0)


# ---------------------------------------------------------------------------
# style_outcomes(): aggregation incl. stop-same-day
# ---------------------------------------------------------------------------

def test_style_outcomes_stop_same_day():
    plans = [
        {  # E1 fills, then stops out the same session (low pierces stop after fill)
            "entryStyle": "E1", "pivot": 100.0, "stop": 96.0, "adr": 3.0,
            "open": 99.0, "high": 102.0, "low": 95.0, "close": 97.0,
        },
        {  # E1 fills clean, no stop touch, closes up
            "entryStyle": "E1", "pivot": 100.0, "stop": 96.0, "adr": 3.0,
            "open": 100.5, "high": 105.0, "low": 100.0, "close": 104.0,
        },
        {  # E1 never triggers
            "entryStyle": "E1", "pivot": 100.0, "stop": 96.0, "adr": 3.0,
            "open": 95.0, "high": 98.0, "low": 94.0, "close": 96.5,
        },
    ]
    out = style_outcomes(plans)
    e1 = out["E1"]
    check("style_outcomes E1 n=3", e1["n"] == 3)
    check("style_outcomes E1 filled=2", e1["filled"] == 2)
    check("style_outcomes E1 notFilled=1", e1["notFilled"] == 1)
    check("style_outcomes E1 stopped=1 (same-day stop-through counted)", e1["stopped"] == 1)
    # R for trade 1: fill=max(99,100)=100, risk=100-96=4, outcome=(97-100)/4=-0.75
    # R for trade 2: fill=max(100.5,100)=100.5, risk=100.5-96=4.5, outcome=(104-100.5)/4.5=+0.7778
    # median of [-0.75, 0.7778] = 0.0139
    med = e1["medianR"]
    check("style_outcomes E1 medianR is the median of the two filled R's", med is not None and abs(med - 0.013888888) < 1e-6)
    for style in ("E2", "E3"):
        check(f"style_outcomes {style} empty n=0", out[style]["n"] == 0)
        check(f"style_outcomes {style} medianR is None when nothing filled", out[style]["medianR"] is None)


def test_style_outcomes_unknown_style_ignored():
    plans = [{"entryStyle": None, "pivot": 100.0, "stop": 96.0, "adr": 3.0,
              "open": 100.0, "high": 101.0, "low": 99.0, "close": 100.5}]
    out = style_outcomes(plans)
    for style in STYLES:
        check(f"style_outcomes ignores rows with no entryStyle ({style} n=0)", out[style]["n"] == 0)


# ---------------------------------------------------------------------------
# review_line() + load_cum_filled()
# ---------------------------------------------------------------------------

def test_review_line_matches_spec_shape():
    so = {
        "E1": {"n": 0, "filled": 0, "notFilled": 0, "stopped": 0, "medianR": None},
        "E2": {"n": 3, "filled": 1, "notFilled": 2, "stopped": 0, "medianR": -0.4},
        "E3": {"n": 0, "filled": 0, "notFilled": 0, "stopped": 0, "medianR": None},
    }
    line = review_line(so, cum_filled={"E1": 500, "E2": 500, "E3": 500})
    check("review_line reports total plans", "3 plans" in line)
    check("review_line reports filled count and style tag", "1 filled (E2)" in line)
    check("review_line reports median R", "median -0.4R" in line)
    check("review_line reports not-triggered count", "2 not triggered" in line)
    check("review_line omits too-early tag once every style clears 200", "too early" not in line)


def test_review_line_too_early_gate():
    so = {s: {"n": 0, "filled": 0, "notFilled": 0, "stopped": 0, "medianR": None} for s in STYLES}
    line = review_line(so, cum_filled={"E1": 5, "E2": 500, "E3": 0})
    check("review_line flags too-early styles under n<200", "too early (n<200): E1, E3" in line)
    check("review_line does not flag a style that cleared 200", "E2" not in line.split("too early")[-1] if "too early" in line else True)


def test_load_cum_filled(tmp_path=None):
    import tempfile
    with tempfile.TemporaryDirectory() as d:
        log = Path(d) / "call_scores.jsonl"
        recs = [
            {"styleOutcomes": {"E1": {"filled": 10}, "E2": {"filled": 3}}},
            {"styleOutcomes": {"E1": {"filled": 7}, "E3": {"filled": 1}}},
            {},  # old record with no styleOutcomes at all
        ]
        log.write_text("\n".join(json.dumps(r) for r in recs) + "\n", encoding="utf-8")
        cum = load_cum_filled(log)
        check("load_cum_filled sums E1 across records", cum["E1"] == 17)
        check("load_cum_filled sums E2", cum["E2"] == 3)
        check("load_cum_filled sums E3", cum["E3"] == 1)


def test_load_cum_filled_missing_log():
    cum = load_cum_filled(Path("does_not_exist_score_calls_test.jsonl"))
    check("load_cum_filled on a missing log returns all zeros", cum == {s: 0 for s in STYLES})


def main() -> int:
    test_e1_fill_plain()
    test_e1_no_fill()
    test_e1_gap_through()
    test_e2_fill_strong_close()
    test_e2_fill_within_cap()
    test_e2_no_fill_low_in_range()
    test_e3_fill_retest()
    test_e3_no_fill()
    test_e3_gap_through()
    test_style_outcomes_stop_same_day()
    test_style_outcomes_unknown_style_ignored()
    test_review_line_matches_spec_shape()
    test_review_line_too_early_gate()
    test_load_cum_filled()
    test_load_cum_filled_missing_log()
    print(f"\n{len(FAILS)} failing" if FAILS else "\nall passing")
    return 1 if FAILS else 0


if __name__ == "__main__":
    raise SystemExit(main())
