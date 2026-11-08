"""Tests for web/tools/event_guard.py (adopted from the dsclaude bake-off entry).

Fixtures are synthetic JSON/JSONL trees in tmp_path; the trading calendar is
the repo's own (web/tools/stamps.py + nse_holidays.json), because 2026-10-20
being a holiday is exactly the behaviour under test.
"""
import json
import sys
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import event_guard as eg  # noqa: E402

REPO = HERE.parents[1]   # HERE = web/tools -> parents[1] = SatMaps
CANDIDATE_KEYS = {
    "s",
    "source",
    "eventStatus",
    "eventDate",
    "sessionsAway",
    "severity",
    "chip",
    "catalystWindow",   # W3b: true on JUST_REPORTED rows of EP / dEP / EP_SPRING candidates
    "chipDetail",      # W3b: the filing / reaction-day text when the chip is replaced by the catalyst-window chip
    "evidenceSource",
}


def _write(path, payload):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload), encoding="utf-8")


def make_tree(
    tmp_path,
    *,
    session="2026-10-26",
    snipes=(),
    archetypes=(),
    ahead=(),
    filings=(),
    purposes=None,
    intimated=None,
    setups=True,
    arch=True,
    inplay=True,
    feed=True,
):
    """Write a synthetic input set; return the explicit paths."""
    tmp_path.mkdir(parents=True, exist_ok=True)
    setups_path = tmp_path / "setups.json"
    arch_path = tmp_path / "archetypes.json"
    inplay_path = tmp_path / "in_play.json"
    feed_path = tmp_path / "ep_earnings_merged.jsonl"

    if setups:
        _write(
            setups_path,
            {
                "session": session,
                "snipes": {
                    "session": session,
                    "candidates": [{"s": sym} for sym in snipes],
                },
            },
        )
    if arch:
        _write(
            arch_path,
            {"session": session, "candidates": [{"s": sym} for sym in archetypes]},
        )
    if inplay:
        _write(
            inplay_path,
            {
                "meta": {"session": session},
                "eventsAhead": [
                    {
                        "s": sym,
                        "meetingDate": meeting,
                        "purpose": (purposes or {}).get(sym, "Financial Results"),
                        "intimated": (intimated.get(sym, "2026-10-13")
                                      if isinstance(intimated, dict) else intimated or "2026-10-13"),
                    }
                    for sym, meeting in ahead
                ],
            },
        )
    if feed:
        with open(feed_path, "w", encoding="utf-8") as fh:
            for row in filings:
                fh.write(json.dumps(row) + "\n")

    return {
        "setups_path": setups_path,
        "archetypes_path": arch_path,
        "in_play_path": inplay_path,
        "filings_paths": [feed_path],
    }


def build(tmp_path, requested="2026-10-26", session="2026-10-26", **kwargs):
    paths = make_tree(tmp_path, session=session, **kwargs)
    return eg.build_report(
        requested,
        setups_path=paths["setups_path"],
        archetypes_path=paths["archetypes_path"],
        in_play_path=paths["in_play_path"],
        filings_paths=paths["filings_paths"],
        root=REPO,
        calendar=eg.TradingCalendar(REPO),
    )


def by_sym(report):
    return {row["s"]: row for row in report["candidates"]}


def filing(symbol, day, timing):
    return {"symbol": symbol, "filing_day": day, "timing": timing}


