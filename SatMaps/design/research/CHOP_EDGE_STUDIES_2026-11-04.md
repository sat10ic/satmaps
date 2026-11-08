# R3 fix status: 2022 verified; full rerun not launched after RAM timeout

Attribution-ID: attr-satmaps-ds-r3-fix-20261107-001

The fresh execution passed all 24 research tests. A1d/A5a/A5c completed the 2022 verification with zero extreme-R, micro-risk and flat-entry counts. Corrected mean R is -0.351276 / -0.192158 / -0.250625 respectively. The full study did not launch: all 37 RAM checks over 180.02345 minutes were below 6000 MB (range 3134-5446 MB). Full-study top five, out-of-episode, ablation, portfolio, residual-alpha and forward-candidate results were not recomputed; runtime and peak RAM are unmeasured. Current evidence is in `R3_FIX_RERUN_2026-11-07.md` and `design/data/diagnostics/r3_full_rerun_receipt_2026-11-07.json`. Legacy study rankings below remain superseded draft findings.

## Historical record from the earlier blocked session

The required Python executable returned `Access is denied` for both stdin execution and the requested pytest command. No test, 2022 rerun, full study, ablation, residual-alpha rerun, or forward-candidate update was executed in this session. The legacy results below this status section are unverified and must not be used as corrected findings.

## Reproduction review (10 lines)

1. Read the complete fix brief and final three-fault addendum.
2. Parsed the existing reproduction JSON; reviewed A1d/A5a/A5c summaries.
3. A1d has 157 diagnostic rows across worst25, best25, and rowsWithWindowCA; none lack an item-1 field.
4. A5c has 93 such diagnostic rows; none lack an item-1 field; these groups overlap and are not full trade exports.
5. LIQUIDETF repeats -698.6018R with entry 1000, stop 999.9892, ADR20 0.00215%, and no window action.
6. KEEPLEARN and 4THDIM examples have rawHigh == rawLow == rawClose at entry; KEEPLEARN's extreme has no window action.
7. RAJRILTD's +473.3602R example enters at 8.45 with stop 8.30, exits at 79.8029, and flags 2022-10-25/2022-11-16.
8. Those dates identify heuristic events, not verified split/bonus names or ratios; a corporate-action identity remains unverified.
9. The supplied simulator already fixes the entry-day scale across exits; RAJRILTD's exit is approximately adjClose(exit) times scale(entry), so the dump alone does not prove a remaining per-bar scale mix.
10. The dump differs from the original fingerprint (-750.996R/+734.03R); it supports pinned instruments, locked fills, and missed whole-window action exclusions.

## Source changes; runtime verification pending

Research simulator entries now refuse flat high/low bars for every entry kind, either circuit lock direction, and exact-session exchange price-band limits. Current 2026-11-07 bands are not projected into earlier years. The feed has null absolute limits in inspected rows, so historical band-limit coverage remains a gap.

The study uses `data.load_etf_symbols`, excludes ADR20 below 0.5%, risk below 0.25 ADR in price terms, and risk below 0.1% of entry. A5 tracks the fraction of locked listing sessions as of each signal and excludes candidates above 50%; unverified first-appearance fallback names no longer receive an IPO age. Listing age uses observed sessions. Exclusion counts are emitted by reason. Whole-window flagged actions now exclude trades, in addition to the existing two-session endpoint guard. Entry-basis simulator pricing and the absolute-60R anomaly guard remain in place. Clean statistics assert zero extreme-R, micro-risk and flat-entry counts.

Regression source includes split/no-split equivalence, constant-scale target path, pinned-instrument exclusion, non-null best/worst symbols, every entry kind on flat bars, exact-session band limits, whole-window actions, ETF/locked-cohort exclusion, and unflagged extreme-R anomaly routing. Corrected the split fixture's symbol from SPLIT to X so it matches the signal. None of these tests ran here.

## E4_2022 before / after

Before values below come from the existing 2022 reproduction, not the different-sized legacy draft. The verification runner now preserves that distinction.

| Variant | Before n | Mean R | Min R | Max R | CA excluded | absRgt60 | riskPctLt01 | After |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| A1d | 11309 | -0.935803 | -698.6018 | 9.1939 | 479 | 16 | 89 | NOT RUN |
| A5a | 487 | 11.300343 | -13.1780 | 417.6346 | 28 | 29 | 0 | NOT RUN |
| A5c | 488 | 9.947560 | -5.6814 | 473.3602 | 27 | 15 | 0 | NOT RUN |

The reproduction's absRgt60 count describes extreme rows before filtering, not a completed anomaly-routing result. After exclusion totals, means and bounds remain unknown.

## Rerun gate and remaining work

Available RAM measured with Get-Counter: 4437 MB, below the required 6000 MB. Full study not started; no RAM polling wait was undertaken because Python execution is independently denied. Full-study runtime and peak memory are unmeasured. The top five, out-of-episode headline, ablation headline, residual-alpha output, forward-candidate changes and complete original-brief coverage remain pending. Existing DVWAP120 and IGARCH-style proxy axes were found in source; no fresh results validate them.

Tests attempted from the repository root:

```powershell
& 'C:/Users/satta/AppData/Local/Programs/Python/Python314/python.exe' -m pytest SatMaps/tools/research/alpha/tests -p no:cacheprovider --basetemp SatMaps/design/agent_briefs/_pyt_ds_r3fix
```

Result: `Program 'python.exe' failed to run: Access is denied`.

No product code, public data, nightly, git, environment secrets, process control, or interpreter/permission workaround was used. Original supporting-study documents have not all been reread; their full compliance audit remains pending with execution. This is an unverified patch, not a completed research rerun.

---

# Legacy chop-edge studies: unverified draft retained for comparison

Attribution-ID: attr-satmaps-ds-r3-chop-studies-20261104-001

Generated 2026-11-05T06:26:00+05:30. Analysis only; no product code changed. Pre-registration: `design/data/alpha_cache/chop_variants_prereg_2026-11-04.json` (33 variants, written before any family run).

## 0. The chop edge book (plain English, ranked)

Ranking uses matched-twin lift and the out-of-episode record; no variant is promoted on its pooled mean alone. Verdict words only: PROMISING-IN-STATE / WEAK-IN-STATE / UNPROVEN / INSUFFICIENT-N. Never REJECTED.

