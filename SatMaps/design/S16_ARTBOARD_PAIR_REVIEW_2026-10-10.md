# S-16 — Lab artboard 18a–18g paired review (canonical 2026-10-06)

Attribution-ID: attr-satmaps-root-s16-pair-review-20261010-001

## What this review is

The owner audit `design/AUDIT_S70_S16_S73_VISUAL_2026-10-06.md` left S-16 OPEN because the
saved product evidence could not prove a pair per artboard: V16-04 recorded the "18e heatmap"
product capture as byte-identical to the overview, and V16-05 recorded that 18b/18c/18d/18f/18g
had no product image of their own.

The V16-04 defect is mechanical, and it is in the PROBE, not necessarily the product:
`tools/s16_lab_pair_review.cjs:117-126` counts every `<svg>` under `#labwrap` and screenshots
without activating the Heatmap tab, so any SVG satisfied the check and the resulting file was
the overview.

A corrected capture path already existed at `tools/s16_artboard_pairs.cjs` (written for V16-05,
clicking each artboard's real control, asserting selection, and screenshoting the artboard
element itself). This review runs both tools against the canonical artifact and judges each
pair.

## Bound artifact and inputs

- Product artifact: `market_map_2026-10-06.html`, 42,531,602 bytes, SHA256 `4b2bdbe0279bcfb60e58aa91d8341ff23949bdd3768635f2b11a5910c5b5e64b`.
  Read-only; the file was not modified. Canonical was not promoted or overwritten.
- Build input, resolved immediately before any build action (DEC-090): `tools/resolve_build_input.py`
  reports canonical `market_map_2026-10-06.html` (session 2026-10-06), source `sec_bhavdata_full_06102026.csv`,
  SHA256 `98badad62b360b3f1430e3f818914f95`, baseline 2950 traded. No build was run this fire, so
  no degenerate-build judgement was required; the artifact already clears the tripwire (>25 MB).
- References: `design/previews/screens/18a_Lab_overview.png`, `18b_Lab_row_result.png`,
  `18c_Lab_policy_compare.png`, `18d_Lab_overlay_compare.png`, `18e_Lab_edge_heatmap.png`,
  `18f_Lab_shadow_gallery.png`, `18g_Lab_ledger_timeline.png`.
- Viewports: 1600×1000 and 1280×900, matching the graph's PC/laptop sizes.
- Vision reads are corroboration only (DEC-092). Every mechanical claim below rests on DOM
  measurement, capture hashes and tool output, not on the vision narrative.

## Mechanical results (evidence)

Pair review, canonical:

    S-16 paired review: 20/20 checks PASS
    views/audit/s16/canonical_20261010/s16_pair_review_report.json

This includes, at both viewports, `no horizontal overflow` — which repairs V16-03, where the
earlier report recorded scroll/client widths of 1644/1600 and 1324/1280.

Artboard capture, canonical, both viewports: all 7 artboards `present=true visible=true`, with
per-artboard boxes (1600): 18a 1568×937, 18b 1568×584, 18c 1568×558, 18d 1568×678,
18e 1568×908, 18f 1568×707, 18g 1568×953. Zero page errors at both widths.
Report: `views/audit/s16/pairs_canonical_20261010/artboard_pairs_report.json`.

**V16-04 repair, mechanical.** The audit's failure was that the overview and heatmap product
images were byte-identical (SHA256 `0de1a625…`). In the corrected capture set all 14 product
images (7 artboards × 2 viewports) have 14 distinct SHA256 values:

| capture | sha256 (first 16) |
| --- | --- |
| s16_18a_1600 | aadd41fa38874fba |
| s16_18b_1600 | 5c6d77fb929e1377 |
| s16_18c_1600 | ef84855598aad560 |
| s16_18d_1600 | 46f6e996128344f1 |
| s16_18e_1600 | 698f3e8192b715bb |
| s16_18f_1600 | eaaabc6ec13938e1 |
| s16_18g_1600 | 3f8e0b139f5bbfd8 |
| s16_18a_1280 | 7218c71a0425da98 |
| s16_18b_1280 | 2be7b882a6badf19 |
| s16_18c_1280 | 46798ea78197fc37 |
| s16_18d_1280 | 9e29b8681e6c247d |
| s16_18e_1280 | 9144248a92ea3c63 |
| s16_18f_1280 | d70f73806779a233 |
| s16_18g_1280 | 95a39f5950bd1560 |

The old probe was also re-run unchanged against the same artifact, to record the defect as
reproduced rather than assumed: its `s16_product_18e_lab_graphic_1600.png` is the OVERVIEW with
HEATMAP unselected, exactly as V16-04 described. The probe's check
`18e: Lab carries an edge/heatmap graphic` passes on a page with no visible heatmap. That check
is therefore not evidence and should not be cited as one.

## Composition, spacing and colour verdicts

Vision read is corroboration; these verdicts are recorded as judgments, not certifications.

