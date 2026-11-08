# Visual V1 mobile, Breadth and drawer correction batch

Attribution-ID: attr-satmaps-visual-v1-mobile-breadth-drawer-20261001-001

## Scope

Bounded fixes carried forward from the preserved 30Sep artifact `market_map_preview_visual_v1_mobile_rail_breadth_drawer_20260930.html` (SHA256 `945B3EC5A4E40D89E3A440FA25202B83A2E0F53A8D03CE2F4D1492DBA4F19FFE`). No product rows, ranks, filters, gates, sizing, level calculations, or `ui/js/levels.js` were changed.

## Before evidence and source changes

- Mobile Moves tab click: the prior real 390×844 report `views/audit/visual_v1_mobile_rail_breadth_drawer_probe2_20260930/moves-labels/report.json` records the click intercepted by `#today-rail-toggle`. The existing ≤760px in-flow toggle rule in `ui/css/hero.css` is retained for the next rebuilt probe; prior CSS-synced green evidence is diagnostic only.
- Breadth: root-viewed `views/audit/visual_v1_combined_root_20260930/breadth-dials.png` and `breadth-advanced.png` show the ratio needle clipped below the dial and a Signal gauge labelled as instrument counts while using percent data. Root independently decoded 30Sep endpoint `advances=1342`, `declines=1526`, `netBreadth=-6.28`; the two units are intentionally kept separate.
- Drawer: the prior 945B probe/screens showed Entry copy describing an ADTV sizing cap while the gate panel named a circuit lock. Entry now takes the existing translated failed-gate reason from `planX.gate`; the sizing graphic retains separate source-backed capacity/refusal detail.
- Breadth canvas paints now resolve semantic CSS tokens on the active theme before painting, instead of retaining module-load dark colors across a theme change. Unit test injects canonical light and dark token values.
- `tools/sb_capture.cjs` now waits for an actually visible Today chip, passes Playwright timeout options in the options position, records active Breadth count/percent targets, and saves a partial failure report while closing the browser on thrown capture errors.

## Checks

- `node --check` passed for `ui/js/app.js`, `ui/js/breadth_command.js`, `tools/sb_capture.cjs`, `tools/sb_drawer_step5_check.cjs`, and `tools/sb_move_labels_check.cjs`.
- `node tools/breadth_command_test.cjs`: 106 passed, 0 failed. This uses the 21Sep source fixture, not current-payload runtime evidence. It checks percent default vs explicit count option, count missingness, ratio dial helper and actual painter needle/text bounds.
- `node tools/test_levels.cjs`: exit 0; protected `ui/js/levels.js` was not edited. `node tools/test_chart_annot.cjs`: exit 0, 80 checks passed.
- Current available bhavcopy remains `../data/bhavcopy/sec_bhavdata_full_30092026.csv`; no later bhavcopy was present at preflight. Build will use the builder's default latest-file selection, not an explicit older file.

## Artifact/runtime status

Fresh current-source build, 1600×1000 cold route capture, actual 390×844 Moves click, gated/refused drawer review, and actual 30Sep canvas/data assertions are pending. The original failed reports and screenshots remain immutable; no failure is reclassified by a source-only or CSS-synced check. This is not full guide acceptance: §9 reference styling, Night/mobile full-surface contrast and remaining guide/graph work stay open.
