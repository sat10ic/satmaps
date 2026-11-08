# Receipt - S-54 EP reference extraction and source admission (2026-10-04)

Node: S-54 (G6 - EP reference extraction and source admission). owner_gate: false.
Spec ref: consolidated spec section 21; DEC-076; designated `indicators/90_reference/EP.json` and the
separately attributed Downloads EP knowledge base.

## Delivered

- `tools/ep_reference_extract.py` - stdlib-only, deterministic extraction tool. Verifies the
  frozen raw hash and size before any parse; walks the RSC flight-stream rows; locates the single
  records array; validates, dedupes and flags; fails closed on truncation; emits the extraction.
  sha256 `e481eece80c4e22a47990e4367719c2afaec97cbd971a40ca258315bad4e7e51`.
- `design/data/ep_reference_extract.json` - the ONE provenance-preserving extraction
  (schema/row/source/time/coverage/rights/limits). 1985 records, 81-field schema.
  sha256 `ec3bba6a407ad1c7eea216979b6960c9b95ffc3e6067e1a9e41a5252dd197a98`, size 4300818 bytes.
- `tools/test_ep_reference_extract.py` - verification harness. **ALL PASS 18/18** (exit 0).
  sha256 `c68be4f3002105afa02541dbc1211a82cbf2a61dbab8976f5fb239d7ceb06f4f`.
- `design/RECEIPT_S54_EP_REFERENCE_2026-10-04.md` - this receipt.

Run commands: `python tools/ep_reference_extract.py --verify-hash` / `--write` / `--check`;
`python tools/test_ep_reference_extract.py` (Python 3.14, stdlib only).

## Freeze

- `indicators/90_reference/EP.json` - 4291315 bytes, sha256
  `c625045c59c0036a02587523aa9406f742f766c5e2173c80e7e348f7fcc9d15a`. Preserved, never edited.
- `indicators/90_reference/EP.txt` - byte-identical twin, same sha256. Verified by the tool and
  the test; a hash mismatch is a hard fail, not a warning.
- No embedded capture timestamp exists in the file. Page-generated ld+json dateModified is
  2026-09-14T12:18:25.127Z; filesystem mtime 2026-09-14 17:51:53 local (IST).

## Method (what the raw actually is)

The raw file is a web-response capture of the earningspulse.ai earnings calendar: a Next.js RSC
flight-stream text, not a standalone JSON document. Rows were parsed as data only; no embedded
script, redirect or instruction was executed (the inline gtag script and ld+json blocks are
opaque text; only the ld+json dateModified value was read as a timestamp datum).

Deterministic row walk: 29 RSC rows (ids in file order 3..17, 0, 18, 1, 1b, 1c, 19, 1a, 2). Three
T rows carry declared lengths that count logical characters: CRLF counts as 1 and each UTF-8
sequence counts as 1. All three T rows land exactly on the next row boundary, and the walk
consumes the file to EOF - internal consistency holds, no truncation detected.

Records provenance: the single `"results":[` array lives in RSC row `2` (byte span 34696..4291313,
which also parses fully as a 6-element JSON array). The array byte span is 36474..4289389 inside
component `["$","$L1b",null,{...}]` (module id 54742, ref row `1b`). Page state: market IN,
timeRange quarter, allDates 2026-07-01..2026-09-30, selectedDate 2026-09-14, weekOffset -9,
fetchError false.

## Verification (test output summary)

