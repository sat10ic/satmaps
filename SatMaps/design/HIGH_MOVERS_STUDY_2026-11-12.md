# High-movers study: who makes the big moves, and can the tool see them coming (12 Nov 2026)

Attribution-ID: attr-satmaps-cloud-highmovers-report-20261112-023

Written by the cloud session on the owner's request ("1% over 10 sessions is hardly any edge... stocks doing 10-15%+ in a few days and 30-40% in 10-14 days, even in choppy markets... study why those are doing so well, and if we can spot the moves before they happen"; then "adopt a polymorphic nature"; then "run the day-one study"). Every number below is read from three result files (section 14). Ranges in brackets are 90% ranges from a 10-session block bootstrap over days. All results are before costs.

## 1. Verdict

1. **The moves are real and common.** Among liquid NSE stocks, about 20 a day go on to close 15% or more higher within 5 sessions, and about 8 a day close 30% or more higher within 10. That holds in rising, choppy and falling markets.
2. **My stalk list was built to miss them.** Only 28.2% of those winners passed its gates and 2.0% were on the daily top 12. The winners are mostly high-range stocks already moving, crashed stocks bouncing, or quiet stocks with nothing visible the evening before; not tight bases near highs.
3. **They can be found about four times better than chance from price, volume and delivery alone, but that is not the same as an edge.** The traits that find +15% movers find -10% crashes just as well. A pooled ranking's picks held a +15% mover 8.7% of the time (chance 2.3%) and a -10% crash 13.7% of the time (chance 3.4%).
4. **Splitting by stock type and market state is what turns it into something usable.** On sessions the rankings had never seen, strong stocks just under their high in a choppy market gained +3.5% (+1.6 to +6.8) more than the median stock over 10 sessions with a crash rate of 3.8%. Every type that could be ranked had a negative result in falling markets.
5. **Reacting on day one does not work as a general rule.** Buying the morning after a 5%+ high-volume day gave +0.21% (-0.21 to +0.71) over the median stock: nothing. It paid only for quiet or already-moving stocks in rising markets.
6. **About a third of the winners come from quiet stocks that show nothing in this data the evening before.** Finding those needs a catalyst feed (results, order wins, filings), which exists only on the local machine.

## 2. What was measured

- Data: NSE's public daily file for every session, 2025-06-17 to 2026-10-29 for the winner studies (339 sessions, 332,589 liquid stock-days). Liquid = Rs 5 Cr a day median turnover.
- **FAST** = highest close in the next 5 sessions at least 15% above the close. **BIG** = highest close in the next 10 sessions at least 30% above the close.
- **Crash** = a close 10% or more below within 5 sessions.
- "Normal day" = the stock's average daily range over 20 sessions. Market state = share of liquid stocks above their 50-day average: 60+ rising, 40- falling, else choppy.
- Out-of-sample tests: traits are binned and weighted on the first 60% of sessions and scored on the last 40% (2026-04-15 to 2026-10-29, 136 sessions), which the weights never saw.

## 3. How common the big moves are

| Market state | Sessions | FAST, % of stock-days | BIG, % of stock-days | FAST winners a day |
|---|---|---|---|---|
| rising | 109 | 2.03% | 0.78% | 20.7 |
| choppy | 131 | 1.66% | 0.55% | 16.1 |
| falling | 99 | 2.62% | 1.06% | 25.1 |
| all | 339 | 2.06% | 0.77% | 20.2 |

## 4. Why the winners were not on the stalk list

Of 6,843 FAST winners (stock-days):

| Question | Answer |
|---|---|
| Passed every stalk gate | 28.2% (all stock-days: 20.1%) |
| On the daily top 12 | 2.0% |
| Median rank of a winner that did pass | 83 of about 202 candidates |
| FAST rate inside the gates / outside / on the top 12 | 2.89% / 1.85% / 3.32% |

Which gate shut the winners out (a winner can fail more than one):

| Gate | Share of winners it excluded |
|---|---|
| strength under 70 | 57.3% |
| normal day outside 2-9% | 1.4% |
| already above its 20-session high | 8.2% |
| more than 3 normal days under it | 33.7% |
| stretched above the 10-day average | 8.8% |

The stalk list still does what it was replayed for (its names close strong above their trigger more often than other candidates), but it looks in a zone that holds a minority of the big movers.

## 5. What the winners looked like the evening before

FAST rate in each range of a trait, and its multiple of the 2.06% base rate. "Share of winners" = how many of all FAST winners sat in that range.


**normal daily range, %**

| Range | FAST rate | Multiple | BIG multiple | Share of winners |
|---|---|---|---|---|
| 0 to 2 | 0.1% | 0.1x | 0.0x | 1% |
| 2 to 3 | 0.6% | 0.3x | 0.1x | 8% |
| 3 to 4 | 1.6% | 0.8x | 0.6x | 23% |
| 4 to 5 | 3.5% | 1.7x | 1.7x | 30% |
| 5 to 6.5 | 5.3% | 2.6x | 3.3x | 27% |
| 6.5 to 9 | 7.5% | 3.6x | 4.3x | 10% |
| 9 to 99 | 8.7% | 4.2x | 5.3x | 1% |

**move over the last 5 sessions, %**

