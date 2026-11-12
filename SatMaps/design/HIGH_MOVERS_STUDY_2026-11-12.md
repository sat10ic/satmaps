# High-movers study: who makes the big moves, and can the tool see them coming (12 Nov 2026)

Attribution-ID: attr-satmaps-cloud-highmovers-report-20261112-023

Written by the cloud session on the owner's request ("1% over 10 sessions is hardly any edge... stocks doing 10-15%+ in a few days and 30-40% in 10-14 days, even in choppy markets... study why those are doing so well, and if we can spot the moves before they happen"; then "adopt a polymorphic nature"; then "run the day-one study"). Every number below is read from the result files listed in section 15, after the corrections described in section 2. Ranges in brackets are 90% ranges from a 10-session block bootstrap over days. All results are before costs.

## 1. Verdict (after the audit in section 2)

1. **The moves are real and common.** On any evening about 20 liquid stocks will close 15% or more higher within 5 sessions, and about 8 will close 30% or more higher within 10. Counted as distinct new moves it is about 8 a day (the same move is visible on several evenings). That holds in rising, choppy and falling markets.
2. **My stalk list looks where few of them are.** Only 28.7% of those winners passed its gates and 2.0% were on the daily top 12.
3. **They can be found about four times better than chance, and that is still not an edge.** A pooled ranking's picks held a +15% mover 8.9% of the time (chance 2.3%) but a -10% crash 13.8% of the time (chance 3.3%), and their 10-session result over the average stock was +0.4% (-0.7 to +1.4): not distinguishable from zero.
4. **Against the average stock, almost nothing tested here shows a return edge.** The stalk list's names do fire more often (41.6 against 34.6 in 100), but their 10-session move over the average candidate is -0.1% (-0.5 to +0.4). Listed names that fired, bought at the next open: +0.14% (-0.66 to +1.07). Day-one ignitions: -0.44% (-0.81 to +0.03).
5. **Three cells stay clear of zero on the unseen sessions, each on thin ground:** strong stocks under their high in a choppy market +1.9% (+0.5 to +4.7); stocks already in motion in a choppy market +1.8% (+0.4 to +5.3) (crash rate 11.5%); quiet stocks in a rising market +0.9% (+0.1 to +1.6). The choppy sessions in the unseen window are essentially one 21-session stretch, so the two choppy results are one episode, not a pattern.
6. **Falling markets: unresolved, not "proven bad".** Every ranked type had a negative result in the unseen falling sessions, but those are one 22-session episode, and two of the same cells (near high and bounce) had paid in the earlier falling sessions. The honest reading is that falling-market results differ by episode.
7. **What does hold up as a description of the movers:** they are stocks already moving (up 20%+ in 5 sessions), already above their 20-session high, far extended above their 10-day average, or 40%+ off their high; tight stocks produce fewer big moves in every daily-range band. The "large daily range" finding was mostly arithmetic (a 15% move is easier for a stock that moves 7% a day) and disappears when the move is measured in the stock's own normal days.
8. **About a third of the winners come from quiet stocks that show nothing in this data the evening before.** Finding those needs a catalyst feed (results, order wins, filings), which exists only on the local machine.

## 2. Audit: what was wrong in the first version, and what it changed

I audited the study on the owner's request ("see if you did the study in an accurate manner, or missed out on anything"). Two errors were material. Both are fixed in the code, every study was re-run, and every table below is from the corrected files.

**Error 1: splits and bonuses were not adjusted.** NSE's daily file does not adjust the previous close for a split or bonus, so a 1:10 split prints as -90%. The first version dropped that day but left all earlier prices unadjusted, so a stock that had split looked 50-90% under its own high for months. Measured on the first version's data: 350 such days in the store, 3.28% of liquid stock-days sat within 120 sessions after one, and **18.72% of the stock-days typed "Bounce" were stocks that had merely split**. Fix: any day beyond 25% against the file's previous close now carries the price chain across unchanged (earlier prices are rescaled); rights-entitlement symbols (-RE) are removed; one missing session (1 Jan 2025) was added.

**Error 2: every "extra move" was measured against the median stock, while the picks were averaged.** Returns are skewed to the right, so the average liquid stock beats the median one by +0.50% over 10 sessions (measured; daily range -0.17 to +1.23). Every "over the median stock" number was flattered by about that much, including the stalk-list replay and the Chartink replay reported earlier. Fix: the benchmark is now the equal-weight average of liquid stocks (or of candidates, for the stalk list).

What the corrections changed:

| Result | First version | Corrected |
|---|---|---|
| Pooled ranking, 10-session move from the next open, all markets | +1.1% (-0.1 to +2.4) | +0.4% (-0.7 to +1.4) |
| Pooled ranking, rising | +1.9% (+0.4 to +2.7) | +0.8% (-0.5 to +1.7) |
| Pooled ranking, choppy | +2.5% (+1.7 to +3.8) | +1.4% (+0.5 to +2.4) |
| Stalk list, 10-session move from the close (same unseen window) | +1.3% (+0.2 to +2.2) | +0.4% (-0.5 to +1.3) |
| Stalk list replay, listed vs candidates, 10-session move | +0.6% (+0.1 to +1.1) | -0.1% (-0.5 to +0.4) |
| Stalk list replay, fire-rate advantage (in 100) | +7.2% (+5.1 to +9.5) | +7.1% (+4.8 to +9.3) |
| Listed names that fired, from the next open | +1.04% (+0.10 to +2.15) | +0.14% (-0.66 to +1.07) |
| Listed names that fired, rising markets | +1.76% (+0.78 to +3.01) | +0.73% (-0.19 to +1.97) |
| Near high, choppy (cell ranking) | +3.5% (+1.6 to +6.8) | +1.9% (+0.5 to +4.7) |
| In motion, choppy | +2.5% (+0.9 to +6.4) | +1.8% (+0.4 to +5.3) |
| Near high, rising | +2.1% (+0.8 to +3.2) | +0.5% (-0.2 to +1.5) |
| Quiet, rising | +1.7% (+0.6 to +2.5) | +0.9% (+0.1 to +1.6) |
| Bounce, choppy | +1.0% (+0.1 to +1.9) | -0.8% (-1.8 to +0.0) |
| Routed list | +1.6% (+0.5 to +3.1) | +0.2% (-0.8 to +1.4) |
| Bounce type: share of stock-days / share of FAST winners | 11.3% / 23.1% | 9.6% / 20.4% |
| Day-one ignitions, all | +0.21% (-0.21 to +0.71) | -0.44% (-0.81 to +0.03) |
| Day-one, quiet stocks in rising markets | +1.84% (+1.07 to +2.65) | +0.90% (+0.43 to +1.63) |
| Day-one, in-motion stocks in rising markets | +2.18% (+0.43 to +3.59) | +1.21% (-0.25 to +2.42) |
| Chartink scan (all four blocks), from the next open | +0.81% (+0.06 to +1.36) | +0.35% (-0.30 to +0.92) |
| Chartink block D (leader state) | +1.06% (-0.33 to +2.01) | +0.83% (-0.38 to +1.75) |

Hit rates and crash rates barely moved (they do not depend on the benchmark); the return claims did.

**Other checks made in the audit**

- *Is the daily-range effect just arithmetic?* Yes, mostly. With the move measured in the stock's own normal days (best close 3+ normal days above; base rate 4.85%), the multiple for a 6.5-9% daily range falls to 0.62x. What survives that test: up 20%+ in 5 sessions 1.59x; 40%+ under the 120-session high 1.63x; within 3% of that high 1.48x; 0.5 to 2 normal days above the 20-session high 2.26x; 1.5 to 3 normal days above the 10-day average 1.7x; very tight 0.16x.
- *Is the tightness finding just low range in disguise?* No. Inside each daily-range band the order is the same: tight below middle below loose, for the +15% rate and the crash rate (table in section 6).
- *Was the same move counted many times?* Yes by design (stock-days). About 20 winners are visible on an evening; about 8 are new that evening. The pooled ranking's 1,632 picks on the unseen sessions were only 399 distinct stocks.
- *How many separate market episodes are in the unseen window?* Few. In order: 36 rising, 1 choppy, 1 rising, 3 choppy, 16 rising, 1 choppy, 10 rising, 2 choppy, 1 rising, 1 choppy, 1 rising, 2 choppy, 9 rising, 21 choppy, 3 falling, 6 choppy, 22 falling. One long choppy stretch (21 sessions) and one falling stretch (22). Every "by market state" result on unseen data rests on that.
- *Is a raw gain in the trade simulation just the market going up?* Partly. In rising or choppy sessions the average liquid stock made +0.37% (-0.19 to +1.05) raw over the same 10 sessions; in falling sessions -0.91% (-4.42 to -0.53).
- *Look-ahead?* None found in the traits (all use data up to the close) or the labels (all after it). Two soft leaks remain: the six types and the bin edges were chosen after I had seen pooled results that include the unseen window, and theme membership is tonight's map.
- *Survivorship?* Small: a stock must still print 10 sessions later to be counted, so names suspended inside the window drop out.

**Not done, and should be before anyone acts on this:** costs and slippage; a catalyst join; more than one split in time (walk-forward); exits other than a fixed 10 sessions; a portfolio of 5-8 positions instead of every pick; price-band (5% circuit) stocks, where a +15% move is several locked days that cannot be bought; history before December 2024.

## 3. What was measured

- Data: NSE's public daily file for every session, 2025-06-16 to 2026-10-29 for the winner studies (340 sessions, 333,399 liquid stock-days). Liquid = Rs 5 Cr a day median turnover.
- **FAST** = highest close in the next 5 sessions at least 15% above the close. **BIG** = highest close in the next 10 sessions at least 30% above the close.
- **Crash** = a close 10% or more below within 5 sessions.
- "Normal day" = the stock's average daily range over 20 sessions. Market state = share of liquid stocks above their 50-day average: 60+ rising, 40- falling, else choppy.
- Out-of-sample tests: traits are binned and weighted on the first 60% of sessions and scored on the last 40% (2026-04-15 to 2026-10-29, 136 sessions), which the weights never saw.

## 4. How common the big moves are

| Market state | Sessions | FAST, % of stock-days | BIG, % of stock-days | FAST winners a day |
|---|---|---|---|---|
| rising | 114 | 2.02% | 0.77% | 20.5 |
| choppy | 127 | 1.65% | 0.55% | 16.0 |
| falling | 99 | 2.63% | 1.07% | 25.2 |
| all | 340 | 2.06% | 0.77% | 20.2 |

## 5. Why the winners were not on the stalk list

Of 6,855 FAST winners (stock-days):

| Question | Answer |
|---|---|
| Passed every stalk gate | 28.7% (all stock-days: 20.1%) |
| On the daily top 12 | 2.0% |
| Median rank of a winner that did pass | 84 of about 202 candidates |
| FAST rate inside the gates / outside / on the top 12 | 2.94% / 1.83% / 3.33% |

Which gate shut the winners out (a winner can fail more than one):

| Gate | Share of winners it excluded |
|---|---|
| strength under 70 | 56.2% |
| normal day outside 2-9% | 1.4% |
| already above its 20-session high | 8.4% |
| more than 3 normal days under it | 32.9% |
| stretched above the 10-day average | 8.9% |

