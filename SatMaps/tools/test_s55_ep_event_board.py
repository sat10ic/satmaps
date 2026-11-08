"""S-55 EP event board fixtures: builder register + source gate + real-feed census.

Checks payload.epBoard (built by build_ep_board) against crafted inputs: distinct
event IDs, shared stock identity, catalyst/reaction timestamps, the candidate vs
price-confirmed split, the filter partitions (earnings / non-earnings / reverse /
delayed / IPO+EP), exclusions with reasons, flagged duplicates kept separate, and
the explicit source_unavailable empty state (raw reference / feed / extraction).
Also reconciles the REAL feed census (counts/dates) with an independent walk and
verifies the frozen raw-reference hashes the board gates on.

Stdlib only; imports the builder (full Python 3.14). PASS/FAIL prints + exit code.

Run: C:/Users/satta/AppData/Local/Programs/Python/Python314/python.exe tools/test_s55_ep_event_board.py
Attribution-ID: attr-satmaps-s55-ep-event-board-20261004-sub01
"""
import datetime as dt
import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import build_theme_matrix as B

FAILURES = []


def check(condition, label):
    if condition:
        print(f"PASS  {label}")
    else:
        print(f"FAIL  {label}")
        FAILURES.append(label)


# ---------------------------------------------------------------------------
# Fixture inputs
# ---------------------------------------------------------------------------
DAYS = []
_day = dt.date(2026, 9, 1)
while len(DAYS) < 12:
    if _day.weekday() < 5:
        DAYS.append(_day)
    _day += dt.timedelta(days=1)
SESSION = DAYS[-1]
CURR_IDX = len(DAYS) - 1


def feed_row(sym, day, ts, **kw):
    row = {
        "symbol": sym,
        "company_name": kw.get("company_name", f"{sym} Ltd"),
        "filing_day": day.isoformat(),
        "event_ts": ts,
        "timing": kw.get("timing", "After"),
        "quarter_label": kw.get("quarter_label", "Q12027"),
        "gap_status_label": kw.get("gap_status_label"),
        "ed_low_broken": kw.get("ed_low_broken"),
        "ed_low_broken_date": kw.get("ed_low_broken_date"),
        "d1_candle_label": kw.get("d1_candle_label", "strong"),
        "quality": kw.get("quality", "Good"),
        "verdict": kw.get("verdict"),
        "eps_yoy": kw.get("eps_yoy", 30),
        "revenue_yoy": kw.get("revenue_yoy", 20),
        "post_earnings_gap_pct": kw.get("post_earnings_gap_pct", 4.0),
        "post_earnings_first_day_pct": kw.get("post_earnings_first_day_pct", 6.0),
        "cap_type": "Small",
        "exchange": "NSE/BSE",
        "isUpcoming": kw.get("isUpcoming", False),
    }
    row["_filing_day"] = day
    return row


def series(days, base=100.0, vols=None, closes=None):
    if closes is None:
        closes = [base + i for i in range(len(days))]
    return {
        "dates": list(days),
        "opens": list(closes),
        "highs": [c + 1 for c in closes],
        "lows": [c - 1 for c in closes],
        "closes": list(closes),
        "volumes": list(vols) if vols is not None else [1000.0] * len(days),
    }


