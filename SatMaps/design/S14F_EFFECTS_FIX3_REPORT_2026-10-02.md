Attribution-ID: attr-satmaps-luna-s14f-effects-fix3-20261002-001

# S-14f effects slice: ticker boundary and cold paint probe

## Scope

This report covers the bounded DEC050 E10/E12/E11 effects slice in the PC/laptop scope. It does not close the full visual guide or the S-14f graph node.

## Before / cause / fix

- The first corrected artifact rendered 80 ticker spans, but its masthead ticker measured 8,850.58 px wide in a 1,600 px header. The probe's center hover point fell outside the viewport, so a nominal “hover pause” assertion could not exercise the hover handler.
- The ticker is a flex child containing a no-wrap duplicated track. The child and its viewport had no minimum-width constraint. `hero.css` now bounds the host to its parent (`width/max-width: 100%`, `min-width: 0`, border-box sizing) and allows the viewport to shrink (`min-width: 0`). Actual cold geometry is 1,600 px within a 1,600 px parent; a real pointer hit fires `mouseenter` and the track transform remains unchanged until unhovered.
- At the document's maximum scroll, the ticker becomes edge-adjacent (`top=-24`, `bottom=0`). IntersectionObserver reported `isIntersecting=true` with `intersectionRatio=0` but emitted no update at threshold 0. `app.js` now observes the zero-to-positive transition with threshold `[0, 0.000001]` and treats zero ratio as offscreen. The cold browser trace records the zero-area entry, stable transform while offscreen, and resumed motion after returning.
- The reduced-motion class has a computed transition duration of `1e-05s` (10 µs), which the old exact `0s` harness check incorrectly rejected. The probe now parses scientific-notation durations and accepts at most 0.1 ms as effectively instant; it still asserts the hovered carrier remains undimmed while other symbols dim.

## Verification

- Builder: `C:\Users\satta\AppData\Local\Programs\Python\PortablePython312\python.exe .\build_theme_matrix.py --file ..\data\bhavcopy\sec_bhavdata_full_01102026.csv --out market_map_preview_visual_v1_s14f_pc_fix3_20261002.html --no-history`; exit 0. Session is 2026-10-01; 2,934 traded, 2,553 mapped, 348 ETFs, 33 unclassified.
- Immutable artifact: `market_map_preview_visual_v1_s14f_pc_fix3_20261002.html`, SHA-256 `B94013D606CFB27446C6C3FCE1473130BDDD6466D768E7457BB3EAB874CE8E73`, 30,897,965 bytes.
- `node --check ui/js/app.js` and `node --check tools/_s14f_effects_check.cjs`: pass. `node tools/test_motion.cjs`: 54/54. `node tools/heatmap_test.cjs`: 113/113.
- Fresh headless cold probe: 23/24 assertions pass; the only unpassed check is actual document-hidden lifecycle. Headless Chromium did not transition `document.hidden` after bringing a second page forward, and `Emulation.setDocumentVisibilityState` is unsupported by this Chromium build. This is an environment limitation, not a pass; source retains the `visibilitychange` pause listener. The hidden-tab condition remains unverified pending a browser surface that can exercise it.
- E10: 80 visible spans (40 movers duplicated for the loop), zero click controls, width 1,600 px, real hover event/hit and stable transform, zero-area offscreen pause and visible resume pass.
- E12: hovered carrier stays undimmed while other carriers dim; unhover clears dim; reduced-motion transition is 10 µs; serialized `DATA.rows` is unchanged before/after hover.
- E11: actual 2,586-row payload, 425 tiles, 16,910 halftone dots. Toggle paint measured 33.5 ms; cold flagged paint measured 33.2 ms. No explicit frame-time budget was present in the acceptance source, so these are measurements, not a performance-threshold pass.
- Browser console/page errors: 0. Remote requests: 0.

## Preserved receipts and limitations

- The original red report remains at `views/audit/spec_s14f/after/report_after.json` (old artifact SHA `17533e3eecccf1b9268989c3153ad325610e32ac26f11bfcf4ddbf9e3d33ffc6`): ticker field mismatch produced zero items. Its corresponding old artifact path was overwritten by another writer; its bytes are not claimed recoverable. The intermediate 20/20 probe, threshold-0 edge red, and final hidden-state limitation are preserved in the unique `views/audit/spec_s14f/fix1_probe`, `fix2_probe`, and `fix3_probe` outputs.
- The `adtvCr` ticker field change was already present on disk from an external writer when this executor resumed; this work does not claim authorship of it. The Hermes S-14f writer collision and DEC051 ownership correction are recorded separately by root.
- No ranking, analytics, plan, sizing, or financial logic was changed. Root's independent review is pending; this is not full S-14f acceptance.
