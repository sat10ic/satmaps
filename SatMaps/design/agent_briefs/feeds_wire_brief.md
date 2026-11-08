Fix feed and alert hygiene bugs, wire the W6 position copilot into the nightly run, and fix one failing test. Your working directory is the SatMaps repo (Windows).

## Setup

Use absolute executables:
- Python: C:\Users\satta\AppData\Local\Programs\Python\Python314\python.exe
- Pytest: C:\Users\satta\AppData\Local\Programs\Python\Python314\Scripts\pytest.exe

Run the tests with:
`C:\Users\satta\AppData\Local\Programs\Python\Python314\Scripts\pytest.exe web/tools tools/feeds/test_feeds.py tools/test_dhan_token.py -q -p no:cacheprovider --basetemp design/agent_briefs/_pyt_oc`

If the sandbox blocks pytest, say so plainly; do NOT claim the tests pass.

## File ownership

You may edit ONLY:
- web/tools/in_play.py
- web/tools/notify.py
- web/tools/refresh_all.py
- web/tools/stamps.py
- web/tools/copilot.py (wiring hooks only)
- tools/feeds/insider.py, fo_oi.py, results_nse.py, earnings_restore.py
- tools/dhan_token.py
- web/src/lib/stories.ts
- tests for these, plus new test files

Another agent is editing snipes.py, regime.py, snipe_ledger.py, cluster_radar.py, rs_quality.py, adr.py and edge_stats.py. A UI agent is editing the rest of web/src. No git.

Hard rules:
- Never read or print C:\Users\satta\Downloads\koreanguy\.env.
- No live network calls.
- Don't run refresh_all.py end to end; unit-test the wiring with fakes.
- Don't tune thresholds.

## Context

Read first:
- design/CODEX_REVIEW_TRIAGE_2026-10-26.md
- design/LIVE_AUDIT_BACKLOG_2026-10-26.md (items P2-1, P2-3)

## Work (each item gets a regression test)

1. **Feed status in in_play.py (~458).** Before collecting catalysts from a feed, check its status, coverage and freshness (see tools/feeds/feed_registry.py / check_feeds.py). A FAILED or stale feed contributes nothing and is listed in an `unavailable` list in in_play.json. Absent freshness metadata is not "fresh".
2. **Pledge release.**
   - insider.py:56: normalise Revoke / Release to acq_disp 'REVOKE'.
   - in_play.py:239: the pledge-release catalyst accepts REVOKE.
   - Keep new pledges handled separately.
3. **fo_oi.py:73.** Missing OI stays None, not 0. An aggregate with any unknown expiry OI is invalid, so no OI-change comparison is made against it.
4. **results_nse.py:74/84.**
   - A missing or unreadable holiday calendar, or a filing year not covered by it, gives timing 'Unknown'.
   - A missing filing time gives timing 'Unknown'.
   - Unknown timing gets no session anchor.
   - Check every downstream consumer handles 'Unknown' (build_ep.py reads the merged earnings; grep for the timing field). If a consumer outside your files needs a change, list it; don't edit it.
5. **earnings_restore.py:89.** Decode the JS string layer properly (json.loads of the quoted string), not by replacing `\"`. Test with embedded quotes.
6. **notify.py:138 story merge.** Make it transitive: build connected components over Jaccard >= threshold among same session+state events, then pick the headline by lens priority. Mirror the same algorithm in web/src/lib/stories.ts and keep it a faithful mirror (same threshold, same tie-breaks).
7. **W6 wiring.**
   - **refresh_all.py:** after the snipes step, run copilot.run() inside try/except so it never fails the refresh, marked `# W6`. Use `dhan='auto'`; the Dhan token step already exists (`# W6-token`). If the Dhan token status is not VALID, run with dhan off and stamp the reason.
   - **Freshness:** stamp a "Positions" source in freshness the same way other sources are stamped.
   - **notify.py:** add a POSITION branch that reads web/public/data/position_alerts.json (shape per copilot.alert_message) and sends EXIT / TRIM / HARD_STOP alerts. Rules:
     - send them before cluster stories;
     - they don't count toward the 5-per-session cluster cap;
     - dedupe per (symbol, action, session);
     - marking events as sent must not swallow unsent events.
   - **snipes guard:** snipes must respect `risk_limits.is_locked(for_session=...)`, but snipes.py belongs to another agent. So in refresh_all, pass the lock state into the snipes call if it already accepts a parameter. If it doesn't, write the lock into setups.json post-hoc as `riskLock` {locked, reason, until}, and force any ACT to STALK there with the note 'risk limit lock'.
8. **dhan_token test.** tools/test_dhan_token.py::test_env_append_and_failed_replace_cleanup fails. Find the root cause (test or code) and fix it. The .env write must stay atomic, and no temp file may be left behind on failure.

## Final message

At most 400 words:
- per item: the file:line changed and the test name;
- exact pytest counts;
- the consumers of 'Unknown' timing that you could not edit;
- any assumptions.