def fixture_inputs():
    feed = {
        "AAA": [
            feed_row("AAA", DAYS[3], 1000000000001, gap_status_label="reversed",
                     ed_low_broken=True, ed_low_broken_date="2026-09-08"),
            feed_row("AAA", DAYS[3], 1000000000002, gap_status_label="reversed",
                     quarter_label="Q1 FY27"),
            feed_row("AAA", DAYS[8], 1000000000003, gap_status_label="continued"),
        ],
        "BBB": [feed_row("BBB", DAYS[6], 1000000000010, gap_status_label=None)],
        "CCC": [feed_row("CCC", DAYS[4], 1000000000020, gap_status_label="faded")],
        "DDD": [feed_row("DDD", DAYS[8], 1000000000030, gap_status_label="continued")],
        "EEE": [feed_row("EEE", DAYS[10], 1000000000040, gap_status_label="faded")],
        "CLEAN": [feed_row("CLEAN", dt.date(2026, 8, 1), 1000000000050,
                           quarter_label="Q22027", gap_status_label="continued")],
        "FFF": [feed_row("FFF", DAYS[0], 1000000000060, gap_status_label="continued")],
        "GGG": [feed_row("GGG", DAYS[5], 1000000000070, quarter_label=None,
                         gap_status_label="recovered")],
        "UPX": [feed_row("UPX", DAYS[7], 0, quarter_label=None, isUpcoming=True)],
    }
    aaa_vols = [1000.0] * len(DAYS)
    aaa_vols[3] = 3000.0
    data = {
        "AAA": series(DAYS, vols=aaa_vols),
        "BBB": series(DAYS),
        "DDD": series(DAYS[:6]),
        "EEE": series(DAYS),
        "CLEAN": series(DAYS),
        "FFF": series(DAYS, closes=[100, 101, 102, 90, 88, 91, 92, 93, 94, 95, 96, 97]),
        "GGG": series(DAYS),
    }
    ipo_radar = {"cohort": [
        {"symbol": "AAA", "companyName": "Alpha Ltd", "listed": "2026-08-01",
         "origin": "mainboard", "identityState": "provisional", "stage": "Observed"},
        {"symbol": "EEE", "companyName": "Echo Ltd", "listed": "2026-09-09",
         "origin": "sme", "identityState": "provisional", "stage": "Unsafe"},
    ]}
    delayed_obs = [
        {"symbol": "AJMERA", "filedSession": DAYS[9].isoformat(), "ageSessions": 2,
         "period": "Q1FY27", "sourceUrl": "https://example.test/a.pdf",
         "subject": "Outcome of Board Meeting", "qualityNote": "results quality unknown",
         "feedMatched": False, "close": 100.0, "holdLevel": 99.0, "sma20": 98.0,
         "consolDriftPct": 4.0, "edHigh": 101.0, "edLow": 96.0},
        {"symbol": "CCHHL", "filedSession": DAYS[9].isoformat(), "ageSessions": 2,
         "period": "Q1FY27", "sourceUrl": "https://example.test/c.pdf",
         "subject": "Integrated Filing- Financial", "qualityNote": "results quality unknown",
         "feedMatched": False, "close": 50.0, "holdLevel": 49.0, "sma20": 48.0,
         "consolDriftPct": 6.0, "edHigh": 51.0, "edLow": 47.0},
        {"symbol": "EEE", "filedSession": DAYS[10].isoformat(), "ageSessions": 1,
         "period": "Q1FY27", "sourceUrl": "https://example.test/e.pdf",
         "subject": "Outcome of Board Meeting", "qualityNote": None,
         "feedMatched": True, "close": 110.0, "holdLevel": 108.0, "sma20": 105.0,
         "consolDriftPct": 3.0, "edHigh": 111.0, "edLow": 107.0},
    ]
    nonearnings_obs = [
        {"symbol": "HHH", "session": SESSION.isoformat(), "close": 77.0,
         "sessionChangePct": 9.5, "rvol20": 3.1, "adtvCr": 12.0, "adr20": 3.0},
        {"symbol": "III", "session": SESSION.isoformat(), "close": 42.0,
         "sessionChangePct": 7.2, "rvol20": 2.4, "adtvCr": 8.0, "adr20": 2.6},
    ]
    return feed, data, ipo_radar, delayed_obs, nonearnings_obs


def build_fixture_board():
    feed, data, ipo_radar, delayed_obs, nonearnings_obs = fixture_inputs()
    return B.build_ep_board(
        ep_feed_by_sym=feed, data_by_sym=data, dates=DAYS, curr_idx=CURR_IDX,
        rows=[], ipo_radar=ipo_radar, delayed_obs=delayed_obs,
        nonearnings_obs=nonearnings_obs, estimated_ahead_count=1, session_day=SESSION,
    )


