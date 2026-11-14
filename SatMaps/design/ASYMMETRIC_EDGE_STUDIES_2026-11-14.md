# Asymmetric-edge studies: measured in units of risk, and the signs before an upper-circuit day (14 Nov 2026)

Attribution-ID: attr-satmaps-cloud-asymmetric-edge-report-20261114-062

Written on the owner's request ("Record the latest studies in a MD like you did last time"). The two studies answer two things he asked: "can you think extra hard on making this tool a medium of finding asymmetric edge" (study 1, the asymmetry map, 13 Nov), and "you're not finding asymmetric return potential, just generic leaders based... On a daily basis, good stocks hit UC... need to spot their signs" (study 2, the upper-circuit precursor study, 14 Nov). Every number below is read from the result files listed in section 17 (a few audit-history figures come from `TASKS.md` or the two study reports, and the sentence says so). Ranges in brackets are 90% ranges from a 10-session block bootstrap over days: if the study were re-run on reshuffled stretches of the same days, the figure would land inside that range nine times in ten. Results are after a 0.40% round-trip cost unless stated. "Per trade" means the average over trades; "per day" means the average over signal days of each day's average (every day counts once). "Own net R" is a list's own average result in R after cost; "excess" is that minus the average liquid stock's on the same days. Research for paper trading only; nothing here is a recommendation to trade.

## 1. Verdict

1. **No edge is established.** Of 487 rows (setups, stock types and traits, each with a stop) measured in study 1, one passes the rule set before the results, and it rests on five stocks. In study 2, no list of names fixed in advance makes money.
2. **R and the zero line.** R is a trade's own risk: the distance from the entry to its first stop. +3R means the trade made three times what it risked; -1R is the stop. The zero line was measured, not assumed: 20,000 synthetic trades in a price that drifts neither up nor down, through the same code, reached +3R before the stop 24.14% of the time (theory 25.0%) and made +0.030R per trade before cost, -0.106R after it.
3. **The average liquid stock lost money in R.** Bought at the next open on every evening with a stop under the last three days' low: -0.272R per trade (-0.280R per day) over 274,062 trades, worse than the zero line. "Beats a random stock" is therefore a low bar.
4. **Tightness does not create asymmetry.** The tightest stocks (last 3 days' span under 0.8 normal days; a normal day is the stock's average daily range) were stopped out within 3 sessions 57.92% of the time against 37.9% for the loosest, reached +3R slightly less often (19.73% against 21.31%), and averaged -0.464R per trade against -0.201R.
5. **One setup passes the pre-set rule, and it rests on five stocks:** a stock already in motion that rose 20%+ in 5 sessions (716 trades, 311 stocks): own net +0.19 (+0.04 to +0.44)R per day, +0.161R per trade. Five stocks (STALLION, INDOTHAI, STLTECH, CUPID, TBZ) carry 84.1% of its total gain in R before cost; without them it is -0.015R per trade.
6. **The leader approach's lead over holding the market disappears without its five best stocks.** Buying the strongest 5% of stocks by 3-month move (LEADER_95) on Rs 1.5 lakh at 1% risk a trade made +70.0% (the best of ten start dates; median +41.7%), against +6.9% for holding every stock; without its top five stocks +7.0%, without its top ten -3.2%. One simulated path through one 15-month window.
7. **About 4.2 liquid stocks a day explode** (inferred upper circuit or a 10%+ day; the whole market prints about 14.2 a day, most of them illiquid). Most are reachable: 98.9% traded through the previous day's high; 15.4% opened 5%+ up or were locked all day.
8. **Price, volume and delivery signs the evening before are right 3 to 5 times in 100, against 0.5 in 100 for any stock.** On the last 40% of evenings the learned top 20 (a score combining 14 signs, top 20 names a day) was right 3.25% of the time and the day-two list (up 7%+ today on 3x volume, closing near the high) 4.63%, against 0.51% for any stock.
9. **Two signs raise the odds; compression and dry-up lower them.** Results filed after the close and by midnight (the strict version): 9.26x the normal rate, on 0.90% of stock-days, holding 8.4% of the day's explosions, but 53% of those gapped 5%+ at the open. The stock just had a big day: up 10%+ today 11.1x (0.43% of stock-days, 4.8% of explosions); last 10%+ day 2 to 5 sessions ago 3.63x (1.73%, 6.3%). A 3-day span under 1 normal day gives 0.69x and volume under half its median 0.45x.
10. **No list makes money; the one positive list is a wide-stop trade resting on one quarter and five stocks.** The day-two list made +0.148R per trade on the late 40% of evenings with a median risk of 9.29% of the entry; +0.028R without its top five stocks; by quarter only 2026Q2 is strong (+0.400R per trade). Needed next: the content of results (growth numbers), announced results dates, intraday bars for the fill day, and a re-run on the store from 2010.

## 2. Audit: what was wrong along the way, and what it changed

Each study was recomputed by an independent agent with its own code, which imports none of the builder's study scripts (`tools/research/asym_audit.py`, `tools/research/explosion_audit.py`). Where the audit found an error, the code was fixed, the study re-run and the audit repeated. The history below is from the dated entries in `TASKS.md` and from the result files.

**Study 1, the asymmetry map** (audit result by pass, from `TASKS.md`: first round 63 of 63 checks; second and third passes blocked the release; fourth pass 95 of 95).

