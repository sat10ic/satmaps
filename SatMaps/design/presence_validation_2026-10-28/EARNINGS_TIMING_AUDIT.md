# Earnings meeting-date timing audit

**Scope:** Read-only review of the existing `BOARD_MEETING` feed and date-handling path. No results/earnings outcomes were used to infer meeting dates; no feed rebuild or production change was made.

## Source semantics and downstream use

`tools/feeds/announcements.py:4-11` documents the NSE board-meeting fields as `bm_date` (meeting date) and `bm_timestamp` (intimation broadcast). `parse_board_meetings` parses `bm_date` into output `meeting_date` and parses `bm_timestamp` into `date`/`ts` (`tools/feeds/announcements.py:97-118`). When duplicate purposes exist for a symbol/date, the more specific purpose row can replace the subject while the first intimation time is retained (`:107-118`). This mapping is consistent with ordinary rows in cached raw API responses; however, I found no cached raw API response for the suspect January 2026 SWARAJENG record, so the upstream value for that exact row is unverified.

`web/tools/in_play.py:165-180` filters results meetings by `ts < cutoff`, then maps `meeting_date` to upcoming exchange sessions. It does not validate the schedule date against subject text or reject meeting dates earlier than their intimation. Thus a bad date can affect historical event-window eligibility even though publication timing is cutoff-gated.

## Quantified inconsistencies

I read 9,527 `BOARD_MEETING` rows from `design/data/feeds/announcements.jsonl`. A conservative, literal-text screen for a uniquely stated schedule in the form “will be held … on D Month YYYY” identified 33 rows; 1 disagreed with `meeting_date` (1/33 = 3.0% of this narrow, parseable subset, not 3.0% of all meetings).

The mismatch is SWARAJENG: feed `date` and `meeting_date` are both `2026-01-01`; `ts` is `2026-01-01T16:55:41`; subject says meeting “will be held on 15th January, 2026”; attachment filename ends `Intimation15012026.pdf`. The attached filename supports the subject's Jan 15 date, but I did not download or inspect the attachment or find the exact API row in the local raw cache. So the feed's schedule value conflicts with two text cues, while the exact raw NSE `bm_date` remains unverified.

Another 6/9,527 rows have `meeting_date < date` (schedule precedes intimation): AVROIND (Jan 25 vs Mar 21, 2026), RUBFILA (Feb 26 vs May 19), HERANBA (Apr 21 vs Apr 22), DSKULKARNI (Jun 7 vs Jul 2), TEMBO (Jul 7 vs Aug 4), NAVKARCORP (Sep 23 vs Oct 15). These are not automatically proven erroneous—feed backfill, postponement/correction, or exchange semantics could explain them—but cannot serve as prospective schedule evidence without record-level review. DSKULKARNI and others have subject dates matching their stored `meeting_date`, yet both precede intimation, so text agreement alone does not restore prospective availability.

The earlier broad subject regex produced 13 mismatches among 171 matches because it also matched unrelated dates in dense announcement prose; that denominator is not a defensible prevalence estimate. The stricter screen above is deliberately narrow and does not measure all meeting-date errors. No inference is made for the remaining rows.

## Research handling

For a historical prospective event study, a meeting qualifies only when its contemporaneously available intimation is before the decision cutoff and its schedule date is independently supported as of that cutoff. Quarantine the six schedule-before-intimation rows and the SWARAJENG mismatch from primary eligibility pending record-level confirmation. Keep other rows eligible only under the preregistered timestamp/cutoff and feed-coverage rules; do not discard the entire calendar. A later result announcement is not evidence that the corresponding schedule was knowable before the event. Any reconciliation should retain both the raw schedule field and source subject/attachment with an explicit conflict flag; do not silently overwrite `meeting_date` from text.

## Reproducibility and limitations

Counts were independently produced by a local Python scan of the JSONL (9,527 kind-filtered records) and a restrictive regex for explicit “will be held … on D Month YYYY” subject text; no network requests or outcome files were accessed. Source line references above are the implementation inspected. This is a bounded anomaly audit, not a full validation of every NSE row, and the local raw API cache lacked the exact suspect record.
