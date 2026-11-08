# Stock Character — Gate G5a

Attribution-ID: attr-satmaps-g5a-character-20260926-001

**Episodes:** 48,275 of 49,103 filled, closed validation outcomes from the G1 best-policy matrix carried both `eff20` and `chopPersistence`.

**Cut points used (not moved by this study):** eff20 clean >= 0.35, choppy < 0.2; chopPersistence clean <= 0.3, choppy >= 0.5. The spec marks these an `Assumption` and allows one discovery move, logged in the configuration counter. **This study moves nothing.**

## The split

| bucket | n | mean R | median R | win | mean eff20 | mean chopPersistence | mean gapFadeRate | mean delivery % |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| clean | 7,917 | +0.531 | +0.151 | 53.3% | 0.524 | 0.135 | 0.510 | 50.0 |
| mixed | 14,742 | +0.302 | +0.094 | 51.7% | 0.343 | 0.291 | 0.622 | 51.8 |
| choppy | 25,616 | +0.203 | +0.069 | 51.2% | 0.161 | 0.391 | 0.670 | 54.8 |

## Does character separate outcomes? (clean − choppy, 90% block bootstrap by calendar month)

- clean n=7,917 · choppy n=25,616
- mean R difference **+0.328R**, 90% CI [+0.204, +0.468]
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
