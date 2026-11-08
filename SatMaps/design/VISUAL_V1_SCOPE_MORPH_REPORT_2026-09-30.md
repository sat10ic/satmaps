# Visual V1 scope disclosure and tall-page drawer morph

Attribution-ID: attr-satmaps-visual-v1-scope-morph-20260930-001

## Result

This slice labels current-filter card breadth separately from all-theme aggregates, aligns the Theme drawer member count with its all-theme scope, and fixes the reproducible large vertical displacement behind an open drawer on long Today pages. It does not change filters, row order, analytics, or sizing/level math.

## Source changes

- `ui/js/app.js`: Today cards now call the breadth metric `FILTERED BREADTH` and describe it as based on rows remaining after active filters. Aggregates are labelled `THEME RVOL`, `THEME 20D RS`, `all-theme turnover`, and `Theme activity score`. The Theme drawer summary explicitly reports all-theme names and aggregates.
- `ui/js/motion.js`: morph layers taller than twice the viewport now scale from `50% 0%`; ordinary-size layers retain `50% 30%`. This avoids translating long content by a large fraction of document height.
- `tools/test_morph.cjs`: added tall/ordinary page-origin regression checks.
- `tools/sb_theme_scope_check.cjs`: added a cold real-click card/Theme drawer scope probe with settled screenshot capture.
- `design/VISUAL_V1_ISSUE_LEDGER_2026-09-30.md`: recorded V31 and V32 with baseline, fix, and after evidence.

## Evidence

Build command:

```text
python build_theme_matrix.py --file ..\data\bhavcopy\sec_bhavdata_full_29092026.csv --no-history --out market_map_preview_visual_v1_scope_morph_20260930.html
```

The builder exited 0. Artifact: `market_map_preview_visual_v1_scope_morph_20260930.html`, SHA256 `312644AD350D5426072A40256897D7947A85E1A3EC99D48A216D4E050D4BE88D`, session 2026-09-29, 2,929 stocks and 2,555 mapped. Builder warnings include known CLOSE_PRICE collision fallbacks, G20 history schema warning despite `--no-history`, and stale track-record/IPO inputs; these are not treated as visual test failures or data-quality passes.

- Cold capture: `views/audit/visual_v1_scope_morph_20260930/report.json`; 9/9 routes captured, 0 console errors, 0 page errors, 0 remote requests. TODAY screenshot: `views/audit/visual_v1_scope_morph_20260930/1600x1000/today.png`.
- DEC-033 runtime regression: `views/audit/visual_v1_scope_morph_runtime_20260930/mode-matrix-runtime/report.json`; 16/16 checks, 0 page errors, 0 remote requests. Reopened drawer screenshot: `views/audit/visual_v1_scope_morph_runtime_20260930/mode-matrix-runtime/drawer-after-mode-toggle.png`.
- Focused motion suite: `node tools/test_morph.cjs` — 89 passed, 0 failed.
- Theme scope probe: `views/audit/visual_v1_scope_theme_retry2_20260930/theme-scope/report.json`; 2/2 checks, 0 page errors, 0 remote requests. Medical Equipment had 3 filtered rows and independently recomputed/displayed 67% breadth; Theme drawer reported 8 all-theme members, ₹96 Cr turnover, and 0.8× all-theme rVol. Screenshot: `views/audit/visual_v1_scope_theme_retry2_20260930/theme-scope/theme-drawer-scope.png`.

## Root-cause evidence and limits

On pre-fix E8 (`E8CDC122BCD610471C318E18EAA64AAE514B55B1B3E1F2B09A1D88A59FAAEE0D`), `#map` was 39,322px tall and scaled to 0.96 around 30% of that height. Expected vertical translation is `(1 - 0.96) × 0.30 × 39,322 = 471.864px`, matching the observed 472px shift. The old report also showed `scrollY=0`, `cards-map-slot.scrollTop=0`, no morph overlays, and hidden legacy hosts. In the fixed artifact the same interaction keeps map top at 228px; TARSONS card top is 344px closed and 336px reopened, rather than 811px pre-fix. Ordinary-height pages retain their former origin in the focused suite.

One initial Theme probe attempt failed before any product assertion because the Node process used browser-only `CSS.escape`; that report is preserved at `views/audit/visual_v1_scope_theme_20260930/theme-scope/report.json`. A retry captured before the drawer had visually settled; it was not used as screenshot proof. The final probe uses a simple actual card-header click and waits 700ms before the screenshot.

Root review is pending. This is a bounded desktop light-mode result, not whole-guide acceptance. Night/mobile behavior, long-price gutter behavior, remaining rail/Flow/Breadth/RRG fidelity, and graph completion remain open. No changes to `ui/js/levels.js` or ranking/math were made.
