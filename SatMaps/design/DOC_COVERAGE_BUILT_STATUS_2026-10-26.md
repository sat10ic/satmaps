# Doc coverage: what is actually BUILT (2026-10-26)

Read-only audit of the 5 owner-supplied docs against the code and output JSON on disk (branch `ipo-ep-rebuild`, data session 2026-10-23). The plan is not the question; the build is. "Defined in a spec" or "name in a comment" counts as NOT BUILT. Paths are relative to `SatMaps/` unless they start with `design/`.

Status key: BUILT = computed and visible in output JSON or UI. PARTIAL = some of it, gap stated. NOT BUILT = no code. DEFERRED-BY-DESIGN = live/intraday (Dhan), AI credits, or the T01-T44 tests the owner said run last. REJECTED = plan rejected it with a quoted reason.

## Headline

- Certain: the W3 "regime-first snipe engine" shipped as ONE archetype, LEADER_PULLBACK, and the old setup tags (U&R, MA reclaim, EP, IPO) cannot produce READY by design (W3 spec s5). `setups.json` on disk: ready 0, readyRaw 53, 675 of 712 REJECTED, shortlist and watch empty. The starvation the docs diagnosed is unchanged for every non-LP setup.
- Certain: the live snipe list is 5 names, all STALK (regime FLUSH 2026-10-23, size 0), and the ledger brake is ACTIVE (last 40 STRIKE trades -0.574R, STRIKE size x0.5, `snipe_ledger_summary.json`). ACT also needs registry status PROVEN; only `lp_post_flush` and `regime_flush_strike` are.
- Certain: the data layer from the edge-engine design is largely built and fresh (feeds, footprint, RS quality, cluster radar, in-play, copilot code, loss limits, guardrails, feature registry). What is missing is mostly the doc items about entries and exits: pullback-VDU and reclaim trigger, exit ladder, dEP engine, IPO lock-in, theme follow-through and lifecycle.
- Certain: positions copilot is code-complete but has no data: `positions_copilot.json` status NO_POSITIONS (positions.json missing, Dhan not queried) and `copilot.py` is not called by `refresh_all.py`.

## 1. satmaps_swing_trading_architecture_analytics_critique.md

