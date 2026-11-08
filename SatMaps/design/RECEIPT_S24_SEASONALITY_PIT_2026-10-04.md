# RECEIPT - build-graph node S-24 (G3 - seasonality Lab row 83: PIT sector-month panels)

Attribution-ID: attr-satmaps-s24-seasonality-pit-20261004-sub01
Date: 2026-10-04 (Asia/Calcutta)
Lane: engine only. No product build, no promotion, no spec_loop --record, no DEC logged
(owner gate: scope DEC prepared below; the orchestrator adjudicates + logs it).
Status: descriptive PIT sector/sub-industry month-return panels on disk; scope analysis +
Lab-only-vs-drawer-facet recommendation prepared; 'unknown' kept unknown.

## 1. Deliverables and evidence (absolute paths)

- Builder:          C:/Users/satta/Downloads/koreanguy/SatMaps/tools/lab_s24_seasonality_pit.py
- Check harness:    C:/Users/satta/Downloads/koreanguy/SatMaps/tools/test_s24_seasonality_pit.py
- Panel study JSON: C:/Users/satta/Downloads/koreanguy/SatMaps/design/data/S24_SEASONALITY_PIT_PANELS_2026-10-04.json
- Lab row config:   C:/Users/satta/Downloads/koreanguy/SatMaps/design/lab/rows/83.json
- Lab results md:   C:/Users/satta/Downloads/koreanguy/SatMaps/design/lab/results/row_83.md
- Ledger (appended):C:/Users/satta/Downloads/koreanguy/SatMaps/design/lab/ledger.jsonl (3 row-83 lines)
- Build consoles:   C:/Users/satta/Downloads/koreanguy/SatMaps/tmp/S24_build_console.txt (final)
                    C:/Users/satta/Downloads/koreanguy/SatMaps/tmp/S24_build_console_run1.txt
                    C:/Users/satta/Downloads/koreanguy/SatMaps/tmp/S24_build_console_run2.txt
- Check output:     C:/Users/satta/Downloads/koreanguy/SatMaps/tmp/S24_check_final.txt
- Negative controls:C:/Users/satta/Downloads/koreanguy/SatMaps/tmp/S24_tamper_cell_mean_result.txt
                    C:/Users/satta/Downloads/koreanguy/SatMaps/tmp/S24_tamper_era_result.txt
                    C:/Users/satta/Downloads/koreanguy/SatMaps/tmp/S24_tamper_bh_result.txt
                    C:/Users/satta/Downloads/koreanguy/SatMaps/tmp/S24_tamper_spot_result.txt
                    C:/Users/satta/Downloads/koreanguy/SatMaps/tmp/S24_tamper_months_result.txt
                    (+ tampered copies under tmp/S24_tamper/)
- Work log row:     C:/Users/satta/Downloads/koreanguy/SatMaps/design/MODEL_WORK_LOG.jsonl
                    (id attr-satmaps-s24-seasonality-pit-20261004-sub01)

## 2. Method (every parameter traced; nothing invented)

- Data: the frozen 16y bhavcopy panel history/panel_16y.parquet (6,920,537 rows, 3,952
  sessions, 2010-06-10 -> 2026-09-21; built from the 4,049-file bhavcopy corpus per
  history/CENSUS_16Y.md; read-only). Month return per symbol = 100*(last close of month
  M / last close of month M-1 - 1) inside the symbol's own series; consecutive months
  only (522 gap-skipped month pairs across all symbols, never bridged).
- Membership: the CURRENT screener workbook ('screener_symbols' sheet,
  C:/Users/satta/Downloads/Screener - Industry mapping.xlsx, mtime 2026-09-14) +
  screener_industries.json hierarchy (mtime 2026-09-14); loader reused from
  tools/s23_burst_forward.load_membership (import, not a fork). 1,532 mapped symbols,
  171 sub-industry labels, 0 labels unresolved in the tree.
- Groups: sub-industry (165 with at least one member return) + parent sector (12); a
  group-month is SCORED only with >= 3 members with a return that month (3 = disclosed
  Lab convention; thinner months are recorded with their member count, never scored).
  Equal weight per member. 29,785 group-month observations (21,023 scored).
- Cells: group x calendar month (12 per group; 2,124 cells). Per cell: year count,
  mean, median, std, min, max, positive-year rate over scored years only. Cells with
  < 5 scored years carry null stats + status "unknown" (680 cells). Every cell carries
  its own year list (evidence) and its low-member year count.
- Eras (stability measurement): discovery months <= 2019-12 vs validation months
  >= 2020-01 (the S-21 frozen split boundary, used as an era label only - the
  trade-tape validation split is NOT re-scored; split_usage.jsonl intentionally not
  appended, F9 is for trade-tape scoring runs). Era means need >= 3 years; agreement =
  both era means same sign.
