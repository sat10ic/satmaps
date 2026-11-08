# Visual standard (owner, 8 Nov 18:45: "what about the info clutter and low quality/quantity of data viz") — binding

Diagnosis (orchestrator): the overhaul replaced visuals with sentences. The coherence round then added explainer paragraphs. Result: fewer, poorer pictures and more text than the screens had before. The owner's standing rules say the opposite: advanced visuals, every analytic gets a picture and motion, words-vs-normal not numbers, low load but not plain. This standard governs every remaining brief and a visual pass on the six rebuilt screens.

## Text budget per screen (hard limits, checked by the checker)
- One hero sentence (≤ 18 words). One action line (≤ 10 words).
- One explainer line per screen (≤ 1 line, ≤ 3 terms). Panel captions ≤ 10 words. No paragraph on any face.
- Per row/card: name + one label phrase (≤ 6 words) + the visual + numbers only where the numbers are the action (buy at / wrong below).
- Everything else: hover or drawer. The checker gains `textDensity`: words outside hovers/drawers per 1600×1000 face ≤ 180 on TONIGHT/MARKET/COMMAND/FLOW/IPO/SETUPS; it reports the count every round.

## Visual budget per screen (minimums)
Every panel on a face has a visual that carries the meaning; a sentence may sit under it, never instead of it. Minimum visuals on the face: hero visual + one per panel. Chart form by question (dataviz skill): "which of these N" → small multiples; "who is highest" → ranked bars; "unusual vs normal" → band strip with the dot and the own-normal band; "how is it changing" → river/line/sparkline with the usual band; "how many of each" → waffle/stacked bar; "distribution" → dot strip or ridgeline; "two things at once" → scatter with named quadrants. Motion: a 60-session "play" where a time series exists (the seismograph already does this); hover reveals the number and the window; nothing animates without a reason.

## Required additions (visual pass A+, after the current rounds)
| screen | add on the face (data exists) |
|---|---|
| TONIGHT | lane rows: a 20-trade outcome dot strip per lane (wins ink, losses rust, pending hollow) from the lane ledger; breadth strip keeps; phase ticks keep |
| MARKET | the nine gauges back on the face as nine mini band-strips in one row (word + dot on its own-year band), not a drawer; "how stocks are behaving" as three band-strips (herd, jumpiness, stop reliability) reading data layer 2; mood-duration as a three-dot decay strip; keep the river as hero |
| COMMAND | ranked bars keep; add a tiny today-move bar per row and the cluster list as a stacked bar of signs by industry; dipped table keeps sparkline + ruler |
| FLOW | treemap keeps; rail names get a tightness ruler (0–100 with the 10/15/25 bands) and a strength tick; small industries folded |
| IPO | small multiples keep; the stacked bar keeps; the what-to-do table gets a distance-to-buy-point bar per row |
| SETUPS | funnel keeps; desk strip rows carry the report-card bar; put back ONE study visual on the face: the last-169-triggers R-multiple dot strip (wins/losses in R, median marked) under the desk, as the edge picture; the four scatters and the heat matrix stay drawers |
| TODAY (brief) | emerging cards keep their 10-session strips; top rows keep the 20-session cells and the share bar; add a theme "river" for the top 6 (money-weighted daily moves, 20 sessions) as the hero visual |
| MAP (brief) | treemap hero keeps; the rail's rank-slope dumbbell keeps; add a sector small-multiples strip (6 sectors × 20-session breadth) |
| RADAR (brief) | seismograph with play keeps as hero; lifecycle rank strips keep; group detail gets its five excess-return bars on the face |
| EP (brief) | dot waffle keeps as hero; the jumpers list keeps the hold bars; the study table becomes a small-multiples grid of horizon curves (D1…D60 by shape), not a number table |
| LAB (brief) | race chart, two-sided rule bars, 2×2 grid as specified |

## Clutter removals (now)
- Explainer paragraphs → one line (addendum item 6). Repeated per-row phrases → header once. Unlabelled tiny tiles → folded. Duplicate mood/trend words → one. Captions that restate the title → removed.

## Gate
The orchestrator's three-second read plus two counts from the checker: `textDensity` under the budget and `visualsOnFace` at or above the minimum, both printed in the report. A round that lowers `visualsOnFace` versus the previous accepted capture is rejected.


## Amendment 8 Nov 21:10 (owner: "what's the point of a dashboard if you're turning them into excel sheets?")

**No grid of words, ever.** A block whose data is missing or below the minimum count shows one quiet grey line ("No ledger by mood yet · built when the nightly conditions trades by state") and takes no more height; it never renders a table of "not computed yet" / "Not enough proof yet" cells. A matrix or table appears on a desk or tool screen only when at least half its cells carry a drawable value; otherwise the drawable rows become bars or dots and the rest collapse into the one line. Full tables live in LAB and in "Read all values" drawers only. The comps of 8 Nov round 3 (desk block 2, lane_matrix_v2) violated this; desk round 4 is the corrected form (bars with whiskers, swarm with ranked list).

## Amendment 8 Nov 19:50 (orchestrator, on the owner's delegated sign-off)

**Data labels inside a chart do not count toward the 180-word face budget.** Treemap tile names and values, axis ticks, bar end-labels and legend keys are part of the visual, not prose. Everything else on the face (headlines, captions, rail text, table cells, chips) counts. Reason: MAP r5 reads 526 words on the face of which 130 are tile labels; the rule was written for sentences. Checker `textDensity` (pending) excludes `[data-chart-label]` / svg text nodes.
