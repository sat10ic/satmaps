# Practitioner rule specs and chop playbook (stream R1)

Date: 2026-11-04. Scope: spec only. Nothing here is backtested. Each rule is tagged so its evidence can be counted.
Answer line: chop families are specified below; most numeric thresholds are either NOT IN REPO or were fitted on one stock (PETRONET 2026, n = 8 trades) and must be range-tested before use.

## Tags and path legend

Tags on every rule row (column "Tag"):
- **R** = rule stated in a repo file (path given).
- **NIR** = NOT IN REPO. No repo source gives this number or rule.
- **PG** = PUBLISHED-GENERAL (not in repo), verify.
- **OWN** = owner's own document in Downloads (outside the repo), single-stock example.
- **SET** = value shown as a third-party indicator's default or observed setting, not a practitioner rule.

Path shorthand (all under `C:\Users\satta\Downloads\koreanguy\`):
- TR = `SatMaps\design\research\teachers\` (manas_rules.md, umang_rules.md, chhirag_rules.md, sakata_rules.md, price_behaviour_rules.md; `src\*field_manual.md` for the primary manuals)
- CAT = `SatMaps\design\research\catalogue_modern_traders.md` (sections 4.1 to 4.9, table section 5)
- VIS = `chartforge\design\research\vishnuv-20261011\` (QULLAMAGGIE_EDGE_OBSERVATIONS.md, MINERVINI_EDGE_OBSERVATIONS.md, STOCKBEE_EDGE_OBSERVATIONS.md, stockbee.md)
- TM = `manas_os\docs\Tradetm\` (Anurag Venkatakrishnan / TradeTM articles: "Setup Prioritization and EPs", "Episodic Pivots: Identify & Trade Major Turns", "Position Sizing", "On Bear Markets and Episodic Pivots", "Trade the Market You are in")
- PLAN = `SatMaps\design\research\ALPHA_RESEARCH_PLAN_2026-11-04.md` (PRIORITY section)
- OWN1 = `C:\Users\satta\Downloads\fact_check_macro_analysis_contrarian_pushback_oct_2026.md`
- OWN2 = `C:\Users\satta\Downloads\ytd_2026_backtest_proposed_regime_split_strategy_vs_breakout_baseline.md`

---

# PART A. CHOP PLAYBOOK SPECS (priority)

## A0. Shared definitions and gates

| Item | Rule to test | Tag | Source | Range to test |
|---|---|---|---|---|
| Regime label | Chop = the SatMaps EXPANDING/CHOPPY router state. Router history 2011-2026 is not yet built (PLAN R0). | R | PLAN "R0"; PLAN PRIORITY | label per date, no tuning on outcome |
| Chop episodes | 2011, 2015-16, 2018-19 (small-cap bear), 2022, 2025-26 | R | PLAN PRIORITY | report each separately and pooled |
| Liquidity floor | Daily turnover floor. Teacher examples disagree. | R | TR chhirag_rules.md CK-039; TR price_behaviour_rules.md PB-039 | Rs 5 cr, 10 cr, 25 cr (PB-039: Rs 5 cr bare minimum, Rs 25-30 cr preferred) |
| Exit-route test | Expected position / normal turnover must exit without becoming the market | R | TR chhirag_rules.md CK-040 | turnover x 1%, x 5%, x 10% |
| Risk per trade | Teacher bands disagree with owner example of 1%. Manas mature band 0.3-0.5%; Chhirag 0.05% training, 0.5% later; 1%+ is "aggressive". | R | TR manas_rules.md MA-119; TR chhirag_rules.md CK-159 | 0.3%, 0.5%, 1.0% |
| Round-trip cost | Owner assumes 0.25% round trip (STT, brokerage, GST, stamp duty, slippage). | OWN | OWN2 section 1 | 0.15%, 0.25%, 0.40% of price, converted to R by dividing by stop % |
| Ranking metric | Expectancy = P(win) x avg win - P(loss) x avg loss, in R | R | TR manas_rules.md MA-130; TR price_behaviour_rules.md PB-009 | report with win rate, payoff, top-10 trade share |

## A1. U&R / MA pullback reclaim with volume dry-up and DCR, rule-of-thirds exit

Setup definition (owner specification, one-stock template):

| Item | Rule | Tag | Source | Range to test |
|---|---|---|---|---|
| Trend filter | Close > 50-day SMA and 50-day SMA rising or flat: s50[t] >= s50[t-5] - 0.5 (price units, PETRONET) | OWN | OWN2 section 4 step 1 | slope lookback 5-20 bars; tolerance 0-1% of price |
| Trend filter support | Linear stock = above 10/20/50 DMA with aligned MAs and controlled reactions | R | TR chhirag_rules.md CK-117 | qualitative; no number |
| Pullback | At least 2 sessions touching or undercutting the 21-EMA or 50-SMA | OWN | OWN2 section 4 step 2 | 2-4 sessions; touch tolerance 0 to 0.5 ADR20 |
| Pullback support | Undercut of prior low then reclaim is the preferred entry | R | TR umang_rules.md UM-093 (no numbers) | count unspecified; test 1, 2, 3 sessions |
| Pullback support | Undercut-and-rally: obvious low undercut, no continuation, reclaim = trigger | R | TR chhirag_rules.md CK-124, CK-125 | reclaim close above MA |
| Pullback support | Luk: pullback to daily 9-EMA in a stock with 9>21>50 stack | R | CAT section 4.1 (README-derived; secondary) | 9-EMA vs 21-EMA touch |
| VDU | At least one pullback session with volume <= 0.85 x 50-day average | OWN | OWN2 section 4 step 2 | 0.50, 0.60, 0.70, 0.85, 1.00 x 50-day average |
| VDU support | Dry-up is a preference, no numeric threshold | R | TR manas_rules.md MA-050; TR umang_rules.md UM-034 | (no number in repo) |
| VDU support | Luk: pullback volume <= 0.7 x 20-day | R (Assumption in source) | CAT section 4.1 "Assumption" | 0.5-0.8 x 20-day |
| Reclaim trigger | Strong up-bar, DCR >= 0.58 (plan says 0.58-0.60), close back above the MA | OWN | OWN2 section 4 step 3; PLAN PRIORITY item 1 | DCR 0.50, 0.58, 0.65, 0.75 |
| Reclaim trigger support | Close location as context, never the colour of the bar alone | R | TR chhirag_rules.md CK-055 | (no number) |
| Room to supply | At least 1.2R between entry and prior 20-day high | OWN | OWN2 section 4 step 3 | 0.8R, 1.2R, 2.0R |
| Entry order | Not specified in source. Teacher: Anurag EP pullback enters near prior day high after a strong start | R | TM "Setup Prioritization" and "Episodic Pivots" articles | (a) next-day open (b) reclaim-bar high +1 tick (c) close |
| Stop | 1R below the lowest wick of the 3-day pullback, ~Rs 0.80-1.00 below (absolute, PETRONET) | OWN | OWN2 section 4 step 4 | express as 0.25-1.0 x ADR20 below pullback low |
| Stop support | Stop should sit where the trade thesis fails (structural) | R | TR chhirag_rules.md CK-148 | (no number) |
| Stop support | Luk stop = low of day, width < 5% and <= half ADR | R | CAT section 4.1 | <= 0.5 ADR |
| Stop support | Anurag: initial stop above 4% reduces expectancy | R | TM "Position Sizing" | cap at 2%, 3%, 4% |
| Stop support | Manas: stop width is an empirical design question | R | TR manas_rules.md MA-090 | MAE distribution test |
| Exit tranche 1 | 1/3 at +1.1 to +1.2R or first overhead supply; stop of remainder to breakeven | OWN | OWN2 section 4 step 5 | 1.0R, 1.5R, 2R, 3R |
| Exit support | Anurag: sell 30% at 4R and stop to cost (JBMA case); sell 50% at 4R (Prakash case) | R | TM "Position Sizing" | 2R, 3R, 4R |
| Exit support | Chhirag: at about 4R book 25%, realise ~1R, or move stop to breakeven | R | TR chhirag_rules.md CK-109 | 2R, 3R, 4R |
| Exit support | Jeff Sun: 33% at >2R in days 0-2 (or day 3) | R (Likely; X posts) | CAT section 4.3 | 2R |
| Exit tranche 2 | 1/3 when 21-EMA stretch mag >= 3.8% | OWN | OWN2 section 4 step 5 and section 6 | 1.5x to 3.0x ADR20 above 21-EMA (see A8: fitted on one stock) |
| Exit tranche 2 note | Owner text calls 3.8% "~2 x ADR20"; PETRONET ADR20 = 2.07% gives 2 x ADR20 = 4.14%, so the two statements disagree | OWN | OWN2 section 4 | flagged |
| Exit support | Sun: sell 33% at 10x ATR% from 50MA; 33% beyond day 4 at 8-10x | R (Likely) | CAT section 4.3 | 8x, 10x ATR% from 50MA |
| Exit support | Do not buy extended: > 4x ATR% above 50MA | R | CAT section 5 row 13 (Sun, J Law) | 3x, 4x, 5x |
| Exit tranche 3 | Runner trails 10-EMA on closing basis | OWN | OWN2 section 4 step 5 | 9, 10, 20 EMA close |
| Exit trail support | Luk 9-EMA; Sun 10-MA after day 4; Chhirag 10-DMA; Umang 20-EMA close break | R | CAT 4.1, 4.3; TR chhirag_rules.md CK-119; TR umang_rules.md UM-116 | 9/10/20 |
| Market filter | Stock-level only in owner spec. Teacher market states: breadth mode and sector. | R | TR manas_rules.md MA-029, MA-032; TR umang_rules.md UM-087 | regime gate on/off |
| Expected results | Owner: 8 trades, win 75%, net +4.36R. Owner calc check: sum of gross blended R = +5.16R; costs at 0.25% / stop% give ~ -0.84R, so net ~ +4.32R (owner states +4.36R, difference 0.04R) | OWN | OWN2 section 4 | n = 8, one stock: insufficient |
| Expected results (teacher) | Luk win rate 22%; Flanders 31% with 3.5:1 payoff; win rate is not the metric | R | CAT 4.1, 4.5; TR manas_rules.md MA-130 | report expectancy |

## A2. Washout / capitulation stretch

| Item | Rule | Tag | Source | Range to test |
|---|---|---|---|---|
| Universe | Stock above rising 50 and 200 SMA | OWN | OWN1 section 10.1 | 50/200 slope windows 10-30 bars |
| Stretch | Price 1.5 to 2.5 x ADR20 below 21-EMA | OWN | OWN1 section 10.1 (PETRONET examples: Sep 16, Sep 22, Oct 8) | 1.0-3.0 x ADR20 |
| Oversold | RSI2 < 10 | OWN | PLAN PRIORITY item 2 | RSI2 5, 10, 15 (no teacher number) |
| Study result | WASHOUT_RSI2 +0.164R, n = 1,085 (repo study named in plan) | R (result, source file not read) | PLAN PRIORITY item 2 | reproduce before use |
| Conditions | Oversold reading more extreme than prior oversold in same decline; panic day preferred; later attempts must be more extreme | R | TR umang_rules.md UM-090, UM-091 | count of oversold events 1, 2, 3 |
| Panic day | Real flush; threshold garbled in source | R | TR umang_rules.md UM-092 | NIR number; test broad red-session % |
| Capitulation | 2-3 intense down days; 4% down-breadth very negative; panic; turn after | R | TR chhirag_rules.md CK-122 | down-day count 2, 3, 4 |
| Capitulation | Breadth down-count threshold: about 4%, not 5% (circuit distortion) | R | TR chhirag_rules.md CK-018; TR price_behaviour_rules.md PB-026 | 4% vs 5% |
| Falling knife rule | Reversal needs deceleration, failed lower continuation, long tails, strong stock/sector, defined risk | R | TR manas_rules.md MA-043 | (no numbers) |
| Entry | Limit below close, or buy after undercut and reclaim | OWN / R | OWN1 section 10.1; TR umang_rules.md UM-093 | (a) limit at -0.5 ADR (b) reclaim of prior bar high |
| Entry tranches | Anticipation tranche, confirmation tranche, optional add; split not given | R | TR umang_rules.md UM-097 | 50/50, 33/33/33 (split NIR) |
| Stop | Not given numerically. Structural: below the undercut low | R | TR chhirag_rules.md CK-148 | 0.5-1.5 x ADR20 below low |
| Stop (gap) | Enormous gap-down invalidates reversal: pass | R | TR umang_rules.md UM-094 | "enormous" NIR; test > 2 x ADR gap |
| Exit | First close above 5-SMA; or stretch target | OWN | OWN1 section 10.1 | 5-SMA close; 21-EMA; stretch back to 0 |
| Exit (teacher) | Book most of position; parabolic bounce is short-term, not a new trend | R | TR chhirag_rules.md CK-123 | percent NIR; test 50%, 75%, 100% |
| Regime | Flash crash (fast, leadership recovers) vs bear (slow, leadership breaks) | R | TR chhirag_rules.md CK-026 | recovery speed in days |
| Relative resilience | Compare stocks by damage in correction: hold 20-DMA, refuse new lows | R | TR manas_rules.md MA-042 | drawdown vs index in window |

## A3. dEP, days 3 to 8

| Item | Rule | Tag | Source | Range to test |
|---|---|---|---|---|
| Window | Days 3-8 after the event (plan) | OWN / PLAN | PLAN PRIORITY item 3 | 2-5, 3-8, 1-10 |
| Window support | Trade day 2-5 after day-1 reaction (1-2 days direction) | R | CAT section 5 row 14 | 2, 3, 5 |
| Window support | First pullback 1-10 days after the EP; pullbacks offer better entries | R | TM "Setup Prioritization" article | 1-10 |
| Window support | Swing trader waits a few days after a meaningful gap | R | CAT section 5 row 3 (J Law GAP 00:14:16) | 2-8 (PARTIAL) |
| Eligibility | Turnover >= Rs 20 cr | OWN / SatMaps gate | PLAN PRIORITY item 3; CAT 4.5 "SatMaps EP gates" | 10, 20, 35 cr |
| Eligibility | Exclude circuit-locked day 1 | R | TM "Episodic Pivots" (skip if gap plus ORH > 12%, circuit restrains); SatMaps archetypes.py (CAT 4.5) | gap+ORH cap 10, 12, 15% |
| Eligibility | Exclude > 15% run-up before announcement | OWN / NIR | PLAN PRIORITY item 3; OWN1 section 9B (anecdote, one stock, not a rule) | 10%, 15%, 20% over 10 sessions |
| Eligibility | Market-cap floor, Anurag excludes < Rs 300 cr | R | TM "Episodic Pivots" article | 300 cr; none |
| Eligibility | Neglected stock: base or downtrend before event; consolidation performs better | R | TM "Episodic Pivots" article | qualitative |
| Setup | Tight flag above day-1 VWAP/low on shrinking volume | OWN / R | PLAN PRIORITY item 3; TR chhirag_rules.md CK-095 (first daily pullback with weak reaction) | flag length 3-10 sessions |
| Setup | Post-event reassessment: tight shelf with no downside, or base and break | R | TR chhirag_rules.md CK-103 | qualitative |
| Setup | Pullback to 10/21 EMA after EP: tight or negative bar close near MA, entry near prior day high, stop near day low | R | TM "Episodic Pivots" article | 10 vs 21 EMA |
| Entry | Break of flag high; or opening-range trigger | R | TR chhirag_rules.md CK-093, CK-094 | first 5-minute high vs flag high |
| Stop | Below day-1 low or flag low | R | TM EP article ("day low stop"); CK-148 | day-1 low vs flag low |
| Stop width | 2-4% stop, win rate 40-60% (Anurag's own day-trade data) | R | TM "Episodic Pivots" article | 2%, 3%, 4% |
| Exit | 10-EMA or 20-EMA close | R | CAT section 4.5 (Flanders), 4.3 (Sun, Ariel) | 10 vs 20 |
| Exit partial | Sell 1/3 at day 3 (Flanders dEP-A arm) | R (verification not run) | CAT section 4.5 (test in W26 unverified) | day 3 vs none |
| Expectation | EPs are < 10% of trades but > 35% of returns (Anurag, 2 years). Holding with "all or nothing" won in his deep dive | R | TM "Episodic Pivots" article | top-10 trade share |
| Expectation | 10-20 strong EPs per year (Anurag) | R | TM "Episodic Pivots" article | n per year |
| Indian data | Most NSE EPs follow after-market results; day 1 = next session | R | TM "Setup Prioritization" article | define day 1 from results timestamp |

## A4. Down-day resilience and RS new high before price

| Item | Rule | Tag | Source | Range to test |
|---|---|---|---|---|
| Down-day definition | Index down > 0.5% on the day (DDR20 test day) | OWN | PLAN PRIORITY item 4 | 0.5%, 1.0% (NIR) |
| Behavioural RS | Market falls hard, stock barely declines; sector weak and stock holds tight range; refuses to undercut support | R | TR chhirag_rules.md CK-044; TR price_behaviour_rules.md PB-043 | index down threshold 0.5-1.5% |
| Relative resilience | Future leaders hold 20-DMA, refuse new lows, recover intraday damage | R | TR manas_rules.md MA-042 | days to regain 20-DMA |
| RS matters in weak tape | RS is most informative in weak markets | R | TR umang_rules.md UM-012 | (no number) |
| RS line definition | RS line = stock / benchmark ratio and its slope; RS rating = multi-window percentile | R | TR chhirag_rules.md CK-300 | 63, 126, 252-bar windows |
| RS new high | RS line at new high before price makes new high | R (Stockbee indicator text) | VIS stockbee.md ("RS New High detection"); VIS STOCKBEE_EDGE_OBSERVATIONS | window 52w, 126d |
| RS rating threshold | Stockbee min 80, strong 90 (IBD-style) | SET | VIS STOCKBEE_EDGE_OBSERVATIONS | 70, 80, 90 |
| RS threshold (others) | Ariel >= 70; Flanders "every stock traded had RS >= 98" (observation); Sakata TIB > 80 | R | CAT 4.4, 4.5; TR sakata_rules.md (TIB RS > 80) | 70, 80, 90, 98 |
| Entry | Buy pullback reclaim on that leader | R | TR chhirag_rules.md CK-118 | (no number) |
| Market-dependent caution | Market-dependent breakouts lose quality fast when index weakens | R | TR chhirag_rules.md CK-047; PB-047 | index weak gate |

## A5. IPO windows, d15-75 and d95-150, blackout d160-195

| Item | Rule | Tag | Source | Range to test |
|---|---|---|---|---|
| Windows | d15-75 and d95-150 above listing-day AVWAP | R (SatMaps windows) | CAT section 4.6 (`ipo_windows`, SatMaps code); path not read | keep as stated; test +/- 10 sessions |
| Listing candle | Hold upper part of listing candle; > 50% retrace = weak; IPO-day low violated and reclaimed | R | TR umang_rules.md (lines 622-630) | 50% retrace |
| IPO not a setup | A new IPO is not itself a setup; needs base, tightness, supply absorption, trigger, liquidity | R | TR price_behaviour_rules.md PB-051, PB-052 | (no number) |
| Pre-emptive IPO entry | Starter after shakeout and reclaim; shakeout low is structural invalidation; 5-6% stop may be acceptable | R | TR price_behaviour_rules.md PB-053 | 5%, 6% |
| No invented IPO checklist | Do not invent IPO thresholds; no canonical checklist | R | TR price_behaviour_rules.md PB-055 | (warning) |
| IPO exit example | +15-20% sell half; remainder trails 10/20 EMA | R | TR umang_rules.md UM-118 (example only) | 15%, 20% |
| Falling-market IPO | IPO, EP, gap or event strength can work in a weak tape | R | TR umang_rules.md UM-087 | regime gate |
| Blackout d160-195 | Pre-IPO PE/VC lock-in cliff | OWN1 | OWN1 section 8B. Not in any teacher ledger (NIR) | blackout 150-200 |
| Lock-in dates | Pre-IPO non-promoter lock-in 6 months; anchor 50% at 30 days and 50% at 90 days | PG | SEBI ICDR (not in repo). Verify before use | verify |
| Unit ambiguity | Units of "d" (calendar days or trading sessions) are NOT stated anywhere. 180 calendar days is about 125 sessions; 180 sessions is about 8.5 months | OWN1 / PLAN | PLAN PRIORITY item 5 | fix unit before coding: test both |
| Owner valuation claims | "60x to 120x P/E" for 2025-26 IPOs | OWN1 | OWN1 section 8A | Unverified, do not use as rule |

## A6. Four-pillar model (feature diet)

| Item | Rule | Tag | Source | Range to test |
|---|---|---|---|---|
| Pillar 1 | Distance from 21-EMA / 50-SMA in ADR units | OWN | OWN1 section 10.3 | 0-3 x ADR20 |
| Pillar 2 | Pullback volume dry-up | OWN / R | OWN1 section 10.3; TR manas_rules.md MA-050 (preference only) | rv 0.5-1.0 |
| Pillar 3 | Reclaim DCR | OWN | OWN1 section 10.3 | DCR 0.5-0.8 |
| Pillar 4 | Liquidity tier | OWN / R | OWN1 section 10.3; TR chhirag_rules.md CK-039 | tiers per A0 |
| Weights and cut-offs | Not in any source | NIR | none | rank IC, no fixed weights |
| Ablation test | Out-of-sample predictive power on 5- and 10-day forward return, chop regimes only, for every SatMaps feature; compare the 4 pillars vs the full set | OWN / PLAN | OWN1 section 10.3; PLAN PRIORITY item 6 | rank IC, top-decile spread, n per episode |
| Teacher caution | Multicollinearity; many indicators contradict each other | R | TR chhirag_rules.md CK-059 (multidimensional check, needs one judgement) | ablation decides |

## A7. Baseline: pivot breakout (20-day high)

| Item | Rule | Tag | Source | Range to test |
|---|---|---|---|---|
| Trigger | Buy when price breaks prior 20-day high while Close > 50-SMA | OWN | OWN2 section 3 | 20, 40, 60 bar high |
| Stop | 2.55% below entry (PETRONET geometry) | OWN | OWN2 section 3 | 1.0-3.0 x ADR20 |
| Target | +2.07R | OWN | OWN2 section 3 | 1.5R-3R |
| Teacher caution | Breakout buying at resistance fails in chop | R | TR price_behaviour_rules.md PB-017 (breakouts need sustained demand) | regime split |

## A8. Thresholds fitted on one stock (PETRONET 2026): give a range to test

Every threshold below came from one stock over 192 sessions and a total of 8 trades. The owner's own document says the rules were shaped on the same data (PLAN PRIORITY). None may be used as a parameter value until tested on the universe with walk-forward splits.

| Threshold | Value in owner document | Fitted on | Range to test (replace the point value) |
|---|---|---|---|
| Volume dry-up on pullback | rv <= 0.85 | PETRONET 2026 (n = 8) | 0.50 to 1.00 |
| Reclaim close quality | DCR >= 0.58 (plan: 0.58-0.60) | PETRONET 2026 | 0.50 to 0.75 |
| Stretch exit | mag >= 3.8% (owner also says ~2 x ADR20) | PETRONET 2026 | 1.5 to 3.0 x ADR20 (ADR20 = 2.07% for PETRONET, so 3.8% = 1.84 x ADR20) |
| Room to first supply | >= 1.2R | PETRONET 2026 | 0.8R to 2.0R |
| Tranche 1 | +1.1 to +1.2R | PETRONET 2026 | 1.0R to 3.0R (teachers: 2R, 3-5R, 4R) |
| Stop | Rs 0.80-1.00 below 3-day low | PETRONET price level | 0.25 to 1.0 x ADR20 |
| Trend slope | s50[t] >= s50[t-5] - 0.5 | PETRONET price units | 5-20 bar slope, tolerance 0-1% |
| Strict gate | ER60 >= 0.314; ADRMAX >= 6% (Model 1) | PETRONET 2026 (ER60 peaked at 0.261) | ER60 0.20 to 0.40 in the ablation, not as a hard gate |
| Risk per trade | 1% | assumption | 0.3% to 1.0% (teacher bands) |

---

# PART B. PRACTITIONER RULE SPECS (original R1 scope)

Fields per setup: universe, definition, entry, stop, exits, sizing, regime, expectations. Where a field is not in a source it is marked NIR.

## B1. Qullamaggie (Kristjan Kullamagi)

Sources: CAT section 4.9 (EP rules relayed from web, grade C); CAT section 5 row 4 (partials), row 6 (trail 10/20); TM "On Bear Markets" (~50% drawdowns while scaling). Primary text NOT IN REPO.

| Field | Rule | Tag | Source |
|---|---|---|---|
| Setup names | Breakout; Episodic Pivot | R (names only) | CAT 4.9 |
| Universe | NIR; ADR floor 2% and ADR risk cap 1 ADR appear only as indicator settings | SET | VIS QULLAMAGGIE_EDGE_OBSERVATIONS |
| EP gap | Gap >= 8-10% (relayed) | R (secondhand) | CAT 4.9 |
| EP volume | Volume equal to a normal day within 15-20 minutes | R (secondhand) | CAT 4.9 |
| EP neglect | Neglected 3-6 months | R (secondhand) | CAT 4.9 |
| EP entry | ORH on 1, 5 or 60-minute bar | R (secondhand) | CAT 4.9 |
| EP stop | Low of day <= 1-1.5 ADR | R (secondhand) | CAT 4.9 |
| Consolidation (indicator default) | 10 bars, range 3 ADR, MA proximity 1.25 ADR, breakout volume 1.25 x prior 20-bar average, prior advance 30% in 60 bars | SET | VIS QULLAMAGGIE_EDGE_OBSERVATIONS (indicator, not his text) |
| EP (indicator default) | Gap 8% or 4% plus 12% day move; EP volume 2.5 x; post-EP window 10 bars | SET | VIS QULLAMAGGIE_EDGE_OBSERVATIONS |
| Exits | Partials at 2R, 3R, and 8-10 x ATR extension | R (summary) | CAT section 5 row 4 |
| Trail | 10/20 MA | R (summary) | CAT section 5 row 6 |
| Sizing | NIR | NIR | none |
| Regime | NIR | NIR | none |
| Expectations | Scaling drawdowns about 50% (TM "On Bear Markets"). Win rate, payoff: NIR | R (secondhand) | TM "On Bear Markets" |
| Reliability | Indicator's own disclosure: in-sample vs out-of-sample score revision; public reconstruction is not equivalent to the claimed study | SET | VIS QULLAMAGGIE_EDGE_OBSERVATIONS |

## B2. Minervini (Trend Template, VCP, SEPA)

Sources: TR sakata_rules.md SK-017, SK-018 (7-condition version); TR chhirag_rules.md CK-073 (VCP); TR manas_rules.md MA-049; VIS MINERVINI_EDGE_OBSERVATIONS (indicator settings). Primary text (his book, interviews) NOT IN REPO.

| Field | Rule | Tag | Source |
|---|---|---|---|
| Trend template (repo version, 7 conditions) | close > 150 and 200 SMA; 150 > 200; 200 rising about 3 months (session count unspecified); 50 > 150 and 200; close > 50; close within 25% of 52w high; close >= 30% above 52w low | R | TR sakata_rules.md SK-017 |
| Trend template (published version, 8 criteria) | Adds RS rating >= 70 and uses 1-month 200-SMA rise; exact criteria not in repo | PG | not in repo; verify |
| Universe count regime | Count of qualifying stocks ~400 = bullish (universe-specific) | R | TR sakata_rules.md SK-018 |
| Minimum criteria (indicator) | 6 of 8 template criteria; composite 70 bullish / 35 bearish | SET | VIS MINERVINI_EDGE_OBSERVATIONS |
| VCP contraction | Each reaction needs less price damage; stylised -25%, -7%, -5% example | R | TR chhirag_rules.md CK-073 |
| VCP final contraction | Final contraction below ~10% (older teaching); range collapse ~70% below preceding wide range | R | TR manas_rules.md MA-049 |
| VCP lookback (indicator) | 100 bars; failed breakout detector 5 days; pivot lookback 60 | SET | VIS MINERVINI_EDGE_OBSERVATIONS |
| Stop | Fixed 7-8% classical reference | R | TR chhirag_rules.md CK-147 (O'Neil-style reference) |
| Targets (indicator) | 20 / 40 / 60% | SET | VIS MINERVINI_EDGE_OBSERVATIONS |
| Risk (indicator) | 1.5% of account; max position 10%; heat cap 15% | SET | VIS MINERVINI_EDGE_OBSERVATIONS |
| Expectations | USIC 2024 $1M+ stock +334.8% (cited by CAT 4.2) | R (secondhand) | CAT 4.2 |

## B3. Stockbee (Pradeep Bonde): EP, momentum burst, 4% breakout, anticipation

Sources: VIS stockbee.md (TradingView description and release notes of an indicator the author published, which summarises his method); VIS STOCKBEE_EDGE_OBSERVATIONS (observed settings); TM "Episodic Pivots" (quotes Stockbee's 30% sales and EPS growth rule). Primary Stockbee.com text NOT IN REPO.

| Field | Rule | Tag | Source |
|---|---|---|---|
| EP | Gap 10%+ on 2x+ average volume (description); observed input 3x, prior 50-day average | R (author summary) / SET | VIS stockbee.md; STOCKBEE obs |
| EP fundamentals | 30%+ sales and EPS growth YoY and QoQ (Stockbee rule as quoted) | R (secondhand) | TM "Episodic Pivots" |
| EP gap-size risk (author claim) | Day-1 failure 44.8% above 20% gap vs 27.5% below. Golden EP sustain 92.3% beyond 20 days | R (author claim, unverified) | VIS stockbee.md release notes |
| Momentum burst | 4%+ move on volume 40%+ above average (1.4x spike) | R (author summary) / SET | VIS stockbee.md; STOCKBEE obs |
| Quality filters | Narrow range before breakout (NR 10 days, range 5%, min 3 days); close >= 0.70 of range | SET | STOCKBEE obs |
| Prior-day cap | Prior day gain <= 2% (2LYNCH-style) | SET | STOCKBEE obs |
| Anticipation (coil) | Prior advance 15-25% (40-bar in latest notes); tight 5/10/15-day range <= 8%; 3+ NR days; volume dry-up < 60% of prior average | R (author summary) / SET | VIS stockbee.md (v2.4 notes) |
| Consolidation | 20-60 days, range 5-20% | SET | STOCKBEE obs |
| Min volume / price | 100000 shares and price 3 (observed) | SET | STOCKBEE obs |
| Price universe | $10-100 stocks; RS > 80 (author text) | R (author summary) | VIS stockbee.md |
| Bag-holder rule | Never buy after 3+ consecutive up days; exit on first down day after 3+ up days | R (author summary) | VIS stockbee.md |
| Exit | Close below 5-MA; hold 2-5 days typically for 8-40% gains | R (author summary) | VIS stockbee.md |
| Stop | NIR | NIR | none |
| Sizing | NIR | NIR | none |

## B4. Martin Luk (pullback and opening-range)

Source: CAT section 4.1 (primary article W3 and README W4; grade A for placings, method C/B). Note: the README backtest (US data) is Likely-only and unverified.

| Field | Rule | Tag | Source |
|---|---|---|---|
| Universe | ADR mostly > 5% (not hard); three scans: gappers, potent prior-day movers, 30-day leaders | R | CAT 4.1 |
| Lead / lag stack | Lead 9 > 21 > 50; lag 9 < 21 < 50 | R | CAT 4.1 |
| Setup | Pullback to at least daily 9-EMA; first pullback in a base best; AVWAP plus 9/21-EMA confluence | R | CAT 4.1 |
| Entry | Break of prior 1- or 5-minute high after first-hour flush; within 3% of low | R | CAT 4.1 |
| Stop | Low of day; width < 5% and <= half ADR; 80%+ of 2024 trades < 3.5% | R | CAT 4.1 |
| Size | 0.5-1% risk per trade; positions 20-30%; 3-4 core positions | R | CAT 4.1 |
| Exits | 9-EMA trail; partial 10-15% at 3-5R; sell into strength 3R-5R | R | CAT 4.1 |
| Regime | No longs under index 9/21-EMA (coded by README author, not quoted) | R (secondhand) | CAT 4.1 |
| Expectations | Win 22% (2025, 940 trades); 6th USIC 2024 +283.1%; 2025 +969.8% | R | CAT 4.1 |

## B5. J Law (M.E.T.S.)

Source: CAT section 4.2 (local transcripts, grade A for placings). Edge-count rule has no effect in the 5,332-event study (CAT section 6, referencing repo study).

| Field | Rule | Tag | Source |
|---|---|---|---|
| Universe | Liquidity-first; M.E.T.S. edges | R | CAT 4.2 |
| Setup | Close > SMA200 and rising; prior breakout within 20 sessions on volume >= 1.5 x (threshold not in transcripts) | R (threshold Assumption) | CAT 4.2 |
| Pullback | Volume <= 0.7 x 20-day (Assumption) | R (Assumption) | CAT 4.2 |
| Entry | Limit in zone; filled only if session low trades through | R | CAT 4.2 |
| Stop | Below zone and major MAs; 4-8% in examples | R | CAT 4.2 |
| Exit | Sell 70-75% into +2R; remainder on close below 20-MA | R | CAT 4.2 |
| Sizing | 0.3% typical, cut to 0.15% after slump; never adds larger than first entry | R (web interview) | CAT 4.2 |
| Expectations | USIC 2024 $1M+ +353.9%; 2025 +252.3% | R | CAT 4.2 |
| Edge count | Dose-response: N >= 3 vs rest +0.01R, CI -0.09 to +0.11, UNPROVEN | R | CAT 4.2 (study S2) |

## B6. Flanders, Sun, Ariel, Shannon/Caruso (briefly; all partly secondhand)

| Trader | Key rules | Tag | Source |
|---|---|---|---|
| Christian Flanders | EP from VCP/high tight flag into highs; 1R = 1% of account; monthly cap ~5R; RS >= 98 observed; 10/20 EMA trail; 31% win, 3.5:1 payoff (2024) | R (C grade for method) | CAT 4.5 |
| Jeff Sun | Stop never > 1 ATR; no entry if LoD > 60% ATR; no entry > 4x ATR% from 50MA; wait ~30 min; three stops 33/66/final; sell 33% at >2R days 0-2, 33% at 10x ATR%, 33% beyond day 4 at 8-10x | R (Likely; X posts) | CAT 4.3 |
| Ariel Hernandez | Stop <= 0.5-1 ATR; 10/20 trail; RS >= 70; ADR 5-8% | R (Likely) | CAT 4.4, section 5 rows 6, 8, 9 |
| Brian Shannon / Matt Caruso | Do not chase gaps; VWAP reclaim after gap down; stop below LoD; sell quarter at daily R2 | R (Likely, auto transcript) | CAT 4.8 |

## B7. Anurag Venkatakrishnan (TradeTM, Indian market)

Sources: TM articles (EP, Position Sizing, Bear Markets, Trade the Market You Are In). Grade B/C: practitioner's own data, not audited.

| Field | Rule | Tag | Source |
|---|---|---|---|
| Expectancy frame | Expectancy = avg winner x win rate - avg loser x (1 - win rate); frequency matters | R | TM "Trade the Market You Are In" |
| EP universe | Mostly post-market results; gap-up next day required; neglected; mcap > Rs 300 cr | R | TM "Episodic Pivots" |
| EP entry | 5-minute opening range high; skip if gap+ORH > 12% (circuit) | R | TM "Episodic Pivots" |
| EP stop | Day low (often breakout-bar low); 2-4% | R | TM "Episodic Pivots" |
| EP day win rate | 40-60% on EP day trades (own data) | R | TM "Episodic Pivots" |
| EP pullback | 10/21-EMA; tight or negative bar close near MA; entry near prior day high | R | TM "Episodic Pivots" |
| Position sizing | 0.5% risk; initial stop above 4% reduces expectancy | R | TM "Position Sizing" |
| Partials | JBMA: 30% at 4R, stop to cost, trail 21-EMA; Prakash: 50% at 4R, trail 10 or 21-EMA; parabolic: sell all if prior-day low breaks | R | TM "Position Sizing" |
| Bear-market play | EP and pullbacks, RS leaders, shorts, parabolic bounces, IPOs; reduce risk not presence | R | TM "On Bear Markets" |
| Expectations | EPs < 10% of trades, > 35% of returns over 2 years; 10-20 strong EPs per year | R | TM "Episodic Pivots" |
| Indian constraints | ASM framework; no overnight shorting in cash; shallow liquidity | R | TM "Trade the Market You Are In"; CAT 4.9 |

## B8. Chhirag Kedia (TR chhirag_rules.md)

| Setup | Rule | Tag | Source |
|---|---|---|---|
| Momentum burst | Entry-to-stop <= 2.5% (example); 4R: book 25%, stop to breakeven; percentage adapts to price, float, ATR, circuits | R | CK-108, CK-109, CK-110 |
| Linear | Above 10/20/50 DMA; controlled reactions; buy the turn; partial 3-5R; trail ~10 DMA | R | CK-117, CK-118, CK-119 |
| Pocket pivot | Tightness (5, 7 or 10 days) + volume dry-up + range expansion + strong close | R | CK-083, CK-085 |
| 3-past-3 / 2-at-2 | Range within ~3% (daily); ~2% intraday at 2 PM (examples) | R | CK-111, CK-112 |
| Power play | Impulse + brief controlled pullback; invalidation below reset | R | CK-113, CK-115 |
| EP families | Opening range, gap base, first pullback, flag, undercut-and-rally, failure reversal | R | CK-093 to CK-098 |
| Sizing | 0.05% training, ~0.5% later, 1% aggressive; no fixed R:R | R | CK-159, CK-160 |

## B9. Manas Arora (TR manas_rules.md)

| Topic | Rule | Tag | Source |
|---|---|---|---|
| Sequence | Force, then controlled consolidation, then tightness | R | MA-004, MA-048 |
| Late move | Do not buy after 3+ large up days or after 20% four-day run | R | MA-062 |
| Move staging | Day 1 attractive, Day 2 early, Day 3 check extension, Day 4+ needs reset | R | MA-180 |
| Stop | Stop width is empirical; test MAE distribution | R | MA-088, MA-090 |
| Risk | Learning 0.05-0.10%; mature 0.3-0.5%; drawdown brake -3% halve, -5% suspend | R | MA-119, MA-123 |
| Expectancy | Win rate is not the metric | R | MA-130 |
| Targets | Swing winners about 20-40%; 40-45% in good cases (historical posts, not a target) | R | MA-101 |

## B10. Umang / StocksGeeks (TR umang_rules.md)

| Topic | Rule | Tag | Source |
|---|---|---|---|
| Volume | Dry-up near pivot; right-side dry-up = absorption | R | UM-034, UM-017 |
| Pivot | Upper half preferred; mid acceptable; low rejected | R | UM-033 |
| Linearity | Respects short MA (often 20-EMA) | R | UM-022 |
| Thrust | Thrust history of large expansion candles; 10-15% expansion bars | R | UM-025 |
| ADR | Prefer ADR > ~3%; avoid 2-2.5% | R | UM-101 |
| Gap | Meaningful gap ~2.5%+ | R | UM-052 |
| Circuit | Parabolic move near 20% upper circuit: take profit 18-19%; 50-EMA trail for strong candidates | R | UM-115 |
| Trail | 20-EMA close break (swing); sell into strength and trail | R | UM-116, UM-117 |
| IPO | +15-20% sell half; trail 10/20 EMA (example) | R | UM-118 |
| Fresh listings | Stop cap ~4%; tighter structural stops 1.4-2% searched | R | section 62 (UM lines 679-680) |
| Sizing | 25-30% in liquid name (personal); ~3 positions (4 if protected); daily max risk 1-1.5% (personal) | R (personal) | UM lines 1075-1076 |
| Breadth | 4.5% move count; R50 >85 green, <60 red; MBI six fields absent | R | UM-069 to UM-075; UM-152 |

## B11. Sakata (TR sakata_rules.md)

| Topic | Rule | Tag | Source |
|---|---|---|---|
| Stop (TIB) | 0.5% below inside-bar low; ATR(10) used | R | sakata_rules.md line 403 |
| HTF | 100% move; flag depth 20% and 10%; DTL tightness 5-6%; ACR stop 0.5-1%; RS > 80 (TIB); partial 2-3R; BBB 10% size; heuristic, to test | R | sakata_rules.md line 1586 |
| Stage 2 template | See SK-017 (Part B2) | R | sakata_rules.md SK-017 |

## B12. Price behaviour guidebook (TR price_behaviour_rules.md)

| Topic | Rule | Tag | Source |
|---|---|---|---|
| Break-even win rate | 1R: 50%; 2R: 33.3%; 3R: 25%; 4R: 20%; 6R: 14.3% | R | PB-010 |
| Breadth threshold | 4% not 5% because of 5% circuits | R | PB-026 |
| Turnover floor | Rs 5 cr working floor; Rs 25-30 cr preferred | R | PB-039 |
| Breakout failure | A breakout on huge volume that closes poorly shows supply absorbed demand | R | PB-065 |

---

# PART C. PARAMETER TABLE

| Parameter | Practitioner | Value or range | Source |
|---|---|---|---|
| Linearity | Chhirag | qualitative: above 10/20/50 DMA, aligned MAs | TR chhirag_rules.md CK-117 |
| Linearity | Umang | respects 20-EMA; metric = % closes above 20-EMA (no threshold) | TR umang_rules.md UM-022, line 1306 |
| Linearity | Qullamaggie | NIR (indicator uses MA proximity 1.25 ADR) | VIS QULLAMAGGIE obs (SET) |
| Tightness | Chhirag | 5, 7 or 10 days tight; 3-past-3 within ~3%; 2-at-2 within ~2% | TR chhirag_rules.md CK-085, CK-111, CK-112 |
| Tightness | Stockbee | tight range <= 5%; NR range 5% over 10 days | VIS STOCKBEE obs (SET) |
| Tightness | Minervini (older teaching) | final contraction < ~10%; range collapse ~70% | TR manas_rules.md MA-049 |
| Tightness | Sakata | DTL 5-6% | TR sakata_rules.md (line 1586) |
| ADR | Luk | > 5% (not hard) | CAT 4.1 |
| ADR | Umang | > ~3%; avoid 2-2.5% | TR umang_rules.md UM-101 |
| ADR | Ariel | 5-8% | CAT section 5 row 9 |
| ADR | Owner (SatMaps) | ADRMAX >= 6% (Model 1); ADR20 floor 2% (indicator) | OWN2 section 2; VIS QULLAMAGGIE obs (SET) |
| RS | Stockbee | min 80, strong 90 | VIS STOCKBEE obs (SET) |
| RS | Ariel | >= 70 | CAT section 5 row 8 |
| RS | Sakata (TIB) | > 80 | TR sakata_rules.md (line 1586) |
| RS | Flanders | observed >= 98 (not a rule) | CAT 4.5 |
| Base depth | Sakata HTF flag | flag 20% and 10% | TR sakata_rules.md (line 1586) |
| Base depth | Soreide HTF | pole >= 90% within 8 weeks; flag < 25% | CAT 4.7 |
| Base depth | Stockbee consolidation | 5-20% range over 20-60 days | VIS STOCKBEE obs (SET) |
| Base depth | IPO gate (owner) | max base depth <= 35% | OWN1 section 10 bucket E (SatMaps gate) |
| Pivot distance | Manas | wait for undercut or test of 20-MA after 66% advance | TR manas_rules.md MA-026 |
| Pivot distance | Umang | pivot in upper half; mid acceptable | TR umang_rules.md UM-033 |
| Pivot distance | Owner | >= 1.2R room to first supply | OWN2 section 4 |
| Pivot distance | Qullamaggie | MA proximity 1.25 ADR (indicator) | VIS QULLAMAGGIE obs (SET) |
| Volume multiple | Stockbee | EP 2x (text) / 3x (observed); momentum 1.4x; dry-up < 0.6 | VIS stockbee.md; STOCKBEE obs (SET) |
| Volume multiple | Qullamaggie | breakout 1.25x prior 20-bar average; EP 2.5x (indicator) | VIS QULLAMAGGIE obs (SET) |
| Volume multiple | Luk | pullback <= 0.7x 20-day (Assumption in source) | CAT 4.1 |
| Volume multiple | Owner | VDU rv <= 0.85; breakout RVOL noted (not a gate) | OWN2 section 4 |
| Gap % | Stockbee | EP >= 10%; excessive > 20% | VIS stockbee.md; STOCKBEE obs (SET) |
| Gap % | Qullamaggie | >= 8%, or 4% plus 12% day move (indicator) | VIS QULLAMAGGIE obs (SET) |
| Gap % | Umang | meaningful gap ~2.5%+ | TR umang_rules.md UM-052 |
| Gap % | Anurag | skip if gap+ORH > 12% (circuit) | TM "Episodic Pivots" |
| Gap % | SatMaps (Flanders spec) | gap >= max(2.5%, 1 ADR) | CAT 4.5 (SatMaps gate) |
| Stop width | Luk | < 5%, <= 0.5 ADR | CAT 4.1 |
| Stop width | Anurag | EP 2-4%; initial stop > 4% cuts expectancy | TM EP and Position Sizing |
| Stop width | Chhirag | momentum-burst example <= 2.5%; structural preferred | TR chhirag_rules.md CK-108, CK-148 |
| Stop width | Umang | fresh-listing cap ~4% | TR umang_rules.md (section 62) |
| Stop width | Sun | <= 1 ATR | CAT 4.3 |
| Stop width | Sakata | ACR 0.5-1%; TIB 0.5% below IB low | TR sakata_rules.md |
| Stop width | Minervini | 7-8% classical reference | TR chhirag_rules.md CK-147 |
| Trail MA | Luk | 9-EMA | CAT 4.1 |
| Trail MA | Sun | 10-MA after day 4 | CAT 4.3 |
| Trail MA | Ariel / Qullamaggie | 10/20 | CAT section 5 row 6 |
| Trail MA | Anurag | 21-EMA (JBMA) or 10/21-EMA (Prakash) | TM "Position Sizing" |
| Trail MA | Chhirag | ~10-DMA | TR chhirag_rules.md CK-119 |
| Trail MA | Umang | 20-EMA close break; 50-EMA for upper-circuit candidates | TR umang_rules.md UM-116, UM-115 |
| Trail MA | Stockbee | close below 5-MA exit | VIS stockbee.md |
| Partial levels | Luk | 10-15% at 3-5R | CAT 4.1 |
| Partial levels | J Law | 70-75% into +2R | CAT 4.2 |
| Partial levels | Sun | 33% at > 2R (days 0-2); 33% at 10x ATR%; 33% beyond day 4 at 8-10x | CAT 4.3 |
| Partial levels | Anurag | 30% at 4R (JBMA); 50% at 4R (Prakash) | TM "Position Sizing" |
| Partial levels | Chhirag | 25% at ~4R; 3-5R then trail | TR chhirag_rules.md CK-109, CK-119 |
| Partial levels | Umang | +15-20% sell half (example); 18-19% near 20% circuit | TR umang_rules.md UM-118, UM-115 |
| Partial levels | Qullamaggie | 2R, 3R, 8-10x ATR extension (summary) | CAT section 5 row 4 |
| Partial levels | Owner | 1/3 at +1.1-1.2R; 1/3 at mag >= 3.8%; 1/3 trail 10-EMA | OWN2 section 4 |

---

# PART D. INDIAN-MARKET ADAPTATIONS (from teacher ledgers)

| Topic | What the repo says | Tag | Source |
|---|---|---|---|
| Circuit limits | Upper-circuit cap: take profit 18-19% near 20% band (Umang); 4% breadth count avoids 5% circuit prints (Chhirag, Price behaviour); Anurag skips EP when gap+ORH > 12%; GTT stop cannot fill on lower circuit (Manas D-20) | R | TR umang_rules.md UM-115; TR chhirag_rules.md CK-018; TR price_behaviour_rules.md PB-026; TM EP; TR manas_rules.md D-20 |
| Circuit band tiers (2/5/10/20%) | Teachers do not list the band tiers by segment. Verify on NSE | PG | not in repo; verify |
| Circuit-locked day 1 | Unfillable. Archetypes flags as UNBUYABLE in SatMaps code | R | CAT 4.5 (archetypes.py) |
| T2T (trade-to-trade) | No teacher ledger mentions T2T rules. ASM framework mentioned by Anurag | NIR (T2T); R (ASM) | TM "Trade the Market You Are In" |
| Delivery % | No teacher ledger gives a delivery % threshold. Bhavcopy DELIV_QTY exists in data (PLAN) | NIR | PLAN data list |
| IPO lock-ins | No teacher ledger gives lock-in periods. Owner's 6-month pre-IPO and 30/90-day anchor claims | PG / OWN1 | OWN1 section 8B; verify |
| Turnover | Rs 5 cr bare, Rs 25-30 cr preferred (PB-039); Rs 1 cr / 3 cr examples (CK-039) | R | TR price_behaviour_rules.md PB-039; TR chhirag_rules.md CK-039 |
| Shorting | No overnight short in cash (Ty Rajnus note); Anurag: shallow liquidity, SEBI ASM | R | CAT 4.9; TM "Trade the Market" |
| Results timing | NSE results after market: day 1 = next session; Anurag uses NSE result calendar | R | TM "Setup Prioritization" |

---

# PART E. WHERE PRACTITIONERS DISAGREE MOST (top 5)

1. **First partial (R-multiple):** 1.1 to 1.2R (owner), 2R (Sun, J Law), 3R (Luk, Chhirag), 4R (Anurag, Chhirag CK-109), 8-10x ATR (Sun, Qullamaggie).
2. **Trail MA:** 9-EMA (Luk), 10-MA (Sun, Chhirag), 10/20 (Qullamaggie, Ariel), 21-EMA (Anurag), 20-EMA (Umang), 5-MA exit (Stockbee).
3. **RS threshold:** 70 (Ariel), 80 (Stockbee, Sakata TIB), 90 (Stockbee strong), 98 (Flanders observation).
4. **Stop width:** <= 0.5 ADR (Luk), <= 1 ATR (Sun), 2-4% (Anurag EP), 4% cap (Umang fresh listing), 7-8% (Minervini reference), 2.5% (Chhirag momentum example).
5. **Risk per trade:** 0.05-0.10% learning (Manas, Chhirag), 0.3-0.5% (Manas mature, J Law), 0.5% (Anurag, Luk low end), 1% (owner, Flanders), 1.5% (Minervini indicator), 2-3% (Manas historical posts).

---

# PART F. CROSS-CHECKS PERFORMED

- Owner Model 3 gross R (+5.16R) recomputed from the blended per-trade figures: matches.
- Owner Model 2 net R (-3.96R) recomputed with 0.25% / stop% costs: approximately -3.95R. Matches within rounding.
- Owner Model 3 net R (+4.36R) recomputed with 0.25% / stop% costs: approximately +4.32R. Difference 0.04R, flagged.
- Owner "mag 3.8% = 2 x ADR20": 2 x 2.07% = 4.14%. Inconsistent; flagged in A1 and A8.
- Owner ER60 claim (never reached 0.314; peak 0.261 on 27 Feb 2026): NOT re-derived; no price file read in this pass. Unverified.
- Teacher threshold citations: each cited line was read in the ledger. Primary books and TradingView sources were not re-read.

---

# RISKS

- n is tiny (8 trades, 1 stock) and the rule set was shaped on the same data. Nothing here is evidence of edge.
- Many parameter values come from secondhand summaries (CAT grade C) or from third-party indicator defaults (SET). They are not practitioner-verified.
- Units of "d" in IPO windows are undefined; fix before coding.
- The 1% risk-per-trade default contradicts the repo's mature band (0.3-0.5%).
- PG items (Minervini 8 criteria, SEBI lock-in periods, NSE circuit bands) are outside the repo and must be verified.
- Work log: CLAUDE.md requires one JSON record per completed task in MODEL_WORK_LOG.jsonl. This task was read-only except for this file, so the log was NOT appended. The coordinator must decide whether to append it.
