# G3 stop geometry — PATH RE-SIMULATION (2026-09-26)

**G3_COMPLETE** — the method can change an outcome SIGN, not just rescale it, so a null result here is a real null and not denominator arithmetic. Compare DEC-024, where the fixed-exit method reported a +8.705R winner whose outcome signs were 100% unchanged.

## Published stop

- mean **+0.0062R**, 90% CI [+0.0036, +0.0088] over 2,576,290 episodes
- median distance **2.37 x ADR20**

## Candidate stops (tighter only)

| k (ADR) | eff k | mean R | 90% CI | n | vs published | 90% CI | verdict |
|---:|---:|---:|---|---:|---:|---|---|
| 0.50 | 0.50 | -0.1280 | [-0.1879, -0.0647] | 2,550,237 | -0.1406 | [-0.2008, -0.0784] | no |
| 0.75 | 0.75 | -0.1519 | [-0.1930, -0.1078] | 2,437,114 | -0.1755 | [-0.2156, -0.1323] | no |
| 1.00 | 1.00 | -0.1429 | [-0.1786, -0.1071] | 2,227,088 | -0.1789 | [-0.2139, -0.1441] | no |
| 1.25 | 1.25 | -0.1167 | [-0.1463, -0.0848] | 2,005,355 | -0.1642 | [-0.1927, -0.1337] | no |
| 1.50 | 1.50 | -0.0967 | [-0.1253, -0.0667] | 1,819,391 | -0.1530 | [-0.1804, -0.1240] | no |
| 1.75 | 1.75 | -0.0798 | [-0.1066, -0.0524] | 1,661,827 | -0.1416 | [-0.1673, -0.1148] | no |
| 2.00 | 2.00 | -0.0690 | [-0.0941, -0.0417] | 1,514,394 | -0.1348 | [-0.1587, -0.1093] | no |

## Conclusion: `NO_TIGHTER_STOP_BEATS_PUBLISHED`

No tighter ADR stop beats the published stop with a 90% CI lower bound above zero and at least 250 answerable episodes.

**Best k by the paired test: none**

## Limits

- Only TIGHTER candidate stops are answerable. The bar walk ends when the PUBLISHED stop is touched, and for a stopped-out trade the recorded exit IS the stop price, so no later resolution is known. Promoting a WIDER stop needs the exit rule re-simulated, which is a different study.
- mae_adr is the max adverse excursion over the hold window, so a candidate is counted as hit when mae_adr >= its distance. Intra-bar order is unknown, so a bar that touches both levels is counted as a hit - the conservative reading.
- A hit is scored as exactly -1R before costs. Real fills slip past the stop, so a real stopped trade averages slightly worse than -1R.
- The 0.10 x ADR risk floor is the declared DEC-031 policy, not a tuned parameter; a floor that binds is reported as k_effective, never hidden.
