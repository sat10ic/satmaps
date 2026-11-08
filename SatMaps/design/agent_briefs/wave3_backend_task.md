WAVE 3 BACKEND: ranking and edge-handshake fixes from design/LIVE_AUDIT_BACKLOG_2026-10-26.md (items P0-A, P0-B, P1-A backend, P1-B, P1-C gate text). Read §3 A–D of that doc first.

Repo: C:\Users\satta\Downloads\koreanguy\SatMaps (Windows).
- Python: C:\Users\satta\AppData\Local\Programs\Python\Python314\python.exe
- Pytest: C:\Users\satta\AppData\Local\Programs\Python\Python314\Scripts\pytest.exe
- Tests: `pytest web/tools tools/feeds/test_feeds.py tools/testlab tools/test_dhan_token.py -q -p no:cacheprovider --basetemp design/agent_briefs/_pyt_w3b`. Baseline: 855 passed.

## Hard rules

- Edit ONLY web/tools/snipes.py, web/tools/archetypes.py, web/tools/event_guard.py, their tests, and new test files. Other agents edit web/src.
- No git. Never read .env. No network. Don't run refresh_all.py end to end.
- **Binding:** never change the PROVEN leader-pullback qualification or the ACT gating. Everything here is ranking, labels and display fields. New tiers are UNTESTED; mark their constants `# PROVISIONAL - untested`.
- No edge tests or backtests.
- Sanity-check counts on real data; say if any look implausible.

## Items (each with a regression test)

1. **Rank tiers in snipes.rank_key.** Push candidates down, worst tier last, in this order:
   1. supplyWall or gaveItBack;
   2. results in 0–1 sessions;
   3. today's footprint class is DISTRIBUTION;
   4. trigger is not RECLAIMED;
   5. theme ROLLING_OVER (item 4).

   Within a tier, sort by impulseEr, then er60, rs63, themeBreadth, symbol.

   Compute event status INSIDE snipes: import event_guard's pure status function and feed it the RAW feeds (design/data/feeds/ep_earnings_merged.jsonl plus the board-meeting/announcements feed). Do not read in_play.json or event_guard.json; they are built after snipes. Emit `eventStatus` and `eventChip` per candidate.

   Expected on 2026-10-26: SKYGOLD (distribution, results 27-Oct, waiting to reclaim) ranks below SAMBHV, ONEPOINT, FILATEX, KOPRAN and SMSPHARMA (reclaimed, events clear). Regenerate the snipes block only. Do not run build_setups or refresh_all.
2. **Catalyst window in event_guard.** For EP / dEP / EP_SPRING archetypes (use the exact strings from archetypes.json) with status JUST_REPORTED: set `catalystWindow: true` and the chip "✓ Post-results catalyst window", replacing "no fresh entry". RESULTS_AHEAD keeps its warning for every archetype. Test with CYIENT on 26-Oct.
3. **Edge fields (display only).** Add to snipes and archetypes candidates:
   - `confluence` {count, present, text}, by importing jlaw_edges' functions;
   - `rsQuality` {class, rsFp}, from rs_quality. If you read its JSON, check that the session matches; otherwise null plus a reason.

   No gates. In archetypes only, confluence ≥ 3 may add a small rank boost, marked UNTESTED.
4. **Theme handshake.** Read each candidate's theme status from theme_tells. If the JSON session isn't the current one, use the previous session's file and label it "theme as of <date>"; never use future data. Then:
   - ROLLING_OVER or FADE_PRONE: rank penalty (item 1), and exitPlan switches to FAST (T1 at +1R, time stop day 3) with a plain-English exitWhy;
   - SILENT_SURGE or PRE_ROTATION: small rank boost, with the chip "Theme being bought quietly";
   - TRENDING plus LET_RUN: exitPlan LET_RUN.
5. **Gate text.** ArchPanel Gate 2 text comes from archetypes. Keep its rule (Model 3), but word it exactly as "had at least one quiet day in the dip". Also emit the features pullback-VDU verdict alongside it, e.g. "overall selling on red days: 81% of normal: not dried up". The two must no longer contradict each other.

## Final reply

At most 300 words:
- per item, file:line and test;
- exact counts;
- the new 26-Oct snipe order with tier reasons;
- CYIENT's chip;
- anything implausible.
