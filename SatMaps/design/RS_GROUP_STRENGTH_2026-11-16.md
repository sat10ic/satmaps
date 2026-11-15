# Stock strength and group strength: does a strong group add anything? (16 Nov 2026)

**Status: EXPLORATORY: this window has been looked at many times; cannot be tiered; no cell is an edge; only forward paper judges.** Registered before the run (`design/RS_GROUP_STRENGTH_PREREG_2026-11-16.md`). Signal evenings 2025-06-17..2026-09-02 (301); 271,519 liquid stock-evenings. Numbers: `design/data/rs_group_strength.json` and the earlier studies' JSON.

## The direct answer

**Did the studies consider a stock's own strength (RS)? Yes.** Study 1 tested strength rank 95+ (63 sessions): it beat a random stock by +0.28R a day (+0.20 to +0.37); its own result was -0.01R a day (LEAD, not edge). On Rs 1.5 lakh: +41.7% at the median of ten start dates (worst +20.0%, best +70.0%); from the first start +7.0% without its top five stocks. Its placebo (+1.72R a day) showed most of the excess is selection on past return.

**Did they consider thematic strength? Only one narrow kind.** Study 2 tested same-day sympathy: one theme peer exploding today gave 1.27x next-day odds, two or more 2.42x; the sympathy list did not beat chance (late 0.91x); 63.7% of stock-days had no theme. A group strong over weeks was never tested.

**What this adds.** Each stock gets an industry group (94.6% of liquid stock-evenings) and is compared with stocks of the **same own strength**. Read like for like (every evening in a cell), a strong group adds a little to big-move odds, only for stocks not already strong: any stock in a top-fifth group 1.07x (1.00 to 1.11), a weaker stock in a strong group 1.10x (1.02 to 1.17), the bottom half of a strong group 1.12x (1.01 to 1.21); a strong stock in a strong group 1.02x (0.94 to 1.07) is no better than a strong stock elsewhere. Read the same way, no cells earn R beyond same-strength stocks with a range clear of zero. The shuffle test (group labels shuffled among stocks of the same strength): strong-group big-move odds sits outside the shuffles (0.0% at or above it): small, real; strong stock in strong group sits inside the shuffles: nothing beyond stock strength; the reference-trade gain sits inside the shuffles: nothing beyond stock strength; the wide-trail gain sits outside the shuffles (0.0% at or above it): small, real.

**A warning about the registered verdicts.** The registered rule marks industry|SS_GN, industry|SN_GS, industry|LAGGARD_IN_LEADER, STOCK_STRONG as candidates for forward paper. A check added after seeing them shows why: they lean on stocks just added to the liquid list, whose big-move odds are 1.48x those of same-strength stocks (seasoned stocks 0.94x; even the plain cell SN_GN: 1.91x new, 0.90x seasoned). On every member evening their R beyond same-strength stocks loses its range; trust that reading. The independent audit traced this to how the cells were counted, not to group strength: a first entry is very often a stock that has just joined the list (45% of SN_GN first entries, 32% of SS_GN, against 10% of all stock-evenings), and such stocks are more volatile than the same-strength stocks they are compared with. With them removed from both sides, the plain cell SN_GN is 0.98x and a weaker stock in a strong group 1.27x (1.09 to 1.42). See "Stocks newly crossing the liquidity line" below.

## Ten points

1. A **group** is the stock's industry (59 in the 8 Nov map). It is **strong** when its other members' 60-session move is in the top fifth of groups; the stock never counts in its own group.
2. The map is tonight's, applied to the past; 1.1% of liquid stock-evenings are missing from it.
3. Each stock is compared with stocks of the **same own-strength decile** that evening. Above 1x = more big moves (explosions within 20 sessions) than they had.
4. Strong stocks: strong group 1.02x, elsewhere 0.98x. Weaker stocks: strong group 1.10x, elsewhere 0.96x.
5. Group strength persists weeks, not months: 55% of top-fifth industries are still there 20 sessions later, 25% after 60 (chance 20%).
6. 15% falls vs same strength: strong group 0.98x, weak group 1.10x.
7. Traded: a stock in a strong group earned +0.004R a trade beyond same-strength stocks on the reference recipe and +0.041R on the wide trail. The reference recipe loses money in 11 of 12 headline cells.
8. Shuffled group labels (200 times): real strong-group big-move odds 1.07x against a shuffled 0.98x to 1.02x (real, small); reference-trade gain +0.004R inside the shuffled -0.011 to +0.011R (nothing).
9. On Rs 1.5 lakh (median of ten start dates) the best group lane (SN_GS, REF) made +8.3% (worst start -3.2%); the stock-strength control on the wide trail +23.9% (worst +10.5%; from the first start +15.7%, -10.8% without its top five).
10. Nothing here is an edge; forward paper on new sessions decides.

