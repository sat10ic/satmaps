# The long-history test: every candidate on 2010 to 2024 (18 Nov 2026)

Attribution-ID: attr-satmaps-cloud-edge-hunt-long-20261118-126

Rules and reading rules were written and committed before any of these prices were loaded (`design/EDGE_HUNT_LONG_PREREG_2026-11-18.md`). **11 unseen windows**, each 476 sessions shaped like the one every study so far used, from 2011-09-07 to 2025-06-16. Rs 1,50,000, ten start dates a window, 0.20% a side. "Median" below is the median of the ten starts. Generated from `design/data/edge_hunt_long.json`.

## Reading

1. **The leader rule (baseline):** median across the 11 windows +2.9%, worst window -38.4%, best +81.3%; beat holding every stock in 4 of 11. In the window we had studied it showed +34.8%. Verdict by the pre-set rule: **does not hold: beats holding every stock in 3 of 4 windows; worst window above -20%**.
2. **Against random picks:** the leader account ended above 95% of random-pick accounts in 2 of 11 windows (needed 9).
3. **Accounts that hold over the long history: 0 of 30.**
4. **Best account by median across windows:** Leaders on a dip, structure stop, floor 1.0 move or 3.5%, core to the 20-session average: +10.2% (worst window -19.2%, beat holding in 5 of 11).
5. **The high-win-rate dip rule:** win rate 60%+ in 8 of 11 windows; account median across windows +6.5%, worst window -9.4%, beat holding in 5 of 11. **Does not hold.** It made money in 9 of 11 windows, but less than holding every stock in most.
6. **Why the tight version loses:** random picks traded with the same rules lost money in 8 of 11 windows. The trade shape (close exit price, many trades, costs) is a headwind before any picking. The leader picks beat the random median in 8 of 11 windows: the picking helps, not enough.
7. **A far exit price is the one steady improvement.** Leaders with the exit price 2.5 usual moves away: positive in 8 of 11 windows, worst -7.6%, median +6.0%, typical drawdown -20.9% (tight version: 6 of 11, worst -38.4%, drawdown -35.0%). Still below holding every stock in 5 of 11.
8. **Design choices that held across the history** (won in at least three windows of every four): a wider exit price beat the close one in 6 of 18 comparisons; holding a core beat the swing exit in 6 of 12; a different entry (dip or gap) beat plain leaders in 0 of 8. The gains are a few points a window: real, small.
9. **The window we had been studying was a flattering one.** Almost every account's figure there is far above its median elsewhere (leader rule +34.8% against +2.9%).

![Window by window](screens/edge_report/long_history.png)

## The windows