| # | Family / variant | Where it pays (best pre-registered cell) | Pooled expectancy | Twin lift [95% CI] | Portfolio 1% CAGR / max DD | What forward paper must confirm |
|---|---|---|---|---|---|---|
| 1 | A5 / A5c | breadth_label=CONTRACTING|adr_tier=adr_L (n=134, shrunk lift +31.01R, q=0.00) | +18.55R (n=696) | +19.50R [+13.87, +24.56] | +4.4% / 21.0% | same sign and lift on the next 20-40 forward signals, net of tier costs, in the stated state |
| 2 | A5 / A5a | breadth_label=CONTRACTING|adr_tier=adr_L (n=134, shrunk lift +31.01R, q=0.00) | +13.03R (n=723) | +8.93R [+7.24, +10.43] | +1.0% / 20.3% | same sign and lift on the next 20-40 forward signals, net of tier costs, in the stated state |
| 3 | A2 / A2c | close_gt_avg (n=84, shrunk lift +5.01R, q=0.00) | -1.72R (n=86) | +6.93R [+2.29, +11.17] | +2.7% / 4.0% | same sign and lift on the next 20-40 forward signals, net of tier costs, in the stated state |
| 4 | A2 / A2b | close_gt_avg (n=84, shrunk lift +5.01R, q=0.00) | -0.72R (n=119) | +4.20R [+0.48, +7.49] | +3.4% / 5.7% | same sign and lift on the next 20-40 forward signals, net of tier costs, in the stated state |
| 5 | A5 / A5b | breadth_label=CONTRACTING|adr_tier=adr_L (n=134, shrunk lift +31.01R, q=0.00) | -0.07R (n=429) | +3.00R [+2.22, +3.83] | -1.5% / 31.4% | same sign and lift on the next 20-40 forward signals, net of tier costs, in the stated state |

## 1. Definitions and episodes

* **CHOP-R**: as-of router state is CHOPPY.
* **CHOP-B**: breadth label CONTRACTING or NEUTRAL **and** the equal-weight index below its 50-session mean.
* **CHOP-any**: CHOP-R or CHOP-B. The union is the simulation calendar; the lenses are reported separately.

Sessions 4,045; CHOP-R 1,888; CHOP-B 1,341; CHOP-any 2,158.

| Episode | Start | End | Chop sessions (union) |
|---|---|---|---|
| E1_2011 | 2011-01-01 | 2011-12-31 | 144 |
| E2_2015_16 | 2015-01-01 | 2016-12-31 | 271 |
| E3_2018_19 | 2018-01-01 | 2019-12-31 | 356 |
| E4_2022 | 2022-01-01 | 2022-12-31 | 195 |
| E5_2025_26 | 2025-01-01 | 2026-11-04 | 380 |

The five windows are pre-registered from the brief. Contiguous runs are broader (the 2019-2020 run continues into the COVID recovery); fixed windows keep the walk-forward ordering honest.

## 2. Data reconciliation

* **ADR definition.** The panel and every stop/band use `adr20Pct` = mean(High-Low over the prior 20 bars) / today's close * 100. `web/tools/adr.py` is the same definition with a split guard; raw mean(H/L-1) is a different estimator and is **not** used. Reconciliation on five symbols:

| Symbol | Panel ADR% | adr.py ADR% | raw mean(H/L-1)% | panel / adr.py |
|---|---|---|---|---|

* **IPO cohort.** 892 mainboard names vs the brief's expected ~800. The master has 1656 mainboard listing dates in the window; the filter keeps first bars within 21 calendar days, first-session traded value >= Rs 10 Cr, first-day range >= 3%, and excludes 572 SME names. The match is a plausibility check, not proof that every name is an IPO.

* **Corporate actions.** 85 block-absorption events found. Trades whose entry or exit window is within 2 sessions of a flagged corporate-action event are excluded from every per-trade statistic; the count is in the variant table. The adjustment is heuristic (40,361 flagged events), so this is a guard, not a clean economic series.

## 3. Variant results (net tier costs; CHOP-any)

