# J Law edges - dynamic study

Window 2024-10-28 to 2026-10-26; holdout from 2026-06-27. 5332 resolved events.

## Rule E1_time3

### In plain English

**Support stack helped.** In setup LP, regime STRIKE it won won 40% of trades vs 33% without it, for +0.12R per trade (95% CI -0.21 to +0.40). Status: **UNPROVEN**, not yet proven.

**Weekly support helped.** In setup LP, regime STRIKE it won won 45% of trades vs 35% without it, for +0.24R per trade (95% CI -0.03 to +0.47). Status: **UNPROVEN**, not yet proven.

**Burst first helped.** In setup LP, regime FLUSH it won won 45% of trades vs 35% without it, for +0.24R per trade (95% CI -0.12 to +0.49). Status: **UNPROVEN**, not yet proven.

**Burst on results first helped.** In setup LP, regime RECOVERY it won won 49% of trades vs 38% without it, for +0.16R per trade (95% CI -0.05 to +0.38). Status: **UNPROVEN**, not yet proven.

**Moving with a leader.** No cell had enough trades on both sides to compare, so this one is still unknown. Nothing to act on.


### Technical

| edge | cell | N+ | N- | win+ | win- | mean R+ | mean R- | shrunk R+ | delta R | 95% CI | shrunk delta | q | halves | OOS | holdout | round-trip + / - | status |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| confluence | archetype=LP | 406 | 1811 | 40% | 38% | -0.12 | -0.13 | -0.09 | +0.01 | -0.09..+0.11 | +0.00 | +0.88 | +0.03 / -0.01 | - | - | 5% / 5% | UNPROVEN |
| confluence | archetype=LP x regime=NORMAL | 200 | 1104 | 33% | 37% | -0.18 | -0.15 | -0.13 | -0.03 | -0.17..+0.12 | +0.00 | +0.84 | +0.04 / -0.12 | - | - | 6% / 5% | UNPROVEN |
| confluence | archetype=LP x regime=RECOVERY | 149 | 450 | 50% | 41% | -0.06 | -0.11 | -0.05 | +0.05 | -0.10..+0.18 | +0.00 | +0.84 | +0.03 / +0.02 | - | - | 3% / 5% | UNPROVEN |
| confluence | archetype=LP x regime=STRIKE | 42 | 163 | 40% | 33% | -0.07 | -0.19 | -0.07 | +0.12 | -0.21..+0.40 | +0.00 | +0.83 | +0.01 / +0.05 | - | - | 5% / 7% | UNPROVEN |
| confluence | archetype=UR | 438 | 1037 | 35% | 36% | -0.09 | -0.10 | -0.09 | +0.02 | -0.10..+0.13 | +0.00 | +0.86 | +0.11 / -0.05 | - | - | 5% / 3% | UNPROVEN |
| confluence | archetype=UR x regime=NORMAL | 268 | 602 | 35% | 36% | -0.06 | -0.11 | -0.09 | +0.06 | -0.11..+0.21 | +0.00 | +0.84 | +0.12 / +0.08 | - | - | 6% / 3% | UNPROVEN |
| confluence | archetype=UR x regime=RECOVERY | 125 | 296 | 31% | 35% | -0.14 | -0.08 | -0.09 | -0.06 | -0.26..+0.15 | +0.00 | +0.84 | +0.13 / -0.19 | - | - | 3% / 5% | UNPROVEN |
| confluence | archetype=UR x regime=STRIKE | 31 | 102 | 39% | 39% | -0.19 | -0.08 | -0.13 | -0.11 | -0.39..+0.08 | -0.08 | +0.83 | -0.26 / -0.18 | - | - | 6% / 3% | UNPROVEN |
| confluence | fno=cash | 625 | 2148 | 36% | 37% | -0.10 | -0.13 | -0.10 | +0.03 | -0.06..+0.12 | +0.00 | +0.84 | +0.10 / +0.00 | - | - | 5% / 5% | UNPROVEN |
| confluence | fno=fno | 219 | 700 | 39% | 38% | -0.10 | -0.08 | -0.09 | -0.02 | -0.16..+0.11 | +0.00 | +0.85 | -0.01 / -0.06 | - | - | 5% / 3% | UNPROVEN |
| confluence | liquidity=10to50cr | 489 | 1569 | 36% | 36% | -0.10 | -0.15 | -0.09 | +0.05 | -0.05..+0.15 | +0.00 | +0.83 | +0.10 / +0.02 | - | - | 5% / 5% | UNPROVEN |
| confluence | liquidity=ge50cr | 355 | 1279 | 39% | 39% | -0.10 | -0.08 | -0.09 | -0.02 | -0.12..+0.08 | +0.00 | +0.84 | +0.02 / -0.04 | - | - | 6% / 4% | UNPROVEN |
| confluence | regime=FLUSH | 29 | 131 | 34% | 44% | -0.03 | -0.03 | -0.16 | -0.00 | -0.35..+0.53 | +0.00 | +1.00 | +0.16 / -0.09 | - | - | 10% / 2% | UNPROVEN |
| confluence | regime=NORMAL | 468 | 1706 | 34% | 37% | -0.11 | -0.13 | -0.12 | +0.03 | -0.08..+0.14 | +0.00 | +0.84 | +0.09 / -0.01 | - | - | 6% / 4% | UNPROVEN |
| confluence | regime=RECOVERY | 274 | 746 | 41% | 38% | -0.10 | -0.10 | -0.05 | -0.00 | -0.12..+0.13 | +0.00 | +0.99 | +0.06 / -0.07 | - | - | 3% / 5% | UNPROVEN |
| confluence | regime=STRIKE | 73 | 265 | 40% | 35% | -0.12 | -0.15 | -0.07 | +0.03 | -0.17..+0.19 | +0.00 | +0.86 | -0.11 / -0.03 | - | - | 5% / 5% | UNPROVEN |
| momentum | archetype=LP | 1316 | 1841 | 38% | 39% | -0.12 | -0.11 | -0.09 | -0.01 | -0.08..+0.05 | +0.00 | +0.84 | -0.01 / -0.04 | - | - | 5% / 5% | UNPROVEN |
| momentum | archetype=LP x regime=FLUSH | 83 | 79 | 45% | 35% | -0.01 | -0.26 | -0.17 | +0.24 | -0.12..+0.49 | +0.00 | +0.70 | -0.18 / +0.39 | - | - | 2% / 4% | UNPROVEN |
| momentum | archetype=LP x regime=NORMAL | 778 | 1055 | 38% | 37% | -0.11 | -0.14 | -0.13 | +0.02 | -0.06..+0.11 | +0.00 | +0.84 | +0.08 / -0.04 | - | - | 5% / 6% | UNPROVEN |
| momentum | archetype=LP x regime=RECOVERY | 307 | 553 | 41% | 44% | -0.12 | -0.06 | -0.05 | -0.05 | -0.16..+0.07 | +0.00 | +0.83 | -0.04 / -0.06 | - | - | 5% / 4% | UNPROVEN |
| momentum | archetype=LP x regime=STRIKE | 148 | 154 | 32% | 42% | -0.24 | +0.01 | -0.13 | -0.25 | -0.44..-0.09 | -0.15 | +0.16 | -0.38 / -0.22 | - | - | 8% / 6% | UNPROVEN |
| momentum | archetype=UR | 728 | 1447 | 35% | 37% | -0.14 | -0.07 | -0.13 | -0.08 | -0.15..-0.00 | -0.08 | +0.70 | -0.16 / -0.05 | - | - | 5% / 4% | UNPROVEN |
| momentum | archetype=UR x regime=FLUSH | 33 | 42 | 33% | 38% | -0.10 | -0.17 | -0.09 | +0.07 | -0.30..+0.43 | +0.00 | +0.84 | +0.43 / +0.05 | - | - | 0% / 5% | UNPROVEN |
| momentum | archetype=UR x regime=NORMAL | 412 | 889 | 37% | 37% | -0.12 | -0.06 | -0.13 | -0.06 | -0.17..+0.05 | -0.04 | +0.83 | -0.20 / +0.04 | - | - | 4% / 5% | UNPROVEN |
| momentum | archetype=UR x regime=RECOVERY | 206 | 395 | 32% | 35% | -0.16 | -0.09 | -0.09 | -0.08 | -0.21..+0.05 | -0.01 | +0.80 | -0.09 / -0.09 | - | - | 5% / 4% | UNPROVEN |
| momentum | archetype=UR x regime=STRIKE | 77 | 121 | 30% | 40% | -0.24 | -0.01 | -0.19 | -0.23 | -0.42..-0.05 | -0.24 | +0.28 | -0.22 / -0.40 | - | - | 8% / 2% | UNPROVEN |
| momentum | fno=cash | 1713 | 2295 | 37% | 37% | -0.14 | -0.11 | -0.10 | -0.03 | -0.09..+0.03 | -0.01 | +0.83 | -0.04 / -0.06 | - | - | 5% / 5% | UNPROVEN |
| momentum | fno=fno | 331 | 993 | 38% | 41% | -0.09 | -0.05 | -0.09 | -0.04 | -0.16..+0.08 | -0.00 | +0.84 | -0.09 / -0.04 | - | - | 4% / 4% | UNPROVEN |
| momentum | liquidity=10to50cr | 1224 | 1768 | 37% | 36% | -0.14 | -0.12 | -0.09 | -0.02 | -0.08..+0.06 | +0.00 | +0.84 | -0.04 / -0.05 | - | - | 5% / 5% | UNPROVEN |
| momentum | liquidity=ge50cr | 820 | 1520 | 38% | 41% | -0.11 | -0.05 | -0.10 | -0.06 | -0.14..+0.02 | -0.03 | +0.70 | -0.09 / -0.04 | - | - | 4% / 5% | UNPROVEN |
| momentum | regime=FLUSH | 116 | 121 | 41% | 36% | -0.04 | -0.23 | -0.16 | +0.19 | -0.06..+0.38 | +0.05 | +0.70 | +0.02 / +0.25 | - | - | 2% / 4% | PROMISING |
| momentum | regime=NORMAL | 1190 | 1944 | 38% | 37% | -0.11 | -0.10 | -0.12 | -0.01 | -0.09..+0.06 | +0.00 | +0.84 | -0.04 / -0.01 | - | - | 4% / 6% | UNPROVEN |
| momentum | regime=RECOVERY | 513 | 948 | 37% | 41% | -0.13 | -0.07 | -0.05 | -0.06 | -0.15..+0.02 | +0.00 | +0.70 | -0.06 / -0.07 | - | - | 5% / 4% | UNPROVEN |
| momentum | regime=STRIKE | 225 | 275 | 31% | 41% | -0.24 | +0.00 | -0.16 | -0.24 | -0.36..-0.11 | -0.22 | +0.02 | -0.32 / -0.28 | - | - | 8% / 4% | HARMFUL |
| momentum_catalyst | archetype=LP | 331 | 985 | 39% | 38% | -0.14 | -0.12 | -0.09 | -0.02 | -0.13..+0.10 | +0.00 | +0.86 | -0.17 / +0.14 | - | - | 4% / 5% | UNPROVEN |
| momentum_catalyst | archetype=LP x regime=FLUSH | 16 | 67 | 31% | 48% | -0.24 | +0.04 | -0.17 | -0.28 | -0.67..+0.42 | +0.00 | +0.83 | -0.60 / +0.19 | - | - | 0% / 3% | UNPROVEN |
| momentum_catalyst | archetype=LP x regime=NORMAL | 206 | 572 | 35% | 39% | -0.18 | -0.09 | -0.13 | -0.09 | -0.23..+0.06 | -0.00 | +0.83 | -0.25 / +0.07 | - | - | 3% / 5% | UNPROVEN |
| momentum_catalyst | archetype=LP x regime=RECOVERY | 82 | 225 | 49% | 38% | +0.00 | -0.16 | -0.01 | +0.16 | -0.05..+0.38 | +0.08 | +0.70 | -0.10 / +0.39 | - | - | 5% / 4% | UNPROVEN |
| momentum_catalyst | archetype=LP x regime=STRIKE | 27 | 121 | 37% | 31% | -0.19 | -0.25 | -0.07 | +0.06 | -0.20..+0.38 | +0.00 | +0.84 | +0.22 / -0.20 | - | - | 7% / 8% | UNPROVEN |
| momentum_catalyst | archetype=UR | 185 | 543 | 32% | 36% | -0.19 | -0.13 | -0.09 | -0.06 | -0.20..+0.08 | +0.00 | +0.83 | -0.17 / +0.03 | - | - | 6% / 4% | UNPROVEN |
| momentum_catalyst | archetype=UR x regime=NORMAL | 118 | 294 | 34% | 39% | -0.15 | -0.11 | -0.09 | -0.04 | -0.21..+0.13 | +0.00 | +0.84 | -0.02 / +0.04 | - | - | 4% / 4% | UNPROVEN |
| momentum_catalyst | archetype=UR x regime=RECOVERY | 50 | 156 | 24% | 35% | -0.32 | -0.11 | -0.22 | -0.21 | -0.47..+0.06 | -0.17 | +0.70 | -0.41 / -0.10 | - | - | 8% / 4% | UNPROVEN |
| momentum_catalyst | fno=cash | 410 | 1303 | 36% | 37% | -0.16 | -0.13 | -0.10 | -0.04 | -0.13..+0.06 | +0.00 | +0.84 | -0.15 / +0.09 | - | - | 5% / 5% | UNPROVEN |
| momentum_catalyst | fno=fno | 106 | 225 | 38% | 38% | -0.12 | -0.07 | -0.09 | -0.04 | -0.22..+0.16 | +0.00 | +0.84 | -0.26 / +0.16 | - | - | 3% / 5% | UNPROVEN |
| momentum_catalyst | liquidity=10to50cr | 309 | 915 | 34% | 38% | -0.20 | -0.12 | -0.09 | -0.08 | -0.19..+0.04 | +0.00 | +0.72 | -0.19 / +0.08 | - | - | 6% / 5% | UNPROVEN |
| momentum_catalyst | liquidity=ge50cr | 207 | 613 | 40% | 37% | -0.09 | -0.12 | -0.09 | +0.03 | -0.09..+0.17 | +0.00 | +0.84 | -0.14 / +0.14 | - | - | 3% / 5% | UNPROVEN |
| momentum_catalyst | regime=FLUSH | 22 | 94 | 36% | 43% | -0.13 | -0.02 | -0.16 | -0.11 | -0.49..+0.42 | +0.00 | +0.84 | -0.41 / +0.30 | - | - | 0% / 2% | UNPROVEN |
| momentum_catalyst | regime=NORMAL | 324 | 866 | 35% | 39% | -0.17 | -0.10 | -0.12 | -0.07 | -0.18..+0.04 | +0.00 | +0.80 | -0.17 / +0.06 | - | - | 4% / 5% | UNPROVEN |
| momentum_catalyst | regime=RECOVERY | 132 | 381 | 39% | 36% | -0.12 | -0.14 | -0.05 | +0.02 | -0.15..+0.19 | +0.00 | +0.87 | -0.22 / +0.22 | - | - | 6% / 4% | UNPROVEN |
| momentum_catalyst | regime=STRIKE | 38 | 187 | 37% | 30% | -0.20 | -0.25 | -0.07 | +0.05 | -0.13..+0.33 | +0.00 | +0.84 | +0.18 / -0.01 | - | - | 11% / 7% | UNPROVEN |
| weekly | archetype=LP | 464 | 2693 | 42% | 38% | -0.07 | -0.12 | -0.09 | +0.05 | -0.05..+0.13 | +0.00 | +0.83 | -0.01 / +0.09 | - | - | 3% / 6% | UNPROVEN |
| weekly | archetype=LP x regime=FLUSH | 33 | 129 | 30% | 43% | -0.28 | -0.09 | -0.17 | -0.19 | -0.42..+0.10 | +0.00 | +0.70 | -0.30 / -0.00 | - | - | 9% / 2% | UNPROVEN |
| weekly | archetype=LP x regime=NORMAL | 174 | 1659 | 32% | 38% | -0.19 | -0.12 | -0.13 | -0.07 | -0.22..+0.09 | +0.00 | +0.83 | -0.04 / -0.07 | - | - | 4% / 6% | UNPROVEN |
| weekly | archetype=LP x regime=RECOVERY | 195 | 665 | 52% | 40% | +0.01 | -0.11 | -0.04 | +0.13 | +0.00..+0.25 | +0.01 | +0.70 | -0.00 / +0.19 | - | - | 2% / 5% | UNPROVEN |
| weekly | archetype=LP x regime=STRIKE | 62 | 240 | 45% | 35% | +0.08 | -0.16 | -0.07 | +0.24 | -0.03..+0.47 | +0.00 | +0.70 | +0.13 / +0.07 | - | - | 3% / 8% | UNPROVEN |
| weekly | archetype=UR | 676 | 1499 | 37% | 36% | -0.06 | -0.10 | -0.09 | +0.04 | -0.05..+0.13 | +0.01 | +0.83 | +0.19 / -0.06 | - | - | 3% / 5% | UNPROVEN |
| weekly | archetype=UR x regime=FLUSH | 24 | 51 | 42% | 33% | -0.07 | -0.16 | -0.09 | +0.09 | -0.41..+0.54 | +0.00 | +0.84 | -0.09 / +0.21 | - | - | 0% / 4% | UNPROVEN |
| weekly | archetype=UR x regime=NORMAL | 371 | 930 | 40% | 36% | -0.02 | -0.10 | -0.05 | +0.08 | -0.04..+0.21 | +0.08 | +0.73 | +0.23 / +0.04 | - | - | 3% / 5% | PROMISING |
| weekly | archetype=UR x regime=RECOVERY | 218 | 383 | 31% | 36% | -0.12 | -0.11 | -0.09 | -0.02 | -0.17..+0.15 | +0.00 | +0.88 | +0.19 / -0.22 | - | - | 3% / 5% | UNPROVEN |
| weekly | archetype=UR x regime=STRIKE | 63 | 135 | 38% | 36% | -0.12 | -0.09 | -0.09 | -0.02 | -0.28..+0.21 | +0.00 | +0.88 | +0.13 / -0.27 | - | - | 3% / 4% | UNPROVEN |
| weekly | fno=cash | 814 | 3194 | 36% | 37% | -0.10 | -0.13 | -0.10 | +0.03 | -0.04..+0.10 | +0.00 | +0.84 | +0.07 / -0.02 | - | - | 3% / 6% | UNPROVEN |
| weekly | fno=fno | 326 | 998 | 47% | 38% | +0.01 | -0.08 | -0.04 | +0.09 | -0.03..+0.21 | +0.05 | +0.70 | +0.10 / +0.11 | - | - | 3% / 5% | PROMISING |
| weekly | liquidity=10to50cr | 655 | 2337 | 36% | 36% | -0.11 | -0.14 | -0.09 | +0.02 | -0.05..+0.10 | +0.00 | +0.84 | +0.08 / -0.04 | - | - | 3% / 6% | UNPROVEN |
| weekly | liquidity=ge50cr | 485 | 1855 | 44% | 39% | -0.01 | -0.09 | -0.05 | +0.08 | -0.02..+0.18 | +0.04 | +0.70 | +0.10 / +0.09 | - | - | 3% / 5% | PROMISING |
| weekly | regime=FLUSH | 57 | 180 | 35% | 40% | -0.20 | -0.11 | -0.16 | -0.08 | -0.32..+0.20 | +0.00 | +0.84 | -0.23 / +0.11 | - | - | 5% / 2% | UNPROVEN |
| weekly | regime=NORMAL | 545 | 2589 | 37% | 37% | -0.07 | -0.11 | -0.12 | +0.04 | -0.06..+0.15 | +0.00 | +0.84 | +0.13 / -0.00 | - | - | 3% / 6% | UNPROVEN |
| weekly | regime=RECOVERY | 413 | 1048 | 41% | 39% | -0.06 | -0.11 | -0.05 | +0.05 | -0.06..+0.17 | +0.00 | +0.83 | +0.06 / +0.00 | - | - | 2% / 5% | UNPROVEN |
| weekly | regime=STRIKE | 125 | 375 | 42% | 35% | -0.02 | -0.13 | -0.07 | +0.12 | -0.06..+0.27 | +0.00 | +0.71 | +0.12 / -0.08 | - | - | 3% / 7% | UNPROVEN |

