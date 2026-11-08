WAVE 2d: remove the paralysis gate, make alerts safe, add the stress basket and float velocity.

Repo: C:\Users\satta\Downloads\koreanguy\SatMaps (Windows).
- Python: C:\Users\satta\AppData\Local\Programs\Python\Python314\python.exe
- Pytest: C:\Users\satta\AppData\Local\Programs\Python\Python314\Scripts\pytest.exe
- Run tests: `pytest web/tools tools/feeds/test_feeds.py tools/testlab tools/test_dhan_token.py -q -p no:cacheprovider --basetemp design/agent_briefs/_pyt_w2e`. Baseline: 833 passed, 1 skipped.

## Hard rules

- Edit ONLY these files:
  - web/tools/focus_rank.py
  - web/tools/shared_selection.py
  - web/tools/refresh_all.py
  - web/tools/features.py
  - their tests, plus new test files
  - new tools/testlab/stress_basket.json
- Another agent is editing jlaw_edges.py, study_jlaw.py, tools/feeds/* and three web/src files. Don't touch those.
- No git. Never read .env. No network.
- Don't run refresh_all end to end.
- No edge tests or backtests. The owner runs tests last.
- Sanity-check counts on real data and say if any look implausible.

## Items (each gets a regression test)

1. **Paralysis gate (the docs' "Type-II error machine").** The legacy selection still hard-rejects on rolling 60-change path efficiency ≥ 0.314. On 26-Oct only about 1% of names pass it. The YTD backtest doc showed PETRONET failing it on all 192 sessions of 2026.
   - Turn it into a descriptive LABEL (e.g. `pathEfficiency: smooth / choppy`) and a soft score input. It must never hard-reject.
   - Prior-impulse ER (already in build_setups via snipes.prior_impulse_er) is the character measure that may gate. Keep its provisional floor of 0.28 only if a gate already exists for it. Do not invent new gates.
   - Find the gate in focus_rank.py / shared_selection.py; grep for 0.314 and "path efficiency".
   - Report the reject count and READY count on the latest session before and after, and say whether 0 READY persists. In a FLUSH regime that can be correct.
2. **Alerts only after a successful refresh.** refresh_all.py currently runs notify (~line 295) BEFORE the `today final` step. If final fails and the run rolls back, alerts have already gone out for outputs that were rolled back.
   - Move the notify call to run only after final succeeds and the run is committed.
   - On rollback, notify must not run, and the log must say "alerts held: run rolled back".
   - Add an order test, plus a rollback test using fakes.
3. **Stress basket.** Create tools/testlab/stress_basket.json: the 20-symbol NSE stress-test basket from C:\Users\satta\Downloads\ytd_2026_backtest_proposed_regime_split_strategy_vs_breakout_baseline.md §7, in 5 behaviour buckets (A gas/energy peers, B high-ADR leaders, C choppy stop-hunt names, D F&O chop / rate-sensitive, E IPO/dEP testbed).
   - Use the exact symbols from the doc. Check every symbol exists in the latest bhavcopy (C:\Users\satta\Downloads\koreanguy\data\bhavcopy) and mark missing or renamed ones; e.g. GUJGASLTD may now be GUJENERGY.
   - Store each bucket's "what it tests" line, in plain English.
   - Only the data file. No backtest.
4. **Float velocity in features.py.** 5-day traded value ÷ estimated free-float value. Use a real free-float source if one exists in the repo (grep shareholding / free float); otherwise use the brief's proxy, 0.35 × market cap. Market cap must come from real shares outstanding if the repo has them; if not, mark the field UNAVAILABLE rather than invent a value.
   - Add a plain-English def: "How fast the tradable shares changed hands this week: high = a crowd is rotating through it".
   - Regenerate features.json for the latest session and report coverage.

## Final reply

At most 300 words:
- file:line and test for each item;
- exact test counts;
- before/after reject and READY counts;
- the basket check results;
- float coverage;
- anything implausible.