## Coverage of group membership

| Level | Groups in map | Liquid stock-evenings with a label | With a group that counts (5+ liquid members) |
|---|---|---|---|
| industry | 59 | 98.9% | 94.6% |
| sector | 13 | 98.9% | 98.6% |
| sub-industry | 186 | 98.9% | 76.0% |
| theme | 11 | 31.3% | 31.3% |

Map of 2026-11-08; 11 stocks in two themes keep the first. First printed after 2025-06-30: 746 symbols (143 liquid; 4.9% of stock-evenings).

## The 2x2: stock strength by group strength (industry, first entries)

| Cell | First entries | Big move in 20 sessions | vs all stocks | vs same volatility | vs same strength (range) | q | 15% fall vs same strength | Late 40% | Rising / choppy / falling | Support |
|---|---|---|---|---|---|---|---|---|---|---|
| SS_GS strong stock, strong group | 935 | 11.55% | 1.42x | 1.00x | 1.17x (1.02 to 1.32) | 0.067 | 1.00x | 1.21x | 1.24x / 1.01x / 1.22x | none |
| SS_GN strong stock, other group | 1,545 | 11.46% | 1.52x | 1.05x | 1.29x (1.17 to 1.41) | 0.004 | 1.29x | 1.37x | 1.35x / 1.17x / 1.35x | candidate |
| SN_GS weaker stock, strong group | 1,764 | 9.75% | 1.22x | 1.15x | 1.37x (1.19 to 1.53) | 0.004 | 1.01x | 1.43x | 1.43x / 1.48x / 1.22x | candidate |
| SN_GN weaker stock, other group | 1,931 | 9.94% | 1.30x | 1.01x | 1.40x (1.21 to 1.53) | 0.004 | 1.44x | 1.38x | 1.42x / 1.53x / 1.25x | none |

| Cell | Recipe | Fills | Net R a trade | Net R a day (range) | Net % of entry | Beyond same strength, R a day (range) | Without top 5: beyond same strength | Median risk % |
|---|---|---|---|---|---|---|---|---|
| SS_GS | REF | 789 | -0.047 | -0.18 (-0.35 to +0.00) | -0.27 | -0.09 (-0.22 to +0.02) | -0.058 | 4.44 |
| SS_GS | WIDE | 589 | +0.155 | +0.01 (-0.13 to +0.18) | +1.67 | -0.02 (-0.10 to +0.06) | -0.006 | 8.60 |
| SS_GN | REF | 1,254 | -0.022 | +0.01 (-0.17 to +0.19) | +0.17 | +0.12 (+0.03 to +0.23) | +0.029 | 4.81 |
| SS_GN | WIDE | 987 | -0.074 | -0.08 (-0.19 to +0.04) | -0.33 | -0.07 (-0.14 to -0.00) | -0.124 | 8.36 |
| SN_GS | REF | 1,687 | -0.195 | -0.10 (-0.27 to +0.09) | -0.32 | +0.14 (+0.05 to +0.26) | +0.103 | 2.58 |
| SN_GS | WIDE | 617 | +0.006 | -0.13 (-0.26 to +0.04) | +0.33 | -0.05 (-0.17 to +0.10) | +0.020 | 7.03 |
| SN_GN | REF | 1,876 | -0.307 | -0.31 (-0.48 to -0.15) | -0.68 | -0.05 (-0.15 to +0.05) | -0.049 | 2.61 |
| SN_GN | WIDE | 548 | -0.090 | -0.15 (-0.26 to -0.03) | -0.55 | -0.05 (-0.13 to +0.03) | -0.081 | 7.74 |

