# Author code batch 2 (DVWAP120 / FUNNEL_GRADED / regime_dynamics / GARCH) — reconciliation ledger

Date 2026-11-08 · Reviewer: Fable 5.1 (orchestrator) · Status markers: Certain / Likely / Unverified
Scope: the four modules pasted 8 Nov (`footprint.py` extension, `web/tools/funnel_graded.py`, `web/tools/regime_dynamics.py`, `web/tools/garch_vol_axis.py`). Unlike batch 1 (second simulator), these are adoptable in structure. Verdict per item: ADOPT / ADAPT / ALREADY / SKIP, with the node that owns it.

## 1. PRESENCE_DVWAP120 (footprint extension)

| # | Item | Verdict | Where | Notes |
|---|---|---|---|---|
| 1.1 | Rolling 120-session delivery-weighted price `sum(DELIV_QTY*AVG_PRICE)/sum(DELIV_QTY)` | ALREADY (study) / ADAPT (product) | `studies_chop.enrich_year` has `dvwap120`, `close_vs_dvwap120_pct` weighted on typical price | Store has no AVG_PRICE. Brief P3 adds `avg_price` to the daily panel builder from bhavcopy `AVG_PRICE` (as-of), study and product both prefer it, fall back to typical price. Certain: bhavcopy carries AVG_PRICE (unused today). |
| 1.2 | Fallback to `(H+L+C)/3` when AVG_PRICE missing | ADOPT | same | matches current study behaviour |
| 1.3 | `deliv_z_20d`, `ticket_z_20d`, `deliv_accum_ratio_10_50`, `atr10_atr50_ratio` | ADOPT | `footprint.py` | `deliv_z`/`ticket_z` already exist in features (Z_LOOKBACK); reuse `footprint.zscore`, do not duplicate |
| 1.4 | `graded_absorption_score` 0.45/0.35/0.20 kernel | ADAPT | `footprint.py` | weights are author's guesses → stored in `design/data/feature_registry.json` as UNTESTED, fitted later from ledger; score is a conditioning axis, never a gate |
| 1.5 | Chip states (STEALTH_ACCUM_AT_DVWAP, BELOW_COST_ABSORBING, CONSTRUCTIVE_ABOVE_DVWAP, EXTENDED_ABOVE_DVWAP, BELOW_INST_COST_WEAK) | ADOPT | COMMAND presence stack chip `DVWAP` | ≤3 chips per row rule; chip shows distance % on hover; thresholds registered UNTESTED |
| 1.6 | `asof_date=str(df.index[-1])` | ADAPT | | as-of must be the session the nightly ran for, not frame end |

## 2. FUNNEL_GRADED (`web/tools/funnel_graded.py`)

| # | Item | Verdict | Notes |
|---|---|---|---|
| 2.1 | Hard booleans only for physical fillability (series, circuit lock, turnover floor, 5% ADV cap) | ADOPT | exactly the node's intent. Circuit lock must use `price_bands` upper limit for the session, not `high==low` alone |
| 2.2 | Cap tiers by market cap (10k / 100k cr) | ADAPT | no mcap history in store → house turnover tiers (`lt10cr`, `10-50cr`, `ge50cr`) already used by sim and lanes |
| 2.3 | `ramp_up` / `ramp_down` / `trapezoidal_inverted_u` kernels | ADOPT | small, testable |
| 2.4 | Four blocks and weights 0.25/0.25/0.30/0.20, sub-weights, thresholds (RS 65–95, VDU 0.60–1.25, tightness 0.20/0.45/1.10/1.85, depth-duration `max(7,(depth-10)*1.5)`, time-compression ×0.40, wedge 0.5–4.0, prox 1.0–3.5, RR 2.0–5.0) | ADAPT | every constant → `feature_registry.json` entry with `status: UNTESTED`, teacher ledger id, and a fit hook. Score published as rank only; no ACT from score until the lane gate (`registry.can_promote`) passes |
| 2.5 | `CandidateFeatures.area_of_interest`, `pivot_cuts_in_base`, `current_vs_prior_base_dur_ratio` | DEPENDS | NOT-COVERED today (no weekly-base boundaries, no pivot lineage) → brief R3D builds the detector; funnel takes NOT-COVERED → neutral 0.5 kernel with a flag until then |
| 2.6 | `check_legacy_boolean_gates` A/B shadow | ADOPT | side-by-side with the live boolean funnel in `build_setups.py`; `rescued_by_graded` cohort tracked nightly |
| 2.7 | Logging A/B payload to `design/MODEL_WORK_LOG.jsonl` | SKIP → ADAPT | work log is the attribution ledger. A/B cohorts go to `design/data/funnel_ab/<session>.json` + `lanes_ledger` tag `funnel=graded_shadow` |
| 2.8 | Teacher citations (Umang §19-28/§33/§36, Sakata §21/§25, Chhirag addendum §17-25, Handbook R16/R47, Pryzby row 38, Wright W8.27) | ADOPT | copy into registry entries as `source` |

