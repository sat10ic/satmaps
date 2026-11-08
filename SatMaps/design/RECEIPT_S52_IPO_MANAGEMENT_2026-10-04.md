# Receipt - S-52 IPO manual management and setup-specific exits (2026-10-04)

Attribution-ID: attr-satmaps-s52-ipo-management-20261004-sub01
Node: S-52 (deps S-48, S-51, S-47; owner_gate false). Spec: consolidated spec sec 20
item 5; DEC-075; owner JSON S1-S5 (sha256 39DAF4E3DBAA7902E43441BBE17A5184AC2B151474CEF717924469E9454F9862).
Frozen build input: ../data/bhavcopy/sec_bhavdata_full_02102026.csv sha256
A59EF1A612ABD664C4D002B2819C8E4E6764AD6BB8923764B3070BED2D10E336 (re-verified).

## Delivered

Extended the EXISTING Plans/detail drawer panel (the S-42 explanation registry
that S-51 already extended) with one new attributed management block. No second
product, no new screen, no new detector:

 1. Nine management/exit QUESTIONS with their attributed source copy and no
    answers: the historical eight-week HOLD, adds on a new valid setup,
    concentration versus size, reductions on warning signs, the decisive
    50-day-EMA core exit, the setup-specific exit families, structural stop risk,
    liquidity/slippage/circuit executability, and event imminence. Every one
    answers `Definition needed`; the panel status stays `Not evaluated`.
 2. A structural-risk / liquidity / slippage / circuit / event grid that shows
    the row's OWN dated measures (20-session ADTV, circuit band, circuit state,
    T2T square-off, hazards, volume comparability, the last admitted earnings
    filing, and the forward event calendar). A missing measure reads
    `Not evaluated`; an EMPTY hazard array reads `none flagged in this row`
    because the existing hazard scan did run.
 3. The eight-week HOLD kept explicitly distinct from S-43's undefined eight-week
    PIVOT (the HOLD is the source holding period; the PIVOT stays
    `Definition needed / Not tested`). DEC-072 / DEC-073 preserved, no silent change.
 4. Six attributed source management examples (DMART, JUBLINGREA, LAXMICHEM /
    LAXMIORG, PSP Projects, CRAFTSMAN, and the fast-versus-slow family split) as
    attributed examples, never as certified outcomes.

Source stop percentages and trailing practices are presented as attributed
examples with an explicit "examples only - no stop is set or changed" standing.
No stop, size, target, order, trailing reference, signal or risk-free claim is
created, changed or implied anywhere.

Files: ui/js/setup_explanations.js (registry block + `buildManagementGuide`),
ui/js/app.js (painter for the new hosts), ui/html/shell.html (six new hosts),
ui/css/app.css (newsprint-consistent rules, no new colour tokens).

Artifact: views/staging/s52_ipo_management_20261004_hermes_sub01b.html -
41,500,444 B, sha256 602B5DD8654A6AA3A3B408E5F5949D27A8168BE00C05112F58995D3BE773E18E,
--no-history --no-persist, session 2026-10-01, 2,934 stocks, BUILD_EXIT=0.
(A first build under the name ..._sub01.html was produced before a wording fix;
the fix was made at source and the artifact REBUILT under the fresh name
..._sub01b.html per the one-build-name-per-attempt rule. The superseded artifact
was deleted; all evidence below is from the final build.)

## Gates (all re-run against the final artifact)

1. Source fidelity - tools/test_s52_ipo_management.py: 73/73 PASS. All 12
   coverage-manifest units owned by S-52 present; 25 numeric/name claims trace
   BOTH ways to the frozen owner JSON; hold-vs-pivot separation; no banned
   rule/field/recommendation token; no zero fallback for a missing measure; every
   source reference resolves to a real unit in ipo_manual_units.json; shell,
   painter, css and builder-embed wiring; S-42/S-51 surfaces unchanged.
2. DOM fixtures - tools/test_s52_ipo_management.cjs: 51/51 PASS. Full model on a
   labelled row, the nine answers, hold-versus-pivot, the unknown event /
   liquidity / concentration checklist (null row, empty hazard array, null T2T),
   circuit-day behaviour, determinism, input purity, guardrails.
3. Payload conservation - tools/s52_payload_diff.py vs the accepted S-56
   payload: PASS. 0 added / 0 removed keys anywhere; 2,323,557 numeric leaves in
   both and every one equal; rank/plan/measure fields equal per symbol (2,586
   symbols); row column set unchanged (165 = 165); 14 deep projections equal.
   Only allowed diffs: candleBuffer gzip container mtime and
   ipoIdentity.ingestedAt.