## Rule time3

### In plain English

**Support stack helped.** In setup LP, regime STRIKE it won won 40% of trades vs 33% without it, for +0.12R per trade (95% CI -0.21 to +0.40). Status: **UNPROVEN**, not yet proven.

**Weekly support helped.** In setup LP, regime STRIKE it won won 45% of trades vs 35% without it, for +0.24R per trade (95% CI -0.03 to +0.47). Status: **UNPROVEN**, not yet proven.

**Burst first helped.** In setup LP, regime FLUSH it won won 45% of trades vs 35% without it, for +0.24R per trade (95% CI -0.12 to +0.49). Status: **UNPROVEN**, not yet proven.

**Burst on results first helped.** In setup LP, regime RECOVERY it won won 49% of trades vs 38% without it, for +0.16R per trade (95% CI -0.05 to +0.38). Status: **UNPROVEN**, not yet proven.

**Moving with a leader.** No cell had enough trades on both sides to compare, so this one is still unknown. Nothing to act on.


### Technical

| edge | cell | N+ | N- | win+ | win- | mean R+ | mean R- | shrunk R+ | delta R | 95% CI | shrunk delta | q | halves | OOS | holdout | round-trip + / - | status |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| confluence | archetype=LP | 406 | 1811 | 40% | 38% | -0.12 | -0.13 | -0.09 | +0.01 | -0.09..+0.11 | +0.00 | +0.88 | +0.03 / -0.01 | - | - | 5% / 5% | UNPROVEN |
| confluence | archetype=LP x regime=NORMAL | 200 | 1104 | 33% | 37% | -0.18 | -0.15 | -0.13 | -0.03 | -0.17..+0.12 | +0.00 | +0.84 | +0.04 / -0.12 | - | - | 6% / 5% | UNPROVEN |
| confluence | archetype=LP x regime=RECOVERY | 149 | 450 | 50% | 41% | -0.06 | -0.11 | -0.05 | +0.05 | -0.10..+0.18 | +0.00 | +0.84 | +0.03 / +0.02 | - | - | 3% / 5% | UNPROVEN |
| confluence | archetype=LP x regime=STRIKE | 42 | 163 | 40% | 33% | -0.07 | -0.19 | -0.07 | +0.12 | -0.21..+0.40 | +0.00 | +0.83 | +0.01 / +0.05 | - | - | 5% / 7% | UNPROVEN |
| confluence | archetype=UR | 438 | 1037 | 35% | 36% | -0.09 | -0.10 | -0.09 | +0.02 | -0.10..+0.13 | +0.00 | +0.86 | +0.11 / -0.05 | - | - | 5% / 3% | UNPROVEN |
| confluence | archetype=UR x regime=NORMAL | 268 | 602 | 35% | 36% | -0.06 | -0.11 | -0.09 | +0.06 | -0.11..+0.21 | +0.00 | +0.84 | +0.12 / +0.08 | - | - | 6% / 3% | UNPROVEN |
| confluence | archetype=UR x regime=RECOVERY | 125 | 296 | 31% | 35% | -0.14 | -0.08 | -0.09 | -0.06 | -0.26..+0.15 | +0.00 | +0.84 | +0.13 / -0.19 | - | - | 3% / 5% | UNPROVEN |
| confluence | archetype=UR x regime=STRIKE | 31 | 102 | 39% | 39% | -0.19 | -0.08 | -0.13 | -0.11 | -0.39..+0.08 | -0.08 | +0.83 | -0.26 / -0.18 | - | - | 6% / 3% | UNPROVEN |
| confluence | fno=cash | 625 | 2148 | 36% | 37% | -0.10 | -0.13 | -0.10 | +0.03 | -0.06..+0.12 | +0.00 | +0.84 | +0.10 / +0.00 | - | - | 5% / 5% | UNPROVEN |
| confluence | fno=fno | 219 | 700 | 39% | 38% | -0.10 | -0.08 | -0.09 | -0.02 | -0.16..+0.11 | +0.00 | +0.85 | -0.01 / -0.06 | - | - | 5% / 3% | UNPROVEN |
| confluence | liquidity=10to50cr | 489 | 1569 | 36% | 36% | -0.10 | -0.15 | -0.09 | +0.05 | -0.05..+0.15 | +0.00 | +0.83 | +0.10 / +0.02 | - | - | 5% / 5% | UNPROVEN |
| confluence | liquidity=ge50cr | 355 | 1279 | 39% | 39% | -0.10 | -0.08 | -0.09 | -0.02 | -0.12..+0.08 | +0.00 | +0.84 | +0.02 / -0.04 | - | - | 6% / 4% | UNPROVEN |
| confluence | regime=FLUSH | 29 | 131 | 34% | 44% | -0.03 | -0.03 | -0.16 | -0.00 | -0.35..+0.53 | +0.00 | +1.00 | +0.16 / -0.09 | - | - | 10% / 2% | UNPROVEN |
| confluence | regime=NORMAL | 468 | 1706 | 34% | 37% | -0.11 | -0.13 | -0.12 | +0.03 | -0.08..+0.14 | +0.00 | +0.84 | +0.09 / -0.01 | - | - | 6% / 4% | UNPROVEN |
| confluence | regime=RECOVERY | 274 | 746 | 41% | 38% | -0.10 | -0.10 | -0.05 | -0.00 | -0.12..+0.13 | +0.00 | +0.99 | +0.06 / -0.07 | - | - | 3% / 5% | UNPROVEN |
| confluence | regime=STRIKE | 73 | 265 | 40% | 35% | -0.12 | -0.15 | -0.07 | +0.03 | -0.17..+0.19 | +0.00 | +0.86 | -0.11 / -0.03 | - | - | 5% / 5% | UNPROVEN |
| momentum | archetype=LP | 1316 | 1841 | 38% | 39% | -0.12 | -0.11 | -0.09 | -0.01 | -0.08..+0.05 | +0.00 | +0.84 | -0.01 / -0.04 | - | - | 5% / 5% | UNPROVEN |
| momentum | archetype=LP x regime=FLUSH | 83 | 79 | 45% | 35% | -0.01 | -0.26 | -0.17 | +0.24 | -0.12..+0.49 | +0.00 | +0.70 | -0.18 / +0.39 | - | - | 2% / 4% | UNPROVEN |
| momentum | archetype=LP x regime=NORMAL | 778 | 1055 | 38% | 37% | -0.11 | -0.14 | -0.13 | +0.02 | -0.06..+0.11 | +0.00 | +0.84 | +0.08 / -0.04 | - | - | 5% / 6% | UNPROVEN |
| momentum | archetype=LP x regime=RECOVERY | 307 | 553 | 41% | 44% | -0.12 | -0.06 | -0.05 | -0.05 | -0.16..+0.07 | +0.00 | +0.83 | -0.04 / -0.06 | - | - | 5% / 4% | UNPROVEN |
| momentum | archetype=LP x regime=STRIKE | 148 | 154 | 32% | 42% | -0.24 | +0.01 | -0.13 | -0.25 | -0.44..-0.09 | -0.15 | +0.16 | -0.38 / -0.22 | - | - | 8% / 6% | UNPROVEN |
| momentum | archetype=UR | 728 | 1447 | 35% | 37% | -0.14 | -0.07 | -0.13 | -0.08 | -0.15..-0.00 | -0.08 | +0.70 | -0.16 / -0.05 | - | - | 5% / 4% | UNPROVEN |
| momentum | archetype=UR x regime=FLUSH | 33 | 42 | 33% | 38% | -0.10 | -0.17 | -0.09 | +0.07 | -0.30..+0.43 | +0.00 | +0.84 | +0.43 / +0.05 | - | - | 0% / 5% | UNPROVEN |
| momentum | archetype=UR x regime=NORMAL | 412 | 889 | 37% | 37% | -0.12 | -0.06 | -0.13 | -0.06 | -0.17..+0.05 | -0.04 | +0.83 | -0.20 / +0.04 | - | - | 4% / 5% | UNPROVEN |
| momentum | archetype=UR x regime=RECOVERY | 206 | 395 | 32% | 35% | -0.16 | -0.09 | -0.09 | -0.08 | -0.21..+0.05 | -0.01 | +0.80 | -0.09 / -0.09 | - | - | 5% / 4% | UNPROVEN |
| momentum | archetype=UR x regime=STRIKE | 77 | 121 | 30% | 40% | -0.24 | -0.01 | -0.19 | -0.23 | -0.42..-0.05 | -0.24 | +0.28 | -0.22 / -0.40 | - | - | 8% / 2% | UNPROVEN |
| momentum | fno=cash | 1713 | 2295 | 37% | 37% | -0.14 | -0.11 | -0.10 | -0.03 | -0.09..+0.03 | -0.01 | +0.83 | -0.04 / -0.06 | - | - | 5% / 5% | UNPROVEN |
| momentum | fno=fno | 331 | 993 | 38% | 41% | -0.09 | -0.05 | -0.09 | -0.04 | -0.16..+0.08 | -0.00 | +0.84 | -0.09 / -0.04 | - | - | 4% / 4% | UNPROVEN |
| momentum | liquidity=10to50cr | 1224 | 1768 | 37% | 36% | -0.14 | -0.12 | -0.09 | -0.02 | -0.08..+0.06 | +0.00 | +0.84 | -0.04 / -0.05 | - | - | 5% / 5% | UNPROVEN |
| momentum | liquidity=ge50cr | 820 | 1520 | 38% | 41% | -0.11 | -0.05 | -0.10 | -0.06 | -0.14..+0.02 | -0.03 | +0.70 | -0.09 / -0.04 | - | - | 4% / 5% | UNPROVEN |
| momentum | regime=FLUSH | 116 | 121 | 41% | 36% | -0.04 | -0.23 | -0.16 | +0.19 | -0.06..+0.38 | +0.05 | +0.70 | +0.02 / +0.25 | - | - | 2% / 4% | PROMISING |
| momentum | regime=NORMAL | 1190 | 1944 | 38% | 37% | -0.11 | -0.10 | -0.12 | -0.01 | -0.09..+0.06 | +0.00 | +0.84 | -0.04 / -0.01 | - | - | 4% / 6% | UNPROVEN |
| momentum | regime=RECOVERY | 513 | 948 | 37% | 41% | -0.13 | -0.07 | -0.05 | -0.06 | -0.15..+0.02 | +0.00 | +0.70 | -0.06 / -0.07 | - | - | 5% / 4% | UNPROVEN |
| momentum | regime=STRIKE | 225 | 275 | 31% | 41% | -0.24 | +0.00 | -0.16 | -0.24 | -0.36..-0.11 | -0.22 | +0.02 | -0.32 / -0.28 | - | - | 8% / 4% | HARMFUL |
| momentum_catalyst | archetype=LP | 331 | 985 | 39% | 38% | -0.14 | -0.12 | -0.09 | -0.02 | -0.13..+0.10 | +0.00 | +0.86 | -0.17 / +0.14 | - | - | 4% / 5% | UNPROVEN |
| momentum_catalyst | archetype=LP x regime=FLUSH | 16 | 67 | 31% | 48% | -0.24 | +0.04 | -0.17 | -0.28 | -0.67..+0.42 | +0.00 | +0.83 | -0.60 / +0.19 | - | - | 0% / 3% | UNPROVEN |
| momentum_catalyst | archetype=LP x regime=NORMAL | 206 | 572 | 35% | 39% | -0.18 | -0.09 | -0.13 | -0.09 | -0.23..+0.06 | -0.00 | +0.83 | -0.25 / +0.07 | - | - | 3% / 5% | UNPROVEN |
| momentum_catalyst | archetype=LP x regime=RECOVERY | 82 | 225 | 49% | 38% | +0.00 | -0.16 | -0.01 | +0.16 | -0.05..+0.38 | +0.08 | +0.70 | -0.10 / +0.39 | - | - | 5% / 4% | UNPROVEN |
| momentum_catalyst | archetype=LP x regime=STRIKE | 27 | 121 | 37% | 31% | -0.19 | -0.25 | -0.07 | +0.06 | -0.20..+0.38 | +0.00 | +0.84 | +0.22 / -0.20 | - | - | 7% / 8% | UNPROVEN |
| momentum_catalyst | archetype=UR | 185 | 543 | 32% | 36% | -0.19 | -0.13 | -0.09 | -0.06 | -0.20..+0.08 | +0.00 | +0.83 | -0.17 / +0.03 | - | - | 6% / 4% | UNPROVEN |
| momentum_catalyst | archetype=UR x regime=NORMAL | 118 | 294 | 34% | 39% | -0.15 | -0.11 | -0.09 | -0.04 | -0.21..+0.13 | +0.00 | +0.84 | -0.02 / +0.04 | - | - | 4% / 4% | UNPROVEN |
| momentum_catalyst | archetype=UR x regime=RECOVERY | 50 | 156 | 24% | 35% | -0.32 | -0.11 | -0.22 | -0.21 | -0.47..+0.06 | -0.17 | +0.70 | -0.41 / -0.10 | - | - | 8% / 4% | UNPROVEN |
| momentum_catalyst | fno=cash | 410 | 1303 | 36% | 37% | -0.16 | -0.13 | -0.10 | -0.04 | -0.13..+0.06 | +0.00 | +0.84 | -0.15 / +0.09 | - | - | 5% / 5% | UNPROVEN |
| momentum_catalyst | fno=fno | 106 | 225 | 38% | 38% | -0.12 | -0.07 | -0.09 | -0.04 | -0.22..+0.16 | +0.00 | +0.84 | -0.26 / +0.16 | - | - | 3% / 5% | UNPROVEN |
| momentum_catalyst | liquidity=10to50cr | 309 | 915 | 34% | 38% | -0.20 | -0.12 | -0.09 | -0.08 | -0.19..+0.04 | +0.00 | +0.72 | -0.19 / +0.08 | - | - | 6% / 5% | UNPROVEN |
| momentum_catalyst | liquidity=ge50cr | 207 | 613 | 40% | 37% | -0.09 | -0.12 | -0.09 | +0.03 | -0.09..+0.17 | +0.00 | +0.84 | -0.14 / +0.14 | - | - | 3% / 5% | UNPROVEN |
| momentum_catalyst | regime=FLUSH | 22 | 94 | 36% | 43% | -0.13 | -0.02 | -0.16 | -0.11 | -0.49..+0.42 | +0.00 | +0.84 | -0.41 / +0.30 | - | - | 0% / 2% | UNPROVEN |
| momentum_catalyst | regime=NORMAL | 324 | 866 | 35% | 39% | -0.17 | -0.10 | -0.12 | -0.07 | -0.18..+0.04 | +0.00 | +0.80 | -0.17 / +0.06 | - | - | 4% / 5% | UNPROVEN |
| momentum_catalyst | regime=RECOVERY | 132 | 381 | 39% | 36% | -0.12 | -0.14 | -0.05 | +0.02 | -0.15..+0.19 | +0.00 | +0.87 | -0.22 / +0.22 | - | - | 6% / 4% | UNPROVEN |
| momentum_catalyst | regime=STRIKE | 38 | 187 | 37% | 30% | -0.20 | -0.25 | -0.07 | +0.05 | -0.13..+0.33 | +0.00 | +0.84 | +0.18 / -0.01 | - | - | 11% / 7% | UNPROVEN |
| weekly | archetype=LP | 464 | 2693 | 42% | 38% | -0.07 | -0.12 | -0.09 | +0.05 | -0.05..+0.13 | +0.00 | +0.83 | -0.01 / +0.09 | - | - | 3% / 6% | UNPROVEN |
| weekly | archetype=LP x regime=FLUSH | 33 | 129 | 30% | 43% | -0.28 | -0.09 | -0.17 | -0.19 | -0.42..+0.10 | +0.00 | +0.70 | -0.30 / -0.00 | - | - | 9% / 2% | UNPROVEN |
| weekly | archetype=LP x regime=NORMAL | 174 | 1659 | 32% | 38% | -0.19 | -0.12 | -0.13 | -0.07 | -0.22..+0.09 | +0.00 | +0.83 | -0.04 / -0.07 | - | - | 4% / 6% | UNPROVEN |
| weekly | archetype=LP x regime=RECOVERY | 195 | 665 | 52% | 40% | +0.01 | -0.11 | -0.04 | +0.13 | +0.00..+0.25 | +0.01 | +0.70 | -0.00 / +0.19 | - | - | 2% / 5% | UNPROVEN |
| weekly | archetype=LP x regime=STRIKE | 62 | 240 | 45% | 35% | +0.08 | -0.16 | -0.07 | +0.24 | -0.03..+0.47 | +0.00 | +0.70 | +0.13 / +0.07 | - | - | 3% / 8% | UNPROVEN |
| weekly | archetype=UR | 676 | 1499 | 37% | 36% | -0.06 | -0.10 | -0.09 | +0.04 | -0.05..+0.13 | +0.01 | +0.83 | +0.19 / -0.06 | - | - | 3% / 5% | UNPROVEN |
| weekly | archetype=UR x regime=FLUSH | 24 | 51 | 42% | 33% | -0.07 | -0.16 | -0.09 | +0.09 | -0.41..+0.54 | +0.00 | +0.84 | -0.09 / +0.21 | - | - | 0% / 4% | UNPROVEN |
| weekly | archetype=UR x regime=NORMAL | 371 | 930 | 40% | 36% | -0.02 | -0.10 | -0.05 | +0.08 | -0.04..+0.21 | +0.08 | +0.73 | +0.23 / +0.04 | - | - | 3% / 5% | PROMISING |
| weekly | archetype=UR x regime=RECOVERY | 218 | 383 | 31% | 36% | -0.12 | -0.11 | -0.09 | -0.02 | -0.17..+0.15 | +0.00 | +0.88 | +0.19 / -0.22 | - | - | 3% / 5% | UNPROVEN |
| weekly | archetype=UR x regime=STRIKE | 63 | 135 | 38% | 36% | -0.12 | -0.09 | -0.09 | -0.02 | -0.28..+0.21 | +0.00 | +0.88 | +0.13 / -0.27 | - | - | 3% / 4% | UNPROVEN |
| weekly | fno=cash | 814 | 3194 | 36% | 37% | -0.10 | -0.13 | -0.10 | +0.03 | -0.04..+0.10 | +0.00 | +0.84 | +0.07 / -0.02 | - | - | 3% / 6% | UNPROVEN |
| weekly | fno=fno | 326 | 998 | 47% | 38% | +0.01 | -0.08 | -0.04 | +0.09 | -0.03..+0.21 | +0.05 | +0.70 | +0.10 / +0.11 | - | - | 3% / 5% | PROMISING |
| weekly | liquidity=10to50cr | 655 | 2337 | 36% | 36% | -0.11 | -0.14 | -0.09 | +0.02 | -0.05..+0.10 | +0.00 | +0.84 | +0.08 / -0.04 | - | - | 3% / 6% | UNPROVEN |
| weekly | liquidity=ge50cr | 485 | 1855 | 44% | 39% | -0.01 | -0.09 | -0.05 | +0.08 | -0.02..+0.18 | +0.04 | +0.70 | +0.10 / +0.09 | - | - | 3% / 5% | PROMISING |
| weekly | regime=FLUSH | 57 | 180 | 35% | 40% | -0.20 | -0.11 | -0.16 | -0.08 | -0.32..+0.20 | +0.00 | +0.84 | -0.23 / +0.11 | - | - | 5% / 2% | UNPROVEN |
| weekly | regime=NORMAL | 545 | 2589 | 37% | 37% | -0.07 | -0.11 | -0.12 | +0.04 | -0.06..+0.15 | +0.00 | +0.84 | +0.13 / -0.00 | - | - | 3% / 6% | UNPROVEN |
| weekly | regime=RECOVERY | 413 | 1048 | 41% | 39% | -0.06 | -0.11 | -0.05 | +0.05 | -0.06..+0.17 | +0.00 | +0.83 | +0.06 / +0.00 | - | - | 2% / 5% | UNPROVEN |
| weekly | regime=STRIKE | 125 | 375 | 42% | 35% | -0.02 | -0.13 | -0.07 | +0.12 | -0.06..+0.27 | +0.00 | +0.71 | +0.12 / -0.08 | - | - | 3% / 7% | UNPROVEN |

