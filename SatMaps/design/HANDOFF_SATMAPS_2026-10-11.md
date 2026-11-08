# SatMaps handoff · 11 Oct 2026

Branch: `ipo-ep-rebuild` (not yet merged into `emergent`). Dev server: `http://localhost:5197`. Log: `ACTIVITY_LOG.md`.

## Picked up 17:40 IST (same day)

Items 1, 2 and 4 are done. Screens are at 2026-10-09 (run `20261009-173443-cadf46`). The 12:46 failure was memory: `build_leaders` held the edge universe and the 2 GB bhav tuple cache. The store is now memmaps; the trend-template series is warmed in a child process. Readings run after `build_ep` and before `build_setups`. Kell blocks Ready. Cards show R-to-trigger and the 1.5-day stop cap. KPIL's theme is Civil Construction.

9 Oct plan cards: THERMAX, PETRONET, SYRMA, AVADHSUGAR, MBAPL. Watch next: MMFL, GESHIP, PAISALO, EMIL, APARINDS, HAPPYFORGE, MOTISONS, HATSUN, INTELLECT, BIRLACABLE, STLNETWORK, AEROFLEX. Today and Setups match.

Next is item 3 (nightly task). Do not rerun the 9 Oct refresh unless a later session is due.

## Done this session (commits on ipo-ep-rebuild)

| Commit | What |
|---|---|
| f881604c3 | Market tab rebuilt as a chart-led dashboard (verdict banner, 6 KPI tiles with percentile slider since 2016, 9 linked ECharts panels, names in drawers) modelled on preview 07/07b and markets.ashwinraghavan.com |
| 0b652cddf | One trend-template definition (`web/tools/tt_rules.py`) shared by the Leaders board and the Market tab |
| 1d967b3bf | Bhavcopy fix: one loader (`bhav_store.py`) reads both `sec_bhavdata_full_*` and `cm*bhav` names, which removes the false Apr 2025–Mar 2026 gap; 64 genuinely missing sessions filled from the NSE archive. Coverage is now 2010-06-10 to 2026-10-07 (+8 and 9 Oct downloaded). Market trend template 24.0% on both screens |
| 5974bd39a | Setups tab rebuilt as an 8-panel chart dashboard; all 18 legacy setup types kept; legacy bugs fixed (anchored VWAP, EP filter tags, D2 levels, overwritten sort, 3 rankings merged into 1); unidesk detectors vendored; plain-language explainers on hover plus a "What these setups mean" section |
| 9d348e3c9 | Today and Setups share one selection pipeline (`build_setups.py`); legacy Focus Zone restored in the Today side panel (plan cards plus watch next); Today's duplicate table replaced by a "Leaders by theme" chart; legacy MA-pullback and base-on-base rules ported; focus log plus past-picks score |
| f5832fa94 | "Sitting on stop" rule (price within 0.5 ADR of stop goes to watch next); click fixes on Setups scatter charts |
| 3bc6d9098 | NSE calibration applied: ADR-multiple thresholds, high tight flag at 90% in 8 weeks, momentum bursts a flag only, EP entry on the event day or a delayed pullback, T2T/2%-band/ASM2+/GSM blocked, 5%-band/ASM1/under Rs 5 Cr flagged |
| 84f1beb16 | Panel scroll bug fixed (old preview CSS clipped drawers); scroll check added to `npm run check` |
| 0cca3dd | Freshness pipeline: `refresh_all.py` (holiday calendar, bhavcopy fetch, ordered builds, rollback), `build_today.py`, date stamps plus `check_stamps.py`, `freshness.json`, freshness strip on every screen, stale plan cards greyed out, `run_refresh.ps1` |

Decisions made: Focus cap follows the Market verdict with a floor of 5 cards, ranked by reward:risk; Ready depends on the chart and liquidity only; Rs 5 Cr/day floor; ChartsMaze check skipped.

Studies (docs in `web/audit_20261010/`):
- `setups/SETUPS_PLAN.md`, `setups/TODAY_SETUPS_ALIGN.md`
- `setups/NSE_CALIBRATION.md` (US vs NSE thresholds, evidence since 2016)
- `setups/INDICATORS_REVIEW.md`: of the linked indicators only trend persistence adds an edge (theme level strongest); the Kell high-volume close below trend is a warning; RMV, wedge pop, TI65 and OK A+ were dropped
- `freshness/FRESHNESS_PLAN.md`

## Left to do (in order)

1. **Finish the catch-up to 9 Oct.** The laptop ran out of memory and went offline at about 12:45 IST mid-run. Check the end of `web/audit_20261010/freshness/runs.log`. If the run didn't finish, rerun `python web/tools/refresh_all.py --asof 2026-10-09 --force` (~15 min) with other heavy apps closed, then `python web/tools/check_stamps.py` and `npm run check`. Look for a leftover `web/.data_snapshot` and remove it after a good run.
2. **Wire in the three readings** (code written, NOT committed: `web/tools/readings.py`, `web/src/components/readings/`):
   - In `refresh_all.py`, run `readings.py` after `build_monitor` and before `build_setups`; add `readings.json` to `stamps.FILES`.
   - In `build_setups.py`, score += 2×(tailwind−2.5) + 2×(trend quality−2.5); a Kell warning blocks Ready; anticipation stop cap ≤1.5 ADR plus R-to-trigger on cards.
   - Rerun the refresh, run the checks, take screenshots, commit. KPIL's theme is Civil Construction (the mock was wrong).
3. **Re-enable `SatMaps_Nightly`**: point it at `run_refresh.ps1`, weekdays 18:45 with retries at 19:30 and 21:00, one run at a time. First add the surveillance fetch and the track-record rebuild (from the old `run_nightly.ps1`) to `refresh_all.py`.
4. **Send the 9 Oct plan cards and watch next** from `setups.json`; confirm Today and Setups match.
5. **Data gaps:** no ASM/GSM, BE/BZ or 10%/20% band data yet, so those blocks can't fire; no intraday data for the EP opening-range entry; the Flow, Record and Compare tabs still use 4 frozen 18 Sep files.
6. **Not started:** the trade-level, regime-aware backtest in R (`analytics_research/BACKTEST_PLAN.md`); the Setups backtest panel shows PENDING. Also open: move the Leaders board's per-stock checks fully onto the complete history (only checked partially); test Map theme panel scrolling; untrack `setups/nse_calib/calib.py`; gitignore the `.tt_market_*.pkl` cache.
7. **Merge** `ipo-ep-rebuild` into `emergent` after review.
8. **Parked:** relaunch the V2-S1 cloud agent if the plan ever includes cloud agents.
