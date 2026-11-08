# Root Fix4 and projection review

Attribution-ID: attr-satmaps-root-s14f-fix4-projection-review-20261002-001

Certain: Fix4 performance fails the existing <16ms/frame requirement; S14f remains open. No owner action is needed for the bounded corrective work.

## Evidence and independent scope

- Root independently hashed `market_map_preview_visual_v1_s14f_effects_fix4_pc_20261002.html`: `3F6BB76B13F855CD8E525EDB3BB10BE142736AA3F2F70200A536F8131BC519DF`.
- Root read executor receipts at `views/audit/spec_s14f/fix4_desktop1280_20261002/report_after.json` and prior 1600 packet messages. At 1280, the receipt reports 36.0ms setup, 42.3ms first charged callback, 51ms aggregate maximum. Those are executor browser measurements independently inspected as evidence, not a fresh root browser run. Root did not seize Luna's isolated profiling browser lease.
- Root viewed actual `after_map_halftone.png` and `night_map_1280.png` in that packet: Day halftone and Night flat map are visible. These images do not certify Night halftone, whole-screen contrast, or whole-guide compliance.
- Diagnostic canvas prototype instrumentation was added after original packets. Profile receipts must remain labeled profiling-only; changes to the harness cannot retroactively turn older failures into passes.

## Required source projection correction

Root read `drawLeaf → drawLeafLabels/strataOf/drawTier/sparkPoints` and the exact `getStockCandles` source via the code graph. The proposed `snapshotPaintRow` preserves the current period key plus c/c5/c21, spark sources, RS/RVOL/price/pivot, but omits `adr20` and `adtvCr`. Both are consumed by tier-D zoomed tiles. Omitting them silently changes existing displayed ADR/turnover/size content even if the broad tests are green.

Root independently ran current Heatmap 130/130 successfully; those tests did not catch this omission. Same Luna must add both fields and a meaningful tier-D projection/render regression before the next build. `getStockCandles` consumes only `candles` and `s`, which are already preserved.

Do not state full-row copying is the measured bottleneck yet. Canvas allocation/getContext/background timings alone do not isolate snapshot processing or computed-style/layout work. Profile those boundaries, correct the cause, then run one unique build under DEC052 without a routine permission checkpoint. Existing red artifact/receipts remain immutable.

## Legacy math debt, not visual authorization

Root source inspection found the pre-existing tier-D money line computes `Math.floor(150000 / (px * adr20 / 100 * 0.5))`, while its comment mentions standard 2% risk. This is a source inconsistency and hardcoded money input requiring separate engine/owner-authorized money-math reconciliation. No correction is implemented or authorized by this presentation review. Preserve existing displayed fields for parity, flag this debt in the original engine graph review, and do not mistake legacy appearance parity for numerical validation.

Risks: native hidden-tab browser lifecycle remains unverified; current performance fails; actual Flow cross-surface browser acceptance, all Day/Night states, latest parity and original graph remain open. Code-review-and-quality discipline found a missing consumer despite passing tests; no product files or node status changed by root.