The stalk list still does what it was replayed for (its names close strong above their trigger more often than other candidates), but it looks in a zone that holds a minority of the big movers.

## 6. What the winners looked like the evening before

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
| 10 to 20 | 4.9% | 2.4x | 2.2x | 10% |
| 20 to 999 | 10.0% | 4.9x | 7.2x | 4% |

**move over the last 20 sessions, %**

| Range | FAST rate | Multiple | BIG multiple | Share of winners |
|---|---|---|---|---|
| -99 to -10 | 3.3% | 1.6x | 1.7x | 20% |
| -10 to 0 | 1.3% | 0.7x | 0.6x | 24% |
| 0 to 10 | 1.5% | 0.7x | 0.7x | 23% |
| 10 to 20 | 2.7% | 1.3x | 1.2x | 15% |
| 20 to 40 | 4.5% | 2.2x | 2.5x | 12% |
| 40 to 999 | 9.3% | 4.5x | 6.3x | 5% |

**3-month strength rank (0-100)**

| Range | FAST rate | Multiple | BIG multiple | Share of winners |
|---|---|---|---|---|
| 0 to 30 | 2.0% | 1.0x | 0.9x | 29% |
| 30 to 50 | 1.4% | 0.7x | 0.5x | 14% |
| 50 to 70 | 1.4% | 0.7x | 0.6x | 14% |
| 70 to 80 | 1.9% | 0.9x | 1.0x | 9% |
| 80 to 90 | 2.5% | 1.2x | 1.2x | 12% |
| 90 to 95 | 3.2% | 1.6x | 1.6x | 8% |
| 95 to 101 | 6.0% | 2.9x | 3.9x | 15% |

**% from the 120-session high**

| Range | FAST rate | Multiple | BIG multiple | Share of winners |
|---|---|---|---|---|
| -99 to -40 | 7.2% | 3.5x | 4.1x | 11% |
| -40 to -25 | 2.7% | 1.3x | 1.2x | 20% |
| -25 to -15 | 1.5% | 0.7x | 0.7x | 20% |
| -15 to -8 | 1.7% | 0.8x | 0.9x | 21% |
| -8 to -3 | 1.9% | 0.9x | 0.9x | 17% |
| -3 to 0.01 | 2.2% | 1.1x | 1.1x | 10% |

**normal days under the 20-session high (negative = above it)**

| Range | FAST rate | Multiple | BIG multiple | Share of winners |
|---|---|---|---|---|
| -99 to -2 | 4.0% | 1.9x | 2.0x | 0% |
| -2 to -0.5 | 4.3% | 2.1x | 2.4x | 4% |
| -0.5 to 0 | 2.9% | 1.4x | 1.7x | 4% |
| 0 to 0.5 | 2.6% | 1.3x | 1.1x | 8% |
| 0.5 to 1 | 2.3% | 1.1x | 1.0x | 11% |
| 1 to 2 | 2.0% | 1.0x | 1.0x | 22% |
| 2 to 3 | 1.9% | 0.9x | 0.9x | 17% |
| 3 to 99 | 1.8% | 0.9x | 0.9x | 33% |

**normal days above the 10-day average**

| Range | FAST rate | Multiple | BIG multiple | Share of winners |
|---|---|---|---|---|
| -99 to -1 | 2.2% | 1.1x | 1.0x | 14% |
| -1 to 0 | 1.6% | 0.8x | 0.8x | 30% |
| 0 to 0.75 | 2.1% | 1.0x | 1.0x | 30% |
| 0.75 to 1.5 | 2.7% | 1.3x | 1.2x | 17% |
| 1.5 to 3 | 3.9% | 1.9x | 2.2x | 8% |
| 3 to 99 | 3.1% | 1.5x | 1.5x | 1% |

**last 3 days' span, in normal days (small = tight)**

| Range | FAST rate | Multiple | BIG multiple | Share of winners |
|---|---|---|---|---|
| 0 to 0.6 | 0.6% | 0.3x | 0.3x | 0% |
| 0.6 to 0.8 | 1.7% | 0.8x | 0.9x | 2% |
| 0.8 to 1 | 1.6% | 0.8x | 0.8x | 5% |
| 1 to 1.3 | 1.6% | 0.8x | 0.7x | 14% |
| 1.3 to 1.8 | 1.8% | 0.9x | 0.9x | 28% |
| 1.8 to 99 | 2.5% | 1.2x | 1.2x | 52% |

**today's move, in normal days**

| Range | FAST rate | Multiple | BIG multiple | Share of winners |
|---|---|---|---|---|
| -99 to -1 | 2.7% | 1.3x | 1.3x | 6% |
| -1 to -0.3 | 1.8% | 0.9x | 1.0x | 23% |
| -0.3 to 0.3 | 1.8% | 0.9x | 0.8x | 37% |
| 0.3 to 1 | 2.3% | 1.1x | 1.1x | 23% |
| 1 to 2 | 3.3% | 1.6x | 1.7x | 9% |
| 2 to 99 | 4.1% | 2.0x | 1.8x | 2% |

**today's volume vs its 50-session median**

| Range | FAST rate | Multiple | BIG multiple | Share of winners |
|---|---|---|---|---|
| 0 to 0.5 | 1.5% | 0.7x | 0.7x | 8% |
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
| 40 to 60 | 1.9% | 0.9x | 0.9x | 40% |
| 60 to 80 | 2.3% | 1.1x | 1.2x | 27% |
| 80 to 101 | 4.1% | 2.0x | 2.1x | 7% |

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
| 0 to 3 | 2.0% | 1.0x | 0.9x | 80% |
| 3 to 6 | 2.0% | 1.0x | 1.1x | 6% |
| 6 to 9 | 2.8% | 1.4x | 1.6x | 6% |
| 9 to 12 | 1.9% | 0.9x | 1.0x | 3% |
| 12 to 16 | 2.4% | 1.1x | 1.4x | 4% |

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

