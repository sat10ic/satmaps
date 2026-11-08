# RECEIPT - S-40 G6 "existing TODAY-to-Plans comparison lanes"

Attribution-ID: attr-satmaps-s40-plans-compare-20261004-sub01
Node: S-40 (design/build_graph_spec_v1.json) - "G6 - existing TODAY-to-Plans
comparison lanes". Spec ref: consolidated spec sec.18.1 Image3 ("comparable
plan lanes"); handoff S40 items 1-4.
Status: delivered (orchestrator audits screenshots vs previews, then records).
Date: 2026-10-04. Lane: single BUILD lane (LANE-1); the concurrent S-22 engine
lane owns no product build.

## 1. What was built

A clearly scoped "Plan comparison" block INSIDE the existing TODAY -> Plans
panel (ui/js/today.js `renderPlanComparison`, appended by `renderP`; styles in
ui/css/hero.css). It reads the SAME `window.planFor(row)` result the plan rows
above already printed (the same `plans` array), so a lane and its plan row can
never read two different plan values. Presentation only: no payload field, no
level, band, target, size or rank is created or changed anywhere.

Per lane (one lane per plan row, SAME order as the rows - no re-ranking):

- current price: a close marker at 0 on the axis, `close Rs108.78` style;
- entry/stop/target marks positioned from the plan's own published values
  (lv.entryPrice, lv.stop, lv.target via planTargetState);
