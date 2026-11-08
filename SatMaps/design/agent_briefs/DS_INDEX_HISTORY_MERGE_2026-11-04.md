# DeepSeek brief: index_history feed must MERGE, never replace (SatMaps) — data-loss bug

Repo `C:/Users/satta/Downloads/koreanguy/SatMaps`. Python `C:/Users/satta/AppData/Local/Programs/Python/Python314/python.exe`; pytest `-p no:cacheprovider --basetemp design/agent_briefs/_pyt_ds_ixmerge`.

## Bug (verified 2026-11-04, caused real data loss)
`tools/feeds/index_history.py` `run()` builds `rows` only from the requested window and passes them to `fl.finish_feed(...)`, which writes the data file. Running `index_history.py --since 2026-10-26` replaced 2,972 rows (2023-11-01 → 2026-10-30) with 30. market_state then went UNKNOWN (200-SMA not computable). The file was restored by merging the git copy (now 2,982 rows; backup `design/agent_briefs/_index_history_merged_20261104.jsonl`). A just-finished job made the default window incremental — combined with this bug that would truncate history every night.

## Status update (orchestrator, before launch)
Item 1 is ALREADY DONE by the state-feeds job (`index_history.py:77-97` now merges). Verify it with a test, then do items 2–3. Also fix the date-dependent `tools/feeds/test_feeds_w2.py::test_fo_ban_latest_file_only_counts_as_next_session` (fixture date 2026-11-02 vs today): freeze "today" in the test (inject the clock the feed uses) instead of relying on the real date; do not change fo_ban behaviour.

## Fix
1. In `run()`, merge like `tools/feeds/india_vix.py` `run()` does: `prev = fl.read_jsonl(path)`; keep every prev row whose key `(index, date)` is not in the freshly fetched set; `rows = sorted(kept + new, key=(index, date))`; then `stamp_pit` and the existing status/extra logic (compute coverage stats from the merged rows, plus `rows_fetched_this_run`).
2. Sweep every other feed in `tools/feeds/*.py` that accepts `--since` or an incremental default: list each one in your report as MERGES / REPLACES (by reading `run()`), and fix every REPLACES feed the same way, except feeds whose source is a full snapshot by design (say which and why).
3. Tests in `tools/feeds/test_feeds.py`: existing 100-row file + a fetch window of 5 rows (2 overlapping, 3 new) → 103 rows, overlapping rows take the fresh values, nothing outside the window lost; same test for each feed you fix.

## Rules
- Do NOT run any feed against the network and do NOT write `design/data/feeds/*` (use tmp dirs / injected clients in tests). No git; never read `.env`; don't run the nightly; never stop processes on ports 8181/4173/5197/5198.
- Edit only `tools/feeds/*.py` run() merge logic + `tools/feeds/test_feeds.py`.
- Run `python -m pytest ... tools/feeds/test_feeds.py`. Append ONE MODEL_WORK_LOG line `attr-satmaps-ds-index-merge-20261104-001` (deepseek-v4.1-flash, opencode run). Final message: per-feed MERGES/REPLACES table, changed lines, test tail.