def test_fixture_register():
    board = build_fixture_board()
    check(board["status"] == "ok", "fixture board status ok")
    events = {e["eventId"]: e for e in board["events"]}
    counts = board["counts"]
    check(counts["events"] == 13, f"fixture event count 13 (got {counts['events']})")
    check(counts["earnings"] == 11 and counts["nonEarnings"] == 2,
          "cause partition: 11 earnings (9 feed + 2 delayed joins) + 2 non-earnings")
    check(counts["candidates"] == 1 and counts["priceConfirmed"] == 12,
          "state partition: 1 candidate + 12 price-confirmed (DDD has no session after filing)")
    check(counts["reverse"] == 2, "reverse filter count 2 (both AAA same-day rows)")
    check(counts["delayed"] == 3, "delayed filter count 3 (2 delayed joins + 1 feed-matched EEE)")
    check(counts["ipoLinked"] == 4, "IPO+EP count 4 (AAA x3 + EEE)")
    check(counts["upcomingExcluded"] == 1, "upcoming record excluded (1)")
    check(counts["excluded"] == 2, "excluded total 2 (CCC no series + UPX upcoming)")
    check(counts["flagged"] == 4, "flagged records 4 (AAA pair x2 + CLEAN + GGG)")
    check(counts["distinctEventIds"] == counts["events"], "event IDs distinct")
    check(counts["stocks"] == 11, f"distinct stocks 11 (got {counts['stocks']})")

    # distinct event identity + timestamps preserved verbatim
    check("EP:AAA:2026-09-04:1000000000001" in events, "AAA event ID carries symbol/day/ts")
    aaa = events["EP:AAA:2026-09-04:1000000000001"]
    check(aaa["catalyst"]["sourceEventTsMs"] == 1000000000001, "catalyst epoch ms verbatim")
    check(aaa["catalyst"]["sourceEventUtc"] == "2001-09-09T01:46:40.001Z",
          "catalyst UTC derived from the source epoch only")
    check(aaa["reaction"]["session"] == "2026-09-04" and aaa["reaction"]["sessionsSince"] == 8,
          "AAA reaction session = first own session on/after the filing day")
    check(aaa["reaction"]["reactionRvol"] == 3.0, "AAA reaction rvol 3.0 (3000 / 1000 mean)")
    check(aaa["reaction"]["edLow"] == 102.0 and aaa["reaction"]["edLowHeld"] is True,
          "AAA earnings-day low 102.00 held (measured from own candles)")
    check(aaa["reaction"]["postBaseHigh"] == 112.0, "AAA post-base high 112.00")
    check(aaa["flags"]["reverse"] is True and aaa["flags"]["ipo"] is True,
          "AAA row flags: reversed gap + IPO link")
    check(aaa["ipo"] and aaa["ipo"]["listed"] == "2026-08-01", "AAA IPO cross-link rides the cohort row")

    bbb = events["EP:BBB:2026-09-09:1000000000010"]
    check(bbb["reaction"]["sessionsSince"] == 5, "BBB sessionsSince 5")
    check(bbb["sourceStatus"]["gapStatus"] is None, "BBB null source gap status stays null (unavailable)")

    ddd = events["EP:DDD:2026-09-11:1000000000030"]
    check(ddd["state"] == "candidate", "DDD is a news candidate")
    check("no admitted session on or after the filing day" in ddd["reaction"]["reason"],
          "DDD candidate carries the exact reason")

    fff = events["EP:FFF:2026-09-01:1000000000060"]
    check(fff["reaction"]["edLowHeld"] is False, "FFF earnings-day low measured as broken")
    check(fff["reaction"]["edLow"] == 99.0, "FFF earnings-day low 99.00")

    # non-earnings + delayed records
    hhh = events[f"EPX:HHH:{SESSION.isoformat()}"]
    check(hhh["cause"] == "non-earnings" and hhh["state"] == "price_confirmed",
          "non-earnings surge record: cause + measured state")
    check(hhh["catalyst"]["sourceEventTsMs"] is None,
          "non-earnings record carries no invented event time")
    epd = [e for e in board["events"] if e["eventId"].startswith("EPD:")]
    check(len(epd) == 2 and all(e["flags"]["delayed"] for e in epd),
          "two delayed-EP join records carry the delayed flag")
    check(any(e["eventId"] == "EPD:EEE:2026-09-15" for e in epd) is False,
          "the feed-matched delayed link does not duplicate the EEE feed event")
    check(events["EP:EEE:2026-09-15:1000000000040"]["flags"]["delayed"] is True,
          "EEE feed event links to tonight's delayed join (exact session match)")
    check(events["EP:EEE:2026-09-15:1000000000040"]["delayed"]["ageSessions"] == 1,
          "linked feed event carries the delayed join's measured block")

    # flags: duplicates kept separate, never merged
    aaa_pair = [e for e in board["events"] if e["symbol"] == "AAA" and e["catalyst"]["filingDay"] == "2026-09-04"]
    check(len(aaa_pair) == 2, "same-symbol same-day pair kept as two records")
    check(all(any("same symbol and filing day" in f for f in e["flagged"]) for e in aaa_pair),
          "both duplicate records carry the kept-separate flag")
    clean = events["EP:CLEAN:2026-08-01:1000000000050"]
    check(any("quarter label and the period end disagree" in f for f in clean["flagged"]),
          "CLEAN carries the S-54 quarter-mismatch flag verbatim")
    ggg = events["EP:GGG:2026-09-08:1000000000070"]
    check(any("no quarter label" in f for f in ggg["flagged"]),
          "GGG carries the no-quarter-label flag")

    # exclusions with reasons
    reasons = {x["reason"]: x for x in board["excluded"]}
    check(any("no admitted price series" in r for r in reasons), "CCC exclusion reason present")
    check(any("upcoming" in r for r in reasons), "upcoming exclusion reason present")
    check(sum(x["count"] for x in board["excluded"]) == counts["excluded"],
          "exclusion groups sum to the excluded count")

    # no fabricated current/live timestamps: every ISO datetime string in the
    # register equals a source-event derivation; no wall-clock field exists
    iso = re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}")
    allowed_utc = {e["catalyst"]["sourceEventUtc"] for e in board["events"] if e["catalyst"]["sourceEventUtc"]}
    for e in board["events"]:
        for value in json.dumps(e).split('"'):
            if iso.search(value):
                check(value in allowed_utc, f"no non-source datetime in {e['eventId']}: {value}")
    check(not any(k in json.dumps(board) for k in ("generatedAt", "currentTime", "\"now\"")),
          "register carries no wall-clock field")
    return board


