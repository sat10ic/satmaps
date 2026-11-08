# Candidate-setup discovery study, 2026-10-28

Status: EXPLORATORY and UNPROVEN by construction. Nothing here is a registry input, and no cell is called proven. Script `tools/testlab/study_candidates.py`, numbers `design/data/candidate_setups/results.json`, tests `tools/testlab/test_study_candidates.py` (12 pass, includes the look-ahead test). Markers: plain = Certain (computed in this run), `Likely:`, `Unverified:`.

## 1. Window, universe, runtime

- Signal sessions: 250, 2025-10-21 to 2026-10-27 (2026-10-20 is an NSE holiday). The last 5 sessions have no full 5-bar forward window, so statistics use signals up to 2026-10-19; those 5 appear only in section 4.
- Regime share of the 250 sessions: FLUSH 27, STRIKE 25, RECOVERY 59, NORMAL 139. Market ER15: CHOP 95, MIXED 42, TRENDING 113.
- Universe: EQ series on the signal day and the prior 20 prints (no BE/BZ), 20-session median turnover >= Rs 5 Cr, close >= Rs 20, not an ETF, no corporate-action adjustment in the prior 130 sessions, signal day not circuit-locked. Median 846 names per session; 209,523 stock-days scored for the control pool.
- Runtime 227 s, under the 60-minute cap, so the full 250 sessions ran.
- Method: entries E1 buy-stop above the signal-day high, E2 next open, E3 limit (0.75 ADR below close; family 2 uses 3% below close); exits from `snipe_ledger.resolve_trade`, net of `tier_costs`. One stop rule everywhere: min(5-session low x 0.998, close - 1.5 ADR). Control = every other liquid stock-day of the same session and liquidity tier under the same entry, stop and exit (the exact expectation of random matched entries). Lift = event net R minus that control, paired per event. CI95 and p: date-clustered bootstrap, 2000 resamples (the brief said 200; 2000 so p can resolve below 0.005). BH-FDR over all 51 declared (family, entry, exit) cells (44 testable, 7 underpowered counted at p=1).
- Added check: lift in ADR units too, because a larger risk denominator shrinks negative R toward zero and can fake lift. PROMISING = R-lift CI95 > 0, both halves > 0 and ADR-unit lift CI95 > 0; UNSTABLE = R-lift CI95 > 0 but a half or the ADR check fails.
- Validation vs the repo's scalar code (60 stock-days): ADR, dvz, tz, LS, DCR, RSI2 max abs error 0.0; footprint class agreement 100%.

Key fact: random longs lose in this window (control mean net R about -0.05 to -0.20R in most cells). Lift is the meaningful number; most absolute means below are negative.

## 2. Results by family (best cell by lift)

Mean R = family net R; regime = mean R in FLUSH/STRIKE/RECOVERY/NORMAL; half = mean R first/second 125 sessions; q = BH q over 51 cells.

