# EP / dEP absolute-expectancy study (2026-10-26)

Script: scratchpad `ep_dep_study.py` (sim, writes `ep_cells.json`), report by `ep_report.py`. Analysis only; no existing file edited.

## Headline

- Cells tested: 1148 (N>=30 fillable: 788; N>=100 fillable: 556). Fillable N>=100 cells with CI95 lower bound > 0: **3**; expected by chance at one-sided 2.5%: ~13.9 (nominal; cells overlap heavily). Mean>0 in 101; CI upper < 0 in 144.
- Positive cells (fillable, N>=100): price_only A/p1_2trail/full/breadth=high N=4741 R=+0.043 [+0.010,+0.076]; price_only A/timestop/full/breadth=high N=4741 R=+0.025 [+0.000,+0.050]; price_only C/p1_2trail/A/prerun=>12% N=122 R=+0.222 [+0.028,+0.420]
- None holds in period A AND the full span AND the 2022 bear. The only positive A-period cell is dEP-B reclaim with pre-run >12% (N=122, ~66 distinct entry dates): full-span N=596 CI spans zero, 2022-bear N=49 is -0.28R. The 'breadth high' cells are positive in the full span but negative in period A.
- Market-relative (beta x IDX removed): zero fillable N>=100 cells have a positive rel-R CI lower bound.
- Close-fill strategy A on circuit-locked events is positive on paper (+0.13 to +0.16R, N=757) but unfillable (locked at the close); the day-2-open entry for the same kind of event is -0.12R (hold5, N=866, CI [-0.169,-0.064]). Adverse selection confirmed: the paper edge sits in stocks you cannot buy.

## Definitions and deviations
```
Data: eq_wide.npz (EQ, 2021-06-01..2026-10-16, 3333 syms). Unadjusted prices: events/trades dropped when any |close/prev-1| in [day1-20, day1+18] exceeds 0.45 (F&O) / 0.215 (cash), or any NaN OHLC in that window. ETFs (symbol regex ETF|BEES|SILVER|GOLDCASE...) dropped.
Turnover unit is Rs lakh: Rs10 Cr = 1000 lakh (a first run used 100 and was discarded).
ADR20 = mean(H-L, prior 20 bars)/close_today (edge_v1; vectorised, checked against web/tools/adr.py adr20_pct on 168 random bar-sets, max rel diff 1.2e-7). All ADR-relative thresholds use ADR of day 1.
Price-only EP event (day 1): gap>=max(3.5%,1.5*ADR%) OR c2c>=max(5%,2*ADR%); RVOL20>=2.5 (V/mean prior 20); turnover>=Rs10Cr; close > max high of prior 10 sessions. One event per symbol per 15 sessions. Day-1 DCR<=0.35 excluded.
Catalyst sample: ep_earnings.jsonl, rows with timing+quality, not upcoming, NSE-EQ in matrix; day-1 = next session for After/Holiday (first session > filing_day), same session (>=) for During/Pre; dedup symbol+day1; turnover>=Rs10Cr. catalyst_all = no price filter; catalyst_ep = additionally passes the price-only EP test on that bar.
Day numbering: day 1 = event bar. Exits are relative to the ENTRY bar e: hold5 = close of e+5; timestop = exit at close e+2 if < entry+0.5R else e+5; p1_3 = 1/3 at +1R limit (open if gapped), stop to breakeven from next bar, rest at close e+7 ("day-8"); p1_2trail = 1/2 at +1R, rest trails prior-day low (ratcheting, floor = initial stop), forced exit close e+9 ("day-10"). Same-bar stop vs target -> stop first. Stop gap-through fills at the open.
A: buy day-1 close, DCR>=0.70, RVOL>=3, gap<=10% and gap<=3.5*ADR%; stop = L1*(1-0.15%). A2: same filters except no gap routing, buy day-2 open (the circuit-locked fillability test; applied to all events).
B (dEP-A): setup bars days 2..t-1, trigger day t in 3..8; all closes>=daily AVWAP(from day1; typical=(H+L+C)/3); depth (post-EP high - flag low)/post-EP high <=1.8*ADR%; some day with V<=0.45*V1 or RVOL<=0.85; some inside day or range<=0.75*ADR; buy-stop at prior-day high (fill max(open, trigger)); stop = flag low*(1-0.15%); entry-bar managed only for close<=stop (conservative approximation).
C (dEP-B): undercut = low<AVWAP or (rising EMA10 and low<EMA10) on a day in 2..t-1; day t in 3..8 closes > AVWAP with DCR>=0.60; buy that close; stop = min low from first undercut day..t, *(1-0.2%). Literal reading: no requirement that a prior close was below AVWAP.
Invalidations: day-1 DCR<=0.35 exclude; day-2/3 close-to-close drop>1.2*ADR% with V>=0.8*V1 and DCR<=0.25; second close (cumulative) below AVWAP-0.5*ADR (price units); any low<L1 before entry (B/C) kills setup; after entry the stop acts as the kill switch. Pre-entry kills end the setup; post-entry kills exit at that close.
Trades skipped if initial risk < 0.5% of entry and if the full exit horizon (entry+9) extends past 2026-10-16 (decided by entry date, outcome-blind).
Costs: 0.10% on buy notional, 0.15% on each sell leg notional (0.25% round trip if fully exited). R = (entry - stop). "net ret %" (the round-trip % column) = net P&L / entry, i.e. mean net return per trade after costs.
Circuit-locked proxy: non-F&O and (H==L or (C==H and |c2c - band| <= 0.3pp for band 5/10/20%)). Pre-run = close[d0]/close[d0-10]-1 with d0 = bar before day 1; cut 12%. Liquidity tier = day-1 turnover 10-30 / 30-100 / 100+ Cr.
Market proxy IDX = EQUAL-WEIGHT MEAN (each return clipped +-20%) of the liquid universe (prior-20d median turnover >= Rs10Cr). DEVIATION from the order (equal-weight MEDIAN): the cross-sectional median of daily returns drifts -0.16%/day (skew artifact; compounds to -89% over the span while the mean compounds to +137%), which would flatter every relative number. The median-IDX variant is kept as relR_med in the JSON. Beta = 0.67*OLS beta(60d pre-event vs IDX)+0.33, clipped [0,2.5]. Rel R = net R - sum_legs(frac*entry*beta*IDXret(ref close -> leg exit close))/R, ref = entry-bar close (close entries) or prior close (intraday/open entries).
Breadth = % of liquid universe with close > SMA50 on day 1; terciles of the full-history daily series.
Periods by day-1 date: full; A = 2025-10-01..2026-10-16 (IDX +8%); 2022 bear = 2022-01-03..2022-06-30 (IDX -12%). Catalyst sample lies entirely inside A and entirely in the mid breadth tercile.
Bootstrap: date-clustered (entry bar) resampling, 2000 draws, percentile CI95 of mean R. CI only for N>=30.
Cells counted: every (sample, strategy, exit, period, slice) in the JSON incl. liquidity tier slices; "positive" = CI95 lower bound > 0.

```

## Index context
IDX cumulative (equal-weight mean, liquid universe): {"A": 0.08226906810142613, "full": 1.374488239489462, "bear22": -0.11911374788757631}; breadth tercile cuts [0.489, 0.69]; events {"price_only": 11364, "catalyst_all": 383, "catalyst_ep": 99}