| Variant | Family | N | Mean R | Median R | Win % | Payoff | Risk % | Twin lift R | CI lo | CI hi | CA excluded | Max / min R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| A1a | A1 | 8736 | -0.48 | -0.50 | 13.4% | 1.41 | 5.11 | +0.13 | +0.11 | +0.16 | 628 | +13.0 / -57.8 |
| A1b | A1 | 6339 | -0.47 | -0.45 | 14.7% | 1.24 | 5.21 | +0.14 | +0.11 | +0.16 | 471 | +13.0 / -57.8 |
| A1c | A1 | 6655 | -0.48 | -0.50 | 13.8% | 1.40 | 5.31 | +0.17 | +0.15 | +0.19 | 480 | +13.0 / -57.8 |
| A1d | A1 | 13994 | -1.18 | -0.49 | 14.5% | 0.61 | 5.30 | +0.17 | +0.15 | +0.18 | 1038 | +13.0 / -751.0 |
| A1e | A1 | 8487 | -0.34 | -1.07 | 40.3% | 0.83 | 5.10 | +0.12 | +0.08 | +0.15 | 877 | +37.8 / -73.1 |
| A1f | A1 | 8692 | -0.26 | -0.52 | 19.0% | 2.54 | 5.12 | +0.13 | +0.05 | +0.19 | 672 | +56.1 / -57.8 |
| A1g | A1 | 8702 | -0.35 | -0.53 | 17.9% | 2.08 | 5.12 | +0.19 | +0.15 | +0.22 | 662 | +28.0 / -57.8 |
| A1h | A1 | 8717 | -0.42 | -0.70 | 17.7% | 2.06 | 3.95 | +0.09 | +0.05 | +0.12 | 647 | +29.2 / -94.0 |
| A1i | A1 | 8700 | -0.26 | -0.52 | 19.3% | 2.45 | 5.12 | +0.16 | +0.10 | +0.21 | 664 | +56.1 / -57.8 |
| A2a | A2 | 237 | +0.15 | -0.75 | 39.7% | 1.58 | 1.22 | +2.86 | +1.21 | +4.23 | 8 | +61.7 / -327.6 |
| A2b | A2 | 119 | -0.72 | -0.42 | 46.2% | 1.03 | 1.09 | +4.20 | +0.48 | +7.49 | 5 | +61.7 / -327.6 |
| A2c | A2 | 86 | -1.72 | -0.36 | 47.7% | 0.87 | 1.06 | +6.93 | +2.29 | +11.17 | 2 | +61.7 / -327.6 |
| A2d | A2 | 236 | -3.48 | -1.60 | 22.9% | 1.80 | 1.22 | -2.42 | -5.44 | +0.29 | 9 | +106.5 / -327.6 |
| A2e | A2 | 237 | -1.53 | -0.50 | 23.2% | 0.77 | 2.11 | +0.14 | -0.17 | +0.46 | 8 | +3.7 / -164.3 |
| A2f | A2 | 237 | -3.77 | -0.87 | 3.0% | 0.24 | 1.22 | -0.49 | -0.76 | -0.19 | 8 | +2.1 / -327.6 |
| A3a | A3 | 8 | -0.26 | -0.28 | 12.5% | 0.50 | 14.35 | n/a | n/a | n/a | 2 | +0.2 / -0.6 |
| A3b | A3 | 5 | -0.28 | -0.29 | 20.0% | 0.40 | 11.14 | n/a | n/a | n/a | 1 | +0.2 / -0.6 |
| A3c | A3 | 10 | -0.18 | -0.28 | 20.0% | 1.33 | 12.92 | n/a | n/a | n/a | 2 | +0.7 / -0.6 |
| A3d | A3 | 8 | -0.24 | -0.25 | 12.5% | 0.06 | 14.35 | -0.37 | -0.37 | -0.37 | 2 | +0.0 / -0.5 |
| A3e | A3 | 9 | -0.85 | -1.07 | 11.1% | 0.83 | 4.32 | n/a | n/a | n/a | 1 | +0.9 / -1.2 |
| A4a | A4 | 51 | -0.21 | -0.29 | 25.5% | 1.43 | 4.92 | +0.26 | +0.01 | +0.54 | 3 | +2.2 / -1.3 |
| A4b | A4 | 51 | -0.34 | -0.48 | 25.5% | 1.16 | 3.80 | -0.46 | -0.84 | -0.01 | 3 | +2.4 / -1.6 |
| A4c | A4 | 43 | -0.26 | -0.45 | 23.3% | 1.44 | 4.60 | +0.05 | -0.23 | +0.27 | 3 | +2.2 / -1.3 |
| A4d | A4 | 51 | -0.22 | -0.30 | 29.4% | 1.11 | 4.92 | -0.32 | -0.69 | +0.21 | 3 | +2.2 / -1.3 |
| A5a | A5 | 723 | +13.03 | -0.73 | 36.0% | 32.72 | 8.18 | +8.93 | +7.24 | +10.43 | 52 | +417.6 / -13.2 |
| A5b | A5 | 429 | -0.07 | -0.77 | 28.2% | 2.49 | 7.16 | +3.00 | +2.22 | +3.83 | 45 | +61.2 / -1232.8 |
| A5c | A5 | 696 | +18.55 | -1.01 | 30.6% | 52.17 | 5.97 | +19.50 | +13.87 | +24.56 | 79 | +734.0 / -19.4 |
| A5d | A5 | 0 | n/a | n/a | n/a | n/a | n/a | n/a | n/a | n/a | 0 | n/a / n/a |
| A7a | A7 | 13834 | -0.49 | -1.29 | 23.5% | 1.70 | 2.55 | +0.14 | +0.08 | +0.21 | 597 | +7.6 / -24.6 |
| A7b | A7 | 7662 | -0.49 | -1.29 | 23.2% | 1.74 | 2.55 | +0.18 | +0.08 | +0.29 | 330 | +6.5 / -24.6 |
| A7c | A7 | 13391 | +0.99 | -0.87 | 24.5% | 7.02 | 7.10 | +0.49 | +0.21 | +0.75 | 1040 | +286.8 / -111.1 |
| A9a | A9 | 0 | n/a | n/a | n/a | n/a | n/a | n/a | n/a | n/a | 0 | n/a / n/a |
| A9b | A9 | 0 | n/a | n/a | n/a | n/a | n/a | n/a | n/a | n/a | 0 | n/a / n/a |

**Tight-stop variants and the practitioner payoff benchmark.** The 0.3%/0.5% columns are equity % per trade at a fixed risk budget (R x risk). Luk's published payoff is 8.0x and Qullamaggie's 9.1x; ours are shown beside them, not substituted for them.

| Variant | Mechanics | N | Payoff | Risk % | Equity %/trade at 0.3% | Equity %/trade at 0.5% | Mean R | Twin lift |
|---|---|---|---|---|---|---|---|---|
| A1g | U&R 21-EMA, X-LUK exits (15% at +4R, BE, 9-EMA trail) | 8702 | 2.08 | 5.12 | -0.10 | -0.17 | -0.35 | +0.19 |
| A1h | U&R 21-EMA, tight stop at reclaim-bar low, X-LUK exits | 8717 | 2.06 | 3.95 | -0.13 | -0.21 | -0.42 | +0.09 |
| A1i | U&R 21-EMA, Kalman level/velocity trail with gap re-init | 8700 | 2.45 | 5.12 | -0.08 | -0.13 | -0.26 | +0.16 |
| A2e | Washout -1.5 ADR, tight stop at signal-bar low, X-LUK exits | 237 | 0.77 | 2.11 | -0.46 | -0.77 | -1.53 | +0.14 |
| A2f | Washout -1.5 ADR, X-LUK exits | 237 | 0.24 | 1.22 | -1.13 | -1.88 | -3.77 | -0.49 |
| A3e | dEP days 3-8, tight stop at trigger-bar low, X-LUK exits | 9 | 0.83 | 4.32 | -0.25 | -0.42 | -0.85 | n/a |
| A4b | DDR20 top tercile + RS new high before price, tight stop, X-LUK exits | 51 | 1.16 | 3.80 | -0.10 | -0.17 | -0.34 | -0.46 |
| A4d | DDR20 top tercile + RS new high, X-LUK exits | 51 | 1.11 | 4.92 | -0.07 | -0.11 | -0.22 | -0.32 |
| A5c | IPO d15-75, tight stop at breakout-bar low, X-LUK exits | 696 | 52.17 | 5.97 | +5.57 | +9.28 | +18.55 | +19.50 |
| A7c | Pivot breakout 20-day high, tight stop at breakout-bar low, X-LUK exits | 13391 | 7.02 | 7.10 | +0.30 | +0.50 | +0.99 | +0.49 |
| A9b | Block absorption tight stop at reclaim-bar low, X-LUK exits | 0 | n/a | n/a | n/a | n/a | n/a | n/a |

## 4. Per-episode walk-forward (headline = out-of-episode)

| Family | OOS N | OOS mean R | OOS twin lift | CI lo | CI hi | In-sample N | In-sample mean R |
|---|---|---|---|---|---|---|---|
| A1 | 0 | n/a | n/a | n/a | n/a | 8692 | -0.26 |
| A2 | 0 | n/a | n/a | n/a | n/a | 237 | +0.15 |
| A3 | 0 | n/a | n/a | n/a | n/a | 10 | -0.18 |
| A4 | 0 | n/a | n/a | n/a | n/a | 51 | -0.21 |
| A5 | 0 | n/a | n/a | n/a | n/a | 696 | +18.55 |
| A7 | 0 | n/a | n/a | n/a | n/a | 13391 | +0.99 |
| A9 | 0 | n/a | n/a | n/a | n/a | 0 | n/a |