Reading: the strongest signs are a stock already up sharply over 5 and 20 sessions, already above its 20-session high or far above its 10-day average, or the opposite extreme (40%+ under its high). The large-daily-range rows are mostly arithmetic (section 2). **Tightness points the wrong way for this kind of move**, and not because tight stocks have small ranges:

| Daily range band | Tight (3-day span up to 1 normal day): FAST / crash | Middle (1 to 1.8) | Loose (over 1.8) |
|---|---|---|---|
| 3 to 4% | 1.05% / 2.11% | 1.33% / 2.39% | 1.97% / 3.14% |
| 4 to 5% | 2.5% / 2.65% | 2.99% / 4.08% | 4.33% / 5.42% |
| 5 to 6.5% | 3.25% / 4.82% | 4.67% / 6.3% | 6.56% / 8.62% |

Tight stocks make fewer big moves and fewer crashes: they are calmer, not earlier.

How the move starts (FAST winners): 33.1% rise 5%+ on the first day; 12.0% rise 10%+; 13.1% open 3%+ higher; the median first day is +3.07%; the best single day makes up 51.3% of the 5-session move at the median; 82.7% still have 10%+ to go after the first day.

## 7. One pooled ranking: finds them, and finds the crashes too

Top 12 a day on the unseen sessions:

| | Pooled ranking | Stalk list | Chance |
|---|---|---|---|
| Holds a FAST mover | 8.9% (6.9 to 10.5) | 4.8% (3.5 to 5.9) | 2.3% (2.0 to 2.6) |
| Holds a BIG mover | 3.2% (2.1 to 4.3) | 1.3% (0.6 to 2.0) | 0.8% (0.7 to 1.0) |
| Crashes | 13.8% (11.2 to 17.3) | 8.2% (4.9 to 11.9) | 3.3% (2.3 to 4.7) |
| 10-session move over the average stock, from the close | +0.8% (-0.3 to +1.8) | +0.4% (-0.5 to +1.3) | 0 |

Pooled ranking bought at the next open, 10-session move over the average stock: all +0.4% (-0.7 to +1.4); rising +0.8% (-0.5 to +1.7); choppy +1.4% (+0.5 to +2.4); falling -2.3% (-5.0 to -2.1). The median pick did -1.0% (-2.2 to -0.0) and 46% of picks beat the average stock: the gain comes from a few large winners.

Trade simulation (buy the next open, stop 1 or 1.5 normal days under the entry (filled at the stop, or at the open when it opens below), out at the close of session 10; no costs; 'up' = rising or choppy market):

| Picks | Market | Exit | Average a trade | Winners | Avg win | Avg loss | Top tenth of trades = share of gains |
|---|---|---|---|---|---|---|---|
| Pooled ranking | rising or choppy | no stop | +1.39% (+0.37 to +2.17) | 50.5% | +10.2% | -7.56% | 46.1% |
| Pooled ranking | rising or choppy | stop 1.5 normal days | +0.13% (-0.81 to +0.82) | 42.7% | +10.63% | -7.69% | 50.9% |
| Pooled ranking | rising or choppy | stop 1 normal day | -0.19% (-0.84 to +0.35) | 33.1% | +11.32% | -5.88% | 59.3% |
| Pooled ranking | falling | no stop | -3.23% (-9.37 to -2.76) | 35.3% | +12.08% | -11.59% | 61.9% |
| Stalk list | rising or choppy | no stop | +1.16% (-0.02 to +2.20) | 50.6% | +8.34% | -6.19% | 50.0% |
| Stalk list | falling | no stop | -2.28% (-7.36 to -2.13) | 41.7% | +7.81% | -9.48% | 50.0% |

Reading: these are raw results; the average liquid stock made +0.37% (-0.19 to +1.05) over the same sessions in rising or choppy markets. A tight stop removes what gain there is, because these stocks swing more than one normal day before they run.

## 8. Polymorphic view: six stock types, three market states

Type = where the stock stood the evening before. YOUNG listed within 120 sessions; BOUNCE 30%+ under the 120-session high and strength under 50; IN_MOTION up 20%+ in 20 sessions or strength 90+ above its 20-session high; NEAR_HIGH strength 70+ within 3 normal days under that high; PULLBACK strength 70+ further under; QUIET the rest.

| Type | Share of stock-days | FAST rate | BIG rate | Crash rate | Share of all FAST winners | Share of all BIG winners |
|---|---|---|---|---|---|---|
| Young listing | 2.4% | 3.90% | 1.69% | 5.51% | 4.6% | 5.2% |
| Bounce | 9.6% | 4.36% | 1.71% | 5.20% | 20.4% | 21.3% |
| In motion | 6.6% | 5.04% | 2.23% | 8.86% | 16.3% | 19.2% |
| Near high | 17.3% | 2.33% | 0.89% | 3.70% | 19.6% | 20.0% |
| Pullback | 5.1% | 2.27% | 1.00% | 4.51% | 5.6% | 6.6% |
| Quiet | 59.0% | 1.17% | 0.36% | 1.74% | 33.6% | 27.7% |

The same types inside each market state:

| Type | Market | Names a day | FAST rate | BIG rate | Crash rate | FAST winners a day | Buy every name: 10-session move over the average stock |
|---|---|---|---|---|---|---|---|
| Young listing | rising | 23 | 4.62% | 2.10% | 5.26% | 1.1 | +0.38% |
| Young listing | choppy | 23 | 2.92% | 1.08% | 5.56% | 0.7 | -0.31% |
| Young listing | falling | 25 | 4.28% | 1.96% | 5.71% | 1.1 | +0.12% |
| Bounce | rising | 66 | 3.10% | 0.99% | 3.76% | 2.1 | -0.27% |
| Bounce | choppy | 75 | 3.41% | 0.75% | 5.65% | 2.6 | -1.15% |
| Bounce | falling | 151 | 5.61% | 2.69% | 5.63% | 8.4 | +0.93% |
| In motion | rising | 103 | 4.48% | 1.78% | 7.20% | 4.6 | +0.16% |
| In motion | choppy | 58 | 4.47% | 2.22% | 8.34% | 2.6 | +0.44% |
| In motion | falling | 30 | 8.69% | 4.06% | 16.84% | 2.6 | -0.53% |
| Near high | rising | 171 | 2.76% | 1.10% | 3.63% | 4.7 | +0.36% |
| Near high | choppy | 175 | 1.96% | 0.65% | 2.75% | 3.4 | +0.82% |
| Near high | falling | 162 | 2.32% | 0.97% | 5.10% | 3.8 | -0.24% |
| Pullback | rising | 31 | 2.35% | 1.17% | 3.61% | 0.7 | +0.39% |
| Pullback | choppy | 41 | 1.58% | 0.84% | 3.24% | 0.7 | +0.62% |
| Pullback | falling | 83 | 2.67% | 1.03% | 5.71% | 2.2 | -0.22% |
| Quiet | rising | 622 | 1.17% | 0.42% | 1.42% | 7.3 | -0.12% |
| Quiet | choppy | 593 | 1.02% | 0.28% | 1.45% | 6.0 | -0.15% |
| Quiet | falling | 508 | 1.40% | 0.41% | 2.62% | 7.1 | -0.20% |

Reading: bounces in falling markets are the single largest source of winners; stocks already in motion fly most often but crash most often, worst in falling markets; strong stocks near their high are the calmest type.

## 9. New traits from the daily file: delivery, ticket size, group ignition

FAST multiple and crash multiple for each range (pooled over all types). A useful trait raises the first without raising the second.

**other members of the theme up 5%+ today**

| Range | Share of stock-days | FAST rate | FAST multiple | Crash multiple |
|---|---|---|---|---|
| 0 to 1 | 91.4% | 2.0% | 1.0x | 1.0x |
| 1 to 2 | 5.7% | 2.4% | 1.2x | 1.1x |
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
| 4 to 11 | 4.5% | 3.8% | 1.9x | 1.9x |

**rupees per trade, last 5 sessions vs prior 55**

| Range | Share of stock-days | FAST rate | FAST multiple | Crash multiple |
|---|---|---|---|---|
| 0 to 0.8 | 18.9% | 1.7% | 0.8x | 1.0x |
| 0.8 to 1 | 32.0% | 1.8% | 0.9x | 0.9x |
| 1 to 1.25 | 28.8% | 2.1% | 1.0x | 0.9x |
| 1.25 to 1.6 | 14.2% | 2.5% | 1.2x | 1.1x |
| 1.6 to 99 | 6.2% | 3.2% | 1.5x | 1.9x |

**today's delivered quantity vs its own 20 sessions (z-score)**

| Range | Share of stock-days | FAST rate | FAST multiple | Crash multiple |
|---|---|---|---|---|
| -99 to -1 | 19.8% | 1.6% | 0.8x | 0.8x |
| -1 to 0 | 35.3% | 1.8% | 0.8x | 0.8x |
| 0 to 1 | 27.2% | 2.1% | 1.0x | 1.0x |
| 1 to 2 | 11.3% | 2.9% | 1.4x | 1.2x |
| 2 to 99 | 5.5% | 2.9% | 1.4x | 1.6x |

**delivery share, last 5 sessions minus prior 55 (points)**

| Range | Share of stock-days | FAST rate | FAST multiple | Crash multiple |
|---|---|---|---|---|
| -99 to -8 | 12.5% | 3.0% | 1.5x | 1.7x |
| -8 to -3 | 18.9% | 2.1% | 1.0x | 1.0x |
| -3 to 3 | 36.0% | 1.8% | 0.9x | 0.8x |
| 3 to 8 | 21.6% | 1.6% | 0.8x | 0.8x |
| 8 to 99 | 10.1% | 2.1% | 1.0x | 0.9x |

**close vs the day's average price, last 5 sessions (normal days)**

| Range | Share of stock-days | FAST rate | FAST multiple | Crash multiple |
|---|---|---|---|---|
| -9 to -0.1 | 24.2% | 2.4% | 1.2x | 1.0x |
| -0.1 to -0.03 | 26.6% | 2.0% | 1.0x | 0.9x |
| -0.03 to 0.03 | 23.2% | 1.7% | 0.8x | 1.0x |
| 0.03 to 0.1 | 16.3% | 1.9% | 0.9x | 1.0x |
| 0.1 to 9 | 9.7% | 2.4% | 1.2x | 1.1x |

**theme's 5-session move over the market's, %**

| Range | Share of stock-days | FAST rate | FAST multiple | Crash multiple |
|---|---|---|---|---|
| -99 to -3 | 2.0% | 2.4% | 1.2x | 1.3x |
| -3 to -1 | 7.6% | 1.9% | 0.9x | 1.0x |
| -1 to 1 | 14.3% | 1.8% | 0.9x | 0.8x |
| 1 to 3 | 7.3% | 2.1% | 1.0x | 1.1x |
| 3 to 99 | 3.1% | 2.8% | 1.3x | 1.2x |

