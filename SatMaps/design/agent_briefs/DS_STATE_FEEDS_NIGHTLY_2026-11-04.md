# DeepSeek brief: the nightly must fetch the feeds market_state reads (SatMaps)

Repo `C:/Users/satta/Downloads/koreanguy/SatMaps`. Python `C:/Users/satta/AppData/Local/Programs/Python/Python314/python.exe`; pytest `-p no:cacheprovider --basetemp design/agent_briefs/_pyt_ds_feeds`.

## Problem (verified 2026-11-04)
The 2026-11-03 nightly built `market_state.json` with router **UNKNOWN** ("inputs too short or missing"): `sources.index_history_last` = 2026-10-30, `fiidii_cash_last` = 2026-10-30. `web/tools/market_state.py:74` reads `design/data/feeds/index_history.jsonl` (and the FII/DII cash feed), but `web/tools/refresh_all.py` `W4A_FEEDS` has no step for `tools/feeds/index_history.py` or `tools/feeds/fiidii_cash.py` — only `india_vix.py` was added on 2026-11-01. The feed registry even labels index_history "optional EGE feed, not consumed by the build yet". The UNKNOWN router then flows into teachers (no setups routed) and decisions.

## Fix
1. Add `('index history feed', 'index_history.py', <timeout>)` and `('fiidii cash feed', 'fiidii_cash.py', <timeout>)` to `W4A_FEEDS` before market_state runs, same pattern as india_vix (read how india_vix is wired, incl. stamps/freshness `OUTPUT_INPUTS['market_state.json']`).
2. `tools/feeds/index_history.py`: make the default window incremental like `india_vix.py` (no `--since` + stored file exists → last stored date − 7 days, floored at its coverage start; full backfill only on first run or explicit `--since`). Test like india_vix's (last date 2026-10-28 → since 2026-10-21).
3. Feed registry (`tools/feeds/feed_registry.py` and/or `design/data/feeds/feed_registry.json` generator): mark index_history and fiidii_cash as consumed by `market_state` (not "optional, not consumed"), so staleness is reported as a build input problem.
4. Fail-closed stays: if the index feed is still stale after fetching, market_state keeps writing UNKNOWN — but the freshness/honesty line must name the stale input ("router UNKNOWN: index history last 2026-10-30"). Check that the UI-facing reason carries the input name; if market_state's label is only "inputs too short or missing", add the specific missing input to the label (in `market_state.py`, label text only — another job is adding a history function to that file; touch only the label code, nothing else).
5. Tests: refresh order test (both feeds run before market_state); index_history incremental window test; label names the stale input.

## Rules
Edit only: `web/tools/refresh_all.py` (W4A_FEEDS + OUTPUT_INPUTS), `tools/feeds/index_history.py` (window default), the feed registry files, `web/tools/market_state.py` (UNKNOWN label text only), tests. No git; never read `.env`; don't run the nightly; never stop processes on ports 8181/4173/5197/5198.
Run: `python -m pytest ... web/tools/test_refresh_w2.py web/tools/test_refresh_locks.py tools/feeds/test_feeds.py web/tools/test_market_state.py`. Append ONE MODEL_WORK_LOG line `attr-satmaps-ds-state-feeds-20261104-001` (deepseek-v4.1-flash, opencode run). Final message: changed lines + test tails.
