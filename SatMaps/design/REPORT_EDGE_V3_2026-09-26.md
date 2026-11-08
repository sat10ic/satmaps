# Edge Table V3 — recomputed on the corrected R

Attribution-ID: attr-satmaps-edge-v3-20260926-001

## Why this exists
The 64 cells admitted on 2026-09-26 were computed on `net_r`, which matches
`(exit − fill) / (fill − stop)` on **0.014%** of rows while `gross_r` matches on **97.4%**
(DEC-031). `net_r` reaches 23,238R. Those cells are re-run here on `r_geo_floored`.

## Result
**KEEP 172 · REJECT 360 · INSUFFICIENT 98** of 630 — replacing 64 / 468 / 98.

The direction is the surprise: the corrected R admits **more**. The defective column's
outliers inflated every cell's VARIANCE, and a variance-inflated confidence interval is
what made most cells fail `ciLo > 0`.

## The new numbers are bounded
- Largest KEEP mean: **+0.844R**, CI [+0.476, +1.239] (UNDERCUT_RALLY / BEAR / E2 / P6, n=2,222)
- Median `ciLo` across all 630 cells: **−0.0384**; maximum: **+0.9096**
- No KEEP cell has an absolute mean above 0.844R
- The defective run's admitted cells reached means of **+56R**

## A false zero on the way here
The first corrected run reported **KEEP 0 · REJECT 630** with every mean and CI equal to
**NaN**. The loop skipped `None` but not a floating `nan`, and `r_geo_floored` is NaN
wherever the ADR risk floor excluded a row. One NaN poisons a cell's mean and both bounds,
so `ciLo > 0` rejected all 630 for a reason unrelated to the edge. Non-finite outcomes are
now filtered and the drop is printed. **A verdict of zero is checked twice, not reported.**

## The character study was re-run too
+0.329R, CI [+0.205, +0.466] on the corrected R — the separation survives, 20% smaller.
See DEC-033.
