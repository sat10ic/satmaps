# Edge hunt A: is the leader portfolio a repeatable way to make money? (16 Nov 2026, EXPLORATORY)

Attribution-ID: attr-satmaps-cloud-edge-hunt-a-20261116-114 (builder) · attr-satmaps-cloud-edge-hunt-a-audit-20261116-117 (independent audit, `tools/research/edge_hunt_a_audit.py`)

Registration `design/EDGE_HUNT_A_PREREG_2026-11-16.md` (written first; the script refuses to run if it changes). Every number below is read from `design/data/edge_hunt_a.json` by `tools/research/edge_hunt_a.py`. Signals 2025-06-17 .. 2026-09-15, simulated to 2026-11-13: the window this rule was picked from, so all of it is exploratory. Stocks on the liquid list under 20 evenings are left out everywhere. Paper-trading research only.

## The straight answer

**1. The approach.** Each evening, list the stocks that rose the most over the last three months (top 5% of liquid stocks) and have traded in size for at least a month. Next morning buy the two strongest you do not own, never more than eight at once, each sized so that being stopped out costs 1% of the account. The stop sits under the last three days' low; sell half when the gain is three times the risk, and let the rest run under a trailing stop.

**2. What it did.** Rs 1,50,000 started on each of ten dates between 2025-06-17 and 2025-12-31 and run to 2026-11-13 ended at Rs 2,00,790 at the median start (+33.9%) and Rs 1,85,850 at the worst (+23.9%). Buying every stock once on the same dates and holding ended at Rs 1,56,750 (median, +4.5%). The price of that: the account fell up to -31.4% from a peak along the way (worst of ten starts), and only 29.4% of trades made money (first start).

**3. What it survived.** All ten start dates made money and beat holding everything. All 15 one-at-a-time rule changes kept the median start above zero (14 of them even the worst start). Taking away any one quarter's signals kept the median start above zero (lowest +9.6%, without 2026Q2). At the median start it beat 100.0% of 500 accounts that picked random stocks by the same rules and 99.8% of 500 that picked strong-but-not-top stocks. Picking the strongest two rather than any two of the day's leaders also mattered: it beat 93.8% of 500 accounts taking the same leaders in random order (their median +2.6%).

**4. Why it is still not called proven.** (a) It is one fifteen-month stretch, the same stretch the rule was picked from. (b) Its gain over holding everything at the median start, +28.4%, has a 90% range of -15.3% to +90.9%: zero is inside, so registered condition C3 fails. Fifteen months of one account path is too little to separate the gap from chance; it does not show the gap is absent. (c) It leans on a few big winners: the best tenth of trades (22) made Rs 1,54,423, all 219 trades together Rs 48,934, so the other nine tenths lost Rs 1,05,489 together. Those winners came steadily, about 2.4 a quarter and 2.49 times as often as with random picks, but removing the best stock of each quarter drops the median start to +8.0% and the worst to -8.3%.

**5. The two changes that helped most (seen in the same window, so untested).** No new buys when the market is falling: median +34.5%, worst start +25.9%, worst drawdown -19.8%. A wider stop, two usual daily moves under the entry: median +38.0%, worst start +32.7%, worst drawdown -20.0%. Baseline: +33.9%, +23.9%, -31.4%.

**6. Your three habits.** *Small size*: at 0.5% risk the median start made +5.8%, against +33.9% at 1%: 11.6 points per 1% risked against 33.9, so it is worse than scaling down (the smaller size changes which trades fill the slots: 268 trades against 245 at the first start); at 2% risk +21.9% with drawdown -39.2%: with no borrowing the account runs short of cash, so most entries cannot be bought at full size and more risk mainly deepens the falls. *Late entries*: buying only the most stretched third (furthest above the 20-session average) made +7.1% against +21.8% for the least stretched; only names at their 20-session high -6.0%, names furthest below it +39.0%. *Over-trading*: 1, 2 and 3 new a day made +20.2%, +33.9% and +36.8%; within eight open, more entries a day did not hurt.

**7. What decides it.** Forward paper of the account rule itself, and the re-run on the store from 2010 on the local machine; a clear failure in either kills it. The unseen stretch after the study's last signal (2026-09-16 .. 2026-11-13) gave 35 trades (28 closed), +1.9% against -0.8% for holding everything: too short to judge.

## The candidate rule sheet (not proven; for paper trading)

The registered rule names this sheet only on a pass. It failed C3, so the builder withheld it; the main session decided you should have it. It is the baseline exactly as tested, to paper trade, not to trust.