def test_source_unavailable_state():
    feed, data, ipo_radar, delayed_obs, nonearnings_obs = fixture_inputs()
    original = (B.EP_RAW_REF_REL, B.EP_FEED_REL, B.EP_EXTRACT_SHA256)
    try:
        B.EP_RAW_REF_REL = "views/audit/s55/does_not_exist_ep.json"
        board = B.build_ep_board(
            ep_feed_by_sym=feed, data_by_sym=data, dates=DAYS, curr_idx=CURR_IDX,
            rows=[], ipo_radar=ipo_radar, delayed_obs=delayed_obs,
            nonearnings_obs=nonearnings_obs, estimated_ahead_count=0, session_day=SESSION)
        check(board["status"] == "source_unavailable" and board["events"] == [],
              "missing raw reference -> source_unavailable with zero events")
        check("raw reference" in board["reason"], "missing raw reference reason names the file")

        B.EP_RAW_REF_REL = original[0]
        B.EP_FEED_REL = "design/data/does_not_exist_feed.jsonl"
        board = B.build_ep_board(
            ep_feed_by_sym=feed, data_by_sym=data, dates=DAYS, curr_idx=CURR_IDX,
            rows=[], ipo_radar=ipo_radar, delayed_obs=delayed_obs,
            nonearnings_obs=nonearnings_obs, estimated_ahead_count=0, session_day=SESSION)
        check(board["status"] == "source_unavailable" and "earnings feed" in board["reason"],
              "missing feed -> source_unavailable naming the feed")

        B.EP_FEED_REL = original[1]
        B.EP_EXTRACT_SHA256 = "0" * 64
        board = B.build_ep_board(
            ep_feed_by_sym=feed, data_by_sym=data, dates=DAYS, curr_idx=CURR_IDX,
            rows=[], ipo_radar=ipo_radar, delayed_obs=delayed_obs,
            nonearnings_obs=nonearnings_obs, estimated_ahead_count=0, session_day=SESSION)
        check(board["status"] == "source_unavailable" and "extraction" in board["reason"],
              "changed extraction hash -> source_unavailable naming the extraction")
    finally:
        B.EP_RAW_REF_REL, B.EP_FEED_REL, B.EP_EXTRACT_SHA256 = original