REF = study 1's next-open trade; WIDE = ride-the-wave E1S3X4A0. Strong stock = rank 80+; strong group = top fifth. Candidate = meets the registered rule (see the warning).

## The other headline cells (industry level, first entries)

LEADER_IN_LEADER = rank 90+ and top two of a top-fifth group; LAGGARD_IN_LEADER = bottom half of a top-fifth group; LEADER_IN_LAGGARD = rank 90+ in a bottom-two-fifths group; GROUP_THRUST = group breadth up 25+ points in 10 sessions, stock near its 60-session high; RISING_STRENGTH = rank 60-90 rising 10+ points, top-two-fifths group. Exact rules: registration section 5.

| Cell | First entries | Big move vs same strength (range) | q | REF net R a trade | REF beyond same strength, R a day (range) | WIDE beyond same strength, R a day (range) | Rising / choppy / falling: big move vs same strength | Support |
|---|---|---|---|---|---|---|---|---|
| GROUP_STRONG | 1,872 | 1.33x (1.16 to 1.47) | 0.007 | -0.199 | +0.09 (-0.06 to +0.22) | -0.10 (-0.19 to -0.01) | 1.49x / 1.32x / 1.14x | none |
| GROUP_WEAK | 1,692 | 1.00x (0.83 to 1.25) | 0.601 | -0.352 | -0.01 (-0.15 to +0.11) | -0.04 (-0.14 to +0.08) | 1.04x / 0.83x / 1.25x | none |
| LEADER_IN_LEADER | 313 | 1.03x (0.78 to 1.20) | 0.395 | -0.184 | -0.17 (-0.41 to -0.02) | -0.04 (-0.27 to +0.17) | 1.11x / 0.74x / 1.25x | none |
| LAGGARD_IN_LEADER | 1,473 | 1.35x (1.15 to 1.49) | 0.014 | -0.183 | +0.15 (+0.05 to +0.26) | +0.01 (-0.11 to +0.10) | 1.50x / 1.18x / 1.31x | candidate |
| LEADER_IN_LAGGARD | 434 | 1.05x (0.90 to 1.28) | 0.507 | -0.165 | -0.08 (-0.22 to +0.05) | -0.23 (-0.39 to -0.07) | 1.16x / 0.83x / 1.21x | none |
| GROUP_THRUST | 2,520 | 1.04x (0.88 to 1.16) | 0.456 | -0.047 | -0.02 (-0.20 to +0.14) | +0.14 (+0.01 to +0.36) | 1.08x / 1.03x / 0.65x | none |
| RISING_STRENGTH | 1,590 | 1.13x (0.99 to 1.28) | 0.129 | -0.151 | +0.06 (-0.02 to +0.18) | +0.02 (-0.09 to +0.14) | 1.19x / 1.08x / 1.09x | none |
| STOCK_STRONG | 1,695 | 1.44x (1.29 to 1.60) | 0.004 | +0.016 | +0.08 (+0.01 to +0.18) | -0.05 (-0.12 to +0.02) | 1.41x / 1.39x / 1.63x | candidate |

## Side rows: big move vs same strength (q) at the other levels, first entries

| Cell | Sector | Sub-industry | Theme |
|---|---|---|---|
| SS_GS | 1.06x (0.36) | 1.17x (0.12) | 1.59x (0.02) |
| GROUP_STRONG | 1.21x (0.02) | 1.30x (0.02) | 1.49x (0.06) |
| GROUP_WEAK | 1.05x (0.53) | 0.94x (0.70) | 1.09x (0.39) |
| LEADER_IN_LEADER | 1.13x (0.17) | 0.86x (0.93) | 1.53x (0.06) |
| LAGGARD_IN_LEADER | 1.12x (0.12) | 1.31x (0.03) | 1.42x (0.12) |
| GROUP_THRUST | 1.10x (0.18) | 1.04x (0.36) | 1.15x (0.12) |
| RISING_STRENGTH | 1.02x (0.51) | 0.96x (0.74) | 1.41x (0.05) |

No side row meets the support rule; 7 of 21 pass the many-tests correction.

## Placebo: group labels shuffled among stocks of the same strength (200 shuffles, every member evening)

