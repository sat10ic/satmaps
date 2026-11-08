# R3 chop study: cloud file manifest

Scope: `SatMaps/tools/research/alpha/` study entry points (`studies_chop.run`, `--r3c --year`, `r3c.py`, `r3d_axes.py`, `sim.py`, `data.py`, `panel.py`, `portfolio.py`, `controls.py`), their import closure, and the data they read. Generated from a static AST scan plus file resolution on disk. Nothing in the repository was modified and the staging script was not run.

## 1. Summary

| item | count | MB |
|---|---:|---:|
| INPUT data files | 75 | 1398.88 |
| of which feature panel `panel-YYYY.parquet` + `panel_meta.json` | 18 | 1136.7 (+ meta) |
| of which chartforge daily bars | 17 | 178.6 |
| of which chartforge index bars | 15 | 6.0 |
| other data (JSON/JSONL/CSV/parquet) | 26 | 77.52 |
| INPUT code files (import closure + tests + `tools/testlab/polykit/__init__.py`) | 49 | 1.242 |
| `tools/research/alpha/` tree copied by the staging script, without `__pycache__` (superset of the closure; the closure's alpha files are a subset) | 25 | see script |

Total INPUT data = **1398.88 MB** (about 1.4 GB, almost all of it the 17 panel parquet files). Panels are needed for the full `run()` (`load_panel()` with no year) and for `--r3c --year` (`load_panel(year)` for one year, plus `panel_meta.json` only in `run()`).

**Layout constraint.** Loaders derive `REPO = dirname(SatMaps)` (`data.py:21`, `studies_chop.py:32`). Three inputs live OUTSIDE `SatMaps/` at the koreanguy root: `chartforge/data/daily/*`, `EQUITY_L.csv`, `SME_EQUITY_L.csv`, `NSE_ETF_list.csv`. The cloud tree must mirror `koreanguy/` (`SatMaps/` plus those files at the same level), or the chartforge location must be set with `ALPHA_CHARTFORGE_DAILY`. The three master CSVs have no override.

## 2. Largest 10 INPUT data files

| # | file | MB |
|---:|---|---:|
| 1 | `SatMaps/design/data/alpha_cache/panel/panel-2025.parquet` | 96.705 |
| 2 | `SatMaps/design/data/alpha_cache/panel/panel-2026.parquet` | 91.900 |
| 3 | `SatMaps/design/data/alpha_cache/panel/panel-2024.parquet` | 91.137 |
| 4 | `SatMaps/design/data/alpha_cache/panel/panel-2023.parquet` | 83.007 |
| 5 | `SatMaps/design/data/alpha_cache/panel/panel-2022.parquet` | 79.701 |
| 6 | `SatMaps/design/data/alpha_cache/panel/panel-2021.parquet` | 72.149 |
| 7 | `SatMaps/design/data/alpha_cache/panel/panel-2020.parquet` | 66.074 |
| 8 | `SatMaps/design/data/alpha_cache/panel/panel-2018.parquet` | 64.912 |
| 9 | `SatMaps/design/data/alpha_cache/panel/panel-2017.parquet` | 63.615 |
| 10 | `SatMaps/design/data/alpha_cache/panel/panel-2019.parquet` | 62.764 |

Top 15 across data and code: `panel-2025.parquet` 96.7, `panel-2026.parquet` 91.9, `panel-2024.parquet` 91.1, `panel-2023.parquet` 83.0, `panel-2022.parquet` 79.7, `panel-2021.parquet` 72.1, `panel-2020.parquet` 66.1, `panel-2018.parquet` 64.9, `panel-2017.parquet` 63.6, `panel-2019.parquet` 62.8, `panel-2016.parquet` 60.9, `panel-2015.parquet` 58.4, `panel-2012.parquet` 58.2, `panel-2014.parquet` 57.3, `panel-2013.parquet` 54.1

## 3. INPUT data (read on the study path)

### 3a. Panel cache (`design/data/alpha_cache/panel/`), 17 parquet + meta
Read by `panel.load_panel` (`panel.py:348-355`); `panel_meta.json` read in `run()` (`studies_chop.py:1881`). Written by `panel.build_panel`, which is NOT part of the study path.

| path (koreanguy-relative) | MB | mtime | why it is read (file:line) |
|---|---:|---|---|
| `SatMaps/design/data/alpha_cache/panel/panel-2010.parquet` | 23.128 | 2026-11-05 01:26 | feature panel per year; load_panel (panel.py:349-355); r3c.run_year reads one year (r3c.py:275) |
| `SatMaps/design/data/alpha_cache/panel/panel-2011.parquet` | 52.709 | 2026-11-05 01:26 | feature panel per year; load_panel (panel.py:349-355); r3c.run_year reads one year (r3c.py:275) |
| `SatMaps/design/data/alpha_cache/panel/panel-2012.parquet` | 58.193 | 2026-11-05 01:26 | feature panel per year; load_panel (panel.py:349-355); r3c.run_year reads one year (r3c.py:275) |
| `SatMaps/design/data/alpha_cache/panel/panel-2013.parquet` | 54.149 | 2026-11-05 01:26 | feature panel per year; load_panel (panel.py:349-355); r3c.run_year reads one year (r3c.py:275) |
| `SatMaps/design/data/alpha_cache/panel/panel-2014.parquet` | 57.314 | 2026-11-05 01:26 | feature panel per year; load_panel (panel.py:349-355); r3c.run_year reads one year (r3c.py:275) |
| `SatMaps/design/data/alpha_cache/panel/panel-2015.parquet` | 58.414 | 2026-11-05 01:26 | feature panel per year; load_panel (panel.py:349-355); r3c.run_year reads one year (r3c.py:275) |
| `SatMaps/design/data/alpha_cache/panel/panel-2016.parquet` | 60.850 | 2026-11-05 01:26 | feature panel per year; load_panel (panel.py:349-355); r3c.run_year reads one year (r3c.py:275) |
| `SatMaps/design/data/alpha_cache/panel/panel-2017.parquet` | 63.615 | 2026-11-05 01:26 | feature panel per year; load_panel (panel.py:349-355); r3c.run_year reads one year (r3c.py:275) |
| `SatMaps/design/data/alpha_cache/panel/panel-2018.parquet` | 64.912 | 2026-11-05 01:26 | feature panel per year; load_panel (panel.py:349-355); r3c.run_year reads one year (r3c.py:275) |
| `SatMaps/design/data/alpha_cache/panel/panel-2019.parquet` | 62.764 | 2026-11-05 01:27 | feature panel per year; load_panel (panel.py:349-355); r3c.run_year reads one year (r3c.py:275) |
| `SatMaps/design/data/alpha_cache/panel/panel-2020.parquet` | 66.074 | 2026-11-05 01:27 | feature panel per year; load_panel (panel.py:349-355); r3c.run_year reads one year (r3c.py:275) |
| `SatMaps/design/data/alpha_cache/panel/panel-2021.parquet` | 72.149 | 2026-11-05 01:27 | feature panel per year; load_panel (panel.py:349-355); r3c.run_year reads one year (r3c.py:275) |
| `SatMaps/design/data/alpha_cache/panel/panel-2022.parquet` | 79.701 | 2026-11-05 01:27 | feature panel per year; load_panel (panel.py:349-355); r3c.run_year reads one year (r3c.py:275) |
| `SatMaps/design/data/alpha_cache/panel/panel-2023.parquet` | 83.007 | 2026-11-05 01:27 | feature panel per year; load_panel (panel.py:349-355); r3c.run_year reads one year (r3c.py:275) |
| `SatMaps/design/data/alpha_cache/panel/panel-2024.parquet` | 91.137 | 2026-11-05 01:27 | feature panel per year; load_panel (panel.py:349-355); r3c.run_year reads one year (r3c.py:275) |
| `SatMaps/design/data/alpha_cache/panel/panel-2025.parquet` | 96.705 | 2026-11-05 01:27 | feature panel per year; load_panel (panel.py:349-355); r3c.run_year reads one year (r3c.py:275) |
| `SatMaps/design/data/alpha_cache/panel/panel-2026.parquet` | 91.900 | 2026-11-05 01:27 | feature panel per year; load_panel (panel.py:349-355); r3c.run_year reads one year (r3c.py:275) |
| `SatMaps/design/data/alpha_cache/panel/panel_meta.json` | 0.003 | 2026-11-05 01:27 | panel metadata embedded in run() output (studies_chop.py:1881) |

### 3b. chartforge daily bars (OUTSIDE SatMaps, at `koreanguy/chartforge/data/daily/`)
`data.read_years` / `available_years` (`data.py:37-57`). Backup `daily-2026.parquet.bak-20261005` is NOT matched and NOT copied.

| path (koreanguy-relative) | MB | mtime | why it is read (file:line) |
|---|---:|---|---|
| `chartforge/data/daily/daily-2010.parquet` | 4.370 | 2026-10-17 12:40 | primary daily bars read by read_years / available_years (data.py:26,37,42-45,57) |
| `chartforge/data/daily/daily-2011.parquet` | 7.124 | 2026-10-17 12:40 | primary daily bars read by read_years / available_years (data.py:26,37,42-45,57) |
| `chartforge/data/daily/daily-2012.parquet` | 7.326 | 2026-10-17 12:40 | primary daily bars read by read_years / available_years (data.py:26,37,42-45,57) |
| `chartforge/data/daily/daily-2013.parquet` | 6.855 | 2026-10-17 12:40 | primary daily bars read by read_years / available_years (data.py:26,37,42-45,57) |
| `chartforge/data/daily/daily-2014.parquet` | 7.384 | 2026-10-17 12:40 | primary daily bars read by read_years / available_years (data.py:26,37,42-45,57) |
| `chartforge/data/daily/daily-2015.parquet` | 7.533 | 2026-10-17 12:41 | primary daily bars read by read_years / available_years (data.py:26,37,42-45,57) |
| `chartforge/data/daily/daily-2016.parquet` | 7.799 | 2026-10-17 12:41 | primary daily bars read by read_years / available_years (data.py:26,37,42-45,57) |
| `chartforge/data/daily/daily-2017.parquet` | 8.415 | 2026-10-17 12:41 | primary daily bars read by read_years / available_years (data.py:26,37,42-45,57) |
| `chartforge/data/daily/daily-2018.parquet` | 8.647 | 2026-10-17 12:41 | primary daily bars read by read_years / available_years (data.py:26,37,42-45,57) |
| `chartforge/data/daily/daily-2019.parquet` | 8.472 | 2026-10-17 12:42 | primary daily bars read by read_years / available_years (data.py:26,37,42-45,57) |
| `chartforge/data/daily/daily-2020.parquet` | 8.853 | 2026-10-17 12:42 | primary daily bars read by read_years / available_years (data.py:26,37,42-45,57) |
| `chartforge/data/daily/daily-2021.parquet` | 11.704 | 2026-10-17 12:42 | primary daily bars read by read_years / available_years (data.py:26,37,42-45,57) |
| `chartforge/data/daily/daily-2022.parquet` | 13.541 | 2026-10-27 18:47 | primary daily bars read by read_years / available_years (data.py:26,37,42-45,57) |
| `chartforge/data/daily/daily-2023.parquet` | 14.833 | 2026-10-17 12:43 | primary daily bars read by read_years / available_years (data.py:26,37,42-45,57) |
| `chartforge/data/daily/daily-2024.parquet` | 17.547 | 2026-10-17 12:44 | primary daily bars read by read_years / available_years (data.py:26,37,42-45,57) |
| `chartforge/data/daily/daily-2025.parquet` | 19.956 | 2026-10-17 12:44 | primary daily bars read by read_years / available_years (data.py:26,37,42-45,57) |
| `chartforge/data/daily/daily-2026.parquet` | 18.254 | 2026-11-07 18:28 | primary daily bars read by read_years / available_years (data.py:26,37,42-45,57) |

Index bars (`data.load_index_series`, `data.py:137-146`, glob `index-*.parquet`):

| path (koreanguy-relative) | MB | mtime | why it is read (file:line) |
|---|---:|---|---|
| `chartforge/data/daily/index-2012.parquet` | 0.144 | 2026-10-05 18:02 | index bars read by load_index_series (data.py:137-146); only index-YYYY.parquet, not index-universe.json |
| `chartforge/data/daily/index-2013.parquet` | 0.178 | 2026-10-05 18:02 | index bars read by load_index_series (data.py:137-146); only index-YYYY.parquet, not index-universe.json |
| `chartforge/data/daily/index-2014.parquet` | 0.211 | 2026-10-05 18:02 | index bars read by load_index_series (data.py:137-146); only index-YYYY.parquet, not index-universe.json |
| `chartforge/data/daily/index-2015.parquet` | 0.231 | 2026-10-05 18:02 | index bars read by load_index_series (data.py:137-146); only index-YYYY.parquet, not index-universe.json |
| `chartforge/data/daily/index-2016.parquet` | 0.303 | 2026-10-05 18:02 | index bars read by load_index_series (data.py:137-146); only index-YYYY.parquet, not index-universe.json |
| `chartforge/data/daily/index-2017.parquet` | 0.329 | 2026-10-05 18:02 | index bars read by load_index_series (data.py:137-146); only index-YYYY.parquet, not index-universe.json |
| `chartforge/data/daily/index-2018.parquet` | 0.352 | 2026-10-05 18:02 | index bars read by load_index_series (data.py:137-146); only index-YYYY.parquet, not index-universe.json |
| `chartforge/data/daily/index-2019.parquet` | 0.374 | 2026-10-05 18:02 | index bars read by load_index_series (data.py:137-146); only index-YYYY.parquet, not index-universe.json |
| `chartforge/data/daily/index-2020.parquet` | 0.411 | 2026-10-05 18:02 | index bars read by load_index_series (data.py:137-146); only index-YYYY.parquet, not index-universe.json |
| `chartforge/data/daily/index-2021.parquet` | 0.427 | 2026-10-05 18:02 | index bars read by load_index_series (data.py:137-146); only index-YYYY.parquet, not index-universe.json |
| `chartforge/data/daily/index-2022.parquet` | 0.489 | 2026-10-05 18:02 | index bars read by load_index_series (data.py:137-146); only index-YYYY.parquet, not index-universe.json |
| `chartforge/data/daily/index-2023.parquet` | 0.517 | 2026-10-05 18:02 | index bars read by load_index_series (data.py:137-146); only index-YYYY.parquet, not index-universe.json |
| `chartforge/data/daily/index-2024.parquet` | 0.601 | 2026-10-05 18:02 | index bars read by load_index_series (data.py:137-146); only index-YYYY.parquet, not index-universe.json |
| `chartforge/data/daily/index-2025.parquet` | 0.704 | 2026-10-05 18:02 | index bars read by load_index_series (data.py:137-146); only index-YYYY.parquet, not index-universe.json |
| `chartforge/data/daily/index-2026.parquet` | 0.756 | 2026-11-07 18:28 | index bars read by load_index_series (data.py:137-146); only index-YYYY.parquet, not index-universe.json |

### 3c. Other data files

| path (koreanguy-relative) | MB | mtime | why it is read (file:line) |
|---|---:|---|---|
| `EQUITY_L.csv` | 0.183 | 2026-09-15 16:18 | NSE master list for IPO map (studies_chop.py:378) |
| `SME_EQUITY_L.csv` | 0.040 | 2026-09-15 18:16 | NSE SME master list (studies_chop.py:379) |
| `NSE_ETF_list.csv` | 0.037 | 2026-09-15 21:01 | ETF universe via cluster_radar.ETF_CSV (cluster_radar.py:33, data.py:203), regime.py:34 |
| `SatMaps/design/data/alpha_cache/chop_variants_prereg_2026-11-04.json` | 0.008 | 2026-11-05 03:24 | pre-registered variant list, load_variants (studies_chop.py:46,1601) |
| `SatMaps/design/data/alpha_cache/panel/panel_meta.json` | 0.003 | 2026-11-05 01:27 | panel metadata embedded in run() output (studies_chop.py:1881) |
| `SatMaps/design/data/diagnostics/r3c_prereg_2026-11-08.json` | 0.018 | 2026-11-08 04:49 | R3c pre-registration: load_variants (r3c.py:18,33-35); phaseD (r3d_axes.py:365) |
| `SatMaps/design/data/diagnostics/r3_bug_repro_2026-11-07.json` | 0.584 | 2026-11-07 19:01 | read by load_r3fix into run() output (studies_chop.py:52,1433) |
| `SatMaps/design/data/diagnostics/r3_2022_before_after_2026-11-07.json` | 0.008 | 2026-11-07 23:41 | read by load_r3fix into run() output (studies_chop.py:53,1433) |
| `SatMaps/design/data/ipo_identity.parquet` | 0.040 | 2026-11-07 18:44 | IPO identity map (studies_chop.py:381; r3c.py:276) |
| `SatMaps/design/data/market_state_history_asof.jsonl` | 1.398 | 2026-11-05 00:29 | regime / calendar router: load_calendar (studies_chop.py:292), data.load_regimes (data.py:210) |
| `SatMaps/design/data/breadth_regime_history.jsonl` | 1.759 | 2026-11-04 23:11 | breadth regime history in load_calendar (studies_chop.py:297) |
| `SatMaps/design/data/pe_forward_candidates.json` | 0.088 | 2026-11-05 06:26 | READ AND REWRITTEN by append_forward at end of run() (studies_chop.py:2365,2382-2385) |
| `SatMaps/design/data/macro_history/DGS10.csv` | 0.070 | 2026-11-07 23:44 | US10Y macro series (studies_chop.py:600-604); silently skipped if absent |
| `SatMaps/design/data/macro_history/DCOILBRENTEU.csv` | 0.075 | 2026-11-07 23:44 | Brent macro series (studies_chop.py:600-604) |
| `SatMaps/design/data/macro_history/DEXINUS.csv` | 0.082 | 2026-11-07 23:44 | USDINR macro series (studies_chop.py:600-604) |
| `SatMaps/design/data/feeds/index_history.jsonl` | 5.685 | 2026-11-07 18:39 | index history: load_index_history (studies_chop.py:327), r3d_axes (r3d_axes.py:233), factors.py:14 |
| `SatMaps/design/data/feeds/india_vix.jsonl` | 0.275 | 2026-11-07 18:39 | VIX series (studies_chop.py:566); silently empty if absent |
| `SatMaps/design/data/feeds/fiidii_cash.jsonl` | 0.003 | 2026-11-08 07:03 | FII/DII cash via load_flow (studies_chop.py:454) |
| `SatMaps/design/data/feeds/deals.jsonl` | 11.746 | 2026-11-07 18:39 | bulk/block deals via load_flow (studies_chop.py:452) |
| `SatMaps/design/data/feeds/shareholding.jsonl` | 5.212 | 2026-10-31 23:04 | shareholding via load_flow (studies_chop.py:453) |
| `SatMaps/design/data/feeds/participant_oi.jsonl` | 13.814 | 2026-11-08 10:56 | participant OI via load_flow (studies_chop.py:455) |
| `SatMaps/design/data/feeds/results_backfill.jsonl` | 31.321 | 2026-10-31 20:07 | results reaction days: data.load_results_days (data.py:158); kalman.py:49 path |
| `SatMaps/design/data/feeds/price_bands.jsonl` | 1.326 | 2026-11-07 18:38 | circuit price bands read by sim.py (sim.py:21) |
| `SatMaps/design/data/feeds/fno_symbols_2026-11-05.json` | 0.003 | 2026-11-05 00:35 | F&O symbol list: first existing of 2026-11-05 then 2026-11-04 (studies_chop.py:1044-1048); only 11-05 exists on disk and is selected |
| `SatMaps/web/public/data/today_slice.json` | 3.741 | 2026-11-07 19:38 | sector map: data.load_sector_map (data.py:185); silently empty map if absent |
| `SatMaps/tools/testlab/polykit/factors.py` | 0.002 | 2026-11-01 15:57 | imported by residual_alpha (studies_chop.py:2131); reads index_history via this module |

## 4. INPUT code (copied as files, Python imports)

Closure of the entry points, module-level plus lazy (function-scope) imports. 49 files:

- `SatMaps/tools/testlab/polykit/__init__.py` (0.0017 MB)
- `SatMaps/tools/research/alpha/__init__.py` (0.0000 MB)
- `SatMaps/tools/research/alpha/chop_report.py` (0.0255 MB)
- `SatMaps/tools/research/alpha/controls.py` (0.0029 MB)
- `SatMaps/tools/research/alpha/data.py` (0.0146 MB)
- `SatMaps/tools/research/alpha/panel.py` (0.0166 MB)
- `SatMaps/tools/research/alpha/portfolio.py` (0.0120 MB)
- `SatMaps/tools/research/alpha/r3c.py` (0.0164 MB)
- `SatMaps/tools/research/alpha/r3d_axes.py` (0.0204 MB)
- `SatMaps/tools/research/alpha/sim.py` (0.0318 MB)
- `SatMaps/tools/research/alpha/studies_chop.py` (0.1195 MB)
- `SatMaps/tools/research/alpha/tests/conftest.py` (0.0010 MB)
- `SatMaps/tools/research/alpha/tests/run_r3d_checks.py` (0.0052 MB)
- `SatMaps/tools/research/alpha/tests/test_controls.py` (0.0012 MB)
- `SatMaps/tools/research/alpha/tests/test_panel.py` (0.0028 MB)
- `SatMaps/tools/research/alpha/tests/test_portfolio.py` (0.0031 MB)
- `SatMaps/tools/research/alpha/tests/test_r3c_exits.py` (0.0082 MB)
- `SatMaps/tools/research/alpha/tests/test_r3d_axes.py` (0.0132 MB)
- `SatMaps/tools/research/alpha/tests/test_r3fix.py` (0.0072 MB)
- `SatMaps/tools/research/alpha/tests/test_sim.py` (0.0051 MB)
- `SatMaps/tools/testlab/polykit/factors.py` (0.0021 MB)
- `SatMaps/web/tools/adr.py` (0.0076 MB)
- `SatMaps/web/tools/archetypes.py` (0.1265 MB)
- `SatMaps/web/tools/atomic_io.py` (0.0059 MB)
- `SatMaps/web/tools/auction.py` (0.0044 MB)
- `SatMaps/web/tools/bhav_store.py` (0.0116 MB)
- `SatMaps/web/tools/cluster_radar.py` (0.0550 MB)
- `SatMaps/web/tools/copilot.py` (0.0953 MB)
- `SatMaps/web/tools/event_guard.py` (0.0257 MB)
- `SatMaps/web/tools/footprint.py` (0.0494 MB)
- `SatMaps/web/tools/footprint_build.py` (0.0120 MB)
- `SatMaps/web/tools/guardrails.py` (0.0134 MB)
- `SatMaps/web/tools/jlaw_edges.py` (0.0377 MB)
- `SatMaps/web/tools/kalman.py` (0.0183 MB)
- `SatMaps/web/tools/market_state.py` (0.0429 MB)
- `SatMaps/web/tools/notify.py` (0.0342 MB)
- `SatMaps/web/tools/pe_survival.py` (0.0433 MB)
- `SatMaps/web/tools/positions.py` (0.0322 MB)
- `SatMaps/web/tools/regime.py` (0.0183 MB)
- `SatMaps/web/tools/registry.py` (0.0357 MB)
- `SatMaps/web/tools/risk_limits.py` (0.0197 MB)
- `SatMaps/web/tools/risk_profile.py` (0.0192 MB)
- `SatMaps/web/tools/rs_quality.py` (0.0153 MB)
- `SatMaps/web/tools/snipe_ledger.py` (0.0441 MB)
- `SatMaps/web/tools/snipes.py` (0.0614 MB)
- `SatMaps/web/tools/stamps.py` (0.0201 MB)
- `SatMaps/web/tools/theme_tells.py` (0.0671 MB)
- `SatMaps/web/tools/w4c_common.py` (0.0046 MB)
- `SatMaps/web/tools/w6_common.py` (0.0111 MB)

Lazy-only imports (function scope, not executed at import time) are included anyway, because the study calls them: `r3c._ema` imports `market_state` with no try/except (`r3c.py:43`), so `market_state` -> `regime` is on the hard path; `sim.py:594` (`import kalman`), `studies_chop.py:712,1039,1608,2131` are try/except-wrapped and FAIL SILENTLY if the module is missing (see section 8).

Excluded from code copy: `__pycache__/` (per spec) and `tools/research/alpha/*` not on the study path (`grid.py`, `smoke.py`, `build_panel.py`, `r3fix_repro.py`, `r3fix_2022_verify.py`, `r3fix_gated_rerun.py`, `chop_report.py` is included because it is lazily imported). The staging script still copies the whole `tools/research/alpha/` tree, per spec.

## 5. Excluded (written by the run, or not on the R3 path)

| path | why not copied |
|---|---|
| `design/data/diagnostics/r3_year_ckpt/<year>.pkl` | resume checkpoint written by _ckpt_save (studies_chop.py:1687); absent = recompute |
| `design/data/diagnostics/chop_edge_studies_2026-11-04.json` | OUTPUT of run() (studies_chop.py:1900); read only by --report-only (2415) |
| `design/research/CHOP_EDGE_STUDIES_2026-11-04.md` | OUTPUT report (studies_chop.py:49,2389) |
| `design/data/diagnostics/r3c_<year>_2026-11-08.json` | OUTPUT of run_year (r3c.py:318) |
| `design/data/macro_history/india_vix_nse.json, fiidii_nse.json, participant_oi_nse.json, manifest_2026-11-04.json` | written by backfill_macro (studies_chop.py:542-558), read only by that flag |
| `design/data/feeds/fno_symbols_2026-11-04.json` | fallback never reached because the 11-05 file exists |
| `web/tools/nse_holidays.json` | read only by market_state live-state path (market_state.py:80,426) not called by R3 |
| `chartforge/data/daily/daily-2026.parquet.bak-20261005, index-*.bak-*` | backup files, not matched by any loader glob |
| `data/bhavcopy/**` | bhav_store path (bhav_store.py:10); reached only from regime.load_frames (regime.py:325-341), i.e. market_state live path |
| `design/data/feeds/ep_earnings_merged.jsonl, announcements.jsonl, positions/*, .env` | read only by lazy live-path modules (copilot, notify, positions, event_guard), not by R3 |

### Outputs written by the study (not inputs)
- `design/data/diagnostics/chop_edge_studies_2026-11-04.json` (`studies_chop.py:1900`)
- `design/research/CHOP_EDGE_STUDIES_2026-11-04.md` (`studies_chop.py:2389`, `chop_report.write_report`)
- `design/data/diagnostics/r3c_<year>_2026-11-08.json` (`r3c.py:318`)
- `design/data/diagnostics/r3_year_ckpt/<year>.pkl` (`studies_chop.py:1687`)
- `design/data/pe_forward_candidates.json` is READ at `studies_chop.py:2365` and REWRITTEN via `.tmp` + `os.replace` at `2382-2385`. It is in the INPUT list because the read happens first. It is copied, and the cloud copy will be modified by the run.
- `MACRO_DIR/manifest_2026-11-04.json` is written only by `backfill_macro`.

## 6. Third-party packages (versions observed on this laptop)

Interpreter at `C:/Users/satta/AppData/Local/Programs/Python/Python314/python.exe` reports **Python 3.12.10** (folder name says 314; re-check before pinning a cloud interpreter).

| package | import sites (closure) | installed |
|---|---|---|
| numpy | most modules | 2.5.4 |
| pandas | data, panel, studies_chop, r3c, r3d_axes, controls, grid | 3.0.1 |
| pyarrow | `studies_chop.py:28` (`pq`), pandas parquet engine | 25.0.1 |
| scipy | `studies_chop.py:2208` (`spearmanr`, function scope) | 1.17.1 |
| scikit-learn (`sklearn`) | `studies_chop.py:2274-2278` (function scope) | 1.9.0 |
| pytest | tests only | 9.0.2 |
| psutil | `r3fix_gated_rerun.py:11` only, NOT on the study path | 7.2.2 |
| statsmodels, arch | not imported by any file in the closure | not installed |

`requirements.txt` written by the staging script pins numpy, pandas, pyarrow, scipy, scikit-learn, pytest. `psutil` is listed as a comment.

Stdlib only otherwise: `urllib.request` is used only by `backfill_macro` (`studies_chop.py:527-537`), not by the run.

## 7. Hard-coded absolute paths (must become relative or env-driven on the cloud)

Under `tools/research/alpha/`:
- `tools/research/alpha/r3fix_gated_rerun.py:14` `PYTHON = "C:/Users/satta/AppData/Local/Programs/Python/Python314/python.exe"`
- `tools/research/alpha/r3fix_gated_rerun.py:15` `POWERSHELL = "C:/Windows/System32/WindowsPowerShell/v1.0/powershell.exe"`

Not in `tools/research/alpha/`, but on the study closure:
- `web/tools/bhav_store.py:10` `BHAV = os.environ.get('BHAV', 'C:/Users/satta/Downloads/koreanguy/data/bhavcopy')` (line 1 is the same path in a docstring). Reached only through `regime.load_frames` -> `bhav_store`, i.e. the market_state live path. Not on R3's call path as far as I could trace, but it becomes a hard `C:/` default the moment anything calls it. Fix by setting `BHAV` on the cloud or making it repo-relative.

Searches for `koreanguy`, `satta`, `C:\\Users` in `tools/research/alpha/**` returned only the two `r3fix_gated_rerun.py` lines. Relative `..` paths in `data.py`, `studies_chop.py`, `r3c.py`, `sim.py` are computed from `__file__` and are fine, except that the repo-root files need the koreanguy layout (section 1).

## 8. Silent-fallback risks (what a missing file does)

- `studies_chop._read_jsonl` (`studies_chop.py:437-447`): missing file returns `[]`, bad JSON lines skipped silently. Affects `deals`, `shareholding`, `fiidii_cash`, `participant_oi`.
- `studies_chop.load_macro_inputs` (`:600-611`): missing macro CSV is skipped with `pass`.
- `studies_chop.load_macro_inputs` (`:566`): missing `india_vix.jsonl` gives `coverage.vix = None`.
- `studies_chop.build_ipo_map` (`:381-382`): missing `ipo_identity.parquet` silently drops the identity map.
- `data.load_sector_map` (`data.py:184-190`): missing `today_slice.json` gives an empty sector map (`UNKNOWN` sectors).
- `data.load_etf_symbols` (`data.py:201-206`) and `cluster_radar.load_etfs` (`cluster_radar.py:137-141`): missing `NSE_ETF_list.csv` gives an empty ETF set. Note `load_etfs` returns on `OSError`, so this is silent.
- `studies_chop.py:1044-1048`: F&O list takes `2026-11-05` first. Only that file exists, so `11-04` is never used.
- `sim.py:585-607`: Kalman trail is `try/except Exception: cached = {}`. If `kalman` fails to import, kalman exits are silently disabled, with no error.
- `studies_chop.py:712,1039,1608,2131`: `market_state`, `snipe_ledger.penalty_band`, `adr`, `factors` are all wrapped in try/except. Any failure becomes None or NaN.
- `studies_chop.py:2131 residual_alpha` imports `tools.testlab.polykit.factors`. `tools/testlab/__init__.py` does not exist. This works as a namespace package, but `tools/testlab/polykit/__init__.py` is required and is included.

Recommendation: before trusting cloud numbers, diff a cloud run's `coverage` and `r3fix` blocks against this laptop's `chop_edge_studies_2026-11-04.json`.

## 9. Loaders not fully resolved

- `snipe_ledger.penalty_band`, `tier_costs`, `liquidity_tier_cr`: only file-level grep was done. Their bodies were not read. Their module-level file I/O is limited to a ledger reader (`snipe_ledger.py:60-76`) and a CLI path (`:713-734`). Assumed pure. Unverified.
- `studies_chop._ckpt_load` (`:1705`): assumed to return None when the checkpoint is absent. Unverified.
- `cluster_radar` and `bhav_store` lazy functions were not traced beyond the first read site. They are not on the R3 path by the call grep.
- `market_state` live-state functions (`market_state.py:378-426`, `:391` `RG.load_frames`) are not called by R3. Their inputs (`ep_earnings_merged.jsonl`, `results_backfill.jsonl`, `today_slice.json`, `web/tools/nse_holidays.json`) are excluded or covered above.

## 10. Risks

- Largest risk: the cloud copy silently degrades when a file is missing (section 8). Run a diff against the laptop's output before using results.
- Tests: `tests/run_r3d_checks.py` imports `ctypes.wintypes`, which is Windows-specific. Unverified on Linux. `tests/test_r3c_exits.py:200` calls `sc.main(["--r3c","--year","2022"])` against the real data, so the tests need the full data set.
- Sizes are from the laptop at 2026-11-08. The `_bak` files and `design/data/feeds` are still being written by the running study.
