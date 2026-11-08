"""build_ep news attachment: a results filing with Unknown timing is reported but never anchored.

Regression for the line that used to attach ANY previous-day filing whose timing sorted above "15:30" — "Unknown" sorts
above it, so an unknown-timing result became Day-1 news for the next session.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import build_ep as E  # noqa: E402


def days(**by_day):
    return {d: (g, q, t) for d, (g, q, t) in by_day.items()}


EV = "2026-10-23"
PREV = "2026-10-22"


# ------------------------------------------------------------------ prev_day_news
def test_prev_day_news_accepts_only_unreacted_timings():
    assert E.prev_day_news(None) is True              # legacy feed row with no timing = after hours
    assert E.prev_day_news("") is True
    assert E.prev_day_news("After") is True
    assert E.prev_day_news("Holiday") is True
    assert E.prev_day_news("15:30") is True and E.prev_day_news("17:05") is True
    assert E.prev_day_news("15:29") is False
    assert E.prev_day_news("09:15") is False
    assert E.prev_day_news("During") is False
    assert E.prev_day_news("Pre") is False
    assert E.prev_day_news("Unknown") is False


# ------------------------------------------------------------------ attach_news
def test_unknown_timing_is_reported_without_an_anchor():
    news = E.attach_news(days(**{PREV: ("Results", None, "Unknown")}), EV, PREV)
    assert news == dict(group=E.UNKNOWN_TIMING_NOTE, quality=None, timing="Unknown", unknown=True)
    assert "timing unknown" in news["group"].lower()
    # no filing day / Day-1 date is handed back, so nothing can be anchored to the previous session
    assert news["timing"] == "Unknown"


def test_unknown_timing_quality_is_kept_for_the_chip():
    news = E.attach_news(days(**{PREV: ("Results (strong)", "Excellent", "Unknown")}), EV, PREV)
    assert news["unknown"] is True and news["quality"] == "Excellent"


def test_previous_day_after_hours_and_holiday_still_attach():
    for timing in ("After", "Holiday", None, "16:05"):
        news = E.attach_news(days(**{PREV: ("Results", None, timing)}), EV, PREV)
        assert news == dict(group="Results", quality=None, timing=timing, unknown=False), timing


def test_previous_day_intraday_filing_is_not_next_day_news():
    for timing in ("During", "Pre", "10:00"):
        news = E.attach_news(days(**{PREV: ("Results", None, timing)}), EV, PREV)
        assert news == dict(group=None, quality=None, timing=None, unknown=False), timing


def test_same_day_filing_attaches_whatever_its_timing():
    for timing in ("During", "Pre", "After", "Unknown"):
        news = E.attach_news(days(**{EV: ("Results", None, timing)}), EV, PREV)
        assert news["group"] == "Results" and news["timing"] == timing and news["unknown"] is False, timing


def test_no_news_and_missing_previous_day():
    assert E.attach_news({}, EV, PREV) == dict(group=None, quality=None, timing=None, unknown=False)
    assert E.attach_news(days(**{EV: ("News", None, "After")}), EV, None)["group"] == "News"


# ------------------------------------------------------------------ main wiring
def test_build_ep_uses_attach_news_and_emits_the_timing():
    src = open(os.path.join(HERE, "build_ep.py"), encoding="utf-8").read()
    body = src[src.index("def main("):]
    assert 'news = attach_news(N.get(sym, {}), ev_d, prev_d)' in body
    assert 'type=typ, shape=' in body and 'tag=news["group"]' in body
    assert 'q=news["quality"]' in body and 'timing=news["timing"]' in body
    # the old lexicographic gate that let "Unknown" through is gone
    assert 'str(nd[prev_d][2] or "") >= "15:30"' not in src