## Rule E1_hold5

### In plain English

**Support stack helped.** In setup LP, regime STRIKE it won won 40% of trades vs 33% without it, for +0.12R per trade (95% CI -0.21 to +0.40). Status: **UNPROVEN**, not yet proven.

**Weekly support helped.** In setup LP, regime STRIKE it won won 45% of trades vs 35% without it, for +0.24R per trade (95% CI -0.03 to +0.47). Status: **UNPROVEN**, not yet proven.

**Burst first helped.** In setup LP, regime FLUSH it won won 45% of trades vs 35% without it, for +0.24R per trade (95% CI -0.12 to +0.49). Status: **UNPROVEN**, not yet proven.

**Burst on results first helped.** In setup LP, regime RECOVERY it won won 49% of trades vs 38% without it, for +0.16R per trade (95% CI -0.05 to +0.38). Status: **UNPROVEN**, not yet proven.

**Moving with a leader.** No cell had enough trades on both sides to compare, so this one is still unknown. Nothing to act on.


### Technical

| edge | cell | N+ | N- | win+ | win- | mean R+ | mean R- | shrunk R+ | delta R | 95% CI | shrunk delta | q | halves | OOS | holdout | round-trip + / - | status |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| confluence | archetype=LP | 406 | 1811 | 40% | 38% | -0.12 | -0.13 | -0.09 | +0.01 | -0.09..+0.11 | +0.00 | +0.88 | +0.03 / -0.01 | - | - | 5% / 5% | UNPROVEN |
| confluence | archetype=LP x regime=NORMAL | 200 | 1104 | 33% | 37% | -0.18 | -0.15 | -0.15 | -0.03 | -0.17..+0.12 | +0.00 | +0.84 | +0.04 / -0.12 | - | - | 6% / 5% | UNPROVEN |
| confluence | archetype=LP x regime=RECOVERY | 149 | 450 | 50% | 41% | -0.06 | -0.11 | +0.00 | +0.05 | -0.10..+0.18 | +0.00 | +0.84 | +0.03 / +0.02 | - | - | 3% / 5% | UNPROVEN |
| confluence | archetype=LP x regime=STRIKE | 42 | 163 | 40% | 33% | -0.07 | -0.19 | -0.04 | +0.12 | -0.21..+0.40 | +0.00 | +0.83 | +0.01 / +0.05 | - | - | 5% / 7% | UNPROVEN |
| confluence | archetype=UR | 438 | 1037 | 35% | 36% | -0.09 | -0.10 | -0.09 | +0.02 | -0.10..+0.13 | +0.00 | +0.86 | +0.11 / -0.05 | - | - | 5% / 3% | UNPROVEN |
| confluence | archetype=UR x regime=NORMAL | 268 | 602 | 35% | 36% | -0.06 | -0.11 | -0.09 | +0.06 | -0.11..+0.21 | +0.00 | +0.84 | +0.12 / +0.08 | - | - | 6% / 3% | UNPROVEN |
| confluence | archetype=UR x regime=RECOVERY | 125 | 296 | 31% | 35% | -0.14 | -0.08 | -0.09 | -0.06 | -0.26..+0.15 | +0.00 | +0.84 | +0.13 / -0.19 | - | - | 3% / 5% | UNPROVEN |
| confluence | archetype=UR x regime=STRIKE | 31 | 102 | 39% | 39% | -0.19 | -0.08 | -0.09 | -0.11 | -0.39..+0.08 | +0.00 | +0.83 | -0.26 / -0.18 | - | - | 6% / 3% | UNPROVEN |
| confluence | fno=cash | 625 | 2148 | 36% | 37% | -0.10 | -0.13 | -0.08 | +0.03 | -0.06..+0.12 | +0.01 | +0.84 | +0.10 / +0.00 | - | - | 5% / 5% | PROMISING |
| confluence | fno=fno | 219 | 700 | 39% | 38% | -0.10 | -0.08 | -0.09 | -0.02 | -0.16..+0.11 | +0.00 | +0.85 | -0.01 / -0.06 | - | - | 5% / 3% | UNPROVEN |
| confluence | liquidity=10to50cr | 489 | 1569 | 36% | 36% | -0.10 | -0.15 | -0.09 | +0.05 | -0.05..+0.15 | +0.00 | +0.83 | +0.10 / +0.02 | - | - | 5% / 5% | UNPROVEN |
| confluence | liquidity=ge50cr | 355 | 1279 | 39% | 39% | -0.10 | -0.08 | -0.09 | -0.02 | -0.12..+0.08 | +0.00 | +0.84 | +0.02 / -0.04 | - | - | 6% / 4% | UNPROVEN |
| confluence | regime=FLUSH | 29 | 131 | 34% | 44% | -0.03 | -0.03 | -0.17 | -0.00 | -0.35..+0.53 | +0.00 | +1.00 | +0.16 / -0.09 | - | - | 10% / 2% | UNPROVEN |
| confluence | regime=NORMAL | 468 | 1706 | 34% | 37% | -0.11 | -0.13 | -0.13 | +0.03 | -0.08..+0.14 | +0.00 | +0.84 | +0.09 / -0.01 | - | - | 6% / 4% | UNPROVEN |
| confluence | regime=RECOVERY | 274 | 746 | 41% | 38% | -0.10 | -0.10 | -0.02 | -0.00 | -0.12..+0.13 | +0.00 | +0.99 | +0.06 / -0.07 | - | - | 3% / 5% | UNPROVEN |
| confluence | regime=STRIKE | 73 | 265 | 40% | 35% | -0.12 | -0.15 | -0.04 | +0.03 | -0.17..+0.19 | +0.00 | +0.86 | -0.11 / -0.03 | - | - | 5% / 5% | UNPROVEN |
| momentum | archetype=LP | 1316 | 1841 | 38% | 39% | -0.12 | -0.11 | -0.09 | -0.01 | -0.08..+0.05 | +0.00 | +0.84 | -0.01 / -0.04 | - | - | 5% / 5% | UNPROVEN |
| momentum | archetype=LP x regime=FLUSH | 83 | 79 | 45% | 35% | -0.01 | -0.26 | -0.21 | +0.24 | -0.12..+0.49 | +0.00 | +0.70 | -0.18 / +0.39 | - | - | 2% / 4% | UNPROVEN |
| momentum | archetype=LP x regime=NORMAL | 778 | 1055 | 38% | 37% | -0.11 | -0.14 | -0.15 | +0.02 | -0.06..+0.11 | +0.00 | +0.84 | +0.08 / -0.04 | - | - | 5% / 6% | UNPROVEN |
| momentum | archetype=LP x regime=RECOVERY | 307 | 553 | 41% | 44% | -0.12 | -0.06 | +0.00 | -0.05 | -0.16..+0.07 | +0.00 | +0.83 | -0.04 / -0.06 | - | - | 5% / 4% | UNPROVEN |
| momentum | archetype=LP x regime=STRIKE | 148 | 154 | 32% | 42% | -0.24 | +0.01 | -0.13 | -0.25 | -0.44..-0.09 | -0.22 | +0.16 | -0.38 / -0.22 | - | - | 8% / 6% | UNPROVEN |
| momentum | archetype=UR | 728 | 1447 | 35% | 37% | -0.14 | -0.07 | -0.13 | -0.08 | -0.15..-0.00 | -0.07 | +0.70 | -0.16 / -0.05 | - | - | 5% / 4% | UNPROVEN |
| momentum | archetype=UR x regime=FLUSH | 33 | 42 | 33% | 38% | -0.10 | -0.17 | -0.09 | +0.07 | -0.30..+0.43 | +0.00 | +0.84 | +0.43 / +0.05 | - | - | 0% / 5% | UNPROVEN |
| momentum | archetype=UR x regime=NORMAL | 412 | 889 | 37% | 37% | -0.12 | -0.06 | -0.12 | -0.06 | -0.17..+0.05 | -0.04 | +0.83 | -0.20 / +0.04 | - | - | 4% / 5% | UNPROVEN |
| momentum | archetype=UR x regime=RECOVERY | 206 | 395 | 32% | 35% | -0.16 | -0.09 | -0.09 | -0.08 | -0.21..+0.05 | +0.00 | +0.80 | -0.09 / -0.09 | - | - | 5% / 4% | UNPROVEN |
| momentum | archetype=UR x regime=STRIKE | 77 | 121 | 30% | 40% | -0.24 | -0.01 | -0.18 | -0.23 | -0.42..-0.05 | -0.27 | +0.28 | -0.22 / -0.40 | - | - | 8% / 2% | UNPROVEN |
| momentum | fno=cash | 1713 | 2295 | 37% | 37% | -0.14 | -0.11 | -0.09 | -0.03 | -0.09..+0.03 | -0.00 | +0.83 | -0.04 / -0.06 | - | - | 5% / 5% | UNPROVEN |
| momentum | fno=fno | 331 | 993 | 38% | 41% | -0.09 | -0.05 | -0.09 | -0.04 | -0.16..+0.08 | +0.00 | +0.84 | -0.09 / -0.04 | - | - | 4% / 4% | UNPROVEN |
| momentum | liquidity=10to50cr | 1224 | 1768 | 37% | 36% | -0.14 | -0.12 | -0.09 | -0.02 | -0.08..+0.06 | +0.00 | +0.84 | -0.04 / -0.05 | - | - | 5% / 5% | UNPROVEN |
| momentum | liquidity=ge50cr | 820 | 1520 | 38% | 41% | -0.11 | -0.05 | -0.09 | -0.06 | -0.14..+0.02 | +0.00 | +0.70 | -0.09 / -0.04 | - | - | 4% / 5% | UNPROVEN |
| momentum | regime=FLUSH | 116 | 121 | 41% | 36% | -0.04 | -0.23 | -0.17 | +0.19 | -0.06..+0.38 | +0.00 | +0.70 | +0.02 / +0.25 | - | - | 2% / 4% | UNPROVEN |
| momentum | regime=NORMAL | 1190 | 1944 | 38% | 37% | -0.11 | -0.10 | -0.13 | -0.01 | -0.09..+0.06 | +0.00 | +0.84 | -0.04 / -0.01 | - | - | 4% / 6% | UNPROVEN |
| momentum | regime=RECOVERY | 513 | 948 | 37% | 41% | -0.13 | -0.07 | -0.02 | -0.06 | -0.15..+0.02 | +0.00 | +0.70 | -0.06 / -0.07 | - | - | 5% / 4% | UNPROVEN |
| momentum | regime=STRIKE | 225 | 275 | 31% | 41% | -0.24 | +0.00 | -0.16 | -0.24 | -0.36..-0.11 | -0.28 | +0.02 | -0.32 / -0.28 | - | - | 8% / 4% | HARMFUL |
| momentum_catalyst | archetype=LP | 331 | 985 | 39% | 38% | -0.14 | -0.12 | -0.09 | -0.02 | -0.13..+0.10 | +0.00 | +0.86 | -0.17 / +0.14 | - | - | 4% / 5% | UNPROVEN |
| momentum_catalyst | archetype=LP x regime=FLUSH | 16 | 67 | 31% | 48% | -0.24 | +0.04 | -0.21 | -0.28 | -0.67..+0.42 | +0.00 | +0.83 | -0.60 / +0.19 | - | - | 0% / 3% | UNPROVEN |
| momentum_catalyst | archetype=LP x regime=NORMAL | 206 | 572 | 35% | 39% | -0.18 | -0.09 | -0.15 | -0.09 | -0.23..+0.06 | +0.00 | +0.83 | -0.25 / +0.07 | - | - | 3% / 5% | UNPROVEN |
| momentum_catalyst | archetype=LP x regime=RECOVERY | 82 | 225 | 49% | 38% | +0.00 | -0.16 | +0.03 | +0.16 | -0.05..+0.38 | +0.03 | +0.70 | -0.10 / +0.39 | - | - | 5% / 4% | UNPROVEN |
| momentum_catalyst | archetype=LP x regime=STRIKE | 27 | 121 | 37% | 31% | -0.19 | -0.25 | -0.04 | +0.06 | -0.20..+0.38 | +0.00 | +0.84 | +0.22 / -0.20 | - | - | 7% / 8% | UNPROVEN |
| momentum_catalyst | archetype=UR | 185 | 543 | 32% | 36% | -0.19 | -0.13 | -0.09 | -0.06 | -0.20..+0.08 | +0.00 | +0.83 | -0.17 / +0.03 | - | - | 6% / 4% | UNPROVEN |
| momentum_catalyst | archetype=UR x regime=NORMAL | 118 | 294 | 34% | 39% | -0.15 | -0.11 | -0.09 | -0.04 | -0.21..+0.13 | +0.00 | +0.84 | -0.02 / +0.04 | - | - | 4% / 4% | UNPROVEN |
| momentum_catalyst | archetype=UR x regime=RECOVERY | 50 | 156 | 24% | 35% | -0.32 | -0.11 | -0.09 | -0.21 | -0.47..+0.06 | +0.00 | +0.70 | -0.41 / -0.10 | - | - | 8% / 4% | UNPROVEN |
| momentum_catalyst | fno=cash | 410 | 1303 | 36% | 37% | -0.16 | -0.13 | -0.09 | -0.04 | -0.13..+0.06 | +0.00 | +0.84 | -0.15 / +0.09 | - | - | 5% / 5% | UNPROVEN |
| momentum_catalyst | fno=fno | 106 | 225 | 38% | 38% | -0.12 | -0.07 | -0.09 | -0.04 | -0.22..+0.16 | +0.00 | +0.84 | -0.26 / +0.16 | - | - | 3% / 5% | UNPROVEN |
| momentum_catalyst | liquidity=10to50cr | 309 | 915 | 34% | 38% | -0.20 | -0.12 | -0.09 | -0.08 | -0.19..+0.04 | +0.00 | +0.72 | -0.19 / +0.08 | - | - | 6% / 5% | UNPROVEN |
| momentum_catalyst | liquidity=ge50cr | 207 | 613 | 40% | 37% | -0.09 | -0.12 | -0.09 | +0.03 | -0.09..+0.17 | +0.00 | +0.84 | -0.14 / +0.14 | - | - | 3% / 5% | UNPROVEN |
| momentum_catalyst | regime=FLUSH | 22 | 94 | 36% | 43% | -0.13 | -0.02 | -0.17 | -0.11 | -0.49..+0.42 | +0.00 | +0.84 | -0.41 / +0.30 | - | - | 0% / 2% | UNPROVEN |
| momentum_catalyst | regime=NORMAL | 324 | 866 | 35% | 39% | -0.17 | -0.10 | -0.14 | -0.07 | -0.18..+0.04 | -0.01 | +0.80 | -0.17 / +0.06 | - | - | 4% / 5% | UNPROVEN |
| momentum_catalyst | regime=RECOVERY | 132 | 381 | 39% | 36% | -0.12 | -0.14 | -0.02 | +0.02 | -0.15..+0.19 | +0.00 | +0.87 | -0.22 / +0.22 | - | - | 6% / 4% | UNPROVEN |
| momentum_catalyst | regime=STRIKE | 38 | 187 | 37% | 30% | -0.20 | -0.25 | -0.04 | +0.05 | -0.13..+0.33 | +0.00 | +0.84 | +0.18 / -0.01 | - | - | 11% / 7% | UNPROVEN |
| weekly | archetype=LP | 464 | 2693 | 42% | 38% | -0.07 | -0.12 | -0.09 | +0.05 | -0.05..+0.13 | +0.00 | +0.83 | -0.01 / +0.09 | - | - | 3% / 6% | UNPROVEN |
| weekly | archetype=LP x regime=FLUSH | 33 | 129 | 30% | 43% | -0.28 | -0.09 | -0.21 | -0.19 | -0.42..+0.10 | +0.00 | +0.70 | -0.30 / -0.00 | - | - | 9% / 2% | UNPROVEN |
| weekly | archetype=LP x regime=NORMAL | 174 | 1659 | 32% | 38% | -0.19 | -0.12 | -0.15 | -0.07 | -0.22..+0.09 | +0.00 | +0.83 | -0.04 / -0.07 | - | - | 4% / 6% | UNPROVEN |
| weekly | archetype=LP x regime=RECOVERY | 195 | 665 | 52% | 40% | +0.01 | -0.11 | +0.00 | +0.13 | +0.00..+0.25 | +0.00 | +0.70 | -0.00 / +0.19 | - | - | 2% / 5% | UNPROVEN |
| weekly | archetype=LP x regime=STRIKE | 62 | 240 | 45% | 35% | +0.08 | -0.16 | -0.04 | +0.24 | -0.03..+0.47 | +0.00 | +0.70 | +0.13 / +0.07 | - | - | 3% / 8% | UNPROVEN |
| weekly | archetype=UR | 676 | 1499 | 37% | 36% | -0.06 | -0.10 | -0.09 | +0.04 | -0.05..+0.13 | +0.00 | +0.83 | +0.19 / -0.06 | - | - | 3% / 5% | UNPROVEN |
| weekly | archetype=UR x regime=FLUSH | 24 | 51 | 42% | 33% | -0.07 | -0.16 | -0.09 | +0.09 | -0.41..+0.54 | +0.00 | +0.84 | -0.09 / +0.21 | - | - | 0% / 4% | UNPROVEN |
| weekly | archetype=UR x regime=NORMAL | 371 | 930 | 40% | 36% | -0.02 | -0.10 | -0.09 | +0.08 | -0.04..+0.21 | +0.01 | +0.73 | +0.23 / +0.04 | - | - | 3% / 5% | PROMISING |
| weekly | archetype=UR x regime=RECOVERY | 218 | 383 | 31% | 36% | -0.12 | -0.11 | -0.09 | -0.02 | -0.17..+0.15 | +0.00 | +0.88 | +0.19 / -0.22 | - | - | 3% / 5% | UNPROVEN |
| weekly | archetype=UR x regime=STRIKE | 63 | 135 | 38% | 36% | -0.12 | -0.09 | -0.09 | -0.02 | -0.28..+0.21 | +0.00 | +0.88 | +0.13 / -0.27 | - | - | 3% / 4% | UNPROVEN |
| weekly | fno=cash | 814 | 3194 | 36% | 37% | -0.10 | -0.13 | -0.09 | +0.03 | -0.04..+0.10 | +0.00 | +0.84 | +0.07 / -0.02 | - | - | 3% / 6% | UNPROVEN |
| weekly | fno=fno | 326 | 998 | 47% | 38% | +0.01 | -0.08 | -0.07 | +0.09 | -0.03..+0.21 | +0.02 | +0.70 | +0.10 / +0.11 | - | - | 3% / 5% | PROMISING |
| weekly | liquidity=10to50cr | 655 | 2337 | 36% | 36% | -0.11 | -0.14 | -0.09 | +0.02 | -0.05..+0.10 | +0.00 | +0.84 | +0.08 / -0.04 | - | - | 3% / 6% | UNPROVEN |
| weekly | liquidity=ge50cr | 485 | 1855 | 44% | 39% | -0.01 | -0.09 | -0.04 | +0.08 | -0.02..+0.18 | +0.07 | +0.70 | +0.10 / +0.09 | - | - | 3% / 5% | PROMISING |
| weekly | regime=FLUSH | 57 | 180 | 35% | 40% | -0.20 | -0.11 | -0.17 | -0.08 | -0.32..+0.20 | +0.00 | +0.84 | -0.23 / +0.11 | - | - | 5% / 2% | UNPROVEN |
| weekly | regime=NORMAL | 545 | 2589 | 37% | 37% | -0.07 | -0.11 | -0.13 | +0.04 | -0.06..+0.15 | +0.00 | +0.84 | +0.13 / -0.00 | - | - | 3% / 6% | UNPROVEN |
| weekly | regime=RECOVERY | 413 | 1048 | 41% | 39% | -0.06 | -0.11 | -0.02 | +0.05 | -0.06..+0.17 | +0.00 | +0.83 | +0.06 / +0.00 | - | - | 2% / 5% | UNPROVEN |
| weekly | regime=STRIKE | 125 | 375 | 42% | 35% | -0.02 | -0.13 | -0.04 | +0.12 | -0.06..+0.27 | +0.00 | +0.71 | +0.12 / -0.08 | - | - | 3% / 7% | UNPROVEN |

