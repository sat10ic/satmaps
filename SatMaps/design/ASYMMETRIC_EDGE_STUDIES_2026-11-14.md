# Asymmetric-edge studies, all of them: units of risk, the signs before an upper-circuit day, combining factors, the follow-ups, riding the wave, the loader fix and group strength (14 Nov 2026, updated 16 Nov 2026)

Attribution-ID: attr-satmaps-cloud-asymmetric-edge-report-20261114-062

Updated: attr-satmaps-cloud-asymmetric-edge-report-20261114-065

Updated: attr-satmaps-cloud-newly-liquid-corrections-20261116-097 (sections 20 to 24 added; the insider statements in sections 1, 2 and 19 corrected; the verdict brought up to date)

Updated: attr-satmaps-cloud-edge-to-lead-correction-20261116-105 (section 25 added: the one setup that passed the pre-set rule no longer passes once stocks newly on the liquid list are removed; verdict points 1, 5 and 6, what the studies agree on and the decisions brought up to date; the original numbers stay, marked as before the correction)

Written on the owner's request ("Record the latest studies in a MD like you did last time"), and updated on his request "If all the studies are done, can you update them in the MD as well?". The three studies answer what he asked: "can you think extra hard on making this tool a medium of finding asymmetric edge" (study 1, the asymmetry map, 13 Nov); "you're not finding asymmetric return potential, just generic leaders based... On a daily basis, good stocks hit UC... need to spot their signs" (study 2, the upper-circuit precursor study, 14 Nov); and "What about combining factors like the stage (1&2), history of big moves, already some presence being spotted by DIIs and FIIs etc?" and "Also factors like high ADR, base formation, VCP like signs, valid RHS" (study 3, the combined-factor study, 14 Nov). The later studies (follow-up tests, ride the wave, the loader fix comparison, stock strength by group strength, and the audit finding about newly-liquid stocks) are summarised in sections 20 to 24, each with a pointer to its own report; section 25 is the 16 Nov correction of study 1's one passing setup. Every number below is read from the result files listed in section 29 (a few audit-history figures come from `TASKS.md` or the three study reports, and the sentence says so). Ranges in brackets are 90% ranges from a 10-session block bootstrap over days: if the study were re-run on reshuffled stretches of the same days, the figure would land inside that range nine times in ten. Results are after a 0.40% round-trip cost unless stated. "Per trade" means the average over trades; "per day" means the average over signal days of each day's average (every day counts once). "Own net R" is a list's own average result in R after cost; "excess" is that minus the average liquid stock's on the same days. Research for paper trading only; nothing here is a recommendation to trade.

## 1. Verdict

