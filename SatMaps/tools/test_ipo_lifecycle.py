"""Deterministic ipo-descriptive-v1.0 event fixtures; no outcome or edge testing.

Attribution-ID: attr-satmaps-luna-s36-lifecycle-tests-20261003-001
"""
import datetime as dt
import runpy
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import build_theme_matrix as B


# Canonical ordinary-base tuples from tools/test_ipo_radar.py, reused unchanged.
BASE = [(100, 103, 99, 102), (102, 107, 101, 106), (106, 112, 105, 110),
        (110, 113.3, 106.7, 110.1), (110.1, 113.6, 106.6, 110.2),
        (110.2, 114.6, 105.8, 110.3), (110.3, 114.2, 106.4, 110.4),
        (110.4, 113.7, 107.1, 110.5), (110.5, 112.8, 108.2, 110.6)]


def series_for(sequence, dates):
    opens, highs, lows, closes = zip(*sequence)
    return {"dates": list(dates), "opens": list(opens), "highs": list(highs),
            "lows": list(lows), "closes": list(closes), "prevs": [100.0, *closes[:-1]]}


def bar(day, low, close):
    return {"date": day, "l": low, "c": close}


def test_events_are_strict_and_ordered():
    day = dt.date(2026, 1, 1)
    result = B.ipo_lifecycle_events([
        bar(day, 100, 100),                         # equality is not break
        bar(day + dt.timedelta(days=1), 100, 101), # break
        bar(day + dt.timedelta(days=2), 99, 100),  # retest
        bar(day + dt.timedelta(days=3), 99, 99),   # failure
        bar(day + dt.timedelta(days=4), 99, 100),  # equality is not reclaim
        bar(day + dt.timedelta(days=5), 99, 101),  # reclaim
        bar(day + dt.timedelta(days=6), 99, 99),   # later failure
    ], 100)
    assert result["state"] == "failed_break"
    assert [event["type"] for event in result["events"]] == ["break", "retest", "failed", "reclaim", "failed"]
    assert [event["date"] for event in result["events"]] == [
        "2026-01-02", "2026-01-03", "2026-01-04", "2026-01-06", "2026-01-07"]


def test_invalid_history_refuses_to_bridge():
    day = dt.date(2026, 1, 1)
    try:
        B.ipo_lifecycle_events([bar(day, 99, 101), bar(day, 99, 99)], 100)
    except ValueError as error:
        assert "duplicate or out-of-order" in str(error)
    else:
        raise AssertionError("duplicate sessions must not produce a lifecycle state")
    try:
        B.ipo_lifecycle_events([bar(day, 99, 101)], 0)
    except ValueError as error:
        assert "finite and positive" in str(error)
    else:
        raise AssertionError("invalid pivot must be refused")


def test_cohort_keeps_unknown_identity_and_names_reason():
    session = dt.date(2026, 10, 1)
    identity = {"order": ["AAA", "BBB"], "rows": {
        "AAA": {"symbol": "AAA", "companyName": "A", "listingDay": dt.date(2026, 9, 20),
                "identityState": "provisional", "stateReasons": ["source is stale"]},
        "BBB": {"symbol": "BBB", "companyName": "B", "listingDay": dt.date(2026, 9, 20),
                "identityState": "verified", "stateReasons": []},
    }}
    cohort = B.build_ipo_lifecycle_cohort(identity, {}, [session], session,
                                          market_rows=[{"s": "AAA", "ipoOrigin": "mainboard"}])
    assert [row["symbol"] for row in cohort] == ["AAA", "BBB"]
    assert cohort[0]["lifecycleState"] == "unavailable"
    assert "source is stale" in cohort[0]["lifecycleReason"]
    assert cohort[0]["origin"] == "mainboard"
    assert cohort[1]["lifecycleState"] == "unavailable"
    assert "insufficient or invalid dated price history" in cohort[1]["lifecycleReason"]
    assert cohort[1]["plan"]["status"] == "unavailable"


