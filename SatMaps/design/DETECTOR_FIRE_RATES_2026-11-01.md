# Detector fire rates, 120 sessions to 2026-10-30 (2026-11-01)

Question: are the five production detectors that fired on 0 of 1,531 stocks on 2026-10-30 broken, or just rare?
Answer: none is broken. Every gate matches its spec wording or a spec-sanctioned exclusion. Four are rarer than the 0.05% line and one is rare by design. The zero on 2026-10-30 is one session, not evidence of breakage.

Probe: `tools/testlab/probe_detector_rates.py` (read-only). Window: 120 sessions, 2026-05-11 to 2026-10-30. Universe: stocks liquid as of each session (`sd.liq(t)`, same rule as `w4c_common.load_ctx`). Liquid stock-days: **176,669** (mean 1,472 per session). 0.05% of that is 88 stock-days.

Classification rule: fire rate >= 0.05% of liquid stock-days = RARE-BY-DESIGN; below 0.05% = SPEC-TOO-STRICT; BUG only when a gate is provably wrong vs spec (sign, units, lookback, always-false, or an always-None field). No BUG found.

## Fire rates, all detectors

| detector | family | evaluated | fired | rate % | mean fires/session | max/session | sessions with 0 |
|---|---|---:|---:|---:|---:|---:|---:|
| flag | classic | 176,669 | 4,489 | 2.5409 | 37.41 | 74 | 0 |
| pennant | classic | 176,669 | 748 | 0.4234 | 6.23 | 19 | 6 |
| cup_handle | classic | 176,669 | 48 | 0.0272 | 0.40 | 2 | 77 |
| inside_cluster | classic | 176,659 | 1,859 | 1.0523 | 15.49 | 67 | 1 |
| ma50_pullback | classic | 176,595 | 1 | 0.0006 | 0.01 | 1 | 119 |
| three_weeks_tight | classic | 176,669 | 15,539 | 8.7955 | 129.49 | 260 | 0 |
| gap_go_eod | classic | 175,622 | 154 | 0.0872 | 1.28 | 6 | 37 |
| breakout_confirmed | classic | 176,669 | 573 | 0.3243 | 4.78 | 19 | 7 |
| ma_reclaim_after_failed_bo | classic | 176,669 | 246 | 0.1392 | 2.05 | 10 | 23 |
| bos | smc | 176,668 | 1,603 | 0.9073 | 13.36 | 38 | 3 |
| choch | smc | 176,668 | 1,551 | 0.8779 | 12.93 | 58 | 1 |
| choch_down | smc | 176,668 | 2,057 | 1.1643 | 17.14 | 141 | 2 |
| order_block | smc | 176,669 | 3,146 | 1.7807 | 26.22 | 113 | 0 |
| fvg | smc | 176,669 | 23,243 | 13.1562 | 193.69 | 367 | 0 |
| ema50_break_retest | smc | 176,600 | 14 | 0.0079 | 0.12 | 2 | 107 |
| ema50_overhead_ceiling | smc | 176,595 | 12,259 | 6.9390 | 102.16 | 594 | 0 |
| ema50_extension_veto | smc | 176,595 | 11,100 | 6.2829 | 92.50 | 189 | 0 |
| mtf_ladder | smc | 169,172 | 78,358 | 44.3530 | 652.98 | 942 | 0 |
| volume_profile | smc | 173,083 | 19,037 | 10.7755 | 158.64 | 312 | 0 |
| t1_late_lift_deliv | micro | 156,824 | 223 | 0.1262 | 1.86 | 6 | 22 |
| t1b_nav_fix_post_rms_sweep | micro | 3,982 | 43 | 0.0243 | 0.36 | 23 | 117 |
| t2_washout_absorb | micro | 169,996 | 212 | 0.1200 | 1.77 | 14 | 37 |
| t3_coil_tickets | micro | 156,943 | 40 | 0.0226 | 0.33 | 3 | 89 |
| t3_kyle_inverse | micro | 156,971 | 26 | 0.0147 | 0.22 | 2 | 97 |
| t4_deal_day | micro | 176,669 | 38 | 0.0215 | 0.32 | 3 | 91 |
| t5_short_cover | micro | 8,343 | 4 | 0.0023 | 0.03 | 1 | 116 |
| t5a_short_build | micro | 8,343 | 60 | 0.0340 | 0.50 | 7 | 91 |

Note on ma50_pullback: the 1 fire above uses the detector as coded, which passes the RS63 leg when RS63 is missing. A separate pass (`--ma50-rs63`) computes RS63 as of each session (ordinal rank of the 63-session return inside the stocks liquid that day). It treats missing RS63 as a fail. Result: 1 strict fire in 176,669 stock-days, identical. RS63 is missing on 5,360 stock-days and below 70 on 119,894. The RS leg does not explain the rarity.

