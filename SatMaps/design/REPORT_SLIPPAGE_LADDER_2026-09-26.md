# Slippage ladder — Pillar C (master §11.3) (2026-09-26)

**SLIPPAGE_LADDER_COMPLETE** — bucket slippage added on top of the recorded `r_geo_floored`, at the §11.3 rates and at 2x.

Per side, as specified: 0.5_2 0.50% · 2_5 0.30% · 5_10 0.15% · 10_50 0.05% · 50_plus 0.02%

## By liquidity bucket

| bucket | n | 1x mean R | 1x 90% CI | drag | 1x | 2x mean R | 2x 90% CI | 2x |
|---|---:|---:|---|---:|---|---:|---|---|
| 0.5_2 | 219,641 | -0.0682 | [-0.0902, -0.0477] | +0.1635 | FAILS | -0.2317 | [-0.2749, -0.1922] | FAILS |
| 2_5 | 143,074 | -0.0038 | [-0.0115, +0.0037] | +0.0723 | FAILS | -0.0762 | [-0.0870, -0.0661] | FAILS |
| 5_10 | 99,279 | +0.0344 | [+0.0279, +0.0406] | +0.0314 | SURVIVES | +0.0030 | [-0.0035, +0.0093] | FAILS |
| 10_50 | 168,811 | +0.0315 | [+0.0269, +0.0359] | +0.0107 | SURVIVES | +0.0208 | [+0.0162, +0.0252] | SURVIVES |
| 50_plus | 132,210 | +0.0200 | [+0.0152, +0.0251] | +0.0048 | SURVIVES | +0.0152 | [+0.0103, +0.0202] | SURVIVES |

## Per-cell survival

- admitted cells with >= 250 episodes: **151**
- still `ciLo > 0` after 1x slippage: **60**
- still `ciLo > 0` after 2x slippage: **31**

## Limits

- Slippage is a flat per-side PERCENT of price and does not scale with the order's size relative to ADTV. The §11.3 cap (<= 1% of ADTV) is what keeps this honest, and it is NOT enforced here - so this is an optimistic floor on cost wherever the cap would bind.
- The same slippage is charged on entry and exit. A stop-out is often worse (gaps, circuit limits); the simulator already applies its own conservative gap and circuit fills and this study neither double-counts nor credits them.
- 2,061 episodes were excluded for having no finite R after the 0.10-ADR risk floor. They are excluded and counted, never scored as zero.
- 600,746 admitted episodes had ADTV below ₹0.5 Cr, the lowest defined bucket, and cannot be charged a bucket rate. They are EXCLUDED from the scored set rather than assigned the cheapest rate - which would flatter them.
