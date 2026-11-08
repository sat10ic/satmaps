# Lab Row 1 - Entry styles E1/E2/E3 x regime (harness self-check + P1-P7 regression)

**PROVISIONAL - corrected engine (S-18..S-21 composite, net_r_floored); research only, not a promotion**

- Config: `design\lab\rows\01.json` (hash `1989449871706726`)
- Hypothesis: harness self-check: bet2.evaluate_cells(), reused unmodified, reproduces REPORT_EDGE_TABLE_V4_2026-09-26.md exactly for 3 named cells
- Split: frozen discovery (2010-06-10 -> 2019-12-31) vs validation (2020-01-01 -> cutoff)
- Keep rule: validation ciLo > 0 (90% month-block bootstrap, reused from `tools/build_edge_table_v2.compute_block_bootstrap`) AND n_val >= 250
- BH-FDR: q = 0.1, applied across the buckets/policies below (p-value is a normal approximation off the bootstrap CI - see tools/lab_harness.py docstring)

---

n validation trades scored: 2,971,234. Cells (family x regime x style x policy): 630.
Raw KEEP: 74 - BH-adjusted KEEP: 64 (q=0.1).

## Harness self-check vs REPORT_EDGE_TABLE_V4_2026-09-26.md

| family | regime | style | pol | V4 n | harness n | V4 mean | harness mean | V4 CI | harness CI | exact match |
|---|---|---|---|---:|---:|---:|---:|---|---|:---:|
| HVC_RECLAIM | BEAR | E2 | P6 | 285 | 285 | +0.7349 | +0.7349 | [+0.256, +1.313] | [+0.256, +1.313] | YES |
| EP | BEAR | E2 | P6 | 643 | 643 | +0.6561 | +0.6561 | [+0.302, +1.001] | [+0.302, +1.001] | YES |
| UNDERCUT_RALLY | BEAR | E2 | P6 | 2,222 | 2222 | +0.6541 | +0.6541 | [+0.280, +1.051] | [+0.280, +1.051] | YES |

**Self-check verdict: PASS - harness reproduces V4 exactly**

## P1-P7 regression vs frozen net sidecar (S-22 repair)

Sidecar: `design/data/EDGE_TABLE_V2_CELLS_NET_R_2026-10-04.json` (sha16 e63560a6044c23ca). All 7 policies x 3 self-check groups, exact n and mean/CI within 1e-9.

| family | regime | style | P1 | P2 | P3 | P4 | P5 | P6 | P7 | all |
|---|---|---|---|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|
| HVC_RECLAIM | BEAR | E2 | OK | OK | OK | OK | OK | OK | OK | OK |
| EP | BEAR | E2 | OK | OK | OK | OK | OK | OK | OK | OK |
| UNDERCUT_RALLY | BEAR | E2 | OK | OK | OK | OK | OK | OK | OK | OK |

**P1-P7 regression verdict: PASS**

## Hand arithmetic (S-22 repair)

Independent mean recompute over 630 cells: max abs diff 0.000e+00 - PASS.

## F12 seed-dependence scan (S-22 repair)

Seeds: [7, 42, 20260926] (seed 42 = recorded CI seed). Harness KEEP at seed 42: 74; independent recompute at the same seed: 74 (mismatches: 0).

| seed | KEEP count | flips out vs base | flips in vs base |
|---|---:|---:|---:|
| 7 | 73 | 1 | 0 |
| 42 | 74 | 0 | 0 |
| 20260926 | 73 | 2 | 1 |

- bootstrap CIs are seed-dependent (audit F12); seed 42 is the recorded CI seed; INSUFFICIENT cells (n<250) are excluded


## F9 split-reuse instrumentation (S-22 repair)

Validation split 2020-01-01+ scored; recorded scoring run #1 against this split (design/lab/split_usage.jsonl). The split was already reused across configs #3-#10 (audit F9) - the reuse is instrumented, not hidden.

## Caveats
- This row is a harness self-check (reused, unmodified bet2.evaluate_cells + compute_block_bootstrap, same seed=42), not a new hypothesis test.
- S-20 rules (CA quarantine, circuit roll, BZ exclusion) are NOT applied - the frozen engine state records them as tested-but-unapplied (S-21 evidence table gates 6-7).
- `PROVISIONAL - corrected engine (S-18..S-21 composite, net_r_floored); research only, not a promotion`