## 3. REGIME_TRANSITION_TABLE / PCA_ABSORPTION (`regime_dynamics.py`)

| # | Item | Verdict | Notes |
|---|---|---|---|
| 3.1 | Full + rolling transition matrices | ALREADY | `web/tools/regime_dynamics.py` (accepted 7 Nov): full, rolling 500, as-of series, 11 tests |
| 3.2 | Run lengths, empirical P(holds 5/10/20d) and Markov `p_ii^k` | ALREADY | `run_stats`, `hold_series` (HORIZONS) |
| 3.3 | Decision-strip line "Context (not a trigger): State=… P(holds 5/10/20d)=… median run …" | ADOPT | UI only: `decision_strip.py` reads `regime_transitions.json` as-of; brief P3 |
| 3.4 | Operator state COLD/NEUTRAL/HOT Markov (Wright W7.69) from equity + last-5 trades | DEFER | needs the live lanes ledger with realised R (forward paper starts after R3/R3c). Node `OPERATOR_STATE_MARKOV`, parked behind forward paper n ≥ 50 |
| 3.5 | PCA 20-day window, `pc1_share = λ1/N`, mean off-diagonal corr | ALREADY | ours: 20-session corr window, pc1/pc2/pc3 share, pairwise mean, Pearson 0.987 between them |
| 3.6 | Buckets >55% SYSTEMIC_LOCK / 35–55 MODERATE / <35 DISPERSION | ADAPT | thresholds are author's; ours are terciles of the as-of history (`absorption_state` axis already stamped in R3). Add the author's fixed cut as a second label `pca_bucket_fixed` for comparison, UNTESTED |
| 3.7 | `min_active_stocks=50`, drop symbols with any NaN in window | ALREADY (top-60 liquid names rule) | |

## 4. GARCH_VOL_AXIS (`garch_vol_axis.py`)

| # | Item | Verdict | Notes |
|---|---|---|---|
| 4.1 | Variance-targeted GARCH(1,1), 16-point (α,β) grid, Gaussian QML | ADAPT | Certain look-ahead as written: `uncond_var`, `mu` and the (α,β) pick use the whole series incl. future bars, then stamp every row. Fix: expanding-window refit every 20 sessions with parameters lagged one session; σ_t recursion only on past bars |
| 4.2 | `garch_cond_vol_pct`, `garch_vcp_dryup_ratio = σ_t/SMA50(σ_t)` (<0.75 dry-up) | ADOPT (study) | study has IGARCH λ 0.94 proxy `garch_vol`, `garch_ratio` (fast/slow). Add the fitted version as `garch_qml_vol`, `garch_qml_dryup`; keep both, compare lift |
| 4.3 | `garch_stop_buffer_mult = 1.10 + 0.10 × vol pct rank` (Wright W7.43) | ADOPT as test arm | R3c/R3d variant: stop buffer scaled by GARCH percentile vs fixed; outcome = gap-through-stop loss share. Pre-register, ≤1 variant |
| 4.4 | Product module `web/tools/garch_vol_axis.py` | DEFER | until the study shows lift; study axis first (house rule: research → screen with its evidence word) |

