# Stock DNA — Gate G5b

Attribution-ID: attr-satmaps-g5b-stock-dna-20260926-001

> ## ⚠ THE R SCALE IS DEFECTIVE — THIS VERDICT IS WITHHELD
> `trades_16y.net_r` reaches **23,239R** with 1,007 trades beyond ±50R, and 73% of trades carry no finite outcome.
> Example: AQUA fill 582.05 stop 581.95 -> risk ₹0.10/share, net_r -56.3.
> A stop arbitrarily close to entry makes R unbounded, so a mean-based comparison is dominated by a few rows. **The number below is real arithmetic on a broken scale.** This also puts G1's 64 admitted cells back in question, since they were admitted on a mean R. See DEC-028.

**Episodes with a DNA value:** 1,457,264 of 1,457,264 admitted closed validation episodes. Median prior trades per episode: 1946 (mean 1894.0).

## dnaCleanRate

- Mean over episodes: **0.1234** (sd 0.0440)
- Shrinkage k = 20 trades toward the stock's family x regime cell, as §4.2 specifies.
- **Point-in-time**: each episode sees only that symbol's trades that closed BEFORE its own signal date. A naive per-symbol mean over all rows would leak the future and inflate every value.

### k sensitivity (§4.2 requires this print; the owner picks)

| k | mean DNA |
|---:|---:|
| 5 | 0.1235 |
| 10 | 0.1235 |
| 20 | 0.1234 |
| 40 | 0.1233 |
| 80 | 0.1231 |

## dnaMaeAdr — UNAVAILABLE

> trades_16y stores no per-trade adverse excursion. The panel's mae21/mae63 are the SIGNAL TAPE's forward columns, and the master spec forbids using them as simulator outcomes. Computing dnaMaeAdr needs a re-simulation that records per-episode MAE.

**No proxy was substituted.** G5b's verdict below rests on dnaCleanRate alone, and that is stated rather than implied to be the whole gate.

## Does DNA separate outcomes? (median split, 90% block bootstrap by calendar month)

- high-DNA n=63,109 · low-DNA n=57,770 (median split at 0.1213)
- mean R difference **+2.662R**, 90% CI [+0.314, +7.116]
- verdict: **SEPARATION**

## Limits

- +1R-before-stop is read as exit R >= +1.0, because the store has no intratrade path. A trade that reached +1R and came back is counted as clean, which FLATTERS DNA; the true rate is lower or equal. Stated, not corrected.
- Trades with stop >= fill have no long geometry and are excluded (16,102,198 rows).
- Open trades carry no exit and are excluded from both numerator and denominator.
- `dnaMaeAdr` is UNAVAILABLE, as above.