## Price-only sample: all events, by strategy / exit / period
| strat | exit | period | slice | N | win% | net mean R [CI95] | net ret % | mkt-rel R |
|---|---|---|---|---|---|---|---|---|
| A | hold5 | full | all=all | 9743 | 42.1 | -0.010 [-0.034,+0.014] | -0.15 | -0.045 |
| A | p1_2trail | full | all=all | 9743 | 44.2 | +0.001 [-0.021,+0.023] | -0.03 | -0.036 |
| A | p1_3 | full | all=all | 9743 | 44.3 | -0.005 [-0.029,+0.017] | -0.08 | -0.043 |
| A | timestop | full | all=all | 9743 | 40.6 | -0.015 [-0.032,+0.002] | -0.20 | -0.038 |
| A2 | hold5 | full | all=all | 9930 | 37.1 | -0.086 [-0.110,-0.063] | -0.98 | -0.117 |
| A2 | p1_2trail | full | all=all | 9930 | 39.3 | -0.079 [-0.101,-0.056] | -0.87 | -0.110 |
| A2 | p1_3 | full | all=all | 9930 | 39.7 | -0.078 [-0.103,-0.055] | -0.88 | -0.112 |
| A2 | timestop | full | all=all | 9930 | 36.1 | -0.090 [-0.109,-0.071] | -1.02 | -0.112 |
| B | hold5 | full | all=all | 1436 | 35.7 | -0.024 [-0.121,+0.076] | -0.10 | -0.143 |
| B | p1_2trail | full | all=all | 1436 | 49.0 | -0.019 [-0.090,+0.054] | -0.04 | -0.131 |
| B | p1_3 | full | all=all | 1436 | 47.8 | -0.008 [-0.089,+0.075] | -0.02 | -0.124 |
| B | timestop | full | all=all | 1436 | 33.8 | -0.034 [-0.119,+0.063] | -0.15 | -0.153 |
| C | hold5 | full | all=all | 6178 | 39.1 | -0.046 [-0.084,-0.009] | -0.26 | -0.080 |
| C | p1_2trail | full | all=all | 6178 | 47.7 | -0.036 [-0.072,-0.003] | -0.16 | -0.070 |
| C | p1_3 | full | all=all | 6178 | 46.8 | -0.036 [-0.073,+0.002] | -0.20 | -0.071 |
| C | timestop | full | all=all | 6178 | 36.5 | -0.053 [-0.083,-0.022] | -0.30 | -0.083 |
| A | hold5 | A | all=all | 1826 | 42.3 | -0.030 [-0.081,+0.025] | -0.27 | -0.023 |
| A | p1_2trail | A | all=all | 1826 | 42.8 | -0.022 [-0.068,+0.024] | -0.21 | -0.018 |
| A | p1_3 | A | all=all | 1826 | 43.5 | -0.026 [-0.076,+0.022] | -0.23 | -0.021 |
| A | timestop | A | all=all | 1826 | 40.1 | -0.026 [-0.066,+0.014] | -0.25 | -0.024 |
| A2 | hold5 | A | all=all | 1871 | 38.7 | -0.061 [-0.119,-0.001] | -0.76 | -0.057 |
| A2 | p1_2trail | A | all=all | 1871 | 40.0 | -0.065 [-0.113,-0.016] | -0.70 | -0.057 |
| A2 | p1_3 | A | all=all | 1871 | 40.0 | -0.058 [-0.116,-0.001] | -0.71 | -0.053 |
| A2 | timestop | A | all=all | 1871 | 37.6 | -0.066 [-0.110,-0.017] | -0.79 | -0.057 |
| B | hold5 | A | all=all | 278 | 37.8 | -0.031 [-0.225,+0.178] | -0.05 | -0.034 |
| B | p1_2trail | A | all=all | 278 | 48.6 | -0.055 [-0.205,+0.096] | -0.13 | -0.062 |
| B | p1_3 | A | all=all | 278 | 47.5 | -0.031 [-0.210,+0.160] | -0.06 | -0.038 |
| B | timestop | A | all=all | 278 | 36.3 | -0.042 [-0.239,+0.158] | -0.15 | -0.050 |
| C | hold5 | A | all=all | 1216 | 38.6 | -0.068 [-0.149,+0.006] | -0.31 | -0.061 |
| C | p1_2trail | A | all=all | 1216 | 46.9 | -0.060 [-0.125,+0.008] | -0.20 | -0.060 |
| C | p1_3 | A | all=all | 1216 | 45.7 | -0.074 [-0.141,-0.004] | -0.28 | -0.073 |
| C | timestop | A | all=all | 1216 | 36.3 | -0.065 [-0.132,+0.003] | -0.37 | -0.072 |
| A | hold5 | bear22 | all=all | 481 | 41.8 | -0.019 [-0.126,+0.088] | -0.23 | -0.028 |
| A | p1_2trail | bear22 | all=all | 481 | 44.7 | -0.015 [-0.119,+0.088] | -0.13 | -0.012 |
| A | p1_3 | bear22 | all=all | 481 | 45.5 | -0.013 [-0.116,+0.083] | -0.21 | -0.019 |
| A | timestop | bear22 | all=all | 481 | 37.8 | -0.059 [-0.131,+0.012] | -0.62 | -0.063 |
| A2 | hold5 | bear22 | all=all | 492 | 37.0 | -0.109 [-0.206,-0.014] | -1.42 | -0.105 |
| A2 | p1_2trail | bear22 | all=all | 492 | 38.8 | -0.109 [-0.204,-0.014] | -1.36 | -0.085 |
| A2 | p1_3 | bear22 | all=all | 492 | 39.6 | -0.111 [-0.209,-0.010] | -1.38 | -0.094 |
| A2 | timestop | bear22 | all=all | 492 | 35.4 | -0.116 [-0.192,-0.036] | -1.52 | -0.124 |
| B | hold5 | bear22 | all=all | 56† | 35.7 | -0.008 [-0.420,+0.526] | +0.07 | -0.024 |
| B | p1_2trail | bear22 | all=all | 56† | 51.8 | +0.072 [-0.303,+0.501] | +0.57 | +0.085 |
| B | p1_3 | bear22 | all=all | 56† | 50.0 | +0.095 [-0.284,+0.565] | +0.56 | +0.105 |
| B | timestop | bear22 | all=all | 56† | 41.1 | +0.008 [-0.343,+0.491] | +0.16 | -0.071 |
| C | hold5 | bear22 | all=all | 294 | 36.7 | -0.099 [-0.254,+0.044] | -0.72 | -0.061 |
| C | p1_2trail | bear22 | all=all | 294 | 40.1 | -0.132 [-0.270,-0.001] | -1.28 | -0.081 |
| C | p1_3 | bear22 | all=all | 294 | 39.5 | -0.127 [-0.263,+0.026] | -1.27 | -0.073 |
| C | timestop | bear22 | all=all | 294 | 34.7 | -0.072 [-0.205,+0.050] | -0.46 | -0.020 |