| Family | Doc | N | Ses | Best E/X | Mean R | Lift [CI95] | Regime mean R F/S/R/N | Half 1/2 | q | Verdict |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 WASHOUT_RSI2 | Quant.txt 1A | 1085 | 192 | E3/X4 | +0.018 | +0.164 [+0.065, +0.256] | +0.15/+0.10/-0.08/-0.01 | +0.00/+0.03 | 0.0064 | PROMISING |
| 2 CAPITULATION_BEAR | Quant.txt 1A.2 | 669 | 144 | E3b/X4 | -0.427 | -0.163 [-0.590, +0.134] | -0.13/+0.22/-0.50/-0.79 | -0.66/+0.02 | 0.6075 | NO EDGE SEEN |
| 3 UR_RECLAIM_21_50 | critique s12/s14, ytd ba | 228 | 102 | E1/X1 | -0.059 | +0.030 [-0.056, +0.116] | +0.05/-0.25/-0.04/-0.04 | -0.13/-0.03 | 0.6546 | NO EDGE SEEN |
| 4 DEP_FLAG_D3_D8 | EP playbook s3, blueprin | 18 | 14 | E1/X3 | +0.014 | +0.076 [-0.046, +0.205] | —/—/-0.02/+0.02 | -0.12/+0.14 | 1.0 | UNDERPOWERED |
| 5 EP_DAY1_EOD | EP playbook s2 Method 2 | 102 | 39 | E2/X6 | -0.073 | +0.097 [-0.019, +0.212] | +0.14/+0.36/-0.12/-0.08 | -0.06/-0.08 | 0.2336 | NO EDGE SEEN |
| 6 PRESENCE_T1 | PES s9.1 | 2403 | 242 | E2/X6 | -0.073 | +0.068 [+0.041, +0.097] | -0.07/-0.11/-0.01/-0.09 | -0.09/-0.06 | 0.0043 | UNSTABLE |
| 7 PRE_RESULTS_PRESENCE | owner thesis | 100 | 54 | E2/X2 | -0.070 | +0.063 [-0.071, +0.199] | -0.46/+0.18/-0.07/-0.05 | -0.05/-0.08 | 0.5517 | NO EDGE SEEN |
| 8 SHORT_MOMENTUM_BURST_2D | owner: short momentum bu | 85 | 65 | E2/X1 | -0.122 | +0.000 [-0.088, +0.091] | +1.53/-0.53/-0.14/-0.12 | +0.01/-0.18 | 1.0 | NO EDGE SEEN |
| 9 HEAVY_DELIVERY_UP_T1 | footprint HEAVY_DELIVERY | 3418 | 241 | E2/X6 | -0.062 | +0.077 [+0.050, +0.104] | -0.02/-0.04/-0.01/-0.09 | -0.06/-0.06 | 0.0043 | UNSTABLE |
| 10a UR_RECLAIM_21_50/CHOP | Kaufman ER switch, Quant | 98 | 43 | E1/X1 | +0.003 | +0.086 [-0.057, +0.218] | -0.22/-0.15/+0.06/+0.01 | -0.19/+0.04 | 0.4324 | NO EDGE SEEN |
| 10b BREAKOUT20_CONTROL/TREND | Kaufman ER switch | 1402 | 106 | E2/X3 | -0.136 | +0.076 [+0.040, +0.115] | -0.05/-0.14/-0.24/-0.12 | -0.09/-0.17 | 0.0043 | UNSTABLE |
| 11a IPO_WINDOW_D15_75 | critique s12, archetypes | 60 | 47 | E1/X6 | -0.092 | +0.354 [+0.122, +0.888] | -0.66/+0.29/-0.12/-0.04 | -0.09/-0.09 | 0.0043 | UNSTABLE |
| 11b IPO_WINDOW_D95_150 | critique s12, archetypes | 25 | 23 | E1/X3 | +0.070 | — — | — | +0.31/-0.06 | 1.0 | UNDERPOWERED |
| 12 THEME_LS_BREADTH_IGNITION | QUANT spec 5.1 | 25 | 12 | E2/X1 | +0.037 | -0.013 [-0.217, +0.250] | +0.25/+0.32/+0.15/-0.23 | +0.16/-0.27 | 1.0 | UNDERPOWERED |

BH at 10%: 20 of 51 cells survive, in 5 families: BREAKOUT20_CONTROL|TREND, HEAVY_DELIVERY_UP_T1, IPO_WINDOW_D15_75, PRESENCE_T1, WASHOUT_RSI2. Of those, only WASHOUT_RSI2 (5 cells) and one HEAVY_DELIVERY_UP cell also pass the ADR-unit check; PRESENCE_T1 and the 20-day breakout survive FDR on R but their ADR-unit lift is about zero or negative, so the R-lift is a denominator effect, not an edge.

Signal counts and fill rates:

