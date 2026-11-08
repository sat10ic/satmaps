# DS atomic-writes sweep 2026-11-04 — completion

Attribution-ID: attr-satmaps-ds-atomic-sweep-20261104-001

## What changed

- `web/tools/atomic_io.py`: added `write_json_atomic(path, obj, **json_kwargs)` (json.dumps with the caller's exact kwargs → `write_text_atomic`). The replace retry now treats `OSError(22)` (Invalid argument) and the Windows sharing/access errnos as lock errors, not only `PermissionError`; a failed replace+copy raises the same exception subclass with the target path in the message. `replace_with_retry` resolves `attempts`/`delay`/`sleep` at call time so tests can disable the delay.
- `write_json_atomic` defaults to `newline=None`, i.e. the same platform newline translation `json.dump(..., open(path, 'w'))` performed (CRLF on Windows for indented output); `archetypes.write_json` keeps its old explicit LF. `write_text_atomic` keeps LF by default and now returns the real file size.
- Sweep: every direct write whose target is under `web/public/data` now goes through `atomic_io.write_json_atomic` / `write_text_atomic`. Serializer kwargs are unchanged, so build_monitor's compact day file is byte-identical (test below).
- Tests: `web/tools/test_atomic_data_writes.py` — retry on `OSError(22)` and `PermissionError`, persistent lock raises with the path and leaves no `.tmp`, build_monitor day file byte-identity, and a grep guard over every top-level public-data writer.

## Change table (file:line → target → result)

| # | file:line | target | result |
|---|---|---|---|
| 1 | `web/tools/advisor_gemini.py:86` | `web/public/data/advisor.json` | changed |
| 2 | `web/tools/advisor_gemini.py:98` | `web/public/data/advisor.json` | changed |
| 3 | `web/tools/advisor_pi.py:117` | `web/public/data/advisor.json` | changed |
| 4 | `web/tools/advisor_analysis.py:291` (`_write`) | `advisor_analysis_request.json`, `advisor_analysis.json` | changed |
| 5 | `web/tools/archetypes.py:1544` (`write_json`) | `web/public/data/archetypes.json` (default) | changed |
| 6 | `web/tools/barfi_15m.py:122` | `web/public/data/barfi_15m.json` | changed |
| 7 | `web/tools/build_edge.py:442` | `web/public/data/edge.json` (or `EDGE_OUT`) | changed |
| 8 | `web/tools/build_edge.py:444` | `web/public/data/edge_series/<SYM>.json` | changed |
| 9 | `web/tools/build_ep.py:256` | `web/public/data/ep_series/<SYM>.json` | changed |
| 10 | `web/tools/build_ep.py:267` | `web/public/data/ep.json` | changed |
| 11 | `web/tools/build_ipo.py:127` | `web/public/data/ipo_series/<SYM>.json` | changed |
| 12 | `web/tools/build_ipo.py:149` | `web/public/data/ipo.json` | changed |
| 13 | `web/tools/build_ipo.py:151` | `web/public/data/ipo_casebook.json` | changed |
| 14 | `web/tools/build_ipo.py:661` | `web/public/data/ipo.json` (study block; was mkstemp+os.replace) | changed |
| 15 | `web/tools/build_leaders.py:205` | `web/public/data/leaders.json` | changed |
| 16 | `web/tools/build_leaders.py:207` | `web/public/data/leaders_series/<SYM>.json` | changed |
| 17 | `web/tools/build_monitor.py:174` | `web/public/data/monitor_days/<date>.json` | changed (the reported crash) |
| 18 | `web/tools/build_monitor.py:347` | `web/public/data/monitor.json` | changed |
| 19 | `web/tools/build_rts.py:29` | `web/public/data/rts_ohlc.json` | changed |
| 20 | `web/tools/build_setups.py:889` | `web/public/data/setups.json` | changed |
| 21 | `web/tools/chart_review.py:104` | `web/public/data/chart_review.json` | changed |
| 22 | `web/tools/chart_review.py:106` | `web/public/data/chart_review.json` | changed |
| 23 | `web/tools/cluster_radar.py:875` | `web/public/data/cluster_radar.json` | changed |
| 24 | `web/tools/cluster_radar.py:883` | `web/public/data/alerts.json` | changed |
| 25 | `web/tools/edge_stats.py:135` | `web/public/data/edge_stats.json` (was tmp+os.replace, no retry) | changed |
| 26 | `web/tools/event_guard.py:614` (`write_report`) | `web/public/data/event_guard.json` (or `--out`) | changed |
| 27 | `web/tools/jlaw_edges.py:743` | `web/public/data/jlaw_edges.json` (was tmp+os.replace, no retry) | changed |
| 28 | `web/tools/member_history.py:124` | `web/public/data/member_history.json` (was tmp+os.replace, no retry) | changed |
| 29 | `web/tools/readings.py:115` | `web/public/data/readings.json` | changed |
| 30 | `web/tools/snipe_ledger.py:677` | `web/public/data/snipe_ledger_summary.json` | changed |
| 31 | `web/tools/snipe_ledger.py:717` | `web/public/data/setups.json` (ledgerSummary patch) | changed |
| 32 | `web/tools/stamps.py:207` | `web/public/data/<series>/_meta.json` | changed |
| 33 | `web/tools/theme_tells.py:1117` | `web/public/data/theme_tells.json` | changed |
| 34 | `web/tools/tf_read.py:104` | `web/public/data/tf_read.json` | changed |

### Left (documented exceptions)

| file:line | target | reason left |
|---|---|---|
| `archetypes.py:1539` (`save_state`) | `design/data/archetype_state.json` | outside `web/public/data` |
| `bhav_store.py:48` | `web/tools/.bhav_index.json` | scratch cache |
| `bhav_store.py:113,153` | `web/tools/.bhav_wide/meta.json` | scratch memmap metadata |
| `build_clean_visual_previews.py:1813` | `design/previews/*.html` | outside `web/public/data` |
| `build_leaders.py:22` | `web/tools/.leaders_cache.pkl` | scratch pickle cache |
| `build_setups.py:699` | `web/data/focus_log.jsonl` | outside `web/public/data` |
| `check_median.py:67` | `web/audit_20261010/median_replacement/CHECKS.json` | audit artifact |
| `decisions.py:216-219` | `web/public/data/decisions.json` | already tmp + `replace_with_retry` |
| `lanes.py:235-238,243-244` | `design/data/decisions/lanes_ledger.jsonl` | outside `web/public/data` |
| `market_state.py:790-792` | `web/public/data/market_state.json` | already tmp + `replace_with_retry` |
| `market_state_history.py:249-252` | `design/data/market_state/*.json` | outside `web/public/data` |
| `notify.py:477` | `logs/alerts.log` | log file |
| `notify.py:553,614` | `logs/notify_sent.json` | notification state, outside `web/public/data` |
| `refresh_all.py:80` | `web/audit_20261010/freshness/runs.log` | log append |
| `refresh_all.py:513,549` | snapshot archive / `web/.data_snapshot` | snapshot copy, not a data publish |
| `refresh_all.py:569` | restore temp in `web/public/data` then `replace_with_retry` | already atomic |
| `refresh_all.py:652-654` | tmp in `web/public/data` then `replace_with_retry` | already atomic |
| `registry.py:269-271` | `design/data/feature_registry.json` | outside `web/public/data` |
| `snipe_ledger.py:76` (`_write`) | `design/data/snipe_ledger.jsonl` | outside `web/public/data` |
| `teachers/rule_map.py:203-204` | `design/data/.../RULE_IMPLEMENTATION_MAP.md` | outside `web/public/data` |
| `tt_rules.py:88` | `web/tools/.tt_rules_cache.pkl` | scratch pickle cache |
| `visual_self_audit.py:298` | `web/audit_visual_rebuild/visual_audit_report.json` | audit artifact |

Counts: 34 write sites changed in 23 files; 22 direct-write sites left with the reasons above (plus already-atomic writers `companion.py`, `decisions.py`, `group_weights.py`, `lane_ledger.py`, `market_state.py`, `market_state_history.py`, `refresh_all.py`, `stamps.py`, `w4c_common.py`, `w6_common.py` left as-is).

## Tests

New tests (`web/tools/test_atomic_data_writes.py`):

```
......                                                                   [100%]
6 passed in 7.59s
```

Full `web/tools` suite — baseline before editing:

```
-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
1583 passed, 2 skipped, 2 warnings in 524.32s (0:08:44)
```

Full `web/tools` suite — after editing (final):

```
-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
1589 passed, 2 skipped, 2 warnings in 6811.92s (1:53:31)
```

No regression: +6 tests, same 2 skips. One intermediate run failed only `test_zz_real_data_untouched` because a concurrent feed job rewrote `design/data/feeds/feed_registry.json` and `index_history.*` during the run; the clean rerun above passed.

## Incident and repair (disclosed)

While checking imports with a Python one-liner, importing `build_edge`, `build_leaders`, `build_setups` and `build_rts` executed their module-level builders. They rewrote `web/public/data/edge.json`, `leaders.json`, `setups.json`, `rts_ohlc.json` and their series folders, and dropped the `_meta` stamps. Repair:

- Verified the rebuilt content against the pre-existing 16:50 / 16:56 / 17:10 run records in `web/audit_20261010/freshness/runs.log` (TUNE, phase counts, verdict counts, ready/watch/score/FOCUS lists and `ledgerSummary` all match exactly).
- Re-ran `build_rts.py --asof 2026-11-03` (the pre-existing as-of) — same 30 symbols / 0 missing as the 17:11 log.
- Restored the four exact `_meta` blocks (as_of 2026-11-03, built_at 2026-11-04T17:11:51+05:30, run_id 20261103-164629-d4bba5, same sources) that the rollback had left in place.
- No nightly was run; no ports touched; no `.env` read; no git used.

Residual uncertainty: the series files under `edge_series/` and `leaders_series/` were regenerated from the same as-of data and the same deterministic code; their content was not hash-compared against a pre-import copy (none exists). The main JSON payloads were matched to the run logs above.