- Multiplicity NOTE only: BH q=0.10 across the 1,444 testable cells (status ok and
  std > 0) on two routes - (a) cell mean vs 0, (b) cell mean minus the group's
  all-month baseline - normal approximation on year-block SE, p floored at 1/2000
  (S-19 convention). Per-cell p values are stored on the cells. NOT a gate, no ranking
  weight (queue row 83: 'before any decision use').
- Bootstrap: 2,000 draws, 90% two-sided percentile, seed 42 (recorded CI seed), seed
  scan 7/42/20260926 (audit F12); helpers reused from tools/s23_burst_forward
  (block_bootstrap, bh_survivors - S-19/S-21 conventions).
- Reuse, not fork: tools/lab_harness.py is UNMODIFIED; config_hash, file_sha16,
  append_ledger and SCAN_SEEDS are imported; the ledger line follows append_ledger's
  exact key shape with honest panel-study values (verdict DESCRIPTIVE; engine_audit
  N/A - not trade-tape scoring; split_reuse_count null + note). Its write_result_md
  was NOT used because its header hard-codes trade-tape keep-rule text (results md
  written by the S-24 tool with the same banner/hash format) - recorded.
- PIT spot-check pack: 12 deterministic entries (6 months across both eras x 2
  symbols) carrying symbol month-end closes, member return, and the group-month value;
  re-derived by the check harness from the RAW bhavcopy CSVs with DATE1 content-date
  checks (never the filename).

## 3. Results (all descriptive; no gate, no signal, no threshold)

Coverage: 1,329 mapped symbols with returns (162,814 member month returns); 2,812
UNMAPPED symbols with returns (the current mapping covers a minority of the panel -
survivorship quantified). Symbol-level mapped era shares: discovery 850/2,376 (0.3577),
validation 1,329/3,687 (0.3605). Panel: 4,317 symbols total.

Cells: 2,124 total = 1,444 ok + 680 unknown. Example (headline, chosen as max year
count): Consumer Electronics, SEP, n_years 17, mean +7.0778%, ci42 [+2.1519, +12.24],
seed-scan ciLo {7: 2.1884, 42: 2.1519, 20260926: 2.053}. Pooled sub-industry scored
months (195): mean +1.4930%, ci42 [+0.5537, +2.3674] (cross-correlation caveat).

Two-era stability (ok cells): agree 718, disagree 504, era-insufficient 222
(agree share 0.4972 - approximately a coin flip; recorded, not smoothed).

Multiplicity note: m = 1,444 testable; survivors 204 (zero route) / 159 (centered
route) vs 144.4 expected false at q=0.10. Both routes are recorded as a NOTE only:
the null ignores cross-group correlation (shared market factor) and survivors will
overstate independent findings; this is NOT evidence of a tradable pattern and NOT a
gate.

Hand arithmetic: group-month means recomputed in a second pass (sum/count) over all
21,023 scored group-months; max abs diff 0.0.

PIT reconstruction spot checks: 12/12 pack entries re-derived from raw bhavcopy CSVs
(close, prev close, member return, group-month value, DATE1 content dates) - including
the cm-family file cm31DEC2025bhav.csv for 2025-12-31.

## 4. SCOPE ANALYSIS for the owner DEC (prepared, NOT logged - orchestrator adjudicates)

