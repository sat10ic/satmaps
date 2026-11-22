# COMBO_FORWARD_LANE: amendment to the read, written before any forward evening exists (22 Nov 2026)

This changes one thing in `design/COMBO_FORWARD_LANE_PREREG_2026-11-22.md` (md5 aceba3bd6225b4bd2241e2547a433ab3, left as written): how the 90% range of the read is drawn. The frozen rule, the model, the two lists, the entry, the outcome, the 283 evenings and the one early stop at 142 are unchanged. It is written on 22 Nov 2026 with the ledger at "not started" (0 rows; the first forward evening is the first session after 22 Nov 2026), so no forward result has been seen.

## Why

The registration draws the range by a bootstrap that treats each evening as independent of the others. They are not. On edge hunt O2's own 299 test evenings (each three sessions apart), the evening's difference (model runners of 20 minus plain-list runners of 20; refitted per year, per-year figures equal to O2's) is correlated with the next evening's at 0.73, with the one ten evenings later at 0.23 and twenty evenings later at 0.08. The picks overlap from night to night and each outcome is a 60-session window, so neighbouring evenings share most of their result.

What that does to O2's own figure (lead 2.76 runners in 100):

| How the range is drawn | 90% range | standard error |
|---|---|---|
| evenings independent (as O2 reported: 1.0 to 4.55) | 1.02 to 4.57 | 1.07 |
| blocks of 10 neighbouring evenings | -1.27 to 7.21 | 2.59 |
| blocks of 20 neighbouring evenings | -1.36 to 8.41 | 2.97 |
| blocks of 40 neighbouring evenings | -2.07 to 9.23 | 3.47 |

(4,000 draws each, seed 20261122, from the per-evening counts of the refit.) So O2's lead over the slow list is not clear of zero once the overlap is respected, and the "283 evenings for an 80% chance" in the registration rested on the independent figure.

## The read, as amended

- **Range**: a moving-block bootstrap over the counted forward evenings in date order: blocks of **20 consecutive evenings**, starts drawn uniformly, blocks joined and cut to the number of counted evenings; each evening carries all its entries; 2,000 draws; seed 20261122; 5th to 95th percentile of (MODEL_20 runners in 100 entered rows minus PLAIN_20's).
- **Verdicts, the 283 evenings and the early stop at 142**: as registered, read on this range.

## What this lane can and cannot show, stated now

- With the block figure above (standard error 2.97 on O2's evenings), the chance of a range clear above zero at 283 evenings when the true lead is 2.76 is about 24 in 100, not 80: 1 - Phi(1.645 - 2.76 / 2.97). Forward evenings are every session, not every third, so 283 of them cover a third of the calendar time of O2's 299 and the real chance is likely lower.
- A lead would need to be about 7.4 runners in 100 (2.487 x 2.97) for an 80% chance of a clear read on that spread.
- So the lane is first a live, never-altered record of what the model's 20 and the plain 20 did; a "not shown" at 283 evenings will mean "this lane could not tell", not "no lead". Only a large gap either way will read clearly.
- 20 was chosen from the table above before any forward evening: the correlation has fallen to 0.08 by twenty evenings on O2's spacing. Forward evenings are closer together, so 20 may still be short; that is a stated limit, not something to tune later.
