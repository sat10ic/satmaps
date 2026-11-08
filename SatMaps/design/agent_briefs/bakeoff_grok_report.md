I'll read the bakeoff brief and follow it exactly, replacing `<CODER>` with `grok`.The brief is a bakeoff: event chips for candidates, written only under `web/tools/bakeoff/grok/` plus one JSON output. I'll inspect the data shapes and the trading calendar before writing anything.The calendar and the feeds are clear: meetings come from `eventsAhead`, filings from `ep_earnings_merged.jsonl`, and session counts have to skip 2026-10-20. I'll implement the guard and the synthetic tests inside the grok bakeoff folder.Tests passed. Next I’ll run both sessions and check RAYMOND plus the counts against the feeds.Wrote `web/tools/bakeoff/grok/event_guard.py`, `web/tools/bakeoff/grok/test_event_guard.py`, and `web/public/data/_bakeoff/grok_event_guard.json`. The file is the 2026-10-26 CLI run.

Pytest: 5 passed.

2026-10-23: 178 candidates, RESULTS_AHEAD 15, JUST_REPORTED 8, CLEAR 155, UNAVAILABLE 0, HIGH 4, MEDIUM 19 (snipes 1, archetypes 164, both 13).

2026-10-26: 178 candidates, RESULTS_AHEAD 27, JUST_REPORTED 14, CLEAR 137, UNAVAILABLE 0, HIGH 17, MEDIUM 24. Same source split.

RAYMOND is an archetype candidate. On 2026-10-23 he is RESULTS_AHEAD for 2026-10-27, 2 sessions, MEDIUM: "Results 27-Oct, 2 sessions away: don't enter before; EP watch after". On 2026-10-26 that meeting is 1 session, HIGH.

Those counts match the feeds. All 27 ahead names on the 26th are candidates on the events-ahead list (meetings on 27, 28 and 29 Oct: 7, 9 and 11). From the 23rd, 29 Oct is 4 sessions out, so ahead falls to 15. The 14 reaction names match filing timing: After and Holiday react the next session, During and Pre the same session.

Assumptions. `--session` is the as-of date for the current snapshots. Both files are session 2026-10-26, and candidate rows have no session of their own. Counts use `stamps.sessions_between`, so 2026-10-20 drops out. Unknown timing inside 3 sessions is JUST_REPORTED, severity UNKNOWN, with no anchor. `sessionsAway` is the signed distance to the meeting, or to reaction day 1 (0, then -1). A filing dated after the session is ignored, as is a meeting intimated after the session. A filing replaces a meeting warning only once its reaction has started on the meeting day. A missing event file leaves the row UNAVAILABLE. Repeated rows in one list collapse to one candidate.

Limits. There is no stored candidate book for 2026-10-23, so that run judges today's names as of that date. `eventsAhead` holds only the next three sessions from the 2026-10-26 snapshot, so a meeting on 2026-10-26 itself is absent.