## 6. AR_FLOW_BACKFILL (`tools/feeds/flow_backfill.py`, batch 3)

| # | Item | Verdict | Notes |
|---|---|---|---|
| 6.1 | FII/DII net as % of NSE cash turnover + 60-session z (kills the ±₹1,500 cr artefact) | ADOPT | turnover series = per-session sum of panel `turnover_cr` (EQ/BE), as-of; the node already asked for Z-scored flows |
| 6.2 | Prior sell/buy streak counters measured at t−1 | ADOPT | |
| 6.3 | Participant-OI FII / client index-futures long share, expanding 10th-percentile threshold | ADOPT | expanding quantile is as-of (good). Backfill source `nsearchives…/fao_participant_oi_DDMMYYYY.csv` (Likely available 2012+) through the polite client, resumable |
| 6.4 | FRED US10Y / USDINR / Brent | ALREADY | validated files exist (DGS10 4,213 obs, Brent 4,260, USDINR 4,209 — Codex R3 receipt). India 10Y daily is NOT in FRED (OECD monthly only): source = NSE Indices "Nifty 10 yr Benchmark G-Sec" index history (Likely), else mark NOT-COVERED |
| 6.5 | L0 label (spread < 240 bps, US10Y vs 20-day mean) and L2 label (bottom decile × z > 0.5, z < −1 & DII z > 1) with fixed cuts | ADAPT | cuts → `feature_registry` UNTESTED; labels are conditioning axes stamped on R3 rows, never gates (house rule: macro = axis, never gate) |
| 6.6 | Streak-reversal event study (§9.2c): cohorts by prior sell-streak length vs extended buy streak, Nifty 50 and Smallcap 250 forward 5/10/20d | ADOPT (structure) | fixes: overlapping 20-day forward windows → Newey-West/HAC t or month-clustered N_eff (house method), not lag-1 autocorr; `CONTRADICTED` never from history (→ WEAK-IN-STATE/UNPROVEN); baseline cohort must be matched on router state (chop vs expansion), not all sessions; also report by router state |
| 6.7 | `scipy` dependency | CHECK | not confirmed installed; `statsmodels` likely absent too — implement HAC in numpy if missing |
| 6.8 | Logging to `MODEL_WORK_LOG.jsonl` | SKIP → `design/data/diagnostics/flow_streak_study_<date>.json` | work log = attribution only |

## 7. UX_P1_FLOW_PANEL (`web/tools/ux_p1_flow_panel.py`, batch 3)

| # | Item | Verdict | Notes |
|---|---|---|---|
| 7.1 | Four-strip payload: FII index-fut long % (bottom-decile shading, 5-day covering turn), FII vs DII 20-day bars (₹ cr + % turnover + z), Nifty 50 − Smallcap 250 20-day spread, MF/insurance block strip + category-split MF cash | ADOPT (shape) | matches the node; governance banner "Context, not a trigger" ADOPT verbatim |
| 7.2 | Default MF cash numbers (4.2 / 14.5 / 4.0 / 4.6) when AMFI data missing | SKIP | never default a number; show NOT-COVERED with the reason until the AMFI category-split feed exists |
| 7.3 | `dii_posture_summary` sentence ("deployed in Large-Caps… hoarding… in Small-Caps") | ADAPT | generated only from observed data (20-day block net by tier + cash split), else omitted |
| 7.4 | `flow_preference_label` cuts ±3% | ADAPT | registry UNTESTED |
| 7.5 | `cap_tier` on block deals from mcap | ADAPT | turnover tiers (no mcap history) |
| 7.6 | No TSX view in the paste | GAP | brief P1-FLOW includes the MARKET panel wireframe (ASCII) → TSX → screenshot; words-not-percentiles rule for layman copy |

