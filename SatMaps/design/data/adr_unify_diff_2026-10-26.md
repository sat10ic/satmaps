# ADR unification: before/after diff (2026-10-26)

Canonical: `edge_v1: mean(H-L, prior 20 bars) / close_today * 100; split-guarded; None if < min_bars` (web/tools/adr.py). Universe: turnover >= Rs 10 Cr on the as-of session (EQ/BE). Wide store last session 2026-10-16; sessions 2026-10-19, 2026-10-21, 2026-10-22, 2026-10-23 read in memory from raw bhav files (store untouched). Full numbers: `adr_unify_diff_2026-10-26.json`. Generator: `design/adr_unify_diff.py`.

## As of newest session on disk: 2026-10-23 (974 symbols)

Canonical None: 13 -> {'ok': 958, 'ok_split_rescaled': 3, 'short_history': 13}. Scale break inside the 21-bar window: 3.

| definition | pairs | cur None | abs delta median / p10 / p90 (pct-pts) | rel delta median / p10 / p90 (%) | within 10% rel |
|---|---|---|---|---|---|
| edge | 958 | 16 | +0.000 / -0.00 / +0.00 | +0.0 / -0.1 / +0.1 | 99% |
| ep_prior | 958 | 16 | -0.195 / -0.65 / +0.09 | -5.7 / -12.8 / +3.2 | 73% |
| ep_now | 961 | 0 | -0.075 / -0.56 / +0.29 | -2.2 / -10.7 / +7.8 | 82% |
| ipo | 961 | 0 | -0.127 / -0.70 / +0.18 | -3.9 / -12.6 / +5.3 | 78% |
| readings | 961 | 12 | -0.072 / -0.56 / +0.29 | -2.2 / -10.7 / +7.8 | 82% |
| leaders_rng5 | 950 | 24 | -0.090 / -0.99 / +1.01 | -3.0 / -23.5 / +27.3 | 41% |

Delta = current minus canonical. `leaders_rng5` is a 5-bar range, not an ADR; shown for completeness.

Split / consolidation flagged (canonical None or truncated):

| symbol | reason | sessions back | ratio | canonical | edge | ep_prior | ep_now | ipo | readings |
|---|---|---|---|---|---|---|---|---|---|
| CCAVENUE | ok_split_rescaled | 3 | 9.4035 | 5.93 | 1.81 | 4.83 | 4.52 | 4.44 | 4.78 |
| BUILDPRO | ok_split_rescaled | 10 | 0.1922 | 5.76 | 13.53 | 5.36 | 5.88 | 5.68 | 5.88 |
| BLSE | ok_split_rescaled | 12 | 0.5042 | 3.96 | 5.43 | 3.82 | 4.02 | 3.94 | 4.02 |

Top 25 by max |delta| over the five ADR definitions (symbols with a canonical value):

| symbol | worst def | abs delta | canonical | edge | ep_prior | ep_now | ipo | readings | split |
|---|---|---|---|---|---|---|---|---|---|
| BUILDPRO | edge | 7.77 | 5.76 | 13.53 | 5.36 | 5.88 | 5.68 | 5.88 | SPLIT |
| CCAVENUE | edge | 4.12 | 5.93 | 1.81 | 4.83 | 4.52 | 4.44 | 4.78 | SPLIT |
| EMUDHRA | ipo | 3.23 | 9.8 | 9.8 | 6.6 | 6.69 | 6.58 | 6.69 |  |
| HEROMOTORS | ipo | 2.87 | 10.18 | 10.18 | 8.61 | 7.7 | 7.31 | 7.7 |  |
| PASHUPATI | readings | 2.55 | 6.33 | 6.33 | 8.8 | 8.87 | 8.46 | 8.87 |  |
| MPIMANIPAL | ipo | 2.26 | 9.48 | 9.48 | 8.17 | 7.44 | 7.22 | 7.44 |  |
| DCMSRIND | ep_now | 2.09 | 6.66 | 6.66 | 8.22 | 8.75 | 8.17 | 8.75 |  |
| GENESYS | ep_prior | 1.98 | 8.13 | 8.13 | 6.15 | 6.37 | 6.24 | 6.37 |  |
| SSWL | readings | 1.89 | 4.24 | 4.24 | 5.1 | 6.13 | 5.76 | 6.13 |  |
| GLASSWALL | ipo | 1.85 | 8.52 | 8.52 | 7.18 | 6.91 | 6.67 | 6.91 |  |
| ONWARDTEC | readings | 1.84 | 5.26 | 5.26 | 6.65 | 7.09 | 6.61 | 7.09 |  |
| SSRETAIL | ipo | 1.75 | 10.15 | 10.15 | 9.59 | 8.74 | 8.39 | 8.74 |  |
| MANINDS | ipo | 1.71 | 8.3 | 8.3 | 7.12 | 6.79 | 6.59 | 6.79 |  |
| TTML | ep_now | 1.69 | 3.79 | 3.79 | 4.31 | 5.48 | 5.08 | 5.48 |  |
| MOMSBELIEF | readings | 1.65 | 8.26 | 8.26 | 9.5 | 9.91 | 9.28 | 9.91 |  |
| SUBEXLTD | ipo | 1.56 | 7.14 | 7.14 | 6.25 | 5.71 | 5.58 | 5.71 |  |
| SHUKRAPHAR | ep_now | 1.5 | 5.62 | 5.62 | 5.75 | 7.12 | 6.55 | 7.12 |  |
| ARCIL | ipo | 1.48 | 7.13 | 7.13 | 5.97 | 5.78 | 5.65 | 5.78 |  |
| BLSE | edge | 1.47 | 3.96 | 5.43 | 3.82 | 4.02 | 3.94 | 4.02 | SPLIT |
| KRN | ipo | 1.45 | 6.86 | 6.86 | 5.47 | 5.54 | 5.42 | 5.54 |  |
| FAIRCHEMOR | readings | 1.41 | 5.4 | 5.4 | 5.69 | 6.81 | 6.47 | 6.81 |  |
| OLAELEC | ipo | 1.37 | 6.02 | 6.02 | 5.02 | 4.76 | 4.66 | 4.76 |  |
| JINDALPOLY | readings | 1.34 | 4.27 | 4.27 | 4.81 | 5.61 | 5.35 | 5.61 |  |
| COMSYN | ep_prior | 1.32 | 7.05 | 7.05 | 5.73 | 6.22 | 6.14 | 6.22 |  |
| LCL | ep_now | 1.31 | 4.82 | 4.82 | 4.94 | 6.13 | 5.85 | 6.13 |  |