| Signals | Evenings | Seasoned stocks | Rising / choppy / falling evenings | Holding every stock | Leader rule (median, worst, drawdown) | Above % of random picks | Its biggest trades |
|---|---|---|---|---|---|---|---|
| 2025-06-17 to 2026-09-15 (seen) | 309 | 857 | 112 / 123 / 74 | +4.7% | +34.8%, +7.1%, -30.3% | 100.0 | STALLION 15.6x, TBZ 6.5x, SIGMAADV 7.9x |
| 2024-03-14 to 2025-06-16 | 309 | 866 | 140 / 78 / 91 | -4.0% | -38.4%, -41.1%, -48.6% | 0.0 | SHAKTIPUMP 13.6x, 63MOONS 8.2x, COCHINSHIP 6.1x |
| 2022-12-14 to 2024-03-13 | 309 | 699 | 204 / 56 / 49 | +65.0% | +12.5%, -4.3%, -25.7% | 17.0 | CUPID 19.4x, JAIBALAJI 10.4x, JAIBALAJI 7.4x |
| 2021-09-15 to 2022-12-13 | 309 | 568 | 129 / 90 / 90 | +0.6% | -13.1%, -30.2%, -36.5% | 62.0 | ADANIPOWER 7.5x, NDTV 6.7x, JBMA 4.6x |
| 2020-06-22 to 2021-09-14 | 309 | 462 | 236 / 69 / 4 | +81.2% | +59.4%, +3.3%, -18.6% | 81.0 | TANLA 37.3x, GLOBUSSPR 13.9x, CGPOWER 10.4x |
| 2019-03-14 to 2020-06-19 | 298 | 283 | 128 / 80 / 90 | -3.3% | +6.3%, -13.7%, -37.2% | 95.0 | ADANIGREEN 20.7x, IOLCP 9.9x, IDEA 6.2x |
| 2017-12-13 to 2019-03-13 | 308 | 349 | 99 / 69 / 140 | -21.7% | -31.2%, -50.5%, -53.1% | 58.0 | HEG 7.2x, SORILINFRA 5.2x, IBVENTURES 5.3x |
| 2016-09-15 to 2017-12-12 | 309 | 317 | 202 / 67 / 40 | +23.0% | +81.3%, +61.2%, -35.0% | 100.0 | IBVENTURES 26.6x, GOACARBON 11.6x, HEG 4.5x |
| 2015-06-16 to 2016-09-14 | 306 | 248 | 177 / 61 / 68 | +1.3% | +2.9%, -4.5%, -30.6% | 83.0 | KIRIINDUS 6.3x, SUDARSCHEM 4.7x, SUDARSCHEM 6.8x |
| 2014-03-06 to 2015-06-15 | 306 | 262 | 187 / 88 / 31 | +19.5% | -3.5%, -13.7%, -34.2% | 64.0 | CHENNPETRO 7.9x, AMTEKINDIA 6.8x, BEML 6.9x |
| 2012-12-07 to 2014-03-05 | 308 | 170 | 127 / 55 / 126 | +10.4% | +23.8%, -9.8%, -42.0% | 100.0 | TATASTEEL 9.4x, TATAELXSI 4.7x, AUROPHARMA 7.7x |
| 2011-09-07 to 2012-12-06 | 306 | 186 | 122 / 76 / 108 | +8.3% | -8.2%, -19.4%, -34.9% | 41.0 | WOCKPHARMA 8.3x, KWALITY 4.1x, GRAVITA 5.6x |

## Every account