- ONE shared axis, unit ADR: x = (level - tonight's close) / tonight's close
  * 100 / ADR20. Reference: tonight's close = 0. Denominator: that row's own
  ADR20 (20-session average daily range, a percent of price). The caption
  names unit, reference and denominator verbatim; the axis end labels print
  the domain in words ("0.47 ADR below close" / "2.21 ADR above close");
- raw rupee levels stay visible on every lane
  (`close Rs108.78 . stop Rs105.35 . entry Rs109.69 . target Rs124.90` plus
  the distance line `stop 0.47 ADR below close . entry 0.12 ADR above close .
  target 2.21 ADR above close (prior swing high) . R:R 3.5`);
- distances print as words (below/above close), never signed numbers (M5 rule);
- states preserved exactly as the plan rows render them today:
  * withheld (gate disarmed): WITHHELD stamp + the same "Plan withheld - ..."
    sentence + "Not plotted on the axis while the plan is withheld." - NO
    geometry (the card's own rule: a withheld plan must never look actionable);
  * no plan (lv null): "plan n/a - no published entry and stop on this row.";
  * missing close: "tonight's close is missing ...; levels listed, nothing
    plotted." (raw levels still shown);
  * missing ADR20: "ADR20 unavailable - the axis unit cannot be computed;
    levels listed, nothing plotted.";
  * refused (stopBand=refuse): geometry kept + the plan's own refusal reason
    ("... - plan refused");
  * target states: live (mark + R:R + source word), passed (muted is-passed
    mark + "target already passed; reward-to-risk (R:R) unavailable"), none
    (no mark + the named-absence sentence), unknown (state words).

Session 2026-10-01 real lanes: UNIPARTS withheld, MRPL withheld, OMAXE
plotted (close Rs108.78, stop Rs105.35, entry Rs109.69, target Rs124.90,
R:R 3.5) - "visible refusals" and one actual-value lane.

## 2. Hard rules - compliance

- Moves/Plans tabs NOT replaced or reordered: exactly two tabs, "Moves" then
  "Plans", identical ids/roles/aria-controls/order to the accepted S-53
  artifact (DOM suite check 1-2).
- Five Moves entries NOT removed or reordered: 5 rows, order byte-equal to
  S-53 AND equal to discoveryModel().top (checks 3-4; re-checked after the
  fixture repaint, check 27).
- Only existing admissible levels/plan values used; geometry derived from
  those same values (one formula, stated in the caption and pinned in source).
- No common entry band, no 2R target, no sizing, no ranking, no history
  strip: pinned by source checks (banned-token + no-doubling arithmetic) and
  by the footer copy on the block itself.
- Undefined stays undefined; missing/invalid/withheld/no-plan states render
  named states, never zeros.

## 3. Source changes (exactly two files)

- ui/js/today.js: +1 call in renderP, +1 function renderPlanComparison
  (~180 lines). sha256 24917F76F037EF7885793997575AC787DEF2C3DB5D29D16BD01DE8271EA5F6B8
- ui/css/hero.css: +1 appended S-40 style block (p-compare / p-lane rules).
  sha256 5BD5DB61BA9AD8757E5337E44E12BF4B4DF3E5D298CB5FB1D470B32D8A4D7396

Proven as "one insertion each": after CRLF normalisation, the artifact-
embedded today.js/hero.css equal the working tree, and the delta against the
ACCEPTED S-53 artifact's embedded copies is exactly ONE inserted block per
file - no delete, no replace (python suite; difflib opcodes). Therefore the
tabs, the five-Moves renderer and every other line of today.js are byte-
identical to their accepted states.

## 4. Staging build

Artifact: views/staging/s40_plans_compare_20261004_hermes_sub01.html
Size: 41,604,172 bytes (40629 KB). sha256:
094C773C71D21EFF3BBD8B25E41D8FB3D00A385C20DC67F6037900889296BE63
Command: python -u build_theme_matrix.py --file
../data/bhavcopy/sec_bhavdata_full_02102026.csv --out
views/staging/s40_plans_compare_20261004_hermes_sub01.html --no-history
--no-persist   (BUILD EXIT=0; log views/audit/s40/build_log_sub01.txt)
Frozen input sha256 (verified before and after):
A59EF1A612ABD664C4D002B2819C8E4E6764AD6BB8923764B3070BED2D10E336
Session: 2026-10-01 (2934 traded / 2553 industry-mapped / 348 ETFs).
Note: the first build attempt (foreground) was interrupted when the driving
tool call timed out at ~95%; it wrote no artifact. It was re-run as a
background process and completed cleanly (exit 0). One output name per
attempt; the killed attempt wrote no artifact.

## 5. Verification (all run against the artifact above)

1. tools/test_s40_plans_compare.py (stdlib): 31 passed, 0 failed, exit 0
   (views/audit/s40/test_py_stdout.txt). Includes: frozen input sha; artifact
   presence; embedded-source equality + single-insertion delta vs S-53;
   formula/reference/denominator/named-unit source pins; banned-arithmetic
   pins; TOP=5 and two-tab pins; payload session/FZ/fields; per-symbol ADR
   expectations recomputed from raw payload fields and written to
   views/audit/s40/axis_expectations.json (UNIPARTS -0.536/0.475/2.761,
   MRPL -0.417/0.440/2.336, OMAXE -0.470/0.125/2.208, rr 2.262/2.209/3.505).
2. tools/test_s40_plans_compare.cjs (Playwright DOM): 35 passed, 0 failed,
   exit 0 (views/audit/s40/dom_stdout.txt, dom_report.json). Baseline
   comparisons vs the accepted S-53 artifact (tabs, Moves text+order, plan
   rows text, data-el identities, planFor field parity), one-axis/geometry/
   label recomputation, mark values vs both the plan source and the python
   expectations, ordering, overflow, a11y labels, cold click/keyboard/router
   navigation, zero console/page errors, zero remote requests. Fixture rows
   (labelled S40FX*) routed through the SAME planFor resolver cover: plotted,
   withheld, no-plan, no-adr, no-close, refused, passed target, no target,
   empty-FZ (no block). Reachability census: the real session reaches
   withheld x2 + plotted x1; the other states are fixture-only by declaration.
3. tools/s40_mark_pixels.cjs + pixel sampling of the saved viewport PNG:
   every mark paints its exact signal-theme token colour at its computed
   position - stop (200,16,46)=#C8102E at x=1171, close (18,18,18) at
   x=1244, entry (31,59,255)=#1F3BFF at x=1263, target (0,122,80)=#007A50
   at x=1587 (track x=1172..1588; positions match (adr-lo)/(hi-lo) exactly).
4. Conservation vs the accepted S-53 payload: tools/s40_payload_diff.py
   (baseline views/audit/s40/s53_payload.json = payload extracted from
   views/staging/s53_ipo_casebook_20261004_hermes_sub01.html; candidate =
   s40_payload.json): 11 leaf diffs, ALL allowed:
     - candleBuffer (gzip container mtime; decompressed bytes identical);
     - ipoIdentity.ingestedAt (build-time timestamp);
     - 9 diffs under `lab` - the concurrent S-22 engine lane rewrote
       design/lab/* between the two builds (files 17:10-17:17 IST; S-53
       artifact 16:58; receipt design/RECEIPT_S22_HARNESS_RERUNS_2026-10-04.md).
   No added/removed top-level keys; row columns 165 = 165; rank/plan fields
   equal per symbol; numeric leaves OUTSIDE the lab block: 2,323,250 =
   2,323,250 (the +86 delta is entirely inside the S-22 lab block).
   Verdict PASS (views/audit/s40/payload_diff_report.json).
5. Protection window (tools/s40_protection_check.py before|freeze|after +
   tools/s40_protection_compare.py): see protection_compare.json. Canonical
   artifact market_map_2026-10-01.html, the accepted S-53 artifact, the
   frozen csv, engine-lane files (config/gates.json, EDGE_TABLE_V2_*, 
   tools/build_edge_table_v2.py, tools/trade_sim.py) and the history store
   are byte-identical across the window; only the two edited sources (edit
   window), the loop-owned graph JSON and the work log moved.
6. Regression sweep: tools/test_s46_copy_checkpoint.cjs 20/20 PASS;
   tools/test_explore_early_route_intent.cjs 4/4 + 2/2 PASS.

## 6. Screenshots (true viewports, views/audit/s40/)

1600x1000: s40-today-moves-1600-p0.png (Moves strip, five entries),
s40-today-plans-1600-p1.png (Plans rows), s40-plan-compare-1600-p2.png (the
comparison block). 1280x800: s40-today-moves-1280-p0.png,
s40-today-plans-1280-p1.png, s40-plan-compare-1280-p2.png. Plus
_pixel_probe_1600.png + pixel_probe.json (mark pixel evidence) and
capture_report.json (block/lane geometry at both viewports: block 416px wide,
lanes 74.8/74.8/97.8px tall, no overflow). Moves strip composition matches
design/previews/screens/01b_Moves_strip_closeup.png (unchanged); the Plans
rows keep the accepted plan-card anatomy; the comparison block follows the
rail's existing signal-theme language (paper cards, ink borders, cobalt/up/
down tokens). Reference Image3's own content (21-EMA/ATR axis, 2R targets,
entry bands) is deliberately NOT copied - only the bounded pattern (one
shared axis with a named reference and denominator, raw levels kept).

## 7. Limitations / notes

- The "invalid" lane state (lv present but stop/entryPrice non-finite) is
  defensive: computeLevels returns null for such rows, so planFor can never
  reach it; it is classified in code but not exercised by a fixture.
- Withheld lanes intentionally show NO levels/geometry (matches today's
  withheld card); their values remain one click away in the drawer exactly
  as today. This was a deliberate reading of "preserve withheld states
  exactly as they render today".
- The protection "before" snapshot was taken after the source edits had
  landed (so before == freeze for all sources); the window still proves every
  protected file stable and the sources' delta vs S-53 comes from the
  artifact-embedded comparison instead.
- The `lab` payload diffs belong to the concurrent S-22 lane; attribution
  evidence (file mtimes) is recorded in payload_diff_report.json.
- Screenshots were reviewed at both viewports; a vision pass misread the
  2px lane ticks (reported "3 white/orange ticks") - the pixel sampling is
  the authoritative evidence and shows all four marks painting correctly.
- No spec_loop --record was run; the orchestrator records. No secrets.

## 8. Reversal path

Revert = remove the S-40 block from ui/css/hero.css and the inserted block +
call from ui/js/today.js (the single-insertion proof makes the exact extents
recoverable), rebuild the canonical artifact. No payload, config, engine or
graph file needs reverting; nothing outside these two sources changed.
