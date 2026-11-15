# Ride the wave: entries, stops and exits inside the volatile pools (14 Nov 2026)

Attribution-ID: attr-satmaps-cloud-ride-the-wave-20261114-072

Owner's question: "Can't we plan our entry and exit in a smart way to ride the moves and exit with lower loss/risk? ... For asymmetric gains we can't we over safe, right?" Every number is read from `design/data/ride_the_wave.json` (`tools/research/ride_the_wave.py`, rules `web/tools/wave_core.py`). **EXPLORATORY:** this window (2024-12-11..2026-11-13 (476 sessions)) has been mined many times; nothing is tiered, no recipe is an edge, only forward paper can judge. Registration: `design/RIDE_THE_WAVE_PREREG_2026-11-14.md`, md5 b489fdef9e38c40eb0f8989e05996fcd, written 2026-11-14T10:01:05Z, run started 2026-11-14T10:08:33Z.

## The answer in plain words

1. **Two words first.** R is the amount a trade risks: the distance from the entry to its first stop (+2R = made twice what it risked; -1R = stopped as planned). A normal day is the stock's average daily high-to-low range over 20 sessions.
2. **The crashes mostly come first, not after a run.** Of the 390 history-of-big-moves (C3R) entries, 127 later closed 15%+ below the entry; only 15.0% of those had first traded 10% above the entry (intraday high, before that close) and 2.4% 20% above (owner's combination: 18.8% and 3.1% of 64). So most big falls were trades that never worked: the entry and the first stop decide them, not the trailing exit.
3. **The runs rarely dip deep first, and most falls are slides, not gaps.** Of the 126 C3R entries that closed 20%+ up, 16.7% had first traded 10% under the entry and 6.3% 15% under (intraday low, before the +20% close; owner's combination 15.4% and 5.8%), while 57.4% of all C3R entries traded 10% under the entry at some point in 40 sessions. A stop near -10% would have cut only those few winners. 83.5% of the C3R 15% falls had no 5% gap-down before the 15% close (open against the previous close): they slid, so a stop can act on them; 16.5% had such a gap, which a stop cannot fully escape.
4. **The pullback a rider must sit through: about 9-16% on closes.** The 85 C3R entries whose high reached 30%+ above the entry pulled back, before their peak, by a median -9.4% on closes (-1.50 normal days) and one in ten by -16.2% (-2.71 normal days); measured from the intraday low the median is -14.4% (-2.41 normal days). A close-based trail of 1.50 normal days would have stopped half of them before the peak; one of 3 normal days (wider than the 1-in-10 pullback) kept at least nine in ten.
5. **Patience: many winners start slowly, so a time stop cuts winners too.** 42.9% of the eventual C3R 20% winners were still under +3% at the close of the 5th session (entry day counted) and 33.3% at the 10th (all entries: 67.7% and 65.4%). The median first close at +20% came 17 sessions after the entry day. A time stop cuts the dead trades and also that share of the winners.
6. **Managing the trade changed the result, but nothing passed the bar.** For C3R the reference recipe (buy-stop at the 20-session high, stop at the 5-session low, sell half at +3R and trail) made +0.23% of the entry per trade (-0.018R); the best-ranked cell (E1S3X4A1, best of 576 in sample) made +2.35% (+0.187R) on 179 fills, but -0.79% without its five best stocks. For the owner's combination: reference +1.55%, best-ranked (E3S1X3A1, best of 576 in sample) +9.69% on 59 fills (+1.08% without its top five), but its margin over same-volatility stocks on the same recipe, +6.55 (-0.76 to +10.15)% a day, is not clear of zero. Both best cells use the add-on (A1): their R stays per first lot and the planned risk after the add is still 1R, but the % of entry is per first lot while up to about twice that capital is at work, so it flatters A1 cells against A0 cells in % terms.
7. **Many recipes, so luck is expected.** 96 recipes on 6 pools = 576 cells; after the correction for testing many cells (BH, q 0.10 or less) 0 survive, and 0 meets the registered support rule. A wider trail (3 normal days under the highest close, X3 / X4) is in the top three of 6 of 6 pools: a candidate for forward paper, not a finding. No cell is an edge.
8. **"We cannot be over-safe": bigger risk per trade scales the average and the drawdown; it never creates an edge.** C3R reference on Rs 1.5 lakh, median of ten start dates at 0.5% / 1% / 2% risk a trade: +6.0% / +12.2% / +28.3% (worst start +2.1% / +4.3% / +5.0%, best +8.3% / +18.2% / +37.0%), deepest drop: median over the ten starts -3.4% / -7.1% / -11.6%, worst start -6.9% / -13.7% / -18.5%. The owner's combination reference: median +1.5% / +1.8% / +13.7% (worst -3.7% / -8.2% / -3.6%, best +6.9% / +12.3% / +24.3%), worst-start drop -7.8% / -15.7% / -23.4%, and on the first start net R per trade below zero at every size (-0.141 / -0.140 / -0.119): a bigger bet on a negative average only deepens the drop.
9. **Being "safe" is the size, not a tight stop.** Tight stops lose (studies 1 and 3) and a wider stop only renames R, so recipes are compared in % of the entry. No stop for the first 3 sessions (S3) gave a worst single loss of -1.41R in C3R's best cell: the gap risk is real. Asymmetry comes from a few big runs paying for many small losses, at a size whose drawdown you can sit through.
10. **What to do with this.** Do not trade any of these recipes for money. The top cells of C3R and the owner's combination, beside the reference, are fair forward paper lanes; their account results depend heavily on a few stocks and on which trades got a slot (C3R's reference account, first start at 1%, took 55 of 166 fills and made +0.225R a trade against -0.018R over all fills).

## Part 1: the map of the wave (next-open entry, 40 sessions)

Unit: a first entry bought at the next open (signals in brackets where a next open could not be filled). Winners = a CLOSE 20%+ above the entry, fallers = a CLOSE 15%+ below, big winners = an intraday HIGH 30%+ above. "First -10%" = the intraday LOW reached 10% under the entry before the winning close; "first +10%" = the intraday HIGH reached 10% above before the falling close (never on the same session). Pullback = deepest close-to-highest-close drop before the peak (the intraday-low version is in the JSON). "After 5 sessions" = the close of the 5th session, the entry day counted. Gap-down = an open 5%+ under the previous close, on any session up to the 15% close.

| Pool | Entries (signals) | Winners | of them first -10% / -15% (low) | Fallers | of them first +10% / +20% (high) | Big winners | pullback median / 1 in 10 (normal days) | Winners under +3% after 5 / 10 sessions | Falls with a 5% gap-down |
|---|---|---|---|---|---|---|---|---|---|
| C3R | 390 | 126 (32.3%) | 16.7% / 6.3% | 127 (32.6%) | 15.0% / 2.4% | 85 | -9.4% / -16.2% (-1.50 / -2.71) | 42.9% / 33.3% | 16.5% |
| OWNER_COMBO | 194 (195) | 52 (26.8%) | 15.4% / 5.8% | 64 (33.0%) | 18.8% / 3.1% | 41 | -9.2% / -13.8% (-1.37 / -2.30) | 46.2% / 28.8% | 17.2% |
| MOTION_20 | 401 (403) | 128 (31.9%) | 15.6% / 3.9% | 124 (30.9%) | 21.0% / 4.8% | 91 | -8.4% / -15.6% (-1.41 / -2.65) | 32.8% / 26.6% | 10.5% |
| DAY_TWO | 784 (785) | 202 (25.8%) | 12.4% / 5.0% | 257 (32.8%) | 14.0% / 3.5% | 149 | -8.2% / -15.0% (-1.70 / -2.80) | 35.6% / 27.7% | 15.6% |
| JUST_EXPLODED | 808 (809) | 235 (29.1%) | 12.3% / 2.6% | 256 (31.7%) | 16.4% / 3.5% | 163 | -7.8% / -15.2% (-1.35 / -2.53) | 32.8% / 24.3% | 17.2% |
| ALL_VOLATILE | 1320 (1322) | 354 (26.8%) | 18.9% / 6.8% | 445 (33.7%) | 13.0% / 3.4% | 257 | -8.6% / -14.9% (-1.62 / -2.68) | 44.1% / 32.2% | 17.3% |

Best gain and worst loss over 40 sessions, C3R, deciles 10..90 in % of the entry (chart series in the JSON for every pool):

| Series | p10 | p20 | p30 | p40 | p50 | p60 | p70 | p80 | p90 |
|---|---|---|---|---|---|---|---|---|---|
| best gain, ended up (n 199) | 11.0 | 15.9 | 18.5 | 23.6 | 26.9 | 30.4 | 34.2 | 43.7 | 59.8 |
| best gain, ended down (n 191) | 1.2 | 2.3 | 3.2 | 4.6 | 6.1 | 8.3 | 10.6 | 12.9 | 18.0 |
| worst loss, ended up (n 199) | -15.8 | -11.2 | -9.6 | -8.4 | -7.0 | -5.5 | -4.3 | -3.0 | -1.8 |
| worst loss, ended down (n 191) | -29.2 | -26.5 | -22.4 | -20.3 | -18.1 | -16.4 | -14.2 | -12.0 | -9.6 |

By market state on the signal evening (fewer than 30 entries: too few):

| Pool | State | Entries | Winners first -10% | Fallers first +10% | Big-winner pullback median |
|---|---|---|---|---|---|
| C3R | rising | 170 | 16.9% of 59 | 19.5% of 41 | -9.0% |
| C3R | choppy | 157 | 18.2% of 44 | 6.8% of 59 | too few |
| C3R | falling | 63 | 13.0% of 23 | 25.9% of 27 | too few |
| OWNER_COMBO | rising | 107 | 20.0% of 35 | 17.2% of 29 | too few |
| OWNER_COMBO | choppy | 63 | 10.0% of 10 | 16.0% of 25 | too few |
| OWNER_COMBO | falling | 24 | too few | too few | too few |

## Part 2: the grid

Recipe code = entry + stop + exit + add-on. E1 buy-stop at the 20-session high + 0.1% (10 sessions); E2 next open; E3 after a 5%+ up close on 1.5x median volume within 10 sessions, next open; E4 first close within 1 normal day of the 10-session average while the 20-session average rises (10 sessions), next open. S1 lowest low of the 5 sessions before the fill (0.5-2.5 normal days); S2 2 normal days under the entry; S3 no stop for 3 sessions, then 2 normal days under the entry. X1 HALF3_TRAIL: half at +3R, rest trailed under the 5-session low once a close is +2R; X2 close under the 10-session low, out next open; X3 close 3 normal days under the highest close, out next open; X4 X3 plus out next open if not up 3% after 7 sessions. A0 no add; A1 one add at +1.5R on a new 10-session high, stop to the first entry. Cost 0.40% round trip; 40 sessions; buy-stops on the pessimistic fill-day bound (optimistic in brackets). Ranges: 90% block-bootstrap over signal evenings. Excess: against the same recipe on same-volatility stocks that evening. Top-5 share: the five best stocks' share of the summed gross gain (over 100%: the rest lost in total; n/a: no total gain). Fills are out of the pool's first signals (C3R 390, OWNER_COMBO 195, MOTION_20 403, DAY_TWO 785, JUST_EXPLODED 809, ALL_VOLATILE 1322). Add-on cells (A1): R and % are per first lot; after the add the planned risk is still 1R (the first lot's stop moves to its entry), so R compares fairly with A0 cells, while % of entry is on the first lot although up to about twice that capital is at work. On a buy-stop fill bar that opened at or under the stop the trade is sold at that open (study 3's convention, harsher than the true worst case). Shown: the two best-ranked (best of 576 in sample, not edges), the reference and the worst per pool; all 576 cells in the JSON.

| Pool | Cell | Fills | Net % per trade | Net % per day (range) | Net R per trade | Excess % per day (range) | Top-5 share | Without top 5, % per trade | Worst loss R | q |
|---|---|---|---|---|---|---|---|---|---|---|
| C3R | E1S3X4A1 | 179 | +2.35 (+2.35) | +2.54 (+0.02 to +6.81) | +0.187 | +2.25 (+0.00 to +5.50) | 111% | -0.79 | -1.41 | 1.00 |
| C3R | E1S3X4A0 | 179 | +2.19 (+2.19) | +2.53 (+0.18 to +6.28) | +0.180 | +2.26 (+0.26 to +5.04) | 88% | -0.09 | -1.41 | 1.00 |
| C3R | E1S1X1A0 (ref) | 166 | +0.23 (+0.30) | +0.22 (-2.22 to +4.22) | -0.018 | +0.63 (-1.79 to +3.44) | 217% | -1.16 | -1.61 | 1.00 |
| C3R | E1S1X3A1 | 166 | -1.24 (-1.23) | -0.97 (-3.97 to +3.50) | -0.149 | -1.35 (-5.40 to +2.77) | n/a | -4.24 | -1.61 | 1.00 |
| OWNER_COMBO | E3S1X3A1 | 59 | +9.69 | +9.80 (+1.87 to +17.50) | +0.755 | +6.55 (-0.76 to +10.15) | 86% | +1.08 | -1.03 | 1.00 |
| OWNER_COMBO | E3S1X2A1 | 59 | +9.13 | +9.21 (+1.98 to +16.16) | +0.705 | +6.91 (+0.15 to +10.79) | 91% | +0.46 | -1.02 | 1.00 |
| OWNER_COMBO | E1S1X1A0 (ref) | 94 | +1.55 (+1.55) | +1.21 (-2.35 to +8.05) | +0.034 | +1.77 (-1.12 to +6.84) | 135% | -1.13 | -1.33 | 1.00 |
| OWNER_COMBO | E1S2X1A0 | 103 | +0.80 (+0.80) | -0.28 (-3.44 to +4.90) | +0.012 | +0.73 (-1.57 to +4.01) | 198% | -1.66 | -1.34 | 1.00 |
| MOTION_20 | E1S1X4A1 | 269 | +2.98 (+2.99) | +2.32 (+0.23 to +5.53) | +0.112 | +1.88 (+0.31 to +3.82) | 86% | +0.05 | -1.61 | 1.00 |
| MOTION_20 | E1S1X4A0 | 269 | +2.92 (+2.93) | +2.21 (+0.42 to +4.95) | +0.148 | +1.86 (+0.59 to +3.43) | 77% | +0.39 | -1.61 | 1.00 |
| MOTION_20 | E1S1X1A0 (ref) | 269 | +2.17 (+2.21) | +1.64 (-0.29 to +4.96) | +0.083 | +1.66 (-0.47 to +4.12) | 73% | +0.33 | -1.61 | 1.00 |
| MOTION_20 | E3S1X2A0 | 92 | -3.78 | -3.54 (-5.59 to -0.40) | -0.402 | -2.66 (-4.58 to -0.97) | n/a | -6.36 | -1.16 | 1.00 |
| DAY_TWO | E4S3X4A1 | 660 | +0.69 | +0.56 (-1.18 to +3.00) | +0.051 | +0.62 (-0.74 to +2.44) | 92% | -0.36 | -1.51 | 1.00 |
| DAY_TWO | E4S3X3A1 | 660 | +0.36 | +0.56 (-1.92 to +3.07) | +0.044 | +0.85 (-0.86 to +2.26) | 123% | -0.67 | -1.51 | 1.00 |
| DAY_TWO | E1S1X1A0 (ref) | 490 | +0.83 (+0.83) | +0.22 (-1.64 to +2.73) | -0.007 | +0.65 (-0.27 to +1.76) | 83% | -0.18 | -1.92 | 1.00 |
| DAY_TWO | E3S1X3A1 | 155 | -0.35 | -2.73 (-4.84 to +0.49) | +0.049 | -2.46 (-4.94 to -0.18) | 1963% | -2.78 | -1.22 | 1.00 |
| JUST_EXPLODED | E2S1X4A1 | 262 | +3.74 | +2.99 (-0.16 to +6.27) | +0.290 | +2.51 (+0.10 to +4.96) | 51% | +1.68 | -1.31 | 1.00 |
| JUST_EXPLODED | E2S1X4A0 | 262 | +3.83 | +2.56 (-0.30 to +5.62) | +0.298 | +2.05 (+0.16 to +4.07) | 39% | +2.26 | -1.31 | 1.00 |
| JUST_EXPLODED | E1S1X1A0 (ref) | 365 | +0.12 (+0.12) | -1.07 (-3.56 to +2.08) | -0.071 | -0.95 (-2.71 to +1.19) | 186% | -0.86 | -1.61 | 1.00 |
| JUST_EXPLODED | E3S2X3A1 | 355 | +0.70 | -2.17 (-4.82 to +1.73) | +0.018 | -2.95 (-4.69 to -1.15) | 154% | -1.14 | -1.52 | 1.00 |
| ALL_VOLATILE | E2S1X3A1 | 1007 | +0.84 | +0.84 (-0.74 to +2.90) | -0.046 | +0.90 (-0.14 to +2.20) | 51% | +0.19 | -2.65 | 1.00 |
| ALL_VOLATILE | E2S1X4A1 | 1007 | +0.99 | +0.66 (-0.70 to +2.30) | +0.011 | +0.62 (-0.30 to +1.61) | 46% | +0.33 | -2.65 | 1.00 |
| ALL_VOLATILE | E1S1X1A0 (ref) | 491 | -0.34 (-0.31) | -1.11 (-2.92 to +1.21) | -0.059 | -0.45 (-1.90 to +1.01) | 802% | -0.84 | -1.61 | 1.00 |
| ALL_VOLATILE | E1S1X1A1 | 491 | -0.93 (-0.91) | -1.74 (-3.55 to +0.56) | -0.117 | -0.89 (-2.56 to +0.67) | n/a | -1.51 | -1.61 | 1.00 |

Cells surviving the many-tests correction (q 0.10 or less): 0 of 576. Cells meeting the registered support rule: 0. Early / late and market-state splits of every cell are in the JSON.

## Part 3: the account (Rs 1,50,000, at most 6 positions, 25% cap)

Rules: Rs 1,50,000; risk 0.5 / 1 / 2% of previous-close equity; <= 6 open; position <= 25% of equity; whole shares; no leverage; 0.20% per side; entries on the fill session in strength order; pessimistic bound; marked at the store's last close. Ten staggered starts (2025-10-15 .. 2026-05-07); random = 200 runs of the same recipe on random universe stocks. Headline = the MEDIAN of the ten start dates, with the worst and best start beside it; the columns marked 'first start' are the single run from 2025-10-15.

| Pool | Cell | Return, median of ten starts (worst to best), at 0.5% / 1% / 2% risk | Max drop, median over the ten starts (worst start), at 0.5% / 1% / 2% | First start: return at 0.5% / 1% / 2% | First start: net R per trade at 0.5% / 1% / 2% | First start at 1%: trades (fills offered) | Longest losing run | First start at 1%: without top 3 / 5 / 10 stocks | First start at 1%: random runs it beat |
|---|---|---|---|---|---|---|---|---|---|
| C3R | E1S1X1A0 (ref) | +6.0% (+2.1 to +8.3) / +12.2% (+4.3 to +18.2) / +28.3% (+5.0 to +37.0) | -3.4% (-6.9) / -7.1% (-13.7) / -11.6% (-18.5) | +6.0% / +12.1% / +27.2% | +0.221 / +0.225 / +0.248 | 55 (166) | 6 | +6.5 / +0.6 / -6.1% | 91.5% |
| C3R | E1S3X4A1 | +20.7% (+12.9 to +22.7) / +44.5% (+31.7 to +49.0) / +53.2% (+30.1 to +95.5) | -4.3% (-6.5) / -8.6% (-13.5) / -11.6% (-21.8) | +17.9% / +35.8% / +30.1% | +0.585 / +0.575 / +0.217 | 62 (179) | 9 | +5.8 / -4.0 / -10.5% | 99.5% |
| C3R | E1S3X4A0 | +15.8% (+9.6 to +17.2) / +33.6% (+23.8 to +37.4) / +71.4% (+51.1 to +78.8) | -3.2% (-6.3) / -6.5% (-13.1) / -11.4% (-20.9) | +13.5% / +28.1% / +57.0% | +0.440 / +0.440 / +0.440 | 62 (179) | 7 | +4.9 / -3.2 / -8.4% | 99.5% |
| C3R | E1S2X4A1 | +18.4% (+13.0 to +25.3) / +37.7% (+28.8 to +56.6) / +56.3% (+26.6 to +96.4) | -4.6% (-8.6) / -8.6% (-17.9) / -11.1% (-27.5) | +15.4% / +29.5% / +27.4% | +0.493 / +0.480 / +0.304 | 62 (179) | 10 | +2.9 / -1.7 / -20.6% | 99.5% |
| OWNER_COMBO | E1S1X1A0 (ref) | +1.5% (-3.7 to +6.9) / +1.8% (-8.2 to +12.3) / +13.7% (-3.6 to +24.3) | -3.5% (-7.8) / -7.1% (-15.7) / -11.1% (-23.4) | -3.7% / -8.2% / -3.6% | -0.141 / -0.140 / -0.119 | 50 (94) | 14 | -14.9 / -14.4 / -15.2% | 42.0% |
| OWNER_COMBO | E3S1X3A1 | +9.0% (+3.2 to +11.9) / +18.0% (+6.0 to +26.0) / +30.3% (+11.7 to +39.9) | -4.5% (-4.7) / -8.8% (-9.6) / -14.7% (-16.2) | +9.1% / +18.1% / +30.3% | +0.524 / +0.538 / +0.397 | 37 (59) | 5 | +6.3 / -9.8 / -2.1% | 90.0% |
| OWNER_COMBO | E3S1X2A1 | +15.3% (+5.0 to +18.3) / +33.8% (+10.1 to +40.7) / +36.0% (+9.4 to +47.8) | -3.7% (-6.3) / -7.3% (-12.5) / -12.1% (-16.6) | +15.2% / +33.5% / +34.3% | +0.819 / +0.843 / +0.524 | 38 (59) | 7 | -1.0 / -5.8 / -18.3% | 97.0% |
| OWNER_COMBO | E3S1X4A1 | +14.5% (+7.8 to +17.8) / +34.2% (+15.6 to +42.3) / +46.4% (+19.6 to +59.8) | -3.7% (-4.3) / -7.1% (-8.8) / -10.7% (-14.8) | +14.6% / +34.4% / +44.5% | +0.733 / +0.773 / +0.567 | 43 (59) | 9 | -0.9 / -2.7 / -11.9% | 96.5% |

Holding every universe stock equal-weight from the same ten starts: +1.9% to +20.5% (first start +3.7%, drop -19.1%). Removing a stock, or changing the risk, changes which later trades get a slot (the 25% cap and cash also cut positions and adds at 2%), so results need not move in order.

## Limits

- One window of 2025-10-15..2026-09-02 (218) signal evenings, already mined by three studies: every result is exploratory and every account return is a path through one window (ten start dates shown). Concentration is high everywhere: see the top-5 column beside each return.
- A buy-stop's fill day cannot be ordered from daily bars: pessimistic bound headline. Gaps through a stop fill at the open (worst-loss column).
- Loader: chain_fix_rerun.load_panel_chainfix (reproduction: stalk_core.load_panel). Reproduction of study 3 before reading: C3R 166 fills -0.0179R (study 3: 166, -0.018); OWNER_COMBO 94 fills +0.0337R (study 3: 94, +0.034).
- No intraday bars, results content or 2010 store here. The random control is always fully invested; the pool lanes often are not.

## Correction, 16 Nov 2026: newly-liquid entries

Added 16 Nov 2026 from `design/data/rs_group_audit_extra.json` (`tools/research/rs_group_audit.py`, the independent audit of the stock-strength / group-strength study; DESCRIPTIVE, NOT PRE-REGISTERED: measured by the audit after the study; no test, no verdict on an edge). Every entry here is a first entry, and a stock that has just joined the liquid list is very often one: newly liquid = fewer than 20 evenings in the liquid list before evening t (the contamination test's definition). Such stocks have usually already run (first-time turnover crossers: median +21.3% in the 20 sessions before, -0.7% in the 20 after; 49% with an explosion in the 20 before, against 9.5% of all liquid stock-evenings). The audit re-derived this study's first entries through the frozen cores and recomputed the headline numbers without them (pessimistic bound, as in Part 2).

| Pool | First entries | Newly liquid | Winners, close +20% (with / without) | Fallers, close -15% (with / without) | Reference E1S1X1A0: fills, net R / trade (with / without) | Without top 5 (with / without) | Wide trail E1S3X4A0: fills, net R / trade (with / without) | Without top 5 (with / without) | Material change (the audit's rule) |
|---|---|---|---|---|---|---|---|---|---|
| C3R | 390 | 96 (24.6%) | 32.3% / 30.6% | 32.6% / 30.6% | 166, -0.018 / 116, +0.045 | -0.114 / -0.096 | 179, +0.180 / 127, +0.240 | -0.003 / +0.003 | E1S1X1A0, E1S3X4A0 |
| OWNER_COMBO | 195 | 22 (11.3%) | 26.8% / 26.2% | 33.0% / 31.4% | 94, +0.034 / 80, +0.036 | -0.162 / -0.195 | 103, +0.346 / 89, +0.343 | +0.054 / +0.018 | none |

The audit's rule for a material change: a headline lift or rate moving by 10% or more of its value, or a net R per trade moving by 0.05R or more or changing sign.

In plain words: for the history of big moves (C3R) the results improve slightly without its 96 newly-liquid entries, which were losers: the reference recipe goes from -0.018R to +0.045R a trade and the wide trail from +0.180R to +0.240R, still resting on its five best stocks (+0.003R without them). The owner's combination barely moves (22 newly-liquid entries; wide trail +0.346R to +0.343R). Nothing here becomes an edge; the forward paper lanes read on new sessions, and `design/PAPER_READ_COHORTS_PREREG_2026-11-16.md` adds a seasoned-cohort read beside each lane's registered read.

The original numbers above remain as audited; none was changed by this correction.