| Family | Raw | Cooldown | Resolved | Fill by entry |
|---|---|---|---|---|
| WASHOUT_RSI2 | 22385 | 5342 | 5249 | E3:21% E2:100% |
| CAPITULATION_BEAR | 27481 | 4099 | 3695 | E3b:18% |
| UR_RECLAIM_21_50 | 981 | 330 | 325 | E1:70% E2:100% |
| DEP_FLAG_D3_D8 | 164 | 62 | 60 | E1:30% |
| EP_DAY1_EOD | 159 | 109 | 102 | E1:65% E2:100% |
| PRESENCE_T1 | 8105 | 2463 | 2430 | E1:63% E2:100% |
| PRE_RESULTS_PRESENCE | 343 | 111 | 103 | E2:100% |
| SHORT_MOMENTUM_BURST_2D | 251 | 85 | 85 | E2:100% |
| HEAVY_DELIVERY_UP_T1 | 9982 | 3504 | 3457 | E1:62% E2:100% |
| UR_RECLAIM_21_50/CHOP | 448 | 141 | 141 | E1:70% E2:100% |
| BREAKOUT20_CONTROL/TREND | 6300 | 1439 | 1419 | E1:62% E2:100% |
| IPO_WINDOW_D15_75 | 135 | 78 | 78 | E1:78% |
| IPO_WINDOW_D95_150 | 73 | 32 | 32 | E1:78% |
| THEME_LS_BREADTH_IGNITION | 27 | 25 | 25 | E2:100% |

Splits on each family's best cell (descriptive, lift vs control):
- EP_DAY1_EOD (results-day reaction, E2|X6): burst EP (open < +2.5%) N 60, mean -0.032, lift +0.136 [-0.009, +0.299]; gap EP N 42, mean -0.132, lift +0.040 [-0.093, +0.174]. Neither CI excludes zero.
- PRESENCE_T1 (E2|X6): no results window N 1903 lift +0.069 [+0.037, +0.101]; results in 1-3 sessions N 73 lift +0.065 [-0.065, +0.203].
- SHORT_MOMENTUM_BURST_2D (E2|X1): dvz >= 2 N 50 lift +0.029; dvz 0 to 2 N 35 lift -0.041. No delivery effect.
- PRE_RESULTS_PRESENCE: hold through results (X2) lift +0.063 [-0.071, +0.199]; exit the session before results lift +0.041 [-0.015, +0.104]. Versus same-window names without presence: hold +0.009 [-0.141, +0.164]. N 100 over 54 sessions: the thesis is neither supported nor refuted.
- ER switch (family 10): UR reclaim in CHOP lift +0.086 (CI crosses zero); the 20-day breakout in TRENDING has R-lift +0.05 to +0.08 but ADR-unit lift about 0; in CHOP +0.02 to +0.04, CI mostly crossing zero. The chop-to-reversion, trend-to-breakout switch is not supported.

## 3. Three most promising and three clearest stop-doing cells

Most promising (all UNPROVEN):
- **WASHOUT_RSI2 E3|X4**: N 1085 filled of 5249 signals (192 sessions), fill 21%; mean +0.018R CI95 [-0.123, +0.179], median -0.505, P(win) 45%, P(>=+1R) 27%; control -0.147; lift +0.164 [+0.065, +0.256] (p 0.002, q 0.0064); halves lift +0.197 / +0.141; ADR-unit lift +0.138 [+0.079, +0.198].
- **WASHOUT_RSI2 E2|X6**: N 5239 filled of 5249 signals (242 sessions), fill 100%; mean -0.053R CI95 [-0.104, -0.003], median -0.113, P(win) 45%, P(>=+1R) 16%; control -0.120; lift +0.067 [+0.046, +0.088] (p 0.001, q 0.0043); halves lift +0.086 / +0.057; ADR-unit lift +0.121 [+0.086, +0.156].
- **HEAVY_DELIVERY_UP_T1 E1|X6**: N 2118 filled of 3457 signals (236 sessions), fill 62%; mean -0.044R CI95 [-0.077, -0.012], median -0.019, P(win) 49%, P(>=+1R) 0%; control -0.116; lift +0.072 [+0.044, +0.103] (p 0.001, q 0.0043); halves lift +0.034 / +0.100; ADR-unit lift +0.086 [+0.003, +0.160].

Reading: only the Connors-style washout (family 1) has a consistent, check-passing lift, in both halves and in ADR units. Its absolute mean net R is about zero (E3|X4 +0.018R, CI95 [-0.123, +0.179]) and negative for E2 (-0.05 to -0.06R). Lift by regime for E3|X4: FLUSH +0.19, STRIKE +0.00, RECOVERY +0.20, NORMAL +0.16, so STRIKE is where it adds nothing. It beats random washed-out-ish stocks, not zero. HEAVY_DELIVERY_UP E1|X6 passes by a thin margin (ADR-unit CI lower bound +0.003).