Gate: stop cap 1.5 ADR (`stopPct / ADR`, plan stopPct from today_slice 2026-10-16; 314 planned symbols in the universe):

| from definition | compared | pass->fail | fail->pass | crossing |
|---|---|---|---|---|
| edge | 314 | 0 | 0 | 0 |
| ep_prior | 314 | 2 | 12 | 14 |
| ep_now | 314 | 4 | 7 | 11 |
| ipo | 314 | 4 | 10 | 14 |
| readings | 314 | 4 | 7 | 11 |
| leaders_rng5 | 314 | 18 | 9 | 27 |

Gate: ADRMAX_FLOOR 6.0. focus_rank.ADRMAX_FLOOR gates row[adrmax] = v10_range_eval.adrmax_thrust (mean of the top decile of green-day ranges over <=365 sessions, / PREVIOUS close). None of the five ADR producers feeds it, so swapping the ADR20 definition changes this gate by 0 symbols. Hypothetical only: if the 6.0 floor were applied to ADR20 itself, symbols that would change side: edge: 1/958, ep_prior: 47/958, ep_now: 54/961, ipo: 58/961, readings: 55/961, leaders_rng5: 81/950. Actual crossings from the ADR20 swap: 0.

## As of 2026-10-16 (session of the shipped plans): 2026-10-16 (851 symbols)

Canonical None: 11 -> {'ok': 840, 'short_history': 11}. Scale break inside the 21-bar window: 0.

| definition | pairs | cur None | abs delta median / p10 / p90 (pct-pts) | rel delta median / p10 / p90 (%) | within 10% rel |
|---|---|---|---|---|---|
| edge | 837 | 14 | -0.000 / -0.00 / +0.00 | -0.0 / -0.1 / +0.1 | 100% |
| ep_prior | 837 | 14 | +0.018 / -0.20 / +0.42 | +0.7 / -5.4 / +11.1 | 87% |
| ep_now | 840 | 0 | +0.020 / -0.24 / +0.57 | +0.9 / -6.3 / +14.4 | 80% |
| ipo | 840 | 0 | -0.025 / -0.35 / +0.40 | -1.0 / -7.9 / +11.2 | 82% |
| readings | 840 | 11 | +0.020 / -0.24 / +0.57 | +0.8 / -6.3 / +14.4 | 80% |
| leaders_rng5 | 828 | 23 | -0.099 / -0.99 / +1.10 | -3.6 / -25.5 / +30.2 | 36% |

Delta = current minus canonical. `leaders_rng5` is a 5-bar range, not an ADR; shown for completeness.

Split / consolidation flagged (canonical None or truncated):

| symbol | reason | sessions back | ratio | canonical | edge | ep_prior | ep_now | ipo | readings |
|---|---|---|---|---|---|---|---|---|---|
| none | | | | | | | | | |

Top 25 by max |delta| over the five ADR definitions (symbols with a canonical value):