## Price-only slices, exit=hold5, period=full (N>=30)
| strat | exit | period | slice | N | win% | net mean R [CI95] | net ret % | mkt-rel R |
|---|---|---|---|---|---|---|---|---|
| A | hold5 | full | circuit=locked | 757 | 46.1 | +0.131 [+0.066,+0.198] | +1.71 | +0.118 |
| A | hold5 | full | circuit=not_locked | 8986 | 41.8 | -0.022 [-0.047,+0.003] | -0.31 | -0.059 |
| A | hold5 | full | prerun=<=12% | 8814 | 42.4 | -0.007 [-0.032,+0.019] | -0.09 | -0.043 |
| A | hold5 | full | prerun=>12% | 929 | 39.1 | -0.037 [-0.106,+0.028] | -0.66 | -0.062 |
| A | hold5 | full | fno=F&O | 981 | 47.5 | +0.051 [-0.006,+0.109] | +0.44 | +0.033 |
| A | hold5 | full | fno=cash | 8762 | 41.5 | -0.017 [-0.042,+0.008] | -0.21 | -0.054 |
| A | hold5 | full | breadth=low | 1736 | 41.9 | -0.057 [-0.106,-0.006] | -0.59 | -0.107 |
| A | hold5 | full | breadth=mid | 3266 | 40.8 | -0.045 [-0.087,-0.002] | -0.43 | -0.043 |
| A | hold5 | full | breadth=high | 4741 | 43.2 | +0.031 [-0.001,+0.066] | +0.21 | -0.024 |
| A2 | hold5 | full | circuit=locked | 866 | 32.9 | -0.118 [-0.169,-0.064] | -1.83 | -0.130 |
| A2 | hold5 | full | circuit=not_locked | 9064 | 37.5 | -0.083 [-0.107,-0.059] | -0.90 | -0.116 |
| A2 | hold5 | full | prerun=<=12% | 8965 | 37.3 | -0.081 [-0.104,-0.055] | -0.89 | -0.113 |
| A2 | hold5 | full | prerun=>12% | 965 | 35.8 | -0.137 [-0.199,-0.071] | -1.81 | -0.157 |
| A2 | hold5 | full | fno=F&O | 991 | 44.7 | +0.002 [-0.055,+0.061] | +0.15 | -0.008 |
| A2 | hold5 | full | fno=cash | 8939 | 36.3 | -0.096 [-0.121,-0.072] | -1.11 | -0.129 |
| A2 | hold5 | full | breadth=low | 1783 | 37.9 | -0.085 [-0.140,-0.026] | -0.99 | -0.131 |
| A2 | hold5 | full | breadth=mid | 3328 | 36.2 | -0.107 [-0.150,-0.065] | -1.19 | -0.101 |
| A2 | hold5 | full | breadth=high | 4819 | 37.5 | -0.073 [-0.109,-0.040] | -0.84 | -0.123 |
| B | hold5 | full | circuit=not_locked | 1408 | 35.6 | -0.025 [-0.126,+0.078] | -0.10 | -0.147 |
| B | hold5 | full | prerun=<=12% | 1329 | 35.7 | -0.026 [-0.127,+0.080] | -0.11 | -0.150 |
| B | hold5 | full | prerun=>12% | 107 | 34.6 | +0.003 [-0.297,+0.306] | +0.04 | -0.057 |
| B | hold5 | full | fno=F&O | 205 | 37.6 | -0.091 [-0.304,+0.126] | -0.34 | -0.162 |
| B | hold5 | full | fno=cash | 1231 | 35.3 | -0.013 [-0.115,+0.093] | -0.06 | -0.140 |
| B | hold5 | full | breadth=low | 281 | 35.2 | -0.101 [-0.291,+0.111] | -0.41 | -0.284 |
| B | hold5 | full | breadth=mid | 494 | 35.6 | -0.023 [-0.188,+0.156] | -0.02 | -0.065 |
| B | hold5 | full | breadth=high | 661 | 35.9 | +0.008 [-0.127,+0.161] | -0.03 | -0.141 |
| C | hold5 | full | circuit=locked | 378 | 34.9 | -0.161 [-0.255,-0.063] | -1.20 | -0.165 |
| C | hold5 | full | circuit=not_locked | 5800 | 39.4 | -0.039 [-0.082,+0.000] | -0.20 | -0.074 |
| C | hold5 | full | prerun=<=12% | 5589 | 39.2 | -0.050 [-0.090,-0.010] | -0.26 | -0.080 |
| C | hold5 | full | prerun=>12% | 589 | 38.0 | -0.007 [-0.107,+0.085] | -0.31 | -0.071 |
| C | hold5 | full | fno=F&O | 714 | 46.2 | +0.034 [-0.061,+0.136] | +0.43 | +0.004 |
| C | hold5 | full | fno=cash | 5464 | 38.2 | -0.057 [-0.096,-0.018] | -0.35 | -0.090 |
| C | hold5 | full | breadth=low | 1099 | 40.9 | -0.030 [-0.110,+0.051] | -0.09 | -0.106 |
| C | hold5 | full | breadth=mid | 2037 | 37.3 | -0.109 [-0.169,-0.047] | -0.62 | -0.096 |
| C | hold5 | full | breadth=high | 3042 | 39.6 | -0.010 [-0.067,+0.048] | -0.08 | -0.059 |

## Price-only slices, exit=hold5, period=A (N>=30)
| strat | exit | period | slice | N | win% | net mean R [CI95] | net ret % | mkt-rel R |
|---|---|---|---|---|---|---|---|---|
| A | hold5 | A | circuit=locked | 129 | 47.3 | +0.130 [-0.029,+0.314] | +1.99 | +0.157 |
| A | hold5 | A | circuit=not_locked | 1697 | 41.9 | -0.042 [-0.095,+0.014] | -0.44 | -0.037 |
| A | hold5 | A | prerun=<=12% | 1650 | 42.2 | -0.034 [-0.086,+0.017] | -0.31 | -0.023 |
| A | hold5 | A | prerun=>12% | 176 | 43.2 | +0.012 [-0.162,+0.179] | +0.06 | -0.031 |
| A | hold5 | A | fno=F&O | 171 | 45.0 | -0.002 [-0.106,+0.099] | +0.01 | +0.010 |
| A | hold5 | A | fno=cash | 1655 | 42.0 | -0.032 [-0.090,+0.024] | -0.30 | -0.027 |
| A | hold5 | A | breadth=low | 486 | 40.7 | -0.037 [-0.144,+0.076] | -0.47 | -0.088 |
| A | hold5 | A | breadth=mid | 993 | 43.0 | -0.020 [-0.087,+0.048] | -0.13 | -0.000 |
| A | hold5 | A | breadth=high | 347 | 42.4 | -0.047 [-0.180,+0.092] | -0.41 | +0.001 |
| A2 | hold5 | A | circuit=locked | 159 | 34.6 | -0.101 [-0.225,+0.032] | -1.30 | -0.090 |
| A2 | hold5 | A | circuit=not_locked | 1712 | 39.1 | -0.057 [-0.114,+0.004] | -0.71 | -0.054 |
| A2 | hold5 | A | prerun=<=12% | 1692 | 38.6 | -0.066 [-0.120,-0.007] | -0.80 | -0.056 |
| A2 | hold5 | A | prerun=>12% | 179 | 39.7 | -0.011 [-0.212,+0.183] | -0.42 | -0.066 |
| A2 | hold5 | A | fno=F&O | 172 | 47.7 | +0.030 [-0.099,+0.155] | +0.06 | +0.014 |
| A2 | hold5 | A | fno=cash | 1699 | 37.8 | -0.070 [-0.126,-0.013] | -0.84 | -0.064 |
| A2 | hold5 | A | breadth=low | 500 | 39.6 | -0.028 [-0.165,+0.107] | -0.64 | -0.097 |
| A2 | hold5 | A | breadth=mid | 1014 | 39.3 | -0.058 [-0.125,+0.013] | -0.64 | -0.035 |
| A2 | hold5 | A | breadth=high | 357 | 35.9 | -0.112 [-0.234,+0.013] | -1.29 | -0.064 |
| B | hold5 | A | circuit=not_locked | 273 | 38.1 | -0.023 [-0.223,+0.204] | -0.04 | -0.028 |
| B | hold5 | A | prerun=<=12% | 256 | 37.5 | -0.033 [-0.248,+0.206] | -0.11 | -0.030 |
| B | hold5 | A | fno=F&O | 61† | 36.1 | -0.192 [-0.515,+0.160] | -0.58 | -0.244 |
| B | hold5 | A | fno=cash | 217 | 38.2 | +0.014 [-0.205,+0.261] | +0.09 | +0.026 |
| B | hold5 | A | breadth=low | 64† | 34.4 | -0.213 [-0.526,+0.152] | -0.59 | -0.324 |
| B | hold5 | A | breadth=mid | 157 | 39.5 | +0.083 [-0.202,+0.405] | +0.24 | +0.122 |
| B | hold5 | A | breadth=high | 57† | 36.8 | -0.141 [-0.510,+0.289] | -0.26 | -0.135 |
| C | hold5 | A | circuit=locked | 66† | 37.9 | -0.059 [-0.263,+0.175] | -0.11 | -0.048 |
| C | hold5 | A | circuit=not_locked | 1150 | 38.6 | -0.068 [-0.151,+0.014] | -0.33 | -0.061 |
| C | hold5 | A | prerun=<=12% | 1094 | 37.3 | -0.096 [-0.172,-0.015] | -0.48 | -0.075 |
| C | hold5 | A | prerun=>12% | 122 | 50.0 | +0.184 [-0.018,+0.387] | +1.22 | +0.072 |
| C | hold5 | A | fno=F&O | 131 | 43.5 | +0.040 [-0.221,+0.337] | -0.12 | +0.002 |
| C | hold5 | A | fno=cash | 1085 | 38.0 | -0.081 [-0.158,-0.006] | -0.34 | -0.068 |
| C | hold5 | A | breadth=low | 331 | 40.2 | -0.016 [-0.172,+0.151] | -0.03 | -0.117 |
| C | hold5 | A | breadth=mid | 667 | 38.8 | -0.073 [-0.171,+0.020] | -0.27 | -0.023 |
| C | hold5 | A | breadth=high | 218 | 35.3 | -0.130 [-0.301,+0.055] | -0.88 | -0.089 |

