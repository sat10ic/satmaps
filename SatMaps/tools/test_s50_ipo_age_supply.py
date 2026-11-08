"""S-50 age/type/supply evidence fixtures for the IPO cohort rows.

Checks the per-name ageSupply block (listing age from the admitted calendar,
base depth, contraction / tight-run duration, supply-absorption rung and its
own-history span) that the age/supply evidence panel reads, plus conservation of
every pre-existing cohort field. Independent recomputation: depth, inside-bar
count, contraction run and the turnover medians are re-derived here with plain
loops from the same admitted bars. Stdlib only; imports the builder.

Attribution-ID: attr-satmaps-s50-ipo-age-supply-20261004-hermes04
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
            "candidateAgeBucket", "lifecycleDisposition", "plan", "context"}
AG_KEYS = {"classifier", "age", "depth", "duration", "supply"}
SUB_KEYS = {
    "classifier": {"formation", "supply", "descriptiveDefinition", "episodeDefinition", "settings"},
    "age": {"sessionsTonight", "listed", "firstSession", "lastSession", "reason"},
    "depth": {"depthPct", "high", "highDate", "low", "lowDate", "reason"},
    "duration": {"contractingRunBars", "tightRunBars", "tightRunStart", "tightRunEnd",
                 "episodeAgeSessions", "reason"},
    "supply": {"pass", "clause", "insideCount", "higherLow", "pullbackPct", "rangeSeq",
               "turnoverRatio", "pauseBars", "earlierBars", "recentRanges", "reason"},
}
CONTEXT_KEYS = {"issuePrice", "listingDayClose", "listingResponsePct",
                "priceHistoryBars", "priceHistoryFirst", "priceHistoryLast",
                "priceHistoryFirstClose", "priceHistoryLastClose"}

DAYS = []
_day = dt.date(2026, 9, 1)
while len(DAYS) < 30:
    if _day.weekday() < 5:
        DAYS.append(_day)
    _day += dt.timedelta(days=1)
SESSION = DAYS[-1]

# The crafted series: 21 advance bars with slightly expanding ranges (never
# quiet), then four bars whose ranges shrink each step -> exactly one tight run
# [21..24] and a 4-step contraction chain ending tonight. Turnover: 100 in the
# advance, 50 in the tail -> the own-history ratio is 0.50 by construction.
FULL_SEQ = []
for i in range(21):
    _o = 100.0 + i
    _half = (2.0 + 0.05 * i) / 2.0
    FULL_SEQ.append((_o, _o + _half, _o - _half, _o + 0.4))
FULL_SEQ += [(121.2, 122.9, 119.9, 121.5), (121.5, 122.6, 120.4, 121.7),
             (121.7, 122.35, 120.9, 121.9), (121.9, 122.25, 121.25, 122.0)]
FULL_TURNS = [100.0] * 21 + [50.0] * 4


def series_for(sequence, dates, turnovers=None):
    opens, highs, lows, closes = zip(*sequence)
    out = {"dates": list(dates), "opens": list(opens), "highs": list(highs),
           "lows": list(lows), "closes": list(closes), "prevs": [100.0, *closes[:-1]]}
    if turnovers is not None:
        out["turnovers"] = list(turnovers)
    return out


def identity_fixture():
    return {
        "order": ["AAA", "BBB", "CCC", "DDD", "EEE", "FFF"],
        "sessionCalendarVerified": True,
        "seriesContinuityVerified": True,
        "rows": {
            # full history, listed on the first calendar day
            "AAA": {"symbol": "AAA", "companyName": "A", "listingDay": DAYS[0],
                    "identityState": "verified", "stateReasons": [],
                    "issuePrice": 100.0, "listingDayClose": 112.5},
            # listed on day 9 -> age 15 (the fresh/later boundary value itself)
            "BBB": {"symbol": "BBB", "companyName": "B", "listingDay": DAYS[9],
                    "identityState": "verified", "stateReasons": [],
                    "issuePrice": 40.0, "listingDayClose": 44.0},
            # listed on day 8 -> age 16 (just past the boundary)
            "CCC": {"symbol": "CCC", "companyName": "C", "listingDay": DAYS[8],
                    "identityState": "provisional", "stateReasons": ["source is stale"],
                    "issuePrice": 10.0, "listingDayClose": 10.5},
            # short history: two priced sessions only
            "DDD": {"symbol": "DDD", "companyName": "D", "listingDay": DAYS[0],
                    "identityState": "provisional", "stateReasons": ["source is stale"],
                    "issuePrice": 20.0, "listingDayClose": 21.0},
            # no listing date in the admitted record
            "EEE": {"symbol": "EEE", "companyName": "E", "listingDay": None,
                    "identityState": "provisional", "stateReasons": ["listing date unparsed"],
                    "issuePrice": 30.0, "listingDayClose": 30.5},
            # calendar continuity NOT certified: age must refuse with the reason
            "FFF": {"symbol": "FFF", "companyName": "F", "listingDay": DAYS[0],
                    "identityState": "verified", "stateReasons": [],
                    "issuePrice": 50.0, "listingDayClose": 55.0},
        },
    }


def recompute_inside(bars):
    return sum(1 for i in range(1, len(bars))
               if bars[i]["h"] <= bars[i - 1]["h"] and bars[i]["l"] >= bars[i - 1]["l"])


def recompute_contraction(bars):
    if len(bars) < 3:            # mirrors the helper's warm-up guard (contractBars = 3)
        return None
    k, i = 0, len(bars) - 1
    while i >= 1 and bars[i]["rngPct"] is not None and bars[i - 1]["rngPct"] is not None \
            and bars[i]["rngPct"] < bars[i - 1]["rngPct"]:
        k += 1
        i -= 1
    return k


def recompute_median(values):
    vals = sorted(v for v in values if v is not None)
    mid = len(vals) // 2
    return vals[mid] if len(vals) % 2 else (vals[mid - 1] + vals[mid]) / 2.0


def test_age_supply_fields_are_independently_recomputed():
    full = series_for(FULL_SEQ, DAYS[:25], FULL_TURNS)
    short = series_for([(200.0, 205.0, 195.0, 204.0), (204.0, 206.0, 198.0, 199.0)], DAYS[:2])
    identity = identity_fixture()
    series = {"AAA": full, "BBB": full, "CCC": full, "DDD": short, "EEE": {}, "FFF": full}
    cohort = B.build_ipo_lifecycle_cohort(identity, series, DAYS, SESSION, market_rows=[])
    rows = {row["symbol"]: row for row in cohort}
    assert [row["symbol"] for row in cohort] == ["AAA", "BBB", "CCC", "DDD", "EEE", "FFF"], "order and set preserved"

    rules = B.IPO_RADAR_RULES

    # --- AAA: full history, everything measured
    aaa = rows["AAA"]["ageSupply"]
    aaa_bars = B.ipo_radar_bars(full, DAYS[0], SESSION)
    assert aaa["age"]["sessionsTonight"] == 24, "age = index(last session) - index(listed day)"
    assert aaa["age"]["listed"] == DAYS[0].isoformat() and aaa["age"]["lastSession"] == DAYS[24].isoformat()
    assert aaa["age"]["reason"] is None
    highs = [b["h"] for b in aaa_bars]
    lows = [b["l"] for b in aaa_bars]
    hi, lo = max(highs), min(lows)
    assert aaa["depth"]["high"] == round(hi, 2) and aaa["depth"]["low"] == round(lo, 2)
    assert aaa["depth"]["highDate"] == DAYS[21].isoformat(), "hi lands on the first tail bar"
    assert aaa["depth"]["lowDate"] == DAYS[0].isoformat()
    assert aaa["depth"]["depthPct"] == round((hi - lo) / hi * 100.0, 2) == 19.45
    assert aaa["duration"]["contractingRunBars"] == recompute_contraction(aaa_bars) == 4
    assert aaa["duration"]["tightRunBars"] == 4
    assert aaa["duration"]["tightRunStart"] == DAYS[21].isoformat()
    assert aaa["duration"]["tightRunEnd"] == DAYS[24].isoformat()
    assert aaa["supply"]["insideCount"] == recompute_inside(aaa_bars)
    assert aaa["supply"]["rangeSeq"] == "shrinking"
    assert aaa["supply"]["turnoverRatio"] == 0.5, "50/100 by construction"
    assert aaa["supply"]["pauseBars"] == 4 and aaa["supply"]["earlierBars"] == 21
    # the ratio must equal the medians of its own declared spans (independent re-derivation)
    pause = aaa_bars[-aaa["supply"]["pauseBars"]:]
    earlier = aaa_bars[:-aaa["supply"]["pauseBars"]]
    assert aaa["supply"]["turnoverRatio"] == round(
        recompute_median([b["t"] for b in pause]) / recompute_median([b["t"] for b in earlier]), 2)
    # recent ranges bind to the real dated candles
    assert aaa["supply"]["recentRanges"] == [
        {"date": b["date"].isoformat(), "rangePct": round(b["rngPct"], 2)} for b in aaa_bars[-3:]]

    # --- BBB: same series, age at the fresh/later boundary (15)
    bbb = rows["BBB"]["ageSupply"]
    assert bbb["age"]["sessionsTonight"] == 15, "DAYS[9] -> DAYS[24] is exactly 15 sessions"
    assert bbb["age"]["reason"] is None
    bbb_bars = B.ipo_radar_bars(full, DAYS[9], SESSION)
    hi_b, lo_b = max(b["h"] for b in bbb_bars), min(b["l"] for b in bbb_bars)
    assert bbb["depth"]["depthPct"] == round((hi_b - lo_b) / hi_b * 100.0, 2)
    assert bbb["duration"]["contractingRunBars"] == recompute_contraction(bbb_bars) == 4
    assert bbb["supply"]["pauseBars"] == 4 and bbb["supply"]["earlierBars"] == 12

    # --- CCC: age 16 (boundary + 1), provisional identity still measured
    ccc = rows["CCC"]["ageSupply"]
    assert ccc["age"]["sessionsTonight"] == 16
    ccc_bars = B.ipo_radar_bars(full, DAYS[8], SESSION)
    hi_c, lo_c = max(b["h"] for b in ccc_bars), min(b["l"] for b in ccc_bars)
    assert ccc["depth"]["depthPct"] == round((hi_c - lo_c) / hi_c * 100.0, 2)

    # --- DDD: two priced sessions -> measured depth, refused duration/supply reads
    ddd = rows["DDD"]["ageSupply"]
    assert ddd["age"]["sessionsTonight"] == 1
    short_bars = B.ipo_radar_bars(short, DAYS[0], SESSION)
    hi_d, lo_d = max(b["h"] for b in short_bars), min(b["l"] for b in short_bars)
    assert ddd["depth"]["depthPct"] == round((hi_d - lo_d) / hi_d * 100.0, 2)
    assert ddd["depth"]["reason"] is None
    assert ddd["duration"]["contractingRunBars"] is None and ddd["duration"]["tightRunBars"] is None
    assert ddd["duration"]["reason"] == "fewer than 3 dated sessions — no contraction or tight-run read yet"
    assert ddd["supply"]["rangeSeq"] is None and ddd["supply"]["turnoverRatio"] is None
    assert ddd["supply"]["clause"] == "range sequence unavailable (2 bar(s))"
    assert ddd["supply"]["pauseBars"] is None and ddd["supply"]["earlierBars"] is None

    # --- EEE: no priced session at all -> every section refuses with a reason
    eee = rows["EEE"]["ageSupply"]
    reason = "no priced session for this name yet in the loaded window"
    for section in ("age", "depth", "duration", "supply"):
        assert eee[section]["reason"] == reason, section
    assert eee["age"]["sessionsTonight"] is None and eee["depth"]["depthPct"] is None
    assert eee["supply"]["pass"] is None

    # --- calendar gate: same series, calendar NOT certified -> age refuses, price reads stay
    gate_identity = {"order": ["GGG"], "sessionCalendarVerified": False,
                     "seriesContinuityVerified": True,
                     "rows": {"GGG": {"symbol": "GGG", "companyName": "G", "listingDay": DAYS[0],
                                      "identityState": "verified", "stateReasons": [],
                                      "issuePrice": 50.0, "listingDayClose": 55.0}}}
    gate_cohort = B.build_ipo_lifecycle_cohort(gate_identity, {"GGG": full}, DAYS, SESSION)
    ggg = gate_cohort[0]["ageSupply"]
    assert ggg["age"]["sessionsTonight"] is None
    assert ggg["age"]["reason"] == "exchange-session calendar continuity is not certified by the admitted source"
    assert ggg["depth"]["depthPct"] is not None, "price measurements do not need the calendar gate"

    # --- classifier identity: settings snapshot equals the live rules (no copy drift)
    expected_settings = {key: rules.get(key) for key in (
        "windowSessions", "jCurveMinBars", "jCurveMaxBars", "contractBars",
        "flagMinBars", "flagMaxBars", "baseMinBars", "baseMaxDepthPct", "tightRunBars")}
    for symbol in ("AAA", "DDD"):
        assert rows[symbol]["ageSupply"]["classifier"]["settings"] == expected_settings

    # --- conservation: every pre-existing field survives; exactly one new key
    for row in cohort:
        assert set(row.keys()) == OLD_KEYS | {"ageSupply"}, sorted(set(row.keys()) ^ (OLD_KEYS | {"ageSupply"}))
        assert set(row["context"].keys()) == CONTEXT_KEYS
        assert set(row["ageSupply"].keys()) == AG_KEYS
        for section, keys in SUB_KEYS.items():
            assert set(row["ageSupply"][section].keys()) == keys, (row["symbol"], section)
        assert row["plan"]["status"] == "unavailable"
        assert row["plan"]["reason"] == "No admissible IPO engine plan is present in this source."

    # --- observed vs discretionary: the block carries measurements only, never a type label
    blob = str(aaa).lower()
    for banned in ("bottom carving", "shallow", "deep base", "type name"):
        assert banned not in blob, f"ageSupply must not emit a type label: {banned}"


def test_counting_never_substitutes_zero():
    # a name with one priced session: depth refuses (needs two) — and the refusal is
    # a reason, never a zero-depth measurement
    single = series_for([(100.0, 101.0, 99.0, 100.5)], DAYS[:1])
    identity = {"order": ["ZZZ"], "sessionCalendarVerified": True,
                "seriesContinuityVerified": True,
                "rows": {"ZZZ": {"symbol": "ZZZ", "companyName": "Z", "listingDay": DAYS[0],
                                 "identityState": "verified", "stateReasons": [],
                                 "issuePrice": 10.0, "listingDayClose": 10.0}}}
    cohort = B.build_ipo_lifecycle_cohort(identity, {"ZZZ": single}, DAYS, SESSION)
    ag = cohort[0]["ageSupply"]
    assert ag["depth"]["depthPct"] is None
    assert ag["depth"]["reason"] == "fewer than two dated sessions — no base range to measure yet"
    assert ag["age"]["sessionsTonight"] == 0
    assert ag["supply"]["clause"] is None or "unavailable" in ag["supply"]["clause"]


if __name__ == "__main__":
    test_age_supply_fields_are_independently_recomputed()
    test_counting_never_substitutes_zero()
    print("S-50 IPO age/supply: independent age/depth/volume/short-history fixtures PASS")
