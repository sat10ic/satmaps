# -*- coding: utf-8 -*-
"""Synthetic fixtures only. 2026-10-20 is an NSE holiday in web/tools/nse_holidays.json."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import event_guard as eg


def books(tmp, snipes, arch, meetings=None, filings=None, skip=()):
    root = Path(tmp)
    root.mkdir(parents=True, exist_ok=True)
    paths = {
        "setups": root / "setups.json",
        "archetypes": root / "archetypes.json",
        "in_play": root / "in_play.json",
        "earnings": root / "ep_earnings_merged.jsonl",
    }
    paths["setups"].write_text(json.dumps({
        "session": "2026-10-26",
        "snipes": {"session": "2026-10-26", "candidates": [{"s": s} for s in snipes]},
    }), encoding="utf-8")
    paths["archetypes"].write_text(json.dumps({
        "session": "2026-10-26",
        "candidates": [{"s": s, "state": "STALKING"} for s in arch],
    }), encoding="utf-8")
    if "in_play" not in skip:
        paths["in_play"].write_text(json.dumps({
            "meta": {"session": "2026-10-26"},
            "eventsAhead": meetings or [],
        }), encoding="utf-8")
    if "earnings" not in skip:
        lines = [json.dumps(r) for r in (filings or [])]
        paths["earnings"].write_text(("\n".join(lines) + "\n") if lines else "", encoding="utf-8")
    return paths


def one(doc, sym):
    rows = [r for r in doc["candidates"] if r["s"] == sym]
    assert len(rows) == 1, (sym, rows)
    return rows[0]


def test_session_count_edges_across_the_october_holiday(tmp_path):
    # Tuesday 2026-10-20 is an NSE holiday. From Monday the 19th the next
    # session is Wednesday the 21st (1 away). Friday the 23rd is 3 away.
    # Counting the holiday as a session would push the 23rd to 4 and CLEAR it.
    paths = books(
        tmp_path,
        ["NEAR", "EDGE", "OUT", "HFILE"],
        [],
        meetings=[
            {"s": "NEAR", "meetingDate": "2026-10-21", "intimated": "2026-10-01"},
            {"s": "EDGE", "meetingDate": "2026-10-23", "intimated": "2026-10-01"},
            {"s": "OUT", "meetingDate": "2026-10-26", "intimated": "2026-10-01"},
        ],
        filings=[{"symbol": "HFILE", "filing_day": "2026-10-20", "timing": "Holiday", "isUpcoming": False}],
    )
    assert eg.sessions_away("2026-10-19", "2026-10-21") == 1
    assert eg.sessions_away("2026-10-16", "2026-10-21") == 2
    assert eg.sessions_away("2026-10-19", "2026-10-23") == 3
    assert eg.sessions_away("2026-10-19", "2026-10-26") == 4

    doc = eg.build("2026-10-19", paths)
    near = one(doc, "NEAR")
    assert near["eventStatus"] == "RESULTS_AHEAD"
    assert near["sessionsAway"] == 1 and near["severity"] == "HIGH"
    assert near["chip"] == "Results 21-Oct, 1 session away: don't enter before; EP watch after"
    edge = one(doc, "EDGE")
    assert edge["eventStatus"] == "RESULTS_AHEAD" and edge["sessionsAway"] == 3 and edge["severity"] == "MEDIUM"
    assert one(doc, "OUT")["eventStatus"] == "CLEAR"
    # The holiday filing is dated after the 19th, so this session must not see it.
    assert one(doc, "HFILE")["eventStatus"] == "CLEAR"

    on_holiday_reaction = eg.build("2026-10-21", paths)
    reacted = one(on_holiday_reaction, "HFILE")
    assert reacted["eventStatus"] == "JUST_REPORTED" and reacted["severity"] == "HIGH"
    assert reacted["sessionsAway"] == 0
    assert "reaction day 1" in reacted["chip"] and "non-trading day" in reacted["chip"]
    same_day = one(on_holiday_reaction, "NEAR")
    assert same_day["sessionsAway"] == 0 and same_day["severity"] == "HIGH"
    assert "0 sessions away" in same_day["chip"]


def test_after_during_pre_and_unknown_timing(tmp_path):
    paths = books(
        tmp_path,
        ["AFT", "DUR", "PRE", "UNK", "NIL", "UP"],
        [],
        meetings=[],
        filings=[
            {"symbol": "AFT", "filing_day": "2026-10-21", "timing": "After", "isUpcoming": False},
            {"symbol": "DUR", "filing_day": "2026-10-21", "timing": "During", "isUpcoming": False},
            {"symbol": "PRE", "filing_day": "2026-10-22", "timing": "Pre", "isUpcoming": False},
            {"symbol": "UNK", "filing_day": "2026-10-22", "timing": "Unknown", "isUpcoming": False},
            {"symbol": "NIL", "filing_day": "2026-10-23", "timing": None, "isUpcoming": False},
            {"symbol": "UP", "filing_day": "2026-10-22", "timing": None, "isUpcoming": True},
        ],
    )
    filing_day = eg.build("2026-10-21", paths)
    # After reacts the next session, so the filing session itself is not reaction day 1.
    assert one(filing_day, "AFT")["eventStatus"] == "CLEAR"
    dur = one(filing_day, "DUR")
    assert dur["eventStatus"] == "JUST_REPORTED" and dur["severity"] == "HIGH" and dur["sessionsAway"] == 0
    assert "during the session" in dur["chip"] and "reaction day 1" in dur["chip"]

    next_day = eg.build("2026-10-22", paths)
    aft = one(next_day, "AFT")
    assert aft["eventStatus"] == "JUST_REPORTED" and aft["severity"] == "HIGH" and aft["sessionsAway"] == 0
    assert "after the close" in aft["chip"] and "reaction day 1" in aft["chip"]
    assert one(next_day, "DUR")["severity"] == "MEDIUM"
    assert "reaction day 2" in one(next_day, "DUR")["chip"] and one(next_day, "DUR")["sessionsAway"] == -1
    pre = one(next_day, "PRE")
    assert pre["eventStatus"] == "JUST_REPORTED" and pre["severity"] == "HIGH"
    assert "before the open" in pre["chip"] and "same session" in pre["chip"]

    friday = eg.build("2026-10-23", paths)
    assert one(friday, "AFT")["severity"] == "MEDIUM" and "reaction day 2" in one(friday, "AFT")["chip"]
    assert one(friday, "DUR")["eventStatus"] == "CLEAR"
    unk = one(friday, "UNK")
    assert unk["eventStatus"] == "JUST_REPORTED" and unk["sessionsAway"] is None and unk["severity"] == "UNKNOWN"
    assert "timing unknown" in unk["chip"] and "no reaction-day anchor" in unk["chip"]
    assert one(friday, "NIL")["severity"] == "UNKNOWN" and "timing unknown" in one(friday, "NIL")["chip"]
    # A projection is not a filing, even when its date sits inside the window.
    assert one(friday, "UP")["eventStatus"] == "CLEAR"


def test_candidate_present_in_both_sources(tmp_path):
    paths = books(
        tmp_path,
        ["BOTH", "SNIPE"],
        ["BOTH", "ARCH", "ARCH"],
        meetings=[{"s": "BOTH", "meetingDate": "2026-10-27", "intimated": "2026-10-21"}],
        filings=[{"symbol": "BOTH", "filing_day": "2026-08-07", "timing": "After", "isUpcoming": False}],
    )
    doc = eg.build("2026-10-23", paths)
    assert doc["status"] == "OK"
    both = one(doc, "BOTH")
    assert both["source"] == "both"
    assert both["eventStatus"] == "RESULTS_AHEAD" and both["eventDate"] == "2026-10-27"
    assert both["sessionsAway"] == 2 and both["severity"] == "MEDIUM"
    assert both["chip"] == "Results 27-Oct, 2 sessions away: don't enter before; EP watch after"
    assert both["evidenceSource"] == "in_play.eventsAhead"
    assert one(doc, "SNIPE")["source"] == "snipes" and one(doc, "SNIPE")["eventStatus"] == "CLEAR"
    # A repeated archetype row is still one archetype candidate, not "both".
    assert one(doc, "ARCH")["source"] == "archetypes" and one(doc, "ARCH")["eventStatus"] == "CLEAR"
    assert sum(1 for r in doc["candidates"] if r["s"] == "ARCH") == 1
    counts = doc["counts"]
    assert counts["bySource"] == {"snipes": 1, "archetypes": 1, "both": 1}
    assert counts["candidates"] == counts["RESULTS_AHEAD"] + counts["JUST_REPORTED"] + counts["CLEAR"] + counts["UNAVAILABLE"]

    later = one(eg.build("2026-10-26", paths), "BOTH")
    assert later["sessionsAway"] == 1 and later["severity"] == "HIGH"
    assert later["chip"] == "Results 27-Oct, 1 session away: don't enter before; EP watch after"


def test_missing_input_degrades_and_does_not_crash(tmp_path):
    paths = books(tmp_path / "no-meetings", ["AAA"], ["BBB"], meetings=[], filings=[], skip=("in_play",))
    doc = eg.build("2026-10-23", paths)
    assert doc["status"].startswith("DEGRADED")
    assert any("in_play.json" in item for item in doc["unavailable"])
    assert one(doc, "AAA")["eventStatus"] == "UNAVAILABLE"
    assert "not marked clear" in one(doc, "AAA")["chip"]
    assert one(doc, "BBB")["eventStatus"] == "UNAVAILABLE"

    # A filing still in its reaction window is reported; the missing meeting list does not hide it.
    filed = books(
        tmp_path / "filing-only",
        ["AAA"],
        [],
        filings=[{"symbol": "AAA", "filing_day": "2026-10-22", "timing": "During", "isUpcoming": False}],
        skip=("in_play",),
    )
    kept = one(eg.build("2026-10-23", filed), "AAA")
    assert kept["eventStatus"] == "JUST_REPORTED" and kept["severity"] == "MEDIUM"

    # A meeting still inside the ahead window is kept when the earnings file is absent.
    meet = books(
        tmp_path / "meeting-only",
        ["AAA"],
        [],
        meetings=[{"s": "AAA", "meetingDate": "2026-10-27", "intimated": "2026-10-01"}],
        skip=("earnings",),
    )
    assert one(eg.build("2026-10-26", meet), "AAA")["eventStatus"] == "RESULTS_AHEAD"
    bare = books(tmp_path / "no-earnings", ["ZZZ"], [], meetings=[], skip=("earnings",))
    assert one(eg.build("2026-10-26", bare), "ZZZ")["eventStatus"] == "UNAVAILABLE"

    broken = books(tmp_path / "broken", ["AAA"], ["BBB"])
    broken["setups"].write_text("{", encoding="utf-8")
    degraded = eg.build("2026-10-26", broken)
    assert degraded["status"].startswith("DEGRADED")
    assert one(degraded, "BBB")["source"] == "archetypes"
    assert "AAA" not in {r["s"] for r in degraded["candidates"]}

    gone = {
        "setups": tmp_path / "absent" / "setups.json",
        "archetypes": tmp_path / "absent" / "archetypes.json",
        "in_play": tmp_path / "absent" / "in_play.json",
        "earnings": tmp_path / "absent" / "ep_earnings_merged.jsonl",
    }
    empty = eg.build("2026-10-26", gone)
    assert empty["candidates"] == []
    assert empty["status"].startswith("DEGRADED")
    assert empty["counts"]["candidates"] == 0


def test_no_lookahead_future_filing_is_not_just_reported(tmp_path):
    paths = books(
        tmp_path,
        ["FUT", "TODAY", "MEET"],
        [],
        meetings=[{"s": "MEET", "meetingDate": "2026-10-27", "intimated": "2026-10-24"}],
        filings=[
            {"symbol": "FUT", "filing_day": "2026-10-27", "timing": "After", "isUpcoming": False},
            {"symbol": "TODAY", "filing_day": "2026-10-23", "timing": "After", "isUpcoming": False},
            {"symbol": "MEET", "filing_day": "2026-10-26", "timing": "After", "isUpcoming": False},
        ],
    )
    doc = eg.build("2026-10-23", paths)
    assert one(doc, "FUT")["eventStatus"] == "CLEAR"
    # Filed on the session, after the close: reaction day is the next session, not today.
    assert one(doc, "TODAY")["eventStatus"] == "CLEAR"
    # The meeting was intimated on the 24th, after this session, and the filing is later too.
    assert one(doc, "MEET")["eventStatus"] == "CLEAR"

    monday = eg.build("2026-10-26", paths)
    assert one(monday, "FUT")["eventStatus"] == "CLEAR"
    assert one(monday, "TODAY")["eventStatus"] == "JUST_REPORTED"
    assert one(monday, "TODAY")["severity"] == "HIGH"
    # Reaction of the 26 Oct after-close filing is the 27th, which is the meeting day,
    # and that reaction has not started. The ahead warning stays.
    meet = one(monday, "MEET")
    assert meet["eventStatus"] == "RESULTS_AHEAD" and meet["sessionsAway"] == 1 and meet["severity"] == "HIGH"

    tuesday = eg.build("2026-10-27", paths)
    assert one(tuesday, "MEET")["eventStatus"] == "JUST_REPORTED"
    assert "reaction day 1" in one(tuesday, "MEET")["chip"]
    assert one(tuesday, "FUT")["eventStatus"] == "CLEAR"
