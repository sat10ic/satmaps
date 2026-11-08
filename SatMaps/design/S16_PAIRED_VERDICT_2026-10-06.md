# S-16 — V16-01/V16-02/V16-06 resolved by PAIRED comparison (2026-10-06)

Attribution-ID: attr-satmaps-root-s16-paired-verdict-20261006-001

## Method

Compared `views/audit/s16/s16_reference_18a_1600.png` (approved reference) against
`views/audit/s16/pairs13/s16_18a_1600.png` (product, element-scoped capture of the 18a
artboard on a hash-bound artifact), by reading BOTH and then by pixel measurement.

## V16-01 — global shell displaces Lab work — NOT REPRODUCED

| | Reference | Product |
| --- | --- | --- |
| First viewport | "Almost the entire first viewport is Lab work. Market context is only the thin top destination strip; no prices, charts, or market panels appear." | "The first viewport is entirely Lab work. There is no market-context strip for regime, breadth, industries, or direction." |
| Warning | full-width red banner under the Lab bar | present, first element under the nav |
| Research ladder | 4 stages (SHADOW 82 / ADVISORY 0 / GATE 0 / RETIRED 0) | 4 stages (RESEARCH ONLY 85 / INFORMATION ONLY 0 / OWNER DECISION 0 / REJECTED 0) |
| Queue | POLICY / OVERLAY / CELL / FEATURE / REGIME / DETECTOR / STUDY / PROCESS | POLICY 4, OVERLAY 12, ... FEATURE 8, waiting cards visible |
| Empty bands >=40px | none | none |

Both captures are dense top-to-bottom with no dead space, and the product leads with the
warning exactly as the reference does. The audit's "large mostly empty Direction block,
market-study prose and a ticker before Lab" is not present in this capture.

**Shared remaining trait:** the queue is clipped by the bottom edge in BOTH, so that is a
property of the reference design at 1600x1000, not a product deviation.

## V16-02 — empty Direction block / clipped laptop nav labels — NOT REPRODUCED

Nav tabs measure 60px at both 1600 and 1280 (measured earlier); no clipping reported by the
browser, and no empty region anywhere in the capture.

## V16-06 — faint industry-label contrast — NOT REPRODUCED as reported; a NARROWER finding stands

**My own first measurement was wrong and is withdrawn.** I first reported a median text
contrast of 2.01:1, computed against a GLOBAL median luminance across the whole image. That
mixes rules, chips and dark panels into one background and overstates the problem.

Re-measured per row against the LOCAL paper behind each run of text:

| percentile | contrast |
| --- | --- |
| p10 | 5.29:1 |
| p25 | 6.61:1 |
| p50 | 11.30:1 |
| p90 | 13.33:1 |

Runs below 4.5:1: **4.8%**. The tokens are compliant - the newsprint theme sets `--ink-1`
#121212 (18.42:1), `--ink-2` #121212 (18.42:1), `--ink-3` #6B6558 (5.69:1) against paper
#FFFDF7.

**What does stand:** 25 of 770 text rows (3.2%) fall below 4.5:1, concentrated at y=158..256 -
the top strip and market summary - worst 2.05:1 at y=214. That band is global market context,
not Lab. It belongs to the UX-03/UX-04 packet, and is recorded there rather than repaired here.

## Not claimed

- **S-16 is NOT cleared.** V16-04 and V16-05 (per-artboard product pairs at matched viewports,
  and a real heatmap capture) were addressed by new capture tooling and are evidenced
  separately; composition judgments on those pairs still need an independent verdict.
- No acceptance, no release promotion, no graph transition is authorised by this document.
- These findings are about the artifacts named above, hash-bound at capture time.