**A1**
| Episode | Chosen variant | N | Mean R | Twin lift | Fit-window mean R |
|---|---|---|---|---|---|
| E2_2015_16 | None | 0 | n/a | n/a | n/a |
| E3_2018_19 | None | 0 | n/a | n/a | n/a |
| E4_2022 | None | 0 | n/a | n/a | n/a |
| E5_2025_26 | A1f | 0 | n/a | n/a | -0.26 |

**A2**
| Episode | Chosen variant | N | Mean R | Twin lift | Fit-window mean R |
|---|---|---|---|---|---|
| E2_2015_16 | None | 0 | n/a | n/a | n/a |
| E3_2018_19 | None | 0 | n/a | n/a | n/a |
| E4_2022 | None | 0 | n/a | n/a | n/a |
| E5_2025_26 | A2a | 0 | n/a | n/a | +0.15 |

**A3**
| Episode | Chosen variant | N | Mean R | Twin lift | Fit-window mean R |
|---|---|---|---|---|---|
| E2_2015_16 | None | 0 | n/a | n/a | n/a |
| E3_2018_19 | None | 0 | n/a | n/a | n/a |
| E4_2022 | None | 0 | n/a | n/a | n/a |
| E5_2025_26 | A3c | 0 | n/a | n/a | -0.18 |

**A4**
| Episode | Chosen variant | N | Mean R | Twin lift | Fit-window mean R |
|---|---|---|---|---|---|
| E2_2015_16 | None | 0 | n/a | n/a | n/a |
| E3_2018_19 | None | 0 | n/a | n/a | n/a |
| E4_2022 | None | 0 | n/a | n/a | n/a |
| E5_2025_26 | A4a | 0 | n/a | n/a | -0.21 |

**A5**
| Episode | Chosen variant | N | Mean R | Twin lift | Fit-window mean R |
|---|---|---|---|---|---|
| E2_2015_16 | None | 0 | n/a | n/a | n/a |
| E3_2018_19 | None | 0 | n/a | n/a | n/a |
| E4_2022 | None | 0 | n/a | n/a | n/a |
| E5_2025_26 | A5c | 0 | n/a | n/a | +18.55 |

**A7**
| Episode | Chosen variant | N | Mean R | Twin lift | Fit-window mean R |
|---|---|---|---|---|---|
| E2_2015_16 | None | 0 | n/a | n/a | n/a |
| E3_2018_19 | None | 0 | n/a | n/a | n/a |
| E4_2022 | None | 0 | n/a | n/a | n/a |
| E5_2025_26 | A7c | 0 | n/a | n/a | +0.99 |

**A9**
| Episode | Chosen variant | N | Mean R | Twin lift | Fit-window mean R |
|---|---|---|---|---|---|
| E2_2015_16 | None | 0 | n/a | n/a | n/a |
| E3_2018_19 | None | 0 | n/a | n/a | n/a |
| E4_2022 | None | 0 | n/a | n/a | n/a |
| E5_2025_26 | None | 0 | n/a | n/a | n/a |

## 5. Portfolio simulation (chop sessions only; cash outside chop measured)

| Variant | 1% CAGR | 1% max DD | 1% MAR | 1% payoff | 1% cash | 1% streak | 2% CAGR | 2% max DD | 2% MAR | 2% cash | 2% streak |
|---|---|---|---|---|---|---|---|---|---|---|---|
| A1a | -3.8% | 48.1% | -0.08 | 1.76 | 97.5% | 24 | -3.9% | 48.7% | -0.08 | 97.1% | 31 |
| A1b | -4.2% | 50.2% | -0.08 | 1.49 | 97.5% | 23 | -4.5% | 53.4% | -0.08 | 97.0% | 19 |
| A1c | -4.7% | 54.5% | -0.09 | 1.57 | 97.5% | 26 | -4.4% | 51.9% | -0.08 | 97.0% | 36 |
| A1d | -6.0% | 64.4% | -0.09 | 0.67 | 97.7% | 35 | -5.7% | 62.8% | -0.09 | 97.1% | 28 |
| A1e | -3.0% | 40.8% | -0.07 | 0.89 | 96.2% | 14 | -3.5% | 46.4% | -0.08 | 95.7% | 18 |
| A1f | -0.8% | 21.9% | -0.04 | 2.88 | 97.0% | 34 | +0.2% | 23.9% | 0.01 | 96.4% | 35 |
| A1g | -1.9% | 31.3% | -0.06 | 2.39 | 97.1% | 38 | -0.9% | 30.8% | -0.03 | 96.6% | 41 |
| A1h | -2.4% | 38.2% | -0.06 | 1.92 | 97.0% | 31 | -0.0% | 31.9% | -0.00 | 96.1% | 24 |
| A1i | n/a | n/a | n/a | n/a | n/a | None | n/a | n/a | n/a | n/a | None |
| A2a | +2.7% | 7.6% | 0.36 | 0.95 | 100.0% | 9 | +2.7% | 10.3% | 0.26 | 100.0% | 9 |
| A2b | +3.4% | 5.7% | 0.59 | 0.79 | 100.0% | 7 | +3.6% | 6.8% | 0.53 | 100.0% | 7 |
| A2c | +2.7% | 4.0% | 0.69 | 0.69 | 100.0% | 4 | +2.9% | 4.0% | 0.73 | 100.0% | 4 |
| A2d | +0.2% | 25.2% | 0.01 | 1.37 | 99.1% | 13 | -0.4% | 27.0% | -0.01 | 99.1% | 11 |
| A2e | -1.0% | 15.9% | -0.06 | 0.46 | 100.0% | 17 | -1.1% | 19.2% | -0.06 | 100.0% | 17 |
| A2f | -2.7% | 35.2% | -0.08 | 0.08 | 100.0% | 33 | -3.0% | 39.1% | -0.08 | 100.0% | 41 |
| A3a | -0.1% | 1.7% | -0.06 | n/a | 99.9% | 6 | -0.2% | 3.9% | -0.06 | 99.9% | 7 |
| A3b | -0.1% | 1.5% | -0.06 | n/a | 100.0% | 4 | -0.2% | 3.0% | -0.06 | 100.0% | 4 |
| A3c | -0.1% | 2.4% | -0.04 | 2.21 | 99.9% | 7 | -0.2% | 5.2% | -0.04 | 99.8% | 8 |
| A3d | -0.1% | 1.4% | -0.06 | n/a | 99.9% | 6 | -0.2% | 3.3% | -0.06 | 99.9% | 7 |
| A3e | -0.4% | 5.9% | -0.06 | 0.85 | 99.9% | 5 | -0.7% | 11.3% | -0.07 | 99.8% | 5 |
| A4a | -0.3% | 9.6% | -0.03 | 1.48 | 99.5% | 15 | -0.1% | 8.5% | -0.02 | 99.3% | 13 |
| A4b | -0.5% | 11.8% | -0.05 | 1.05 | 99.2% | 13 | -0.1% | 10.0% | -0.01 | 98.9% | 12 |
| A4c | -0.3% | 10.6% | -0.03 | 1.49 | 99.5% | 15 | -0.2% | 9.5% | -0.02 | 99.2% | 13 |
| A4d | -0.5% | 11.3% | -0.04 | 1.15 | 99.2% | 13 | -0.1% | 9.3% | -0.01 | 98.9% | 6 |
| A5a | +1.0% | 20.3% | 0.05 | 45.74 | 97.5% | 12 | +2.2% | 28.9% | 0.07 | 95.9% | 12 |
| A5b | -1.5% | 31.4% | -0.05 | 3.94 | 97.7% | 13 | -1.2% | 37.2% | -0.03 | 96.8% | 11 |
| A5c | +4.4% | 21.0% | 0.21 | 73.48 | 96.4% | 13 | +7.1% | 39.6% | 0.18 | 95.0% | 10 |
| A5d | n/a | n/a | n/a | n/a | n/a | None | n/a | n/a | n/a | 100.0% | None |
| A7a | -13.5% | 90.3% | -0.15 | 1.72 | 98.3% | 25 | -13.1% | 89.8% | -0.15 | 98.3% | 16 |
| A7b | -13.2% | 89.9% | -0.15 | 1.84 | 98.3% | 15 | -12.8% | 89.3% | -0.14 | 98.3% | 15 |
| A7c | -1.6% | 36.7% | -0.04 | 11.55 | 96.8% | 17 | -2.1% | 50.8% | -0.04 | 95.9% | 13 |
| A9a | n/a | n/a | n/a | n/a | n/a | None | n/a | n/a | n/a | 100.0% | None |
| A9b | n/a | n/a | n/a | n/a | n/a | None | n/a | n/a | n/a | 100.0% | None |