## Rule hold5

### In plain English

**Support stack helped.** In setup LP, regime STRIKE it won won 40% of trades vs 33% without it, for +0.12R per trade (95% CI -0.21 to +0.40). Status: **UNPROVEN**, not yet proven.

**Weekly support helped.** In setup LP, regime STRIKE it won won 45% of trades vs 35% without it, for +0.24R per trade (95% CI -0.03 to +0.47). Status: **UNPROVEN**, not yet proven.

**Burst first helped.** In setup LP, regime FLUSH it won won 45% of trades vs 35% without it, for +0.24R per trade (95% CI -0.12 to +0.49). Status: **UNPROVEN**, not yet proven.

**Burst on results first helped.** In setup LP, regime RECOVERY it won won 49% of trades vs 38% without it, for +0.16R per trade (95% CI -0.05 to +0.38). Status: **UNPROVEN**, not yet proven.

**Moving with a leader.** No cell had enough trades on both sides to compare, so this one is still unknown. Nothing to act on.


### Technical

| edge | cell | N+ | N- | win+ | win- | mean R+ | mean R- | shrunk R+ | delta R | 95% CI | shrunk delta | q | halves | OOS | holdout | round-trip + / - | status |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| confluence | archetype=LP | 406 | 1811 | 40% | 38% | -0.12 | -0.13 | -0.09 | +0.01 | -0.09..+0.11 | +0.00 | +0.88 | +0.03 / -0.01 | - | - | 5% / 5% | UNPROVEN |
| confluence | archetype=LP x regime=NORMAL | 200 | 1104 | 33% | 37% | -0.18 | -0.15 | -0.15 | -0.03 | -0.17..+0.12 | +0.00 | +0.84 | +0.04 / -0.12 | - | - | 6% / 5% | UNPROVEN |
| confluence | archetype=LP x regime=RECOVERY | 149 | 450 | 50% | 41% | -0.06 | -0.11 | +0.00 | +0.05 | -0.10..+0.18 | +0.00 | +0.84 | +0.03 / +0.02 | - | - | 3% / 5% | UNPROVEN |
| confluence | archetype=LP x regime=STRIKE | 42 | 163 | 40% | 33% | -0.07 | -0.19 | -0.04 | +0.12 | -0.21..+0.40 | +0.00 | +0.83 | +0.01 / +0.05 | - | - | 5% / 7% | UNPROVEN |
| confluence | archetype=UR | 438 | 1037 | 35% | 36% | -0.09 | -0.10 | -0.09 | +0.02 | -0.10..+0.13 | +0.00 | +0.86 | +0.11 / -0.05 | - | - | 5% / 3% | UNPROVEN |
| confluence | archetype=UR x regime=NORMAL | 268 | 602 | 35% | 36% | -0.06 | -0.11 | -0.09 | +0.06 | -0.11..+0.21 | +0.00 | +0.84 | +0.12 / +0.08 | - | - | 6% / 3% | UNPROVEN |
| confluence | archetype=UR x regime=RECOVERY | 125 | 296 | 31% | 35% | -0.14 | -0.08 | -0.09 | -0.06 | -0.26..+0.15 | +0.00 | +0.84 | +0.13 / -0.19 | - | - | 3% / 5% | UNPROVEN |
| confluence | archetype=UR x regime=STRIKE | 31 | 102 | 39% | 39% | -0.19 | -0.08 | -0.09 | -0.11 | -0.39..+0.08 | +0.00 | +0.83 | -0.26 / -0.18 | - | - | 6% / 3% | UNPROVEN |
| confluence | fno=cash | 625 | 2148 | 36% | 37% | -0.10 | -0.13 | -0.08 | +0.03 | -0.06..+0.12 | +0.01 | +0.84 | +0.10 / +0.00 | - | - | 5% / 5% | PROMISING |
| confluence | fno=fno | 219 | 700 | 39% | 38% | -0.10 | -0.08 | -0.09 | -0.02 | -0.16..+0.11 | +0.00 | +0.85 | -0.01 / -0.06 | - | - | 5% / 3% | UNPROVEN |
| confluence | liquidity=10to50cr | 489 | 1569 | 36% | 36% | -0.10 | -0.15 | -0.09 | +0.05 | -0.05..+0.15 | +0.00 | +0.83 | +0.10 / +0.02 | - | - | 5% / 5% | UNPROVEN |
| confluence | liquidity=ge50cr | 355 | 1279 | 39% | 39% | -0.10 | -0.08 | -0.09 | -0.02 | -0.12..+0.08 | +0.00 | +0.84 | +0.02 / -0.04 | - | - | 6% / 4% | UNPROVEN |
| confluence | regime=FLUSH | 29 | 131 | 34% | 44% | -0.03 | -0.03 | -0.17 | -0.00 | -0.35..+0.53 | +0.00 | +1.00 | +0.16 / -0.09 | - | - | 10% / 2% | UNPROVEN |
| confluence | regime=NORMAL | 468 | 1706 | 34% | 37% | -0.11 | -0.13 | -0.13 | +0.03 | -0.08..+0.14 | +0.00 | +0.84 | +0.09 / -0.01 | - | - | 6% / 4% | UNPROVEN |
| confluence | regime=RECOVERY | 274 | 746 | 41% | 38% | -0.10 | -0.10 | -0.02 | -0.00 | -0.12..+0.13 | +0.00 | +0.99 | +0.06 / -0.07 | - | - | 3% / 5% | UNPROVEN |
| confluence | regime=STRIKE | 73 | 265 | 40% | 35% | -0.12 | -0.15 | -0.04 | +0.03 | -0.17..+0.19 | +0.00 | +0.86 | -0.11 / -0.03 | - | - | 5% / 5% | UNPROVEN |
| momentum | archetype=LP | 1316 | 1841 | 38% | 39% | -0.12 | -0.11 | -0.09 | -0.01 | -0.08..+0.05 | +0.00 | +0.84 | -0.01 / -0.04 | - | - | 5% / 5% | UNPROVEN |
| momentum | archetype=LP x regime=FLUSH | 83 | 79 | 45% | 35% | -0.01 | -0.26 | -0.21 | +0.24 | -0.12..+0.49 | +0.00 | +0.70 | -0.18 / +0.39 | - | - | 2% / 4% | UNPROVEN |
| momentum | archetype=LP x regime=NORMAL | 778 | 1055 | 38% | 37% | -0.11 | -0.14 | -0.15 | +0.02 | -0.06..+0.11 | +0.00 | +0.84 | +0.08 / -0.04 | - | - | 5% / 6% | UNPROVEN |
| momentum | archetype=LP x regime=RECOVERY | 307 | 553 | 41% | 44% | -0.12 | -0.06 | +0.00 | -0.05 | -0.16..+0.07 | +0.00 | +0.83 | -0.04 / -0.06 | - | - | 5% / 4% | UNPROVEN |
| momentum | archetype=LP x regime=STRIKE | 148 | 154 | 32% | 42% | -0.24 | +0.01 | -0.13 | -0.25 | -0.44..-0.09 | -0.22 | +0.16 | -0.38 / -0.22 | - | - | 8% / 6% | UNPROVEN |
| momentum | archetype=UR | 728 | 1447 | 35% | 37% | -0.14 | -0.07 | -0.13 | -0.08 | -0.15..-0.00 | -0.07 | +0.70 | -0.16 / -0.05 | - | - | 5% / 4% | UNPROVEN |
| momentum | archetype=UR x regime=FLUSH | 33 | 42 | 33% | 38% | -0.10 | -0.17 | -0.09 | +0.07 | -0.30..+0.43 | +0.00 | +0.84 | +0.43 / +0.05 | - | - | 0% / 5% | UNPROVEN |
| momentum | archetype=UR x regime=NORMAL | 412 | 889 | 37% | 37% | -0.12 | -0.06 | -0.12 | -0.06 | -0.17..+0.05 | -0.04 | +0.83 | -0.20 / +0.04 | - | - | 4% / 5% | UNPROVEN |
| momentum | archetype=UR x regime=RECOVERY | 206 | 395 | 32% | 35% | -0.16 | -0.09 | -0.09 | -0.08 | -0.21..+0.05 | +0.00 | +0.80 | -0.09 / -0.09 | - | - | 5% / 4% | UNPROVEN |
| momentum | archetype=UR x regime=STRIKE | 77 | 121 | 30% | 40% | -0.24 | -0.01 | -0.18 | -0.23 | -0.42..-0.05 | -0.27 | +0.28 | -0.22 / -0.40 | - | - | 8% / 2% | UNPROVEN |
| momentum | fno=cash | 1713 | 2295 | 37% | 37% | -0.14 | -0.11 | -0.09 | -0.03 | -0.09..+0.03 | -0.00 | +0.83 | -0.04 / -0.06 | - | - | 5% / 5% | UNPROVEN |
| momentum | fno=fno | 331 | 993 | 38% | 41% | -0.09 | -0.05 | -0.09 | -0.04 | -0.16..+0.08 | +0.00 | +0.84 | -0.09 / -0.04 | - | - | 4% / 4% | UNPROVEN |
| momentum | liquidity=10to50cr | 1224 | 1768 | 37% | 36% | -0.14 | -0.12 | -0.09 | -0.02 | -0.08..+0.06 | +0.00 | +0.84 | -0.04 / -0.05 | - | - | 5% / 5% | UNPROVEN |
| momentum | liquidity=ge50cr | 820 | 1520 | 38% | 41% | -0.11 | -0.05 | -0.09 | -0.06 | -0.14..+0.02 | +0.00 | +0.70 | -0.09 / -0.04 | - | - | 4% / 5% | UNPROVEN |
| momentum | regime=FLUSH | 116 | 121 | 41% | 36% | -0.04 | -0.23 | -0.17 | +0.19 | -0.06..+0.38 | +0.00 | +0.70 | +0.02 / +0.25 | - | - | 2% / 4% | UNPROVEN |
| momentum | regime=NORMAL | 1190 | 1944 | 38% | 37% | -0.11 | -0.10 | -0.13 | -0.01 | -0.09..+0.06 | +0.00 | +0.84 | -0.04 / -0.01 | - | - | 4% / 6% | UNPROVEN |
| momentum | regime=RECOVERY | 513 | 948 | 37% | 41% | -0.13 | -0.07 | -0.02 | -0.06 | -0.15..+0.02 | +0.00 | +0.70 | -0.06 / -0.07 | - | - | 5% / 4% | UNPROVEN |
| momentum | regime=STRIKE | 225 | 275 | 31% | 41% | -0.24 | +0.00 | -0.16 | -0.24 | -0.36..-0.11 | -0.28 | +0.02 | -0.32 / -0.28 | - | - | 8% / 4% | HARMFUL |
| momentum_catalyst | archetype=LP | 331 | 985 | 39% | 38% | -0.14 | -0.12 | -0.09 | -0.02 | -0.13..+0.10 | +0.00 | +0.86 | -0.17 / +0.14 | - | - | 4% / 5% | UNPROVEN |
| momentum_catalyst | archetype=LP x regime=FLUSH | 16 | 67 | 31% | 48% | -0.24 | +0.04 | -0.21 | -0.28 | -0.67..+0.42 | +0.00 | +0.83 | -0.60 / +0.19 | - | - | 0% / 3% | UNPROVEN |
| momentum_catalyst | archetype=LP x regime=NORMAL | 206 | 572 | 35% | 39% | -0.18 | -0.09 | -0.15 | -0.09 | -0.23..+0.06 | +0.00 | +0.83 | -0.25 / +0.07 | - | - | 3% / 5% | UNPROVEN |
| momentum_catalyst | archetype=LP x regime=RECOVERY | 82 | 225 | 49% | 38% | +0.00 | -0.16 | +0.03 | +0.16 | -0.05..+0.38 | +0.03 | +0.70 | -0.10 / +0.39 | - | - | 5% / 4% | UNPROVEN |
| momentum_catalyst | archetype=LP x regime=STRIKE | 27 | 121 | 37% | 31% | -0.19 | -0.25 | -0.04 | +0.06 | -0.20..+0.38 | +0.00 | +0.84 | +0.22 / -0.20 | - | - | 7% / 8% | UNPROVEN |
| momentum_catalyst | archetype=UR | 185 | 543 | 32% | 36% | -0.19 | -0.13 | -0.09 | -0.06 | -0.20..+0.08 | +0.00 | +0.83 | -0.17 / +0.03 | - | - | 6% / 4% | UNPROVEN |
| momentum_catalyst | archetype=UR x regime=NORMAL | 118 | 294 | 34% | 39% | -0.15 | -0.11 | -0.09 | -0.04 | -0.21..+0.13 | +0.00 | +0.84 | -0.02 / +0.04 | - | - | 4% / 4% | UNPROVEN |
| momentum_catalyst | archetype=UR x regime=RECOVERY | 50 | 156 | 24% | 35% | -0.32 | -0.11 | -0.09 | -0.21 | -0.47..+0.06 | +0.00 | +0.70 | -0.41 / -0.10 | - | - | 8% / 4% | UNPROVEN |
| momentum_catalyst | fno=cash | 410 | 1303 | 36% | 37% | -0.16 | -0.13 | -0.09 | -0.04 | -0.13..+0.06 | +0.00 | +0.84 | -0.15 / +0.09 | - | - | 5% / 5% | UNPROVEN |
| momentum_catalyst | fno=fno | 106 | 225 | 38% | 38% | -0.12 | -0.07 | -0.09 | -0.04 | -0.22..+0.16 | +0.00 | +0.84 | -0.26 / +0.16 | - | - | 3% / 5% | UNPROVEN |
| momentum_catalyst | liquidity=10to50cr | 309 | 915 | 34% | 38% | -0.20 | -0.12 | -0.09 | -0.08 | -0.19..+0.04 | +0.00 | +0.72 | -0.19 / +0.08 | - | - | 6% / 5% | UNPROVEN |
| momentum_catalyst | liquidity=ge50cr | 207 | 613 | 40% | 37% | -0.09 | -0.12 | -0.09 | +0.03 | -0.09..+0.17 | +0.00 | +0.84 | -0.14 / +0.14 | - | - | 3% / 5% | UNPROVEN |
| momentum_catalyst | regime=FLUSH | 22 | 94 | 36% | 43% | -0.13 | -0.02 | -0.17 | -0.11 | -0.49..+0.42 | +0.00 | +0.84 | -0.41 / +0.30 | - | - | 0% / 2% | UNPROVEN |
| momentum_catalyst | regime=NORMAL | 324 | 866 | 35% | 39% | -0.17 | -0.10 | -0.14 | -0.07 | -0.18..+0.04 | -0.01 | +0.80 | -0.17 / +0.06 | - | - | 4% / 5% | UNPROVEN |
| momentum_catalyst | regime=RECOVERY | 132 | 381 | 39% | 36% | -0.12 | -0.14 | -0.02 | +0.02 | -0.15..+0.19 | +0.00 | +0.87 | -0.22 / +0.22 | - | - | 6% / 4% | UNPROVEN |
| momentum_catalyst | regime=STRIKE | 38 | 187 | 37% | 30% | -0.20 | -0.25 | -0.04 | +0.05 | -0.13..+0.33 | +0.00 | +0.84 | +0.18 / -0.01 | - | - | 11% / 7% | UNPROVEN |
| weekly | archetype=LP | 464 | 2693 | 42% | 38% | -0.07 | -0.12 | -0.09 | +0.05 | -0.05..+0.13 | +0.00 | +0.83 | -0.01 / +0.09 | - | - | 3% / 6% | UNPROVEN |
| weekly | archetype=LP x regime=FLUSH | 33 | 129 | 30% | 43% | -0.28 | -0.09 | -0.21 | -0.19 | -0.42..+0.10 | +0.00 | +0.70 | -0.30 / -0.00 | - | - | 9% / 2% | UNPROVEN |
| weekly | archetype=LP x regime=NORMAL | 174 | 1659 | 32% | 38% | -0.19 | -0.12 | -0.15 | -0.07 | -0.22..+0.09 | +0.00 | +0.83 | -0.04 / -0.07 | - | - | 4% / 6% | UNPROVEN |
| weekly | archetype=LP x regime=RECOVERY | 195 | 665 | 52% | 40% | +0.01 | -0.11 | +0.00 | +0.13 | +0.00..+0.25 | +0.00 | +0.70 | -0.00 / +0.19 | - | - | 2% / 5% | UNPROVEN |
| weekly | archetype=LP x regime=STRIKE | 62 | 240 | 45% | 35% | +0.08 | -0.16 | -0.04 | +0.24 | -0.03..+0.47 | +0.00 | +0.70 | +0.13 / +0.07 | - | - | 3% / 8% | UNPROVEN |
| weekly | archetype=UR | 676 | 1499 | 37% | 36% | -0.06 | -0.10 | -0.09 | +0.04 | -0.05..+0.13 | +0.00 | +0.83 | +0.19 / -0.06 | - | - | 3% / 5% | UNPROVEN |
| weekly | archetype=UR x regime=FLUSH | 24 | 51 | 42% | 33% | -0.07 | -0.16 | -0.09 | +0.09 | -0.41..+0.54 | +0.00 | +0.84 | -0.09 / +0.21 | - | - | 0% / 4% | UNPROVEN |
| weekly | archetype=UR x regime=NORMAL | 371 | 930 | 40% | 36% | -0.02 | -0.10 | -0.09 | +0.08 | -0.04..+0.21 | +0.01 | +0.73 | +0.23 / +0.04 | - | - | 3% / 5% | PROMISING |
| weekly | archetype=UR x regime=RECOVERY | 218 | 383 | 31% | 36% | -0.12 | -0.11 | -0.09 | -0.02 | -0.17..+0.15 | +0.00 | +0.88 | +0.19 / -0.22 | - | - | 3% / 5% | UNPROVEN |
| weekly | archetype=UR x regime=STRIKE | 63 | 135 | 38% | 36% | -0.12 | -0.09 | -0.09 | -0.02 | -0.28..+0.21 | +0.00 | +0.88 | +0.13 / -0.27 | - | - | 3% / 4% | UNPROVEN |
| weekly | fno=cash | 814 | 3194 | 36% | 37% | -0.10 | -0.13 | -0.09 | +0.03 | -0.04..+0.10 | +0.00 | +0.84 | +0.07 / -0.02 | - | - | 3% / 6% | UNPROVEN |
| weekly | fno=fno | 326 | 998 | 47% | 38% | +0.01 | -0.08 | -0.07 | +0.09 | -0.03..+0.21 | +0.02 | +0.70 | +0.10 / +0.11 | - | - | 3% / 5% | PROMISING |
| weekly | liquidity=10to50cr | 655 | 2337 | 36% | 36% | -0.11 | -0.14 | -0.09 | +0.02 | -0.05..+0.10 | +0.00 | +0.84 | +0.08 / -0.04 | - | - | 3% / 6% | UNPROVEN |
| weekly | liquidity=ge50cr | 485 | 1855 | 44% | 39% | -0.01 | -0.09 | -0.04 | +0.08 | -0.02..+0.18 | +0.07 | +0.70 | +0.10 / +0.09 | - | - | 3% / 5% | PROMISING |
| weekly | regime=FLUSH | 57 | 180 | 35% | 40% | -0.20 | -0.11 | -0.17 | -0.08 | -0.32..+0.20 | +0.00 | +0.84 | -0.23 / +0.11 | - | - | 5% / 2% | UNPROVEN |
| weekly | regime=NORMAL | 545 | 2589 | 37% | 37% | -0.07 | -0.11 | -0.13 | +0.04 | -0.06..+0.15 | +0.00 | +0.84 | +0.13 / -0.00 | - | - | 3% / 6% | UNPROVEN |
| weekly | regime=RECOVERY | 413 | 1048 | 41% | 39% | -0.06 | -0.11 | -0.02 | +0.05 | -0.06..+0.17 | +0.00 | +0.83 | +0.06 / +0.00 | - | - | 2% / 5% | UNPROVEN |
| weekly | regime=STRIKE | 125 | 375 | 42% | 35% | -0.02 | -0.13 | -0.04 | +0.12 | -0.06..+0.27 | +0.00 | +0.71 | +0.12 / -0.08 | - | - | 3% / 7% | UNPROVEN |

