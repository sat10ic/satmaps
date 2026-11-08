# Stop Sweet Spots — Gate G3 (stop geometry)

Attribution-ID: attr-satmaps-g3-stop-geometry-20260926-001

**Episodes studied:** 728,017 (of 22,119,111 simulated, 728,017 in G1-admitted cells, validation 2020-01-01+, closed only).

**The published stop, as control:** mean +0.169R · median -0.094R · win 42.8% · mean risk 13.25% of entry.

## Where the published stop actually sits (in multiples of the name's own ADR20)

| bucket | n | mean R | median R | win |
|---|---:|---:|---:|---:|
| 0.00-0.50 ADR | 3,133 | -0.353 | -1.000 | 17.5% |
| 0.50-1.00 ADR | 19,851 | +0.272 | -1.000 | 34.5% |
| 1.00-1.50 ADR | 34,844 | +0.245 | -0.235 | 39.9% |
| 1.50-2.00 ADR | 69,000 | +0.171 | -0.199 | 39.2% |
| 2.00-3.00 ADR | 202,152 | +0.147 | -0.115 | 42.5% |
| 3.00-5.00 ADR | 270,386 | +0.120 | -0.074 | 44.2% |
| 5.00-100.00 ADR | 128,272 | +0.277 | -0.048 | 45.1% |

## Alternative stop geometry (same resolved outcome, different distance)

**Do not read mean R down this column as a ranking.** The outcome is identical in every row - the sign never changes - so the only thing that changes is the denominator, and mean R is therefore monotone in 1/k by construction. The win rate is the same 47.6% on every row for the same reason. The last column is the real finding: no candidate stop changes which trades were winners.

| k (x ADR20) | n | mean R (scale only) | median R | win | upside % of entry | downside % of entry | same sign as published |
|---:|---:|---:|---:|---:|---:|---:|---|
| 0.50 | 728,017 | +3.089 | -0.618 | 42.8% | +5.63% | -3.68% | 100.0% |
| 0.75 | 728,017 | +2.060 | -0.412 | 42.8% | +5.63% | -3.68% | 100.0% |
| 1.00 | 728,017 | +1.545 | -0.309 | 42.8% | +5.63% | -3.68% | 100.0% |
| 1.25 | 728,017 | +1.236 | -0.247 | 42.8% | +5.63% | -3.68% | 100.0% |
| 1.50 | 728,017 | +1.030 | -0.206 | 42.8% | +5.63% | -3.68% | 100.0% |
| 2.00 | 728,017 | +0.772 | -0.154 | 42.8% | +5.63% | -3.68% | 100.0% |
| 2.50 | 728,017 | +0.618 | -0.124 | 42.8% | +5.63% | -3.68% | 100.0% |
| 3.00 | 728,017 | +0.515 | -0.103 | 42.8% | +5.63% | -3.68% | 100.0% |

## Verdict

G3 IS INCOMPLETE, and the missing piece is named rather than guessed. With the exit held fixed, mean R is monotone in 1/k by construction and the win rate is IDENTICAL at every k - so mean R cannot rank the stops, and the first version of this study that reported "k=0.5 beats the published stop, +8.705R" was reporting arithmetic. The quantity that WOULD decide it is P(per-episode low reaches the candidate stop), i.e. how often each stop is hit; trades_16y stores the realised exit, not the adverse low, so that number does not exist here. CONCLUSION: the published stop is NOT shown to be wrong, and no k is shown to be better. G3 stays open pending a re-simulation over the price panel that records the adverse excursion per episode.

## What is missing, and why it decides the question

> P(low <= stop_k) is NOT computable from trades_16y: the store carries the realised exit, not the per-episode adverse low. Recomputing it needs a re-simulation over the price panel. Until then, NO k can be preferred over the published stop, because the quantity that would decide it (how often each stop is hit) is absent - not because any k won.

## Limits (read before using any number here)

- The exit is HELD FIXED, so every k is an UPPER BOUND on a re-simulated result, not a forecast. A re-simulation is required before any k is used.
- Only cells admitted by G1 are studied, so this cannot promote a failed policy.
- Open episodes carry no exit and are excluded.
- A stop ABOVE the entry has no long-side geometry and is excluded.
