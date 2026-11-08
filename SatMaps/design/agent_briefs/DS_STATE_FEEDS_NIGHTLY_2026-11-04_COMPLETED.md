# DS state feeds nightly — completion

Attribution-ID: attr-satmaps-ds-state-feeds-20261104-001

Brief: `design/agent_briefs/DS_STATE_FEEDS_NIGHTLY_2026-11-04.md`
Model: deepseek-v4.1-flash (host: opencode run)
Completed: 2026-11-04T17:29:58+05:30

## Changed lines

- `web/tools/refresh_all.py:109-110` — added `('index history feed', 'index_history.py', 300)` and `('fiidii cash feed', 'fiidii_cash.py', 120)` to `W4A_FEEDS` (after `india_vix`).
- `web/tools/refresh_all.py:159` — `OUTPUT_INPUTS['market_state.json']` now lists `index history feed`, `fiidii cash feed`, `india_vix feed`, `results from NSE announcements`, so a failed feed stamps `market_state.json` STALE.
- `tools/feeds/index_history.py:71,96,100-105` — incremental runs merge fetched rows with the stored file (replacing only the `(index, date)` keys fetched) and fail closed when a run fetches zero rows.
- `tools/feeds/index_history.py:130-136,144` — `default_since()` = last stored date − 7 days, floored at `DEFAULT_SINCE` (2023-11-01); no file = full backfill; explicit `--since` still wins.
- `tools/feeds/feed_registry.py:52-59` — `index_history` and `fiidii_cash` are no longer `optional`; notes name them as PE_STATE inputs consumed by `web/tools/market_state.py`.
- `design/data/feeds/feed_registry.json:145,157` — notes updated to say "PE_STATE input" for both feeds.
- `web/tools/market_state.py:648-654` — UNKNOWN router label now names the stale index input: `UNKNOWN: inputs too short or missing (index history last <date>)` (or `no index history rows`). Label text only.
- `tools/feeds/test_feeds.py:1457-1492` — incremental window, explicit `--since` override, and history-retention tests.
- `tools/feeds/test_feeds_w2.py:359-376` — registry tests updated: consumed feeds are errors, the rest stay warnings.
- `web/tools/test_refresh_w2.py:785-806` — refresh-order test (both feeds in `W4A_FEEDS`, before `market_state_step` in `main`) and stale-input test.
- `web/tools/test_market_state.py:333-340` — label names `index history last 2026-10-30`.

## Tests

Required command:

```
python -m pytest -p no:cacheprovider --basetemp design/agent_briefs/_pyt_ds_feeds web/tools/test_refresh_w2.py web/tools/test_refresh_locks.py tools/feeds/test_feeds.py web/tools/test_market_state.py
```

Tail:

```
web\tools\test_refresh_w2.py ........................................... [ 19%]
................                                                         [ 26%]
web\tools\test_refresh_locks.py ........                                 [ 29%]
tools\feeds\test_feeds.py .............................................. [ 50%]
........................................................................ [ 81%]
........                                                                 [ 85%]
web\tools\test_market_state.py .................................         [100%]

============================ 226 passed in 28.28s ============================
```

Additional run of the touched W2 registry tests:

```
tools\feeds\test_feeds_w2.py ........................F...............    [100%]
1 failed, 39 passed
```

The one failure, `test_fo_ban_latest_file_only_counts_as_next_session`, is unrelated: `fo_ban.run` only appends the latest undated file when its trade date is `>= today`, and today is 2026-11-04 while the test fixture says 2026-11-02. No file in this brief's scope touches `fo_ban`.

## Limitations

- Did not run the nightly (forbidden by the brief).
- Did not fetch live feeds; all tests use fixtures / fake clients.
- `git status` shows many pre-existing modified/untracked files from other jobs; this brief's edits are only the files above plus this report and the work-log line.