Stop doing (absolute mean net R CI95 entirely below zero, no relative edge):
- **CAPITULATION_BEAR E3b|X1**: N 669 filled of 3695 signals (144 sessions), fill 18%; mean -0.504R CI95 [-1.031, -0.108], median -1.058, P(win) 31%, P(>=+1R) 16%; control -0.288; lift -0.218 [-0.646, +0.059] (p 0.2089, q 0.3946); halves lift -0.412 / +0.152; ADR-unit lift -0.004 [-0.071, +0.064].
- **UR_RECLAIM_21_50 E2|X6**: N 325 filled of 325 signals (128 sessions), fill 100%; mean -0.167R CI95 [-0.254, -0.082], median -0.230, P(win) 37%, P(>=+1R) 11%; control -0.117; lift -0.050 [-0.113, +0.015] (p 0.10995, q 0.2336); halves lift -0.073 / -0.042; ADR-unit lift -0.064 [-0.166, +0.039].
- **UR_RECLAIM_21_50 E2|X3**: N 325 filled of 325 signals (128 sessions), fill 100%; mean -0.156R CI95 [-0.251, -0.067], median -0.229, P(win) 38%, P(>=+1R) 9%; control -0.118; lift -0.038 [-0.100, +0.027] (p 0.23888, q 0.4324); halves lift -0.063 / -0.030; ADR-unit lift -0.040 [-0.150, +0.065].

CAPITULATION_BEAR loses most in NORMAL (-0.79R) and fills 18%; the bear-regime rationale (index below SMA200 or FLUSH) did not rescue it, since only the FLUSH (-0.13R) and STRIKE (+0.22R, N 78) slices are not clearly negative. UR_RECLAIM (the exact Model-3 spec, room >= 1.2R) has no cell with a positive lift CI. 

## 4. Last 10 sessions (2026-10-13 to 2026-10-27), descriptive only

Names after the 5-session cooldown over the full window; forward return is close(t+k)/close(t)-1 from the signal close; (n) = names with that horizon printed.

| Family | Fired | Mean fwd 1d % | Mean fwd 3d % | Names (date, fwd 1d) |
|---|---|---|---|---|
| WASHOUT_RSI2 | 189 | -1.2 (189) | -3.6 (157) | GSPCROP 13 (-2.0%), IIFLCAPS 13 (+1.0%), JAYKAY 13 (+2.7%) +186 more |
| CAPITULATION_BEAR | 474 | -0.36 (462) | -2.73 (222) | ENTERO 13 (-1.4%), HCG 13 (+1.3%), ICICIAMC 13 (-0.8%) +471 more |
| UR_RECLAIM_21_50 | 10 | 1.21 (6) | -0.7 (6) | ELECON 13 (+10.7%), FEDDERSHOL 13 (+0.3%), SMLMAH 13 (-0.5%) +7 more |
| DEP_FLAG_D3_D8 | 2 | 0.36 (2) | -0.51 (1) | HCLTECH 21 (-0.2%), TECHM 26 (+0.9%) |
| EP_DAY1_EOD | 12 | -0.54 (7) | 0.63 (5) | HCLTECH 13 (+0.1%), ELECON 14 (+1.3%), TECHM 16 (-0.6%) +9 more |
| PRESENCE_T1 | 70 | -0.87 (57) | -1.47 (44) | BSOFT 13 (+0.7%), CMLL 13 (-5.2%), ECLERX 13 (+0.2%) +67 more |
| PRE_RESULTS_PRESENCE | 12 | 0.71 (9) | -0.54 (6) | PERSISTENT 13 (-1.5%), BAJAJHFL 14 (-0.9%), FEDFINA 14 (-1.5%) +9 more |
| SHORT_MOMENTUM_BURST_2D | 2 | -3.01 (2) | -3.61 (2) | PNCINFRA 13 (-4.4%), ACC 16 (-1.6%) |
| HEAVY_DELIVERY_UP_T1 | 117 | -0.63 (89) | -1.45 (76) | 63MOONS 13 (+1.0%), BANDHANBNK 13 (-2.0%), BSOFT 13 (+0.7%) +114 more |
| IPO_WINDOW_D15_75 | 5 | -0.78 (5) | -6.08 (5) | ESDS 13 (+5.0%), MVELECTRO 14 (-2.1%), SYMBIOTEC 14 (+0.1%) +2 more |
| IPO_WINDOW_D95_150 | 0 | — (0) | — (0) |  |
| THEME_LS_BREADTH_IGNITION | 0 | — (0) | — (0) |  |
| BREAKOUT20_CONTROL | 67 | -1.44 (58) | -3.73 (54) | AVADHSUGAR 13 (-0.2%), BALRAMCHIN 13 (-0.9%), COFORGE 13 (-0.1%) +64 more |