| Measure | Real | Shuffled 5th / 50th / 95th | Shuffles at or above real | Inside the middle 90%? |
|---|---|---|---|---|
| strong group: big-move odds against same-strength stocks | 1.07 | 0.98 / 1.00 / 1.02 | 0.0% | no |
| strong stock in strong group: big-move odds against same-strength stocks | 1.02 | 0.97 / 1.00 / 1.03 | 10.0% | yes: adds nothing measurable beyond stock strength |
| strong group: reference trade, R beyond same-strength stocks | 0.004 | -0.011 / 0.000 / 0.011 | 28.5% | yes: adds nothing measurable beyond stock strength |
| strong group: wide-trail trade, R beyond same-strength stocks | 0.041 | -0.013 / -0.001 / 0.014 | 0.0% | no |

## Added after registration: every member evening, and first entries by how long the stock has been liquid

| Cell | Member evenings | Big move vs same strength (range) | REF beyond same strength, R a day (range) | WIDE beyond, R a trade | First entries: seasoned / new to list |
|---|---|---|---|---|---|
| SS_GS | 17,626 | 1.02x (0.94 to 1.07) | -0.040 (-0.094 to +0.007) | +0.011 | 0.95x / 1.67x |
| SS_GN | 33,222 | 0.98x (0.94 to 1.02) | +0.001 (-0.023 to +0.024) | -0.045 | 0.94x / 1.93x |
| SN_GS | 35,723 | 1.10x (1.02 to 1.17) | +0.015 (-0.031 to +0.053) | +0.064 | 1.17x / 2.08x |
| SN_GN | 170,191 | 0.96x (0.95 to 0.98) | -0.006 (-0.015 to +0.004) | -0.012 | 0.90x / 1.91x |
| GROUP_STRONG | 53,349 | 1.07x (1.00 to 1.11) | -0.002 (-0.044 to +0.034) | +0.041 | 1.07x / 1.94x |
| GROUP_WEAK | 39,590 | 0.94x (0.89 to 1.01) | -0.007 (-0.045 to +0.035) | -0.043 | 0.90x / 1.35x |
| LEADER_IN_LEADER | 2,870 | 1.03x (0.85 to 1.18) | -0.031 (-0.140 to +0.070) | +0.037 | 0.96x / 1.23x |
| LAGGARD_IN_LEADER | 28,693 | 1.12x (1.01 to 1.21) | +0.026 (-0.021 to +0.066) | +0.081 | 1.16x / 2.04x |
| LEADER_IN_LAGGARD | 5,219 | 1.00x (0.86 to 1.16) | +0.085 (-0.012 to +0.186) | +0.101 | 0.78x / 1.70x |
| GROUP_THRUST | 14,574 | 0.93x (0.84 to 0.99) | +0.123 (-0.017 to +0.283) | +0.018 | 0.91x / 1.68x |
| RISING_STRENGTH | 14,563 | 0.96x (0.85 to 1.08) | -0.018 (-0.057 to +0.028) | +0.026 | 1.12x / 1.30x |
| STOCK_STRONG | 53,844 | 1.00x (1.00 to 1.00) | +0.000 (-0.000 to +0.000) | +0.000 | 1.12x / 1.90x |

Seasoned = liquid on each of the 20 evenings before (89.6% of stock-evenings). STOCK_STRONG is 1.00x by construction.

## Stocks newly crossing the liquidity line

**DESCRIPTIVE, NOT PRE-REGISTERED: measured by the audit after the study; no test, no verdict on an edge.** Measured by the independent audit (`tools/research/rs_group_audit.py`) to settle whether "a stock that has just joined the liquid list" is a measurement artefact or a sign. A stock joins the list when its 20-session median turnover reaches Rs 5 crore (and it has 63 sessions of prices), so it usually joins because it is already being traded hard.