| Range | FAST rate | Multiple | BIG multiple | Share of winners |
|---|---|---|---|---|
| -99 to -5 | 2.9% | 1.4x | 1.6x | 19% |
| -5 to 0 | 1.4% | 0.7x | 0.7x | 26% |
| 0 to 5 | 1.7% | 0.8x | 0.8x | 27% |
| 5 to 10 | 3.1% | 1.5x | 1.5x | 14% |
| 10 to 20 | 4.9% | 2.4x | 2.2x | 9% |
| 20 to 999 | 9.8% | 4.8x | 7.1x | 3% |

**move over the last 20 sessions, %**

| Range | FAST rate | Multiple | BIG multiple | Share of winners |
|---|---|---|---|---|
| -99 to -10 | 3.3% | 1.6x | 1.7x | 21% |
| -10 to 0 | 1.3% | 0.7x | 0.6x | 24% |
| 0 to 10 | 1.5% | 0.7x | 0.7x | 23% |
| 10 to 20 | 2.7% | 1.3x | 1.1x | 15% |
| 20 to 40 | 4.5% | 2.2x | 2.5x | 12% |
| 40 to 999 | 9.3% | 4.5x | 6.3x | 5% |

**3-month strength rank (0-100)**

| Range | FAST rate | Multiple | BIG multiple | Share of winners |
|---|---|---|---|---|
| 0 to 30 | 2.1% | 1.0x | 1.0x | 30% |
| 30 to 50 | 1.4% | 0.7x | 0.5x | 14% |
| 50 to 70 | 1.4% | 0.7x | 0.6x | 13% |
| 70 to 80 | 1.8% | 0.9x | 0.9x | 9% |
| 80 to 90 | 2.4% | 1.2x | 1.1x | 12% |
| 90 to 95 | 3.1% | 1.5x | 1.6x | 8% |
| 95 to 101 | 5.9% | 2.9x | 3.8x | 14% |

**% from the 120-session high**

| Range | FAST rate | Multiple | BIG multiple | Share of winners |
|---|---|---|---|---|
| -99 to -40 | 5.5% | 2.7x | 2.9x | 15% |
| -40 to -25 | 2.7% | 1.3x | 1.2x | 20% |
| -25 to -15 | 1.5% | 0.7x | 0.7x | 19% |
| -15 to -8 | 1.6% | 0.8x | 0.8x | 20% |
| -8 to -3 | 1.9% | 0.9x | 0.9x | 16% |
| -3 to 0.01 | 2.1% | 1.0x | 1.1x | 10% |

**normal days under the 20-session high (negative = above it)**

| Range | FAST rate | Multiple | BIG multiple | Share of winners |
|---|---|---|---|---|
| -99 to -2 | 4.0% | 1.9x | 2.0x | 0% |
| -2 to -0.5 | 4.2% | 2.1x | 2.4x | 4% |
| -0.5 to 0 | 2.9% | 1.4x | 1.7x | 4% |
| 0 to 0.5 | 2.6% | 1.3x | 1.1x | 8% |
| 0.5 to 1 | 2.3% | 1.1x | 1.0x | 11% |
| 1 to 2 | 2.0% | 1.0x | 1.0x | 21% |
| 2 to 3 | 1.8% | 0.9x | 0.9x | 17% |
| 3 to 99 | 1.9% | 0.9x | 0.9x | 34% |

**normal days above the 10-day average**

| Range | FAST rate | Multiple | BIG multiple | Share of winners |
|---|---|---|---|---|
| -99 to -1 | 2.3% | 1.1x | 1.1x | 15% |
| -1 to 0 | 1.6% | 0.8x | 0.8x | 30% |
| 0 to 0.75 | 2.1% | 1.0x | 1.0x | 30% |
| 0.75 to 1.5 | 2.6% | 1.3x | 1.2x | 16% |
| 1.5 to 3 | 3.9% | 1.9x | 2.2x | 8% |
| 3 to 99 | 3.1% | 1.5x | 1.5x | 1% |

**last 3 days' span, in normal days (small = tight)**

| Range | FAST rate | Multiple | BIG multiple | Share of winners |
|---|---|---|---|---|
| 0 to 0.6 | 0.6% | 0.3x | 0.3x | 0% |
| 0.6 to 0.8 | 1.7% | 0.8x | 0.9x | 2% |
| 0.8 to 1 | 1.6% | 0.8x | 0.8x | 5% |
| 1 to 1.3 | 1.6% | 0.8x | 0.7x | 14% |
| 1.3 to 1.8 | 1.9% | 0.9x | 0.9x | 28% |
| 1.8 to 99 | 2.5% | 1.2x | 1.2x | 52% |

**today's move, in normal days**

| Range | FAST rate | Multiple | BIG multiple | Share of winners |
|---|---|---|---|---|
| -99 to -1 | 2.6% | 1.3x | 1.3x | 6% |
| -1 to -0.3 | 1.8% | 0.9x | 1.0x | 23% |
| -0.3 to 0.3 | 1.8% | 0.9x | 0.8x | 37% |
| 0.3 to 1 | 2.3% | 1.1x | 1.1x | 23% |
| 1 to 2 | 3.3% | 1.6x | 1.7x | 9% |
| 2 to 99 | 4.1% | 2.0x | 1.8x | 2% |

**today's volume vs its 50-session median**

