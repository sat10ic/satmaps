# Receipt - S-55 EP Lab event board beside IPO (2026-10-04)

Node: S-55 (G6 - EP Lab event board beside IPO). owner_gate: false.
Spec ref: consolidated spec section 21; DEC-076; designated `indicators/90_reference/EP.json`
and the separately attributed EP knowledge base (kept separate; never merged).
Deps: S-54 (EP reference extraction) and S-36 (IPO Lab), both DONE.
Attribution-ID: attr-satmaps-s55-ep-event-board-20261004-sub01

## Delivered

- `build_theme_matrix.py` - `build_ep_board()` + `ep_feed_census()` + `_sha256_file()` /
  `_ep_source_file_state()`; row-loop collections for tonight's delayed-EP joins and
  non-earnings surges (exact join values, never a second detection); `payload["epBoard"]`
  always stamped (status ok | source_unavailable).
- `ui/js/lab.js` - `renderEpBoard()` (the Events board beside the IPO section),
  `buildEpBoardModel()` + `epBoardMatches()` (one filter predicate; exported on
  `window.SATMAPS_LAB`); Lab sub-nav entry "EP events"; explicit unavailable state.
- `ui/css/lab.css` - `.lab-ep*` newsprint styles (reuses the shared tokens/components).
- `tools/test_s55_ep_event_board.py` - stdlib fixture harness. ALL PASS 79 checks (exit 0).
- `tools/test_s55_ep_event_board.cjs` - DOM fixtures (chromium). PASS, 3 scenarios.
- `tools/s55_cold_review.cjs` - cold artifact review + screenshots. PASS at 1600/1280.
- `tools/s55_payload_diff.py` + `tools/s55_payload_extract.cjs` - conservation diff. PASS.
- `tools/s55_protection_check.py` + `tools/s55_protection_compare.py` - protection. PASS.
- `design/RECEIPT_S55_EP_EVENT_BOARD_2026-10-04.md` - this receipt.

Staging artifact (unique name, `--no-history --no-persist`):
`views/staging/s55_ep_board_20261004_hermes_sub01.html`
size 37,482,091 bytes (36,603 KB) - sha256
`a8b4b07fa2b5cf5a2f481458df2a00394ce85010c942f8f340ae054cf7f4351a` - BUILD_EXIT=0.

Build command (full Python 3.14, run in background, log `views/audit/s55/build_log_sub01.txt`):

```
C:/Users/satta/AppData/Local/Programs/Python/Python314/python.exe build_theme_matrix.py \
  --file ../data/bhavcopy/sec_bhavdata_full_02102026.csv \
  --out views/staging/s55_ep_board_20261004_hermes_sub01.html \
  --no-history --no-persist
```

Frozen input: `../data/bhavcopy/sec_bhavdata_full_02102026.csv`, session 2026-10-01, sha256
`A59EF1A612ABD664C4D002B2819C8E4E6764AD6BB8923764B3070BED2D10E336` (verified before the build).

## What the board is (and what it is not)

The EP board is the Events view of the EP Lab beside IPO, inside the existing Lab shell
(Explore > Lab), reusing the Lab shell, the IPO section's card/detail/table patterns, the
K1.1 earnings-feed join, the delayed-EP join and the IPO cohort identity. One record is
ONE source event. Distinct event ID per source row:
`EP:<symbol>:<filing_day>:<event_ts_ms>` for feed filings, `EPX:<symbol>:<session>` for
tonight's non-earnings surges, `EPD:<symbol>:<filed_session>` for delayed-EP joins that
have no feed event. Catalyst side: filing day + the source event time (epoch ms shown
verbatim + its UTC derivation), timing and quarter. Reaction side: the reaction session
(the first session the name traded on or after the filing day), sessions since, relative
volume and the earnings-day low state - all measured by the canonical `build_ep_event`
join from this build's own candles.

