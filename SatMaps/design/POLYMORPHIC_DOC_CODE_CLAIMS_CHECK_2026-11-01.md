# Polymorphic engine doc: codebase claims check (2026-11-01)

Source checked: `design/research/POLYMORPHIC_ENGINE_ARCHITECTURE_SOURCE_2026-11-01.md` (sections 2, 3, 4, 5, 6 incl. roadmap table and Phases 1-4, 7.1-7.5, 8.1-8.5; 7.3 and 7.4 contain no codebase-mapping subsections).
Repo root for all relative paths: `C:\Users\satta\Downloads\koreanguy\SatMaps\` (`web/tools` = `web\tools`). Sibling checked: `C:\Users\satta\Downloads\koreanguy\manas_os`.
Method: read-only grep/read against live files. Nothing executed, no git writes, no `.env` read, no network.

## Conventions

- TRUE: the doc's statement matches the code. For "SatMaps lacks X" or "absent" rows, TRUE means X is absent in the files searched (scope in the Note column).
- FALSE: the doc's statement contradicts the code (wrong file, number, unit, or present when the doc says absent).
- STALE: was true, has since changed (moved line, changed live config, or file no longer on the live path).
- NOT FOUND: the doc names a module, symbol, or file that does not exist. Nearest equivalent is given.
- Pure plan/spec sentences ("must implement X") are skipped unless the doc also asserts a current state.
- Absence results mean "no match in the files searched," not proof of absence repo-wide. Searched scope: `web/tools/*.py`, `tools/*.py`, `vendor/`, root `*.py`, `*.ps1`, `config/`. `design/` and `_backup*` trees were excluded from code searches.

## Count summary

Claims checked: 134 (table below; counts recomputed from the table file).

| Verdict | Count | Breakdown |
|---|---|---|
| TRUE | 72 | 39 present in code; 33 absence confirmed by search, or arithmetic |
| FALSE | 19 | wrong file, number, unit, line of logic, or present where doc says absent |
| STALE | 13 | was true; line moved, live config changed, or file off the live path |
| NOT FOUND | 30 | named module, symbol, or file does not exist; nearest equivalent given |
| Total | 134 | |

Verification routes: arithmetic claims (rows 96-97) recomputed by two routes. Rows marked "Likely:" (17, 57, 94) state their basis in the note. Items outside the table are listed under "Not checked".

## Claims table

| # | Doc section | Claim | Verdict | Evidence (file:line) | Note |
|---|---|---|---|---|---|
| 1 | 2 T1 | v01_sizing.py is the base wrapper for sizing | STALE | v01_sizing.py:28 (repo root); imported only by tools/test_v01.py:13 | Not on the live path. Live sizing is web/tools/risk_profile.py (Profile.size at :122) |
| 2 | 2 T1, 6 P4 | MA_PULLBACK setup exists | TRUE | web/tools/build_setups.py:77 | - |
| 3 | 2 T1 | Automated EOD GTT order generation | NOT FOUND | 0 "gtt" matches in web/tools/*.py and tools/*.py | Nearest: tools/register_dhan_renew_task.ps1 (token renewal only) |
| 4 | 2 T2 | MBI-EM breadth exposure model | NOT FOUND | 0 "MBI" matches in web/tools/*.py | Nearest: breadth % above SMA50 at web/tools/archetypes.py:139 |
| 5 | 2 T2 | Recursions and Spurts (early fractal entries) | NOT FOUND | 0 "recursion/spurt" matches in web/tools/*.py | - |
| 6 | 2 T2 | EP_EVENT and EP_DELAYED exist | TRUE | web/tools/build_setups.py:71-72; web/tools/archetypes.py:153 (dEP) | - |
| 7 | 2 T2 | Stretch trims exist in archetypes.py | TRUE | web/tools/archetypes.py:142, :329-333 | CHOPPY T2 trim is 2.0 ADR above EMA21 |
| 8 | 2 T3 | Rising Three (San-po), 3-to-1 day, One-Timeframing, Open-Drive as setups | NOT FOUND | 0 matches for San-po, "3-to-1", One-Timeframing, Dalton in web/tools/*.py | THREE_BAR_RESET (build_setups.py:87) is a different pattern |
| 9 | 2 T3 | TPO / Initial Balance / TAP30 logic | NOT FOUND | 0 matches for TPO, TAP30, initial balance in web/tools/*.py | structure.py:131, :853-854 has a daily-bar volume profile (POC, VAL, VAH), not TPO |
| 10 | 2 T3 | footprint.py, barfi_15m.py, snipes.py exist as enhancement targets | TRUE | web/tools/footprint.py, barfi_15m.py, snipes.py | barfi_15m has no production caller (row 47) |
| 11 | 2 T4 | 5-class IPO base taxonomy must be built in build_ipo.py | FALSE | web/tools/build_ipo.py:301-310 (labels: Listing week, IPO flag, J-curve, Bottom carving, Shallow base, Shallow wide base, Deep base, Deep wide base) | Classifier exists. Whether IPO_BREAKOUT reads it is not traced (build_setups.py:123 uses depth only) |
| 12 | 2 T4, 6 P2 | IPO_BREAKOUT uses static <=28% first-base depth | TRUE | web/tools/build_setups.py:123 (depth <= 0.28); text at :75 | Rule sits in build_setups.py, not build_ipo.py (row 15) |
| 13 | 2 T4 | build_ipo.py, build_leaders.py, build_setups.py exist as transform targets | TRUE | web/tools/ (all three present) | - |
| 14 | 3 | Presence modules footprint.py, build_leaders.py, in_play.py exist | TRUE | web/tools/footprint.py, build_leaders.py, in_play.py | - |
| 15 | 6 P2, 8.5 S4 | IPO_BREAKOUT rule lives in build_ipo.py | FALSE | build_ipo.py has no IPO_BREAKOUT match; rule at build_setups.py:123-125; archetypes.py:138 IPO_BREAKOUT_LOOK is a 20-session pivot, not the depth rule | - |
| 16 | 3, 6 P2 | Relative delivery Z-score (Deliv_Z) is not built | FALSE | web/tools/footprint.py:170 (dvz = zscore(p.lndv, i)); HDU_DVZ = 2.0 at :39 | Already built (see already-built list) |
| 17 | 3 | Ticket-size Z-score is not built | FALSE | web/tools/footprint.py:172 (tz = zscore(p.lnt, i)); used at :47 | Likely: lnt is the ticket-size proxy, because footprint.py:172 is the only tz definition and it is a z-score of the trade-count log; exact definition not traced |
| 18 | 3 | Absorption rule Deliv_Z>=2.0, DELIV_PER>=50%, Ticket_Z>=1.5, DCR>=0.70, close>AVG_PRICE | FALSE | web/tools/footprint.py:39 (HDU_DCR = 0.55); :211 (no DELIV_PER gate, no AVG_PRICE test) | Nearest existing rule differs in DCR threshold and gates |
| 19 | 3 | Bulk/block deal feed exists for small-cap cross-check | TRUE | tools/feeds/deals.py | Use inside presence logic not traced |
| 20 | 3, 8.5 S4 | 30-min Session Volume Factor, Staircase, Lunch Anomaly | NOT FOUND | 0 matches for VF_, staircase, lunch in web/tools/*.py | - |
| 21 | 3 | Accumulation/distribution day rule (Vol > SMA30, DELIV>=50%, DCR>0.50) | NOT FOUND | no SMA30-volume rule in web/tools/*.py | Nearest: footprint.py:38-44 class rules (ACC_DVZ=1.0, ACC_DCR=0.55) |
| 22 | 3, 6 P2, 8.5 S4 | Volume step-up SMA50_t / SMA50_(t-60) is absent | TRUE | 0 matches for step_up / stepup / SMA50-volume in web/tools/footprint.py and web/tools/*.py | - |
| 23 | 3, 6 P2 | HV1 / HVE / HVIPO flags are absent from SatMaps | FALSE | web/tools/focus_rank.py:254-285 (HVE; HVY252 = max volume over 252 sessions, close>open; HVQ63); build_setups.py:442; HVIPO listed as unsupported at build_setups.py:813 | HV1 in doc also needs DCR>40%; code HVY252 needs close>open only |
| 24 | 6 P2 | footprint.py lacks the 250-day HV1 max | TRUE | 0 HV-family matches in web/tools/footprint.py | Family exists in focus_rank.py (row 23); footprint-only claim is correct |
| 25 | 6 P2 | footprint.py lacks the 30-min session profile | TRUE | 0 VF/staircase/lunch matches (row 20) | - |
| 26 | 3 | ATR-ratio compression (10-day vs 50-day ATR) | NOT FOUND | 0 "ATR" matches in web/tools/snipes.py, snipe_ledger.py, risk_limits.py, guardrails.py, footprint.py, regime.py, build_monitor.py | Searched files only |
| 27 | 3 | India VIX ingestion and 18-20 VIX veto | NOT FOUND | VIX appears only as symbol-name handling: web/tools/live_server.py:79 (live_server.py at repo root); tools/feeds/fno_symbols_feed.py:40 | No VIX series feeds any gate |
| 28 | 3 | FII/DII cash feed exists | TRUE | tools/feeds/fiidii_cash.py | - |
| 29 | 3 | FII net-cash noise filter of +/- Rs 1,500 Cr | NOT FOUND | no 1500 threshold in tools/feeds/*.py or web/tools/*.py (only match is the F&O fixture tools/feeds/fixtures/fo_sample.csv) | - |
| 30 | 3, 6 | Stage-2 alignment (weekly close vs rising 30-week SMA; Mansfield RS) | NOT FOUND | 0 matches for mansfield, 30-week, Stage-2 in web/tools/*.py | "stage" hits are ASM and theme-relay terms (build_setups.py:58; theme_tells.py:81) |
| 31 | 3 | Stage-based conviction weights (1.25x / 0.75x) and base counting | NOT FOUND | no stage-weight or base-count sizing in risk_profile.py, risk_limits.py, build_setups.py | - |
| 32 | 3 | Touch-count decay on moving averages (R42) | NOT FOUND | "touch" matches are pullback definitions only: archetypes.py:16, :93, :110 | No touch counter |
| 33 | 3 | rsBefore (RS new high before price) exists | TRUE | web/tools/build_leaders.py:143, :148 | - |
| 34 | 3 | Beach Ball Under Water flag | NOT FOUND | 0 "beach" matches in web/tools/*.py | - |
| 35 | 4, 6 P3, 8.2 | 2D Kalman filter (level, slope, gain, residual Z, trail) | NOT FOUND | 0 "kalman" matches across SatMaps *.py | - |
| 36 | 4 | Generalized Hurst exponent as regime router; "add 20-lag Hurst" | FALSE | hurst() exists at web/tools/readings.py:21 (120-session index persistence, lags 1,2,4,8,16); regime.py has no Hurst | The doc's add-list implies no Hurst exists; a Hurst exists (display, not a gate). Regime-gate absence is row 60 |
| 37 | 4, 6 P1 | Mean pairwise universe correlation as a regime sensor | NOT FOUND | cluster_radar.py:207-208 computes mean pairwise rho for clustering only | Not in regime.py (row 63) |
| 38 | 4, 7.5 | ADF unit-root test | NOT FOUND | 0 "adfuller" / "ADF" matches in SatMaps *.py | - |
| 39 | 4, 6 P4 | Non-ergodic sizing, quarter-Kelly, Adjusted Risk Capital RC_t | NOT FOUND | web/tools/risk_profile.py:18 is a TODO ("Kelly sizing comes later"); size() at :122-124 has no Kelly or RC_t term | - |
| 40 | 4 | Sortino / Sharpe earned-leverage gate | NOT FOUND | 0 sortino/sharpe matches in web/tools/*.py | - |
| 41 | 4 | Velocity ranking (expected R / holding days) | NOT FOUND | no E[R]/holding-day ranker located; "velocity" matches only in features.py and theme_tells.py, not inspected line by line | Unverified sub-point: those two files not read |
| 42 | 4, 6 P4 | Cold / Neutral / Hot performance-state machine | NOT FOUND | 0 Cold/Hot/Neutral matches in risk_profile.py, risk_limits.py, guardrails.py, snipes.py, copilot.py, decisions.py, build_setups.py, features.py | - |
| 43 | 4, 6 P4 | Type I / II / III setup-fusion grades | NOT FOUND | 0 "Type I" or fusion-grade matches in the same files as row 42 | - |
| 44 | 4 | Backtest haircut (p x 0.85, b x 0.75) and quarter-Kelly cap | NOT FOUND | no haircut or Kelly code (risk_profile.py:18 TODO only) | - |
| 45 | 4, 5 | Indian friction accounting (STT, stamp duty, GST, brokerage, slippage) | TRUE | absent: no friction or slippage model in risk, edge, or focus modules; risk_limits.py:12 states P&L is gross of brokerage | Doc says SatMaps lacks it, so TRUE |
| 46 | 4, 8.5 S5 | 10-20% gap / volatility stop buffer in sizing | TRUE | absent: no buffer term in risk_profile.py, risk_limits.py, snipes.py stop code; "buffer" hits are first-supply +0.25% (archetypes.py:254; snipes.py:376) | - |
| 47 | 5 | barfi_15m.py runs at 09:30 IST | FALSE | no production caller; only web/tools/test_w2_wiring.py:98 imports it; writes data/barfi_15m.json (barfi_15m.py:12) | Module exists; it is not scheduled |
| 48 | 5 | advisor_gemini.py is a VLM visual auditor of multi-pane chart cards | FALSE | web/tools/advisor_gemini.py:31-56 sends text JSON only (contents parts are text); 0 image / mime / base64 matches in the file | - |
| 49 | 5, 8.1 O3, 8.5 S5 | advisor_gemini.py runs in the EOD 18:00-21:30 window or in four daily phases | FALSE | no caller in SatMaps *.py, *.ps1, *.bat; web/tools/refresh_all.py:650-657 runs advisor_analysis.py --prepare (no model call) and says advisor_pi.py is not in refresh | Manual __main__ only (advisor_gemini.py:103) |
| 50 | 5, 7.1 | advisor_gemini.py prompt cites stopAdr <= 1.5 | TRUE | web/tools/advisor_gemini.py:51-52 | - |
| 51 | 5 | snipes.py places Dhan GTT hard-stop orders | NOT FOUND | 0 "gtt" matches in web/tools/snipes.py | snipes.py exists |
| 52 | 5, 8.5 S5 | Automatic size halving after 3 consecutive losses | TRUE | absent: no consecutive-loss or halving logic in risk_profile.py, risk_limits.py, guardrails.py, snipes.py; copilot.py:845 and :949 are advisory text | Doc says absent, so TRUE |
| 53 | 5 | "-2R daily lock" | FALSE | config/risk.json:10 "daily_pct": -2.0 is percent of equity (config/risk.json:3 _note), not R | Daily lock exists, in percent units |
| 54 | 5 | 12:00 IST off-watchlist entry ban | TRUE | absent: no 12:00 / 1200 cutoff in snipes.py, risk_limits.py, risk_profile.py, guardrails.py, notify.py, build_monitor.py, copilot.py | - |
| 55 | 5, 8.3 #8, 8.5 S5 | 15:30 stale-order sweep and 15:35 stale-GTT sweep | TRUE | absent: no 15:30 / 15:35 sweep in snipes.py, snipe_ledger.py, guardrails.py, risk_limits.py; 0 gtt matches in tools/*.py | tools/dhan_token.py has token operations only |
| 56 | 5 | Post-close fill-vs-decision slippage audit | TRUE | absent: no slippage match in snipes.py, copilot.py, build_setups.py (search scope) | - |
| 57 | 5 | Pre-earnings size trim 25-50% when board meeting within 2 sessions | TRUE | absent as an automatic rule; copilot.py:11, :22, :60 and :845-949 are advisory text | Likely: advisory only, because copilot.py:949 is a text recommendation with no sizing hook |
| 58 | 6 P1, 8.5 S3 | regime.py breadth above SMA50 is context only ("never a gate") | TRUE | web/tools/regime.py:9 | Nuance: archetypes.py:139 and :305-307 use breadth >= 50% as an exit-mode switch |
| 59 | 6 table | regime.py labels FLUSH / STRIKE / RECOVERY / NORMAL by day count, no reclaim trigger | TRUE | web/tools/regime.py:7-8, :57, :148-154 | Flush = 3-day IDX at or below 10th percentile of prior 250 sessions (:7, :42-43) |
| 60 | 6 P1 | regime.py lacks Hurst, 20-day correlation, VIX gate, SMA200 master gate, 21-EMA switch, Post-FLUSH reclaim | TRUE | 0 matches for hurst / vix / ema21 / sma200 / reclaim in regime.py | Nearest: ER15 chop state regime.py:51-53, :218-236; SMA200 breadth statistic build_monitor.py:74, :89 (not a gate) |
| 61 | 6 table | build_setups.py maintains 18 flat setup types | FALSE | 19 catalog entries at build_setups.py:70-89; 3 are signal-only (:87-89); comment at :91 says 18 | Count is 19 |
| 62 | 6 P2 | footprint.py computes HDU_DCR | TRUE | web/tools/footprint.py:39 | Threshold is 0.55, not 0.70 |
| 63 | 6 P3 | archetypes.py:328 moves the stop to breakeven at +1R after T1 | STALE | breakeven is at archetypes.py:331; trigger at :325 and :329; line 328 is the T2 level | CHOPPY only. EXPANDING (:317-321) is T1 at +2R with no breakeven |
| 64 | 6 P3 | build_clean_visual_previews.py:930 uses a 2.5R focus reward floor | FALSE | no previews.py exists; web/tools/build_clean_visual_previews.py:930 is display text in a <details> block; enforced target floor is minRR = 1.5 (build_setups.py:67, :191) | Text and code conflict |
| 65 | 6 P3 | Make breakeven regime-polymorphic: +1R CHOPPY, 2.5-3R EXPANDING, keyed on Hurst | STALE | regime-polymorphic exit already exists (archetypes.py:310-335) but is keyed on breadth (archetypes.py:139, :305-307), not Hurst; EXPANDING T1 is +2R (:140) | Partly built with a different sensor |
| 66 | 6 P3, 8.5 S1 | Per-stock MA respect selector (R11) | NOT FOUND | 0 "respect" matches in web/tools/*.py | - |
| 67 | 6 P3, 8.5 S1 | 20% extension above 5-EMA trim (Pryzby row 45) | TRUE | absent: 0 5-EMA / extension matches in web/tools/archetypes.py | - |
| 68 | 6 P4 | v01_sizing.py static CURRENT_RISK_PCT = 0.005 is the live sizing constant | STALE | value at v01_sizing.py:28; file not imported by live code (only tools/test_v01.py:13, :97); live config/risk.json:5 is ULTRA_HIGH with risk 2.0 at :45 | Live path: risk_profile.py:59-80, :246-260 |
| 69 | 6 P4 | risk_limits.py computes open_risk_pct | TRUE | web/tools/risk_limits.py:196-206 | - |
| 70 | 6 P4 | Open-risk cap of 5% (open_risk_pct <= 0.05) | STALE | cap compared to cfg heat_pct (risk_limits.py:204-205); config/risk.json:7 heat_pct 5.0 is the legacy AGGRESSIVE value; ULTRA_HIGH heat is 12.0 (config/risk.json:45) | Active cap is 12%, owner decision 2026-10-31 (config/risk.json _note) |
| 71 | 6 P4 | RC_t = RC_0 + YTD P&L is absent | TRUE | absent: 0 YTD / RC_0 matches in risk_profile.py, risk_limits.py, guardrails.py | - |
| 72 | 6 P4 | 10% correlated theme cap is absent | TRUE | absent: 0 correlation / theme-cap matches in risk_limits.py, risk_profile.py | - |
| 73 | 6 P4, 7.5, 8.5 S5 | N >= 380 sample gate is absent | TRUE | absent: 0 "380" / min-trades matches in risk_profile.py, risk_limits.py, guardrails.py, decisions.py, copilot.py, build_setups.py, positions.py | 380 arithmetic verified (row 96) |
| 74 | 6 P4, 8.5 S5 | Round-number stop shading is absent | TRUE | absent: 0 round-number stop matches in web/tools/*.py | - |
| 75 | 7.5, 8.3 #5, 8.5 S5 | Averaging-down / pyramiding guard is absent | TRUE | absent: 0 averag / pyramid / add-below matches in web/tools/*.py (only theme "averages") | - |
| 76 | 8.3 #1, 8.5 S5 | EQ-series and circuit-band validator is absent | FALSE | series filter EQ/BE at web/tools/archetypes.py:1189; circuit_lock() at :242 with BANDS 5/10/20% at :148 | Missing: 5%-band sizing cap and order-path check |
| 77 | 8.5 S5, 6 P4 | Liquidity-capped share size at 5% of daily volume is absent | FALSE | participation cap exists: 10% of median traded value (risk_profile.py:59-60, :103-105); 2% for ULTRA_HIGH (config/risk.json:49) | The 5% number is absent; a cap is present |
| 78 | 8.3 #8 | Dhan token heartbeat at 08:55 IST | STALE | tools/register_dhan_renew_task.ps1:1, :18 (renew at 08:30 and 20:30 daily) | Registration on this machine not checked (Unverified) |
| 79 | 3, 8.3 #7 | Backtests include delisted symbols (survivorship) | TRUE | absent: 0 delist / survivor handling in web/tools/*.py (only "suspended" at adr.py:18 and build_ipo.py:105) | tools/experiment_ledger.py exists (trial log, not FDR) |
| 80 | 7.5 | Corporate-action back-adjustment absent (one-timeframing, gaps) | STALE | web/tools/build_monitor.py:3-4, :40-47 adjust() back-adjusts splits and bonuses; regime reads raw closes (build_monitor.py:58); bhav_store.py has no adjust; archetypes.py:233, :382 and footprint.py:104 skip scale breaks | Partly built, in build_monitor only |
| 81 | 7.5 | FII cash streak-length decay | TRUE | absent: 0 streak / consecutive matches in tools/feeds/fiidii_cash.py | - |
| 82 | 7.5 | Cap-tier turnover gates (Rs 5 / 15 / 30 Cr by market cap) | TRUE | absent: 0 market-cap tier matches in web/tools/build_setups.py, build_leaders.py, build_monitor.py, in_play.py, snipes.py, archetypes.py, footprint.py, regime.py, edge_stats.py, focus_rank.py | - |
| 83 | 7.5 | Flat liqCr = 3.0 (build_leaders) and 1.0 across the market | TRUE | web/tools/build_leaders.py:31 (3.0); web/tools/build_monitor.py:24 (1.0) | build_setups.py:66 also uses liqCr 5.0; doc omits it |
| 84 | 7.5 | RSI momentum corridor 55-70 | TRUE | absent: no 55-70 band; RSI2 appears only as reused connors_rsi2 (structure.py:17) | - |
| 85 | 7.5 | Quiet-base breakout rule (20 sessions, 10-12% box, 3.5x SMA20 volume) | TRUE | absent: no quiet-base rule by name in web/tools/*.py | - |
| 86 | 7.5 | Autocorrelation-adjusted effective sample size (N_eff) | TRUE | absent: 0 N_eff / effective_n / autocorr matches in web/tools/*.py | - |
| 87 | 7.5 | Rule-of-three stop cap (R50) | TRUE | absent: no stop-cap rule in risk_profile.py, risk_limits.py | - |
| 88 | 7.5 | Never-fade liquidation cascades (pledge veto, W7.14) | TRUE | absent: no veto in snipes.py, guardrails.py | Promoter pledge feed exists at tools/feeds/pledge.py; the veto does not |
| 89 | 7.5 | Net-vs-gross ranking after friction | TRUE | absent: friction model missing (row 45) | - |
| 90 | 7.5 | 25% hurdle audit (opportunity cost) | TRUE | absent: no 25% hurdle; the only hurdle is a day-3 +0.5R hurdle at snipes.py:814 | - |
| 91 | 7.5 | VIX backwardation and 4-factor macro stress test | TRUE | absent: 0 backwardation / shock-test matches in web/tools/*.py | - |
| 92 | 7.5 | Multi-account / family correlation aggregation | TRUE | absent: no multi-account aggregation in risk_profile.py or risk_limits.py | Search scope limited to those files |
| 93 | 7.5 | MODEL_WORK_LOG.jsonl governance | TRUE | design/MODEL_WORK_LOG.jsonl exists (952 lines); CLAUDE.md is at koreanguy root (2,680 bytes), not in SatMaps | - |
| 94 | 7.5 | EP_EVENT only screens next-day opening gaps | FALSE | EP_EVENT is defined on the results day: web/tools/build_setups.py:71 ("on the day it reports results"); archetypes.py:153-154 ("results day") | Likely: the rule text is the basis, because the EP gap is computed on the event day (archetypes.py:390); not a full trace |
| 95 | 7.5 | Filing-timestamp check before next-day gap rules | NOT FOUND | no filing-time gate in the EP path; copilot.py:86 SRC_PRIORITY orders announcement_ts (ordering only) | - |
| 96 | 8.1 | 380-trade sample gate arithmetic: n = 1.96^2 x 0.55 x 0.45 / 0.05^2 | TRUE | arithmetic only | Certain: 3.8416 x 0.2475 / 0.0025 = 380.3; second route 1.96^2 x 0.2475 / 0.0025 = 380.3 |
| 97 | 8.1 | 108 conditional buckets = 3 x 4 x 3 x 3 | TRUE | arithmetic only | Certain: 3 x 4 x 3 x 3 = 108; second route 4 x 27 = 108 |
| 98 | 8.1 | archetypes.py line 25 explicitly defers intraday filters | TRUE | web/tools/archetypes.py:25 | - |
| 99 | 8.3 #2 | Residual-alpha OLS audit in build_leaders.py | TRUE | absent: 0 OLS / lstsq / regress matches in web/tools/build_leaders.py | - |
| 100 | 8.3 #3 | NSE 75-min or 62.5-min resample | TRUE | absent: 0 resample matches in web/tools/*.py | - |
| 101 | 8.3 #4 | Day-2 15-min confirmation and two-close 15-min abort | TRUE | absent: no 15-min abort logic found; barfi_15m.py has no caller | - |
| 102 | 8.3 #5 | Fixed-percent stops: 0.15% under flag low, 0.2% under undercut | TRUE | web/tools/archetypes.py:90 (DEP_A_STOP_BUF = 0.0015); :91 (DEP_B_STOP_BUF = 0.002); :116 (UR_STOP_BUF = 0.002) | - |
| 103 | 8.3 #6 | Friday inside-week setup is absent | TRUE | absent: no inside-week rule; weekly bars exist at web/tools/jlaw_edges.py:179-210 | - |
| 104 | 8.4 | Six teacher manuals exist only inside others-md.zip | STALE | six .md files exist unzipped at C:\Users\satta\Downloads\Tradetm\anthology\others\; others-md.zip at C:\Users\satta\Downloads\Tradetm\anthology\others-md.zip | Text vs binary status of the .md files not checked (Unverified) |
| 105 | 8.4 | Four book ledgers present (art_business_professional_trading_wright.md, pinpoint_trading_pryzby.md, mind_over_markets_dalton.md, traders_handbook.md) | NOT FOUND | no name match to depth 5 under C:\Users\satta\Downloads | Search not exhaustive |
| 106 | 6 P2 | Add Oops Reversal (R40), Launch Pad (R31), Flush-and-Reclaim (W6.20) | TRUE | absent: 0 matches for Oops / Launch Pad / Neidich / Flush-and-Reclaim in web/tools/*.py | lp_post_flush feature (snipes.py:59; decisions.py:124) is a different thing |
| 107 | 8.5 S4 | Bottom-carving hard veto above 40% base depth | FALSE | web/tools/build_ipo.py:27 carveDepth = 35.0 | Doc says 40 |
| 108 | 8.5 S5 | Baseline risk 0.5% of RC_t, stepping to 0.25% after 3 losses | FALSE | live profile ULTRA_HIGH risk 2.0% (config/risk.json:5, :45); 0.5% is the BALANCED profile (config/risk.json:29) | 3-loss step-down absent (row 52) |
| 109 | 8.5 S4 | Sprint 4 footprint inputs: dvz >= 2.0, ticket Z, HV family, step-up, Day-2 15-min | STALE | dvz and tz present (footprint.py:39, :170, :172); HV family present (focus_rank.py:254-285); step-up absent (row 22); Day-2 rule absent (row 101) | Mixed: most inputs exist elsewhere |
| 110 | 7.1 | vendor/usic_setups.py hvc_reclaim hardcodes vol_mult = 2.5 | TRUE | vendor/usic_setups.py:40 | - |
| 111 | 7.1 | build_leaders.py vcp swing highs at line 74 | TRUE | web/tools/build_leaders.py:73 (swings), :74 (comment) | Off by one line |
| 112 | 7.1 | build_leaders.py rsBefore at line 143; rsChg20 exists | TRUE | web/tools/build_leaders.py:143, :148 | - |
| 113 | 7.1, 6 table | R89 3-Month RS Rating is absent (only rsChg20 exists) | TRUE | web/tools/build_leaders.py:148 (rsChg20 only); 0 "rating" matches in build_leaders.py | - |
| 114 | 7.1 | features.pullback_vdu exists | TRUE | web/tools/features.py:208; used at build_setups.py:463 | - |
| 115 | 7.1 | SQUEEZE uses rvol <= 1.25 and ranges < 80% | TRUE | web/tools/build_setups.py:149 (r0 < 0.78, r1 < 0.82, rvol <= 1.25) | Thresholds are 0.78 / 0.82, not 80% |
| 116 | 7.1 | FLAT_BASE_CHEAT, BASE_ON_BASE, MA_RECLAIM, UNDERCUT_RALLY, D2_CONTINUATION, AVWAP_PP exist | TRUE | web/tools/build_setups.py:78, :80, :82, :83, :84, :86 | - |
| 117 | 7.1 | EP_EVENT alert text at line 709 (buy only above 15-min opening-range high) | STALE | text at web/tools/build_setups.py:730 | Content true; line number stale |
| 118 | 7.1 | ACCT.size(risk_per_share) at line 694 | STALE | web/tools/build_setups.py:712 (ACCT = PROF.load() at :705) | - |
| 119 | 7.1 | FCAP focus cap at line 531 | STALE | FCAP defined at web/tools/build_setups.py:372; used at :534-536 | - |
| 120 | 7.1 | DCR veto 0.35; EOD confirm DCR 0.70 | TRUE | web/tools/archetypes.py:10 | - |
| 121 | 7.1 | UR_PULLBACK: 2+ sessions touching EMA21/SMA50 with VDU | TRUE | web/tools/archetypes.py:16-17; UR_MIN_RUN = 2 at :110 | - |
| 122 | 7.1 | CHOPPY_T2 at 2.0 ADR above EMA21 or own stretch percentile (rs_quality.json) | TRUE | web/tools/archetypes.py:142, :326-328; web/public/data/rs_quality.json exists | - |
| 123 | 7.1 | test_ege_w0_profiles.py line 121 tests the 0.5 RECOVERY brake | STALE | RECOVERY 0.5 asserted at web/tools/test_ege_w0_profiles.py:150-151 and :550; line 121 has no RECOVERY match | Multiplier defined at web/tools/risk_profile.py:36 |
| 124 | 7.1 | edge_stats.py and _probe_outcomes.py exist | TRUE | web/tools/edge_stats.py; _probe_outcomes.py (repo root) | Purpose not traced |
| 125 | 7.1 | Growth Transition Zone conflicts with build_ipo age buckets (1, 2-3, 4-8 months) | TRUE | web/tools/build_ipo.py:262 labels "first month", "months 2-3", "months 4-8" | The conflict is the doc's reading |
| 126 | 7.2 | build_leaders liqCr = 3.0, lolRs = 90, lolTopGroups = 20 | TRUE | web/tools/build_leaders.py:31 | - |
| 127 | 7.2 | build_leaders THEMES dict and four watchlists (lol, rsnh, ready, mb) | TRUE | web/tools/build_leaders.py:158, :186-194, :208 | - |
| 128 | 7.2 | in_play.py uses Rs 1 Cr 20-day median turnover floor | TRUE | web/tools/in_play.py:20 | - |
| 129 | 7.2 | theme_tells.py defines a theme as 3+ names breaking out in 10 sessions | NOT FOUND | no such rule in web/tools/theme_tells.py; theme membership count >= 3 is at web/tools/build_leaders.py:167 | theme_tells BROKE_OUT is per-theme (:542-543) |
| 130 | 7.2 | ipo_windows sits alongside IPO_BREAKOUT | NOT FOUND | no ipo_windows file in SatMaps (Glob) | - |
| 131 | 7.2 | jlaw_edges.py, snipe_ledger.py, focus_rank.py exist; focus_rank confluence grading | TRUE | web/tools/jlaw_edges.py, snipe_ledger.py, focus_rank.py | - |
| 132 | 4 | Friday confusion-matrix audit (W4.60) is absent | TRUE | absent: 0 confusion-matrix or Friday-audit matches in web/tools/*.py (Friday hits only in bakeoff tests) | - |
| 133 | 6 P4, 8.5 S5 | advisor_gemini restricted to 18:00-21:30 EOD window (Sprint 5) | FALSE | same premise as row 49: no scheduled caller | - |
| 134 | 5 | Pre-open 09:00-09:08 hidden-tail parser | NOT FOUND | only a comment at web/tools/build_setups.py:728 mentions the pre-open auction; no parser found | Search scope limited to web/tools hits |

## Already built (doc says "add X" or "lacks X"; code already has X)

Use these before rebuilding. Line numbers are current.

1. Relative delivery Z (dvz) and delivery-based classes: web/tools/footprint.py:38-44, :170, :211; HDU_DVZ = 2.0 at :39.
2. Ticket-size Z (tz): web/tools/footprint.py:172, used at :47.
3. F&O arbitrage discount on delivery: web/tools/footprint.py:19-23, :57, :191-192.
4. HVE / HVY252 / HVQ63 max-volume labels: web/tools/focus_rank.py:254-285; build_setups.py:442.
5. Daily-bar volume profile (POC, VAL, VAH) and value-area acceptance: web/tools/structure.py:131, :853-854, :1109.
6. Chhirag-style IPO shape classifier (IPO flag, J-curve, Bottom carving, Shallow / Deep base): web/tools/build_ipo.py:301-310; carveDepth at build_ipo.py:27 (35.0).
7. IPO age windows and listing-day AVWAP: web/tools/archetypes.py:19-20, :157.
8. IPO depth <= 28% IPO_BREAKOUT rule: web/tools/build_setups.py:123-125.
9. Regime states FLUSH / STRIKE / RECOVERY / NORMAL with flush percentile: web/tools/regime.py:7-8, :42-57, :148-154.
10. Efficiency-ratio chop state (ER15): web/tools/regime.py:51-53, :218-236.
11. Breadth-above-SMA50 exit-mode switch (CHOPPY / EXPANDING): web/tools/archetypes.py:139, :305-307.
12. Regime-adaptive rule of thirds with EXPANDING branch: web/tools/archetypes.py:310-335.
13. UR_PULLBACK undercut-and-reclaim with VDU and shakeout re-entry: web/tools/archetypes.py:16-17, :110, :782-791.
14. Stop buffers 0.15% (dEP-A) and 0.2% (dEP-B, UR): web/tools/archetypes.py:83, :90-91, :116.
15. Circuit-lock detector and 5/10/20% bands: web/tools/archetypes.py:148, :242.
16. EQ / BE series filter: web/tools/archetypes.py:1189.
17. Scale-break detection that skips corporate-action bars: web/tools/archetypes.py:233, :382, :1354, :1380; web/tools/footprint.py:104.
18. Split and bonus back-adjust for breadth: web/tools/build_monitor.py:3-4, :40-47.
19. Participation cap (% of median traded value): web/tools/risk_profile.py:59-60, :103-105; config/risk.json:33, :41, :49.
20. Open-risk and heat-cap calculation: web/tools/risk_limits.py:196-206; config/risk.json:7, :45.
21. Loss locks (daily, weekly, monthly, peak): config/risk.json:10-13, :32, :40, :48; web/tools/risk_limits.py.
22. Guardrails (max trades per day 3 and per week 8, re-entry cooldown 3): config/risk.json:19-22; web/tools/guardrails.py.
23. Evidence-maturity gating and experiment sleeve: web/tools/risk_profile.py:39, :93, :116-117; config/risk.json:26, :30.
24. Regime size multiplier (STRIKE 1.0, RECOVERY 0.5, NORMAL 0.5, FLUSH 0.0): web/tools/risk_profile.py:36.
25. Profile selection (AGGRESSIVE / BALANCED / HIGH / ULTRA_HIGH): web/tools/risk_profile.py:9-11, :246-260; config/risk.json:5.
26. Dhan token status, renew, and login helper: tools/dhan_token.py:1-3; tools/register_dhan_renew_task.ps1:1, :18 (scheduled 08:30 and 20:30).
27. Stop-hunt / reclaim re-entry state machine: web/tools/archetypes.py:782-791.
28. Time stop for snap-back (8 sessions): web/tools/archetypes.py:125, :942.
29. rsBefore and rsChg20: web/tools/build_leaders.py:143, :148.
30. VCP swing structure: web/tools/build_leaders.py:69-81.
31. Themes with count >= 3 and four watchlists: web/tools/build_leaders.py:158, :167, :208.
32. Liquidity floors: web/tools/in_play.py:20 (Rs 1 Cr); build_leaders.py:31 (3.0); build_setups.py:66 (5.0); build_monitor.py:24 (1.0).
33. Pullback VDU measure: web/tools/features.py:208, used at build_setups.py:463.
34. SQUEEZE rule (rvol <= 1.25): web/tools/build_setups.py:149.
35. Post-flush leader pullback feature (UNPROVEN): web/tools/snipes.py:59; web/tools/decisions.py:124.
36. Experiment ledger (trial logging): tools/experiment_ledger.py.
37. Feeds: tools/feeds/deals.py, tools/feeds/pledge.py, tools/feeds/fiidii_cash.py, tools/feeds/corp_actions.py, tools/feeds/insider.py, tools/feeds/sast.py, tools/feeds/shareholding.py, tools/feeds/announcements.py, tools/feeds/results_nse.py.
38. Surveillance (ASM) gate: web/tools/surveillance_gate.py; ASM stage in build_setups.py:58.
39. Results-day history and pre-results block: web/tools/copilot.py:11, :22, :60, :495; event guard web/tools/event_guard.py.
40. Connors RSI2 (reused): web/tools/structure.py:17 (references features.connors_rsi2).
41. Weekly bar builder: web/tools/jlaw_edges.py:179-210.
42. Breadth 200-day statistic (display): web/tools/build_monitor.py:74, :89.
43. Hurst statistic (display): web/tools/readings.py:21.
44. Mean pairwise correlation for clustering: web/tools/cluster_radar.py:207-208.
45. stopAdr <= 1.5 advisor rule: web/tools/advisor_gemini.py:51-52.
46. Advisor preparation pipeline (no model call): web/tools/refresh_all.py:650-657 (advisor_analysis.py --prepare).

## Manual and digest paths found (sizes in bytes; contents not opened)

Teacher manuals, under `C:\Users\satta\Downloads\Tradetm\anthology\others\`:
- definitive_complete_chhirag_trading_manual.md: 266,928
- definitive_complete_manas_arora_trading_manual.md: 228,721
- definitive_sakatas_homma_prakash_trading_manual.md: 101,131
- definitive_umang_stocksgeeks_trading_manual.md: 73,582
- complete_price_behaviour_momentum_trading_guidebook (2).md: 171,818
- ipo_base_chhirag_traderlion_addendum_technical_spec.md: 34,526
- Also present: manas_arora_definitive_field_manual.docx, umang_stocksgeeks_definitive_field_manual.docx, chhirag_kedia_definitive_field_manual.docx (sizes not taken).

Zip: `C:\Users\satta\Downloads\Tradetm\anthology\others-md.zip`: 311,240.

Related copies at `C:\Users\satta\Downloads\`: complete_price_behaviour_momentum_trading_guidebook.md: 109,738; complete_price_behaviour_momentum_trading_guidebook (1).md: 141,404.

Digests: `design/knowledge/` in SatMaps holds only PRIMETRADING_DIGEST_2026-09-27.md and PRIMETRADING_GAP_ANALYSIS_2026-09-27.md (no Manas, Umang, or Chhirag digest). `C:\Users\satta\Downloads\koreanguy\manas_os\design\knowledge\` holds Manas / Umang / Chhirag digests (for example ARORA_SHARDS_NUANCES.md, SG_UMANG_INTRADAY_DIGEST.md, IPO_BASES_KEDIA_DIGEST.md, SG_MBI_DIGEST.md, TRADETM_NUANCES.md, SG_IPO_TRADING_DIGEST.md; 18 files matched).

## Not checked (outside codebase scope or not verified)

- Literature figures: Dalton 94% / 92% continuation, Hurst linear-drift example, NSE small-cap bear-market benchmarks, exemplar charts (AWHCL, JYOTICNC, QUADFUTURE). Not checked; Unverified.
- Rule numbers (R##, W#.##, Row ##): the ledger files were not located, so rule text was not checked.
- Section 7.3 and 7.4 have no codebase-mapping subsections; their rules were not checked.
- Section 8.4 Dalton PDF pages 121-171 and 191-216 missing text layer: not checked.
- Teacher manual content and whether the .md files are text or binary: not opened (Unverified).
- Whether the 08:30 / 20:30 renew task is registered on this machine: not queried (Unverified).
- Two-close EMA21 rule (R55 vs R81) inside archetypes.py: not traced.
- "velocity" and fusion tokens in features.py and theme_tells.py: not read line by line.
- Pre-open parser (row 134) and ATR search (row 26) were limited to the files listed.
- Environment override: risk_profile.load() also reads env SATMAPS_RISK_PROFILE; the environment was not inspected (Unverified). The ULTRA_HIGH result assumes no override.

## Risks

- NOT FOUND and absent rows rest on token searches. A feature under another name could exist outside the searched files (scope stated per row).
- The live risk profile can be overridden by env SATMAPS_RISK_PROFILE, which was not inspected. The 2% (ULTRA_HIGH) figure is the config-file value.
- Line numbers are current as of this read (2026-11-01). Other edits in the working tree (many modified files in git status) may move them.
- Not done: SatMaps/TASKS.md was not updated, because this task was read-only (CLAUDE section 12 asks for it).
- Several rows mark "Likely:" or "Unverified:" where a full trace was not run; these are flagged in the Note column.