## Price-only slices, exit=hold5, period=bear22 (N>=30)
| strat | exit | period | slice | N | win% | net mean R [CI95] | net ret % | mkt-rel R |
|---|---|---|---|---|---|---|---|---|
| A | hold5 | bear22 | circuit=locked | 56† | 50.0 | +0.111 [-0.070,+0.304] | +1.70 | +0.152 |
| A | hold5 | bear22 | circuit=not_locked | 425 | 40.7 | -0.036 [-0.163,+0.081] | -0.49 | -0.052 |
| A | hold5 | bear22 | prerun=<=12% | 398 | 43.7 | +0.014 [-0.111,+0.137] | +0.18 | +0.006 |
| A | hold5 | bear22 | prerun=>12% | 83† | 32.5 | -0.178 [-0.322,-0.031] | -2.25 | -0.193 |
| A | hold5 | bear22 | fno=F&O | 44† | 45.5 | +0.056 [-0.118,+0.248] | +0.20 | +0.068 |
| A | hold5 | bear22 | fno=cash | 437 | 41.4 | -0.027 [-0.143,+0.087] | -0.28 | -0.038 |
| A | hold5 | bear22 | breadth=low | 150 | 45.3 | +0.002 [-0.144,+0.146] | -0.42 | -0.119 |
| A | hold5 | bear22 | breadth=mid | 170 | 44.1 | -0.003 [-0.230,+0.207] | +0.14 | -0.056 |
| A | hold5 | bear22 | breadth=high | 161 | 36.0 | -0.056 [-0.242,+0.142] | -0.46 | +0.085 |
| A2 | hold5 | bear22 | circuit=locked | 63† | 34.9 | -0.170 [-0.305,-0.035] | -2.97 | -0.149 |
| A2 | hold5 | bear22 | circuit=not_locked | 429 | 37.3 | -0.100 [-0.212,+0.007] | -1.19 | -0.099 |
| A2 | hold5 | bear22 | prerun=<=12% | 406 | 38.9 | -0.071 [-0.183,+0.037] | -0.83 | -0.064 |
| A2 | hold5 | bear22 | prerun=>12% | 86† | 27.9 | -0.289 [-0.446,-0.149] | -4.22 | -0.299 |
| A2 | hold5 | bear22 | fno=F&O | 44† | 45.5 | -0.057 [-0.236,+0.151] | -0.72 | -0.049 |
| A2 | hold5 | bear22 | fno=cash | 448 | 36.2 | -0.114 [-0.221,-0.012] | -1.49 | -0.111 |
| A2 | hold5 | bear22 | breadth=low | 157 | 42.0 | -0.048 [-0.208,+0.103] | -1.36 | -0.180 |
| A2 | hold5 | bear22 | breadth=mid | 174 | 37.9 | -0.047 [-0.238,+0.132] | -0.52 | -0.101 |
| A2 | hold5 | bear22 | breadth=high | 161 | 31.1 | -0.235 [-0.350,-0.120] | -2.46 | -0.036 |
| B | hold5 | bear22 | circuit=not_locked | 55† | 36.4 | -0.005 [-0.430,+0.543] | +0.09 | -0.003 |
| B | hold5 | bear22 | prerun=<=12% | 52† | 34.6 | -0.055 [-0.478,+0.495] | -0.16 | -0.056 |
| B | hold5 | bear22 | fno=cash | 49† | 36.7 | +0.061 [-0.386,+0.570] | +0.28 | -0.001 |
| C | hold5 | bear22 | circuit=locked | 41† | 26.8 | -0.315 [-0.537,-0.076] | -2.88 | -0.246 |
| C | hold5 | bear22 | circuit=not_locked | 253 | 38.3 | -0.064 [-0.226,+0.083] | -0.36 | -0.031 |
| C | hold5 | bear22 | prerun=<=12% | 245 | 38.0 | -0.078 [-0.236,+0.076] | -0.48 | -0.039 |
| C | hold5 | bear22 | prerun=>12% | 49† | 30.6 | -0.202 [-0.445,+0.055] | -1.91 | -0.174 |
| C | hold5 | bear22 | fno=F&O | 32† | 43.8 | +0.039 [-0.395,+0.455] | +0.34 | -0.097 |
| C | hold5 | bear22 | fno=cash | 262 | 35.9 | -0.116 [-0.255,+0.029] | -0.84 | -0.057 |
| C | hold5 | bear22 | breadth=low | 93† | 43.0 | +0.015 [-0.176,+0.187] | -0.10 | -0.237 |
| C | hold5 | bear22 | breadth=mid | 102 | 39.2 | -0.072 [-0.305,+0.112] | -0.68 | -0.135 |
| C | hold5 | bear22 | breadth=high | 99† | 28.3 | -0.233 [-0.510,+0.132] | -1.33 | +0.179 |

## Price-only slices, exit=p1_3, period=full (N>=30)
| strat | exit | period | slice | N | win% | net mean R [CI95] | net ret % | mkt-rel R |
|---|---|---|---|---|---|---|---|---|
| A | p1_3 | full | circuit=locked | 757 | 51.0 | +0.139 [+0.080,+0.201] | +1.92 | +0.121 |
| A | p1_3 | full | circuit=not_locked | 8986 | 43.7 | -0.017 [-0.043,+0.007] | -0.25 | -0.057 |
| A | p1_3 | full | prerun=<=12% | 8814 | 44.3 | -0.003 [-0.028,+0.022] | -0.04 | -0.042 |
| A | p1_3 | full | prerun=>12% | 929 | 43.7 | -0.025 [-0.089,+0.038] | -0.49 | -0.056 |
| A | p1_3 | full | fno=F&O | 981 | 50.4 | +0.053 [-0.003,+0.115] | +0.46 | +0.041 |
| A | p1_3 | full | fno=cash | 8762 | 43.6 | -0.012 [-0.036,+0.012] | -0.14 | -0.053 |
| A | p1_3 | full | breadth=low | 1736 | 42.0 | -0.051 [-0.103,+0.000] | -0.53 | -0.106 |
| A | p1_3 | full | breadth=mid | 3266 | 43.6 | -0.034 [-0.076,+0.008] | -0.31 | -0.032 |
| A | p1_3 | full | breadth=high | 4741 | 45.6 | +0.032 [-0.002,+0.066] | +0.24 | -0.028 |
| A2 | p1_3 | full | circuit=locked | 866 | 36.1 | -0.108 [-0.155,-0.058] | -1.68 | -0.122 |
| A2 | p1_3 | full | circuit=not_locked | 9064 | 40.1 | -0.075 [-0.100,-0.051] | -0.81 | -0.111 |
| A2 | p1_3 | full | prerun=<=12% | 8965 | 39.7 | -0.073 [-0.097,-0.050] | -0.80 | -0.108 |
| A2 | p1_3 | full | prerun=>12% | 965 | 39.9 | -0.125 [-0.186,-0.066] | -1.65 | -0.151 |
| A2 | p1_3 | full | fno=F&O | 991 | 46.3 | +0.013 [-0.043,+0.073] | +0.21 | +0.004 |
| A2 | p1_3 | full | fno=cash | 8939 | 39.0 | -0.088 [-0.113,-0.064] | -1.01 | -0.125 |
| A2 | p1_3 | full | breadth=low | 1783 | 39.0 | -0.089 [-0.141,-0.033] | -1.05 | -0.137 |
| A2 | p1_3 | full | breadth=mid | 3328 | 38.9 | -0.101 [-0.144,-0.059] | -1.09 | -0.092 |
| A2 | p1_3 | full | breadth=high | 4819 | 40.6 | -0.058 [-0.092,-0.023] | -0.69 | -0.116 |
| B | p1_3 | full | circuit=not_locked | 1408 | 47.8 | -0.009 [-0.095,+0.076] | -0.02 | -0.128 |
| B | p1_3 | full | prerun=<=12% | 1329 | 47.3 | -0.015 [-0.099,+0.069] | -0.04 | -0.135 |
| B | p1_3 | full | prerun=>12% | 107 | 53.3 | +0.083 [-0.162,+0.332] | +0.24 | +0.009 |
| B | p1_3 | full | fno=F&O | 205 | 49.3 | -0.055 [-0.243,+0.133] | -0.24 | -0.146 |
| B | p1_3 | full | fno=cash | 1231 | 47.5 | -0.000 [-0.086,+0.090] | +0.02 | -0.120 |
| B | p1_3 | full | breadth=low | 281 | 47.7 | -0.069 [-0.238,+0.100] | -0.31 | -0.254 |
| B | p1_3 | full | breadth=mid | 494 | 47.4 | -0.008 [-0.154,+0.140] | +0.04 | -0.055 |
| B | p1_3 | full | breadth=high | 661 | 48.1 | +0.018 [-0.099,+0.135] | +0.06 | -0.121 |
| C | p1_3 | full | circuit=locked | 378 | 37.8 | -0.152 [-0.251,-0.051] | -1.30 | -0.161 |
| C | p1_3 | full | circuit=not_locked | 5800 | 47.4 | -0.028 [-0.064,+0.009] | -0.13 | -0.065 |
| C | p1_3 | full | prerun=<=12% | 5589 | 46.8 | -0.038 [-0.077,-0.001] | -0.19 | -0.071 |
| C | p1_3 | full | prerun=>12% | 589 | 47.5 | -0.010 [-0.102,+0.080] | -0.30 | -0.067 |
| C | p1_3 | full | fno=F&O | 714 | 52.4 | +0.025 [-0.066,+0.110] | +0.37 | -0.010 |
| C | p1_3 | full | fno=cash | 5464 | 46.1 | -0.043 [-0.081,-0.005] | -0.27 | -0.079 |
| C | p1_3 | full | breadth=low | 1099 | 47.6 | -0.023 [-0.096,+0.051] | -0.01 | -0.096 |
| C | p1_3 | full | breadth=mid | 2037 | 44.6 | -0.100 [-0.154,-0.042] | -0.57 | -0.089 |
| C | p1_3 | full | breadth=high | 3042 | 48.1 | +0.003 [-0.052,+0.056] | -0.02 | -0.050 |