| Range | FAST rate | Multiple | BIG multiple | Share of winners |
|---|---|---|---|---|
| 0 to 0.5 | 1.5% | 0.8x | 0.8x | 8% |
| 0.5 to 0.8 | 1.4% | 0.7x | 0.7x | 17% |
| 0.8 to 1.2 | 1.7% | 0.8x | 0.8x | 22% |
| 1.2 to 2 | 2.3% | 1.1x | 1.1x | 23% |
| 2 to 4 | 3.1% | 1.5x | 1.6x | 17% |
| 4 to 999 | 4.2% | 2.0x | 2.1x | 13% |

**close position in the day's range (1 = high)**

| Range | FAST rate | Multiple | BIG multiple | Share of winners |
|---|---|---|---|---|
| 0 to 0.3 | 1.9% | 0.9x | 1.0x | 36% |
| 0.3 to 0.5 | 1.9% | 0.9x | 0.8x | 19% |
| 0.5 to 0.7 | 2.0% | 1.0x | 0.9x | 18% |
| 0.7 to 0.9 | 2.1% | 1.0x | 1.0x | 21% |
| 0.9 to 1.01 | 3.1% | 1.5x | 1.6x | 6% |

**straightness rank (0-100)**

| Range | FAST rate | Multiple | BIG multiple | Share of winners |
|---|---|---|---|---|
| 0 to 20 | 1.9% | 0.9x | 0.9x | 2% |
| 20 to 40 | 1.9% | 0.9x | 0.8x | 23% |
| 40 to 60 | 1.9% | 0.9x | 0.9x | 41% |
| 60 to 80 | 2.3% | 1.1x | 1.2x | 27% |
| 80 to 101 | 4.0% | 1.9x | 2.1x | 7% |

**quiet-buying signs (0-5)**

| Range | FAST rate | Multiple | BIG multiple | Share of winners |
|---|---|---|---|---|
| 0 to 1 | 2.0% | 1.0x | 0.9x | 14% |
| 1 to 2 | 1.8% | 0.9x | 0.9x | 26% |
| 2 to 3 | 1.9% | 0.9x | 0.9x | 28% |
| 3 to 4 | 2.4% | 1.2x | 1.1x | 22% |
| 4 to 6 | 2.7% | 1.3x | 1.7x | 11% |

**theme points in the stalk score**

| Range | FAST rate | Multiple | BIG multiple | Share of winners |
|---|---|---|---|---|
| 0 to 3 | 2.0% | 1.0x | 0.9x | 81% |
| 3 to 6 | 2.0% | 1.0x | 1.0x | 6% |
| 6 to 9 | 2.7% | 1.3x | 1.6x | 6% |
| 9 to 12 | 1.9% | 0.9x | 0.9x | 3% |
| 12 to 16 | 2.4% | 1.1x | 1.5x | 5% |

**daily turnover, Rs Cr**

| Range | FAST rate | Multiple | BIG multiple | Share of winners |
|---|---|---|---|---|
| 5 to 10 | 2.5% | 1.2x | 1.4x | 29% |
| 10 to 25 | 2.4% | 1.2x | 1.2x | 33% |
| 25 to 50 | 2.1% | 1.0x | 0.9x | 17% |
| 50 to 100 | 1.6% | 0.8x | 0.7x | 9% |
| 100 to 300 | 1.3% | 0.6x | 0.6x | 9% |
| 300 to 1e+09 | 1.1% | 0.5x | 0.4x | 3% |

**price, Rs**

| Range | FAST rate | Multiple | BIG multiple | Share of winners |
|---|---|---|---|---|
| 0 to 50 | 3.0% | 1.5x | 2.0x | 8% |
| 50 to 100 | 2.5% | 1.2x | 1.2x | 6% |
| 100 to 250 | 2.7% | 1.3x | 1.3x | 23% |
| 250 to 500 | 2.4% | 1.2x | 1.2x | 23% |
| 500 to 1000 | 1.9% | 0.9x | 1.0x | 18% |
| 1000 to 1e+09 | 1.4% | 0.7x | 0.5x | 22% |

Reading: the strongest signs are a large normal daily range, a stock already up sharply over 5 and 20 sessions, top-5% strength, or the opposite extreme (40%+ under its high). **Tightness points the wrong way for this kind of move**: the tightest stocks have the lowest FAST rate. Quiet-buying signs and theme points barely matter pooled.

How the move starts (FAST winners): 33.1% rise 5%+ on the first day; 12.0% rise 10%+; 13.1% open 3%+ higher; the median first day is +3.07%; the best single day makes up 51.3% of the 5-session move at the median; 82.8% still have 10%+ to go after the first day.

## 6. One pooled ranking: finds them, and finds the crashes too

Top 12 a day on the unseen sessions:

| | Pooled ranking | Stalk list | Chance |
|---|---|---|---|
| Holds a FAST mover | 8.7% (6.7 to 10.4) | 4.8% (3.5 to 5.9) | 2.3% (2.0 to 2.6) |
| Holds a BIG mover | 3.1% (2.2 to 4.1) | 1.3% (0.6 to 1.8) | 0.8% (0.7 to 1.0) |
| Crashes | 13.7% (11.1 to 17.5) | 8.3% (5.0 to 11.8) | 3.4% (2.4 to 4.8) |
| 10-session move over the median stock, from the close | +1.6% (+0.3 to +2.8) | +1.3% (+0.2 to +2.2) | 0 |

