# Edge hunt F: a slow momentum portfolio, no stop-losses (18 Nov 2026)

Attribution-ID: attr-satmaps-cloud-edge-hunt-f-20261118-128

Rules committed before any run (`design/EDGE_HUNT_F_PREREG_2026-11-18.md`). One continuous run from 2011-02-01 to 2026-11-17, 190 monthly rebalances, Rs 1,50,000, 0.20% a side, whole shares. Liquid stocks: 214 at the start, 875 now. Generated from `design/data/edge_hunt_f.json`.

![Momentum portfolio](screens/edge_report/momentum_portfolio.png)

## Reading

1. **Top 15 by 12-month strength: HOLDS by all five pre-set conditions.** Rs 1,50,000 became Rs 8,304,501 (+28.9% a year over 15.8 years). Every liquid stock, equal weight: Rs 767,101 (+10.9% a year). 15 random stocks traded as often: +9.5% a year (the best of 200: +17.4%).
2. **The price of it: -54.1% at the worst** (2018-08-28 to 2020-03-24, back by 2020-09-14); worst calendar year -21.7%. Every liquid stock fell -54.2% at its worst. There is no stop-loss: it falls with the market.
3. **Beat every-liquid-stock in 10 of 15 full years.** About 92 trades a year, Rs 15,208 a year in costs; a holding is kept a median 52 sessions; 49.5 of 100 positions made money.
4. **Not one stock:** the five best (CUPID, BHAGYANGR, STLTECH, JAIBALAJI, GET&D) made 50.2% of the result; without them +23.2% a year. At 0.50% a side: +27.8% a year.

## Checks added after the first run (each stricter than the registered run, or a second route)

- **No trading on locked days** (a stock pinned at its daily limit cannot be bought, and cannot be sold when pinned down): Top 15 by 12-month strength +28.9% a year (Rs 8,215,702), worst fall -54.9%, 10 of 15 years ahead, above 100.0% of 100 random portfolios, +23.3% without its five best, +27.1% at 0.50% a side. **This is the figure to use.** The registered run had bought one stock on days it was locked at its upper limit.
- Every one-day rise beyond 20.5% removed from the data (to rule out bad bonus / split adjustments; 1,606 such days in 16 years across all stocks): +28.1% a year against +10.7%.
- A second, separate calculation (full monthly rebalance, month-end to month-end): +30.2% a year against +11.4%.

| With the lock rule | A year | Worst fall | Worst year | Years ahead | At 0.50% a side |
|---|---|---|---|---|---|
| Top 15 by 12-month strength | +28.9% | -54.9% | -21.5% | 10 of 15 | +27.1% |
| Top 15 by 6-month strength | +17.6% | -51.3% | -30.4% | 10 of 15 | +15.0% |
| Top 15 by 12-month strength, in cash when the market is weak | +16.4% | -62.1% | -32.3% | 7 of 15 | +15.3% |
| Top 8 by 12-month strength | +27.2% | -61.8% | -34.7% | 10 of 15 | +26.1% |

## All four portfolios (as registered)

| Portfolio | Rs 1,50,000 became | A year | Worst fall | Worst year | Years ahead of every liquid stock | Without its five best | At 0.50% a side | Trades a year | Holds |
|---|---|---|---|---|---|---|---|---|---|
| Top 15 by 12-month strength | Rs 8,304,501 | +28.9% | -54.1% | -21.7% | 10 of 15 | +23.2% | +27.8% | 92 | YES |
| Top 15 by 6-month strength | Rs 2,057,157 | +18.0% | -50.3% | -27.8% | 10 of 15 | +11.9% | +15.9% | 137 | YES |
| Top 15 by 12-month strength, in cash when the market is weak | Rs 1,924,766 | +17.5% | -61.2% | -32.3% | 7 of 15 | +13.8% | +16.3% | 82 | no |
| Top 8 by 12-month strength | Rs 6,995,447 | +27.5% | -60.5% | -34.3% | 11 of 15 | +16.3% | +24.9% | 55 | YES |
| Every liquid stock, equal weight | Rs 767,101 | +10.9% | -54.2% | -30.0% | | | +9.7% | | benchmark |
| 15 random liquid stocks (median of 200) | Rs 625,719 | +9.5% | | | | | | | benchmark |

## Year by year (with the lock rule)

| Year | Top 15 by 12-month strength | Top 15 by 6-month strength | Top 15 by 12-month strength, in cash when the market is weak | Top 8 by 12-month strength | Every liquid stock |
|---|---|---|---|---|---|
| 2011 | -13.0% | -14.4% | +0.0% | -11.5% | -30.0% |
| 2012 | +60.1% | +24.2% | +23.0% | +90.4% | +34.0% |
| 2013 | -21.5% | -17.0% | -15.8% | -34.5% | -10.7% |
| 2014 | +71.0% | +66.9% | +72.2% | +83.6% | +47.3% |
| 2015 | +15.0% | +9.7% | +12.4% | +22.1% | +4.0% |
| 2016 | -21.5% | -29.4% | -32.3% | -34.7% | +0.4% |
| 2017 | +150.4% | +95.3% | +139.2% | +125.1% | +49.3% |
| 2018 | -10.2% | -15.7% | -26.9% | +1.5% | -21.3% |
| 2019 | -9.8% | +1.8% | -9.7% | -5.2% | -5.8% |
| 2020 | +83.0% | +93.3% | +13.2% | +97.8% | +27.8% |
| 2021 | +135.3% | +141.4% | +135.9% | +184.6% | +49.5% |
| 2022 | -17.2% | -30.4% | -28.5% | -34.0% | +1.1% |
| 2023 | +58.7% | +60.6% | +60.5% | +45.8% | +46.8% |
| 2024 | +68.5% | +40.0% | +68.5% | +64.2% | +24.4% |
| 2025 | -9.8% | -16.1% | -25.4% | -32.1% | -4.7% |
| 2026 | +85.9% | +10.5% | +34.2% | +111.0% | +6.7% |

## What it holds, and what ranks top now

Holding today (lock rule): CUPID, STLTECH, MTARTECH, BLISSGVS, PRECWIRE, THANGAMAYL, KMEW, HFCL, RPTECH, INDSWFTLAB, SALSTEEL, TBZ, WELCORP, BODALCHEM, AEROFLEX.

Top 15 at the 2026-10-30 month-end (12-month strength): STLTECH +596%, CUPID +467%, BLISSGVS +372%, INDSWFTLAB +296%, TBZ +254%, WELCORP +231%, MTARTECH +230%, BODALCHEM +222%, AEROFLEX +219%, SAKAR +212%, SALSTEEL +200%, SANSERA +199%, SHREEJISPG +192%, HFCL +192%, AHCL +189%.

## Limits

- Daily prices; bonus and split ratios are estimated; a renamed stock is two symbols; a stock that stops trading is carried at its last price (delistings are not modelled as losses or gains).
- The liquidity line (Rs 5 crore a day) is not inflation-adjusted: the early years draw from far fewer stocks.
- Costs are 0.20% a side in every year; taxes are not included (short-term capital gains tax applies to holdings sold inside a year).
- One history. No independent auditor.