| Entry | Exit price | Exit | Median across windows | Worst window | Best window | Beat holding | Median at 0.25% a side | Typical / worst drawdown | Seen window | Holds |
|---|---|---|---|---|---|---|---|---|---|---|
| Leaders on a dip | structure stop, floor 1.0 move or 3.5% | core to the 20-session average | **+10.2%** | -19.2% | +80.8% | 5 of 11 | +8.3% | -32.4% / -49.8% | +70.9% | no |
| Leaders on a dip | exit price 2.5 moves under | core to the 20-session average | **+9.8%** | -8.0% | +47.5% | 4 of 11 | +9.1% | -20.5% / -29.3% | +29.1% | no |
| Leaders | structure stop, floor 1.0 move or 3.5% | core to the 10-week average | **+9.7%** | -22.4% | +93.6% | 6 of 11 | +8.5% | -29.6% / -44.2% | +33.2% | no |
| Leaders on a dip | structure stop, 0.5-move floor | core to the 20-session average | **+9.3%** | -36.9% | +143.2% | 4 of 11 | +7.8% | -32.4% / -55.0% | +68.9% | no |
| Leaders | exit price 2.5 moves under | core to the 20-session average | **+7.7%** | -8.8% | +46.5% | 7 of 11 | +7.2% | -20.9% / -31.7% | +31.8% | no |
| Leaders | exit price 2.0 moves under | swing exit | **+7.1%** | -23.6% | +61.3% | 5 of 11 | +6.0% | -25.3% / -41.6% | +44.6% | no |
| Leaders on a dip | structure stop, 0.5-move floor | core to the 10-week average | **+6.7%** | -40.8% | +177.2% | 4 of 11 | +5.5% | -31.4% / -53.3% | +16.6% | no |
| Leaders | structure stop, floor 1.0 move or 3.5% | core to the 20-session average | **+6.5%** | -27.1% | +111.0% | 5 of 11 | +8.8% | -31.9% / -44.3% | +35.9% | no |
| Leaders on a dip | exit price 2.5 moves under | swing exit | **+6.1%** | -12.7% | +50.5% | 4 of 11 | +5.1% | -21.9% / -29.7% | +26.0% | no |
| Leaders | exit price 2.5 moves under | swing exit | **+6.0%** | -7.6% | +46.1% | 6 of 11 | +5.5% | -20.9% / -31.8% | +34.6% | no |
| Leaders on a dip | exit price 2.0 moves under | swing exit | **+5.7%** | -12.3% | +70.4% | 5 of 11 | +4.6% | -22.9% / -36.9% | +45.9% | no |
| Leaders on a dip | structure stop, floor 1.0 move or 3.5% | core to the 10-week average | **+5.2%** | -25.3% | +112.7% | 7 of 11 | +3.3% | -33.1% / -50.0% | +20.1% | no |
| Leaders | structure stop, floor 1.0 move or 3.5% | swing exit | **+4.9%** | -32.0% | +78.1% | 4 of 11 | +2.8% | -34.1% / -48.1% | +52.8% | no |
| Leaders | exit price 2.0 moves under | core to the 20-session average | **+3.8%** | -21.7% | +67.6% | 4 of 11 | +3.3% | -25.9% / -39.1% | +38.2% | no |
| Leaders | structure stop, 0.5-move floor | core to the 10-week average | **+3.4%** | -32.8% | +115.1% | 4 of 11 | +6.2% | -34.4% / -47.1% | +30.2% | no |
| Leaders | structure stop, 0.5-move floor | core to the 20-session average | **+3.3%** | -31.2% | +83.5% | 4 of 11 | +1.8% | -33.8% / -50.1% | +43.8% | no |
| Leaders | structure stop, 0.5-move floor | swing exit | **+2.9%** | -38.4% | +81.3% | 4 of 11 | -4.3% | -35.0% / -53.1% | +34.8% | no |
| Gap up 5%+ that held | exit price 2.0 moves under | core to the 20-session average | **+2.8%** | -12.4% | +50.0% | 5 of 11 | +2.4% | -12.5% / -30.6% | +9.2% | no |
| Leaders on a dip | exit price 2.0 moves under | core to the 20-session average | **+1.8%** | -9.3% | +71.8% | 5 of 11 | +1.3% | -23.1% / -37.5% | +45.6% | no |
| Gap up 5%+ that held | exit price 2.5 moves under | swing exit | **+1.7%** | -11.2% | +41.7% | 4 of 11 | +1.5% | -11.9% / -23.2% | +3.1% | no |
| Gap up 5%+ that held | exit price 2.5 moves under | core to the 20-session average | **+1.6%** | -11.5% | +49.1% | 4 of 11 | +1.5% | -10.6% / -24.1% | +2.9% | no |
| Leaders on a dip | structure stop, floor 1.0 move or 3.5% | swing exit | **+0.3%** | -27.7% | +67.8% | 3 of 11 | -1.8% | -31.1% / -45.2% | +53.6% | no |
| Gap up 5%+ that held | exit price 2.0 moves under | swing exit | **-0.1%** | -11.6% | +22.3% | 4 of 11 | -0.7% | -13.4% / -24.4% | +8.6% | no |
| Gap up 5%+ that held | structure stop, 0.5-move floor | core to the 20-session average | **-1.9%** | -26.3% | +31.6% | 3 of 11 | -2.2% | -14.7% / -32.1% | +38.6% | no |
| Gap up 5%+ that held | structure stop, 0.5-move floor | core to the 10-week average | **-3.1%** | -25.4% | +93.2% | 3 of 11 | -3.7% | -15.8% / -33.0% | +38.0% | no |
| Gap up 5%+ that held | structure stop, floor 1.0 move or 3.5% | core to the 10-week average | **-3.8%** | -26.2% | +90.5% | 3 of 11 | -4.3% | -14.2% / -34.0% | +30.3% | no |
| Gap up 5%+ that held | structure stop, floor 1.0 move or 3.5% | core to the 20-session average | **-3.9%** | -26.6% | +24.9% | 2 of 11 | -4.3% | -15.0% / -32.7% | +41.6% | no |
| Gap up 5%+ that held | structure stop, 0.5-move floor | swing exit | **-4.4%** | -25.7% | +43.1% | 1 of 11 | -5.0% | -13.0% / -36.6% | +30.0% | no |
| Gap up 5%+ that held | structure stop, floor 1.0 move or 3.5% | swing exit | **-5.8%** | -26.5% | +43.8% | 2 of 11 | -6.6% | -16.2% / -34.6% | +31.8% | no |
| Leaders on a dip | structure stop, 0.5-move floor | swing exit | **-7.5%** | -42.9% | +62.0% | 2 of 11 | -8.3% | -37.6% / -51.6% | +39.4% | no |

