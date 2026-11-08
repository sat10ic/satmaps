# Route fix2 independent review — state passes, restored layout fails

Attribution-ID: attr-satmaps-root-route-fix2-review-20261001-001

## Immutable artifact and source

`market_map_preview_visual_v1_route_boot_fix2_20261001.html`, SHA256 `0FDA61F96FEEB8DE352529B987B59D1E9F519DE74AC4EC6396FEB2F3A978A395`, independently agrees by PowerShell and Python. Root reviewed the unconditional early screen/view persistence in Explore.go, app boot's route-aware Today paint, and today.js paintOnReady's corresponding guard. The real-go STATE-absent VM fixture independently passes4/4; boot hydration/gates are source assertions there, not an executed full initializer.

## Real browser evidence

Root used a separate isolated Playwright process, eight fresh contexts, native Settings/Night/Save and primary-tab clicks: Breadth/Map/Setups/Record immediately after the actual reload or after1800ms. Each case checked coherent route/storage/STATE, hidden Today, positive host dimensions and children, and then reloaded again. All eight narrow state checks pass; page/console errors0. Report: `views/audit/visual_v1_route_fix2_root_20261001/report.json`. All eight actual after-reload screenshots are preserved there. No state/DOM/storage injection, forced click or personal browser profile.

Root directly viewed the four immediate-case screenshots. Breadth, Setups and Record first viewports are blank below the toolbar with an empty right rail; Map is visible. Thus the positive width/height state criterion is insufficient. A fresh native Breadth reproduction confirms before reload: layout is-explore/display:none, cards hero:none, Breadth top185. After reload: layout is-today/display:grid, height892; cards hero:flex; Today itself:none, but empty Today rail visible; Breadth top1083. `layout-diagnosis.json` preserves the rects/classes before/after and after real scrolling. The user can scroll to the underlying Breadth, but route restoration is not visually correct and is not accepted.

Root scrolled the exact ratios panel and directly viewed `breadth-ratios-after-reload.png`. Its Night background/readout now visibly contrast; this bounded screenshot does not certify the full text/SVG/canvas census.

## Root cause and required correction

Exact source Explore698–716 exports navigation, mounts header, and schedules default card painting only; it does not restore the persisted non-Today shell. Explore.go104–158 alone owns layout classes, cards-hero/Today visibility, host, purpose and nav. STATE hydration and Today hiding are not shell restoration. At the existing app boot render point8759–8768, STATE/helpers and Explore are already initialized. For a non-Today authoritative screen, use the existing router's go at that point instead of a blind legacy render, avoiding a redundant render-then-go. Preserve the Today branch. This is DEC041 routing presentation scope, not analytical work. Require all four immediate/settled/reload cases to check actual first-viewport content and no empty Today shell/rail, then root-review the unique coherent artifact. Same Luna owns correction; browser released. No node DONE.

## Numerical boundary and limitations

Independent comparison of all39 top-level DATA keys against20C finds identical rows, ETF rows, themes/industryThemes/sectorThemes, history-universe metadata, Breadth/MBI/regime, Lab and other core analytics. Differences: compressed candleBuffer header (decompressed6,540,760 bytes exactly identical, candleIndex identical); IPO ingestedAt timestamp; analog setup tags in52 records. Analog non-setup fields are identical. Most changed tag lists reorder; one LUMAXTECH record also changes selected setup membership (MA_RECLAIM/BASE_ON_BASE versus MA_PULLBACK/MA_RECLAIM). This matches the already-open nondeterministic set-selection debt; do not claim total payload equality or silently repair it during routing work. Protected levels.js independently unchanged SHA256553D8F12092610309DC12D4D5169706B92EFE049161E314B51D2DCC8F42AEB5E.

Whole visual guide, strict Night, analytics validation and original graph remain open. Existing stale IPO/track and historical schema warnings remain. Source-only following ticket preparation is not implementation acceptance.