# --------------------------------------------------------------------------------------
# 1. calendar edges across the 2026-10-20 holiday
# --------------------------------------------------------------------------------------
def test_session_count_edges_across_holiday(tmp_path):
    cal = eg.TradingCalendar(REPO)
    assert cal.is_trading_day(date(2026, 10, 19))
    assert not cal.is_trading_day(date(2026, 10, 20))
    assert cal.is_trading_day(date(2026, 10, 21))
    assert cal.sessions_between("2026-10-19", "2026-10-21") == 1
    assert cal.sessions_between("2026-10-23", "2026-10-27") == 2
    assert cal.sessions_between("2026-10-19", "2026-10-23") == 3
    assert cal.sessions_between("2026-10-19", "2026-10-26") == 4

    # 2 sessions out (weekend in between) -> MEDIUM
    r = build(
        tmp_path / "a",
        requested="2026-10-23",
        snipes=["RAY"],
        ahead=[("RAY", "2026-10-27")],
    )["candidates"][0]
    assert (r["eventStatus"], r["sessionsAway"], r["severity"]) == (
        "RESULTS_AHEAD",
        2,
        "MEDIUM",
    )

    # 1 session out -> HIGH
    r = build(
        tmp_path / "b",
        requested="2026-10-26",
        snipes=["RAY"],
        ahead=[("RAY", "2026-10-27")],
    )["candidates"][0]
    assert (r["sessionsAway"], r["severity"]) == (1, "HIGH")

    # 3 sessions out is still inside the window (10-19 -> 10-23 counts
    # 21, 22, 23; the 20th holiday is not a session)
    r = build(
        tmp_path / "c",
        requested="2026-10-19",
        snipes=["RAY"],
        ahead=[("RAY", "2026-10-23")],
    )["candidates"][0]
    assert (r["eventStatus"], r["sessionsAway"], r["severity"]) == (
        "RESULTS_AHEAD",
        3,
        "MEDIUM",
    )

    # 4 sessions out -> CLEAR (10-19 -> 10-26 counts 21, 22, 23, 26)
    r = build(
        tmp_path / "d",
        requested="2026-10-19",
        snipes=["RAY"],
        ahead=[("RAY", "2026-10-26")],
    )["candidates"][0]
    assert r["eventStatus"] == "CLEAR"
    assert r["sessionsAway"] is None


# --------------------------------------------------------------------------------------
# 2. After vs During vs Pre vs Holiday vs Unknown timing
# --------------------------------------------------------------------------------------
def test_after_during_pre_holiday_and_unknown_timing(tmp_path):
    path = tmp_path / "timing"

    # After filing Friday 23-Oct reacts Monday 26-Oct (reaction day 1).
    r = build(path / "after_d1", requested="2026-10-26", snipes=["AFT"],
              filings=[filing("AFT", "2026-10-23", "After")])["candidates"][0]
    assert (r["eventStatus"], r["severity"], r["eventDate"]) == (
        "JUST_REPORTED", "HIGH", "2026-10-23")
    assert "reaction day 1" in r["chip"]

    # ... and 27-Oct is reaction day 2.
    r = build(path / "after_d2", requested="2026-10-27", snipes=["AFT"],
              filings=[filing("AFT", "2026-10-23", "After")])["candidates"][0]
    assert (r["eventStatus"], r["severity"]) == ("JUST_REPORTED", "MEDIUM")
    assert "reaction day 2" in r["chip"]

    # 28-Oct is outside the reaction window.
    r = build(path / "after_out", requested="2026-10-28", snipes=["AFT"],
              filings=[filing("AFT", "2026-10-23", "After")])["candidates"][0]
    assert r["eventStatus"] == "CLEAR"

    # During filed on the session date reacts the same session.
    r = build(path / "during", requested="2026-10-26", snipes=["DUR"],
              filings=[filing("DUR", "2026-10-26", "During")])["candidates"][0]
    assert (r["eventStatus"], r["severity"]) == ("JUST_REPORTED", "HIGH")
    assert "during session" in r["chip"]

    # Pre-open behaves like During.
    r = build(path / "pre", requested="2026-10-26", snipes=["PRE"],
              filings=[filing("PRE", "2026-10-26", "Pre")])["candidates"][0]
    assert (r["eventStatus"], r["severity"]) == ("JUST_REPORTED", "HIGH")
    assert "pre-open" in r["chip"]

    # Holiday filing (Sat 24-Oct) reacts the next session, Monday 26-Oct.
    r = build(path / "holiday", requested="2026-10-26", snipes=["HOL"],
              filings=[filing("HOL", "2026-10-24", "Holiday")])["candidates"][0]
    assert (r["eventStatus"], r["severity"]) == ("JUST_REPORTED", "HIGH")
    assert "market holiday" in r["chip"]

    # After filing made on the session date: reaction day 1 is next session.
    r = build(path / "after_same_day", requested="2026-10-26", snipes=["SAME"],
              filings=[filing("SAME", "2026-10-26", "After")])["candidates"][0]
    assert (r["eventStatus"], r["severity"]) == ("JUST_REPORTED", "HIGH")
    assert "reaction day 1 is next session" in r["chip"]

    # Unknown timing has no anchor but still warns for 0-2 sessions, and says so.
    for requested, expected in (("2026-10-26", "HIGH"), ("2026-10-28", "MEDIUM")):
        r = build(path / ("unknown_" + requested), requested=requested, snipes=["UNK"],
                  filings=[filing("UNK", "2026-10-26", "Unknown")])["candidates"][0]
        assert (r["eventStatus"], r["severity"]) == ("JUST_REPORTED", expected)
        assert "timing unknown" in r["chip"]
    r = build(path / "unknown_out", requested="2026-10-29", snipes=["UNK"],
              filings=[filing("UNK", "2026-10-26", "Unknown")])["candidates"][0]
    assert r["eventStatus"] == "CLEAR"