- *The first pass rule was too loose.* It let 9 of 229 tested rows pass, and 59 names onto a board, on beating the average stock plus an average above the zero line with no range required; only one of them had its own result clear of zero. The rule was tightened (rule v2, section 3): to be called EDGE a row must make money on its own, with a range above zero, on 20+ late days and in 8+ separate market episodes. Rows that only beat the average stock are now called LEAD and the board lists none of their names (911 names sat under LEAD rows on 13 Nov: too broad to be a list).
- *Averages over days had been quoted as "per trade".* `TASKS.md` records that the first report said "-0.327R vs -0.228R a trade" for the tightness comparison, which were per-day averages (per trade they were -0.444 vs -0.188), and "-0.27R a trade" for the average stock (per trade -0.263). Every figure below says which average it is.
- *Funds were in the universe.* An index fund moves with its index and is not a stock pick. Round 1 removed cash funds by their tiny daily range (3,437 stock-days). The first re-audit found that the next screen (matching names such as ETF or BEES) missed ten index and silver funds (NEXT50, PSUBANK, SMALLCAP, SILVER360, GROWWSLVR, MOSILVER, AONEGOLD, NIFTYADD, BANKBETA, MOMMIDCAP); `TASKS.md` records that the leader portfolio had traded silver funds 10 times (-Rs 9,087) and SMALLCAP was on the board. A correlation rule was added; at its first setting it caught Infosys (correlation 0.9076 with an IT fund) and was tightened, before any result was seen, to 0.93 with a turnover guard. The second re-audit found a defence fund (MODEFENCE) still on the LEAD list; a basket test was added. The final screen is an exact list of 243 tickers (180 named, 54 by correlation with a named fund, 9 by the basket test).
- *The portfolio headline was the best of ten start dates and rested on a few stocks.* LEADER_95's +70.0% is its best start; the ten starts run from +20.0% to +70.0%. Removing its top 3, 5 and 10 stocks was added (section 9).
- *The release was blocked twice before passing on the third audit.* Pass 2: the ten missed funds. Pass 3: MODEFENCE. Pass 4: 95 of 95 checks equal, including every lane's trades and ending equity to the rupee. The auditor's own bootstrap of the passing row gave +0.025 to +0.440R per day against the builder's +0.040 to +0.437 (`TASKS.md`): a different range, the same conclusion (clear of zero).

**Study 2, the upper-circuit precursor study** (`TASKS.md`: first pass 62/62 numbers matched, and it flagged the problems below; final pass 113/113).

- *Lists were labelled "pass" while losing money.* The first rule asked only that a list beat the same order on a random stock. S4, S5, S6 and the learned top 20 were labelled PASS. On their own, S4, S6 and the learned list lost money on the late evenings (-0.137, -0.137 and -0.137R per day), and S5's whole-window result +0.048 (-0.115 to +0.267)R per day is not clear of zero. They are now BEATS RANDOM ONLY; a new tier, MAKES MONEY, requires the list's own result to be above zero on both windows. No list reaches it.
- *The results sign was checked for look-ahead with timestamps.* The first audit pass flagged 431 of 3,320 results flags as filed after evening t (`TASKS.md`), so the sign was rebuilt in three versions by when the filing became public. The strict version (filed after the close and by midnight, 2,885 stock-days, 9.26x) is the headline; the broadest (3,320 stock-days) gives 9.47x. The study report notes that the broadest version also holds a few filings stamped during market hours (the audit counted 4).
- *The combined score's advantage was shown to be its stop width.* Against a control matched on risk size (added after the first results, as a check), the learned top 20's late excess falls from +0.204 (+0.079 to +0.380)R per day to -0.080 (-0.180 to +0.055)R.
- *One slip was the auditor's own.* The auditor's count of results rows taken from the earningspulse source was one short of the builder's 608, and the builder's figure stood. This was reported by the session that ran the audit; it is not written in the result files or in `TASKS.md`, so it could not be re-checked for this report.

What the corrections changed (before = the figure in the source named; after = the final file):