Per-episode max drawdown (1% risk variant):

* **A1a**: E1_2011 DD 0.0% / CAGR +0.0%; E2_2015_16 DD 0.0% / CAGR +0.0%; E3_2018_19 DD 0.0% / CAGR +0.0%; E4_2022 DD 48.1% / CAGR -47.8%; E5_2025_26 DD 0.0% / CAGR +0.0%
* **A1b**: E1_2011 DD 0.0% / CAGR +0.0%; E2_2015_16 DD 0.0% / CAGR +0.0%; E3_2018_19 DD 0.0% / CAGR +0.0%; E4_2022 DD 50.2% / CAGR -50.5%; E5_2025_26 DD 0.0% / CAGR +0.0%
* **A1c**: E1_2011 DD 0.0% / CAGR +0.0%; E2_2015_16 DD 0.0% / CAGR +0.0%; E3_2018_19 DD 0.0% / CAGR +0.0%; E4_2022 DD 54.5% / CAGR -54.8%; E5_2025_26 DD 0.0% / CAGR +0.0%
* **A1d**: E1_2011 DD 0.0% / CAGR +0.0%; E2_2015_16 DD 0.0% / CAGR +0.0%; E3_2018_19 DD 0.0% / CAGR +0.0%; E4_2022 DD 64.4% / CAGR -64.3%; E5_2025_26 DD 0.0% / CAGR +0.0%
* **A1e**: E1_2011 DD 0.0% / CAGR +0.0%; E2_2015_16 DD 0.0% / CAGR +0.0%; E3_2018_19 DD 0.0% / CAGR +0.0%; E4_2022 DD 39.3% / CAGR -36.5%; E5_2025_26 DD 0.0% / CAGR +0.0%
* **A1f**: E1_2011 DD 0.0% / CAGR +0.0%; E2_2015_16 DD 0.0% / CAGR +0.0%; E3_2018_19 DD 0.0% / CAGR +0.0%; E4_2022 DD 21.9% / CAGR -12.0%; E5_2025_26 DD 0.0% / CAGR +0.0%
* **A1g**: E1_2011 DD 0.0% / CAGR +0.0%; E2_2015_16 DD 0.0% / CAGR +0.0%; E3_2018_19 DD 0.0% / CAGR +0.0%; E4_2022 DD 31.3% / CAGR -26.8%; E5_2025_26 DD 0.0% / CAGR +0.0%
* **A1h**: E1_2011 DD 0.0% / CAGR +0.0%; E2_2015_16 DD 0.0% / CAGR +0.0%; E3_2018_19 DD 0.0% / CAGR +0.0%; E4_2022 DD 38.2% / CAGR -33.2%; E5_2025_26 DD 0.0% / CAGR +0.0%
* **A2a**: E1_2011 DD 0.0% / CAGR +0.0%; E2_2015_16 DD 0.0% / CAGR +0.0%; E3_2018_19 DD 0.0% / CAGR +0.0%; E4_2022 DD 7.6% / CAGR +55.6%; E5_2025_26 DD 0.0% / CAGR +0.0%
* **A2b**: E1_2011 DD 0.0% / CAGR +0.0%; E2_2015_16 DD 0.0% / CAGR +0.0%; E3_2018_19 DD 0.0% / CAGR +0.0%; E4_2022 DD 5.7% / CAGR +72.8%; E5_2025_26 DD 0.0% / CAGR +0.0%
* **A2c**: E1_2011 DD 0.0% / CAGR +0.0%; E2_2015_16 DD 0.0% / CAGR +0.0%; E3_2018_19 DD 0.0% / CAGR +0.0%; E4_2022 DD 4.0% / CAGR +56.4%; E5_2025_26 DD 0.0% / CAGR +0.0%
* **A2d**: E1_2011 DD 0.0% / CAGR +0.0%; E2_2015_16 DD 0.0% / CAGR +0.0%; E3_2018_19 DD 0.0% / CAGR +0.0%; E4_2022 DD 25.2% / CAGR +3.4%; E5_2025_26 DD 0.0% / CAGR +0.0%
* **A2e**: E1_2011 DD 0.0% / CAGR +0.0%; E2_2015_16 DD 0.0% / CAGR +0.0%; E3_2018_19 DD 0.0% / CAGR +0.0%; E4_2022 DD 15.9% / CAGR -15.6%; E5_2025_26 DD 0.0% / CAGR +0.0%
* **A2f**: E1_2011 DD 0.0% / CAGR +0.0%; E2_2015_16 DD 0.0% / CAGR +0.0%; E3_2018_19 DD 0.0% / CAGR +0.0%; E4_2022 DD 35.2% / CAGR -36.0%; E5_2025_26 DD 0.0% / CAGR +0.0%
* **A3a**: E1_2011 DD 0.0% / CAGR +0.0%; E2_2015_16 DD 0.0% / CAGR +0.0%; E3_2018_19 DD 0.0% / CAGR +0.0%; E4_2022 DD 1.7% / CAGR -1.8%; E5_2025_26 DD 0.0% / CAGR +0.0%
* **A3b**: E1_2011 DD 0.0% / CAGR +0.0%; E2_2015_16 DD 0.0% / CAGR +0.0%; E3_2018_19 DD 0.0% / CAGR +0.0%; E4_2022 DD 1.5% / CAGR -1.6%; E5_2025_26 DD 0.0% / CAGR +0.0%
* **A3c**: E1_2011 DD 0.0% / CAGR +0.0%; E2_2015_16 DD 0.0% / CAGR +0.0%; E3_2018_19 DD 0.0% / CAGR +0.0%; E4_2022 DD 2.4% / CAGR -1.6%; E5_2025_26 DD 0.0% / CAGR +0.0%
* **A3d**: E1_2011 DD 0.0% / CAGR +0.0%; E2_2015_16 DD 0.0% / CAGR +0.0%; E3_2018_19 DD 0.0% / CAGR +0.0%; E4_2022 DD 1.4% / CAGR -1.5%; E5_2025_26 DD 0.0% / CAGR +0.0%
* **A3e**: E1_2011 DD 0.0% / CAGR +0.0%; E2_2015_16 DD 0.0% / CAGR +0.0%; E3_2018_19 DD 0.0% / CAGR +0.0%; E4_2022 DD 5.9% / CAGR -6.0%; E5_2025_26 DD 0.0% / CAGR +0.0%
* **A4a**: E1_2011 DD 0.0% / CAGR +0.0%; E2_2015_16 DD 0.0% / CAGR +0.0%; E3_2018_19 DD 0.0% / CAGR +0.0%; E4_2022 DD 9.1% / CAGR -3.8%; E5_2025_26 DD 0.0% / CAGR +0.0%
* **A4b**: E1_2011 DD 0.0% / CAGR +0.0%; E2_2015_16 DD 0.0% / CAGR +0.0%; E3_2018_19 DD 0.0% / CAGR +0.0%; E4_2022 DD 11.5% / CAGR -8.3%; E5_2025_26 DD 0.0% / CAGR +0.0%
* **A4c**: E1_2011 DD 0.0% / CAGR +0.0%; E2_2015_16 DD 0.0% / CAGR +0.0%; E3_2018_19 DD 0.0% / CAGR +0.0%; E4_2022 DD 10.2% / CAGR -5.1%; E5_2025_26 DD 0.0% / CAGR +0.0%
* **A4d**: E1_2011 DD 0.0% / CAGR +0.0%; E2_2015_16 DD 0.0% / CAGR +0.0%; E3_2018_19 DD 0.0% / CAGR +0.0%; E4_2022 DD 11.0% / CAGR -6.9%; E5_2025_26 DD 0.0% / CAGR +0.0%
* **A5a**: E1_2011 DD 0.0% / CAGR +0.0%; E2_2015_16 DD 0.0% / CAGR +0.0%; E3_2018_19 DD 0.0% / CAGR +0.0%; E4_2022 DD 20.3% / CAGR -3.3%; E5_2025_26 DD 0.0% / CAGR +0.0%
* **A5b**: E1_2011 DD 0.0% / CAGR +0.0%; E2_2015_16 DD 0.0% / CAGR +0.0%; E3_2018_19 DD 0.0% / CAGR +0.0%; E4_2022 DD 31.4% / CAGR -23.5%; E5_2025_26 DD 0.0% / CAGR +0.0%
* **A5c**: E1_2011 DD 0.0% / CAGR +0.0%; E2_2015_16 DD 0.0% / CAGR +0.0%; E3_2018_19 DD 0.0% / CAGR +0.0%; E4_2022 DD 21.0% / CAGR +28.9%; E5_2025_26 DD 0.0% / CAGR +0.0%
* **A7a**: E1_2011 DD 0.0% / CAGR +0.0%; E2_2015_16 DD 0.0% / CAGR +0.0%; E3_2018_19 DD 0.0% / CAGR +0.0%; E4_2022 DD 90.1% / CAGR -90.7%; E5_2025_26 DD 0.0% / CAGR +0.0%
* **A7b**: E1_2011 DD 0.0% / CAGR +0.0%; E2_2015_16 DD 0.0% / CAGR +0.0%; E3_2018_19 DD 0.0% / CAGR +0.0%; E4_2022 DD 89.7% / CAGR -90.2%; E5_2025_26 DD 0.0% / CAGR +0.0%
* **A7c**: E1_2011 DD 0.0% / CAGR +0.0%; E2_2015_16 DD 0.0% / CAGR +0.0%; E3_2018_19 DD 0.0% / CAGR +0.0%; E4_2022 DD 35.0% / CAGR -20.9%; E5_2025_26 DD 0.0% / CAGR +0.0%