| Part | Rule |
|---|---|
| Universe | Stocks with 20-session median turnover of Rs 5 crore or more and 63 sessions of prices, on that list 20+ evenings; funds and ETFs removed |
| Ranking | 63-session rise as a percentile among liquid stocks; candidates 95 or higher; strongest first (ties: higher turnover first) |
| When to buy | Next session's open; skip a stock you hold, one that does not trade or is locked (high = low) that morning, or whose stop is more than 2.5 usual daily moves away |
| How much | Risk 1% of the account (cash plus open positions at the last close); no position over 25% of the account; total open risk at most 12%; whole shares; no borrowing |
| Where the exit is | Lowest low of the last three sessions (signal day included); if closer than half a usual daily move, moved down to half a usual daily move |
| When to sell | Half at a gain of 3x the risk; once a close is 2x the risk up, the rest trails under the lowest low of the previous five sessions; anything left is sold at the 40th session's close |
| How many | At most 2 new a day; at most 8 open |
| When to stand aside | Never in the baseline: no market filter |
| Costs assumed | 0.20% of value on every buy and sale |

Usual daily move = average of (high - low) / close over the last 20 sessions. Untested variants, seen in the same window (each would need its own paper lane):

| Variant | change | median | worst start | worst drawdown |
|---|---|---|---|---|
| baseline | as above | +33.9% | +23.9% | -31.4% |
| market gate | no new buys on an evening when 40% or fewer liquid stocks are above their 50-session average | +34.5% | +25.9% | -19.8% |
| wider stop | stop 2 usual daily moves under the entry instead of the 3-day low | +38.0% | +32.7% | -20.0% |

## The registered support rule, condition by condition

| Condition | Needed | Result | Pass |
|---|---|---|---|
| C1 worst start | above zero and above holding every stock | +23.9% vs +4.7% (2025-11-18) | yes |
| C2 variants | 10 of 15 with median start above zero | 15 of 15 | yes |
| C3 excess over holding every stock | 90% range above zero | +28.4% (-15.3% to +90.9%) | NO |
| C4 random-pick controls | above the 95th percentile of both | all stocks 100.0; rank 50-95 99.8 | yes |
| C5 leave one quarter out | no removal turns the median start to zero or below | lowest +9.6% (without 2026Q2) | yes |
| C6 large-winner rate | ratio range above 1 vs both | all stocks 2.49 (1.52-3.43); rank 50-95 2.39 (1.46-3.3) | yes |

Verdict: **not supported by the registered rule (exploratory)**. C3 resamples 5-session blocks of the paired daily returns of the account and of holding every stock (2000 times) and compares the compounded totals.

## 1. Ten starts and one-at-a-time variants (Rs 1,50,000; seasoned)

| Start | 25-06-17 | 25-07-08 | 25-07-29 | 25-08-20 | 25-09-11 | 25-10-03 | 25-10-27 | 25-11-18 | 25-12-09 | 25-12-31 |
|---|---|---|---|---|---|---|---|---|---|---|
| return | +29.6% | +53.1% | +32.3% | +40.8% | +32.6% | +49.3% | +29.3% | +23.9% | +42.3% | +35.1% |
| drawdown | -27.2% | -31.4% | -30.8% | -30.2% | -28.1% | -28.7% | -26.8% | -27.3% | -26.1% | -25.5% |
| holding all | +6.9% | +4.1% | +3.8% | +4.8% | +4.2% | +4.3% | +3.5% | +4.7% | +9.9% | +7.9% |

With newly-liquid stocks left in: +20.0% / +41.7% / +70.0%. On the study's own loader the audited +70.0% and +29.6% reproduce exactly.

| Variant | worst | median | best | worst drawdown |
|---|---|---|---|---|
| baseline: rank 95+, 63 sessions, 8 open, 2 a day, 1% risk, LOW3 stop, HALF3_TRAIL | +23.9% | +33.9% | +53.1% | -31.4% |
| rank 90+ | +14.9% | +35.5% | +53.1% | -31.4% |
| rank 97+ | +18.0% | +35.8% | +62.1% | -33.2% |
| 126-session ranking | +8.2% | +21.6% | +27.4% | -29.6% |
| 12-1 style ranking (126 sessions, last 21 skipped) | -4.2% | +13.0% | +29.5% | -37.5% |
| max 5 open | +18.4% | +25.2% | +40.0% | -29.3% |
| max 12 open | +12.0% | +38.1% | +59.0% | -38.9% |
| 1 new a day | +10.9% | +20.2% | +31.1% | -32.4% |
| 3 new a day | +17.4% | +36.8% | +56.7% | -34.6% |
| 0.5% risk | +1.3% | +5.8% | +28.4% | -23.5% |
| 1.5% risk | +13.5% | +28.6% | +63.6% | -37.2% |
| 2% risk | +4.2% | +21.9% | +34.3% | -39.2% |
| stop 2 normal days under the entry | +32.7% | +38.0% | +62.1% | -20.0% |
| stop under the 10-session low | +0.4% | +25.3% | +49.2% | -29.8% |
| exit: close 3 normal days under the highest close | +13.7% | +43.6% | +67.1% | -38.8% |
| exit: close under the 20-session average | +49.2% | +93.4% | +152.0% | -40.9% |

