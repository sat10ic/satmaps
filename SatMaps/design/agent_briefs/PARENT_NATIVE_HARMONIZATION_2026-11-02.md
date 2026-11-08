# Native newsprint harmonization review

Attribution-ID: attr-satmaps-parent-native-harmonization-20261102-001

## Owner constraint and acceptance checks

The owner rejected visual drift from SatMaps' native brutalist newsprint. This is a correction across every touched surface, not permission to introduce another theme. The parent directs and personally inspects screenshots; Luna implements; Terra supplies bounded source review.

1. Reuse native paper/ink, square two-pixel framing, black mastheads and compact typography. Pass: compare complete screens and framed panels against existing MARKET/TONIGHT/EP/IPO composition.
2. Keep content readable at 1600px and 390px. Pass: no clipped essential header/caption copy, legible chart labels, bounded geometry and deliberate table scrolling.
3. Preserve integrations. Pass: setup hover/focus brushing, filter navigation and stock-card opening still work; navigation survives; no engine blue or runtime page errors.
4. Verify source and record limits. Pass: frontend checks and screenshot inspection after the final edits, with unfinished features explicitly retained in the queue.

## Parent evidence and findings

Evidence directory: `design/data/rb_vision/pe_native_parent_20261102/`.

The parent personally inspected desktop MARKET, TONIGHT, EP and IPO framed cards, populated EP unknown-history outcomes, and the narrow EP card. MARKET and TONIGHT now use the native mastheads, dense newsprint composition, ink marks and square rules. Desktop study framing is consistent with that direction.

The first screenshot pass rejected narrow study-header/caption clipping and misaligned plot/table rows. Terra independently identified narrow MARKET header inset and potential overlap between long IPO labels and the plot. These findings were returned to Luna; final acceptance requires refreshed screenshots.

Independent frontend suite before the final geometry changes: 34 files, 426 tests passed. Scoped `git diff --check` passed with existing line-ending warnings.

Independent browser checks: 33 setup members, 19 matching groups; mouse and keyboard brush dim 40 of 59 groups; focus-away clears to zero; refocus restores 40. Setup click opens the filtered COMMAND route and its stock card. Twelve navigation links remain; engine-blue scans and page-error lists are empty for MARKET and TONIGHT.

## Limits

## Final visual acceptance — 2026-11-03

The parent personally inspected the refreshed populated EP and IPO panels at 1600px and 390px. Desktop plot/table row baselines now align. Mobile headers and captions wrap, listing-age options remain readable, horizontal scrolling is explicitly signposted, and long IPO labels no longer overlap the plot. The native-style correction is accepted for this bounded pass, including MARKET, TONIGHT and the stock-card WHY block. Wide chart/table content deliberately scrolls on phones. Evidence remains in the directory above; filenames reflect the capture wave rather than this acceptance date.

Parent typecheck and production build passed during the pass; the build retained existing configuration and bundle-size warnings. Final independent frontend rerun after the geometry/copy fixes: 34 files, 426 tests passed.

## Remaining product work

This report does not mark the overall PE build complete. Teacher-chip LAB linking, stock-chart contrast and the broader cross-screen acceptance queue remain open. No backend policy, trade level, historical promotion, frozen export or production deployment is accepted by this visual review.