| Stocks on the evening they are on the list | Stock-evenings (stocks) | Big move in 20 sessions | vs all stocks | vs same volatility (range) | vs same strength (range) | Median move, 20 sessions before | Median move, 20 sessions after | Normal day | REF net R a trade (without top 5) | WIDE net R a trade (without top 5) |
|---|---|---|---|---|---|---|---|---|---|---|
| Turnover crossed Rs 5 crore after 20 sessions below, first time ever, not a new listing | 251 (251) | 19.1% | 2.68x | 1.18x (0.87 to 1.45) | 2.14x (1.61 to 2.52) | +21.3% | -0.7% | 5.5% | -0.065 (-0.147) | -0.095 (-0.291) |
| Turnover crossed Rs 5 crore after 20 sessions below (any history) | 1,020 (615) | 16.6% | 2.13x | 1.25x (1.10 to 1.41) | 1.90x (1.64 to 2.13) | +11.2% | -0.6% | 4.7% | -0.072 (-0.100) | -0.029 (-0.102) |
| New listing reaching 63 sessions of prices | 2,383 (140) | 13.1% | 1.71x | 1.07x (0.88 to 1.24) | 1.45x (1.13 to 1.71) | +0.2% | -0.3% | 4.5% | -0.106 (-0.290) | +0.150 (-0.230) |
| Back on the list after dropping out | 25,535 (738) | 12.5% | 1.64x | 1.03x (0.98 to 1.09) | 1.48x (1.39 to 1.56) | +5.9% | -1.6% | 4.5% | -0.197 (-0.219) | -0.045 (-0.088) |
| Any stock in its first 20 evenings on the list | 7,806 (489) | 13.8% | 1.92x | 0.95x (0.85 to 1.02) | 1.55x (1.36 to 1.70) | +10.7% | -1.4% | 5.2% | -0.124 (-0.170) | -0.043 (-0.157) |
| On the list on each of the 20 evenings before | 243,350 (1,239) | 6.9% | 0.92x | 0.99x (0.98 to 1.00) | 0.94x (0.93 to 0.95) | -0.1% | -0.7% | 3.3% | -0.263 (-0.271) | -0.047 (-0.069) |

**Read.** Against all stocks or same-strength stocks, newly-liquid stocks have far more big moves. Against stocks of the **same normal daily range** most of that goes: what is left is 1.25x for turnover crossers of any history (range 1.10 to 1.41), 1.03x for stocks back on the list, 1.07x for new listings. The first-time turnover crossers had already risen +21.3% (median) in the 20 sessions before crossing, 49% with an explosion in that time (all liquid stocks: 9.5%), and then moved -0.7% in the next 20. Traded, every newly-liquid group loses money on both recipes, and more without its top five stocks. So it is a **measurement artefact** for this study (the first-entry rule over-samples these stocks and the same-strength control does not match their volatility), and **not a usable sign**: the run-up happened before the stock reached the list.

**The 2x2 again, first entries, with stocks newly on the list removed from the cell and from the control:**

| Cell | First entries | Of them newly on the list | Registered reading (all first entries vs every row) | Seasoned first entries vs seasoned rows (range) |
|---|---|---|---|---|
| SS_GS | 935 | 28.7% | 1.17x (1.02 to 1.32) | 1.04x (0.83 to 1.22) |
| SS_GN | 1,545 | 32.5% | 1.29x (1.17 to 1.41) | 1.04x (0.90 to 1.18) |
| SN_GS | 1,764 | 21.4% | 1.37x (1.19 to 1.53) | 1.27x (1.09 to 1.42) |
| SN_GN | 1,931 | 44.8% | 1.40x (1.21 to 1.53) | 0.98x (0.81 to 1.16) |
| GROUP_STRONG | 1,872 | 26.5% | 1.33x (1.16 to 1.47) | 1.15x (0.94 to 1.27) |
| LAGGARD_IN_LEADER | 1,473 | 20.0% | 1.35x (1.15 to 1.49) | 1.25x (1.05 to 1.38) |
| STOCK_STRONG | 1,695 | 37.2% | 1.44x (1.29 to 1.60) | 1.24x (1.04 to 1.43) |

Of all liquid stock-evenings, 10.4% are newly on the list.

**Earlier studies (report only; those studies are not changed).** Share of each pool's first entries made by stocks in their first 20 evenings on the list, and the headline numbers without them (each study's own event list, re-derived through the frozen cores; study 3 on its own loader). Threshold: material = a headline lift or rate moving by 10% or more of its value, or a net R per trade moving by 0.05R or more or changing sign.