# --------------------------------------------------------------------------------------
# 3. candidate present in both sources
# --------------------------------------------------------------------------------------
def test_candidate_present_in_both_sources(tmp_path):
    report = build(
        tmp_path / "both",
        snipes=["S0", "SHARED", "S1"],
        archetypes=["A0", "SHARED", "A0"],  # duplicate archetype row must collapse
    )
    rows = report["candidates"]
    symbols = [r["s"] for r in rows]
    assert symbols == ["S0", "SHARED", "S1", "A0"]
    assert by_sym(report)["SHARED"]["source"] == "both"
    assert by_sym(report)["S0"]["source"] == "snipes"
    assert by_sym(report)["A0"]["source"] == "archetypes"
    assert report["counts"]["bySource"] == {"snipes": 2, "archetypes": 1, "both": 1}
    assert report["counts"]["candidates"] == 4


# --------------------------------------------------------------------------------------
# 4. missing input files degrade cleanly
# --------------------------------------------------------------------------------------
def test_missing_input_degrades_and_never_crashes(tmp_path):
    missing = tmp_path / "does_not_exist"
    report = eg.build_report(
        "2026-10-26",
        setups_path=missing / "setups.json",
        archetypes_path=missing / "archetypes.json",
        in_play_path=missing / "in_play.json",
        filings_paths=[missing / "feed.jsonl"],
        root=REPO,
        calendar=eg.TradingCalendar(REPO),
    )
    assert report["counts"]["candidates"] == 0
    assert report["candidates"] == []
    joined = " ".join(report["warnings"])
    for needle in ("setups.json missing", "archetypes.json missing",
                   "in_play.json missing", "results feed missing"):
        assert needle in joined

    # Partial loss: only archetypes survive, with no event feeds -> CLEAR + warnings.
    partial = build(tmp_path / "partial", archetypes=["ACME"], setups=False,
                    inplay=False, feed=False)
    row = partial["candidates"][0]
    assert row["eventStatus"] == "CLEAR"
    assert row["severity"] == "NONE"
    assert any("in_play.json missing" in w for w in partial["warnings"])
    assert any("results feed missing" in w for w in partial["warnings"])

    # Corrupt JSON must warn, not raise.
    corrupt_dir = tmp_path / "corrupt"
    paths = make_tree(corrupt_dir, snipes=["OK"])
    (corrupt_dir / "archetypes.json").write_text("{not json", encoding="utf-8")
    report = eg.build_report(
        "2026-10-26",
        setups_path=paths["setups_path"],
        archetypes_path=paths["archetypes_path"],
        in_play_path=paths["in_play_path"],
        filings_paths=paths["filings_paths"],
        root=REPO,
        calendar=eg.TradingCalendar(REPO),
    )
    assert [r["s"] for r in report["candidates"]] == ["OK"]
    assert any("archetypes.json unreadable" in w for w in report["warnings"])


