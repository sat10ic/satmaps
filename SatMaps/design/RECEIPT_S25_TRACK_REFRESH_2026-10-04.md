# RECEIPT - S-25 G6 "track-record refresh: score prior calls, embed fresh"

Attribution-ID: attr-satmaps-s25-track-refresh-20261004-sub01
Node: S-25 (design/build_graph_spec_v1.json) - "G6 - track-record refresh (score
prior calls, embed fresh)". Spec ref: spec sec.7; nightly README order
(run_nightly.ps1 steps 4-7). Handoff: HANDOFF_CODING_AGENT_2026-10-04.md "S25 -
repair record provenance and refresh", items 1-4.
Status: delivered (orchestrator audits screenshots vs previews, then records).
Date: 2026-10-04. Lane: single BUILD lane (LANE-1); the concurrent S-23 engine
lane owns no product build.

## 1. What was executed (the documented nightly sequence, staging outputs)

1. Frozen input verified BEFORE and AFTER: ../data/bhavcopy/sec_bhavdata_full_
   02102026.csv sha256 A59EF1A612ABD664C4D002B2819C8E4E6764AD6BB8923764B3070BED2D
  10E336 (session 2026-10-01; the file's own DATE1 is 01-Oct-2026).
2. Scoring step ("score previous calls where a prior artifact exists"): the
   documented nightly step for session 2026-10-01 has prev_session 2026-09-30;
   market_map_2026-09-30.html does NOT exist, so the step SKIPS (recorded, not
   hidden; fixture check). No line was appended to design/data/call_scores.jsonl
   (sha 56AE8B9CEBCFEE1B... unchanged). The full call-scorecard census is
   disclosed in section 4. No backfill was performed.
3. Track-record refresh: rebuilt into an ISOLATED audit directory (DEC-061/062
   pattern; the canonical design/data/track_record*.json are ALSO protected by
   the S-53/S-55 lanes' protection checks, so they were not rewritten):
     py tools/build_track_record.py
        --out  views/audit/s25/refresh/track_record.json
        --full-out views/audit/s25/refresh/track_record_full.json
        --pack views/audit/s25/refresh/track_record_gz.json
        --generated-at 2026-10-03T13:29:50Z     (pinned for byte comparison)
   RESULT: the three rebuilt files are BYTE-IDENTICAL to the canonical files:
     track_record.json      AFC0C6699C0C201A8142F39A521EC5B6F186E1099435994E6ED339DA8FC06C1A
     track_record_full.json EE75B8081B7DEE1532C7D45EB780FD8507B05640613451EB0B4EDB5E3151D745
     track_record_gz.json   C80E336C712AC75A8EED0D53475DC4C3027B25D46EA3BBCBEEE646E1524A4DE3
   => the canonical record ALREADY carries the fresh census of the current
   corpus; a fresh rebuild reproduces it byte-for-byte. The "refresh" therefore
   resolves nothing in the record content (proven, not assumed).
4. First staging build (step-4 equivalent; --no-history --no-persist):
     views/staging/s25_track_refresh_first_20261004_hermes_sub01.html
     41,605,592 bytes; sha256 CFEEA060C5A0E139ED0AADB84403F635DFE15BCA09187F1C2653BC1A3E025348
     BUILD_FIRST_EXIT=0 (views/audit/s25/build_first_log.txt)
5. Second staging build (step-7 equivalent, the deliverable; the just-refreshed
   record is what it embeds - byte-identical to canonical, so identical blocks):
     views/staging/s25_track_refresh_20261004_hermes_sub01.html
     41,608,228 bytes; sha256 64791F465F5E9D80BA7CF49A85BAEFA9B9F99FB9CBBAFAC1EBE68F1FCEFA14336
     BUILD_SECOND_EXIT=0 (views/audit/s25/build_second_log.txt)
   Both builds: session 2026-10-01 (2934 traded | 2553 industry-mapped | 348
   ETFs | 33 unclassified). First/second payload parity: trackRecord /
   trackRecordGz / callScore are EQUAL between the two builds (fixture check).

## 2. The refreshed census (what the record carries)

- 137 days = 136 history/snapshots/*.parquet sessions + 2026-09-28
  (publication-only, no parquet). session_end 2026-10-01; oldest 2026-03-09.
- Tiers: published 8 | reconstructed-validated 3 | snapshot 126.
- Entries 113,866 = published 1,659 + reconstructed 798 + snapshot 111,409.
- Packed blob: 2,896 symbols; basis-flagged rows 861, unobserved 0;
  gz_bytes 2,988,772 (budget 1.2 MB OPEN at 2.49x - carried, printed, not
  hidden); decode (b64+gunzip) under the suite's 150 ms gate.
- Published days (v1): [397, 113, 221, 211, 229, 210, 155, 123]; totals 1,659;
  h1=1535, h3=1534; recon days 2026-09-17 (447) / 2026-09-24 (0) / 2026-09-29
  (351), all variant ladder_only (match rate 0.859).
- Gaps disclosed (no published artifact): 2026-09-17, 2026-09-24, 2026-09-29,
  2026-09-30. Zero-entry days: 12 (declared).
- Record end date: NOT advanced (2026-10-01 is the newest traded session; no
  02-Oct session exists - market holiday - and 03/04-Oct are weekend; the next
  session is 05-Oct). Reason recorded here, per the done_condition.

## 3. test_track_record.py 182/193 - explicit drift diagnosis (honest, recorded)

Command: python tools/test_track_record.py -> 182/193 checks passed, exit 1,
11 FAIL lines (views/audit/s25/drift_suite_post_refresh_stdout.txt).
Diagnosis tool: py tools/s25_track_drift_diag.py (exit 0; 11/11 classified;
views/audit/s25/drift_report.json). REFRESH-INVARIANT: the pre-refresh failure
set (captured 18:12, before the isolated rebuild) EQUALS the post-refresh set;
expectedValuesEdited: False. No expected value in tools/test_track_record.py
was edited by this node.

Delta table (cause class | check | expected constant | actual, recomputed from
the artifacts):

 1. stale-census-constant | snapshot_sessions: the 135 parquet sessions |
    n==135, last 2026-09-29 | n=136, 2026-03-09..2026-10-01 (the corpus gained
    2026-10-01.parquet; the drift 135 -> 136)
 2. stale-census-constant | history_dates: all snapshot sessions |
    len==135, available==131 | len=136, available=132
 3. regression-alarm | deliverable: published regression constants unchanged |
    [397,113,221,209], 940, h1=731, h3=397, recon 447 | [397,113,221,211,229,
    210,155,123], 1659, h1=1535, h3=1534, recon [447,0,351]. This check is a
    DELIBERATE loud alarm per its own source comment ("must fail loudly until
    the orchestrator rules on the artifact-swap vs record-drift question"); the
    Sep22 day reads 211 vs the old 209 (TASKS.md: "211 may repair old 209 and
    needs exact reconciliation, not forced rollback"). NOT resolved here.
 4. stale-census-constant | deliverable: 131 days, tiers 4/1/126 | days==131,
    {published:4, recon:1, snapshot:126} | days=137, {8,3,126}
 5. stale-census-constant | history block covers exactly the snapshot sessions
    | (test-era set equality) | sorted=true, tiers valid=true, daySet-stems =
    {2026-09-28} (publication-only day, by design), stems-days = {} - fails
    ONLY on the carried publication-only day vs the stems-only expectation
 6. stale-census-constant | declared counts == rows carried | published
    entries==940 | declared==carried==113866, snapshot 111409==111409; fails
    only on the 940 constant (actual 1659)
 7. stale-census-constant | filter record full-history scope | selected==127,
    limit None | selected=129, limit None
 8. stale-census-constant | pack.deliverable: 131 days, tiers 4/1/126, 112796,
    2896 | 131/{4,1,126}/112796/2896 | 137/{8,3,126}/113866/2896 (symbols MATCH)
 9. stale-census-constant | pack.deliverable: the 5 v1 days' bytes EQUAL |
    exactly 5 v1 days | 11 v1 days (8 published + 3 recon), all byte-equal=True,
    packed-vs-v1 mismatches=0 (equality holds for all; only the count constant
    is stale)
10. measurement-drift | pack.deliverable: basis flag fired | 837 flagged |
    861 flagged, 0 unobserved (the grown corpus measured 24 more flags)
11. stale-census-constant | wiring: embedded blob decodes to the 131-day doc |
    131 days | 137 days; embedded blob == canonical wrapper blob string

CONCLUSION: every failure is the suite's own expected constants (last
reconciled for the 2026-10-02-era corpus: 135 snapshots / 131 days / 4-1-126
tiers), not a defect introduced by this refresh; one check is a deliberate
ruling-pending alarm; one count is a real measurement of the grown corpus.
The exact remaining delta is 182/193 with the 11 items above. This node did NOT
edit the constants; the ruling (reconcile vs keep loud) belongs to the
orchestrator. Root audit A08 constraint honored: "Do not cure by updating
constants alone" - the membership/tier/parity audit below accompanies this.

## 4. Call-scorecard census disclosure (no writes)

design/data/call_scores.jsonl (sha 56AE8B9C... unchanged; 6 lines):
- 4 distinct prev->session pairs: 09-22->09-23, 09-23->09-24, 09-25->09-28,
  10-01->10-02. Three duplicate lines exist for 09-25->09-28 (append-only
  re-runs 20:56:19/20:56:28/20:57:01 on 10-02); the build reads the LAST line.
- The last line (10-01->10-02) was scored against sec_bhavdata_full_02102026.csv,
  which is BYTE-IDENTICAL to the 01-Oct file (sha A59EF1A6...). 02-Oct was a
  market holiday: no bhavcopy anywhere has DATE1 02-Oct-2026 and no
  market_map_2026-10-02.html exists. The fixture REPRODUCES the logged numbers
  exactly from the named inputs (liquid median -0.010634, fill median -0.015342,
  above 13.0031), so its numbers are the 01-Oct session measured on the calls'
  own day - NOT a forward outcome. Disclosed; the row is preserved as-is
  (append-only history, no edits). The artifact's embedded "callScore" line
  inherits this provenance.
- Genuine forward pairs that were NEVER scored (inputs verified present, left
  UNKNOWN - no backfill): 09-16->09-17, 09-18->09-21, 09-21->09-22,
  09-28->09-29. The newest artifact (10-01) has no traded outcome session yet
  (05-Oct is next); nothing new is genuinely scorable today.

## 5. Conservation vs the accepted S-40 payload (only documented additions)

py tools/s25_payload_diff.py views/audit/s25/payload_s40.json
   views/audit/s25/payload_second.json views/audit/s25/payload_diff_report.json
-> verdict PASS. 5 leaf diffs, ALL allowed:
  - candleBuffer (gzip container mtime; decompressed bytes identical);
  - ipoIdentity.ingestedAt / counts.fileAgeDays / dateAgeDays (build-time and
    mtime-derived counters);
  - lab.ledger (3 leaves): the concurrent engine lane (work-log row
    attr-satmaps-s24-seasonality-pit-20261004-sub01; the dispatch brief names
    the engine lane S-23) appended design/lab/ledger.jsonl entries (row-83
    descriptive seasonality panel study; ts 2026-10-04T18:20:14 and 18:22:28;
    mtime 18:22:28) between the S-40 build (17:49) and this build; the lab
    block is rebuilt from that file.
STRICT projections byte-equal: trackRecord, trackRecordGz, callScore, outcomes,
journal, fzZone, themes, themeRanks, returnBenchmarks, regime, rrg. No
added/removed top-level keys; row columns 165=165; rank/plan fields equal per
symbol; numeric leaves outside the documented volatiles equal (2,323,059 ==
2,323,059).

## 6. Embedded-record verification (staging artifact)

- payload.session == 2026-10-01; payload.trackRecord == the canonical v1 file
  (dict equality); payload.trackRecordGz == the canonical wrapper's blob string
  (byte equality, 3,985,032 chars); the embedded blob decodes to the same
  137-day document as the refresh; payload.callScore == the line reconstructed
  from call_scores.jsonl's last line with build_theme_matrix's own formatting;
  outcomes block present, not insufficient.
- Known-day counts: 2026-10-01 = 123 entries (== v1 source_files); 09-29 = 351;
  09-17 = 447; 09-24 = 0 (carried zero-entry day).
- The accepted canonical artifact market_map_2026-10-01.html embeds the same
  trackRecordGz blob (the census is consistent across accepted + staged builds).

## 7. RECORD tab render (make it render the fresh scorecard)

Node tools/test_s25_track_refresh.cjs views/staging/s25_track_refresh_2026
1004_hermes_sub01.html -> 21/21 PASS, exit 0 (views/audit/s25/dom_stdout.txt,
dom_report.json). Cold click on the RECORD nav button; one-shot decode ok
(decodes=1, gunzip 13 ms + parse 32 ms); headline == DATA.callScore.line + the
tier/entry header derived from the decoded document's own fields:
  "Yesterday's plans: -1.06% median vs market -1.45% . breakouts bought at the
   trigger: -1.53% median (13% closed above entry) . Published days: 8 .
   reconstructed days: 3 . saved snapshots: 126 . entries: 113,866"
Freshness line "Data ends on 2026-10-01 . record made 2026-10-03T13:29:50Z";
chips All 137 / Published 8 / Reconstructed 3 / Snapshots 126; 137-day
newest-first day list; 2026-10-01 selected by default with 123 rows; the
2026-09-29 reconstructed day opens with 351 rows; Snapshot chip filters to 126
days; NO stale banner (record end == build session - the fresh state; the
preview artboard's STALE banner is its own stale era, not this build's state);
beeswarm 500 dots + 137-item calendar rail; zero console/page errors; zero
remote requests; no horizontal overflow at 1600x1000 and 1280x800.

## 8. Screenshots (true viewports, views/audit/s25/)

- s25-record-1600-p0.png (1600x1000, RECORD top: headline, chips, calendar,
  beeswarm), s25-record-1600-p1.png (scrolled to the entries table),
  s25-record-1600-day0929.png (reconstructed day 2026-09-29, 351 rows),
  s25-record-1280-p0.png + s25-record-1280-p1.png (1280x800).
- Composition vs design/previews/screens/09_Record.png: masthead + stat strip
  match; the preview's one-line toolbar sentence is replaced in the live shell
  by the accepted explain block ("Track record - This screen lists past calls
  and their results..." + "Answers: how this tool's own past calls have
  actually resolved."); the STALE banner is ABSENT because this record is not
  stale; the beeswarm, day list, aggregate tables and family small multiples
  are present; the preview's KPI row (yesterday's plans median / last-20 win
  rate / 126 snapshots) now rides the headline sentence + beeswarm note
  (accepted language-pass evolution). No composition element of the preview is
  missing; nothing new was invented.
- Vision note: vision passes over these PNGs proved UNRELIABLE on this host
  (three mutually contradictory readings of one file, including a false "dark
  theme" claim refuted by pixel sampling - the files are the light/paper
  palette, same as the accepted S-40 captures). Rendered-state correctness is
  pinned by the DOM probe assertions + pixel sampling, not by vision.

## 9. Protection window (views/audit/s25/protection_*.json)

py tools/s25_protection_check.py before|after + tools/s25_protection_compare.py
-> verdict PASS. 17 must-stable files byte-identical across the window (incl.
build_theme_matrix.py, ui/js/app.js, ui/js/today.js, ui/css/hero.css,
ui/html/shell.html, the frozen csv, the three canonical track_record files,
call_scores.jsonl, market_map_2026-10-01.html, the accepted S-40/S-53 staging
artifacts, the 2026-10-01 snapshot, config/gates.json, the engine-lane tools).
External movers, attributed: design/build_graph_spec_v1.json and
design/MODEL_WORK_LOG.jsonl (loop/lane appends). History store inventory
identical (367 files / 5,230,432,950 bytes / latest mtime 2026-10-03T13:40:43Z).
Pre-refresh cross-check (vs the 18:12 capture): every overlapping file
identical - the isolated refresh and both builds moved no protected state.

## 10. Test commands + results (all run 2026-10-04, full Python 3.14)

- python tools/test_s25_track_refresh.py                  -> 49/49 PASS, exit 0
- node tools/test_s25_track_refresh.cjs <staging>          -> 21/21 PASS, exit 0
- python tools/s25_track_drift_diag.py                     -> exit 0 (11/11
  classified; refresh-invariant; expectedValuesEdited False)
- python tools/s25_payload_diff.py <s40> <second> <report> -> PASS
- python tools/s25_protection_compare.py                   -> PASS
- python tools/test_track_record.py (node test)            -> 182/193, exit 1
  (the recorded delta of section 3; NOT cured by constant edits)

## 11. Limitations / open items (honest)

- The 182/193 delta remains OPEN by design: 9 stale census constants + 1
  deliberate regression alarm + 1 measurement drift. The orchestrator owns the
  ruling; this node neither edited the constants nor hid the failures.
- tools/tracktab_test.cjs also reports 49/52 (3 stale expected strings: header
  line wording and the freshness-line wording moved in the shipped renderer
  after the harness was written). Observed and recorded; NOT touched (out of
  scope; same no-force-a-pass discipline).
- The canonical track-record files were NOT rewritten (byte-parity proven
  instead; they are protected by the S-53/S-55 checks). If the orchestrator
  wants the canonical generated_at stamp advanced, the exact commands are:
  py tools/build_track_record.py --out design/data/track_record.json
     --full-out design/data/track_record_full.json --pack design/data/track_record_gz.json
  (content will be identical modulo generated_at; re-run the S-53/S-55
  protection baselines afterwards if taken literally).
- The callScore line's same-session provenance (section 4) is disclosed, not
  corrected: there is no honest forward outcome to score yet.
- gz size budget OPEN (2.49x) - carried from the prior accepted state.
- The reconstructed-validated tier labels (DEC-067 / audit A08) are carried
  verbatim from the accepted artifacts; this refresh neither re-certifies nor
  relabels them (provenance repair is not claimed here).
- No spec_loop --record was run; the orchestrator records. No secrets.

## 12. Reversal path

Delete views/staging/s25_track_refresh_first_20261004_hermes_sub01.html,
views/staging/s25_track_refresh_20261004_hermes_sub01.html, views/audit/s25/,
tools/s25_protection_check.py, tools/s25_protection_compare.py,
tools/s25_track_drift_diag.py, tools/test_s25_track_refresh.py,
tools/test_s25_track_refresh.cjs, tools/s25_payload_extract.cjs,
tools/s25_payload_diff.py, this receipt and this node's MODEL_WORK_LOG row.
No canonical artifact, product source, engine file, config or dataset was
modified by this node; nothing else needs reverting.