| Study, pool | First entries | In first 20 liquid evenings | Big move in 20 sessions: rate, vs all, vs same volatility (with / without) | Net R a trade (with / without) | Material change |
|---|---|---|---|---|---|
| Combined factors, owner's combination | 207 | 24 (11.6%) | 20.3% / 17.5%; 2.56x / 2.19x; 1.37x / 1.26x | next open -0.132 / -0.168 (183 / 160 trades); buy-stop +0.034 / +0.036 (94 / 80 trades) | big-move odds vs all, big-move rate |
| Combined factors, C3R | 440 | 113 (25.7%) | 21.1% / 19.3%; 2.60x / 2.35x; 1.22x / 1.17x | next open -0.180 / -0.195 (390 / 293 trades); buy-stop -0.018 / +0.044 (166 / 116 trades) | buy-stop |
| Combined factors, insider purchase (PI) | 123 | 25 (20.3%) | 21.1% / 16.3%; 2.79x / 2.17x; 1.80x / 1.60x | next open +0.351 / +0.302 (92 / 73 trades); buy-stop +0.374 / +0.280 (47 / 32 trades) | big-move odds vs all, big-move odds vs same volatility, big-move rate, buy-stop |
| Ride the wave, C3R | 390 | 96 (24.6%) | winners (close +20%) 32.3% / 30.6%; fallers (close -15%) 32.6% / 30.6% | buy-stop, reference -0.018 / +0.044 (166 / 116 trades); buy-stop, wide trail +0.180 / +0.240 (179 / 127 trades) | buy-stop, reference, buy-stop, wide trail |
| Ride the wave, owner's combination | 195 | 22 (11.3%) | winners (close +20%) 26.8% / 26.2%; fallers (close -15%) 33.0% / 31.4% | buy-stop, reference +0.034 / +0.036 (94 / 80 trades); buy-stop, wide trail +0.346 / +0.343 (103 / 89 trades) | none |

Material changes in: Combined factors, owner's combination; Combined factors, C3R; Combined factors, insider purchase (PI); Ride the wave, C3R. The insider-purchase pool is the one where the newly-liquid entries carried the result: without them its buy-stop R falls from +0.374 to +0.280 a trade (-0.222 without its top five; with them +0.049) and its big-move odds against same-volatility stocks from 1.80x to 1.60x: that needs a note on the combined-factors report and on the findings on screen. Where removing them raises R (Ride the wave, C3R, Combined factors, C3R), the newly-liquid entries were losers. The big-move odds against all stocks fall in every study-3 pool without them.

## The account: Rs 1,50,000 at 1% risk

| Lane | Recipe | Ten starts: median (worst / best) | Worst drawdown over the starts | Starts beating holding every stock | From the first start (2025-06-17): return, drawdown, trades | Without top 3 / 5 / 10 (first start) | Random runs ending lower |
|---|---|---|---|---|---|---|---|
| LAGGARD_IN_LEADER | REF | **+6.3%** (-6.8 / +13.1%) | -30.1% | 6 of 10 | -5.7%, -30.1%, 234 | -21.8 / -24.6 / -34.6% | 86.0% |
| LAGGARD_IN_LEADER | WIDE | **-12.1%** (-17.5 / -6.0%) | -22.0% | 0 of 10 | -17.5%, -21.9%, 125 | -35.8 / -40.6 / -37.6% | 29.0% |
| SN_GS | REF | **+8.3%** (-3.2 / +13.2%) | -24.4% | 7 of 10 | +0.1%, -21.6%, 235 | -16.9 / -18.9 / -32.2% | 94.5% |
| SN_GS | WIDE | **-22.9%** (-30.9 / -16.9%) | -34.2% | 0 of 10 | -30.9%, -34.2%, 136 | -34.7 / -29.8 / -29.5% | 5.5% |
| STOCK_STRONG | REF | **+3.2%** (-12.5 / +19.4%) | -23.2% | 5 of 10 | -1.2%, -16.9%, 127 | -3.8 / -6.8 / -15.1% | 93.0% |
| STOCK_STRONG | WIDE | **+23.9%** (+10.5 / +30.9%) | -18.4% | 10 of 10 | +15.7%, -17.9%, 130 | -4.2 / -10.8 / -24.5% | 95.0% |