| symbol | worst def | abs delta | canonical | edge | ep_prior | ep_now | ipo | readings | split |
|---|---|---|---|---|---|---|---|---|---|
| MOMSBELIEF | ep_now | 2.54 | 5.71 | 5.71 | 7.48 | 8.25 | 7.75 | 8.25 |  |
| ONWARDTEC | ep_now | 2.16 | 3.25 | 3.25 | 4.65 | 5.41 | 5.02 | 5.41 |  |
| PRIORITY | ep_now | 2.16 | 7.8 | 7.8 | 9.77 | 9.96 | 9.34 | 9.96 |  |
| SHANTIGOLD | readings | 2.15 | 4.81 | 4.81 | 6.67 | 6.95 | 6.58 | 6.95 |  |
| DPABHUSHAN | readings | 2.07 | 6.04 | 6.04 | 7.77 | 8.11 | 7.5 | 8.11 |  |
| DEEPA | ep_now | 1.72 | 6.07 | 6.07 | 7.51 | 7.79 | 7.41 | 7.79 |  |
| ADVANCE | readings | 1.67 | 5.04 | 5.04 | 6.63 | 6.7 | 6.29 | 6.7 |  |
| RAMBHAJO | ep_prior | 1.67 | 5.34 | 5.34 | 7.01 | 6.73 | 6.43 | 6.73 |  |
| SEJALLTD | readings | 1.65 | 5.22 | 5.22 | 6.52 | 6.87 | 6.58 | 6.87 |  |
| SHRINGARMS | readings | 1.6 | 4.21 | 4.21 | 5.52 | 5.81 | 5.45 | 5.81 |  |
| UTTAMSUGAR | ep_now | 1.6 | 5.53 | 5.53 | 6.94 | 7.13 | 6.73 | 7.13 |  |
| GLASSWALL | ipo | 1.53 | 9.43 | 9.43 | 8.87 | 8.27 | 7.91 | 8.27 |  |
| SINGERIND | ep_now | 1.45 | 3.09 | 3.09 | 3.69 | 4.54 | 4.31 | 4.54 |  |
| PCJEWELLER | ep_now | 1.45 | 4.52 | 4.52 | 5.52 | 5.97 | 5.77 | 5.97 |  |
| MOLBIO | readings | 1.42 | 5.23 | 5.23 | 6.21 | 6.65 | 6.34 | 6.65 |  |
| OAL | readings | 1.41 | 4.61 | 4.61 | 5.63 | 6.02 | 5.74 | 6.02 |  |
| PNGSREVA | readings | 1.41 | 5.6 | 5.6 | 6.72 | 7.01 | 6.66 | 7.01 |  |
| PAUSHAKLTD | readings | 1.4 | 4.44 | 4.44 | 5.35 | 5.84 | 5.63 | 5.84 |  |
| DHANBANK | ep_now | 1.38 | 5.25 | 5.25 | 6.45 | 6.63 | 6.27 | 6.63 |  |
| AMAL | readings | 1.36 | 6.73 | 6.73 | 6.53 | 8.09 | 7.86 | 8.09 |  |
| AUGMONT | ep_now | 1.36 | 5.11 | 5.11 | 6.46 | 6.47 | 6.16 | 6.47 |  |
| OCCLLTD | ep_now | 1.35 | 5.92 | 5.92 | 6.22 | 7.27 | 6.91 | 7.27 |  |
| SMCGLOBAL | readings | 1.28 | 7.91 | 7.91 | 9.0 | 9.19 | 8.64 | 9.19 |  |
| TBZ | readings | 1.27 | 4.44 | 4.44 | 5.58 | 5.71 | 5.45 | 5.71 |  |
| STEAMHOUSE | ep_prior | 1.22 | 5.85 | 5.85 | 7.07 | 6.83 | 6.56 | 6.83 |  |

Gate: stop cap 1.5 ADR (`stopPct / ADR`, plan stopPct from today_slice 2026-10-16; 298 planned symbols in the universe):

| from definition | compared | pass->fail | fail->pass | crossing |
|---|---|---|---|---|
| edge | 298 | 0 | 0 | 0 |
| ep_prior | 298 | 3 | 2 | 5 |
| ep_now | 298 | 5 | 1 | 6 |
| ipo | 298 | 4 | 2 | 6 |
| readings | 298 | 5 | 1 | 6 |
| leaders_rng5 | 298 | 13 | 9 | 22 |

Gate: ADRMAX_FLOOR 6.0. focus_rank.ADRMAX_FLOOR gates row[adrmax] = v10_range_eval.adrmax_thrust (mean of the top decile of green-day ranges over <=365 sessions, / PREVIOUS close). None of the five ADR producers feeds it, so swapping the ADR20 definition changes this gate by 0 symbols. Hypothetical only: if the 6.0 floor were applied to ADR20 itself, symbols that would change side: edge: 0/837, ep_prior: 32/837, ep_now: 36/840, ipo: 33/840, readings: 36/840, leaders_rng5: 64/828. Actual crossings from the ADR20 swap: 0.

Check: my edge replication equals the shipped edge.json adr20 for 743/743 symbols (max abs diff 0.0).