4. Embed verify - tools/s52_embed_verify.py: PASS. The three verbatim sources
   are byte-exact in the artifact (app.js via the payload-marker split, 0
   markers left); all 10 S-51 regression markers survive; all 19 S-52 markers
   present in the S-52 artifact and absent from the accepted S-51 artifact.
5. Cold desktop review - tools/s52_cold_review.cjs: PASS at 1600x1000 and
   1280x800. Six fixtures drawn from the artifact's OWN payload (TRUALT liquid
   +event, KLBRENG-B liquid no-event, SYSTMTXC thin/circuit +event, JKIPL
   thin/circuit no-event, ASSAMENT null liquidity measure, 20MICRONS non-IPO),
   12 checks, 0 console errors. PLAN/ALERTS/DROP-IF captured before and after
   opening the panel and deep-equal for every fixture; nine `Definition needed`
   answers with attributions; the rendered risk grid equals the payload field
   for field; no imperative order or certainty wording; no horizontal scroll.
6. Layout/composition audit - tools/s52_layout_audit.cjs: PASS. 38 measured
   boxes per panel per width: no zero-height or zero-width box, nothing outside
   the panel, no text overflow, panel scrollWidth == clientWidth (524), micro
   headers uppercase, values monospace. This replaces a screenshot-only read,
   which is also immune to the tall-element capture artifact.
7. Protection - tools/s52_protection_compare.py: PASS. Three phases
   (before / freeze / after). Edit window: only ui/js/setup_explanations.js plus
   the graph JSON (concurrent lane-2 S-19 owns loop state) and the work log.
   Build window: nothing moved. Freeze == worktree for all four UI sources, and
   s52_embed_verify.py independently proves those exact bytes are in the
   artifact. history/ byte-identical in all three phases.

## Screenshots (true viewport, from the final artifact)

- views/audit/s52/s52-mgmt-liquid-1600-p0.png / -p1.png (TRUALT)
- views/audit/s52/s52-mgmt-nullmeasures-1600-p0.png / -p1.png (ASSAMENT)

## Evidence (clean repo paths)

- views/staging/s52_ipo_management_20261004_hermes_sub01b.html
- views/audit/s52/test_py_stdout.txt
- views/audit/s52/dom_stdout.txt
- views/audit/s52/payload_diff_report.json
- views/audit/s52/embed_verify.json
- views/audit/s52/cold_review_report.json
- views/audit/s52/layout_audit.json
- views/audit/s52/panel_rendered_text.txt
- views/audit/s52/protection_compare.json
- views/audit/s52/build_log_sub01b.txt
- views/audit/s52/s52-mgmt-liquid-1600-p0.png
- views/audit/s52/s52-mgmt-nullmeasures-1600-p0.png

## Preview consistency

Reference: design/previews/newsprint_screens.html artboard 03 (stock drawer) and
views/audit/full_graph_audit_20261004/screen_03_stock_drawer.png. The new block
follows the preview's drawer language: uppercase micro-headers, thin/dashed ink
rules, compact bulleted copy with bold key terms, monospace values, no new
colour token, no card chrome that the preview does not have. The added
provenance citations are required by the node's acceptance.

## Limits and honest refusals

- Nothing is evaluated. The panel is a question register with attributed source
  copy: every question reads `Definition needed` and the status reads
  `Not evaluated`. No detector, order, sizing or engine rule was added.
- No forward earnings or event calendar is admitted in this build, so event
  imminence cannot be evaluated for any name; the last admitted filing session
  is shown instead and clearly labelled as past.
- No concentration limit, open-risk budget or cap is defined in the source, so
  none is applied or inferred; the add-for-concentration question stays a
  question.
- Warning-sign severity and the amount to reduce are discretionary in the source
  and are stated as undefined; no threshold was invented.
- No slippage, fill, gap or circuit-adjustment arithmetic is computed. Circuit
  and T2T state are displayed as observed facts only.
- Source stop percentages and trailing practices are attributed examples, not
  defaults and not account settings.
- Case figures (DMART, JUBLINGREA, LAXMICHEM/LAXMIORG, PSP Projects, CRAFTSMAN)
  are reported source outcomes, not independently certified returns.
- The eight-week HOLD is the source holding period; S-43's eight-week PIVOT stays
  an undefined, untested hypothesis. This node does not test it and does not
  change it.
- S-19 (concurrent engine lane) moved design/build_graph_spec_v1.json during the
  window; that is the loop state it owns and is recorded as external loop
  movement, not a freeze violation.
- Screenshots alone were not used as the acceptance signal (the vision read
  timed out on this host); geometry + rendered-text audits carry that gate.
- Staging candidate only. The orchestrator audits and records; this subagent did
  not run spec_loop --record and did not touch canonical artifacts,
  EDGE_TABLE_V2_*.json, config/gates.json or tools/build_edge_table_v2.py.