# --------------------------------------------------------------------------------------
# 5. no lookahead
# --------------------------------------------------------------------------------------
def test_no_lookahead_future_filing_is_not_just_reported(tmp_path):
    # Filing dated after the candidate session must be invisible.
    report = build(
        tmp_path / "future",
        requested="2026-10-27",
        snipes=["FUT"],
        filings=[filing("FUT", "2026-10-28", "After")],
    )
    row = report["candidates"][0]
    assert row["eventStatus"] == "CLEAR"

    # A filing on 27-Oct is also after the 26-Oct session.
    report = build(
        tmp_path / "same",
        requested="2026-10-26",
        snipes=["NEXT"],
        filings=[filing("NEXT", "2026-10-27", "During")],
    )
    assert report["candidates"][0]["eventStatus"] == "CLEAR"


# --------------------------------------------------------------------------------------
# 5b. no lookahead on the intimation date of a board meeting
# --------------------------------------------------------------------------------------
def test_meeting_intimated_after_the_session_is_ignored(tmp_path):
    # Intimated on the session itself: the market could have known, so it counts.
    r = build(tmp_path / "known", requested="2026-10-26", snipes=["RAY"],
              ahead=[("RAY", "2026-10-27")], intimated={"RAY": "2026-10-26"})["candidates"][0]
    assert (r["eventStatus"], r["sessionsAway"], r["severity"]) == ("RESULTS_AHEAD", 1, "HIGH")

    # Intimated the next session: on 26-Oct nobody knew about the 27-Oct meeting yet.
    r = build(tmp_path / "future_intimation", requested="2026-10-26", snipes=["RAY"],
              ahead=[("RAY", "2026-10-27")], intimated={"RAY": "2026-10-27"})["candidates"][0]
    assert r["eventStatus"] == "CLEAR" and r["sessionsAway"] is None

    # Missing / unparseable intimation keeps the legacy behaviour (the row cannot be dated).
    for missing in (None, "", "not-a-date"):
        r = build(tmp_path / f"missing_{missing!s}", requested="2026-10-26", snipes=["RAY"],
                  ahead=[("RAY", "2026-10-27")], intimated={"RAY": missing} if missing else None)["candidates"][0]
        assert r["eventStatus"] == "RESULTS_AHEAD", missing

    # The per-symbol intimation does not leak onto another symbol's meeting.
    r = build(tmp_path / "mixed", requested="2026-10-26", snipes=["AAA", "BBB"],
              ahead=[("AAA", "2026-10-27"), ("BBB", "2026-10-27")],
              intimated={"AAA": "2026-10-27", "BBB": "2026-10-20"})
    assert by_sym(r)["AAA"]["eventStatus"] == "CLEAR"
    assert by_sym(r)["BBB"]["eventStatus"] == "RESULTS_AHEAD"


# --------------------------------------------------------------------------------------
# 6. RESULTS_AHEAD takes precedence over a just-reported filing
# --------------------------------------------------------------------------------------
def test_results_ahead_wins_over_just_reported(tmp_path):
    report = build(
        tmp_path / "precedence",
        requested="2026-10-26",
        snipes=["BOTH"],
        ahead=[("BOTH", "2026-10-27")],
        filings=[filing("BOTH", "2026-10-23", "After")],
    )
    row = report["candidates"][0]
    assert row["eventStatus"] == "RESULTS_AHEAD"
    assert row["severity"] == "HIGH"
    assert "Results 27-Oct" in row["chip"]


# --------------------------------------------------------------------------------------
# 7. only financial-results meetings count
# --------------------------------------------------------------------------------------
def test_non_results_meeting_is_ignored(tmp_path):
    report = build(
        tmp_path / "purpose",
        requested="2026-10-26",
        snipes=["DIV"],
        ahead=[("DIV", "2026-10-27")],
        purposes={"DIV": "Dividend"},
    )
    row = report["candidates"][0]
    assert row["eventStatus"] == "CLEAR"


