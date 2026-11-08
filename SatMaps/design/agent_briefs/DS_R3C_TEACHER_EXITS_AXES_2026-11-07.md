# Brief R3c: teacher exit arms and graded axes recovered from the plaintext manuals (runs AFTER the R3 fix/rerun lands)

Repo `C:/Users/satta/Downloads/koreanguy/SatMaps`. Python `C:/Users/satta/AppData/Local/Programs/Python/Python314/python.exe`; pytest `-p no:cacheprovider --basetemp design/agent_briefs/_pyt_ds_r3c`. RAM: keep under 3 GB, one year at a time. Do not start while another `studies_chop.py` process is running (check `tasklist`).

Read first: `design/agent_briefs/DS_R3_CHOP_STUDIES_2026-11-04.md` and `DS_R3_FIX_RERUN_2026-11-07.md` (binding), the accepted R3 outputs, `design/research/POLYDOC_V2_AUTHOR_REPLY2_RECONCILED_2026-11-07.md` (§2 table: which rule, which ledger id), the teacher ledgers `design/research/teachers/{chhirag,umang,sakata,manas,price_behaviour}_rules.md`. Every rule below is cited there; quote the ledger id in the trial log.

## Add to the R3 grid (pre-register before running; ≤ 12 new variants)
**Exit arms (on the accepted A1/A2/A3/A5 entries, same stops):**
- X-MANAS: trail on a 20-MA close (10-MA when the move is vertical: ≥ 3 ADR above the 20-MA), with an emergency stop under the prior swing low that overrides a single close below the MA.
- X-SAKATA de-risk: at +mR sell x = 1/(m+1) (50% at +1R, 33% at +2R, 25% at +3R, 20% at +4R), hold the original stop on the rest, then 20-MA close.
- X-CHHIRAG 4R: 25% trim at +4R, original stop held, rest on a 10-EMA close.
- Report the three against X-LUK, the rule of thirds and the doc chop-harvest already in the grid: payoff, top-5% share, MAE, drawdown per episode.

**Graded axes (continuous, never gates), stamped on every row:**
- Umang stock-nature quartet: `pct_closes_above_20ema_250d`, `count_10pct_thrust_days_250d`, `failed_pivot_cuts_in_base`, `tightness_duration_bin` (inverted-U test: lift by tightness-duration bin).
- Umang base context: `base_vs_prior_weekly_base` ∈ {UP_BASE, DOWN_BASE_REPAIRING, DOWN_BASE_HIGH_SUPPLY}, `current_base_duration / prior_base_duration`.
- Umang MBI: `MBI_20_ratio`, `MBI_50_ratio`, `burst_4_5R_ratio`, `warning_day` (3 of 6 columns red) — reuse `market_state.py` where these exist; add the missing ones as-of.
- Chhirag pocket-pivot split: `pp_kind` ∈ {FIRST (10/20/50 MAs converging out of a base), CONTINUATION (pullback to rising separated 10/20)}; `upward_wedge_penalty` = 5-day slope of (close − EMA20) before the trigger bar.
- Sakata: `tandem_low_range` (two consecutive bars with range < ATR10 and 5-day tightness < 5%), `landry_pct` (share of universe with ADX14 ≥ 30 and +DI > −DI) as an L3 axis.
- Chhirag IPO addendum (A5 rows only): `time_compression_risk` = recovery_from_low_sessions / base_depth_pct with `right_side_tight_sessions`; `crowding_context` from `ofs_pct` and `subscription_total` where `ipo_identity` has them (else NOT-COVERED).

**Entry variant (A5 only):** two-tranche IPO entry: 0.5R on a shakeout undercut-and-reclaim with a 5–6% stop under the shakeout low, +0.5R on the right-side pivot, vs single-shot breakout.

**Not in this brief (needs intraday bars):** Chhirag 2-at-2 (≤ 2% range at 14:00), Manas Strong Start / Busted (first 15 minutes). Listed in the report as deferred to EGE_W9.

## Rules
Analysis only (`tools/research/alpha/**`, tests, diagnostics, report `design/research/CHOP_EDGE_STUDIES_R3C_2026-11-07.md`). Verdict words only. No product code, no `web/public/data`, no nightly, no git, never `.env`, never stop ports 8181/4173/5197/5198. Append ONE MODEL_WORK_LOG line `attr-satmaps-ds-r3c-teacher-20261107-001`. Final message: exit-arm table by state, top 5 axes by shrunk lift with CI, the inverted-U result, the two-tranche IPO result, tests, caveats.


## Addendum (7 Nov, after the author code review)
- Implement every exit variant as an `ExitPlan` rule inside `tools/research/alpha/sim.py` (one price scale, one fill convention, tier costs). No second simulator.
- Use the exact variant table in `design/research/REVIEW_AUTHOR_CODE_REG30_EXITS_2026-11-07.md` (CHOP_HARVEST_1R_BE baseline, PRYZBY_LUK_R55, PRYZBY_LUK_R81, MANAS_DUAL_TRAIL_20_10_5, SAKATA_CHHIRAG_DERISK_4R) in place of the shorter X-MANAS / X-SAKATA / X-CHHIRAG-4R descriptions above; same rules, more precise.
- Add `sma20` and `ema5` to the bars the sim reads (as-of).
- Trims triggered intrabar are booked at the trigger level, never at a floor; exits realise at the next open; no risk floor (tiny-risk rows go to anomalies).
- Portfolio comparison per exit variant: ULTRA_HIGH 2%/12%/8, 1%/6%/6, and a 0.5%/5%/10 shadow column.