| Item | Status | Evidence (file:line / json field) | What is missing |
|---|---|---|---|
| RS term structure 5D>21D>63D slope (s2A) | PARTIAL | web/tools/rs_quality.py:46 RS_WINDOWS=(63,21,5); rs_quality.json rs63/rs21/rs5 populated (1453/1519/1530 of 1532 stocks) | No slope-ordering flag, never used in a gate or rank. Study says RS acceleration IC is negative (factor_ic_2026-10-26_v2), so it was deliberately not promoted. |
| RSNHBP badge (s2A) | BUILT | web/tools/build_leaders.py:143 rsNh/rsBefore; leaders.json stocks[*].rsBefore (83 true); web/src/views/today/leaders/LeaderPanel.tsx:23 "NEW HIGH FIRST"; web/src/views/setups/SetupsScreen.tsx:135 filter; IPO web/src/views/ipo/IpoScreen.tsx:258 | Not on the COMMAND snipe row or the EdgeDrawer hero chart (RS line is its own tile, EdgeDrawer.tsx:287). |
| Down-day resilience DDR20 (s2B) | NOT BUILT | No DDR code anywhere (grep ddr/DDR in web/tools, web/src: none). Nearest is up/down capture beta over 120 sessions, rs_quality.py:97 capture -> betaUp/betaDown | Not built. Only evidence: factor_ic_2026-10-26_v2 DDR20 IC -0.0004 (about zero), so low priority. |
| Intra-theme rank delta; theme 20EMA breadth thrust 25->75 in 5D (s2C) | PARTIAL | web/tools/group_weights.py:44 enrich() -> today_slice.json groups[*].win[k].upPct and rankTrajectory (4-point); cluster_radar.json history | No 5D breadth-thrust metric and no peer-rank-velocity. IC of sub_theme_thrust 0.012 (weak). |
| Segmented impulse ER on the prior leg (s3A) | NOT BUILT | web/tools/build_setups.py:433 impulseEfficiency = path_linearity(closes[-21:]) = the LAST 20 sessions (the pullback window itself); web/tools/snipes.py:54,424 impulseEr same window; ranking still er60-first web/tools/snipes.py:284 (backlog P0-2) | Prior-leg segmentation exists only as pasted code in the blueprint doc; not in the repo. v1 gate still uses rolling ER60 (shared_selection.py:106 reads efficiency). |
| IBOR bar-overlap ratio (s3B) | NOT BUILT | No code (grep ibor: none) | Doc itself labels it Tier 4 / feature-only. |
| Wick-to-body noise, pullback-only routing at >=0.70 (s3B) | NOT BUILT | No code (grep wickNoise / wick_noise: none) | Feature and routing rule both missing. |
| Up/down step asymmetry (s3B) | NOT BUILT | No code. Hurst persistence exists separately: web/tools/readings.py:21 | Missing. |
| ADR as velocity/profile not a reject gate; ADRMAX/ADR20 expansion ratio (s4A) | PARTIAL | Canonical ADR: web/tools/adr.py:136. ADRMAX still a hard 6.0 floor in web/tools/focus_rank.py:7,99 and a gate in web/tools/shared_selection.py. LP snipes have no ADRMAX gate (snipes.py rules: stop >= 0.5 ADR) | Ratio never computed. Size is risk/ADTV based, not ADR-profile based. v1 still decides setups.json (ready 0). |
| 3-day coil ratio, NR4/NR7/inside day (s4B) | NOT BUILT | No metric. Related only: readings.py Coil (leaders VCP readiness, one 5-day spread percentile) and the D2 inside-day detector vendor/usic_setups.py:276 (0 detections today) | No 3D envelope in ADR units, no NR4/NR7 badge. Research co_coil IC about 0 (factor_ic v2), so no evidence either. |
| Pocket pivots (s5A) | PARTIAL | vendor bullPP -> volumeEvents; web/tools/build_setups.py:558 pocketPivotToday on deskBoard rows; web/tools/focus_rank.py:173 simple_volume_history | Field exists but is only declared in web/src/views/flow/FlowScreen.tsx:17, never rendered as a badge, not on charts, not used to rank. No PP-inside-base read when Reactor is empty. |
| Pullback-only VDU (red days vs 50D median) (s5B) | NOT BUILT | web/tools/build_setups.py:432 vduRatio = 10D mean / 50D mean (the blind mean the doc calls a bug); web/tools/build_leaders.py:99 dry the same; grep pullbackVdu: none | Not built. Research factor_ic v2 pullback_VDU IC +0.0151 (t_nw 2.05, period A): has some support, unbuilt. |
| Delivery z-score and effort-vs-result absorption (s5C) | BUILT | web/tools/footprint.py:160 _classify (DVz/Tz, ABSORPTION: z>=1.5, /ret/<=0.5 ADR, DCR>=0.6, open<prev close); web/public/data/footprint/*.json (1533 files); snipe candidates carry strip (snipes.py footprint()) | Cut-offs provisional (registry footprint_classes UNTESTED). F&O arbitrage discount not built (footprint.py:17). |
| Constructive / weak barcode strip under volume (s7.1) | BUILT | web/src/lib/constructive.tsx cpSeries/cpPlot; used in web/src/views/today/edge/EdgeDrawer.tsx:7,224 and EP/IPO screens | Shown in EdgeDrawer, SETUPS, EP, IPO. Not on COMMAND. |
| Empty Reactor box swaps to PP/VDU/up-down asymmetry (s7.2) | PARTIAL | web/src/views/today/edge/EdgeDrawer.tsx:344-345 compacts the tile and points at the footprint tile when there are 0 surges | Does not swap to PP / VDU / asymmetry because those are not computed. |
| Strategy-aware gates by setup tag (s7.3) | PARTIAL | web/src/views/today/edge/EdgeDrawer.tsx:174 LP verdict via lpGates (web/src/lib/snipes.ts) for LEADER_PULLBACK; breakout rubric for the rest | Two modes only. No EP/IPO/pullback gate sets; setups.json shortlist still v1. |
| Burst anatomy: median impulse duration per stock (s10A) | NOT BUILT | No code. Time stop is a fixed day 3 / max hold day 5: web/tools/snipes.py:55 | Per-stock time stop N (test T32) not built. |
| Own-history stretch ceiling band and STRETCHED flag (s10A) | PARTIAL | web/tools/rs_quality.py:111 stretch_percentile (own 250d); web/tools/cluster_radar.py:56,491 chasing flag; web/src/views/today/edge/footprint.tsx:76 stretchSeries; web/tools/copilot.py:676 tranche 2 at own stretch percentile | No band drawn on the main chart. Snipe plan does not use it as an exit (snipes.py plan.optionalExit: "tested": false). Implementation is a second copy, not legacy rme100. |
| Regime-adaptive rule-of-thirds ladder (s10B) | PARTIAL | web/tools/copilot.py:676 tp_plan (T1 +1R, T2 stretch pct, give-back) for OWNED positions; snipe plan has only optionalExit "sell half at +1R" marked untested (web/tools/snipes.py plan block) | Not regime-conditional; no 3-tranche plan on snipe cards; positions_copilot.json status NO_POSITIONS (positions.json missing, Dhan off) so it never ran on real data. |
| Shakeout vs distribution forensics and re-entry (s11) | PARTIAL | web/tools/footprint.py:212 decline_forensics (BETA_FLUSH/RETAIL_SHAKEOUT/DISTRIBUTION/MIXED, beta-adjusted idio damage); web/tools/copilot.py:516 shakeout_habit, :694 decide (TRIM+reclaim add-back, RE-ENTER); footprint/*.json forensics populated | Only for held positions and per-stock files. No stopped-out "RE-ENTRY TRIGGER" badge on the desk. U&R detector vendor/usic_setups.py:156 fires (456 tags) but never reaches READY (v1 gates). |
| Theme follow-through rate -> FADE_PRONE tag (s12A) | NOT BUILT | No code (grep FADE/followThrough: none) | Not built. Best IC in the factor study: theme_FT 0.0249, t_nw 2.96 (factor_ic v2) and still unbuilt. |
| Leader / challenger / sympathy-laggard matrix; laggard-spike veto (s12B) | NOT BUILT | web/tools/cluster_radar.py:491 leaders carry only a chasing flag | No role buckets, no laggard-spike veto. |
| EP five gates (s13A) | PARTIAL | web/tools/build_ep.py:5-9,118-131: gap>=max(6%,1.5ADR), move, RVOL>=2.5, closeLoc>=0.55, neglect proxy (prior 15d range <=18%), circuit-lock exclusion | No delivery-volume gate, no overhead VBP clearance gate, no Day-1 close > VWAP1 test. |
| EP drift tracker: anchors, flag, trigger, invalidation (s13A) | PARTIAL | web/tools/build_ep.py:142-147,169 (70% line, Holding/Pulled back/Broken, delayed = age 3-15 + Holding + drift<=15%); exact event AVWAP rail web/tools/footprint_build.py:69 event_anchor -> web/src/views/today/edge/footprint.tsx:62; web/src/views/ep/EpScreen.tsx:146 chip "delayed, day N" | dEP stop is still the results-day low (build_setups.py:410 dEpStop=plan.stop), not the flag low. epMeta.epAvwap is the 70% line, not an AVWAP (build_setups.py:410). Only 1 delayed EP live (ep.json counts.delayed=1). |
| IPO five gates (s13B) | PARTIAL | web/tools/build_ipo.py:26 RULES (depth<=35, pause<=35, minAge 5, breakout RVOL>=1.4), aIssue, aLdh, volTrend; ipo.json 258 items with verdicts | No Close>10EMA>21EMA stack gate, no listing-day AVWAP (footprint_build.py:11 says listing rail not built), no pocket-pivot requirement. |
| Anchor 30/90d lock-in countdown and absorption-reclaim trigger (s13B) | NOT BUILT | No lock-in code (grep lockin/anchor in build_ipo.py, IpoScreen.tsx: none); backlog P2-2 open | Needs allotment date; SEBI text unverified (build graph s6.1). |
| Execution posture badge on top bar (s14) | BUILT | web/src/components/regime/RegimeClock.tsx; web/src/views/today/TodayScreen.tsx:138,414; web/src/views/command/CommandScreen.tsx:263; engine web/tools/regime.py:144 (FLUSH/STRIKE/RECOVERY/NORMAL) | Wording is the flush state, not "pullback mode / progressive profit-taking". Legacy posture (setups.json verdict STAND ASIDE) still coexists: two regime engines. |
| Polymorphic Section-00 gates by archetype (s14) (ledger: IN W3) | NOT BUILT | No resolve_archetype / ARCHETYPE map / polymorphic_quality_decision anywhere (grep: none). W3 spec s5 retired detector-tag READY: design/W3_SPEC_REGIME_SNIPE_ENGINE_2026-10-26.md s5 | A design call, but the result is that EP/IPO/U&R/MA-reclaim setups have no READY path. See Notes. |
| Trade state machine STALKING / TRIGGERED / SHAKEOUT_WATCH (s14) | PARTIAL | web/tools/snipes.py:status_for (ACT/STALK); web/tools/copilot.py:137 trade_state, :694 decide for held names | No lifecycle persisted for snipe candidates; no TRIGGERED/MANAGING stage for snipes. |
| Sibling / parent leader visibility toggle on theme card (s15B1) | PARTIAL | cluster_radar.json lenses sub/industry/super/emergent (config/super_themes.json); stock-card peer scatter uses parent industry, sub-theme in ink (EdgeDrawer.tsx:282) | No toggle on the theme card. The AEGISLOG/CONFIPET specific case was not re-checked. |
| Liquidity-tier badge; liquidity-capped theme weighting (s15B2) | PARTIAL | today_slice.json win[k].tw populated (web/tools/group_weights.py:44); cluster_radar illiquid lens + warnings; rs_quality rs63L10 | No F&O/Mid/Thin badge per member row. fno_symbols.json only used for the circuit rule (snipes.py:38). |
| Co-coiling detector (s15C1) (ledger: promoted to W4.6) | NOT BUILT | No code (grep coCoil/co_coil in production: none) | Research only: co_coil IC -0.0014, sub_co_coil +0.0055 (factor_ic v2). No evidence it helps. |
| First-mover / relay stage sort (s15C2) | PARTIAL | web/tools/cluster_radar.py:491-506 leaders: pullback-entry distance to EMA21 + chasing hint | No 4-stage sort (broke out / coiling / pulling back / broken), no bellwether concept. |
| DCR-coded constructive/absorption heatmap for theme members (s15C3) | PARTIAL | Per-stock web/src/components/visual/FootprintStrip.tsx colours the day by class | No theme-member x 20-session matrix coloured by DCR/RVOL. Not browser-checked. |
| Replace ChopScore with stage + pivot distance + first-supply R (s15C4) | PARTIAL | web/tools/build_setups.py:663 roomR on deskBoard rows; chop still produced web/tools/build_edge.py:114 | Theme member table not changed (not browser-checked). |
| Theme <-> stock handshake: theme state sets exit mode (s15D) (ledger: W5.1) | NOT BUILT | No FADE_PRONE code. NARROW exists only as a legacy theme label (TodayScreen.tsx:91) and nothing reads it for stock exits. Only coupling: readings.py theme tailwind capped at 2 in DEFENSIVE/STAND ASIDE (docstring) | Hit-and-run switch from theme gates absent. |
| Comet trails on peer scatter (s3/s15E) | NOT BUILT | web/src/views/today/edge/EdgeDrawer.tsx:347-350 scatter has no history tail | Deferred in plan to W6; not built. |
| Synchronized master chart: RS-line sub-pane under volume, PP markers; drop duplicate DCR chart (s8D) (not in ledger) | PARTIAL | web/src/views/today/edge/EdgeDrawer.tsx hero chart: candles + MA21/50 + AVWAP rails + footprint under volume + cp strip | RS lines are a separate tile (:287), no PP markers; duplicate-DCR removal not verified. |
| NSE ASM/GSM/event-risk flags (s5 table) (not in ledger) | BUILT | tools/fetch_surveillance.py:226 extract_stages -> design/data/surveillance_asm_esm.json stages/stageNum populated; web/tools/build_setups.py:208 hz_block (ASM>=2, GSM, T2T); web/tools/snipes.py:218 hazard_status; in_play eventsAhead + copilot event_clock for results dates | Backlog P1-3: a missing ASM stage fails open in snipes.py. |
| Opening range / VWAP context (s5 table) | DEFERRED-BY-DESIGN | Plan s3.4 live-only. web/tools/barfi_15m.py:16 session_hour_key (F4 fixed) is the only intraday code; barfi_15m.json last written 2026-10-11 | No ORB, no intraday VWAP; barfi not in refresh_all. |
| Small-N breadth guard: k/n and <10 members (s15A.2) | BUILT | web/tools/cluster_radar.py:716 smallN, microClusters (70 groups under 5 members), accBreadth {k,n,pct}; web/src/lib/todaySlice.ts:61 LOW_SAMPLE; snipes.py:53 THEME_MIN_N=10 | The "beat a one-member step" rule is not implemented. |
| Theme early-turn 15D tailwind blend (blueprint IX.3 via ledger 9.7) | NOT BUILT | readings.py tailwind direction uses 60 sessions only | Missing. |
| Static 3M RS>=80 demoted to a label (ledger 9.7) | PARTIAL | LP uses RS63 percentile >=70 and RS5<=50 (web/tools/snipes.py:48); EdgeDrawer legacy verdict still counts RS>=leaderRs (web/src/views/today/edge/EdgeDrawer.tsx:213) | Legacy 5-signal verdict still on non-LP stocks. |
| RS percentile within liquidity tier (ledger 9.7) | PARTIAL | web/tools/rs_quality.py rs63L10 (762 stocks); snipes rank inside the >=Rs10 Cr universe (regime.liquid_row) | Two tiers only; not applied to the legacy RS63 on TODAY. |

## 2. fact_check_macro_analysis_contrarian_pushback_oct_2026.md

| Item | Status | Evidence (file:line / json field) | What is missing |
|---|---|---|---|
| Macro claims fact-check (s1-2) | REJECTED | Prose verification of a post; no build item | n/a |
| Type-II-machine diagnosis: fewer hard gates, nothing in Layer 2 may REJECT (s6) | PARTIAL | web/tools/shared_selection.py:1-20 soft-margin tiers (STRICT_READY / NEAR_MISS_READY / FORMING_WATCH / VETOED); EdgeDrawer Layer-2 collapse (EdgeDrawer.tsx:270) | Display only. setups.json totals today: ready 0, readyRaw 53, selectionRejected 675 of 712. |
| FII+DII liquidity valve as entry gate (s7) | REJECTED | Build graph s0/s2.4: "Reject as entry gate. Optional size governor only"; lags 2-3 sessions, half-ledger | No code, by decision. |
| IPO multiple-compression guard, loss-making / >80x P/E (s8A) | NOT BUILT | No code; needs fundamentals | Plan: add only if Screener fundamentals present, else owner decision. |
| IPO 180d pre-IPO PE/VC cliff, blackout d160-195 (s8B) | NOT BUILT | No code (no lockin in build_ipo.py) | Missing; also SEBI text to verify first (plan s6.1). |
| Sample starvation: multi-archetype instead of IPO-only (s8C) | PARTIAL | LP snipes (ACT) + EP screen + IPO screen exist | Only LP can produce ACT; registry marks ep/dep/ipo UNPROVEN display. |
| Circuit-band adverse selection for EPs (s9A) | PARTIAL | web/tools/build_ep.py:118 excludes locked bars; web/tools/snipes.py:207 circuit_lock blocks non-F&O; in_play marks UNBUYABLE | No day-2 plan for locked names, no penalty for buyable day-1 EPs near distribution. Study: locked EP +0.13R on paper, day-2 open -0.12R (ep_dep_study). |
| Pre-announcement leakage: prior 10D run <=12-14% (s9B) | NOT BUILT | preRun10d does not exist in web/tools (grep: none). Used only inside the ep_dep_study script | Not a production field. |
| Mean-reversion capitulation buy -2.5 ADR (STRETCH_SNAPBACK; rejection reversed in 9.1) (s10.1) | NOT BUILT | No STRETCH_SNAPBACK code (grep: none). Registry: snapback UNPROVEN (design/data/feature_registry.json) | Tested pooled about 0, never shipped as an archetype. |
| Short / F&O-put book (s10.2) | REJECTED | Build graph s0: "Reject - out of scope. Long-only unleveraged is a locked decision. CASH is the bear state." | None, by decision. |
| Feature ablation in choppy eras 2018, 2022, 2025-26 (s10.3) | PARTIAL | design/data/factor_ic_2026-10-26_v2.md (periods 2025-10..2026-10 and 2023-04..2024-03), ep_dep_study (includes 2022-H1 bear), regime_cells (2021-06+) | No 2018 era; scripts live in scratchpad, not the repo; 23 registry features still UNTESTED. |
| Two-speed card: execution fold + collapsed forensics (s11) | PARTIAL | web/src/views/today/edge/EdgeDrawer.tsx:174 LP fold, :270 Layer-2 <details> | Three orthogonal gates not built; breakout rubric still the verdict for non-LP stocks. |
| Dual-mode ruler: support-reclaim R vs breakout R side by side (s11) | NOT BUILT | web/src/components/visual/TradePlanRuler.tsx is single-mode (trigger, stop, supply tick); COMMAND PlanRuler single-mode | Missing; this is the doc "+2.57R vs +0.53R" visual. |
| Regime-split playbook per archetype (s12) | PARTIAL | web/tools/snipes.py:58 SIZE_MULT by regime; LP archetype only | EP/IPO/breakout rows of the table have no regime routing. |
| dEP only, in liquid >= Rs20 Cr names (s12) | NOT BUILT | web/tools/build_ep.py:28 minCr=1.0 (Rs 1 Cr); in_play.py:358 Rs 1 Cr floor | The Rs 20 Cr rule is not applied (study used Rs10 Cr). |
| IPO trade windows d15-75 / d95-150; Day 31-35 absorption reclaim (s12) | NOT BUILT | web/tools/build_ipo.py:26 minAge=5 only | Missing. |
| Macro/regime as governor of entry type and profit speed (s13) | PARTIAL | Regime drives size and ACT only: web/tools/snipes.py:58, brake from ledger web/tools/snipe_ledger.py:230 | Entry-style and profit-speed switches not built. |
| Regime = Nifty500 % above 50DMA + last-N-breakout follow-through (s13) | PARTIAL | web/tools/regime.py:144,229 flush-based state; breadth % above SMA50 and its slope as context only | Breakout follow-through rate not built. Legacy BULL/BEAR/CHOP still in today_slice.regime and monitor verdict: two engines. |
| 4-pillar indicator diet (s14) | PARTIAL | web/tools/shared_selection.py:106 three pillars (compression, trend, participation) by geometric mean | Display tier only; resilience (DDR) and payoff pillars absent. |
| VCP breakouts need room >=1.5R in DEFENSIVE (s12, ledger 9.1) | NOT BUILT | web/tools/build_setups.py:400-404 "EMIT ONLY" room; snipes.py: first supply <1R is a warning, not a gate | No gate anywhere. |
| Step 1: breakout vs pullback entry by breadth <40% on our tape (s Action Plan) (not in ledger) | BUILT | design/data/snipe_stack_2026-10-26_v2.md (LP vs 20d-high breakout, breadth cuts 44.5/59.1), regime_cells_2026-10-26.md, ep_dep_study | Scripts are in scratchpad, not in repo. Result: 0 of 164 cells with CI95 lower bound > 0 in snipe_stack; LP after a flush +0.24R pooled. |
| Step 3: add dEP and IPO modes with lock-in guards (Action Plan) | PARTIAL | dEP chip + EP state exist (EpScreen.tsx:146); no lock-in guard | See doc 1 EP/IPO rows. |

## 3. ytd_2026_backtest_proposed_regime_split_strategy_vs_breakout_baseline.md

| Item | Status | Evidence (file:line / json field) | What is missing |
|---|---|---|---|
| Model 1 paralysis proof: rolling ER60 never reaches 0.314 (s2) | BUILT | design/data/funnel_baseline_2026-10-26.{json,md}: 79 ready-raw -> 0, G2 path-efficiency is the first failing gate on 63 of 79 | PETRONET-only check not rerun. v1 gates still decide setups.json (ready 0 across all 18 tags). |
| 2x2 entry x exit attribution across the universe, per-exit friction (s3-4, ledger W1.4) | PARTIAL | design/data/snipe_stack_2026-10-26_v2.md: LP vs breakout-20dHigh x hold5/time3/half@1R trail/scale1/3@1R+BE, costs 0.10% buy + 0.15% per sell leg | Run in scratchpad scripts, not in the repo harness; entry effect vs exit effect not reported as separate lines (not verified). |
| Round-tripped-winner KPI (> +0.7R then -1R) (s1) | NOT BUILT | No code. edge_stats.py has no such KPI | Missing. |
| Max drawdown in R, losing streak, worst 20-trade window (s1, ledger W3.6) | BUILT | web/tools/edge_stats.py:47 max_drawdown, :71 worst_window, longest_losing_streak -> web/public/data/edge_stats.json byState/byYear | Only for the LP ledger population. |
| 20-symbol stress basket in 5 behaviour buckets (s7) | NOT BUILT | No named basket or symbol list in repo (grep AEGISLOG/KAYNES basket: none) | Missing as validation set and as W7.6 screenshot set. |
| Close > rising 50SMA as a cash switch (s6.3) | PARTIAL | Per stock: LP requires close > SMA50 and SMA50 > SMA50 10 sessions ago (web/tools/snipes.py scan); FLUSH state sizes to 0 (web/tools/snipes.py:58) | No system-level cash switch on the 50SMA. |
| Per-exit friction (my correction, ledger) | PARTIAL | web/tools/snipe_ledger.py cost 0.10% buy + 0.15% sell; research scripts charge each sell leg | Ledger models one exit; tranche exits would cost more and are not modelled in production. |
| Model 3 mechanical re-derivation (21EMA/50SMA U&R + VDU rv<=0.85 + DCR>=0.58 + 1.2R room), fixes selection bias (s4) (not in ledger) | PARTIAL | LP rule is mechanical and replayed (build graph s11: 1,835 common trades, R diff <=5e-5); generic_pullback tested pooled about 0 (registry UNPROVEN) | Model 3 as written is not coded; the live rule is LP, not the doc strategy. |
| Rule of thirds with BE stop evaluated (s4, s6.1) | PARTIAL | scale1/3@1R_BE_d8 cell in snipe_stack v2 (not better than hold5/time3) | Not in the production plan (snipes.py optionalExit untested). |
| Stretch ceiling mag>=3.8% as tranche 2 (s6.2) | PARTIAL | web/tools/copilot.py:676 tranche 2 at own stretch percentile | Owned positions only; none on file. |
| Shakeout-watch re-entry (trade P5) (s4) | PARTIAL | web/tools/copilot.py:694 decide RE-ENTER / reclaim add-back | Held names only; no desk trigger. |

## 4. ep_delayed_ep_dep_execution_playbook_earnings_watchlist (1).md

| Item | Status | Evidence (file:line / json field) | What is missing |
|---|---|---|---|
| Day 1 = first market-reaction bar, from filing timestamp (s1; ledger W0.3/W4.1) | PARTIAL | web/tools/footprint_build.py:69 event_anchor (After -> next session) feeds event AVWAP; tools/feeds/results_nse.py (2324 rows fresh) -> ep_earnings_merged.jsonl; web/tools/in_play.py RESULTS_AFTER; build_ep.py:139 uses prior-day After filings for the EP tag | ep.json event day is the price-event day, not filing-derived. Earnings quality labels stale to 2026-09-11 (check_feeds: earnings BLOCKED, manual earningspulse export). |
| Symbol/date-specific cohort watchlists (s1, s5) | REJECTED | Build graph s9.5: "REJECTED (stale, unverifiable - never hardcoded)" | None, by decision. |
| dEP day counter; prime d3-8, d9+ expired -> base/IPO rules (s3) | PARTIAL | ep.json age; web/src/views/ep/EpScreen.tsx:146 chip "delayed, day N"; window coded 3-15 (web/tools/build_ep.py:28) | Window is 3-15 not 3-8; no routing of expired names to IPO/base rules. |
| Gate 1: gap >=2.5% or 1 ADR above 10D high; max-gap cap >10% / 3.5 ADR -> dEP (s2) | PARTIAL | web/tools/build_ep.py:5 gap >= max(6%, 1.5 ADR) (stricter) | No above-10D-high test in prod; max-gap cap not built. |
| Gate 2: first-15m volume >=35% of V20 (s2) | DEFERRED-BY-DESIGN | Needs Dhan intraday; plan s3.4 live-only (T24) | Not built. |
| Gate 3: 15m DCR>=0.60 and close > intraday VWAP (s2) | DEFERRED-BY-DESIGN | Live-only | Not built. |
| Gate 4: prior 10D run <=12% (s2) | NOT BUILT | No production field (preRun10d absent). Used inside ep_dep_study only | Missing. |
| Method 1: 15m ORB entry, stop under 15m low (s2) | DEFERRED-BY-DESIGN | Live-only | Not built. |
| Method 2: 3:20pm EOD confirmation DCR>=0.70, RVOL>=3 (s2; ledger IN) | PARTIAL | Daily EP detector uses closeLoc>=0.55, RVOL>=2.5 (web/tools/build_ep.py:5-8); 0.70/3.0 form only as strategy A in ep_dep_study | No 3:20pm rule or live check. |
| Healthy digestion 1: closes above VWAP1, depth <=1.8 ADR (s3) | PARTIAL | web/tools/build_ep.py:142-147 Holding = close >= 70% of event range and >= SMA20 | Not VWAP1; no depth-in-ADR test in prod. |
| Healthy digestion 2: volume <=0.45 x V1 or RVOL<=0.85 (s3) | NOT BUILT | volDecay not in build_ep.py (grep: none) | Missing. |
| Healthy digestion 3: inside day or NR4 in the flag (s3) | NOT BUILT | No code | Missing. |
| dEP-A flag-high trigger, stop 0.15% under flag low (s3) | NOT BUILT | EP_DELAYED plan = above results-day high / under results-day low (web/tools/build_setups.py:64-65) | Flag-based tight stop (about 3%) not built; ep_dep_study tested it at about 0. |
| dEP-B Day-1 VWAP / 10EMA undercut-and-reclaim (s3; ledger MISSING) | NOT BUILT | No production code | One positive study cell (pre-run >12%, N=122) fails 2022 bear (-0.28R). |
| Invalidation 1: gap-and-crap DCR<=0.35 (s4) | PARTIAL | Events with closeLoc < 0.55 never qualify (web/tools/build_ep.py:5) | Excluded by construction; no explicit veto label. |
| Invalidation 2: day-2 dump V2>=0.8 V1 and DCR<=0.25 (s4) | NOT BUILT | No code | Missing. |
| Invalidation 3: two closes below VWAP1 - 0.5 ADR (s4) | NOT BUILT | No code | Missing. |
| Invalidation 4: Day-1 low kill switch (s4) | BUILT | web/tools/build_ep.py:142-147 state_at Broken = any close below event low; ep.json recentStates Broken 50 of 86; EP screen "gave it back" | Close basis, not L1 - 0.15% intraday. |
| Bad-results gap-down + green close (Wyckoff spring) EP_SPRING (s1 Cohort 1; ledger MISSING) | NOT BUILT | No EP_SPRING (grep: none) | Missing. |
| Pre-open IEP gap and imbalance read (H-EP6) (not in ledger) | DEFERRED-BY-DESIGN | Edge design T23 prospective live capture | Not built. |
| Catalyst tier labels GOOD/GREAT/WEAK per result (s1) (not in ledger) | PARTIAL | tools/feeds/results_nse.py dates/timing live; earningspulse quality labels BLOCKED (check_feeds, freshness.json quality_as_of 2026-09-11) | No computed tier; LLM catalyst forensics deferred. |

## 5. satmaps_full_system_spec_audit_alpha_engine_blueprint (1).md

| Item | Status | Evidence (file:line / json field) | What is missing |
|---|---|---|---|
| F1 VCP dry-up check commented out | BUILT | web/tools/build_leaders.py:96-99 restored (comment says 2026-10-26) | Unit-test claim (PETRONET 1.49x no longer READY) not rerun here. |
| F2 group_weights never runs; tw/lead missing | BUILT | web/tools/build_today.py:48 group_weights.enrich(); today_slice.json groups[*].win[k].tw/lead/upPct populated; advisor_analysis.py:86,102 | None. |
| F3 advisor lookup key and refresh routing | BUILT | web/tools/advisor_analysis.py:52 matches "s"; refresh_all.py last step advisor_analysis --prepare | advisor_analysis.json is status "pending" (no model run: credits). |
| F4 Barfi buckets by session start | BUILT | web/tools/barfi_15m.py:16 session_hour_key | barfi_15m.json last written 2026-10-11, not in refresh_all; UI Break/Bid hardcode not re-checked. |
| F5 ASM/GSM stage ingest makes ASM2+ block | BUILT | tools/fetch_surveillance.py:226 extract_stages; design/data/surveillance_asm_esm.json stages populated; web/tools/build_setups.py:208 hz_block; snipes.py:218 | Backlog P1-3 fail-open on missing stage. |
| F6 IPO identity list stale | BUILT | tools/feeds/ipo_identity.py + promote_ipo_identity.py; check_feeds ipo_identity ok, 205 rows, asof 2026-10-26; in refresh_all W4A_FEEDS | None. |
| F7 results ingest ends 09-21 | PARTIAL | tools/feeds/results_nse.py -> ep_earnings_merged.jsonl (2324 rows, 2026-10-26) | Quality labels need a manual earningspulse export (BLOCKED). |
| F8 four ADR formulas -> one | BUILT | web/tools/adr.py:136; imported by build_edge.py:40, build_ep.py:23, build_ipo.py:22, readings.py:18, build_theme_matrix.py:117; design/data/adr_unify_diff_2026-10-26.md | ADRMAX still two implementations (W2.7). Legacy USIC call-sites not re-checked. |
| F9 emit and gate first-obstacle room | PARTIAL | web/tools/build_setups.py:186,399-404 emit only; setups.json stocks[*].room 712/712; shared_selection Layer A overheadRoomOk (display) | No gate in focus_rank.selection_decision; LP ranking ignores room; snipes.py makes <1R a warning (TARIL 0.23R is listed). |
| plansByTag preserved; owner = highest qualified+ready plan (II.1) | PARTIAL | web/tools/build_setups.py:234-256 plans dict keeps every tag (110 stocks multi-plan in setups.json) | Owner still picked by fixed PRIORITY (:255); not by qualified+ready. |
| 5-archetype routing resolve_archetype / ARCHETYPE_BY_OWNER (II.1) | NOT BUILT | grep resolve_archetype / ARCHETYPE_BY_OWNER: none in repo | Superseded by W3 spec s5 (LP-only ACT). See Notes. |
| Harmonized 5-gate matrix, polymorphic_quality_decision + polymorphic_selection_decision (II.2, V) | NOT BUILT | No code; web/tools/focus_rank.py:91 quality_decision is still the single v1 gate set | The blueprint code was never integrated. |
| segmented_impulse_linearity + pullback_volume_metrics (V) | NOT BUILT | No code (grep: none) | Missing (see doc 1). |
| Layer A hard non-compensatory vetoes (X.F2) | PARTIAL | web/tools/shared_selection.py layer_a (liquidity, surveillance, overheadRoom) -> VETOED tier; snipes.py hard rules | Display tier only; not the decision for setups.json. |
| Layer B within-pillar ensembles using legacy RMV, WIB/3WTC, Weinstein, rme100 (IX, X.F2) | NOT BUILT | shared_selection.py pillars use tight_run / efficiency / volume events only; grep rme100 and RMV in web/tools: none | Imports never done. |
| Layer C geometric expectancy rank replacing ADRMAX-first sort (X.F2) | PARTIAL | web/tools/shared_selection.py:106 alphaRankScore = geometric mean of 3 pillars | focus_rank.py:256 focus_order still ADRMAX-first; snipes.py:284 rank_key er60-first. No room x ADR factor. |
| Dual shadow v1 vs v2 + funnelByArchetype telemetry (VI) | PARTIAL | setups.json selectionV1 (web/tools/build_setups.py:711-714); gateBottleneck (web/tools/shared_selection.py); design/data/funnel_baseline_2026-10-26.json | No v2, no funnelByArchetype. |
| build_ep: epAvwap, dEpPivot/dEpStop from flag, volDecay, preRun10d, intraday_undercut (III.1) | NOT BUILT | None of the four in build_ep.py. build_setups.py:410 epMeta.epAvwap holds the 70% line; dEpPivot/dEpStop copy the plan | Exact event AVWAP exists separately (footprint_build.py:69). |
| build_ipo: listingAvwap + lockinState with provenance (III.2) | NOT BUILT | Neither in build_ipo.py (grep: none) | Missing. |
| Legacy RMV/rme100 fused into pillars (IX.1-2) | NOT BUILT | No import of RMV/rme100 in web/tools | rs_quality.py:111 has its own stretch percentile (a second implementation). |
| Thematic flow score money-weighted tw/lead (IX.3) | BUILT | See F2 row | None. |
| RRG heading x co-coil PRE-ROTATION flag (IX.3) | NOT BUILT | No code | Missing. |
| VBP overhead supply integral VOSR (X.F1.1) | PARTIAL | web/tools/build_setups.py:334 _supply_profile (180D volume by price in -1R..+4R, vosrRatio) emitted in room; mini bar in web/src/components/visual/TradePlanRuler.tsx:69-84 | Not ADR-binned or ADTV-normalised, not gated, not on snipe rows. |
| Asymmetric beta beta+/beta- (X.F1.2) | PARTIAL | web/tools/rs_quality.py:97 capture (120 sessions, 1465 stocks) -> BORROWED state | No asymmetry score in ranking (registry rs_capture UNTESTED; beta_asym IC 0.006). |
| Float velocity: 5D turnover / free float on EP/IPO (X.F1.3) | NOT BUILT | No code (grep floatVelocity: none) | Missing. |
| FHAR final-hour accumulation (X.F1.4) | DEFERRED-BY-DESIGN | Live-only (plan s3.4); only barfi_15m.py exists | Not built. |
| Cash vs F&O microstructure split in selection (X.F1.5) | PARTIAL | web/tools/snipes.py:38 FNO_PATH used for the circuit-lock rule; tools/feeds/fo_oi.py + in_play fno_catalysts | focus_rank / archetype routing ignore the split; no arbitrage discount (footprint.py:17). |
| AI: catalystForensics (X.F3.1) | DEFERRED-BY-DESIGN | Needs advisor credits; advisor_analysis.json status pending | No schema field catalystForensics (grep: none). |
| AI: VLM chart audit (X.F3.2) | DEFERRED-BY-DESIGN | web/tools/chart_review.py exists; chart_review.json 815 bytes dated 2026-10-11 | No visual-structure audit contract; credits. |
| AI: crossThemeSympathy (X.F3.3) | DEFERRED-BY-DESIGN | No schema field (grep: none) | Credits. |
| AI: bullCase / preMortem / intradayExecutionScript 3-box (X.F3.4) | DEFERRED-BY-DESIGN | No schema field (grep: none) | Credits; contract not designed in code. |
| Part VII/VIII "42-point checklist" (not in ledger) | NOT BUILT | The supplied file says "See Layers 1-8 in earlier sections" and does not contain the 42 items | Cannot be audited; ask the owner for the source list. |

## Counts per status per doc

| Doc | BUILT | PARTIAL | NOT BUILT | DEFERRED-BY-DESIGN | REJECTED | Total |
|---|---|---|---|---|---|---|
| 1. satmaps_swing_trading_architecture_analytics_cri | 6 | 21 | 16 | 1 | 0 | 44 |
| 2. fact_check_macro_analysis_contrarian_pushback_oc | 1 | 10 | 8 | 0 | 3 | 22 |
| 3. ytd_2026_backtest_proposed_regime_split_strategy | 2 | 7 | 2 | 0 | 0 | 11 |
| 4. ep_delayed_ep_dep_execution_playbook_earnings_wa | 1 | 7 | 8 | 4 | 1 | 21 |
| 5. satmaps_full_system_spec_audit_alpha_engine_blue | 8 | 9 | 10 | 5 | 0 | 32 |
| All docs | 18 | 54 | 44 | 10 | 4 | 130 |

Rows can repeat an idea across docs (the docs overlap); the totals count rows, not unique features.

## Top 10 unbuilt items by trading impact (swing snipes, choppy or bear NSE)

1. **LP reclaim and selling-exhaustion trigger, plus pullback-only VDU.** The one live edge buys RS5<=50 at the close with no reclaim bar and no VDU or non-DISTRIBUTION check (`snipes.py` scan; backlog P0-3). Last 40 STRIKE trades: -0.574R, 18% win. This is the entry-early-but-not-too-early fix.
2. **First-supply room gate and ranking fix.** Room is emitted, never gated (`build_setups.py:400-404`); `rank_key` sorts by er60 first and impulseEr is measured on the pullback window (`snipes.py:54,284`). TARIL sits at 0.23R room, below its own day-3 +0.5R time-stop level, and is still listed.
3. **Snipe exit kit: 3-tranche rule of thirds with breakeven stop, per-stock time stop, failed-follow-through exit.** Snipe plan has a fixed day-3 / day-5 exit and an "optional, untested" half at +1R. The tranche code (`copilot.py:676`) only runs on owned positions, and none are loaded. This is the "exit fast / do not round-trip" ask.
4. **READY path for U&R, MA-reclaim and pullback tags (archetype-aware gates).** v1 gates still rule setups.json: UNDERCUT_RALLY readyRaw 30 -> 0, MA_RECLAIM 4 -> 0, HVC_RECLAIM 9 -> 0, AVWAP_PP 7 -> 0. resolve_archetype and the per-archetype gates were never built, so U&R pullbacks (an owner target) only exist as tags.
5. **Wire positions, copilot, loss-limit lock and guardrails into the nightly run and COMMAND.** Code exists (`copilot.py`, `risk_limits.py`, `guardrails.py`) but positions.json is missing, copilot is outside `refresh_all.py`, and the loss-limit lock does not turn snipe ACT into STALK. Exits-due never reaches the owner today.
6. **dEP engine: flag-based stop, volume decay, dEP-A and dEP-B triggers, invalidations 2-3, max-gap cap, 10D pre-run filter, Rs20 Cr floor.** EP_DELAYED still stops under the results-day low (about 8%), not the flag low (about 3%); `epMeta.epAvwap` is the 70% line. Caveat: the pooled study found EP/dEP about 0 net, so build this as a tested cell, not a blanket rule.
7. **Theme rotation tells: follow-through rate (FADE_PRONE), lifecycle and SILENT_SURGE, relay stages, theme-to-stock handshake.** Radar has DORMANT/EMERGING/ACTIVE/COOLING/EXIT_WATCH only; SILENT_SURGE is a stand-in (`in_play.py:16`). theme_FT had the strongest IC (0.0249, t_nw 2.96) and is unbuilt. Co-coil and DDR20 tested about 0, so skip those.
8. **Live morning strike panel (Dhan: pre-open, ORB, time-normalised rVol).** DEFERRED-BY-DESIGN. It is the only way to "enter early" on a day-1 EP or an opening reclaim; today everything is end-of-day.
9. **IPO lock-in calendar (30/90/180d) and listing-day AVWAP, with d160-195 blackout.** Deterministic supply dates, zero code. `build_ipo.py` has no AVWAP or lock-in state; SEBI text must be verified before any hard block.
10. **Bounded mean-reversion archetypes STRETCH_SNAPBACK and EP_SPRING (flush buys).** Reversed into the plan on 10-26 but absent in code; both were tested pooled about 0 (UNPROVEN), so they need the conditional-cell test before shipping. Lower confidence than items 1-7.

## Live-audit backlog (LIVE_AUDIT_BACKLOG_2026-10-26.md) re-checked in code

| ID | Status in code today | Evidence |
|---|---|---|
| P0-1 EdgeDrawer judges LP by breakout rubric | FIXED (fold + Layer 2) | EdgeDrawer.tsx:174 LP verdict, :270 Layer-2 details |
| P0-2 er60 sort key and impulseEr window | OPEN | snipes.py:54 IMPULSE_N=20, :284 rank_key er60 first |
| P0-3 no exhaustion / reclaim gate on LP | OPEN | snipes.py scan: no DCR, VDU or forensics test |
| P0-4 sub-1R supply and failed EPs stay listed | OPEN | snipes.py: <1R is a warning only; TARIL 0.23R in setups.json snipes.candidates |
| P1-1 drawdown-in-ADR denominator | OPEN | cluster_radar.py:502, rs_quality.py:131 divide by max(w) |
| P1-2 ledger missing-low stop | OPEN | snipe_ledger.py:135 stop needs finite low |
| P1-3 regime / surveillance fail-open | OPEN | regime.py:199 known = t >= FIRST_VALID_T only |
| P2-1 COMMAND In-play and Exits cards unwired | FIXED (wired) | CommandScreen.tsx:178-222 reads in_play.json and positions_copilot.json; Exits shows "none on file" because no positions |
| P2-2 IPO lock-in markers | OPEN | no lockin code |
| P1-4..6 chart label/clipping defects, P2-3 feed hygiene, P3-1 | NOT RE-CHECKED | visual / minor; not verified in a browser in this audit |

## Notes and limits of this audit

- Assumption: "W3 spec s5 retired the old setups" is a deliberate design decision (evidence-driven), so the archetype rows are NOT BUILT rather than REJECTED; the plan text in `BUILD_GRAPH_POLYMORPHIC_OVERHAUL` s4 W3.1-W3.6 and s12 "W3 done" do not match what exists. Tell me if wrong.
- Several research results (factor_ic, snipe_stack, regime_cells, ep_dep_study) were produced by scripts in the session scratchpad. The reports are in `design/data/`, the scripts are not in the repo. Unverified: that they can be re-run.
- Not browser-checked: hover linking between theme card and stock card, breadcrumb links, theme member heatmap colouring, chart label collisions. Items depending on them are marked PARTIAL with that caveat.
- T01-T44 and the polymorphic edge grid are DEFERRED-BY-DESIGN (owner: run last). Infrastructure exists (`tools/testlab/grid.py`, `prereg.py`, `promote.py`, `portfolio_sim.py`, with no data loader or CLI); no test result has been promoted into `feature_registry.json` (23 UNTESTED, 8 UNPROVEN, 2 PROVEN).
- Dhan-dependent features (strike panel, ORB, FHAR, pre-open) are DEFERRED-BY-DESIGN; AI-layer items wait on advisor credits (xAI 403, Gemini out per plan s9.7).
- Risks: counts are by row and rows overlap across docs; statuses reflect code and JSON read on 2026-10-26 (data session 2026-10-23), not a fresh pipeline run; test suites were not executed.
