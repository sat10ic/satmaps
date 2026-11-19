# Daily patterns: noticed every evening, each with a measured confidence (pre-registration, 19 Nov 2026)

Attribution-ID: attr-satmaps-cloud-daily-patterns-20261119-139

Owner, 19 Nov 2026: "I need you to still check the daily data to notice short term patterns, trends forming (accumulation, liquidity etc) and be confident about it..."

Written before any run. Main session alone; no independent auditor. Shared definitions `web/tools/patterns_core.py`; study `tools/research/daily_patterns.py` -> `design/data/daily_patterns.json`, `design/DAILY_PATTERNS_2026-11-19.md`; nightly list `web/tools/build_patterns_tonight.py` -> `web/public/data/patterns_tonight.json`.

## What this is, and is not

A noticing layer: seven fixed patterns in the daily file, looked for every evening. Confidence is not a tone of voice: each pattern carries a grade earned on 2011-2026 prices, by the rule below. It measures what prices did after the pattern, close to close, with no cost and no exit price. It is not a trade rule and nothing here is called proven; the 18 Nov tests of trade rules stand as they are.

## Stocks looked at each evening

20-session median turnover Rs 5 crore+, raw close Rs 20+, at least 240 prints in the last 252 sessions, not a fund, median daily range 0.4%+ (edge hunt F's liquid definition). Prices from `panel_ca.load_panel`.

## The seven patterns (one setting each; no search)

On evening t, for a stock:

1. **A1 Quiet accumulation**: delivered shares over the last 10 sessions at least 1.5 times the usual 10-session delivery of the 50 sessions before; price change over those 10 sessions between -3% and +8%; close above its 50-session average. (Needs delivery data: from late 2019.)
2. **A2 More volume on up days**: over 20 sessions, volume on up days at least 1.8 times volume on down days, with at least 6 down days; 20-session price change at most +15%; close above its 50-session average.
3. **A3 Bigger tickets**: median trade size (turnover / number of trades) of the last 10 sessions at least 1.4 times the median of the 50 before; 10-session price change at least -3%. (Needs trade counts: from late 2019.)
4. **L1 Liquidity building**: median turnover of the last 20 sessions at least 2 times the median of the 100 before; close above its 50-session average.
5. **T1 Trend forming**: the close is above its 50-session average today after at least 30 closes in a row below it; the 20-session average is higher than 5 sessions ago; today's volume at least 1.5 times its 50-session average.
6. **T2 New three-month high on heavy delivery**: today's close is the highest close of 63 sessions and delivered shares today are at least 2 times their 20-session average. (Needs delivery data.)
7. **S1 Dry, then a surge**: the 10 sessions to yesterday averaged at most 0.6 of the 50-session average volume; today's volume at least 2.5 times that average; close up 3%+ and in the top third of the day's range.

A stock counts once per pattern: a new signal only after 20 sessions without one.

## What is measured after each signal

From the next session's open: the return to the close 5, 10 and 20 sessions on; whether any close within 20 sessions was 10%+ above that open; whether any was 10%+ below. For the same evening, the same measures averaged over every stock looked at (the base). "Excess" = the signal's 20-session return minus that evening's base.

## Windows

Twelve slices of 309 signal evenings each, back from the latest session of the joined 2010-2026 store, each with 252 sessions of lead-in and 21 after. Slice 0 (the most recent) is shown apart; grades use slices 1 to 11 (for the delivery and ticket patterns, the slices that have the data).

## Confidence grade (pre-set)

- **high**: 300+ signals; the 90% range of the mean excess (evenings resampled, 2,000 draws) is above zero; excess above zero in at least three quarters of the slices with 30+ signals (at least 4 such slices); the 10%-up rate is above the base's.
- **medium**: 150+ signals; mean excess above zero; above zero in at least 60% of such slices.
- **fades**: 150+ signals and the 90% range of the mean excess is below zero (the pattern has tended to be followed by under-performance).
- **low**: 150+ signals, none of the above.
- **too few**: under 150 signals.

Each grade is printed with its numbers, so "confident" always shows what it rests on. Grades are re-read only by a new registration.

## The nightly list

Every evening the same definitions run on the nightly store. For each pattern: the stocks showing it tonight (new signals), with the measure that triggered it, beside the pattern's grade and numbers. Market-wide and group readings (total turnover against its 20-session normal, the share of money by group against its 60-session normal, group rank changes) are listed as descriptions without a grade: they have no test here.

## Limits, stated now

- No cost, no exit price, close-to-close: a high grade says prices tended to go on, not that a trade made money.
- One history; overlapping 20-session outcomes are handled by resampling evenings, not stocks.
- Delivery and trade-count patterns have about seven years, not sixteen.
