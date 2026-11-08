# DeepSeek brief UX-P0b: strip wiring, chop-state rule, FII positioning feed, Presence regression (2026-11-05)

Repo `C:/Users/satta/Downloads/koreanguy/SatMaps`. Python `C:/Users/satta/AppData/Local/Programs/Python/Python314/python.exe`; pytest `-p no:cacheprovider --basetemp design/agent_briefs/_pyt_ds_uxp0b`.

Read first:
- `design/UX_DIRECTOR_AUDIT_2026-11-05.md`;
- `web/tools/decision_strip.py` and its test;
- `web/tools/refresh_all.py` (step lists, W4A_FEEDS, `freeze_lanes_before_rollback`);
- `tools/feeds/participant_oi.py`;
- `web/tools/presence.py` and `web/tools/test_presence.py`.

**RAM is tight:** another job (R3) is running. Keep each process under 2 GB, and do not run the full nightly.

## Do
1. **Wire `decision_strip.py --session <S>` into the nightly.**
   - Run it after the lane freeze, lane ledger and lab provenance steps.
   - Make it non-fatal and stamped like its neighbours.
   - Add its output to the stamped-file map.
   - Add a test in `test_refresh_w2.py` for the order and for non-fatal behaviour.
2. **Effective chop state for evidence lookup.** Today the strip picks `verdict_by_state` by the router alone (EXPANDING on 4 Nov), while its own sentence says "CHOPPY for small/mid". As a result the EP 8–12% row shows UNTESTED instead of its CHOPPY result.
   - Define `effective_state = CHOPPY` if the router is CHOPPY OR the small/mid chop flag the sentence uses is true; otherwise the router state.
   - Use it for lanes whose names are small/mid or mixed.
   - Put the state used in each lane row as `state_used`, and show it in the EVIDENCE cell as "(chop)" / "(expansion)".
   - Add tests for both cases.
3. **FII positioning freshness.** `participant_oi.jsonl` ends 2026-10-30. Add `tools/feeds/participant_oi.py` to the nightly feed list next to `index_history.py` and `fiidii_cash.py`, merge-safe like them. Run it once for 2026-10-31..2026-11-04 with the polite `nse_http`, then confirm the rows exist. The strip already reports `fii_asof`; make the numbers line say "(as of <date>)" when it is older than the session.
4. **Presence regression.** `web/tools/test_presence.py` has 2 failures:
   - `test_replay_2026_10_26_fixtures`: ONESOURCE is no longer in the 26 Oct replay. ONESOURCE is one of the owner's three day-1 miss cases (with ACUTAAS and HILINFRA), so this matters.
   - `test_no_lookahead_future_bars_changing_changes_nothing`: the rows dropped from > 50 to 42. The equality part passes.

   Find which upstream change removed ONESOURCE. Candidates: the router history rewrite (R0), the results calendar, or a feed. Report the root cause with file:line. Fix it if the cause is a bug. If it is a legitimate data change, update the fixture expectation only with a written reason in the test. Never silently loosen a check.

## Rules
- Edit only what these items need, plus tests.
- No layout redesign. Remove nothing.
- No git. Never read `.env`. Don't stop processes on ports 8181/4173/5197/5198.
- Don't write `web/public/data` except by running `decision_strip.py` once for 2026-11-04.
- Append ONE MODEL_WORK_LOG line `attr-satmaps-ds-uxp0b-20261105-001`.
- Final message:
  - root causes with file:line;
  - tests;
  - the regenerated strip rows for 2026-11-04, with `state_used`;
  - the participant-OI row range now present.