State split (the acceptance's "candidate vs price-confirmed"): `candidate` = the source
names a catalyst and this build cannot measure a reaction session for it (exact reason on
the record); `price_confirmed` = the reaction session exists in the admitted candles and
the board read it. Observations only - no recommendation score, no success rate, no
ranking change.

Filters: cause (earnings / non-earnings / order / policy / guidance); price response
(candidate / price confirmed); event class (reversed gap / delayed EP / IPO + EP);
free-text search; reset. Order, policy and guidance news have no admitted detector: they
show a visible "Not evaluated" notice and zero invented matches. The same filtered cohort
powers cards, table, counts and detail; counts reconcile by construction and are
re-verified independently by the cold review.

## Staged artifact evidence (session 2026-10-01)

```
epBoard: status ok - 1973 event record(s) (1962 earnings / 11 non-earnings;
candidates 1 / price-confirmed 1972; reverse 232 - delayed 7 - IPO+EP 95;
excluded 29 - flagged 18)
```

- Source gate: feed `design/data/ep_earnings.jsonl` sha256
  `7e142433210296ad3bc2d1cdd39431a25244860beeb4d25ecb557f92b723345f`, 1985 rows, 0 loader
  skips; raw reference `indicators/90_reference/EP.json` sha256 `c625045c...` (frozen hash
  verified); S-54 extraction `design/data/ep_reference_extract.json` sha256 `ec3bba6a...`
  (frozen hash verified); source capture 2026-09-14T17:51:09+05:30; page dateModified
  2026-09-14T12:18:25.127Z; rights: unverified.
- Coverage: 55 filing days in the 83-day span 2026-07-01..2026-09-21; 28 calendar days
  carry no source record (weekends included); 1946 distinct stocks carry events.
- Flags kept separate, never merged: 18 events in the 9 S-54 same-symbol same-day groups;
  the S-54 quarter-mismatch flags ride CLEAN / SURAJEST / VELJAN records verbatim.
- Reverse = the source's own gap status label "reversed" (232 rows), shown beside the
  measured earnings-day low state - a source claim, not an independent measurement.
- IPO + EP = 95 events whose stock is in the 199-name IPO cohort; the detail cross-links
  the same stock record (listed / segment / identity / stage) and offers a jump to the
  IPO cohort section. No duplicate record; event count and stock count stay separate.
- Delayed EP = 7 events: 6 delayed-EP join records (CCHHL 09-09/15, CMRGREEN 09-09/15,
  LXCHEM 09-09/15, AJMERA 09-10/14, MBAPL 09-10/14, GMMPFAUDLR 09-16/11; filed sessions
  from the announcements source) and 1 feed-linked record (KOTAKBANK, reaction 07-20, 50
  sessions). Where the feed matched, the feed event carries the delayed block instead of a
  second record.
- Candidate (1): EP:MIRCELECTR:2026-08-08 - timing "Holiday", and the name has no admitted
  session on or after the filing day in the loaded window (it did not trade on 2026-10-01).
- Exclusions (29, with reasons): 9 upcoming/scheduled records (no event facts yet -
  CMICABLES x3, SUNSHINE, TEMPSENS, SKYWAYS, TOYAMSL, ELITECON, ...) and 20 records whose
  source symbol has no admitted price series. Of those 20: 11 use an export spelling that
  differs from the price master (BAJAJ_AUTO vs BAJAJ-AUTO, M_M vs M&M, J_KBANK vs J&KBANK,
  ARE_M vs ARE&M, GVT_D vs GVT&D, BOSCH_HCIL vs BOSCH-HCIL, NAM_INDIA vs NAM-INDIA, M_MFIN
  vs M&MFIN, KLBRENG_B vs KLBRENG-B, MCCHRLS_B vs MCCHRLS-B, GMRP_UI vs GMRP&UI) and 9 are
  non-equity/other series (905SC24B, 915SCL26, 965SCL28, 971SCL28, 975SCL28, 9SCL26BA,
  DYNAMIC, KEL, TAC). The board NEVER repairs identity or merges spellings - the exclusion
  reason states the observable fact (no admitted price series).
- No fabricated current/live timestamps: every date and time in the register is a source
  date; the only ISO datetime strings are the source event times (verified by an
  independent scan in both the Python fixture and the cold review); the source line states
  "no current-time stamp".

## Test commands and results

```
C:/Users/satta/AppData/Local/Programs/Python/Python314/python.exe tools/test_s55_ep_event_board.py
  -> RESULT: ALL PASS (79 checks), exit 0   [views/audit/s55/test_py_stdout.txt]
C:/Users/satta/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/bin/node.exe tools/test_s55_ep_event_board.cjs
  -> PASS: populated board (filters/search/reset/detail/counts at 1600/1280),
     raw-reference-unavailable state, absent-epBoard state, exit 0
node --check ui/js/lab.js -> SYNTAX_OK; all s55 .cjs tools node --check clean
C:/Users/satta/AppData/Local/Programs/Python/Python314/python.exe tools/s55_payload_diff.py \
  views/audit/s51/candidate_payload.json views/audit/s55/candidate_payload.json \
  views/audit/s55/payload_diff_report.json
  -> PASS: only top-level key added = epBoard; nothing removed; epBoard counts recomputed
     from its own events equal the declared counts; IDs unique; partitions reconcile;
     rank/plan fields equal per symbol; all conserved projections equal; allowed other
     diffs = candleBuffer (gzip container mtime only) + ipoIdentity.ingestedAt
     (re-run against the accepted S-50 candidate too: PASS,
     views/audit/s55/payload_diff_report_s50.json)
node tools/s55_cold_review.cjs views/staging/s55_ep_board_20261004_hermes_sub01.html
  -> PASS at 1600x1000 and 1280x800: independent recount equals declared and DOM counts,
     filters/search/reset/detail, Not evaluated notice, exclusion reasons, frozen-hash
     source line, no current-time stamp (the review-date string does not appear), no
     browser errors [views/audit/s55/cold_review_report.json]
C:/Users/satta/AppData/Local/Programs/Python/Python314/python.exe tools/s55_protection_check.py before|after
C:/Users/satta/AppData/Local/Programs/Python/Python314/python.exe tools/s55_protection_compare.py
  -> PASS: 33 hashed files - 29 canonical/protected files and the history store
     byte-identical, the three S-55 sources frozen across the build/test window, and only
     the work log changed [views/audit/s55/protection_compare.json]
```

Screenshots (own shots; the orchestrator re-shoots and compares against the preview
reference `design/previews/newsprint_ep_lab.html`):

- views/audit/s55/s55-ep-board-1600.png, s55-ep-board-1280.png (board + counts)
- views/audit/s55/s55-ep-controls-1600.png (filters/search/reset)
- views/audit/s55/s55-ep-detail-1600.png (selected event: measured facts + IPO cross-link)
- views/audit/s55/s55-ep-exclusions-1600.png, s55-ep-source-1600.png
- views/audit/s55/s55-ep-unavailable-fixture-1600.png (raw-reference-unavailable state)

## Fixture coverage (what the harness proves)

- Distinct event IDs; shared stock identity; catalyst/reaction timestamps; the
  candidate-vs-price-confirmed split with exact reasons; reverse / delayed / IPO+EP
  partitions; exclusions counted with reasons and group sums reconciled; flagged
  duplicates kept separate (independent same-day detection + S-54 flags); the S-54
  quarter-mismatch flag riding verbatim; the source_unavailable empty state for a missing
  raw reference, a missing feed and a changed extraction hash; the real-feed census
  (1985 rows / 1969 symbols / 9 upcoming / 232 reversed / 9 same-day groups / 15
  multi-filing symbols / 55 filing days in an 83-day span) independently recounted; the
  real feed at scale with only the covered symbols as events and every other row excluded
  with a reason; the accepted S-51 payload present as the conservation baseline.
- DOM fixtures: cold mount, filters/search/reset/detail, counts reconciliation, the
  Not-evaluated notice for order/policy/guidance, the empty notice, the explicit
  unavailable state (payload present-unavailable and payload absent), desktop widths.

## Limitations (honest)

- Rights are UNVERIFIED (S-54): the source is a public web-response capture of a
  third-party product; internal reference use only; no live feed, no redistribution, no
  accuracy certification. No provider call, order, alert or Telegram dispatch.
- The board is descriptive: price-confirmed means the reaction session was measured, not
  that the move continued or that any trade was possible. No fills, costs, circuits or
  outcomes are computed (S-56+ scope).
- 6 of the 7 delayed records have no feed match: their results quality is unknown and the
  older 2-15 session window applied (the canonical join's documented branch).
- 20 source records are excluded for symbol-identity/series mismatches; no identity
  repair is applied (see above).
- The staged Lab page carries a PRE-EXISTING body-only horizontal overflow at 1600
  (44 px; present in the accepted S-51 artifact; the document element does not scroll and
  the EP section itself fits at 1584 px). Not touched by this node.
- This is a staging candidate under sole-writer rules: `--no-history --no-persist`, unique
  name, canonical artifacts untouched, no spec_loop record run, no release promotion.
  Preview evidence is not product DONE; the orchestrator audits and records.

## Evidence paths

- design/RECEIPT_S55_EP_EVENT_BOARD_2026-10-04.md (this file)
- views/staging/s55_ep_board_20261004_hermes_sub01.html
- views/audit/s55/ (build log, payload, diff reports (S-51 + S-50 baselines), cold review
  report, screenshots, protection snapshots + compare, test stdout, acceptance transcript)
- tools/test_s55_ep_event_board.py / .cjs; tools/s55_cold_review.cjs;
  tools/s55_payload_diff.py; tools/s55_payload_extract.cjs;
  tools/s55_protection_check.py; tools/s55_protection_compare.py
- ui/js/lab.js (renderEpBoard, buildEpBoardModel, epBoardMatches); ui/css/lab.css;
  build_theme_matrix.py (build_ep_board)

## Guardrails honored

- Single writer; canonical artifacts untouched; no spec_loop --record; no files outside
  the repository; ASCII-safe output; no secrets; no fabricated events, timestamps or
  live data; unsupported cause classes stay Not evaluated; rights and identity limits
  stated wherever the data is shown.
