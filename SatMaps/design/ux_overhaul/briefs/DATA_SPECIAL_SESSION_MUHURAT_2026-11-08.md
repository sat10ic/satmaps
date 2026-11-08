# Special sessions (Muhurat 8 Nov 2026, Sunday, ~1 hour) — flag, do not pollute

Owner, 8 Nov 16:35: "there was a special Muhurat trading session today for Diwali... will that also be considered". Today's data stops at 2026-11-06; no code in `web/tools`, `tools/feeds` or `tools/research` knows about special sessions (only a comment in `build_edge.py:134` and a harness test note about the 2024-01-20 Saturday session). The next nightly would ingest the 8 Nov bhavcopy as a full day and distort every 20-session volume normal for three weeks.

Same constraints as the data-layer briefs (no `web/src`, no git, no `.env`, RAM-bounded, no constants without registry entries, null + reason over defaults).

## Rule (decided)
1. **Calendar**: add `design/data/special_sessions.json` with `{date, kind: "MUHURAT", minutes: 60, note}` and the known past ones (Muhurat sessions 2016–2025; the 2024-01-20 Saturday special session; the 2024-03-02 disaster-recovery session). Dates from the NSE circulars; if a date is not confirmable, omit it and say so in the report (no guesses).
2. **Prices count, volume does not compare**: the session's OHLC and close are official and stay in the daily store and in every price-based rule (closes above averages, highs, buy points, stops, returns, breadth counts). The session is **excluded from every volume- and turnover-based normal**: 20-session median turnover, delivery/ticket z-scores, dvz, VDU, rvol, ADR/range windows, the river's "stocks rose/fell" counts keep the day but the "big movers on higher volume" tags do not fire on it. Implement once in the shared place those windows are computed (`panel.py` / `features` builders / `footprint.py` / `monitor`), driven by the calendar, not by hard-coded dates.
3. **Sessions-since counters** (days since flush, base duration, listing/traded clocks): count the session as a session for price clocks, but the TRADED_CLOCK (freely traded sessions) does not count it.
4. **Honesty on screen**: `freshness.json` and the HonestyLine carry `special_session: {date, kind, minutes}` so every screen's status line reads "Data as of 8 Nov Muhurat session (1 hour): prices counted, volume not compared" on that day, and the state card's phase ticks draw that session hatched.
5. Registry entries for the rule (`special_session_volume_excluded`, UNTESTED, source: this brief + NSE circular).

## Done-test
Tests: a synthetic Muhurat row changes no 20-session volume normal but does change the close-based features; freshness carries the flag; the calendar loads. Report `design/ux_overhaul/briefs/_DATA_SPECIAL_SESSION_report.md`; work-log id `attr-satmaps-special-session-20261108-001`.
