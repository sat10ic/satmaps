# Independent selected-session Breadth readout review

Attribution-ID: attr-satmaps-root-breadth-readouts-review-20261002-001

## Verdict

Accept the bounded Day selected-session XP/A-D readout slice and bundled PC-only cleanup. This is not whole-guide, Night, engine or graph-node acceptance. No graph status changed.

Exact reviewed artifact: `market_map_preview_visual_v1_breadth_readouts_pc_cleanup_20261002.html`, SHA256 `E53E5368B7434C7FA07A832146FBE242DA308F143B28EE64B9F4D03912D8DC18`. Protected levels SHA256 remains `553D8F12092610309DC12D4D5169706B92EFE049161E314B51D2DCC8F42AEB5E`. Source review of `breadth_command.js:1877` confirms labels consume selected series values and use existing finite-number checks/text setters, rather than changing calculations. Static bundled scan finds neither cancelled DEC043 key markup nor former small-screen branch.

## Independent checks

- Root reran Breadth fixtures: 122 passed, zero failures.
- Fresh isolated root browser receipt: `views/audit/visual_v1_breadth_readouts_root_20261002/breadth-readouts/report.json`. Four real-control interactions at each of 1600x1000 and 1280x800; zero page errors, console errors or remote requests. Live October 1, held November 3 scrub, pointer-up live reset and ArrowLeft September 30 values match the embedded source. No injected state or personal browser used.
- Directly viewed desktop keyboard screenshot: September 30 XP 3.90 readable. Laptop live screenshot establishes the upper Breadth layout only; it is not evidence of the lower river's appearance.
- Supplementary root real-browser river capture: `desktop-river-stable.png` in the same directory. After a bounded 1800ms paint wait, directly viewed full river/readout; river right edge 1572 and readout right edge 1556 are within the 1600px viewport. The earlier `desktop-river-live.png` captured incomplete progressive paint and is retained, not used as final visual acceptance.

## Second-route numerical reconciliation

Root independently imported raw `sec_bhavdata_full_01102026.csv` in PowerShell using Decimal arithmetic. EQ/BE/BZ rows with positive previous close total 2934. Counting exact close-versus-previous-close sign gives 651 advances, 2245 declines and 38 unchanged. That is not the published producer's definition: source `tools/build_history_breadth.py:216` rounds percentage returns to two decimals before classifying signs. Repeating the independent Decimal calculation with that rounding yields 649 advances, 2243 declines and 42 unchanged: 649 + 2243 + 42 = 2934 and 649 - 2243 = -1594. The four tiny moves explain the initial discrepancy; no analytic rule was silently changed.

XP values were checked against the published series and actual selected-date browser output, not independently rederived from historical price inputs. Null handling is fixture/source evidence, not a missing-value case in this actual payload. Night contrast, full eight-instrument reference reconciliation and engine validity remain open. Earlier mobile evidence is historical only under DEC044; mobile acceptance is superseded/N/A, never DONE.

## Continuation

Same Luna remains sole product writer and proceeds to the next genuine desktop guide gap. Root browser is closed; append lease released after this record. No duplicate build or writer was launched.

Attribution: exact-model-unavailable; identity_basis unknown; Codex desktop. Exact model ID was not exposed by host context inspection; no identity guessed.