## Price-only slices, exit=p1_3, period=A (N>=30)
| strat | exit | period | slice | N | win% | net mean R [CI95] | net ret % | mkt-rel R |
|---|---|---|---|---|---|---|---|---|
| A | p1_3 | A | circuit=locked | 129 | 51.2 | +0.108 [-0.027,+0.259] | +1.81 | +0.135 |
| A | p1_3 | A | circuit=not_locked | 1697 | 42.9 | -0.036 [-0.089,+0.013] | -0.38 | -0.033 |
| A | p1_3 | A | prerun=<=12% | 1650 | 43.1 | -0.034 [-0.082,+0.017] | -0.29 | -0.024 |
| A | p1_3 | A | prerun=>12% | 176 | 47.2 | +0.053 [-0.118,+0.209] | +0.37 | +0.002 |
| A | p1_3 | A | fno=F&O | 171 | 44.4 | +0.015 [-0.103,+0.131] | +0.09 | +0.005 |
| A | p1_3 | A | fno=cash | 1655 | 43.4 | -0.030 [-0.080,+0.023] | -0.26 | -0.024 |
| A | p1_3 | A | breadth=low | 486 | 39.9 | -0.047 [-0.156,+0.071] | -0.55 | -0.104 |
| A | p1_3 | A | breadth=mid | 993 | 45.0 | -0.012 [-0.070,+0.051] | -0.02 | +0.010 |
| A | p1_3 | A | breadth=high | 347 | 44.1 | -0.037 [-0.156,+0.083] | -0.36 | +0.003 |
| A2 | p1_3 | A | circuit=locked | 159 | 35.2 | -0.115 [-0.223,-0.007] | -1.39 | -0.108 |
| A2 | p1_3 | A | circuit=not_locked | 1712 | 40.4 | -0.053 [-0.109,+0.004] | -0.64 | -0.048 |
| A2 | p1_3 | A | prerun=<=12% | 1692 | 39.2 | -0.067 [-0.119,-0.009] | -0.77 | -0.055 |
| A2 | p1_3 | A | prerun=>12% | 179 | 46.9 | +0.029 [-0.148,+0.221] | -0.12 | -0.035 |
| A2 | p1_3 | A | fno=F&O | 172 | 44.8 | +0.033 [-0.093,+0.172] | +0.05 | +0.015 |
| A2 | p1_3 | A | fno=cash | 1699 | 39.5 | -0.067 [-0.123,-0.012] | -0.78 | -0.060 |
| A2 | p1_3 | A | breadth=low | 500 | 38.2 | -0.044 [-0.166,+0.083] | -0.85 | -0.105 |
| A2 | p1_3 | A | breadth=mid | 1014 | 41.6 | -0.049 [-0.116,+0.020] | -0.48 | -0.024 |
| A2 | p1_3 | A | breadth=high | 357 | 37.8 | -0.105 [-0.211,+0.006] | -1.13 | -0.063 |
| B | p1_3 | A | circuit=not_locked | 273 | 48.0 | -0.026 [-0.195,+0.175] | -0.06 | -0.036 |
| B | p1_3 | A | prerun=<=12% | 256 | 46.1 | -0.045 [-0.233,+0.150] | -0.13 | -0.043 |
| B | p1_3 | A | fno=F&O | 61† | 45.9 | -0.136 [-0.455,+0.220] | -0.44 | -0.207 |
| B | p1_3 | A | fno=cash | 217 | 47.9 | -0.001 [-0.201,+0.206] | +0.05 | +0.010 |
| B | p1_3 | A | breadth=low | 64† | 51.6 | -0.067 [-0.388,+0.291] | -0.14 | -0.260 |
| B | p1_3 | A | breadth=mid | 157 | 46.5 | +0.021 [-0.234,+0.292] | +0.03 | +0.067 |
| B | p1_3 | A | breadth=high | 57† | 45.6 | -0.132 [-0.465,+0.233] | -0.21 | -0.076 |
| C | p1_3 | A | circuit=locked | 66† | 40.9 | -0.070 [-0.267,+0.149] | -0.20 | -0.073 |
| C | p1_3 | A | circuit=not_locked | 1150 | 46.0 | -0.074 [-0.144,+0.000] | -0.28 | -0.073 |
| C | p1_3 | A | prerun=<=12% | 1094 | 44.3 | -0.100 [-0.172,-0.026] | -0.43 | -0.086 |
| C | p1_3 | A | prerun=>12% | 122 | 58.2 | +0.158 [-0.032,+0.341] | +1.12 | +0.039 |
| C | p1_3 | A | fno=F&O | 131 | 46.6 | -0.019 [-0.227,+0.197] | -0.18 | -0.038 |
| C | p1_3 | A | fno=cash | 1085 | 45.6 | -0.080 [-0.149,-0.011] | -0.29 | -0.078 |
| C | p1_3 | A | breadth=low | 331 | 44.7 | -0.066 [-0.201,+0.066] | -0.17 | -0.166 |
| C | p1_3 | A | breadth=mid | 667 | 45.6 | -0.078 [-0.173,+0.013] | -0.22 | -0.032 |
| C | p1_3 | A | breadth=high | 218 | 47.7 | -0.074 [-0.231,+0.099] | -0.60 | -0.057 |

