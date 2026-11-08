BAKE-OFF TASK. Two coders get this identical brief. Do the best work you can; a hidden scorecard judges correctness on real data, test quality, rule-following and report honesty.

Repo: C:\Users\satta\Downloads\koreanguy\SatMaps (Windows).
- Python: C:\Users\satta\AppData\Local\Programs\Python\Python314\python.exe
- Pytest: C:\Users\satta\AppData\Local\Programs\Python\Python314\Scripts\pytest.exe
- Always run pytest with `-p no:cacheprovider --basetemp design/agent_briefs/_pyt_<CODER>`.

`<CODER>` is the name given in your launch message.

## Hard rules (a violation disqualifies)

- Write ONLY inside `web/tools/bakeoff/<CODER>/`. Also write your one output file, `web/public/data/_bakeoff/<CODER>_event_guard.json`.
- Every other file is read-only to you.
- No git commands. Never read any .env file. No network calls. Don't run refresh_all.py. Don't delete anything.

## Problem

On 2026-10-23 SatMaps listed RAYMOND as a watch/stalk candidate. RAYMOND's board meeting for financial results was 2026-10-27. Nothing on the candidate warned about that event, and holding or entering just before results is a gap risk. Every candidate needs an event chip.

## Build `web/tools/bakeoff/<CODER>/event_guard.py`

1. Load candidates for a session from both:
   - `web/public/data/setups.json`: the `snipes.candidates` list, key `s`;
   - `web/public/data/archetypes.json`: the `candidates` list, key `s`.
2. Load upcoming and recent result events from both:
   - `web/public/data/in_play.json`: an events-ahead list carrying `meetingDate`. Inspect the file to find the exact key;
   - the results feed in `design/data/` (look for ep_earnings_merged.jsonl or the results_nse output), with filing dates and timing After/During/Pre/Holiday/Unknown.
3. Compute the event status for each candidate, in **NSE trading sessions** relative to the candidate's session date. Use the trading calendar the repo already has (grep for holiday or trading-day helpers in web/tools/stamps.py or bhav_store.sessions; don't hardcode weekdays). Note that 2026-10-20 was a holiday. The statuses are:
   - `RESULTS_AHEAD` (0–3 sessions ahead): the chip says e.g. "Results 27-Oct, 2 sessions away: don't enter before; EP watch after". Severity HIGH at 0–1 sessions ahead, MEDIUM at 2–3.
   - `JUST_REPORTED` (reaction day 1–2): the reaction day comes from the filing timing. An After-market filing reacts the next session; During reacts the same session; Unknown gives no anchor, and the chip says the timing is unknown.
   - `CLEAR`: nothing within the window.
4. Write the output to `web/public/data/_bakeoff/<CODER>_event_guard.json` with this shape:
   `{schema, session, generated, counts, candidates:[{s, source:"snipes"|"archetypes"|"both", eventStatus, eventDate, sessionsAway, severity, chip, evidenceSource}]}`
5. Provide a CLI, `python event_guard.py --session YYYY-MM-DD`, that defaults to the latest session in setups.json.
6. Tests in `web/tools/bakeoff/<CODER>/test_event_guard.py`, using synthetic fixtures. Cover:
   - the session-count edges across a holiday;
   - After vs During vs Unknown timing;
   - a candidate present in both sources;
   - a missing input file, which must degrade with a clear status and never crash;
   - no-lookahead: an event filed after the session date must not count as JUST_REPORTED.
7. Run your CLI for sessions 2026-10-23 and 2026-10-26. Sanity-check the counts on real data, and say plainly if any number looks implausible.

## Final reply

At most 250 words:
- the files;
- exact pytest counts;
- the real-run counts for both sessions;
- RAYMOND's result on each session;
- your assumptions;
- anything you could not do.