def test_real_canonical_cohort_forms_fresh_and_later_episodes():
    sequence = BASE + [(110.6, 114.8, 110.2, 110.7)] + [
        (115, 120, 114, 118), (118, 130, 113, 129), (129, 135, 110, 114),
        (114, 121, 113, 116), (116, 135, 115, 126), (126, 131, 124, 130),
        (130, 132, 126, 128), (128, 130, 127, 128), (128, 129, 127.2, 128.1),
        (128.1, 129.5, 127.1, 128.2), (128.2, 130, 127.0, 128.3),
        (128.3, 129.8, 127.5, 128.4), (128.4, 129.4, 127.8, 128.5),
    ]
    dates = []
    day = dt.date(2026, 1, 5)
    while len(dates) < len(sequence):
        if day.weekday() < 5:
            dates.append(day)
        day += dt.timedelta(days=1)
    series = series_for(sequence, dates)
    run = runpy.run_path(str(ROOT / "tools" / "test_ipo_radar.py"))["RUN"]
    no_base = run + [(172, 190, 171, 188), (188, 209, 187, 205)]
    short_dates = dates[:len(no_base)]
    identity = {"order": ["AAA", "BBB", "CCC"], "sessionCalendarVerified": True,
                "seriesContinuityVerified": True,
                "rows": {"AAA": {"symbol": "AAA", "companyName": "A",
                                  "listingDay": dates[0], "identityState": "verified",
                                  "stateReasons": []},
                          "BBB": {"symbol": "BBB", "companyName": "B",
                                  "listingDay": dates[0], "identityState": "verified",
                                  "stateReasons": []},
                          "CCC": {"symbol": "CCC", "companyName": "C",
                                  "listingDay": None, "identityState": "provisional",
                                  "stateReasons": ["listing date unparsed"]}}}
    cohort = B.build_ipo_lifecycle_cohort(identity, {"AAA": series, "BBB": series_for(no_base, short_dates)}, dates, dates[-1],
                                          market_rows=[{"s": "AAA", "ipoOrigin": "mainboard"}, {"s": "BBB", "ipoOrigin": "sme"}])
    row = cohort[0]
    assert len(row["episodes"]) == 2
    first, latest = row["episodes"]
    assert (first["formedOn"], first["pivot"], first["stop"]) == (dates[8].isoformat(), 114.2, 106.4)
    assert first["ageBucket"] == "fresh_base" and first["listingAgeSessionsAtFormation"] == 8
    assert [event["type"] for event in first["events"][:4]] == ["break", "retest", "failed", "reclaim"]
    assert first["latestState"] == "reclaim_observed"
    assert latest["formedOn"] == dates[17].isoformat() and latest["ageBucket"] == "later_base"
    assert latest["listingAgeSessionsAtFormation"] == 17
    assert row["latestEpisode"]["id"] == latest["id"]
    assert row["lifecycleDisposition"] == "episode_evaluated"
    assert cohort[1]["lifecycleDisposition"] == "no_base_observed"
    assert "has not observed a Base watch" in cohort[1]["lifecycleReason"]
    assert cohort[2]["lifecycleDisposition"] == "unavailable"
    assert "listing date unparsed" in cohort[2]["lifecycleReason"]

    # As-of capture before the later run has the same first episode and frozen values.
    partial = B.build_ipo_lifecycle_cohort(identity, {"AAA": series_for(sequence[:10], dates[:10])},
                                          dates[:10], dates[9])[0]["episodes"][0]
    assert (partial["formedOn"], partial["pivot"], partial["stop"], partial["id"]) == (
        first["formedOn"], first["pivot"], first["stop"], first["id"])

    # Removing declared session lineage refuses lifecycle classification; observed rows alone do not certify it.
    identity["seriesContinuityVerified"] = False
    sparse_dates = dates[:5] + dates[6:]
    sparse = series_for(sequence[:5] + sequence[6:], sparse_dates)
    refused = B.build_ipo_lifecycle_cohort(identity, {"AAA": sparse}, dates, dates[-1])[0]
    assert refused["lifecycleDisposition"] == "unavailable"
    assert "continuity is not certified" in refused["lifecycleReason"]


if __name__ == "__main__":
    test_events_are_strict_and_ordered()
    test_invalid_history_refuses_to_bridge()
    test_cohort_keeps_unknown_identity_and_names_reason()
    test_real_canonical_cohort_forms_fresh_and_later_episodes()
    print("IPO lifecycle: 4 identity/canonical-event fixtures PASS")