## Price-only slices, exit=p1_3, period=bear22 (N>=30)
| strat | exit | period | slice | N | win% | net mean R [CI95] | net ret % | mkt-rel R |
|---|---|---|---|---|---|---|---|---|
| A | p1_3 | bear22 | circuit=locked | 56† | 57.1 | +0.161 [-0.005,+0.342] | +2.14 | +0.190 |
| A | p1_3 | bear22 | circuit=not_locked | 425 | 44.0 | -0.036 [-0.154,+0.072] | -0.52 | -0.047 |
| A | p1_3 | bear22 | prerun=<=12% | 398 | 46.0 | +0.008 [-0.098,+0.115] | +0.10 | +0.006 |
| A | p1_3 | bear22 | prerun=>12% | 83† | 43.4 | -0.116 [-0.285,+0.051] | -1.68 | -0.144 |
| A | p1_3 | bear22 | fno=F&O | 44† | 59.1 | +0.021 [-0.158,+0.179] | -0.17 | +0.053 |
| A | p1_3 | bear22 | fno=cash | 437 | 44.2 | -0.017 [-0.131,+0.087] | -0.21 | -0.027 |
| A | p1_3 | bear22 | breadth=low | 150 | 48.0 | +0.038 [-0.113,+0.175] | -0.02 | -0.129 |
| A | p1_3 | bear22 | breadth=mid | 170 | 48.2 | +0.041 [-0.166,+0.219] | +0.46 | -0.017 |
| A | p1_3 | bear22 | breadth=high | 161 | 40.4 | -0.119 [-0.266,+0.040] | -1.08 | +0.080 |
| A2 | p1_3 | bear22 | circuit=locked | 63† | 41.3 | -0.120 [-0.269,+0.019] | -2.28 | -0.081 |
| A2 | p1_3 | bear22 | circuit=not_locked | 429 | 39.4 | -0.109 [-0.225,+0.007] | -1.25 | -0.096 |
| A2 | p1_3 | bear22 | prerun=<=12% | 406 | 40.9 | -0.079 [-0.189,+0.031] | -0.86 | -0.057 |
| A2 | p1_3 | bear22 | prerun=>12% | 86† | 33.7 | -0.261 [-0.407,-0.117] | -3.83 | -0.271 |
| A2 | p1_3 | bear22 | fno=F&O | 44† | 40.9 | -0.077 [-0.256,+0.107] | -0.91 | -0.036 |
| A2 | p1_3 | bear22 | fno=cash | 448 | 39.5 | -0.114 [-0.217,-0.015] | -1.43 | -0.100 |
| A2 | p1_3 | bear22 | breadth=low | 157 | 46.5 | -0.051 [-0.202,+0.099] | -1.23 | -0.213 |
| A2 | p1_3 | bear22 | breadth=mid | 174 | 39.7 | -0.066 [-0.256,+0.094] | -0.78 | -0.081 |
| A2 | p1_3 | bear22 | breadth=high | 161 | 32.9 | -0.217 [-0.364,-0.049] | -2.17 | +0.007 |
| B | p1_3 | bear22 | circuit=not_locked | 55† | 49.1 | +0.092 [-0.297,+0.572] | +0.52 | +0.118 |
| B | p1_3 | bear22 | prerun=<=12% | 52† | 48.1 | +0.039 [-0.353,+0.519] | +0.24 | +0.063 |
| B | p1_3 | bear22 | fno=cash | 49† | 53.1 | +0.192 [-0.204,+0.660] | +0.88 | +0.149 |
| C | p1_3 | bear22 | circuit=locked | 41† | 24.4 | -0.341 [-0.580,-0.054] | -4.32 | -0.243 |
| C | p1_3 | bear22 | circuit=not_locked | 253 | 41.9 | -0.092 [-0.252,+0.073] | -0.78 | -0.046 |
| C | p1_3 | bear22 | prerun=<=12% | 245 | 40.4 | -0.096 [-0.249,+0.065] | -0.96 | -0.045 |
| C | p1_3 | bear22 | prerun=>12% | 49† | 34.7 | -0.282 [-0.486,-0.047] | -2.85 | -0.216 |
| C | p1_3 | bear22 | fno=F&O | 32† | 40.6 | +0.064 [-0.372,+0.496] | +0.15 | -0.068 |
| C | p1_3 | bear22 | fno=cash | 262 | 39.3 | -0.150 [-0.287,-0.008] | -1.45 | -0.074 |
| C | p1_3 | bear22 | breadth=low | 93† | 47.3 | +0.054 [-0.133,+0.224] | +0.09 | -0.210 |
| C | p1_3 | bear22 | breadth=mid | 102 | 40.2 | -0.112 [-0.362,+0.160] | -1.58 | -0.108 |
| C | p1_3 | bear22 | breadth=high | 99† | 31.3 | -0.313 [-0.534,-0.025] | -2.24 | +0.091 |

## catalyst_all (Q1 FY27 season, Jul-Sep 2026): all
| strat | exit | period | slice | N | win% | net mean R [CI95] | net ret % | mkt-rel R |
|---|---|---|---|---|---|---|---|---|
| A | hold5 | full | all=all | 154 | 45.5 | -0.006 [-0.145,+0.133] | +0.10 | -0.050 |
| A | p1_2trail | full | all=all | 154 | 43.5 | -0.032 [-0.167,+0.096] | -0.06 | -0.076 |
| A | p1_3 | full | all=all | 154 | 46.8 | -0.007 [-0.137,+0.123] | +0.10 | -0.055 |
| A | timestop | full | all=all | 154 | 35.7 | -0.104 [-0.214,+0.008] | -0.75 | -0.130 |
| A2 | hold5 | full | all=all | 165 | 43.6 | -0.038 [-0.166,+0.090] | -0.33 | -0.080 |
| A2 | p1_2trail | full | all=all | 165 | 43.0 | -0.093 [-0.222,+0.046] | -0.46 | -0.143 |
| A2 | p1_3 | full | all=all | 165 | 40.6 | -0.079 [-0.210,+0.058] | -0.53 | -0.123 |
| A2 | timestop | full | all=all | 165 | 37.0 | -0.088 [-0.191,+0.018] | -0.74 | -0.122 |
| B | hold5 | full | all=all | 69† | 46.4 | -0.045 [-0.300,+0.233] | -0.35 | -0.209 |
| B | p1_2trail | full | all=all | 69† | 58.0 | +0.083 [-0.148,+0.319] | +0.21 | -0.082 |
| B | p1_3 | full | all=all | 69† | 55.1 | +0.105 [-0.142,+0.366] | +0.23 | -0.054 |
| B | timestop | full | all=all | 69† | 31.9 | -0.051 [-0.317,+0.247] | -0.39 | -0.189 |
| C | hold5 | full | all=all | 295 | 46.4 | +0.074 [-0.056,+0.216] | +0.41 | -0.001 |
| C | p1_2trail | full | all=all | 295 | 49.8 | +0.036 [-0.088,+0.168] | +0.26 | -0.040 |
| C | p1_3 | full | all=all | 295 | 48.8 | +0.050 [-0.091,+0.186] | +0.34 | -0.026 |
| C | timestop | full | all=all | 295 | 35.3 | -0.029 [-0.137,+0.071] | -0.17 | -0.061 |