Holding every stock: median of the ten starts +4.5%. The close-under-the-20-session-average exit had the best median but the deepest drawdown; it is one of 15 tries on a re-used window.

## 2. Time (first start)

| Quarter | account | holding every stock | trades entered | mean net R | without this quarter's signals: median / worst |
|---|---|---|---|---|---|
| 2025Q2 | -3.0% | +2.6% | 14 | -0.772 | +33.9% / +23.0% |
| 2025Q3 | -6.0% | -3.8% | 44 | 0.184 | +36.6% / +23.9% |
| 2025Q4 | +14.0% | -0.5% | 54 | -0.073 | +25.1% / +24.1% |
| 2026Q1 | -19.6% | -15.0% | 61 | -0.378 | +57.3% / +37.3% |
| 2026Q2 | +34.8% | +26.9% | 34 | 0.652 | +9.6% / -3.2% |
| 2026Q3 | +15.2% | +0.8% | 38 | 0.534 | +16.9% / +8.2% |
| 2026Q4 | +0.0% | -0.0% | 0 |  |  |

No position was open after 2026-09-29. By market state of the signal evening: rising 78 trades, mean -0.169R; choppy 92 trades, mean 0.188R; falling 75 trades, mean 0.115R.

## 3. Random-pick controls (500 runs a start)

| Control | beaten at the median start | lowest of ten starts | control 5th / 50th / 95th percentile, median start |
|---|---|---|---|
| RANDOM_ALL | 100.0% | 99.6% | -38.6% / -20.0% / +2.9% |
| RANDOM_50_95 | 99.8% | 99.8% | -31.0% / -14.5% / +10.2% |
| SHUFFLE_LEADERS | 93.8% | 89.8% | -22.2% / +2.6% / +34.5% |

## 4. Big winners (median start, 2025-09-11)

+5R trades per 100: leaders 5.48 (3.35-7.55), random all 2.2, random rank 50-95 2.29, same leaders in random order 2.96. By entry quarter (winners / trades): 2025Q3 1/13, 2025Q4 5/59, 2026Q1 2/69, 2026Q2 1/37, 2026Q3 3/41. By industry: Personal Products 3, Aerospace & Defense 2, Chemicals & Petrochemicals 1, Construction 1, Capital Markets 1.

Each of the ten best stocks removed alone keeps the median start above zero (lowest +19.2%, without CUPID; lowest worst start +1.0%). Best of each quarter removed together (STALLION, CUPID, STLTECH, HFCL, TBZ): +8.0% / -8.3%. Top three removed: +18.9% / -5.4%.

## 5. Market gate (state known on the signal evening)

| Gate | worst | median | best | worst drawdown |
|---|---|---|---|---|
| none (baseline) | +23.9% | +33.9% | +53.1% | -31.4% |
| no new position when the market is falling | +25.9% | +34.5% | +43.6% | -19.8% |
| new positions only when the market is rising | +21.6% | +32.3% | +33.6% | -14.4% |
| half risk (0.5%) when the market is falling | +2.2% | +19.7% | +31.8% | -30.7% |

## 6. Unseen data, forward paper, capacity

Unseen signals 2026-09-16 .. 2026-11-13, marked to 2026-11-16: 35 trades, 28 closed, +1.9% against -0.8%, drawdown -11.5%.

Forward paper LEADER_95 (`web/public/data/paper_ledger_asym.json`, read only, session 2026-11-16): 104 signals on 2026-11-13, 2026-11-16; 19 closed (mean net R -1.1326, stopped on the first session), 33 open. That lane takes every qualifying signal, not the account's picks: only 2 rows are the account-like picks, 1 closed. Read at 60 closed picked or 200 closed.

Capacity (first start): 245 entries, 0 above 1% of the stock's daily turnover; the 25% cap held back 70 (28.57%); mean holding 9.9 sessions; traded value 444.91% of equity a month; costs 10.51% of equity a year.

## Checks

- Engine identical (trades and curve) to `asym_portfolio.run_portfolio` on both loaders; reproduction exact.
- No look-ahead: on a store cut at 2026-06-01, 208292 stock-evenings match; mismatches 0 in ordinary stocks, 21 in fund-labelled symbols (whole-store fund label); 5 rank changes under 1 point from exact return ties.
- Limits: one 15-month window; daily bars (stop assumed hit before a target on the same bar); fills at the open, 0.20% a side, no other slippage; fund screen and industry map are today's labels.

