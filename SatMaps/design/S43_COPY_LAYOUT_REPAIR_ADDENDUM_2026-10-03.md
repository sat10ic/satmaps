# S43/S41/S42 source-review correction — bounded addendum

Attribution-ID: attr-satmaps-s43-copy-layout-addendum-20261003-001

## Before / change / after

- Before: root review found setup concept descriptions sounded like observed stock price action even though every setup remains “Not evaluated.” It also found S41's accepted summary formulas had been removed instead of moved to expandable details.
- Change: setup copy now defines what each label means (“A breakout/pullback/retest means…”) and says the label alone does not confirm that move. The selected Theme/Sector drawer keeps a short “What you see / What it means / What is missing” summary and adds keyboard-accessible “How this is measured” details with the exact daily and weekly formulas. The existing IPO position map uses the same plain-summary plus exact-method-detail pattern; it does not claim S36 acceptance.
- After: all 3 focused JS tests pass. The setup fixture supplies a fake `detected` status and candle to confirm output still says “Not evaluated” and definitions do not assert that the move occurred.

## Regression-first results

Before source repair:

- `tools/test_setup_explanations.cjs` failed because concept copy did not define labels without asserting movement.
- `tools/test_theme_analytics.cjs` failed because the drawer did not yet have the required plain copy / expandable formula disclosure.
- `tools/test_lab_render.cjs` failed because the IPO map did not yet preserve the exact measurement method in expandable details.

After source repair:

- `node tools/test_setup_explanations.cjs`: PASS, 5 fixtures.
- `node tools/test_theme_analytics.cjs`: PASS.
- `node tools/test_lab_render.cjs`: PASS.
- `node --check` passed for `ui/js/app.js`, `ui/js/lab.js`, `ui/js/setup_explanations.js`, and `tools/lab_render_check.cjs`.
- No build was run. Updated 1600/1280 rendering remains unverified and requires root clearance.

## Exact formula disclosure

The S41 selected-group disclosure preserves:

`Daily distance = (close − 21-session exponential moving average (EMA21)) / 14-session Wilder average true range (ATR14). Weekly distance = (last completed Monday–Sunday close − 10-completed-week simple moving average (SMA10)) / weekly Wilder ATR14.`

The existing IPO map disclosure retains EMA21, the first-source-close seed, Wilder ATR14, last completed Monday–Sunday weekly close, SMA10, weekly Wilder ATR14, and observed-session limitation. Its summary keeps the exact daily/weekly research bands, included boundaries, unavailable-measure rule, no-entry-rule warning, and unverified calendar/adjustment caveat visible.

## Current source SHA-256

- `ui/js/setup_explanations.js`: `14E45F7E00D96493859229E0DD29ADFB614903F984FD891B3BA49B5D380C66FB`
- `ui/js/app.js`: `F6960EFBF12592D1850F9A5B79C74EF7A446A3B956BFAA6684DED99666D5F4DF`
- `ui/js/lab.js`: `07236EFDAAC227289DEEB01711280D5124A2C1902CEC1153FA981D5777CDCDFB`
- `tools/test_setup_explanations.cjs`: `58F5856972B581E47E94A8FD70D8EAEAE268F677CDE58BF5C90D804ED489FBA7`
- `tools/test_theme_analytics.cjs`: `410A4207A28BD2D0AD294336291D441AE62AC0FDF568C27A96F4AF8DCAEF2F04`
- `tools/test_lab_render.cjs`: `B8A0C68A313B2C623FD9BA45ADE21D5ABC5D658210674D9262B67D1B3543A2BF`

No graph or work-log change; no build, promotion, data, math, rank, status, or source-warning change.