## Design choices (A against B, window by window)

| Choice | A wins | Median difference | Sign-test p | Typical drawdown A / B | A is better |
|---|---|---|---|---|---|
| LEADER SWING: wide against std | 5 of 11 | -0.9 pts | 1.0 | -34.1% / -35.0% | no |
| LEADER SWING: atr2 against std | 7 of 11 | +1.9 pts | 0.5488 | -25.3% / -35.0% | no |
| LEADER SWING: atr25 against std | 6 of 11 | +8.8 pts | 1.0 | -20.9% / -35.0% | no |
| LEADER CORE_E20: wide against std | 9 of 11 | +4.1 pts | 0.0654 | -31.9% / -33.8% | YES |
| LEADER CORE_E20: atr2 against std | 5 of 11 | -0.0 pts | 1.0 | -25.9% / -33.8% | no |
| LEADER CORE_E20: atr25 against std | 6 of 11 | +1.0 pts | 1.0 | -20.9% / -33.8% | no |
| LEADER std: CORE_E20 against SWING | 9 of 11 | +3.4 pts | 0.0654 | -33.8% / -35.0% | YES |
| LEADER std: CORE10W against SWING | 8 of 11 | +6.7 pts | 0.2266 | -34.4% / -35.0% | no |
| LEADER wide: CORE_E20 against SWING | 8 of 11 | +7.2 pts | 0.2266 | -31.9% / -34.1% | no |
| LEADER wide: CORE10W against SWING | 8 of 11 | +9.7 pts | 0.2266 | -29.6% / -34.1% | no |
| DIP SWING: wide against std | 10 of 11 | +7.8 pts | 0.0117 | -31.1% / -37.6% | YES |
| DIP SWING: atr2 against std | 9 of 11 | +12.5 pts | 0.0654 | -22.9% / -37.6% | YES |
| DIP SWING: atr25 against std | 9 of 11 | +10.7 pts | 0.0654 | -21.9% / -37.6% | YES |
| DIP CORE_E20: wide against std | 9 of 11 | +7.3 pts | 0.0654 | -32.4% / -32.4% | YES |
| DIP CORE_E20: atr2 against std | 6 of 11 | +10.7 pts | 1.0 | -23.1% / -32.4% | no |
| DIP CORE_E20: atr25 against std | 6 of 11 | +13.3 pts | 1.0 | -20.5% / -32.4% | no |
| DIP std: CORE_E20 against SWING | 9 of 11 | +12.9 pts | 0.0654 | -32.4% / -37.6% | YES |
| DIP std: CORE10W against SWING | 10 of 11 | +9.8 pts | 0.0117 | -31.4% / -37.6% | YES |
| DIP wide: CORE_E20 against SWING | 9 of 11 | +6.8 pts | 0.0654 | -32.4% / -31.1% | YES |
| DIP wide: CORE10W against SWING | 10 of 11 | +8.9 pts | 0.0117 | -33.1% / -31.1% | YES |
| GAP SWING: wide against std | 6 of 11 | +0.7 pts | 1.0 | -16.2% / -13.0% | no |
| GAP SWING: atr2 against std | 8 of 11 | +4.5 pts | 0.2266 | -13.4% / -13.0% | no |
| GAP SWING: atr25 against std | 9 of 11 | +5.9 pts | 0.0654 | -11.9% / -13.0% | YES |
| GAP CORE_E20: wide against std | 4 of 11 | -1.0 pts | 0.5488 | -15.0% / -14.7% | no |
| GAP CORE_E20: atr2 against std | 8 of 11 | +5.5 pts | 0.2266 | -12.5% / -14.7% | no |
| GAP CORE_E20: atr25 against std | 7 of 11 | +4.6 pts | 0.5488 | -10.6% / -14.7% | no |
| GAP std: CORE_E20 against SWING | 6 of 11 | +1.6 pts | 1.0 | -14.7% / -13.0% | no |
| GAP std: CORE10W against SWING | 9 of 11 | +1.3 pts | 0.0654 | -15.8% / -13.0% | YES |
| GAP wide: CORE_E20 against SWING | 7 of 11 | +0.8 pts | 0.5488 | -15.0% / -16.2% | no |
| GAP wide: CORE10W against SWING | 8 of 11 | +1.0 pts | 0.2266 | -14.2% / -16.2% | no |
| std SWING: DIP against LEADER | 2 of 11 | -2.0 pts | 0.0654 | -37.6% / -35.0% | no |
| std SWING: GAP against LEADER | 4 of 11 | -7.3 pts | 0.5488 | -13.0% / -35.0% | no |
| wide SWING: DIP against LEADER | 6 of 11 | +7.6 pts | 1.0 | -31.1% / -34.1% | no |
| wide SWING: GAP against LEADER | 3 of 11 | -9.4 pts | 0.2266 | -16.2% / -34.1% | no |
| std CORE_E20: DIP against LEADER | 4 of 11 | -6.5 pts | 0.5488 | -32.4% / -33.8% | no |
| std CORE_E20: GAP against LEADER | 4 of 11 | -6.1 pts | 0.5488 | -14.7% / -33.8% | no |
| wide CORE_E20: DIP against LEADER | 5 of 11 | -4.2 pts | 1.0 | -32.4% / -31.9% | no |
| wide CORE_E20: GAP against LEADER | 3 of 11 | -10.4 pts | 0.2266 | -15.0% / -31.9% | no |