| Result | Before | After | Source of the before figure |
|---|---|---|---|
| Average stock (stop under the last 3 days' low): trades | 286,424 | 274,062 | `asym_map.json` before_fund_symbol_fix |
| Average stock: reaches +3R | 22.08% | 21.86% | same |
| Average stock: net R per trade | -0.2625 | -0.2719 | same |
| Rows passing the rule | 9 (rule v1, first universe) | 1 (rule v2) | `TASKS.md`, 13 Nov |
| The passing row: trades / days | 749 / 234 | 716 / 232 | `TASKS.md`, 13 Nov |
| The passing row: own net R per day | +0.179 (+0.025 to +0.426) | +0.189 (+0.040 to +0.437) | `TASKS.md`, 13 Nov |
| The passing row: late 40%, own net R per day | +0.288 | +0.194 | `TASKS.md`, 13 Nov |
| Same row before the final fund screen: own net R per day | +0.185 (+0.030 to +0.434) | +0.189 (+0.040 to +0.437) | `asym_map.json` before_round3_fund_screen |
| Tiers EDGE / LEAD / NONE | 1 / 100 / 386 | 1 / 98 / 388 | same |
| Tightest 3-day span: trades / stopped in 3 sessions / net R per trade | 6,744 / 56.97% / -0.444 | 6,158 / 57.92% / -0.464 | `TASKS.md`, 13 Nov |
| Strength 95+: excess / placebo excess (placebo: section 6), R per day | +0.330 / +1.86 | +0.28 / +1.72 | `TASKS.md`, 13 Nov |
| Names on the asymmetry board | 59 | 0 edge names; LEAD counted, not listed | `TASKS.md`, 13 Nov |
| Upper-circuit lists S4, S5, S6, learned top 20 | PASS | BEATS RANDOM ONLY | `explosion_signs.json` old_rule_label_superseded |
| Results sign used as the headline | broadest, 9.47x | strict, 9.26x | `explosion_signs.json` results_sign |
| Learned top 20: late excess, R per day | +0.204 (plain control) | -0.080 (risk-matched) | `explosion_signs.json` verdict |

Reading: the corrections all moved in one direction, toward less. Funds, loose labels and a lucky start date had each made the results look better than they are.

## 3. What was measured

| | Study 1: asymmetry map | Study 2: upper-circuit precursors |
|---|---|---|
| Data | NSE's public daily file, 2024-12-11 to 2026-11-13 (476 sessions) | the same file and store |
| Window | signals 2025-06-17 to 2026-09-15 (309 days), outcomes to 2026-11-13 | evenings 2025-06-16 to 2026-11-12 (350 evenings), 319,484 stock-days |
| Early / late split | first 60% / last 40% of signal days | early 210 / late 140 evenings |
| Universe | liquid stocks (20-session median turnover Rs 5 crore+), minus 243 fund tickers | the same, plus price Rs 20+ |
| Entry | next session's open | a buy-stop at the evening's high + 0.1% (fills only if the price trades through it) |
| Stop | LOW3 = the lowest low of the last 3 sessions (main); also one normal day (ADR1) and others | the evening's low |
| Stop limits | risk under 0.5 normal days widened to 0.5; over 2.5 normal days, no trade | the same |
| Exit | HALF3_TRAIL: half sold at +3R, the rest trailed under the lowest low of the prior 5 sessions | the same |
| Horizon | 40 sessions | the same |
| Cost | 0.40% of the entry round trip, counted in R | the same |
| Zero line | 20,000 driftless synthetic trades (section 4) | the same order on every universe stock that evening (the control) |

A **normal day** is the stock's average daily range over 20 sessions. **Market state** is the share of liquid stocks above their 50-day average: 60%+ rising, 40% or less falling, else choppy; an **episode** is an unbroken run of one state. **Stock types** (study 1): YOUNG listed within 120 sessions; BOUNCE 30%+ under its 120-session high with weak strength; IN_MOTION up 20%+ in 20 sessions or very strong above its 20-session high; NEAR_HIGH strong and within 3 normal days of that high; PULLBACK strong and further under; QUIET the rest. **Excess** = a row's average R minus the average liquid stock's on the same days, same entry, stop and exit.

An **explosion** (study 2) is a next-day close at an inferred upper circuit at the 20% or 10% band, or a close 10%+ above the previous close. The daily file has no band column, so a circuit is inferred: the close is within one tick of the high and the return within 0.15 points of +20%, +10% or +5%. Checked against NSE's band list of 8 Nov for 2026-11-02..2026-11-13: 257 inferred circuits had the listed band, 28 a different one, 6 were F&O names with no band. **Lift** = how many times the normal next-day explosion rate a group of stock-days shows; **recall** = the share of all explosions that sat in the group.

**Pass rules, fixed before the results.** Study 1 (rule v2): **EDGE** = the row's own net R per day has a range above zero, AND its excess over the average stock has a range above zero, AND it survives a correction for testing many rows at once (BH q 0.10 or less), AND it holds on 20+ late days, AND it appears in 8+ market episodes. **LEAD** = beats the average stock only. **NONE** = the rest. Study 2: **MAKES MONEY** = the list's own net R per day has a range above zero on the late 40% AND the whole window, AND it beats the control, AND it survives the many-tests correction, AND it has 60+ late fills. **BEATS RANDOM ONLY** = beats the same order on a random stock; has not been shown to make money. **NOTHING** = the rest. Both studies take the pessimistic reading where daily bars cannot say which came first.

## 4. The zero line and the base rates

The measured null: 20,000 synthetic trades (normal day 4.006%, one price a minute) through the same code. Per trade.

| Stop | reaches +2R | +3R | +5R | +8R | HALF3_TRAIL before cost | after cost |
|---|---|---|---|---|---|---|
| theory (no drift) | 33.33% | 25.0% | 16.67% | 11.11% | 0 | |
| ADR1 (one normal day) | 34.02% | 25.52% | 15.37% | 6.27% | +0.019 | -0.082 |
| LOW3 (last 3 days' low) | 33.16% | 24.14% | 14.50% | 7.59% | +0.030 | -0.106 |

Reading: with no drift a trade reaches +3R about one time in four and makes about nothing before cost; the cost alone takes about a tenth of R.

A random liquid stock, bought at the next open on every evening (study 1's BASE):

| Stop | trades | median risk | reaches +3R | stopped in 3 sessions | net R per trade | net R per day |
|---|---|---|---|---|---|---|
| one normal day | 283,580 | 3.38% | 22.48% | 34.19% | -0.221 | -0.231 |
| last 3 days' low | 274,062 | 2.45% | 21.86% | 44.79% | -0.272 | -0.280 |
| 1.5 normal days | 283,580 | 5.07% | 19.36% | 16.09% | -0.173 | -0.184 |
| the evening's low | 282,347 | 1.97% | 22.63% | 56.01% | -0.315 | -0.324 |
| the evening's midpoint | 283,399 | 1.74% | 22.51% | 63.90% | -0.358 | -0.367 |

Study 2's control (a buy-stop above the evening's high on every universe stock, late 40%): 136,541 orders, 43.0% filled, -0.287R per trade (pessimistic) to -0.221R (optimistic).

Reading: in this window the average stock did worse than the zero line, and the tighter the stop, the more it lost in R. Every "excess" below is measured against that losing base.

## 5. Stock types by market state, in R (LOW3 stop)

| Type | Market | tier | trades | reaches +3R | own net R per trade | own net R per day (range) | excess per day (range) | late 40% own net per day |
|---|---|---|---|---|---|---|---|---|
| YOUNG | rising | LEAD | 2,374 | 23.93% | -0.155 | -0.17 (-0.36 to -0.05) | +0.10 (+0.01 to +0.15) | -0.12 |
| YOUNG | choppy | NONE | 2,545 | 18.27% | -0.452 | -0.35 (-0.57 to -0.08) | +0.06 (-0.07 to +0.19) | +0.08 |
| YOUNG | falling | LEAD | 1,837 | 26.84% | +0.118 | +0.22 (-0.26 to +0.49) | +0.31 (+0.02 to +0.51) | +1.10 (only 15 days) |
| BOUNCE | rising | NONE | 7,012 | 23.43% | -0.233 | -0.35 (-0.52 to -0.23) | -0.09 (-0.16 to -0.02) | -0.30 |
| BOUNCE | choppy | NONE | 8,880 | 19.08% | -0.472 | -0.46 (-0.63 to -0.20) | -0.05 (-0.09 to +0.00) | -0.05 |
| BOUNCE | falling | NONE | 11,498 | 26.18% | +0.007 | -0.08 (-0.42 to +0.16) | +0.01 (-0.07 to +0.10) | +0.53 (only 15 days) |
| IN_MOTION | rising | LEAD | 10,460 | 22.99% | -0.108 | -0.12 (-0.27 to +0.01) | +0.14 (+0.04 to +0.26) | -0.05 |
| IN_MOTION | choppy | NONE | 5,877 | 18.60% | -0.301 | -0.31 (-0.45 to -0.13) | +0.10 (-0.04 to +0.20) | -0.02 |
| IN_MOTION | falling | NONE | 1,343 | 24.94% | +0.085 | +0.11 (-0.15 to +0.33) | +0.20 (+0.04 to +0.46) | +0.22 (only 15 days) |
| NEAR_HIGH | rising | LEAD | 18,629 | 23.91% | -0.115 | -0.11 (-0.27 to +0.01) | +0.16 (+0.10 to +0.23) | +0.05 |
| NEAR_HIGH | choppy | LEAD | 19,314 | 22.06% | -0.274 | -0.29 (-0.45 to -0.05) | +0.12 (+0.05 to +0.18) | +0.16 |
| NEAR_HIGH | falling | NONE | 10,620 | 26.97% | +0.024 | +0.01 (-0.24 to +0.20) | +0.10 (+0.02 to +0.21) | +0.77 (only 15 days) |
| PULLBACK | rising | NONE | 3,323 | 25.31% | -0.091 | -0.22 (-0.40 to -0.11) | +0.04 (-0.06 to +0.13) | -0.15 |
| PULLBACK | choppy | NONE | 4,322 | 22.12% | -0.307 | -0.33 (-0.48 to -0.11) | +0.08 (+0.00 to +0.16) | +0.09 |
| PULLBACK | falling | NONE | 5,160 | 26.03% | -0.010 | -0.01 (-0.27 to +0.17) | +0.09 (+0.02 to +0.19) | +0.61 (only 15 days) |
| QUIET | rising | NONE | 63,145 | 20.20% | -0.340 | -0.33 (-0.48 to -0.23) | -0.07 (-0.09 to -0.04) | -0.27 |
| QUIET | choppy | NONE | 64,870 | 19.70% | -0.441 | -0.46 (-0.62 to -0.20) | -0.04 (-0.06 to -0.02) | -0.10 |
| QUIET | falling | NONE | 32,853 | 24.24% | -0.175 | -0.17 (-0.47 to +0.02) | -0.08 (-0.12 to -0.05) | +0.40 (only 15 days) |

Reading: no type makes money on its own in any market state with a range above zero. Strong stocks near their high (NEAR_HIGH) beat the average stock in rising and choppy markets but still lose in R; QUIET stocks, the most common type, lose more than average everywhere. The falling-market late figures rest on 15 days.

## 6. Tightness, risk size and the other traits, in R

**Last 3 days' span in normal days (small = tight), all liquid stocks, LOW3 stop**

| Span | tier | trades | median risk | reaches +3R | stopped in 3 sessions | net R per trade | net R per day | excess per day (range) |
|---|---|---|---|---|---|---|---|---|
| under 0.8 | NONE | 6,158 | 1.996% | 19.73% | 57.92% | -0.464 | -0.374 | -0.07 (-0.16 to +0.03) |
| 0.8 to 1 | NONE | 18,362 | 1.967% | 21.35% | 55.59% | -0.400 | -0.332 | -0.05 (-0.09 to -0.01) |
| 1 to 1.3 | NONE | 50,317 | 2.094% | 22.10% | 52.06% | -0.356 | -0.315 | -0.03 (-0.06 to -0.01) |
| 1.3 to 1.8 | NONE | 90,852 | 2.401% | 22.65% | 45.93% | -0.271 | -0.283 | -0.00 (-0.02 to +0.01) |
| 1.8 and up | LEAD | 108,373 | 3.239% | 21.31% | 37.90% | -0.201 | -0.246 | +0.03 (+0.02 to +0.05) |

Reading: a tight stock gives a small stop, but the small stop is hit sooner and pays more cost in R, and the tight stock does not reach +3R more often. Small risk does not turn into asymmetry.

**Stop distance (LOW3) under the signal close, %, all liquid stocks**

| Stop distance | tier | trades | reaches +3R | stopped in 3 sessions | net R per trade | excess per day (range) | excess before cost |
|---|---|---|---|---|---|---|---|
| under 1.5% | NONE | 109,649 | 22.42% | 62.04% | -0.396 | -0.09 (-0.13 to -0.06) | -0.01 |
| 1.5 to 3% | NONE | 73,487 | 21.89% | 47.19% | -0.303 | -0.00 (-0.02 to +0.02) | -0.01 |
| 3 to 4.5% | LEAD | 42,380 | 21.25% | 30.31% | -0.210 | +0.05 (+0.03 to +0.07) | -0.02 |
| 4.5 to 6% | LEAD | 23,281 | 21.51% | 19.62% | -0.087 | +0.10 (+0.06 to +0.14) | -0.00 |
| 6 to 9% | LEAD | 19,044 | 21.30% | 11.93% | +0.052 | +0.17 (+0.11 to +0.23) | +0.04 |
| 9% and up | LEAD | 6,221 | 19.02% | 5.98% | +0.168 | +0.16 (+0.08 to +0.26) | +0.02 |

Reading: wide stops lose less in R per trade (the widest even show a small gain), mostly because the cost is a smaller share of a wide stop (the excess before cost is near zero). Any list of wide-stop names will look better than average for that reason alone.

**The traits that do beat the average stock, and the placebo** (placebo = the same stocks' trades started 60 sessions before the signal: a trait built only from the last few days should show about zero there)

| Row | tier | trades | own net R per day (range) | excess per day (range) | placebo excess per day |
|---|---|---|---|---|---|
| in motion, 5-session move 20%+ | EDGE | 716 | +0.19 (+0.04 to +0.44) | +0.46 (+0.30 to +0.72) | +0.12 (-0.07 to +0.29) |
| any stock, 5-session move 20%+ | LEAD | 1,070 | +0.11 (-0.07 to +0.35) | +0.39 (+0.23 to +0.62) | +0.06 (-0.11 to +0.23) |
| strength rank 95+ (63 sessions) | LEAD | 12,659 | -0.01 (-0.14 to +0.16) | +0.28 (+0.20 to +0.37) | +1.72 (+1.56 to +1.92) |
| near high, strength 95+ | LEAD | 5,507 | -0.03 (-0.18 to +0.16) | +0.25 (+0.15 to +0.38) | +2.03 (+1.80 to +2.32) |
| in motion, above its 20-session high | LEAD | 974 | +0.02 (-0.12 to +0.22) | +0.30 (+0.19 to +0.45) | +0.56 (+0.42 to +0.70) |
| near high, one theme peer up 5%+ | LEAD | 2,974 | -0.07 (-0.23 to +0.12) | +0.21 (+0.12 to +0.32) | +0.92 (+0.80 to +1.09) |

Reading: among these, a recent sharp move is the trait whose placebo is near zero. Strength 95+ shows a placebo excess of +1.72R per day against a real +0.28: strength is measured over the past 63 sessions, so the placebo selects stocks by their past result and cannot clear it of that bias.

## 7. The existing rules and lists, in R

The tool's existing rule sets and the stalk list, each with its own stop.

| Rule or list | tier | trades | median risk | reaches +3R | own net R per trade | own net R per day (range) | excess per day (range) |
|---|---|---|---|---|---|---|---|
| IGN (ignition day) | LEAD | 3,772 | 3.06% | 23.46% | -0.135 | -0.27 (-0.40 to -0.12) | +0.09 (+0.03 to +0.16) |
| GATED (ignition through the gates) | LEAD | 1,711 | 2.89% | 25.07% | -0.137 | -0.17 (-0.32 to -0.03) | +0.24 (+0.13 to +0.34) |
| A_CORE | LEAD | 656 | 2.76% | 26.83% | -0.087 | -0.20 (-0.39 to -0.03) | +0.18 (+0.06 to +0.31) |
| A_GROUP | NONE | 60 | 2.68% | 18.33% | -0.421 | -0.48 (-0.84 to -0.09) | -0.21 (-0.59 to +0.20) |
| ENGINE_B | NONE | 195 | 7.46% | 21.54% | +0.010 | -0.09 (-0.37 to +0.23) | +0.12 (-0.15 to +0.37) |
| AVWAP | NONE | 34 | 8.69% | 8.82% | -0.366 | -0.42 (-0.59 to +0.03) | -0.29 (-0.35 to -0.03) |
| A_CORE, bought at the next close after a strong start | NONE | 201 | 4.78% | 24.88% | +0.061 | -0.06 (-0.22 to +0.20) | +0.21 (+0.10 to +0.46) |
| stalk list, top 12 each evening | NONE | 3,575 | 3.03% | 23.61% | -0.186 | -0.20 (-0.31 to -0.05) | +0.08 (+0.01 to +0.18) |
| stalk-listed names on the day they fire | LEAD | 508 | 7.07% | 19.09% | -0.088 | -0.10 (-0.25 to +0.08) | +0.20 (+0.08 to +0.36) |

Reading: none of the existing rules or lists makes money on its own. Four beat the average stock (LEAD); the stalk list's top 12 does not even reach LEAD.

## 8. What passes the pre-set rule, and how fragile it is

The one EDGE row: an IN_MOTION stock whose 5-session move is 20%+, bought at the next open, LOW3 stop. 716 trades, 311 stocks, 232 days, 38 episodes; median risk 9.865% of the entry; reaches +3R 21.79%; own net +0.189 (+0.040 to +0.437)R per day, +0.161R per trade; excess +0.463 (+0.299 to +0.719)R per day; late 40% own net +0.194R per day on 108 days.

| Test | Result |
|---|---|
| Five best stocks' share of gross R | 84.1% (STALLION, INDOTHAI, STLTECH, CUPID, TBZ) |
| Without those five | -0.0151R per trade; -0.082 (-0.201 to +0.104)R per day |
| Best 5% of trades' share of gross R | 105.6% (the other trades lost in total) |
| Horizon 40 vs 80 sessions (same 580 trades): reaches +10R | 2.41% vs 5.86% |
| Horizon 40 vs 80: net R per trade | +0.188 vs +0.191 |
| Cost 0.20% / 0.40% / 0.60%: own net R per day | +0.214 / +0.189 / +0.164 |
| Rising market: own net R per day (98 days) | +0.17 (-0.03 to +0.42) |
| Choppy market (102 days) | +0.15 (-0.14 to +0.51) |
| Falling market (32 days) | +0.39 (-0.32 to +1.24) |
| Episodes with a positive excess | 71.1% of 38 |
| Excess without the best episode | +0.45 (+0.26 to +0.73)R per day |
| Same signals with a one-normal-day stop (ADR1): own net R per day | +0.00 (-0.15 to +0.21) |

Reading: the row survives cost changes and losing its best episode, but not losing its five best stocks, and inside any one market state its own result is not clear of zero. With a different stop the same signals make about nothing. A longer horizon finds more very large winners but barely changes the average. It passes a rule set before the result, and it rests on five stocks in one 15-month window.

## 9. Can it be traded on Rs 1.5 lakh

A simulation of a real account: start Rs 1,50,000, at most 2 new positions a day and 8 open, risk 1% of equity a trade, names ranked by strength, exit HALF3_TRAIL, cost 0.20% on every buy and every sale. Signals 2025-06-17 .. 2026-09-15, marked to 2026-11-13. Control: the same rules on random names, 200 runs. Every rupee figure is one simulated path through one 15-month window.

| Lane | tier of its row | return | max drawdown | trades | win rate | net R per trade | closed by the 40-session limit | random runs it beat |
|---|---|---|---|---|---|---|---|---|
| MOTION_20 (the EDGE row) | EDGE | +26.1% | -9.27% | 116 | 40.5% | +0.215 | 16.4% (mean +1.01R) | 100.0% |
| LEADER_95 (strength 95+) | LEAD | +70.0% | -23.76% | 222 | 35.1% | +0.294 | 6.8% (mean +2.66R) | 100.0% |
| NEARHIGH_95 (near high, strength 95+) | LEAD | -12.7% | -39.38% | 263 | 27.0% | -0.132 | 4.2% (mean +0.42R) | 80.0% |
| Random-pick control (median of 200) | | Rs 1,18,003 end | -32.61% | | | -0.249 | | grew in 5.0% (second set 7.5%) |
| Hold all 925 names, equal weight | | +6.86% | -20.15% | | | | | |

| Lane | ten start dates: min / median / max | starts that beat holding the market | without top 3 stocks | without top 5 | without top 10 |
|---|---|---|---|---|---|
| MOTION_20 | +15.4% / +20.7% / +30.9% | 10 of 10 | +5.5% | -7.4% | -15.3% |
| LEADER_95 | +20.0% / +41.7% / +70.0% | 10 of 10 | +18.6% | +7.0% | -3.2% |
| NEARHIGH_95 | -12.7% / +5.1% / +19.8% | 6 of 10 | -32.4% | -38.7% | -48.6% |

Reading: the random-pick control shows the stop-and-trail mechanics alone lose money in this window. MOTION_20 and NEARHIGH_95 are not shown to beat simply holding the market once their three best stocks are set aside. LEADER_95 still ends above it without its top three (+18.6% against +6.9%), but +7.0% without its top five and -3.2% without its top ten; it is built on a LEAD row, not an edge.

## 10. Explosive days: how many, what kind, how reachable

1,483 next-day explosions on 319,484 stock-days (0.464%), in 648 distinct stocks; 70 stocks exploded 5+ times and 11.5% of explosions came within 5 sessions of an earlier one in the same stock.

| Kind or shape | Count | Share |
|---|---|---|
| upper circuit, 20% band | 112 | 7.6% |
| upper circuit, 10% band | 153 | 10.3% |
| 10%+ close, not at a band | 1,218 | 82.1% |
| RUN: opened under 3% up and ran during the day | 1,110 | 74.8% |
| MIXED: opened 3 to 5% up | 145 | 9.8% |
| GAP: opened 5%+ up | 228 | 15.4% |
| locked at one price all session | 7 | 0.5% |

| Market state | Evenings | Explosions a day | RUN or MIXED a day |
|---|---|---|---|
| rising | 114 | 4.46 | 3.90 |
| choppy | 132 | 3.77 | 3.30 |
| falling | 104 | 4.59 | 3.60 |

How reachable: 98.9% traded through the previous day's high + 0.1% on a session that was not locked; 94.6% once orders with too wide a stop are dropped; 85.0% also skipping opens 4%+ above the trigger. Larger stocks (Rs 25 crore+ turnover) hold 48.9% of stock-days but 34.0% of explosions.

Reading: an explosive day comes in every market state, most of them start as a normal open and run, and a buy-stop reaches nearly all of them. Reaching them is not the problem; picking them is.

## 11. Signs the evening before

Normal rate 0.464% a stock-day. A large lift on a rare group is a curiosity, not a tool: read the size column with it.

| Sign the evening before | Size (share of stock-days) | Next-day rate | Lift | Lift, RUN or MIXED days only | Recall |
|---|---|---|---|---|---|
| up 10%+ today | 0.43% | 5.15% | 11.09x | 10.71x | 4.8% |
| results filed after the close, by midnight (strict) | 0.90% | 4.30% | 9.26x | 5.12x | 8.4% |
| closed in the top 5% of its range on 2x+ volume | 0.33% | 4.33% | 9.32x | 8.32x | 3.0% |
| today was an inferred upper circuit | 0.38% | 4.01% | 8.64x | 7.08x | 3.3% |
| 5-session move 20%+ | 0.73% | 3.48% | 7.49x | 7.43x | 5.5% |
| 20-session move 40%+ | 1.17% | 2.16% | 4.66x | 4.69x | 5.5% |
| 3+ days of 10%+ in the prior 60 sessions | 1.96% | 2.08% | 4.47x | 5.04x | 8.8% |
| normal day 6.5 to 9% | 2.84% | 1.98% | 4.27x | 4.37x | 12.1% |
| last 10%+ day 2 to 5 sessions ago | 1.73% | 1.68% | 3.63x | 3.87x | 6.3% |
| volume 4x+ its 50-session median | 6.26% | 1.55% | 3.35x | 3.54x | 21.0% |
| delivered quantity far above its own normal (z 2+) | 5.48% | 1.23% | 2.66x | 2.66x | 14.6% |
| pocket pivot today | 12.89% | 0.89% | 1.91x | 1.88x | 24.7% |

Reading: the strongest signs are a results filing and a big day that has just happened; both are rare (around 1% of stock-days or less) and each holds under a tenth of the explosions. Heavy volume is common and holds a fifth.

**The results sign in three versions** (by when the filing became public):

| Version | Stock-days | Explosions | Lift | Lift, RUN or MIXED only | Recall | Explosions that opened 5%+ up | Lift without earningspulse rows |
|---|---|---|---|---|---|---|---|
| (i) filed after the close and by midnight (headline) | 2,885 | 124 | 9.26x | 5.12x | 8.4% | 66 (53%) | 8.85x |
| (ii) also filed on a holiday before the next session | 3,313 | 145 | 9.43x | 5.23x | 9.8% | 77 (53%) | 8.99x |
| (iii) every filing public before the next open | 3,320 | 146 | 9.47x | 5.29x | 9.8% | 77 (53%) | 8.98x |

Reading: results are the strongest single sign, but about half of those explosions gap at the open and cannot be bought below it; counting only days that can be bought, the lift roughly halves. About a fifth of all explosions are results-driven: 312 of 1,483 (21.0%) had a filing within two sessions before to one after.

**Sessions since the last 10%+ day** (first built as one '1-5' group that included today's own 10%+ day; split on audit)

| Bin | Size | Lift | Recall |
|---|---|---|---|
| today | 0.43% | 11.09x | 4.8% |
| 2 to 5 sessions ago | 1.73% | 3.63x | 6.3% |
| 6 to 20 | 6.62% | 2.14x | 14.2% |
| never in the prior 250 sessions | 50.60% | 0.43x | 21.8% |

Reading: a stock that exploded recently is likelier to explode again, and the effect fades over weeks; half of all stock-days had no 10%+ day in a year and they rarely explode.

**Compression and dry-up** (the coiled-spring idea)

| Sign | Stock-days | Explosions | Lift |
|---|---|---|---|
| 3-day span under 1 normal day | 26,126 | 84 | 0.69x |
| today's volume under half its 50-session median | 37,062 | 77 | 0.45x |
| last 3 sessions' volume under half the median | 16,293 | 43 | 0.57x |
| narrowest range of 7 | 50,271 | 208 | 0.89x |
| inside day | 49,647 | 198 | 0.86x |
| last 5 closes in the tightest third of the evening | 33.4% of stock-days | | 0.86x |

Reading: compression and dry-up LOWER the next-day explosion rate; these are common conditions (from 16,293 to 50,271 stock-days each), so this is not a small-sample result. The dry-up-at-the-high list (S7) had no explosion in 438 names, which by itself is not evidence (`TASKS.md`: P = 0.13 at the normal rate).

**Group sympathy** (other members of the same theme)

| Sign | Bin | Size | Lift | Recall |
|---|---|---|---|---|
| peers up 5%+ today | 1 | 5.63% | 1.39x | 7.8% |
| peers up 5%+ today | 3-4 | 0.94% | 1.73x | 1.6% |
| peers up 5%+ today | 5+ | 0.30% | 1.78x | 0.5% |
| peers that exploded today | 1 | 1.76% | 1.27x | 2.2% |
| peers that exploded today | 2+ | 0.17% | 2.42x | 0.4% |
| sympathy list S3 (a peer exploded, the stock rose under 3%), late | | | 0.91x | 1.1% |

Reading: one exploding peer barely moves the odds (1.27x); two or more raise them (2.42x) but happen on 0.17% of stock-days, and the sympathy list itself did not beat chance. About 63.7% of stock-days have no theme in the map, so this sign is also thin.

## 12. Lists fixed in advance, and the combined score

Eight lists were written down before the results (S1 to S8); a ninth, the learned top 20, combines fourteen signs with weights fitted on the first 60% of evenings only. Late 40% of evenings.

| List | Rule (short) | Names a day | Right next day | Lift (range) | Recall | Tier | Own net R per day (range) | Excess over control per day | Excess vs risk-matched control |
|---|---|---|---|---|---|---|---|---|---|
| S1 | coiled spring near the high | 2.9 | 0.50% | 0.98x (0.00 to 2.45) | 0.3% | NOTHING | -0.215 (-0.462 to +0.207) | +0.130 | +0.199 |
| S2 | repeat exploder resting | 13.9 | 1.13% | 2.22x (1.80 to 3.11) | 3.1% | NOTHING | -0.270 (-0.392 to -0.088) | +0.070 | -0.025 |
| S3 | sympathy with an exploding peer | 12.4 | 0.46% | 0.91x (0.36 to 1.54) | 1.1% | NOTHING | -0.365 (-0.489 to -0.093) | -0.020 | -0.030 |
| S4 | delivery footprint near the high | 37.7 | 0.99% | 1.94x (1.55 to 2.56) | 7.4% | BEATS RANDOM ONLY | -0.137 (-0.254 to -0.015) | +0.205 | +0.127 |
| S5 | day two: up 7%+ on 3x volume, near the high | 5.5 | 4.63% | 9.12x (6.64 to 11.42) | 5.1% | BEATS RANDOM ONLY | +0.246 (+0.102 to +0.534) | +0.580 | +0.212 |
| S6 | pocket pivot in a base | 61.3 | 0.72% | 1.42x (1.14 to 1.76) | 8.9% | BEATS RANDOM ONLY | -0.137 (-0.264 to -0.020) | +0.199 | +0.087 |
| S7 | dry-up at the high | 1.6 | 0.00% | 0.00x (0.00 to 0.00) | 0.0% | NOTHING | -0.593 (-0.856 to -0.428) | -0.236 | -0.179 |
| S8 | past exploder near its trigger | 2.7 | 0.53% | 1.04x (0.00 to 3.04) | 0.3% | NOTHING | -0.168 (-0.534 to +0.090) | +0.186 | +0.129 |
| LEARNED_TOP20 | learned score, top 20 | 20.0 | 3.25% | 6.40x (5.40 to 7.67) | 13.0% | BEATS RANDOM ONLY | -0.137 (-0.251 to +0.057) | +0.204 | -0.080 |

Reading: two lists (S5 and the learned top 20) find explosions several times better than chance, and still no list makes money. The learned list held 13.0% of the day's explosions (91 hits in 2,798 names); its advantage over the control disappears once the control has the same stop width.

**The day-two list (S5) by quarter of the signal**, whole window, net R per trade (pessimistic), trades in brackets; the control is the same order on every stock:

| List | 2025Q2 | 2025Q3 | 2025Q4 | 2026Q1 | 2026Q2 | 2026Q3 |
|---|---|---|---|---|---|---|
| S5 | +0.069 (17) | -0.074 (106) | -0.293 (75) | -0.261 (109) | +0.400 (253) | +0.035 (175) |
| S4 | -0.438 (142) | -0.380 (870) | -0.596 (635) | -0.497 (563) | +0.013 (1,489) | -0.170 (891) |
| CONTROL_ALL | -0.070 (4,657) | -0.352 (22,092) | -0.502 (21,246) | -0.477 (20,043) | +0.085 (28,113) | -0.386 (22,479) |

Reading: S5's result is one strong quarter; the market itself (the control row) was also at its best in 2026Q2. S5's five best stocks (TBZ, CEMPRO, KRISHANA, MOREPENLAB, SUDEEPPHRM) carry 44.1R of its 68.1R total gain before cost on the late evenings; the placebo (same names, 60 sessions earlier) reproduces 38% of its whole-window excess, so part of it is the kind of stock, not the timing.

## 13. Can a buy-stop capture them

The order placed the evening before: buy-stop at the high + 0.1%, stop at the low. Daily bars cannot tell whether the day's low came before or after the fill, so two bounds are given: pessimistic (a low under the stop on the fill day stops the trade) and optimistic (that low is ignored if the day closes at or above the entry). Late 40% of evenings.

| List | Orders | Filled | Fill day was an explosion | Fill-day R, close vs entry: mean / median | Net R per trade: pessimistic / optimistic | Median risk | Trades risking under 5% |
|---|---|---|---|---|---|---|---|
| S2 | 1,950 | 48.3% | 2.3% | -0.002 / -0.084 | -0.226 / -0.123 | 3.90% | 79.2% (630) |
| S4 | 5,251 | 42.0% | 2.4% | -0.021 / -0.088 | -0.138 / -0.068 | 3.78% | 73.4% (1,405) |
| S5 | 575 | 81.4% | 4.9% | -0.002 / -0.039 | +0.148 / +0.148 | 9.29% | 0.6% (2) |
| S6 | 8,326 | 50.1% | 1.4% | -0.029 / -0.085 | -0.148 / -0.120 | 4.06% | 67.0% (2,076) |
| LEARNED_TOP20 | 2,474 | 47.4% | 6.2% | -0.035 / -0.072 | -0.149 / -0.118 | 8.03% | 11.5% (100) |
| CONTROL_ALL | 136,541 | 43.0% | 1.1% | -0.037 / -0.093 | -0.287 / -0.221 | 3.06% | 83.6% (35,596) |

Reading: the fill day itself returns about zero even for the best list: a buy-stop above the high buys at about that day's close. S5 fills on most orders, but almost every trade risks more than 5% of the entry; it is a wide-stop trade, not a cheap entry into an upper circuit.

## 14. What both studies agree on

1. **Buying everything loses money in R in this window,** whether at the next open (-0.272R per trade) or on a buy-stop above the high (-0.287R per trade, late). Beating that is not the same as making money.
2. **Compression is not the signal.** Tight stocks lose more in R (study 1) and explode less often the next day (study 2, 0.69x).
3. **What does show up is a stock already moving hard:** a 20%+ move in 5 sessions is the one EDGE row in study 1 and a 7.49x sign in study 2; a 10%+ day today is the strongest price sign (11.1x).
4. **Wide stops flatter every list.** Wide-risk bins beat the average stock mostly through lower cost in R (study 1); the learned list's lead vanishes against a risk-matched control (study 2).
5. **The few positive results rest on the same handful of names in one strong stretch.** TBZ is among the five best stocks of both the EDGE row and S5; STALLION is the first of the EDGE row's five and among the most frequent exploders (11 explosions, the most of any stock); S5's result is mostly 2026Q2.

## 15. Limits

- **One window.** One store of 476 sessions (December 2024 to November 2026) and one 60/40 split. Study 1's signal days fall in 41 short market episodes; study 2's late 40% holds one long falling stretch. Many statistics were read at once; the many-tests correction covers each study's own family only.
- **Daily bars only.** The order of events inside a day is unknown: study 1 assumes the stop came first; study 2 gives both bounds. Fills are credited exactly at the stop or trigger, with no slippage beyond the 0.40% cost.
- **The circuit is inferred,** not printed; band changes by the exchange and surveillance measures are invisible.
- **The fund screen is a heuristic** built from return correlations over the whole store (an instrument label that uses later data). A few unsure tickers were left in because they were never liquid in the window. The real NSE fund list should replace it.
- **Catalysts:** only the results calendar covers the window. It has not been established whether the earningspulse source chose its rows by their later reaction (each version's lift is also given without those rows). The 'results due' bin uses the actual filing date as a stand-in for the announced board-meeting date. Announcements, orders and deals start in 2026 and are too thin to test.
- **Choices made after first results:** the risk-matched control (study 2) and the split of the '1-5 sessions' bin were added after results were seen; both are diagnostics, not part of a tier rule. That the learned score's set of signs was fixed before the late evenings were scored is the builder's statement and cannot be checked from file history.
- **Theme membership** is tonight's map applied to the past. IPOs in their first 62 sessions are outside both universes. A stock that stops printing is marked at its last print.
- **Not verified for this report:** the auditor's earningspulse counting slip (section 2) was reported by the audit session and is not in any result file.

## 16. Decisions for the owner

1. **Results PDFs.** Should the results PDFs be downloaded from the NSE archive, slowly and paced, and the growth numbers (sales, profit) extracted? That is the test of what separates the filings that explode from those that do not: today only the date of a filing is known: the evening after a filing a stock explodes 9.26x as often as on an average evening, and the date alone cannot say which filings will.
2. **Navigation.** Should the navigation collapse to the five pages in your specification, with the thirteen existing screens kept inside them (nothing removed)?
3. **On the local machine:** re-run both studies on the store from 2010 (many more rising, choppy and falling episodes); supply the real NSE fund list, the announced results dates (board-meeting intimations) and intraday bars for the fill day (to see whether a buy-stop fill comes before or after the day's low).
4. **The older lists on the screens** (watch list, stalk list, tight-coil pages) are not supported by these studies: the stalk list does not beat the average stock in R, and tightness lowers both the R result and the explosion rate. Until they are replaced, those screens should say so plainly, for example: "a list of names likelier to move, not a list with a measured edge; tight setups did worse than average in these studies."
5. **Forward paper is recording.** Three leader lanes (LEADER_95, MOTION_20, NEARHIGH_95) record every qualifying name from the 2026-11-13 close, frozen; 84 rows were waiting on 13 Nov. The read rule was set before any trade closed: judge a lane at 60 closed picked trades or 200 closed trades in all, and keep it only if its average net R AND its average net R over the same-day average stock both have ranges above zero.

## 17. Files

Study 1, the asymmetry map:

- `web/tools/asym_core.py`: shared rules (entry, stops, six exits, cost in R, fund screen); tests in `web/tools/test_asym_core.py`
- `tools/research/asym_null.py`: the measured zero line (written into the map's `_meta.null`)
- `tools/research/asym_map.py` -> `design/data/asym_map.json` (sections 4 to 8)
- `tools/research/asym_portfolio.py` -> `design/data/asym_portfolio.json` (section 9)
- `web/tools/build_asym_board.py` -> `web/public/data/asym_board.json` (the board: no names under LEAD rows)
- `web/tools/paper_ledger_asym.py` -> `web/public/data/paper_ledger_asym.json` and `design/data/paper_ledger_asym.json` (forward paper, section 16)
- `web/tools/asym_report.py` -> `design/ASYMMETRY_MAP_2026-11-13.md` (the full study report)
- Audit: `tools/research/asym_audit.py` (own code; imports none of the study scripts)

Study 2, the upper-circuit precursors:

- `web/tools/explosion_core.py`: definitions (explosion, inferred circuit, signs, lists); tests in `web/tools/test_explosion_core.py`
- `tools/research/explosion_signs.py` -> `design/data/explosion_signs.json` (sections 10 to 13)
- `web/tools/build_explosion_watch.py` -> `web/public/data/explosion_watch.json` (lists no names: no list makes money)
- `web/tools/explosion_report.py` -> `design/EXPLOSION_SIGNS_2026-11-14.md` (the full study report)
- Audit: `tools/research/explosion_audit.py` (own code)

This report:

- `web/tools/asym_edge_report.py` -> `design/ASYMMETRIC_EDGE_STUDIES_2026-11-14.md` (reads the files above; computes nothing new)
- `tools/research/check_asym_edge_report.py`: checks every number in this report against the result files, the two study reports and the two dated `TASKS.md` entries
- Run, from `SatMaps/`: `python web/tools/asym_edge_report.py` then `python tools/research/check_asym_edge_report.py`. The studies themselves need the NSE daily files: `BHAV=<folder of NSE daily files> python tools/research/<script>.py` (the map before the portfolio; the study before the watch file and the reports).
