# Root Night Breadth and primary-route findings

Attribution-ID: attr-satmaps-root-8b0-breadth-route-review-20261001-001

## Actual findings

On immutable8B0, a cold Night desktop instance followed the real primary-header Breadth action. The header highlights BREADTH, but Today cards and its rail remain visible; `#breadthwrap` contains only the explanatory sentence and no `.bc-*` elements. Root directly viewed `views/audit/visual_v1_8b0_breadth_root_20261001/modern-nav-night.png`. A subsequent visible legacy `.viewmodes button[data-view=breadth]` action mounts the actual Breadth blocks. The route's active label is not sufficient evidence that its renderer mounted. Fix the primary action and ownership/visibility, preserving the existing Breadth renderer and calculations.

After the real legacy action, root scrolled the exact `.bc-block-ratios .bc-current-readout` into view and captured its own panel before changing scroll. `legacy-target.json` records its text, rect and scroll1576: readout text rgb244/241/234, opaque parent background rgb255/253/247. `legacy-ratios-night.png` visibly shows nearly white labels on a white panel. The strict report's ratio1.109 agrees with independent Python relative-luminance computation. This is an actual Night product contrast defect, not a disproved background-chain calculation.

## Why the prior screenshot inference failed

The census scrolls individual elements for measurement, then restores initial scroll before capturing the overall route. Consequently reported target coordinates are not guaranteed to identify that same target in the restored screenshot. A dark pixel at those coordinates does not refute the measured white ancestor. Future failure receipts must capture the actual target in its measured scroll state, with identity and rect recorded. Keep all earlier reports; do not recolor from uncorrelated pixels or mark unmeasured surfaces passing.

Root's first primary-route-only attempt timed out waiting for a Breadth target that was not mounted; `report.json` preserves that failure. The fresh primary/legacy sequence resolves why. Both isolated browser instances were closed. Root assigned the same Luna a bounded primary-route mount and Night `.bc-block` semantic-surface repair plus regression tests and one unique coherent cold build. Remaining canvas/input/SVG/opacity and full-route/mobile contrast checks stay open. No graphDONE, engine promotion, analytics alteration or canonical release overwrite.

## Cold20C correction review: Settings-save route still fails

Attribution-ID: attr-satmaps-root-20c-settings-route-review-20261001-001

Root cold-loaded `market_map_preview_visual_v1_night_breadth_route_20261001.html`, selected Night through real Settings checkbox/Save, then clicked the real primary Breadth button once. After settling, zero Breadth blocks were mounted, Today remained display:block, cards-hero was display:none and Breadth was display:none. Waiting for the readout timed out. Exact failure is preserved in `views/audit/visual_v1_20c_root_20261001/report.json`; no page errors were emitted. Downstream return/reload and panel checks did not run after this failure and remain unverified.

This contradicts the executor's route-pass receipt under a different setup. The new after-click recovery guard is not sufficient for the owner's Settings-save flow. Root reviewed mountHeader/go and render source and required actual handler/remount/state tracing plus cold Settings-save→primary-tab regression before another build, not an additional fallback guess. Same Luna acknowledged the failure and holds the next build. Its latest child-label CSS changes are still diagnostic CSS-sync-only, not a built correction. Both original20C and all failure receipts remain intact; no node or full visual acceptance.

## Independent settled repro: discrepancy remains unresolved

Attribution-ID: attr-satmaps-root-20c-route-reprobe-20261001-001

A fresh isolated context on unchanged20C used real Settings/Night/Save, waited for the Night edition and 1800ms, then clicked the primary Breadth button once and waited1800ms. This run passed: route storage and currentScreen changed from null/today to breadth, STATE.view changed cards→breadth, 13 blocks mounted, Today became hidden and Breadth visible. The connected primary buttons' parent had routeGuardWired=1 before and after Save. No state/storage/DOM injection and no forced click were used; no page errors occurred. `views/audit/visual_v1_20c_root_20261001/reprobe.json` records all three state snapshots; root directly viewed `reprobe.png`, which shows actual mounted Night Breadth. Browser closed/released to the same executor.

Correction to the previous interpretation: the initial failure is real evidence of that test outcome, but this independent repeat does not establish a deterministic product defect. Initialization timing or the earlier test's navigation timing is plausible, not proven. Preserve both outcomes. Require immediate-post-reload versus settled cold regression for all four primary tabs before accepting the route guard or adding a fallback. Full Night contrast and the source-only child-label changes remain unaccepted; this screenshot is not a whole-surface contrast census.
