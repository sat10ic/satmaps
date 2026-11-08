# DS index/history merge completion — 2026-11-04

Attribution-ID: attr-satmaps-ds-index-merge-20261104-001

## Outcome

Every date-window or incremental feed in `tools/feeds/*.py` that previously rebuilt its data file from only the newly fetched window now merges with the stored rows. Rows outside the fetch window are retained; rows whose key is freshly fetched are replaced by the fresh values. `index_history` was already merging (state-feeds job); its coverage stats now also come from the merged rows.

## Per-feed audit

| Feed | Behaviour | Action |
|---|---|---|
| `announcements` | MERGES (`merge_rows(existing, new, ...)`) | none |
| `deals` (`deals.jsonl`) | REPLACES | fixed: merge on `(date, symbol, client, side, quantity, price, kind)` |
| `deals_short` (`deals_short.jsonl`) | REPLACES | fixed: merge on `(date, symbol)` |
| `earnings_restore` | REPLACES from browser snapshots | none — source is a full page snapshot by design; writes a staging copy, window is an explicit filter |
| `fiidii_cash` | MERGES | none |
| `fo_ban` | REPLACES | fixed: merge; a fetched trade date replaces every earlier row for that date (BAN ↔ NO_BAN), other sessions kept |
| `fo_oi` | REPLACES | fixed: merge on `(date, symbol)` |
| `index_events` | REPLACES | fixed: merge on `(event_pdf, index, member_action, symbol)` |
| `index_history` | MERGES | verified; coverage stats now from held rows plus `rows_fetched_this_run` |
| `india_vix` | MERGES | none |
| `insider` | MERGES (`merge_with_existing`) | none |
| `participant_oi` | REPLACES | fixed: merge on `(date, participant)` |
| `pledge` | REPLACES (current full list; shared `--since` flag parsed but ignored) | none — full snapshot by design |
| `corp_actions` | REPLACES (current full list; shared `--since` flag parsed but ignored) | none — full snapshot by design |
| `price_bands` | REPLACES (current full list; shared `--since` flag parsed but ignored) | none — full snapshot by design |
| `fno_symbols` | REPLACES (current full list; shared `--since` flag parsed but ignored) | none — full snapshot by design |
| `ipo_identity` | REPLACES (current full list, old rows optionally retained) | none — full snapshot by design |
| `results_nse` | MERGES (previous + backfill + derived; backfill is resumable) | none |
| `sast` | REPLACES | fixed: merge on `application_no` |
| `shareholding` | REPLACES (rolling `n_quarters` default) | fixed: merge on `(symbol, quarter_end)` |

## Changed lines

- `tools/feeds/index_history.py`: coverage gaps/indices from `held`, added `rows_fetched_this_run` / `rows_held` (104-115).
- `tools/feeds/deals.py`: `_key` at 202; `run()` merge at 256-271; `run_short()` merge at 316-332.
- `tools/feeds/fo_ban.py`: merge on fetched trade dates at 132-143; extra counters at 157.
- `tools/feeds/fo_oi.py`: merge at 212-215; merged coverage/asof at 225-235.
- `tools/feeds/index_events.py`: merge at 216-232.
- `tools/feeds/participant_oi.py`: merge at 144-147; counters at 165.
- `tools/feeds/sast.py`: merge at 126-129; counters at 145-146.
- `tools/feeds/shareholding.py`: merge at 305-309; `_finish(..., fresh_count)` at 314; counters at 333.
- `tools/feeds/test_feeds.py`: merge regression tests at 1497-1711 (one per fixed feed plus `index_history`).
- `tools/feeds/test_feeds_w2.py`: `test_fo_ban_latest_file_only_counts_as_next_session` now freezes `fo_ban.fl.today_ist()` at 2026-11-01 (no `fo_ban` behaviour change).

## Tests

```
python -m pytest -p no:cacheprovider --basetemp design/agent_briefs/_pyt_ds_ixmerge tools/feeds/test_feeds.py -q
135 passed in 10.33s

python -m pytest -p no:cacheprovider --basetemp design/agent_briefs/_pyt_ds_ixmerge_w2 tools/feeds/test_feeds_w2.py -q
40 passed in 3.57s
```

No network fetch, no write to `design/data/feeds/*`, no nightly, no git, no `.env`, no process on ports 8181/4173/5197/5198.
