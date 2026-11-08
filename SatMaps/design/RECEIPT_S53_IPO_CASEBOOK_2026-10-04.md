# Receipt - S-53 IPO manual casebook, chart atlas and review template (2026-10-04)

Attribution-ID: attr-satmaps-s53-ipo-casebook-20261004-sub01
Node: S-53 (G6 - IPO manual casebook, chart atlas and review; deps S-48, S-50, S-51,
S-52; owner_gate false). Spec: consolidated spec sec 20 item 6; DEC-075;
owner-supplied JSON S1-S5 (sha256 39DAF4E3DBAA7902E43441BBE17A5184AC2B151474CEF717924469E9454F9862).
Frozen build input: ../data/bhavcopy/sec_bhavdata_full_02102026.csv sha256
A59EF1A612ABD664C4D002B2819C8E4E6764AD6BB8923764B3070BED2D10E336 (re-verified
immediately before the build).

## Delivered

Reused the EXISTING IPO Lab shell (ui/js/lab.js inside the Research Lab, #labwrap)
for all S1-S5 indexed cases and visual notes plus the complete stock-analysis /
post-trade-review template. No second product, no new screen, no new detector:

 1. A new "IPO casebook" section (`lab-v1-artboard-ipo-casebook`) beside the
    S-36/S-49/S-50/S-51 IPO cohort and the S-55/S-56 EP sections. It renders ALL
    103 register units owned by S-53 in the S-48 coverage manifest:
    33 cases, 25 worked examples, 4 visual notes, 3 context sections, 1 conflict
    entry, 14 template fields, 22 cautions, POST_TRADE_REVIEW.
 2. Case index with the family filter and search. Case families: winners
    (source-reported advance, 23), failed bases / failed breakouts (7:
    BLSE, UNIECOM, TRACXN, AWHCL, LATENTVIEW, APOLLO, DMART), resets (2:
    DMART, SHANKARA), demerged (1: JUBLINGREA), relisted (0 - labelled
    cross-reference to S3-CON-11, anchored to S-42; never a fabricated case).
    Failures are first-class; this is deliberately NOT a survivor-only selection.
    The grouping is editorial, and EVERY group basis is a verbatim substring of
    that case's own facts (asserted by the suite).
 3. Case detail: verbatim source-reported facts, provenance (pages/lines/source),
    fidelity class, evidence class SOURCE_REPORTED, register flags with the
    eight-week HOLD kept distinct from S-43's undefined eight-week PIVOT
    (DEC-072/073 preserved).
 4. Chart atlas: the four REAL blank/unrecoverable chart limits preserved
    (TraderLion PDF charts are web-embed placeholders that render blank; S5 slide
    images absent; S3 spoken references), the 4 S5 visual notes as the source's
    own chart notes, and a standing that nothing is reproduced, downloaded or
    reconstructed and no illustration is presented as actual candles.
 5. Stock-analysis / post-trade review template: the manual's own 10-step
    operating chain with per-step owner read from the manifest (POST_TRADE_REVIEW
    is this node's step; status Definition needed), the 14 output-template fields
    (structure only; unadmitted facts stay unknown), and the 22 review cautions
    grouped as failures / exceptions / unknowns / hindsight (NOL-AH-01..04
    anti-hindsight, NOL-OVER-01..06 no-overcompression, NOL-LANG-01..05
    controlled language, NOL-PRIO-01..07 source priority).

Data pipeline: tools/build_ipo_casebook.py (sha-pinned register inputs; refuses on
mismatch) -> design/data/ipo_casebook.json (sha256 B013568A9B68F78575969303C1517E2F8CF822144CF4FA054B7BB41D9A11D32A)
-> payload.ipoCasebook via build_theme_matrix.py `load_ipo_casebook` (missing or
unreadable file -> the key stays ABSENT; the Lab then renders its explicit
unavailable state, never a fabricated case).

Files: ui/js/lab.js (buildIpoCasebookModel + renderIpoCasebook + mount wiring +
sub-nav entry + export), ui/css/lab.css (casebook styles in the existing newsprint
Lab language, no new colour token), build_theme_matrix.py (loader + payload key).

Artifact: views/staging/s53_ipo_casebook_20261004_hermes_sub01.html -
41,585,600 B, sha256 84D070652A99DCB57DADC6B89FB58CF909DA74F35C8A8DB1BE9EAF11CA8B5F8C,
--no-history --no-persist, session 2026-10-01, 2,934 stocks, BUILD_EXIT=0.

## Gates (all re-run against the final artifact)

1. Source fidelity - tools/test_s53_ipo_casebook.py: 77/77 PASS. Frozen register
   shas re-verified; the on-disk casebook equals a fresh in-process build; all 103
   S-53 units present exactly once; every case fact, example lesson, visual note,
   section claim, conflict text and caution text equals the register verbatim;
   every group basis is a verbatim substring of the case facts; the 7 failed-base
   uids and 7 difficulty examples present; no candle/OHLC/image/SVG key or string
   anywhere; every case SOURCE_REPORTED with the S-37 separation stated;
   POST_TRADE_REVIEW Definition needed; relisted cross_reference_only; all chain
   owners are real build-graph node ids; the seven eight-week-hold cases carry the
   flag plus the HOLD-vs-S-43-PIVOT note; lab.js/lab.css/builder wiring present.
2. DOM fixtures - tools/test_s53_ipo_casebook.cjs: 43/43 PASS. Real dataset
   fixture (design/data/ipo_casebook.json): declared counts equal rendered counts
   at 1600; family filters failed=7 / advance=23 / reset=2 / demerged=1 /
   relisted=0 with the cross-reference notice; search; DMART detail with three
   verbatim bases plus hold-vs-pivot; chart atlas limits and ZERO svg/img/candle
   elements in the section; 14 fields / 10 chain steps / 22 cautions; 25 examples
   / 7 difficulty chips; determinism; explicit source_unavailable state when the
   register is absent; 0 console errors.
3. Payload conservation - tools/s53_payload_diff.py vs the accepted S-52 payload:
   PASS. Exactly ONE added top-level key (ipoCasebook), 0 removed; total leaf
   diffs 3, all allowed (ipoCasebook addition; candleBuffer gzip container mtime
   with decompressed candle bytes equal; ipoIdentity.ingestedAt). 2,323,557
   baseline numeric leaves all equal; 111 new numeric leaves, all under
   ipoCasebook; rank/plan/measure fields equal for 2,586 symbols; row column set
   unchanged (165 = 165); all 14 conserved projections plus identity deep-equal.
4. Embed verify - tools/s53_embed_verify.py: PASS. ui/js/lab.js and ui/css/lab.css
   are byte-exact in the artifact; the payload ipoCasebook markers are present;
   all 11 regression markers survive in BOTH the S-53 and S-52 artifacts; all 12
   S-53 markers present in S-53 and absent from the accepted S-52 reference; the
   current lab.js is NOT in the S-52 artifact.
5. Cold desktop review - tools/s53_cold_review.cjs: PASS at 1600x1000 and
   1280x800. Independent recount over the artifact's OWN payload; every declared
   data attribute equals the recount; filters/search/selection real; DMART facts
   and bases rendered; blank-chart limit text; zero svg/img/candle in the section;
   no fabricated current timestamp; no horizontal scroll; section fits the
   viewport; 0 console/page errors.
6. Protection - tools/s53_protection_compare.py: PASS. Three phases. Edit window:
   the three S-53 sources + the new design/data/ipo_casebook.json + the work log
   (other sessions append) + the graph JSON (concurrent lanes). Build window:
   EMPTY - every frozen input byte-identical across the build. Freeze == worktree
   for all four inputs; the three edited sources differ from their accepted S-52
   hashes and every source this node did not touch still equals its S-52 state;
   history/ byte-identical in all three phases.
7. Canonical stability: market_map_2026-10-01.html sha256 unchanged
   (182F5AD612BB2187D1768CEF68CD3E1E5C7B0E3F87DA24DBE25A3F537E13E00D) and the
   S-49/S-50/S-51/S-52 staging references unchanged (views/audit/s53/
   canonical_before.txt vs canonical_after.txt, byte-identical).

## Screenshots (true viewport, from the final artifact)

- views/audit/s53/s53-casebook-1600-p0.png (evidence strip + controls + counts + case list)
- views/audit/s53/s53-casebook-detail-1600-p1.png (DMART detail with three bases)
- views/audit/s53/s53-casebook-atlas-1600-p2.png (chart atlas limits + visual notes + template)
- views/audit/s53/s53-casebook-template-1600-p3.png (post-trade review + cautions)
- views/audit/s53/s53-casebook-controls-1600.png
- views/audit/s53/s53-casebook-1280-p0.png / -detail-1280-p1.png / -atlas-1280-p2.png

## Evidence (clean repo paths)

- views/staging/s53_ipo_casebook_20261004_hermes_sub01.html
- design/data/ipo_casebook.json
- views/audit/s53/test_py_stdout.txt
- views/audit/s53/dom_stdout.txt
- views/audit/s53/payload_diff_report.json
- views/audit/s53/embed_verify.json
- views/audit/s53/cold_review_report.json
- views/audit/s53/protection_compare.json
- views/audit/s53/build_log_sub01.txt
- views/audit/s53/build_casebook_stdout.txt
- views/audit/s53/canonical_before.txt
- views/audit/s53/canonical_after.txt
- views/audit/s53/s53-casebook-1600-p0.png

## Test commands

- C:/Users/satta/AppData/Local/Programs/Python/Python314/python.exe tools/test_s53_ipo_casebook.py
- node tools/test_s53_ipo_casebook.cjs
- C:/Users/satta/AppData/Local/Programs/Python/Python314/python.exe tools/s53_payload_diff.py tmp/s52_payload.json tmp/s53_payload.json views/audit/s53/payload_diff_report.json
- C:/Users/satta/AppData/Local/Programs/Python/Python314/python.exe tools/s53_embed_verify.py views/staging/s53_ipo_casebook_20261004_hermes_sub01.html views/staging/s52_ipo_management_20261004_hermes_sub01b.html
- node tools/s53_cold_review.cjs views/staging/s53_ipo_casebook_20261004_hermes_sub01.html
- C:/Users/satta/AppData/Local/Programs/Python/Python314/python.exe tools/s53_protection_compare.py

## Preview consistency

Reference: design/previews/newsprint_ipo_lab.html and the captured preview view
views/audit/full_graph_audit_20261004/lab_ipo_overview_map.png. The new section is
a further block INSIDE the same Lab shell: it reuses the preview's Lab language
(lab-card panels, uppercase lab-cap micro-headers, thin/dashed ink rules,
monospace references and values, squared geometry, no new colour token, no card
chrome the preview does not have). The section keeps the same screen and sub-nav
grammar as the existing IPO cohort and EP sections; the screenshots above are the
capture set for the orchestrator's preview comparison.

## Limits and honest refusals

- Nothing is evaluated. The casebook is an index of source-reported cases, not an
  outcome study, a win rate or an edge claim. Case figures are the source's own
  report, attributed per unit and kept distinct from S-37 corrected-engine
  evidence.
- The TraderLion blank-chart limitation is REAL and preserved: the S1 PDF charts
  are web-embed placeholders that render blank. No chart is fabricated,
  downloaded or reconstructed, and no illustration is presented as actual
  candles - the casebook draws no candles at all (asserted in both suites).
- The case families are an editorial register grouping; every group basis is a
  verbatim substring of the case's own facts, and a case can sit in several
  families (DMART: winner + failed base + reset).
- The relisted (BSE-to-NSE) family has no S-53-owned case: it stays a labelled
  cross-reference to S3-CON-11 (anchored to S-42) and is never filled with a
  fabricated case.
- S3 stock names stay phonetically transcribed (extraction limit, kept as
  transcribed).
- The post-trade review step and the template fields keep the register's own
  undefined status: Definition needed / structure only. No review procedure,
  threshold or outcome certification is defined or invented.
- The eight-week HOLD in the flagged cases is the source's holding period; S-43's
  eight-week PIVOT stays an undefined, untested hypothesis. This node does not
  test it and does not change it.
- No stop, size, target, order, signal or risk-free claim is created, changed or
  implied anywhere.
- Screenshot self-review used host vision reads of two true-viewport captures
  (clean composition; no overlap, clipping or blank regions); the orchestrator
  still audits screenshots vs previews.
- The concurrent S-21 lane moved design/build_graph_spec_v1.json during the
  window; that is recorded as external loop movement, not a freeze violation.
- Staging candidate only. The orchestrator audits then records; this subagent did
  not run spec_loop --record and did not touch canonical artifacts,
  EDGE_TABLE_V2_*.json, config/gates.json, tools/build_edge_table_v2.py or
  tools/trade_sim.py.
