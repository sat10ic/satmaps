"""S-49 context/data-sufficiency fixtures for the IPO cohort rows.

Checks the per-name context block (issue price, listing response, dated history
span) that the data-sufficiency checklist reads, plus conservation of every
pre-existing cohort field. Stdlib only; imports the builder.

Attribution-ID: attr-satmaps-s49-ipo-context-20261004-hermes02
"""
import datetime as dt
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import build_theme_matrix as B

OLD_KEYS = {"symbol", "companyName", "origin", "listed", "identityState",
            "identityReasons", "mapped", "stage", "pattern", "positionMap",
            "episodes", "latestEpisode", "lifecycleState", "lifecycleReason",
            "candidateAgeBucket", "lifecycleDisposition", "plan"}
CONTEXT_KEYS = {"issuePrice", "listingDayClose", "listingResponsePct",
                "priceHistoryBars", "priceHistoryFirst", "priceHistoryLast",
                "priceHistoryFirstClose", "priceHistoryLastClose"}


def series_for(sequence, dates):
    opens, highs, lows, closes = zip(*sequence)
    return {"dates": list(dates), "opens": list(opens), "highs": list(highs),
            "lows": list(lows), "closes": list(closes), "prevs": [100.0, *closes[:-1]]}


DAYS = []
_day = dt.date(2026, 9, 20)
while len(DAYS) < 25:
    if _day.weekday() < 5:
        DAYS.append(_day)
    _day += dt.timedelta(days=1)
SESSION = DAYS[-1]


def identity_fixture():
    return {
        "order": ["AAA", "BBB", "CCC", "DDD", "EEE"],
        "sessionCalendarVerified": True,
        "seriesContinuityVerified": True,
        "rows": {
            # supplied prices, full history: the ordinary supplied case
            "AAA": {"symbol": "AAA", "companyName": "A", "listingDay": DAYS[0],
                    "identityState": "verified", "stateReasons": [],
                    "issuePrice": 100.0, "listingDayClose": 112.5},
            # missing prices (the snapshot's invalid-price state keeps nulls)
            "BBB": {"symbol": "BBB", "companyName": "B", "listingDay": DAYS[0],
                    "identityState": "provisional",
                    "stateReasons": ["issue price / listing-day close missing or not > 0"],
                    "issuePrice": None, "listingDayClose": None},
            # stale/provisional with valid prices and a DISCOUNT listing
            "CCC": {"symbol": "CCC", "companyName": "C", "listingDay": DAYS[8],
                    "identityState": "provisional",
                    "stateReasons": ["source is stale (fileAgeDays 11, dateAgeDays 10)"],
                    "issuePrice": 40.0, "listingDayClose": 38.0},
            # listing-day-close missing alone: response cannot be computed
            "DDD": {"symbol": "DDD", "companyName": "D", "listingDay": DAYS[0],
                    "identityState": "provisional", "stateReasons": ["source is stale"],
                    "issuePrice": 10.0, "listingDayClose": None},
            # non-positive issue price is refused, never turned into a response
            "EEE": {"symbol": "EEE", "companyName": "E", "listingDay": DAYS[0],
                    "identityState": "provisional", "stateReasons": ["source is stale"],
                    "issuePrice": 0.0, "listingDayClose": 10.0},
        },
    }


def test_context_fields_are_sourced_and_never_defaulted():
    sequence = [(100 + i * 0.5, 101 + i * 0.5, 99 + i * 0.5, 100.4 + i * 0.5) for i in range(len(DAYS))]
    series = series_for(sequence, DAYS)
    cohort = B.build_ipo_lifecycle_cohort(
        identity_fixture(), {sym: series for sym in ("AAA", "BBB", "CCC", "DDD", "EEE")},
        DAYS, SESSION, market_rows=[])
    rows = {row["symbol"]: row for row in cohort}
    assert [row["symbol"] for row in cohort] == ["AAA", "BBB", "CCC", "DDD", "EEE"], "order and set preserved"

    # --- supplied case: premium computed with the strip's own formula
    aaa = rows["AAA"]["context"]
    assert aaa["issuePrice"] == 100.0 and aaa["listingDayClose"] == 112.5
    assert aaa["listingResponsePct"] == round((112.5 / 100.0 - 1.0) * 100.0, 2) == 12.5
    assert aaa["priceHistoryBars"] == len(DAYS)
    assert aaa["priceHistoryFirst"] == DAYS[0].isoformat()
    assert aaa["priceHistoryLast"] == DAYS[-1].isoformat()
    assert aaa["priceHistoryFirstClose"] == round(sequence[0][3], 2)
    assert aaa["priceHistoryLastClose"] == round(sequence[-1][3], 2)

    # --- missing prices stay None (never 0, never a default)
    bbb = rows["BBB"]["context"]
    assert bbb["issuePrice"] is None and bbb["listingDayClose"] is None
    assert bbb["listingResponsePct"] is None

    # --- discount listing keeps its sign (PSP-style exception case)
    ccc = rows["CCC"]["context"]
    assert ccc["listingResponsePct"] == -5.0
    expected_bars = [day for day in DAYS if day >= DAYS[8]]
    assert ccc["priceHistoryBars"] == len(expected_bars)
    assert ccc["priceHistoryFirst"] == expected_bars[0].isoformat()

    # --- partial source: close missing alone leaves the response unmade
    ddd = rows["DDD"]["context"]
    assert ddd["issuePrice"] == 10.0 and ddd["listingDayClose"] is None
    assert ddd["listingResponsePct"] is None

    # --- boundary: non-positive issue price never yields a response
    eee = rows["EEE"]["context"]
    assert eee["issuePrice"] == 0.0
    assert eee["listingResponsePct"] is None

    # --- conservation: every pre-existing field survives; the declared new keys only
    # (S-50 added the ageSupply block; the exact key set is still asserted, not a subset)
    for row in cohort:
        assert set(row.keys()) == OLD_KEYS | {"context", "ageSupply"}, sorted(set(row.keys()) ^ (OLD_KEYS | {"context", "ageSupply"}))
        assert set(row["context"].keys()) == CONTEXT_KEYS
        assert row["plan"]["status"] == "unavailable"
        assert row["plan"]["reason"] == "No admissible IPO engine plan is present in this source."


def test_undated_listing_has_no_history_anchor():
    identity = {"order": ["ZZZ"], "rows": {"ZZZ": {
        "symbol": "ZZZ", "companyName": "Z", "listingDay": None,
        "identityState": "provisional", "stateReasons": ["listing date unparsed"],
        "issuePrice": 10.0, "listingDayClose": 10.0}}}
    cohort = B.build_ipo_lifecycle_cohort(identity, {}, DAYS, SESSION)
    ctx = cohort[0]["context"]
    assert ctx["priceHistoryBars"] == 0
    assert ctx["priceHistoryFirst"] is None and ctx["priceHistoryLast"] is None
    assert ctx["priceHistoryFirstClose"] is None and ctx["priceHistoryLastClose"] is None
    # equality listing keeps an exact 0.0 response (boundary, not None)
    assert ctx["listingResponsePct"] == 0.0


if __name__ == "__main__":
    test_context_fields_are_sourced_and_never_defaulted()
    test_undated_listing_has_no_history_anchor()
    print("S-49 IPO context: supplied / missing / stale / discount / undated fixtures PASS")