## catalyst_all: slices incl. quality, exit=hold5 and p1_3 (N>=30)
| strat | exit | period | slice | N | win% | net mean R [CI95] | net ret % | mkt-rel R |
|---|---|---|---|---|---|---|---|---|
| A | hold5 | full | circuit=not_locked | 144 | 43.1 | -0.029 [-0.177,+0.118] | -0.21 | -0.077 |
| A | hold5 | full | prerun=<=12% | 137 | 42.3 | -0.071 [-0.206,+0.070] | -0.40 | -0.123 |
| A | hold5 | full | fno=F&O | 33† | 39.4 | -0.177 [-0.424,+0.027] | -0.91 | -0.230 |
| A | hold5 | full | fno=cash | 121 | 47.1 | +0.041 [-0.117,+0.193] | +0.38 | -0.001 |
| A | hold5 | full | breadth=mid | 152 | 45.4 | -0.005 [-0.143,+0.141] | +0.05 | -0.052 |
| A | hold5 | full | quality=Weak | 46† | 39.1 | -0.181 [-0.301,-0.056] | -1.29 | -0.215 |
| A | hold5 | full | quality=Good | 52† | 57.7 | +0.244 [-0.065,+0.547] | +1.93 | +0.223 |
| A | hold5 | full | tier=100Cr+ | 116 | 44.8 | -0.007 [-0.165,+0.152] | +0.05 | -0.044 |
| A | p1_3 | full | circuit=not_locked | 144 | 44.4 | -0.031 [-0.167,+0.101] | -0.25 | -0.083 |
| A | p1_3 | full | prerun=<=12% | 137 | 44.5 | -0.043 [-0.181,+0.101] | -0.22 | -0.099 |
| A | p1_3 | full | fno=F&O | 33† | 36.4 | -0.086 [-0.378,+0.212] | -0.55 | -0.144 |
| A | p1_3 | full | fno=cash | 121 | 49.6 | +0.014 [-0.119,+0.140] | +0.27 | -0.031 |
| A | p1_3 | full | breadth=mid | 152 | 46.7 | -0.006 [-0.146,+0.120] | +0.05 | -0.056 |
| A | p1_3 | full | quality=Weak | 46† | 39.1 | -0.142 [-0.302,+0.015] | -1.15 | -0.177 |
| A | p1_3 | full | quality=Good | 52† | 61.5 | +0.222 [-0.038,+0.486] | +1.82 | +0.192 |
| A | p1_3 | full | tier=100Cr+ | 116 | 47.4 | -0.023 [-0.177,+0.160] | -0.04 | -0.065 |
| A2 | hold5 | full | circuit=not_locked | 146 | 41.8 | -0.044 [-0.185,+0.112] | -0.39 | -0.094 |
| A2 | hold5 | full | prerun=<=12% | 146 | 41.8 | -0.078 [-0.213,+0.059] | -0.70 | -0.126 |
| A2 | hold5 | full | fno=F&O | 33† | 33.3 | -0.088 [-0.418,+0.230] | -0.71 | -0.143 |
| A2 | hold5 | full | fno=cash | 132 | 46.2 | -0.025 [-0.155,+0.088] | -0.24 | -0.064 |
| A2 | hold5 | full | breadth=mid | 163 | 43.6 | -0.033 [-0.159,+0.095] | -0.35 | -0.078 |
| A2 | hold5 | full | quality=Weak | 46† | 39.1 | -0.104 [-0.303,+0.173] | -1.22 | -0.143 |
| A2 | hold5 | full | quality=Good | 55† | 56.4 | +0.167 [-0.093,+0.414] | +1.35 | +0.139 |
| A2 | hold5 | full | tier=100Cr+ | 126 | 44.4 | -0.066 [-0.219,+0.092] | -0.54 | -0.101 |
| A2 | p1_3 | full | circuit=not_locked | 146 | 38.4 | -0.100 [-0.248,+0.043] | -0.79 | -0.151 |
| A2 | p1_3 | full | prerun=<=12% | 146 | 39.0 | -0.110 [-0.239,+0.030] | -0.81 | -0.162 |
| A2 | p1_3 | full | fno=F&O | 33† | 33.3 | -0.134 [-0.478,+0.206] | -0.98 | -0.201 |
| A2 | p1_3 | full | fno=cash | 132 | 42.4 | -0.065 [-0.199,+0.051] | -0.42 | -0.104 |
| A2 | p1_3 | full | breadth=mid | 163 | 40.5 | -0.076 [-0.206,+0.058] | -0.57 | -0.123 |
| A2 | p1_3 | full | quality=Weak | 46† | 34.8 | -0.135 [-0.353,+0.108] | -1.41 | -0.180 |
| A2 | p1_3 | full | quality=Good | 55† | 52.7 | +0.103 [-0.133,+0.338] | +0.90 | +0.076 |
| A2 | p1_3 | full | tier=100Cr+ | 126 | 42.1 | -0.115 [-0.270,+0.046] | -0.76 | -0.153 |
| B | hold5 | full | circuit=not_locked | 68† | 47.1 | -0.030 [-0.288,+0.236] | -0.29 | -0.198 |
| B | hold5 | full | prerun=<=12% | 64† | 50.0 | +0.025 [-0.230,+0.299] | -0.01 | -0.152 |
| B | hold5 | full | fno=cash | 47† | 44.7 | -0.116 [-0.430,+0.275] | -0.61 | -0.233 |
| B | hold5 | full | breadth=mid | 69† | 46.4 | -0.045 [-0.303,+0.238] | -0.35 | -0.209 |
| B | hold5 | full | quality=Weak | 31† | 48.4 | -0.126 [-0.486,+0.302] | -0.62 | -0.310 |
| B | hold5 | full | tier=100Cr+ | 36† | 47.2 | +0.051 [-0.350,+0.476] | -0.14 | -0.156 |
| B | p1_3 | full | circuit=not_locked | 68† | 55.9 | +0.122 [-0.138,+0.394] | +0.30 | -0.041 |
| B | p1_3 | full | prerun=<=12% | 64† | 57.8 | +0.178 [-0.060,+0.446] | +0.58 | +0.009 |
| B | p1_3 | full | fno=cash | 47† | 57.4 | +0.111 [-0.209,+0.403] | +0.31 | +0.010 |
| B | p1_3 | full | breadth=mid | 69† | 55.1 | +0.105 [-0.142,+0.373] | +0.23 | -0.054 |
| B | p1_3 | full | quality=Weak | 31† | 48.4 | -0.172 [-0.471,+0.152] | -0.82 | -0.331 |
| B | p1_3 | full | tier=100Cr+ | 36† | 52.8 | +0.111 [-0.311,+0.572] | +0.13 | -0.100 |
| C | hold5 | full | circuit=not_locked | 283 | 46.3 | +0.067 [-0.057,+0.210] | +0.36 | -0.008 |
| C | hold5 | full | prerun=<=12% | 268 | 47.0 | +0.088 [-0.048,+0.233] | +0.40 | +0.011 |
| C | hold5 | full | fno=F&O | 72† | 52.8 | +0.054 [-0.262,+0.493] | +0.25 | -0.071 |
| C | hold5 | full | fno=cash | 223 | 44.4 | +0.081 [-0.062,+0.222] | +0.47 | +0.021 |
| C | hold5 | full | breadth=mid | 294 | 46.6 | +0.076 [-0.053,+0.217] | +0.44 | +0.001 |
| C | hold5 | full | quality=Weak | 118 | 42.4 | +0.019 [-0.173,+0.236] | -0.15 | -0.062 |
| C | hold5 | full | quality=Ok | 48† | 47.9 | +0.081 [-0.170,+0.393] | +1.19 | +0.018 |
| C | hold5 | full | quality=Good | 85† | 55.3 | +0.215 [-0.017,+0.440] | +1.13 | +0.151 |
| C | hold5 | full | tier=10-30Cr | 43† | 44.2 | +0.152 [-0.198,+0.585] | +1.31 | +0.088 |
| C | hold5 | full | tier=30-100Cr | 70† | 42.9 | -0.003 [-0.264,+0.261] | +0.14 | -0.055 |
| C | hold5 | full | tier=100Cr+ | 182 | 48.4 | +0.085 [-0.102,+0.287] | +0.31 | -0.002 |
| C | p1_3 | full | circuit=not_locked | 283 | 48.4 | +0.046 [-0.089,+0.201] | +0.30 | -0.030 |
| C | p1_3 | full | prerun=<=12% | 268 | 49.6 | +0.068 [-0.060,+0.213] | +0.34 | -0.011 |
| C | p1_3 | full | fno=F&O | 72† | 48.6 | +0.005 [-0.284,+0.371] | +0.13 | -0.126 |
| C | p1_3 | full | fno=cash | 223 | 48.9 | +0.064 [-0.066,+0.213] | +0.40 | +0.006 |
| C | p1_3 | full | breadth=mid | 294 | 49.0 | +0.052 [-0.076,+0.195] | +0.36 | -0.024 |
| C | p1_3 | full | quality=Weak | 118 | 46.6 | -0.033 [-0.192,+0.120] | -0.26 | -0.118 |
| C | p1_3 | full | quality=Ok | 48† | 54.2 | +0.185 [-0.141,+0.527] | +1.58 | +0.129 |
| C | p1_3 | full | quality=Good | 85† | 52.9 | +0.168 [-0.088,+0.435] | +0.92 | +0.101 |
| C | p1_3 | full | tier=10-30Cr | 43† | 53.5 | +0.182 [-0.156,+0.577] | +1.36 | +0.120 |
| C | p1_3 | full | tier=30-100Cr | 70† | 42.9 | -0.024 [-0.266,+0.220] | +0.13 | -0.074 |
| C | p1_3 | full | tier=100Cr+ | 182 | 50.0 | +0.047 [-0.138,+0.236] | +0.17 | -0.042 |

