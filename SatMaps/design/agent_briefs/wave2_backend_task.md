WAVE 2 BACKEND: wire the new modules into the nightly refresh and the alerts, and make two fixes.

Repo: C:\Users\satta\Downloads\koreanguy\SatMaps (Windows).
- Python: C:\Users\satta\AppData\Local\Programs\Python\Python314\python.exe
- Pytest: C:\Users\satta\AppData\Local\Programs\Python\Python314\Scripts\pytest.exe
- Run tests with `-p no:cacheprovider --basetemp design/agent_briefs/_pyt_w2b`.

## Hard rules

- You may edit ONLY:
  - web/tools/refresh_all.py
  - web/tools/notify.py
  - web/tools/stamps.py
  - web/tools/build_ep.py
  - web/tools/theme_tells.py, web/tools/test_theme_tells.py
  - new web/tools/event_guard.py, new web/tools/test_event_guard.py
  - new test files you add
- Another agent is editing web/src. Another is creating web/tools/jlaw_edges.py and tools/testlab/study_jlaw.py. Don't touch those.
- No git. Never read .env. No network.
- Do NOT run refresh_all.py end to end. Test the wiring with fakes and monkeypatching.
- Never run edge tests or backtests. The owner runs tests last.
- Sanity-check every count on real data, and say plainly if a number looks implausible.

## Work

1. **Adopt the winning event guard.**
   - Copy web/tools/bakeoff/dsclaude/event_guard.py to web/tools/event_guard.py, and its test file alongside.
   - Fix its paths, output to web/public/data/event_guard.json.
   - Fix one known weakness: meetings intimated AFTER the session date must be ignored (no lookahead). The `intimated` field is in in_play.json eventsAhead rows.
   - Add a regression test for that fix.
2. **Wire into refresh_all.py, after the snipes step:**
   - features.py, archetypes.py, theme_tells.py, then event_guard.py;
   - each step runs in try/except, never fails the refresh, and is marked `# W2-wire`;
   - each step's output gets a freshness stamp, following the existing stamps.py pattern;
   - performance: features takes about 55 s and archetypes and theme_tells take about 60 s each. If they each reload the panel, note it, and pass a shared panel/context if their build() signatures allow. Don't refactor those modules.
3. **Alerts in notify.py.** Add three new event kinds, ranked below POSITION alerts and above cluster stories. They share one cap of at most 5 per session, are deduped per (kind, symbol or theme, session), and use plain wording:
   - **SETUP_READY:** an archetypes candidate newly at TRIGGER_READY. For example: "INDHOTEL: delayed-EP flag break above ₹795.7, stop ₹763.3. Untested setup, watch-only in a FLUSH market."
   - **THEME_ROLLING:** a theme newly at ROLLING_OVER that was HOT. For example: "Sugar is rolling over: 2 of 4 exit signs. If you hold sugar stocks, take profits fast."
   - **RESULTS_TOMORROW:** for any held position (positions_copilot.json) or any snipe with results 0–1 sessions ahead.

   Marking events as sent must not swallow unsent ones; reuse the existing pattern and tests.
4. **build_ep.py Unknown timing (~line 139).** Results with timing 'Unknown' must not get a session anchor or a Day-1 date. Show them as "timing unknown". Add a test.
5. **theme_tells.py exit-pressure fixes:**
   - (a) The follow-through signal fires only on a material drop: 10 points or more below the theme's own 60-day rate. Today a 1–2 point dip counts.
   - (b) Hysteresis: exitPressure changes state only after 2 consecutive sessions agree. Dairy currently flaps between EASING and NONE almost daily.
   - Keep the acceptance results:
     - Sugar has no exit signal 10-09..10-15;
     - Sugar is EASING or ROLLING_OVER by 10-16..10-22;
     - ROLLING_OVER covers 15 or fewer themes on 10-23.
   - Report the new dates for Sugar and Dairy.
6. **Real-data run.** Run the four module CLIs for session 2026-10-26, then the notify dry-run/preview (if notify has one; otherwise build the alert list without sending). Report the alerts that would go out. **Never send a real Telegram or toast.**
7. **Full suite:** `pytest web/tools tools/feeds/test_feeds.py tools/testlab tools/test_dhan_token.py`. Report exact counts; the baseline is about 724 passed.

## Final reply

At most 350 words:
- per item: file:line and the test name;
- exact counts;
- the would-send alert list for 10-26;
- the Sugar/Dairy dates;
- anything implausible;
- assumptions.