Pooled ranking bought at the next open, 10-session move over the median stock: all +1.1% (-0.1 to +2.4); rising +1.9% (+0.4 to +2.7); choppy +2.5% (+1.7 to +3.8); falling -3.0% (-6.1 to -2.5). The median pick did -0.2% (-1.5 to +1.0) and 48% of picks beat the median stock: the gain comes from a few large winners.

Trade simulation (buy the next open, stop 1 or 1.5 normal days under the entry (filled at the stop, or at the open when it opens below), out at the close of session 10; no costs; 'up' = rising or choppy market):

| Picks | Market | Exit | Average a trade | Winners | Avg win | Avg loss | Top tenth of trades = share of gains |
|---|---|---|---|---|---|---|---|
| Pooled ranking | rising or choppy | no stop | +1.67% (+0.83 to +2.36) | 51.3% | +10.46% | -7.58% | 45.0% |
| Pooled ranking | rising or choppy | stop 1.5 normal days | +0.36% (-0.41 to +0.99) | 43.4% | +10.88% | -7.71% | 49.8% |
| Pooled ranking | rising or choppy | stop 1 normal day | -0.02% (-0.58 to +0.47) | 33.6% | +11.6% | -5.89% | 58.2% |
| Pooled ranking | falling | no stop | -4.33% (-10.86 to -3.98) | 33.7% | +10.49% | -11.85% | 63.8% |
| Stalk list | rising or choppy | no stop | +1.18% (-0.03 to +2.26) | 50.4% | +8.44% | -6.2% | 49.4% |
| Stalk list | falling | no stop | -2.29% (-7.33 to -2.15) | 41.0% | +7.96% | -9.41% | 49.8% |

Reading: a tight stop removes the gain, because these stocks swing more than one normal day before they run. Falling markets lose with or without a stop.

## 7. Polymorphic view: six stock types, three market states

Type = where the stock stood the evening before. YOUNG listed within 120 sessions; BOUNCE 30%+ under the 120-session high and strength under 50; IN_MOTION up 20%+ in 20 sessions or strength 90+ above its 20-session high; NEAR_HIGH strength 70+ within 3 normal days under that high; PULLBACK strength 70+ further under; QUIET the rest.

| Type | Share of stock-days | FAST rate | BIG rate | Crash rate | Share of all FAST winners | Share of all BIG winners |
|---|---|---|---|---|---|---|
| Young listing | 2.4% | 3.88% | 1.67% | 5.48% | 4.6% | 5.3% |
| Bounce | 11.3% | 4.22% | 1.64% | 5.12% | 23.1% | 23.9% |
| In motion | 6.5% | 4.95% | 2.19% | 8.93% | 15.7% | 18.6% |
| Near high | 17.4% | 2.27% | 0.86% | 3.78% | 19.2% | 19.3% |
| Pullback | 5.1% | 2.21% | 0.97% | 4.43% | 5.5% | 6.4% |
| Quiet | 57.3% | 1.15% | 0.36% | 1.83% | 31.9% | 26.5% |

The same types inside each market state:

| Type | Market | Names a day | FAST rate | BIG rate | Crash rate | FAST winners a day | Buy every name: 10-session move over the median stock |
|---|---|---|---|---|---|---|---|
| Young listing | rising | 24 | 4.70% | 2.01% | 5.32% | 1.1 | +1.26% |
| Young listing | choppy | 23 | 2.89% | 1.16% | 5.38% | 0.7 | +0.21% |
| Young listing | falling | 25 | 4.21% | 1.92% | 5.77% | 1.1 | +0.69% |
| Bounce | rising | 82 | 3.21% | 1.00% | 3.64% | 2.6 | +0.76% |
| Bounce | choppy | 92 | 3.24% | 0.83% | 5.25% | 3.0 | -0.34% |
| Bounce | falling | 167 | 5.47% | 2.57% | 5.82% | 9.1 | +1.39% |
| In motion | rising | 104 | 4.46% | 1.81% | 7.29% | 4.6 | +0.98% |
| In motion | choppy | 58 | 4.36% | 2.11% | 8.42% | 2.5 | +1.09% |
| In motion | falling | 29 | 8.41% | 3.88% | 16.72% | 2.5 | -0.05% |
| Near high | rising | 172 | 2.71% | 1.11% | 3.70% | 4.7 | +1.13% |
| Near high | choppy | 176 | 1.95% | 0.63% | 2.91% | 3.4 | +1.37% |
| Near high | falling | 162 | 2.22% | 0.89% | 5.12% | 3.6 | +0.34% |
| Pullback | rising | 30 | 2.36% | 1.12% | 3.45% | 0.7 | +1.10% |
| Pullback | choppy | 41 | 1.53% | 0.78% | 3.48% | 0.6 | +1.14% |
| Pullback | falling | 84 | 2.59% | 1.03% | 5.45% | 2.2 | +0.32% |
| Quiet | rising | 607 | 1.14% | 0.42% | 1.52% | 6.9 | +0.64% |
| Quiet | choppy | 577 | 1.01% | 0.28% | 1.54% | 5.8 | +0.46% |
| Quiet | falling | 492 | 1.37% | 0.40% | 2.72% | 6.7 | +0.37% |

