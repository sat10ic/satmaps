# Breadth axis, historical MBI bullets, and drawer explanation batch

Attribution-ID: attr-satmaps-visual-v1-breadth-axis-mbi-20261001-001

## Scope

Implemented the authorized DEC-036 count display, clearer independent Entry/Stop/Size explanation, Breadth readouts, and selected-date MBI bullet values. No `levels.js`, ranking, sizing, risk, stop/target, or source-data formulas changed. Existing percent mode remains the default; count mode is an explicit display option.

## Before → change

- Before evidence for the count unit mismatch and clipped Stockbee dial: `views/audit/visual_v1_combined_root_20260930/breadth-advanced.png` and `breadth-dials.png`. Source-bound checks found the dated endpoint had 1,342 advances and 1,526 declines (−184 instruments), while the published `netBreadth` series was −6.28 percent. The two measures remain separate.
- Before MBI cards/readouts: Breadth used a 21Sep fixture in the prior 106-check suite; selected-date values and date synchronization were not tested. The existing 52W MBI table and 6-month New High/New Low panel were easy to conflate.
- Before drawer reason display: 945B receipt showed Entry describing an ADTV cap while the gate panel named another refusal. Source had separate gate, structural-stop, and capacity data.
- Changes: `ui/js/breadth_command.js` now paints dated MBI bullets and explicit selected-date readouts, keeps missing fields as `n/a`, and presents 52W MBI separately from the 6-month NH/NL panel. `ui/js/app.js` scopes Entry gate refusal, Stop structural refusal, and Size capacity disclosure to their own axes. Tests/capture facts were extended in `tools/breadth_command_test.cjs`, `tools/sb_capture.cjs`, and `tools/sb_drawer_step5_check.cjs`.

## Checks and artifact

- `node tools/breadth_command_test.cjs`: 113 passed, 0 failed. It covers exact selected-date fields, unit labels, null handling, date alignment, and the experimental/unvalidated regime-footer copy; fixture limitations still apply to source-data freshness.
- `node tools/test_levels.cjs`: 96 passed, 0 failed. Protected `ui/js/levels.js` SHA256 remains `553D8F12092610309DC12D4D5169706B92EFE049161E314B51D2DCC8F42AEB5E`.
- `node tools/test_chart_annot.cjs`: 80 passed, 0 failed.
- Built with Python 3.12.10 from the newest available 30Sep bhavcopy and `--no-history`; output: `market_map_preview_visual_v1_breadth_axis_mbi_20261001.html`, SHA256 `4783A0D4EE3C6646D37BDD731A10EFC6377D6AAF589CF1FFEAB303ACF5D2FDE5`, 30,014,953 bytes. Build log: `logs/visual_v1_breadth_axis_mbi_20261001.log`.
- Cold 1600×1000 capture: `views/audit/visual_v1_breadth_axis_mbi_20261001/report.json`, 9 routes, 0 console/page/remote errors. Today: 169 cards and 942 visible chips; selected session 2026-09-30. Breadth receipt: advances 1,342, declines 1,526, count target −184, count-domain max 2,320; published `netBreadth` remains −6.28%; 52W MBI bullet values are from that selected session. The 6-month panel title is now explicit. Screenshots are immutable under the same wave folder.
- Screenshot inspection confirms the new selected-date bullet row and numeric readouts are rendered; it does not establish whole-guide fidelity. Independent root artifact review and the multi-state drawer probe are still pending.

## Limitations

The captured artifact carries existing builder warnings: IPO identity source is stale (as-of 21Sep), historical EP event input ends 21Sep, and trackRecord/trackRecordGz are stale (22Sep). Do not present the experimental regime hit-rate as a validated edge. This packet is not full §9 Breadth acceptance: remaining palette/typography reference work, actual theme/Night contrast, complete Lab/Theme/RRG requirements, and original graph work remain open. Known build nondeterminism and internal reader/source correctness issues remain routed to original graph; no whole-payload parity claim is made.
