WAVE 2b: fix the step order, then the legacy selection path. Real bugs found in review.

Repo: C:\Users\satta\Downloads\koreanguy\SatMaps (Windows).
- Python: C:\Users\satta\AppData\Local\Programs\Python\Python314\python.exe
- Pytest: C:\Users\satta\AppData\Local\Programs\Python\Python314\Scripts\pytest.exe
- Run pytest with `-p no:cacheprovider --basetemp design/agent_briefs/_pyt_w2c --ignore=web/tools/bakeoff`.

## Hard rules

- Edit ONLY these files:
  - web/tools/refresh_all.py
  - web/tools/focus_rank.py
  - web/tools/shared_selection.py
  - web/tools/build_setups.py
  - their tests, and new test files
  - a new web/tools/bakeoff/conftest.py
- Another agent edits web/src, and another creates jlaw_edges.py and study_jlaw.py. Don't touch those.
- No git. Never read .env. No network. Don't run refresh_all.py end to end.
- No edge tests or backtests. The owner runs tests last.
- Sanity-check counts on real data, and say if any look implausible.

## Items

1. **Step order, refresh_all.py.**
   - `w2_wire(...)` (~line 269) runs BEFORE the W4C loop (~line 290) that rebuilds in_play.json. event_guard and theme_tells read in_play.json, so tonight they read yesterday's events. Move `w2_wire` to run AFTER the W4C steps.
   - Check where the notify step runs. It must run after w2_wire, so the new SETUP_READY / THEME_ROLLING / RESULTS_TOMORROW alerts see fresh files.
   - Add a test that asserts this order: W4C (in_play) → w2_wire (features, archetypes, theme_tells, event_guard) → notify.
2. **Pytest collection clash.** web/tools/bakeoff/dsclaude/test_event_guard.py and web/tools/bakeoff/grok/test_event_guard.py share a basename and break full-suite collection. Add web/tools/bakeoff/conftest.py with `collect_ignore_glob = ["*/test_*.py"]`. These are archived bake-off entries; don't delete or move them. Verify the full suite then runs without `--ignore`.
3. **Legacy selection path.** Do every item in design/agent_briefs/../../design/agent_briefs/... No: the full spec is in `C:\Users\satta\AppData\Local\Temp\claude\C--Users-satta-Downloads-koreanguy\787b6bc8-27e8-43d2-a344-185b0031da1a\scratchpad\grok\legacy_selection_prompt.md`, which you can't read, so it is restated here:
   1. **build_setups.py ~433:** `impulseEfficiency` measures the last 20 closes, i.e. the pullback itself. Measure the PRIOR impulse leg instead: from the lowest close of the 40 sessions before the highest close of the last 15 sessions, up to that peak. Return None when there are fewer than 10 bars. Reuse snipes.prior_impulse_er if it exists (import it; don't copy it).
   2. **build_setups.py ~432:** `vduRatio` is the 10-day mean ÷ the 50-day mean, which is blind to direction. Make it pullback-only: the median volume of RED days since the last 20-day high (at most 10 days) ÷ the 50-day median volume, None when there are no red days. Keep the old value as `vduRatioBlind`. Reuse features.py's implementation if it is importable.
   3. **focus_rank.py ~7/99:** there is a hard 6.0% ADRMAX floor. Make it relative: ADRMAX ÷ ADR20 as an expansion ratio. The ADR level becomes a size/profile label, not a reject. Use web/tools/adr.py; do not change it.
   4. **focus_rank.py ~256:** focus_order sorts by ADRMAX first. Sort by alphaRankScore (shared_selection) first, then room R.
   5. **shared_selection.py Layer A:** room < 1.0R gets the label SUPPLY_WALL and demotes the stock to FORMING_WATCH. Not a hard reject.
   6. **build_setups.py ~255:** the owner plan is picked by a fixed PRIORITY. Pick the highest qualified-and-ready plan instead, falling back to PRIORITY on ties.
   7. **The RAYMOND bug.** On 2026-10-23 the RAYMOND card showed light "READY" / "Trigger tomorrow" while its selection said WATCH / not eligible, with "room to stop below 0.5 normal days" and ASM stage 1. The card light must follow the selection verdict:
      - READY only when selection is eligible;
      - otherwise WATCH, with the first blocking reason in plain words;
      - ASM/GSM shows as a chip.

      Add a test that reproduces RAYMOND's 10-23 card inputs.

Mark new constants `# PROVISIONAL - untested`. Every item gets a regression test.

## Report

- Run the full suite and give exact counts. The baseline is 811 passed.
- Then run build_setups for the latest session the same way refresh_all calls it, but only that step. Report how many cards are READY vs before, and RAYMOND's card on the latest session.

## Final reply

At most 300 words:
- file:line and test per item;
- counts;
- READY before vs after;
- RAYMOND;
- anything implausible.