Reading: bounces in falling markets are the single largest source of winners; stocks already in motion fly most often but crash most often, worst in falling markets; strong stocks near their high are the calmest type.

## 8. New traits from the daily file: delivery, ticket size, group ignition

FAST multiple and crash multiple for each range (pooled over all types). A useful trait raises the first without raising the second.

**other members of the theme up 5%+ today**

| Range | Share of stock-days | FAST rate | FAST multiple | Crash multiple |
|---|---|---|---|---|
| 0 to 1 | 91.4% | 2.0% | 1.0x | 1.0x |
| 1 to 2 | 5.6% | 2.5% | 1.2x | 1.1x |
| 2 to 3 | 1.7% | 3.1% | 1.5x | 1.2x |
| 3 to 5 | 0.9% | 2.8% | 1.4x | 1.1x |
| 5 to 99 | 0.3% | 4.7% | 2.3x | 1.1x |

**up-closes on heavy delivery in the last 10 sessions**

| Range | Share of stock-days | FAST rate | FAST multiple | Crash multiple |
|---|---|---|---|---|
| 0 to 1 | 43.3% | 1.7% | 0.8x | 0.9x |
| 1 to 2 | 29.3% | 2.0% | 0.9x | 0.9x |
| 2 to 3 | 15.7% | 2.3% | 1.1x | 1.1x |
| 3 to 4 | 7.3% | 3.0% | 1.4x | 1.2x |
| 4 to 11 | 4.5% | 3.9% | 1.9x | 1.9x |

**rupees per trade, last 5 sessions vs prior 55**

| Range | Share of stock-days | FAST rate | FAST multiple | Crash multiple |
|---|---|---|---|---|
| 0 to 0.8 | 19.0% | 1.7% | 0.8x | 1.0x |
| 0.8 to 1 | 32.0% | 1.8% | 0.9x | 0.9x |
| 1 to 1.25 | 28.7% | 2.1% | 1.0x | 0.9x |
| 1.25 to 1.6 | 14.1% | 2.6% | 1.2x | 1.1x |
| 1.6 to 99 | 6.2% | 3.2% | 1.5x | 1.8x |

**today's delivered quantity vs its own 20 sessions (z-score)**

| Range | Share of stock-days | FAST rate | FAST multiple | Crash multiple |
|---|---|---|---|---|
| -99 to -1 | 19.8% | 1.6% | 0.8x | 0.8x |
| -1 to 0 | 35.2% | 1.8% | 0.9x | 0.8x |
| 0 to 1 | 27.2% | 2.1% | 1.0x | 1.0x |
| 1 to 2 | 11.3% | 2.9% | 1.4x | 1.3x |
| 2 to 99 | 5.5% | 2.9% | 1.4x | 1.6x |

**delivery share, last 5 sessions minus prior 55 (points)**

| Range | Share of stock-days | FAST rate | FAST multiple | Crash multiple |
|---|---|---|---|---|
| -99 to -8 | 12.5% | 3.0% | 1.5x | 1.7x |
| -8 to -3 | 18.9% | 2.1% | 1.0x | 1.0x |
| -3 to 3 | 36.1% | 1.8% | 0.9x | 0.8x |
| 3 to 8 | 21.6% | 1.6% | 0.8x | 0.8x |
| 8 to 99 | 10.1% | 2.1% | 1.0x | 0.9x |

**close vs the day's average price, last 5 sessions (normal days)**

| Range | Share of stock-days | FAST rate | FAST multiple | Crash multiple |
|---|---|---|---|---|
| -9 to -0.1 | 24.2% | 2.4% | 1.2x | 1.1x |
| -0.1 to -0.03 | 26.6% | 2.0% | 1.0x | 1.0x |
| -0.03 to 0.03 | 23.2% | 1.7% | 0.8x | 1.0x |
| 0.03 to 0.1 | 16.3% | 1.9% | 0.9x | 1.0x |
| 0.1 to 9 | 9.7% | 2.4% | 1.2x | 1.1x |

**theme's 5-session move over the market's, %**

| Range | Share of stock-days | FAST rate | FAST multiple | Crash multiple |
|---|---|---|---|---|
| -99 to -3 | 2.0% | 2.3% | 1.1x | 1.2x |
| -3 to -1 | 7.6% | 1.9% | 0.9x | 1.0x |
| -1 to 1 | 14.3% | 1.9% | 0.9x | 0.8x |
| 1 to 3 | 7.2% | 2.1% | 1.0x | 1.0x |
| 3 to 99 | 3.1% | 2.7% | 1.3x | 1.2x |

Reading: **group ignition** (several members of one theme up 5%+ on the same day) is the only trait here that raises the hit rate much more than the crash rate. Heavy-delivery up-closes and bigger tickets raise both about equally when pooled, but they appear among the top traits inside two of the cells below.

## 9. A separate ranking for each type and market, on unseen sessions

Fitted inside each cell on the first 203 sessions (score = hit rate minus half the crash rate), top 4 a day on 2026-04-15 to 2026-10-29. "Extra move" = 10-session move over the median stock, bought at the next open.

