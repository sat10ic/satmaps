# Edge hunt C: a high-win-rate rule, and the leader rule on smaller stocks (17 Nov 2026)

Attribution-ID: attr-satmaps-cloud-edge-hunt-c-20261117-117

**EXPLORATORY.** One stretch: signals 2025-06-17 .. 2026-09-15 (309 evenings), prices to 2026-11-13. Rules were written down before the run (`design/EDGE_HUNT_C_PREREG_2026-11-17.md`). The 2010 re-run and forward paper decide. Generated from `design/data/edge_hunt_c.json`.

## Reading

1. **A high win rate exists, in one place: strong stocks on a dip.** Buying a leader in an uptrend after a sharp dip and selling the first bounce won 64.9% of 1,677 trades (average win +3.9%, average loss -5.0%, net +0.78% a trade). The same dip in an ordinary stock lost money. All three dip signs passed all five conditions on leaders; none passed elsewhere.
2. **As an account it is steadier, and smaller, than riding leaders.** Ten starts: worst +16.1%, median +17.1%, worst drawdown -10.6%. The leader portfolio of edge hunt A: median +33.9%, worst drawdown -31.4%, win rate 29.4%.
3. **Not proven.** In the unseen weeks after the window it lost: 217 trades, 53.9% wins, -0.77% a trade; 2026-10 alone was -2.10% a trade, worse than any month in the window. Forward paper has to judge it.
4. **Both candidates live or die on cost.** At 0.50% a side instead of 0.20%: this rule's account median falls to +0.6%; the leader rule on liquid stocks falls from +33.9% to +3.6%.
5. **Smaller stocks did not help.** The leader rule on stocks trading Rs 0.5 to 5 crore a day lost in all ten starts (median -36.9%); random picks there lost about as much. Tight stops plus many trades plus wider costs is the wrong shape for thin stocks. Not shown here; a slower, wider rule there is untested.

## Part 1. Buy the dip, sell the bounce

Result: **3 of 18 rules pass all five conditions.**

Every trade: bought at the next open, stop 3 usual daily moves under, 0.40% round-trip cost taken off.

