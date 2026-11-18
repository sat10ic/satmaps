# Edge hunt F: a slow momentum portfolio, no stop-losses (pre-registration, 18 Nov 2026)

Attribution-ID: attr-satmaps-cloud-edge-hunt-f-20261118-128

Owner, 17 Nov 2026: "If nothing works for a small account figure out what would, for me? Other markets, other ways of trading like systematic or quant". The long-history test (`design/EDGE_HUNT_LONG_2026-11-18.md`) found that every swing rule tested loses to holding every liquid stock; random picks traded with close exit prices lost in 8 of 11 windows. This tests the opposite shape: few trades, no exit price, hold the strongest stocks and replace them on a calendar. **Written before this portfolio has been run on any data here.** What I already know from the same history, stated so it is not hidden: holding every liquid stock made a median +8.3% per 15-month window, and stocks ranked 95+ on 63-session strength, bought with tight exits, did not beat it. Code `tools/research/edge_hunt_f.py` (md5 guard), output `design/data/edge_hunt_f.json`, report `design/EDGE_HUNT_F_2026-11-18.md`.

## Data

The joined store 2010-01-04 to 2026-11-17, loader `panel_ca` (estimated bonus / split ratios), loaded in overlapping blocks and joined as daily returns. Liquid on a rebalance day: 20-session median turnover Rs 5 crore or more, raw close Rs 20 or more, at least 250 sessions of prices, not a fund (`asym_core` screens). The Rs 5 crore line is not inflation-adjusted (few stocks in the early years: stated, not changed).

## The portfolios (all fixed now)

Rebalance after the close of the last session of each month; trades at the next session's open; cost 0.20% of traded value a side (0.50% a side also reported); Rs 1,50,000; whole shares; cash earns nothing.

- **MOM12_1 (primary):** rank liquid stocks by the return from 252 sessions ago to 21 sessions ago; hold the top 15, equal weight. A holding is sold at a rebalance only if it has fallen out of the top 30 (a buffer, to cut turnover); freed slots are filled from the top of the list. No stop-loss.
- **MOM6_1:** the same with the return from 126 sessions ago to 21 sessions ago.
- **MOM12_1_TREND:** MOM12_1, but new buys only while more than 50 of 100 liquid stocks are above their 200-session average; when 40 or fewer are, everything is sold and it stays in cash until the share is above 50 again (measured at the rebalance only).
- **MOM12_1_TOP8:** MOM12_1 with 8 holdings (sold outside the top 16): what a small account might actually hold.
- **Benchmark A:** every liquid stock, equal weight, rebalanced monthly, same cost. **Benchmark B:** 15 random liquid stocks with the same buffer rule (200 seeds).

First rebalance: the first month-end with 252 sessions of history (early 2011). One continuous run to 17 Nov 2026, and the same run by calendar year.

## Reported

Growth of Rs 1,50,000, yearly return, by calendar year against both benchmarks, worst drawdown and its length, worst calendar year, trades and cost per year, average holding period, the share of the result from the five best stocks, the result without them, and the result at 0.50% a side.

## Reading rule (pre-set)

MOM12_1 **"holds"** only if ALL: (1) its yearly return is above benchmark A's by 5 points or more over the full run; (2) it beats benchmark A in at least 10 of the 15 full calendar years 2011-2025... if fewer than 15 full years are available, in two thirds of them; (3) its full-run result is above 95% of the 200 random portfolios; (4) it stays above benchmark A at 0.50% a side; (5) its yearly return without its five best stocks is still above benchmark A's. The other three are reported beside it and read by the same five conditions; none of them can rescue the primary.

Whatever the result, the drawdown is reported as prominently as the return: a portfolio with no stop-loss falls with the market.
