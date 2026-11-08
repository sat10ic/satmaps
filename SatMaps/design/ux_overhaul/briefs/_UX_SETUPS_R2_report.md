# UX SETUPS round 2 report (desk block redesign)

Executor: claude-haiku-5-5. Attribution-ID: attr-satmaps-ux-setups-r2-20261108-001. Status: executor evidence, not owner sign-off.

## 3-second gate (answered from the r13 capture before reading its text)
- Which setups are ready tonight, how many: PASS. Headline "16 setups are ready tonight; 8 are on the desk" plus the 741 → 100 → 27 → 16 → 8 funnel.
- Which coach: PARTIAL. All 8 rows say Manas in the coach column; the band shows Manas 8 and the other three 0, but in small text.
- Why / who is highest: PARTIAL. The report-card bars step down the rows (64, 64, 53, 46, 43, 43, 38, 36), so the top is visible. The reason sits in the "why (one line)" words, which need reading.

## Checker (round 13, 1600 and 390)
| CHECK | VALUE | RESULT |
|---|---|---|
| windowless | 0 | PASS (stop % now reads "below buy") |
| fitsOneViewport | 1000 | PASS |
| explainers | 0 | PASS (vacuous, see Not done) |
| overflow390 | 0 | PASS |
| jargonHits | 10 | FAIL: "bounce" (kept) + "presence" in "not on the presence list" (brief wording) |
| min font / <12 | 11px / 1 | FAIL: footer only, shared, unchanged |
| duplicates | 3 | FAIL: "Pullback to the 10/20-day line" x6 (setup column), "none on the desk tonight" x3, same why line x2 |
| console / page errors | 0 / 0 | PASS |

Round 11 and 12 captures: the 390 screenshot timed out, so they are partial. Round 13 is complete.

## Tests
- Verifier `tools/ux_overhaul/verify_setups.cjs`: 92 of 92 PASS (8 rows = deskBoard, first row expanded, rank order, levels vs plan, band counts and fired counts from teachers.json, drawers, row expand/collapse, mobile).
- vitest `src/views/setups` + `src/lib/plain.test.ts`: 139 of 139 PASS.
- `tsc --noEmit`: clean.

## Captures
`design/screens/overhaul/setups/r9..r13_*` (r13 final), `interaction_checks.json`, `_ux_setups_r2_tsc.txt`, `_ux_setups_r2_vitest.txt`.

## Not done
- Why column is words only; a visual sub-score strip per row would answer "why" in 3 seconds.
- All 8 names say "not on the presence list", so the column repeats one phrase.
- Setup-in-words repeats and the duplicate checker flag stay (data, not a bug).
- The "fired on 6 Nov" label uses the window, not the brief's "fired today" (addendum rule 2).
- Strength fallback now reads "stronger than N of 100 over 3 months"; coherence_checks.cjs still has no vocabulary for this route.
- Owner re-sign not requested. Nothing committed.

Risks: a single-coach day looks lopsided, and the page height is tight at exactly 1000px.