| Which stocks | Dip | Exit | Trades | Win rate | Avg win | Avg loss | Net per trade (90% range) | Edge over same-kind stocks (q) | Passes |
|---|---|---|---|---|---|---|---|---|---|
| leaders in an uptrend (rank 80+) | 2 usual moves off the 5-session high | sell the first bounce | 450 | 66.4% | +4.3% | -5.3% | +1.07% (+0.39 to +1.82) | +0.64 pts (q 0.0734) | YES |
| leaders in an uptrend (rank 80+) | 2-session RSI 10 or less | sell the first bounce | 1,677 | 64.9% | +3.9% | -5.0% | +0.78% (+0.29 to +1.30) | +0.39 pts (q 0.0026) | YES |
| leaders in an uptrend (rank 80+) | three down closes | sell the first bounce | 2,179 | 64.7% | +3.7% | -4.9% | +0.65% (+0.23 to +1.10) | +0.43 pts (q 0.0) | YES |
| above the 50-session average | 2-session RSI 10 or less | sell the first bounce | 5,353 | 61.0% | +3.2% | -4.3% | +0.27% (-0.12 to +0.65) | +0.26 pts (q 0.0) | no: H2 |
| above the 50-session average | three down closes | sell the first bounce | 6,879 | 59.5% | +3.1% | -4.3% | +0.10% (-0.28 to +0.46) | +0.22 pts (q 0.0) | no: H1; H2; H4 |
| above the 50-session average | 2 usual moves off the 5-session high | sell the first bounce | 1,408 | 59.0% | +3.5% | -4.3% | +0.27% (-0.13 to +0.70) | +0.22 pts (q 0.1314) | no: H1; H2; H3 |
| any seasoned stock | 2 usual moves off the 5-session high | sell the first bounce | 7,366 | 58.5% | +3.1% | -4.5% | -0.06% (-0.49 to +0.40) | +0.06 pts (q 0.2638) | no: H1; H2; H3; H4; H5 |
| any seasoned stock | three down closes | sell the first bounce | 17,615 | 58.1% | +2.9% | -4.4% | -0.17% (-0.53 to +0.23) | +0.13 pts (q 0.0) | no: H1; H2; H4 |
| any seasoned stock | 2-session RSI 10 or less | sell the first bounce | 16,526 | 58.1% | +3.0% | -4.4% | -0.11% (-0.48 to +0.30) | +0.10 pts (q 0.0115) | no: H1; H2; H4 |
| leaders in an uptrend (rank 80+) | 2 usual moves off the 5-session high | sell after 5 sessions | 438 | 51.8% | +5.3% | -4.4% | +0.63% (-0.10 to +1.46) | +0.49 pts (q 0.108) | no: H1; H2; H3 |
| leaders in an uptrend (rank 80+) | 2-session RSI 10 or less | sell after 5 sessions | 1,751 | 49.3% | +5.1% | -4.0% | +0.48% (-0.03 to +1.04) | +0.41 pts (q 0.007) | no: H1; H2 |
| leaders in an uptrend (rank 80+) | three down closes | sell after 5 sessions | 2,264 | 48.7% | +5.0% | -4.1% | +0.34% (-0.12 to +0.82) | +0.41 pts (q 0.0015) | no: H1; H2 |
| above the 50-session average | 2-session RSI 10 or less | sell after 5 sessions | 5,643 | 46.5% | +4.2% | -3.6% | +0.02% (-0.39 to +0.40) | +0.24 pts (q 0.0034) | no: H1; H2; H4 |
| above the 50-session average | 2 usual moves off the 5-session high | sell after 5 sessions | 1,393 | 45.4% | +4.2% | -3.8% | -0.16% (-0.59 to +0.32) | +0.06 pts (q 0.3665) | no: H1; H2; H3; H4 |
| any seasoned stock | 2 usual moves off the 5-session high | sell after 5 sessions | 7,413 | 44.7% | +4.0% | -3.8% | -0.27% (-0.79 to +0.31) | +0.03 pts (q 0.3621) | no: H1; H2; H3; H4; H5 |
| above the 50-session average | three down closes | sell after 5 sessions | 7,181 | 44.2% | +4.2% | -3.6% | -0.14% (-0.55 to +0.25) | +0.20 pts (q 0.0) | no: H1; H2; H4; H5 |
| any seasoned stock | 2-session RSI 10 or less | sell after 5 sessions | 18,749 | 43.9% | +4.0% | -3.6% | -0.30% (-0.73 to +0.18) | +0.12 pts (q 0.012) | no: H1; H2; H4; H5 |
| any seasoned stock | three down closes | sell after 5 sessions | 19,302 | 42.8% | +3.9% | -3.6% | -0.38% (-0.77 to +0.05) | +0.11 pts (q 0.0108) | no: H1; H2; H4; H5 |

For scale, buying any seasoned stock on any evening: sell the first bounce wins 56.9% of the time at -0.28% a trade; sell after 5 sessions wins 41.9% at -0.40%.

**Primary rule (named before the run): leaders in an uptrend (rank 80+), 2-session RSI 10 or less, sell the first bounce.** 1677 trades, win rate 64.9%, average win +3.9%, average loss -5.0%, net +0.78% a trade, 6.3% stopped, held a median 5 sessions, worst trade -24.1%. By market: rising +1.13% (603 trades, 64.8% wins), choppy +0.53% (601 trades, 64.6% wins), falling +0.67% (473 trades, 65.5% wins).

As a Rs 1,50,000 account (ten starts): worst +16.1%, median +17.1% (Rs 175,725), best +25.1%; worst drawdown -10.6%; beat holding every stock in 10 of 10 (holding every stock: median +4.5%). First start: 431 trades, win rate 68.0%, longest losing run 6.

Unseen stretch (2026-09-16 .. 2026-10-29): 217 trades, win rate 53.9%, net -0.77% a trade.

Added after the first run to explain it (not registered, descriptive):

- Month by month in the main window the primary rule lost in 5 of 16 months (2025-07, 2025-09, 2025-11, 2026-01, 2026-03). Unseen months: 2026-09 +1.38% a trade (83 trades, 63.9% wins), 2026-10 -2.10% a trade (134 trades, 47.8% wins).
- Cost matters: at 0.50% a side instead of 0.20% the net per trade is +0.18% and the account's ten starts are worst -0.9%, median +0.6%, best +4.6%.

