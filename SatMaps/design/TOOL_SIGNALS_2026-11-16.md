# Tool signals: can Mswing, MBI-EM and the Reactor Scale be leveraged? (16 Nov 2026)

Attribution-ID: attr-satmaps-cloud-tool-signals-20261116-093 (builder) · independent audit: attr-satmaps-cloud-tool-signals-audit-20261116-095 (`tools/research/tool_signals_audit.py`)

Owner's question (16 Nov 2026): "The tool also has other things computed like Mswing, MBI/EM, reactor scale... Can't they also be leveraged?"

**EXPLORATORY**: nothing can be tiered; forward paper judges. Registration `design/TOOL_SIGNALS_PREREG_2026-11-16.md` (md5 `17d8aa10b1b320208447008f746442d0`, written 2026-11-15T13:12:55Z, file time 2026-11-15T13:12:55Z); this run started 2026-11-15T14:01:35Z (container clock; it reads one day behind the file-name date). Store 2024-12-11..2026-11-13; signal evenings 2025-10-15..2026-10-15 (247), late 40% from 2026-05-26. Ranges: 90%, 10-session block bootstrap over evenings. Cost 0.40% round trip.

## The answer

**What this window shows** (2025-10-15 to 2026-10-15, one window read many times): none of the three, as tested here, made money as an entry, and none separated good from bad evenings as a market gate. That is UNPROVEN, not rejected: one window, some states too rare to test, and only forward paper on new sessions decides.