## 8. Author inventory table ("all nine Ready") — corrections
`reg30_order_drift.py` and `r3_exit_variants.py`: NOT adopted (second simulator / second stats stack; see `REVIEW_AUTHOR_CODE_REG30_EXITS_2026-11-07.md`); their intent is covered by `sim.py` ExitPlan rules (done) and `REG30_DRIFT_STUDY` + prerequisites (in progress). `regime_dynamics.py`: ALREADY ours. The other six: ADAPTED via briefs P3, R3D, P1-FLOW. Nothing from any batch is "Ready" until it runs on real data and its screen is screenshotted.

## 9. Batch 4: master orchestrator `run_r3_chop_suite.py` — SKIP as a file

| # | Item | Verdict | Notes |
|---|---|---|---|
| 9.1 | Imports `r3_exit_variants` and `reg30_order_drift` | SKIP | both not adopted; our pipeline is `studies_chop.run` → `r3c.run_year` (per year, pre-registered) → `r3c_report` (Phase B) |
| 9.2 | `sanitize_sim_returns_and_scale`: rescale on open/close jumps < 0.55 or > 1.60; clamp any |daily move| > 21% to the band | SKIP | Certain harmful: the verified fix (`sim.py`/`studies_chop.py`, 24 tests, 2022 table reproduced two ways) already handles splits via detected events + one price scale per trade; clamping 21% days rewrites real prices (band-less F&O names, listing days, ex-dates) and would fabricate fills |
| 9.3 | 0.75% minimum stop floor, −3.5R loss cap, 25% notional cap | SKIP floors/caps in the sim (house rule: no risk floor, tiny-risk rows → anomalies; losses are what they were). Notional cap belongs to the portfolio layer where heat/positions already bind | |
| 9.4 | Sequential compounding portfolio with heat and slot caps, three profiles | ALREADY | `portfolio.run_portfolio` + `r3c.run_year` columns 2/12/8, 1/6/6, 0.5/5/10 |
| 9.5 | Cell grouping (family × subtype × router state × PCA bucket × DVWAP chip × exit variant) | ADOPT | into `r3c_report.py` (Phase B prompt updated): these columns are already stamped by `stamp_trade_states` |
| 9.6 | `alpha_class = MOMENTUM_BETA` when residual α ≤ 0 | ADOPT | matches feedback §2.11; reported, never a gate |
| 9.7 | Lag-1 N_eff, CONTRADICTED from history, work-log as results store | SKIP | same three fixes as every batch |
| 9.8 | Markdown ledger layout (profile table + cell table sorted PROMISING first) | ADOPT (format) | `design/research/CHOP_EDGE_STUDIES_R3C_2026-11-08.md` |
| 9.9 | "Quick CLI sequence" (run feeds → stamp → suite) | ADAPT | our order: feeds (FLOW-P1 A) → study axes (R3c/R3D) → Phase B report → screens (P3, FLOW-P1 C). Nothing is "toggled on in forward paper" until the lane gate passes |

## 5. What this batch does not cover (still open)
- PIT Nifty 500 membership (REG30 prerequisite) — brief `DS_REG30_PREREQS_2026-11-08.md`.
- Local LLM runtime: none installed (no Ollama / LM Studio; `nvidia-smi` not on PATH). Owner item, or Haiku-batch extraction with owner's OK on quota.
- Intraday rules (2-at-2, Strong Start, Busted) — Dhan re-auth (owner).
- Weekly-base detector + pivot lineage — brief `DS_R3D_GAP_AXES_2026-11-08.md`.

Risks: Likely: author weights, if shipped as-is, would become de-facto gates through ranking — hence registry + UNTESTED + A/B shadow. Unverified: AVG_PRICE coverage across all bhavcopy years (older files may lack it); the brief must report coverage by year.