| Type | Market | Test sessions | FAST in picks (cell base) | BIG in picks | Crash | Extra move | What mattered most in this cell |
|---|---|---|---|---|---|---|---|
| Bounce | choppy | 40 | 4.4% (3.7%) | 2.5% | 3.8% | +1.0% (+0.1 to +1.9) | normal days above the 10-day average 1.5 to 99; close vs the day's average price 0.1 to 9; move over the last 5 sessions 10 to 20 |
| Bounce | falling | 25 | 2.0% (2.6%) | 0.0% | 17.0% | -2.5% (-4.6 to -2.1) | normal daily range 6.5 to 99; normal days under the 20-session high 1 to 2; move over the last 5 sessions 5 to 10 |
| In motion | choppy | 40 | 10.6% (5.2%) | 3.8% | 8.8% | +2.5% (+0.9 to +6.4) | last 3 days' span 1.8 to 99; move over the last 5 sessions 20 to 999; theme's 5-session move over the market's -3 to -1 |
| Near high | rising | 71 | 4.6% (3.6%) | 2.5% | 4.9% | +2.1% (+0.8 to +3.2) | normal daily range 5 to 6.5; move over the last 5 sessions 10 to 20; daily turnover 5 to 10 |
| Near high | choppy | 40 | 3.8% (3.3%) | 4.4% | 3.8% | +3.5% (+1.6 to +6.8) | normal daily range 5 to 6.5; % from the 120-session high -40 to -25; normal days above the 10-day average 1.5 to 99 |
| Near high | falling | 25 | 5.0% (2.5%) | 4.0% | 21.0% | -3.0% (-6.4 to +0.6) | normal daily range 5 to 6.5; move over the last 5 sessions 10 to 20; normal days above the 10-day average 0.75 to 1.5 |
| Pullback | falling | 25 | 2.0% (1.9%) | 0.0% | 18.0% | -1.2% (-2.8 to -0.9) | % from the 120-session high -40 to -25; normal daily range 6.5 to 99; today's volume vs its 50-session median 4 to 999 |
| Quiet | rising | 71 | 3.9% (1.3%) | 2.1% | 2.8% | +1.7% (+0.6 to +2.5) | theme's 5-session move over the market's -1 to 1; % from the 120-session high -99 to -40; normal days under the 20-session high -0.5 to 0 |
| Quiet | choppy | 40 | 6.2% (1.3%) | 1.9% | 4.4% | +0.7% (-0.2 to +1.8) | normal daily range 5 to 6.5; % from the 120-session high -99 to -40; move over the last 5 sessions 10 to 20 |
| Quiet | falling | 25 | 3.0% (1.2%) | 0.0% | 7.0% | -1.0% (-2.2 to -0.1) | last 3 days' span 0.8 to 1; normal daily range 5 to 6.5; move over the last 5 sessions 10 to 20 |

Not ranked (too few early winners, or too few test sessions): Young listing in rising, Young listing in choppy, Young listing in falling, Bounce in rising, In motion in rising, In motion in falling, Pullback in rising, Pullback in choppy.

Routed list (only cells that had paid 1%+ on the early sessions: Bounce in falling, Near high in choppy, Near high in falling, Near high in rising, Pullback in falling, Quiet in rising; 7.6 picks a day): extra move +1.6% (+0.5 to +3.1); rising +1.9% (+1.0 to +2.5), choppy +3.5% (+1.6 to +6.8), falling -2.2% (-4.0 to -1.2). Three falling-market cells had paid early and lost on the unseen sessions, which is why "stand aside in falling markets" should be a rule and not a fitted result.

## 10. Day-one study: act the evening a stock ignites

Ignition = up 5%+ on at least twice its 50-session median volume, close in the top 30% of the day's range, liquid. Entry = next session's open. 2025-06-20 to 2026-10-28: 6,111 ignitions, 18.1 a day.

- Of 6,800 FAST winners, 21.6% began with an ignition day by this definition. Most big moves do not start with one.
- From the next open, best close within 5 sessions 10%+ higher: 11.93% (any liquid stock: 5.21%); 15%+: 4.84% (1.77%). Crash: 8.49% (3.26%).
- 10-session move over the median stock: +0.21% (-0.21 to +0.71); median ignition -0.55%; 47.3% beat the median stock.
- The next open is 0.35% above the ignition close on average; 0.05% could not be bought (locked at one price).
- Raw 10-session result a trade: no stop -0.44% (-1.44 to +0.49); stop at the ignition day's low -0.50% (-1.32 to +0.21); stop at its midpoint -0.52% (-0.95 to -0.12). 46.2% winners, average win +8.75%, average loss -6.94%.

| Market | Ignitions (a day) | 10%+ | 15%+ | Crash | Extra move |
|---|---|---|---|---|---|
| rising | 2,360 (22.3) | 10.51% | 4.41% | 7.5% | +0.98% (+0.35 to +1.43) |
| choppy | 2,275 (17.5) | 12.04% | 4.97% | 8.4% | -0.01% (-0.98 to +0.74) |
| falling | 1,476 (15.4) | 14.02% | 5.35% | 10.23% | -0.33% (-0.87 to +0.68) |

By the type the stock had the evening before, and market state:

| Type | Market | Ignitions | 10%+ | 15%+ | Crash | Extra move |
|---|---|---|---|---|---|---|
| Bounce | rising | 272 | 8.1% | 2.6% | 11.4% | -0.82% (-2.39 to +0.27) |
| Bounce | choppy | 315 | 17.8% | 6.3% | 9.2% | -0.36% (-2.65 to +1.28) |
| Bounce | falling | 372 | 18.0% | 5.9% | 9.7% | -1.50% (-3.77 to +1.08) |
| In motion | rising | 492 | 13.6% | 5.3% | 11.8% | +2.18% (+0.43 to +3.59) |
| In motion | choppy | 349 | 14.0% | 6.9% | 17.2% | +0.27% (-1.92 to +2.15) |
| In motion | falling | 164 | 28.0% | 17.1% | 22.0% | -0.94% (-3.07 to +3.62) |
| Near high | rising | 511 | 10.4% | 4.5% | 6.5% | +0.59% (-0.09 to +1.44) |
| Near high | choppy | 480 | 11.7% | 5.8% | 7.5% | +0.58% (-0.37 to +1.66) |
| Near high | falling | 278 | 10.8% | 4.0% | 9.7% | +0.42% (-1.21 to +2.94) |
| Quiet | rising | 941 | 9.2% | 3.9% | 3.8% | +1.84% (+1.07 to +2.65) |
| Quiet | choppy | 964 | 9.1% | 3.3% | 4.9% | +0.11% (-0.61 to +0.75) |
| Quiet | falling | 512 | 9.0% | 2.3% | 7.4% | -0.53% (-0.87 to +0.04) |

Ignition traits (15%+ rate, crash rate, stock-weighted mean extra move):

**ignition day's move, %**

| Range | Ignitions | 15%+ | Crash | Mean extra move |
|---|---|---|---|---|
| 5 to 7 | 3024 | 4.2% | 5.7% | +0.8% |
| 7 to 10 | 1949 | 5.3% | 9.5% | +0.8% |
| 10 to 15 | 760 | 4.9% | 12.6% | +0.5% |
| 15 to 26 | 378 | 7.4% | 16.9% | -0.3% |

**share of the day's move made at the open**

| Range | Ignitions | 15%+ | Crash | Mean extra move |
|---|---|---|---|---|
| -9 to 0.1 | 3527 | 4.1% | 8.7% | +0.5% |
| 0.1 to 0.4 | 2062 | 5.4% | 8.2% | +0.7% |
| 0.4 to 0.7 | 419 | 6.9% | 7.9% | +1.4% |

**today's volume vs its 50-session median**

| Range | Ignitions | 15%+ | Crash | Mean extra move |
|---|---|---|---|---|
| 2 to 3 | 1263 | 5.5% | 7.0% | +1.3% |
| 3 to 5 | 1549 | 4.3% | 6.0% | +1.0% |
| 5 to 10 | 1537 | 4.3% | 9.3% | +0.6% |
| 10 to 9999 | 1762 | 5.3% | 11.0% | +0.0% |

**close position in the day's range (1 = high)**

| Range | Ignitions | 15%+ | Crash | Mean extra move |
|---|---|---|---|---|
| 0.7 to 0.85 | 2950 | 4.4% | 8.5% | +0.4% |
| 0.85 to 0.95 | 2721 | 4.7% | 7.6% | +1.0% |
| 0.95 to 1.01 | 440 | 9.1% | 14.1% | +0.8% |

**other 5%+ days in the prior 10 sessions**

| Range | Ignitions | 15%+ | Crash | Mean extra move |
|---|---|---|---|---|
| 0 to 1 | 3246 | 3.4% | 5.9% | +0.7% |
| 1 to 2 | 1750 | 5.5% | 9.9% | +0.8% |
| 2 to 11 | 1115 | 8.1% | 13.9% | +0.4% |

**closed above the 20-session high (1 = yes)**

| Range | Ignitions | 15%+ | Crash | Mean extra move |
|---|---|---|---|---|
| 0 to 1 | 2889 | 4.3% | 7.8% | +0.3% |
| 1 to 2 | 3222 | 5.4% | 9.1% | +1.0% |

**today's delivered quantity vs its own 20 sessions (z-score)**

| Range | Ignitions | 15%+ | Crash | Mean extra move |
|---|---|---|---|---|
| 0 to 1 | 1033 | 5.5% | 7.9% | +0.2% |
| 1 to 2 | 2107 | 5.7% | 8.4% | +1.1% |
| 2 to 3 | 1627 | 3.7% | 7.8% | +1.0% |
| 3 to 99 | 1248 | 4.3% | 9.4% | +0.1% |

**other members of the theme up 5%+ today**

| Range | Ignitions | 15%+ | Crash | Mean extra move |
|---|---|---|---|---|
| 0 to 1 | 5078 | 4.9% | 8.8% | +0.6% |
| 1 to 2 | 563 | 4.4% | 7.8% | +1.1% |
| 2 to 4 | 343 | 4.1% | 6.1% | +1.3% |

**normal daily range, %**

| Range | Ignitions | 15%+ | Crash | Mean extra move |
|---|---|---|---|---|
| 0 to 3 | 565 | 1.2% | 3.2% | +0.4% |
| 3 to 4 | 1500 | 2.9% | 4.5% | +0.7% |
| 4 to 5 | 1746 | 4.6% | 7.6% | +0.8% |
| 5 to 6.5 | 1581 | 6.3% | 10.8% | +1.1% |
| 6.5 to 99 | 719 | 9.2% | 18.4% | -0.2% |

**3-month strength rank the evening before**