def test_real_feed_census_and_hashes():
    feed_path = ROOT / B.EP_FEED_REL
    census = B.ep_feed_census(feed_path)
    check(census["lines"] == 1985 and census["parsed"] == 1985 and census["skippedTotal"] == 0,
          "real feed census: 1985 lines, 1985 parsed, 0 skipped")

    rows = []
    with feed_path.open("r", encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    check(len(rows) == census["parsed"], "independent recount equals the census")
    check(len({r.get("symbol") for r in rows}) == 1969, "1969 distinct symbols")
    check(sum(1 for r in rows if r.get("isUpcoming") is True) == 9, "9 upcoming records")
    check(sum(1 for r in rows if r.get("gap_status_label") == "reversed") == 232,
          "232 reversed-gap records (the reverse filter's source)")
    groups = {}
    for r in rows:
        key = (r.get("symbol"), str(r.get("filing_day"))[:10])
        groups[key] = groups.get(key, 0) + 1
    check(sum(1 for v in groups.values() if v > 1) == 9, "9 same-symbol same-day groups")
    per_symbol = {}
    for r in rows:
        per_symbol[r.get("symbol")] = per_symbol.get(r.get("symbol"), 0) + 1
    check(sum(1 for v in per_symbol.values() if v > 1) == 15, "15 multi-filing symbols")
    check(sum(1 for r in rows if not r.get("quarter_label")) == 9, "9 records without a quarter label")
    days = sorted({str(r.get("filing_day"))[:10] for r in rows})
    span = (dt.date.fromisoformat(days[-1]) - dt.date.fromisoformat(days[0])).days + 1
    check(len(days) == 55 and span == 83 and span - len(days) == 28,
          "55 filing days in an 83-day span -> 28 zero-record calendar days")

    raw = ROOT / B.EP_RAW_REF_REL
    digest = hashlib.sha256(raw.read_bytes()).hexdigest()
    check(digest == B.EP_RAW_REF_SHA256, "raw reference EP.json matches its frozen hash")
    extract = ROOT / B.EP_EXTRACT_REL
    edigest = hashlib.sha256(extract.read_bytes()).hexdigest()
    check(edigest == B.EP_EXTRACT_SHA256, "S-54 extraction matches its frozen hash")


def test_real_feed_board_scale():
    """The real feed + a two-symbol price universe: events = those rows; every other
    row is excluded WITH a reason, and the groups sum to the excluded count."""
    feed = B.load_ep_feed(ROOT / B.EP_FEED_REL)
    data = {
        "20MICRONS": series([d for d in DAYS], base=200.0),
        "AJMERA": series([d for d in DAYS], base=120.0),
    }
    board = B.build_ep_board(
        ep_feed_by_sym=feed, data_by_sym=data, dates=DAYS, curr_idx=CURR_IDX,
        rows=[], ipo_radar=None, delayed_obs=[], nonearnings_obs=[],
        estimated_ahead_count=0, session_day=SESSION)
    counts = board["counts"]
    check(board["status"] == "ok", "real-feed board builds ok")
    check(counts["events"] == 2, f"real feed: exactly the 2 covered symbols are events (got {counts['events']})")
    check(counts["excluded"] == 1983, f"real feed: 1983 rows excluded (got {counts['excluded']})")
    check(counts["upcomingExcluded"] == 9, "real feed: 9 upcoming rows excluded first")
    check(sum(x["count"] for x in board["excluded"]) == counts["excluded"],
          "real feed: exclusion groups sum to the excluded count")
    check(all("reason" in x and x["reason"] for x in board["excluded"]),
          "real feed: every exclusion group carries a reason")
    symbols = {e["symbol"] for e in board["events"]}
    check(symbols == {"20MICRONS", "AJMERA"}, "real feed: event symbols are the covered pair")
    check(counts["distinctEventIds"] == counts["events"], "real feed: event IDs distinct")
    check(counts["earnings"] + counts["nonEarnings"] == counts["events"],
          "real feed: cause partition reconciles")
    check(counts["candidates"] + counts["priceConfirmed"] == counts["events"],
          "real feed: state partition reconciles")


def test_accepted_baseline_present():
    """The rank/plan conservation baseline (accepted S-51 payload) must exist and be
    the same session the S-55 build will use; the full diff runs after the build."""
    baseline = ROOT / "views" / "audit" / "s51" / "candidate_payload.json"
    check(baseline.is_file(), "accepted S-51 candidate payload present for the conservation diff")
    if baseline.is_file():
        doc = json.loads(baseline.read_text(encoding="utf-8"))
        check(doc.get("session") == "2026-10-01", "baseline session is 2026-10-01")
        check(len(doc["rows"]["data"]) == 2586, "baseline carries 2586 rows")
        check(len(doc["ipoRadar"]["cohort"]) == 199, "baseline carries the 199-name IPO cohort")


def main():
    print("== S-55 EP event board fixtures ==")
    test_fixture_register()
    test_source_unavailable_state()
    test_real_feed_census_and_hashes()
    test_real_feed_board_scale()
    test_accepted_baseline_present()
    if FAILURES:
        print(f"RESULT: FAIL ({len(FAILURES)} failing check(s))")
        for label in FAILURES:
            print(f"  - {label}")
        return 1
    print("RESULT: ALL PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