Reading: **group ignition** (several members of one theme up 5%+ on the same day) is the only trait here that raises the hit rate much more than the crash rate. Heavy-delivery up-closes and bigger tickets raise both about equally when pooled, but they appear among the top traits inside two of the cells below.

## 10. A separate ranking for each type and market, on unseen sessions

Fitted inside each cell on the first 204 sessions (score = hit rate minus half the crash rate), top 4 a day on 2026-04-15 to 2026-10-29. "Extra move" = 10-session move over the average stock, bought at the next open.

| Type | Market | Test sessions | FAST in picks (cell base) | BIG in picks | Crash | Extra move | What mattered most in this cell |
|---|---|---|---|---|---|---|---|
| Bounce | choppy | 37 | 4.7% (3.7%) | 2.0% | 4.1% | -0.8% (-1.8 to +0.0) | normal days above the 10-day average 0.75 to 1.5; move over the last 5 sessions 10 to 20; normal days under the 20-session high 0 to 1 |
| Bounce | falling | 25 | 1.0% (2.1%) | 0.0% | 13.0% | -1.6% (-2.6 to -1.2) | normal daily range 6.5 to 99; move over the last 5 sessions 5 to 10; normal days under the 20-session high 0 to 1 |
| In motion | choppy | 37 | 11.5% (5.2%) | 4.1% | 11.5% | +1.8% (+0.4 to +5.3) | last 3 days' span 1.8 to 99; move over the last 5 sessions 20 to 999; close vs the day's average price 0.1 to 9 |
| Near high | rising | 74 | 3.7% (3.7%) | 2.4% | 4.7% | +0.5% (-0.2 to +1.5) | normal daily range 5 to 6.5; move over the last 5 sessions 10 to 20; daily turnover 5 to 10 |
| Near high | choppy | 37 | 3.4% (3.3%) | 2.7% | 4.1% | +1.9% (+0.5 to +4.7) | normal daily range 5 to 6.5; up-closes on heavy delivery in the last 10 sessions 4 to 11; normal days above the 10-day average 1.5 to 99 |
| Near high | falling | 25 | 2.0% (2.5%) | 0.0% | 19.0% | -4.0% (-5.1 to -2.7) | normal daily range 5 to 6.5; normal days above the 10-day average 0.75 to 1.5; move over the last 5 sessions 10 to 20 |
| Pullback | falling | 25 | 2.0% (2.0%) | 0.0% | 19.0% | -2.2% (-4.0 to -1.5) | % from the 120-session high -40 to -25; normal daily range 6.5 to 99; today's volume vs its 50-session median 4 to 999 |
| Quiet | rising | 74 | 2.4% (1.3%) | 1.4% | 2.4% | +0.9% (+0.1 to +1.6) | theme's 5-session move over the market's -1 to 1; straightness rank 80 to 101; normal days under the 20-session high -99 to -0.5 |
| Quiet | choppy | 37 | 6.1% (1.4%) | 2.0% | 4.1% | +0.1% (-1.0 to +1.0) | normal daily range 5 to 6.5; move over the last 5 sessions 10 to 20; normal days above the 10-day average 0.75 to 1.5 |
| Quiet | falling | 25 | 2.0% (1.2%) | 0.0% | 8.0% | -1.5% (-3.1 to -0.7) | normal daily range 5 to 6.5; % from the 120-session high -40 to -25; move over the last 5 sessions 10 to 20 |

Not ranked (too few early winners, or too few test sessions): Young listing in rising, Young listing in choppy, Young listing in falling, Bounce in rising, In motion in rising, In motion in falling, Pullback in rising, Pullback in choppy.

Routed list (only cells that had paid 1%+ on the early sessions: Near high in choppy, Near high in falling, Near high in rising, Quiet in rising; 6.2 picks a day): extra move +0.2% (-0.8 to +1.4); rising +0.7% (+0.1 to +1.3), choppy +1.9% (+0.5 to +4.7), falling -4.0% (-5.1 to -2.7). Cells that had paid on the early falling sessions lost on the unseen falling episode: falling-market results differ by episode, and one episode cannot settle it.

## 11. Day-one study: act the evening a stock ignites

Ignition = up 5%+ on at least twice its 50-session median volume, close in the top 30% of the day's range, liquid. Entry = next session's open. 2025-06-18 to 2026-10-28: 6,111 ignitions, 18.1 a day.

- Of 6,813 FAST winners, 21.6% began with an ignition day by this definition. Most big moves do not start with one.
- From the next open, best close within 5 sessions 10%+ higher: 11.93% (any liquid stock: 5.21%); 15%+: 4.84% (1.77%). Crash: 8.46% (3.16%).
- 10-session move over the average stock: -0.44% (-0.81 to +0.03); median ignition -1.28%; 43.9% beat the average stock.
- The next open is 0.35% above the ignition close on average; 0.05% could not be bought (locked at one price).
- Raw 10-session result a trade: no stop -0.44% (-1.43 to +0.50); stop at the ignition day's low -0.51% (-1.29 to +0.24); stop at its midpoint -0.52% (-0.96 to -0.10). 46.2% winners, average win +8.74%, average loss -6.94%.

| Market | Ignitions (a day) | 10%+ | 15%+ | Crash | Extra move |
|---|---|---|---|---|---|
| rising | 2,471 (22.3) | 10.36% | 4.37% | 7.49% | +0.11% (-0.39 to +0.63) |
| choppy | 2,166 (17.2) | 12.28% | 5.03% | 8.4% | -0.58% (-1.45 to +0.07) |
| falling | 1,474 (15.4) | 14.04% | 5.36% | 10.18% | -0.91% (-1.44 to +0.03) |