1. **No edge is established.** Of 487 rows (setups, stock types and traits, each with a stop) measured in study 1, none passes the rule set before the results once stocks newly on the liquid list are removed (one did before the 16 Nov correction, resting on five stocks; section 25). In study 2, no list of names fixed in advance makes money. In study 3, none of 43 factor pools fixed in advance makes money; one, promoter and insider market purchases (PI), beats a random stock, on a short window. The work since (sections 20 to 24) establishes none either, and the two "who is buying" leads are weaker than first reported (point 18).
2. **R and the zero line.** R is a trade's own risk: the distance from the entry to its first stop. +3R means the trade made three times what it risked; -1R is the stop. The zero line was measured, not assumed: 20,000 synthetic trades in a price that drifts neither up nor down, through the same code, reached +3R before the stop 24.14% of the time (theory 25.0%) and made +0.030R per trade before cost, -0.106R after it.
3. **The average liquid stock lost money in R.** Bought at the next open on every evening with a stop under the last three days' low: -0.272R per trade (-0.280R per day) over 274,062 trades, worse than the zero line. "Beats a random stock" is therefore a low bar.
4. **Tightness does not create asymmetry.** The tightest stocks (last 3 days' span under 0.8 normal days; a normal day is the stock's average daily range) were stopped out within 3 sessions 57.92% of the time against 37.9% for the loosest, reached +3R slightly less often (19.73% against 21.31%), and averaged -0.464R per trade against -0.201R.
5. **The one setup that passed the pre-set rule no longer passes.** Before the 16 Nov correction, a stock already in motion that rose 20%+ in 5 sessions (716 trades, 311 stocks) passed: own net +0.19 (+0.04 to +0.44)R per day, +0.161R per trade, and it rested on five stocks (STALLION, INDOTHAI, STLTECH, CUPID, TBZ, 84.1% of its total gain in R before cost; without them -0.015R per trade). Correction, 16 Nov: 19.4% of its trades were in stocks in their first 20 evenings on the liquid list; with those removed from the row and from its benchmark, 577 trades remain, +0.123R per trade, own +0.076 (-0.072 to +0.293)R per day, excess +0.340 (+0.202 to +0.552)R: it beats a random stock but is not shown to make money (LEAD), and that holds for 10- and 40-evening definitions and for removal from the row only (section 25).
6. **The leader approach's lead over holding the market disappears without its five best stocks.** Buying the strongest 5% of stocks by 3-month move (LEADER_95) on Rs 1.5 lakh at 1% risk a trade made +70.0% (the best of ten start dates; median +41.7%), against +6.9% for holding every stock; without its top five stocks +7.0%, without its top ten -3.2%. One simulated path through one 15-month window. Correction, 16 Nov: with signals in newly-liquid stocks removed and the slots re-filled, +29.6% from the first start (median of ten starts +33.9%), and -14.9% / -14.7% / -27.8% without its top 3 / 5 / 10 stocks (section 25).
7. **About 4.2 liquid stocks a day explode** (inferred upper circuit or a 10%+ day; the whole market prints about 14.2 a day, most of them illiquid). Most are reachable: 98.9% traded through the previous day's high; 15.4% opened 5%+ up or were locked all day.
8. **Price, volume and delivery signs the evening before are right 3 to 5 times in 100, against 0.5 in 100 for any stock.** On the last 40% of evenings the learned top 20 (a score combining 14 signs, top 20 names a day) was right 3.25% of the time and the day-two list (up 7%+ today on 3x volume, closing near the high) 4.63%, against 0.51% for any stock.
9. **Two signs raise the odds; compression and dry-up lower them.** Results filed after the close and by midnight (the strict version): 9.26x the normal rate, on 0.90% of stock-days, holding 8.4% of the day's explosions, but 53% of those gapped 5%+ at the open. The stock just had a big day: up 10%+ today 11.1x (0.43% of stock-days, 4.8% of explosions); last 10%+ day 2 to 5 sessions ago 3.63x (1.73%, 6.3%). A 3-day span under 1 normal day gives 0.69x and volume under half its median 0.45x.
10. **No list makes money; the one positive list is a wide-stop trade resting on one quarter and five stocks.** The day-two list made +0.148R per trade on the late 40% of evenings with a median risk of 9.29% of the entry; +0.028R without its top five stocks; by quarter only 2026Q2 is strong (+0.400R per trade). Needed next: the content of results (growth numbers), announced results dates, intraday bars for the fill day, and a re-run on the store from 2010.
11. **The owner's combination finds explosive stocks, mostly because they are volatile** (study 3: stage 1 or early stage 2, three or more 10% days in the past year but none in the last five sessions, and a delivery footprint; 207 first entries). It was followed by an explosion within 20 sessions 2.56x as often as any stock, but only 1.37x (1.12 to 1.65) as often as stocks with the same daily range.
12. **It does not beat its strongest part, and it raises 15% falls too.** The history of big moves alone (three or more 10% days, now resting; 440 first entries) gives 2.60x against any stock and 1.22x against same-volatility stocks. The combination's stocks also fell 15% or more within 20 sessions 2.15x as often as any stock.
13. **Lining up more of the seven factors raises big moves AND falls against all stocks, but flattens at about 1.3x against same-volatility stocks.** Against all stocks the explosion lift rises from 0.80x (no factor) to 2.35x (6 factors), and the fall lift from 0.82x to 1.69x (5 factors); against same-volatility stocks the explosion lift is 1.22x with none, 1.36x with 4, 1.33x with 6.
14. **Stage by itself adds almost nothing, and high ADR is volatility.** Stage 1 or 2: 1.06x against all stocks, 0.95x against same-volatility stocks. A normal day of 4%+: 1.72x against all stocks, 1.03x against same-volatility stocks.
15. **A contraction sequence inside a base behaves differently from plain tightness on rates, but does not convert into R.** Two shrinking ranges in a base (VCP2, 288 first entries): 1.50x against same-volatility stocks, falls 0.82x; plain 3-day tightness: 0.85x, falls 0.99x. Traded with a buy-stop, VCP2 made -0.193R per trade over 152 fills.
16. **Traded, the combination makes nothing.** A standing buy-stop at its 20-session high: 94 fills, +0.034R per trade, -0.175R without its five best stocks; the median stop sits 10.1% under the entry. Tier NOTHING.
17. **On Rs 1.5 lakh, the combination returned -0.1%** (drawdown -31.4%; one path through one window), -16.9% / -22.3% / -26.0% without its top 3 / 5 / 10 stocks, against +3.2% for holding every stock; random picks grew in 8.5% of 200 runs.
18. **Two short-window leads about who is buying; both are weaker than first reported and neither can be judged yet.** Promoter and insider market purchases (2026-05-04..2026-10-15): 1.80x against same-volatility stocks, 47 fills, +0.374R per trade but +0.048R without its five best stocks; fills only May to August 2026, none in falling markets (the audit's figures). By the filing evening, the first moment one could act, 13% of its events (16 of 123) had already risen 5%+ since the insider's trade (the follow-up tests; this replaces an earlier, superseded figure, section 2). 25 of its 123 first entries were stocks in their first 20 evenings on the liquid list; without them it makes +0.280R per trade over 32 fills, a loss without its five best stocks (-0.222R; +0.049R with them in, the five ranked by gross % as the audit does, against +0.048R ranked by gross R above), and 1.60x against same-volatility stocks (section 24). Rising foreign holding (2026-06-15..2026-10-15, not pre-registered): 119 fills, +0.217R per trade, +0.040R without its five best stocks, resting on two quarters of change, one carrying 72% of the fills; crossed with a history of big moves it lost -0.126R per trade over 34 fills (section 20); its newly-liquid share was not measured.
19. **The later studies add no edge.** The follow-up tests found no support for any of their three ideas; one insider cell had too few fills to read (section 20). Riding the wave: 0 of 576 entry, stop and exit cells survive the many-tests correction, 0 meet the support rule (section 21). The corrected price loader changes 0 tiers or verdicts across the four result files (section 22). A stock in a strong group has 1.07x the big-move odds of same-strength stocks, and no group cell earns R beyond same-strength stocks with a range clear of zero (section 23).
20. **A recurring trap: rules that count first entries over-sample stocks that have just joined the liquid list,** and those have usually already run: first-time turnover crossers rose a median +21.3% in the 20 sessions before joining and moved -0.7% in the 20 after; 49% had an explosion in the 20 sessions before, against 9.5% of all liquid stock-evenings. Traded, they lose. They carried part of the insider lead and the registered group-strength candidates (section 24). Every future first-entry study reports their share and a seasoned-versus-seasoned control.

## 2. Audit: what was wrong along the way, and what it changed

Each study was recomputed by an independent agent with its own code, which imports none of the builder's study scripts (`tools/research/asym_audit.py`, `tools/research/explosion_audit.py`, `tools/research/combo_audit.py`). Where the audit found an error, the code was fixed, the study re-run and the audit repeated. The history below is from the dated entries in `TASKS.md` and from the result files.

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

**Study 3, the combined-factor study** (`TASKS.md`: 84 checks passed, 0 failed; re-run for this update with the same result).

- *Recomputed with its own code.* `tools/research/combo_audit.py` rebuilt the stages, the history of big moves, the delivery footprint, the base, right side and contraction, the insider and shareholding flags, the first-entry rule, the outcomes, both controls and the buy-stop with its own loops, and matched the study's figures.
- *It probed the insider result hardest* (all from its `TASKS.md` entry). Filing times: 2,182 of 3,632 purchase filings (60%) are stamped at or after the 15:30 close; all are public before the next open and orders start the next session, so there is no look-ahead, and moving them a full evening later still gives 123 events, 1.82x against same-volatility stocks, 46 fills and +0.373R per trade. Which rows count: market purchases of equity only. Stocks already moving: from the insider's trade to the evening the filing put the stock in the pool it had risen a median of +1.5%; 41% of events had risen 5%+ and 32% 10%+ (measured to the evening the stock entered the pool, which is often later than the filing; superseded by the follow-up tests' registered measure to the filing evening, the first moment one could act: 13% of its events (16 of 123), section 20). The 73 events that had not yet risen 5% still show 1.60x against same-volatility stocks, but only 18 fills. Months and markets: the explosion lift is 1.7x to 3.6x in every month, but fills come only from May to August and none came in falling markets. Without the five best stocks: +0.047R per trade.
- *It checked the same-volatility control is fair.* The combination's median normal day was 5.25% against 5.45% for its band-mates; against the 20 stocks with the nearest normal day the lift is 1.44x, not lower. Putting all the tests into one many-tests family moves the insider pool's q from 0.0108 to 0.0143: it keeps its tier.
- *It found three things under-stated in the study's own report,* now fixed there (no number changed): the answer did not say in plain words that most of the combination's lift is volatility; the insider result was given without its already-moving share, its months and its absence of falling-market fills; and the base rule was worded as "an advance of at least 25%", where the code requires the low of the 60 sessions before the high to be at least 25% under it (an advance of about 33% or more).
- *An earlier brief was wrong about the data.* It said the per-company shareholding file was not in this copy; it is (`shareholding.jsonl`, 5,714 rows), and the study used it as a labelled supplementary measure outside the tiers.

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

**Study 3, the combined-factor study.**

| | Study 3: combined factors |
|---|---|
| Window | first entries 2025-10-15..2026-10-15 (247 evenings); 244,990 universe stock-days on 267 evenings with a full outcome |
| Why it is shorter | the 150-session line and its 40-session slope need 190 sessions of history, so the stage exists only from 2025-09-16; a first entry also needs 20 evenings before it |
| Universe | the same liquid stocks and fund screen as study 2 |
| Unit | the first entry: the first evening a stock is in the pool after at least 20 sessions out of it (one move is counted once) |
| Outcomes, over 20 sessions | an explosion (as in study 2); a close 15%+ below the evening's close (a 15% fall); and a few volatility-neutral versions |
| Controls | every universe stock on the same evening ("any stock"), and stocks in the same normal-daily-range band on the same evening ("same volatility") |
| Entries | a standing buy-stop at the 20-session high + 0.1% for 10 sessions, stop at the lowest low of the 5 sessions before the fill; for base pools also a pivot buy-stop at the base high; also the next open |
| Exit, horizon, cost | HALF3_TRAIL, 40 sessions, 0.40% round trip; both entry-day bounds |

