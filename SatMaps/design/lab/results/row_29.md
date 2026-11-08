# Lab Row 29 - R decays with setupAge; peak around d2-d4

**PROVISIONAL - corrected engine (S-18..S-21 composite, net_r_floored); research only, not a promotion**

- Config: `design\lab\rows\29.json` (hash `c57061eeae4bdfe9`)
- Hypothesis: R decays with setupAge; peak around d2-d4
- Split: frozen discovery (2010-06-10 -> 2019-12-31) vs validation (2020-01-01 -> cutoff)
- Keep rule: validation ciLo > 0 (90% month-block bootstrap, reused from `tools/build_edge_table_v2.compute_block_bootstrap`) AND n_val >= 250
- BH-FDR: q = 0.1, applied across the buckets/policies below (p-value is a normal approximation off the bootstrap CI - see tools/lab_harness.py docstring)

---

n validation trades scored: 2,971,234. Buckets tested: 3.
Raw KEEP: 0 - BH-adjusted KEEP: 0 (q=0.1).

| bucket | n val | mean Net R | 90% CI [lo, hi] | hit rate | raw verdict | p (approx) | BH verdict |
|---|---:|---:|---:|---:|:---:|---:|:---:|
| d1 | 2,373,591 | -0.1707 | [-0.219, -0.120] | 32.4% | **REJECT** | 0.0000 | **REJECT** |
| d2 | 498,352 | -0.0537 | [-0.098, -0.008] | 36.2% | **REJECT** | 0.0512 | **REJECT** |
| d3 | 99,291 | -0.3415 | [-0.902, -0.032] | 35.4% | **REJECT** | 0.1966 | **REJECT** |


## Hand arithmetic (S-22 repair)

Independent mean recompute (pure Python sum/count) over 3 buckets: max abs diff 2.776e-16 - PASS.

## F12 seed-dependence scan (S-22 repair)

Seeds: [7, 42, 20260926] (seed 42 = recorded CI seed). Harness KEEP at seed 42: 0; independent recompute at the same seed: 0 (mismatches: 0).

| seed | KEEP count | flips out vs base | flips in vs base |
|---|---:|---:|---:|
| 7 | 0 | 0 | 0 |
| 42 | 0 | 0 | 0 |
| 20260926 | 0 | 0 | 0 |

- bootstrap CIs are seed-dependent (audit F12); seed 42 is the recorded CI seed; INSUFFICIENT cells (n<250) are excluded


## F9 split-reuse instrumentation (S-22 repair)

Validation split 2020-01-01+ scored; recorded scoring run #4 against this split (design/lab/split_usage.jsonl). The split was already reused across configs #3-#10 (audit F9) - the reuse is instrumented, not hidden.

## Caveats
- Pooled across all families/regimes/styles/policies within this dimension (not sub-split further) - a real effect in one family can be diluted by others; treat this as a first pass, not a final family-specific verdict.
- p-values are a normal approximation to the block-bootstrap CI (see harness docstring), used only for BH ranking.
- S-20 rules (CA quarantine, circuit roll, BZ exclusion) are NOT applied - the frozen engine state records them as tested-but-unapplied (S-21 evidence table gates 6-7).
- `PROVISIONAL - corrected engine (S-18..S-21 composite, net_r_floored); research only, not a promotion`