## Rule E4_time3

### In plain English

**Support stack helped.** In setup LP, regime STRIKE it won won 47% of trades vs 34% without it, for +0.18R per trade (95% CI -0.13 to +0.51). Status: **UNPROVEN**, not yet proven.

**Weekly support helped.** In F&O/cash fno it won won 44% of trades vs 38% without it, for +0.12R per trade (95% CI -0.01 to +0.25). Status: **PROMISING**, not yet proven.

**Burst first helped.** In setup UR, regime FLUSH it won won 47% of trades vs 32% without it, for +0.41R per trade (95% CI +0.04 to +0.76). Status: **PROMISING**, not yet proven.

**Burst on results first helped.** In setup LP, regime RECOVERY it won won 43% of trades vs 34% without it, for +0.26R per trade (95% CI +0.02 to +0.50). Status: **PROMISING**, not yet proven.

**Moving with a leader.** No cell had enough trades on both sides to compare, so this one is still unknown. Nothing to act on.


### Technical

| edge | cell | N+ | N- | win+ | win- | mean R+ | mean R- | shrunk R+ | delta R | 95% CI | shrunk delta | q | halves | OOS | holdout | round-trip + / - | status |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| confluence | archetype=LP | 776 | 3677 | 37% | 35% | -0.09 | -0.11 | -0.08 | +0.02 | -0.09..+0.14 | +0.00 | +0.95 | +0.01 / -0.05 | - | - | 12% / 13% | UNPROVEN |
| confluence | archetype=LP x regime=NORMAL | 379 | 2291 | 33% | 35% | -0.13 | -0.13 | -0.14 | +0.00 | -0.16..+0.17 | +0.00 | +1.00 | +0.06 / -0.19 | - | - | 15% / 13% | UNPROVEN |
| confluence | archetype=LP x regime=RECOVERY | 296 | 905 | 40% | 38% | -0.09 | -0.08 | -0.03 | -0.01 | -0.19..+0.18 | +0.00 | +0.97 | -0.08 / +0.00 | - | - | 8% / 13% | UNPROVEN |
| confluence | archetype=LP x regime=STRIKE | 79 | 283 | 47% | 34% | +0.05 | -0.12 | -0.03 | +0.18 | -0.13..+0.51 | +0.00 | +0.76 | +0.30 / -0.08 | - | - | 9% / 14% | UNPROVEN |
| confluence | archetype=UR | 669 | 1508 | 33% | 39% | -0.10 | -0.05 | -0.06 | -0.05 | -0.17..+0.06 | +0.00 | +0.85 | +0.05 / -0.10 | - | - | 8% / 5% | UNPROVEN |
| confluence | archetype=UR x regime=NORMAL | 396 | 849 | 34% | 39% | -0.04 | -0.06 | -0.06 | +0.03 | -0.12..+0.18 | +0.00 | +0.95 | +0.12 / +0.07 | - | - | 10% / 5% | UNPROVEN |
| confluence | archetype=UR x regime=RECOVERY | 193 | 449 | 30% | 40% | -0.17 | -0.02 | -0.06 | -0.15 | -0.36..+0.06 | -0.04 | +0.68 | +0.06 / -0.34 | - | - | 4% / 5% | UNPROVEN |
| confluence | archetype=UR x regime=STRIKE | 56 | 155 | 38% | 39% | -0.27 | -0.04 | -0.18 | -0.23 | -0.49..+0.01 | -0.20 | +0.66 | -0.44 / -0.26 | - | - | 9% / 6% | UNPROVEN |
| confluence | fno=cash | 1100 | 3935 | 34% | 36% | -0.11 | -0.10 | -0.08 | -0.01 | -0.11..+0.08 | +0.00 | +0.95 | +0.04 / -0.07 | - | - | 10% / 11% | UNPROVEN |
| confluence | fno=fno | 345 | 1250 | 38% | 39% | -0.04 | -0.08 | -0.07 | +0.04 | -0.13..+0.22 | +0.00 | +0.95 | +0.04 / +0.01 | - | - | 10% / 9% | UNPROVEN |
| confluence | liquidity=10to50cr | 863 | 2874 | 35% | 35% | -0.12 | -0.11 | -0.08 | -0.01 | -0.11..+0.09 | +0.00 | +0.95 | +0.05 / -0.09 | - | - | 10% / 11% | UNPROVEN |
| confluence | liquidity=ge50cr | 582 | 2311 | 36% | 38% | -0.05 | -0.07 | -0.08 | +0.03 | -0.10..+0.16 | +0.00 | +0.95 | +0.02 / +0.00 | - | - | 10% / 11% | UNPROVEN |
| confluence | regime=FLUSH | 46 | 253 | 33% | 36% | -0.04 | -0.05 | -0.12 | +0.01 | -0.36..+0.50 | +0.00 | +0.99 | -0.09 / +0.26 | - | - | 11% / 12% | UNPROVEN |
| confluence | regime=NORMAL | 775 | 3140 | 34% | 36% | -0.08 | -0.11 | -0.11 | +0.03 | -0.09..+0.15 | +0.00 | +0.95 | +0.11 / -0.06 | - | - | 12% / 11% | UNPROVEN |
| confluence | regime=RECOVERY | 489 | 1354 | 36% | 38% | -0.12 | -0.06 | -0.03 | -0.06 | -0.22..+0.09 | +0.00 | +0.88 | -0.04 / -0.13 | - | - | 7% / 10% | UNPROVEN |
| confluence | regime=STRIKE | 135 | 438 | 43% | 35% | -0.08 | -0.09 | -0.05 | +0.01 | -0.20..+0.24 | +0.00 | +0.97 | -0.08 / -0.15 | - | - | 9% / 11% | UNPROVEN |
| momentum | archetype=LP | 2652 | 3705 | 35% | 36% | -0.09 | -0.11 | -0.08 | +0.02 | -0.05..+0.09 | +0.00 | +0.95 | +0.02 / +0.03 | - | - | 12% / 13% | UNPROVEN |
| momentum | archetype=LP x regime=FLUSH | 145 | 185 | 35% | 28% | +0.05 | -0.31 | -0.12 | +0.36 | -0.01..+0.66 | +0.20 | +0.66 | -0.08 / +0.70 | - | - | 13% / 15% | UNPROVEN |
| momentum | archetype=LP x regime=NORMAL | 1579 | 2141 | 35% | 34% | -0.10 | -0.13 | -0.14 | +0.03 | -0.06..+0.12 | +0.00 | +0.94 | +0.10 / +0.01 | - | - | 12% / 14% | UNPROVEN |
| momentum | archetype=LP x regime=RECOVERY | 665 | 1098 | 36% | 40% | -0.10 | -0.07 | -0.03 | -0.03 | -0.15..+0.10 | +0.00 | +0.95 | -0.01 / -0.03 | - | - | 12% / 11% | UNPROVEN |
| momentum | archetype=LP x regime=STRIKE | 263 | 281 | 34% | 38% | -0.12 | +0.03 | -0.03 | -0.15 | -0.36..+0.06 | -0.00 | +0.68 | -0.59 / +0.07 | - | - | 13% / 14% | UNPROVEN |
| momentum | archetype=UR | 1087 | 2081 | 36% | 37% | -0.11 | -0.03 | -0.08 | -0.08 | -0.16..+0.02 | -0.05 | +0.66 | -0.16 / -0.03 | - | - | 7% / 7% | UNPROVEN |
| momentum | archetype=UR x regime=FLUSH | 43 | 68 | 47% | 32% | +0.14 | -0.27 | +0.11 | +0.41 | +0.04..+0.76 | +0.39 | +0.66 | +0.86 / +0.28 | - | - | 5% / 9% | PROMISING |
| momentum | archetype=UR x regime=NORMAL | 593 | 1257 | 36% | 37% | -0.08 | -0.02 | -0.06 | -0.06 | -0.18..+0.05 | -0.01 | +0.78 | -0.24 / +0.08 | - | - | 7% / 8% | UNPROVEN |
| momentum | archetype=UR x regime=RECOVERY | 323 | 570 | 34% | 37% | -0.15 | -0.03 | -0.06 | -0.12 | -0.28..+0.02 | -0.07 | +0.66 | -0.13 / -0.15 | - | - | 6% / 6% | UNPROVEN |
| momentum | archetype=UR x regime=STRIKE | 128 | 186 | 33% | 39% | -0.21 | -0.05 | -0.08 | -0.16 | -0.36..+0.07 | -0.04 | +0.66 | -0.06 / -0.30 | - | - | 9% / 8% | UNPROVEN |
| momentum | fno=cash | 3200 | 4056 | 34% | 35% | -0.12 | -0.08 | -0.08 | -0.03 | -0.09..+0.03 | +0.00 | +0.76 | -0.04 / -0.02 | - | - | 11% / 11% | UNPROVEN |
| momentum | fno=fno | 539 | 1730 | 40% | 39% | +0.02 | -0.08 | -0.07 | +0.10 | -0.03..+0.23 | +0.00 | +0.66 | +0.07 / +0.08 | - | - | 9% / 10% | UNPROVEN |
| momentum | liquidity=10to50cr | 2299 | 3140 | 34% | 34% | -0.13 | -0.10 | -0.08 | -0.03 | -0.09..+0.05 | +0.00 | +0.94 | -0.06 / -0.01 | - | - | 10% / 11% | UNPROVEN |
| momentum | liquidity=ge50cr | 1440 | 2646 | 36% | 39% | -0.05 | -0.06 | -0.08 | +0.01 | -0.08..+0.11 | +0.00 | +0.95 | -0.01 / +0.04 | - | - | 11% / 11% | UNPROVEN |
| momentum | regime=FLUSH | 188 | 253 | 38% | 29% | +0.07 | -0.30 | -0.03 | +0.37 | +0.11..+0.61 | +0.30 | +0.32 | +0.16 / +0.57 | - | - | 11% / 13% | PROMISING |
| momentum | regime=NORMAL | 2172 | 3398 | 35% | 35% | -0.10 | -0.09 | -0.11 | -0.00 | -0.08..+0.07 | +0.00 | +0.97 | -0.01 / +0.02 | - | - | 11% / 11% | UNPROVEN |
| momentum | regime=RECOVERY | 988 | 1668 | 35% | 39% | -0.11 | -0.05 | -0.03 | -0.06 | -0.16..+0.04 | +0.00 | +0.74 | -0.05 / -0.07 | - | - | 10% / 9% | UNPROVEN |
| momentum | regime=STRIKE | 391 | 467 | 34% | 39% | -0.15 | +0.00 | -0.06 | -0.15 | -0.29..+0.01 | -0.04 | +0.66 | -0.39 / -0.05 | - | - | 12% / 11% | UNPROVEN |
| momentum_catalyst | archetype=LP | 716 | 1936 | 35% | 35% | -0.11 | -0.09 | -0.08 | -0.02 | -0.12..+0.10 | +0.00 | +0.95 | -0.12 / +0.07 | - | - | 11% / 13% | UNPROVEN |
| momentum_catalyst | archetype=LP x regime=FLUSH | 35 | 110 | 23% | 39% | -0.20 | +0.13 | -0.18 | -0.33 | -0.81..+0.18 | -0.05 | +0.68 | -0.70 / -0.23 | - | - | 11% / 14% | UNPROVEN |
| momentum_catalyst | archetype=LP x regime=NORMAL | 462 | 1117 | 32% | 36% | -0.18 | -0.07 | -0.17 | -0.11 | -0.24..+0.03 | -0.05 | +0.66 | -0.24 / +0.01 | - | - | 11% / 12% | UNPROVEN |
| momentum_catalyst | archetype=LP x regime=RECOVERY | 170 | 495 | 43% | 34% | +0.09 | -0.16 | +0.13 | +0.26 | +0.02..+0.50 | +0.20 | +0.66 | +0.01 / +0.47 | - | - | 9% / 12% | PROMISING |
| momentum_catalyst | archetype=LP x regime=STRIKE | 49 | 214 | 45% | 31% | -0.06 | -0.13 | -0.03 | +0.07 | -0.31..+0.47 | +0.00 | +0.95 | +0.89 / -0.62 | - | - | 10% / 14% | UNPROVEN |
| momentum_catalyst | archetype=UR | 277 | 810 | 34% | 36% | -0.12 | -0.10 | -0.06 | -0.01 | -0.15..+0.14 | +0.00 | +0.97 | -0.16 / +0.13 | - | - | 7% / 7% | UNPROVEN |
| momentum_catalyst | archetype=UR x regime=NORMAL | 170 | 423 | 36% | 36% | -0.07 | -0.08 | -0.06 | +0.01 | -0.18..+0.22 | +0.00 | +0.97 | -0.06 / +0.19 | - | - | 8% / 7% | UNPROVEN |
| momentum_catalyst | archetype=UR x regime=RECOVERY | 74 | 249 | 28% | 36% | -0.18 | -0.14 | -0.06 | -0.04 | -0.29..+0.23 | +0.00 | +0.95 | -0.14 / -0.01 | - | - | 7% / 6% | UNPROVEN |
| momentum_catalyst | fno=cash | 815 | 2385 | 33% | 35% | -0.12 | -0.12 | -0.08 | -0.00 | -0.10..+0.10 | +0.00 | +0.97 | -0.12 / +0.10 | - | - | 10% / 11% | UNPROVEN |
| momentum_catalyst | fno=fno | 178 | 361 | 43% | 38% | -0.06 | +0.06 | -0.07 | -0.12 | -0.33..+0.09 | +0.00 | +0.74 | -0.23 / -0.00 | - | - | 6% / 11% | UNPROVEN |
| momentum_catalyst | liquidity=10to50cr | 609 | 1690 | 31% | 36% | -0.17 | -0.11 | -0.08 | -0.06 | -0.16..+0.05 | +0.00 | +0.78 | -0.18 / +0.11 | - | - | 11% / 10% | UNPROVEN |
| momentum_catalyst | liquidity=ge50cr | 384 | 1056 | 40% | 35% | -0.02 | -0.06 | -0.08 | +0.05 | -0.10..+0.19 | +0.00 | +0.95 | -0.02 / +0.05 | - | - | 8% / 12% | UNPROVEN |
| momentum_catalyst | regime=FLUSH | 45 | 143 | 27% | 41% | -0.14 | +0.14 | -0.13 | -0.28 | -0.72..+0.16 | -0.03 | +0.71 | -0.63 / -0.11 | - | - | 9% / 12% | UNPROVEN |
| momentum_catalyst | regime=NORMAL | 632 | 1540 | 33% | 36% | -0.15 | -0.07 | -0.11 | -0.07 | -0.17..+0.04 | +0.00 | +0.68 | -0.19 / +0.06 | - | - | 10% / 11% | UNPROVEN |
| momentum_catalyst | regime=RECOVERY | 244 | 744 | 39% | 34% | +0.01 | -0.16 | +0.04 | +0.17 | -0.02..+0.37 | +0.10 | +0.66 | -0.03 / +0.34 | - | - | 9% / 10% | UNPROVEN |
| momentum_catalyst | regime=STRIKE | 72 | 319 | 40% | 32% | -0.16 | -0.15 | -0.05 | -0.01 | -0.27..+0.23 | +0.00 | +0.97 | +0.27 / -0.40 | - | - | 10% / 13% | UNPROVEN |
| weekly | archetype=LP | 875 | 5482 | 40% | 35% | -0.09 | -0.11 | -0.08 | +0.01 | -0.08..+0.11 | +0.00 | +0.95 | +0.00 / -0.01 | - | - | 7% / 14% | UNPROVEN |
| weekly | archetype=LP x regime=FLUSH | 56 | 274 | 30% | 31% | -0.28 | -0.12 | -0.16 | -0.16 | -0.40..+0.12 | +0.00 | +0.74 | -0.06 / -0.08 | - | - | 9% / 15% | UNPROVEN |
| weekly | archetype=LP x regime=NORMAL | 333 | 3387 | 32% | 35% | -0.20 | -0.11 | -0.14 | -0.09 | -0.24..+0.08 | +0.00 | +0.74 | -0.05 / -0.12 | - | - | 8% / 13% | UNPROVEN |
| weekly | archetype=LP x regime=RECOVERY | 365 | 1398 | 46% | 36% | -0.00 | -0.10 | -0.03 | +0.10 | -0.04..+0.23 | +0.00 | +0.68 | +0.00 / +0.09 | - | - | 5% / 13% | UNPROVEN |
| weekly | archetype=LP x regime=STRIKE | 121 | 423 | 45% | 34% | +0.03 | -0.06 | -0.03 | +0.09 | -0.21..+0.39 | +0.00 | +0.95 | +0.27 / -0.39 | - | - | 7% / 15% | UNPROVEN |
| weekly | archetype=UR | 1019 | 2149 | 36% | 37% | -0.05 | -0.06 | -0.06 | +0.01 | -0.08..+0.10 | +0.00 | +0.97 | +0.15 / -0.10 | - | - | 6% / 8% | UNPROVEN |
| weekly | archetype=UR x regime=FLUSH | 39 | 72 | 36% | 39% | -0.17 | -0.08 | -0.06 | -0.09 | -0.60..+0.51 | +0.00 | +0.95 | -0.44 / +0.33 | - | - | 3% / 10% | UNPROVEN |
| weekly | archetype=UR x regime=NORMAL | 540 | 1310 | 38% | 36% | +0.00 | -0.06 | -0.03 | +0.06 | -0.07..+0.18 | +0.04 | +0.82 | +0.24 / +0.00 | - | - | 5% / 8% | PROMISING |
| weekly | archetype=UR x regime=RECOVERY | 336 | 557 | 32% | 39% | -0.12 | -0.05 | -0.06 | -0.07 | -0.26..+0.12 | -0.03 | +0.94 | +0.09 / -0.33 | - | - | 5% / 6% | UNPROVEN |
| weekly | archetype=UR x regime=STRIKE | 104 | 210 | 36% | 37% | -0.10 | -0.13 | -0.06 | +0.03 | -0.19..+0.29 | +0.00 | +0.95 | +0.20 / -0.21 | - | - | 8% / 9% | UNPROVEN |
| weekly | fno=cash | 1402 | 5854 | 35% | 35% | -0.11 | -0.10 | -0.08 | -0.01 | -0.08..+0.06 | +0.00 | +0.95 | +0.04 / -0.07 | - | - | 6% / 12% | UNPROVEN |
| weekly | fno=fno | 492 | 1777 | 44% | 38% | +0.04 | -0.08 | -0.02 | +0.12 | -0.01..+0.25 | +0.05 | +0.66 | +0.17 / +0.09 | - | - | 6% / 11% | PROMISING |
| weekly | liquidity=10to50cr | 1117 | 4322 | 35% | 34% | -0.12 | -0.11 | -0.08 | -0.01 | -0.10..+0.07 | +0.00 | +0.95 | +0.08 / -0.10 | - | - | 6% / 12% | UNPROVEN |
| weekly | liquidity=ge50cr | 777 | 3309 | 41% | 37% | -0.00 | -0.07 | -0.08 | +0.07 | -0.04..+0.18 | +0.00 | +0.68 | +0.08 / +0.07 | - | - | 6% / 12% | PROMISING |
| weekly | regime=FLUSH | 95 | 346 | 33% | 33% | -0.24 | -0.11 | -0.12 | -0.12 | -0.37..+0.16 | +0.00 | +0.83 | -0.16 / +0.12 | - | - | 6% / 14% | UNPROVEN |
| weekly | regime=NORMAL | 873 | 4697 | 36% | 35% | -0.07 | -0.10 | -0.11 | +0.02 | -0.07..+0.13 | +0.00 | +0.95 | +0.12 / -0.02 | - | - | 6% / 12% | UNPROVEN |
| weekly | regime=RECOVERY | 701 | 1955 | 39% | 37% | -0.06 | -0.08 | -0.03 | +0.03 | -0.09..+0.14 | +0.00 | +0.95 | +0.03 / -0.07 | - | - | 5% / 11% | UNPROVEN |
| weekly | regime=STRIKE | 225 | 633 | 41% | 35% | -0.03 | -0.08 | -0.05 | +0.06 | -0.14..+0.26 | +0.00 | +0.95 | +0.22 / -0.33 | - | - | 7% / 13% | UNPROVEN |