Why the same-volatility control matters: a stock that moves 7% on a normal day reaches a 10% day far more easily than one that moves 2%. A pool that beats any stock but not stocks of the same daily range has found volatile stocks, not a useful combination.

The seven yes-or-no factors, as the code defines them:

- **Stage 1 or 2:** stage 1 = the close hugs a flat 150-session average; early stage 2 = the close is above a rising 150-session average for at most 60 sessions (later stage 2 = longer).
- **High ADR:** the normal daily range is 4% or more.
- **History of big moves (C3):** three or more days of +10% or more in the prior 250 sessions; *resting* adds: none in the last five sessions.
- **Delivery footprint (PP):** two of three: 3+ up-closes on heavy delivery in 10 sessions; delivered share 5+ points above its earlier level; rupees per trade 1.25x its earlier level. A footprint in the tape, not a record of who bought.
- **Base:** 15 to 120 sessions past the 120-session high, 8% to 40% under it, and the lowest low of the 60 sessions before that high at least 25% under the high (an advance of about 33% or more into it).
- **Right-hand side (RHS):** inside a base, turned up off its low, back in the upper 40% of the base, above rising 20- and 50-session averages, with more volume on up days.
- **Contraction (VCP2):** inside a base of 30+ sessions, the last 10-session range at most 0.75 of the one before, on volume under 0.8x the base's average, in the upper half of the base.

Three measures of who is buying sit outside the seven: **PD**, an institution was a net bulk or block buyer in 60 sessions; **PI**, a promoter or insider market purchase was filed in 60 sessions; **PS_FII**, foreign holding rose in the latest quarterly shareholding filing (supplementary, not fixed in advance).

| Institutional data in this copy | Rows | Covers | Use |
|---|---|---|---|
| bulk and block deals | 26,841 (874 foreign, 478 mutual fund, 112 insurer, 19 bank, 14,403 broker desks) | 2026-01-01 to 2026-11-08 | PD, from 1,431 institutional rows; no publication time |
| insider filings | 10,636; 3,632 market purchases | filed 2026-01-01 to 2026-11-07 | PI, by filing date |
| per-company shareholding | 5,714 in 4 quarters | published 2026-01-02 to 2026-10-30 | PS_FII, changes from the March 2026 quarter only |
| market-level foreign flow | 4,059 days | 2010-01-04 to 2026-11-06 | backdrop only |
| market-level foreign and domestic cash | 10 rows | 5 sessions | too short to use |

Missing: deals and insider filings before 2026, shareholding before December 2025, a daily domestic-institution flow series, and a client list for the mixed deal classes.

**Pass rules (study 3):** MAKES MONEY as in study 2, but on the buy-stop at the 20-session high, with the excess measured against same-volatility stocks and 8+ market episodes required. BEATS RANDOM ONLY = beats the same order on any stock. A pool with fewer than 60 first entries is "cannot be judged".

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

## 8. What passed the pre-set rule, and how fragile it was

The one EDGE row before the 16 Nov correction (LEAD after it, once stocks newly on the liquid list are removed; section 25): an IN_MOTION stock whose 5-session move is 20%+, bought at the next open, LOW3 stop. 716 trades, 311 stocks, 232 days, 38 episodes; median risk 9.865% of the entry; reaches +3R 21.79%; own net +0.189 (+0.040 to +0.437)R per day, +0.161R per trade; excess +0.463 (+0.299 to +0.719)R per day; late 40% own net +0.194R per day on 108 days.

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

## 14. Combining factors: each factor alone, and in pairs

First entries over the whole study-3 window. "Explosion" = an explosion within 20 sessions; "15% fall" = a close 15%+ down within 20 sessions. Lift against any stock / against same-volatility stocks; ranges in brackets. The last column is the share of all the window's explosions whose stock was in the pool on one of the 10 evenings before.

| Factor or pair | First entries | Explosion: any stock | Explosion: same volatility | 15% fall: any stock | 15% fall: same volatility | Share of the day's explosions it held beforehand |
|---|---|---|---|---|---|---|
| stage 1 or early stage 2 | 1,440 | 1.06x (0.91 to 1.23) | 0.95x (0.83 to 1.09) | 1.16x | 1.06x | 25.6% |
| stage 1 | 770 | 0.66x (0.46 to 0.76) | 0.92x (0.64 to 1.06) | 0.66x | 0.85x | 5.8% |
| early stage 2 | 1,248 | 1.10x (0.96 to 1.32) | 0.90x (0.80 to 1.06) | 1.27x | 1.06x | 20.7% |
| later stage 2 | 1,000 | 1.23x (0.91 to 1.46) | 0.98x (0.72 to 1.11) | 1.21x | 0.98x | 20.2% |
| history of big moves (3+ 10% days) | 446 | 2.92x (2.51 to 3.32) | 1.41x (1.24 to 1.58) | 2.13x | 1.20x | 39.1% |
| history of big moves, now resting | 440 | 2.60x (2.23 to 2.99) | 1.22x (1.05 to 1.39) | 1.83x | 0.98x | 35.9% |
| delivery footprint | 3,163 | 1.26x (1.15 to 1.37) | 1.13x (1.04 to 1.22) | 1.26x | 1.15x | 35.6% |
| normal day 4%+ | 1,877 | 1.72x (1.49 to 2.02) | 1.03x (0.93 to 1.17) | 1.51x | 0.99x | 79.0% |
| normal day 5%+ | 1,371 | 2.14x (1.96 to 2.43) | 1.01x (0.93 to 1.12) | 1.90x | 1.05x | 50.5% |
| in a base | 1,541 | 1.41x (1.27 to 1.60) | 0.98x (0.89 to 1.09) | 1.25x | 0.86x | 42.2% |
| right-hand side of a base | 968 | 1.58x (1.38 to 1.80) | 1.26x (1.10 to 1.42) | 1.41x | 1.11x | 9.5% |
| contraction in a base | 288 | 1.66x (1.36 to 2.11) | 1.50x (1.22 to 1.89) | 0.82x | 0.76x | 1.7% |
| plain 3-day tightness | 4,635 | 0.97x (0.89 to 1.05) | 0.85x (0.78 to 0.91) | 0.99x | 0.91x | 34.2% |
| stage + history of big moves | 319 | 2.32x (1.99 to 2.75) | 1.29x (1.12 to 1.51) | 2.03x | 1.21x | n/a |
| stage + delivery footprint | 1,169 | 1.14x (0.96 to 1.32) | 1.05x (0.90 to 1.19) | 1.22x | 1.15x | n/a |
| history of big moves + delivery footprint | 621 | 2.30x (2.07 to 2.57) | 1.29x (1.18 to 1.43) | 1.94x | 1.20x | n/a |

Reading: the history of big moves is the strongest single factor and still keeps an edge over same-volatility stocks (1.41x); stage adds nothing once volatility is matched, high ADR is volatility by construction (1.03x), and nearly every factor that raises explosions also raises 15% falls against any stock.

## 15. The owner's combination and the fuller pools

