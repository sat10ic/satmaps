# Stock DNA — Gate G5b

Attribution-ID: attr-satmaps-g5b-stock-dna-20260926-001

> ## Scored on `r_geo_floored` — the R scale is CLEAN, so this verdict stands.
> The column scored here reaches **798R**, with 170 trades beyond ±50R and 0% of rows carrying no finite outcome.
> The floor and this column together keep the R scale bounded, so a mean-based comparison is meaningful. See DEC-031, DEC-034.

**Episodes with a DNA value:** 728,017 of 728,017 admitted closed validation episodes. Median prior trades per episode: 1939 (mean 1874.7).

## dnaCleanRate

- Mean over episodes: **0.1840** (sd 0.0496)
- Shrinkage k = 20 trades toward the stock's family x regime cell, as §4.2 specifies.
- **Point-in-time**: each episode sees only that symbol's trades that closed BEFORE its own signal date. A naive per-symbol mean over all rows would leak the future and inflate every value.

### k sensitivity (§4.2 requires this print; the owner picks)

| k | mean clean-rate DNA | mean winning-MAE DNA (ADR) |
|---:|---:|---:|
| 5 | 0.1838 | 3.9744 |
| 10 | 0.1838 | 3.8813 |
| 20 | 0.1840 | 3.7330 |
| 40 | 0.1842 | 3.5128 |
| 80 | 0.1845 | 3.2118 |

## dnaMaeAdr — AVAILABLE

- 728,017 episodes have a point-in-time value.
- Mean **3.7330 ADR** · median **0.9307 ADR**.
- Each child is the symbol's median MAE over prior winning simulated trades, shrunk toward the discovery-period family × regime median.

## Does DNA separate outcomes? (median split, 90% block bootstrap by calendar month)

- high-DNA n=364,012 · low-DNA n=364,005 (median split at 0.1843)
- mean R difference **-0.042R**, 90% CI [-0.090, +0.000]
- verdict: **NO SEPARATION** — the interval straddles zero, so DNA does NOT separate outcomes on this evidence.

## Does dnaMaeAdr separate outcomes?

- low-MAE n=364,009 · high-MAE n=364,008 (median split at 0.9307 ADR)
- low-minus-high mean R difference **-0.166R**, 90% CI [-0.217, -0.120]
- verdict: **SEPARATION**

## Limits

- +1R-before-stop comes from the simulator's bar walk. Stops are checked before the same bar's high, preserving the declared conservative ambiguity rule.
- Outcomes sharing one signal date are excluded from each other's prior history; only strictly earlier sessions contribute.
- Family × regime parents are frozen on sessions before 2020-01-01; validation outcomes never enter their own shrinkage target.
- 16,111,396 rows without a closed finite floor-passing outcome and known clean flag are excluded, not rendered as zero.
