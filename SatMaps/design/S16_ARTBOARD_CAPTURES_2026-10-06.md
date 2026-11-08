# S-16 — real artboard captures (V16-04 closed by measurement, V16-05 partially)

Date: 2026-10-06
Attribution-ID: attr-satmaps-root-s16-artboards-20261006-001

## Why this packet exists

Audit finding V16-04: *"The purported product heatmap capture is exactly the overview.
`s16_lab_pair_review.cjs` counts all SVGs under Lab and then screenshots without navigating to
Heatmap. Any SVG makes the check pass. This does not prove a visible heatmap, correct selection or
legend."* — confirmed. The old probe was structurally incapable of failing.

## V16-04 — the heatmap IS real

New probe `tools/s16_heatmap_capture.cjs` clicks the actual HEATMAP control, asserts the artboard is
the selected one, then reads the grid, the legend and the cell inspector as TEXT.

| Check | 1600x1000 | 1280x900 |
| --- | --- | --- |
| Heatmap control clicked | `Heatmap` | `Heatmap` |
| Artboard present / visible | true / true (`lab-v1-artboard-18e`) | true / true |
| Cells | 54 | 54 |
| Page errors | 0 | 0 |

Vision read of the capture confirms the grid: **6 families x 3 regimes (BEAR/BULL/CHOP) x 3 entry
styles (E1/E2/E3) = 54 cells**, green-filled cells carrying `+0.46 P6 n 416`-style results, and
unavailable cells off-white with diagonal hatching reading `unknown`. The inspector reports
`SELECTED - BASE_ON_BASE - BEAR - E1 / status Unavailable (no kept result)`.

**Correction to my own probe:** it reported "54 known / 0 unknown" because it detected values by
looking for a digit in the cell's `title`. The unknown cells are marked by hatching and the literal
word `unknown`, not by an empty title — so my classifier called hatched unknown cells "known". The
vision read is what corrected this. Recorded because it is the same failure mode as the audit's own:
**a probe that infers state from the wrong attribute will report a clean result on a grid that is
mostly missing data.**

## What the heatmap also revealed — honest labelling is intact

- The grid is mostly `unknown` by design and says so: the HOW TO READ panel states the V2 summary
  counts **458 rejected and 98 insufficient-evidence of 630 total**, and that the table lists only
  **kept** results.
- Both safety banners are visible: `This research engine has not passed safety review. Lab results
  are unverified and must not guide decisions.` and `V2 - review incomplete (engine not verified) -
  74 kept rows parsed ... costs not verified`.
- 18F feature tiles carry per-tile coverage (`BURST COUNT 2602/2602 (100.0%)`, `RMV 2569/2602
  (98.7%)`, `10-DAY EMA EXTENSION 2561/2602 (98.4%)`) and are stamped `RESEARCH ONLY - NOT VALIDATED`.

No value was invented to fill a gap, and no unavailable cell was drawn as a result.

## V16-05 — partially addressed, NOT cleared

The same probe reaches the Heatmap artboard through its own control and captures it at both widths.
That closes the specific "wrong capture" complaint for 18e only. The remaining artboards (18b row
result, 18c policy compare, 18d overlay compare, 18f feature gallery, 18g ledger timeline) still need
their own correctly-selected capture each before any composition judgment.

## Not claimed

- No composition, spacing or colour verdict is issued here. Per DEC-092 those need paired reference
  and product captures judged together; this packet establishes that the surfaces EXIST, are
  reachable through their own controls, and render honest states.
- S-16 remains RUNNING.

## Evidence

- `tools/s16_heatmap_capture.cjs`
- `views/audit/s16/heatmap/heatmap_report.json`, `s16_heatmap_1600.png`, `s16_heatmap_1280.png`
- Artifact: `views/staging/ux_cardmetric_20261006_orch11.html` (BUILD_EXIT=0, 2950 traded, 41362 KB)