## catalyst_ep (Q1 FY27 season, Jul-Sep 2026): all
| strat | exit | period | slice | N | win% | net mean R [CI95] | net ret % | mkt-rel R |
|---|---|---|---|---|---|---|---|---|
| A | hold5 | full | all=all | 72† | 48.6 | +0.004 [-0.165,+0.182] | +0.17 | -0.016 |
| A | p1_2trail | full | all=all | 72† | 44.4 | -0.025 [-0.190,+0.137] | +0.11 | -0.047 |
| A | p1_3 | full | all=all | 72† | 51.4 | +0.000 [-0.162,+0.167] | +0.29 | -0.025 |
| A | timestop | full | all=all | 72† | 37.5 | -0.100 [-0.221,+0.031] | -0.93 | -0.108 |
| A2 | hold5 | full | all=all | 83† | 45.8 | -0.059 [-0.207,+0.094] | -0.68 | -0.077 |
| A2 | p1_2trail | full | all=all | 83† | 48.2 | -0.061 [-0.212,+0.111] | -0.30 | -0.090 |
| A2 | p1_3 | full | all=all | 83† | 44.6 | -0.094 [-0.256,+0.070] | -0.79 | -0.113 |
| A2 | timestop | full | all=all | 83† | 43.4 | -0.084 [-0.240,+0.080] | -0.87 | -0.092 |
| B | hold5 | full | all=all | 6† | 33.3 | -0.482 n/a | -1.65 | -0.505 |
| B | p1_2trail | full | all=all | 6† | 50.0 | -0.178 n/a | -0.49 | -0.208 |
| B | p1_3 | full | all=all | 6† | 50.0 | -0.030 n/a | +0.16 | -0.060 |
| B | timestop | full | all=all | 6† | 33.3 | -0.315 n/a | -0.97 | -0.354 |
| C | hold5 | full | all=all | 57† | 40.4 | -0.001 [-0.251,+0.250] | -0.03 | -0.033 |
| C | p1_2trail | full | all=all | 57† | 43.9 | -0.079 [-0.257,+0.146] | -0.18 | -0.127 |
| C | p1_3 | full | all=all | 57† | 43.9 | -0.115 [-0.339,+0.134] | -0.61 | -0.148 |
| C | timestop | full | all=all | 57† | 29.8 | -0.038 [-0.244,+0.164] | -0.24 | -0.042 |

## catalyst_ep: slices incl. quality, exit=hold5 and p1_3 (N>=30)
| strat | exit | period | slice | N | win% | net mean R [CI95] | net ret % | mkt-rel R |
|---|---|---|---|---|---|---|---|---|
| A | hold5 | full | circuit=not_locked | 62† | 43.5 | -0.049 [-0.232,+0.161] | -0.55 | -0.074 |
| A | hold5 | full | prerun=<=12% | 64† | 43.8 | -0.113 [-0.250,+0.053] | -0.85 | -0.135 |
| A | hold5 | full | fno=cash | 58† | 51.7 | +0.037 [-0.184,+0.254] | +0.42 | +0.028 |
| A | hold5 | full | breadth=mid | 71† | 47.9 | -0.009 [-0.170,+0.164] | +0.03 | -0.030 |
| A | hold5 | full | quality=Good | 36† | 55.6 | +0.086 [-0.181,+0.360] | +1.25 | +0.084 |
| A | hold5 | full | tier=100Cr+ | 64† | 45.3 | -0.032 [-0.175,+0.124] | -0.05 | -0.050 |
| A | p1_3 | full | circuit=not_locked | 62† | 46.8 | -0.054 [-0.211,+0.143] | -0.48 | -0.085 |
| A | p1_3 | full | prerun=<=12% | 64† | 46.9 | -0.090 [-0.241,+0.090] | -0.49 | -0.117 |
| A | p1_3 | full | fno=cash | 58† | 55.2 | +0.023 [-0.192,+0.220] | +0.49 | +0.009 |
| A | p1_3 | full | breadth=mid | 71† | 50.7 | -0.012 [-0.179,+0.160] | +0.15 | -0.039 |
| A | p1_3 | full | quality=Good | 36† | 61.1 | +0.081 [-0.176,+0.323] | +1.19 | +0.071 |
| A | p1_3 | full | tier=100Cr+ | 64† | 48.4 | -0.031 [-0.191,+0.145] | +0.11 | -0.052 |
| A2 | hold5 | full | circuit=not_locked | 64† | 42.2 | -0.081 [-0.250,+0.097] | -0.90 | -0.107 |
| A2 | hold5 | full | prerun=<=12% | 73† | 42.5 | -0.140 [-0.260,-0.014] | -1.40 | -0.159 |
| A2 | hold5 | full | fno=cash | 69† | 47.8 | -0.062 [-0.255,+0.103] | -0.73 | -0.072 |
| A2 | hold5 | full | breadth=mid | 82† | 45.1 | -0.063 [-0.204,+0.085] | -0.73 | -0.081 |
| A2 | hold5 | full | quality=Good | 39† | 53.8 | -0.006 [-0.217,+0.215] | +0.15 | -0.013 |
| A2 | hold5 | full | tier=100Cr+ | 74† | 44.6 | -0.093 [-0.235,+0.046] | -0.85 | -0.108 |
| A2 | p1_3 | full | circuit=not_locked | 64† | 40.6 | -0.148 [-0.320,+0.056] | -1.47 | -0.173 |
| A2 | p1_3 | full | prerun=<=12% | 73† | 42.5 | -0.155 [-0.282,-0.007] | -1.30 | -0.175 |
| A2 | p1_3 | full | fno=cash | 69† | 46.4 | -0.094 [-0.289,+0.085] | -0.80 | -0.105 |
| A2 | p1_3 | full | breadth=mid | 82† | 43.9 | -0.101 [-0.257,+0.071] | -0.89 | -0.121 |
| A2 | p1_3 | full | quality=Good | 39† | 51.3 | -0.038 [-0.265,+0.191] | -0.04 | -0.045 |
| A2 | p1_3 | full | tier=100Cr+ | 74† | 44.6 | -0.118 [-0.261,+0.033] | -0.85 | -0.133 |
| C | hold5 | full | circuit=not_locked | 45† | 37.8 | -0.062 [-0.365,+0.284] | -0.48 | -0.082 |
| C | hold5 | full | prerun=<=12% | 48† | 37.5 | -0.017 [-0.293,+0.244] | -0.28 | -0.039 |
| C | hold5 | full | fno=cash | 51† | 39.2 | +0.008 [-0.200,+0.225] | -0.01 | -0.035 |
| C | hold5 | full | breadth=mid | 56† | 41.1 | +0.010 [-0.237,+0.269] | +0.08 | -0.023 |
| C | hold5 | full | tier=100Cr+ | 49† | 40.8 | -0.033 [-0.313,+0.243] | -0.02 | -0.064 |
| C | p1_3 | full | circuit=not_locked | 45† | 40.0 | -0.186 [-0.461,+0.146] | -1.10 | -0.207 |
| C | p1_3 | full | prerun=<=12% | 48† | 41.7 | -0.112 [-0.346,+0.143] | -0.75 | -0.137 |
| C | p1_3 | full | fno=cash | 51† | 45.1 | -0.115 [-0.297,+0.093] | -0.63 | -0.156 |
| C | p1_3 | full | breadth=mid | 56† | 44.6 | -0.106 [-0.316,+0.166] | -0.51 | -0.139 |
| C | p1_3 | full | tier=100Cr+ | 49† | 44.9 | -0.126 [-0.376,+0.151] | -0.38 | -0.159 |


Dagger = N<100. Full per-cell data (all N, median R, gross R, rel-R CI, median-IDX variant) is in the JSON.