Existing record: DEC-017 (2026-09-29) already scoped row 83 as Lab-only descriptive
(PIT sector-month panels, year counts + spread, two-era stability, multiplicity note;
drawer facet only after minimum proof; no gate, no ranking weight, never outranks an
observed move). The 2026-09-30 decision review reopened the surface question: the
implementation guide (s4.3(c)) extends reviewable Index/Sector/Sub-industry graphics
(a calendar heatmap, a month radial ring, a sector x month heatmap with dispersion
hatching for years < 10 or high spread, and a 'this month' strip stamped 'observed
history - not a forecast'), and states the old 'Lab-only' wording cannot silently
suppress that requested surface.

Derivable as-of (this study):
- listing/delisting bounds: a symbol contributes only between its first and last panel
  appearance (both era counts recorded);
- data-era bounds: every month value carries its scored year; 2026 is partial (panel
  ends 2026-09-21; OCT-DEC 2026 absent);
- every per-cell number carries its own year list (recomputable evidence).

NOT derivable in this checkout (recorded, never invented):
- industry classification history: only ONE current mapping exists (workbook +
  screener_industries.json, mtime 2026-09-14); the GATEA taxonomy fill files are absent
  (S-23 recorded the same); reclassification moves historical membership;
- symbol renames/mergers; corporate actions (prices are unadjusted - census s9 / audit
  F7);
- index-level series: no index close series exists in this checkout (breadth_16y is
  counts, not closes) - the Index level of guide s4.3(c) is a data gap.

Drawer-facet minimum proof - assessment against proposed criteria:
- (i) PIT-capable membership OR a quantified reclassification sensitivity bound:
  NOT met (current mapping only; 2,812 unmapped symbols with returns show the mapped
  slice is a minority);
- (ii) multiplicity-controlled survivors beyond expected false on a FROZEN cell
  family: NOT met (the BH note was computed AFTER seeing the cells; no family was
  frozen pre-registered);
- (iii) an out-of-sample holdout with selection frozen before the holdout: NOT met
  (queue row 83: 'descriptive until multiplicity control and an out-of-sample holdout
  are complete'; the two-era split here is a diagnostic, not a frozen-selection
  holdout);
- (iv) the Index level has data: NOT met.
RECOMMENDATION: Lab-only (descriptive) for any decision use; do NOT open the drawer
facet on this evidence. If the orchestrator nonetheless proceeds per the 09-30 review,
the only defensible surface is a stamped shadow read ('observed history - not a
forecast') fed by this artifact, exposing year counts + dispersion + the unknown
count, with no gate, no ranking weight, no move-ranking input, and the Index level
explicitly absent - per DEC-017 terms.
REVERSAL PATH (what would flip the recommendation): obtain a dated industry-membership
source (or bound the reclassification effect) and re-run; freeze a cell family +
holdout split and show survivors beyond expected false on the holdout; add an index
close series. Then the facet decision may be re-adjudicated.

## 5. Contradictions (recorded, NOT smoothed)

- Queue row 83 plans 2,256 group-month cells (188 groups); the actual mapped count is
  2,124 cells (177 groups: 165 sub-industry + 12 sector). Recorded as-is.
- Queue row 83 scope mentions 'index, sector, and sub-industry groups'; the Index level
  is not derivable here (no index series) - recorded as a gap, not approximated.
- Multiplicity survivors (204/159) exceed the expected false count (144.4), but the
  note's null ignores cross-group correlation; this is NOT presented as a finding.
- Era agreement is ~50% - no stability claim is made either way.
- The current mapping covers 1,329 of 4,317 panel symbols with returns (2,812 unmapped
  with returns); S-23's row-level coverage (41.7-52.9%) and this study's symbol-level
  era shares (0.3577/0.3605) use different denominators; both are recorded.
- Three builder runs during the completion pass (consoles run1/run2/final retained;
  run2 added the per-group month series + per-cell p values, run3 fixed the
  unmapped-returns accounting; all headline values identical). The append-only ledger
  carries three row-83 lines; the final line corresponds to the on-disk artifact.

## 6. Verification

- tools/test_s24_seasonality_pit.py -> ALL PASS (35/35 checks), exit 0
  (tmp/S24_check_final.txt). Independent of the builder's own claims: all 2,124 cells'
  stats/era fields recomputed from their own year lists; every cell's years re-derived
  from the group month series; a FULL independent recount of all 29,785 group-month
  values (sub-industry + sector) from the raw panel with an independently
  re-implemented membership loader (member counts exact, means within rounding);
  headline CI + seed scan re-drawn with numpy default_rng (exact); BH survivor counts
  recomputed on both routes; 12/12 spot-pack entries re-derived from RAW bhavcopy CSVs
  (DATE1 content-date checks); row/session counts and coverage counts recomputed;
  gates.json sha256 ecae99a6ff5bd81dd3cd673fac70a15039e79c9a17c365cd31e5d2ad591297c7
  unchanged (v1); trade_sim.py sha unchanged; CONFIG_COUNTER still 10; work-log row
  present; ledger row 83 present; row config hash matches; panel sha16 + workbook
  sha256 match the recorded values.
- Negative controls (5 tampered JSON copies -> exit 1 each; tmp/S24_tamper_*_result.txt):
  cell mean +0.5; era agreement flipped; BH survivor count +1; spot close +1.0;
  group-month mean +0.5. Each must FAIL the corresponding check - all detected.
- No promotion: config/gates.json, tools/trade_sim.py, tools/build_edge_table_v2.py,
  history/ parquets, EDGE_TABLE_V2_* all read-only; build_theme_matrix.py never read
  or executed by the builder; ui/ and staging untouched; no spec_loop --record; node
  S-24 left RUNNING for the orchestrator; owner DEC not logged.

## 7. Limitations and open items

- Membership is CURRENT, not point-in-time; delisted/unmapped names excluded from
  groups (survivorship; quantified above). The PIT-membership question remains OPEN.
- Unadjusted prices (audit F7): ex-date drops inflate single months for dividend
  payers. 2026 is partial. Equal-weight group means; groups with few members are noisy
  (min 3 members per scored group-month).
- Year cells are thin (10-17 years): bootstrap CIs are seed-dependent (scan recorded);
  the BH note is approximate and correlation-blind.
- S-20 rules (CA quarantine / circuit roll / BZ exclusion) NOT applied - frozen state.
- Descriptive only: no gate, no signal, no threshold, no ranking weight, no promotion.
  Any decision use requires the orchestrator's DEC adjudication on the scope analysis
  in section 4; this receipt does not claim S-24 closure.
