# Stock Character — Gate G5a

Attribution-ID: attr-satmaps-g5a-character-20260926-001

**Episodes:** 57,795 of 58,819 filled, closed validation outcomes from the G1 best-policy matrix carried both `eff20` and `chopPersistence`.

**Cut points used (not moved by this study):** eff20 clean >= 0.35, choppy < 0.2; chopPersistence clean <= 0.3, choppy >= 0.5. The spec marks these an `Assumption` and allows one discovery move, logged in the configuration counter. **This study moves nothing.**

## The split

| bucket | n | mean R | median R | win | mean eff20 | mean chopPersistence | mean gapFadeRate | mean delivery % |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| clean | 9,130 | +0.572 | -0.032 | 48.6% | 0.519 | 0.135 | 0.512 | 49.5 |
| mixed | 17,744 | +0.343 | -0.175 | 45.8% | 0.338 | 0.285 | 0.622 | 51.0 |
| choppy | 30,921 | +0.243 | -0.181 | 45.5% | 0.156 | 0.381 | 0.670 | 53.4 |

## Does character separate outcomes? (clean − choppy, 90% block bootstrap by calendar month)

- clean n=9,130 · choppy n=30,921
- mean R difference **+0.329R**, 90% CI [+0.205, +0.466]
- verdict: **SEPARATION**

G5_CHARACTER_COMPLETE

The study answered the filter question. `SEPARATION` supports a character filter; `NO SEPARATION` conclusively leaves character filtering off and falls back to the G1 parent. The marker means answered, not positive.

## Field resolution

- `eff20` is the literal bounded path-efficiency ratio: absolute net move / sum of absolute moves. Dividing by the mean move was rejected because it makes a straight line about 20, contradicting the specified 1.
- The spec says `tight20` was on, but panel `tight20` is continuous. The study uses the existing point-in-time `is_tight` boolean (also `signals_16y.tight`) rather than inventing a percentile threshold.

## Limits

- Point-in-time by construction: eff20, gapFadeRate and delivery use only rows strictly before the signal; chopPersistence uses flags t-63..t-4 and outcomes through t-1.
- Studied on G1-admitted cells only, so it cannot promote a failed policy.
- `gapFadeRate` is computed but NOT used for bucketing, because the spec's bucket rule names only eff20 and chopPersistence. It is reported here as a counted field, not a criterion.
- `gapFadeRate` uses close below the session open; the panel carries both.