## 6. State conditioning (L0-L7; pre-registered cells, N>=30, empirical-Bayes shrinkage)

Macro axes that are NOT-COVERED are named in section 8; they are never imputed. A pooled ~0 that is strongly positive in a pre-registered cell is UNPROVEN pooled / PROMISING-IN-STATE cell, never dropped.

**A1** (pooled n=79022, mean -0.52R, verdict PROMISING-IN-STATE)
| Top 2-way cell | N | N_eff | Mean R | Shrunk lift | CI lo | CI hi | BH q |
|---|---|---|---|---|---|---|---|
| adr_tier=adr_L|ddr_tercile=ddr_top | 11063 | 238 | -1.73 | -1.20 | -2.01 | -1.47 | 0.000 |
| sector_rs_tercile=sector_rs_mid|adr_tier=adr_L | 10502 | 233 | -1.38 | -0.86 | -1.58 | -1.17 | 0.000 |
| adr_tier=adr_L|hurst_tercile=hurst_H | 840 | 6 | -1.31 | -0.76 | -1.61 | -0.75 | 0.000 |
| sector_rs_tercile=sector_rs_mid|ddr_tercile=ddr_top | 11062 | 236 | -1.27 | -0.75 | -1.51 | -1.06 | 0.000 |
| self_feedback_10=self_hot|ddr_tercile=ddr_bottom | 4091 | 156 | +0.15 | +0.67 | +0.05 | +0.26 | 0.000 |
Sign-changing state routes: CHOPPY (+0.03R); NEUTRAL (+0.08R); breadth50_M (+0.01R); breadth50_L (+0.07R); nh_gt_nl (+0.01R)