## The dip-and-bounce rule, window by window

| Signals | Win rate | Net per trade | Account median |
|---|---|---|---|
| 2024-03-14 to 2025-06-16 | 65.9% | +0.95% | +5.2% |
| 2022-12-14 to 2024-03-13 | 68.8% | +1.23% | +38.2% |
| 2021-09-15 to 2022-12-13 | 58.5% | -0.26% | +5.3% |
| 2020-06-22 to 2021-09-14 | 71.8% | +2.10% | +24.8% |
| 2019-03-14 to 2020-06-19 | 62.5% | -0.53% | +6.5% |
| 2017-12-13 to 2019-03-13 | 56.2% | -0.96% | -9.4% |
| 2016-09-15 to 2017-12-12 | 66.4% | +1.11% | +18.9% |
| 2015-06-16 to 2016-09-14 | 69.1% | +0.71% | +10.2% |
| 2014-03-06 to 2015-06-15 | 64.5% | +0.68% | -2.3% |
| 2012-12-07 to 2014-03-05 | 59.8% | +0.22% | +9.1% |
| 2011-09-07 to 2012-12-06 | 64.2% | +0.22% | +6.4% |

## Limits

- Share ratios on bonus and split days are estimated from prices; the futures-and-options list is today's; a renamed stock is two symbols; weekend sessions are missing.
- The Rs 5 crore liquidity line is not adjusted for inflation: early windows have fewer stocks.
- Daily prices: entries at the open, no intraday path. Costs 0.20% a side in every year (older years had higher charges).
- No independent auditor. The engine is the one tested against the audited account in `test_edge_hunt_d.py`.