The ONESOURCE and ACUTAAS results-day bursts of 2026-10-27 fire EP_DAY1_EOD (no forward bars yet), and ACUTAAS fired PRE_RESULTS_PRESENCE on 2026-10-26 (+13.3% next day). The 3-day forward means are mostly negative.

## 5. Recommendation (not an action)

- Presence stack: do not promote PRESENCE_T1 (count >= 5 of 10 flags) as an entry trigger. It beats random on R (+0.04 to +0.07R) but loses money in absolute terms (every cell mean CI95 below zero) and its ADR-unit lift is about zero. Keep it as a visibility ranker; a presence name is not a buy.
- Open one lane: a washout / pullback lane (family 1) in shadow mode only, E3 limit 0.75 ADR below close with the close-above-SMA5 exit (X4), logging fills forward before any size is attached.
- No lanes for the bear capitulation variant, the UR reclaim as specified, short bursts or theme ignition (25 events).
- Need more data: EP day 1 and dEP (N 102 and 18), pre-results presence (N 100), IPO windows.
- Intraday: ORB, 15-minute and scalping families cannot be tested here (no minute bars; the Dhan token is expired). To test them, `tools/dhan_token.py` must renew the token, then the Dhan historical-data minute-candle endpoint (docs page linked in `design/missed_signals_2026-10-28/REVIEW.md`; I believe the paths are `/charts/intraday` and `/charts/historical`, Unverified offline) needs securityId from the scrip master, exchangeSegment NSE_EQ, instrument EQUITY, interval, fromDate, toDate, returning timestamp/open/high/low/close/volume; the live market feed websocket supplies first-alert timestamps. Unverified: minute-history depth and rate limits per request.

## 6. Risks and what was not tested

- Absolute edge: no cell has a mean net R CI95 above zero. Lift against random in a window where random loses is not profit.
- Stops: one generic stop (>= 1.5 ADR) for every family and control. It is wide for tight-structure setups (UR, dEP), so those families are not tested with their native stops. dEP alone adds the day-1 low.
- Denominator: a lift in R can be a risk-denominator effect; the ADR-unit check removed most of PRESENCE and breakout survivors. It is a robustness check, not a proof either way.
- Clustering: the bootstrap resamples sessions; names within one session share sector and market moves, so CIs are likely too narrow (Likely:, standard for cross-sectional events). 51 cells tested; BH assumes independence or positive dependence.
- Results calendar: the filings feed has no rows Dec 2025 to Jun 2026, so EP/dEP see only the Oct-Nov 2025 and Jul-Oct 2026 seasons; board-meeting intimations start 2025-12-01, so catalyst splits begin 2025-12-31 (earlier sessions are labelled unknown). The reaction day is the filing day for During/Pre and the next session for After/Holiday.
- Theme map is today's static taxonomy. IPO D95-150: N 25, no control. IPO D15-75 E1|X6 is heavy-tailed (ADR-unit CI [+0.13, +2.86], 60 trades): do not read it.
- Fill model: a circuit lock is a zero-range day or a 5/10/20% close on the high/low; a locked next day counts as not filled; costs are the ledger's tiered costs, no extra slippage.
- Not tested: ORB/15-min/scalping, family-specific stops, sizing or portfolio caps, any holdout, anything before 2025-10-21.
