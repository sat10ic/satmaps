# Independent RRG playback/selection review

Attribution-ID: attr-satmaps-root-rrg-selection-review-20261002-001

## Verified bounded behavior

Root independently cold-loaded immutable `market_map_preview_visual_v1_rrg_select_pc_20261002.html`, SHA256 `93668047C4A6CB3AE6F049D9F16411548E37287F0AA21FEF4E60E871B1CF856F`. Fresh receipt `views/audit/visual_v1_rrg_select_root_20261002/report.json` passes four cases: Day/Night at 1600x1000 and 1280x800. Each uses visible More-to-RRG navigation, pointer/Enter selection, Play milestones, completion, reduced motion and route-away controls; zero reported page/console errors or remote requests. Root reran actual-source controller and paint-contract suites successfully. Directly viewed root Day pointer and Night laptop keyboard screenshots; selected table state is visible, not merely a claimed screenshot file.

Root independently balanced-parsed embedded DATA from fix3 and selection artifacts: `rrg`, `rows` and `breadth` JSON are identical. Actual payload contains 12 RRG sectors, each with 10 tail points. This is bounded payload parity, not all payloads or all analytics. Protected `levels.js` SHA256 remains `553D8F12092610309DC12D4D5169706B92EFE049161E314B51D2DCC8F42AEB5E`.

Source inspection confirms shared strict `validRrgPoint` rejects missing, null, blank and nonnumeric coordinates, and both controller/painter consume `validRrgSectors`. Heading arrow geometry has renderer regression evidence, not a new trading calculation. No graph node or full guide step is marked DONE by this review.

## Remaining required checks

- Actual selected text foreground/background contrast in Night must be measured, not inferred from mocked paint-token tests. Current pointer/keyboard screenshots scroll to the table, hiding some selected endpoints; capture selected chart in view separately.
- `validRrgSectors` still permits valid tails with missing/null/string current sector x/y, while table rendering calls `s.x.toFixed(1)` and `s.y.toFixed(1)`. Root requested a failing regression and strict current-endpoint guard; do not manufacture coordinates from another observation. This malformed-input case remains open, despite valid payload passing.
- Header description says versus Nifty 50 while actual plotted benchmark note names the equal-weight universe composite. Root flagged this existing copy mismatch for correction from the payload, without changing benchmark math.
- Multiples-toggle actual interaction is not covered by this review. Same Luna is preparing a probe-only check; no duplicate build or browser launched.
- Offscreen browser cancellation remains NOT EXERCISED: this route's chart remains partly visible at maximum scroll. Real-controller tests cover hidden/offscreen boundaries; do not promote them to actual browser evidence. All prior failed receipts remain intact.

## Continuation and limits

Root browser closed and lease released to the same Luna for bounded follow-up evidence/corrections. Source-only preparation of other desktop guide gaps continues. No new writer, product build, graph status, ranking or trading-math mutation by root. Whole-guide, Night census, engine and graph closure remain open.

Attribution: exact-model-unavailable; identity_basis unknown; Codex desktop. Exact active model identifier remains unexposed by host context inspection; none guessed.