**A2** (pooled n=1152, mean -1.97R, verdict PROMISING-IN-STATE)
| Top 2-way cell | N | N_eff | Mean R | Shrunk lift | CI lo | CI hi | BH q |
|---|---|---|---|---|---|---|---|
| breadth_label=CONTRACTING|sector_rs_tercile=sector_rs_mid | 45 | 6 | -76.82 | -44.91 | -153.11 | +2.46 | 0.000 |
| breadth_label=CONTRACTING|adr_tier=adr_L | 68 | 9 | -49.51 | -32.98 | -104.88 | +3.67 | 0.000 |
| breadth_label=CONTRACTING|ddr_tercile=ddr_top | 77 | 13 | -43.57 | -29.93 | -81.17 | +2.87 | 0.000 |
| breadth_label=CONTRACTING|index_red_gt_half=index_not_red_gt_half | 90 | 12 | -36.36 | -25.79 | -77.53 | +4.08 | 0.000 |
| breadth_label=CONTRACTING|hurst_tercile=hurst_M | 110 | 15 | -29.85 | -21.90 | -58.37 | +2.92 | 0.000 |
Sign-changing state routes: EXPANDING (+3.38R); EXPANDING (+3.00R); NEUTRAL (+2.80R); breadth50_M (+3.20R); breadth50_H (+2.14R)

**A3** (pooled n=40, mean -0.37R, verdict PROMISING-IN-STATE)
| Top 2-way cell | N | N_eff | Mean R | Shrunk lift | CI lo | CI hi | BH q |
|---|---|---|---|---|---|---|---|
| vix_5d_sign=nan|hurst_tercile=hurst_M | 34 | 8 | -0.33 | +0.02 | -0.47 | -0.17 | 0.000 |
| entry_day_number=day2_entry|hurst_tercile=hurst_M | 34 | 8 | -0.33 | +0.02 | -0.47 | -0.17 | 0.000 |
| hurst_tercile=hurst_M|fii_fut_long_decile=fii_long_above_bottom_decile | 34 | 8 | -0.33 | +0.02 | -0.47 | -0.17 | 0.000 |
| vix_5d_sign=nan|index_red_gt_half=index_not_red_gt_half | 31 | 8 | -0.35 | +0.01 | -0.52 | -0.11 | 0.000 |
| index_red_gt_half=index_not_red_gt_half|entry_day_number=day2_entry | 31 | 8 | -0.35 | +0.01 | -0.52 | -0.11 | 0.000 |
Sign-changing state routes: nan (+0.00R); fii_long_above_bottom_decile (+0.00R); nan (+0.00R); index_not_red_gt_half (+0.01R); deliv_z_lt2 (+0.00R)

**A4** (pooled n=196, mean -0.26R, verdict PROMISING-IN-STATE)
| Top 2-way cell | N | N_eff | Mean R | Shrunk lift | CI lo | CI hi | BH q |
|---|---|---|---|---|---|---|---|
| sector_rs_tercile=sector_rs_mid|adr_tier=adr_M | 30 | 7 | +0.48 | +0.37 | -0.04 | +0.90 | 0.000 |
| self_feedback_10=self_hot|hurst_tercile=hurst_M | 35 | 6 | +0.33 | +0.32 | -0.19 | +0.70 | 0.000 |
| pct_above_50d_tercile=breadth50_L|sector_rs_tercile=sector_rs_mid | 58 | 13 | +0.17 | +0.28 | -0.17 | +0.50 | 0.000 |
| sector_rs_tercile=sector_rs_mid|hurst_tercile=hurst_M | 39 | 7 | +0.20 | +0.26 | -0.24 | +0.60 | 0.000 |
| sector_rs_tercile=sector_rs_mid|ddr_tercile=ddr_top | 73 | 16 | +0.09 | +0.25 | -0.22 | +0.37 | 0.000 |
Sign-changing state routes: CHOPPY (+0.01R); CONTRACTING (+0.10R); breadth50_L (+0.11R); nl_gt_nh (+0.03R); nan (+0.00R)

**A5** (pooled n=1848, mean +12.07R, verdict PROMISING-IN-STATE)
| Top 2-way cell | N | N_eff | Mean R | Shrunk lift | CI lo | CI hi | BH q |
|---|---|---|---|---|---|---|---|
| breadth_label=CONTRACTING|adr_tier=adr_L | 134 | 30 | +50.02 | +31.01 | +36.14 | +64.94 | 0.000 |
| sector_rs_tercile=sector_rs_mid|index_red_gt_half=index_red_gt_half | 139 | 42 | +45.58 | +27.56 | +28.27 | +62.90 | 0.000 |
| adr_tier=adr_L|index_red_gt_half=index_red_gt_half | 172 | 49 | +42.91 | +26.26 | +27.74 | +57.49 | 0.000 |
| sector_rs_tercile=sector_rs_mid|self_feedback_10=self_hot | 396 | 140 | +40.09 | +26.04 | +30.90 | +46.47 | 0.000 |
| adr_tier=adr_L|self_feedback_10=self_hot | 570 | 174 | +37.86 | +24.50 | +31.35 | +44.78 | 0.000 |
Sign-changing state routes: CHOPPY (-2.87R); EXPANDING (-7.16R); breadth50_M (-0.51R); breadth50_H (-1.70R); nh_gt_nl (-1.19R)

**A7** (pooled n=34887, mean +0.08R, verdict PROMISING-IN-STATE)
| Top 2-way cell | N | N_eff | Mean R | Shrunk lift | CI lo | CI hi | BH q |
|---|---|---|---|---|---|---|---|
| pct_above_50d_tercile=breadth50_L|adr_tier=adr_L | 2570 | 79 | +2.07 | +1.97 | +1.45 | +2.56 | 0.000 |
| breadth_label=CONTRACTING|adr_tier=adr_L | 1315 | 43 | +1.95 | +1.83 | +1.21 | +2.71 | 0.000 |
| adr_tier=adr_L|ddr_tercile=ddr_top | 8468 | 232 | +1.83 | +1.75 | +1.54 | +2.18 | 0.000 |
| breadth_label=CONTRACTING|hurst_tercile=hurst_L | 165 | 8 | +2.08 | +1.69 | +0.13 | +6.06 | 0.000 |
| pct_above_50d_tercile=breadth50_L|sector_rs_tercile=sector_rs_mid | 2164 | 78 | +1.66 | +1.56 | +1.04 | +2.12 | 0.000 |
Sign-changing state routes: CHOPPY (-0.05R); EXPANDING (-0.20R); breadth50_H (-0.26R); nh_gt_nl (-0.05R); sector_rs_bottom (-0.59R)

**A9** (pooled n=0, mean n/aR, verdict INSUFFICIENT-N)
| Top 2-way cell | N | N_eff | Mean R | Shrunk lift | CI lo | CI hi | BH q |
|---|---|---|---|---|---|---|---|

## 7. Residual alpha (OLS on Nifty 500 + momentum factor)