1. raw sha256 frozen + EP.txt twin identical OK
2. raw hash hard-fail path OK
3. independent char-space row walk (test's own walker, tool uses byte space) - 29 rows, order and
   records row `2` match the artifact OK
4. independent records array locate - byte span and 1985 count match; `"symbol":` occurrences in
   raw == record count == 1985 OK
5. whole-array round trip - all 1985 records re-serialized (compact, non-ASCII preserved) are
   byte-equal to the raw slice, 4252915 bytes OK
6. sampled record round trips incl. a non-ASCII record (mojibake preserved) OK
7. row map + truncation state on real raw OK
8. schema freeze: 81 fields, classes reported 1976 x 81 fields / scheduled_upcoming 9 x 55 fields,
   record key unique OK
9. accepted/rejected/duplicate partition: 1985 = 1985 + 0 + 0, partition_ok OK
10. fixture malformed + undated: 9 rejected with reasons, 2 accepted OK
11. fixture exact/key duplicates removed, near-duplicate flagged not merged, sentinel rows not
    over-deduped OK
12. fixture truncated rows/array fail closed - no partial extract OK
13. fixture well-formed mini capture walks OK
14. on-disk artifact byte-equal to a fresh build (deterministic + current) OK
15. coverage reconciliation (counts, dates, distinct symbols, zero-record days) OK
16. time/timezone reconciliation (event_ts range, IST mismatch count) OK
17. flagged groups reconciliation (9 + 1 + 3) OK
18. rights + limits + separation structure OK

## Malformed / duplicate / truncated cases on the real capture

- rejected: 0 rows (no malformed or undated rows present); duplicates removed: 0.
- flagged, never merged: 9 same-symbol-same-day multi-record groups; 1 same-symbol-quarter group
  (CMICABLES, 3 scheduled rows with null quarter across 2026-09-14..16); 3 quarter_label vs
  period_end mismatches (CLEAN, SURAJEST, VELJAN - SURAJEST carries an implausible Q22032 label).
- The extraction rejects malformed/undated/duplicate rows by recorded policy and refuses
  truncated input entirely; the fixtures prove each branch.

## Coverage and time limits (in artifact `limits`)

- Coverage: market IN only; 55 distinct filing days, 2026-07-01..2026-09-21; 37 of 92 window days
  carry zero records (weekends/low-activity days plus the trailing 2026-09-22..2026-09-30
  segment). Completeness vs the live source cannot be certified from a snapshot.
- Time: event_ts is epoch milliseconds UTC-based; 19 of 1976 timestamped rows differ by +1 day in
  IST from filing_day; both fields preserved verbatim. 103 rows carry timing=Holiday. No exchange
  trading-calendar certification.
- Identity: symbol/company_name/exchange are source claims, not verified against an exchange
  master; 37 records carry a null company_name.
- Metrics: source-computed, not independently recomputed; 15 fields are null in every record where
  present (estimates/forecast/opportunity/pct_move/time_slot/brief_quality).
- Encoding: cp1252 double-decode mojibake in 3 concall text fields, preserved verbatim, not
  repaired. 32 summary_uri values are empty strings; 2 attachment_url values use a non-HTTP
  bse:// scheme.

## Rights note

Rights status: unverified. The capture is a public web response of a third-party product; no
license, redistribution right, live-feed right or accuracy certification is established. A usable
public file is not a live-feed or right-to-redistribute certification. The extraction is internal
reference material only; do not republish records or the linked third-party artifacts
(storage.googleapis.com, nsearchives.nseindia.com, www.bseindia.com).

## Knowledge-base separation

The owner-supplied Downloads knowledge base episodic_pivot_llm_knowledge_base_exhaustive.json is
kept strictly separate as an explanatory source; it is not merged into the extraction and is not
event data. Documented inventory and conflict classes:

- Classes: core, heuristic, workflow, personal_rule, source_claim, evolved, contested,
  example_only.
- Conflict register: 10 source tensions preserved (30% growth rule; neglect; volume; market-cap
  filters; day-zero definition; maximum acceptable gap; stop placement; conviction; 'only edge is
  RR'; regime independence); 3 overlap notes across 7 supplied text sources (masterclass clean vs
  original; Q&A article vs raw transcript; guides vs supplied PDF extracts).
- Topic inventory: 31 content sections incl. core_model, ep_family, india_specific_model,
  earnings_and_fundamentals, technical_context_and_neglect, screening_and_preopen_workflow,
  day_zero_execution, volume_liquidity_and_derivatives, post_day_zero_state_model,
  delayed_reaction_model, position_building_and_pyramiding, trade_objectives_and_management,
  risk_and_expectancy, exit_model, capital_allocation, market_regime, theme_and_sector_effects,
  prioritization, research_and_deep_dive, numeric_heuristics_and_claims, state_machine,
  source_tensions_and_evolution, glossary, what_not_to_infer, llm_reasoning_protocol,
  research_quality_controls, dataset_schema_for_ep_research, common_misconceptions, source_map.
  The extraction artifact records `provenance_separation.downloads_ep_knowledge_base_merged:
  false`.

## Explicit unavailable states

No live feed, no polling, no intraday candles, no expectations series, no circuit-limit data and
no unknown-event reconstruction are admitted from this capture. Unsupported discretionary rules
stay Not evaluated. This extraction does not authorize trading math, signals, orders, stops,
sizing, live badges or Telegram dispatch; it freezes a schema and source class for later product
ingestion.

## Evidence paths

- design/RECEIPT_S54_EP_REFERENCE_2026-10-04.md
- tools/ep_reference_extract.py
- tools/test_ep_reference_extract.py
- design/data/ep_reference_extract.json
- indicators/90_reference/EP.json
- indicators/90_reference/EP.txt

## External prerequisites

None. The designated source is present in-repo and hash-verified; no credentials or feeds needed.

## Guardrails honored

- Single writer; canonical artifacts untouched; spec_loop record NOT run (orchestrator audits
  first); no files outside the repository modified; no secrets; ASCII-safe output.
- No fabricated events: rejected/flagged rows are reported, never repaired or merged.