## Rule E4_hold5

### In plain English

**Support stack helped.** In setup LP, regime STRIKE it won won 47% of trades vs 34% without it, for +0.18R per trade (95% CI -0.13 to +0.51). Status: **UNPROVEN**, not yet proven.

**Weekly support helped.** In F&O/cash fno it won won 44% of trades vs 38% without it, for +0.12R per trade (95% CI -0.01 to +0.25). Status: **PROMISING**, not yet proven.

**Burst first helped.** In setup UR, regime FLUSH it won won 47% of trades vs 32% without it, for +0.41R per trade (95% CI +0.04 to +0.76). Status: **PROMISING**, not yet proven.

**Burst on results first helped.** In setup LP, regime RECOVERY it won won 43% of trades vs 34% without it, for +0.26R per trade (95% CI +0.02 to +0.50). Status: **PROMISING**, not yet proven.

**Moving with a leader.** No cell had enough trades on both sides to compare, so this one is still unknown. Nothing to act on.


### Technical

| edge | cell | N+ | N- | win+ | win- | mean R+ | mean R- | shrunk R+ | delta R | 95% CI | shrunk delta | q | halves | OOS | holdout | round-trip + / - | status |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| confluence | archetype=LP | 776 | 3677 | 37% | 35% | -0.09 | -0.11 | -0.08 | +0.02 | -0.09..+0.14 | +0.00 | +0.95 | +0.01 / -0.05 | - | - | 12% / 13% | UNPROVEN |
| confluence | archetype=LP x regime=NORMAL | 379 | 2291 | 33% | 35% | -0.13 | -0.13 | -0.16 | +0.00 | -0.16..+0.17 | -0.01 | +1.00 | +0.06 / -0.19 | - | - | 15% / 13% | UNPROVEN |
| confluence | archetype=LP x regime=RECOVERY | 296 | 905 | 40% | 38% | -0.09 | -0.08 | -0.01 | -0.01 | -0.19..+0.18 | +0.00 | +0.97 | -0.08 / +0.00 | - | - | 8% / 13% | UNPROVEN |
| confluence | archetype=LP x regime=STRIKE | 79 | 283 | 47% | 34% | +0.05 | -0.12 | +0.01 | +0.18 | -0.13..+0.51 | +0.00 | +0.76 | +0.30 / -0.08 | - | - | 9% / 14% | UNPROVEN |
| confluence | archetype=UR | 669 | 1508 | 33% | 39% | -0.10 | -0.05 | -0.06 | -0.05 | -0.17..+0.06 | +0.00 | +0.85 | +0.05 / -0.10 | - | - | 8% / 5% | UNPROVEN |
| confluence | archetype=UR x regime=NORMAL | 396 | 849 | 34% | 39% | -0.04 | -0.06 | -0.06 | +0.03 | -0.12..+0.18 | +0.00 | +0.95 | +0.12 / +0.07 | - | - | 10% / 5% | UNPROVEN |
| confluence | archetype=UR x regime=RECOVERY | 193 | 449 | 30% | 40% | -0.17 | -0.02 | -0.06 | -0.15 | -0.36..+0.06 | -0.01 | +0.68 | +0.06 / -0.34 | - | - | 4% / 5% | UNPROVEN |
| confluence | archetype=UR x regime=STRIKE | 56 | 155 | 38% | 39% | -0.27 | -0.04 | -0.08 | -0.23 | -0.49..+0.01 | -0.08 | +0.66 | -0.44 / -0.26 | - | - | 9% / 6% | UNPROVEN |
| confluence | fno=cash | 1100 | 3935 | 34% | 36% | -0.11 | -0.10 | -0.07 | -0.01 | -0.11..+0.08 | +0.00 | +0.95 | +0.04 / -0.07 | - | - | 10% / 11% | UNPROVEN |
| confluence | fno=fno | 345 | 1250 | 38% | 39% | -0.04 | -0.08 | -0.07 | +0.04 | -0.13..+0.22 | +0.00 | +0.95 | +0.04 / +0.01 | - | - | 10% / 9% | UNPROVEN |
| confluence | liquidity=10to50cr | 863 | 2874 | 35% | 35% | -0.12 | -0.11 | -0.07 | -0.01 | -0.11..+0.09 | +0.00 | +0.95 | +0.05 / -0.09 | - | - | 10% / 11% | UNPROVEN |
| confluence | liquidity=ge50cr | 582 | 2311 | 36% | 38% | -0.05 | -0.07 | -0.07 | +0.03 | -0.10..+0.16 | +0.00 | +0.95 | +0.02 / +0.00 | - | - | 10% / 11% | UNPROVEN |
| confluence | regime=FLUSH | 46 | 253 | 33% | 36% | -0.04 | -0.05 | -0.11 | +0.01 | -0.36..+0.50 | +0.00 | +0.99 | -0.09 / +0.26 | - | - | 11% / 12% | UNPROVEN |
| confluence | regime=NORMAL | 775 | 3140 | 34% | 36% | -0.08 | -0.11 | -0.11 | +0.03 | -0.09..+0.15 | +0.00 | +0.95 | +0.11 / -0.06 | - | - | 12% / 11% | UNPROVEN |
| confluence | regime=RECOVERY | 489 | 1354 | 36% | 38% | -0.12 | -0.06 | -0.01 | -0.06 | -0.22..+0.09 | +0.00 | +0.88 | -0.04 / -0.13 | - | - | 7% / 10% | UNPROVEN |
| confluence | regime=STRIKE | 135 | 438 | 43% | 35% | -0.08 | -0.09 | -0.02 | +0.01 | -0.20..+0.24 | +0.00 | +0.97 | -0.08 / -0.15 | - | - | 9% / 11% | UNPROVEN |
| momentum | archetype=LP | 2652 | 3705 | 35% | 36% | -0.09 | -0.11 | -0.08 | +0.02 | -0.05..+0.09 | +0.00 | +0.95 | +0.02 / +0.03 | - | - | 12% / 13% | UNPROVEN |
| momentum | archetype=LP x regime=FLUSH | 145 | 185 | 35% | 28% | +0.05 | -0.31 | -0.10 | +0.36 | -0.01..+0.66 | +0.18 | +0.66 | -0.08 / +0.70 | - | - | 13% / 15% | UNPROVEN |
| momentum | archetype=LP x regime=NORMAL | 1579 | 2141 | 35% | 34% | -0.10 | -0.13 | -0.15 | +0.03 | -0.06..+0.12 | +0.00 | +0.94 | +0.10 / +0.01 | - | - | 12% / 14% | UNPROVEN |
| momentum | archetype=LP x regime=RECOVERY | 665 | 1098 | 36% | 40% | -0.10 | -0.07 | -0.01 | -0.03 | -0.15..+0.10 | +0.00 | +0.95 | -0.01 / -0.03 | - | - | 12% / 11% | UNPROVEN |
| momentum | archetype=LP x regime=STRIKE | 263 | 281 | 34% | 38% | -0.12 | +0.03 | +0.01 | -0.15 | -0.36..+0.06 | +0.00 | +0.68 | -0.59 / +0.07 | - | - | 13% / 14% | UNPROVEN |
| momentum | archetype=UR | 1087 | 2081 | 36% | 37% | -0.11 | -0.03 | -0.08 | -0.08 | -0.16..+0.02 | -0.07 | +0.66 | -0.16 / -0.03 | - | - | 7% / 7% | UNPROVEN |
| momentum | archetype=UR x regime=FLUSH | 43 | 68 | 47% | 32% | +0.14 | -0.27 | +0.01 | +0.41 | +0.04..+0.76 | +0.18 | +0.66 | +0.86 / +0.28 | - | - | 5% / 9% | PROMISING |
| momentum | archetype=UR x regime=NORMAL | 593 | 1257 | 36% | 37% | -0.08 | -0.02 | -0.06 | -0.06 | -0.18..+0.05 | -0.00 | +0.78 | -0.24 / +0.08 | - | - | 7% / 8% | UNPROVEN |
| momentum | archetype=UR x regime=RECOVERY | 323 | 570 | 34% | 37% | -0.15 | -0.03 | -0.06 | -0.12 | -0.28..+0.02 | -0.10 | +0.66 | -0.13 / -0.15 | - | - | 6% / 6% | UNPROVEN |
| momentum | archetype=UR x regime=STRIKE | 128 | 186 | 33% | 39% | -0.21 | -0.05 | -0.08 | -0.16 | -0.36..+0.07 | -0.05 | +0.66 | -0.06 / -0.30 | - | - | 9% / 8% | UNPROVEN |
| momentum | fno=cash | 3200 | 4056 | 34% | 35% | -0.12 | -0.08 | -0.07 | -0.03 | -0.09..+0.03 | +0.00 | +0.76 | -0.04 / -0.02 | - | - | 11% / 11% | UNPROVEN |
| momentum | fno=fno | 539 | 1730 | 40% | 39% | +0.02 | -0.08 | -0.03 | +0.10 | -0.03..+0.23 | +0.04 | +0.66 | +0.07 / +0.08 | - | - | 9% / 10% | PROMISING |
| momentum | liquidity=10to50cr | 2299 | 3140 | 34% | 34% | -0.13 | -0.10 | -0.07 | -0.03 | -0.09..+0.05 | +0.00 | +0.94 | -0.06 / -0.01 | - | - | 10% / 11% | UNPROVEN |
| momentum | liquidity=ge50cr | 1440 | 2646 | 36% | 39% | -0.05 | -0.06 | -0.07 | +0.01 | -0.08..+0.11 | +0.00 | +0.95 | -0.01 / +0.04 | - | - | 11% / 11% | UNPROVEN |
| momentum | regime=FLUSH | 188 | 253 | 38% | 29% | +0.07 | -0.30 | -0.03 | +0.37 | +0.11..+0.61 | +0.24 | +0.32 | +0.16 / +0.57 | - | - | 11% / 13% | PROMISING |
| momentum | regime=NORMAL | 2172 | 3398 | 35% | 35% | -0.10 | -0.09 | -0.11 | -0.00 | -0.08..+0.07 | +0.00 | +0.97 | -0.01 / +0.02 | - | - | 11% / 11% | UNPROVEN |
| momentum | regime=RECOVERY | 988 | 1668 | 35% | 39% | -0.11 | -0.05 | -0.01 | -0.06 | -0.16..+0.04 | +0.00 | +0.74 | -0.05 / -0.07 | - | - | 10% / 9% | UNPROVEN |
| momentum | regime=STRIKE | 391 | 467 | 34% | 39% | -0.15 | +0.00 | -0.02 | -0.15 | -0.29..+0.01 | +0.00 | +0.66 | -0.39 / -0.05 | - | - | 12% / 11% | UNPROVEN |
| momentum_catalyst | archetype=LP | 716 | 1936 | 35% | 35% | -0.11 | -0.09 | -0.08 | -0.02 | -0.12..+0.10 | +0.00 | +0.95 | -0.12 / +0.07 | - | - | 11% / 13% | UNPROVEN |
| momentum_catalyst | archetype=LP x regime=FLUSH | 35 | 110 | 23% | 39% | -0.20 | +0.13 | -0.14 | -0.33 | -0.81..+0.18 | +0.00 | +0.68 | -0.70 / -0.23 | - | - | 11% / 14% | UNPROVEN |
| momentum_catalyst | archetype=LP x regime=NORMAL | 462 | 1117 | 32% | 36% | -0.18 | -0.07 | -0.18 | -0.11 | -0.24..+0.03 | -0.05 | +0.66 | -0.24 / +0.01 | - | - | 11% / 12% | UNPROVEN |
| momentum_catalyst | archetype=LP x regime=RECOVERY | 170 | 495 | 43% | 34% | +0.09 | -0.16 | +0.14 | +0.26 | +0.02..+0.50 | +0.17 | +0.66 | +0.01 / +0.47 | - | - | 9% / 12% | PROMISING |
| momentum_catalyst | archetype=LP x regime=STRIKE | 49 | 214 | 45% | 31% | -0.06 | -0.13 | +0.01 | +0.07 | -0.31..+0.47 | +0.00 | +0.95 | +0.89 / -0.62 | - | - | 10% / 14% | UNPROVEN |
| momentum_catalyst | archetype=UR | 277 | 810 | 34% | 36% | -0.12 | -0.10 | -0.06 | -0.01 | -0.15..+0.14 | +0.00 | +0.97 | -0.16 / +0.13 | - | - | 7% / 7% | UNPROVEN |
| momentum_catalyst | archetype=UR x regime=NORMAL | 170 | 423 | 36% | 36% | -0.07 | -0.08 | -0.06 | +0.01 | -0.18..+0.22 | +0.00 | +0.97 | -0.06 / +0.19 | - | - | 8% / 7% | UNPROVEN |
| momentum_catalyst | archetype=UR x regime=RECOVERY | 74 | 249 | 28% | 36% | -0.18 | -0.14 | -0.06 | -0.04 | -0.29..+0.23 | +0.00 | +0.95 | -0.14 / -0.01 | - | - | 7% / 6% | UNPROVEN |
| momentum_catalyst | fno=cash | 815 | 2385 | 33% | 35% | -0.12 | -0.12 | -0.07 | -0.00 | -0.10..+0.10 | +0.00 | +0.97 | -0.12 / +0.10 | - | - | 10% / 11% | UNPROVEN |
| momentum_catalyst | fno=fno | 178 | 361 | 43% | 38% | -0.06 | +0.06 | -0.07 | -0.12 | -0.33..+0.09 | +0.00 | +0.74 | -0.23 / -0.00 | - | - | 6% / 11% | UNPROVEN |
| momentum_catalyst | liquidity=10to50cr | 609 | 1690 | 31% | 36% | -0.17 | -0.11 | -0.07 | -0.06 | -0.16..+0.05 | +0.00 | +0.78 | -0.18 / +0.11 | - | - | 11% / 10% | UNPROVEN |
| momentum_catalyst | liquidity=ge50cr | 384 | 1056 | 40% | 35% | -0.02 | -0.06 | -0.07 | +0.05 | -0.10..+0.19 | +0.00 | +0.95 | -0.02 / +0.05 | - | - | 8% / 12% | UNPROVEN |
| momentum_catalyst | regime=FLUSH | 45 | 143 | 27% | 41% | -0.14 | +0.14 | -0.11 | -0.28 | -0.72..+0.16 | +0.00 | +0.71 | -0.63 / -0.11 | - | - | 9% / 12% | UNPROVEN |
| momentum_catalyst | regime=NORMAL | 632 | 1540 | 33% | 36% | -0.15 | -0.07 | -0.11 | -0.07 | -0.17..+0.04 | +0.00 | +0.68 | -0.19 / +0.06 | - | - | 10% / 11% | UNPROVEN |
| momentum_catalyst | regime=RECOVERY | 244 | 744 | 39% | 34% | +0.01 | -0.16 | +0.08 | +0.17 | -0.02..+0.37 | +0.12 | +0.66 | -0.03 / +0.34 | - | - | 9% / 10% | UNPROVEN |
| momentum_catalyst | regime=STRIKE | 72 | 319 | 40% | 32% | -0.16 | -0.15 | -0.02 | -0.01 | -0.27..+0.23 | +0.00 | +0.97 | +0.27 / -0.40 | - | - | 10% / 13% | UNPROVEN |
| weekly | archetype=LP | 875 | 5482 | 40% | 35% | -0.09 | -0.11 | -0.08 | +0.01 | -0.08..+0.11 | +0.00 | +0.95 | +0.00 / -0.01 | - | - | 7% / 14% | UNPROVEN |
| weekly | archetype=LP x regime=FLUSH | 56 | 274 | 30% | 31% | -0.28 | -0.12 | -0.14 | -0.16 | -0.40..+0.12 | +0.00 | +0.74 | -0.06 / -0.08 | - | - | 9% / 15% | UNPROVEN |
| weekly | archetype=LP x regime=NORMAL | 333 | 3387 | 32% | 35% | -0.20 | -0.11 | -0.16 | -0.09 | -0.24..+0.08 | -0.01 | +0.74 | -0.05 / -0.12 | - | - | 8% / 13% | UNPROVEN |
| weekly | archetype=LP x regime=RECOVERY | 365 | 1398 | 46% | 36% | -0.00 | -0.10 | -0.01 | +0.10 | -0.04..+0.23 | +0.00 | +0.68 | +0.00 / +0.09 | - | - | 5% / 13% | UNPROVEN |
| weekly | archetype=LP x regime=STRIKE | 121 | 423 | 45% | 34% | +0.03 | -0.06 | +0.01 | +0.09 | -0.21..+0.39 | +0.00 | +0.95 | +0.27 / -0.39 | - | - | 7% / 15% | UNPROVEN |
| weekly | archetype=UR | 1019 | 2149 | 36% | 37% | -0.05 | -0.06 | -0.06 | +0.01 | -0.08..+0.10 | +0.00 | +0.97 | +0.15 / -0.10 | - | - | 6% / 8% | UNPROVEN |
| weekly | archetype=UR x regime=FLUSH | 39 | 72 | 36% | 39% | -0.17 | -0.08 | -0.06 | -0.09 | -0.60..+0.51 | +0.00 | +0.95 | -0.44 / +0.33 | - | - | 3% / 10% | UNPROVEN |
| weekly | archetype=UR x regime=NORMAL | 540 | 1310 | 38% | 36% | +0.00 | -0.06 | -0.06 | +0.06 | -0.07..+0.18 | +0.00 | +0.82 | +0.24 / +0.00 | - | - | 5% / 8% | UNPROVEN |
| weekly | archetype=UR x regime=RECOVERY | 336 | 557 | 32% | 39% | -0.12 | -0.05 | -0.05 | -0.07 | -0.26..+0.12 | -0.05 | +0.94 | +0.09 / -0.33 | - | - | 5% / 6% | UNPROVEN |
| weekly | archetype=UR x regime=STRIKE | 104 | 210 | 36% | 37% | -0.10 | -0.13 | -0.06 | +0.03 | -0.19..+0.29 | +0.00 | +0.95 | +0.20 / -0.21 | - | - | 8% / 9% | UNPROVEN |
| weekly | fno=cash | 1402 | 5854 | 35% | 35% | -0.11 | -0.10 | -0.07 | -0.01 | -0.08..+0.06 | +0.00 | +0.95 | +0.04 / -0.07 | - | - | 6% / 12% | UNPROVEN |
| weekly | fno=fno | 492 | 1777 | 44% | 38% | +0.04 | -0.08 | -0.05 | +0.12 | -0.01..+0.25 | +0.02 | +0.66 | +0.17 / +0.09 | - | - | 6% / 11% | PROMISING |
| weekly | liquidity=10to50cr | 1117 | 4322 | 35% | 34% | -0.12 | -0.11 | -0.07 | -0.01 | -0.10..+0.07 | +0.00 | +0.95 | +0.08 / -0.10 | - | - | 6% / 12% | UNPROVEN |
| weekly | liquidity=ge50cr | 777 | 3309 | 41% | 37% | -0.00 | -0.07 | -0.07 | +0.07 | -0.04..+0.18 | +0.00 | +0.68 | +0.08 / +0.07 | - | - | 6% / 12% | PROMISING |
| weekly | regime=FLUSH | 95 | 346 | 33% | 33% | -0.24 | -0.11 | -0.11 | -0.12 | -0.37..+0.16 | +0.00 | +0.83 | -0.16 / +0.12 | - | - | 6% / 14% | UNPROVEN |
| weekly | regime=NORMAL | 873 | 4697 | 36% | 35% | -0.07 | -0.10 | -0.11 | +0.02 | -0.07..+0.13 | +0.00 | +0.95 | +0.12 / -0.02 | - | - | 6% / 12% | UNPROVEN |
| weekly | regime=RECOVERY | 701 | 1955 | 39% | 37% | -0.06 | -0.08 | -0.01 | +0.03 | -0.09..+0.14 | +0.00 | +0.95 | +0.03 / -0.07 | - | - | 5% / 11% | UNPROVEN |
| weekly | regime=STRIKE | 225 | 633 | 41% | 35% | -0.03 | -0.08 | -0.02 | +0.06 | -0.14..+0.26 | +0.00 | +0.95 | +0.22 / -0.33 | - | - | 7% / 13% | UNPROVEN |

## How to read this

A negative delta with q < 0.10 is HARMFUL: that edge loses money where it appears. PROVEN needs positive
delta, a positive clustered CI, q <= 0.10, the same sign in both halves, positive out-of-sample and a
positive holdout. Nothing here changes a live threshold: the proposal file lists only PROVEN cells.