By the type the stock had the evening before, and market state:

| Type | Market | Ignitions | 10%+ | 15%+ | Crash | Extra move |
|---|---|---|---|---|---|---|
| Bounce | rising | 253 | 9.1% | 3.2% | 11.9% | -1.95% (-3.21 to -0.75) |
| Bounce | choppy | 257 | 17.5% | 6.2% | 8.6% | -1.37% (-4.18 to -0.27) |
| Bounce | falling | 340 | 19.1% | 6.2% | 9.1% | -1.55% (-3.92 to +0.80) |
| In motion | rising | 511 | 13.1% | 5.1% | 11.7% | +1.21% (-0.25 to +2.42) |
| In motion | choppy | 343 | 15.2% | 7.0% | 17.5% | +0.04% (-1.81 to +1.78) |
| In motion | falling | 167 | 28.1% | 17.4% | 22.2% | -1.51% (-3.67 to +3.06) |
| Near high | rising | 537 | 10.4% | 4.7% | 6.5% | -0.14% (-0.85 to +0.60) |
| Near high | choppy | 458 | 11.8% | 5.7% | 8.1% | -0.24% (-1.11 to +0.73) |
| Near high | falling | 284 | 10.6% | 3.9% | 9.5% | -0.09% (-1.80 to +2.36) |
| Quiet | rising | 1015 | 8.9% | 3.6% | 4.0% | +0.90% (+0.43 to +1.63) |
| Quiet | choppy | 952 | 9.6% | 3.7% | 4.6% | -0.38% (-1.18 to +0.25) |
| Quiet | falling | 530 | 9.1% | 2.3% | 7.7% | -1.21% (-1.60 to -0.71) |

Ignition traits (15%+ rate, crash rate, stock-weighted mean extra move):

**ignition day's move, %**

| Range | Ignitions | 15%+ | Crash | Mean extra move |
|---|---|---|---|---|
| 5 to 7 | 3024 | 4.2% | 5.7% | +0.1% |
| 7 to 10 | 1947 | 5.3% | 9.6% | +0.0% |
| 10 to 15 | 761 | 4.9% | 12.6% | -0.2% |
| 15 to 26 | 379 | 7.4% | 16.9% | -1.0% |

**share of the day's move made at the open**

| Range | Ignitions | 15%+ | Crash | Mean extra move |
|---|---|---|---|---|
| -9 to 0.1 | 3526 | 4.1% | 8.6% | -0.2% |
| 0.1 to 0.4 | 2063 | 5.4% | 8.2% | +0.0% |
| 0.4 to 0.7 | 419 | 6.9% | 7.9% | +0.7% |

**today's volume vs its 50-session median**

| Range | Ignitions | 15%+ | Crash | Mean extra move |
|---|---|---|---|---|
| 2 to 3 | 1263 | 5.5% | 7.0% | +0.6% |
| 3 to 5 | 1548 | 4.3% | 6.0% | +0.3% |
| 5 to 10 | 1537 | 4.3% | 9.3% | -0.1% |
| 10 to 9999 | 1763 | 5.3% | 10.9% | -0.6% |

**close position in the day's range (1 = high)**

| Range | Ignitions | 15%+ | Crash | Mean extra move |
|---|---|---|---|---|
| 0.7 to 0.85 | 2952 | 4.4% | 8.4% | -0.3% |
| 0.85 to 0.95 | 2720 | 4.7% | 7.6% | +0.3% |
| 0.95 to 1.01 | 439 | 9.1% | 14.1% | +0.1% |

**other 5%+ days in the prior 10 sessions**

| Range | Ignitions | 15%+ | Crash | Mean extra move |
|---|---|---|---|---|
| 0 to 1 | 3248 | 3.4% | 5.8% | +0.0% |
| 1 to 2 | 1750 | 5.5% | 9.8% | +0.1% |
| 2 to 11 | 1113 | 8.1% | 13.9% | -0.3% |

**closed above the 20-session high (1 = yes)**

| Range | Ignitions | 15%+ | Crash | Mean extra move |
|---|---|---|---|---|
| 0 to 1 | 2873 | 4.3% | 7.8% | -0.4% |
| 1 to 2 | 3238 | 5.3% | 9.0% | +0.3% |

**today's delivered quantity vs its own 20 sessions (z-score)**

| Range | Ignitions | 15%+ | Crash | Mean extra move |
|---|---|---|---|---|
| 0 to 1 | 1033 | 5.5% | 7.9% | -0.5% |
| 1 to 2 | 2106 | 5.7% | 8.3% | +0.3% |
| 2 to 3 | 1627 | 3.7% | 7.8% | +0.2% |
| 3 to 99 | 1249 | 4.3% | 9.3% | -0.6% |

**other members of the theme up 5%+ today**

| Range | Ignitions | 15%+ | Crash | Mean extra move |
|---|---|---|---|---|
| 0 to 1 | 5078 | 4.9% | 8.8% | -0.1% |
| 1 to 2 | 563 | 4.4% | 7.8% | +0.3% |
| 2 to 4 | 343 | 4.1% | 6.1% | +0.6% |

**normal daily range, %**

| Range | Ignitions | 15%+ | Crash | Mean extra move |
|---|---|---|---|---|
| 0 to 3 | 567 | 1.2% | 3.2% | -0.2% |
| 3 to 4 | 1500 | 2.9% | 4.5% | +0.1% |
| 4 to 5 | 1743 | 4.6% | 7.5% | +0.0% |
| 5 to 6.5 | 1582 | 6.3% | 10.7% | +0.3% |
| 6.5 to 99 | 719 | 9.2% | 18.4% | -0.9% |

**3-month strength rank the evening before**