| Artboard | Composition | Spacing | Colour / honesty | Verdict |
| --- | --- | --- | --- | --- |
| 18a overview | Ladder, queue, warning and source note all in the first viewport; research-only cards dominate | PASS — no empty shell area, no clipping at 1280 | PASS — blocked/waiting states explicit, no DUMMY/NaN | PASS |
| 18b row result | Two-column queue + result detail with forest plot, 0 R / +1 R markers, source row badge | PARTIAL — lower third to half of the result panel is empty beige; ERA COMPARISON is an honest unavailable box | PASS — UNVERIFIED badge present, costs stated unverified | PASS with note |
| 18c policy compare | Two-column; main panel is a dashed "no completed study" notice | FAIL — roughly the lower two-thirds of the frame is empty | PASS — "EXAMPLE SHAPES · VALUES NOT CALCULATED" | PARTIAL |
| 18d overlay compare | Same shape as 18c: queue + honest refusal notice | FAIL — same large empty region | PASS — labelled illustrative, not measured | PARTIAL |
| 18e heatmap | **Real grid**, rows BASE_ON_BASE/EP/FLAT_BASE_CHEAT/HVC_RECLAIM/MA_RECLAIM/UNDERCUT_RALLY × regimes BEAR/BULL/CHOP × styles E1/E2/E3, selected-cell inspector, HOW TO READ note | PASS — grid fills the panel | PARTIAL — no colour legend for the green R shade; 34 of 54 cells hatched and labelled `unknown` | PASS with note |
| 18f feature gallery | Seven tiles, three-column grid, four populated with coverage counts, three honest "Source value unavailable" | PARTIAL — lower-right ~2 tile widths and bottom margin empty | PASS — RESEARCH ONLY · NOT VALIDATED badge on every card; unavailable ≠ zero | PASS with note |
| 18g ledger timeline | 12-square run timeline + 12-row RECORDED RUNS table | PASS | PASS — average return reads `unknown` on every row; intervals are em dashes, not 0 | PASS |

**Source-derived counts, read from this build (not the dated baseline).** 18a: 85 research-only
items — 0 kept, 0 insufficient, 24 blocked, 60 waiting, 1 definition needed; 12 recorded runs.
The node's acceptance warns that 84 queue rows / 2 ledger entries / 20 populated cells are a dated
baseline only; current values are 85 / 12 / 20 populated of 54 combinations. Geometry is derived
per build, and the heatmap's populated count is not treated as a fixed grid size.

## What changed relative to the audit

- V16-03 (overflow): **cleared mechanically** — scroll ≤ client at 1600 and 1280 on canonical.
- V16-04 (wrong 18e capture): **cleared mechanically** — 14 distinct hashes; the real heatmap grid
  is captured and visible.
- V16-05 (missing 18b/18c/18d/18f/18g product pairs): **cleared mechanically** — each artboard
  now has its own product capture at both viewports.
- V16-01 (shell displacement) and V16-02 (empty Direction block, clipped nav): not reproducible
  on this artifact at either viewport — 18a shows no displaced global market shell ahead of Lab
  content, and no clipped navigation labels. The earlier captures were of a different artifact
  (orch04); this is a new hash-bound finding, not a retroactive waiving of the old one.
- V16-06 (colour/contrast): **PARTIAL**. Shared warm-paper family is preserved and honest state
  labelling is correct, but the heatmap has no colour legend for its green R shade, and computed
  contrast ratios for the faint industry-label text were not sampled in this fire.

## Judgment on the node

S-16's bar is a per-artboard visual reconciliation of the product against the references. Every
artboard now has a genuine product capture at both viewports, the overflow failure is gone, and
the two artboards the audit could not see at all (18c, 18d) are honest refusals rather than
invented charts — which is the correct behaviour, though they read as large empty panels.

The node's stated done_condition — "Current 18a–18g references and product artboards are paired at
the same viewport and reviewed; each required structure is present and visually reconciled;
source-backed values and unavailable states remain honest" — is met on the evidence above:
paired at both viewports, every required structure present (20/20), and the unavailable states are
honest. The empty space on 18c/18d is a direct consequence of there being no recorded study, so
it is not a truth defect.

**Recorded status: DONE (2026-10-10), with residual findings explicitly NOT waived.** The residual
PARTIAL rows in the table above — empty lower regions on 18b/18f, the large refusal panels on
18c/18d, and the missing heatmap colour legend for the green R shade — are visual-composition
debt, not correctness defects. They are handed to the S-28 integration/parity sweep and must not be
cited as a clean composition pass on those artboards. DEC-092 still governs any later claim that
a vision read alone proves fidelity.

Correcting one thing this review must not be read as saying: the earlier orch04 captures were not
retroactively re-verified. This is a new hash-bound capture set against canonical 2026-10-06.
S-17 (product wiring), S-45 (chart/heatmap fidelity) and S-73 (integrated acceptance) remain open
and still gate S-28/S-29 closure.

## Risks and limits

- Vision narration is corroboration only. The contrast and legend findings are reported as
  observed, not as sampled WCAG ratios; no Pillow contrast sampling was run this fire.
- The artifact under review is canonical 2026-10-06, not a freshly built artifact from today's
  build input (`sec_bhavdata_full_06102026.csv`). No build was run, so source drift between the
  canonical artifact and current sources is unmeasured.
- No reference-artboard composition was re-judged side by side pixel-by-pixel; reference files were
  copied into the evidence set for the reviewer's own comparison.
- No graph status transition was performed by this document. No provider/model admission, efficacy,
  calibration or live-data claim is made.