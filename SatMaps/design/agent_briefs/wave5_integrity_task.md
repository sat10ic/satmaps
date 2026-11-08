WAVE 5: integrity fixes from design/FABLE_REVIEW_2026-10-26.md. Read that review first, especially §1 and §3 and Top-10 items 1–5 and 10. The orchestrator has verified its core claims:
- the registry's lp_post_flush "N 2,017 +0.24R" cites study files that don't contain it;
- the live ledger shows the last 12 months at −0.07R (N 3,637), STRIKE −0.077R (N 373), last 40 −0.57R;
- the plan entry basis is "today's close", but the plan is computed after 18:00;
- sizing has no portfolio heat or max-positions cap.

## Setup

Repo: C:\Users\satta\Downloads\koreanguy\SatMaps (Windows).
- Python: C:\Users\satta\AppData\Local\Programs\Python\Python314\python.exe
- Pytest: C:\Users\satta\AppData\Local\Programs\Python\Python314\Scripts\pytest.exe
- Tests: `pytest web/tools tools/feeds/test_feeds.py tools/testlab tools/test_dhan_token.py tools/test_fetch_bhavcopy_format.py -q -p no:cacheprovider --basetemp design/agent_briefs/_pyt_w5`. Baseline is about 887 passed.

## Hard rules

You may edit only:
- web/tools/registry.py, design/data/feature_registry.json
- web/tools/snipes.py, web/tools/snipe_ledger.py
- web/tools/risk_limits.py, web/tools/guardrails.py
- web/tools/refresh_all.py
- web/tools/build_monitor.py and web/tools/regime.py. These are for item 5 only. Job A of wave 4 is adding marketEr15 to regime.py right now, so coordinate by re-reading the file before you edit, and keep your edits minimal.
- tests for the above.

Other rules:
- Do NOT touch: web/src (the UI agent), features.py, footprint.py, theme_tells.py, top_movers_audit.py, archetypes.py, event_guard.py, copilot.py.
- No git. Never read .env. No network. Don't run refresh_all end to end.
- Do NOT run backtests or edge studies. The owner runs tests last. Re-labelling evidence from EXISTING files is allowed and required.
- Sanity-check every count, and say if anything is implausible.

## Items (each gets a regression test)

1. **Evidence gate.**
   - registry.can_act / can_promote must require machine fields, not a typed status: n ≥ 300; ciLow > 0 (lower bound of the 95% CI on mean net R); last12mMeanR ≥ 0 from the live ledger (snipe_ledger summary, STRIKE or the relevant state); and a correct `source` path whose file actually contains the numbers.
   - Re-label lp_post_flush using the existing files: set its status to UNPROVEN (or a new status PROVEN_HISTORIC_FAILING_RECENT if registry.py supports adding one cleanly; it must NOT allow ACT). Write the true evidence text: replay N 2,017 at +0.24R 2021–26, from BUILD_GRAPH §11 (no study file contains it); last-12-month ledger −0.07R N 3,637; fillable reclaim variant −0.098R (snipe_stack v2).
   - Result: nothing can produce ACT until Phase D re-proves it. Statuses show STALK/WATCH. Make sure every consumer (snipes, notify, UI JSON fields) handles a world with zero ACT. Grep for 'PROVEN' and can_act.
2. **Fillable entry.**
   - Replace the plan's primary entry with a fillable one, the next-session buy-stop above today's high (`entryBasis: "buy-stop above today's high, next session"`). Keep "today's close (not fillable after 18:00)" as `entryAlt` for reference.
   - Recompute risk, R levels and size from the fillable entry.
   - Add `entryNextOpen` as a second untested alternative.
   - In snipe_ledger, add (don't replace) a scoring mode for the buy-stop fill: filled only if the next session's high is at or above the entry, entered at max(entry, open); otherwise `void='not filled'`. Expose it in the summary as a separate block. Do NOT re-run historical studies; ledger scoring of future sessions only, plus a unit test.
3. **Risk vetoes on size, not on ranking.** Even in STRIKE, set shares to 0, with the reason, when any of these holds:
   - results are 0–1 sessions ahead (eventStatus);
   - firstSupplyR < 1.0;
   - today's footprint is DISTRIBUTION;
   - circuit-locked or UNBUYABLE.

   Add a portfolio heat cap (5%) and a max-positions cap (6), read from config/risk.json, against the open positions in positions_copilot.json. When at capacity: shares 0 with the reason "portfolio full".
4. **Loss-lock clock.** risk_limits currently resets the daily lock before the next plan is built, so the lock never reaches the plan (review §3: risk_limits.py:221-224 and :271). Fix it so a lock active at plan time zeroes shares and sets riskLock in setups.json. Add a test using a simulated losing day.
5. **One regime, one breadth number.** The review found two regime labels (FLUSH vs BEAR/STAND ASIDE) and four breadth numbers (16.6 / 13.0 / 12.6 / 11.8) on the same day.
   - Make regime.py the single source: build_monitor and the legacy verdict read regime.py's state and its breadth series (percent of the liquid universe above SMA50).
   - Emit one `breadthPct` plus its definition string, and keep the legacy label only as `legacyVerdict` (context).
   - List every place a breadth number is computed (grep), and report which one you made canonical and which you rewired. The UI agent will consume one field later.
6. **Pipeline order and clustered N (review item 10).**
   - In refresh_all, radar, rs_quality and theme_tells must run BEFORE anything that reads them (build_setups / snipes). Re-check the current order and fix it without breaking the earlier ordering tests; update those tests if the order legitimately changes.
   - Brake and edge-stats counts: report the number of distinct sessions alongside trade N (clustered N), and make the brake use sessions ≥ 15 rather than 40 trades that may come from 2 days.

## Final reply

At most 350 words:
- per item: file:line and test name;
- exact counts;
- what COMMAND and alerts will now show on 26-Oct (zero ACT, fillable entry for ONEPOINT, etc.);
- the canonical breadth number;
- anything implausible.
