# Receipt — S-61 IPO Lab graphic parity (2026-10-04)

Node: S-61 (G7 — IPO Lab graphic parity). owner_gate: false. deps: S-60/S-36/S-50 (all DONE).
Spec refs: `design/DATA_NEEDED_GRAPHIC_2026-10-04.md` §2, preview artboard
`design/previews/newsprint_ipo_lab.html` (guide §8 / screens 22a–22d; owner: "UI must look like the
previews"), runbook `design/BUILD_GRAPH_LIVE_LLM_ANALYST_ADDENDUM_2026-10-04.md` §S-61 (DEC-086).
Design renders are not product acceptance. This node REUSES the existing IPO Lab and the frozen
`ipo-descriptive-v1.0` classifier — nothing was rebuilt, re-classified or re-ranked.
Attribution-ID: attr-satmaps-s61-ipo-graphic-parity-20261004-sub01

## 1. Delivered

- `ui/js/lab.js` (sha256 `11686a80…`) — the IPO Lab block rebuilt around the preview structure:
  - **Four view tabs** (01 · Overview / 02 · Position map / 03 · Stock detail / 04 · Screener) as a
    `role=tablist` with `aria-selected`, roving tabindex and Arrow/Home/End keys; the **IPO/EP family
    switch** (segmented control; EP jumps to the EP Lab section); the **computed source banner**
    (stale flag + provisional count from the payload) and **PROVISIONAL stamps**.
  - **Scatter (preview 22b)**: weekly-distance X / daily-distance Y (display-only orientation; the
    classifier and every boundary are unchanged), the seven source states as tinted regions with
    labels + computed counts inside the plot (hatched for the three stretched regions), one
    keyboard-selectable dot per measured name (`role=button`, roving tabindex, arrow-key movement,
    Enter selects, Escape hides the tooltip), a hover/focus **tooltip**, the pinned aria-label /
    readout sentences, and the hatched **null tray** (count only, `NOT EVALUATED`).
  - **Overview (preview 22a)**: computed ladder (saved cohort / on the map / not on the map /
    discovery window), state bars, mini-map, card board grouped by state; **Scatter/List (Cards)
    toggle** on the map with the accessible card list.
  - **Stock detail (preview 22c)**: five-day persistence strip, identifier glyphs (IPO present;
    earnings/liquidity as named needs), multi-clock momentum glyph computed from the saved closes
    (missing clocks named with their required close counts), ATR-extension gauge, listing-age bar vs
    the 60-session window from the row's own bar count, weekly-context rail with the setup-history
    graphic, and the **S-60 shared plan graphic** (`window.SATMapsNeeded.planSpec`/`dataNeeded`)
    driven by the row's own flags.
  - **Screener (preview 22d)**: the same position bands over the measured cohort with full-precision
    boundaries, count reconciliation, and the computed "<N> names not evaluated" data-needed graphic.
- `ui/css/lab.css` (sha256 `65c71f63…`) — the S-61 parity styles (tabs, banner, regions, tray, rail,
  readouts, gauge, age bar, screener) on the existing newsprint tokens; every text tier ≥ 9.5px
  (cold review measured min 9.96px on the new surfaces).
- `tools/test_s61_ipo_graphic_parity.cjs` (NEW; sha256 `07ebd6d0…`) — model + DOM fixtures.
- `tools/s61_cold_review.cjs` (NEW; sha256 `ad5861ad…`) — cold desktop review + paired captures.
- `tools/s61_detail_readouts_shots.cjs` (NEW) — targeted readouts/age-bar/plan-graphic captures.
- `tools/s61_protection_check.py` / `tools/s61_protection_compare.py` (NEW) — protection snapshots.
- Pinned suites extended with explicit tab activation (assertions unchanged):
  `tools/test_lab_ipo_cohort.cjs` (sha256 `110063db…`; also scopes the row selector to the map table
  and the scatter-width contract to the preview's rail/tray columns), `tools/test_s49_ipo_context.cjs`
  (`718ae7b2…`), `tools/test_s50_ipo_age_supply.cjs` (`d647e3f8…`), `tools/root_s36_cold_review.cjs`
  (`e5771816…`), `tools/s49_cold_review.cjs` (`b694b94f…`), `tools/s50_cold_review.cjs` (`33311764…`).
- Staging artifact (unique name, `--no-history --no-persist`):
  `views/staging/s61_ipo_graphic_parity_20261004_hermes_sub01.html` — 41,726,006 bytes (40,748 KB),
  sha256 `d6a507717870f7b66234fa278a5129fba30cfc57b7f198abf290343da1efa583`, BUILD_EXIT=0, session
  2026-10-01 (2,934 traded / 2,553 industry-mapped). Build log:
  `views/audit/s61/s61_build_console_20261004.txt`.
- Evidence dir `views/audit/s61/`: build + suite + cold-review consoles, protection JSONs,
  15 product screenshots (1600/1280 incl. keyboard selection, tray, cards toggle, readouts,
  age bar, plan graphic) and 8 paired reference captures of `design/previews/newsprint_ipo_lab.html`
  at the same viewports.

## 2. Acceptance mapping

(a) **Scatter, weekly X / daily Y, seven source states** — the Lab reads `row.positionMap.state`
(the frozen classifier output) and the two exact distance fields; the cold review recomputed every
row's state from its coordinates with the frozen formula: **0 mismatches** across all 199 rows, and
the partition renders **36 / 8 / 16 / 5 / 0 / 0 / 0** — identical to the preview. Axis orientation is
display-only; no boundary, formula, rank or plan changed.

(b) **Accessible Cards toggle** — Scatter/List segmented buttons with `aria-pressed`; the List view
is a card list of every measured name grouped by state (one card per mapped row; fixture-asserted).

(c) **Keyboard dots + tooltips + null tray** — roving-tabindex dots, arrow-key movement, Enter
selection, Escape tooltip hide, hover/focus tooltip; the tray shows the computed not-on-map count
only, with the named reason and `NOT EVALUATED`.

(d) **Counts computed, never constants** — ladder, region labels, rail list, tray, board groups,
screener and every `data-*` value derive from the rows on screen; the cold review reconciled all of
them against an independent recomputation. On the real session: 199 cohort · 65 measured ·
**134 not on the map (computed; equals the preview's 134)** · 199 provisional.

(e) **Four subtabs + IPO/EP switch + PROVISIONAL labeling preserved** — delivered as above; the
existing cohort filters, context/age-supply research cards, casebook and EP sections are untouched
(the annex stays visible below the four panels; the preview does not cover those surfaces).

(f) **Missing-data states via the S-60 shared contract** — the plan graphic
(`planSpec` → `dataNeeded`: "1 of 4 present", ghost `PLACEHOLDER · NO VALUES`, footer
`NOT EVALUATED`; **absent** when a labeled fixture plan carries every input), the screener
"<N> names not evaluated" graphic, and the compact setup-history graphic for unavailable
lifecycles. No second pattern invented; `needed.js` unchanged.

(g) **Tests + cold review + screenshots + receipt + worklog** — §5 below.

## 3. Parity evidence (paired, same viewport)

- Product `s61_product_map_1600.png` vs reference `s61_reference_map_1600.png`: same composition —
  rail "By price position" left (36/8/16/5/0/0/0), weekly-X / daily-Y scatter with the seven tinted
  regions and counts inside, Scatter/List toggle, hatched tray right with the computed 134 and
  "NOT EVALUATED". Also paired at 1280.
- Product `s61_product_detail_1600.png` / `s61_product_detail_readouts_1600.png` vs reference
  `s61_reference_detail_1600.png`: candle chart, readouts row (persistence / identifiers / momentum /
  gauge / listing age), plan-unavailable data-needed panel, weekly-context rail. Live values read
  from the artifact: "2 up · 3 down · 0 flat of 5", "c7 +1.6 / c21 +0.1 / c63 +1.8 / c126 needed —
  c126 needs 127 saved closes; the chart window holds 120 saved closes", "240 saved daily bars since
  listing on 2025-10-08 · 180 past the 60-session window · the chart shows the last 120".
- Overview and Screener paired captures included for completeness.

## 4. Build + conservation

```
C:/Users/satta/AppData/Local/Programs/Python/Python314/python.exe build_theme_matrix.py \
  --file ../data/bhavcopy/sec_bhavdata_full_02102026.csv \
  --out views/staging/s61_ipo_graphic_parity_20261004_hermes_sub01.html \
  --no-history --no-persist
```

Frozen input sha256 `a59ef1a6…` verified before the build (session 2026-10-01). Canonical
`market_map_2026-10-01.html` byte-identical before/after (`61eee998…`). Protection compare verdict
**OK — must_not_change moved: NONE** (canonical artifacts, frozen input, graph spec,
build_theme_matrix.py, the 2026-10-04 orchestrator remediation sources, the S-60 shared contract
files `needed.js` / `newsprint_needed.css`, identity/track-record data). The only node source that
moved between the snapshots is this node's own `tools/s61_cold_review.cjs` (its banner check and
copy-scan scope were refined after the before snapshot; no product file involved). History store
untouched (367 files / 5,230,432,950 B / same latest mtime). The staging artifact embeds the
current (remediated) sources by construction; the S-60 staging artifact is untouched. No graph
edit, no `spec_loop --record`, no promotion, no canonical writes.

## 5. Test commands and results

```
node tools/test_s61_ipo_graphic_parity.cjs           -> PASS (model + DOM fixtures)
  [views/audit/s61/s61_new_suite_console_20261004.txt]
node tools/s61_cold_review.cjs <staging>             -> 46/46 checks PASS; 17 shots
  [s61_cold_review_console_20261004.txt + s61_cold_review_report.json]
node tools/s61_detail_readouts_shots.cjs <staging>   -> readouts/age-bar/plan captures, 0 errors
regressions (consoles in views/audit/s61/): test_lab_ipo_cohort PASS · test_s49_ipo_context PASS ·
  test_s50_ipo_age_supply PASS · test_s52_ipo_management PASS · test_s53_ipo_casebook PASS ·
  test_s49_ipo_context.py PASS · test_s50_ipo_age_supply.py PASS ·
  root_s36_cold_review EXIT 0 (segment counts 199/116/74/9, plotted 65; 40 daily + 65 weekly
  measures independently rederived) · s49_cold_review EXIT 0 · s50_cold_review EXIT 0
python tools/s61_protection_check.py before|after + compare -> OK (canonical + protected untouched)
```

Cold-review highlights: classifier recomputation 0 mismatches; ladder/region/rail/tray/screener
counts equal the recomputed partition; inspection order (rank projection) matches the rendered
table; all 199 plans still unavailable; keyboard focus → tooltip + readout + Enter; cards toggle;
tray count 134; min font 9.96px; 0 console errors, 0 page errors, 0 remote requests; no internal
IDs / schema tokens on the new surfaces; the map panel keeps the pinned wording.

## 6. Limitations / open items

- The four view tabs replace the previous single-scroll IPO layout (the node's explicit "four
  subtabs" acceptance). The pinned suites (s36/s49/s50 + three cold reviews) were extended with
  explicit tab activation and two selector scopes (map table; scatter width contract); every
  assertion is unchanged and all suites pass. Recorded as a deliberate contract extension of S-61.
- The IPO Lab keeps its existing cohort filters, context/age-supply research cards, lineage notes
  and casebook section around the four preview panels (the preview does not cover them; removing
  them would break recorded nodes' suites). The per-name context checklist also keeps its recorded
  copy, including the payload's own benchmark note ("vsNiftyPct is null with a reason, never 0")
  rendered by the pre-existing S-49 checklist — a pre-existing visible string outside this node's
  surfaces and outside the cold-review scan scope.
- The momentum glyph computes from the chart window (last 120 saved closes); c126 therefore reads
  "needed" on the current payload — never filled in. The listing-age bar uses the row's own saved
  bar count (observed sessions only; exchange-calendar continuity is not certified, as stated).
- Fixture values are labeled fixtures only; nothing here becomes product data. No provider or model
  admission, no live/calibrated claim, no promotion. S-61 stays RUNNING in the graph; recording /
  verify / promotion is the orchestrator's step.