## Input availability (stock-days missing, whole window)

dvz 6,649 (3.8%); tz 593 (0.3%); adr 69; auction-close rows 13,014 (7.4%, F&O from 2026-08-03). No input is always None, so no field-level BUG.

## Funnels (sequential, cumulative; consistency mismatches = 0 on all five)

Each funnel's full pass equals the detector's own `fired` on every stock-day.

### cup_handle_at (48 fires, 0.0272%)

| gate | passed | dropped |
|---|---:|---:|
| evaluable (t >= 35) | 176,669 | 0 |
| peak early enough (cup start <= t-34) | 109,751 | 66,918 |
| cup low not the last bar | 100,346 | 9,405 |
| handle 5-15 sessions since rim | 24,721 | 75,625 |
| cup 30-150 sessions | 19,125 | 5,596 |
| cup depth 12-35% | 11,497 | 7,628 |
| U shape (cup low in middle 60%) | 6,482 | 5,015 |
| right rim >= 80% of depth | 2,227 | 4,255 |
| handle low in upper third | 238 | 1,989 |
| handle high <= peak | 238 | 0 |
| handle VDU <= 0.65 | 48 | 190 |

Spec: plan s.C gives 30-150 sessions, depth 12-35%, handle 5-15 sessions upper third, VDU. The U-shape and 80% right-rim gates are in the code and docstring but not in the one-line spec. Classification: SPEC-TOO-STRICT.

### ma50_pullback_at (1 fire, 0.0006%; RS63 leg computed, see above)

| gate | passed | dropped |
|---|---:|---:|
| zone evaluable | 176,595 | 74 |
| zone TREND (slope >= 0.08 ADR/day, <= 1 cross in 20) | 31,065 | 145,530 |
| close within 0 to 0.5 ADR above EMA50 | 420 | 30,645 |
| drawdown from 20d high >= 3 ADR | 356 | 64 |
| pullback VDU <= 0.65 | 56 | 300 |
| reclaim DCR >= 0.60 | 1 | 55 |
| weekly close > rising 20-week EMA | 1 | 0 |
| RS63 >= 70 (missing = fail) | 1 | 0 |
| close > EMA50 | 1 | 0 |

Spec: plan s.C and QS 6.6 match each threshold. Classification: SPEC-TOO-STRICT. The 0.5 ADR proximity gate combined with the TREND gate is the bottleneck.

### ma_reclaim_after_failed_bo_at (246 fires, 0.1392%)

| gate | passed | dropped |
|---|---:|---:|
| evaluable | 176,669 | 0 |
| Bar0 close > prior 20d high | 13,039 | 163,630 |
| Bar0 DCR >= 0.70 | 9,408 | 3,631 |
| Bar0 volume z >= 1.5 | 4,953 | 4,455 |
| Bar0 impulse >= 3 ADR in 63 sessions | 4,593 | 360 |
| failure: close back under level or EMA20 (k=2..3) | 1,235 | 3,358 |
| today close above level AND EMA20 | 323 | 912 |
| first reclaim | 246 | 77 |

Spec: QS 6.9 item 1.5 says "the first close back above that MA". The code requires close above both the breakout level and EMA20. This is a wording ambiguity, not a BUG; the orchestrator should decide. Classification: RARE-BY-DESIGN (fires on 97 of 120 sessions).

### ema50_break_retest_at (14 fires, 0.0079%)

| gate | passed | dropped |
|---|---:|---:|
| evaluable | 176,600 | 69 |
| EMA50[t] >= EMA50[t-3] | 91,900 | 84,700 |
| retest DCR >= 0.60 | 29,957 | 61,943 |
| retest close > EMA50 | 29,602 | 355 |
| retest low within 0.4 ADR of EMA50 | 8,588 | 21,014 |
| pullback VDU <= 0.65 | 1,808 | 6,780 |
| displacement 2-8 sessions back (cross, body >= 75%, dvz >= 1), held above EMA50 | 18 | 1,790 |
| first touch (one visit; depleted >= 3 stops) | 14 | 4 |

Spec: QS 6.6 item 4 gives steps 1-3. The first-touch gate is spec-sanctioned by QS 6.8 item 1 (`zone_touch_count == 1` for EMA50_BREAK_RETEST). Classification: SPEC-TOO-STRICT.

### t3_coil_tickets (40 fires, 0.0226%)

| gate | passed | dropped |
|---|---:|---:|
| evaluable (not an auction-close row) | 163,655 | 13,014 |
| inputs present | 156,943 | 6,712 |
| NR7 or inside day | 40,327 | 116,616 |
| 3-day span <= 1.1 ADR | 8,613 | 31,714 |
| ticket z >= 1.5 | 284 | 8,329 |
| delivery z >= 1.5 | 44 | 240 |
| abs(return) < 0.5 ADR | 40 | 4 |