| Family | N | Alpha %/trade | t | p | Beta Nifty500 | Beta momentum | Verdict |
|---|---|---|---|---|---|---|---|
| A1 | 44656 | -0.88 | -27.33 | 0.0000 | 0.86 | 0.68 | UNPROVEN |
| A2 | 162 | +1.69 | 1.87 | 0.0610 | 0.01 | -1.04 | PROMISING-IN-STATE |
| A3 | 38 | -3.52 | -5.03 | 0.0000 | 0.21 | -0.23 | UNPROVEN |
| A4 | 134 | -0.46 | -1.21 | 0.2254 | 1.03 | 0.03 | UNPROVEN |
| A5 | 1621 | +65.94 | 7.39 | 0.0000 | -21.56 | 26.30 | PROMISING-IN-STATE |
| A7 | 19738 | +1.73 | 7.26 | 0.0000 | -0.84 | 0.82 | PROMISING-IN-STATE |
| A9 | 0 | n/a | n/a | n/a | n/a | n/a | INSUFFICIENT-N |

## 8. Macro / flow coverage (free public sources; no imputation)

| Axis | Coverage / status |
|---|---|
| vix | ['2023-11-01', '2026-11-04', 746] |
| fii_fut_long | ['2025-11-03', '2026-11-04', 248] |
| fiidii_cash | {'DII': ['2026-10-30', '2026-11-04', 3], 'FII': ['2026-10-30', '2026-11-04', 3]} |
| us10y | NOT-COVERED |
| brent | NOT-COVERED |
| usdinr | NOT-COVERED |

The FII/DII cash feed has only three dates; USDINR, US10Y and Brent backfills failed (see manifest), so those axes are NOT-COVERED for the missing years. FII index-futures long % covers 2025-11+; block deals cover 2026; shareholding covers four quarters. A9 is therefore a 2026-only test and is INSUFFICIENT-N unless a cell reaches 30.

## 9. Feature ablation (chop sessions only)

Sampled rows: 30,000. Rank IC is Spearman with forward 5/10-session returns in ADR units; out-of-episode is the mean of E2-E5.

| Feature | Forward | Out-of-episode IC | Episodes | Sign stable | q (E5) |
|---|---|---|---|---|---|
| ret3mPct | fwd10_adr | -0.0756 | 1 | True | 1.000 |
| ret3mPct | fwd5_adr | -0.0633 | 1 | True | 1.000 |
| baseDuration65 | fwd10_adr | 0.0606 | 1 | True | 1.000 |
| upDownVol50 | fwd10_adr | -0.0599 | 1 | True | 1.000 |
| pctAboveEma21_50 | fwd10_adr | -0.0592 | 1 | True | 1.000 |
| ret6mPct | fwd10_adr | -0.0564 | 1 | True | 1.000 |
| pctAboveEma10_50 | fwd10_adr | -0.0547 | 1 | True | 1.000 |
| dist50_adr | fwd10_adr | -0.0542 | 1 | True | 1.000 |
| ret12mPct | fwd10_adr | -0.0455 | 1 | True | 1.000 |
| ddr20_10 | fwd5_adr | -0.0446 | 1 | True | 1.000 |
| stretch_adr | fwd5_adr | 0.0443 | 1 | True | 1.000 |
| dist21_adr | fwd5_adr | -0.0443 | 1 | True | 1.000 |
| dist50_adr | fwd5_adr | -0.0426 | 1 | True | 1.000 |
| deliveryZ50 | fwd5_adr | 0.0424 | 1 | True | 1.000 |
| deliveryZ50 | fwd10_adr | 0.0423 | 1 | True | 1.000 |

| Model | OOS AUC | Log loss | N |
|---|---|---|---|
| 1-feature (VDU) | n/a | n/a | 0 |
| 4-pillar | n/a | n/a | 0 |
| Full logistic | n/a | n/a | 0 |
| Full GBM | n/a | n/a | 0 |

Top positive full-logit coefficients: stretch_adr +0.519, pctAboveEma21_50 +0.108, adr50Pct +0.100, rs3mPct +0.086, rs12mPct +0.082, deliveryZ50 +0.065, ret6mPct +0.064, dailyRange10Pct +0.055, ret1mPct +0.052, vdu_min4 +0.051

Top negative full-logit coefficients: ret12mPct -0.078, gapPct -0.085, distHigh20Adr -0.099, trendTemplateCount -0.108, er50 -0.110, weeklyRange3Pct -0.171, adr20Pct -0.202, distHigh50Adr -0.489, dist21_adr -0.519, dist50_adr -0.682

## 10. Per-teacher rows

| Teacher lineage | Families | N (sum of variants) | Mean R (variant average) | Twin lift (variant average) |
|---|---|---|---|---|
| Manas | A1, A4 | 79218 | -0.41 | +0.06 |
| Umang | A2, A3 | 1152 | -1.84 | +1.87 |
| Sakata-Dalton | A1, A7 | 113909 | -0.35 | +0.17 |
| Chhirag | A1, A3, A5 | 80870 | +2.27 | +2.73 |

## 11. Caveats and what this does not prove

* **Not a finding yet.** These are in-sample family studies with a walk-forward episode split, matched twins and FDR control; forward paper is the judge.
* **Outliers.** Low-priced IPOs and microcaps produce very large R multiples when the stop is close in percentage terms. The min-stop guard (0.5 ADR normal, 1.0 ADR tight) limits the worst, but R means remain tail-driven; median and top-5% share are reported beside them.
* **Corporate actions.** The adjustment is heuristic. Trades within 2 sessions of a flagged event at entry or exit are excluded; that is a guard, not a clean economic series.
* **IPO identity.** The cohort is the current NSE master plus `ipo_identity`; delisted IPOs absent from both are missing, and migrations are filtered by a first-day liquidity/range heuristic, not an exchange IPO list.
* **Macro/flow.** FRED (US10Y, Brent, USDINR) and NSE historical VIX/FII-DII/participant-OI backfills were attempted once and failed (see `design/data/macro_history/manifest_2026-11-04.json`). Those axes are NOT-COVERED for the missing years; nothing was imputed.
* **Sector taxonomy** is the current `today_slice.json` map, not point-in-time membership. **F&O membership** is the current list, not point-in-time.
* **Portfolio** holds positions through non-chop sessions after a chop entry; "cash outside chop" means no new entry outside chop, and time in cash is measured.
* **A9** uses the deals feed (2026 only) and treats CORPORATE/FPI sellers as the promoter/PE proxy because the feed has no PROMOTER class.
* **A1i Kalman** uses the product Kalman filter with a typical-price AVWAP proxy (the daily store has no AVG_PRICE); the portfolio engine does not run it, so its portfolio row is per-trade only.

## 12. Reproduction

```
python tools/research/alpha/studies_chop.py
python -m pytest tools/research/alpha/tests -p no:cacheprovider --basetemp design/agent_briefs/_pyt_ds_r3
```