| Pool | First entries | Names on a median evening | Explosion: any stock | Explosion: same volatility | 15% fall: any stock | 15% fall: same volatility | Share of the day's explosions it held beforehand | Tier |
|---|---|---|---|---|---|---|---|---|
| the owner's combination: stage 1 / early 2 + history of big moves, resting + delivery footprint | 207 | 5 | 2.56x (2.04 to 3.18) | 1.37x (1.12 to 1.65) | 2.15x | 1.31x | 4.2% | NOTHING |
| the same with any stage 2 | 366 | 9 | 2.38x (1.98 to 2.88) | 1.27x (1.07 to 1.53) | 2.23x | 1.34x | 6.3% | NOTHING |
| the same with institutional deals or the footprint (short window) | 103 | 7 | 3.01x (1.95 to 3.68) | 1.53x (1.07 to 1.82) | 2.78x | 1.58x | n/a | NOTHING |
| stage 1/2 + ADR 4%+ + history of big moves + base + right side | 164 | 2 | 2.14x (1.53 to 2.69) | 1.16x (0.83 to 1.43) | 1.61x | 0.93x | 2.3% | NOTHING |
| FULL_A + delivery footprint (the owner's whole list) | 62 | 0 | 2.37x (1.47 to 3.37) | 1.31x (0.81 to 1.86) | 1.73x | 1.04x | 0.7% | NOTHING |
| FULL_A within 5% of the base high | 95 | 0 | 2.82x (1.91 to 4.06) | 1.55x (1.04 to 2.19) | 1.78x | 1.05x | n/a | NOTHING |
| stage 1/2 + ADR 4%+ + history + base + contraction | 40 | 0 | 2.54x (1.49 to 4.24) | 1.46x (0.89 to 2.32) | 0.84x | 0.55x | 0.2% | cannot be judged: 40 events |

Reading: the owner's pool is small (about 5 names an evening) and held only 4.2% of the window's explosions beforehand. The same stocks measured 60 sessions earlier show 3.30x against any stock and 2.18x against same-volatility stocks, so the timing adds nothing shown (this placebo leans upward by construction: some of the 10% days that qualify a stock fall inside its window). 66 of the 207 first entries were stocks re-entering the universe.

## 16. Does combining add anything?

A combination earns its place only if its whole range clears its strongest single part (for falls: its calmest part).

| Pool | Outcome | Against | Pool lift (range) | Strongest part's lift | Verdict |
|---|---|---|---|---|---|
| OWNER_COMBO | explosion | any stock | 2.56x (2.04 to 3.18) | 2.60x | not shown to beat its strongest part |
| OWNER_COMBO | explosion | same volatility | 1.37x (1.12 to 1.65) | 1.22x | not shown to beat its strongest part |
| OWNER_COMBO | 15% fall | any stock | 2.15x (1.64 to 2.74) | 1.16x | not fewer falls than its calmest part |
| PAIR_CHAR_PP | explosion | any stock | 2.30x (2.07 to 2.57) | 2.60x | not shown to beat its strongest part |
| PAIR_CHAR_PP | explosion | same volatility | 1.29x (1.18 to 1.43) | 1.22x | not shown to beat its strongest part |
| PAIR_CHAR_PP | 15% fall | any stock | 1.94x (1.66 to 2.27) | 1.26x | not fewer falls than its calmest part |
| FULL_A | explosion | any stock | 2.14x (1.53 to 2.69) | 2.92x | not shown to beat its strongest part |
| FULL_A | explosion | same volatility | 1.16x (0.83 to 1.43) | 1.41x | not shown to beat its strongest part |
| FULL_A | 15% fall | any stock | 1.61x (1.08 to 2.02) | 1.25x | not fewer falls than its calmest part |
| FULL_B | explosion | any stock | 2.37x (1.47 to 3.37) | 2.92x | not shown to beat its strongest part |
| FULL_B | explosion | same volatility | 1.31x (0.81 to 1.86) | 1.41x | not shown to beat its strongest part |
| FULL_B | 15% fall | any stock | 1.73x (1.16 to 2.60) | 1.25x | not fewer falls than its calmest part |

Lining up more of the seven factors (first entries at exactly k factors):

| Factors on | First entries | Explosion: any stock | Explosion: same volatility | 15% fall: any stock |
|---|---|---|---|---|
| 0 | 1,282 | 0.80x (0.66 to 0.95) | 1.22x (1.07 to 1.39) | 0.82x (0.66 to 0.97) |
| 1 | 2,205 | 1.14x (0.99 to 1.27) | 1.18x (1.02 to 1.30) | 1.02x (0.94 to 1.13) |
| 2 | 2,498 | 1.31x (1.21 to 1.42) | 1.05x (0.96 to 1.14) | 1.18x (1.05 to 1.25) |
| 3 | 1,788 | 1.61x (1.46 to 1.78) | 1.06x (0.97 to 1.15) | 1.56x (1.41 to 1.71) |
| 4 | 996 | 2.22x (2.04 to 2.54) | 1.36x (1.25 to 1.56) | 1.59x (1.39 to 1.75) |
| 5 | 340 | 2.25x (1.87 to 2.69) | 1.34x (1.10 to 1.60) | 1.69x (1.36 to 2.01) |
| 6 | 80 | 2.35x (1.55 to 3.16) | 1.33x (0.87 to 1.79) | 1.39x (0.94 to 2.03) |

Reading: no combination beats its strongest part. More factors pick more volatile stocks: big moves and falls both rise against all stocks, while against same-volatility stocks the lift stays near 1.3x from four factors on.

## 17. Contraction and the right-hand side, beside plain tightness

| Pool | First entries | Explosion: any stock | Explosion: same volatility | 15% fall: any stock | 15% fall: same volatility | Buy-stop: trades | Net R per trade | Median risk |
|---|---|---|---|---|---|---|---|---|
| plain 3-day tightness | 4,635 | 0.97x (0.89 to 1.05) | 0.85x (0.78 to 0.91) | 0.99x | 0.91x | 1,387 | -0.095 | 6.69% |
| two contractions in a base | 288 | 1.66x (1.36 to 2.11) | 1.50x (1.22 to 1.89) | 0.82x | 0.76x | 152 | -0.193 | 6.77% |
| three contractions in a base | 70 | 1.49x (0.35 to 2.24) | 1.67x (0.40 to 2.52) | 0.32x | 0.33x | 31 | -0.073 | 6.33% |
| right-hand side of a base | 968 | 1.58x (1.38 to 1.80) | 1.26x (1.10 to 1.42) | 1.41x | 1.11x | 596 | +0.002 | 8.35% |
| any base | 1,541 | 1.41x (1.27 to 1.60) | 0.98x (0.89 to 1.09) | 1.25x | 0.86x | 274 | +0.011 | 9.66% |
| base + right side + contraction | 158 | 1.41x (1.01 to 1.82) | 1.30x (0.92 to 1.69) | 0.69x | 0.64x | 95 | -0.192 | 6.31% |

Reading: plain tightness does nothing over 20 sessions (and lowered next-day explosions to 0.69x in study 2), while a contraction sequence inside a base raises explosions against same-volatility stocks and lowers falls. The rare three-contraction version (70 first entries) is too thin to read. None of them makes money with a buy-stop.

## 18. Combining factors, traded: in R and on Rs 1.5 lakh

Standing buy-stop at the 20-session high (pessimistic and optimistic entry-day bounds); the next-open entry with the LOW3 stop for comparison. Whole window; per trade unless stated.

| Pool | Orders | Filled | Trades | Net R per trade: pessimistic / optimistic | Net R per day (range) | Excess over same volatility, per day | Median risk | Risking under 5% | Without its top 5 stocks | Next open, net R per trade |
|---|---|---|---|---|---|---|---|---|---|---|
| OWNER_COMBO | 195 | 48.2% | 94 | +0.034 / +0.034 | -0.018 (-0.347 to +0.577) | +0.088 (-0.167 to +0.520) | 10.13% | 0.0% | -0.175 | -0.132 |
| C3R | 390 | 42.6% | 166 | -0.018 / +0.006 | -0.029 (-0.228 to +0.310) | +0.036 (-0.164 to +0.301) | 11.37% | 1.8% | -0.127 | -0.180 |
| PP | 2,903 | 47.0% | 1,364 | -0.034 / -0.029 | -0.101 (-0.232 to +0.080) | +0.046 (-0.026 to +0.138) | 8.11% | 11.9% | -0.065 | -0.127 |
| STAGE12 | 1,258 | 36.0% | 453 | -0.093 / -0.073 | -0.145 (-0.329 to +0.115) | -0.003 (-0.126 to +0.143) | 7.71% | 13.5% | -0.159 | -0.270 |
| FULL_A | 136 | 68.4% | 93 | -0.127 / -0.090 | -0.165 (-0.439 to +0.427) | -0.048 (-0.327 to +0.412) | 10.27% | 3.2% | -0.393 | -0.055 |
| FULL_B | 57 | 68.4% | 39 | +0.244 / +0.244 | +0.386 (+0.023 to +1.173) | +0.486 (+0.224 to +1.042) | 9.89% | 0.0% | -0.149 | -0.167 |
| RHS | 836 | 71.3% | 596 | +0.002 / +0.014 | -0.150 (-0.319 to +0.052) | -0.027 (-0.130 to +0.079) | 8.35% | 9.7% | -0.052 | +0.010 |
| VCP2 | 252 | 60.3% | 152 | -0.193 / -0.193 | -0.221 (-0.372 to +0.018) | -0.055 (-0.163 to +0.101) | 6.77% | 20.4% | -0.338 | -0.080 |

FULL_A with the pivot entry at its base high: 43 trades, -0.102R per trade. The owner's combination by quarter of the signal (net R per trade, trades): 2025Q4 -1.009 (12); 2026Q1 +0.291 (16); 2026Q2 +0.416 (44); 2026Q3 -0.349 (22).

Reading: the combination's small positive average rests on its five best stocks (DEEDEV, EMIL, STLTECH, APARINDS, QPOWER) and swings by quarter from -1.009 to +0.416R per trade; its stops are wide (none of its trades risked under 5%). The one pool with a range above zero, FULL_B (+0.386R per day), has only 39 fills, under the 60 its tier needs, and turns to -0.149R per trade without its five best stocks.

On Rs 1.5 lakh (study 1's account engine; one path through one window, signals 2025-10-15..2026-09-15, simulated 2025-10-16..2026-11-13):

| Lane | Return at 1% risk | Max drawdown | Trades | Without top 3 / 5 / 10 stocks | Ten start dates: min / median / max | Random runs it beat |
|---|---|---|---|---|---|---|
| OWNER_COMBO | -0.1% | -31.4% | 122 | -16.9% / -22.3% / -26.0% | -0.1% / +22.8% / +34.1% | 91.5% |
| PP | -14.7% | -20.8% | 148 | -15.9% / -19.0% / -28.9% | -14.7% / -2.5% / +7.4% | 67.0% |
| FULL_A | +3.8% | -13.6% | 83 | -15.4% / -23.6% / -34.5% | -4.8% / +13.6% / +20.2% | 95.0% |
| FULL_B | -5.9% | -15.9% | 47 | -15.2% / -19.0% / -24.4% | -5.9% / +2.3% / +4.8% | 86.0% |
| Random-pick control (200 runs) | median end Rs 1,21,304 | median -26.6% | | grew in 8.5% of runs | | |
| Hold all 900 names, equal weight | +3.2% | -19.4% | | | | |

Reading: every lane ends below holding the market once its three best stocks are removed, and several start dates gave very different results: one path through one window settles nothing.

## 19. Who is buying: institutional deals, insiders and foreign holding

These measures exist only from 2026 in this copy, so every result here is a short-window result.

| Measure | Window | First entries | Explosion: same volatility | 15% fall: any stock | Buy-stop trades | Net R per trade | Without its top 5 stocks | Market episodes | Tier |
|---|---|---|---|---|---|---|---|---|---|
| an institution was a net bulk or block buyer | 2026-05-04..2026-10-15 | 103 | 0.97x (0.51 to 1.51) | 1.72x | 37 | +0.085 | -0.335 | 8 | NOTHING |
| a domestic institution was | 2026-05-04..2026-10-15 | 72 | 0.90x (0.38 to 1.56) | 0.86x | 26 | -0.323 | -0.841 | 8 | NOTHING |
| a foreign institution was | 2026-05-04..2026-10-15 | 65 | 0.95x (0.32 to 1.71) | 2.01x | 23 | +0.516 | -0.110 | 6 | NOTHING |
| a promoter or insider market purchase was filed | 2026-05-04..2026-10-15 | 123 | 1.80x (1.56 to 2.10) | 0.85x | 47 | +0.374 | +0.048 | 8 | BEATS RANDOM ONLY |
| foreign holding rose last quarter (supplementary) | 2026-06-15..2026-10-15 | 475 | 1.14x (0.92 to 1.43) | 0.87x | 119 | +0.217 | +0.040 | 9 | not tiered |

Why the insider result is a lead, not a finding: its 47 fills come from 31 signal evenings in 8 market episodes, only from May to August 2026 and none in falling markets; its five best stocks (STLTECH, PAISALO, EBGNG, MAHSEAMLES, KABRAEXTRU) made 15.9 of its 19.7R before cost (the months and the falling-market count are the audit's, recorded in `TASKS.md`). By the filing evening, the first moment one could act, 13% of its events (16 of 123) had already risen 5%+ since the insider's trade (the follow-up tests' registered measure; it supersedes the audit's earlier figure, which was measured to the later evening the stock entered the pool).
Correction, 16 Nov 2026 (newly-liquid entries, section 24): 25 of the insider pool's 123 first entries (20.3%) were stocks in their first 20 evenings on the liquid list. Without them: explosion 2.79x -> 2.17x against any stock and 1.80x -> 1.60x against same-volatility stocks; buy-stop 47 -> 32 fills, +0.374R -> +0.280R per trade, and without its five best stocks +0.049R -> -0.222R (the audit ranks the five by summed gross % of the entry; the table's +0.048 ranks them by gross R). The insider lead is weaker than reported and does not survive the loss of its five best stocks once newly-liquid entries are removed. The table above keeps the audited figures.
Why rising foreign holding is a lead, not a finding: it was not fixed in advance; the change exists only for two quarters, and by the audit's count the March quarter's filings gave 33 fills and June's 86 (72% of them); without its five best stocks it makes +0.040R per trade.

Reading: the institutional deal data says nothing yet; insider purchases and rising foreign holding are the only measures in all three studies that point somewhere new, both are weaker than first reported, and both need more quarters and forward paper before they can be judged.

## 20. Follow-up tests A1 to A3 (14 Nov 2026, exploratory)

Full report: `design/FOLLOWUP_TESTS_2026-11-14.md` (`design/data/followup_tests.json`). Exploratory: the ideas were formed on this same window, so nothing here can be tiered.

- **A1, two contractions in a base, bought at the 10-session high:** -0.203R per trade over 177 fills (at the 20-session high -0.193R); with the stop under the whole contraction -0.079R: no support.
- **A2, a wider stop floor:** for the average liquid stock, a floor of one normal day lifts net R per trade from -0.272 to -0.212, but the loss per trade grows from 0.51% to 0.61% of the entry: it relabels R.
- **A3, who is buying plus a history of big moves** (bought at the 20-session high, as study 3 traded it): either kind of buying with that history -0.258R per trade over 39 fills; insiders with it +0.414R over only 26 fills (needs 30 to read); foreign holding with it -0.126R over 34; at the 10-session high (the follow-ups' main order) -0.238R over 45, +0.342R over 28 and -0.074R over 40. Of the insider pool's events, 13% (16 of 123) had already risen 5%+ by the filing evening.
- **Forward paper:** lanes PI, PS_FII are frozen and hold 0 rows (the feeds end before their start rule).

## 21. Riding the wave: entries, stops and exits (14 Nov 2026, exploratory)

Full report: `design/RIDE_THE_WAVE_2026-11-14.md` (`design/data/ride_the_wave.json`). 96 recipes on 6 pools = 576 cells; 0 survive the many-tests correction and 0 meet the support rule. History of big moves (C3R), reference recipe: -0.018R per trade over 166 fills; best-ranked cell E1S3X4A1 +0.187R over 179, -0.79% of the entry per trade without its five best stocks. Owner's combination: reference +0.034R, best-ranked E3S1X3A1 +0.754R. Most big falls never worked: only 15.0% of C3R's 15% fallers first traded 10% above the entry. Without newly-liquid entries (section 24) C3R improves slightly; the owner's combination barely moves. 6 forward lanes are frozen and hold 0 rows.

## 22. The price loader fix: every study re-run on the corrected loader (15 Nov 2026)

Full report: `design/LOADER_FIX_2026-11-15.md` (`design/data/chain_fix_comparison.json`). The shared loader restarted its split adjustment at a missed session; `web/tools/panel_fixed.py` carries it through. Each study was re-run on the corrected loader into scratch and compared value by value:

| Result file | Values compared | Moved beyond the 3rd decimal | Tier or verdict changes | Screen numbers moved (of shown) |
|---|---|---|---|---|
| study 1, asymmetry map | 50,333 | 4,416 | 0 | 41 of 315 |
| study 1, account simulation of the leader lanes | 1,735 | 44 | 0 | 3 of 16 |
| study 2, explosion signs | 11,588 | 333 | 0 | 0 of 155 |
| study 3, combined factors | 79,000 | 9,772 | 0 | 27 of 138 |

The study files and the screens keep the audited old-loader numbers; each frozen ledger keeps the loader it was frozen on.

## 23. Stock strength and group strength (16 Nov 2026, exploratory)

Full report: `design/RS_GROUP_STRENGTH_2026-11-16.md` (`design/data/rs_group_strength.json`). Each stock's industry group (the stock itself left out) against stocks of the same own strength. Over every member evening: any stock in a top-fifth group 1.07x (1.00 to 1.11) big-move odds, a weaker stock in a strong group 1.10x (1.02 to 1.17), a strong stock in a strong group 1.02x (0.94 to 1.07); no cell earns R beyond same-strength stocks with a range clear of zero. The registered rule marked 4 cells as forward-paper candidates; they lean on newly-liquid stocks (1.48x against same-strength stocks; seasoned 0.94x). With those removed from cell and control, a weaker stock in a strong group is 1.27x (1.09 to 1.42). Nothing here is an edge.

## 24. A recurring trap: first entries and newly-liquid stocks

Source: the audit of section 23 (`tools/research/rs_group_audit.py` -> `design/data/rs_group_audit_extra.json`; descriptive, measured after the study). A stock joins the liquid list when its 20-session median turnover reaches Rs 5 crore with 63 sessions of prices, so it usually joins because it is already traded hard. A first-entry rule (the first evening in a pool after 20 out of it, used by studies 3, ride the wave and group strength) catches it on joining: 10.4% of liquid stock-evenings are newly on the list, but 44.8% of the first entries of the group study's plain cell (a stock under rank 80 in a group outside the top fifth).

- **They have already run:** first-time turnover crossers rose a median +21.3% in the 20 sessions before joining and moved -0.7% in the 20 after; 49% had an explosion in the 20 sessions before, against 9.5% of all liquid stock-evenings.
- **Their extra big moves are mostly volatility:** in their first 20 evenings on the list, 0.95x against stocks of the same normal daily range but 1.55x against same-strength stocks (normal day 5.2% against 3.3% for seasoned stocks).
- **Traded, they lose:** reference recipe -0.124R per trade (-0.170R without the five best stocks).

How much each earlier headline rested on them (with / without the entries in their first 20 evenings on the list; buy-stop, pessimistic bound; all figures are the audit's recomputation, whose top five are ranked by summed gross % of the entry as in ride the wave, so study 3's own without-top-5 figures, ranked by gross R (verdict points 16 and 18, sections 18 and 19), differ slightly):

| Study, pool | First entries | Newly liquid | Explosion vs any stock | vs same volatility | Reference buy-stop, net R per trade | Without its top 5 (by gross %) | Wide trail, net R per trade |
|---|---|---|---|---|---|---|---|
| Study 3, owner's combination | 207 | 24 | 2.56x / 2.19x | 1.37x / 1.26x | +0.034 / +0.036 | -0.162 / -0.195 | not measured |
| Study 3, history of big moves | 440 | 113 | 2.60x / 2.35x | 1.22x / 1.17x | -0.018 / +0.045 | -0.114 / -0.096 | not measured |
| Study 3, insider purchases | 123 | 25 | 2.79x / 2.17x | 1.80x / 1.60x | +0.374 / +0.280 | +0.049 / -0.222 | not measured |
| Ride the wave, history of big moves | 390 | 96 | not measured | not measured | -0.018 / +0.045 | -0.114 / -0.096 | +0.180 / +0.240 |
| Ride the wave, owner's combination | 195 | 22 | not measured | not measured | +0.034 / +0.036 | -0.162 / -0.195 | +0.346 / +0.343 |

Reading: the insider lead is weaker than reported and does not survive the loss of its five best stocks once newly-liquid entries are removed; the history-of-big-moves results improve slightly; the owner's combination barely moves. Each study report carries this as a dated correction; its original numbers remain as audited. The guard for future work: `web/tools/liquid_age.py` gives every stock-evening's liquid age; `design/STUDY_METHOD_ADDENDUM_2026-11-16.md` requires the newly-liquid share and a seasoned-versus-seasoned control in every first-entry study, and same-strength controls that also match volatility; `web/tools/paper_read_cohorts.py` adds a seasoned-cohort read beside each forward-paper lane's registered read (`design/PAPER_READ_COHORTS_PREREG_2026-11-16.md`): a lane counts as supported only if both pass.

## 25. Correction, 16 Nov 2026: the one passing setup no longer passes

Source: the first-entry check of studies 1 and 2 (`tools/research/first_entry_check_s12.py` -> `design/data/first_entry_check_s12.json`, report `design/FIRST_ENTRY_CHECK_STUDIES_1_2_2026-11-16.md`) and its independent audit (`tools/research/first_entry_check_s12_audit.py` -> `design/data/first_entry_check_s12_audit.json`, commit `9596453`). Each study was re-run through its own unchanged code and loader; the unchanged run reproduced its audited result exactly; then stock-days in a stock's first 20 evenings on the liquid list were removed from the rows AND from their benchmark. The audited study files stay as they are; the correction is the dated layer `design/data/tier_corrections.json`, which the board, tonight's read, the findings and this report apply.

- **The row:** 716 trades, 139 of them newly liquid (19.4%). Without them in row and benchmark: 577 trades, +0.123R a trade (was +0.161); own +0.076R a day (-0.072 to +0.293) (was +0.189 (+0.040 to +0.437)); excess over the average stock +0.340 (+0.202 to +0.552)R a day; q 0.012. Under the study's own rule it reads LEAD ("beats a random stock; not shown to make money"), lacking only "own net R range above zero". Rows passing the pre-set rule: 1 before, 0 after.
- **Why it fell:** the 139 newly-liquid trades made +0.322R a trade, 33.7% of the row's gross R; of the five stocks carrying 84.1% of it, STALLION (3), INDOTHAI (12) had newly-liquid trades, STLTECH, CUPID, TBZ none.
- **Robust to the definition:** newly liquid as the first 10 liquid evenings: LEAD (own +0.141 (-0.020 to +0.389)); first 40: LEAD (own +0.061 (-0.090 to +0.298)); removed from the row only, benchmark untouched: LEAD (excess +0.338 (+0.202 to +0.550)).

Accounts (Rs 1.5 lakh, 1% risk a trade, the ten fixed start dates; signals in newly-liquid stocks removed before the run, slots re-filled by the same ranking; with / without):

| Lane | Return, first start | Median of ten starts | Best / worst start | Drawdown | Without top 3 / 5 / 10 stocks |
|---|---|---|---|---|---|
| LEADER_95 | +70.0% / +29.6% | +41.7% / +33.9% | +70.0%, +20.0% / +53.1%, +23.9% | -23.8% / -27.2% | +18.6% / +7.0% / -3.2% ; -14.9% / -14.7% / -27.8% |
| MOTION_20 | +26.1% / +2.4% | +20.7% / +5.0% | +30.9%, +15.4% / +11.4%, +0.8% | -9.3% / -11.1% | +5.5% / -7.4% / -15.3% ; -12.9% / -17.3% / -27.9% |
| NEARHIGH_95 | -12.7% / -1.8% | +5.1% / +2.6% | +19.8%, -12.7% / +24.8%, -1.8% | -39.4% / -38.9% | -32.4% / -38.7% / -48.6% ; -22.6% / -32.0% / -48.8% |

Deleting the newly-liquid trades from the old path instead of re-running would give +30.4% and +12.1%: re-filling matters for MOTION_20. Study 2's signs and list labels hold (base rate 0.4642% with, 0.4404% without newly-liquid stock-days; no list's label changes).

Decision taken on the owner's behalf (16 Nov): the tool stops saying any setup made money. Tonight's read shows the in-motion row as "Beats random only", the board's money list is empty by correction, and the forward-paper MOTION_20 lane (rule unchanged, `web/tools/paper_ledger_asym.py` frozen) is now the test.

## 26. What the studies agree on

1. **Volatility explains most of what looks like a sign.** Large daily ranges make 10% days easy by arithmetic: wide stops flatter every list in R (study 1); the learned list's lead vanishes against a risk-matched control (study 2); the owner's combination falls from 2.56x to 1.37x against same-volatility stocks, and high ADR alone to 1.03x (study 3).
2. **Nothing built from end-of-day price, volume and delivery makes money in this window.** Buying everything loses in R (-0.272R per trade at the next open; -0.287R on a buy-stop), and no row, list or pool built on these data clears the pre-set bar once newly-liquid stocks are removed (one row did before the 16 Nov correction, resting on five stocks; section 25).
3. **Tightness alone lowers the odds; a contraction sequence does not.** Tight stocks lose more in R (study 1), explode less often the next day (0.69x, study 2) and do nothing over 20 sessions (0.85x, study 3); two shrinking ranges inside a base give 1.50x with fewer falls, but still no money with a buy-stop.
4. **Recent explosive behaviour and news raise the odds.** A 20%+ move in 5 sessions was the one EDGE row (study 1; LEAD after the 16 Nov correction, section 25) and a 7.49x sign (study 2); a 10%+ day today is 11.1x and results filed after the close 9.26x (study 2); the history of big moves is the strongest of the owner's factors (1.41x against same-volatility stocks, study 3).
5. **The few winners are shared across studies.** TBZ is among the five best stocks of both the in-motion row (EDGE before the correction) and the day-two list; STALLION is the first of that row's five and among the most frequent exploders (11 explosions); STLTECH is among the five best of that row, the owner's combination and the insider pool; and the positive stretches cluster in 2026Q2 in studies 2 and 3.
6. **The new information worth pursuing is who is buying.** Promoter and insider market purchases (1.80x against same-volatility stocks) and rising foreign holding are the only measures that point somewhere the price data does not; both rest on short windows and a few stocks, and both are weaker than first reported (point 18).
7. **Counting first entries flatters a rule.** A pool's first entries over-sample stocks that have just joined the liquid list, which have usually already run and then lose (section 24); a same-strength control does not catch it because those stocks are more volatile. The owner's combination, the history of big moves, the insider pool and the group cells all carried some, and so did study 1's one passing row, which no longer passes without them (section 25).

## 27. Limits

- **One window.** One store of 476 sessions (December 2024 to November 2026) and one 60/40 split. Study 1's signal days fall in 41 short market episodes; study 2's late 40% holds one long falling stretch. Many statistics were read at once; the many-tests correction covers each study's own family only.
- **Daily bars only.** The order of events inside a day is unknown: study 1 assumes the stop came first; studies 2 and 3 give both bounds. Fills are credited exactly at the stop or trigger, with no slippage beyond the 0.40% cost.
- **The circuit is inferred,** not printed; band changes by the exchange and surveillance measures are invisible.
- **The fund screen is a heuristic** built from return correlations over the whole store (an instrument label that uses later data). A few unsure tickers were left in because they were never liquid in the window. The real NSE fund list should replace it.
- **Catalysts:** only the results calendar covers the window. It has not been established whether the earningspulse source chose its rows by their later reaction (each version's lift is also given without those rows). The 'results due' bin uses the actual filing date as a stand-in for the announced board-meeting date. Announcements, orders and deals start in 2026 and are too thin to test.
- **Choices made after first results:** the risk-matched control (study 2) and the split of the '1-5 sessions' bin were added after results were seen; both are diagnostics, not part of a tier rule. That the learned score's set of signs was fixed before the late evenings were scored is the builder's statement and cannot be checked from file history.
- **Theme membership** is tonight's map applied to the past. IPOs in their first 62 sessions are outside all three universes. A stock that stops printing is marked at its last print.
- **Study 3 is shorter:** first entries run 2025-10-15..2026-10-15 (247 evenings) because the stage needs 190 sessions of history; its R windows end in September 2026.
- **Study 3's institutional data is thin:** deals and insider filings start in 2026, and the shareholding change covers two quarters; the insider and foreign-holding results are short-window leads.
- **Study 3's placebo leans upward by construction:** pools built on past 10% days count some of those days inside the placebo's own window, so the placebo can only show the timing is not proven, not that it is worthless.
- **Pools with fewer than 60 first entries are not judged** (OC_PD, OC_PI, FULL_VCP, FULL_B_PN, FULL_VCP_PN).
- **Stocks re-entering the universe count as first entries** (66 of the owner's 207).
- **Newly-liquid entries** were measured after the studies, by the group-strength audit (section 24) and, for studies 1 and 2, by a re-run without them (section 25); the studies' own files stay as audited and the corrections sit beside them.
- **Not verified for this report:** the auditor's earningspulse counting slip (section 2) was reported by the audit session and is not in any result file.

## 28. Decisions for the owner

1. **Results PDFs.** Should the results PDFs be downloaded from the NSE archive, slowly and paced, and the growth numbers (sales, profit) extracted? That is the test of what separates the filings that explode from those that do not: today only the date of a filing is known; the evening after a filing a stock explodes 9.26x as often as on an average evening, and the date alone cannot say which filings will. (The shareholding question needs no download: the per-company file is already in this copy; the results PDFs still do.)
2. **Navigation.** Should the navigation collapse to the five pages in your specification, with the thirteen existing screens kept inside them (nothing removed)?
3. **On the local machine:** re-run all three studies on the store from 2010 (many more rising, choppy and falling episodes); supply the real NSE fund list, the announced results dates (board-meeting intimations), deal and insider history before 2026, more quarters of shareholding, and intraday bars for the fill day (to see whether a buy-stop fill comes before or after the day's low).
4. **The older lists on the screens** (watch list, stalk list, tight-coil pages) are not supported by these studies: the stalk list does not beat the average stock in R, and tightness lowers both the R result and the explosion rate. Until they are replaced, those screens should say so plainly, for example: "a list of names likelier to move, not a list with a measured edge; tight setups did worse than average in these studies."
5. **Forward paper is recording.** Three leader lanes (LEADER_95, MOTION_20, NEARHIGH_95) record every qualifying name from the 2026-11-13 close, frozen; 84 rows were waiting on 13 Nov. The read rule was set before any trade closed: judge a lane at 60 closed picked trades or 200 closed trades in all, and keep it only if its average net R AND its average net R over the same-day average stock both have ranges above zero.
6. **The two "who is buying" lanes are frozen** (14 Nov, owner's yes): PI, PS_FII, read rule set before any signal. Their replay results (47 and 119 fills, two quarters of data) cannot settle either one; only new quarters can. Each forward lane now also has a seasoned-cohort read registered beside its own (section 24).
7. **Taken on the owner's behalf (16 Nov): no setup is called "made money".** After the correction (section 25) no measured setup passes the pre-set rule, so the screens say "beats a random stock; not shown to make money" for the in-motion row, the board's money list is empty, and the forward-paper lanes, whose rules are unchanged, are the test. The audited study files are not edited; the correction is a dated, traceable layer (`design/data/tier_corrections.json`, `web/tools/build_tier_corrections.py`).

## 29. Files

Study 1, the asymmetry map:

- `web/tools/asym_core.py`: shared rules (entry, stops, six exits, cost in R, fund screen); tests in `web/tools/test_asym_core.py`
- `tools/research/asym_null.py`: the measured zero line (written into the map's `_meta.null`)
- `tools/research/asym_map.py` -> `design/data/asym_map.json` (sections 4 to 8)
- `tools/research/asym_portfolio.py` -> `design/data/asym_portfolio.json` (section 9)
- `web/tools/build_asym_board.py` -> `web/public/data/asym_board.json` (the board: no names under LEAD rows)
- `web/tools/paper_ledger_asym.py` -> `web/public/data/paper_ledger_asym.json` and `design/data/paper_ledger_asym.json` (forward paper, section 28)
- `web/tools/asym_report.py` -> `design/ASYMMETRY_MAP_2026-11-13.md` (the full study report)
- Audit: `tools/research/asym_audit.py` (own code; imports none of the study scripts)

Study 2, the upper-circuit precursors:

- `web/tools/explosion_core.py`: definitions (explosion, inferred circuit, signs, lists); tests in `web/tools/test_explosion_core.py`
- `tools/research/explosion_signs.py` -> `design/data/explosion_signs.json` (sections 10 to 13)
- `web/tools/build_explosion_watch.py` -> `web/public/data/explosion_watch.json` (lists no names: no list makes money)
- `web/tools/explosion_report.py` -> `design/EXPLOSION_SIGNS_2026-11-14.md` (the full study report)
- Audit: `tools/research/explosion_audit.py` (own code)

Study 3, the combined factors:

- `web/tools/combo_core.py`: definitions (stages, history of big moves, footprint, base, right side, contraction, insider and shareholding flags, first entry); tests in `web/tools/test_combo_core.py`
- `tools/research/combo_factors.py` -> `design/data/combo_factors.json` (sections 14 to 19)
- `web/tools/build_combo_pool.py` -> `web/public/data/combo_pool.json` (counts only; no names, since no pool makes money)
- `web/tools/combo_report.py` -> `design/COMBINED_FACTORS_2026-11-14.md` (the full study report; its three wording fixes were made for this update)
- Audit: `tools/research/combo_audit.py` (own code; run with `BHAV=<folder of NSE daily files>`)

Later studies (sections 20 to 24), each with its own report:

- Follow-up tests: `tools/research/followup_tests.py` -> `design/data/followup_tests.json`, report `design/FOLLOWUP_TESTS_2026-11-14.md`
- Ride the wave: `tools/research/ride_the_wave.py` -> `design/data/ride_the_wave.json`, report `design/RIDE_THE_WAVE_2026-11-14.md` (`tools/research/wave_report.py`)
- Loader fix: `web/tools/panel_fixed.py`; comparison `design/data/chain_fix_comparison.json`, report `design/LOADER_FIX_2026-11-15.md`
- Stock strength x group strength: `web/tools/group_core.py`, `design/data/rs_group_strength.json`, report `design/RS_GROUP_STRENGTH_2026-11-16.md`; audit `tools/research/rs_group_audit.py` -> `design/data/rs_group_audit_extra.json`
- Newly-liquid guard: `web/tools/liquid_age.py`, `design/STUDY_METHOD_ADDENDUM_2026-11-16.md`; forward cohort read `web/tools/paper_read_cohorts.py` -> `web/public/data/paper_read_cohorts.json`
- The 16 Nov correction (section 25): `tools/research/first_entry_check_s12.py` -> `design/data/first_entry_check_s12.json`, report `design/FIRST_ENTRY_CHECK_STUDIES_1_2_2026-11-16.md`; audit `tools/research/first_entry_check_s12_audit.py` -> `design/data/first_entry_check_s12_audit.json`; correction layer `web/tools/build_tier_corrections.py` -> `design/data/tier_corrections.json`

This report:

- `web/tools/asym_edge_report.py` -> `design/ASYMMETRIC_EDGE_STUDIES_2026-11-14.md` (reads the files above; computes nothing new)
- `tools/research/check_asym_edge_report.py`: checks every number in this report against the result files, the three study reports and the studies' dated `TASKS.md` entries
- Run, from `SatMaps/`: `python web/tools/asym_edge_report.py` then `python tools/research/check_asym_edge_report.py`. The studies themselves need the NSE daily files: `BHAV=<folder of NSE daily files> python tools/research/<script>.py` (the map before the portfolio; each study before its board, watch or pool file and its report).
