# Lab Row 41 - Overlay test: circuit_breaker (S-22)

**PROVISIONAL - corrected engine (S-18..S-21 composite, net_r_floored); research only, not a promotion**

- Config: `design\lab\rows\41.json` (hash `375a4b181fc7235e`)
- Hypothesis: overlay execution path works on the corrected engine with the no-look-ahead contract intact (a test, not a product verdict)
- Split: frozen discovery (2010-06-10 -> 2019-12-31) vs validation (2020-01-01 -> cutoff)
- Keep rule: validation ciLo > 0 (90% month-block bootstrap, reused from `tools/build_edge_table_v2.compute_block_bootstrap`) AND n_val >= 250
- BH-FDR: q = 0.1, applied across the buckets/policies below (p-value is a normal approximation off the bootstrap CI - see tools/lab_harness.py docstring)

---

Overlay: `lab_overlays.circuit_breaker` params {'loss_streak_n': 3, 'cooldown_sessions': 5}. Sample: every 20th validation trade (148,562 of 2,971,234; 0 rows skipped for missing hold_days).

| metric | value |
|---|---:|
| n rows | 148,562 |
| skipped by overlay (size_mult=0) | 148,200 |
| sum r_weighted | -12.4807 R |
| mean r_weighted | -0.0001 R |
| mean r_net (no overlay) | -0.1692 R |
| hit rate (r_weighted>0) | 0.1% |
| mean size_mult | 0.0024 |
| max drawdown (exit-ordered cum R) | -93.2383 R |
| month-block 90% CI on mean r_weighted | [-0.000, +0.000] |

## Behavioral finding (recorded, not smoothed)

The overlay blocked 148,200/148,562 entries (99.8%). Read at code level (lab_overlays.circuit_breaker; NOT modified by S-22): once a >=3-loss streak occurs, every subsequent loss exit while the streak is alive re-arms the cooldown (lock_release_session_count = len(seen_dates) + cooldown_sessions), so on a tape with frequent losses the lock is effectively sticky. Whether that is intended (hard breaker) or a defect is OPEN - recorded, not fixed, not smoothed.

## No-look-ahead perturbation test (S-22 repair)

Cutoff 2023-07-19; 75,613 rows perturbed; 74,303 decisions compared; violations: **0** -> PASS.

## F9 split-reuse instrumentation (S-22 repair)

Validation split 2020-01-01+ scored; recorded scoring run #7 against this split (design/lab/split_usage.jsonl).

## Caveats
- Overlay test only - not a product verdict, not a promotion. R-based metrics; no equity/rupee curve exists on this tape.
- exit_date is approximated as entry + hold_days + 2 business days (NSE holidays not modelled; the +2 buffer delays outcome knowledge - conservative direction).
- Sample = deterministic stride over the validation loader order (documented, reproducible); full-tape overlay runs are a later, heavier step.
- S-20 rules NOT applied (frozen engine state).
- `PROVISIONAL - corrected engine (S-18..S-21 composite, net_r_floored); research only, not a promotion`