| Range | Ignitions | 15%+ | Crash | Mean extra move |
|---|---|---|---|---|
| 0 to 30 | 1541 | 4.1% | 7.8% | -0.5% |
| 30 to 50 | 855 | 3.7% | 5.4% | +0.3% |
| 50 to 70 | 985 | 3.1% | 4.4% | +0.5% |
| 70 to 90 | 1421 | 4.6% | 7.8% | +0.1% |
| 90 to 101 | 1191 | 7.8% | 15.3% | -0.2% |

**20-session move the evening before, %**

| Range | Ignitions | 15%+ | Crash | Mean extra move |
|---|---|---|---|---|
| -99 to -10 | 853 | 4.7% | 7.3% | -0.1% |
| -10 to 0 | 1512 | 3.0% | 6.0% | -0.2% |
| 0 to 10 | 1673 | 4.4% | 6.2% | +0.4% |
| 10 to 20 | 1034 | 5.0% | 8.7% | -0.1% |
| 20 to 999 | 1039 | 8.3% | 16.6% | -0.2% |

Ranking the day's ignitions, out of sample (top 4 a day, 2026-04-15 to 2026-10-28, 130 sessions): extra move -0.91% (-1.65 to +0.30) against +0.07% (-0.37 to +0.63) for buying every ignition; crash 12.5% (9.8 to 16.0) against 8.9% (7.1 to 11.0). The ranking made things worse: it chased the largest-range, most extended ignitions, which crash most.

Reading: an ignition day roughly doubles the chance of a further 10-15%, and more than doubles the chance of a 10% fall. On average slightly less than nothing is left over. One cell is clear of zero: ignitions from **quiet** stocks in rising markets (+0.90% (+0.43 to +1.63)); stocks **already in motion** in rising markets give +1.21% (-0.25 to +2.42). Bigger is not better: the largest ignition days and the heaviest volume multiples have the highest crash rates. A first ignition (no other 5%+ day in the prior 10 sessions) crashes least.

## 12. What the engine already has for each type, and what is missing

| Winner type | Engine piece that already targets it | State today | What this study says |
|---|---|---|---|
| Near high | Stalk list; base-on-base and flat-base plans; edge book | live | Clear of zero only in the one choppy episode, not in rising markets; heavy-delivery up-closes rank high inside the cell; tightness does not help |
| In motion | Continuation rules (Umang recursion, Manas D2 continuation, results-day hold) | rules fire nightly, untested | Clear of zero in the one choppy episode with a ranking; highest crash rate of any type |
| Bounce | Undercut, shakeout and oversold rules | switched off by the state gate when large caps trend | A large source of winners in falling markets, but no ranking survived the unseen sessions in any state |
| Young listing | IPO base lane | live on the IPO screen | High base rate (FAST 3.9%, BIG 1.7%), too few cases here to rank |
| Quiet | nothing | missing | A third of all winners; needs a catalyst feed |
| Any type | Group ignition (theme engine: basket ignition, breadth thrust, silent surge) | built, display only, marked untested | The one trait that raises hits without raising crashes: make it a scored input |
| Any type | Big-buyers family (delivery z, ticket size) | built | Raises hits and crashes equally when pooled; useful inside the near-high and in-motion cells in choppy markets |

Missing arsenal, in order of expected value: (1) a catalyst join (results dates, order wins, filings) to explain the quiet third and to separate news-backed ignitions from empty ones; (2) intraday confirmation for day one (first-hour behaviour), since the daily file cannot tell a held breakout from a fading one before the next open; (3) a per-type exit rule, since one stop width cannot fit a near-high stock and an in-motion stock.

## 13. Limits

- Price, volume and delivery only; no news, results or order data.
- One window of 340 sessions and one split in time. On the unseen sessions the choppy results are essentially one 21-session episode and the falling results one 22-session episode.
- Types and bin edges are my definitions; other cut-offs would move the numbers.
- Before costs and slippage. Stocks at their upper price limit are counted as buyable at the next open unless that session never left one price.
- Many statistics were read at once; the smaller effects are suggestive only. What survived the audit as description: movers are already-moving or far-off-high stocks, tightness does not help, tight stops fail, group ignition raises hits more than crashes. No return edge is established.

- Theme membership is tonight's map applied to the past.

## 14. Decisions for the owner

1. Do not build a "movers" lane yet. After the audit no cell has a return result that rests on more than one market episode. Show the types and their hit and crash rates on the DESK as description, without a buy list.
2. On the local machine, before anything else: re-run these scripts on the full history from 2010 (many rising, choppy and falling episodes), with costs, and with the announcements archive joined so each winner is labelled catalyst or no catalyst. That is the test that can confirm or kill the three surviving cells.
3. Drop the tightness points from the stalk score (it fails every test here); make group ignition a scored input (the one trait that raises hits more than crashes).
4. State on the DESK that the stalk list is a list of names likelier to trigger, not a list with a measured return edge.
5. No general day-one trigger.

## 15. Files

- `web/tools/winners_study.py` -> `design/data/winners_study.json` (sections 3 to 6)
- `web/tools/winners_polymorphic.py` -> `design/data/winners_polymorphic.json` (sections 7 to 9)
- `web/tools/winners_dayone.py` -> `design/data/winners_dayone.json` (section 10)
- `web/tools/stalk_core.py` (shared loader and scorer, with the corporate-action fix), `web/tools/stalk_hindcast.py` -> `design/data/stalk_hindcast.json` (the stalk list's own replay)
- `tools/research/chartink_quantum_replay.py` -> `design/data/chartink_quantum_replay.json`
- Run: `BHAV=<folder of NSE daily files> python web/tools/<script>.py`
