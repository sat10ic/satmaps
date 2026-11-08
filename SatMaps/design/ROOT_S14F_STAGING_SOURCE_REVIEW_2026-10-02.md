# Root S14f staging source review

Attribution-ID: attr-satmaps-root-s14f-staging-review-20261002-001

Certain: source regressions improve cancellation and cross-surface lifecycle; artifact acceptance remains open. The source-review gate unblocks one coherent immutable build after the bounded issues below are corrected, not a permission checkpoint after each slice.

## Completed independent review

- Root read current staged painter, cancellation/visibility paths, bus focus and pointer/hidden/blur handlers through the code graph. Root independently ran Heatmap 124/124, cross-highlight 16 assertions and expanded ticker visibility tests successfully. Previous root Flow 184/184 was source-only proof; no current browser claim follows.
- Snapshot inputs and identity-guarded staged rendering replace the earlier stale-commit design. Existing synthetic tests cover shade/resize/hover/route/destroy/hidden/style supersession and same-timestamp aggregation. Synthetic clock costs are not actual browser frame costs.
- Reviewed baseline receipt: `views/audit/spec_s14f/perf_baseline_20261002/report.json`. Its repeated real UI paints fail the existing frame budget; helper-only synthetic stress cannot redeem whole-map performance. Retain this red receipt.
- Root independently ran an in-memory picker fixture: external BLOCKED node is skipped, its dependent waits, unrelated TODO remains eligible and is not falsely stalled. Live graph was not picked or saved. No process-stall code fix is needed on that tested boundary.
- Partial canceled build log `logs/build_s14f_effects_fix4_pc_20261002.log` is retained. No successful build or output is claimed. Root process inspection found no active builder. Protected `ui/js/levels.js` SHA remains `553D8F12092610309DC12D4D5169706B92EFE049161E314B51D2DCC8F42AEB5E`.

## Required before artifact acceptance

1. A stale style stamp can fail `jobCurrent()` and return without releasing the identity-matching job. Cancel that old job, retain newer-job identity protection, and schedule a fresh visible generation. Test theme change between RAFs without manually issuing another paint.
2. Existing measured callback range starts after style/visibility guards and ends before publication/RAF bookkeeping. Measure or explicitly qualify the scope; the claim “whole callback” requires its actual boundary. Initial synchronous allocation/snapshot/setup is measured separately but is not automatically exempt from the frame budget.
3. Real Day/Night 1600/1280 controls, same-context UI toggle/reload persistence, Flow producer/subscriber interaction, row/core parity, protected levels, screenshots inspected with vision, repeated timings and exact artifacts remain required. Natural browser hidden state stays unverified unless actually exercised.
4. Verify mutable regenerated-state effects of the canceled build. The observed focus log mtime predates the partial log's end, but this alone cannot prove all files stayed unchanged. No guessed restoration.

## DEC052 rationale

Prefer generation-cancelled offscreen staged full painting to speculative tile geometry caching: the repeated flat baseline also fails, while helper-only dot work is small. Preserve settled visible map until atomic commit; superseded work must never commit. Same Luna corrects the bounded source issues, runs tests, and builds one unique newest-session artifact; root independently reviews. No analytics/trading math/rank change, CDN dependency, mobile work, or node DONE authorized by this decision.

Code-review-and-quality skill influenced the review: source lifecycle and timing boundaries were checked beyond green tests. Risks: actual artifact performance and integration remain unverified; full visual guide, original engine graph and delayed-data nodes remain open.

