# Breadth current readouts and PC-only artifact — 2026-10-02

Attribution-ID: attr-satmaps-breadth-readouts-pc-20261002-001

## Before

The root-reviewed 4783A Breadth screenshot showed the XP instrument and A/D river without selected-session numeric readouts. The mobile-only cleanup had been verified in source and runners, but not in a newly built artifact. Earlier capture attempts against the new artifact failed at the pointer assertion; their reports are preserved in `views/audit/visual_v1_breadth_readouts_pc_cleanup_20261002/` and the `retry1`/`retry2` directories. The first failure was a harness-only readiness selector (`body.dataset.ready`) not present in the app. The next two correctly found live values but checked the pointer scrub after releasing it.

## Change and evidence

The existing XP panel now displays the selected session’s published XP value. The existing A/D river displays selected-session advances and declines as instrument counts. Missing values display `n/a`; selected date drives both labels. No ranking, scoring, source values, instrument order, or analytic formulas changed. The mobile-specific DEC043 Flow key code was removed under DEC044; shared desktop renderer and accessible naming remain.

The immutable artifact was built from the latest 2026-10-01 source session CSV:

- Artifact: `market_map_preview_visual_v1_breadth_readouts_pc_cleanup_20261002.html`
- SHA256: `E53E5368B7434C7FA07A832146FBE242DA308F143B28EE64B9F4D03912D8DC18`
- Size: 30,876,780 bytes; embedded Breadth endpoint: 2026-10-01
- Input CSV SHA256: `A59EF1A612ABD664C4D002B2819C8E4E6764AD6BB8923764B3070BED2D10E336`
- Protected `ui/js/levels.js` SHA256 unchanged: `553D8F12092610309DC12D4D5169706B92EFE049161E314B51D2DCC8F42AEB5E`

The updated capture reads pointer-scrub labels while the pointer is held, checks that pointer-up restores the live endpoint, then checks ArrowLeft pin/scrub. This preserves the product’s existing unpinned-release behavior rather than treating it as a defect.

Receipt and screenshots: `views/audit/visual_v1_breadth_readouts_pc_cleanup_retry4_20261002/breadth-readouts/`. It passes 4/4 interactions at each of 1600×1000 and 1280×800, with zero page errors, console errors, or remote requests. At latest session, both viewports show XP 3.21, advances 649, declines 2243; pointer scrub at 2025-11-03 shows XP 16.04, advances 1377, declines 1060; ArrowLeft shows 2026-09-30 values from the embedded source. The held-state screenshot is `desktop-1600x1000-scrub-held.png`; corresponding laptop screenshot is `laptop-1280x800-scrub-held.png`.

The capture script was corrected after red receipts exposed its own timing error. Its syntax check passes. Source fixtures pass: `node tools/breadth_command_test.cjs` (122/0), `node tools/breadth_flow_test.cjs` (180/0), and `node tools/test_chart_annot.cjs` (80/0). These source suites use existing fixtures; only the browser receipt covers the built 2026-10-01 artifact. Static inspection of the built artifact finds no DEC043 mobile-key markup and no former small-screen Flow branch.

## Status and limits

This closes only the bounded selected-session Breadth readout and desktop/laptop pointer/keyboard scope. It is not full §9 instrument/reference acceptance, strict Night acceptance, whole-guide sign-off, or graph-node acceptance. Other previously recorded Breath/Theme/RRG/Night/engine gaps remain open. No mobile test or claim was made; mobile scope is owner-superseded/N/A under DEC044, not verified DONE. Root’s independent exact-artifact review is pending.