**Mswing** (TradingView script: the 20-session move per session plus the 50-session move per session, compared with the market's).
- Where it stood (2026-11-13): market Mswing -0.01; 407 of 967 stocks above the market and above their own line.
- What the test says: it orders stocks much like the 63-session strength rank (median rank correlation 0.78). Stocks just entering its lists had more 20-session big moves than same-strength stocks (top 10%: 1.51x (1.39-1.73); above the market and rising: 1.41x (1.28-1.55); fresh cross: 1.23x (1.10-1.31)), but stocks just entering strength 80+ did as well (1.53x (1.39-1.72)). Most of that is stocks that had just joined the liquid list: top-10% entries new to the list 2.00x (1.77-2.34), the rest 1.23x (1.08-1.42), the same as strength 80+ entries that were not new (1.23x (1.06-1.45)). Counting every evening a stock sits in the top 10%, what is left is 1.18x (1.12-1.25) against same-strength stocks and 0.88x (0.80-0.94) against same-volatility stocks: it leans to livelier stocks. 15% falls rise with it (top 10%: 1.44x (1.30-1.66)). Lists with a per-day money range above zero, either recipe: 0.
- Next: show it as a plain daily field; no paper lane from this window. Re-test like for like (stocks already on the liquid list, against same-volatility stocks) on forward sessions.

**MBI-EM** (Umang's breadth model: seven colour-zoned breadth readings scored GREEN, NEUTRAL or RED; computed in `web/tools/teachers/market.py`, used to hold back teacher setups, never used by the studies).
- Where it stood (2026-11-13): NEUTRAL, score 2. The stored 8 Nov read is reproduced (NEUTRAL, score 2).
- What the test says: GREEN on 78, NEUTRAL on 178, RED on only 11 of 267 evenings, so GREEN against RED is too few to test (not "no difference"). GREEN against NEUTRAL: the ranges overlap on all 4 targets; the largest gap is MOTION_20 at +0.62R a day on GREEN evenings against +0.08R on NEUTRAL. It changed state 80 times against breadth's 36. Warning day (three or more red readings while not RED): 17 sessions, 13 with a full outcome window, too few to test; stocks then rose +4.24% over 10 sessions against -0.21% on other evenings. Dropping the store's first 250 sessions (the 200-EMA's warm-up) changes none of this (226 evenings, RED 9, separation 0 of 4).
- Next: show it beside the breadth state, no gate; let forward sessions collect RED evenings.

**Reactor Scale** (unusual activity: today's trade size and delivery share against the stock's usual over 20 sessions; 5.0+ = surge; close above the day's average price = accumulation).
- Where it stood (2026-11-13): 19 accumulation and 21 distribution surges among 967 stocks. The formula, recovered from text here, reproduces the stored 8 Nov values: 99.3% of 2288 stocks within 0.1, surge flag 99.4%, stored surge days 99.4% found (94.0% of ours stored; 32 of the 59 extra days score 4.95-4.99, which round to 5.0 but the stored history counts only unrounded 5.0+).
- What the test says: an accumulation surge was followed by more big moves the NEXT day than same-volatility stocks (2.02x (1.43-2.78), q 0.094), but by fewer over 20 sessions than same-strength stocks (0.85x (0.77-0.95)). 65% of its days already carry a volume, delivery or pocket-pivot sign; without them 0.77x (0.65-0.96). Trade lists with a per-day range above zero: 0 of 4.
- Next: show the surge as a next-day field only; ASK LOCAL for the monorepo formula text to confirm the recovery.

**The combined look** (strength 80+, MBI not RED, an accumulation surge in the last 5 sessions): 450 trades, -0.01 (-0.21 to +0.27)R a day; no support in this window.

**Many tests:** 6 of 39 cells have q 0.10 or less: B|M_ABOVE_RISING|x20_vs_same_strength; B|M_CROSS5|x20_vs_same_strength; B|M_TOP10|x20_vs_same_strength; B|RS80|x20_vs_same_strength; B|RS95|x20_vs_same_strength; C|A_SURGE|x1_vs_same_volatility. 5 are big-move rate lifts against same-strength stocks, 2 of them the strength controls; 0 are money results. No cell is called an edge.

**Where Mswing and strength disagree** (descriptive, chosen after the fact): strength 95+ with Mswing under its 70th percentile, 155 entries, +0.43R a trade (134 stocks; without the top five -0.00R).

**Other computed signals never used as a conditioning axis:** 18 (table below); 12 testable in this copy now or after a replay.

The three signals go to the screens only as descriptive fields (`web/public/data/tool_signals_daily.json`), no verdict words. Nothing here is an edge; forward paper decides.

## Other computed signals (the map for the next rounds)

| Signal | Where computed | History here | Testable now (why) |
|---|---|---|---|
| Kalman level / velocity | kalman.py | snapshot | yes after a replay (pure on closes) |
| Footprint class | footprint.py | snapshot | partly (feed-cache fields need local) |
| RS quality (rsFp, rsCons, stretch, RS state) | rs_quality.py | snapshot | yes after a replay (daily-file inputs) |
| Structure detectors (bases, SMC) | structure.py | snapshot | partly (feed-based tells need local) |
| Presence score | presence.py | snapshot | partly (catalyst feeds need local) |
| Conviction score | build_conviction.py | snapshot | no (built on monorepo setups.json) |
| Teacher setup tags | teachers/ | snapshot | yes, costly (one dispatcher run per past session) |
| Market router and phase | market_state.py; flow_panel.jsonl | yes (2010 to 2026-11-06) | yes (a second market axis) |
| Mood calendar | mood_calendar.json | yes (3,901 sessions) | yes (relabels router and phase) |
| MARs | indicators/ (spec only) | yes (daily files) | yes (not implemented) |
| persistency | indicators/ (spec only) | yes (daily files) | yes (not implemented) |
| ChopScore | build_edge.py (chopscore, shipped in edge.json) | yes (daily files) | yes (pure on daily bars; never tested) |
| RMV | build_theme_matrix.py (monorepo) | snapshot | yes once ported (builder needs unidesk) |
| TTM squeeze | build_theme_matrix.py (monorepo) | snapshot | yes once ported (monorepo builder) |
| Burst Power | build_theme_matrix.py (hidden) | yes (daily files) | partly covered (close to the C3R count of 10% days) |
| Theme tells, cluster radar | theme_tells.py, cluster_radar.py | snapshot | yes after a replay (theme map fixed at 8 Nov) |
| Leaders (trend template, RS-line high, VCP) | build_leaders.py via build_edge.py | snapshot | no (local) (reads chartforge (monorepo)) |
| Stock axes (GARCH, RS velocity, stop trust) | build_stock_axes.py | snapshot | yes after a replay (never a conditioning axis) |

## A. MBI-EM against the breadth state

Per-day mean (90% range; none under 30 evenings). Net R: study 1's recipe.

| Target | GREEN | NEUTRAL | RED | rising | choppy | falling | late gap MBI / breadth | support |
|---|---|---|---|---|---|---|---|---|
| average_stock_ref_net_R | -0.223 (-0.313 to -0.004) | -0.312 (-0.507 to -0.073) | -0.607 | -0.228 (-0.285 to -0.100) | -0.438 (-0.660 to -0.118) | -0.152 (-0.493 to +0.066) | 0.142 / 0.037 | no support |
| LEADER_95_ref_net_R | -0.254 (-0.407 to +0.056) | -0.187 (-0.382 to +0.136) | +0.438 | -0.114 (-0.304 to +0.082) | -0.346 (-0.571 to +0.058) | -0.008 (-0.293 to +0.207) | 0.360 / n/a | no support |
| MOTION_20_ref_net_R | +0.622 (+0.345 to +0.926) | +0.077 (-0.194 to +0.679) | n/a | +0.355 (+0.165 to +0.509) | +0.321 (+0.022 to +1.069) | +0.561 | n/a / n/a | no support |
| explosions_per_day_share | +0.005 (+0.005 to +0.007) | +0.005 (+0.004 to +0.006) | +0.002 | +0.005 (+0.005 to +0.006) | +0.004 (+0.003 to +0.005) | +0.005 (+0.004 to +0.007) | 0.000 / 0.001 | no support |

Evenings by state (MBI rows, breadth columns):

| | rising | choppy | falling |
|---|---|---|---|
| GREEN | 53 | 25 | 0 |
| NEUTRAL | 27 | 74 | 77 |
| RED | 0 | 2 | 9 |

MBI changed state 80 times, breadth 36 times. At the last six breadth changes MBI changed this many sessions earlier (negative = later): 2026-09-15 to falling: 0; 2026-09-18 to choppy: 2; 2026-09-28 to falling: 0; 2026-11-05 to choppy: -4; 2026-11-06 to falling: -5; 2026-11-08 to choppy: -2.

Warning day (13 evenings) against the other 234 (too few for a range):

| Measure | warning | other |
|---|---|---|
| 5-session return, % | +1.059 | -0.019 |
| 10-session return, % | +4.244 | -0.214 |
| explosion within 5 | +0.036 | +0.021 |
| explosion within 10 | +0.078 | +0.040 |

## B. Mswing against the strength rank

First entries; late = last 40%.

| Set | entries | explosion 20 rate | vs all | vs same volatility | vs same strength | late | 15% fall vs same strength |
|---|---|---|---|---|---|---|---|
| M_TOP10 | 1666 | 13.2% | 1.67x (1.42-1.94) | 1.08x (0.97-1.22) | 1.51x (1.39-1.73) | 1.58x | 1.44x (1.30-1.66) |
| M_ABOVE_RISING | 3105 | 10.6% | 1.32x (1.21-1.46) | 1.16x (1.06-1.28) | 1.41x (1.28-1.55) | 1.56x | 1.31x (1.23-1.43) |
| M_CROSS5 | 3502 | 9.0% | 1.12x (1.01-1.20) | 1.09x (0.99-1.16) | 1.23x (1.10-1.31) | 1.31x | 1.18x (1.10-1.27) |
| RS95 | 550 | 16.7% | 2.03x (1.67-2.43) | 1.10x (0.93-1.27) | 1.29x (1.15-1.48) | 1.34x | 1.06x (0.92-1.26) |
| RS80 | 1384 | 14.0% | 1.73x (1.51-1.99) | 1.23x (1.09-1.39) | 1.53x (1.39-1.72) | 1.44x | 1.31x (1.14-1.49) |
| RS_NOT_MS | 155 | 13.6% | 1.73x (1.06-2.23) | 0.97x (0.62-1.19) | 1.01x (0.70-1.22) | 1.23x | 0.84x (0.55-1.07) |

Trades: ref = study 1 recipe, net R; wave = E1 S3 X4 A0, net % of entry.

| Set | ref fills | ref per day | ref excess same strength | ref without top 5 | wave fills | wave per day | wave excess same strength |
|---|---|---|---|---|---|---|---|
| M_TOP10 | 1091 | -0.11 (-0.28 to +0.11) | +0.03 (-0.05 to +0.13) | -0.14 | 1099 | +0.32 (-0.87 to +1.89) | -0.01 (-0.82 to +0.92) |
| M_ABOVE_RISING | 2243 | -0.19 (-0.35 to +0.02) | +0.12 (+0.06 to +0.21) | -0.16 | 1657 | -0.80 (-2.04 to +0.60) | -0.15 (-0.79 to +0.52) |
| M_CROSS5 | 2589 | -0.26 (-0.41 to -0.05) | +0.04 (-0.01 to +0.11) | -0.26 | 1615 | -0.63 (-1.75 to +0.57) | +0.02 (-0.65 to +0.62) |
| RS95 | 368 | -0.19 (-0.35 to +0.03) | -0.16 (-0.27 to -0.04) | -0.28 | 358 | +0.22 (-1.94 to +2.93) | -1.58 (-2.95 to +0.18) |
| RS80 | 1013 | +0.00 (-0.21 to +0.21) | +0.09 (-0.02 to +0.18) | -0.01 | 883 | +0.16 (-1.17 to +1.71) | -0.36 (-1.11 to +0.44) |

Market series: equal-weight universe index (the script's index is not in the daily files). Cross-check with NIFTY 500 to 2026-11-08: correlation of the two market Mswing series 0.76; same side of the market for 87.5% of stock-evenings; above-market-and-rising lift against same strength 1.38x (1.26-1.53) with NIFTY 500, 1.41x (1.28-1.55) with the proxy on the same evenings.

## C. Reactor Scale

Reproduction of the stored 8 Nov values (thresholds: 90% within 0.1, 97% surge agreement, 90% of events both ways):

| Usual trade size / usual delivery | within 0.1 | surge agree | events found | ours stored |
|---|---|---|---|---|
| mean/mean (chosen) | 99.3% | 99.4% | 99.4% | 94.0% |
| mean/median | 84.9% | 98.2% | 96.8% | 93.8% |
| median/mean | 49.4% | 94.3% | 99.0% | 73.4% |
| median/median | 48.9% | 94.1% | 98.7% | 74.1% |
| pooled/mean | 57.0% | 94.9% | 81.9% | 89.5% |
| pooled/median | 50.4% | 94.5% | 80.3% | 88.5% |

Result: passed. Rank correlation of Reactor with volume against its median: 0.30.

| Set | entries | next-day explosion vs same volatility | explosion 20 vs same strength | 15% fall vs same strength | with a study 2 sign |
|---|---|---|---|---|---|
| A_SURGE | 2370 | 2.02x (1.43-2.78) | 0.85x (0.77-0.95) | 0.95x (0.85-1.05) | 65% |
| D_SURGE | 2499 | 1.62x (0.95-2.36) | 0.95x (0.84-1.07) | 0.92x (0.86-1.02) | 50% |
| A_NOSIGN | 1122 | 1.31x (0.68-2.14) | 0.77x (0.65-0.96) | 1.05x (0.92-1.21) | n/a |

| Set | ref fills | ref per day | ref without top 5 | wave fills | wave per day | wave without top 5 |
|---|---|---|---|---|---|---|
| A_SURGE | 2018 | -0.15 (-0.34 to +0.08) | -0.17 | 937 | +0.48 (-0.74 to +2.09) | -0.16 |
| D_SURGE | 2261 | -0.30 (-0.46 to -0.13) | -0.37 | 655 | -0.58 (-1.61 to +0.48) | -0.97 |

## D. The combined look (study 1 recipe, net R)

| Set | fills | per trade | per day | without top 5 |
|---|---|---|---|---|
| COMB | 450 | +0.04 | -0.01 (-0.21 to +0.27) | -0.03 |
| RS80&NOT_RED | 1186 | -0.03 | +0.00 (-0.18 to +0.23) | -0.06 |
| RS80&A5 | 445 | +0.04 | +0.01 (-0.18 to +0.29) | -0.03 |
| NOT_RED&A5 | 1970 | -0.13 | -0.11 (-0.30 to +0.13) | -0.16 |
| RS80 | 1013 | +0.03 | +0.00 (-0.21 to +0.21) | -0.01 |
| NOT_RED | 1725 | -0.11 | -0.13 (-0.30 to +0.10) | -0.14 |
| A5 | 1873 | -0.13 | -0.12 (-0.32 to +0.12) | -0.16 |

## First entries and newly liquid stocks (audit, descriptive)

Big moves within 20 sessions against same-strength stocks. Every evening = every evening the stock is in the set; new = not on the liquid list on all of the 20 evenings before. Strength 80+ / 90+ rows read 1.00x on every evening by construction (the set is whole strength deciles).

| Set | every evening | every evening vs same volatility | first entries | first, new to the list | first, not new |
|---|---|---|---|---|---|
| M_ABOVE_RISING | 1.05x (1.01-1.09) | 0.90x (0.85-0.94) | 1.41x (1.28-1.54) | 1.94x (1.73-2.19) (n 975) | 1.13x (0.99-1.25) (n 2130) |
| M_CROSS5 | 1.13x (1.06-1.19) | 0.99x (0.92-1.04) | 1.23x (1.09-1.32) | 1.75x (1.51-2.08) (n 565) | 1.12x (0.97-1.20) (n 2937) |
| M_TOP10 | 1.18x (1.12-1.25) | 0.88x (0.80-0.94) | 1.51x (1.39-1.72) | 2.00x (1.77-2.34) (n 576) | 1.23x (1.08-1.42) (n 1090) |
| RS80 | 1.00x (1.00-1.00) | 0.88x (0.80-0.93) | 1.53x (1.39-1.72) | 1.95x (1.72-2.25) (n 519) | 1.23x (1.06-1.45) (n 865) |
| RS90 | 1.00x (1.00-1.00) | 0.91x (0.82-0.98) | 1.09x (0.98-1.26) | 1.70x (1.54-2.01) (n 326) | 0.74x (0.60-0.89) (n 570) |
| RS95 | 1.09x (1.03-1.16) | 0.91x (0.81-0.99) | 1.29x (1.16-1.48) | 1.82x (1.61-2.21) (n 212) | 0.97x (0.76-1.15) (n 338) |


## Checks, changes, limits

- No look-ahead: stores cut at 2026-02-26, 2026-07-28 give identical values (largest Mswing difference 0.0, MBI state differences 0, largest Reactor difference 0.0).
- MBI universe: teachers.dispatcher.liquid_universe (Rs 1 crore median turnover over the 20 sessions before, 15+ prints, a close) minus asym_core's fund symbols (the NSE ETF list is not in this copy).
- FDR family: 39 cells; 8 of the 8 MBI contrasts had too few RED or warning evenings and count with p = 1, as registered.
- Changed after registration: after the first run (same rules, same numbers): the two descriptive disagreement rows (MS_NOT_RS, RS_NOT_MS) had been given a support word without an FDR q; they are now labelled descriptive; after the first run: the inventory table (a map, not a test) and the latest MBI read were added to the JSON so the report is generated from it alone; after the independent audit (no rule or number changed): the ChopScore inventory row corrected (it is computed in web/tools/build_edge.py, not a spec only).
- Independent audit (`tools/research/tool_signals_audit.py`, own code): stores cut at 2025-12-22, 2026-05-22, 2026-10-27 give identical Mswing, MBI and Reactor values (largest differences 0.0, 0, 0.0) with the universe's fund list held fixed; the frozen fund screen reads the whole store, so with each cut store's own list the market Mswing moves by up to 0.0019 (29 fund-like symbols flagged differently).
- Limits: one window read many times; MBI from October 2025 only; the market Mswing is a proxy for the script's index; daily bars only; the fund screen is heuristic.
