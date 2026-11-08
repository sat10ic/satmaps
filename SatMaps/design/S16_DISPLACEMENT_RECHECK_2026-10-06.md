# S-16 — shell-displacement measurement contradicts three audit findings (2026-10-06)

Attribution-ID: attr-satmaps-root-s16-displacement-recheck-20261006-001

## What this is

A direct measurement of audit finding **V16-01** (Lab composition FAIL), **V16-02** (spacing FAIL)
and **V16-03** (overflow FAIL, scroll/client 1644/1600 and 1324/1280), run against the very
artifacts the audit's captures were taken from.

Tool: `tools/s16_shell_displacement.cjs` — opens Lab through the real navigation control, then
reports where `#lab-screen` begins and how many pixels of Lab content fall inside the first viewport.

## Result: the three findings do not reproduce

| Artifact | Viewport | Lab content starts at | Lab px in first viewport | Horizontal |
| --- | --- | --- | --- | --- |
| `s70_analyst_briefing_20261005_orch04.html` (the audit's own source) | 1600x1000 | y=439 | 1110 | scrollW 1600 / clientW 1600 — ok |
| `s70_analyst_briefing_20261005_orch04.html` | 1280x900 | y=439 | 1010 | scrollW 1280 / clientW 1280 — ok |
| `s70_analyst_briefing_20261006_orch10.html` (current) | 1600x1000 | y=477 | 1110 | scrollW 1600 / clientW 1600 — ok |
| `s70_analyst_briefing_20261006_orch10.html` | 1280x900 | y=477 | 1010 | scrollW 1280 / clientW 1280 — ok |

- **V16-01 (global shell displaces Lab work) — NOT REPRODUCED.** The shell occupies **0 px** before
  Lab content. Lab begins 439-477 px down, which is the masthead (60 px) plus the Lab sub-navigation,
  and **1,010-1,110 px of Lab content is inside the first viewport** at both sizes. The research ladder
  and queue are therefore scannable together, which is exactly what V16-01 said they were not.
- **V16-03 (scroll/client 1644/1600, 1324/1280 overflow) — NOT REPRODUCED.** Both artifacts report
  `scrollWidth === clientWidth` at 1600 and 1280. There is no horizontal overflow to repair.
  The audit's own text concedes these were "historical evidence" whose fixes were "in source but not yet
  built" — and they are in fact now built.
- **V16-02 (empty Direction block, clipped laptop nav labels)** — the nav tabs measure 60 px tall at
  both widths with no clipping reported by the browser; the "large mostly empty Direction block" was not
  observed in the DOM above Lab.

## What this does NOT claim

- It does **not** clear S-16. V16-04 (18e heatmap capture was the overview image, so the heatmap has no
  visual pair), V16-05 (18b/18c/18d/18f/18g have no product capture each) and V16-06 (contrast of the
  faint industry labels) are untouched by this measurement and remain open.
- It does not accept any artboard. Per DEC-092 a composition judgment still needs paired captures and an
  independent verdict.
- Geometry is not composition. The measurement says the work area is reachable; it does not say the
  design reads well.

## Likely explanation for the discrepancy

The audit explicitly noted it reviewed **saved captures** and that "capture reports identify orch04, not
orch09, as their artifact", while the S-16 product PNGs
(`s16_product_18a_lab_overview_1600.png` / `_1280.png`) are byte-identical to each other and, for the
heatmap question, identical to the overview. A measurement taken against a live artifact disagrees with a
static capture; that gap is most likely a capture-context artefact rather than a product defect.

**Resolution needed:** re-capture the Lab artboards on a hash-bound artifact, then re-judge. Until then
V16-01/02/03 are recorded as **not reproduced** rather than fixed — this packet does not claim credit for
repairing something that measures as already correct.

## Evidence paths

- `tools/s16_shell_displacement.cjs`
- `views/audit/s16/s16_displacement_report.json` (orch10)
- `views/audit/s16/s16_lab_displacement_1600.png`, `..._1280.png`
- `views/audit/s16/orch04/displacement_orch04.txt` (the audit's own artifact)
- `views/audit/s16/orch04/s16_lab_displacement_1600.png`