# --------------------------------------------------------------------------------------
# 8. output schema + CLI
# --------------------------------------------------------------------------------------
def test_cli_writes_schema_and_exact_counts(tmp_path):
    paths = make_tree(
        tmp_path / "cli",
        session="2026-10-26",
        snipes=["A1", "A2"],
        archetypes=["A2", "A3"],
        ahead=[("A1", "2026-10-27")],
        filings=[filing("A2", "2026-10-23", "After"), filing("A3", "2026-10-26", "During")],
    )
    out = tmp_path / "out" / "dsclaude_event_guard.json"
    rc = eg.main(
        [
            "--session", "2026-10-26",
            "--setups", str(paths["setups_path"]),
            "--archetypes", str(paths["archetypes_path"]),
            "--in-play", str(paths["in_play_path"]),
            "--filings", str(paths["filings_paths"][0]),
            "--out", str(out),
            "--quiet",
        ]
    )
    assert rc == 0
    report = json.loads(out.read_text(encoding="utf-8"))
    assert set(report) == {"schema", "session", "generated", "counts", "candidates", "warnings"}
    assert report["schema"] == 1
    assert report["session"] == "2026-10-26"
    assert report["counts"] == {
        "candidates": 3,
        "RESULTS_AHEAD": 1,
        "JUST_REPORTED": 2,
        "CLEAR": 0,
        "HIGH": 3,
        "MEDIUM": 0,
        "bySource": {"snipes": 1, "archetypes": 1, "both": 1},
    }
    for row in report["candidates"]:
        assert set(row) == CANDIDATE_KEYS
    assert by_sym(report)["A2"]["source"] == "both"


# --------------------------------------------------------------------------------------
# 9. default session
# --------------------------------------------------------------------------------------
def test_default_session_comes_from_setups(tmp_path):
    report = build(tmp_path / "default", requested=None, session="2026-10-23",
                   snipes=["X"])
    assert report["session"] == "2026-10-23"


# --------------------------------------------------------------------------------------
# 10. malformed JSONL lines are skipped with a warning
# --------------------------------------------------------------------------------------
def test_malformed_feed_line_is_skipped(tmp_path):
    paths = make_tree(tmp_path / "jsonl", snipes=["J"])
    feed = paths["filings_paths"][0]
    with open(feed, "a", encoding="utf-8") as fh:
        fh.write("{broken line\n")
        fh.write(json.dumps(filing("J", "2026-10-23", "After")) + "\n")
    report = eg.build_report(
        "2026-10-26",
        setups_path=paths["setups_path"],
        archetypes_path=paths["archetypes_path"],
        in_play_path=paths["in_play_path"],
        filings_paths=[feed],
        root=REPO,
        calendar=eg.TradingCalendar(REPO),
    )
    assert report["candidates"][0]["eventStatus"] == "JUST_REPORTED"
    assert any("malformed line" in w for w in report["warnings"])


# --------------------------------------------------------------------------------------
# 11. a non-trading --session floors to the previous session
# --------------------------------------------------------------------------------------
def test_holiday_session_floors_to_previous_session(tmp_path):
    report = build(tmp_path / "floor", requested="2026-10-20", snipes=["X"])
    assert report["session"] == "2026-10-19"
    assert any("not an NSE trading session" in w for w in report["warnings"])


# --------------------------------------------------------------------------------------
# 12. counts add up and every status is one of the three
# --------------------------------------------------------------------------------------
def test_counts_are_internally_consistent(tmp_path):
    report = build(
        tmp_path / "counts",
        snipes=["C1", "C2", "C3"],
        ahead=[("C1", "2026-10-27")],
        filings=[filing("C2", "2026-10-23", "After")],
    )
    counts = report["counts"]
    statuses = [r["eventStatus"] for r in report["candidates"]]
    assert set(statuses) <= {"RESULTS_AHEAD", "JUST_REPORTED", "CLEAR"}
    assert counts["RESULTS_AHEAD"] + counts["JUST_REPORTED"] + counts["CLEAR"] == counts[
        "candidates"
    ] == len(statuses)
    assert counts["HIGH"] + counts["MEDIUM"] <= counts["candidates"]
    assert counts["HIGH"] == sum(r["severity"] == "HIGH" for r in report["candidates"])