Holding every liquid stock from 2025-06-17: +6.9%. Random picks, 5th / 50th / 95th: REF -37.3 / -20.1 / +0.6%; WIDE -31.4 / -11.3 / +14.2%. Ranked in advance: LAGGARD_IN_LEADER, SN_GS, SS_GN. 6 open at most, 0.20% cost a side.

## Sensitivity: symbols first printed after June 2025 removed

Big move vs same strength, first entries, with / without them: SS_GS 1.17x / 1.06x; SN_GS 1.37x / 1.34x; GROUP_STRONG 1.33x / 1.28x; LAGGARD_IN_LEADER 1.35x / 1.25x; STOCK_STRONG 1.44x / 1.38x. REF beyond same strength, R a day: SS_GS -0.09 / -0.15; SN_GS +0.14 / +0.11; GROUP_STRONG +0.09 / +0.06; LAGGARD_IN_LEADER +0.15 / +0.15.

## Description (no test)

Evenings with a top-fifth industry that is up over 60 sessions with half its members above the 50-day average: rising 113 of 113; choppy 114 of 114; falling 71 of 74.

**2026-11-13 (choppy market; 40 industries count).** Description only, not picks.

| | Industry | 60-session move | Above 50-day average | Breadth change, 10 sessions |
|---|---|---|---|---|
| strongest | Entertainment | +12.4% | 75% | +12 |
| strongest | Pharmaceuticals & Biotechnology | +8.1% | 62% | +31 |
| strongest | Industrial Manufacturing | +7.5% | 39% | +23 |
| strongest | Capital Markets | +6.9% | 83% | +65 |
| strongest | Telecom - Services | +6.4% | 80% | +60 |
| weakest | Minerals & Mining | -17.0% | 0% | -17 |
| weakest | Non - Ferrous Metals | -9.6% | 29% | +29 |
| weakest | Oil | -8.7% | 12% | +12 |
| weakest | Fertilizers & Agrochemicals | -8.5% | 43% | +23 |
| weakest | Electrical Equipment | -8.1% | 38% | +31 |

| Cell tonight | Count | First names (strongest first) |
|---|---|---|
| SS_GS | 59 | SPECTRUM, SHUKRAPHAR ... |
| SS_GN | 136 | TBZ, BODALCHEM ... |
| SN_GS | 155 | JUBLPHARMA, KPL ... |
| SN_GN | 576 | ANTELOPUS, PRINCEPIPE ... |
| GROUP_STRONG | 214 | SPECTRUM, SHUKRAPHAR ... |
| GROUP_WEAK | 131 | PARAGMILK, MARSONS ... |
| LEADER_IN_LEADER | 8 | SPECTRUM, SHUKRAPHAR ... |
| LAGGARD_IN_LEADER | 125 | NAZARA, FDC ... |
| LEADER_IN_LAGGARD | 23 | BODALCHEM, BHAGERIA ... |
| GROUP_THRUST | 274 | SHUKRAPHAR, SSWL ... |
| RISING_STRENGTH | 68 | INDHOTEL, EMCURE ... |
| STOCK_STRONG | 203 | TBZ, BODALCHEM ... |

## Registration, checks and limits

- md5 `6932ef44f65fec94dba754aa59456841`, saved 2026-11-15T13:09:10Z, run started 2026-11-15T13:19:09Z. Changed after registration: one diagnostic added after seeing results (marked); registered rules and numbers unchanged.
- The cloud container's clock runs one day behind the date in the file names (16 Nov 2026), so the saved and start times read 15 Nov; the order (registration first) is what counts.
- Reference walk = `asym_core.simulate` (888 trades, difference 9e-16R).
- Independent audit (`tools/research/rs_group_audit.py`, own code): every registered number above recomputed. Two small deviations, neither moving a figure in this report: GROUP_THRUST's breadth 10 sessions earlier counts only members with a 60-session return (registered words: every other liquid member), 14,574 against 14,586 member evenings and the same first entries; and the shared universe's fund screen (frozen `asym_core`) reads the whole store, so a store cut at an evening changes up to 2 liquid stocks that evening (cut-store test on 3 evenings; with the universe held fixed the group figures and cells are identical).
- Limits: one window after many looks; tonight's map; 63-session strength selects on past return, which this study cannot clear.

Code: `web/tools/group_core.py`, `tools/research/rs_group_strength.py`, `tools/research/rs_group_report.py`.