Spec: plan s.C and QS 6.7 item 3 match every threshold. Auction-close exclusion is spec-sanctioned ("NaN or split on F&O auction-close rows"). Classification: SPEC-TOO-STRICT.

## Classification

| detector | rate | class | fix |
|---|---:|---|---|
| cup_handle_at | 0.0272% | SPEC-TOO-STRICT | none (no BUG) |
| ma50_pullback_at | 0.0006% | SPEC-TOO-STRICT | none (no BUG) |
| ma_reclaim_after_failed_bo_at | 0.1392% | RARE-BY-DESIGN | none (spec-wording question on "back above") |
| ema50_break_retest_at | 0.0079% | SPEC-TOO-STRICT | none (no BUG) |
| t3_coil_tickets | 0.0226% | SPEC-TOO-STRICT | none (no BUG) |

## Fixes

None. No BUG found, so no edit to `web/tools/structure.py`. `pytest web/tools/test_structure.py` ran after the probe work: **47 passed**.

## For the orchestrator (decisions, not changed here)

1. Whether to loosen the four SPEC-TOO-STRICT detectors. The spec thresholds are the binding gates.
2. ma50 detector passes when RS63 is missing (`rs is None or rs >= 70`, docstring says so). Spec says RS63 >= 70. Tiny effect (3% of stock-days), but it is a documented design choice.
3. ma_reclaim "back above that MA": code requires both level and EMA20. Decide the spec wording.
4. t3 excludes all F&O auction-close rows (7.4% of stock-days). Spec allows it; biggest sample cost for t3.

Risks: the probe universe is liquid as of each session; rs_quality uses the last-session universe for RS63, so the RS63 percentile here can differ slightly from the nightly value. The probe was run on 2026-10-30 data only.

## v2 recalibration (2026-11-01, attr-satmaps-detector-recal-20261101-001)

Target band: 0.1-0.5 % of liquid stock-days over the same 120 sessions, never above 2 %. Probe: `tools/testlab/probe_detector_rates.py --session 2026-10-30 --n 120` (full run, 1,485 s, 0 funnel mismatches on all five). v1 parameters are kept as `CUP_PARAMS['v1']`, `MA50_PARAMS['v1']`, `BR_PARAMS['v1']`, `T3_PARAMS['v1']` in `web/tools/structure.py`; v2 is `DEFAULT_VERSION`.

| detector | v1 rate % (fired) | v2 rate % (fired) | gates removed / changed (v1 -> v2) |
|---|---:|---:|---|
| cup_handle_at | 0.0272 (48) | 0.1081 (191) | U-shape, right rim >= 80 %, handle high <= peak removed as filters (kept as output `flags`); VDU 0.65 -> 1.00. Spec gates kept: 30-150 sessions, depth 12-35 %, handle 5-15 sessions, handle low in upper third. |
| ma50_pullback_at | 0.0006 (1) | 0.1058 (187) | close-to-EMA50 cap 0.5 -> 2.0 ADR; pullback VDU 0.65 -> 0.90; reclaim DCR 0.60 -> 0.40. RS63 >= 70 not applied in this probe (as in v1). |
| ema50_break_retest_at | 0.0079 (14) | 0.1075 (190) | EMA50 bend: slope >= 0 -> >= -0.05 ADR/day (existing EMA50_FLAT_ADR); retest low 0.4 -> 0.8 ADR; retest DCR 0.60 -> 0.50; pullback VDU 0.65 -> 0.80; displacement body 75 % -> 50 %, delivery z 1.0 -> 0.5. Window 2-8 and first-touch rule kept. |
| t3_coil_tickets_at | 0.0226 (40) | 0.1375 (243) | 3-day span cap 1.1 -> 2.0 ADR; ticket z 1.5 -> 1.2 (EGE_W3 plan s.C line 149). Delivery z 1.5 kept. |

v2 funnels (stock-days passing each gate, cumulative from 176,669): cup_handle: upper-third handle gate drops 11,259 of 11,497, VDU drops 47. ma50_pullback: ADR cap 2.0 drops 22,394 of 31,065 trend stock-days, VDU 0.90 drops 1,278, DCR 0.40 drops 468. ema50_break_retest: displacement drops 6,905 of 7,133, first touch 38. t3_coil_tickets: ticket z 1.2 drops 29,666 of 31,436, delivery z 1.5 drops 1,479.

Caveats: ma50 rate is the probe convention (RS63 leg passes when RS63 is missing). The strict RS63 pass (`--ma50-rs63`) was started and stopped before it finished, so its v2 number is not measured here; v1 strict was 1 fire. The probe window is one session's universe (2026-10-30). The v2 thresholds are chosen to reach the band, not validated: UNTESTED.