| Month | Trades | Win rate | Net per trade |
|---|---|---|---|
| 2025-06 | 88 | 77.3% | +2.88% |
| 2025-07 | 175 | 50.9% | -0.81% |
| 2025-08 | 102 | 71.6% | +1.14% |
| 2025-09 | 117 | 57.3% | -0.07% |
| 2025-10 | 71 | 62.0% | +0.26% |
| 2025-11 | 98 | 64.3% | -0.20% |
| 2025-12 | 104 | 75.0% | +0.96% |
| 2026-01 | 94 | 53.2% | -0.94% |
| 2026-02 | 63 | 65.1% | +0.00% |
| 2026-03 | 117 | 53.8% | -0.51% |
| 2026-04 | 35 | 74.3% | +1.84% |
| 2026-05 | 125 | 64.0% | +2.04% |
| 2026-06 | 129 | 76.0% | +2.34% |
| 2026-07 | 165 | 70.9% | +1.43% |
| 2026-08 | 97 | 72.2% | +1.58% |
| 2026-09 | 97 | 63.9% | +1.38% |
| 2026-09 (unseen) | 83 | 63.9% | +1.38% |
| 2026-10 (unseen) | 134 | 47.8% | -2.10% |

## Part 2. The leader rule on smaller stocks (Rs 0.5 to 5 crore traded a day)

Result: **fails B1 worst start above zero and above holding every smaller stock; B2 median start above 95% of random accounts; B3 median of ten above zero without the top stock.**

Same frozen leader rule as edge hunt A. Harder conditions: 0.50% cost a side, and no selling on a day the stock is locked down.

| Account (ten starts, Rs 1,50,000) | Worst | Median | Best | Worst drawdown | Beat holding every stock | Holding every stock (median) |
|---|---|---|---|---|---|---|
| **Smaller stocks, 0.50% cost, lock rule (main)** | -47.4% | -36.9% (Rs 94,635) | -21.8% | -49.1% | 0 of 10 | +2.1% |
| Smaller stocks, 0.20% cost | -38.5% | -21.7% (Rs 117,450) | -12.2% | -45.6% | 0 of 10 | +2.1% |
| Smaller stocks, 0.50% cost, selling allowed on locked days | -43.3% | -32.0% (Rs 101,940) | -13.5% | -47.6% | 0 of 10 | +2.1% |
| Liquid stocks (Rs 5 crore+), 0.50% cost, lock rule | -10.7% | +3.6% (Rs 155,430) | +32.3% | -39.8% | 5 of 10 | +4.5% |
| Liquid stocks, 0.20% cost, lock rule (added after the first run) | +7.0% | +33.9% (Rs 200,790) | +59.6% | -36.1% | 10 of 10 | +4.5% |
| Smaller stocks incl. names new to the list | -41.1% | -28.3% (Rs 107,535) | -18.7% | -43.9% | 0 of 10 | +2.1% |

Main run, first start: 259 trades, win rate 28.6%, average win +11.8%, average loss -6.8%, longest losing run 16, 4 trades made 5x their risk or more (1 made 10x). Top stocks: MODISONLTD Rs 4,899, TAKE Rs 4,703, BLUSPRING Rs 4,128, VENUSREM Rs 3,932, SPORTKING Rs 3,319.

Against luck (start 2025-08-20): the account made -39.3%; 200 random-pick accounts from the same stocks made a median -42.4%, the 95th best -22.6%, the best -6.0%. The real account ended above 62.5% of them.

Without the single most profitable stock (MODISONLTD, Rs 4,899): worst -48.8%, median -38.8%, best -20.9%.

Can Rs 1.5 lakh trade them: median position Rs 16,808 in a stock trading a median Rs 1.91 crore a day; 0.0% of entries were over 1% of a day's trading, 0.0% over 5%. 33 entries skipped because the stock was locked; 30 exits delayed by a lock. About 17 leaders a day out of 532 smaller stocks.

## What this does not show

- One 15-month stretch. Nothing here is proven; the long history and forward paper decide.
- Daily prices only: real fills in thin stocks can be worse than 0.50% a side, and a stock locked down for days can cost more than the stop.
- A rule that fails here is not shown here; it is not rejected.
