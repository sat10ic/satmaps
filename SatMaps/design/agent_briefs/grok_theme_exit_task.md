Improve the EXIT side of the SatMaps theme tells. The tool must say when a hot theme is ending.

Repo: C:\Users\satta\Downloads\koreanguy\SatMaps (Windows).
- Python: C:\Users\satta\AppData\Local\Programs\Python\Python314\python.exe
- Pytest: C:\Users\satta\AppData\Local\Programs\Python\Python314\Scripts\pytest.exe
- Always run pytest with `-p no:cacheprovider --basetemp design/agent_briefs/_pyt_grok`

## Hard rules

- Edit ONLY web/tools/theme_tells.py and web/tools/test_theme_tells.py. You may rewrite the output web/public/data/theme_tells.json.
- Other agents and a running nightly refresh are using every other file. Don't touch them.
- No git commands. Never read any .env file. No network calls.
- Don't run refresh_all.py. Don't delete files.
- If an edit fails, stop and report.

## Problem

theme_tells.py sets each member's `exitMode` (FAST / NORMAL / LET_RUN). On real data the Sugar theme's RRG turned WEAKENING on 2026-10-16, and Cluster Radar flagged Sugar EXIT_WATCH on 10-22. But exitMode stayed NORMAL the whole time; FAST never fired. A theme that is rolling over must switch its members to FAST exits.

## Task

1. Read theme_tells.py fully, and design/EDGE_ENGINE_DESIGN_2026-10-26.md §13 (the sugar/dairy/tea case).
2. Add a theme `exitPressure` state: NONE / EASING / ROLLING_OVER. Compute it from past data only:
   - RRG quadrant moves LEADING→WEAKENING, or the heading turns into 180–270°;
   - breadth decay: the share of members above EMA20 falls ≥ 30 points from its 10-session peak;
   - follow-through rate in the last 20 sessions drops below 35%;
   - leader failure: the theme's ALPHA_LEADER closes below its EMA21 on volume.

   Two or more of these signals = ROLLING_OVER, one = EASING. Small-N guard as elsewhere in the file.
3. `exitMode` per member:
   - FAST when the theme is FADE_PRONE or ROLLING_OVER. Plain-English `exitWhy`, e.g. "Sugar is rolling over: 2 of 4 exit signs (RRG weakening, breadth down 40 pts) — take profits fast, tighten stop to the 10-day average".
   - TIGHTEN when EASING.
   - LET_RUN only when TRENDING plus breadthThrust and exitPressure is NONE.
4. Mark new constants `# PROVISIONAL - untested`. No tuning.
5. Tests:
   - synthetic cases for each signal, for the 2-of-4 rule, and for the small-N guard;
   - a no-lookahead test;
   - a real-data replay over sessions 2026-10-08..2026-10-26 (use the functions already in the file; check which sessions exist). Report the first date Sugar reaches EASING and ROLLING_OVER, and the date its members switch to FAST, compared with RRG weakening on 10-16 and Radar EXIT_WATCH on 10-22. Report honestly, including if it is not earlier.
6. Run the full test file and the CLI once for the latest session.

## Final reply

At most 250 words:
- the changes, with file:line;
- exact pytest counts;
- the sugar dates;
- the current themes with ROLLING_OVER;
- any assumptions.
