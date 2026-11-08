# Primary-route boot restoration check

Attribution-ID: attr-satmaps-route-boot-fix2-20261001-001

## Cause and bounded change

An early primary-navigation click can run before `STATE` is initialized. `explore.js::go()` previously stored the screen but stored the selected view only inside a `STATE` guard. The initializer therefore defaulted to `cards`. The first rebuilt artifact showed a second overwrite: the app boot painter and `today.js::paintOnReady()` subsequently displayed Today over the routed Explore screen.

The correction always persists `satmaps_view` with the route intent and makes both late Today painters defer to the authoritative Explore `currentScreen()`. No ranking, filter, plan, risk, or level calculation changed.

## Verification

- Input: `../data/bhavcopy/sec_bhavdata_full_30092026.csv`, SHA256 `D7C50DBB8C51D6DEC20CEE52BB478887A5D3C95946FA27539E89B83476CE0D89`.
- Immutable output: `market_map_preview_visual_v1_route_boot_fix2_20261001.html`, SHA256 `0FDA61F96FEEB8DE352529B987B59D1E9F519DE74AC4EC6396FEB2F3A978A395` (30,871,886 bytes); build log `logs/visual_route_boot_fix2_20261001.log`; build exit 0.
- `tools/test_explore_early_route_intent.cjs`: 4/4 pass. This is a source-level VM fixture; it is not boot hydration runtime evidence.
- `node --check` passed for `ui/js/explore.js`, `ui/js/app.js`, and `ui/js/today.js`.
- Real Playwright Settings Night Save/reload matrix: 8/8 pass across Breadth, Map, Setups, and Record, tested immediately and after a 1.8-second settle. Each case confirmed matching stored screen/view, router and `STATE.view`, visible target host, Today hidden, then persisted host/view after another reload; zero page/console errors and zero remote requests. Receipt: `views/audit/visual_v1_primary_route_matrix_fix2_20261001/report.json`, SHA256 `730FECC6D7351AE55CCC663677E8B848BAE45EADE0F4B6944A30E606ED40AB50`.
- Protected `ui/js/levels.js` SHA256 remains `553D8F12092610309DC12D4D5169706B92EFE049161E314B51D2DCC8F42AEB5E`.

## Limitations

The first route-fix artifact is preserved separately; its browser run exposed the late Today-painter overwrite and is not treated as passing evidence. The 8/8 matrix does not include screenshots or validate full Night contrast, mobile layout, canvas/SVG text, or the remaining visual guide. Root's independent immutable artifact review is pending. Existing builder warnings about stale track-record/IPO inputs and historical close-price cross-check remain; they are not claimed fixed here.

## Corrected reload-layout verification — 2026-10-01

Attribution-ID: attr-satmaps-route-boot-fix3-20261001-001

The fix2 route matrix's 8/8 result was incomplete: it asserted route state and host presence but did not verify the restored parent layout or first-viewport position. Root inspected the real reload screenshots and found all four Explore routes below an incorrectly restored Today shell. The red receipt is preserved at `views/audit/visual_v1_primary_route_matrix_fix3_red_20261001/report.json`; report SHA256 `92CD3DAC6F8F831641507769294FBCFB2A9A9688709C07AB94D05420CE98EE86`. Fix2 artifact SHA256: `0FDA61F96FEEB8DE352529B987B59D1E9F519DE74AC4EC6396FEB2F3A978A395`.

The boot render now restores a saved non-Today route via `SATMAPS_EXPLORE.go()` rather than calling the legacy render path that leaves the Today shell active. The default Today route retains one ordinary render. No analytics, filter, ranking, plan, risk, or level behavior changed.

- Build: `market_map_preview_visual_v1_route_boot_fix3_20261001.html`, SHA256 `0840A41AA85880B13DD862DC6806262CE971E80468A20CFF44545EE33308DC08`, 30,872,512 bytes; exit 0. Python 3.12.10; input `../data/bhavcopy/sec_bhavdata_full_30092026.csv`; log `logs/visual_route_boot_fix3_20261001.log`.
- Fresh matrix: 8/8 immediate/settled cold contexts passed across Breadth, Map, Setups and Record. Each click and persisted reload verified correct Explore shell, expected host intersecting viewport, Today hidden, and correct cards-hero visibility. Zero page/console errors and remote requests. Receipt/screens: `views/audit/visual_v1_primary_route_matrix_fix3_20261001/`; report SHA256 `9790975659415AD9C801DCF8E96C112AD06EBCCE53B67FEAC66538A21E2E04F8`. Browser closed after capture and handed to root for independent review.
- Source fixture: `node tools/test_explore_early_route_intent.cjs` passed 4/4 early-intent and 2/2 boot route-selection cases. This is source-level VM evidence, separate from the browser matrix.
- Protected `ui/js/levels.js` SHA256 remains `553D8F12092610309DC12D4D5169706B92EFE049161E314B51D2DCC8F42AEB5E`.

Status: `FIX_IMPLEMENTED_AWAITING_REVIEW`; independent root review pending. This does not close Night contrast/canvas/SVG, mobile route layout, or the overall visual guide.