| Range | Ignitions | 15%+ | Crash | Mean extra move |
|---|---|---|---|---|
| 0 to 30 | 1586 | 4.0% | 8.1% | +0.1% |
| 30 to 50 | 847 | 3.9% | 5.3% | +1.0% |
| 50 to 70 | 979 | 3.2% | 4.6% | +1.3% |
| 70 to 90 | 1397 | 4.5% | 7.6% | +0.8% |
| 90 to 101 | 1181 | 8.0% | 15.2% | +0.6% |

**20-session move the evening before, %**

| Range | Ignitions | 15%+ | Crash | Mean extra move |
|---|---|---|---|---|
| -99 to -10 | 892 | 4.6% | 7.3% | +0.6% |
| -10 to 0 | 1498 | 2.9% | 6.0% | +0.4% |
| 0 to 10 | 1657 | 4.4% | 6.2% | +1.1% |
| 10 to 20 | 1029 | 5.1% | 8.7% | +0.6% |
| 20 to 999 | 1035 | 8.3% | 16.6% | +0.5% |

Ranking the day's ignitions, out of sample (top 4 a day, 2026-04-16 to 2026-10-28, 130 sessions): extra move -0.28% (-1.00 to +0.95) against +0.89% (+0.44 to +1.54) for buying every ignition; crash 13.3% (10.6 to 16.9) against 9.2% (7.2 to 11.6). The ranking made things worse: it chased the largest-range, most extended ignitions, which crash most.

Reading: an ignition day roughly doubles the chance of a further 10-15%, and roughly doubles the chance of a 10% fall. On average nothing is left over. Two cells are clear of zero: ignitions from **quiet** stocks in rising markets (+1.84% (+1.07 to +2.65)) and from stocks **already in motion** in rising markets (+2.18% (+0.43 to +3.59)). Bigger is not better: the largest ignition days and the heaviest volume multiples have the highest crash rates. A first ignition (no other 5%+ day in the prior 10 sessions) crashes least.

## 11. What the engine already has for each type, and what is missing

| Winner type | Engine piece that already targets it | State today | What this study says |
|---|---|---|---|
| Near high | Stalk list; base-on-base and flat-base plans; edge book | live | Supported in rising and choppy markets on unseen sessions; add daily range 5-6.5% and heavy-delivery up-closes as inputs; drop tightness |
| In motion | Continuation rules (Umang recursion, Manas D2 continuation, results-day hold) | rules fire nightly, untested | Supported in choppy markets with a ranking; high crash rate, so smaller size, no tight stop |
| Bounce | Undercut, shakeout and oversold rules | switched off by the state gate when large caps trend | Largest source of winners in falling markets, but no ranking survived unseen falling sessions; only a small edge in choppy markets |
| Young listing | IPO base lane | live on the IPO screen | High base rate (FAST 3.9%, BIG 1.7%), too few cases here to rank |
| Quiet | nothing | missing | A third of all winners; needs a catalyst feed |
| Any type | Group ignition (theme engine: basket ignition, breadth thrust, silent surge) | built, display only, marked untested | The one trait that raises hits without raising crashes: make it a scored input |
| Any type | Big-buyers family (delivery z, ticket size) | built | Raises hits and crashes equally when pooled; useful inside the near-high and in-motion cells in choppy markets |

Missing arsenal, in order of expected value: (1) a catalyst join (results dates, order wins, filings) to explain the quiet third and to separate news-backed ignitions from empty ones; (2) intraday confirmation for day one (first-hour behaviour), since the daily file cannot tell a held breakout from a fading one before the next open; (3) a per-type exit rule, since one stop width cannot fit a near-high stock and an in-motion stock.

## 12. Limits

- Price, volume and delivery only; no news, results or order data.
- One window of 339 sessions and one split in time. The choppy cells rest on 40 unseen sessions and the falling cells on 25.
- Types and bin edges are my definitions; other cut-offs would move the numbers.
- Before costs and slippage. Stocks at their upper price limit are counted as buyable at the next open unless that session never left one price.
- Many statistics were read at once; the smaller effects are suggestive only. The ones I would act on are the large, repeated ones: daily range, falling-market losses, tight stops failing, tightness not helping, group ignition.
- Theme membership is tonight's map applied to the past.

## 13. Decisions for the owner

1. Build a "movers" lane on the DESK, routed by type and market state, each cell showing its own hit rate and crash rate, switched off in falling markets.
2. Make group ignition a scored input; drop the tightness points from the stalk score.
3. Do not build a general day-one trigger; keep day one only for quiet and in-motion stocks in rising markets, as a watch flag.
4. On the local machine: join the announcements archive to label which winners had a catalyst, and re-run all three studies on the full history from 2010.

## 14. Files

- `web/tools/winners_study.py` -> `design/data/winners_study.json` (sections 3 to 6)
- `web/tools/winners_polymorphic.py` -> `design/data/winners_polymorphic.json` (sections 7 to 9)
- `web/tools/winners_dayone.py` -> `design/data/winners_dayone.json` (section 10)
- `web/tools/stalk_core.py` (shared loader and scorer), `web/tools/stalk_hindcast.py` -> `design/data/stalk_hindcast.json` (the stalk list's own replay)
- Run: `BHAV=<folder of NSE daily files> python web/tools/<script>.py`
